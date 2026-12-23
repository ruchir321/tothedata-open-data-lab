#!/usr/bin/env python3
"""Reproducible Episode 11 ETL: The Wave Tank (Toronto Beaches E. coli Water Quality and Rain Runoff).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. toronto-beaches-water-quality (toronto-beaches-water-quality - 4326.csv)
  2. toronto-beaches-observations (toronto-beaches-observations.csv)

Outputs:
  - findings/ep11_wave_tank_beaches.json
  - findings/ep11_wave_tank_beaches.md

Run from repository root:
  uv run python pipelines/ep11_wave_tank_beaches/build_beaches_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep11_wave_tank_beaches/.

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
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep11_wave_tank_beaches"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

WQ_SLUG = "toronto-beaches-water-quality"
WQ_RESOURCE_ID = "fa96223e-ccf8-4c0a-817b-6f5039311287"
WQ_FILENAME = "toronto_beaches_water_quality_4326.csv"

OBS_SLUG = "toronto-beaches-observations"
OBS_RESOURCE_ID = "42551dd8-a3c1-45fa-9e8b-674c43b4d3b7"
OBS_FILENAME = "toronto_beaches_observations.csv"

TORONTO_THRESHOLD = 100.0
PROVINCIAL_LEGACY_THRESHOLD = 200.0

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
    with urllib.request.urlopen(req, timeout=180) as resp, tmp.open("wb") as out:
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


def assert_clean_outputs(text: str, label: str) -> None:
    lowered = text.lower()
    for term in FIREWALL_FORBIDDEN:
        if term in lowered:
            raise RuntimeError(f"Identity firewall violation ({term}) in {label}")
    if "\u2014" in text:
        raise RuntimeError(f"Em dash found in {label}")


def summarize_beach_rankings(daily_df: pd.DataFrame) -> list[dict[str, Any]]:
    rows = []
    for beach, grp in daily_df.groupby("beachName"):
        n_days = int(len(grp))
        adv_100 = int((grp["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
        adv_200 = int((grp["geomean_ecoli"] >= PROVINCIAL_LEGACY_THRESHOLD).sum())
        rows.append(
            {
                "beach_name": str(beach),
                "beach_days_sampled": n_days,
                "swimsafe_days_under_100": n_days - adv_100,
                "advisory_days_ge_100": adv_100,
                "swimsafe_rate_100_pct": pct(n_days - adv_100, n_days, 2),
                "advisory_rate_100_pct": pct(adv_100, n_days, 2),
                "advisory_days_ge_200": adv_200,
                "swimsafe_rate_200_pct": pct(n_days - adv_200, n_days, 2),
                "median_daily_geomean": round(float(grp["geomean_ecoli"].median()), 1),
                "p90_daily_geomean": round(float(grp["geomean_ecoli"].quantile(0.90)), 1),
                "max_daily_geomean": round(float(grp["geomean_ecoli"].max()), 1),
            }
        )
    rows.sort(key=lambda r: (-r["swimsafe_rate_100_pct"], r["median_daily_geomean"], r["beach_name"]))
    for i, r in enumerate(rows, start=1):
        r["cleanest_rank"] = i
    return rows


def render_markdown(findings: dict[str, Any]) -> str:
    ep = findings["episode"]
    hm = findings["headline_metrics"]
    s_wq = findings["sources"]["water_quality"]
    s_obs = findings["sources"]["observations"]
    rain = findings["rainfall_impact_2008_2026"]
    traps = findings["data_trap_audit"]

    lines: list[str] = [
        f"# Episode 11 Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        f"- **Water quality dataset:** `{s_wq['dataset_slug']}` (package `{s_wq['package_id']}`), resource `{s_wq['resource_id']}` (`{s_wq['resource_name']}`, CKAN `last_modified`: `{s_wq['resource_last_modified']}`, rows: **{s_wq['row_count']:,}**, valid E. coli rows: **{hm['valid_ecoli_rows']:,}**, SHA-256 `{s_wq['sha256']}`)",
        f"- **Beach observations dataset:** `{s_obs['dataset_slug']}` (package `{s_obs['package_id']}`), resource `{s_obs['resource_id']}` (`{s_obs['resource_name']}`, CKAN `last_modified`: `{s_obs['resource_last_modified']}`, rows: **{s_obs['row_count']:,}**, SHA-256 `{s_obs['sha256']}`)",
        f"- **Date coverage:** Water quality `{hm['wq_min_date']}` to `{hm['wq_max_date']}` ({hm['total_beach_days']:,} daily beach geometric means across {hm['beach_count']} beaches); observations `{hm['obs_min_date']}` to `{hm['obs_max_date']}`",
        f"- **Licence attribution:** {ATTRIBUTION}",
        f"- **Non-affiliation:** {NON_AFFILIATION}",
        "",
        "## Headline verified numbers",
        "",
        f"- **2026 season SwimSafe rate (Toronto 100 CFU/100mL standard):** Across **{hm['beach_days_2026']:,}** sampled beach-days in 2026, **{hm['swimsafe_rate_100_pct_2026']}%** met Toronto's strict `< 100 CFU/100mL` geometric mean standard (**{hm['advisory_days_100_2026']}** advisory days), versus **{hm['swimsafe_rate_200_pct_2026']}%** under the older/provincial `200 CFU/100mL` threshold (**{hm['advisory_days_200_2026']}** advisory days)",
        f"- **2026 cleanest vs. most-posted beach:** **{hm['cleanest_beach_2026']}** posted the highest SwimSafe rate at **{hm['cleanest_beach_2026_pct']}%** ({hm['cleanest_beach_2026_advisories']} advisories in {hm['cleanest_beach_2026_days']} days), while **{hm['most_posted_beach_2026']}** posted the lowest at **{hm['most_posted_beach_2026_pct']}%** ({hm['most_posted_beach_2026_advisories']} advisories, a **{hm['beach_gap_pp_2026']} percentage-point** spread)",
        f"- **5-year modern baseline (2022 to 2026):** **{hm['swimsafe_rate_100_pct_5yr']}%** SwimSafe at 100 CFU/100mL across **{hm['beach_days_5yr']:,}** beach-days; **{hm['cleanest_beach_5yr']}** leads (**{hm['cleanest_beach_5yr_pct']}%**) and **{hm['most_posted_beach_5yr']}** trails (**{hm['most_posted_beach_5yr_pct']}%**)",
        f"- **Threshold impact (100 vs. 200 CFU/100mL, all-time 2007 to 2026):** Lowering the posting cutoff from 200 to 100 CFU/100mL increases total advisory beach-days from **{hm['advisory_days_200_all_time']:,}** ({hm['advisory_rate_200_all_time_pct']}%) to **{hm['advisory_days_100_all_time']:,}** ({hm['advisory_rate_100_all_time_pct']}%), a **{hm['threshold_100_vs_200_multiplier_all_time']}x** increase in precautionary postings",
        f"- **Rain runoff effect (matched 2008 to 2026 observations):** After prior-day rainfall (`rain_prev_day == Yes`), advisory rates jump to **{rain['prior_day_rain']['advisory_rate_100_pct']}%** (median E. coli **{rain['prior_day_rain']['median_geomean']}** CFU/100mL) versus **{rain['prior_day_dry']['advisory_rate_100_pct']}%** on dry prior days (median **{rain['prior_day_dry']['median_geomean']}** CFU/100mL), a **{rain['prior_day_rain_advisory_multiplier']}x** spike in SwimSafe failures",
        "",
        "## 2026 beach-by-beach SwimSafe rankings (Toronto 100 vs. 200 CFU/100mL)",
        "",
        "| Rank | Beach | Days Sampled | SwimSafe (<100) | Advisories (>=100) | SwimSafe (<200) | Median Geomean | Max Geomean |",
        "| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in findings["beach_rankings_2026"]:
        lines.append(
            f"| {r['cleanest_rank']} | {r['beach_name']} | {r['beach_days_sampled']} | {r['swimsafe_rate_100_pct']:.2f}% | {r['advisory_days_ge_100']} | {r['swimsafe_rate_200_pct']:.2f}% | {r['median_daily_geomean']:.1f} | {r['max_daily_geomean']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## 5-year beach-by-beach rankings (2022 to 2026)",
            "",
            "| Rank | Beach | Days Sampled | SwimSafe (<100) | Advisories (>=100) | SwimSafe (<200) | Median Geomean |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["beach_rankings_2022_2026"]:
        lines.append(
            f"| {r['cleanest_rank']} | {r['beach_name']} | {r['beach_days_sampled']} | {r['swimsafe_rate_100_pct']:.2f}% | {r['advisory_days_ge_100']} | {r['swimsafe_rate_200_pct']:.2f}% | {r['median_daily_geomean']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## Rainfall and stormwater runoff impact (joined observations 2008 to 2026)",
            "",
            "| Condition | Matched Beach-Days | SwimSafe (<100) | Advisory Rate (>=100) | Median Geomean |",
            "| --- | ---: | ---: | ---: | ---: |",
            f"| Same-day rain = No | {rain['same_day_dry']['beach_days']:,} | {rain['same_day_dry']['swimsafe_rate_100_pct']:.2f}% | {rain['same_day_dry']['advisory_rate_100_pct']:.2f}% | {rain['same_day_dry']['median_geomean']:.1f} |",
            f"| Same-day rain = Yes | {rain['same_day_rain']['beach_days']:,} | {rain['same_day_rain']['swimsafe_rate_100_pct']:.2f}% | {rain['same_day_rain']['advisory_rate_100_pct']:.2f}% | {rain['same_day_rain']['median_geomean']:.1f} |",
            f"| Prior-day rain = No (t-1 dry) | {rain['prior_day_dry']['beach_days']:,} | {rain['prior_day_dry']['swimsafe_rate_100_pct']:.2f}% | {rain['prior_day_dry']['advisory_rate_100_pct']:.2f}% | {rain['prior_day_dry']['median_geomean']:.1f} |",
            f"| Prior-day rain = Yes (t-1 rain) | {rain['prior_day_rain']['beach_days']:,} | {rain['prior_day_rain']['swimsafe_rate_100_pct']:.2f}% | {rain['prior_day_rain']['advisory_rate_100_pct']:.2f}% | {rain['prior_day_rain']['median_geomean']:.1f} |",
            "",
            "## Monthly seasonality across all beaches (2007 to 2026)",
            "",
            "| Month | Beach-Days | SwimSafe (<100) | Advisory Rate (>=100) | Median Geomean |",
            "| --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["monthly_seasonality_all_time"]:
        lines.append(
            f"| {r['month_name']} | {r['beach_days']:,} | {r['swimsafe_rate_100_pct']:.2f}% | {r['advisory_rate_100_pct']:.2f}% | {r['median_geomean']:.1f} |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit and caveats",
            "",
            f"- **Geometric mean vs. arithmetic mean trap:** {traps['geomean_vs_arithmean_note']}",
            f"- **Missing `eColi` rows:** {traps['missing_ecoli_note']}",
            f"- **Multi-site daily aggregation:** {traps['multi_site_note']}",
            "",
            "## Caveats",
            "",
        ]
    )
    for c in findings["caveats"]:
        lines.append(f"- {c}")

    lines.extend(["", "## Attribution", "", ATTRIBUTION, ""])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build EP11 Toronto Beaches Water Quality findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN CSV files.")
    args = parser.parse_args()

    wq_pkg = fetch_ckan_package(WQ_SLUG)
    wq_res = next(r for r in wq_pkg["resources"] if r["id"] == WQ_RESOURCE_ID)
    wq_dest = RAW_DIR / WQ_FILENAME
    if args.refresh or not wq_dest.exists() or wq_dest.stat().st_size == 0:
        download_file(wq_res["url"], wq_dest)

    obs_pkg = fetch_ckan_package(OBS_SLUG)
    obs_res = next(r for r in obs_pkg["resources"] if r["id"] == OBS_RESOURCE_ID)
    obs_dest = RAW_DIR / OBS_FILENAME
    if args.refresh or not obs_dest.exists() or obs_dest.stat().st_size == 0:
        download_file(obs_res["url"], obs_dest)

    wq = pd.read_csv(wq_dest)
    obs = pd.read_csv(obs_dest)

    wq_total_rows = int(len(wq))
    wq["eColi_num"] = pd.to_numeric(wq["eColi"], errors="coerce")
    missing_ecoli_rows = int(wq["eColi_num"].isna().sum())
    valid_wq = wq[wq["eColi_num"].notna() & (wq["eColi_num"] > 0)].copy()
    valid_wq["date"] = pd.to_datetime(valid_wq["collectionDate"], errors="coerce")
    valid_wq = valid_wq[valid_wq["date"].notna()].copy()
    valid_wq["year"] = valid_wq["date"].dt.year
    valid_wq["month"] = valid_wq["date"].dt.month
    valid_wq["log_ecoli"] = np.log(valid_wq["eColi_num"].astype(float))

    max_raw_sample = float(valid_wq["eColi_num"].max())

    # Daily geometric mean AND arithmetic mean per (beachName, date)
    daily = (
        valid_wq.groupby(["beachName", "date", "year", "month"], as_index=False)
        .agg(
            sites_sampled=("eColi_num", "size"),
            mean_log=("log_ecoli", "mean"),
            arith_mean=("eColi_num", "mean"),
            max_site_ecoli=("eColi_num", "max"),
        )
    )
    daily["geomean_ecoli"] = np.exp(daily["mean_log"])

    arith_adv_100 = int((daily["arith_mean"] >= TORONTO_THRESHOLD).sum())
    geo_adv_100 = int((daily["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
    geo_adv_200 = int((daily["geomean_ecoli"] >= PROVINCIAL_LEGACY_THRESHOLD).sum())

    total_beach_days = int(len(daily))
    d26 = daily[daily["year"] == 2026]
    d5yr = daily[(daily["year"] >= 2022) & (daily["year"] <= 2026)]

    rank_2026 = summarize_beach_rankings(d26)
    rank_5yr = summarize_beach_rankings(d5yr)
    rank_all = summarize_beach_rankings(daily)

    # Yearly trend
    yearly_rows = []
    for yr, grp in daily.groupby("year"):
        n_d = int(len(grp))
        a100 = int((grp["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
        a200 = int((grp["geomean_ecoli"] >= PROVINCIAL_LEGACY_THRESHOLD).sum())
        yearly_rows.append(
            {
                "year": int(yr),
                "beach_days": n_d,
                "advisory_days_ge_100": a100,
                "swimsafe_rate_100_pct": pct(n_d - a100, n_d, 2),
                "advisory_days_ge_200": a200,
                "swimsafe_rate_200_pct": pct(n_d - a200, n_d, 2),
                "median_geomean": round(float(grp["geomean_ecoli"].median()), 1),
            }
        )

    # Monthly seasonality (May-Sep)
    month_names = {5: "May", 6: "June", 7: "July", 8: "August", 9: "September"}
    monthly_rows = []
    for m, grp in daily.groupby("month"):
        n_d = int(len(grp))
        a100 = int((grp["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
        monthly_rows.append(
            {
                "month": int(m),
                "month_name": month_names.get(int(m), str(m)),
                "beach_days": n_d,
                "advisory_days_ge_100": a100,
                "swimsafe_rate_100_pct": pct(n_d - a100, n_d, 2),
                "advisory_rate_100_pct": pct(a100, n_d, 2),
                "median_geomean": round(float(grp["geomean_ecoli"].median()), 1),
            }
        )

    # Observations rain join (same day and t-1 prior day)
    obs["date"] = pd.to_datetime(obs["dataCollectionDate"], errors="coerce")
    obs_clean = obs[obs["date"].notna()].copy()
    obs_clean["rain_norm"] = obs_clean["rain"].fillna("").astype(str).str.strip().str.title()
    obs_clean["rain_mm"] = pd.to_numeric(obs_clean["rainAmount"], errors="coerce")
    obs_dedup = (
        obs_clean.groupby(["beachName", "date"], as_index=False)
        .agg(
            rain_norm=("rain_norm", "first"),
            rain_mm=("rain_mm", "max"),
            water_temp=("waterTemp", "first"),
        )
    )

    same_join = daily.merge(obs_dedup, on=["beachName", "date"], how="inner")
    obs_prev = obs_dedup.copy()
    obs_prev["date"] = obs_prev["date"] + pd.Timedelta(days=1)
    prev_join = daily.merge(obs_prev, on=["beachName", "date"], how="inner")

    def rain_bucket_stats(frame: pd.DataFrame, val: str) -> dict[str, Any]:
        sub = frame[frame["rain_norm"] == val]
        n = int(len(sub))
        a100 = int((sub["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
        return {
            "beach_days": n,
            "advisory_days_ge_100": a100,
            "swimsafe_rate_100_pct": pct(n - a100, n, 2),
            "advisory_rate_100_pct": pct(a100, n, 2),
            "median_geomean": round(float(sub["geomean_ecoli"].median()), 1) if n else 0.0,
        }

    same_dry = rain_bucket_stats(same_join, "No")
    same_rain = rain_bucket_stats(same_join, "Yes")
    prev_dry = rain_bucket_stats(prev_join, "No")
    prev_rain = rain_bucket_stats(prev_join, "Yes")

    rain_summary = {
        "same_day_matched_rows": int(len(same_join)),
        "prior_day_matched_rows": int(len(prev_join)),
        "same_day_dry": same_dry,
        "same_day_rain": same_rain,
        "prior_day_dry": prev_dry,
        "prior_day_rain": prev_rain,
        "prior_day_rain_advisory_multiplier": round(
            prev_rain["advisory_rate_100_pct"] / prev_dry["advisory_rate_100_pct"], 2
        )
        if prev_dry["advisory_rate_100_pct"]
        else None,
    }

    d26_days = int(len(d26))
    d26_a100 = int((d26["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())
    d26_a200 = int((d26["geomean_ecoli"] >= PROVINCIAL_LEGACY_THRESHOLD).sum())
    d5_days = int(len(d5yr))
    d5_a100 = int((d5yr["geomean_ecoli"] >= TORONTO_THRESHOLD).sum())

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "EP11",
            "slug": "ep11-wave-tank-beaches",
            "title": "The Wave Tank: Toronto Beach E. coli Water Quality, Thresholds, and Post-Rain Spikes",
            "pillar": "Your Block",
            "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "pull_date": now_utc.strftime("%Y-%m-%d"),
        },
        "attribution": {
            "licence": ATTRIBUTION,
            "licence_url": "https://open.toronto.ca/open-data-license/",
            "non_affiliation": NON_AFFILIATION,
        },
        "sources": {
            "water_quality": {
                "dataset_slug": WQ_SLUG,
                "package_id": wq_pkg["id"],
                "package_refresh_rate": wq_pkg.get("refresh_rate"),
                "package_last_refreshed": wq_pkg.get("last_refreshed"),
                "license_id": wq_pkg.get("license_id"),
                "resource_id": wq_res["id"],
                "resource_name": wq_res["name"],
                "resource_last_modified": wq_res.get("last_modified"),
                "download_url": wq_res["url"],
                "raw_filename": str(wq_dest.relative_to(REPO_ROOT)),
                "sha256": sha256_file(wq_dest),
                "row_count": wq_total_rows,
            },
            "observations": {
                "dataset_slug": OBS_SLUG,
                "package_id": obs_pkg["id"],
                "package_refresh_rate": obs_pkg.get("refresh_rate"),
                "package_last_refreshed": obs_pkg.get("last_refreshed"),
                "license_id": obs_pkg.get("license_id"),
                "resource_id": obs_res["id"],
                "resource_name": obs_res["name"],
                "resource_last_modified": obs_res.get("last_modified"),
                "download_url": obs_res["url"],
                "raw_filename": str(obs_dest.relative_to(REPO_ROOT)),
                "sha256": sha256_file(obs_dest),
                "row_count": int(len(obs)),
            },
        },
        "headline_metrics": {
            "raw_wq_rows": wq_total_rows,
            "valid_ecoli_rows": int(len(valid_wq)),
            "missing_ecoli_rows": missing_ecoli_rows,
            "missing_ecoli_pct": pct(missing_ecoli_rows, wq_total_rows, 2),
            "beach_count": int(daily["beachName"].nunique()),
            "total_beach_days": total_beach_days,
            "wq_min_date": str(valid_wq["date"].min().date()),
            "wq_max_date": str(valid_wq["date"].max().date()),
            "obs_min_date": str(obs_clean["date"].min().date()),
            "obs_max_date": str(obs_clean["date"].max().date()),
            "beach_days_2026": d26_days,
            "advisory_days_100_2026": d26_a100,
            "swimsafe_rate_100_pct_2026": pct(d26_days - d26_a100, d26_days, 2),
            "advisory_days_200_2026": d26_a200,
            "swimsafe_rate_200_pct_2026": pct(d26_days - d26_a200, d26_days, 2),
            "cleanest_beach_2026": rank_2026[0]["beach_name"],
            "cleanest_beach_2026_pct": rank_2026[0]["swimsafe_rate_100_pct"],
            "cleanest_beach_2026_advisories": rank_2026[0]["advisory_days_ge_100"],
            "cleanest_beach_2026_days": rank_2026[0]["beach_days_sampled"],
            "most_posted_beach_2026": rank_2026[-1]["beach_name"],
            "most_posted_beach_2026_pct": rank_2026[-1]["swimsafe_rate_100_pct"],
            "most_posted_beach_2026_advisories": rank_2026[-1]["advisory_days_ge_100"],
            "beach_gap_pp_2026": round(
                rank_2026[0]["swimsafe_rate_100_pct"] - rank_2026[-1]["swimsafe_rate_100_pct"], 2
            ),
            "beach_days_5yr": d5_days,
            "swimsafe_rate_100_pct_5yr": pct(d5_days - d5_a100, d5_days, 2),
            "cleanest_beach_5yr": rank_5yr[0]["beach_name"],
            "cleanest_beach_5yr_pct": rank_5yr[0]["swimsafe_rate_100_pct"],
            "most_posted_beach_5yr": rank_5yr[-1]["beach_name"],
            "most_posted_beach_5yr_pct": rank_5yr[-1]["swimsafe_rate_100_pct"],
            "advisory_days_100_all_time": geo_adv_100,
            "advisory_rate_100_all_time_pct": pct(geo_adv_100, total_beach_days, 2),
            "advisory_days_200_all_time": geo_adv_200,
            "advisory_rate_200_all_time_pct": pct(geo_adv_200, total_beach_days, 2),
            "threshold_100_vs_200_multiplier_all_time": round(geo_adv_100 / geo_adv_200, 2) if geo_adv_200 else None,
            "prior_day_rain_advisory_multiplier": rain_summary["prior_day_rain_advisory_multiplier"],
        },
        "beach_rankings_2026": rank_2026,
        "beach_rankings_2022_2026": rank_5yr,
        "beach_rankings_all_time": rank_all,
        "yearly_trends": yearly_rows,
        "monthly_seasonality_all_time": monthly_rows,
        "rainfall_impact_2008_2026": rain_summary,
        "data_trap_audit": {
            "geomean_vs_arithmean_note": (
                f"Single-site samples reach up to {max_raw_sample:,.0f} CFU/100mL. Using a naive arithmetic mean "
                f"instead of the regulatory geometric mean inflates all-time >=100 CFU advisory beach-days from "
                f"{geo_adv_100:,} to {arith_adv_100:,} (+{arith_adv_100 - geo_adv_100:,} false advisories)."
            ),
            "missing_ecoli_note": (
                f"{missing_ecoli_rows:,} of {wq_total_rows:,} rows ({pct(missing_ecoli_rows, wq_total_rows, 2)}%) have "
                "blank eColi values (for example end-of-season Sept 16 collection placeholders) and must be excluded before log-transforming."
            ),
            "multi_site_note": (
                "Each beach is sampled across 5 to 6 spatial monitoring sites per day; raw row counts (~5x daily beach-days) "
                "must be aggregated to daily beach-level geometric means before computing SwimSafe rates."
            ),
        },
        "caveats": [
            "Toronto vs. Ontario threshold: Toronto Public Health issues SwimSafe beach advisories when the daily geometric mean reaches 100 E. coli CFU/100mL, stricter than Ontario's 200 CFU/100mL provincial guideline.",
            "Lab turnaround lag: E. coli samples require ~24 hours of laboratory incubation, so posted beach advisories often reflect water collected the previous morning.",
            "Summer swimming season only: Monitoring runs primarily June through early September (with occasional late-May samples); off-season water quality is not sampled.",
            "Blue Flag / localized factors: High-advisory beaches (such as Marie Curtis Park East near Etobicoke Creek and Sunnyside behind the Western Breakwall) reflect watershed stormwater runoff, restricted water circulation, and waterfowl presence.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "ep11_wave_tank_beaches.json")
    assert_clean_outputs(md_str, "ep11_wave_tank_beaches.md")

    (FINDINGS_DIR / "ep11_wave_tank_beaches.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "ep11_wave_tank_beaches.md").write_text(md_str, encoding="utf-8")

    print(
        f"[ep11] rows={wq_total_rows:,} (beach_days={total_beach_days:,}) | "
        f"2026 SwimSafe(<100)={findings['headline_metrics']['swimsafe_rate_100_pct_2026']}% | "
        f"cleanest={rank_2026[0]['beach_name']} ({rank_2026[0]['swimsafe_rate_100_pct']}%) vs "
        f"most_posted={rank_2026[-1]['beach_name']} ({rank_2026[-1]['swimsafe_rate_100_pct']}%) -> findings/ep11_wave_tank_beaches.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
