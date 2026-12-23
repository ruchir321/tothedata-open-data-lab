#!/usr/bin/env python3
"""Reproducible Episode 6 ETL: The RentSafeTO 75% Score Trap (Apartment Building Evaluations).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. apartment-building-evaluation (2023 - current CSV and Pre-2023 legacy CSV)
  2. ward-profiles-25-ward-model (25-WardNames-Numbers XLSX for official 25-ward names)

Outputs:
  - findings/ep06_rentsafe_75_trap.json
  - findings/ep06_rentsafe_75_trap.md

Run from repository root:
  uv run python pipelines/ep06_rentsafe_75_trap/build_rentsafe_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep06_rentsafe_75_trap/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep06_rentsafe_75_trap"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

EVAL_DATASET_SLUG = "apartment-building-evaluation"
EVAL_2023_RESOURCE_ID = "7fa98ab2-7412-43cd-9270-cb44dd75b573"
EVAL_2023_RAW_FILENAME = "apartment_evaluations_2023_current.csv"
EVAL_PRE2023_RESOURCE_ID = "979fb513-5186-41e9-bb23-7b5cc6b89915"
EVAL_PRE2023_RAW_FILENAME = "apartment_evaluations_pre_2023.csv"

WARD_DATASET_SLUG = "ward-profiles-25-ward-model"
WARD_NAMES_RESOURCE_ID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"
WARD_NAMES_RAW_FILENAME = "25_ward_names_numbers.xlsx"

ADMIN_LOG_SUBSCORES = {
    "TENANT NOTIFICATION BOARD",
    "PEST CONTROL LOG",
    "MAINTENANCE LOG",
    "CLEANING LOG",
    "VITAL SERVICE PLAN",
    "ELECTRICAL SAFETY PLAN",
    "STATE OF GOOD REPAIR PLAN",
    "TENANT SERVICE REQUEST LOG",
}

FIREWALL_FORBIDDEN = [
    "ruchir",
    "github.io",
    "linkedin.com",
    "@gmail.com",
    "facebook.com",
]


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
    with urllib.request.urlopen(req, timeout=300) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 512)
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


def pct(numerator: int | float, denominator: int | float, digits: int = 2) -> float:
    if denominator == 0:
        return 0.0
    return round(100.0 * float(numerator) / float(denominator), digits)


def score_distribution(series: pd.Series) -> dict[str, Any]:
    clean = series.dropna().astype(float)
    n = int(len(clean))
    if n == 0:
        raise ValueError("Empty score series")
    arr = clean.to_numpy()
    p05, p10, p25, p50, p75, p90 = [round(float(x), 2) for x in np.percentile(arr, [5, 10, 25, 50, 75, 90])]
    le50 = int((arr <= 50).sum())
    lt66 = int((arr < 66).sum())
    lt75 = int((arr < 75).sum())
    eq75 = int((arr == 75).sum())
    le75 = int((arr <= 75).sum())
    lt80 = int((arr < 80).sum())
    ge80 = int((arr >= 80).sum())
    ge90 = int((arr >= 90).sum())
    return {
        "count": n,
        "min": round(float(arr.min()), 2),
        "p05": p05,
        "p10": p10,
        "p25": p25,
        "median_p50": p50,
        "mean": round(float(arr.mean()), 2),
        "p75": p75,
        "p90": p90,
        "max": round(float(arr.max()), 2),
        "count_le_50": le50,
        "pct_le_50": pct(le50, n),
        "count_lt_66": lt66,
        "pct_lt_66": pct(lt66, n),
        "count_lt_75": lt75,
        "pct_lt_75": pct(lt75, n),
        "count_eq_75": eq75,
        "pct_eq_75": pct(eq75, n),
        "count_le_75": le75,
        "pct_le_75": pct(le75, n),
        "percentile_rank_of_75_midpoint": round(100.0 * (lt75 + 0.5 * eq75) / n, 2),
        "count_lt_80": lt80,
        "pct_lt_80": pct(lt80, n),
        "count_ge_80": ge80,
        "pct_ge_80": pct(ge80, n),
        "count_ge_90": ge90,
        "pct_ge_90": pct(ge90, n),
    }


def build_findings(refresh: bool = False) -> tuple[dict[str, Any], list[str]]:
    pull_dt = datetime.now(timezone.utc)
    pull_date = pull_dt.strftime("%Y-%m-%d")
    pull_timestamp_utc = pull_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Fetch CKAN metadata
    eval_pkg = fetch_ckan_package(EVAL_DATASET_SLUG)
    res_2023 = next(r for r in eval_pkg["resources"] if r["id"] == EVAL_2023_RESOURCE_ID)
    res_pre = next(r for r in eval_pkg["resources"] if r["id"] == EVAL_PRE2023_RESOURCE_ID)

    ward_pkg = fetch_ckan_package(WARD_DATASET_SLUG)
    ward_res = next(r for r in ward_pkg["resources"] if r["id"] == WARD_NAMES_RESOURCE_ID)

    csv_2023 = RAW_DIR / EVAL_2023_RAW_FILENAME
    csv_pre = RAW_DIR / EVAL_PRE2023_RAW_FILENAME
    ward_xlsx = RAW_DIR / WARD_NAMES_RAW_FILENAME

    for url, dest in [
        (res_2023["url"], csv_2023),
        (res_pre["url"], csv_pre),
        (ward_res["url"], ward_xlsx),
    ]:
        if refresh or not dest.exists():
            download_file(url, dest)

    sha_2023 = sha256_file(csv_2023)
    sha_pre = sha256_file(csv_pre)
    sha_ward = sha256_file(ward_xlsx)

    official_wards = load_official_ward_names(ward_xlsx)

    # Load CSVs
    d23 = pd.read_csv(csv_2023, dtype=str, keep_default_na=False)
    dpre = pd.read_csv(csv_pre, dtype=str, keep_default_na=False)

    # Parse 2023-current columns
    d23["rsn_clean"] = d23["RSN"].str.strip()
    d23["id_num"] = pd.to_numeric(d23["_id"], errors="coerce")
    d23["eval_dt"] = pd.to_datetime(d23["EVALUATION COMPLETED ON"], errors="coerce")
    d23["eval_year_dt"] = d23["eval_dt"].dt.year
    d23["score_num"] = pd.to_numeric(d23["CURRENT BUILDING EVAL SCORE"], errors="coerce")
    d23["proactive_num"] = pd.to_numeric(d23["PROACTIVE BUILDING SCORE"], errors="coerce")
    d23["reactive_num"] = pd.to_numeric(d23["CURRENT REACTIVE SCORE"], errors="coerce")
    d23["units_num"] = pd.to_numeric(d23["CONFIRMED UNITS"], errors="coerce")
    d23["storeys_num"] = pd.to_numeric(d23["CONFIRMED STOREYS"], errors="coerce")
    d23["prop_type_clean"] = d23["PROPERTY TYPE"].str.strip().str.upper()
    d23["ward_num"] = pd.to_numeric(d23["WARD"], errors="coerce").astype("Int64")

    # Parse Pre-2023 columns
    dpre["rsn_clean"] = dpre["RSN"].str.strip()
    dpre["id_num"] = pd.to_numeric(dpre["_id"], errors="coerce")
    dpre["eval_dt"] = pd.to_datetime(dpre["EVALUATION_COMPLETED_ON"], errors="coerce")
    dpre["eval_year_dt"] = dpre["eval_dt"].dt.year
    dpre["score_num"] = pd.to_numeric(dpre["SCORE"], errors="coerce")
    dpre["units_num"] = pd.to_numeric(dpre["CONFIRMED_UNITS"], errors="coerce")
    dpre["storeys_num"] = pd.to_numeric(dpre["CONFIRMED_STOREYS"], errors="coerce")
    dpre["prop_type_clean"] = dpre["PROPERTY_TYPE"].str.strip().str.upper()
    dpre["ward_num"] = pd.to_numeric(dpre["WARD"], errors="coerce").astype("Int64")

    # Strict deduplication to latest evaluation per unique RSN (sorted by eval_dt, then _id)
    same_dt_ties_2023 = int(d23.duplicated(subset=["rsn_clean", "eval_dt"], keep=False).sum())
    d23_dedup = (
        d23.sort_values(["rsn_clean", "eval_dt", "id_num"], ascending=[True, True, True])
        .drop_duplicates(subset=["rsn_clean"], keep="last")
        .copy()
    )
    dpre_dedup = (
        dpre.sort_values(["rsn_clean", "eval_dt", "id_num"], ascending=[True, True, True])
        .drop_duplicates(subset=["rsn_clean"], keep="last")
        .copy()
    )

    # Combined all-time (2017-current) table for full deduplication audit
    comb_pre = pd.DataFrame(
        {
            "rsn_clean": dpre["rsn_clean"],
            "rubric": "pre_2023",
            "rubric_order": 0,
            "eval_dt": dpre["eval_dt"],
            "id_num": dpre["id_num"],
            "score_num": dpre["score_num"],
            "units_num": dpre["units_num"],
            "prop_type_clean": dpre["prop_type_clean"],
            "ward_num": dpre["ward_num"],
        }
    )
    comb_23 = pd.DataFrame(
        {
            "rsn_clean": d23["rsn_clean"],
            "rubric": "2023_current",
            "rubric_order": 1,
            "eval_dt": d23["eval_dt"],
            "id_num": d23["id_num"],
            "score_num": d23["score_num"],
            "units_num": d23["units_num"],
            "prop_type_clean": d23["prop_type_clean"],
            "ward_num": d23["ward_num"],
        }
    )
    comb_all = pd.concat([comb_pre, comb_23], ignore_index=True)
    comb_dedup = (
        comb_all.sort_values(
            ["rsn_clean", "eval_dt", "rubric_order", "id_num"],
            ascending=[True, True, True, True],
        )
        .drop_duplicates(subset=["rsn_clean"], keep="last")
        .copy()
    )

    # Build zero-defamation address blocklist (lowest 50 scoring buildings in 2023+ dedup)
    low50_addresses = (
        d23_dedup.sort_values(["score_num", "rsn_clean"])
        .head(50)["SITE ADDRESS"]
        .str.strip()
        .str.upper()
        .tolist()
    )
    address_blocklist = [a for a in low50_addresses if len(a) >= 6]

    # Distributions: before and after deduplication
    dist_2023_raw = score_distribution(d23["score_num"])
    dist_2023_dedup = score_distribution(d23_dedup["score_num"])
    dist_pre_raw = score_distribution(dpre["score_num"])
    dist_pre_dedup = score_distribution(dpre_dedup["score_num"])
    dist_all_raw = score_distribution(comb_all["score_num"])
    dist_all_dedup = score_distribution(comb_dedup["score_num"])

    # Score histogram buckets (2023+ dedup)
    bucket_defs = [
        ("0-50 (Building Audit threshold)", 0, 50),
        ("51-65", 51, 65),
        ("66-70", 66, 70),
        ("71-75", 71, 75),
        ("76-79", 76, 79),
        ("80-84", 80, 84),
        ("85-89", 85, 89),
        ("90-94", 90, 94),
        ("95-100", 95, 100),
    ]
    score_buckets_2023_dedup: list[dict[str, Any]] = []
    n_23 = int(len(d23_dedup))
    for label, lo, hi in bucket_defs:
        sub = d23_dedup[(d23_dedup["score_num"] >= lo) & (d23_dedup["score_num"] <= hi)]
        cnt = int(len(sub))
        units_b = int(sub["units_num"].sum())
        score_buckets_2023_dedup.append(
            {
                "bucket": label,
                "min_score": lo,
                "max_score": hi,
                "buildings": cnt,
                "share_of_buildings_pct": pct(cnt, n_23),
                "confirmed_units": units_b,
                "share_of_units_pct": pct(units_b, int(d23_dedup["units_num"].sum())),
            }
        )

    # Units in buildings scoring <= 75 and >= 90 (2023+ dedup)
    total_units_2023_dedup = int(d23_dedup["units_num"].sum())
    total_units_2023_raw = int(d23["units_num"].sum())
    units_le_75_2023_dedup = int(d23_dedup.loc[d23_dedup["score_num"] <= 75, "units_num"].sum())
    units_lt_80_2023_dedup = int(d23_dedup.loc[d23_dedup["score_num"] < 80, "units_num"].sum())
    units_ge_90_2023_dedup = int(d23_dedup.loc[d23_dedup["score_num"] >= 90, "units_num"].sum())

    # Property type breakdown (2023+ dedup)
    prop_type_rows: list[dict[str, Any]] = []
    for pt in ["PRIVATE", "TCHC", "SOCIAL HOUSING"]:
        grp = d23_dedup[d23_dedup["prop_type_clean"] == pt]
        d = score_distribution(grp["score_num"])
        units_pt = int(grp["units_num"].sum())
        prop_type_rows.append(
            {
                "property_type": pt,
                "buildings": int(len(grp)),
                "share_of_buildings_pct": pct(len(grp), n_23),
                "confirmed_units": units_pt,
                "share_of_units_pct": pct(units_pt, total_units_2023_dedup),
                "score_distribution": d,
            }
        )

    # Proactive vs Reactive audit (2023+ dedup)
    reactive_zero = int((d23_dedup["reactive_num"] == 0).sum())
    reactive_neg = int((d23_dedup["reactive_num"] < 0).sum())
    reactive_min = int(d23_dedup["reactive_num"].min())
    reactive_breakdown = [
        {"reactive_score": int(k), "buildings": int(v), "share_pct": pct(int(v), n_23)}
        for k, v in d23_dedup["reactive_num"].value_counts().sort_index(ascending=False).items()
    ]

    # Evaluation year trends across Pre-2023 and 2023+ (by EVALUATION COMPLETED ON year)
    yearly_pre: list[dict[str, Any]] = []
    for yr, grp in dpre.groupby("eval_year_dt"):
        d = score_distribution(grp["score_num"])
        yearly_pre.append(
            {
                "rubric": "pre_2023",
                "evaluation_year": int(yr),
                "evaluations": d["count"],
                "median_score": d["median_p50"],
                "mean_score": d["mean"],
                "pct_le_75": d["pct_le_75"],
                "pct_lt_80": d["pct_lt_80"],
                "pct_ge_90": d["pct_ge_90"],
            }
        )
    yearly_2023: list[dict[str, Any]] = []
    for yr, grp in d23.groupby("eval_year_dt"):
        d = score_distribution(grp["score_num"])
        yearly_2023.append(
            {
                "rubric": "2023_current",
                "evaluation_year": int(yr),
                "evaluations": d["count"],
                "median_score": d["median_p50"],
                "mean_score": d["mean"],
                "pct_le_75": d["pct_le_75"],
                "pct_lt_80": d["pct_lt_80"],
                "pct_ge_90": d["pct_ge_90"],
            }
        )

    # Paired same-building comparison (RSNs evaluated under BOTH Pre-2023 and 2023+ rubrics)
    rsn_23_set = set(d23_dedup["rsn_clean"])
    rsn_pre_set = set(dpre_dedup["rsn_clean"])
    paired = d23_dedup[["rsn_clean", "score_num"]].merge(
        dpre_dedup[["rsn_clean", "score_num"]],
        on="rsn_clean",
        suffixes=("_2023plus", "_pre2023"),
    )
    paired["delta"] = paired["score_num_2023plus"] - paired["score_num_pre2023"]
    paired_n = int(len(paired))
    paired_inc = int((paired["delta"] > 0).sum())
    paired_dec = int((paired["delta"] < 0).sum())
    paired_same = int((paired["delta"] == 0).sum())

    # 25-Ward breakdown (2023+ dedup)
    ward_rows: list[dict[str, Any]] = []
    for wn in range(1, 26):
        grp = d23_dedup[d23_dedup["ward_num"] == wn]
        d = score_distribution(grp["score_num"])
        units_w = int(grp["units_num"].sum())
        ward_rows.append(
            {
                "ward_number": wn,
                "ward_name": official_wards[wn],
                "buildings": d["count"],
                "confirmed_units": units_w,
                "median_score": d["median_p50"],
                "mean_score": d["mean"],
                "p10_score": d["p10"],
                "count_le_75": d["count_le_75"],
                "pct_le_75": d["pct_le_75"],
                "count_lt_80": d["count_lt_80"],
                "pct_lt_80": d["pct_lt_80"],
                "count_ge_90": d["count_ge_90"],
                "pct_ge_90": d["pct_ge_90"],
            }
        )
    ward_rows.sort(key=lambda r: (-r["pct_le_75"], r["mean_score"], r["ward_number"]))
    for rank, r in enumerate(ward_rows, start=1):
        r["rank_by_pct_le_75"] = rank

    # Common-area sub-score audit (all 50 items in 2023+ rubric)
    start_idx = list(d23.columns).index("NUMBERING OF PROPERTY")
    end_idx = list(d23.columns).index("TENANT SERVICE REQUEST LOG")
    sub_cols = list(d23.columns)[start_idx : end_idx + 1]
    subscore_rows: list[dict[str, Any]] = []
    for col in sub_cols:
        vals = pd.to_numeric(d23_dedup[col], errors="coerce").dropna()
        eval_n = int(len(vals))
        s3 = int((vals == 3).sum())
        s2 = int((vals == 2).sum())
        sle1 = int((vals <= 1).sum())
        category = "administrative_log_or_plan" if col in ADMIN_LOG_SUBSCORES else "physical_common_area"
        subscore_rows.append(
            {
                "item": col,
                "category": category,
                "buildings_evaluated": eval_n,
                "evaluated_pct": pct(eval_n, n_23),
                "scale_min": int(vals.min()) if eval_n else None,
                "scale_max": int(vals.max()) if eval_n else None,
                "mean_score_out_of_3": round(float(vals.mean()), 3) if eval_n else None,
                "pct_perfect_3": pct(s3, eval_n),
                "pct_score_2": pct(s2, eval_n),
                "pct_score_le_1": pct(sle1, eval_n),
            }
        )
    subscores_by_lowest = sorted(subscore_rows, key=lambda r: (r["mean_score_out_of_3"], r["item"]))
    subscores_by_highest = sorted(subscore_rows, key=lambda r: (-r["mean_score_out_of_3"], r["item"]))

    admin_subscores = [r for r in subscores_by_lowest if r["category"] == "administrative_log_or_plan"]
    physical_subscores = [r for r in subscores_by_lowest if r["category"] == "physical_common_area"]

    featured_subscore_names = [
        "PARKING AREAS",
        "BUILDING EXTERIOR",
        "INT. HALLWAY - WALLS / CEILING",
        "STAIRWELL - WALLS AND CEILING",
        "GARBAGE/COMPACTOR ROOM",
        "LOBBY - WALLS AND CEILING",
        "LOBBY FLOORS",
        "PEST CONTROL LOG",
        "COMMON AREA PESTS",
        "ELEVATOR MAINTENANCE",
    ]
    featured_subscores = [
        next(r for r in subscore_rows if r["item"] == nm) for nm in featured_subscore_names
    ]

    # Data integrity traps
    bad_year_eval_2023 = int((~d23["YEAR EVALUATED"].str.match(r"^\d{4}$")).sum())
    bad_year_eval_examples = (
        d23.loc[~d23["YEAR EVALUATED"].str.match(r"^\d{4}$"), "YEAR EVALUATED"].value_counts().to_dict()
    )
    blank_year_eval_pre = int((dpre["YEAR_EVALUATED"].str.strip() == "").sum())
    score_formula_mismatch_2023 = int(
        (d23["score_num"] != (d23["proactive_num"] + d23["reactive_num"])).sum()
    )
    storeys_lt_3 = int((d23_dedup["storeys_num"] < 3).sum())
    units_lt_10 = int((d23_dedup["units_num"] < 10).sum())

    findings: dict[str, Any] = {
        "episode": {
            "id": "EP06",
            "slug": "ep06-rentsafe-75-trap",
            "title": "The RentSafeTO 75% Score Trap",
            "pillar": "Receipts",
            "generated_at_utc": pull_timestamp_utc,
            "pull_date": pull_date,
        },
        "attribution": {
            "licence": ATTRIBUTION,
            "licence_url": "https://open.toronto.ca/open-data-license/",
            "non_affiliation": NON_AFFILIATION,
        },
        "sources": {
            "apartment_evaluations_2023_current": {
                "dataset_slug": EVAL_DATASET_SLUG,
                "package_id": eval_pkg["id"],
                "package_last_refreshed": eval_pkg.get("last_refreshed"),
                "resource_id": res_2023["id"],
                "resource_name": res_2023["name"],
                "resource_last_modified": res_2023.get("last_modified"),
                "download_url": res_2023["url"],
                "raw_filename": f"data/raw/ep06_rentsafe_75_trap/{EVAL_2023_RAW_FILENAME}",
                "sha256": sha_2023,
                "row_count": int(len(d23)),
                "unique_rsns": int(len(d23_dedup)),
                "evaluation_date_window": {
                    "min": str(d23["eval_dt"].min().date()),
                    "max": str(d23["eval_dt"].max().date()),
                },
            },
            "apartment_evaluations_pre_2023": {
                "dataset_slug": EVAL_DATASET_SLUG,
                "package_id": eval_pkg["id"],
                "package_last_refreshed": eval_pkg.get("last_refreshed"),
                "resource_id": res_pre["id"],
                "resource_name": res_pre["name"],
                "resource_last_modified": res_pre.get("last_modified"),
                "download_url": res_pre["url"],
                "raw_filename": f"data/raw/ep06_rentsafe_75_trap/{EVAL_PRE2023_RAW_FILENAME}",
                "sha256": sha_pre,
                "row_count": int(len(dpre)),
                "unique_rsns": int(len(dpre_dedup)),
                "evaluation_date_window": {
                    "min": str(dpre["eval_dt"].min().date()),
                    "max": str(dpre["eval_dt"].max().date()),
                },
            },
            "ward_names_reference": {
                "dataset_slug": WARD_DATASET_SLUG,
                "package_id": ward_pkg["id"],
                "resource_id": ward_res["id"],
                "resource_name": ward_res["name"],
                "resource_last_modified": ward_res.get("last_modified"),
                "raw_filename": f"data/raw/ep06_rentsafe_75_trap/{WARD_NAMES_RAW_FILENAME}",
                "sha256": sha_ward,
                "official_wards_loaded": len(official_wards),
            },
        },
        "headline_metrics": {
            "eval_2023plus_raw_rows": int(len(d23)),
            "eval_2023plus_unique_buildings_rsn": n_23,
            "eval_2023plus_confirmed_units_dedup": total_units_2023_dedup,
            "eval_2023plus_confirmed_units_raw_naive": total_units_2023_raw,
            "eval_2023plus_dedup_median_score": dist_2023_dedup["median_p50"],
            "eval_2023plus_dedup_mean_score": dist_2023_dedup["mean"],
            "eval_2023plus_dedup_p05_score": dist_2023_dedup["p05"],
            "eval_2023plus_dedup_p10_score": dist_2023_dedup["p10"],
            "eval_2023plus_dedup_p25_score": dist_2023_dedup["p25"],
            "eval_2023plus_dedup_p75_score": dist_2023_dedup["p75"],
            "eval_2023plus_dedup_p90_score": dist_2023_dedup["p90"],
            "eval_2023plus_dedup_count_le_75": dist_2023_dedup["count_le_75"],
            "eval_2023plus_dedup_pct_le_75": dist_2023_dedup["pct_le_75"],
            "eval_2023plus_dedup_percentile_rank_of_75": dist_2023_dedup["percentile_rank_of_75_midpoint"],
            "eval_2023plus_dedup_count_lt_80": dist_2023_dedup["count_lt_80"],
            "eval_2023plus_dedup_pct_lt_80": dist_2023_dedup["pct_lt_80"],
            "eval_2023plus_dedup_count_ge_90": dist_2023_dedup["count_ge_90"],
            "eval_2023plus_dedup_pct_ge_90": dist_2023_dedup["pct_ge_90"],
            "eval_2023plus_dedup_count_le_50": dist_2023_dedup["count_le_50"],
            "eval_2023plus_dedup_units_le_75": units_le_75_2023_dedup,
            "eval_2023plus_dedup_units_lt_80": units_lt_80_2023_dedup,
            "eval_2023plus_dedup_units_ge_90": units_ge_90_2023_dedup,
            "eval_2023plus_raw_pct_le_75": dist_2023_raw["pct_le_75"],
            "eval_2023plus_raw_pct_ge_90": dist_2023_raw["pct_ge_90"],
            "pre_2023_raw_rows": int(len(dpre)),
            "pre_2023_unique_buildings_rsn": int(len(dpre_dedup)),
            "pre_2023_dedup_median_score": dist_pre_dedup["median_p50"],
            "pre_2023_dedup_pct_le_75": dist_pre_dedup["pct_le_75"],
            "pre_2023_dedup_pct_ge_90": dist_pre_dedup["pct_ge_90"],
            "all_time_combined_raw_rows": int(len(comb_all)),
            "all_time_combined_unique_rsn": int(len(comb_dedup)),
            "all_time_combined_confirmed_units_dedup": int(comb_dedup["units_num"].sum()),
            "all_time_dedup_pct_le_75": dist_all_dedup["pct_le_75"],
            "paired_same_building_count": paired_n,
            "paired_median_rubric_jump_points": round(float(paired["delta"].median()), 2),
            "paired_mean_rubric_jump_points": round(float(paired["delta"].mean()), 2),
            "paired_pct_increased": pct(paired_inc, paired_n),
            "common_area_pests_perfect_3_pct": next(
                r["pct_perfect_3"] for r in subscore_rows if r["item"] == "COMMON AREA PESTS"
            ),
            "elevator_maintenance_perfect_3_pct": next(
                r["pct_perfect_3"] for r in subscore_rows if r["item"] == "ELEVATOR MAINTENANCE"
            ),
            "reactive_score_zero_pct": pct(reactive_zero, n_23),
        },
        "deduplication_audit": {
            "explanation": (
                "Lower-scoring buildings are re-inspected more frequently (every 1 year or audited) than "
                "high-scoring buildings (every 2 to 3 years). Analyzing raw evaluation rows without strict "
                "deduplication to the latest evaluation per unique RSN overstates low scores and double-counts "
                "confirmed rental units."
            ),
            "rubric_2023_current": {
                "raw_before_dedup": dist_2023_raw,
                "dedup_latest_per_rsn": dist_2023_dedup,
                "duplicate_rows_removed": int(len(d23)) - n_23,
                "confirmed_units_raw_sum": total_units_2023_raw,
                "confirmed_units_dedup": total_units_2023_dedup,
                "raw_overstatement_of_le_75_pp": round(
                    dist_2023_raw["pct_le_75"] - dist_2023_dedup["pct_le_75"], 2
                ),
            },
            "rubric_pre_2023_legacy": {
                "raw_before_dedup": dist_pre_raw,
                "dedup_latest_per_rsn": dist_pre_dedup,
                "duplicate_rows_removed": int(len(dpre)) - int(len(dpre_dedup)),
            },
            "combined_all_time_2017_to_current": {
                "raw_before_dedup": dist_all_raw,
                "dedup_latest_per_rsn": dist_all_dedup,
                "unique_rsn_in_2023_current": len(rsn_23_set),
                "unique_rsn_in_pre_2023": len(rsn_pre_set),
                "rsn_overlap_both_rubrics": len(rsn_23_set & rsn_pre_set),
                "rsn_only_in_2023_current": len(rsn_23_set - rsn_pre_set),
                "rsn_only_in_pre_2023": len(rsn_pre_set - rsn_23_set),
                "confirmed_units_dedup": int(comb_dedup["units_num"].sum()),
            },
        },
        "score_distribution_2023_dedup": {
            "summary": dist_2023_dedup,
            "buckets": score_buckets_2023_dedup,
            "proactive_vs_reactive": {
                "buildings_with_zero_reactive_penalty": reactive_zero,
                "buildings_with_zero_reactive_penalty_pct": pct(reactive_zero, n_23),
                "buildings_with_negative_reactive_penalty": reactive_neg,
                "buildings_with_negative_reactive_penalty_pct": pct(reactive_neg, n_23),
                "most_severe_reactive_penalty": reactive_min,
                "reactive_score_breakdown": reactive_breakdown,
            },
        },
        "property_type_breakdown_2023_dedup": prop_type_rows,
        "rubric_shift_and_yearly_audit": {
            "paired_same_building_comparison": {
                "buildings_evaluated_under_both_rubrics": paired_n,
                "pre_2023_latest_median": round(float(paired["score_num_pre2023"].median()), 2),
                "pre_2023_latest_mean": round(float(paired["score_num_pre2023"].mean()), 2),
                "rubric_2023plus_latest_median": round(float(paired["score_num_2023plus"].median()), 2),
                "rubric_2023plus_latest_mean": round(float(paired["score_num_2023plus"].mean()), 2),
                "median_delta_points": round(float(paired["delta"].median()), 2),
                "mean_delta_points": round(float(paired["delta"].mean()), 2),
                "buildings_increased": paired_inc,
                "buildings_increased_pct": pct(paired_inc, paired_n),
                "buildings_decreased": paired_dec,
                "buildings_decreased_pct": pct(paired_dec, paired_n),
                "buildings_unchanged": paired_same,
                "buildings_unchanged_pct": pct(paired_same, paired_n),
            },
            "yearly_raw_pre_2023": yearly_pre,
            "yearly_raw_2023_current": yearly_2023,
        },
        "ward_breakdown_2023_dedup": ward_rows,
        "common_area_subscores_2023_dedup": {
            "rubric_item_count": len(subscore_rows),
            "physical_common_area_item_count": len(physical_subscores),
            "administrative_log_or_plan_item_count": len(admin_subscores),
            "inside_unit_inspection_item_count": 0,
            "scope_note": (
                "All 50 scored items in the 2023+ RentSafeTO proactive evaluation inspect building exteriors, "
                "common areas (lobbies, hallways, stairwells, parking, garbage rooms, elevators), or the "
                "presence of 8 administrative logs/plans. Zero rubric items score conditions inside tenant "
                "apartments (in-unit heat, plumbing, mold, or in-unit pests)."
            ),
            "featured_subscores": featured_subscores,
            "lowest_10_subscores_by_mean": subscores_by_lowest[:10],
            "highest_10_subscores_by_mean": subscores_by_highest[:10],
            "administrative_logs_and_plans_all_8": admin_subscores,
            "all_50_subscores_sorted_by_mean": subscores_by_lowest,
        },
        "data_integrity_and_traps": {
            "same_rsn_same_date_ties_2023": same_dt_ties_2023,
            "malformed_year_evaluated_rows_2023": bad_year_eval_2023,
            "malformed_year_evaluated_values_2023": bad_year_eval_examples,
            "score_ne_proactive_plus_reactive_rows_2023": score_formula_mismatch_2023,
            "blank_year_evaluated_rows_pre_2023": blank_year_eval_pre,
            "blank_year_evaluated_note": (
                "In the Pre-2023 CSV, 2,009 rows have blank YEAR_EVALUATED (1,987 completed in 2022 and 22 in "
                "early 2023 per EVALUATION_COMPLETED_ON). In the 2023+ CSV, 1 row has YEAR EVALUATED = '202510' "
                "(YYYYMM typo for a 2025-10-22 inspection) and is the single row where CURRENT BUILDING EVAL SCORE "
                "differs from PROACTIVE BUILDING SCORE + CURRENT REACTIVE SCORE. All yearly tables derive the year "
                "from EVALUATION COMPLETED ON."
            ),
            "scope_check_storeys_lt_3_in_2023_dedup": storeys_lt_3,
            "scope_check_units_lt_10_in_2023_dedup": units_lt_10,
        },
        "caveats": [
            "Purpose-built rental scope only: RentSafeTO applies exclusively to purpose-built apartment buildings with 3 or more storeys and 10 or more rental units (3,612 unique buildings / 330,292 units in the 2023+ dataset). Condominium rentals, basement apartments, houses, duplexes, and small walk-ups are excluded.",
            "Common-area and paperwork rubric: Proactive RentSafeTO scores measure exterior and common-area conditions plus 8 administrative binder/log requirements (pest control log, maintenance log, cleaning log, vital service plan, etc.). Inspectors do not enter individual tenant units during proactive evaluations, so inside-unit heating failures, plumbing leaks, mold, or in-unit pests are not captured in the proactive score (96.51% of buildings score a perfect 3/3 on Common Area Pests).",
            "2023 rubric shift: Comparing 2023+ scores directly against pre-2023 scores mixes two different grading rubrics. Across 3,445 identical buildings evaluated under both rubrics, scores jumped by a median of +10.0 points (mean +10.21) under the 2023+ rubric, pushing the citywide median from 81 to 92 and making a score of 75 sit in the bottom 3.35% (3rd percentile).",
            "Deduplication required: Lower-scoring buildings are re-inspected more often. Analyzing raw 2023+ rows (7,162) instead of latest evaluation per unique RSN (3,612) inflates the share of <= 75 scores from 3.35% to 5.78% and nearly doubles confirmed unit counts from 330,292 to 650,753.",
            "Zero single-building defamation guardrail: All individual street addresses and building-level RSN identifiers are stripped from published findings; all metrics are aggregated by score tier, property type, or municipal ward.",
        ],
    }

    return findings, address_blocklist


def render_markdown(f: dict[str, Any]) -> str:
    ep = f["episode"]
    src = f["sources"]
    hm = f["headline_metrics"]
    dedup = f["deduplication_audit"]
    d23_raw = dedup["rubric_2023_current"]["raw_before_dedup"]
    d23_uni = dedup["rubric_2023_current"]["dedup_latest_per_rsn"]
    dpre_uni = dedup["rubric_pre_2023_legacy"]["dedup_latest_per_rsn"]
    dall_uni = dedup["combined_all_time_2017_to_current"]["dedup_latest_per_rsn"]
    paired = f["rubric_shift_and_yearly_audit"]["paired_same_building_comparison"]
    traps = f["data_integrity_and_traps"]

    lines: list[str] = [
        f"# Episode 6 Evidence: {ep['title']} (RentSafeTO Apartment Building Evaluations)",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        (
            f"- **2023 to current dataset:** `{src['apartment_evaluations_2023_current']['dataset_slug']}` "
            f"(package `{src['apartment_evaluations_2023_current']['package_id']}`), resource "
            f"`{src['apartment_evaluations_2023_current']['resource_id']}` "
            f"(`{src['apartment_evaluations_2023_current']['resource_name']}`, CKAN `last_modified`: "
            f"`{src['apartment_evaluations_2023_current']['resource_last_modified']}`, raw rows: "
            f"**{src['apartment_evaluations_2023_current']['row_count']:,}**, unique RSNs: "
            f"**{src['apartment_evaluations_2023_current']['unique_rsns']:,}**, SHA-256 "
            f"`{src['apartment_evaluations_2023_current']['sha256']}`)"
        ),
        (
            f"- **Pre-2023 legacy dataset:** `{src['apartment_evaluations_pre_2023']['dataset_slug']}`, resource "
            f"`{src['apartment_evaluations_pre_2023']['resource_id']}` "
            f"(`{src['apartment_evaluations_pre_2023']['resource_name']}`, CKAN `last_modified`: "
            f"`{src['apartment_evaluations_pre_2023']['resource_last_modified']}`, raw rows: "
            f"**{src['apartment_evaluations_pre_2023']['row_count']:,}**, unique RSNs: "
            f"**{src['apartment_evaluations_pre_2023']['unique_rsns']:,}**, SHA-256 "
            f"`{src['apartment_evaluations_pre_2023']['sha256']}`)"
        ),
        (
            f"- **Official 25-ward reference:** `{src['ward_names_reference']['dataset_slug']}`, resource "
            f"`{src['ward_names_reference']['resource_id']}` (`{src['ward_names_reference']['resource_name']}`, "
            f"SHA-256 `{src['ward_names_reference']['sha256']}`)"
        ),
        (
            f"- **Evaluation date windows:** 2023+ `{src['apartment_evaluations_2023_current']['evaluation_date_window']['min']}` "
            f"to `{src['apartment_evaluations_2023_current']['evaluation_date_window']['max']}`; "
            f"Pre-2023 `{src['apartment_evaluations_pre_2023']['evaluation_date_window']['min']}` "
            f"to `{src['apartment_evaluations_pre_2023']['evaluation_date_window']['max']}`"
        ),
        f"- **Licence attribution:** {f['attribution']['licence']}",
        f"- **Non-affiliation:** {f['attribution']['non_affiliation']}",
        "",
        "## Headline verified numbers",
        "",
        f"- **2023+ deduplicated building universe:** **{hm['eval_2023plus_unique_buildings_rsn']:,}** unique apartment buildings (`RSN`) covering **{hm['eval_2023plus_confirmed_units_dedup']:,}** confirmed rental units (deduplicated from **{hm['eval_2023plus_raw_rows']:,}** raw evaluation rows / {hm['eval_2023plus_confirmed_units_raw_naive']:,} naive unit sum)",
        f"- **Why a 75% score is a trap:** Under the 2023+ rubric, the median building scores **{hm['eval_2023plus_dedup_median_score']}** (mean **{hm['eval_2023plus_dedup_mean_score']}**, p25 **{hm['eval_2023plus_dedup_p25_score']}**, p75 **{hm['eval_2023plus_dedup_p75_score']}**, p90 **{hm['eval_2023plus_dedup_p90_score']}**). Only **{hm['eval_2023plus_dedup_count_le_75']}** of {hm['eval_2023plus_unique_buildings_rsn']:,} buildings (**{hm['eval_2023plus_dedup_pct_le_75']}%**, {hm['eval_2023plus_dedup_units_le_75']:,} units) score **<= 75**, giving a 75 score a midpoint percentile rank of **{hm['eval_2023plus_dedup_percentile_rank_of_75']}** (bottom 3.35% of Toronto apartment buildings)",
        f"- **Score inflation at the top:** **{hm['eval_2023plus_dedup_count_ge_90']:,}** buildings (**{hm['eval_2023plus_dedup_pct_ge_90']}%**, {hm['eval_2023plus_dedup_units_ge_90']:,} units) score **90 or higher**, while only **{hm['eval_2023plus_dedup_count_lt_80']}** (**{hm['eval_2023plus_dedup_pct_lt_80']}%**) score below 80 and only **{hm['eval_2023plus_dedup_count_le_50']}** ({d23_uni['pct_le_50']}%) hit the <= 50 Building Audit threshold",
        f"- **Paired 2023 rubric jump:** Across **{paired['buildings_evaluated_under_both_rubrics']:,}** identical buildings evaluated under both rubrics, scores jumped by a median of **+{paired['median_delta_points']} points** (mean **+{paired['mean_delta_points']}**), from a Pre-2023 median of **{paired['pre_2023_latest_median']}** to **{paired['rubric_2023plus_latest_median']}**; **{paired['buildings_increased_pct']}%** of buildings saw their score rise",
        f"- **Common-area blind spot:** All **50** rubric items inspect exteriors, common areas, or 8 administrative logs/plans (0 inside-unit items). **{hm['common_area_pests_perfect_3_pct']}%** of buildings score a perfect 3/3 on `COMMON AREA PESTS`, **{hm['elevator_maintenance_perfect_3_pct']}%** score 3/3 on `ELEVATOR MAINTENANCE`, and **{hm['reactive_score_zero_pct']}%** have zero reactive penalty",
        "",
        "## Deduplication audit: raw evaluations vs. latest per unique RSN",
        "",
        "| Cohort | Rows / Buildings | Min | p05 | p10 | p25 | Median | Mean | p75 | p90 | Max | <= 75 (%) | < 80 (%) | >= 90 (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| 2023+ RAW (all rows) | {d23_raw['count']:,} | {d23_raw['min']:.0f} | {d23_raw['p05']:.1f} | {d23_raw['p10']:.1f} | {d23_raw['p25']:.1f} | {d23_raw['median_p50']:.1f} | {d23_raw['mean']:.2f} | {d23_raw['p75']:.1f} | {d23_raw['p90']:.1f} | {d23_raw['max']:.0f} | {d23_raw['count_le_75']:,} ({d23_raw['pct_le_75']}%) | {d23_raw['count_lt_80']:,} ({d23_raw['pct_lt_80']}%) | {d23_raw['count_ge_90']:,} ({d23_raw['pct_ge_90']}%) |",
        f"| **2023+ DEDUP (latest RSN)** | **{d23_uni['count']:,}** | **{d23_uni['min']:.0f}** | **{d23_uni['p05']:.1f}** | **{d23_uni['p10']:.1f}** | **{d23_uni['p25']:.1f}** | **{d23_uni['median_p50']:.1f}** | **{d23_uni['mean']:.2f}** | **{d23_uni['p75']:.1f}** | **{d23_uni['p90']:.1f}** | **{d23_uni['max']:.0f}** | **{d23_uni['count_le_75']:,} ({d23_uni['pct_le_75']}%)** | **{d23_uni['count_lt_80']:,} ({d23_uni['pct_lt_80']}%)** | **{d23_uni['count_ge_90']:,} ({d23_uni['pct_ge_90']}%)** |",
        f"| Pre-2023 DEDUP (latest RSN) | {dpre_uni['count']:,} | {dpre_uni['min']:.0f} | {dpre_uni['p05']:.1f} | {dpre_uni['p10']:.1f} | {dpre_uni['p25']:.1f} | {dpre_uni['median_p50']:.1f} | {dpre_uni['mean']:.2f} | {dpre_uni['p75']:.1f} | {dpre_uni['p90']:.1f} | {dpre_uni['max']:.0f} | {dpre_uni['count_le_75']:,} ({dpre_uni['pct_le_75']}%) | {dpre_uni['count_lt_80']:,} ({dpre_uni['pct_lt_80']}%) | {dpre_uni['count_ge_90']:,} ({dpre_uni['pct_ge_90']}%) |",
        f"| All-time 2017-2026 DEDUP | {dall_uni['count']:,} | {dall_uni['min']:.0f} | {dall_uni['p05']:.1f} | {dall_uni['p10']:.1f} | {dall_uni['p25']:.1f} | {dall_uni['median_p50']:.1f} | {dall_uni['mean']:.2f} | {dall_uni['p75']:.1f} | {dall_uni['p90']:.1f} | {dall_uni['max']:.0f} | {dall_uni['count_le_75']:,} ({dall_uni['pct_le_75']}%) | {dall_uni['count_lt_80']:,} ({dall_uni['pct_lt_80']}%) | {dall_uni['count_ge_90']:,} ({dall_uni['pct_ge_90']}%) |",
        "",
        "## Score distribution buckets (2023+ latest evaluation per unique RSN)",
        "",
        "| Score Bucket | Buildings | Building Share | Confirmed Units | Unit Share |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for b in f["score_distribution_2023_dedup"]["buckets"]:
        lines.append(
            f"| {b['bucket']} | {b['buildings']:,} | {b['share_of_buildings_pct']:.2f}% "
            f"| {b['confirmed_units']:,} | {b['share_of_units_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Property type split (2023+ latest evaluation per unique RSN)",
            "",
            "| Property Type | Buildings | Confirmed Units | Median | Mean | p10 | <= 75 (%) | < 80 (%) | >= 90 (%) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for pt in f["property_type_breakdown_2023_dedup"]:
        d = pt["score_distribution"]
        lines.append(
            f"| {pt['property_type']} | {pt['buildings']:,} | {pt['confirmed_units']:,} "
            f"| {d['median_p50']:.1f} | {d['mean']:.2f} | {d['p10']:.1f} "
            f"| {d['count_le_75']:,} ({d['pct_le_75']}%) | {d['count_lt_80']:,} ({d['pct_lt_80']}%) "
            f"| {d['count_ge_90']:,} ({d['pct_ge_90']}%) |"
        )

    lines.extend(
        [
            "",
            "## Year-by-year evaluation scores across rubric eras (2017 to 2026)",
            "",
            "| Rubric | Eval Year | Evaluations | Median Score | Mean Score | <= 75 (%) | >= 90 (%) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in f["rubric_shift_and_yearly_audit"]["yearly_raw_pre_2023"]:
        lines.append(
            f"| Pre-2023 | {r['evaluation_year']} | {r['evaluations']:,} | {r['median_score']:.1f} "
            f"| {r['mean_score']:.2f} | {r['pct_le_75']:.2f}% | {r['pct_ge_90']:.2f}% |"
        )
    for r in f["rubric_shift_and_yearly_audit"]["yearly_raw_2023_current"]:
        lines.append(
            f"| 2023+ | {r['evaluation_year']} | {r['evaluations']:,} | {r['median_score']:.1f} "
            f"| {r['mean_score']:.2f} | {r['pct_le_75']:.2f}% | {r['pct_ge_90']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Common-area evaluation sub-scores (2023+ rubric, 0 to 3 scale)",
            "",
            f["common_area_subscores_2023_dedup"]["scope_note"],
            "",
            "### Featured common-area vs. tenant-pain-point sub-scores",
            "",
            "| Sub-Score Item | Category | Evaluated Buildings | Mean (of 3.0) | Perfect 3/3 (%) | Score <= 1 (%) |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in f["common_area_subscores_2023_dedup"]["featured_subscores"]:
        lines.append(
            f"| `{r['item']}` | {r['category']} | {r['buildings_evaluated']:,} ({r['evaluated_pct']}%) "
            f"| {r['mean_score_out_of_3']:.3f} | {r['pct_perfect_3']:.2f}% | {r['pct_score_le_1']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Top 10 wards by share of buildings scoring <= 75 (2023+ dedup)",
            "",
            "| Rank | Ward | Buildings | Confirmed Units | Median | Mean | <= 75 (%) | >= 90 (%) |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for w in f["ward_breakdown_2023_dedup"][:10]:
        lines.append(
            f"| {w['rank_by_pct_le_75']} | {w['ward_number']}: {w['ward_name']} | {w['buildings']:,} "
            f"| {w['confirmed_units']:,} | {w['median_score']:.1f} | {w['mean_score']:.2f} "
            f"| {w['count_le_75']} ({w['pct_le_75']:.2f}%) | {w['count_ge_90']} ({w['pct_ge_90']:.2f}%) |"
        )

    lines.extend(
        [
            "",
            "## Data integrity audit and caveats",
            "",
            f"- **Malformed `YEAR EVALUATED` rows in 2023+ CSV:** {traps['malformed_year_evaluated_rows_2023']} (`{traps['malformed_year_evaluated_values_2023']}`)",
            f"- **Rows where `CURRENT BUILDING EVAL SCORE != PROACTIVE + REACTIVE`:** {traps['score_ne_proactive_plus_reactive_rows_2023']}",
            f"- **Blank `YEAR_EVALUATED` rows in Pre-2023 CSV:** {traps['blank_year_evaluated_rows_pre_2023']:,} (all resolved via `EVALUATION_COMPLETED_ON`)",
            f"- **Bylaw scope check (2023+ dedup):** {traps['scope_check_storeys_lt_3_in_2023_dedup']} buildings with < 3 storeys; {traps['scope_check_units_lt_10_in_2023_dedup']} buildings with < 10 units",
            "",
        ]
    )
    for c in f["caveats"]:
        lines.append(f"- {c}")

    lines.extend(["", "## Attribution", "", f["attribution"]["licence"], ""])
    return "\n".join(lines)


def verify_findings(
    findings: dict[str, Any],
    json_text: str,
    md_text: str,
    address_blocklist: list[str],
) -> None:
    hm = findings["headline_metrics"]
    dedup = findings["deduplication_audit"]

    # 1. Deduplication & magnitude assertions
    assert hm["eval_2023plus_raw_rows"] > hm["eval_2023plus_unique_buildings_rsn"] > 3_000
    assert hm["eval_2023plus_confirmed_units_dedup"] > 300_000
    assert hm["eval_2023plus_confirmed_units_raw_naive"] > hm["eval_2023plus_confirmed_units_dedup"]

    # 2. Bucket sum equals unique building count
    bucket_sum = sum(b["buildings"] for b in findings["score_distribution_2023_dedup"]["buckets"])
    assert bucket_sum == hm["eval_2023plus_unique_buildings_rsn"], (
        f"Bucket sum mismatch: {bucket_sum} != {hm['eval_2023plus_unique_buildings_rsn']}"
    )

    # 3. Ward sum equals unique building count
    ward_sum = sum(w["buildings"] for w in findings["ward_breakdown_2023_dedup"])
    assert ward_sum == hm["eval_2023plus_unique_buildings_rsn"], (
        f"Ward sum mismatch: {ward_sum} != {hm['eval_2023plus_unique_buildings_rsn']}"
    )

    # 4. Property type sum equals unique building count
    pt_sum = sum(p["buildings"] for p in findings["property_type_breakdown_2023_dedup"])
    assert pt_sum == hm["eval_2023plus_unique_buildings_rsn"], (
        f"Property type sum mismatch: {pt_sum} != {hm['eval_2023plus_unique_buildings_rsn']}"
    )

    # 5. Re-inspection bias check (raw <= 75 share exceeds deduplicated <= 75 share)
    assert dedup["rubric_2023_current"]["raw_before_dedup"]["pct_le_75"] > (
        dedup["rubric_2023_current"]["dedup_latest_per_rsn"]["pct_le_75"]
    )

    # 6. Strict zero-defamation check (no low-scoring street addresses leaked)
    upper_json = json_text.upper()
    upper_md = md_text.upper()
    for addr in address_blocklist:
        assert addr not in upper_json, f"Building address leaked in JSON: {addr}"
        assert addr not in upper_md, f"Building address leaked in Markdown: {addr}"

    # 7. Formatting, identity firewall, and attribution checks
    assert "\u2014" not in json_text, "Em dash found in JSON output"
    assert "\u2014" not in md_text, "Em dash found in Markdown output"
    lower_json = json_text.lower()
    lower_md = md_text.lower()
    for token in FIREWALL_FORBIDDEN:
        assert token not in lower_json, f"Identity firewall violation in JSON: {token}"
        assert token not in lower_md, f"Identity firewall violation in Markdown: {token}"
    assert ATTRIBUTION in json_text and ATTRIBUTION in md_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Build EP06 Toronto RentSafeTO findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN files.")
    args = parser.parse_args()

    findings, address_blocklist = build_findings(refresh=args.refresh)

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = FINDINGS_DIR / "ep06_rentsafe_75_trap.json"
    md_path = FINDINGS_DIR / "ep06_rentsafe_75_trap.md"

    json_text = json.dumps(findings, indent=2, allow_nan=False) + "\n"
    md_text = render_markdown(findings)

    verify_findings(findings, json_text, md_text, address_blocklist)

    json_path.write_text(json_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")

    hm = findings["headline_metrics"]
    print(f"Wrote {json_path} ({len(json_text):,} bytes)")
    print(f"Wrote {md_path} ({len(md_text):,} bytes)")
    print(
        f"Verified EP06: 2023+ raw={hm['eval_2023plus_raw_rows']:,} -> dedup={hm['eval_2023plus_unique_buildings_rsn']:,} "
        f"buildings ({hm['eval_2023plus_confirmed_units_dedup']:,} units), "
        f"median={hm['eval_2023plus_dedup_median_score']}, mean={hm['eval_2023plus_dedup_mean_score']}, "
        f"<=75={hm['eval_2023plus_dedup_count_le_75']} ({hm['eval_2023plus_dedup_pct_le_75']}%), "
        f"<80={hm['eval_2023plus_dedup_count_lt_80']} ({hm['eval_2023plus_dedup_pct_lt_80']}%), "
        f">=90={hm['eval_2023plus_dedup_count_ge_90']:,} ({hm['eval_2023plus_dedup_pct_ge_90']}%), "
        f"zero-defamation checks passed ({len(address_blocklist)} low-scoring addresses blocked)."
    )


if __name__ == "__main__":
    main()
