#!/usr/bin/env python3
"""Reproducible Issue 01 ETL: TTC Civic Heartbeat ("Three Pulses, One Commute").

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. ttc-subway-delay-data (delays since 2025 + code descriptions)
  2. ttc-streetcar-delay-data (delays since 2025 + code descriptions)
  3. ttc-bus-delay-data (delays since 2025 + code descriptions)
  4. ttc-routes-and-schedules (GTFS snapshot for scheduled trip-volume context)

Applies data-integrity separation rules:
  - Verified date window: 2025-01-01 to 2026-10-31 (22 months; 2026 is 10-month YTD).
  - Separates zero-minute logged rows from nonzero delay rows.
  - Excludes trauma, injury, track-level, medical, emergency-alarm, and
    disorderly-patron/assault/police codes from operational delay narratives,
    recording every excluded code and count under `exclusions`.
  - Separates route-diversion codes (MFDV / MTDV) from standard operational
    delays so diversion durations are not conflated with passenger wait time.
  - Reports both median and mean delay minutes alongside 7x24 (168-slot)
    normalized polyrhythm matrices for subway, streetcar, bus, and bus
    no-operator-available dropouts.

Outputs:
  - findings/issue01_ttc_heartbeat.json
  - findings/issue01_ttc_heartbeat.md

Run from repository root:
  uv run python pipelines/issue01_ttc_heartbeat/build_ttc_heartbeat.py
Pass --refresh to re-download all raw CKAN files into data/raw/issue01_ttc_heartbeat/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "issue01_ttc_heartbeat"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"

WINDOW_START = "2025-01-01"
WINDOW_END = "2026-10-31"

DAYS_ORDER = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
FULL_DAY_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

CKAN_RESOURCES: dict[str, dict[str, str]] = {
    "subway_delays": {
        "dataset_slug": "ttc-subway-delay-data",
        "resource_id": "0b6e5c52-e993-46d6-8d74-8602ee224457",
        "filename": "ttc_subway_delays_since_2025.csv",
    },
    "subway_codes": {
        "dataset_slug": "ttc-subway-delay-data",
        "resource_id": "b2d8f5e0-0997-46b5-8abd-caa685a0290b",
        "filename": "ttc_subway_code_descriptions.csv",
    },
    "streetcar_delays": {
        "dataset_slug": "ttc-streetcar-delay-data",
        "resource_id": "cf2fdd12-6f0e-4644-aae7-0bbfc31df031",
        "filename": "ttc_streetcar_delays_since_2025.csv",
    },
    "streetcar_codes": {
        "dataset_slug": "ttc-streetcar-delay-data",
        "resource_id": "06d13be4-a8b7-4365-ac68-2169de8e0630",
        "filename": "ttc_streetcar_code_descriptions.csv",
    },
    "bus_delays": {
        "dataset_slug": "ttc-bus-delay-data",
        "resource_id": "b5725365-9252-4bfe-b6f4-cda7ddf74341",
        "filename": "ttc_bus_delays_since_2025.csv",
    },
    "bus_codes": {
        "dataset_slug": "ttc-bus-delay-data",
        "resource_id": "874ae66c-9f6f-443f-91e0-1d37d416e0d8",
        "filename": "ttc_bus_code_descriptions.csv",
    },
    "gtfs_schedules": {
        "dataset_slug": "ttc-routes-and-schedules",
        "resource_id": "cfb6b2b8-6191-41e3-bda1-b175c51148cb",
        "filename": "ttc_routes_and_schedules.zip",
    },
}

# Excluded from standard operational delay narratives and polyrhythm matrices.
EXCLUDED_CODE_CATEGORIES: dict[str, str] = {
    # Track-level / Priority One
    "MUPR1": "track_level_or_priority_one",
    "SUUT": "track_level_or_priority_one",
    # Medical / Injury (customers and employees, plus personal-injury collisions)
    "MUIR": "medical_or_injury",
    "MUI": "medical_or_injury",
    "MUIRS": "medical_or_injury",
    "MUIS": "medical_or_injury",
    "MUIE": "medical_or_injury",
    "MTUI": "medical_or_injury",
    "MTUIR": "medical_or_injury",
    "TTOI": "medical_or_injury",
    "MTPI": "medical_or_injury",
    "TTPI": "medical_or_injury",
    "MTIE": "medical_or_injury",
    "MFUI": "medical_or_injury",
    "MFUIR": "medical_or_injury",
    "TFOI": "medical_or_injury",
    "MFPI": "medical_or_injury",
    "TFPI": "medical_or_injury",
    "MFIE": "medical_or_injury",
    # Disorderly patron, assault, threat, police, emergency alarm activations
    "SUDP": "disorderly_assault_or_emergency",
    "SUAP": "disorderly_assault_or_emergency",
    "SUAE": "disorderly_assault_or_emergency",
    "SUSA": "disorderly_assault_or_emergency",
    "SUROB": "disorderly_assault_or_emergency",
    "SUBT": "disorderly_assault_or_emergency",
    "SUSP": "disorderly_assault_or_emergency",
    "SUPOL": "disorderly_assault_or_emergency",
    "SUEAS": "disorderly_assault_or_emergency",
    "MUPAA": "disorderly_assault_or_emergency",
    "STDP": "disorderly_assault_or_emergency",
    "STAP": "disorderly_assault_or_emergency",
    "STAE": "disorderly_assault_or_emergency",
    "STSA": "disorderly_assault_or_emergency",
    "MTPOL": "disorderly_assault_or_emergency",
    "STSP": "disorderly_assault_or_emergency",
    "STEAS": "disorderly_assault_or_emergency",
    "SFDP": "disorderly_assault_or_emergency",
    "SFAP": "disorderly_assault_or_emergency",
    "SFAE": "disorderly_assault_or_emergency",
    "SFSA": "disorderly_assault_or_emergency",
    "SFPOL": "disorderly_assault_or_emergency",
}

# Route diversion codes separated from standard operational wait-time delays.
DIVERSION_CODES: set[str] = {"MFDV", "MTDV"}

# Bus no-operator-available dropout codes.
BUS_NO_OPERATOR_CODES: set[str] = {"TFCNO", "MFESA"}

# Fallback descriptions for codes missing from a single mode's CKAN lookup table.
FALLBACK_CODE_DESCRIPTIONS: dict[str, str] = {
    "MFIE": "INJURED EMPLOYEES",
    "MFDV": "ON DIVERSION",
    "MTDV": "ON DIVERSION",
}

SUBWAY_LINE_TO_GTFS: dict[str, str] = {
    "YU": "1",
    "BD": "2",
    "SHP": "4",
}

SUBWAY_LINE_LABELS: dict[str, str] = {
    "YU": "Line 1 Yonge-University (YU)",
    "BD": "Line 2 Bloor-Danforth (BD)",
    "SHP": "Line 4 Sheppard (SHP)",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_text(text: str) -> str:
    """Normalize mojibake dashes/quotes from CKAN CSVs into plain ASCII punctuation."""
    s = str(text).strip()
    # Fix common UTF-8/CP1252 dash mojibake seen in TTC code tables
    s = s.replace("\u2014", " - ").replace("\u2013", " - ")
    s = s.replace("\u00e2\u0080\u0094", " - ").replace("\u00e2\u0080\u0093", " - ")
    s = s.replace(" \u00e2 ", " - ").replace("\u00e2", "-")
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = re.sub(r"\s+", " ", s).strip()
    return s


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
    with urllib.request.urlopen(req, timeout=180) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)


def ensure_resources(refresh: bool) -> tuple[dict[str, Path], dict[str, dict[str, Any]]]:
    """Fetch CKAN metadata and ensure all required raw files exist locally."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    package_cache: dict[str, dict[str, Any]] = {}
    paths: dict[str, Path] = {}
    provenance: dict[str, dict[str, Any]] = {}

    for key, spec in CKAN_RESOURCES.items():
        slug = spec["dataset_slug"]
        if slug not in package_cache:
            package_cache[slug] = fetch_ckan_package(slug)
        pkg = package_cache[slug]
        res = next(r for r in pkg["resources"] if r["id"] == spec["resource_id"])
        url = res["url"]
        dest = RAW_DIR / spec["filename"]
        if refresh or not dest.exists():
            download_file(url, dest)
        paths[key] = dest
        provenance[key] = {
            "dataset_slug": slug,
            "package_id": pkg["id"],
            "package_title": pkg.get("title"),
            "package_last_refreshed": pkg.get("last_refreshed"),
            "resource_id": res["id"],
            "resource_name": res.get("name"),
            "format": res.get("format"),
            "last_modified": res.get("last_modified"),
            "download_url": url,
            "local_path": dest.relative_to(REPO_ROOT).as_posix(),
            "sha256": sha256_file(dest),
            "size_bytes": dest.stat().st_size,
        }

    return paths, provenance


def load_code_map(path: Path) -> dict[str, str]:
    df = pd.read_csv(path)
    cols = {c.lower().strip(): c for c in df.columns}
    code_col = cols.get("code") or df.columns[1]
    desc_col = cols.get("description") or df.columns[2]
    mapping: dict[str, str] = {}
    for code, desc in zip(df[code_col], df[desc_col]):
        c = str(code).strip()
        if c and c.lower() != "nan":
            mapping[c] = clean_text(desc)
    return mapping


def load_gtfs_context(gtfs_zip: Path) -> dict[str, Any]:
    """Extract scheduled trip-volume context from the TTC GTFS ZIP."""
    with zipfile.ZipFile(gtfs_zip) as zf:
        routes = pd.read_csv(zf.open("routes.txt"))
        trips = pd.read_csv(
            zf.open("trips.txt"), usecols=["route_id", "service_id", "trip_id"]
        )
        cal = pd.read_csv(zf.open("calendar.txt"))

    routes["rsn"] = routes["route_short_name"].astype(str).str.strip()
    routes["route_long_name"] = routes["route_long_name"].astype(str).map(clean_text)

    day_cols = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]
    trips_cal = trips.merge(cal, on="service_id", how="left").merge(
        routes[["route_id", "rsn", "route_long_name", "route_type"]],
        on="route_id",
        how="left",
    )
    trips_cal["weekly_days"] = trips_cal[day_cols].fillna(0).sum(axis=1)

    by_route = (
        trips_cal.groupby(["rsn", "route_long_name", "route_type"], as_index=False)
        .agg(
            weekday_trips=("monday", "sum"),
            saturday_trips=("saturday", "sum"),
            sunday_trips=("sunday", "sum"),
            weekly_trips=("weekly_days", "sum"),
        )
    )

    route_lookup: dict[str, dict[str, Any]] = {}
    for _, r in by_route.iterrows():
        rsn = str(r["rsn"])
        route_lookup[rsn] = {
            "route_short_name": rsn,
            "route_long_name": str(r["route_long_name"]),
            "route_type": int(r["route_type"]),
            "weekday_trips": int(r["weekday_trips"]),
            "saturday_trips": int(r["saturday_trips"]),
            "sunday_trips": int(r["sunday_trips"]),
            "weekly_trips": int(r["weekly_trips"]),
        }

    mode_type_map = {"subway": 1, "streetcar": 0, "bus": 3}
    mode_totals: dict[str, dict[str, int]] = {}
    for mode_name, rtype in mode_type_map.items():
        sub = by_route[by_route["route_type"] == rtype]
        mode_totals[mode_name] = {
            "gtfs_route_count": int(len(sub)),
            "weekday_scheduled_trips": int(sub["weekday_trips"].sum()),
            "saturday_scheduled_trips": int(sub["saturday_trips"].sum()),
            "sunday_scheduled_trips": int(sub["sunday_trips"].sum()),
            "weekly_scheduled_trips": int(sub["weekly_trips"].sum()),
        }

    cal_start = str(int(cal["start_date"].min()))
    cal_end = str(int(cal["end_date"].max()))
    cal_start_iso = f"{cal_start[:4]}-{cal_start[4:6]}-{cal_start[6:8]}"
    cal_end_iso = f"{cal_end[:4]}-{cal_end[4:6]}-{cal_end[6:8]}"

    return {
        "schedule_window_start": cal_start_iso,
        "schedule_window_end": cal_end_iso,
        "total_gtfs_routes": int(len(routes)),
        "mode_totals": mode_totals,
        "route_lookup": route_lookup,
    }


def summarize_delays(series: pd.Series) -> dict[str, Any]:
    if len(series) == 0:
        return {
            "incident_count": 0,
            "total_delay_minutes": 0,
            "total_delay_days": 0.0,
            "median_delay_minutes": 0.0,
            "mean_delay_minutes": 0.0,
            "p90_delay_minutes": 0.0,
            "max_delay_minutes": 0,
        }
    arr = series.to_numpy(dtype=float)
    total_mins = int(round(float(arr.sum())))
    return {
        "incident_count": int(len(arr)),
        "total_delay_minutes": total_mins,
        "total_delay_days": round(total_mins / 1440.0, 2),
        "median_delay_minutes": round(float(np.median(arr)), 1),
        "mean_delay_minutes": round(float(np.mean(arr)), 2),
        "p90_delay_minutes": round(float(np.percentile(arr, 90)), 1),
        "max_delay_minutes": int(round(float(np.max(arr)))),
    }


def build_7x24_matrix(df: pd.DataFrame) -> dict[str, Any]:
    """Compute a 7-day (Mon..Sun) x 24-hour (00..23) count + normalized matrix."""
    counts = np.zeros((7, 24), dtype=int)
    minutes = np.zeros((7, 24), dtype=int)

    valid = df[df["dow_idx"].notna() & df["hour_idx"].notna()]
    if len(valid) > 0:
        grp = valid.groupby(["dow_idx", "hour_idx"])["Min Delay"].agg(["count", "sum"])
        for (d, h), row in grp.iterrows():
            di, hi = int(d), int(h)
            if 0 <= di < 7 and 0 <= hi < 24:
                counts[di, hi] = int(row["count"])
                minutes[di, hi] = int(round(float(row["sum"])))

    max_count = int(counts.max()) if counts.size else 0
    if max_count > 0:
        norm = np.round(counts / float(max_count), 4)
    else:
        norm = np.zeros((7, 24), dtype=float)

    peak_flat = int(np.argmax(counts))
    peak_d, peak_h = divmod(peak_flat, 24)

    min_flat = int(np.argmin(counts))
    min_d, min_h = divmod(min_flat, 24)

    return {
        "days": DAYS_ORDER,
        "hours": list(range(24)),
        "total_incidents_mapped": int(counts.sum()),
        "max_slot_count": max_count,
        "peak_slot": {
            "day": FULL_DAY_NAMES[peak_d],
            "day_index": int(peak_d),
            "hour": int(peak_h),
            "hour_label": f"{peak_h:02d}:00",
            "incident_count": int(counts[peak_d, peak_h]),
            "total_delay_minutes": int(minutes[peak_d, peak_h]),
        },
        "quietest_slot": {
            "day": FULL_DAY_NAMES[min_d],
            "day_index": int(min_d),
            "hour": int(min_h),
            "hour_label": f"{min_h:02d}:00",
            "incident_count": int(counts[min_d, min_h]),
            "total_delay_minutes": int(minutes[min_d, min_h]),
        },
        "counts_7x24": counts.tolist(),
        "normalized_7x24": norm.tolist(),
    }


def extract_gtfs_key(mode: str, line_series: pd.Series) -> pd.Series:
    cleaned = line_series.astype(str).str.strip()
    if mode == "subway":
        return cleaned.map(SUBWAY_LINE_TO_GTFS)
    return cleaned.str.extract(r"^(\d+)", expand=False)


def analyze_mode(
    mode: str,
    csv_path: Path,
    primary_code_map: dict[str, str],
    combined_code_map: dict[str, str],
    gtfs_route_lookup: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any] | None, dict[str, Any]]:
    """Analyze one TTC mode with full zero-minute, trauma, and diversion separation."""
    df = pd.read_csv(csv_path, low_memory=False)
    raw_total_rows = int(len(df))

    df["Date_dt"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Date_str"] = df["Date_dt"].dt.strftime("%Y-%m-%d")

    in_window_mask = (df["Date_str"] >= WINDOW_START) & (df["Date_str"] <= WINDOW_END)
    out_of_window_rows = int((~in_window_mask).sum())
    df = df[in_window_mask].copy()

    df["Min Delay"] = pd.to_numeric(df["Min Delay"], errors="coerce").fillna(0)
    df["Min Gap"] = pd.to_numeric(df["Min Gap"], errors="coerce").fillna(0)
    df["Code_Clean"] = df["Code"].astype(str).str.strip()
    df["Line_Clean"] = df["Line"].astype(str).str.strip()
    df["Year"] = df["Date_dt"].dt.year
    df["Month"] = df["Date_dt"].dt.strftime("%Y-%m")
    df["dow_idx"] = df["Date_dt"].dt.day_of_week  # Monday=0 .. Sunday=6

    # Parse hour from Time (HH:MM or HH:MM:SS)
    hour_extracted = df["Time"].astype(str).str.extract(r"^(\d{1,2}):", expand=False)
    df["hour_idx"] = pd.to_numeric(hour_extracted, errors="coerce")
    df.loc[(df["hour_idx"] < 0) | (df["hour_idx"] > 23), "hour_idx"] = np.nan

    def resolve_desc(code: str) -> str:
        if code in primary_code_map:
            return primary_code_map[code]
        if code in combined_code_map:
            return combined_code_map[code]
        if code in FALLBACK_CODE_DESCRIPTIONS:
            return FALLBACK_CODE_DESCRIPTIONS[code]
        return f"UNMAPPED ({code})"

    df["Code_Desc"] = df["Code_Clean"].map(resolve_desc)

    total_rows = int(len(df))
    zero_rows_df = df[df["Min Delay"] == 0]
    negative_rows = int((df["Min Delay"] < 0).sum())
    nonzero_df = df[df["Min Delay"] > 0].copy()

    zero_count = int(len(zero_rows_df))
    nonzero_count = int(len(nonzero_df))

    # Partition nonzero rows into: excluded (trauma/injury/track/emergency), diversions, and operational_standard
    excl_mask = nonzero_df["Code_Clean"].isin(EXCLUDED_CODE_CATEGORIES)
    div_mask = nonzero_df["Code_Clean"].isin(DIVERSION_CODES) & (~excl_mask)
    oper_mask = (~excl_mask) & (~div_mask)

    excluded_df = nonzero_df[excl_mask].copy()
    diversion_df = nonzero_df[div_mask].copy()
    oper_df = nonzero_df[oper_mask].copy()

    # GTFS join coverage on all nonzero and on operational_standard
    gtfs_keys_all = extract_gtfs_key(mode, nonzero_df["Line_Clean"])
    gtfs_matched_all = int(gtfs_keys_all.isin(gtfs_route_lookup).sum())

    oper_df["gtfs_key"] = extract_gtfs_key(mode, oper_df["Line_Clean"])
    oper_df["gtfs_matched"] = oper_df["gtfs_key"].isin(gtfs_route_lookup)
    gtfs_matched_oper = int(oper_df["gtfs_matched"].sum())

    unmatched_oper_lines = (
        oper_df[~oper_df["gtfs_matched"]]["Line_Clean"]
        .value_counts()
        .head(5)
        .to_dict()
    )
    unmatched_oper_lines = {str(k): int(v) for k, v in unmatched_oper_lines.items()}

    # Yearly breakdown (2025 full 12 months vs 2026 10-month YTD)
    by_year: dict[str, Any] = {}
    for year, months_in_year, label in [
        (2025, 12, "2025_full_year"),
        (2026, 10, "2026_ytd_10_months"),
    ]:
        y_all = df[df["Year"] == year]
        y_nz = nonzero_df[nonzero_df["Year"] == year]
        y_op = oper_df[oper_df["Year"] == year]
        y_div = diversion_df[diversion_df["Year"] == year]
        y_ex = excluded_df[excluded_df["Year"] == year]
        op_summary = summarize_delays(y_op["Min Delay"])
        by_year[str(year)] = {
            "period_label": label,
            "months_covered": months_in_year,
            "total_logged_rows": int(len(y_all)),
            "zero_minute_rows": int((y_all["Min Delay"] == 0).sum()),
            "nonzero_rows": int(len(y_nz)),
            "excluded_trauma_emergency_rows": int(len(y_ex)),
            "diversion_rows": int(len(y_div)),
            "operational_standard": op_summary,
            "operational_monthly_avg_incidents": round(
                op_summary["incident_count"] / months_in_year, 1
            ),
            "operational_monthly_avg_delay_minutes": round(
                op_summary["total_delay_minutes"] / months_in_year, 1
            ),
        }

    # Monthly operational standard series (22 months)
    monthly_grp = (
        oper_df.groupby("Month")["Min Delay"]
        .agg(["count", "sum", "median", "mean"])
        .sort_index()
    )
    monthly_operational = [
        {
            "month": str(m),
            "incident_count": int(r["count"]),
            "total_delay_minutes": int(round(float(r["sum"]))),
            "median_delay_minutes": round(float(r["median"]), 1),
            "mean_delay_minutes": round(float(r["mean"]), 2),
        }
        for m, r in monthly_grp.iterrows()
    ]

    # Top operational routes/lines
    top_n = 3 if mode == "subway" else 10
    line_grp = (
        oper_df.groupby("Line_Clean")["Min Delay"]
        .agg(["count", "sum", "median", "mean"])
        .sort_values("count", ascending=False)
        .head(top_n)
    )
    top_operational_lines: list[dict[str, Any]] = []
    for line_val, r in line_grp.iterrows():
        line_str = str(line_val)
        if mode == "subway":
            gkey = SUBWAY_LINE_TO_GTFS.get(line_str)
        else:
            m_num = re.match(r"^(\d+)", line_str)
            gkey = m_num.group(1) if m_num else None
        gtfs_info = gtfs_route_lookup.get(gkey) if gkey else None
        top_operational_lines.append(
            {
                "line": SUBWAY_LINE_LABELS.get(line_str, line_str)
                if mode == "subway"
                else line_str,
                "raw_line_code": line_str,
                "operational_incidents": int(r["count"]),
                "total_delay_minutes": int(round(float(r["sum"]))),
                "median_delay_minutes": round(float(r["median"]), 1),
                "mean_delay_minutes": round(float(r["mean"]), 2),
                "gtfs_route_short_name": gtfs_info["route_short_name"] if gtfs_info else None,
                "gtfs_weekday_scheduled_trips": gtfs_info["weekday_trips"] if gtfs_info else None,
                "gtfs_weekly_scheduled_trips": gtfs_info["weekly_trips"] if gtfs_info else None,
            }
        )

    # Top operational causes
    cause_grp = (
        oper_df.groupby(["Code_Clean", "Code_Desc"])["Min Delay"]
        .agg(["count", "sum", "median", "mean"])
        .sort_values("count", ascending=False)
        .head(10)
    )
    top_operational_causes = [
        {
            "code": str(code),
            "description": str(desc),
            "incident_count": int(r["count"]),
            "total_delay_minutes": int(round(float(r["sum"]))),
            "median_delay_minutes": round(float(r["median"]), 1),
            "mean_delay_minutes": round(float(r["mean"]), 2),
        }
        for (code, desc), r in cause_grp.iterrows()
    ]

    # Excluded codes breakdown for this mode
    excl_codes_detail: list[dict[str, Any]] = []
    if len(excluded_df) > 0:
        ex_grp = (
            excluded_df.groupby(["Code_Clean", "Code_Desc"])["Min Delay"]
            .agg(["count", "sum", "median", "mean"])
            .sort_values("count", ascending=False)
        )
        for (code, desc), r in ex_grp.iterrows():
            excl_codes_detail.append(
                {
                    "code": str(code),
                    "category": EXCLUDED_CODE_CATEGORIES[str(code)],
                    "description": str(desc),
                    "nonzero_incident_count": int(r["count"]),
                    "total_delay_minutes": int(round(float(r["sum"]))),
                    "median_delay_minutes": round(float(r["median"]), 1),
                    "mean_delay_minutes": round(float(r["mean"]), 2),
                }
            )

    # Diversion codes breakdown
    div_codes_detail: list[dict[str, Any]] = []
    if len(diversion_df) > 0:
        dv_grp = (
            diversion_df.groupby(["Code_Clean", "Code_Desc"])["Min Delay"]
            .agg(["count", "sum", "median", "mean"])
            .sort_values("count", ascending=False)
        )
        for (code, desc), r in dv_grp.iterrows():
            div_codes_detail.append(
                {
                    "code": str(code),
                    "description": str(desc),
                    "nonzero_incident_count": int(r["count"]),
                    "total_delay_minutes": int(round(float(r["sum"]))),
                    "median_delay_minutes": round(float(r["median"]), 1),
                    "mean_delay_minutes": round(float(r["mean"]), 2),
                }
            )

    all_nz_summary = summarize_delays(nonzero_df["Min Delay"])
    oper_summary = summarize_delays(oper_df["Min Delay"])
    div_summary = summarize_delays(diversion_df["Min Delay"])
    excl_summary = summarize_delays(excluded_df["Min Delay"])

    div_share_of_nz_mins = (
        round(
            100.0
            * div_summary["total_delay_minutes"]
            / max(all_nz_summary["total_delay_minutes"], 1),
            2,
        )
        if div_summary["incident_count"] > 0
        else 0.0
    )

    polyrhythm = build_7x24_matrix(oper_df)

    # Bus no-operator-available special track
    bus_no_op_block: dict[str, Any] | None = None
    if mode == "bus":
        no_op_df = oper_df[oper_df["Code_Clean"].isin(BUS_NO_OPERATOR_CODES)].copy()
        no_op_codes = []
        for code in sorted(BUS_NO_OPERATOR_CODES):
            sub = no_op_df[no_op_df["Code_Clean"] == code]
            s = summarize_delays(sub["Min Delay"])
            no_op_codes.append(
                {
                    "code": code,
                    "description": resolve_desc(code),
                    **s,
                }
            )
        top_no_op_routes_grp = (
            no_op_df.groupby("Line_Clean")["Min Delay"]
            .agg(["count", "sum", "median", "mean"])
            .sort_values("count", ascending=False)
            .head(10)
        )
        top_no_op_routes = [
            {
                "line": str(line_val),
                "incident_count": int(r["count"]),
                "total_delay_minutes": int(round(float(r["sum"]))),
                "median_delay_minutes": round(float(r["median"]), 1),
                "mean_delay_minutes": round(float(r["mean"]), 2),
            }
            for line_val, r in top_no_op_routes_grp.iterrows()
        ]
        no_op_by_year = {}
        for y, m_cnt in [(2025, 12), (2026, 10)]:
            sub_y = no_op_df[no_op_df["Year"] == y]
            sy = summarize_delays(sub_y["Min Delay"])
            no_op_by_year[str(y)] = {
                "months_covered": m_cnt,
                **sy,
                "monthly_avg_incidents": round(sy["incident_count"] / m_cnt, 1),
            }
        bus_no_op_block = {
            "codes_included": sorted(BUS_NO_OPERATOR_CODES),
            "summary": summarize_delays(no_op_df["Min Delay"]),
            "share_of_operational_bus_incidents_pct": round(
                100.0 * len(no_op_df) / max(len(oper_df), 1), 2
            ),
            "by_code": no_op_codes,
            "by_year": no_op_by_year,
            "top_affected_routes": top_no_op_routes,
            "polyrhythm_7x24": build_7x24_matrix(no_op_df),
        }

    mode_report = {
        "mode": mode,
        "raw_rows_in_csv": raw_total_rows,
        "out_of_window_rows_dropped": out_of_window_rows,
        "verified_window_rows": total_rows,
        "min_date": str(df["Date_dt"].min().date()),
        "max_date": str(df["Date_dt"].max().date()),
        "zero_minute_separation": {
            "zero_minute_rows": zero_count,
            "zero_minute_pct": round(100.0 * zero_count / max(total_rows, 1), 2),
            "nonzero_rows": nonzero_count,
            "nonzero_pct": round(100.0 * nonzero_count / max(total_rows, 1), 2),
            "negative_delay_rows": negative_rows,
        },
        "all_nonzero_before_exclusions": all_nz_summary,
        "operational_standard": {
            **oper_summary,
            "share_of_all_nonzero_incidents_pct": round(
                100.0 * oper_summary["incident_count"] / max(nonzero_count, 1), 2
            ),
            "share_of_all_nonzero_minutes_pct": round(
                100.0
                * oper_summary["total_delay_minutes"]
                / max(all_nz_summary["total_delay_minutes"], 1),
                2,
            ),
        },
        "diversions_separated": {
            **div_summary,
            "share_of_all_nonzero_incidents_pct": round(
                100.0 * div_summary["incident_count"] / max(nonzero_count, 1), 2
            ),
            "share_of_all_nonzero_minutes_pct": div_share_of_nz_mins,
            "codes": div_codes_detail,
        },
        "excluded_trauma_emergency_summary": {
            **excl_summary,
            "share_of_all_nonzero_incidents_pct": round(
                100.0 * excl_summary["incident_count"] / max(nonzero_count, 1), 2
            ),
            "unique_excluded_codes_present": len(excl_codes_detail),
        },
        "gtfs_join_coverage": {
            "all_nonzero_matched_rows": gtfs_matched_all,
            "all_nonzero_total_rows": nonzero_count,
            "all_nonzero_match_pct": round(
                100.0 * gtfs_matched_all / max(nonzero_count, 1), 2
            ),
            "operational_matched_rows": gtfs_matched_oper,
            "operational_total_rows": len(oper_df),
            "operational_match_pct": round(
                100.0 * gtfs_matched_oper / max(len(oper_df), 1), 2
            ),
            "top_unmatched_operational_lines": unmatched_oper_lines,
        },
        "by_year": by_year,
        "monthly_operational": monthly_operational,
        "top_operational_lines": top_operational_lines,
        "top_operational_causes": top_operational_causes,
    }

    exclusion_mode_entry = {
        "mode": mode,
        "excluded_nonzero_incidents": excl_summary["incident_count"],
        "excluded_total_delay_minutes": excl_summary["total_delay_minutes"],
        "codes": excl_codes_detail,
    }

    return mode_report, exclusion_mode_entry, bus_no_op_block, polyrhythm


def build_payload(refresh: bool = False) -> dict[str, Any]:
    pull_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    paths, provenance = ensure_resources(refresh=refresh)

    subway_cmap = load_code_map(paths["subway_codes"])
    streetcar_cmap = load_code_map(paths["streetcar_codes"])
    bus_cmap = load_code_map(paths["bus_codes"])

    # Combined fallback lookup so cross-mode codes (e.g. bus shuttle codes in streetcar logs) resolve cleanly
    combined_cmap: dict[str, str] = {}
    for cmap in (bus_cmap, streetcar_cmap, subway_cmap):
        combined_cmap.update(cmap)

    gtfs_ctx = load_gtfs_context(paths["gtfs_schedules"])
    gtfs_lookup = gtfs_ctx["route_lookup"]

    mode_configs = [
        ("subway", paths["subway_delays"], subway_cmap),
        ("streetcar", paths["streetcar_delays"], streetcar_cmap),
        ("bus", paths["bus_delays"], bus_cmap),
    ]

    modes_out: dict[str, Any] = {}
    exclusions_by_mode: dict[str, Any] = {}
    polyrhythm_tracks: dict[str, Any] = {}
    bus_no_op_result: dict[str, Any] | None = None

    for mode_name, csv_path, primary_cmap in mode_configs:
        m_rep, ex_entry, no_op_blk, poly = analyze_mode(
            mode=mode_name,
            csv_path=csv_path,
            primary_code_map=primary_cmap,
            combined_code_map=combined_cmap,
            gtfs_route_lookup=gtfs_lookup,
        )
        modes_out[mode_name] = m_rep
        exclusions_by_mode[mode_name] = ex_entry
        polyrhythm_tracks[mode_name] = poly
        if no_op_blk is not None:
            bus_no_op_result = no_op_blk

    assert bus_no_op_result is not None
    polyrhythm_tracks["no_operator_available"] = bus_no_op_result.pop("polyrhythm_7x24")

    # System-wide rollups
    total_logged = sum(m["verified_window_rows"] for m in modes_out.values())
    total_zero = sum(
        m["zero_minute_separation"]["zero_minute_rows"] for m in modes_out.values()
    )
    total_nonzero = sum(
        m["zero_minute_separation"]["nonzero_rows"] for m in modes_out.values()
    )
    total_excluded_incidents = sum(
        m["excluded_trauma_emergency_summary"]["incident_count"]
        for m in modes_out.values()
    )
    total_excluded_minutes = sum(
        m["excluded_trauma_emergency_summary"]["total_delay_minutes"]
        for m in modes_out.values()
    )
    total_diversion_incidents = sum(
        m["diversions_separated"]["incident_count"] for m in modes_out.values()
    )
    total_diversion_minutes = sum(
        m["diversions_separated"]["total_delay_minutes"] for m in modes_out.values()
    )
    total_oper_incidents = sum(
        m["operational_standard"]["incident_count"] for m in modes_out.values()
    )
    total_oper_minutes = sum(
        m["operational_standard"]["total_delay_minutes"] for m in modes_out.values()
    )

    payload: dict[str, Any] = {
        "schema_version": "1.0",
        "issue": "issue01-ttc-heartbeat",
        "title": "Three Pulses, One Commute: TTC Civic Heartbeat (2025-01-01 to 2026-10-31)",
        "pull_timestamp_utc": pull_ts,
        "coverage": {
            "window_start": WINDOW_START,
            "window_end": WINDOW_END,
            "total_months": 22,
            "months_2025": 12,
            "months_2026_ytd": 10,
            "year_2026_is_ytd": True,
            "extrapolation_used": False,
            "note": (
                "All three TTC delay feeds span 2025-01-01 through 2026-10-31 "
                "(22 complete months: 12 months in 2025 and 10 months YTD in 2026). "
                "November and December 2026 are not yet published; no values are extrapolated."
            ),
        },
        "provenance": provenance,
        "system_summary": {
            "total_logged_rows_all_modes": total_logged,
            "total_zero_minute_rows_all_modes": total_zero,
            "total_zero_minute_pct_all_modes": round(
                100.0 * total_zero / max(total_logged, 1), 2
            ),
            "total_nonzero_rows_all_modes": total_nonzero,
            "total_excluded_trauma_emergency_incidents": total_excluded_incidents,
            "total_excluded_trauma_emergency_minutes": total_excluded_minutes,
            "total_diversion_incidents_separated": total_diversion_incidents,
            "total_diversion_minutes_separated": total_diversion_minutes,
            "total_operational_standard_incidents": total_oper_incidents,
            "total_operational_standard_minutes": total_oper_minutes,
            "total_operational_standard_days": round(total_oper_minutes / 1440.0, 2),
        },
        "modes": modes_out,
        "bus_no_operator_available": bus_no_op_result,
        "polyrhythm_7x24": {
            "description": (
                "7-day (Mon=0..Sun=6) x 24-hour (00..23) matrices of standard "
                "operational delay incidents (excluding zero-minute rows, trauma/injury/"
                "emergency/disorderly-patron codes, and MFDV/MTDV route diversions), "
                "plus bus no_operator_available (TFCNO + MFESA) dropout slots. "
                "Each track's normalized_7x24 scales counts by that track's max_slot_count to [0, 1]."
            ),
            "days": DAYS_ORDER,
            "hours": list(range(24)),
            "tracks": polyrhythm_tracks,
        },
        "exclusions": {
            "policy": (
                "Trauma, injury, track-level, medical, disorderly-patron, assault, "
                "police-investigation, threat, and emergency-alarm codes are excluded "
                "from operational delay narratives and polyrhythm matrices. Route "
                "diversion codes (MFDV, MTDV) are separated into their own diversion "
                "bucket so long reroute durations are not conflated with passenger wait times."
            ),
            "excluded_code_categories": EXCLUDED_CODE_CATEGORIES,
            "diversion_codes_separated": sorted(DIVERSION_CODES),
            "total_excluded_nonzero_incidents": total_excluded_incidents,
            "total_excluded_delay_minutes": total_excluded_minutes,
            "by_mode": exclusions_by_mode,
        },
        "gtfs_schedule_context": {
            "dataset_slug": "ttc-routes-and-schedules",
            "resource_id": CKAN_RESOURCES["gtfs_schedules"]["resource_id"],
            "schedule_window_start": gtfs_ctx["schedule_window_start"],
            "schedule_window_end": gtfs_ctx["schedule_window_end"],
            "total_gtfs_routes": gtfs_ctx["total_gtfs_routes"],
            "mode_totals": gtfs_ctx["mode_totals"],
            "caveat": (
                "ttc-routes-and-schedules is a single current schedule snapshot "
                f"({gtfs_ctx['schedule_window_start']} to {gtfs_ctx['schedule_window_end']}). "
                "Seasonal, suspended, or reorganized routes and internal dispatch codes "
                "(e.g., 999, 600, RAD) do not match this snapshot. Scheduled trip counts "
                "give current scale context only and should be kept distinct from "
                "historical 22-month delay-rate denominators."
            ),
        },
        "caveats": [
            (
                "Zero-minute logged rows: TTC logs events with Min Delay = 0 when no "
                "service gap is recorded. Counting raw rows inflates subway incident "
                f"counts by {modes_out['subway']['zero_minute_separation']['zero_minute_pct']:.1f}% "
                f"({modes_out['subway']['zero_minute_separation']['zero_minute_rows']:,} of "
                f"{modes_out['subway']['verified_window_rows']:,} subway rows are zero-minute)."
            ),
            (
                "Partial-year 2026 window: 2026 covers 10 months (2026-01-01 to 2026-10-31). "
                "Use monthly averages when comparing 2025 (12 months) and 2026 YTD (10 months)."
            ),
            (
                "Route diversions separated: MFDV (bus) and MTDV (streetcar) record total "
                "route-diversion duration (median "
                f"{modes_out['bus']['diversions_separated']['median_delay_minutes']:.1f} min on bus, "
                f"{modes_out['streetcar']['diversions_separated']['median_delay_minutes']:.1f} min on streetcar). "
                "Diversions are reported in their own bucket so reroute durations stay "
                "separate from passenger wait times."
            ),
            (
                "Trauma and emergency exclusions: "
                f"{total_excluded_incidents:,} nonzero incidents ({total_excluded_minutes:,} delay minutes) "
                "involving track-level incidents, customer/employee injuries, medical aid, disorderly "
                "patrons, assaults, police investigations, or emergency alarms are excluded from "
                "operational delay totals and documented under exclusions."
            ),
            (
                "Skewed delay distributions: Extreme outliers pull arithmetic means well above "
                "typical rider experience. Always pair median and mean delay minutes."
            ),
        ],
    }

    return payload


def render_markdown(data: dict[str, Any]) -> str:
    cov = data["coverage"]
    ss = data["system_summary"]
    modes = data["modes"]
    no_op = data["bus_no_operator_available"]
    gtfs = data["gtfs_schedule_context"]
    poly = data["polyrhythm_7x24"]["tracks"]

    lines: list[str] = [
        "# Issue 01 Audit Brief: TTC Civic Heartbeat (Three Pulses, One Commute)",
        "",
        "## Provenance and verified window",
        "",
        f"- **Pull timestamp (UTC):** `{data['pull_timestamp_utc']}`",
        f"- **Verified date window:** `{cov['window_start']}` to `{cov['window_end']}` ({cov['total_months']} months: {cov['months_2025']} months in 2025, {cov['months_2026_ytd']} months YTD in 2026; `extrapolation_used: false`)",
        f"- **GTFS schedule snapshot:** `ttc-routes-and-schedules` (`{gtfs['schedule_window_start']}` to `{gtfs['schedule_window_end']}`, context only)",
        "",
        "| Resource | Package ID | Resource ID | CKAN Last Modified | SHA-256 (prefix) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for key, p in data["provenance"].items():
        lines.append(
            f"| `{key}` | `{p['package_id']}` | `{p['resource_id']}` | `{p['last_modified']}` | `{p['sha256'][:16]}` |"
        )

    lines.extend(
        [
            "",
            "## System-wide row accounting (2025-01-01 to 2026-10-31)",
            "",
            f"- **Total logged rows (all 3 modes):** {ss['total_logged_rows_all_modes']:,}",
            f"- **Zero-minute logged rows (excluded from delays):** {ss['total_zero_minute_rows_all_modes']:,} ({ss['total_zero_minute_pct_all_modes']:.2f}%)",
            f"- **Nonzero delay rows (all causes):** {ss['total_nonzero_rows_all_modes']:,}",
            f"- **Excluded trauma, injury, track-level, and emergency rows:** {ss['total_excluded_trauma_emergency_incidents']:,} ({ss['total_excluded_trauma_emergency_minutes']:,} min)",
            f"- **Separated route-diversion rows (MFDV / MTDV):** {ss['total_diversion_incidents_separated']:,} ({ss['total_diversion_minutes_separated']:,} min)",
            f"- **Standard operational delay rows:** {ss['total_operational_standard_incidents']:,} ({ss['total_operational_standard_minutes']:,} min; {ss['total_operational_standard_days']:,.1f} days)",
            "",
            "## Mode comparison: zero-minute, operational standard, and diversions",
            "",
            "| Mode | Logged Rows | Zero-Min Rows (%) | Nonzero Rows | Excluded Trauma/Emerg | Diversions (Count / Med / Mean) | Operational Standard (Count / Med / Mean / Total Min) |",
            "| --- | ---: | ---: | ---: | ---: | --- | --- |",
        ]
    )

    for mode_name in ("subway", "streetcar", "bus"):
        m = modes[mode_name]
        zm = m["zero_minute_separation"]
        op = m["operational_standard"]
        dv = m["diversions_separated"]
        ex = m["excluded_trauma_emergency_summary"]
        dv_str = (
            f"{dv['incident_count']:,} / {dv['median_delay_minutes']:.1f}m / {dv['mean_delay_minutes']:.1f}m"
            if dv["incident_count"] > 0
            else "0"
        )
        op_str = (
            f"{op['incident_count']:,} / {op['median_delay_minutes']:.1f}m / "
            f"{op['mean_delay_minutes']:.2f}m / {op['total_delay_minutes']:,}m"
        )
        lines.append(
            f"| {mode_name.title()} | {m['verified_window_rows']:,} | "
            f"{zm['zero_minute_rows']:,} ({zm['zero_minute_pct']:.1f}%) | "
            f"{zm['nonzero_rows']:,} | {ex['incident_count']:,} | {dv_str} | {op_str} |"
        )

    lines.extend(
        [
            "",
            "## 2025 (12 months) vs 2026 YTD (10 months) monthly averages",
            "",
            "| Mode | 2025 Oper. Incidents (Avg/Mo) | 2026 YTD Oper. Incidents (Avg/Mo) | 2025 Median / Mean | 2026 YTD Median / Mean |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for mode_name in ("subway", "streetcar", "bus"):
        y25 = modes[mode_name]["by_year"]["2025"]
        y26 = modes[mode_name]["by_year"]["2026"]
        lines.append(
            f"| {mode_name.title()} | "
            f"{y25['operational_standard']['incident_count']:,} ({y25['operational_monthly_avg_incidents']:,.1f}/mo) | "
            f"{y26['operational_standard']['incident_count']:,} ({y26['operational_monthly_avg_incidents']:,.1f}/mo) | "
            f"{y25['operational_standard']['median_delay_minutes']:.1f}m / {y25['operational_standard']['mean_delay_minutes']:.2f}m | "
            f"{y26['operational_standard']['median_delay_minutes']:.1f}m / {y26['operational_standard']['mean_delay_minutes']:.2f}m |"
        )

    lines.extend(
        [
            "",
            "## 7x24 Polyrhythm peak and quietest slots (operational standard)",
            "",
            "| Track | Mapped Incidents | Peak Slot (Day, Hour, Count) | Quietest Slot (Day, Hour, Count) |",
            "| --- | ---: | --- | --- |",
        ]
    )
    for track_name in ("subway", "streetcar", "bus", "no_operator_available"):
        t = poly[track_name]
        pk = t["peak_slot"]
        qt = t["quietest_slot"]
        lines.append(
            f"| `{track_name}` | {t['total_incidents_mapped']:,} | "
            f"{pk['day']} {pk['hour_label']} ({pk['incident_count']:,}) | "
            f"{qt['day']} {qt['hour_label']} ({qt['incident_count']:,}) |"
        )

    lines.extend(
        [
            "",
            "## Bus No Operator Available dropouts (TFCNO + MFESA)",
            "",
            f"- **Total nonzero incidents:** {no_op['summary']['incident_count']:,} ({no_op['share_of_operational_bus_incidents_pct']:.2f}% of operational bus delays)",
            f"- **Total delay minutes:** {no_op['summary']['total_delay_minutes']:,} (median {no_op['summary']['median_delay_minutes']:.1f} min, mean {no_op['summary']['mean_delay_minutes']:.2f} min)",
            f"- **2025 (12 mo):** {no_op['by_year']['2025']['incident_count']:,} ({no_op['by_year']['2025']['monthly_avg_incidents']:,.1f}/mo) vs **2026 YTD (10 mo):** {no_op['by_year']['2026']['incident_count']:,} ({no_op['by_year']['2026']['monthly_avg_incidents']:,.1f}/mo)",
            "",
            "| Code | Description | Incidents | Total Min | Median | Mean |",
            "| --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for item in no_op["by_code"]:
        lines.append(
            f"| `{item['code']}` | {item['description']} | {item['incident_count']:,} | "
            f"{item['total_delay_minutes']:,} | {item['median_delay_minutes']:.1f}m | {item['mean_delay_minutes']:.2f}m |"
        )

    lines.extend(["", "## Top operational routes and lines (with GTFS snapshot context)", ""])
    for mode_name in ("subway", "streetcar", "bus"):
        m = modes[mode_name]
        jc = m["gtfs_join_coverage"]
        lines.extend(
            [
                f"### {mode_name.title()} (GTFS operational match: {jc['operational_match_pct']:.2f}%)",
                "",
                "| Line / Route | Oper. Incidents | Total Min | Median | Mean | GTFS Weekday Trips | GTFS Weekly Trips |",
                "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for r in m["top_operational_lines"]:
            wkd = f"{r['gtfs_weekday_scheduled_trips']:,}" if r["gtfs_weekday_scheduled_trips"] is not None else "N/A"
            wkl = f"{r['gtfs_weekly_scheduled_trips']:,}" if r["gtfs_weekly_scheduled_trips"] is not None else "N/A"
            lines.append(
                f"| {r['line']} | {r['operational_incidents']:,} | {r['total_delay_minutes']:,} | "
                f"{r['median_delay_minutes']:.1f}m | {r['mean_delay_minutes']:.2f}m | {wkd} | {wkl} |"
            )
        lines.append("")

    lines.extend(["## Transparent exclusions log (trauma, injury, track-level, emergency)", ""])
    for mode_name in ("subway", "streetcar", "bus"):
        ex_m = data["exclusions"]["by_mode"][mode_name]
        lines.extend(
            [
                f"### {mode_name.title()}: {ex_m['excluded_nonzero_incidents']:,} nonzero incidents ({ex_m['excluded_total_delay_minutes']:,} min)",
                "",
                "| Code | Category | Description | Nonzero Incidents | Total Min | Median | Mean |",
                "| --- | --- | --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for item in ex_m["codes"]:
            lines.append(
                f"| `{item['code']}` | `{item['category']}` | {item['description']} | "
                f"{item['nonzero_incident_count']:,} | {item['total_delay_minutes']:,} | "
                f"{item['median_delay_minutes']:.1f}m | {item['mean_delay_minutes']:.2f}m |"
            )
        lines.append("")

    lines.extend(["## Methodological caveats", ""])
    for c in data["caveats"]:
        lines.append(f"- {c}")
    lines.append(f"- {gtfs['caveat']}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build verified Issue 01 TTC Civic Heartbeat findings."
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download raw CKAN resources into data/raw/issue01_ttc_heartbeat/.",
    )
    args = parser.parse_args()

    payload = build_payload(refresh=args.refresh)

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = FINDINGS_DIR / "issue01_ttc_heartbeat.json"
    md_path = FINDINGS_DIR / "issue01_ttc_heartbeat.md"

    json_text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    md_text = render_markdown(payload)

    json_path.write_text(json_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")

    ss = payload["system_summary"]
    print(f"Wrote {json_path.relative_to(REPO_ROOT)} ({len(json_text):,} bytes)")
    print(f"Wrote {md_path.relative_to(REPO_ROOT)} ({len(md_text):,} bytes)")
    print(
        f"Window: {payload['coverage']['window_start']} to {payload['coverage']['window_end']} "
        f"({payload['coverage']['total_months']} months)"
    )
    print(
        f"Logged={ss['total_logged_rows_all_modes']:,} | "
        f"ZeroMin={ss['total_zero_minute_rows_all_modes']:,} | "
        f"Nonzero={ss['total_nonzero_rows_all_modes']:,} | "
        f"Excluded={ss['total_excluded_trauma_emergency_incidents']:,} | "
        f"Diversions={ss['total_diversion_incidents_separated']:,} | "
        f"Operational={ss['total_operational_standard_incidents']:,}"
    )


if __name__ == "__main__":
    main()
