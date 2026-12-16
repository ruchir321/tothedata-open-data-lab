#!/usr/bin/env python3
"""Reproducible Episode 1 evidence builder: Toronto 311 Per-Capita Ward Map (2026).

Queries Toronto Open Data CKAN API (or reads cached raw downloads in ./raw/)
for:
  1. 311-service-requests-customer-initiated (2026 ZIP)
  2. ward-profiles-25-ward-model (2021 Census 25-ward populations + ward names)

Writes verified findings/ep01_311_evidence.json and findings/ep01_311_evidence.md.
Run via: uv run --with openpyxl python data/ep01-311-wrapped/compute_ep01_stats.py
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
SR_DATASET_SLUG = "311-service-requests-customer-initiated"
SR_RESOURCE_ID = "99b7f283-7345-4f5a-a126-d078ed4f3419"
SR_URL = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/"
    "2e54bc0e-4399-4076-b717-351df5918ae7/resource/"
    "99b7f283-7345-4f5a-a126-d078ed4f3419/download/sr2026.zip"
)

WARD_DATASET_SLUG = "ward-profiles-25-ward-model"
WARD_POP_RESOURCE_ID = "16a31e1d-b4d9-4cf0-b5b3-2e3937cb4121"
WARD_POP_URL = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/"
    "6678e1a6-d25f-4dff-b2b7-aa8f042bc2eb/resource/"
    "16a31e1d-b4d9-4cf0-b5b3-2e3937cb4121/download/"
    "2023-wardprofiles-2011-2021-censusdata_rev0719.xlsx"
)
WARD_NAMES_RESOURCE_ID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"
WARD_NAMES_URL = (
    "https://ckan0.cf.opendata.inter.prod-toronto.ca/dataset/"
    "6678e1a6-d25f-4dff-b2b7-aa8f042bc2eb/resource/"
    "ea4cc466-bd4d-40c6-a616-7abfa9d7398f/download/25-wardnames-numbers.xlsx"
)

WARD_NUM_RE = re.compile(r"\((\d+)\)\s*$")
MIN_WARD_COUNT_LIFT = 50
MIN_CITY_COUNT_LIFT = 200


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "tothedata-open-data-lab/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, dest.open("wb") as out:
        while True:
            chunk = resp.read(1024 * 256)
            if not chunk:
                break
            out.write(chunk)


def fetch_ckan_metadata(slug: str) -> dict[str, Any]:
    url = f"{CKAN_BASE}/package_show?id={slug}"
    req = urllib.request.Request(url, headers={"User-Agent": "tothedata-open-data-lab/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if not payload.get("success"):
        raise RuntimeError(f"CKAN package_show failed for {slug}")
    return payload["result"]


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


def analyze_sr2026(zip_path: Path) -> dict[str, Any]:
    total_rows = 0
    assigned_ward_rows = 0
    unassigned_ward_counter: Counter[str] = Counter()
    min_ts: str | None = None
    max_ts: str | None = None
    monthly_counts: Counter[str] = Counter()
    status_counts: Counter[str] = Counter()
    division_counts: Counter[str] = Counter()
    city_type_counts: Counter[str] = Counter()
    assigned_type_counts: Counter[str] = Counter()
    ward_counts: Counter[int] = Counter()
    ward_type_counts: dict[int, Counter[str]] = defaultdict(Counter)
    ward_raw_labels: dict[int, Counter[str]] = defaultdict(Counter)

    with zipfile.ZipFile(zip_path) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if len(csv_names) != 1:
            raise RuntimeError(f"Expected 1 CSV inside {zip_path}, found {csv_names}")
        csv_name = csv_names[0]
        with zf.open(csv_name, "r") as raw_f:
            text_f = io.TextIOWrapper(raw_f, encoding="cp1252", errors="replace", newline="")
            reader = csv.DictReader(text_f)
            for row in reader:
                total_rows += 1
                ts = (row.get("Creation Date") or "").strip()
                if ts:
                    if min_ts is None or ts < min_ts:
                        min_ts = ts
                    if max_ts is None or ts > max_ts:
                        max_ts = ts
                    monthly_counts[ts[:7]] += 1

                status = (row.get("Status") or "").strip() or "(blank)"
                status_counts[status] += 1

                division = (row.get("Division") or "").strip() or "(blank)"
                division_counts[division] += 1

                sr_type = (row.get("Service Request Type") or "").strip() or "(blank)"
                city_type_counts[sr_type] += 1

                ward_str = (row.get("Ward") or "").strip()
                m = WARD_NUM_RE.search(ward_str)
                if m:
                    wnum = int(m.group(1))
                    if 1 <= wnum <= 25:
                        assigned_ward_rows += 1
                        ward_counts[wnum] += 1
                        ward_type_counts[wnum][sr_type] += 1
                        assigned_type_counts[sr_type] += 1
                        ward_raw_labels[wnum][ward_str] += 1
                        continue
                unassigned_ward_counter[ward_str or "(blank)"] += 1

    return {
        "csv_filename": csv_name,
        "total_rows": total_rows,
        "assigned_ward_rows": assigned_ward_rows,
        "unassigned_ward_rows": total_rows - assigned_ward_rows,
        "unassigned_ward_breakdown": dict(unassigned_ward_counter.most_common()),
        "min_creation_timestamp": min_ts,
        "max_creation_timestamp": max_ts,
        "monthly_counts": dict(sorted(monthly_counts.items())),
        "status_counts": dict(status_counts.most_common()),
        "division_counts": dict(division_counts.most_common()),
        "city_type_counts": city_type_counts,
        "assigned_type_counts": assigned_type_counts,
        "ward_counts": ward_counts,
        "ward_type_counts": ward_type_counts,
    }


def build_evidence(repo_root: Path, refresh: bool = False) -> dict[str, Any]:
    raw_dir = repo_root / "data" / "raw" / "ep01_311_wrapped"
    sr_zip = raw_dir / "sr2026.zip"
    ward_pop_xlsx = raw_dir / "ward_profiles_2021.xlsx"
    ward_names_xlsx = raw_dir / "ward_names_numbers.xlsx"

    pull_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if refresh or not sr_zip.exists():
        download_file(SR_URL, sr_zip)
    if refresh or not ward_pop_xlsx.exists():
        download_file(WARD_POP_URL, ward_pop_xlsx)
    if refresh or not ward_names_xlsx.exists():
        download_file(WARD_NAMES_URL, ward_names_xlsx)

    sr_meta = fetch_ckan_metadata(SR_DATASET_SLUG)
    ward_meta = fetch_ckan_metadata(WARD_DATASET_SLUG)

    sr_res_meta = next(r for r in sr_meta["resources"] if r["id"] == SR_RESOURCE_ID)
    ward_pop_res_meta = next(r for r in ward_meta["resources"] if r["id"] == WARD_POP_RESOURCE_ID)
    ward_names_res_meta = next(r for r in ward_meta["resources"] if r["id"] == WARD_NAMES_RESOURCE_ID)

    ward_names = load_ward_names(ward_names_xlsx)
    toronto_pop_reported, ward_pops = load_ward_populations(ward_pop_xlsx)
    sum_ward_pops = sum(ward_pops.values())

    sr = analyze_sr2026(sr_zip)
    total_rows = sr["total_rows"]
    assigned_rows = sr["assigned_ward_rows"]
    city_type_counts: Counter[str] = sr["city_type_counts"]
    assigned_type_counts: Counter[str] = sr["assigned_type_counts"]
    ward_counts: Counter[int] = sr["ward_counts"]
    ward_type_counts: dict[int, Counter[str]] = sr["ward_type_counts"]

    top_10_citywide = [
        {
            "rank": idx,
            "service_request_type": sr_type,
            "count": count,
            "share_pct": round(count / total_rows * 100.0, 2),
        }
        for idx, (sr_type, count) in enumerate(city_type_counts.most_common(10), 1)
    ]

    citywide_per_10k_all = round(total_rows / toronto_pop_reported * 10000.0, 1)
    citywide_per_10k_assigned = round(assigned_rows / sum_ward_pops * 10000.0, 1)

    ward_rows: list[dict[str, Any]] = []
    for wnum in range(1, 26):
        wcount = ward_counts[wnum]
        wpop = ward_pops[wnum]
        per_10k = wcount / wpop * 10000.0
        top_raw_type, top_raw_count = ward_type_counts[wnum].most_common(1)[0]

        over_indexed: list[dict[str, Any]] = []
        for sr_type, wt_count in ward_type_counts[wnum].items():
            city_t_count = assigned_type_counts[sr_type]
            if wt_count < MIN_WARD_COUNT_LIFT or city_t_count < MIN_CITY_COUNT_LIFT:
                continue
            ward_share = wt_count / wcount
            city_share = city_t_count / assigned_rows
            lift = ward_share / city_share
            over_indexed.append(
                {
                    "service_request_type": sr_type,
                    "ward_count": wt_count,
                    "city_assigned_count": city_t_count,
                    "ward_share_pct": round(ward_share * 100.0, 2),
                    "city_share_pct": round(city_share * 100.0, 2),
                    "lift": round(lift, 2),
                }
            )
        over_indexed.sort(key=lambda x: (-x["lift"], -x["ward_count"]))

        ward_rows.append(
            {
                "ward_number": wnum,
                "ward_name": ward_names[wnum],
                "raw_requests": wcount,
                "population_2021": wpop,
                "requests_per_10k": round(per_10k, 1),
                "share_of_assigned_requests_pct": round(wcount / assigned_rows * 100.0, 2),
                "top_raw_complaint": {
                    "service_request_type": top_raw_type,
                    "ward_count": top_raw_count,
                    "ward_share_pct": round(top_raw_count / wcount * 100.0, 2),
                },
                "standout_over_indexed_complaint": over_indexed[0] if over_indexed else None,
                "top_3_over_indexed_complaints": over_indexed[:3],
            }
        )

    by_per_10k = sorted(ward_rows, key=lambda x: (-x["requests_per_10k"], x["ward_number"]))
    for rank, item in enumerate(by_per_10k, 1):
        item["rank_per_10k"] = rank

    by_raw = sorted(ward_rows, key=lambda x: (-x["raw_requests"], x["ward_number"]))
    for rank, item in enumerate(by_raw, 1):
        item["rank_raw"] = rank

    wards_sorted_per_10k = sorted(ward_rows, key=lambda x: x["rank_per_10k"])

    highest = wards_sorted_per_10k[0]
    lowest = wards_sorted_per_10k[-1]

    evidence = {
        "schema_version": "1.0",
        "episode": "ep01-311-wrapped",
        "title": "Toronto 311 Per-Capita Ward Map (2026 YTD Evidence)",
        "pull_timestamp_utc": pull_ts,
        "sources": {
            "service_requests_2026": {
                "dataset_slug": SR_DATASET_SLUG,
                "package_id": sr_meta["id"],
                "resource_id": SR_RESOURCE_ID,
                "resource_name": sr_res_meta["name"],
                "last_modified": sr_res_meta["last_modified"],
                "download_url": SR_URL,
                "local_path": sr_zip.relative_to(repo_root).as_posix(),
                "csv_filename": sr["csv_filename"],
                "sha256": sha256_file(sr_zip),
                "size_bytes": sr_zip.stat().st_size,
            },
            "ward_profiles_2021": {
                "dataset_slug": WARD_DATASET_SLUG,
                "package_id": ward_meta["id"],
                "resource_id": WARD_POP_RESOURCE_ID,
                "resource_name": ward_pop_res_meta["name"],
                "last_modified": ward_pop_res_meta["last_modified"],
                "download_url": WARD_POP_URL,
                "local_path": ward_pop_xlsx.relative_to(repo_root).as_posix(),
                "sheet_used": "2021 One Variable",
                "metric_used": "Total - Age (2021 Census population in private households)",
                "sha256": sha256_file(ward_pop_xlsx),
                "size_bytes": ward_pop_xlsx.stat().st_size,
            },
            "ward_names_25": {
                "dataset_slug": WARD_DATASET_SLUG,
                "package_id": ward_meta["id"],
                "resource_id": WARD_NAMES_RESOURCE_ID,
                "resource_name": ward_names_res_meta["name"],
                "last_modified": ward_names_res_meta["last_modified"],
                "download_url": WARD_NAMES_URL,
                "local_path": ward_names_xlsx.relative_to(repo_root).as_posix(),
                "sha256": sha256_file(ward_names_xlsx),
                "size_bytes": ward_names_xlsx.stat().st_size,
            },
        },
        "coverage": {
            "min_creation_timestamp": sr["min_creation_timestamp"],
            "max_creation_timestamp": sr["max_creation_timestamp"],
            "date_range_label": f"{sr['min_creation_timestamp'][:10]} to {sr['max_creation_timestamp'][:10]}",
            "months_covered": len(sr["monthly_counts"]),
            "monthly_counts": sr["monthly_counts"],
            "extrapolation_used": False,
        },
        "citywide_summary": {
            "total_requests_2026_ytd": total_rows,
            "assigned_ward_requests": assigned_rows,
            "unassigned_ward_requests": sr["unassigned_ward_rows"],
            "unassigned_ward_pct": round(sr["unassigned_ward_rows"] / total_rows * 100.0, 2),
            "unassigned_ward_breakdown": sr["unassigned_ward_breakdown"],
            "toronto_population_2021_reported": toronto_pop_reported,
            "sum_of_25_ward_populations_2021": sum_ward_pops,
            "citywide_requests_per_10k_all": citywide_per_10k_all,
            "citywide_requests_per_10k_assigned": citywide_per_10k_assigned,
            "highest_per_10k_ward": {
                "ward_number": highest["ward_number"],
                "ward_name": highest["ward_name"],
                "requests_per_10k": highest["requests_per_10k"],
                "raw_requests": highest["raw_requests"],
                "population_2021": highest["population_2021"],
            },
            "lowest_per_10k_ward": {
                "ward_number": lowest["ward_number"],
                "ward_name": lowest["ward_name"],
                "requests_per_10k": lowest["requests_per_10k"],
                "raw_requests": lowest["raw_requests"],
                "population_2021": lowest["population_2021"],
            },
            "highest_to_lowest_per_10k_ratio": round(
                highest["requests_per_10k"] / lowest["requests_per_10k"], 2
            ),
            "unique_service_request_types": len(city_type_counts),
            "status_counts": sr["status_counts"],
            "division_counts": sr["division_counts"],
        },
        "top_10_citywide_request_types": top_10_citywide,
        "over_index_methodology": {
            "definition": "lift = (ward_count_of_type / ward_total_requests) / (city_assigned_count_of_type / total_assigned_requests)",
            "min_ward_count": MIN_WARD_COUNT_LIFT,
            "min_city_assigned_count": MIN_CITY_COUNT_LIFT,
        },
        "wards_by_per_10k_rank": wards_sorted_per_10k,
        "caveats": [
            (
                f"Partial-year 2026 window: records span {sr['min_creation_timestamp'][:10]} "
                f"to {sr['max_creation_timestamp'][:10]} ({len(sr['monthly_counts'])} complete months "
                f"published on 2026-12-08). December 2026 is not included and no values are extrapolated."
            ),
            (
                f"Unassigned wards: {sr['unassigned_ward_rows']:,} of {total_rows:,} requests "
                f"({sr['unassigned_ward_rows'] / total_rows * 100.0:.2f}%) have no 25-ward assignment "
                f"(breakdown: {sr['unassigned_ward_breakdown']}). These are included in citywide totals "
                f"and excluded from ward-level counts and lift denominators."
            ),
            (
                "Population denominator lag: Toronto Open Data's latest official 25-ward population "
                "table is the 2021 Census (population in private households: 2,761,285 citywide; "
                "sum of 25 rounded wards: "
                f"{sum_ward_pops:,}). Fast-growing downtown and waterfront wards (e.g., Ward 10 "
                "Spadina-Fort York, Ward 13 Toronto Centre) have higher 2026 actual populations than "
                "in 2021, which inflates their 2026-per-2021-census rates relative to slower-growing wards."
            ),
            (
                "Reporting propensity bias: 311 measures resident and passerby reporting activity, "
                "not true underlying problem rates. Higher counts can reflect higher civic engagement, "
                "commuter/visitor foot traffic, or familiarity with 311 channels."
            ),
            (
                "Urban form and service scope bias: the dataset covers customer-initiated requests in "
                "only 6 of 45 City divisions (Solid Waste, Transportation, Toronto Water, Municipal "
                "Licensing & Standards, Environment/Climate/Forestry, Parks & Recreation) and represents "
                "a subset of 311 contacts. Curbside waste and tree complaints skew toward low-rise "
                "residential wards compared to high-rise condo/apartment wards."
            ),
        ],
    }
    return evidence


def render_markdown(ev: dict[str, Any]) -> str:
    cov = ev["coverage"]
    cs = ev["citywide_summary"]
    s_sr = ev["sources"]["service_requests_2026"]
    s_wp = ev["sources"]["ward_profiles_2021"]
    s_wn = ev["sources"]["ward_names_25"]
    hi = cs["highest_per_10k_ward"]
    lo = cs["lowest_per_10k_ward"]

    lines: list[str] = [
        "# Episode 1 Evidence: Toronto 311 Per-Capita Ward Map (2026 YTD)",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull timestamp (UTC):** `{ev['pull_timestamp_utc']}`",
        f"- **311 dataset:** `{s_sr['dataset_slug']}` (package `{s_sr['package_id']}`), resource `{s_sr['resource_id']}` (`{s_sr['resource_name']}`, CKAN `last_modified`: `{s_sr['last_modified']}`, SHA-256 `{s_sr['sha256'][:16]}...`)",
        f"- **Ward population dataset:** `{s_wp['dataset_slug']}` (package `{s_wp['package_id']}`), resource `{s_wp['resource_id']}` (`{s_wp['resource_name']}`, sheet `{s_wp['sheet_used']}`, SHA-256 `{s_wp['sha256'][:16]}...`)",
        f"- **Ward names resource:** `{s_wn['resource_id']}` (`{s_wn['resource_name']}`, SHA-256 `{s_wn['sha256'][:16]}...`)",
        f"- **Verified 2026 date range:** `{cov['min_creation_timestamp']}` to `{cov['max_creation_timestamp']}` ({cov['months_covered']} months; `extrapolation_used: false`)",
        "",
        "## Headline verified numbers",
        "",
        f"- **Total 2026 YTD requests ({cov['date_range_label']}):** **{cs['total_requests_2026_ytd']:,}**",
        f"- **Requests assigned to a 25-ward boundary:** **{cs['assigned_ward_requests']:,}** ({100.0 - cs['unassigned_ward_pct']:.2f}%)",
        f"- **Unassigned / blank ward requests:** **{cs['unassigned_ward_requests']:,}** ({cs['unassigned_ward_pct']:.2f}%)",
        f"- **Citywide rate (assigned requests / sum of 25 ward populations):** **{cs['citywide_requests_per_10k_assigned']:,.1f}** per 10,000 residents (all requests / reported Toronto 2021 Census pop {cs['toronto_population_2021_reported']:,}: **{cs['citywide_requests_per_10k_all']:,.1f}** per 10,000)",
        f"- **Highest per-capita ward:** **Ward {hi['ward_number']} ({hi['ward_name']})** at **{hi['requests_per_10k']:,.1f}** per 10,000 ({hi['raw_requests']:,} requests / {hi['population_2021']:,} residents)",
        f"- **Lowest per-capita ward:** **Ward {lo['ward_number']} ({lo['ward_name']})** at **{lo['requests_per_10k']:,.1f}** per 10,000 ({lo['raw_requests']:,} requests / {lo['population_2021']:,} residents)",
        f"- **Highest-to-lowest per-capita ratio:** **{cs['highest_to_lowest_per_10k_ratio']:.2f}x**",
        "",
        "## Monthly volume (verified 2026 records)",
        "",
        "| Month | Requests |",
        "| --- | ---: |",
    ]
    for month, cnt in cov["monthly_counts"].items():
        lines.append(f"| {month} | {cnt:,} |")

    lines.extend(
        [
            "",
            "## Top 10 citywide service request types (2026 YTD)",
            "",
            "| Rank | Service Request Type | Requests | Share of Total |",
            "| ---: | --- | ---: | ---: |",
        ]
    )
    for item in ev["top_10_citywide_request_types"]:
        lines.append(
            f"| {item['rank']} | {item['service_request_type']} | {item['count']:,} | {item['share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Ward-by-ward rankings (sorted by requests per 10,000 residents)",
            "",
            (
                f"Standout over-indexed complaint uses `lift = ward_share / city_assigned_share` "
                f"filtered to types with at least {MIN_WARD_COUNT_LIFT} requests in the ward and "
                f"{MIN_CITY_COUNT_LIFT} assigned requests citywide."
            ),
            "",
            "| Per-10k Rank | Ward | Raw Requests | 2021 Pop | Req / 10k | Top Raw Complaint (Share) | Standout Over-Indexed Complaint (Lift, Ward Count) |",
            "| ---: | --- | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for w in ev["wards_by_per_10k_rank"]:
        tr = w["top_raw_complaint"]
        so = w["standout_over_indexed_complaint"]
        so_str = (
            f"{so['service_request_type']} ({so['lift']:.2f}x, {so['ward_count']:,})"
            if so
            else "N/A"
        )
        lines.append(
            f"| {w['rank_per_10k']} | {w['ward_number']}: {w['ward_name']} | "
            f"{w['raw_requests']:,} | {w['population_2021']:,} | {w['requests_per_10k']:,.1f} | "
            f"{tr['service_request_type']} ({tr['ward_share_pct']:.1f}%) | {so_str} |"
        )

    lines.extend(["", "## Data caveats and methodological limits", ""])
    for caveat in ev["caveats"]:
        lines.append(f"- {caveat}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compute Episode 1 Toronto 311 2026 evidence.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN files.")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    evidence = build_evidence(repo_root, refresh=args.refresh)

    findings_dir = repo_root / "findings"
    findings_dir.mkdir(parents=True, exist_ok=True)
    json_path = findings_dir / "ep01_311_evidence.json"
    md_path = findings_dir / "ep01_311_evidence.md"

    json_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(evidence), encoding="utf-8")

    cs = evidence["citywide_summary"]
    cov = evidence["coverage"]
    print(f"Wrote {json_path}")
    print(f"Wrote {md_path}")
    print(f"Date range: {cov['min_creation_timestamp']} -> {cov['max_creation_timestamp']} ({cov['months_covered']} months)")
    print(f"Total requests: {cs['total_requests_2026_ytd']:,} (assigned: {cs['assigned_ward_requests']:,}, unassigned: {cs['unassigned_ward_requests']:,})")
    print(f"Highest per 10k: Ward {cs['highest_per_10k_ward']['ward_number']} {cs['highest_per_10k_ward']['ward_name']} ({cs['highest_per_10k_ward']['requests_per_10k']})")
    print(f"Lowest per 10k: Ward {cs['lowest_per_10k_ward']['ward_number']} {cs['lowest_per_10k_ward']['ward_name']} ({cs['lowest_per_10k_ward']['requests_per_10k']})")


if __name__ == "__main__":
    main()
