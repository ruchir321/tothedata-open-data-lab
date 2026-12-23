#!/usr/bin/env python3
"""Reproducible Episode 8 ETL: Blizzard Bike Share (Winter vs. Summer Ridership and Snowstorm Days).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. bike-share-toronto-ridership-data:
     - bikeshare-ridership-2025.zip (latest complete 12-month calendar year)
     - bikeshare-ridership-2026.zip (2026 YTD, including Jan-Feb 2026 winter)

Outputs:
  - findings/ep08_blizzard_bikeshare.json
  - findings/ep08_blizzard_bikeshare.md

Run from repository root:
  uv run python pipelines/ep08_blizzard_bikeshare/build_bikeshare_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep08_blizzard_bikeshare/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep08_blizzard_bikeshare"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

DATASET_SLUG = "bike-share-toronto-ridership-data"
RESOURCES = {
    2025: {
        "resource_id": "dedb033b-b6e9-45d1-baa4-836d1e0c7f1b",
        "filename": "bikeshare_ridership_2025.zip",
    },
    2026: {
        "resource_id": "6124836d-a7ce-4f95-82ea-105fecaecd1a",
        "filename": "bikeshare_ridership_2026.zip",
    },
}

WINTER_MONTHS = {12, 1, 2}
SUMMER_MONTHS = {6, 7, 8}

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
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=600) as resp, tmp.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 512)
            if not chunk:
                break
            out.write(chunk)
    tmp.replace(dest)


def pct(numerator: int | float, denominator: int | float, digits: int = 2) -> float:
    if not denominator:
        return 0.0
    return round(100.0 * float(numerator) / float(denominator), digits)


def safe_ratio(numerator: int | float, denominator: int | float, digits: int = 2) -> float | None:
    if not denominator:
        return None
    return round(float(numerator) / float(denominator), digits)


def classify_bike_powertrain(model: str) -> str:
    m = model.strip().upper()
    if m == "ICONIC":
        return "classic_pedal"
    if m.startswith("EFIT"):
        return "ebike_efit"
    if m == "ASTRO":
        return "other_astro"
    return "unknown_blank"


def process_bikeshare_zip(zip_path: Path, year: int) -> dict[str, Any]:
    """Stream CSV chunks from a yearly Bike Share ZIP to keep memory bounded and compute exact metrics."""
    raw_rows = 0
    clean_rows = 0
    zero_dur = 0
    neg_dur = 0
    sub_60s_dur = 0
    over_24h_dur = 0
    same_station_sub_60s = 0
    null_end_station = 0
    null_duration = 0
    duplicate_trip_ids_within_chunk = 0

    min_ts: str | None = None
    max_ts: str | None = None

    daily_raw: Counter[str] = Counter()
    daily_clean: Counter[str] = Counter()
    daily_ebike: Counter[str] = Counter()
    daily_member: Counter[str] = Counter()
    daily_dur_sum: Counter[str] = Counter()

    monthly_clean: Counter[str] = Counter()
    monthly_raw: Counter[str] = Counter()
    monthly_ebike: Counter[str] = Counter()
    monthly_classic: Counter[str] = Counter()
    monthly_other_model: Counter[str] = Counter()
    monthly_member: Counter[str] = Counter()
    monthly_casual: Counter[str] = Counter()
    monthly_dur_sum: Counter[str] = Counter()

    model_counts_raw: Counter[str] = Counter()
    model_counts_clean: Counter[str] = Counter()
    user_type_counts_clean: Counter[str] = Counter()

    winter_start_stations: Counter[str] = Counter()
    summer_start_stations: Counter[str] = Counter()
    winter_hours: Counter[int] = Counter()
    summer_hours: Counter[int] = Counter()

    csv_members: list[str] = []

    with zipfile.ZipFile(zip_path) as zf:
        csv_members = sorted(
            n for n in zf.namelist() if n.lower().endswith(".csv") and not n.startswith("__MACOSX")
        )
        for member in csv_members:
            with zf.open(member) as bf:
                chunks = pd.read_csv(
                    bf,
                    usecols=[
                        "Trip_Id",
                        "Trip_Duration",
                        "Start_Station_Id",
                        "Start_Time",
                        "Start_Station_Name",
                        "End_Station_Id",
                        "User_Type",
                        "Bike_Model",
                    ],
                    dtype={
                        "Trip_Id": str,
                        "Start_Station_Id": str,
                        "Start_Time": str,
                        "Start_Station_Name": str,
                        "End_Station_Id": str,
                        "User_Type": str,
                        "Bike_Model": str,
                    },
                    chunksize=250_000,
                    encoding="cp1252",
                    encoding_errors="replace",
                    low_memory=False,
                )
                for chunk in chunks:
                    n = len(chunk)
                    raw_rows += n
                    duplicate_trip_ids_within_chunk += int(chunk["Trip_Id"].duplicated().sum())

                    dur = pd.to_numeric(chunk["Trip_Duration"], errors="coerce")
                    null_duration += int(dur.isna().sum())
                    zero_mask = dur == 0
                    neg_mask = dur < 0
                    sub60_mask = (dur > 0) & (dur < 60)
                    over24h_mask = dur > 86400

                    zero_dur += int(zero_mask.sum())
                    neg_dur += int(neg_mask.sum())
                    sub_60s_dur += int(sub60_mask.sum())
                    over_24h_dur += int(over24h_mask.sum())

                    start_id = chunk["Start_Station_Id"].fillna("").str.replace(".0", "", regex=False).str.strip()
                    end_id = chunk["End_Station_Id"].fillna("").str.replace(".0", "", regex=False).str.strip()
                    null_end_station += int((end_id == "").sum())
                    same_station_sub_60s += int(((dur >= 0) & (dur < 60) & (start_id == end_id)).sum())

                    model_raw = chunk["Bike_Model"].fillna("(BLANK)").str.strip().str.upper()
                    model_counts_raw.update(model_raw.value_counts().to_dict())

                    st_str = chunk["Start_Time"].fillna("").str.strip()
                    valid_ts = st_str[st_str.str.len() >= 10]
                    if len(valid_ts) > 0:
                        cmin = str(valid_ts.min())
                        cmax = str(valid_ts.max())
                        if min_ts is None or cmin < min_ts:
                            min_ts = cmin
                        if max_ts is None or cmax > max_ts:
                            max_ts = cmax

                    date_str = st_str.str.slice(0, 10)
                    month_str = st_str.str.slice(0, 7)

                    # Raw daily/monthly counts (only valid target year)
                    yr_prefix = f"{year}-"
                    in_year = date_str.str.startswith(yr_prefix)
                    daily_raw.update(date_str[in_year].value_counts().to_dict())
                    monthly_raw.update(month_str[in_year].value_counts().to_dict())

                    # Clean rider trips: duration >= 60s and <= 86400s (removes 0s dock glitches, <60s false starts/maintenance tests, >24h unreturned bikes)
                    clean_mask = in_year & (dur >= 60) & (dur <= 86400)
                    c_df = chunk.loc[clean_mask]
                    c_dur = dur.loc[clean_mask]
                    c_date = date_str.loc[clean_mask]
                    c_month = month_str.loc[clean_mask]
                    c_model = model_raw.loc[clean_mask]
                    c_user = c_df["User_Type"].fillna("(BLANK)").str.strip()

                    clean_rows += int(len(c_df))
                    model_counts_clean.update(c_model.value_counts().to_dict())
                    user_type_counts_clean.update(c_user.value_counts().to_dict())

                    daily_clean.update(c_date.value_counts().to_dict())
                    monthly_clean.update(c_month.value_counts().to_dict())

                    # Duration sums
                    for k, v in c_dur.groupby(c_date).sum().items():
                        daily_dur_sum[str(k)] += float(v)
                    for k, v in c_dur.groupby(c_month).sum().items():
                        monthly_dur_sum[str(k)] += float(v)

                    # Powertrain splits
                    is_ebike = c_model.str.startswith("EFIT")
                    is_classic = c_model == "ICONIC"
                    is_other = (~is_ebike) & (~is_classic)
                    daily_ebike.update(c_date[is_ebike].value_counts().to_dict())
                    monthly_ebike.update(c_month[is_ebike].value_counts().to_dict())
                    monthly_classic.update(c_month[is_classic].value_counts().to_dict())
                    monthly_other_model.update(c_month[is_other].value_counts().to_dict())

                    # User splits
                    is_member = c_user.str.contains("Member", case=False, na=False)
                    daily_member.update(c_date[is_member].value_counts().to_dict())
                    monthly_member.update(c_month[is_member].value_counts().to_dict())
                    monthly_casual.update(c_month[~is_member].value_counts().to_dict())

                    # Winter vs Summer stations and hours
                    month_int = pd.to_numeric(c_month.str.slice(5, 7), errors="coerce")
                    hour_int = pd.to_numeric(st_str.loc[clean_mask].str.slice(11, 13), errors="coerce")
                    stations = (
                        c_df["Start_Station_Name"]
                        .fillna("(BLANK)")
                        .str.replace("\u2014", "-", regex=False)
                        .str.replace("\u2013", "-", regex=False)
                        .str.strip()
                    )

                    w_mask = month_int.isin(WINTER_MONTHS)
                    s_mask = month_int.isin(SUMMER_MONTHS)
                    if w_mask.any():
                        winter_start_stations.update(stations[w_mask].value_counts().to_dict())
                        winter_hours.update(hour_int[w_mask].dropna().astype(int).value_counts().to_dict())
                    if s_mask.any():
                        summer_start_stations.update(stations[s_mask].value_counts().to_dict())
                        summer_hours.update(hour_int[s_mask].dropna().astype(int).value_counts().to_dict())

    # Assemble monthly table
    months_sorted = sorted(monthly_raw.keys())
    monthly_rows = []
    for m in months_sorted:
        c_cnt = int(monthly_clean.get(m, 0))
        r_cnt = int(monthly_raw.get(m, 0))
        eb_cnt = int(monthly_ebike.get(m, 0))
        cl_cnt = int(monthly_classic.get(m, 0))
        ot_cnt = int(monthly_other_model.get(m, 0))
        mem_cnt = int(monthly_member.get(m, 0))
        cas_cnt = int(monthly_casual.get(m, 0))
        days_in_month = sum(1 for d in daily_clean if d.startswith(m))
        monthly_rows.append(
            {
                "month": m,
                "days_observed": days_in_month,
                "raw_trips": r_cnt,
                "clean_trips": c_cnt,
                "clean_trips_per_day": round(c_cnt / days_in_month, 1) if days_in_month else 0.0,
                "classic_iconic_trips": cl_cnt,
                "ebike_efit_trips": eb_cnt,
                "other_model_trips": ot_cnt,
                "ebike_share_pct": pct(eb_cnt, c_cnt, 2),
                "member_trips": mem_cnt,
                "casual_trips": cas_cnt,
                "member_share_pct": pct(mem_cnt, c_cnt, 2),
                "mean_duration_min": round(monthly_dur_sum.get(m, 0.0) / c_cnt / 60.0, 2) if c_cnt else 0.0,
            }
        )

    # Daily analysis
    all_days = sorted(daily_clean.keys())
    winter_days = [d for d in all_days if int(d[5:7]) in WINTER_MONTHS]
    summer_days = [d for d in all_days if int(d[5:7]) in SUMMER_MONTHS]

    def day_record(d: str) -> dict[str, Any]:
        c_cnt = int(daily_clean[d])
        eb = int(daily_ebike.get(d, 0))
        mem = int(daily_member.get(d, 0))
        return {
            "date": d,
            "day_of_week": datetime.strptime(d, "%Y-%m-%d").strftime("%A"),
            "raw_trips": int(daily_raw[d]),
            "clean_trips": c_cnt,
            "ebike_trips": eb,
            "ebike_share_pct": pct(eb, c_cnt, 2),
            "member_trips": mem,
            "member_share_pct": pct(mem, c_cnt, 2),
            "mean_duration_min": round(daily_dur_sum.get(d, 0.0) / c_cnt / 60.0, 2) if c_cnt else 0.0,
        }

    winter_vals = [daily_clean[d] for d in winter_days]
    summer_vals = [daily_clean[d] for d in summer_days]
    all_vals = [daily_clean[d] for d in all_days]

    lowest_10_days = [day_record(d) for d in sorted(all_days, key=lambda x: daily_clean[x])[:10]]
    highest_10_days = [day_record(d) for d in sorted(all_days, key=lambda x: -daily_clean[x])[:10]]
    lowest_10_winter_days = [day_record(d) for d in sorted(winter_days, key=lambda x: daily_clean[x])[:10]]

    winter_total = int(sum(winter_vals))
    summer_total = int(sum(summer_vals))
    winter_median = round(float(np.median(winter_vals)), 1) if winter_vals else 0.0
    summer_median = round(float(np.median(summer_vals)), 1) if summer_vals else 0.0
    winter_mean = round(float(np.mean(winter_vals)), 1) if winter_vals else 0.0
    summer_mean = round(float(np.mean(summer_vals)), 1) if summer_vals else 0.0

    # Winter vs Summer powertrain & member share
    winter_ebike = sum(daily_ebike.get(d, 0) for d in winter_days)
    summer_ebike = sum(daily_ebike.get(d, 0) for d in summer_days)
    winter_member = sum(daily_member.get(d, 0) for d in winter_days)
    summer_member = sum(daily_member.get(d, 0) for d in summer_days)

    top_winter_stations = [
        {
            "rank": idx,
            "station_name": st,
            "winter_clean_trips": int(cnt),
            "winter_share_pct": pct(cnt, winter_total, 2),
            "summer_clean_trips": int(summer_start_stations.get(st, 0)),
        }
        for idx, (st, cnt) in enumerate(winter_start_stations.most_common(15), start=1)
    ]

    top_summer_stations = [
        {
            "rank": idx,
            "station_name": st,
            "summer_clean_trips": int(cnt),
            "summer_share_pct": pct(cnt, summer_total, 2),
            "winter_clean_trips": int(winter_start_stations.get(st, 0)),
        }
        for idx, (st, cnt) in enumerate(summer_start_stations.most_common(10), start=1)
    ]

    return {
        "year": year,
        "csv_member_count": len(csv_members),
        "raw_rows": raw_rows,
        "clean_rows": clean_rows,
        "excluded_rows": raw_rows - clean_rows,
        "excluded_share_pct": pct(raw_rows - clean_rows, raw_rows, 3),
        "date_window": {
            "min_start_time": min_ts,
            "max_start_time": max_ts,
            "days_observed": len(all_days),
            "months_observed": len(months_sorted),
        },
        "data_trap_audit": {
            "clean_trip_rule": "60s <= Trip_Duration <= 86400s and Start_Time within target calendar year",
            "zero_second_trips": zero_dur,
            "negative_duration_trips": neg_dur,
            "sub_60s_nonzero_trips": sub_60s_dur,
            "same_station_sub_60s_trips": same_station_sub_60s,
            "over_24h_trips": over_24h_dur,
            "null_duration_rows": null_duration,
            "null_end_station_rows": null_end_station,
            "duplicate_trip_ids_within_chunks": duplicate_trip_ids_within_chunk,
        },
        "bike_models_clean": dict(sorted(model_counts_clean.items(), key=lambda kv: -kv[1])),
        "bike_models_raw": dict(sorted(model_counts_raw.items(), key=lambda kv: -kv[1])),
        "user_types_clean": dict(sorted(user_type_counts_clean.items(), key=lambda kv: -kv[1])),
        "seasonal_comparison": {
            "winter_months": "Dec, Jan, Feb (within file)",
            "winter_days_observed": len(winter_days),
            "winter_clean_trips": winter_total,
            "winter_mean_daily_trips": winter_mean,
            "winter_median_daily_trips": winter_median,
            "winter_ebike_share_pct": pct(winter_ebike, winter_total, 2),
            "winter_member_share_pct": pct(winter_member, winter_total, 2),
            "summer_months": "Jun, Jul, Aug",
            "summer_days_observed": len(summer_days),
            "summer_clean_trips": summer_total,
            "summer_mean_daily_trips": summer_mean,
            "summer_median_daily_trips": summer_median,
            "summer_ebike_share_pct": pct(summer_ebike, summer_total, 2),
            "summer_member_share_pct": pct(summer_member, summer_total, 2),
            "summer_to_winter_daily_median_ratio": safe_ratio(summer_median, winter_median, 2),
            "summer_to_winter_daily_mean_ratio": safe_ratio(summer_mean, winter_mean, 2),
            "lowest_day_vs_winter_median_pct": pct(
                lowest_10_winter_days[0]["clean_trips"], winter_median, 2
            )
            if lowest_10_winter_days and winter_median
            else None,
            "full_year_daily_median": round(float(np.median(all_vals)), 1) if all_vals else 0.0,
        },
        "monthly_trends": monthly_rows,
        "lowest_10_days_overall": lowest_10_days,
        "lowest_10_winter_days": lowest_10_winter_days,
        "highest_10_days_overall": highest_10_days,
        "top_15_winter_start_stations": top_winter_stations,
        "top_10_summer_start_stations": top_summer_stations,
        "winter_hourly_distribution": {f"{h:02d}": int(winter_hours.get(h, 0)) for h in range(24)},
        "summer_hourly_distribution": {f"{h:02d}": int(summer_hours.get(h, 0)) for h in range(24)},
    }


def render_markdown(findings: dict[str, Any]) -> str:
    ep = findings["episode"]
    hm = findings["headline_metrics"]
    y25 = findings["years"]["2025"]
    y26 = findings["years"]["2026_ytd"]
    s25 = findings["sources"]["bikeshare_2025"]
    s26 = findings["sources"]["bikeshare_2026_ytd"]
    sc25 = y25["seasonal_comparison"]
    dt25 = y25["data_trap_audit"]

    lines: list[str] = [
        f"# Episode 8 Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        f"- **2025 full-year dataset:** `{s25['dataset_slug']}` (package `{s25['package_id']}`), resource `{s25['resource_id']}` (`{s25['resource_name']}`, CKAN `last_modified`: `{s25['resource_last_modified']}`, raw rows: **{s25['row_count']:,}**, clean rider trips: **{y25['clean_rows']:,}**, SHA-256 `{s25['sha256']}`)",
        f"- **2026 YTD dataset:** `{s26['dataset_slug']}`, resource `{s26['resource_id']}` (`{s26['resource_name']}`, CKAN `last_modified`: `{s26['resource_last_modified']}`, raw rows: **{s26['row_count']:,}**, clean rider trips: **{y26['clean_rows']:,}**, window `{y26['date_window']['min_start_time']}` to `{y26['date_window']['max_start_time']}`, SHA-256 `{s26['sha256']}`)",
        f"- **Licence attribution:** {ATTRIBUTION}",
        f"- **Non-affiliation:** {NON_AFFILIATION}",
        "",
        "## Headline verified numbers (2025 full year + 2026 YTD winter check)",
        "",
        f"- **2025 total ridership:** **{hm['clean_trips_2025']:,}** verified rider trips (**{hm['raw_rows_2025']:,}** raw rows before filtering **{hm['excluded_rows_2025']:,}** zero-second, sub-60s, or >24h maintenance/glitch rows)",
        f"- **Winter vs. summer chasm (2025):** Median summer day (Jun to Aug) logged **{hm['summer_median_daily_2025']:,.1f}** trips versus **{hm['winter_median_daily_2025']:,.1f}** on a median winter day (Dec, Jan, Feb), a **{hm['summer_to_winter_median_ratio_2025']}x** seasonal swing",
        f"- **Lowest snowstorm/freeze day in 2025:** **{hm['lowest_day_2025_date']}** ({hm['lowest_day_2025_dow']}) still recorded **{hm['lowest_day_2025_trips']:,}** verified trips (**{hm['lowest_day_2025_pct_of_winter_median']}%** of a median winter day; **{hm['lowest_day_2025_member_share_pct']}%** Annual Members), compared with the 2025 summer peak of **{hm['peak_day_2025_trips']:,}** trips on **{hm['peak_day_2025_date']}**",
        f"- **2026 winter freeze check:** Lowest day in 2026 YTD (`{hm['lowest_day_2026_date']}`, {hm['lowest_day_2026_dow']}) recorded **{hm['lowest_day_2026_trips']:,}** trips",
        f"- **Winter riders are hardcore commuters on classic pedal bikes:** Annual Members account for **{hm['winter_member_share_pct_2025']}%** of 2025 winter trips versus **{hm['summer_member_share_pct_2025']}%** in summer, while E-Bike (`EFIT` + `EFIT G5`) share drops to **{hm['winter_ebike_share_pct_2025']}%** in winter versus **{hm['summer_ebike_share_pct_2025']}%** in summer (consistent with seasonal e-bike battery fleet reduction in sub-zero months)",
        f"- **#1 winter start station (2025):** **{hm['top_winter_station_2025']}** with **{hm['top_winter_station_2025_trips']:,}** winter trips",
        "",
        "## 2025 monthly ridership and powertrain split",
        "",
        "| Month | Clean Trips | Trips/Day | Classic (ICONIC) | E-Bike (EFIT/G5) | E-Bike Share | Member Share | Mean Min |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in y25["monthly_trends"]:
        lines.append(
            f"| `{r['month']}` | {r['clean_trips']:,} | {r['clean_trips_per_day']:,.1f} | {r['classic_iconic_trips']:,} | {r['ebike_efit_trips']:,} | {r['ebike_share_pct']:.2f}% | {r['member_share_pct']:.2f}% | {r['mean_duration_min']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## 10 lowest-ridership winter days in 2025 (blizzard / extreme cold floor)",
            "",
            "| Rank | Date | Day | Clean Trips | E-Bike Share | Member Share | Mean Duration (min) |",
            "| ---: | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for idx, r in enumerate(y25["lowest_10_winter_days"], start=1):
        lines.append(
            f"| {idx} | `{r['date']}` | {r['day_of_week']} | {r['clean_trips']:,} | {r['ebike_share_pct']:.2f}% | {r['member_share_pct']:.2f}% | {r['mean_duration_min']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## 5 lowest-ridership winter days in 2026 YTD",
            "",
            "| Rank | Date | Day | Clean Trips | E-Bike Share | Member Share | Mean Duration (min) |",
            "| ---: | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for idx, r in enumerate(y26["lowest_10_winter_days"][:5], start=1):
        lines.append(
            f"| {idx} | `{r['date']}` | {r['day_of_week']} | {r['clean_trips']:,} | {r['ebike_share_pct']:.2f}% | {r['member_share_pct']:.2f}% | {r['mean_duration_min']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 10 winter start stations (2025 Dec/Jan/Feb)",
            "",
            "| Rank | Start Station | Winter Clean Trips | Winter Share | Summer Clean Trips |",
            "| ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for r in y25["top_15_winter_start_stations"][:10]:
        lines.append(
            f"| {r['rank']} | {r['station_name']} | {r['winter_clean_trips']:,} | {r['winter_share_pct']:.2f}% | {r['summer_clean_trips']:,} |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit: zero-duration, maintenance trips, and fleet-label drift",
            "",
            f"- **Zero-second trips (2025):** **{dt25['zero_second_trips']:,}** rows (`Trip_Duration == 0`)",
            f"- **Short <60s nonzero trips (2025):** **{dt25['sub_60s_nonzero_trips']:,}** rows (total same-station <60s dock checks / immediate redocks: **{dt25['same_station_sub_60s_trips']:,}**)",
            f"- **Over-24h unreturned/outlier trips (2025):** **{dt25['over_24h_trips']:,}** rows (`Trip_Duration > 86,400s`)",
            f"- **Missing End Station IDs (2025):** **{dt25['null_end_station_rows']:,}** rows",
            f"- **Fleet label drift (2025 vs 2026):** 2025 uses `{list(y25['bike_models_clean'].keys())}` (`EFIT` + `EFIT G5` for e-bikes), whereas 2026 YTD drops `EFIT G5` and introduces `ASTRO` (`{y26['bike_models_clean']}`).",
            f"- **Archive layout drift:** 2025 ZIP ships 12 monthly CSVs, whereas 2026 YTD ZIP ships 1 combined CSV.",
            "",
            "## Caveats",
            "",
        ]
    )
    for c in findings["caveats"]:
        lines.append(f"- {c}")

    lines.extend(["", "## Attribution", "", ATTRIBUTION, ""])
    return "\n".join(lines)


def assert_clean_outputs(text: str, label: str) -> None:
    lowered = text.lower()
    for term in FIREWALL_FORBIDDEN:
        if term in lowered:
            raise RuntimeError(f"Identity firewall violation ({term}) in {label}")
    if "\u2014" in text:
        raise RuntimeError(f"Em dash found in {label}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build EP08 Blizzard Bike Share findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN ZIP files.")
    args = parser.parse_args()

    pkg = fetch_ckan_package(DATASET_SLUG)
    res_by_id = {r["id"]: r for r in pkg.get("resources", [])}

    sources: dict[str, Any] = {}
    results: dict[int, dict[str, Any]] = {}

    for year, cfg in RESOURCES.items():
        res = res_by_id[cfg["resource_id"]]
        dest = RAW_DIR / cfg["filename"]
        if args.refresh or not dest.exists() or dest.stat().st_size == 0:
            download_file(res["url"], dest)
        summary = process_bikeshare_zip(dest, year)
        results[year] = summary
        key = "bikeshare_2025" if year == 2025 else "bikeshare_2026_ytd"
        sources[key] = {
            "dataset_slug": DATASET_SLUG,
            "package_id": pkg["id"],
            "package_refresh_rate": pkg.get("refresh_rate"),
            "package_last_refreshed": pkg.get("last_refreshed"),
            "license_id": pkg.get("license_id"),
            "resource_id": res["id"],
            "resource_name": res["name"],
            "resource_last_modified": res.get("last_modified"),
            "download_url": res["url"],
            "raw_filename": str(dest.relative_to(REPO_ROOT)),
            "sha256": sha256_file(dest),
            "row_count": summary["raw_rows"],
            "clean_row_count": summary["clean_rows"],
            "date_window": summary["date_window"],
        }

    y25 = results[2025]
    y26 = results[2026]
    sc25 = y25["seasonal_comparison"]
    low25 = y25["lowest_10_winter_days"][0]
    peak25 = y25["highest_10_days_overall"][0]
    low26 = y26["lowest_10_winter_days"][0]
    top_st25 = y25["top_15_winter_start_stations"][0]

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "EP08",
            "slug": "ep08-blizzard-bikeshare",
            "title": "Blizzard Bike Share: Who Rides Bike Share Toronto on the Coldest Days of the Year",
            "pillar": "Getting Around",
            "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "pull_date": now_utc.strftime("%Y-%m-%d"),
        },
        "attribution": {
            "licence": ATTRIBUTION,
            "licence_url": "https://open.toronto.ca/open-data-license/",
            "non_affiliation": NON_AFFILIATION,
        },
        "sources": sources,
        "headline_metrics": {
            "raw_rows_2025": y25["raw_rows"],
            "clean_trips_2025": y25["clean_rows"],
            "excluded_rows_2025": y25["excluded_rows"],
            "raw_rows_2026_ytd": y26["raw_rows"],
            "clean_trips_2026_ytd": y26["clean_rows"],
            "winter_clean_trips_2025": sc25["winter_clean_trips"],
            "summer_clean_trips_2025": sc25["summer_clean_trips"],
            "winter_median_daily_2025": sc25["winter_median_daily_trips"],
            "summer_median_daily_2025": sc25["summer_median_daily_trips"],
            "summer_to_winter_median_ratio_2025": sc25["summer_to_winter_daily_median_ratio"],
            "winter_ebike_share_pct_2025": sc25["winter_ebike_share_pct"],
            "summer_ebike_share_pct_2025": sc25["summer_ebike_share_pct"],
            "winter_member_share_pct_2025": sc25["winter_member_share_pct"],
            "summer_member_share_pct_2025": sc25["summer_member_share_pct"],
            "lowest_day_2025_date": low25["date"],
            "lowest_day_2025_dow": low25["day_of_week"],
            "lowest_day_2025_trips": low25["clean_trips"],
            "lowest_day_2025_pct_of_winter_median": sc25["lowest_day_vs_winter_median_pct"],
            "lowest_day_2025_member_share_pct": low25["member_share_pct"],
            "peak_day_2025_date": peak25["date"],
            "peak_day_2025_trips": peak25["clean_trips"],
            "lowest_day_2026_date": low26["date"],
            "lowest_day_2026_dow": low26["day_of_week"],
            "lowest_day_2026_trips": low26["clean_trips"],
            "top_winter_station_2025": top_st25["station_name"],
            "top_winter_station_2025_trips": top_st25["winter_clean_trips"],
        },
        "years": {
            "2025": y25,
            "2026_ytd": y26,
        },
        "caveats": [
            "Trip-duration cleaning filter: Verified rider metrics exclude zero-second dock glitches, sub-60-second false starts or maintenance dock checks, and trips exceeding 24 hours (86,400 seconds). Raw counts are reported alongside clean counts for full auditability.",
            "No built-in weather column: Bike Share Toronto ridership CSVs omit temperature and snowfall columns. Lowest-ridership winter days capture the empirical winter ridership trough (typically major snowstorms or extreme cold alerts) as a ridership signal.",
            "2026 YTD is partial-year: 2026 ridership stops at the latest published month in the CKAN archive; full-year seasonal ratios use complete calendar year 2025.",
            "Fleet model naming changed between 2025 (ICONIC, EFIT, EFIT G5) and 2026 (ICONIC, EFIT, ASTRO); ASTRO is tracked separately from EFIT e-bikes to avoid misclassifying fleet models.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "ep08_blizzard_bikeshare.json")
    assert_clean_outputs(md_str, "ep08_blizzard_bikeshare.md")

    (FINDINGS_DIR / "ep08_blizzard_bikeshare.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "ep08_blizzard_bikeshare.md").write_text(md_str, encoding="utf-8")

    print(
        f"[ep08] 2025 clean={y25['clean_rows']:,} (winter med={sc25['winter_median_daily_trips']:,.1f}, "
        f"summer med={sc25['summer_median_daily_trips']:,.1f}, low={low25['date']}:{low25['clean_trips']:,}) | "
        f"2026_ytd clean={y26['clean_rows']:,} -> findings/ep08_blizzard_bikeshare.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
