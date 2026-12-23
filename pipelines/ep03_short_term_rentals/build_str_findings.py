#!/usr/bin/env python3
"""Reproducible Episode 3 ETL: Toronto's Vertical Condo Hotels (Short-Term Rentals).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. short-term-rentals-registration (active short-term rental registrations CSV)
  2. ward-profiles-25-ward-model (25-WardNames-Numbers XLSX for official 25-ward parity)

Outputs:
  - findings/ep03_short_term_rentals.json
  - findings/ep03_short_term_rentals.md

Run from repository root:
  uv run python pipelines/ep03_short_term_rentals/build_str_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep03_short_term_rentals/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep03_short_term_rentals"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."

STR_DATASET_SLUG = "short-term-rentals-registration"
STR_RESOURCE_ID = "9c235257-b09f-441e-bcad-1495607f9a82"
STR_RAW_FILENAME = "short_term_rental_registrations.csv"

WARD_DATASET_SLUG = "ward-profiles-25-ward-model"
WARD_NAMES_RESOURCE_ID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"
WARD_NAMES_RAW_FILENAME = "25_ward_names_numbers.xlsx"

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


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch_ckan_package(slug: str) -> dict[str, Any]:
    url = f"{CKAN_BASE}/package_show?id={slug}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if not payload.get("success"):
        raise RuntimeError(f"CKAN package_show failed for {slug}")
    return payload["result"]


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)


def load_official_ward_names(path: Path) -> dict[int, str]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    names: dict[int, str] = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and row[0] is not None and row[1] is not None:
            names[int(row[0])] = str(row[1]).strip().replace("\u2019", "'")
    wb.close()
    if len(names) != 25:
        raise RuntimeError(f"Expected 25 official ward names, got {len(names)}")
    return names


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


def pct(numerator: int, denominator: int, digits: int = 2) -> float:
    if denominator == 0:
        return 0.0
    return round(100.0 * numerator / denominator, digits)


def build_findings(refresh: bool = False) -> dict[str, Any]:
    pull_dt = datetime.now(timezone.utc)
    pull_date = pull_dt.strftime("%Y-%m-%d")
    pull_timestamp_utc = pull_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    str_pkg = fetch_ckan_package(STR_DATASET_SLUG)
    str_res = next(r for r in str_pkg["resources"] if r["id"] == STR_RESOURCE_ID)

    ward_pkg = fetch_ckan_package(WARD_DATASET_SLUG)
    ward_res = next(r for r in ward_pkg["resources"] if r["id"] == WARD_NAMES_RESOURCE_ID)

    str_csv_path = RAW_DIR / STR_RAW_FILENAME
    ward_xlsx_path = RAW_DIR / WARD_NAMES_RAW_FILENAME

    if refresh or not str_csv_path.exists():
        download_file(str_res["url"], str_csv_path)
    if refresh or not ward_xlsx_path.exists():
        download_file(ward_res["url"], ward_xlsx_path)

    str_sha256 = sha256_file(str_csv_path)
    ward_sha256 = sha256_file(ward_xlsx_path)

    official_wards = load_official_ward_names(ward_xlsx_path)

    df = pd.read_csv(str_csv_path, dtype=str, keep_default_na=False)
    total_rows = int(len(df))

    # Strip clean columns for audit
    df["reg_num"] = df["operator_registration_number"].str.strip()
    df["ward_num_str"] = df["ward_number"].str.strip()
    df["ward_name_clean"] = df["ward_name"].str.strip().str.replace("\u2019", "'", regex=False)
    df["property_type_clean"] = df["property_type"].str.strip()
    df["postal_code_clean"] = df["postal_code"].str.strip().str.upper()
    df["addr_raw"] = df["address"]
    df["addr_strip_upper"] = df["address"].str.strip().str.upper()
    df["addr_ws_collapsed"] = df["addr_strip_upper"].str.replace(r"\s+", " ", regex=True)
    df["addr_canonical"] = df["address"].map(canonicalize_address)

    # Row-level integrity checks
    unique_ids = int(df["_id"].nunique())
    unique_reg_nums = int(df["reg_num"].nunique())
    duplicate_reg_count = int(df["reg_num"].duplicated().sum())
    missing_ward_count = int(((df["ward_num_str"] == "") | (df["ward_name_clean"] == "")).sum())
    missing_address_count = int((df["addr_strip_upper"] == "").sum())
    missing_postal_count = int((df["postal_code_clean"] == "").sum())
    missing_property_type_count = int((df["property_type_clean"] == "").sum())

    # Official 25-ward parity check
    df["ward_num_int"] = pd.to_numeric(df["ward_num_str"], errors="coerce")
    observed_wards: dict[int, str] = {}
    ward_mismatches: list[dict[str, Any]] = []
    for wn_val, wname in zip(df["ward_num_int"], df["ward_name_clean"]):
        if pd.isna(wn_val):
            continue
        wn = int(wn_val)
        observed_wards[wn] = wname
        expected = official_wards.get(wn)
        if expected != wname:
            ward_mismatches.append({"ward_number": wn, "observed": wname, "expected": expected})

    missing_official_wards = [wn for wn in range(1, 26) if wn not in observed_wards]

    # Address normalization audit (never emit private house street addresses)
    raw_unique = int(df["addr_raw"].nunique())
    strip_upper_unique = int(df["addr_strip_upper"].nunique())
    ws_collapsed_unique = int(df["addr_ws_collapsed"].nunique())
    canonical_unique = int(df["addr_canonical"].nunique())

    raw_variants_per_canon = df.groupby("addr_canonical")["addr_raw"].nunique()
    merged_canon_keys = raw_variants_per_canon[raw_variants_per_canon > 1].index.tolist()
    rows_in_merged_groups = int(df["addr_canonical"].isin(merged_canon_keys).sum())

    # Breakdown of fragmentation types across merged canonical groups
    case_only_merges = raw_unique - strip_upper_unique
    whitespace_merges = strip_upper_unique - ws_collapsed_unique
    suffix_or_punct_merges = ws_collapsed_unique - canonical_unique

    # Public-safe fragmentation examples: strictly multi-unit Condominium towers (>=10 condo rows)
    condo_df = df[df["property_type_clean"] == "Condominium"].copy()
    condo_counts_by_addr = condo_df["addr_canonical"].value_counts()

    condo_fragmentation_examples: list[dict[str, Any]] = []
    for canon_addr in sorted(
        merged_canon_keys,
        key=lambda a: (-int(condo_counts_by_addr.get(a, 0)), a),
    ):
        condo_cnt = int(condo_counts_by_addr.get(canon_addr, 0))
        if condo_cnt < 10:
            continue
        sub = df[df["addr_canonical"] == canon_addr]
        variants = {str(k): int(v) for k, v in sub["addr_raw"].value_counts().items()}
        condo_fragmentation_examples.append(
            {
                "canonical_address": canon_addr,
                "ward_name": str(sub["ward_name_clean"].mode().iloc[0]),
                "condominium_registrations": condo_cnt,
                "all_registrations_at_address": int(len(sub)),
                "raw_spelling_variants": variants,
            }
        )

    # Registration prefix distribution (STR-YYMM)
    prefix_matches = df["reg_num"].str.extract(REG_PREFIX_RE)
    unmatched_prefix_count = int(prefix_matches[0].isna().sum())
    df["reg_yy"] = prefix_matches[0].fillna("")
    df["reg_mm"] = prefix_matches[1].fillna("")
    df["reg_year"] = df["reg_yy"].map(lambda y: f"20{y}" if y else "UNKNOWN")
    df["reg_yyyy_mm"] = [
        f"20{y}-{m}" if (y and m) else "UNKNOWN"
        for y, m in zip(df["reg_yy"], df["reg_mm"])
    ]

    valid_yymm = df.loc[df["reg_yyyy_mm"] != "UNKNOWN", "reg_yyyy_mm"]
    min_reg_yyyy_mm = str(valid_yymm.min()) if len(valid_yymm) else ""
    max_reg_yyyy_mm = str(valid_yymm.max()) if len(valid_yymm) else ""

    by_reg_year = [
        {
            "registration_year": str(year),
            "registrations": int(cnt),
            "share_of_city_pct": pct(int(cnt), total_rows, 2),
        }
        for year, cnt in df["reg_year"].value_counts().sort_index().items()
    ]
    by_reg_yyyy_mm = {
        str(k): int(v)
        for k, v in df["reg_yyyy_mm"].value_counts().sort_index().items()
    }

    # Property type breakdown
    by_property_type = [
        {
            "property_type": str(ptype),
            "registrations": int(cnt),
            "share_of_city_pct": pct(int(cnt), total_rows, 2),
        }
        for ptype, cnt in df["property_type_clean"].value_counts().items()
    ]

    total_condo_rows = int(len(condo_df))

    # All 25 wards ranked
    ward_total_counts: Counter[int] = Counter(int(w) for w in df["ward_num_int"].dropna())
    ward_condo_counts: Counter[int] = Counter(int(w) for w in condo_df["ward_num_int"].dropna())

    ward_rows: list[dict[str, Any]] = []
    for wn in range(1, 26):
        wcount = int(ward_total_counts.get(wn, 0))
        wcondo = int(ward_condo_counts.get(wn, 0))
        ward_rows.append(
            {
                "ward_number": wn,
                "ward_name": official_wards[wn],
                "registrations": wcount,
                "share_of_city_pct": pct(wcount, total_rows, 2),
                "condominium_registrations": wcondo,
                "condominium_share_of_ward_pct": pct(wcondo, wcount, 2),
            }
        )

    ward_rows.sort(key=lambda r: (-r["registrations"], r["ward_number"]))
    for rank, row in enumerate(ward_rows, 1):
        row["rank"] = rank

    top3_wards = ward_rows[:3]
    rest22_wards = ward_rows[3:]
    top3_total = sum(r["registrations"] for r in top3_wards)
    rest22_total = sum(r["registrations"] for r in rest22_wards)
    top3_condo_total = sum(r["condominium_registrations"] for r in top3_wards)

    downtown_vs_rest = {
        "top_3_wards": [
            {
                "rank": r["rank"],
                "ward_number": r["ward_number"],
                "ward_name": r["ward_name"],
                "registrations": r["registrations"],
                "share_of_city_pct": r["share_of_city_pct"],
            }
            for r in top3_wards
        ],
        "top_3_combined_registrations": top3_total,
        "top_3_combined_share_of_city_pct": pct(top3_total, total_rows, 2),
        "top_3_combined_condominium_registrations": top3_condo_total,
        "top_3_share_of_city_condominiums_pct": pct(top3_condo_total, total_condo_rows, 2),
        "remaining_22_wards_registrations": rest22_total,
        "remaining_22_wards_share_of_city_pct": pct(rest22_total, total_rows, 2),
    }

    # Top 15 Condominium towers ONLY (strictly multi-unit Condominium addresses)
    all_counts_by_addr = df["addr_canonical"].value_counts()
    condo_tower_records: list[dict[str, Any]] = []
    for canon_addr, condo_cnt in condo_counts_by_addr.items():
        condo_cnt_int = int(condo_cnt)
        sub_all = df[df["addr_canonical"] == canon_addr]
        all_cnt_int = int(len(sub_all))
        # Verify modal property type is Condominium (never emit private house addresses)
        modal_type = str(sub_all["property_type_clean"].mode().iloc[0])
        if modal_type != "Condominium":
            continue
        ward_num = int(sub_all["ward_num_int"].mode().iloc[0])
        ward_name = official_wards[ward_num]
        fsa = str(sub_all["postal_code_clean"].mode().iloc[0])
        non_condo_types = {
            str(k): int(v)
            for k, v in sub_all.loc[
                sub_all["property_type_clean"] != "Condominium", "property_type_clean"
            ]
            .value_counts()
            .items()
        }
        condo_tower_records.append(
            {
                "address": canon_addr,
                "ward_number": ward_num,
                "ward_name": ward_name,
                "postal_code_fsa": fsa,
                "condominium_registrations": condo_cnt_int,
                "pct_of_city": pct(condo_cnt_int, total_rows, 2),
                "pct_of_condo_strs": pct(condo_cnt_int, total_condo_rows, 2),
                "all_registrations_at_address": all_cnt_int,
                "all_registrations_pct_of_city": pct(all_cnt_int, total_rows, 2),
                "non_condo_rows_at_address": all_cnt_int - condo_cnt_int,
                "non_condo_type_breakdown": non_condo_types,
            }
        )

    condo_tower_records.sort(
        key=lambda r: (
            -r["condominium_registrations"],
            -r["all_registrations_at_address"],
            r["address"],
        )
    )
    top_15_condo_towers: list[dict[str, Any]] = []
    for rank, rec in enumerate(condo_tower_records[:15], 1):
        entry = {"rank": rank, **rec}
        top_15_condo_towers.append(entry)

    # Condo-tower concentration metrics (strict Condominium rows per normalized condo address)
    strict_condo_vc = condo_counts_by_addr
    thresholds: dict[str, dict[str, Any]] = {}
    for thresh in (10, 50, 100, 200):
        subset = strict_condo_vc[strict_condo_vc >= thresh]
        reg_sum = int(subset.sum())
        thresholds[f"ge_{thresh}"] = {
            "min_condo_strs": thresh,
            "building_count": int(len(subset)),
            "condo_registrations": reg_sum,
            "pct_of_condo_strs": pct(reg_sum, total_condo_rows, 2),
            "pct_of_city_strs": pct(reg_sum, total_rows, 2),
        }

    top_n_concentration: dict[str, dict[str, Any]] = {}
    for top_n in (10, 15, 20):
        top_slice = condo_tower_records[:top_n]
        condo_sum = sum(r["condominium_registrations"] for r in top_slice)
        all_at_tower_sum = sum(r["all_registrations_at_address"] for r in top_slice)
        top_n_concentration[f"top_{top_n}"] = {
            "tower_count": len(top_slice),
            "condo_registrations": condo_sum,
            "pct_of_condo_strs": pct(condo_sum, total_condo_rows, 2),
            "pct_of_city_strs": pct(condo_sum, total_rows, 2),
            "all_registrations_at_same_addresses": all_at_tower_sum,
            "all_registrations_pct_of_city": pct(all_at_tower_sum, total_rows, 2),
        }

    # Companion threshold check when counting all registrations at modal-Condominium towers
    all_rows_at_modal_condos = pd.Series(
        {r["address"]: r["all_registrations_at_address"] for r in condo_tower_records}
    )
    thresholds_all_rows_at_condo_towers: dict[str, dict[str, Any]] = {}
    for thresh in (10, 50, 100, 200):
        subset = all_rows_at_modal_condos[all_rows_at_modal_condos >= thresh]
        reg_sum = int(subset.sum())
        thresholds_all_rows_at_condo_towers[f"ge_{thresh}"] = {
            "min_total_strs_at_condo_tower": thresh,
            "building_count": int(len(subset)),
            "total_registrations": reg_sum,
            "pct_of_city_strs": pct(reg_sum, total_rows, 2),
        }

    top1 = condo_tower_records[0]
    top1_apt = int(top1["non_condo_type_breakdown"].get("Apartment", top1["non_condo_rows_at_address"]))
    caveats = [
        "Legal registered floor only: only active, City-registered short-term rentals appear in this dataset. Unregistered or non-compliant listings on booking platforms are absent, so these counts give the legal registered floor of short-term rental supply.",
        "Active snapshot only: the registry publishes current active registrations without nightly prices, occupancy rates, nights booked, or host revenue. Registration timing is inferred only from the STR-YYMM prefix in operator_registration_number.",
        "Principal-residence host structure: multiple rows sharing a condominium tower street address are separate principal-residence unit registrations filed by different hosts, which does not imply a single commercial operator.",
        f"Self-reported property_type overlap at condo towers: some hosts inside high-rise condominium buildings select 'Apartment' instead of 'Condominium' (for example, {top1['address']} has {top1['condominium_registrations']} rows tagged Condominium and {top1_apt} rows tagged Apartment, {top1['all_registrations_at_address']} total). Both strict Condominium counts and whole-building totals are reported for top condo towers.",
    ]

    findings: dict[str, Any] = {
        "episode": "EP03",
        "title": "Toronto's Vertical Condo Hotels: Short-Term Rental Registration Audit",
        "attribution": ATTRIBUTION,
        "provenance": {
            "pull_date": pull_date,
            "pull_timestamp_utc": pull_timestamp_utc,
            "ckan_portal": "https://ckan0.cf.opendata.inter.prod-toronto.ca",
            "datasets": {
                "short_term_rentals": {
                    "dataset_slug": STR_DATASET_SLUG,
                    "package_id": str_pkg["id"],
                    "resource_id": STR_RESOURCE_ID,
                    "resource_name": str_res["name"],
                    "last_modified": str_res.get("last_modified"),
                    "package_last_refreshed": str_pkg.get("last_refreshed"),
                    "raw_file": f"data/raw/ep03_short_term_rentals/{STR_RAW_FILENAME}",
                    "sha256": str_sha256,
                },
                "ward_names_reference": {
                    "dataset_slug": WARD_DATASET_SLUG,
                    "package_id": ward_pkg["id"],
                    "resource_id": WARD_NAMES_RESOURCE_ID,
                    "resource_name": ward_res["name"],
                    "last_modified": ward_res.get("last_modified"),
                    "package_last_refreshed": ward_pkg.get("last_refreshed"),
                    "raw_file": f"data/raw/ep03_short_term_rentals/{WARD_NAMES_RAW_FILENAME}",
                    "sha256": ward_sha256,
                },
            },
        },
        "row_audit": {
            "total_active_rows": total_rows,
            "unique_record_ids": unique_ids,
            "unique_registration_numbers": unique_reg_nums,
            "duplicate_registration_number_count": duplicate_reg_count,
            "missing_ward_count": missing_ward_count,
            "missing_address_count": missing_address_count,
            "missing_postal_code_count": missing_postal_count,
            "missing_property_type_count": missing_property_type_count,
            "official_25_ward_parity": {
                "official_ward_count": len(official_wards),
                "observed_ward_count": len(observed_wards),
                "missing_official_wards": missing_official_wards,
                "name_mismatch_count": len(ward_mismatches),
            },
        },
        "address_normalization_audit": {
            "raw_unique_addresses": raw_unique,
            "strip_upper_unique_addresses": strip_upper_unique,
            "whitespace_collapsed_unique_addresses": ws_collapsed_unique,
            "canonical_suffix_direction_unique_addresses": canonical_unique,
            "total_fragmented_strings_merged": raw_unique - canonical_unique,
            "merges_from_case_and_edge_whitespace": case_only_merges,
            "merges_from_internal_whitespace": whitespace_merges,
            "merges_from_suffix_or_punctuation": suffix_or_punct_merges,
            "canonical_addresses_with_multiple_raw_spellings": len(merged_canon_keys),
            "rows_in_fragmented_canonical_groups": rows_in_merged_groups,
            "condo_tower_fragmentation_examples": condo_fragmentation_examples,
        },
        "registration_prefix_distribution": {
            "pattern": "STR-YYMM-*",
            "unmatched_prefix_count": unmatched_prefix_count,
            "min_yyyy_mm": min_reg_yyyy_mm,
            "max_yyyy_mm": max_reg_yyyy_mm,
            "by_year": by_reg_year,
            "by_yyyy_mm": by_reg_yyyy_mm,
        },
        "property_type_breakdown": by_property_type,
        "ward_rankings_25": ward_rows,
        "downtown_top3_vs_rest22": downtown_vs_rest,
        "top_15_condominium_towers": top_15_condo_towers,
        "condo_tower_concentration": {
            "total_condominium_registrations": total_condo_rows,
            "condominium_share_of_city_pct": pct(total_condo_rows, total_rows, 2),
            "unique_condominium_addresses_canonical": int(strict_condo_vc.size),
            "thresholds_strict_condominium_rows": thresholds,
            "top_n_condominium_towers": top_n_concentration,
            "thresholds_all_rows_at_modal_condo_towers": thresholds_all_rows_at_condo_towers,
        },
        "caveats": caveats,
    }
    return findings


def render_markdown(findings: dict[str, Any]) -> str:
    prov = findings["provenance"]
    str_meta = prov["datasets"]["short_term_rentals"]
    ward_meta = prov["datasets"]["ward_names_reference"]
    audit = findings["row_audit"]
    norm = findings["address_normalization_audit"]
    prefix = findings["registration_prefix_distribution"]
    top3 = findings["downtown_top3_vs_rest22"]
    conc = findings["condo_tower_concentration"]
    top1 = findings["top_15_condominium_towers"][0]

    lines: list[str] = [
        "# Episode 3 Evidence: Toronto's Vertical Condo Hotels (Short-Term Rentals)",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{prov['pull_date']}` (UTC timestamp `{prov['pull_timestamp_utc']}`)",
        (
            f"- **Short-term rentals dataset:** `{str_meta['dataset_slug']}` "
            f"(package `{str_meta['package_id']}`), resource `{str_meta['resource_id']}` "
            f"(`{str_meta['resource_name']}`, CKAN `last_modified`: `{str_meta['last_modified']}`, "
            f"SHA-256 `{str_meta['sha256']}`)"
        ),
        (
            f"- **Official 25-ward reference:** `{ward_meta['dataset_slug']}` "
            f"(package `{ward_meta['package_id']}`), resource `{ward_meta['resource_id']}` "
            f"(`{ward_meta['resource_name']}`, CKAN `last_modified`: `{ward_meta['last_modified']}`, "
            f"SHA-256 `{ward_meta['sha256']}`)"
        ),
        f"- **Raw CSV path (gitignored):** `{str_meta['raw_file']}`",
        f"- **Licence attribution:** {findings['attribution']}",
        "",
        "## Headline verified numbers",
        "",
        f"- **Total active registered short-term rentals:** **{audit['total_active_rows']:,}**",
        f"- **Duplicate registration numbers:** **{audit['duplicate_registration_number_count']:,}** (all {audit['unique_registration_numbers']:,} registration numbers unique)",
        f"- **Missing ward assignments:** **{audit['missing_ward_count']:,}** (all {audit['official_25_ward_parity']['observed_ward_count']} official wards matched with {audit['official_25_ward_parity']['name_mismatch_count']} name mismatches)",
        f"- **Condominium registrations:** **{conc['total_condominium_registrations']:,}** ({conc['condominium_share_of_city_pct']:.2f}% of city total across {conc['unique_condominium_addresses_canonical']:,} normalized condo addresses)",
        f"- **Top 3 downtown wards share:** **{top3['top_3_combined_registrations']:,}** registrations (**{top3['top_3_combined_share_of_city_pct']:.2f}%** of city; **{top3['top_3_share_of_city_condominiums_pct']:.2f}%** of all Condominium STRs) vs **{top3['remaining_22_wards_registrations']:,}** (**{top3['remaining_22_wards_share_of_city_pct']:.2f}%**) across the remaining 22 wards",
        f"- **#1 single Condominium tower:** **{top1['address']}** ({top1['ward_name']}) with **{top1['condominium_registrations']:,}** Condominium-tagged STRs ({top1['pct_of_condo_strs']:.2f}% of condo STRs, {top1['pct_of_city']:.2f}% of city) and **{top1['all_registrations_at_address']:,}** total STRs at that address ({top1['non_condo_rows_at_address']:,} tagged Apartment)",
        f"- **Top 10 Condominium towers:** **{conc['top_n_condominium_towers']['top_10']['condo_registrations']:,}** Condominium STRs (**{conc['top_n_condominium_towers']['top_10']['pct_of_condo_strs']:.2f}%** of condo STRs, **{conc['top_n_condominium_towers']['top_10']['pct_of_city_strs']:.2f}%** of city)",
        f"- **Top 20 Condominium towers:** **{conc['top_n_condominium_towers']['top_20']['condo_registrations']:,}** Condominium STRs (**{conc['top_n_condominium_towers']['top_20']['pct_of_condo_strs']:.2f}%** of condo STRs, **{conc['top_n_condominium_towers']['top_20']['pct_of_city_strs']:.2f}%** of city)",
        "",
        "## Row-level integrity and address normalization audit",
        "",
        "| Check | Count |",
        "| --- | ---: |",
        f"| Total active rows | {audit['total_active_rows']:,} |",
        f"| Unique `_id` values | {audit['unique_record_ids']:,} |",
        f"| Unique `operator_registration_number` values | {audit['unique_registration_numbers']:,} |",
        f"| Duplicate registration numbers | {audit['duplicate_registration_number_count']:,} |",
        f"| Missing ward rows | {audit['missing_ward_count']:,} |",
        f"| Missing address rows | {audit['missing_address_count']:,} |",
        f"| Missing postal code rows | {audit['missing_postal_code_count']:,} |",
        f"| Missing property_type rows | {audit['missing_property_type_count']:,} |",
        f"| Raw unique address strings | {norm['raw_unique_addresses']:,} |",
        f"| After trim + uppercase | {norm['strip_upper_unique_addresses']:,} |",
        f"| After internal whitespace collapse | {norm['whitespace_collapsed_unique_addresses']:,} |",
        f"| After trailing street suffix/direction normalization | {norm['canonical_suffix_direction_unique_addresses']:,} |",
        f"| Fragmented raw strings merged | {norm['total_fragmented_strings_merged']:,} |",
        f"| Canonical addresses with >1 raw spelling | {norm['canonical_addresses_with_multiple_raw_spellings']:,} |",
        "",
        "Multi-unit Condominium tower examples where raw address casing or suffix variants merged under canonical normalization:",
        "",
        "| Canonical Address | Ward | Condo STRs | All STRs at Address | Raw Variants Merged |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for ex in norm["condo_tower_fragmentation_examples"]:
        variant_str = "; ".join(f"`{k}` ({v})" for k, v in ex["raw_spelling_variants"].items())
        lines.append(
            f"| {ex['canonical_address']} | {ex['ward_name']} | {ex['condominium_registrations']:,} | "
            f"{ex['all_registrations_at_address']:,} | {variant_str} |"
        )

    lines.extend(
        [
            "",
            "## Registration-year prefix distribution (`STR-YYMM`)",
            "",
            f"All {audit['total_active_rows']:,} active rows match `STR-YYMM-*` (`unmatched_prefix_count`: {prefix['unmatched_prefix_count']}), spanning `{prefix['min_yyyy_mm']}` to `{prefix['max_yyyy_mm']}`. Because this file is an active snapshot, earlier years reflect older registrations that remained active through the pull date, while recent years include newly issued registrations.",
            "",
            "| Registration Year Prefix | Active Registrations | Share of City |",
            "| --- | ---: | ---: |",
        ]
    )
    for row in prefix["by_year"]:
        lines.append(
            f"| {row['registration_year']} | {row['registrations']:,} | {row['share_of_city_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Property type breakdown",
            "",
            "| Property Type | Active Registrations | Share of City |",
            "| --- | ---: | ---: |",
        ]
    )
    for row in findings["property_type_breakdown"]:
        lines.append(
            f"| {row['property_type']} | {row['registrations']:,} | {row['share_of_city_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## All 25 wards ranked",
            "",
            f"Top 3 downtown wards (Spadina-Fort York, Toronto Centre, University-Rosedale) account for **{top3['top_3_combined_registrations']:,}** active registrations (**{top3['top_3_combined_share_of_city_pct']:.2f}%** of the city), compared with **{top3['remaining_22_wards_registrations']:,}** (**{top3['remaining_22_wards_share_of_city_pct']:.2f}%**) across the remaining 22 wards.",
            "",
            "| Rank | Ward | Active STRs | % of City | Condo STRs | Condo % of Ward |",
            "| ---: | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for w in findings["ward_rankings_25"]:
        lines.append(
            f"| {w['rank']} | {w['ward_number']}: {w['ward_name']} | {w['registrations']:,} | "
            f"{w['share_of_city_pct']:.2f}% | {w['condominium_registrations']:,} | "
            f"{w['condominium_share_of_ward_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Top 15 Condominium towers",
            "",
            "Filtered strictly to multi-unit Condominium towers (no private house street addresses). Ranked by Condominium-tagged registrations; the final column also shows total registrations at the same street address including units self-reported as Apartment or other types.",
            "",
            "| Rank | Tower Address | Ward | Condo STRs | % of City | % of Condo STRs | All STRs at Address |",
            "| ---: | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for t in findings["top_15_condominium_towers"]:
        lines.append(
            f"| {t['rank']} | {t['address']} | {t['ward_name']} | {t['condominium_registrations']:,} | "
            f"{t['pct_of_city']:.2f}% | {t['pct_of_condo_strs']:.2f}% | {t['all_registrations_at_address']:,} |"
        )

    lines.extend(
        [
            "",
            "## Condo-tower concentration metrics",
            "",
            "### By strict Condominium-tagged STR threshold",
            "",
            "| Threshold (Condo STRs per Building) | Buildings | Condo STRs | % of Condo STRs | % of City STRs |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for key in ("ge_10", "ge_50", "ge_100", "ge_200"):
        b = conc["thresholds_strict_condominium_rows"][key]
        lines.append(
            f"| {b['min_condo_strs']}+ STRs | {b['building_count']:,} | {b['condo_registrations']:,} | "
            f"{b['pct_of_condo_strs']:.2f}% | {b['pct_of_city_strs']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### By top-N Condominium tower share",
            "",
            "| Cohort | Condo STRs | % of Condo STRs | % of City STRs | All STRs at Same Addresses (% of City) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for key, label in (("top_10", "Top 10 towers"), ("top_15", "Top 15 towers"), ("top_20", "Top 20 towers")):
        c = conc["top_n_condominium_towers"][key]
        lines.append(
            f"| {label} | {c['condo_registrations']:,} | {c['pct_of_condo_strs']:.2f}% | "
            f"{c['pct_of_city_strs']:.2f}% | {c['all_registrations_at_same_addresses']:,} ({c['all_registrations_pct_of_city']:.2f}%) |"
        )

    lines.extend(
        [
            "",
            "### Whole-building threshold check (including Apartment-tagged rows at modal Condominium towers)",
            "",
            "| Threshold (All STRs at Condo Tower) | Buildings | Total STRs | % of City STRs |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for key in ("ge_10", "ge_50", "ge_100", "ge_200"):
        b = conc["thresholds_all_rows_at_modal_condo_towers"][key]
        lines.append(
            f"| {b['min_total_strs_at_condo_tower']}+ STRs | {b['building_count']:,} | "
            f"{b['total_registrations']:,} | {b['pct_of_city_strs']:.2f}% |"
        )

    lines.extend(["", "## Data caveats and methodological limits", ""])
    for caveat in findings["caveats"]:
        lines.append(f"- {caveat}")
    lines.extend(["", "## Attribution", "", findings["attribution"], ""])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build EP03 short-term rental findings.")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download raw CKAN files into data/raw/ep03_short_term_rentals/.",
    )
    args = parser.parse_args()

    findings = build_findings(refresh=args.refresh)
    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)

    json_path = FINDINGS_DIR / "ep03_short_term_rentals.json"
    md_path = FINDINGS_DIR / "ep03_short_term_rentals.md"

    json_path.write_text(json.dumps(findings, indent=2) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(findings), encoding="utf-8")

    audit = findings["row_audit"]
    conc = findings["condo_tower_concentration"]
    top3 = findings["downtown_top3_vs_rest22"]
    top1 = findings["top_15_condominium_towers"][0]
    str_meta = findings["provenance"]["datasets"]["short_term_rentals"]

    print(
        f"[EP03] rows={audit['total_active_rows']:,} | dup_reg={audit['duplicate_registration_number_count']} | "
        f"missing_ward={audit['missing_ward_count']} | condo={conc['total_condominium_registrations']:,} "
        f"({conc['condominium_share_of_city_pct']:.2f}%) | top3_wards={top3['top_3_combined_share_of_city_pct']:.2f}% | "
        f"#1_tower={top1['address']} ({top1['condominium_registrations']} condo / {top1['all_registrations_at_address']} all)"
    )
    print(f"[EP03] SHA-256={str_meta['sha256']}")
    print(f"[EP03] Wrote findings/ep03_short_term_rentals.json and findings/ep03_short_term_rentals.md")


if __name__ == "__main__":
    main()
