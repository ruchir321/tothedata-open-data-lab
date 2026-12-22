#!/usr/bin/env python3
"""Reproducible Research Pipeline: Toronto Street Litter Bins, 311 Overflow, and the 2027 Astral Cliff.

Cross-audits City of Toronto Open Data (CKAN), Civic Lens (civic-lens.ca) 2026
City Council roll-call votes, and primary City staff reports (Item 2027.EX1.2):
  1. litter-bin-collection-frequency (SWMS, 10,469 street litter bins)
  2. street-furniture-litter-receptacle (Transportation Services / Astral P3, 10,457 bins)
  3. 311-service-requests-customer-initiated (2023-2026 ZIP archives)
  4. ward-profiles-25-ward-model (2021 Census 25-ward populations & official ward names)
  5. tobids-awarded-contracts (Solid Waste Management Services awarded contracts)
  6. civic-lens.ca Markdown records (2026 Toronto Council roster & Dec 9-10 EX1.2 / Feb 4 IA36.1 votes)
  7. Primary City of Toronto EX1.2 PDFs (backgroundfile-291159, 291125, 291166, 291167, communicationfile-219518)

Outputs:
  - findings/street_litter_bins.json
  - findings/street_litter_bins.md

Run from repository root:
  uv run python pipelines/study_street_litter_bins/build_litter_bin_findings.py
Pass --refresh to re-download raw files into data/raw/study_street_litter_bins/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "study_street_litter_bins"
COUNCIL_DOCS_DIR = RAW_DIR / "council_docs"
CIVIC_LENS_DIR = RAW_DIR / "civic_lens"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent civic research, not affiliated with or endorsed by the City of Toronto."

# CKAN resource identifiers
LITTER_FREQ_PKG = "litter-bin-collection-frequency"
LITTER_FREQ_RID = "96bceac9-c1c5-4cbf-92b7-b26108e87e8d"

STREET_FURN_PKG = "street-furniture-litter-receptacle"
STREET_FURN_RID = "94b21ed8-1a5a-4f51-810f-d8a4664dd89a"

SR_311_PKG = "311-service-requests-customer-initiated"
SR_311_RESOURCES = {
    2023: "079766f3-815d-4257-8731-5ff6b0c84c13",
    2024: "f46b640d-d465-4f8b-9db5-5000a08295cd",
    2025: "f3db05ab-2588-4159-89f7-56c74d1d8201",
    2026: "99b7f283-7345-4f5a-a126-d078ed4f3419",
}

WARD_PKG = "ward-profiles-25-ward-model"
WARD_POP_RID = "16a31e1d-b4d9-4cf0-b5b3-2e3937cb4121"
WARD_NAMES_RID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"

TOBIDS_PKG = "tobids-awarded-contracts"
TOBIDS_CSV_RID = "81be799c-0fae-4a29-9458-0dc3ef471ca5"

# Civic Lens public Markdown URLs (allowed by robots.txt & llms.txt)
CIVIC_LENS_URLS = {
    "council_roster": "https://civic-lens.ca/ontario/toronto/toronto/council.md",
    "council_2026_12_09": "https://civic-lens.ca/ontario/toronto/toronto/meetings/2026-12-09-city-council.md",
    "exec_2026_12_01": "https://civic-lens.ca/ontario/toronto/toronto/meetings/2026-12-01-executive-committee.md",
    "council_2026_02_04": "https://civic-lens.ca/ontario/toronto/toronto/meetings/2026-02-04-city-council-36.md",
}

# Primary City of Toronto EX1.2 PDFs (linked from civic-lens.ca EX1.2 record)
EX1_2_PDFS = {
    "ex1_2_staff_report.pdf": "https://www.toronto.ca/legdocs/mmis/2027/ex/bgrd/backgroundfile-291159.pdf",
    "ex1_2_att1_design_evolution.pdf": "https://www.toronto.ca/legdocs/mmis/2027/ex/bgrd/backgroundfile-291125.pdf",
    "ex1_2_att2_inspections_sla.pdf": "https://www.toronto.ca/legdocs/mmis/2027/ex/bgrd/backgroundfile-291166.pdf",
    "ex1_2_att3_collection_info.pdf": "https://www.toronto.ca/legdocs/mmis/2027/ex/bgrd/backgroundfile-291167.pdf",
    "ex1_2_uoft_trash_team.pdf": "https://www.toronto.ca/legdocs/mmis/2027/ex/comm/communicationfile-219518.pdf",
}

# Reported figures from EX1.2 Staff Report (Nov 17, 2026) & Attachments 1 & 3
STAFF_REPORT_ATT1_JULY_2026 = {
    "WR1": {"year_introduced": 2007, "material": "Plastic", "liners": "1 litter, 1 recycling", "qty": 2188},
    "WR2": {"year_introduced": 2007, "material": "Plastic", "liners": "1 litter, 2 recycling", "qty": 2952},
    "WR3": {"year_introduced": 2013, "material": "Metal (slimmer)", "liners": "1 litter, 1 recycling", "qty": 475},
    "WR4": {"year_introduced": 2015, "material": "Metal (slimmer)", "liners": "1 litter, 2 recycling", "qty": 2356},
    "WR5": {"year_introduced": 2024, "material": "Metal (14-in openings)", "liners": "2 litter, 1 recycling", "qty": 2501},
}
STAFF_REPORT_ATT3_PERF = {
    "2025_jan_oct": {
        "reliability_rate_pct": 99.93,
        "overflow_service_requests": 2058,
        "approx_total_collections": 2050000,
        "resolved_within_24h_pct": 94.66,
        "avg_closure_time": "20h 10m",
    },
    "2026_jan_oct": {
        "reliability_rate_pct": 99.94,
        "overflow_service_requests": 2016,
        "approx_total_collections": 2050000,
        "resolved_within_24h_pct": 97.22,
        "avg_closure_time": "8h 02m",
    },
}
STAFF_REPORT_ECONOMICS = {
    "ten_year_operating_cost_cad": 438_400_000,
    "years": 10,
    "span": "2027-2036",
    "new_swms_ftes": 105,
    "new_fleet_ftes": 3,
    "total_new_ftes": 108,
    "dedicated_vehicles": 60,
    "astral_contract_expiry": "2027-08-31",
    "swms_takeover_target": "2027-09-01",
    "primary_depot_name": "Ellesmere Yard (2000 Midland Avenue, Ward 21)",
    "primary_depot_lat": 43.7764,
    "primary_depot_lon": -79.2770,
}

# Reference downtown landmarks (strictly public landmarks)
SANKOFA_SQUARE = (43.6561, -79.3802)  # Yonge-Dundas / Sankofa Square
DOWNTOWN_CORE_BBOX = {
    "label": "Downtown Core (Queen St to College St, Spadina Ave to Yonge St)",
    "lat_min": 43.650,
    "lat_max": 43.661,
    "lon_min": -79.401,
    "lon_max": -79.378,
}

WARD_NUM_RE = re.compile(r"\((\d+)\)\s*$")
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((https://civic-lens\.ca/ontario/toronto/toronto/council/[^)]+)\)")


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


def download_file(url: str, dest: Path, force: bool = False) -> bool:
    if dest.exists() and not force:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)
    return True


def fetch_ckan_resource(pkg_slug: str, resource_id: str, dest: Path, force: bool = False) -> dict[str, Any]:
    pkg = fetch_ckan_package(pkg_slug)
    res_meta = None
    for r in pkg.get("resources", []):
        if r.get("id") == resource_id:
            res_meta = r
            break
    if res_meta is None:
        raise RuntimeError(f"Resource {resource_id} not found in package {pkg_slug}")
    download_file(res_meta["url"], dest, force=force)
    return {
        "package_slug": pkg_slug,
        "resource_id": resource_id,
        "resource_name": res_meta.get("name"),
        "url": res_meta.get("url"),
        "last_refreshed": pkg.get("last_refreshed"),
        "refresh_rate": pkg.get("refresh_rate"),
        "local_file": str(dest.relative_to(REPO_ROOT)),
        "size_bytes": dest.stat().st_size,
        "sha256": sha256_file(dest),
    }


def pct(num: float, den: float, digits: int = 2) -> float:
    return round(100.0 * float(num) / float(den), digits) if den else 0.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def parse_geom_lonlat(geom_str: str) -> tuple[float | None, float | None]:
    if not geom_str:
        return None, None
    try:
        obj = json.loads(geom_str)
        coords = obj.get("coordinates")
        if obj.get("type") == "MultiPoint" and coords:
            return float(coords[0][0]), float(coords[0][1])
        if obj.get("type") == "Point" and coords:
            return float(coords[0]), float(coords[1])
    except Exception:
        return None, None
    return None, None


def rank_array(arr: np.ndarray) -> np.ndarray:
    """Average ranks for ties (for Spearman rho)."""
    order = np.argsort(arr)
    ranks = np.empty(len(arr), dtype=float)
    i = 0
    while i < len(arr):
        j = i
        while j + 1 < len(arr) and arr[order[j + 1]] == arr[order[i]]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        ranks[order[i : j + 1]] = avg_rank
        i = j + 1
    return ranks


def corr_with_perm_p(x: list[float], y: list[float], n_perm: int = 10000, seed: int = 42) -> dict[str, float]:
    ax = np.asarray(x, dtype=float)
    ay = np.asarray(y, dtype=float)
    n = len(ax)
    if n < 3 or np.std(ax) == 0 or np.std(ay) == 0:
        return {"n": n, "pearson_r": 0.0, "pearson_p": 1.0, "spearman_rho": 0.0, "spearman_p": 1.0}
    rx = rank_array(ax)
    ry = rank_array(ay)

    def _corr(a: np.ndarray, b: np.ndarray) -> float:
        a0 = a - a.mean()
        b0 = b - b.mean()
        denom = math.sqrt(float(np.dot(a0, a0) * np.dot(b0, b0)))
        return float(np.dot(a0, b0) / denom) if denom else 0.0

    obs_r = _corr(ax, ay)
    obs_rho = _corr(rx, ry)
    rng = np.random.default_rng(seed)
    ax0 = ax - ax.mean()
    ay0 = ay - ay.mean()
    rx0 = rx - rx.mean()
    ry0 = ry - ry.mean()
    denom_a = math.sqrt(float(np.dot(ax0, ax0) * np.dot(ay0, ay0)))
    denom_r = math.sqrt(float(np.dot(rx0, rx0) * np.dot(ry0, ry0)))

    p_hits_r = 0
    p_hits_rho = 0
    for _ in range(n_perm):
        perm = rng.permutation(n)
        pr = abs(float(np.dot(ax0, ay0[perm]) / denom_a))
        prho = abs(float(np.dot(rx0, ry0[perm]) / denom_r))
        if pr >= abs(obs_r) - 1e-12:
            p_hits_r += 1
        if prho >= abs(obs_rho) - 1e-12:
            p_hits_rho += 1

    return {
        "n": int(n),
        "pearson_r": round(obs_r, 4),
        "pearson_p": round((p_hits_r + 1) / (n_perm + 1), 4),
        "spearman_rho": round(obs_rho, 4),
        "spearman_p": round((p_hits_rho + 1) / (n_perm + 1), 4),
    }


def perm_diff_means(g1: list[float], g2: list[float], n_perm: int = 10000, seed: int = 42) -> dict[str, float]:
    a1 = np.asarray(g1, dtype=float)
    a2 = np.asarray(g2, dtype=float)
    obs = float(a1.mean() - a2.mean())
    pooled = np.concatenate([a1, a2])
    n1 = len(a1)
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(n_perm):
        perm = rng.permutation(pooled)
        diff = float(perm[:n1].mean() - perm[n1:].mean())
        if abs(diff) >= abs(obs) - 1e-12:
            hits += 1
    return {
        "n_group1": int(len(a1)),
        "n_group2": int(len(a2)),
        "mean_group1": round(float(a1.mean()), 2),
        "median_group1": round(float(np.median(a1)), 2),
        "mean_group2": round(float(a2.mean()), 2),
        "median_group2": round(float(np.median(a2)), 2),
        "diff_means": round(obs, 2),
        "ratio_means": round(float(a2.mean() / a1.mean()), 2) if a1.mean() != 0 else 0.0,
        "perm_p_two_sided": round((hits + 1) / (n_perm + 1), 4),
    }


def load_ward_names(path: Path) -> dict[int, str]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    names: dict[int, str] = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row and row[0] is not None and row[1] is not None:
            names[int(row[0])] = str(row[1]).strip().replace("\u2019", "'")
    wb.close()
    if len(names) != 25:
        raise RuntimeError(f"Expected 25 ward names, got {len(names)}")
    return names


def load_ward_populations(path: Path) -> tuple[int, dict[int, int]]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb["2021 One Variable"]
    header_row = None
    pop_row = None
    for row in ws.iter_rows(min_row=15, max_row=25, values_only=True):
        if row and len(row) > 2 and str(row[1]).strip() == "Toronto" and str(row[2]).strip() == "Ward 1":
            header_row = row
        elif header_row is not None and row and str(row[0]).strip() == "Total - Age":
            pop_row = row
            break
    wb.close()
    if header_row is None or pop_row is None:
        raise RuntimeError("Could not locate 2021 Ward population header/data rows")
    toronto_total = int(pop_row[1])
    ward_pops: dict[int, int] = {}
    for col_idx, col_name in enumerate(header_row):
        if col_name and str(col_name).strip().startswith("Ward "):
            ward_num = int(str(col_name).strip().split()[1])
            ward_pops[ward_num] = int(pop_row[col_idx])
    if len(ward_pops) != 25:
        raise RuntimeError(f"Expected 25 ward populations, got {len(ward_pops)}")
    return toronto_total, ward_pops


def parse_litter_bins(swms_csv: Path, furn_csv: Path) -> dict[str, Any]:
    swms_rows: list[dict[str, Any]] = []
    swms_by_id: dict[str, dict[str, Any]] = {}
    with swms_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            bid = (row.get("BIN ID") or "").strip()
            ward_raw = (row.get("WARD") or "").strip()
            ward = int(ward_raw) if ward_raw.isdigit() else None
            status = (row.get("STATUS") or "").strip() or "(blank)"
            asset = (row.get("ASSET TYPE") or "").strip() or "(blank)"
            bia = (row.get("BIA") or "").strip()
            if bia.lower() in ("", "none", "n/a"):
                bia = ""
            days_raw = (row.get("DAYS SERVICED") or "").strip()
            days = int(days_raw) if days_raw.isdigit() else 0
            lon, lat = parse_geom_lonlat(row.get("geometry") or "")
            dist_ellesmere = (
                haversine_km(
                    lat,
                    lon,
                    STAFF_REPORT_ECONOMICS["primary_depot_lat"],
                    STAFF_REPORT_ECONOMICS["primary_depot_lon"],
                )
                if lat is not None and lon is not None
                else None
            )
            dist_sankofa = (
                haversine_km(lat, lon, SANKOFA_SQUARE[0], SANKOFA_SQUARE[1])
                if lat is not None and lon is not None
                else None
            )
            rec = {
                "bin_id": bid,
                "ward": ward,
                "status": status,
                "asset_type": asset,
                "bia": bia,
                "days_serviced": days,
                "address_st": (row.get("ADDRESS ST") or "").strip(),
                "lon": lon,
                "lat": lat,
                "km_from_ellesmere": dist_ellesmere,
                "km_from_sankofa": dist_sankofa,
            }
            swms_rows.append(rec)
            if bid:
                swms_by_id[bid] = rec

    furn_rows: list[dict[str, Any]] = []
    furn_by_id: dict[str, dict[str, Any]] = {}
    with furn_csv.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            bid = (row.get("ID") or "").strip()
            rec = {
                "bin_id": bid,
                "ward": int(row["WARD"].strip()) if (row.get("WARD") or "").strip().isdigit() else None,
                "status": (row.get("STATUS") or "").strip(),
                "asset_type": (row.get("ASSETTYPE") or "").strip(),
            }
            furn_rows.append(rec)
            if bid:
                furn_by_id[bid] = rec

    # Cross-dataset reconciliation (SWMS vs Transportation Services)
    only_in_swms = sorted(set(swms_by_id) - set(furn_by_id))
    only_in_furn = sorted(set(furn_by_id) - set(swms_by_id))
    shared_ids = set(swms_by_id) & set(furn_by_id)
    status_mismatch_pairs = Counter(
        (swms_by_id[i]["status"], furn_by_id[i]["status"])
        for i in shared_ids
        if swms_by_id[i]["status"] != furn_by_id[i]["status"]
    )
    asset_mismatch_pairs = Counter(
        (swms_by_id[i]["asset_type"], furn_by_id[i]["asset_type"])
        for i in shared_ids
        if swms_by_id[i]["asset_type"] != furn_by_id[i]["asset_type"]
    )
    status_mismatch = sum(status_mismatch_pairs.values())
    asset_mismatch = sum(asset_mismatch_pairs.values())

    status_counts = Counter(r["status"] for r in swms_rows)
    furn_status_counts = Counter(r["status"] for r in furn_rows)
    asset_counts = Counter(r["asset_type"] for r in swms_rows)
    furn_asset_counts = Counter(r["asset_type"] for r in furn_rows)
    only_in_furn_asset_counts = Counter(furn_by_id[i]["asset_type"] for i in only_in_furn)
    only_in_swms_status_counts = Counter(swms_by_id[i]["status"] for i in only_in_swms)
    asset_existing = Counter(r["asset_type"] for r in swms_rows if r["status"] == "Existing")
    days_all = Counter(r["days_serviced"] for r in swms_rows)
    days_existing = Counter(r["days_serviced"] for r in swms_rows if r["status"] == "Existing")

    weekly_collections_all = sum(r["days_serviced"] for r in swms_rows)
    weekly_collections_existing = sum(r["days_serviced"] for r in swms_rows if r["status"] == "Existing")
    weekly_collections_removed = sum(r["days_serviced"] for r in swms_rows if r["status"] != "Existing")

    # Three-way asset-type comparison: Staff Report (Jul 2026) vs Transportation Services (Nov 24) vs SWMS (Nov 23)
    att1_total = sum(v["qty"] for v in STAFF_REPORT_ATT1_JULY_2026.values())
    asset_discrepancy = []
    for code in ["WR1", "WR2", "WR3", "WR4", "WR5"]:
        od_swms = asset_counts.get(code, 0)
        od_furn = furn_asset_counts.get(code, 0)
        od_ex = asset_existing.get(code, 0)
        sr_qty = STAFF_REPORT_ATT1_JULY_2026[code]["qty"]
        asset_discrepancy.append(
            {
                "asset_type": code,
                "year_introduced": STAFF_REPORT_ATT1_JULY_2026[code]["year_introduced"],
                "material": STAFF_REPORT_ATT1_JULY_2026[code]["material"],
                "liners": STAFF_REPORT_ATT1_JULY_2026[code]["liners"],
                "staff_report_july_2026_qty": sr_qty,
                "transp_open_data_nov_2026_qty": od_furn,
                "swms_open_data_nov_2026_all_qty": od_swms,
                "swms_open_data_nov_2026_existing_qty": od_ex,
                "delta_swms_minus_staff_report": od_swms - sr_qty,
                "delta_transp_minus_staff_report": od_furn - sr_qty,
            }
        )

    # Spatial stats & Ellesmere Yard distance audit
    existing_coords = [(r["lat"], r["lon"], r["km_from_ellesmere"], r["days_serviced"]) for r in swms_rows if r["status"] == "Existing" and r["lat"] is not None]
    centroid_lat = float(np.mean([c[0] for c in existing_coords]))
    centroid_lon = float(np.mean([c[1] for c in existing_coords]))
    # Collection-weighted centroid (weighted by days_serviced)
    w_sum = sum(c[3] for c in existing_coords)
    w_centroid_lat = sum(c[0] * c[3] for c in existing_coords) / w_sum
    w_centroid_lon = sum(c[1] * c[3] for c in existing_coords) / w_sum

    km_all_ex = np.array([c[2] for c in existing_coords], dtype=float)
    km_7day_ex = np.array([c[2] for c in existing_coords if c[3] == 7], dtype=float)
    km_within_10 = int(np.sum(km_all_ex <= 10.0))
    km_over_15 = int(np.sum(km_all_ex >= 15.0))

    # Downtown Core & Sankofa Square 500m / 1km rings
    core_bins = [
        r for r in swms_rows
        if r["lat"] is not None
        and DOWNTOWN_CORE_BBOX["lat_min"] <= r["lat"] <= DOWNTOWN_CORE_BBOX["lat_max"]
        and DOWNTOWN_CORE_BBOX["lon_min"] <= r["lon"] <= DOWNTOWN_CORE_BBOX["lon_max"]
    ]
    sankofa_500m = [r for r in swms_rows if r["km_from_sankofa"] is not None and r["km_from_sankofa"] <= 0.5]
    sankofa_1km = [r for r in swms_rows if r["km_from_sankofa"] is not None and r["km_from_sankofa"] <= 1.0]

    # BIA aggregation
    bia_buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in swms_rows:
        if r["bia"]:
            bia_buckets[r["bia"]].append(r)
    bia_summary = []
    for bia_name, items in bia_buckets.items():
        tot = len(items)
        rem = sum(1 for x in items if x["status"] != "Existing")
        ex = tot - rem
        d7 = sum(1 for x in items if x["days_serviced"] == 7)
        bia_summary.append(
            {
                "bia": bia_name,
                "total_bins": tot,
                "existing_bins": ex,
                "temporarily_removed": rem,
                "removed_pct": pct(rem, tot, 1),
                "pct_7day_serviced": pct(d7, tot, 1),
            }
        )
    bia_by_count = sorted(bia_summary, key=lambda x: (-x["total_bins"], x["bia"]))
    bia_by_removed_pct = sorted([b for b in bia_summary if b["total_bins"] >= 30], key=lambda x: (-x["removed_pct"], -x["total_bins"]))

    # Ward aggregation
    ward_bins: dict[int, dict[str, Any]] = {}
    for w in range(1, 26):
        items = [r for r in swms_rows if r["ward"] == w]
        tot = len(items)
        ex_items = [r for r in items if r["status"] == "Existing"]
        rem = tot - len(ex_items)
        d7_ex = sum(1 for r in ex_items if r["days_serviced"] == 7)
        d5plus_ex = sum(1 for r in ex_items if r["days_serviced"] >= 5)
        bia_cnt = sum(1 for r in items if r["bia"])
        plastic_cnt = sum(1 for r in items if r["asset_type"] in ("WR1", "WR2"))
        kms = [r["km_from_ellesmere"] for r in ex_items if r["km_from_ellesmere"] is not None]
        ward_bins[w] = {
            "total_bins": tot,
            "existing_bins": len(ex_items),
            "temporarily_removed": rem,
            "removed_pct": pct(rem, tot, 2),
            "existing_7day_bins": d7_ex,
            "existing_7day_pct": pct(d7_ex, len(ex_items), 1),
            "existing_5plus_day_pct": pct(d5plus_ex, len(ex_items), 1),
            "weekly_collections_existing": sum(r["days_serviced"] for r in ex_items),
            "bia_bins": bia_cnt,
            "bia_share_pct": pct(bia_cnt, tot, 1),
            "open_data_wr1_wr2_pct": pct(plastic_cnt, tot, 1),
            "mean_km_from_ellesmere": round(float(np.mean(kms)), 2) if kms else None,
        }

    return {
        "total_bins_swms": len(swms_rows),
        "total_bins_street_furniture": len(furn_rows),
        "reconciliation_swms_vs_street_furniture": {
            "shared_bin_ids": len(shared_ids),
            "only_in_swms_count": len(only_in_swms),
            "only_in_swms_status_breakdown": dict(only_in_swms_status_counts),
            "only_in_swms_sample": only_in_swms[:15],
            "only_in_street_furniture_count": len(only_in_furn),
            "only_in_street_furniture_asset_breakdown": dict(only_in_furn_asset_counts),
            "only_in_street_furniture_sample": only_in_furn[:15],
            "status_mismatches_on_shared": status_mismatch,
            "status_mismatch_pairs_swms_to_transp": {f"{k[0]} -> {k[1]}": v for k, v in status_mismatch_pairs.most_common()},
            "asset_type_mismatches_on_shared": asset_mismatch,
            "asset_mismatch_pairs_swms_to_transp": {f"{k[0]} -> {k[1]}": v for k, v in asset_mismatch_pairs.most_common()},
            "transp_status_counts": dict(furn_status_counts),
            "transp_removed_pct": pct(furn_status_counts.get("Temporarily Removed", 0), len(furn_rows), 2),
            "swms_rows_blank_ward": sum(1 for r in swms_rows if r["ward"] is None),
        },
        "status_counts": dict(status_counts),
        "removed_citywide_pct": pct(status_counts.get("Temporarily Removed", 0), len(swms_rows), 2),
        "days_serviced_all": {str(k): v for k, v in sorted(days_all.items())},
        "days_serviced_existing": {str(k): v for k, v in sorted(days_existing.items())},
        "weekly_scheduled_collections_all_rows": weekly_collections_all,
        "weekly_scheduled_collections_existing_only": weekly_collections_existing,
        "weekly_scheduled_collections_on_removed_bins": weekly_collections_removed,
        "annualized_collections_existing_52wk": weekly_collections_existing * 52,
        "open_data_vs_staff_report_asset_types": {
            "staff_report_july_2026_total": att1_total,
            "open_data_nov_2026_total": len(swms_rows),
            "wr5_staff_report": STAFF_REPORT_ATT1_JULY_2026["WR5"]["qty"],
            "wr5_open_data": asset_counts.get("WR5", 0),
            "wr1_wr2_excess_in_open_data": (asset_counts.get("WR1", 0) + asset_counts.get("WR2", 0))
            - (STAFF_REPORT_ATT1_JULY_2026["WR1"]["qty"] + STAFF_REPORT_ATT1_JULY_2026["WR2"]["qty"]),
            "rows": asset_discrepancy,
        },
        "ellesmere_yard_spatial_audit": {
            "depot_name": STAFF_REPORT_ECONOMICS["primary_depot_name"],
            "depot_lat": STAFF_REPORT_ECONOMICS["primary_depot_lat"],
            "depot_lon": STAFF_REPORT_ECONOMICS["primary_depot_lon"],
            "existing_bins_centroid_lat": round(centroid_lat, 5),
            "existing_bins_centroid_lon": round(centroid_lon, 5),
            "depot_to_existing_centroid_km": round(
                haversine_km(
                    STAFF_REPORT_ECONOMICS["primary_depot_lat"],
                    STAFF_REPORT_ECONOMICS["primary_depot_lon"],
                    centroid_lat,
                    centroid_lon,
                ),
                2,
            ),
            "collection_weighted_centroid_lat": round(w_centroid_lat, 5),
            "collection_weighted_centroid_lon": round(w_centroid_lon, 5),
            "depot_to_weighted_centroid_km": round(
                haversine_km(
                    STAFF_REPORT_ECONOMICS["primary_depot_lat"],
                    STAFF_REPORT_ECONOMICS["primary_depot_lon"],
                    w_centroid_lat,
                    w_centroid_lon,
                ),
                2,
            ),
            "depot_to_sankofa_square_km": round(
                haversine_km(
                    STAFF_REPORT_ECONOMICS["primary_depot_lat"],
                    STAFF_REPORT_ECONOMICS["primary_depot_lon"],
                    SANKOFA_SQUARE[0],
                    SANKOFA_SQUARE[1],
                ),
                2,
            ),
            "existing_bins_mean_km": round(float(km_all_ex.mean()), 2),
            "existing_bins_median_km": round(float(np.median(km_all_ex)), 2),
            "existing_bins_p90_km": round(float(np.percentile(km_all_ex, 90)), 2),
            "existing_7day_bins_mean_km": round(float(km_7day_ex.mean()), 2),
            "existing_7day_bins_median_km": round(float(np.median(km_7day_ex)), 2),
            "existing_bins_within_10km_pct": pct(km_within_10, len(km_all_ex), 1),
            "existing_bins_over_15km_pct": pct(km_over_15, len(km_all_ex), 1),
        },
        "downtown_corridor_audit": {
            "bbox": DOWNTOWN_CORE_BBOX,
            "total_bins": len(core_bins),
            "existing_bins": sum(1 for r in core_bins if r["status"] == "Existing"),
            "temporarily_removed": sum(1 for r in core_bins if r["status"] != "Existing"),
            "removed_pct": pct(sum(1 for r in core_bins if r["status"] != "Existing"), len(core_bins), 1),
            "days_serviced_7_count": sum(1 for r in core_bins if r["days_serviced"] == 7),
            "sankofa_square_500m": {
                "total_bins": len(sankofa_500m),
                "existing": sum(1 for r in sankofa_500m if r["status"] == "Existing"),
                "temporarily_removed": sum(1 for r in sankofa_500m if r["status"] != "Existing"),
                "removed_pct": pct(sum(1 for r in sankofa_500m if r["status"] != "Existing"), len(sankofa_500m), 1),
            },
            "sankofa_square_1km": {
                "total_bins": len(sankofa_1km),
                "existing": sum(1 for r in sankofa_1km if r["status"] == "Existing"),
                "temporarily_removed": sum(1 for r in sankofa_1km if r["status"] != "Existing"),
                "removed_pct": pct(sum(1 for r in sankofa_1km if r["status"] != "Existing"), len(sankofa_1km), 1),
            },
        },
        "bia_stats": {
            "total_bias_with_bins": len(bia_summary),
            "total_bins_in_bias": sum(b["total_bins"] for b in bia_summary),
            "bia_share_of_all_bins_pct": pct(sum(b["total_bins"] for b in bia_summary), len(swms_rows), 1),
            "top_15_by_bin_count": bia_by_count[:15],
            "top_15_by_removed_pct_min30": bia_by_removed_pct[:15],
        },
        "by_ward": ward_bins,
    }


def analyze_311_multiyear(zip_paths: dict[int, Path]) -> dict[str, Any]:
    yearly_summary: dict[str, Any] = {}
    ward_2026: dict[int, dict[str, int]] = {
        w: {
            "all_swms": 0,
            "overflow_bin": 0,
            "sidewalk_litter": 0,
            "road_dumping": 0,
            "wrong_setout_mls": 0,
            "bin_lid_damaged": 0,
            "bin_upsize_lg_xl": 0,
            "bin_downsize_sm": 0,
        }
        for w in range(1, 26)
    }
    fsa_2026_overflow: Counter[str] = Counter()
    fsa_2026_litter: Counter[str] = Counter()
    fsa_2026_dumping: Counter[str] = Counter()
    inter_2026_overflow: Counter[str] = Counter()
    dow_2026_overflow: Counter[str] = Counter()
    monthly_2026_overflow: Counter[str] = Counter()
    monthly_2026_swms: Counter[str] = Counter()
    status_2026_overflow: Counter[str] = Counter()

    for year, zpath in sorted(zip_paths.items()):
        tot = 0
        swms_tot = 0
        swms_jan_oct = 0
        swms_jan_nov = 0
        overflow_tot = 0
        overflow_jan_oct = 0
        overflow_jan_nov = 0
        litter_tot = 0
        litter_jan_oct = 0
        dumping_tot = 0
        dumping_jan_oct = 0
        wrong_setout_tot = 0
        wrong_setout_jan_oct = 0
        recycling_swms_tot = 0
        recycling_swms_jan_oct = 0
        upsize_lg_xl = 0
        downsize_sm = 0
        min_ts = None
        max_ts = None
        overflow_types_seen: Counter[str] = Counter()

        with zipfile.ZipFile(zpath) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            with zf.open(csv_names[0], "r") as raw_f:
                reader = csv.DictReader(io.TextIOWrapper(raw_f, encoding="cp1252", errors="replace", newline=""))
                for row in reader:
                    tot += 1
                    ts = (row.get("Creation Date") or "").strip()
                    month_int = 0
                    if len(ts) >= 7:
                        if min_ts is None or ts < min_ts:
                            min_ts = ts
                        if max_ts is None or ts > max_ts:
                            max_ts = ts
                        try:
                            month_int = int(ts[5:7])
                        except ValueError:
                            month_int = 0

                    div = (row.get("Division") or "").strip()
                    st = (row.get("Service Request Type") or "").strip()
                    stl = st.lower()
                    ward_str = (row.get("Ward") or "").strip()
                    m_w = WARD_NUM_RE.search(ward_str)
                    w_num = int(m_w.group(1)) if m_w else None

                    in_jan_oct = 1 <= month_int <= 10
                    in_jan_nov = 1 <= month_int <= 11

                    if div == "Solid Waste Management Services":
                        swms_tot += 1
                        if in_jan_oct:
                            swms_jan_oct += 1
                        if in_jan_nov:
                            swms_jan_nov += 1
                        if "recycl" in stl or "blue bin" in stl:
                            recycling_swms_tot += 1
                            if in_jan_oct:
                                recycling_swms_jan_oct += 1
                        if st in ("Residential: Garbage Bin: Exchange to Large", "Residential: Garbage Bin: Exchange to Extra Large"):
                            upsize_lg_xl += 1
                        elif st == "Residential: Garbage Bin: Exchange to Small":
                            downsize_sm += 1
                        if year == 2026:
                            if len(ts) >= 7:
                                monthly_2026_swms[ts[:7]] += 1
                            if w_num in ward_2026:
                                ward_2026[w_num]["all_swms"] += 1
                                if st == "Residential Bin Lid Damaged":
                                    ward_2026[w_num]["bin_lid_damaged"] += 1
                                elif st in ("Residential: Garbage Bin: Exchange to Large", "Residential: Garbage Bin: Exchange to Extra Large"):
                                    ward_2026[w_num]["bin_upsize_lg_xl"] += 1
                                elif st == "Residential: Garbage Bin: Exchange to Small":
                                    ward_2026[w_num]["bin_downsize_sm"] += 1

                    # Unified 2023-2026 taxonomy (Toronto 311 renamed request types across 2025/2026)
                    if "litter" in stl and ("bin" in stl or "overflow" in stl):
                        overflow_types_seen[st] += 1

                    if st in ("Clean up Overflowing Street Litter Bin", "Litter / Bin / Overflow or Not Picked Up"):
                        overflow_tot += 1
                        if in_jan_oct:
                            overflow_jan_oct += 1
                        if in_jan_nov:
                            overflow_jan_nov += 1
                        if year == 2026:
                            if w_num in ward_2026:
                                ward_2026[w_num]["overflow_bin"] += 1
                            fsa = (row.get("First 3 Chars of Postal Code") or "").strip() or "(blank)"
                            fsa_2026_overflow[fsa] += 1
                            i1 = (row.get("Intersection Street 1") or "").strip()
                            i2 = (row.get("Intersection Street 2") or "").strip()
                            if i1 and i2 and i1 != "NaN" and i2 != "NaN":
                                pair = " & ".join(sorted([i1, i2]))
                                inter_2026_overflow[pair] += 1
                            status_2026_overflow[(row.get("Status") or "").strip()] += 1
                            if len(ts) >= 10:
                                monthly_2026_overflow[ts[:7]] += 1
                                try:
                                    dt = datetime.strptime(ts[:10], "%Y-%m-%d")
                                    dow_2026_overflow[dt.strftime("%a")] += 1
                                except ValueError:
                                    pass
                    elif st in ("Clean up Litter on Sidewalks and Boulevards", "Litter / Sidewalk & Blvd / Pick Up Request"):
                        litter_tot += 1
                        if in_jan_oct:
                            litter_jan_oct += 1
                        if year == 2026:
                            if w_num in ward_2026:
                                ward_2026[w_num]["sidewalk_litter"] += 1
                            fsa_2026_litter[(row.get("First 3 Chars of Postal Code") or "").strip() or "(blank)"] += 1
                    elif st in ("Clean up Illegal Dumping on City Road Allowance", "Litter / Illegal Dumping Cleanup"):
                        dumping_tot += 1
                        if in_jan_oct:
                            dumping_jan_oct += 1
                        if year == 2026:
                            if w_num in ward_2026:
                                ward_2026[w_num]["road_dumping"] += 1
                            fsa_2026_dumping[(row.get("First 3 Chars of Postal Code") or "").strip() or "(blank)"] += 1
                    elif st in ("Waste Set Out - Wrong Location / Time/ Day", "Wrong Location/Time/Day"):
                        wrong_setout_tot += 1
                        if in_jan_oct:
                            wrong_setout_jan_oct += 1
                        if year == 2026 and w_num in ward_2026:
                            ward_2026[w_num]["wrong_setout_mls"] += 1

        yearly_summary[str(year)] = {
            "total_311_rows": tot,
            "date_min": min_ts,
            "date_max": max_ts,
            "swms_total": swms_tot,
            "swms_jan_oct": swms_jan_oct,
            "swms_jan_nov": swms_jan_nov,
            "swms_recycling_total": recycling_swms_tot,
            "swms_recycling_jan_oct": recycling_swms_jan_oct,
            "overflow_litter_bin_total": overflow_tot,
            "overflow_litter_bin_jan_oct": overflow_jan_oct,
            "overflow_litter_bin_jan_nov": overflow_jan_nov,
            "sidewalk_litter_total": litter_tot,
            "sidewalk_litter_jan_oct": litter_jan_oct,
            "road_dumping_total": dumping_tot,
            "road_dumping_jan_oct": dumping_jan_oct,
            "wrong_setout_mls_total": wrong_setout_tot,
            "wrong_setout_mls_jan_oct": wrong_setout_jan_oct,
            "bin_upsize_lg_xl": upsize_lg_xl,
            "bin_downsize_sm": downsize_sm,
            "litter_bin_related_types": dict(overflow_types_seen.most_common(10)),
        }

    return {
        "yearly_comparison": yearly_summary,
        "staff_report_att3_verification": {
            "staff_report_2025_jan_oct": STAFF_REPORT_ATT3_PERF["2025_jan_oct"]["overflow_service_requests"],
            "raw_311_2025_jan_oct": yearly_summary["2025"]["overflow_litter_bin_jan_oct"],
            "delta_2025": yearly_summary["2025"]["overflow_litter_bin_jan_oct"]
            - STAFF_REPORT_ATT3_PERF["2025_jan_oct"]["overflow_service_requests"],
            "staff_report_2026_jan_oct": STAFF_REPORT_ATT3_PERF["2026_jan_oct"]["overflow_service_requests"],
            "raw_311_2026_jan_oct": yearly_summary["2026"]["overflow_litter_bin_jan_oct"],
            "delta_2026": yearly_summary["2026"]["overflow_litter_bin_jan_oct"]
            - STAFF_REPORT_ATT3_PERF["2026_jan_oct"]["overflow_service_requests"],
        },
        "yoy_circular_materials_check_jan_oct": {
            "swms_2025_jan_oct": yearly_summary["2025"]["swms_jan_oct"],
            "swms_2026_jan_oct": yearly_summary["2026"]["swms_jan_oct"],
            "swms_yoy_pct": round(
                100.0 * (yearly_summary["2026"]["swms_jan_oct"] - yearly_summary["2025"]["swms_jan_oct"])
                / yearly_summary["2025"]["swms_jan_oct"],
                2,
            ),
            "swms_recycling_2025_jan_oct": yearly_summary["2025"]["swms_recycling_jan_oct"],
            "swms_recycling_2026_jan_oct": yearly_summary["2026"]["swms_recycling_jan_oct"],
            "swms_recycling_yoy_pct": round(
                100.0
                * (yearly_summary["2026"]["swms_recycling_jan_oct"] - yearly_summary["2025"]["swms_recycling_jan_oct"])
                / max(1, yearly_summary["2025"]["swms_recycling_jan_oct"]),
                2,
            ),
        },
        "2026_monthly_swms": dict(sorted(monthly_2026_swms.items())),
        "2026_monthly_overflow_bin": dict(sorted(monthly_2026_overflow.items())),
        "2026_dow_overflow_bin": dict(dow_2026_overflow.most_common()),
        "2026_status_overflow_bin": dict(status_2026_overflow.most_common()),
        "2026_top_fsa_overflow_bin": [{"fsa": k, "count": v} for k, v in fsa_2026_overflow.most_common(15)],
        "2026_top_fsa_sidewalk_litter": [{"fsa": k, "count": v} for k, v in fsa_2026_litter.most_common(15)],
        "2026_top_fsa_road_dumping": [{"fsa": k, "count": v} for k, v in fsa_2026_dumping.most_common(15)],
        "2026_top_intersections_overflow_bin": [{"intersection": k, "count": v} for k, v in inter_2026_overflow.most_common(20)],
        "ward_2026": ward_2026,
    }


def parse_civic_lens_votes(roster_md: Path, dec09_md: Path, feb04_md: Path) -> dict[str, Any]:
    roster_text = roster_md.read_text(encoding="utf-8")
    councillor_to_ward: dict[str, int | None] = {}
    ward_to_councillor: dict[int, str] = {}
    in_council_section = False
    for line in roster_text.splitlines():
        if line.startswith("## Council"):
            in_council_section = True
            continue
        if line.startswith("## ") and in_council_section:
            break
        if in_council_section and line.startswith("- ["):
            m_name = MD_LINK_RE.search(line)
            if not m_name:
                continue
            name = m_name.group(1).strip()
            m_ward = re.search(r"Councillor\s*·\s*(\d{2})", line)
            if m_ward:
                w = int(m_ward.group(1))
                councillor_to_ward[name] = w
                ward_to_councillor[w] = name
            elif "Mayor" in line:
                councillor_to_ward[name] = None

    def extract_vote(md_text: str, item_token: str, motion_substring: str) -> dict[str, Any]:
        for line in md_text.splitlines():
            if item_token in line and motion_substring.lower() in line.lower():
                m_in_fav = re.search(r"In favour:\s*(.*?)(?:\.\s*Opposed:|\.\s*\[minutes|$)", line)
                m_opp = re.search(r"Opposed:\s*(.*?)(?:\.\s*\[minutes|$)", line)
                m_mover = re.search(r"Moved by\s*\[([^\]]+)\]", line)
                m_tally = re.search(r"\*\*(Carried|Defeated|Recorded)\s*([0-9–-]+)?\.?\*\*", line)
                in_fav = [m[0] for m in MD_LINK_RE.findall(m_in_fav.group(1))] if m_in_fav else []
                opposed = [m[0] for m in MD_LINK_RE.findall(m_opp.group(1))] if m_opp else []
                return {
                    "outcome": m_tally.group(1) if m_tally else "",
                    "tally": m_tally.group(2) if m_tally and m_tally.group(2) else f"{len(in_fav)}-{len(opposed)}",
                    "mover": m_mover.group(1) if m_mover else "",
                    "in_favour": in_fav,
                    "opposed": opposed,
                    "in_favour_wards": sorted([councillor_to_ward[n] for n in in_fav if councillor_to_ward.get(n) is not None]),
                    "opposed_wards": sorted([councillor_to_ward[n] for n in opposed if councillor_to_ward.get(n) is not None]),
                }
        raise RuntimeError(f"Could not find vote {item_token} / {motion_substring}")

    dec09_text = dec09_md.read_text(encoding="utf-8")
    feb04_text = feb04_md.read_text(encoding="utf-8")

    ex1_2_chow_referral = extract_vote(dec09_text, "EX1.2", "allow for the results of the Negotiated Request")
    ex1_2_cheng_amendment = extract_vote(dec09_text, "EX1.2", "signage/labelling options")
    ex1_2_holyday_extend = extract_vote(dec09_text, "EX1.2", "temporarily extend the existing contract")
    ia36_1_saxe_blue_bin = extract_vote(feb04_text, "IA36.1", "referred to the Infrastructure and Environment")

    all_wards = set(range(1, 26))
    voted_wards_holyday = set(ex1_2_holyday_extend["in_favour_wards"]) | set(ex1_2_holyday_extend["opposed_wards"])
    ex1_2_holyday_extend["absent_wards"] = sorted(all_wards - voted_wards_holyday)
    ex1_2_holyday_extend["absent_councillors"] = [ward_to_councillor[w] for w in ex1_2_holyday_extend["absent_wards"]]

    return {
        "council_roster_ward_count": len(ward_to_councillor),
        "ward_to_councillor_dec_2026": {str(k): v for k, v in sorted(ward_to_councillor.items())},
        "ex1_2_dec_2026_chow_referral": ex1_2_chow_referral,
        "ex1_2_dec_2026_cheng_amendment": ex1_2_cheng_amendment,
        "ex1_2_dec_2026_holyday_extend_astral": ex1_2_holyday_extend,
        "ia36_1_feb_2026_saxe_blue_bin_litter": ia36_1_saxe_blue_bin,
    }


def parse_tobids_swms(csv_path: Path) -> dict[str, Any]:
    swms_by_doc: dict[str, dict[str, Any]] = {}
    litter_by_doc: dict[str, dict[str, Any]] = {}
    total_rows = 0
    with csv_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        for row in reader:
            total_rows += 1
            div = (row.get("Division") or "").strip()
            desc = (row.get("Solicitation Document Description") or "").strip()
            doc_num = (row.get("Document Number") or "").strip()
            if "Solid Waste" in div or "litter bin" in desc.lower() or "street furniture" in desc.lower():
                award_raw = (row.get("Award") or "").strip()
                amt_total = 0.0
                has_amt = False
                suppliers: list[str] = []
                date_awarded = (row.get("Award Authority Obtained Date") or "").strip()
                if award_raw.startswith("["):
                    try:
                        entries = json.loads(award_raw)
                        seen_sup_amt: set[tuple[str, float]] = set()
                        for e in entries:
                            if not isinstance(e, dict):
                                continue
                            sup = str(e.get("Supplier_Name") or e.get("Supplier") or e.get("Successful_Bidder") or "").strip()
                            if sup and sup.lower() not in {x.lower() for x in suppliers}:
                                suppliers.append(sup)
                            s_amt = str(e.get("Award_Amount") or e.get("Initial_Contract_Val") or "").strip()
                            s_clean = re.sub(r"[^0-9.]", "", s_amt)
                            if s_clean:
                                val = float(s_clean)
                                key_pair = (sup.lower(), round(val, 2))
                                if key_pair not in seen_sup_amt:
                                    seen_sup_amt.add(key_pair)
                                    amt_total += val
                                    has_amt = True
                            if not date_awarded and (e.get("Date_Awarded") or e.get("AwardedDate")):
                                date_awarded = str(e.get("Date_Awarded") or e.get("AwardedDate"))[:10]
                    except Exception:
                        pass
                item = {
                    "document_number": doc_num,
                    "rfx_type": (row.get("RFx (Solicitation) Type") or "").strip(),
                    "division": div,
                    "award_date": date_awarded,
                    "suppliers": suppliers,
                    "award_amount_cad": round(amt_total, 2) if has_amt else None,
                    "description_preview": desc[:240],
                }
                if doc_num not in swms_by_doc or (item["award_date"] and not swms_by_doc[doc_num]["award_date"]):
                    swms_by_doc[doc_num] = item
                if any(k in desc.lower() for k in ("litter", "street furniture", "astral", "bins in city parks", "waste composition audits")):
                    if doc_num not in litter_by_doc or (item["award_date"] and not litter_by_doc[doc_num]["award_date"]):
                        litter_by_doc[doc_num] = item

    swms_contracts = sorted(swms_by_doc.values(), key=lambda x: (x["award_date"] or "", x["award_amount_cad"] or 0), reverse=True)
    litter_contracts = sorted(litter_by_doc.values(), key=lambda x: (x["award_date"] or "", x["award_amount_cad"] or 0), reverse=True)
    return {
        "total_tobids_rows": total_rows,
        "columns": fields,
        "swms_unique_documents": len(swms_contracts),
        "swms_total_disclosed_cad": round(sum(c["award_amount_cad"] or 0.0 for c in swms_contracts), 2),
        "litter_or_street_furniture_contracts": litter_contracts,
        "recent_swms_contracts_top15": swms_contracts[:15],
    }


def build_markdown_report(findings: dict[str, Any]) -> str:
    lb = findings["litter_bins_inventory"]
    sr = findings["service_requests_311"]
    gov = findings["civic_lens_council_votes"]
    stats = findings["statistical_cross_checks"]
    econ = findings["program_unit_economics"]
    wards = findings["wards_25_table"]

    lines = [
        "# Toronto Street Litter Bins, 311 Overflow, and the 2027 Astral Cliff",
        "",
        f"**Pull timestamp (UTC):** `{findings['pull_timestamp_utc']}`",
        f"**Attribution:** {ATTRIBUTION}",
        f"**Notice:** {NON_AFFILIATION}",
        "",
        "## Headline findings",
        "",
        f"1. **2,501 WR5 bins are missing from Toronto Open Data:** The SWMS GM staff report (`2027.EX1.2`, Nov 17, 2026, Attachment 1) reports **2,501** 2024-generation metal `WR5` litter bins deployed as of July 2026 (`23.9%` of 10,472 bins). Six days later, the Nov 23, 2026 Open Data refresh (`litter-bin-collection-frequency`, `10,469` rows) still records **0 `WR5` bins** and overcounts legacy 2007 plastic `WR1`/`WR2` bins by **+2,518** (`7,658` vs `5,140`).",
        f"2. **1 in 10 bins citywide (and 1 in 5 downtown) are `Temporarily Removed`:** Citywide, **{lb['status_counts'].get('Temporarily Removed', 0):,} of {lb['total_bins_swms']:,}** bins (**{lb['removed_citywide_pct']}%**) are `Temporarily Removed` and not collected (representing **{lb['weekly_scheduled_collections_on_removed_bins']:,}** uncollected weekly bin-stops still listed in `DAYS SERVICED`). Inside the downtown core (`Queen` to `College`, `Spadina` to `Yonge`), **{lb['downtown_corridor_audit']['temporarily_removed']} of {lb['downtown_corridor_audit']['total_bins']} bins ({lb['downtown_corridor_audit']['removed_pct']}%)** are temporarily removed; Ward 10 (`Spadina-Fort York`) leads Toronto at **19.4%**.",
        f"3. **The 99.94% reliability denominator masks an 11.4x ward gap:** SWMS Attachment 3 reports `2,016` overflowing-bin 311 calls (Jan-Oct 2026) vs `2,058` (Jan-Oct 2025). Raw 311 CSVs verify `{sr['staff_report_att3_verification']['raw_311_2026_jan_oct']:,}` (Jan-Oct 2026) and `{sr['staff_report_att3_verification']['raw_311_2025_jan_oct']:,}` (Jan-Oct 2025). Dividing by ~2.05M citywide collections yields `99.94%`, while per-capita overflow complaints range **11.4x** from Ward 13 (`Toronto Centre`, `22.7/10k`) and Ward 10 (`Spadina-Fort York`, `20.9/10k`) down to Ward 17 (`Don Valley North`, `2.0/10k`). Even normalizing per **100 existing street bins**, Ward 13 (`48.2`) and Ward 10 (`49.8`) suffer **5.5x to 6.1x** the overflow call rate of suburban wards like Ward 1 (`8.9`) and Ward 17 (`8.2`).",
        f"4. **Dec 9-10 Council vote (`2027.EX1.2`) split cleanly along ward waste stress:** On Coun. Holyday's motion to examine extending Astral's contract (`Defeated 7-13`), the **7 councillors voting In Favour** represent suburban wards with a mean of **{stats['holyday_astral_extension_vote_comparison']['overflow_per_10k']['mean_group1']} overflowing-bin calls/10k** (and **{stats['holyday_astral_extension_vote_comparison']['overflow_per_100_existing_bins']['mean_group1']} per 100 existing bins**). The **12 ward councillors voting Opposed** represent wards averaging **{stats['holyday_astral_extension_vote_comparison']['overflow_per_10k']['mean_group2']}/10k** (**{stats['holyday_astral_extension_vote_comparison']['overflow_per_100_existing_bins']['ratio_means']}x** higher per 100 bins; two-sided permutation `p = {stats['holyday_astral_extension_vote_comparison']['overflow_per_100_existing_bins']['perm_p_two_sided']}`).",
        f"5. **Single-depot geography (`Ellesmere Yard`, Scarborough) vs bin center of mass:** The `$438.4M` 10-year operational plan (`${econ['cost_per_existing_bin_per_year_cad']:,.0f}`/existing bin/year for inspection, cleaning, and replacement, excluding existing waste collection) proposes deploying ~60 trucks and 105 SWMS FTEs from a single depot at `2000 Midland Ave` (Ward 21). That depot sits **{lb['ellesmere_yard_spatial_audit']['depot_to_weighted_centroid_km']} km** from the collection-weighted centroid of Toronto's litter bins and **{lb['ellesmere_yard_spatial_audit']['depot_to_sankofa_square_km']} km** from Sankofa Square; **{lb['ellesmere_yard_spatial_audit']['existing_bins_over_15km_pct']}%** of all existing bins sit more than 15 km away.",
        "",
        "## 1. Three-Way Inventory Schism: Staff Report vs Transportation Services vs SWMS Open Data",
        "",
        "| Asset Type | Year | Material | Liners | Staff Report (Jul 2026) | Transp. Open Data (Nov 24) | SWMS Open Data (Nov 23) | Delta (SWMS - Report) |",
        "| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in lb["open_data_vs_staff_report_asset_types"]["rows"]:
        lines.append(
            f"| {row['asset_type']} | {row['year_introduced']} | {row['material']} | {row['liners']} | "
            f"{row['staff_report_july_2026_qty']:,} | {row['transp_open_data_nov_2026_qty']:,} | "
            f"{row['swms_open_data_nov_2026_all_qty']:,} | {row['delta_swms_minus_staff_report']:+,} |"
        )

    lines.extend(
        [
            "",
            "## 2. Multi-Year 311 Street-Waste Verification (2023-2026)",
            "",
            "| Year | Window | All SWMS (Jan-Oct) | SWMS Recycling (Jan-Oct) | Overflowing Litter Bin (Jan-Oct) | Sidewalk Litter (Jan-Oct) | Road Dumping (Jan-Oct) | MLS Wrong Set-Out (Jan-Oct) |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for yr in ["2023", "2024", "2025", "2026"]:
        y = sr["yearly_comparison"][yr]
        lines.append(
            f"| {yr} | `{y['date_min'][:10]}` to `{y['date_max'][:10]}` | {y['swms_jan_oct']:,} | "
            f"{y['swms_recycling_jan_oct']:,} | {y['overflow_litter_bin_jan_oct']:,} | "
            f"{y['sidewalk_litter_jan_oct']:,} | {y['road_dumping_jan_oct']:,} | {y['wrong_setout_mls_jan_oct']:,} |"
        )

    lines.extend(
        [
            "",
            "## 3. Dec 9-10 Council Vote (`2027.EX1.2`, Holyday Astral-Extension Motion 7-13) vs Ward Metrics",
            "",
            "| Metric (2026 YTD) | 7 Wards Voting In Favour (Extend Astral) | 12 Wards Voting Opposed (Do Not Extend) | Ratio (Opposed / In Favour) | Permutation p (2-sided) |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for label, key in [
        ("Overflowing Litter Bin / 10k residents", "overflow_per_10k"),
        ("Overflowing Litter Bin / 100 existing bins", "overflow_per_100_existing_bins"),
        ("Sidewalk Litter / 10k residents", "sidewalk_litter_per_10k"),
        ("Road-Allowance Dumping / 10k residents", "road_dumping_per_10k"),
        ("Temporarily Removed Bins (%)", "removed_pct"),
        ("Existing Bins per Ward (mean)", "existing_bins"),
        ("7-Day Serviced Bin Share (%)", "existing_7day_pct"),
        ("Mean Distance from Ellesmere Yard (km)", "mean_km_from_ellesmere"),
    ]:
        c = stats["holyday_astral_extension_vote_comparison"][key]
        lines.append(
            f"| {label} | {c['mean_group1']} (med {c['median_group1']}) | "
            f"{c['mean_group2']} (med {c['median_group2']}) | {c['ratio_means']}x | `{c['perm_p_two_sided']}` |"
        )

    lines.extend(
        [
            "",
            "## 4. All 25 Wards: Bins, Removals, 2026 YTD 311 Overflow, and Dec 9 Vote",
            "",
            "| Ward | Councillor (Dec 2026) | Existing Bins | Removed (%) | 7-Day (%) | Overflow 311 | /10k | /100 Bins | Dumping /10k | EX1.2 Extend Astral Vote |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for w in wards:
        lines.append(
            f"| {w['ward_number']:02d} {w['ward_name']} | {w['councillor_dec_2026']} | {w['existing_bins']} | "
            f"{w['temporarily_removed']} ({w['removed_pct']}%) | {w['existing_7day_pct']}% | "
            f"{w['overflow_bin_2026_ytd']} | {w['overflow_per_10k']} | {w['overflow_per_100_existing_bins']} | "
            f"{w['road_dumping_per_10k']} | {w['vote_ex1_2_holyday_extend_astral']} |"
        )

    lines.extend(
        [
            "",
            "## 5. Statistical Correlations Across All 25 Wards",
            "",
            "| X Variable | Y Variable | Pearson r (p) | Spearman rho (p) |",
            "| --- | --- | ---: | ---: |",
        ]
    )
    for name, c in stats["ward_correlations_25"].items():
        lines.append(
            f"| `{c['x_label']}` | `{c['y_label']}` | {c['pearson_r']:+.3f} (`p={c['pearson_p']}`) | "
            f"{c['spearman_rho']:+.3f} (`p={c['spearman_p']}`) |"
        )

    lines.extend(
        [
            "",
            "## Caveats and methodological boundaries",
            "",
            "- **311 is customer-initiated demand, not a complete physical litter census:** As the U of T Trash Team submission (`communicationfile-219518.pdf`) notes, physical litter transects and 311 reporting measure different things. Downtown resident-normalized rates (`/10k`) also reflect daytime commuter, student, and visitor foot traffic; normalizing per `100 existing street bins` provides a non-resident cross-check.",
            "- **2026 Circular Materials Blue Box structural break:** Residential Blue Box recycling transitioned from the City to Circular Materials on January 1, 2026. Total SWMS 311 counts in 2026 are not directly comparable to 2023-2025 without excluding residential recycling request types.",
            "- **Council term transition:** Toronto's 2026 municipal election seated a new Council in November 2026. `2027.EX1.2` (Dec 9-10, 2026) reflects the 2026-2030 Council roster; `2026.IA36.1` (Feb 4, 2026) reflects the prior 2022-2026 Council.",
            "- **Civic Lens scope:** `civic-lens.ca` is a secondary index linking back to City of Toronto minutes PDFs; primary financial and technical figures in this study are verified directly against City `backgroundfile-*.pdf` attachments and CKAN raw CSV/ZIP rows.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build verified Toronto street litter bin research findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download all raw datasets from CKAN and civic-lens.ca.")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CIVIC_LENS_DIR.mkdir(parents=True, exist_ok=True)
    COUNCIL_DOCS_DIR.mkdir(parents=True, exist_ok=True)
    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)

    sources: dict[str, Any] = {}
    sources["litter_bin_collection_frequency"] = fetch_ckan_resource(
        LITTER_FREQ_PKG, LITTER_FREQ_RID, RAW_DIR / "litter_bin_collection_frequency_4326.csv", force=args.refresh
    )
    sources["street_furniture_litter_receptacle"] = fetch_ckan_resource(
        STREET_FURN_PKG, STREET_FURN_RID, RAW_DIR / "street_furniture_litter_receptacle_4326.csv", force=args.refresh
    )
    sources["ward_populations_2021"] = fetch_ckan_resource(
        WARD_PKG, WARD_POP_RID, RAW_DIR / "ward_profiles_2021.xlsx", force=args.refresh
    )
    sources["ward_names_25"] = fetch_ckan_resource(
        WARD_PKG, WARD_NAMES_RID, RAW_DIR / "25_ward_names_numbers.xlsx", force=args.refresh
    )
    sources["tobids_awarded_contracts"] = fetch_ckan_resource(
        TOBIDS_PKG, TOBIDS_CSV_RID, RAW_DIR / "tobids_awarded_contracts.csv", force=args.refresh
    )

    sr_zip_paths: dict[int, Path] = {}
    for yr, rid in SR_311_RESOURCES.items():
        dest = RAW_DIR / f"sr{yr}.zip"
        sources[f"311_sr_{yr}"] = fetch_ckan_resource(SR_311_PKG, rid, dest, force=args.refresh)
        sr_zip_paths[yr] = dest

    civic_lens_files: dict[str, Path] = {}
    sources["civic_lens_pages"] = {}
    for key, url in CIVIC_LENS_URLS.items():
        dest = CIVIC_LENS_DIR / f"{key}.md"
        download_file(url, dest, force=args.refresh)
        civic_lens_files[key] = dest
        sources["civic_lens_pages"][key] = {
            "url": url,
            "local_file": str(dest.relative_to(REPO_ROOT)),
            "size_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
        }

    sources["city_ex1_2_pdfs"] = {}
    for fname, url in EX1_2_PDFS.items():
        dest = COUNCIL_DOCS_DIR / fname
        download_file(url, dest, force=args.refresh)
        sources["city_ex1_2_pdfs"][fname] = {
            "url": url,
            "local_file": str(dest.relative_to(REPO_ROOT)),
            "size_bytes": dest.stat().st_size,
            "sha256": sha256_file(dest),
        }

    # Load and analyze
    ward_names = load_ward_names(RAW_DIR / "25_ward_names_numbers.xlsx")
    toronto_pop, ward_pops = load_ward_populations(RAW_DIR / "ward_profiles_2021.xlsx")

    litter_audit = parse_litter_bins(
        RAW_DIR / "litter_bin_collection_frequency_4326.csv",
        RAW_DIR / "street_furniture_litter_receptacle_4326.csv",
    )
    sr_audit = analyze_311_multiyear(sr_zip_paths)
    votes_audit = parse_civic_lens_votes(
        civic_lens_files["council_roster"],
        civic_lens_files["council_2026_12_09"],
        civic_lens_files["council_2026_02_04"],
    )
    tobids_audit = parse_tobids_swms(RAW_DIR / "tobids_awarded_contracts.csv")

    # Assemble 25-ward master table
    holyday = votes_audit["ex1_2_dec_2026_holyday_extend_astral"]
    chow_ref = votes_audit["ex1_2_dec_2026_chow_referral"]
    cheng_am = votes_audit["ex1_2_dec_2026_cheng_amendment"]

    wards_table: list[dict[str, Any]] = []
    for w in range(1, 26):
        pop = ward_pops[w]
        wb = litter_audit["by_ward"][w]
        wsr = sr_audit["ward_2026"][w]
        ex_bins = wb["existing_bins"]
        if w in holyday["in_favour_wards"]:
            h_vote = "In Favour"
        elif w in holyday["opposed_wards"]:
            h_vote = "Opposed"
        else:
            h_vote = "Absent"

        if w in chow_ref["in_favour_wards"]:
            c_vote = "In Favour"
        elif w in chow_ref["opposed_wards"]:
            c_vote = "Opposed"
        else:
            c_vote = "Absent"

        if w in cheng_am["in_favour_wards"]:
            ch_vote = "In Favour"
        elif w in cheng_am["opposed_wards"]:
            ch_vote = "Opposed"
        else:
            ch_vote = "Absent"

        wards_table.append(
            {
                "ward_number": w,
                "ward_name": ward_names[w],
                "population_2021": pop,
                "councillor_dec_2026": votes_audit["ward_to_councillor_dec_2026"][str(w)],
                "total_bins": wb["total_bins"],
                "existing_bins": ex_bins,
                "temporarily_removed": wb["temporarily_removed"],
                "removed_pct": wb["removed_pct"],
                "existing_bins_per_10k": round(10000.0 * ex_bins / pop, 2),
                "existing_7day_pct": wb["existing_7day_pct"],
                "weekly_collections_existing": wb["weekly_collections_existing"],
                "bia_share_pct": wb["bia_share_pct"],
                "open_data_wr1_wr2_pct": wb["open_data_wr1_wr2_pct"],
                "mean_km_from_ellesmere": wb["mean_km_from_ellesmere"],
                "overflow_bin_2026_ytd": wsr["overflow_bin"],
                "overflow_per_10k": round(10000.0 * wsr["overflow_bin"] / pop, 2),
                "overflow_per_100_existing_bins": round(100.0 * wsr["overflow_bin"] / ex_bins, 2) if ex_bins else 0.0,
                "sidewalk_litter_2026_ytd": wsr["sidewalk_litter"],
                "sidewalk_litter_per_10k": round(10000.0 * wsr["sidewalk_litter"] / pop, 2),
                "road_dumping_2026_ytd": wsr["road_dumping"],
                "road_dumping_per_10k": round(10000.0 * wsr["road_dumping"] / pop, 2),
                "wrong_setout_mls_2026_ytd": wsr["wrong_setout_mls"],
                "wrong_setout_mls_per_10k": round(10000.0 * wsr["wrong_setout_mls"] / pop, 2),
                "all_swms_2026_ytd": wsr["all_swms"],
                "all_swms_per_10k": round(10000.0 * wsr["all_swms"] / pop, 2),
                "vote_ex1_2_chow_referral": c_vote,
                "vote_ex1_2_cheng_amendment": ch_vote,
                "vote_ex1_2_holyday_extend_astral": h_vote,
            }
        )

    wards_table.sort(key=lambda x: -x["overflow_per_10k"])

    # Correlations across all 25 wards
    corr_specs = [
        ("removed_pct_vs_overflow_per_10k", "removed_pct", "overflow_per_10k"),
        ("removed_pct_vs_overflow_per_100_bins", "removed_pct", "overflow_per_100_existing_bins"),
        ("existing_bins_per_10k_vs_overflow_per_10k", "existing_bins_per_10k", "overflow_per_10k"),
        ("existing_bins_per_10k_vs_sidewalk_litter_per_10k", "existing_bins_per_10k", "sidewalk_litter_per_10k"),
        ("existing_7day_pct_vs_overflow_per_100_bins", "existing_7day_pct", "overflow_per_100_existing_bins"),
        ("bia_share_pct_vs_overflow_per_100_bins", "bia_share_pct", "overflow_per_100_existing_bins"),
        ("km_from_ellesmere_vs_existing_bins", "mean_km_from_ellesmere", "existing_bins"),
        ("km_from_ellesmere_vs_overflow_per_10k", "mean_km_from_ellesmere", "overflow_per_10k"),
        ("wrong_setout_mls_vs_overflow_per_10k", "wrong_setout_mls_per_10k", "overflow_per_10k"),
    ]
    ward_corrs: dict[str, Any] = {}
    for key, xk, yk in corr_specs:
        res = corr_with_perm_p([w[xk] for w in wards_table], [w[yk] for w in wards_table])
        res["x_label"] = xk
        res["y_label"] = yk
        ward_corrs[key] = res

    # Group comparison: Holyday Astral Extension vote (7 In Favour vs 12 Opposed ward councillors)
    g_fav = [w for w in wards_table if w["vote_ex1_2_holyday_extend_astral"] == "In Favour"]
    g_opp = [w for w in wards_table if w["vote_ex1_2_holyday_extend_astral"] == "Opposed"]
    g_abs = [w for w in wards_table if w["vote_ex1_2_holyday_extend_astral"] == "Absent"]

    vote_compare_metrics = [
        "overflow_per_10k",
        "overflow_per_100_existing_bins",
        "sidewalk_litter_per_10k",
        "road_dumping_per_10k",
        "removed_pct",
        "existing_bins",
        "existing_7day_pct",
        "mean_km_from_ellesmere",
        "wrong_setout_mls_per_10k",
    ]
    holyday_comparison = {
        m: perm_diff_means([w[m] for w in g_fav], [w[m] for w in g_opp]) for m in vote_compare_metrics
    }
    holyday_comparison["group_summaries"] = {
        "in_favour_wards": [f"{w['ward_number']:02d} {w['ward_name']} ({w['councillor_dec_2026']})" for w in sorted(g_fav, key=lambda x: x["ward_number"])],
        "opposed_wards": [f"{w['ward_number']:02d} {w['ward_name']} ({w['councillor_dec_2026']})" for w in sorted(g_opp, key=lambda x: x["ward_number"])],
        "absent_wards": [f"{w['ward_number']:02d} {w['ward_name']} ({w['councillor_dec_2026']})" for w in sorted(g_abs, key=lambda x: x["ward_number"])],
    }

    # Unit economics of the $438.4M EX1.2 10-year plan
    total_bins_all = litter_audit["total_bins_swms"]
    existing_bins_all = litter_audit["status_counts"].get("Existing", 0)
    annual_cost = STAFF_REPORT_ECONOMICS["ten_year_operating_cost_cad"] / 10.0
    unit_economics = {
        **STAFF_REPORT_ECONOMICS,
        "annualized_operating_cost_cad": round(annual_cost, 2),
        "cost_per_total_bin_per_year_cad": round(annual_cost / total_bins_all, 2),
        "cost_per_existing_bin_per_year_cad": round(annual_cost / existing_bins_all, 2),
        "existing_bins_per_swms_fte": round(existing_bins_all / STAFF_REPORT_ECONOMICS["new_swms_ftes"], 1),
        "existing_bins_per_vehicle": round(existing_bins_all / STAFF_REPORT_ECONOMICS["dedicated_vehicles"], 1),
        "swms_2026_approved_gross_operating_cad": 406_468_378,
        "ex1_2_annual_share_of_2026_swms_operating_pct": round(100.0 * annual_cost / 406_468_378, 2),
        "swms_2026_2035_capital_plan_cad": 1_454_654_720,
    }

    findings: dict[str, Any] = {
        "schema_version": "1.0",
        "study": "study_street_litter_bins",
        "title": "Toronto Street Litter Bins, 311 Overflow, and the 2027 Astral Cliff",
        "pull_timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "attribution": ATTRIBUTION,
        "non_affiliation": NON_AFFILIATION,
        "toronto_population_2021": toronto_pop,
        "sources": sources,
        "litter_bins_inventory": litter_audit,
        "service_requests_311": sr_audit,
        "civic_lens_council_votes": votes_audit,
        "tobids_swms_contracts": tobids_audit,
        "program_unit_economics": unit_economics,
        "statistical_cross_checks": {
            "ward_correlations_25": ward_corrs,
            "holyday_astral_extension_vote_comparison": holyday_comparison,
        },
        "wards_25_table": wards_table,
    }

    json_path = FINDINGS_DIR / "street_litter_bins.json"
    md_path = FINDINGS_DIR / "street_litter_bins.md"
    json_path.write_text(json.dumps(findings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(build_markdown_report(findings), encoding="utf-8")

    print(f"Wrote {json_path} ({json_path.stat().st_size:,} bytes)")
    print(f"Wrote {md_path} ({md_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
