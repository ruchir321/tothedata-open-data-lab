#!/usr/bin/env python3
"""Refresh docs/data/toronto-lab.json for the @TOtheData Open Data Lab dashboard.

Live mode (default):
  1. Queries City of Toronto Open Data CKAN `package_list` for live catalog count
     and `package_show` across 13 core lab datasets for live freshness timestamps.
  2. Downloads the Short-Term Rentals Registration CSV directly in memory and
     recomputes live STR counts, property types, 25-ward rankings (joined with
     2021 Census ward populations), downtown concentration, and top 15 multi-unit
     Condominium towers using canonical street-address normalization.
  3. Loads verified multi-million-row findings from `findings/*.json` and attaches
     live CKAN freshness metadata.

Offline mode (`--offline`):
  Builds docs/data/toronto-lab.json exclusively from `findings/*.json` with
  `status: "offline"` and no network requests.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import http.client
import io
import json
import math
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
FINDINGS_DIR = REPO_ROOT / "findings"
OUT_PATH = REPO_ROOT / "docs" / "data" / "toronto-lab.json"

CKAN_PORTAL = "https://ckan0.cf.opendata.inter.prod-toronto.ca"
CKAN_BASE = f"{CKAN_PORTAL}/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0 (+https://github.com/ruchir321/tothedata-open-data-lab)"
MAX_PAYLOAD_BYTES = 250_000

STR_PACKAGE_SLUG = "short-term-rentals-registration"
STR_PACKAGE_ID = "2ab20f80-3599-486a-8f8a-9cb59117977c"
STR_RESOURCE_ID = "9c235257-b09f-441e-bcad-1495607f9a82"
REQUIRED_STR_FIELDS: frozenset[str] = frozenset(
    {
        "operator_registration_number",
        "address",
        "postal_code",
        "property_type",
        "ward_number",
        "ward_name",
    }
)

CORE_CKAN_SLUGS: list[str] = [
    "311-service-requests-customer-initiated",
    "ttc-subway-delay-data",
    "ttc-streetcar-delay-data",
    "ttc-bus-delay-data",
    "short-term-rentals-registration",
    "building-permits-active-permits",
    "building-permits-cleared-permits",
    "bike-share-toronto-ridership-data",
    "dinesafe",
    "street-tree-data",
    "apartment-building-evaluation",
    "pcard-expenditures",
    "ward-profiles-25-ward-model",
]

PILLAR_DESCRIPTIONS: dict[str, str] = {
    "Getting Around": "Transit delays across subway, streetcar, and bus plus Bike Share ridership and Toronto Island ferry crossings.",
    "Your Block": "Housing, short-term rentals, building permits, RentSafeTO inspections, DineSafe audits, street trees, pets, and beaches.",
    "Receipts": "Parking tickets, City purchasing-card expenditures, lobbyist communications, and City Council meeting attendance.",
    "Ask the Data": "Public library visits and circulation, marriage licence seasonality, and licensed pet naming trends.",
}

REG_PREFIX_RE = re.compile(r"^STR-(\d{2})(\d{2})-")

DIR_MAP: dict[str, str] = {
    "EAST": "E",
    "WEST": "W",
    "NORTH": "N",
    "SOUTH": "S",
}

SUFFIX_MAP: dict[str, str] = {
    "STREET": "ST",
    "AVENUE": "AVE",
    "BOULEVARD": "BLVD",
    "ROAD": "RD",
    "DRIVE": "DR",
    "CRESCENT": "CRES",
    "CR": "CRES",
    "COURT": "CRT",
    "CT": "CRT",
    "PLACE": "PL",
    "TERRACE": "TERR",
    "TER": "TERR",
    "LANE": "LN",
    "PARKWAY": "PKWY",
    "SQUARE": "SQ",
    "CIRCLE": "CIR",
    "TRAIL": "TRL",
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pct(numerator: int | float, denominator: int | float, digits: int = 2) -> float:
    if not denominator:
        return 0.0
    return round(100.0 * float(numerator) / float(denominator), digits)


def canonicalize_address(raw: str) -> str:
    """Normalize case, whitespace, punctuation, and trailing street suffix/direction."""
    cleaned = re.sub(r"\s+", " ", raw.strip().upper())
    cleaned = re.sub(r"[.,]", "", cleaned)
    tokens = cleaned.split()
    if len(tokens) >= 2 and tokens[-1] in DIR_MAP:
        tokens[-1] = DIR_MAP[tokens[-1]]
        if len(tokens) >= 3 and tokens[-2] in SUFFIX_MAP:
            tokens[-2] = SUFFIX_MAP[tokens[-2]]
    elif len(tokens) >= 2 and tokens[-1] in SUFFIX_MAP:
        tokens[-1] = SUFFIX_MAP[tokens[-1]]
    return " ".join(tokens)


def normalize_timestamp(ts: str | None) -> str | None:
    if not ts:
        return None
    val = str(ts).strip()
    if not val:
        return None
    if len(val) >= 10:
        return val[:19].replace(" ", "T")
    return val


def fetch_bytes(url: str, timeout: int = 45, retries: int = 3) -> bytes:
    """Fetch bytes over HTTPS with custom User-Agent, strict TLS, and exponential backoff."""
    if not url.startswith("https://"):
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    ctx = ssl.create_default_context()
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/csv, */*",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                return resp.read()
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(1.5 * attempt)
    raise RuntimeError(f"Failed to fetch {url} after {retries} attempts: {last_err}") from last_err


def fetch_ckan_action(action: str, params: str = "") -> Any:
    url = f"{CKAN_BASE}/{action}" + (f"?{params}" if params else "")
    raw = fetch_bytes(url, timeout=45, retries=3)
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Invalid JSON from CKAN {url}: {exc}") from exc
    if not payload.get("success"):
        raise RuntimeError(f"CKAN API returned success=false for {url}")
    return payload["result"]


def load_finding(filename: str) -> dict[str, Any]:
    path = FINDINGS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required findings file missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def latest_resource_modified(pkg: dict[str, Any]) -> str | None:
    dates = [
        normalize_timestamp(r.get("last_modified") or r.get("created"))
        for r in pkg.get("resources", [])
    ]
    valid = [d for d in dates if d]
    return max(valid) if valid else normalize_timestamp(pkg.get("metadata_modified"))


def fetch_live_ckan_metadata(extra_slugs: list[str] | None = None) -> tuple[int, dict[str, dict[str, Any]]]:
    """Fetch live package count and package_show metadata for core + all audited catalog datasets."""
    pkg_list = fetch_ckan_action("package_list")
    if not isinstance(pkg_list, list) or len(pkg_list) < 100:
        raise RuntimeError(f"Unexpected CKAN package_list response: len={len(pkg_list) if isinstance(pkg_list, list) else type(pkg_list)}")
    live_count = len(pkg_list)

    ordered_slugs: list[str] = list(CORE_CKAN_SLUGS)
    for slug in extra_slugs or []:
        if slug not in ordered_slugs:
            ordered_slugs.append(slug)

    packages: dict[str, dict[str, Any]] = {}
    for slug in ordered_slugs:
        pkg = fetch_ckan_action("package_show", f"id={slug}")
        packages[slug] = pkg
    return live_count, packages


def mode_value(counter: Counter[Any]) -> Any:
    """Deterministic mode: highest count first, then smallest key."""
    return sorted(counter.items(), key=lambda kv: (-kv[1], str(kv[0])))[0][0]


def compute_live_str_section(
    str_pkg: dict[str, Any],
    official_wards: dict[int, str],
    ward_pop_2021: dict[int, int],
    caveats: list[str],
    refreshed_at: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Download STR registration CSV in memory and compute live EP03 analytics."""
    resources = str_pkg.get("resources", [])
    str_res = next((r for r in resources if r.get("id") == STR_RESOURCE_ID), None)
    if str_res is None:
        str_res = next(
            (r for r in resources if str(r.get("format", "")).upper() == "CSV" and r.get("url")),
            None,
        )
    if str_res is None or not str_res.get("url"):
        raise RuntimeError("Could not locate CSV resource in short-term-rentals-registration package")

    csv_bytes = fetch_bytes(str_res["url"], timeout=60, retries=3)
    csv_sha256 = hashlib.sha256(csv_bytes).hexdigest()

    text = csv_bytes.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    actual_fields = set(reader.fieldnames or [])
    missing_fields = sorted(REQUIRED_STR_FIELDS - actual_fields)
    if missing_fields:
        raise RuntimeError(
            f"STR CSV schema drift detected; missing required columns: {missing_fields}"
        )

    total_rows = 0
    reg_nums: set[str] = set()
    missing_ward = 0

    raw_addrs: set[str] = set()
    canon_addrs: set[str] = set()

    prop_type_counts: Counter[str] = Counter()
    reg_year_counts: Counter[str] = Counter()
    valid_yymm: list[str] = []

    ward_total: Counter[int] = Counter()
    ward_condo: Counter[int] = Counter()

    # Track per-canonical-address stats without storing single-family home addresses in outputs
    addr_total: Counter[str] = Counter()
    addr_condo: Counter[str] = Counter()
    addr_prop_types: dict[str, Counter[str]] = defaultdict(Counter)
    addr_wards: dict[str, Counter[int]] = defaultdict(Counter)
    addr_fsas: dict[str, Counter[str]] = defaultdict(Counter)

    for row in reader:
        total_rows += 1
        reg_num = (row.get("operator_registration_number") or "").strip()
        if reg_num:
            reg_nums.add(reg_num)

        m = REG_PREFIX_RE.match(reg_num)
        if m:
            yy, mm = m.group(1), m.group(2)
            reg_year_counts[f"20{yy}"] += 1
            valid_yymm.append(f"20{yy}-{mm}")
        else:
            reg_year_counts["UNKNOWN"] += 1

        ptype = (row.get("property_type") or "").strip() or "Unknown"
        prop_type_counts[ptype] += 1

        wn_raw = (row.get("ward_number") or "").strip()
        wname_raw = (row.get("ward_name") or "").strip().replace("\u2019", "'")
        ward_num: int | None = None
        if wn_raw.isdigit():
            ward_num = int(wn_raw)
        if ward_num is None or not wname_raw:
            missing_ward += 1
        else:
            ward_total[ward_num] += 1
            if ptype == "Condominium":
                ward_condo[ward_num] += 1

        raw_addr = row.get("address") or ""
        canon_addr = canonicalize_address(raw_addr)
        if raw_addr:
            raw_addrs.add(raw_addr)
        if canon_addr:
            canon_addrs.add(canon_addr)
            addr_total[canon_addr] += 1
            addr_prop_types[canon_addr][ptype] += 1
            if ptype == "Condominium":
                addr_condo[canon_addr] += 1
            if ward_num is not None:
                addr_wards[canon_addr][ward_num] += 1
            fsa = (row.get("postal_code") or "").strip().upper()[:3]
            if fsa:
                addr_fsas[canon_addr][fsa] += 1

    if total_rows < 1000:
        raise RuntimeError(f"Unexpectedly small STR CSV row count: {total_rows}")
    assigned_ward_total = sum(ward_total.values())
    if assigned_ward_total < 1000:
        raise RuntimeError(
            f"STR CSV ward assignment check failed: only {assigned_ward_total} rows mapped to wards"
        )

    total_condo = int(prop_type_counts.get("Condominium", 0))
    dup_regs = total_rows - len(reg_nums)

    property_types = [
        {
            "propertyType": ptype,
            "registrations": int(cnt),
            "sharePct": pct(cnt, total_rows, 2),
        }
        for ptype, cnt in prop_type_counts.most_common()
    ]

    reg_years = [
        {
            "year": year,
            "registrations": int(cnt),
            "sharePct": pct(cnt, total_rows, 2),
        }
        for year, cnt in sorted(reg_year_counts.items())
        if year != "UNKNOWN"
    ]

    # 25 wards ranked
    ward_rows: list[dict[str, Any]] = []
    for wn in range(1, 26):
        wcnt = int(ward_total.get(wn, 0))
        wcondo = int(ward_condo.get(wn, 0))
        pop = int(ward_pop_2021.get(wn, 0))
        strs_per_10k = round(10_000.0 * wcnt / pop, 1) if pop else 0.0
        ward_rows.append(
            {
                "wardNumber": wn,
                "wardName": official_wards.get(wn, f"Ward {wn}"),
                "registrations": wcnt,
                "shareOfCityPct": pct(wcnt, total_rows, 2),
                "condoRegistrations": wcondo,
                "condoShareOfWardPct": pct(wcondo, wcnt, 2),
                "population2021": pop,
                "strsPer10k": strs_per_10k,
            }
        )
    ward_rows.sort(key=lambda r: (-r["registrations"], r["wardNumber"]))
    for rank, w in enumerate(ward_rows, 1):
        w["rank"] = rank

    top3 = ward_rows[:3]
    rest22 = ward_rows[3:]
    top3_total = sum(r["registrations"] for r in top3)
    top3_condo = sum(r["condoRegistrations"] for r in top3)
    rest22_total = sum(r["registrations"] for r in rest22)

    downtown_vs_rest = {
        "top3Wards": [
            {
                "rank": r["rank"],
                "wardNumber": r["wardNumber"],
                "wardName": r["wardName"],
                "registrations": r["registrations"],
                "shareOfCityPct": r["shareOfCityPct"],
                "condoRegistrations": r["condoRegistrations"],
                "strsPer10k": r["strsPer10k"],
            }
            for r in top3
        ],
        "top3Registrations": top3_total,
        "top3ShareOfCityPct": pct(top3_total, total_rows, 2),
        "top3CondoRegistrations": top3_condo,
        "top3ShareOfCityCondosPct": pct(top3_condo, total_condo, 2),
        "remaining22Registrations": rest22_total,
        "remaining22ShareOfCityPct": pct(rest22_total, total_rows, 2),
    }

    # Editorial guardrail: strictly high-density multi-unit Condominium towers
    # (modal property_type == "Condominium" AND >= 10 condo registrations).
    # Zero single-family homes or small houses can ever appear.
    condo_towers: list[dict[str, Any]] = []
    for canon_addr, condo_cnt in addr_condo.items():
        if condo_cnt < 10:
            continue
        modal_type = mode_value(addr_prop_types[canon_addr])
        if modal_type != "Condominium":
            continue
        all_cnt = int(addr_total[canon_addr])
        wn = int(mode_value(addr_wards[canon_addr])) if addr_wards[canon_addr] else 0
        fsa = str(mode_value(addr_fsas[canon_addr])) if addr_fsas[canon_addr] else ""
        condo_towers.append(
            {
                "address": canon_addr,
                "wardNumber": wn,
                "wardName": official_wards.get(wn, f"Ward {wn}"),
                "postalFsa": fsa,
                "condoRegistrations": int(condo_cnt),
                "pctOfCity": pct(condo_cnt, total_rows, 2),
                "pctOfCondoStrs": pct(condo_cnt, total_condo, 2),
                "allRegistrationsAtAddress": all_cnt,
                "allRegistrationsPctOfCity": pct(all_cnt, total_rows, 2),
                "nonCondoRowsAtAddress": all_cnt - int(condo_cnt),
            }
        )

    condo_towers.sort(
        key=lambda r: (-r["condoRegistrations"], -r["allRegistrationsAtAddress"], r["address"])
    )
    top15 = [{"rank": idx, **rec} for idx, rec in enumerate(condo_towers[:15], 1)]
    if not top15:
        raise RuntimeError("Live STR computation produced zero qualifying multi-unit condo towers")

    thresholds_strict: dict[str, dict[str, Any]] = {}
    for thresh in (10, 50, 100, 200):
        matching = [cnt for cnt in addr_condo.values() if cnt >= thresh]
        reg_sum = sum(matching)
        thresholds_strict[f"ge_{thresh}"] = {
            "minCondoStrs": thresh,
            "buildingCount": len(matching),
            "condoRegistrations": reg_sum,
            "pctOfCondoStrs": pct(reg_sum, total_condo, 2),
            "pctOfCityStrs": pct(reg_sum, total_rows, 2),
        }

    top_n_conc: dict[str, dict[str, Any]] = {}
    for top_n in (10, 15, 20):
        sl = condo_towers[:top_n]
        csum = sum(r["condoRegistrations"] for r in sl)
        asum = sum(r["allRegistrationsAtAddress"] for r in sl)
        top_n_conc[f"top_{top_n}"] = {
            "towerCount": len(sl),
            "condoRegistrations": csum,
            "pctOfCondoStrs": pct(csum, total_condo, 2),
            "pctOfCityStrs": pct(csum, total_rows, 2),
            "allRegistrationsAtSameAddresses": asum,
            "allRegistrationsPctOfCity": pct(asum, total_rows, 2),
        }

    live_last_refreshed = normalize_timestamp(str_pkg.get("last_refreshed"))
    live_last_modified = normalize_timestamp(str_res.get("last_modified"))

    str_section = {
        "status": "live",
        "title": "Toronto's Vertical Condo Hotels: Short-Term Rental Registration Audit",
        "refreshedAt": refreshed_at,
        "sourceLastModified": live_last_modified,
        "sourceLastRefreshed": live_last_refreshed,
        "sha256": csv_sha256,
        "rowAudit": {
            "totalActiveRows": total_rows,
            "uniqueRegistrationNumbers": len(reg_nums),
            "duplicateRegistrationNumbers": dup_regs,
            "missingWardCount": missing_ward,
            "rawUniqueAddresses": len(raw_addrs),
            "canonicalUniqueAddresses": len(canon_addrs),
            "fragmentedStringsMerged": max(0, len(raw_addrs) - len(canon_addrs)),
        },
        "propertyTypes": property_types,
        "registrationYears": reg_years,
        "minYyyyMm": min(valid_yymm) if valid_yymm else "",
        "maxYyyyMm": max(valid_yymm) if valid_yymm else "",
        "downtownVsRest": downtown_vs_rest,
        "concentration": {
            "totalCondoRegistrations": total_condo,
            "condoShareOfCityPct": pct(total_condo, total_rows, 2),
            "uniqueCondoAddresses": len(addr_condo),
            "thresholdsStrict": thresholds_strict,
            "topN": top_n_conc,
        },
        "top15CondoTowers": top15,
        "wards": ward_rows,
        "caveats": caveats,
    }
    str_source_meta = {
        "status": "live",
        "label": "Short-Term Rentals Registration CSV",
        "slug": STR_PACKAGE_SLUG,
        "packageId": str_pkg.get("id", STR_PACKAGE_ID),
        "resourceId": str_res.get("id", STR_RESOURCE_ID),
        "liveLastRefreshed": live_last_refreshed,
        "liveLastModified": live_last_modified,
        "totalActiveRows": total_rows,
        "sha256": csv_sha256,
    }
    return str_section, str_source_meta


def build_offline_str_section(
    ep03: dict[str, Any],
    ward_pop_2021: dict[int, int],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build EP03 section from verified findings/ep03_short_term_rentals.json."""
    str_meta = ep03["provenance"]["datasets"]["short_term_rentals"]
    audit = ep03["row_audit"]
    norm = ep03["address_normalization_audit"]
    prefix = ep03["registration_prefix_distribution"]
    top3 = ep03["downtown_top3_vs_rest22"]
    conc = ep03["condo_tower_concentration"]

    wards_out: list[dict[str, Any]] = []
    for w in ep03["ward_rankings_25"]:
        wn = int(w["ward_number"])
        pop = int(ward_pop_2021.get(wn, 0))
        reg = int(w["registrations"])
        wards_out.append(
            {
                "rank": int(w["rank"]),
                "wardNumber": wn,
                "wardName": w["ward_name"],
                "registrations": reg,
                "shareOfCityPct": float(w["share_of_city_pct"]),
                "condoRegistrations": int(w["condominium_registrations"]),
                "condoShareOfWardPct": float(w["condominium_share_of_ward_pct"]),
                "population2021": pop,
                "strsPer10k": round(10_000.0 * reg / pop, 1) if pop else 0.0,
            }
        )

    ward_by_num = {w["wardNumber"]: w for w in wards_out}

    top3_wards_out = [
        {
            "rank": int(w["rank"]),
            "wardNumber": int(w["ward_number"]),
            "wardName": w["ward_name"],
            "registrations": int(w["registrations"]),
            "shareOfCityPct": float(w["share_of_city_pct"]),
            "condoRegistrations": ward_by_num[int(w["ward_number"])]["condoRegistrations"],
            "strsPer10k": ward_by_num[int(w["ward_number"])]["strsPer10k"],
        }
        for w in top3["top_3_wards"]
    ]

    thresholds_strict = {
        k: {
            "minCondoStrs": int(v["min_condo_strs"]),
            "buildingCount": int(v["building_count"]),
            "condoRegistrations": int(v["condo_registrations"]),
            "pctOfCondoStrs": float(v["pct_of_condo_strs"]),
            "pctOfCityStrs": float(v["pct_of_city_strs"]),
        }
        for k, v in conc["thresholds_strict_condominium_rows"].items()
    }
    top_n_conc = {
        k: {
            "towerCount": int(v["tower_count"]),
            "condoRegistrations": int(v["condo_registrations"]),
            "pctOfCondoStrs": float(v["pct_of_condo_strs"]),
            "pctOfCityStrs": float(v["pct_of_city_strs"]),
            "allRegistrationsAtSameAddresses": int(v["all_registrations_at_same_addresses"]),
            "allRegistrationsPctOfCity": float(v["all_registrations_pct_of_city"]),
        }
        for k, v in conc["top_n_condominium_towers"].items()
    }

    top15 = [
        {
            "rank": int(t["rank"]),
            "address": t["address"],
            "wardNumber": int(t["ward_number"]),
            "wardName": t["ward_name"],
            "postalFsa": t["postal_code_fsa"],
            "condoRegistrations": int(t["condominium_registrations"]),
            "pctOfCity": float(t["pct_of_city"]),
            "pctOfCondoStrs": float(t["pct_of_condo_strs"]),
            "allRegistrationsAtAddress": int(t["all_registrations_at_address"]),
            "allRegistrationsPctOfCity": float(t["all_registrations_pct_of_city"]),
            "nonCondoRowsAtAddress": int(t["non_condo_rows_at_address"]),
        }
        for t in ep03["top_15_condominium_towers"]
    ]

    str_section = {
        "status": "offline",
        "title": ep03["title"],
        "refreshedAt": ep03["provenance"]["pull_timestamp_utc"],
        "sourceLastModified": normalize_timestamp(str_meta.get("last_modified")),
        "sourceLastRefreshed": normalize_timestamp(str_meta.get("package_last_refreshed")),
        "sha256": str_meta.get("sha256", ""),
        "rowAudit": {
            "totalActiveRows": int(audit["total_active_rows"]),
            "uniqueRegistrationNumbers": int(audit["unique_registration_numbers"]),
            "duplicateRegistrationNumbers": int(audit["duplicate_registration_number_count"]),
            "missingWardCount": int(audit["missing_ward_count"]),
            "rawUniqueAddresses": int(norm["raw_unique_addresses"]),
            "canonicalUniqueAddresses": int(norm["canonical_suffix_direction_unique_addresses"]),
            "fragmentedStringsMerged": int(norm["total_fragmented_strings_merged"]),
        },
        "propertyTypes": [
            {
                "propertyType": r["property_type"],
                "registrations": int(r["registrations"]),
                "sharePct": float(r["share_of_city_pct"]),
            }
            for r in ep03["property_type_breakdown"]
        ],
        "registrationYears": [
            {
                "year": str(r["registration_year"]),
                "registrations": int(r["registrations"]),
                "sharePct": float(r["share_of_city_pct"]),
            }
            for r in prefix["by_year"]
        ],
        "minYyyyMm": prefix["min_yyyy_mm"],
        "maxYyyyMm": prefix["max_yyyy_mm"],
        "downtownVsRest": {
            "top3Wards": top3_wards_out,
            "top3Registrations": int(top3["top_3_combined_registrations"]),
            "top3ShareOfCityPct": float(top3["top_3_combined_share_of_city_pct"]),
            "top3CondoRegistrations": int(top3["top_3_combined_condominium_registrations"]),
            "top3ShareOfCityCondosPct": float(top3["top_3_share_of_city_condominiums_pct"]),
            "remaining22Registrations": int(top3["remaining_22_wards_registrations"]),
            "remaining22ShareOfCityPct": float(top3["remaining_22_wards_share_of_city_pct"]),
        },
        "concentration": {
            "totalCondoRegistrations": int(conc["total_condominium_registrations"]),
            "condoShareOfCityPct": float(conc["condominium_share_of_city_pct"]),
            "uniqueCondoAddresses": int(conc["unique_condominium_addresses_canonical"]),
            "thresholdsStrict": thresholds_strict,
            "topN": top_n_conc,
        },
        "top15CondoTowers": top15,
        "wards": wards_out,
        "caveats": ep03["caveats"],
    }
    str_source_meta = {
        "status": "offline",
        "label": "Short-Term Rentals Registration CSV",
        "slug": STR_PACKAGE_SLUG,
        "packageId": str_meta.get("package_id", STR_PACKAGE_ID),
        "resourceId": str_meta.get("resource_id", STR_RESOURCE_ID),
        "liveLastRefreshed": normalize_timestamp(str_meta.get("package_last_refreshed")),
        "liveLastModified": normalize_timestamp(str_meta.get("last_modified")),
        "totalActiveRows": int(audit["total_active_rows"]),
        "sha256": str_meta.get("sha256", ""),
    }
    return str_section, str_source_meta


def validate_finite(obj: Any, path: str = "root") -> None:
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError(f"Non-finite float at {path}: {obj}")
    if isinstance(obj, dict):
        for k, v in obj.items():
            validate_finite(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            validate_finite(v, f"{path}[{i}]")


def build_dashboard_payload(offline: bool = False) -> dict[str, Any]:
    refreshed_at = utc_now_iso()

    catalog = load_finding("catalog_findings.json")
    ep01 = load_finding("ep01_311_evidence.json")
    ttc = load_finding("issue01_ttc_heartbeat.json")
    ep03 = load_finding("ep03_short_term_rentals.json")
    ep04 = load_finding("ep04_zombie_permits.json")

    official_wards: dict[int, str] = {
        int(w["ward_number"]): str(w["ward_name"])
        for w in ep03["ward_rankings_25"]
    }
    ward_pop_2021: dict[int, int] = {
        int(w["ward_number"]): int(w["population_2021"])
        for w in ep01["wards_by_per_10k_rank"]
    }

    live_packages: dict[str, dict[str, Any]] = {}
    if offline:
        live_catalog_packages = int(catalog["catalog_summary"]["total_ckan_datasets"])
        str_section, str_source_meta = build_offline_str_section(ep03, ward_pop_2021)
        snapshot_status = "offline"
        catalog_meta_status = "offline"
    else:
        audited_slugs = [d["slug"] for d in catalog["datasets"]]
        live_catalog_packages, live_packages = fetch_live_ckan_metadata(extra_slugs=audited_slugs)
        str_section, str_source_meta = compute_live_str_section(
            live_packages[STR_PACKAGE_SLUG],
            official_wards,
            ward_pop_2021,
            ep03["caveats"],
            refreshed_at,
        )
        snapshot_status = "verified-snapshot"
        catalog_meta_status = "live"

    def pkg_freshness(slug: str, fallback_refreshed: str | None = None, fallback_modified: str | None = None) -> tuple[str | None, str | None, str]:
        if slug in live_packages:
            pkg = live_packages[slug]
            return (
                normalize_timestamp(pkg.get("last_refreshed") or pkg.get("metadata_modified")),
                latest_resource_modified(pkg),
                "live" if slug == STR_PACKAGE_SLUG else "live-metadata",
            )
        return (
            normalize_timestamp(fallback_refreshed),
            normalize_timestamp(fallback_modified),
            "offline" if offline else "verified-snapshot",
        )

    # Core CKAN freshness table
    core_freshness: list[dict[str, Any]] = []
    snapshot_lookup = {d["slug"]: d for d in catalog["datasets"]}
    for slug in CORE_CKAN_SLUGS:
        if slug in live_packages:
            pkg = live_packages[slug]
            core_freshness.append(
                {
                    "slug": slug,
                    "title": pkg.get("title", slug),
                    "liveLastRefreshed": normalize_timestamp(pkg.get("last_refreshed") or pkg.get("metadata_modified")),
                    "liveLastModified": latest_resource_modified(pkg),
                    "resourceCount": len(pkg.get("resources", [])),
                    "status": "live" if slug == STR_PACKAGE_SLUG else "live-metadata",
                }
            )
        else:
            snap = snapshot_lookup.get(slug, {})
            core_freshness.append(
                {
                    "slug": slug,
                    "title": snap.get("title", slug),
                    "liveLastRefreshed": normalize_timestamp(snap.get("package_last_refreshed")),
                    "liveLastModified": normalize_timestamp(snap.get("last_modified")),
                    "resourceCount": None,
                    "status": "offline",
                }
            )

    # 1. Catalog section
    pillar_order = ["Getting Around", "Your Block", "Receipts", "Ask the Data"]
    pillar_buckets: dict[str, list[dict[str, Any]]] = {p: [] for p in pillar_order}
    catalog_datasets_out: list[dict[str, Any]] = []

    for ds in catalog["datasets"]:
        slug = ds["slug"]
        live_ref, live_mod, ds_status = pkg_freshness(
            slug,
            ds.get("package_last_refreshed"),
            ds.get("last_modified"),
        )
        findings_list = ds.get("surprising_findings") or []
        traps_list = ds.get("data_traps") or []
        entry = {
            "slug": slug,
            "title": ds["title"],
            "pillar": ds["pillar"],
            "rowCount": int(ds["row_count"]),
            "snapshotLastModified": normalize_timestamp(ds.get("last_modified")),
            "liveLastRefreshed": live_ref,
            "liveLastModified": live_mod,
            "freshnessStatus": ds_status,
            "headlineFinding": findings_list[0] if findings_list else "",
            "dataTrap": traps_list[0] if traps_list else "",
        }
        catalog_datasets_out.append(entry)
        pillar_buckets.setdefault(ds["pillar"], []).append(entry)

    pillars_out = [
        {
            "name": p,
            "datasetCount": len(pillar_buckets.get(p, [])),
            "totalRows": sum(d["rowCount"] for d in pillar_buckets.get(p, [])),
            "description": PILLAR_DESCRIPTIONS.get(p, ""),
        }
        for p in pillar_order
    ]

    catalog_section = {
        "generatedAt": catalog["generated_at"],
        "summary": {
            "snapshotCkanDatasets": int(catalog["catalog_summary"]["total_ckan_datasets"]),
            "liveCkanDatasets": live_catalog_packages,
            "refreshed20252026Count": int(catalog["catalog_summary"]["refreshed_2025_2026_count"]),
            "datasetsAudited": int(catalog["catalog_summary"]["datasets_downloaded_and_crunched"]),
            "totalRowsAnalyzed": int(catalog["catalog_summary"]["total_rows_analyzed"]),
        },
        "pillars": pillars_out,
        "datasets": catalog_datasets_out,
    }

    # 2. Ep 01: 311 Ward Pulse
    cs311 = ep01["citywide_summary"]
    ep01_section = {
        "title": ep01["title"],
        "pulledAt": ep01["pull_timestamp_utc"],
        "coverage": {
            "dateRangeLabel": ep01["coverage"]["date_range_label"],
            "monthsCovered": int(ep01["coverage"]["months_covered"]),
            "monthlyCounts": [
                {"month": k, "count": int(v)}
                for k, v in sorted(ep01["coverage"]["monthly_counts"].items())
            ],
        },
        "citywide": {
            "totalRequests": int(cs311["total_requests_2026_ytd"]),
            "assignedRequests": int(cs311["assigned_ward_requests"]),
            "unassignedRequests": int(cs311["unassigned_ward_requests"]),
            "population2021": int(cs311["toronto_population_2021_reported"]),
            "citywidePer10k": float(cs311["citywide_requests_per_10k_all"]),
            "highestToLowestRatio": float(cs311["highest_to_lowest_per_10k_ratio"]),
            "uniqueRequestTypes": int(cs311["unique_service_request_types"]),
            "highestWard": cs311["highest_per_10k_ward"],
            "lowestWard": cs311["lowest_per_10k_ward"],
            "divisions": [
                {"division": k, "count": int(v), "sharePct": pct(v, cs311["total_requests_2026_ytd"], 1)}
                for k, v in cs311["division_counts"].items()
            ],
        },
        "top10RequestTypes": [
            {
                "rank": int(r["rank"]),
                "type": r["service_request_type"],
                "count": int(r["count"]),
                "sharePct": float(r["share_pct"]),
            }
            for r in ep01["top_10_citywide_request_types"]
        ],
        "overIndexMethodology": ep01["over_index_methodology"],
        "wards": [
            {
                "wardNumber": int(w["ward_number"]),
                "wardName": w["ward_name"],
                "rankPer10k": int(w["rank_per_10k"]),
                "rankRaw": int(w["rank_raw"]),
                "rawRequests": int(w["raw_requests"]),
                "population2021": int(w["population_2021"]),
                "requestsPer10k": float(w["requests_per_10k"]),
                "sharePct": float(w["share_of_assigned_requests_pct"]),
                "topRawComplaint": {
                    "type": w["top_raw_complaint"]["service_request_type"],
                    "count": int(w["top_raw_complaint"]["ward_count"]),
                    "sharePct": float(w["top_raw_complaint"]["ward_share_pct"]),
                },
                "standout": {
                    "type": w["standout_over_indexed_complaint"]["service_request_type"],
                    "wardCount": int(w["standout_over_indexed_complaint"]["ward_count"]),
                    "cityCount": int(w["standout_over_indexed_complaint"]["city_assigned_count"]),
                    "wardSharePct": float(w["standout_over_indexed_complaint"]["ward_share_pct"]),
                    "citySharePct": float(w["standout_over_indexed_complaint"]["city_share_pct"]),
                    "lift": float(w["standout_over_indexed_complaint"]["lift"]),
                },
                "top3OverIndexed": [
                    {
                        "type": c["service_request_type"],
                        "wardCount": int(c["ward_count"]),
                        "cityCount": int(c["city_assigned_count"]),
                        "wardSharePct": float(c["ward_share_pct"]),
                        "citySharePct": float(c["city_share_pct"]),
                        "lift": float(c["lift"]),
                    }
                    for c in w["top_3_over_indexed_complaints"]
                ],
            }
            for w in ep01["wards_by_per_10k_rank"]
        ],
    }

    # 3. Issue 01: TTC Heartbeat
    # Strict guardrail: trauma/emergency counts appear ONLY in the record classification funnel.
    ss = ttc["system_summary"]
    mode_labels = {"subway": "Subway", "streetcar": "Streetcar", "bus": "Bus"}
    ttc_funnel: list[dict[str, Any]] = []
    monthly_operational: dict[str, list[dict[str, Any]]] = {}
    top_lines: dict[str, list[dict[str, Any]]] = {}
    top_causes: dict[str, list[dict[str, Any]]] = {}

    for mkey in ("subway", "streetcar", "bus"):
        md = ttc["modes"][mkey]
        z = md["zero_minute_separation"]
        op = md["operational_standard"]
        div = md["diversions_separated"]
        ex = md["excluded_trauma_emergency_summary"]
        ttc_funnel.append(
            {
                "mode": mkey,
                "label": mode_labels[mkey],
                "loggedRows": int(md["verified_window_rows"]),
                "zeroMinuteRows": int(z["zero_minute_rows"]),
                "zeroMinutePct": float(z["zero_minute_pct"]),
                "excludedTraumaIncidents": int(ex["incident_count"]),
                "excludedTraumaMinutes": int(ex["total_delay_minutes"]),
                "diversionIncidents": int(div["incident_count"]),
                "diversionMinutes": int(div["total_delay_minutes"]),
                "operationalIncidents": int(op["incident_count"]),
                "operationalMinutes": int(op["total_delay_minutes"]),
                "operationalDays": float(op["total_delay_days"]),
                "medianOperationalMin": float(op["median_delay_minutes"]),
            }
        )
        monthly_operational[mkey] = [
            {
                "month": row["month"],
                "incidents": int(row["incident_count"]),
                "delayMinutes": int(row["total_delay_minutes"]),
                "delayDays": round(float(row["total_delay_minutes"]) / 1440.0, 2),
                "medianMin": float(row["median_delay_minutes"]),
            }
            for row in md["monthly_operational"]
        ]
        top_lines[mkey] = [
            {
                "line": r["line"],
                "incidents": int(r["operational_incidents"]),
                "delayMinutes": int(r["total_delay_minutes"]),
                "medianMin": float(r["median_delay_minutes"]),
            }
            for r in md["top_operational_lines"][:6]
        ]
        top_causes[mkey] = [
            {
                "code": r["code"],
                "description": r["description"],
                "incidents": int(r["incident_count"]),
                "delayMinutes": int(r["total_delay_minutes"]),
                "medianMin": float(r["median_delay_minutes"]),
            }
            for r in md["top_operational_causes"][:6]
        ]

    ttc_funnel.append(
        {
            "mode": "total",
            "label": "System Total",
            "loggedRows": int(ss["total_logged_rows_all_modes"]),
            "zeroMinuteRows": int(ss["total_zero_minute_rows_all_modes"]),
            "zeroMinutePct": float(ss["total_zero_minute_pct_all_modes"]),
            "excludedTraumaIncidents": int(ss["total_excluded_trauma_emergency_incidents"]),
            "excludedTraumaMinutes": int(ss["total_excluded_trauma_emergency_minutes"]),
            "diversionIncidents": int(ss["total_diversion_incidents_separated"]),
            "diversionMinutes": int(ss["total_diversion_minutes_separated"]),
            "operationalIncidents": int(ss["total_operational_standard_incidents"]),
            "operationalMinutes": int(ss["total_operational_standard_minutes"]),
            "operationalDays": float(ss["total_operational_standard_days"]),
            "medianOperationalMin": None,
        }
    )

    poly_tracks_out: dict[str, dict[str, Any]] = {}
    track_labels = {
        "subway": "Subway (Operational)",
        "streetcar": "Streetcar (Operational)",
        "bus": "Bus (Operational)",
        "no_operator_available": "Bus: No Operator Available",
    }
    for tkey in ("subway", "streetcar", "bus", "no_operator_available"):
        tr = ttc["polyrhythm_7x24"]["tracks"][tkey]
        poly_tracks_out[tkey] = {
            "label": track_labels[tkey],
            "totalIncidents": int(tr["total_incidents_mapped"]),
            "maxSlotCount": int(tr["max_slot_count"]),
            "peakSlot": tr["peak_slot"],
            "quietestSlot": tr["quietest_slot"],
            "counts7x24": [[int(c) for c in row] for row in tr["counts_7x24"]],
        }

    no_op = ttc["bus_no_operator_available"]
    avg_2025 = float(no_op["by_year"]["2025"]["monthly_avg_incidents"])
    avg_2026 = float(no_op["by_year"]["2026"]["monthly_avg_incidents"])
    pace_change_pct = round(100.0 * (avg_2026 - avg_2025) / avg_2025, 1) if avg_2025 else 0.0

    ttc_section = {
        "title": ttc["title"],
        "pulledAt": ttc["pull_timestamp_utc"],
        "coverage": {
            "windowStart": ttc["coverage"]["window_start"],
            "windowEnd": ttc["coverage"]["window_end"],
            "totalMonths": int(ttc["coverage"]["total_months"]),
            "months2025": int(ttc["coverage"]["months_2025"]),
            "months2026Ytd": int(ttc["coverage"]["months_2026_ytd"]),
            "note": ttc["coverage"]["note"],
        },
        "editorialPolicy": ttc["exclusions"]["policy"],
        "systemSummary": {
            "loggedRows": int(ss["total_logged_rows_all_modes"]),
            "zeroMinuteRows": int(ss["total_zero_minute_rows_all_modes"]),
            "zeroMinutePct": float(ss["total_zero_minute_pct_all_modes"]),
            "excludedTraumaIncidents": int(ss["total_excluded_trauma_emergency_incidents"]),
            "diversionIncidents": int(ss["total_diversion_incidents_separated"]),
            "diversionDays": round(float(ss["total_diversion_minutes_separated"]) / 1440.0, 2),
            "operationalIncidents": int(ss["total_operational_standard_incidents"]),
            "operationalMinutes": int(ss["total_operational_standard_minutes"]),
            "operationalDays": float(ss["total_operational_standard_days"]),
        },
        "funnel": ttc_funnel,
        "polyrhythm": {
            "days": ttc["polyrhythm_7x24"]["days"],
            "hours": ttc["polyrhythm_7x24"]["hours"],
            "tracks": poly_tracks_out,
        },
        "monthlyOperational": monthly_operational,
        "noOperatorAvailable": {
            "codesIncluded": no_op["codes_included"],
            "summary": {
                "incidents": int(no_op["summary"]["incident_count"]),
                "delayMinutes": int(no_op["summary"]["total_delay_minutes"]),
                "delayDays": float(no_op["summary"]["total_delay_days"]),
                "medianMin": float(no_op["summary"]["median_delay_minutes"]),
                "shareOfOperationalBusPct": float(no_op["share_of_operational_bus_incidents_pct"]),
            },
            "byYear": {
                "2025": {
                    "months": int(no_op["by_year"]["2025"]["months_covered"]),
                    "incidents": int(no_op["by_year"]["2025"]["incident_count"]),
                    "delayDays": float(no_op["by_year"]["2025"]["total_delay_days"]),
                    "monthlyAvgIncidents": avg_2025,
                },
                "2026": {
                    "months": int(no_op["by_year"]["2026"]["months_covered"]),
                    "incidents": int(no_op["by_year"]["2026"]["incident_count"]),
                    "delayDays": float(no_op["by_year"]["2026"]["total_delay_days"]),
                    "monthlyAvgIncidents": avg_2026,
                },
                "monthlyPaceChangePct": pace_change_pct,
            },
            "byCode": [
                {
                    "code": c["code"],
                    "description": c["description"],
                    "incidents": int(c["incident_count"]),
                    "delayDays": float(c["total_delay_days"]),
                    "medianMin": float(c["median_delay_minutes"]),
                }
                for c in no_op["by_code"]
            ],
            "topAffectedRoutes": [
                {
                    "line": r["line"],
                    "incidents": int(r["incident_count"]),
                    "delayMinutes": int(r["total_delay_minutes"]),
                    "medianMin": float(r["median_delay_minutes"]),
                }
                for r in no_op["top_affected_routes"][:8]
            ],
        },
        "topOperationalLines": top_lines,
        "topOperationalCauses": top_causes,
        "caveats": ttc["caveats"],
    }

    # 4. Ep 04: 1987 Zombie Permits (strictly anonymized: Ward + FSA only, zero street addresses)
    hm4 = ep04["headline_metrics"]
    sb4 = ep04["survivorship_bias_audit"]
    age_cmp = sb4["active_age_vs_cleared_duration"]
    du4 = ep04["dwelling_unit_deduplication"]
    bk4 = ep04["active_backlog_breakdown"]

    ep04_section = {
        "title": ep04["episode"]["title"],
        "pullDate": ep04["episode"]["pull_date"],
        "generatedAt": ep04["episode"]["generated_at_utc"],
        "headline": {
            "activePermitsTotal": int(hm4["active_permits_total"]),
            "clearedPermitsTotal": int(hm4["cleared_permits_combined_dedup"]),
            "totalRowsAnalyzed": int(hm4["total_permit_rows_analyzed"]),
            "activePre2020Count": int(hm4["active_pre_2020_count"]),
            "activePre2020Pct": float(hm4["active_pre_2020_pct"]),
            "activePre2015Count": int(hm4["active_pre_2015_count"]),
            "activePre2015Pct": float(hm4["active_pre_2015_pct"]),
            "activePre2010Count": int(hm4["active_pre_2010_count"]),
            "activePre2010Pct": float(hm4["active_pre_2010_pct"]),
            "activePre2000Count": int(hm4["active_pre_2000_count"]),
            "activePre2000Pct": float(hm4["active_pre_2000_pct"]),
            "activeMedianAgeYears": float(hm4["active_median_age_years"]),
            "clearedClosedMedianYears": float(hm4["cleared_closed_median_duration_years"]),
            "clearedDormantCount": int(hm4["cleared_dormant_count_since_2017"]),
            "clearedDormantMedianYears": float(hm4["cleared_dormant_median_duration_years"]),
            "waitActiveOnlyMedianDays": float(hm4["wait_2025_2026_issued_active_only_median_days"]),
            "waitClearedOnlyMedianDays": float(hm4["wait_2025_2026_issued_cleared_only_median_days"]),
            "waitCombinedMedianDays": float(hm4["wait_2025_2026_issued_combined_median_days"]),
            "waitActiveOnlyP90Days": float(hm4["wait_2025_2026_issued_active_only_p90_days"]),
            "waitCombinedP90Days": float(hm4["wait_2025_2026_issued_combined_p90_days"]),
            "activeUnitsCreatedDedup": int(hm4["active_dwelling_units_created_project_dedup"]),
            "activeUnitsPre2020Dedup": int(hm4["active_dwelling_units_created_pre_2020_proj_dedup"]),
            "activeUnitsPre2020Pct": float(hm4["active_dwelling_units_created_pre_2020_pct"]),
            "activeUnitsLostDedup": int(hm4["active_dwelling_units_lost_project_dedup"]),
        },
        "ageComparison": [
            {
                "group": "Active Permits (Age as of Pull)",
                "count": int(age_cmp["active_all_age_as_of_pull_date"]["count"]),
                "medianYears": float(age_cmp["active_all_age_as_of_pull_date"]["median_years"]),
                "meanYears": float(age_cmp["active_all_age_as_of_pull_date"]["mean_years"]),
                "p90Years": float(age_cmp["active_all_age_as_of_pull_date"]["p90_years"]),
            },
            {
                "group": "Cleared: Closed (Since 2017)",
                "count": int(age_cmp["cleared_since_2017_duration_by_status"]["Closed"]["count"]),
                "medianYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed"]["median_years"]),
                "meanYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed"]["mean_years"]),
                "p90Years": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed"]["p90_years"]),
            },
            {
                "group": "Cleared: Closed - Dormant",
                "count": int(age_cmp["cleared_since_2017_duration_by_status"]["Closed - Dormant"]["count"]),
                "medianYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed - Dormant"]["median_years"]),
                "meanYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed - Dormant"]["mean_years"]),
                "p90Years": float(age_cmp["cleared_since_2017_duration_by_status"]["Closed - Dormant"]["p90_years"]),
            },
            {
                "group": "Cleared: Cancelled",
                "count": int(age_cmp["cleared_since_2017_duration_by_status"]["Cancelled"]["count"]),
                "medianYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Cancelled"]["median_years"]),
                "meanYears": float(age_cmp["cleared_since_2017_duration_by_status"]["Cancelled"]["mean_years"]),
                "p90Years": float(age_cmp["cleared_since_2017_duration_by_status"]["Cancelled"]["p90_years"]),
            },
        ],
        "survivorshipBias": {
            "explanation": sb4["explanation"],
            "issued20252026": {
                "activeOnlyMedianDays": float(sb4["issued_2025_2026_wait_days"]["active_only"]["median_days"]),
                "clearedOnlyMedianDays": float(sb4["issued_2025_2026_wait_days"]["cleared_only"]["median_days"]),
                "combinedMedianDays": float(sb4["issued_2025_2026_wait_days"]["combined_active_plus_cleared"]["median_days"]),
                "activeOnlyP90Days": float(sb4["issued_2025_2026_wait_days"]["active_only"]["p90_days"]),
                "clearedOnlyP90Days": float(sb4["issued_2025_2026_wait_days"]["cleared_only"]["p90_days"]),
                "combinedP90Days": float(sb4["issued_2025_2026_wait_days"]["combined_active_plus_cleared"]["p90_days"]),
                "medianBiasPct": float(sb4["issued_2025_2026_wait_days"]["active_only_median_bias_pct"]),
                "p90BiasPct": float(sb4["issued_2025_2026_wait_days"]["active_only_p90_bias_pct"]),
            },
            "cohorts": [
                {
                    "year": int(c["application_year"]),
                    "activePermits": int(c["active_permits"]),
                    "clearedPermits": int(c["cleared_permits"]),
                    "stillOpenPct": float(c["still_open_pct"]),
                    "activeOnlyWaitDays": float(c["active_only_median_wait_days"]),
                    "clearedOnlyWaitDays": float(c["cleared_only_median_wait_days"]),
                    "combinedWaitDays": float(c["combined_median_wait_days"]),
                }
                for c in sb4["application_year_cohorts_2015_2026"]
            ],
        },
        "backlog": {
            "byCohort": [
                {
                    "cohort": r["cohort"],
                    "activePermits": int(r["active_permits"]),
                    "sharePct": float(r["share_pct"]),
                }
                for r in bk4["by_application_cohort"]
            ],
            "pre2020StatusTop6": [
                {
                    "status": r["status"].strip(),
                    "count": int(r["count"]),
                    "sharePct": float(r["share_pct"]),
                }
                for r in bk4["pre_2020_status_top10"][:6]
            ],
            "pre2020PermitTypesTop6": [
                {
                    "permitType": r["permit_type"],
                    "count": int(r["count"]),
                    "sharePct": float(r["share_pct"]),
                }
                for r in bk4["pre_2020_permit_types_top10"][:6]
            ],
            "topWards": [
                {
                    "rank": int(w["rank"]),
                    "wardNumber": int(w["ward_number"]),
                    "wardName": w["ward_name"],
                    "activePermits": int(w["active_permits"]),
                    "pre2020ActivePermits": int(w["pre_2020_active_permits"]),
                    "pre2020SharePct": float(w["pre_2020_share_of_ward_pct"]),
                    "medianAgeYears": float(w["median_age_years"]),
                }
                for w in bk4["by_ward_25_model"]
            ],
        },
        "housingPipeline": {
            "primaryMethod": du4["primary_method"],
            "uniqueProjects": int(du4["active_permits"]["unique_projects"]),
            "projectsCreatingUnits": int(du4["active_permits"]["projects_creating_units"]),
            "rawRowSumUnits": int(du4["active_permits"]["raw_row_sum_units_created"]),
            "projectStemDedupUnits": int(du4["active_permits"]["project_stem_dedup_units_created"]),
            "duplicatesRemoved": int(du4["active_permits"]["duplicates_removed_by_project_stem"]),
            "addressFloorUnits": int(du4["active_permits"]["address_level_conservative_floor_units_created"]),
            "geoidFloorUnits": int(du4["active_permits"]["geoid_nonblank_conservative_floor_units_created"]),
            "pre2020Units": int(du4["active_permits"]["project_stem_dedup_units_created_pre_2020"]),
            "post2020Units": int(du4["active_permits"]["project_stem_dedup_units_created_2020_plus"]),
            "pre2020UnitSharePct": float(du4["active_permits"]["pre_2020_unit_share_pct"]),
            "unitsLost": int(du4["active_permits"]["project_stem_dedup_units_lost"]),
            "clearedClosedUnits": int(du4["cleared_since_2017_by_status"]["Closed"]["units_created_project_dedup"]),
        },
        "oldest10ActiveAnonymized": [
            {
                "permitNum": p["permit_num"],
                "applicationDate": p["application_date"],
                "issuedDate": p["issued_date"],
                "ageYears": float(p["age_years"]),
                "status": p["status"],
                "permitType": p["permit_type"],
                "structureType": p["structure_type"],
                "work": p["work"],
                "postalFsa": p["postal_fsa"],
                "wardNumber": int(p["ward_number"]) if p.get("ward_number") is not None else None,
                "wardName": p["ward_name"],
            }
            for p in ep04["oldest_10_active_permits_anonymized"]
        ],
        "caveats": ep04["caveats"],
    }

    # Build top-level source freshness records
    ref_311, mod_311, _ = pkg_freshness(
        "311-service-requests-customer-initiated",
        ep01["sources"]["service_requests_2026"].get("last_modified"),
        ep01["sources"]["service_requests_2026"].get("last_modified"),
    )
    ref_ttc, mod_ttc, _ = pkg_freshness(
        "ttc-bus-delay-data",
        ttc["provenance"]["bus_delays"].get("package_last_refreshed"),
        ttc["provenance"]["bus_delays"].get("last_modified"),
    )
    ref_perm, mod_perm, _ = pkg_freshness(
        "building-permits-active-permits",
        ep04["sources"]["active_permits"].get("package_last_refreshed"),
        ep04["sources"]["active_permits"].get("resource_last_modified"),
    )

    payload: dict[str, Any] = {
        "meta": {
            "title": "@TOtheData Open Data Lab",
            "refreshedAt": refreshed_at,
            "mode": "offline" if offline else "live",
            "ckanPortal": CKAN_PORTAL,
            "openDataPortal": "https://open.toronto.ca/",
            "licence": "Contains information licensed under the Open Government Licence - Toronto.",
            "licenceUrl": "https://open.toronto.ca/open-data-license/",
            "nonAffiliation": "Independent civic data project by @TOtheData. Not affiliated with, endorsed by, or sponsored by the City of Toronto or any City agency.",
            "liveCatalogPackages": live_catalog_packages,
            "auditedCatalogRows": int(catalog["catalog_summary"]["total_rows_analyzed"]),
            "auditedDatasetCount": int(catalog["catalog_summary"]["datasets_downloaded_and_crunched"]),
            "sources": {
                "ckanCatalog": {
                    "status": catalog_meta_status,
                    "label": "City of Toronto Open Data CKAN Catalog",
                    "livePackages": live_catalog_packages,
                    "snapshotPackages": int(catalog["catalog_summary"]["total_ckan_datasets"]),
                    "snapshotDate": catalog["generated_at"],
                },
                "strRegistry": str_source_meta,
                "serviceRequests311": {
                    "status": snapshot_status,
                    "label": "311 Service Requests (Customer Initiated)",
                    "slug": "311-service-requests-customer-initiated",
                    "snapshotWindow": ep01["coverage"]["date_range_label"],
                    "snapshotPulledAt": ep01["pull_timestamp_utc"],
                    "liveLastRefreshed": ref_311,
                    "liveLastModified": mod_311,
                    "rowsAnalyzed": int(cs311["total_requests_2026_ytd"]),
                },
                "ttcDelays": {
                    "status": snapshot_status,
                    "label": "TTC Subway, Streetcar & Bus Delay Feeds",
                    "slugs": [
                        "ttc-subway-delay-data",
                        "ttc-streetcar-delay-data",
                        "ttc-bus-delay-data",
                    ],
                    "snapshotWindow": f"{ttc['coverage']['window_start']} to {ttc['coverage']['window_end']}",
                    "snapshotPulledAt": ttc["pull_timestamp_utc"],
                    "liveLastRefreshed": ref_ttc,
                    "liveLastModified": mod_ttc,
                    "rowsAnalyzed": int(ss["total_logged_rows_all_modes"]),
                },
                "buildingPermits": {
                    "status": snapshot_status,
                    "label": "Building Permits (Active + Cleared)",
                    "slugs": [
                        "building-permits-active-permits",
                        "building-permits-cleared-permits",
                    ],
                    "snapshotPulledAt": ep04["episode"]["generated_at_utc"],
                    "liveLastRefreshed": ref_perm,
                    "liveLastModified": mod_perm,
                    "rowsAnalyzed": int(hm4["total_permit_rows_analyzed"]),
                },
            },
            "coreFreshness": core_freshness,
        },
        "kpis": {
            "liveCatalogPackages": live_catalog_packages,
            "refreshed20252026Count": int(catalog["catalog_summary"]["refreshed_2025_2026_count"]),
            "auditedRows": int(catalog["catalog_summary"]["total_rows_analyzed"]),
            "auditedDatasets": int(catalog["catalog_summary"]["datasets_downloaded_and_crunched"]),
            "ward311GapRatio": float(cs311["highest_to_lowest_per_10k_ratio"]),
            "ward311High": {
                "wardName": cs311["highest_per_10k_ward"]["ward_name"],
                "per10k": float(cs311["highest_per_10k_ward"]["requests_per_10k"]),
            },
            "ward311Low": {
                "wardName": cs311["lowest_per_10k_ward"]["ward_name"],
                "per10k": float(cs311["lowest_per_10k_ward"]["requests_per_10k"]),
            },
            "ttcOperationalDelayDays": float(ss["total_operational_standard_days"]),
            "ttcOperationalIncidents": int(ss["total_operational_standard_incidents"]),
            "ttcLoggedRows": int(ss["total_logged_rows_all_modes"]),
            "strActiveTotal": int(str_section["rowAudit"]["totalActiveRows"]),
            "strDowntownCondoSharePct": float(str_section["downtownVsRest"]["top3ShareOfCityCondosPct"]),
            "strDowntownCitySharePct": float(str_section["downtownVsRest"]["top3ShareOfCityPct"]),
            "strStatus": str_section["status"],
            "zombiePre2020SharePct": float(hm4["active_pre_2020_pct"]),
            "zombiePre2020Count": int(hm4["active_pre_2020_count"]),
            "zombieActiveTotal": int(hm4["active_permits_total"]),
        },
        "catalog": catalog_section,
        "ep01_311": ep01_section,
        "issue01_ttc": ttc_section,
        "ep03_str": str_section,
        "ep04_permits": ep04_section,
    }

    validate_finite(payload)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build docs/data/toronto-lab.json for the @TOtheData Open Data Lab dashboard."
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Read exclusively from findings/*.json without making CKAN network calls.",
    )
    args = parser.parse_args()

    payload = build_dashboard_payload(offline=args.offline)
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    raw_bytes = raw.encode("utf-8")

    if len(raw_bytes) >= MAX_PAYLOAD_BYTES:
        raise RuntimeError(
            f"Generated payload size {len(raw_bytes)} bytes exceeds limit of {MAX_PAYLOAD_BYTES} bytes."
        )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_bytes(raw_bytes)

    k = payload["kpis"]
    print(
        f"[toronto-lab] mode={payload['meta']['mode']} | packages={k['liveCatalogPackages']} | "
        f"str_active={k['strActiveTotal']:,} (top3_condo={k['strDowntownCondoSharePct']}%) | "
        f"size={len(raw_bytes):,} bytes -> {OUT_PATH.relative_to(REPO_ROOT)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
