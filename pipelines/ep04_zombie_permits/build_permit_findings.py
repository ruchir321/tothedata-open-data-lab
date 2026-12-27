#!/usr/bin/env python3
"""Reproducible Episode 4 ETL: The 1987 Zombie Permit Tower (Toronto Building Permits).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. building-permits-active-permits (active building permits CSV)
  2. building-permits-cleared-permits (cleared permits since 2017 CSV + 2000-2016 CSV)
  3. ward-profiles-25-ward-model (25-WardNames-Numbers XLSX for official 25-ward names)

Outputs:
  - findings/ep04_zombie_permits.json
  - findings/ep04_zombie_permits.md

Run from repository root:
  uv run python pipelines/ep04_zombie_permits/build_permit_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep04_zombie_permits/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep04_zombie_permits"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

ACTIVE_DATASET_SLUG = "building-permits-active-permits"
ACTIVE_RESOURCE_ID = "dfce3b7b-4f17-4a9d-9155-5e390a5ffa97"
ACTIVE_RAW_FILENAME = "active_permits.csv"

CLEARED_DATASET_SLUG = "building-permits-cleared-permits"
CLEARED_2017_RESOURCE_ID = "b41c3e9e-4d2d-4b09-a789-9569d8da407c"
CLEARED_2017_RAW_FILENAME = "cleared_permits_since_2017.csv"
CLEARED_2000_RESOURCE_ID = "c647bdae-0127-425e-86e6-2d88ff0e2adf"
CLEARED_2000_RAW_FILENAME = "cleared_permits_2000_2016.csv"

WARD_DATASET_SLUG = "ward-profiles-25-ward-model"
WARD_NAMES_RESOURCE_ID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"
WARD_NAMES_RAW_FILENAME = "25_ward_names_numbers.xlsx"

PROJ_STEM_RE = re.compile(r"^(\d{2}\s+\d{6})")
WARD_GRID_RE = re.compile(r"^([A-Z])(\d{2})(\d{2})$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FSA_RE = re.compile(r"^[A-Z]\d[A-Z]$")

OLDEST_PERMIT_MIN_YEAR = 1970
OLDEST_PERMIT_MIN_AGE_YEARS = 15.0
OLDEST_PERMIT_MAX_AGE_YEARS = 75.0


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


def duration_summary(series: pd.Series) -> dict[str, Any]:
    clean = series.dropna()
    if len(clean) == 0:
        return {
            "count": 0,
            "median_days": None,
            "mean_days": None,
            "p75_days": None,
            "p90_days": None,
            "median_years": None,
            "mean_years": None,
            "p90_years": None,
        }
    med = float(clean.median())
    mean = float(clean.mean())
    p75 = float(clean.quantile(0.75))
    p90 = float(clean.quantile(0.90))
    return {
        "count": int(len(clean)),
        "median_days": round(med, 1),
        "mean_days": round(mean, 1),
        "p75_days": round(p75, 1),
        "p90_days": round(p90, 1),
        "median_years": round(med / 365.25, 2),
        "mean_years": round(mean / 365.25, 2),
        "p90_years": round(p90 / 365.25, 2),
    }


def parse_permit_dates(df: pd.DataFrame) -> pd.DataFrame:
    df["app_dt"] = pd.to_datetime(df["APPLICATION_DATE"], errors="coerce", format="mixed")
    df["iss_dt"] = pd.to_datetime(df["ISSUED_DATE"], errors="coerce", format="mixed")
    df["comp_dt"] = pd.to_datetime(df["COMPLETED_DATE"], errors="coerce", format="mixed")
    df["app_year"] = df["app_dt"].dt.year
    df["iss_year"] = df["iss_dt"].dt.year
    df["wait_days"] = (df["iss_dt"] - df["app_dt"]).dt.days
    return df


def build_anonymized_descriptor(
    structure_type: str,
    work: str,
    permit_type: str,
    ward_num: int | None,
    ward_name: str | None,
    postal_fsa: str,
) -> str:
    struct_label = structure_type if structure_type and structure_type != "Unknown" else permit_type
    work_label = work if work and work != "Unknown" else "building work"
    loc_parts: list[str] = []
    if ward_num is not None and ward_name:
        loc_parts.append(f"Ward {ward_num} ({ward_name})")
    if postal_fsa:
        loc_parts.append(f"FSA {postal_fsa}")
    loc_text = ", ".join(loc_parts) if loc_parts else "Toronto (location redacted)"
    return f"{struct_label} - {work_label} in {loc_text} (street address anonymized)"


def _build_dynamic_caveats(
    *,
    pre20_df: pd.DataFrame,
    pre_2020: int,
    iss_act_stats: dict[str, Any],
    iss_comb_stats: dict[str, Any],
    units_created_raw: int,
    units_created_proj_dedup: int,
    units_created_pre2020_proj: int,
    units_created_addr_floor: int,
    units_created_geoid_floor: int,
    oldest_active_permit: dict[str, Any],
    act: pd.DataFrame,
    legacy_ward_rows: int,
) -> list[str]:
    inspection_pct = pct(int((pre20_df["STATUS"] == "Inspection").sum()), pre_2020)
    pre20_unit_share = pct(units_created_pre2020_proj, units_created_proj_dedup)

    oldest_year = oldest_active_permit["application_date"][:4]
    loc_parts: list[str] = []
    if oldest_active_permit.get("ward_number") is not None and oldest_active_permit.get("ward_name"):
        loc_parts.append(f"Ward {oldest_active_permit['ward_number']} ({oldest_active_permit['ward_name']})")
    if oldest_active_permit.get("postal_fsa"):
        loc_parts.append(f"3-character postal FSA ({oldest_active_permit['postal_fsa']})")
    if len(loc_parts) == 2:
        oldest_loc_desc = f"{loc_parts[0]}, and {loc_parts[1]}"
    elif len(loc_parts) == 1:
        oldest_loc_desc = loc_parts[0]
    else:
        oldest_loc_desc = "anonymized location metadata"

    dec25_mask = (act["app_year"] < 2000) & (act["iss_dt"].dt.month == 12) & (act["iss_dt"].dt.day == 25)
    dec25_dates = sorted({str(ts.date()) for ts in act.loc[dec25_mask, "iss_dt"].dropna()})
    if dec25_dates:
        sample_dates = ", ".join(dec25_dates[:3])
        legacy_caveat = (
            f"Legacy dates and codes: pre-amalgamation Dec 25 issued dates in active legacy rows "
            f"({sample_dates}) likely reflect database migration placeholders; "
            f"{legacy_ward_rows:,} active rows retain legacy WARD_GRID ward numbers above 25."
        )
    else:
        legacy_caveat = (
            f"Legacy dates and codes: {legacy_ward_rows:,} active rows retain legacy WARD_GRID ward numbers above 25."
        )

    return [
        (
            f"Open permits are unclosed administrative files, not necessarily active construction sites. "
            f"{inspection_pct:.2f}% of pre-2020 active permits sit in Inspection status, where construction "
            f"may have finished years ago without a final closure sign-off."
        ),
        (
            f"Survivorship bias: measuring 2025-2026 issuance wait times from active permits alone gives a "
            f"{iss_act_stats['median_days']:.1f}-day median ({iss_act_stats['p90_days']:.1f}-day p90), "
            f"whereas combining active and cleared permits lowers the true median to "
            f"{iss_comb_stats['median_days']:.1f} days ({iss_comb_stats['p90_days']:.1f}-day p90)."
        ),
        (
            f"Residential unit deduplication: summing raw active permit rows yields {units_created_raw:,} "
            f"dwelling units created; project-stem deduplication yields {units_created_proj_dedup:,} "
            f"(of which {pre20_unit_share:.2f}% belong to pre-2020 applications). Address-level and "
            f"GEO_ID-level floors are lower ({units_created_addr_floor:,} and {units_created_geoid_floor:,}) "
            f"because some master-planned multi-tower sites share one GEO_ID while some revised "
            f"re-applications also reuse a GEO_ID."
        ),
        (
            f"Privacy guardrail: private residential street addresses are stripped from all outputs. "
            f"The {oldest_year} oldest active permit is reported only by permit metadata, {oldest_loc_desc}."
        ),
        legacy_caveat,
    ]


def build_findings(refresh: bool = False) -> tuple[dict[str, Any], list[dict[str, str]]]:
    pull_dt = datetime.now(timezone.utc)
    pull_date = pull_dt.strftime("%Y-%m-%d")
    pull_timestamp_utc = pull_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    ref_ts = pd.Timestamp(pull_date)

    # Fetch CKAN metadata
    active_pkg = fetch_ckan_package(ACTIVE_DATASET_SLUG)
    active_res = next(r for r in active_pkg["resources"] if r["id"] == ACTIVE_RESOURCE_ID)

    cleared_pkg = fetch_ckan_package(CLEARED_DATASET_SLUG)
    cleared_2017_res = next(r for r in cleared_pkg["resources"] if r["id"] == CLEARED_2017_RESOURCE_ID)
    cleared_2000_res = next(r for r in cleared_pkg["resources"] if r["id"] == CLEARED_2000_RESOURCE_ID)

    ward_pkg = fetch_ckan_package(WARD_DATASET_SLUG)
    ward_res = next(r for r in ward_pkg["resources"] if r["id"] == WARD_NAMES_RESOURCE_ID)

    # Download or reuse cached raw files
    active_csv = RAW_DIR / ACTIVE_RAW_FILENAME
    cleared_2017_csv = RAW_DIR / CLEARED_2017_RAW_FILENAME
    cleared_2000_csv = RAW_DIR / CLEARED_2000_RAW_FILENAME
    ward_xlsx = RAW_DIR / WARD_NAMES_RAW_FILENAME

    for url, dest in [
        (active_res["url"], active_csv),
        (cleared_2017_res["url"], cleared_2017_csv),
        (cleared_2000_res["url"], cleared_2000_csv),
        (ward_res["url"], ward_xlsx),
    ]:
        if refresh or not dest.exists():
            download_file(url, dest)

    active_sha256 = sha256_file(active_csv)
    cleared_2017_sha256 = sha256_file(cleared_2017_csv)
    cleared_2000_sha256 = sha256_file(cleared_2000_csv)
    ward_sha256 = sha256_file(ward_xlsx)

    official_wards = load_official_ward_names(ward_xlsx)

    # Load CSVs
    act = pd.read_csv(active_csv, dtype=str, keep_default_na=False, low_memory=False)
    clr17 = pd.read_csv(cleared_2017_csv, dtype=str, keep_default_na=False, low_memory=False)
    clr00 = pd.read_csv(cleared_2000_csv, dtype=str, keep_default_na=False, low_memory=False)

    act_rows = int(len(act))
    clr17_rows = int(len(clr17))
    clr00_rows = int(len(clr00))

    # Parse dates per file BEFORE concatenation (clr00 has timestamps; clr17/act have YYYY-MM-DD)
    act = parse_permit_dates(act)
    clr17 = parse_permit_dates(clr17)
    clr00 = parse_permit_dates(clr00)

    # Combine cleared datasets and remove exact cross-file duplicates
    common_cols = [c for c in clr00.columns if c in clr17.columns]
    clr_combined_raw = pd.concat(
        [
            clr00[common_cols].assign(_source="cleared_2000_2016"),
            clr17[common_cols].assign(_source="cleared_since_2017"),
        ],
        ignore_index=True,
    )
    clr_exact_dups = int(
        clr_combined_raw.duplicated(
            subset=["PERMIT_NUM", "REVISION_NUM", "PERMIT_TYPE", "app_dt", "comp_dt"]
        ).sum()
    )
    clr = clr_combined_raw.drop_duplicates(
        subset=["PERMIT_NUM", "REVISION_NUM", "PERMIT_TYPE", "app_dt", "comp_dt"],
        keep="last",
    ).copy()
    clr_dedup_rows = int(len(clr))

    # Active age & cleared completion duration
    act["age_days"] = (ref_ts - act["app_dt"]).dt.days
    clr["comp_days"] = (clr["comp_dt"] - clr["app_dt"]).dt.days
    clr17["comp_days"] = (clr17["comp_dt"] - clr17["app_dt"]).dt.days

    # Data-trap audits
    future_comp_rows = int((clr["comp_dt"] > ref_ts).sum())
    future_comp_max_raw = (
        str(clr.loc[clr["comp_dt"] > ref_ts, "comp_dt"].max().date())
        if future_comp_rows > 0
        else None
    )
    neg_wait_active = int((act["wait_days"] < 0).sum())
    neg_wait_cleared = int((clr["wait_days"] < 0).sum())
    neg_comp_cleared = int((clr["comp_days"] < 0).sum())

    # Cross-dataset overlap audit
    act_k2 = set(zip(act["PERMIT_NUM"], act["REVISION_NUM"]))
    clr_k2 = set(zip(clr["PERMIT_NUM"], clr["REVISION_NUM"]))
    overlap_pnum_rev = len(act_k2 & clr_k2)

    act_k3 = set(zip(act["PERMIT_NUM"], act["REVISION_NUM"], act["PERMIT_TYPE"]))
    clr_k3 = set(zip(clr["PERMIT_NUM"], clr["REVISION_NUM"], clr["PERMIT_TYPE"]))
    overlap_pnum_rev_type = len(act_k3 & clr_k3)

    # Numeric fields on active permits
    act["units_created"] = pd.to_numeric(act["DWELLING_UNITS_CREATED"], errors="coerce").fillna(0)
    act["units_lost"] = pd.to_numeric(act["DWELLING_UNITS_LOST"], errors="coerce").fillna(0)
    act["cost_num"] = pd.to_numeric(
        act["EST_CONST_COST"].str.replace(r"[^0-9.-]", "", regex=True), errors="coerce"
    )
    act["proj_stem"] = act["PERMIT_NUM"].str.extract(PROJ_STEM_RE)[0].fillna(act["PERMIT_NUM"])
    act["addr_key"] = (
        act["STREET_NUM"].str.strip().str.upper()
        + " "
        + act["STREET_NAME"].str.strip().str.upper()
        + " "
        + act["STREET_TYPE"].str.strip().str.upper()
        + " "
        + act["STREET_DIRECTION"].str.strip().str.upper()
    ).str.replace(r"\s+", " ", regex=True).str.strip()

    # Redacted / non-numeric EST_CONST_COST audit
    redacted_cost_rows = int(
        act["EST_CONST_COST"].str.contains("DO NOT|DISCLOSE", case=False, na=False).sum()
    )
    non_numeric_cost_rows = int(act["cost_num"].isna().sum())
    active_cost_sum_billions = round(float(act["cost_num"].dropna().sum()) / 1e9, 2)

    # Project-deduplicated unit counts (active)
    units_created_raw = int(act["units_created"].sum())
    units_lost_raw = int(act["units_lost"].sum())

    units_created_by_pnum = int(act.groupby("PERMIT_NUM")["units_created"].max().sum())
    units_lost_by_pnum = int(act.groupby("PERMIT_NUM")["units_lost"].max().sum())

    proj_act = (
        act.groupby("proj_stem")
        .agg(
            min_app_year=("app_year", "min"),
            units_created=("units_created", "max"),
            units_lost=("units_lost", "max"),
            permit_rows=("PERMIT_NUM", "size"),
        )
        .reset_index()
    )
    units_created_proj_dedup = int(proj_act["units_created"].sum())
    units_lost_proj_dedup = int(proj_act["units_lost"].sum())
    unique_active_projects = int(len(proj_act))
    projects_creating_units = int((proj_act["units_created"] > 0).sum())

    units_created_pre2020_proj = int(proj_act.loc[proj_act["min_app_year"] < 2020, "units_created"].sum())
    units_created_2020plus_proj = int(proj_act.loc[proj_act["min_app_year"] >= 2020, "units_created"].sum())

    # Site/address conservative floor checks (for full transparency on multi-tower vs re-applied GEO_IDs)
    units_created_addr_floor = int(act.groupby("addr_key")["units_created"].max().sum())
    non_blank_geo = act[act["GEO_ID"].str.strip() != ""]
    units_created_geoid_floor = int(non_blank_geo.groupby("GEO_ID")["units_created"].max().sum())
    blank_geoid_rows = int((act["GEO_ID"].str.strip() == "").sum())

    # Project-deduplicated units in cleared_since_2017 by status
    clr17["units_created"] = pd.to_numeric(clr17["DWELLING_UNITS_CREATED"], errors="coerce").fillna(0)
    clr17["units_lost"] = pd.to_numeric(clr17["DWELLING_UNITS_LOST"], errors="coerce").fillna(0)
    clr17["proj_stem"] = clr17["PERMIT_NUM"].str.extract(PROJ_STEM_RE)[0].fillna(clr17["PERMIT_NUM"])

    clr17_units_by_status: dict[str, dict[str, int]] = {}
    for st in ["Closed", "Closed - Dormant", "Cancelled"]:
        sub = clr17[clr17["STATUS"] == st]
        clr17_units_by_status[st] = {
            "rows": int(len(sub)),
            "unique_projects": int(sub["proj_stem"].nunique()),
            "units_created_raw_sum": int(sub["units_created"].sum()),
            "units_created_project_dedup": int(sub.groupby("proj_stem")["units_created"].max().sum()),
            "units_lost_project_dedup": int(sub.groupby("proj_stem")["units_lost"].max().sum()),
        }

    # Active age cohorts & zombie backlog
    pre_2000 = int((act["app_year"] < 2000).sum())
    y2000_2009 = int(((act["app_year"] >= 2000) & (act["app_year"] <= 2009)).sum())
    y2010_2014 = int(((act["app_year"] >= 2010) & (act["app_year"] <= 2014)).sum())
    y2015_2019 = int(((act["app_year"] >= 2015) & (act["app_year"] <= 2019)).sum())
    y2020_2024 = int(((act["app_year"] >= 2020) & (act["app_year"] <= 2024)).sum())
    y2025_2026 = int((act["app_year"] >= 2025).sum())

    pre_2020 = int((act["app_year"] < 2020).sum())
    pre_2015 = int((act["app_year"] < 2015).sum())
    pre_2010 = int((act["app_year"] < 2010).sum())

    min_app_year = int(act["app_dt"].min().year) if act["app_dt"].notna().any() else 1999
    pre_2000_label = f"Pre-2000 ({min_app_year}-1999)" if min_app_year < 2000 else "Pre-2000"
    age_cohorts = [
        {"cohort": pre_2000_label, "active_permits": pre_2000, "share_pct": pct(pre_2000, act_rows)},
        {"cohort": "2000-2009", "active_permits": y2000_2009, "share_pct": pct(y2000_2009, act_rows)},
        {"cohort": "2010-2014", "active_permits": y2010_2014, "share_pct": pct(y2010_2014, act_rows)},
        {"cohort": "2015-2019", "active_permits": y2015_2019, "share_pct": pct(y2015_2019, act_rows)},
        {"cohort": "2020-2024", "active_permits": y2020_2024, "share_pct": pct(y2020_2024, act_rows)},
        {"cohort": "2025-2026", "active_permits": y2025_2026, "share_pct": pct(y2025_2026, act_rows)},
    ]

    # Parse WARD_GRID into 25-ward model
    wg = act["WARD_GRID"].str.extract(WARD_GRID_RE)
    act["wg_district"] = wg[0]
    act["wg_ward_num"] = pd.to_numeric(wg[1], errors="coerce")
    valid_25_ward_mask = (act["wg_ward_num"] >= 1) & (act["wg_ward_num"] <= 25)
    legacy_ward_rows = int((act["wg_ward_num"] > 25).sum())
    unparsed_ward_rows = int(act["wg_ward_num"].isna().sum())

    ward_rows: list[dict[str, Any]] = []
    act_25 = act[valid_25_ward_mask].copy()
    act_25["ward_int"] = act_25["wg_ward_num"].astype(int)
    for wn in range(1, 26):
        sub = act_25[act_25["ward_int"] == wn]
        cnt = int(len(sub))
        pre20_cnt = int((sub["app_year"] < 2020).sum())
        ward_rows.append(
            {
                "ward_number": wn,
                "ward_name": official_wards[wn],
                "active_permits": cnt,
                "share_of_25_wards_pct": pct(cnt, int(len(act_25))),
                "pre_2020_active_permits": pre20_cnt,
                "pre_2020_share_of_ward_pct": pct(pre20_cnt, cnt),
                "median_age_years": round(float(sub["age_days"].median()) / 365.25, 2) if cnt else 0.0,
            }
        )
    ward_rows.sort(key=lambda r: (-r["active_permits"], r["ward_number"]))
    for rank, r in enumerate(ward_rows, start=1):
        r["rank"] = rank

    # Anonymized oldest 10 active permits (strictly zero street address / GEO_ID / builder leakage)
    oldest_df = act[act["app_dt"].notna()].sort_values(["app_dt", "PERMIT_NUM"]).head(10)
    oldest_anonymized: list[dict[str, Any]] = []
    pii_blocklist: list[dict[str, str]] = []

    for _, row in oldest_df.iterrows():
        s_num = str(row["STREET_NUM"]).strip()
        s_name = str(row["STREET_NAME"]).strip()
        if s_num and s_name:
            pii_blocklist.append(
                {
                    "permit_num": str(row["PERMIT_NUM"]),
                    "street_address": f"{s_num} {s_name}".upper(),
                    "street_name": s_name.upper(),
                }
            )
        wn_val = row["wg_ward_num"]
        wn_int = int(wn_val) if pd.notna(wn_val) and 1 <= int(wn_val) <= 25 else None
        wname = official_wards.get(wn_int) if wn_int is not None else None
        fsa = str(row["POSTAL"]).strip().upper()[:3]
        age_d = int(row["age_days"])
        oldest_anonymized.append(
            {
                "permit_num": str(row["PERMIT_NUM"]).strip(),
                "revision_num": str(row["REVISION_NUM"]).strip(),
                "application_date": str(row["app_dt"].date()),
                "issued_date": str(row["iss_dt"].date()) if pd.notna(row["iss_dt"]) else None,
                "age_days": age_d,
                "age_years": round(age_d / 365.25, 2),
                "status": str(row["STATUS"]).strip(),
                "permit_type": str(row["PERMIT_TYPE"]).strip(),
                "structure_type": str(row["STRUCTURE_TYPE"]).strip(),
                "work": str(row["WORK"]).strip(),
                "postal_fsa": fsa,
                "ward_number": wn_int,
                "ward_name": wname,
                "anonymized_descriptor": build_anonymized_descriptor(
                    str(row["STRUCTURE_TYPE"]).strip(),
                    str(row["WORK"]).strip(),
                    str(row["PERMIT_TYPE"]).strip(),
                    wn_int,
                    wname,
                    fsa,
                ),
            }
        )

    if not oldest_anonymized:
        raise RuntimeError("No active permits with valid APPLICATION_DATE found")
    oldest_active_permit = oldest_anonymized[0]

    # Survivorship bias analysis: wait time (app -> issued) for permits ISSUED in 2025-2026
    act_iss_2526 = act[
        (act["iss_dt"] >= "2025-01-01")
        & (act["iss_dt"] <= ref_ts)
        & (act["wait_days"] >= 0)
        & (act["wait_days"] <= 3650)
    ]
    clr_iss_2526 = clr[
        (clr["iss_dt"] >= "2025-01-01")
        & (clr["iss_dt"] <= ref_ts)
        & (clr["wait_days"] >= 0)
        & (clr["wait_days"] <= 3650)
    ]
    comb_iss_2526 = pd.concat([act_iss_2526[["wait_days"]], clr_iss_2526[["wait_days"]]], ignore_index=True)

    iss_act_stats = duration_summary(act_iss_2526["wait_days"])
    iss_clr_stats = duration_summary(clr_iss_2526["wait_days"])
    iss_comb_stats = duration_summary(comb_iss_2526["wait_days"])

    # Wait time (app -> issued) for permits APPLIED in 2025-2026
    act_app_2526 = act[
        (act["app_dt"] >= "2025-01-01")
        & (act["app_dt"] <= ref_ts)
        & (act["iss_dt"].notna())
        & (act["wait_days"] >= 0)
        & (act["wait_days"] <= 3650)
    ]
    clr_app_2526 = clr[
        (clr["app_dt"] >= "2025-01-01")
        & (clr["app_dt"] <= ref_ts)
        & (clr["iss_dt"].notna())
        & (clr["wait_days"] >= 0)
        & (clr["wait_days"] <= 3650)
    ]
    comb_app_2526 = pd.concat([act_app_2526[["wait_days"]], clr_app_2526[["wait_days"]]], ignore_index=True)

    app_act_stats = duration_summary(act_app_2526["wait_days"])
    app_clr_stats = duration_summary(clr_app_2526["wait_days"])
    app_comb_stats = duration_summary(comb_app_2526["wait_days"])

    # Application-year cohort table (2015-2026)
    cohort_years: list[dict[str, Any]] = []
    for yr in range(2015, 2027):
        ay = act[act["app_year"] == yr]
        cy = clr[clr["app_year"] == yr]
        a_cnt = int(len(ay))
        c_cnt = int(len(cy))
        tot = a_cnt + c_cnt

        aw = ay[(ay["wait_days"] >= 0) & (ay["wait_days"] <= 3650)]["wait_days"]
        cw = cy[(cy["wait_days"] >= 0) & (cy["wait_days"] <= 3650)]["wait_days"]
        combw = pd.concat([aw, cw], ignore_index=True)
        cc = cy[(cy["comp_days"] >= 0) & (cy["comp_dt"] <= ref_ts)]["comp_days"]

        c_closed = int((cy["STATUS"] == "Closed").sum())
        c_dormant = int((cy["STATUS"] == "Closed - Dormant").sum())
        c_cancelled = int((cy["STATUS"] == "Cancelled").sum())

        cohort_years.append(
            {
                "application_year": yr,
                "active_permits": a_cnt,
                "cleared_permits": c_cnt,
                "total_permits": tot,
                "still_open_pct": pct(a_cnt, tot),
                "cleared_closed_count": c_closed,
                "cleared_dormant_count": c_dormant,
                "cleared_cancelled_count": c_cancelled,
                "active_only_median_wait_days": round(float(aw.median()), 1) if len(aw) else None,
                "cleared_only_median_wait_days": round(float(cw.median()), 1) if len(cw) else None,
                "combined_median_wait_days": round(float(combw.median()), 1) if len(combw) else None,
                "cleared_median_completion_days": round(float(cc.median()), 1) if len(cc) else None,
            }
        )

    # Cleared since 2017 completion duration by status vs Active age
    clr17_valid = clr17[(clr17["comp_days"] >= 0) & (clr17["comp_dt"] <= ref_ts)]
    cleared_duration_by_status = {
        st: duration_summary(clr17_valid.loc[clr17_valid["STATUS"] == st, "comp_days"])
        for st in ["Closed", "Closed - Dormant", "Cancelled"]
    }
    active_age_summary = duration_summary(act["age_days"])

    # Status, permit type, and structure type breakdowns (active all vs pre-2020)
    pre20_df = act[act["app_year"] < 2020]
    active_status_breakdown = [
        {"status": str(k), "count": int(v), "share_pct": pct(int(v), act_rows)}
        for k, v in act["STATUS"].value_counts().head(10).items()
    ]
    pre20_status_breakdown = [
        {"status": str(k), "count": int(v), "share_pct": pct(int(v), pre_2020)}
        for k, v in pre20_df["STATUS"].value_counts().head(10).items()
    ]
    pre20_permit_types = [
        {"permit_type": str(k), "count": int(v), "share_pct": pct(int(v), pre_2020)}
        for k, v in pre20_df["PERMIT_TYPE"].value_counts().head(10).items()
    ]
    pre20_structure_types = [
        {"structure_type": str(k), "count": int(v), "share_pct": pct(int(v), pre_2020)}
        for k, v in pre20_df["STRUCTURE_TYPE"].value_counts().head(10).items()
    ]

    findings: dict[str, Any] = {
        "episode": {
            "id": "EP04",
            "slug": "ep04-1987-zombie-permits",
            "title": "The 1987 Zombie Permit Tower",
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
            "active_permits": {
                "dataset_slug": ACTIVE_DATASET_SLUG,
                "package_id": active_pkg["id"],
                "package_last_refreshed": active_pkg.get("last_refreshed"),
                "resource_id": active_res["id"],
                "resource_name": active_res["name"],
                "resource_last_modified": active_res.get("last_modified"),
                "download_url": active_res["url"],
                "raw_filename": f"data/raw/ep04_zombie_permits/{ACTIVE_RAW_FILENAME}",
                "sha256": active_sha256,
                "row_count": act_rows,
                "application_date_window": {
                    "min": str(act["app_dt"].min().date()),
                    "max": str(act["app_dt"].max().date()),
                },
                "issued_date_window": {
                    "min": str(act["iss_dt"].min().date()),
                    "max": str(act["iss_dt"].max().date()),
                },
            },
            "cleared_permits_since_2017": {
                "dataset_slug": CLEARED_DATASET_SLUG,
                "package_id": cleared_pkg["id"],
                "package_last_refreshed": cleared_pkg.get("last_refreshed"),
                "resource_id": cleared_2017_res["id"],
                "resource_name": cleared_2017_res["name"],
                "resource_last_modified": cleared_2017_res.get("last_modified"),
                "download_url": cleared_2017_res["url"],
                "raw_filename": f"data/raw/ep04_zombie_permits/{CLEARED_2017_RAW_FILENAME}",
                "sha256": cleared_2017_sha256,
                "row_count": clr17_rows,
                "application_date_window": {
                    "min": str(clr17["app_dt"].min().date()),
                    "max": str(clr17["app_dt"].max().date()),
                },
                "completed_date_window_valid": {
                    "min": str(clr17.loc[clr17["comp_dt"] <= ref_ts, "comp_dt"].min().date()),
                    "max": str(clr17.loc[clr17["comp_dt"] <= ref_ts, "comp_dt"].max().date()),
                },
            },
            "cleared_permits_2000_2016": {
                "dataset_slug": CLEARED_DATASET_SLUG,
                "package_id": cleared_pkg["id"],
                "package_last_refreshed": cleared_pkg.get("last_refreshed"),
                "resource_id": cleared_2000_res["id"],
                "resource_name": cleared_2000_res["name"],
                "resource_last_modified": cleared_2000_res.get("last_modified"),
                "download_url": cleared_2000_res["url"],
                "raw_filename": f"data/raw/ep04_zombie_permits/{CLEARED_2000_RAW_FILENAME}",
                "sha256": cleared_2000_sha256,
                "row_count": clr00_rows,
                "application_date_window": {
                    "min": str(clr00["app_dt"].min().date()),
                    "max": str(clr00["app_dt"].max().date()),
                },
                "completed_date_window": {
                    "min": str(clr00["comp_dt"].min().date()),
                    "max": str(clr00["comp_dt"].max().date()),
                },
            },
            "ward_names_reference": {
                "dataset_slug": WARD_DATASET_SLUG,
                "package_id": ward_pkg["id"],
                "resource_id": ward_res["id"],
                "resource_name": ward_res["name"],
                "resource_last_modified": ward_res.get("last_modified"),
                "raw_filename": f"data/raw/ep04_zombie_permits/{WARD_NAMES_RAW_FILENAME}",
                "sha256": ward_sha256,
                "official_wards_loaded": len(official_wards),
            },
        },
        "headline_metrics": {
            "active_permits_total": act_rows,
            "cleared_permits_combined_dedup": clr_dedup_rows,
            "cleared_permits_since_2017": clr17_rows,
            "cleared_permits_2000_2016": clr00_rows,
            "total_permit_rows_analyzed": act_rows + clr_dedup_rows,
            "active_pre_2020_count": pre_2020,
            "active_pre_2020_pct": pct(pre_2020, act_rows),
            "active_pre_2015_count": pre_2015,
            "active_pre_2015_pct": pct(pre_2015, act_rows),
            "active_pre_2010_count": pre_2010,
            "active_pre_2010_pct": pct(pre_2010, act_rows),
            "active_pre_2000_count": pre_2000,
            "active_pre_2000_pct": pct(pre_2000, act_rows),
            "active_median_age_years": active_age_summary["median_years"],
            "cleared_closed_median_duration_years": cleared_duration_by_status["Closed"]["median_years"],
            "cleared_dormant_count_since_2017": cleared_duration_by_status["Closed - Dormant"]["count"],
            "cleared_dormant_median_duration_years": cleared_duration_by_status["Closed - Dormant"]["median_years"],
            "wait_2025_2026_issued_active_only_median_days": iss_act_stats["median_days"],
            "wait_2025_2026_issued_cleared_only_median_days": iss_clr_stats["median_days"],
            "wait_2025_2026_issued_combined_median_days": iss_comb_stats["median_days"],
            "wait_2025_2026_issued_active_only_p90_days": iss_act_stats["p90_days"],
            "wait_2025_2026_issued_combined_p90_days": iss_comb_stats["p90_days"],
            "active_dwelling_units_created_project_dedup": units_created_proj_dedup,
            "active_dwelling_units_created_pre_2020_proj_dedup": units_created_pre2020_proj,
            "active_dwelling_units_created_pre_2020_pct": pct(units_created_pre2020_proj, units_created_proj_dedup),
            "active_dwelling_units_lost_project_dedup": units_lost_proj_dedup,
        },
        "oldest_active_permit_anonymized": oldest_active_permit,
        "oldest_10_active_permits_anonymized": oldest_anonymized,
        "survivorship_bias_audit": {
            "explanation": (
                "Fast, simple building permits finish inspections and exit building-permits-active-permits "
                "into building-permits-cleared-permits. Measuring application-to-issuance wait times from "
                "the active file alone overstates typical wait times."
            ),
            "issued_2025_2026_wait_days": {
                "active_only": iss_act_stats,
                "cleared_only": iss_clr_stats,
                "combined_active_plus_cleared": iss_comb_stats,
                "active_only_median_bias_days": round(
                    iss_act_stats["median_days"] - iss_comb_stats["median_days"], 1
                ),
                "active_only_median_bias_pct": pct(
                    iss_act_stats["median_days"] - iss_comb_stats["median_days"],
                    iss_comb_stats["median_days"],
                ),
                "active_only_p90_bias_days": round(
                    iss_act_stats["p90_days"] - iss_comb_stats["p90_days"], 1
                ),
                "active_only_p90_bias_pct": pct(
                    iss_act_stats["p90_days"] - iss_comb_stats["p90_days"],
                    iss_comb_stats["p90_days"],
                ),
            },
            "applied_2025_2026_issued_wait_days": {
                "active_only": app_act_stats,
                "cleared_only": app_clr_stats,
                "combined_active_plus_cleared": app_comb_stats,
            },
            "active_age_vs_cleared_duration": {
                "active_all_age_as_of_pull_date": active_age_summary,
                "cleared_since_2017_duration_by_status": cleared_duration_by_status,
            },
            "application_year_cohorts_2015_2026": cohort_years,
        },
        "dwelling_unit_deduplication": {
            "primary_method": (
                "Project-stem deduplication (max DWELLING_UNITS_CREATED per YY NNNNNN stem across trade "
                "permits and revisions) removes within-project double-counting while preserving distinct "
                "towers/phases on multi-building sites that share one GEO_ID."
            ),
            "active_permits": {
                "unique_projects": unique_active_projects,
                "projects_creating_units": projects_creating_units,
                "raw_row_sum_units_created": units_created_raw,
                "permit_num_dedup_units_created": units_created_by_pnum,
                "project_stem_dedup_units_created": units_created_proj_dedup,
                "duplicates_removed_by_project_stem": units_created_raw - units_created_proj_dedup,
                "address_level_conservative_floor_units_created": units_created_addr_floor,
                "geoid_nonblank_conservative_floor_units_created": units_created_geoid_floor,
                "blank_geoid_rows": blank_geoid_rows,
                "raw_row_sum_units_lost": units_lost_raw,
                "permit_num_dedup_units_lost": units_lost_by_pnum,
                "project_stem_dedup_units_lost": units_lost_proj_dedup,
                "project_stem_dedup_units_created_pre_2020": units_created_pre2020_proj,
                "project_stem_dedup_units_created_2020_plus": units_created_2020plus_proj,
                "pre_2020_unit_share_pct": pct(units_created_pre2020_proj, units_created_proj_dedup),
            },
            "cleared_since_2017_by_status": clr17_units_by_status,
        },
        "active_backlog_breakdown": {
            "by_application_cohort": age_cohorts,
            "all_active_status_top10": active_status_breakdown,
            "pre_2020_status_top10": pre20_status_breakdown,
            "pre_2020_permit_types_top10": pre20_permit_types,
            "pre_2020_structure_types_top10": pre20_structure_types,
            "by_ward_25_model": ward_rows,
            "ward_grid_audit": {
                "mapped_to_25_wards_rows": int(valid_25_ward_mask.sum()),
                "legacy_ward_gt_25_rows": legacy_ward_rows,
                "blank_or_unparsed_ward_grid_rows": unparsed_ward_rows,
            },
        },
        "data_integrity_and_traps": {
            "cleared_cross_file_exact_duplicates_removed": clr_exact_dups,
            "active_and_cleared_overlap_permit_rev": overlap_pnum_rev,
            "active_and_cleared_overlap_permit_rev_type": overlap_pnum_rev_type,
            "active_and_cleared_overlap_note": (
                "Most (PERMIT_NUM, REVISION_NUM) overlaps are closed Conditional Permits sharing a "
                "permit number with the active full building permit."
            ),
            "future_dated_completed_date_rows_excluded": future_comp_rows,
            "future_dated_completed_date_max_raw": future_comp_max_raw,
            "negative_wait_days_active_excluded": neg_wait_active,
            "negative_wait_days_cleared_excluded": neg_wait_cleared,
            "negative_completion_days_cleared_excluded": neg_comp_cleared,
            "redacted_est_const_cost_rows": redacted_cost_rows,
            "non_numeric_est_const_cost_rows": non_numeric_cost_rows,
            "active_est_const_cost_valid_sum_billions": active_cost_sum_billions,
        },
        "caveats": _build_dynamic_caveats(
            pre20_df=pre20_df,
            pre_2020=pre_2020,
            iss_act_stats=iss_act_stats,
            iss_comb_stats=iss_comb_stats,
            units_created_raw=units_created_raw,
            units_created_proj_dedup=units_created_proj_dedup,
            units_created_pre2020_proj=units_created_pre2020_proj,
            units_created_addr_floor=units_created_addr_floor,
            units_created_geoid_floor=units_created_geoid_floor,
            oldest_active_permit=oldest_active_permit,
            act=act,
            legacy_ward_rows=legacy_ward_rows,
        ),
    }

    return findings, pii_blocklist


def render_markdown(f: dict[str, Any]) -> str:
    ep = f["episode"]
    src = f["sources"]
    hm = f["headline_metrics"]
    sb = f["survivorship_bias_audit"]
    iss = sb["issued_2025_2026_wait_days"]
    ud = f["dwelling_unit_deduplication"]["active_permits"]
    old = f["oldest_active_permit_anonymized"]
    traps = f["data_integrity_and_traps"]

    lines: list[str] = [
        f"# Episode 4 Evidence: {ep['title']} (Toronto Building Permits)",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        (
            f"- **Active permits dataset:** `{src['active_permits']['dataset_slug']}` "
            f"(package `{src['active_permits']['package_id']}`), resource `{src['active_permits']['resource_id']}` "
            f"(`{src['active_permits']['resource_name']}`, CKAN `last_modified`: `{src['active_permits']['resource_last_modified']}`, "
            f"rows: **{src['active_permits']['row_count']:,}**, SHA-256 `{src['active_permits']['sha256']}`)"
        ),
        (
            f"- **Cleared permits (2017 to present):** `{src['cleared_permits_since_2017']['dataset_slug']}` "
            f"(package `{src['cleared_permits_since_2017']['package_id']}`), resource `{src['cleared_permits_since_2017']['resource_id']}` "
            f"(`{src['cleared_permits_since_2017']['resource_name']}`, CKAN `last_modified`: `{src['cleared_permits_since_2017']['resource_last_modified']}`, "
            f"rows: **{src['cleared_permits_since_2017']['row_count']:,}**, SHA-256 `{src['cleared_permits_since_2017']['sha256']}`)"
        ),
        (
            f"- **Cleared permits (2000 to 2016 archive):** `{src['cleared_permits_2000_2016']['dataset_slug']}`, "
            f"resource `{src['cleared_permits_2000_2016']['resource_id']}` "
            f"(`{src['cleared_permits_2000_2016']['resource_name']}`, CKAN `last_modified`: `{src['cleared_permits_2000_2016']['resource_last_modified']}`, "
            f"rows: **{src['cleared_permits_2000_2016']['row_count']:,}**, SHA-256 `{src['cleared_permits_2000_2016']['sha256']}`)"
        ),
        (
            f"- **Official 25-ward reference:** `{src['ward_names_reference']['dataset_slug']}`, "
            f"resource `{src['ward_names_reference']['resource_id']}` "
            f"(`{src['ward_names_reference']['resource_name']}`, SHA-256 `{src['ward_names_reference']['sha256']}`)"
        ),
        (
            f"- **Active application window:** `{src['active_permits']['application_date_window']['min']}` "
            f"to `{src['active_permits']['application_date_window']['max']}`"
        ),
        (
            f"- **Cleared completion window (valid):** `{src['cleared_permits_2000_2016']['completed_date_window']['min']}` "
            f"to `{src['cleared_permits_since_2017']['completed_date_window_valid']['max']}`"
        ),
        f"- **Licence attribution:** {f['attribution']['licence']}",
        f"- **Non-affiliation:** {f['attribution']['non_affiliation']}",
        "",
        "## Headline verified numbers",
        "",
        f"- **Total permit rows analyzed (active + deduplicated cleared):** **{hm['total_permit_rows_analyzed']:,}** ({hm['active_permits_total']:,} active + {hm['cleared_permits_combined_dedup']:,} cleared)",
        f"- **Pre-2020 active backlog:** **{hm['active_pre_2020_count']:,}** of {hm['active_permits_total']:,} active permits (**{hm['active_pre_2020_pct']}%**) were applied for before 2020 (**{hm['active_pre_2015_count']:,}** or **{hm['active_pre_2015_pct']}%** before 2015; **{hm['active_pre_2010_count']:,}** or **{hm['active_pre_2010_pct']}%** before 2010; **{hm['active_pre_2000_count']:,}** before 2000)",
        f"- **Oldest still-active permit (anonymized):** `{old['permit_num']}` applied `{old['application_date']}` (**{old['age_years']} years** open), status `{old['status']}`, descriptor: {old['anonymized_descriptor']}",
        f"- **Active age vs. cleared completion duration:** Still-active permits have a median age of **{hm['active_median_age_years']} years** ({sb['active_age_vs_cleared_duration']['active_all_age_as_of_pull_date']['median_days']:,.1f} days), compared with **{hm['cleared_closed_median_duration_years']} years** ({sb['active_age_vs_cleared_duration']['cleared_since_2017_duration_by_status']['Closed']['median_days']:,.1f} days) for normally `Closed` permits since 2017",
        f"- **Administrative dormant cleanups since 2017:** **{hm['cleared_dormant_count_since_2017']:,}** permits were cleared as `Closed - Dormant` at a median age of **{hm['cleared_dormant_median_duration_years']} years**",
        f"- **Survivorship-bias-corrected 2025-2026 issuance wait:** Combining active and cleared permits issued in 2025-2026 (`n = {iss['combined_active_plus_cleared']['count']:,}`) yields a median wait of **{iss['combined_active_plus_cleared']['median_days']} days** (p90 **{iss['combined_active_plus_cleared']['p90_days']} days**), compared with **{iss['active_only']['median_days']} days** (p90 **{iss['active_only']['p90_days']} days**) from active permits alone (+{iss['active_only_median_bias_days']} days / +{iss['active_only_median_bias_pct']}% median overstatement)",
        f"- **Project-deduplicated active housing pipeline:** **{ud['project_stem_dedup_units_created']:,}** proposed dwelling units created across **{ud['unique_projects']:,}** unique active projects (removing {ud['duplicates_removed_by_project_stem']:,} within-project duplicate units from the raw sum of {ud['raw_row_sum_units_created']:,}); **{ud['project_stem_dedup_units_created_pre_2020']:,}** units (**{ud['pre_2020_unit_share_pct']}%**) come from pre-2020 applications",
        "",
        "## Survivorship bias audit: active vs. cleared wait times",
        "",
        "### Permits issued in 2025-2026 (application date to issued date)",
        "",
        "| Cohort | Permits Issued | Median Wait (Days) | Mean Wait (Days) | 75th Pct (Days) | 90th Pct (Days) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        f"| Active-only (biased) | {iss['active_only']['count']:,} | {iss['active_only']['median_days']} | {iss['active_only']['mean_days']} | {iss['active_only']['p75_days']} | {iss['active_only']['p90_days']} |",
        f"| Cleared-only | {iss['cleared_only']['count']:,} | {iss['cleared_only']['median_days']} | {iss['cleared_only']['mean_days']} | {iss['cleared_only']['p75_days']} | {iss['cleared_only']['p90_days']} |",
        f"| **Combined (Active + Cleared)** | **{iss['combined_active_plus_cleared']['count']:,}** | **{iss['combined_active_plus_cleared']['median_days']}** | **{iss['combined_active_plus_cleared']['mean_days']}** | **{iss['combined_active_plus_cleared']['p75_days']}** | **{iss['combined_active_plus_cleared']['p90_days']}** |",
        "",
        "### Active permit age vs. cleared permit completion duration (since 2017)",
        "",
        "| Permit Group | Count | Median Days | Median Years | 90th Pct Years |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| All currently active permits (age as of {ep['pull_date']}) | {sb['active_age_vs_cleared_duration']['active_all_age_as_of_pull_date']['count']:,} | {sb['active_age_vs_cleared_duration']['active_all_age_as_of_pull_date']['median_days']:,.1f} | {sb['active_age_vs_cleared_duration']['active_all_age_as_of_pull_date']['median_years']} | {sb['active_age_vs_cleared_duration']['active_all_age_as_of_pull_date']['p90_years']} |",
    ]

    for st in ["Closed", "Closed - Dormant", "Cancelled"]:
        d = sb["active_age_vs_cleared_duration"]["cleared_since_2017_duration_by_status"][st]
        lines.append(
            f"| Cleared since 2017: `{st}` (application to completion) | {d['count']:,} | {d['median_days']:,.1f} | {d['median_years']} | {d['p90_years']} |"
        )

    lines.extend(
        [
            "",
            "### Application-year cohorts (2015 to 2026): open share and wait times",
            "",
            "| App Year | Active | Cleared | Total | Still Open % | Active Median Wait | Cleared Median Wait | Combined Median Wait | Cleared Median Completion |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in sb["application_year_cohorts_2015_2026"]:
        lines.append(
            f"| {row['application_year']} | {row['active_permits']:,} | {row['cleared_permits']:,} | {row['total_permits']:,} "
            f"| {row['still_open_pct']:.2f}% | {row['active_only_median_wait_days']}d | {row['cleared_only_median_wait_days']}d "
            f"| {row['combined_median_wait_days']}d | {row['cleared_median_completion_days']}d |"
        )

    lines.extend(
        [
            "",
            "## Residential dwelling unit deduplication",
            "",
            "| Aggregation Level (Active Permits) | Dwelling Units Created | Notes |",
            "| --- | ---: | --- |",
            f"| Raw row sum (naive, double-counted) | {ud['raw_row_sum_units_created']:,} | Sums repeated values across revisions and trade permits (PLB, HVA, DRN, BLD) |",
            f"| Deduplicated by `PERMIT_NUM` (max) | {ud['permit_num_dedup_units_created']:,} | Collapses revision rows (`REVISION_NUM`) |",
            f"| **Deduplicated by project stem (`YY NNNNNN` max)** | **{ud['project_stem_dedup_units_created']:,}** | **Primary project-level metric ({ud['unique_projects']:,} projects; {ud['project_stem_dedup_units_created_pre_2020']:,} or {ud['pre_2020_unit_share_pct']}% pre-2020)** |",
            f"| Conservative floor by normalized street address (max) | {ud['address_level_conservative_floor_units_created']:,} | Collapses multi-phase towers sharing one street address |",
            f"| Conservative floor by non-blank `GEO_ID` (max) | {ud['geoid_nonblank_conservative_floor_units_created']:,} | Excludes {ud['blank_geoid_rows']:,} blank-GEO_ID rows and collapses multi-tower blocks |",
            "",
            "## Active backlog age cohorts",
            "",
            "| Application Cohort | Active Permits | Share of Active |",
            "| --- | ---: | ---: |",
        ]
    )
    for c in f["active_backlog_breakdown"]["by_application_cohort"]:
        lines.append(f"| {c['cohort']} | {c['active_permits']:,} | {c['share_pct']:.2f}% |")

    lines.extend(
        [
            "",
            "## Oldest 10 still-active permits (strictly anonymized)",
            "",
            "All private street numbers, street names, `GEO_ID`s, and free-text descriptions are stripped.",
            "",
            "| Permit Num | App Date | Issued Date | Age (Years) | Status | Permit Type | Structure | Ward / FSA |",
            "| --- | --- | --- | ---: | --- | --- | --- | --- |",
        ]
    )
    for item in f["oldest_10_active_permits_anonymized"]:
        loc = (
            f"Ward {item['ward_number']} ({item['ward_name']}), {item['postal_fsa']}"
            if item["ward_number"] is not None
            else item["postal_fsa"]
        )
        lines.append(
            f"| `{item['permit_num']}` | {item['application_date']} | {item['issued_date'] or 'N/A'} "
            f"| {item['age_years']} | {item['status']} | {item['permit_type']} | {item['structure_type']} | {loc} |"
        )

    lines.extend(
        [
            "",
            "## Pre-2020 active backlog by status (top 6)",
            "",
            "| Status | Pre-2020 Active Permits | Share of Pre-2020 |",
            "| --- | ---: | ---: |",
        ]
    )
    for st in f["active_backlog_breakdown"]["pre_2020_status_top10"][:6]:
        lines.append(f"| {st['status']} | {st['count']:,} | {st['share_pct']:.2f}% |")

    lines.extend(
        [
            "",
            "## Top 10 wards by active permits (25-ward model via `WARD_GRID`)",
            "",
            f"Mapped rows: {f['active_backlog_breakdown']['ward_grid_audit']['mapped_to_25_wards_rows']:,} "
            f"(excluded {f['active_backlog_breakdown']['ward_grid_audit']['legacy_ward_gt_25_rows']:,} legacy ward > 25 rows "
            f"and {f['active_backlog_breakdown']['ward_grid_audit']['blank_or_unparsed_ward_grid_rows']:,} blank/unparsed rows).",
            "",
            "| Rank | Ward | Active Permits | Pre-2020 Active | Pre-2020 Share | Median Age (Years) |",
            "| ---: | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for w in f["active_backlog_breakdown"]["by_ward_25_model"][:10]:
        lines.append(
            f"| {w['rank']} | {w['ward_number']}: {w['ward_name']} | {w['active_permits']:,} "
            f"| {w['pre_2020_active_permits']:,} | {w['pre_2020_share_of_ward_pct']:.2f}% | {w['median_age_years']} |"
        )

    lines.extend(
        [
            "",
            "## Data integrity audit and caveats",
            "",
            f"- **Cleared cross-file exact duplicates removed:** {traps['cleared_cross_file_exact_duplicates_removed']:,}",
            f"- **Future-dated `COMPLETED_DATE` rows excluded:** {traps['future_dated_completed_date_rows_excluded']:,} (max raw `{traps['future_dated_completed_date_max_raw']}`)",
            f"- **Negative wait/completion durations excluded:** {traps['negative_wait_days_active_excluded']:,} active wait, {traps['negative_wait_days_cleared_excluded']:,} cleared wait, {traps['negative_completion_days_cleared_excluded']:,} cleared completion",
            f"- **Redacted `EST_CONST_COST` rows (`DO NOT UPDATE OR DELETE`):** {traps['redacted_est_const_cost_rows']:,} (total non-numeric: {traps['non_numeric_est_const_cost_rows']:,})",
            "",
        ]
    )
    for c in f["caveats"]:
        lines.append(f"- {c}")

    lines.extend(["", "## Attribution", "", f["attribution"]["licence"], ""])
    return "\n".join(lines)


def parse_iso_date(value: Any, field_name: str) -> date:
    if not isinstance(value, str) or not ISO_DATE_RE.match(value):
        raise AssertionError(f"Invalid ISO date format for {field_name}: {value!r}")
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise AssertionError(f"Invalid calendar date for {field_name}: {value!r}") from exc


def load_archival_receipt(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def compare_with_archival_receipt(
    findings: dict[str, Any],
    archival_receipt: dict[str, Any] | None,
) -> dict[str, Any]:
    curr_pull_date = findings.get("episode", {}).get("pull_date")
    if archival_receipt is None:
        return {
            "has_archival_receipt": False,
            "archival_pull_date": None,
            "current_pull_date": curr_pull_date,
            "drifted": False,
            "oldest_permit_changed": False,
            "oldest_permit_drift": None,
            "metric_deltas": {},
            "notes": [],
        }

    prev_pull_date = archival_receipt.get("episode", {}).get("pull_date")
    prev_old = archival_receipt.get("oldest_active_permit_anonymized") or {}
    curr_old = findings["oldest_active_permit_anonymized"]

    oldest_permit_changed = any(
        prev_old.get(k) != curr_old.get(k)
        for k in ("permit_num", "application_date", "ward_number", "ward_name")
    )

    oldest_permit_drift: dict[str, Any] | None = None
    notes: list[str] = []
    if oldest_permit_changed:
        shift_days: int | None = None
        prev_date_str = prev_old.get("application_date")
        curr_date_str = curr_old.get("application_date")
        if isinstance(prev_date_str, str) and ISO_DATE_RE.match(prev_date_str):
            try:
                prev_dt = datetime.strptime(prev_date_str, "%Y-%m-%d").date()
                curr_dt = datetime.strptime(curr_date_str, "%Y-%m-%d").date()
                shift_days = (curr_dt - prev_dt).days
            except ValueError:
                shift_days = None
        oldest_permit_drift = {
            "previous_permit_num": prev_old.get("permit_num"),
            "current_permit_num": curr_old.get("permit_num"),
            "previous_application_date": prev_date_str,
            "current_application_date": curr_date_str,
            "previous_ward_number": prev_old.get("ward_number"),
            "current_ward_number": curr_old.get("ward_number"),
            "previous_ward_name": prev_old.get("ward_name"),
            "current_ward_name": curr_old.get("ward_name"),
            "application_date_shift_days": shift_days,
        }
        shift_label = f" ({shift_days:+d} days)" if shift_days is not None else ""
        notes.append(
            f"Oldest active permit shifted from {prev_old.get('permit_num')} "
            f"({prev_date_str}) to {curr_old.get('permit_num')} ({curr_date_str}){shift_label}."
        )

    prev_hm = archival_receipt.get("headline_metrics") or {}
    curr_hm = findings["headline_metrics"]
    metric_deltas: dict[str, int] = {}
    for key in (
        "active_permits_total",
        "cleared_permits_combined_dedup",
        "active_pre_2020_count",
        "active_pre_2000_count",
    ):
        prev_val = prev_hm.get(key)
        curr_val = curr_hm.get(key)
        if isinstance(prev_val, int) and isinstance(curr_val, int):
            metric_deltas[key] = curr_val - prev_val

    if any(delta != 0 for delta in metric_deltas.values()):
        delta_parts = [f"{k}={v:+d}" for k, v in metric_deltas.items() if v != 0]
        notes.append("Headline metric deltas vs archival receipt: " + ", ".join(delta_parts) + ".")

    return {
        "has_archival_receipt": True,
        "archival_pull_date": prev_pull_date,
        "current_pull_date": curr_pull_date,
        "drifted": oldest_permit_changed or any(v != 0 for v in metric_deltas.values()),
        "oldest_permit_changed": oldest_permit_changed,
        "oldest_permit_drift": oldest_permit_drift,
        "metric_deltas": metric_deltas,
        "notes": notes,
    }


def verify_findings(
    findings: dict[str, Any],
    json_text: str,
    md_text: str,
    pii_blocklist: list[dict[str, str]],
    archival_receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    hm = findings["headline_metrics"]
    sb = findings["survivorship_bias_audit"]
    ud = findings["dwelling_unit_deduplication"]["active_permits"]

    # 1. Row count & cohort sum consistency
    assert hm["active_permits_total"] > 100_000, "Unexpectedly low active permits count"
    assert hm["cleared_permits_combined_dedup"] > 800_000, "Unexpectedly low cleared permits count"
    cohort_sum = sum(c["active_permits"] for c in findings["active_backlog_breakdown"]["by_application_cohort"])
    assert cohort_sum == hm["active_permits_total"], f"Cohort sum mismatch: {cohort_sum} != {hm['active_permits_total']}"

    # 2. Survivorship bias direction check (active-only wait must exceed combined wait)
    iss = sb["issued_2025_2026_wait_days"]
    assert iss["active_only"]["median_days"] > iss["combined_active_plus_cleared"]["median_days"], (
        "Expected active-only median wait to exceed combined wait (survivorship bias)"
    )
    assert iss["cleared_only"]["count"] > 10_000, "Cleared 2025-2026 sample unexpectedly small"

    # 3. Unit deduplication monotonicity check
    assert ud["raw_row_sum_units_created"] >= ud["permit_num_dedup_units_created"]
    assert ud["permit_num_dedup_units_created"] >= ud["project_stem_dedup_units_created"]
    assert ud["project_stem_dedup_units_created"] >= ud["address_level_conservative_floor_units_created"]
    assert (
        ud["project_stem_dedup_units_created_pre_2020"] + ud["project_stem_dedup_units_created_2020_plus"]
        == ud["project_stem_dedup_units_created"]
    ), "Pre-2020 + 2020+ unit split does not sum to project-deduplicated total"

    # 4. Oldest active permit live-drift validation and structural invariants
    pull_date = parse_iso_date(findings["episode"]["pull_date"], "episode.pull_date")
    oldest_list = findings["oldest_10_active_permits_anonymized"]
    assert isinstance(oldest_list, list) and 1 <= len(oldest_list) <= 10, (
        f"Expected 1 to 10 oldest active permits, got {type(oldest_list).__name__} len={len(oldest_list) if isinstance(oldest_list, list) else 'N/A'}"
    )
    old = findings["oldest_active_permit_anonymized"]
    assert old == oldest_list[0], "oldest_active_permit_anonymized must equal oldest_10_active_permits_anonymized[0]"

    old_app_date = parse_iso_date(old.get("application_date"), "oldest_active_permit_anonymized.application_date")
    assert OLDEST_PERMIT_MIN_YEAR <= old_app_date.year, (
        f"Oldest active permit date predates Toronto archive floor ({OLDEST_PERMIT_MIN_YEAR}): {old['application_date']}"
    )
    assert old_app_date <= pull_date, (
        f"Oldest active permit date {old['application_date']} is after pull_date {pull_date.isoformat()}"
    )

    active_min_date = findings["sources"]["active_permits"]["application_date_window"]["min"]
    assert old["application_date"] == active_min_date, (
        f"Oldest active permit date {old['application_date']} != active_permits min {active_min_date}"
    )

    expected_age_days = (pull_date - old_app_date).days
    assert isinstance(old.get("age_days"), int) and old["age_days"] == expected_age_days, (
        f"Oldest active permit age_days mismatch: {old.get('age_days')} != {expected_age_days}"
    )
    assert isinstance(old.get("age_years"), (int, float)), f"Invalid oldest permit age_years: {old.get('age_years')!r}"
    assert OLDEST_PERMIT_MIN_AGE_YEARS <= float(old["age_years"]) <= OLDEST_PERMIT_MAX_AGE_YEARS, (
        f"Oldest active permit age_years out of expected multi-decade zombie bounds "
        f"[{OLDEST_PERMIT_MIN_AGE_YEARS}, {OLDEST_PERMIT_MAX_AGE_YEARS}]: {old['age_years']}"
    )
    assert abs(float(old["age_years"]) - round(expected_age_days / 365.25, 2)) <= 0.01, (
        f"Oldest active permit age_years inconsistent with age_days: {old['age_years']} vs {expected_age_days}"
    )

    prev_sort_key: tuple[str, str] | None = None
    for idx, item in enumerate(oldest_list):
        item_app_date = parse_iso_date(
            item.get("application_date"),
            f"oldest_10_active_permits_anonymized[{idx}].application_date",
        )
        assert OLDEST_PERMIT_MIN_YEAR <= item_app_date.year and item_app_date <= pull_date, (
            f"Oldest list item {idx} application_date out of bounds: {item['application_date']}"
        )
        if item.get("issued_date") is not None:
            item_iss_date = parse_iso_date(
                item["issued_date"],
                f"oldest_10_active_permits_anonymized[{idx}].issued_date",
            )
            assert OLDEST_PERMIT_MIN_YEAR <= item_iss_date.year and item_iss_date <= pull_date, (
                f"Oldest list item {idx} issued_date out of bounds: {item['issued_date']}"
            )
        assert isinstance(item.get("permit_num"), str) and item["permit_num"].strip(), (
            f"Oldest list item {idx} missing permit_num"
        )
        assert isinstance(item.get("status"), str) and item["status"].strip(), (
            f"Oldest list item {idx} missing status"
        )
        assert isinstance(item.get("anonymized_descriptor"), str) and item["anonymized_descriptor"].strip(), (
            f"Oldest list item {idx} missing anonymized_descriptor"
        )
        wn = item.get("ward_number")
        wname = item.get("ward_name")
        if wn is None:
            assert wname is None, f"Oldest list item {idx} has ward_name without ward_number: {wname!r}"
        else:
            assert isinstance(wn, int) and 1 <= wn <= 25, f"Oldest list item {idx} invalid ward_number: {wn!r}"
            assert isinstance(wname, str) and wname.strip(), f"Oldest list item {idx} missing ward_name for ward {wn}"
        fsa = item.get("postal_fsa")
        if fsa:
            assert isinstance(fsa, str) and FSA_RE.match(fsa), f"Oldest list item {idx} invalid postal_fsa: {fsa!r}"
        sort_key = (item["application_date"], item["permit_num"])
        if prev_sort_key is not None:
            assert prev_sort_key <= sort_key, (
                f"oldest_10_active_permits_anonymized not sorted at index {idx}: {prev_sort_key} > {sort_key}"
            )
        prev_sort_key = sort_key

    # 5. Strict zero-PII leakage check across BOTH JSON and Markdown outputs
    upper_json = json_text.upper()
    upper_md = md_text.upper()
    ward_names_upper = [
        str(w.get("ward_name", "")).upper()
        for w in findings.get("active_backlog_breakdown", {}).get("by_ward_25_model", [])
    ]
    # Check street names against non-ward fields of oldest permits even if a street shares a ward name.
    sanitized_oldest = []
    for item in oldest_list:
        cleaned = {k: v for k, v in item.items() if k != "ward_name"}
        wname = item.get("ward_name")
        if wname and isinstance(cleaned.get("anonymized_descriptor"), str):
            cleaned["anonymized_descriptor"] = cleaned["anonymized_descriptor"].replace(wname, "")
        sanitized_oldest.append(cleaned)
    oldest_non_ward_upper = json.dumps(sanitized_oldest).upper()
    for entry in pii_blocklist:
        addr = entry["street_address"]
        sname = entry["street_name"]
        assert addr not in upper_json, f"PII leak detected in JSON: {addr}"
        assert addr not in upper_md, f"PII leak detected in Markdown: {addr}"
        if len(sname) >= 5:
            collides_with_ward = any(sname in wn for wn in ward_names_upper)
            if collides_with_ward:
                assert sname not in oldest_non_ward_upper, f"Street name leak detected in permit fields: {sname}"
            else:
                assert sname not in upper_json, f"Street name leak detected in JSON: {sname}"
                assert sname not in upper_md, f"Street name leak detected in Markdown: {sname}"

    # 6. Attribution check
    assert ATTRIBUTION in json_text and ATTRIBUTION in md_text

    # 7. Structured archival receipt comparison (reports live drift without failing on closed legacy permits)
    return compare_with_archival_receipt(findings, archival_receipt)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build EP04 Toronto Building Permits findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN files.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=FINDINGS_DIR,
        help="Directory to write ep04_zombie_permits.{json,md} (defaults to findings/).",
    )
    args = parser.parse_args()

    archival_path = FINDINGS_DIR / "ep04_zombie_permits.json"
    archival_receipt = load_archival_receipt(archival_path)

    findings, pii_blocklist = build_findings(refresh=args.refresh)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    json_path = args.output_dir / "ep04_zombie_permits.json"
    md_path = args.output_dir / "ep04_zombie_permits.md"

    json_text = json.dumps(findings, indent=2) + "\n"
    md_text = render_markdown(findings)

    drift_report = verify_findings(
        findings,
        json_text,
        md_text,
        pii_blocklist,
        archival_receipt=archival_receipt,
    )

    json_path.write_text(json_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")

    hm = findings["headline_metrics"]
    print(f"Wrote {json_path} ({len(json_text):,} bytes)")
    print(f"Wrote {md_path} ({len(md_text):,} bytes)")
    if drift_report["has_archival_receipt"] and drift_report["drifted"]:
        for note in drift_report["notes"]:
            print(f"Archival drift: {note}")
    print(
        f"Verified: active={hm['active_permits_total']:,}, cleared={hm['cleared_permits_combined_dedup']:,}, "
        f"pre2020={hm['active_pre_2020_count']:,} ({hm['active_pre_2020_pct']}%), "
        f"2025-26 median wait active={hm['wait_2025_2026_issued_active_only_median_days']}d "
        f"vs combined={hm['wait_2025_2026_issued_combined_median_days']}d, "
        f"units_dedup={hm['active_dwelling_units_created_project_dedup']:,}, "
        f"PII checks passed ({len(pii_blocklist)} addresses blocked)."
    )


if __name__ == "__main__":
    main()
