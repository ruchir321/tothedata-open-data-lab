#!/usr/bin/env python3
"""Reproducible Bench ETL: DineSafe Aggregate Audit (Strict Zero-Defamation Edition).

Pulls (or reuses cached) City of Toronto Open Data CKAN resource for:
  1. dinesafe (Dinesafe.csv)

STRICT ZERO-DEFAMATION RULE:
  Individual establishment names, street addresses, phone numbers, and establishment IDs
  are stripped and NEVER emitted in findings JSON or Markdown. All metrics are aggregated
  strictly by inspection status, infraction severity, deficiency category, year, or FSA.

Outputs:
  - findings/dinesafe_aggregate.json
  - findings/dinesafe_aggregate.md

Run from repository root:
  uv run python pipelines/bench_dinesafe_aggregate/build_dinesafe_findings.py
Pass --refresh to re-download raw CKAN CSV into data/raw/bench_dinesafe_aggregate/.

Contains information licensed under the Open Government Licence - Toronto.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "bench_dinesafe_aggregate"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

DATASET_SLUG = "dinesafe"
RESOURCE_ID = "af0f5b8a-4b73-4a50-8781-65e949792b40"
RAW_FILENAME = "dinesafe.csv"

TORONTO_FSA_RE = re.compile(r"\b(M[0-9][A-Z])\s?[0-9][A-Z][0-9]\b")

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


def assert_clean_outputs(text: str, label: str, forbidden_est_ids: list[str]) -> None:
    lowered = text.lower()
    for term in FIREWALL_FORBIDDEN:
        if term in lowered:
            raise RuntimeError(f"Identity firewall violation ({term}) in {label}")
    if "\u2014" in text:
        raise RuntimeError(f"Em dash found in {label}")
    for eid in forbidden_est_ids:
        if eid and eid in text:
            raise RuntimeError(f"Zero-defamation guardrail triggered: establishment ID {eid} leaked in {label}")


def render_markdown(findings: dict[str, Any]) -> str:
    ep = findings["episode"]
    hm = findings["headline_metrics"]
    src = findings["sources"]["dinesafe"]
    traps = findings["data_trap_audit"]

    lines: list[str] = [
        f"# Bench Audit Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        f"- **Dataset:** `{src['dataset_slug']}` (package `{src['package_id']}`), resource `{src['resource_id']}` (`{src['resource_name']}`, CKAN `last_modified`: `{src['resource_last_modified']}`, raw rows: **{src['row_count']:,}**, SHA-256 `{src['sha256']}`)",
        f"- **Inspection window:** `{hm['min_inspection_date']}` to `{hm['max_inspection_date']}`",
        "- **Zero-defamation guardrail:** Strictly aggregate by status, severity, infraction category, year, and Toronto FSA. Zero individual restaurant names, addresses, phone numbers, or establishment IDs appear in this receipt.",
        f"- **Licence attribution:** {ATTRIBUTION}",
        f"- **Non-affiliation:** {NON_AFFILIATION}",
        "",
        "## Headline verified numbers (deduplicated inspection level)",
        "",
        f"- **Inspection universe:** **{hm['unique_establishments']:,}** unique food establishments across **{hm['unique_inspections']:,}** unique inspections (deduplicated from **{hm['raw_infraction_rows']:,}** raw infraction-level rows)",
        f"- **True inspection-level outcomes:** **Pass {hm['inspection_pass_pct']}%** ({hm['inspection_pass_count']:,}), **Conditional Pass {hm['inspection_conditional_pct']}%** ({hm['inspection_conditional_count']:,}), **Closed {hm['inspection_closed_pct']}%** ({hm['inspection_closed_count']:,})",
        f"- **Mandatory row-level inflation trap:** Counting raw CSV rows without deduplicating `(estId, inspectionDate)` inflates Conditional Pass from **{hm['inspection_conditional_pct']}%** to **{hm['raw_row_conditional_pct']}%** (**{hm['raw_vs_dedup_conditional_multiplier']}x** distortion) because Conditional Pass visits log multiple infraction rows",
        f"- **Latest status per establishment:** Of **{hm['unique_establishments']:,}** establishments, **{hm['latest_est_pass_pct']}%** ({hm['latest_est_pass_count']:,}) hold a current Pass, **{hm['latest_est_conditional_pct']}%** ({hm['latest_est_conditional_count']:,}) Conditional Pass, and **{hm['latest_est_closed_pct']}%** ({hm['latest_est_closed_count']:,}) Closed on their most recent recorded inspection",
        f"- **Infraction severity distribution (all {hm['raw_infraction_rows']:,} rows):** No infraction (**{hm['severity_none_count']:,}**, {hm['severity_none_pct']}%), Minor (**{hm['severity_minor_count']:,}**, {hm['severity_minor_pct']}%), Significant (**{hm['severity_significant_count']:,}**, {hm['severity_significant_pct']}%), Crucial (**{hm['severity_crucial_count']:,}**, {hm['severity_crucial_pct']}%)",
        f"- **Court fines recorded:** **{hm['fined_rows_count']:,}** infraction rows with positive fines totaling **${hm['total_fines_cad']:,.2f}** (mean **${hm['mean_fine_when_fined_cad']:,.2f}** per fined infraction)",
        "",
        "## Deduplication audit: raw rows vs. unique inspections vs. latest establishment status",
        "",
        "| Unit of Analysis | Total | Pass (%) | Conditional Pass (%) | Closed (%) |",
        "| --- | ---: | ---: | ---: | ---: |",
        f"| Raw CSV rows (infraction-level) | {hm['raw_infraction_rows']:,} | {hm['raw_row_pass_pct']:.2f}% | {hm['raw_row_conditional_pct']:.2f}% | {hm['raw_row_closed_pct']:.2f}% |",
        f"| **Unique Inspections (`estId` + `inspectionDate`)** | **{hm['unique_inspections']:,}** | **{hm['inspection_pass_pct']:.2f}%** | **{hm['inspection_conditional_pct']:.2f}%** | **{hm['inspection_closed_pct']:.2f}%** |",
        f"| Latest Status per Unique Establishment | {hm['unique_establishments']:,} | {hm['latest_est_pass_pct']:.2f}% | {hm['latest_est_conditional_pct']:.2f}% | {hm['latest_est_closed_pct']:.2f}% |",
        "",
        "## Yearly inspection outcomes (2024 to 2026)",
        "",
        "| Year | Unique Inspections | Pass (%) | Conditional Pass (%) | Closed (%) | Crucial Infractions |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in findings["yearly_inspection_trends"]:
        lines.append(
            f"| {r['year']} | {r['unique_inspections']:,} | {r['pass_pct']:.2f}% | {r['conditional_pass_pct']:.2f}% | {r['closed_pct']:.2f}% | {r['crucial_infractions']:,} |"
        )

    lines.extend(
        [
            "",
            "## Top 12 aggregate deficiency categories (all logged infractions)",
            "",
            "| Rank | Deficiency Category | Infraction Rows | Share of Infractions | Crucial Rows |",
            "| ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_deficiency_categories"][:12]:
        lines.append(
            f"| {r['rank']} | {r['deficiency_category']} | {r['count']:,} | {r['share_of_infractions_pct']:.2f}% | {r['crucial_count']:,} |"
        )

    lines.extend(
        [
            "",
            "## Top 10 Toronto FSAs by Conditional Pass + Closed rate (min 500 inspections, aggregate only)",
            "",
            "| Rank | FSA | Inspections | Pass (%) | Conditional Pass (%) | Closed (%) | Non-Pass (%) |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_fsa_non_pass_rates_min500"][:10]:
        lines.append(
            f"| {r['rank']} | `{r['fsa']}` | {r['inspections']:,} | {r['pass_pct']:.2f}% | {r['conditional_pass_pct']:.2f}% | {r['closed_pct']:.2f}% | {r['non_pass_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit and caveats",
            "",
            f"- **Row-level vs. inspection-level inflation:** {traps['row_vs_inspection_note']}",
            f"- **Conflicting statuses within same inspection:** {traps['conflicting_status_inspections']} inspections had >1 status on the same date.",
            f"- **Rolling 3-year window:** {traps['rolling_window_note']}",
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
    parser = argparse.ArgumentParser(description="Build Bench DineSafe Aggregate findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN CSV.")
    args = parser.parse_args()

    pkg = fetch_ckan_package(DATASET_SLUG)
    res = next(r for r in pkg["resources"] if r["id"] == RESOURCE_ID)
    dest = RAW_DIR / RAW_FILENAME
    if args.refresh or not dest.exists() or dest.stat().st_size == 0:
        download_file(res["url"], dest)

    df = pd.read_csv(dest, dtype=str, low_memory=False)
    raw_rows = int(len(df))

    # Extract sample establishment IDs purely for output-leak verification (never emitted)
    sample_est_ids = [str(x) for x in df["estId"].dropna().unique()[:50]]

    df["status_clean"] = df["inspectionStatus"].fillna("(BLANK)").str.strip()
    df["severity_clean"] = df["severity"].fillna("NONE/PASS").str.strip().replace("", "NONE/PASS")
    df["def_clean"] = df["deficiencyDesc"].fillna("").str.strip()
    df["type_clean"] = df["typeDesc"].fillna("").str.strip()
    df["date_dt"] = pd.to_datetime(df["inspectionDate"], errors="coerce")
    df["year"] = df["date_dt"].dt.year
    df["fsa"] = df["address"].fillna("").str.extract(TORONTO_FSA_RE, expand=False)
    df["fine_num"] = pd.to_numeric(df["amountFined"], errors="coerce").fillna(0.0)

    # Audit conflicting statuses within same (estId, inspectionDate)
    status_nunique = df.groupby(["estId", "inspectionDate"])["status_clean"].nunique()
    conflicting_insp = int((status_nunique > 1).sum())

    # Deduplicate to unique inspection (estId, inspectionDate)
    insp = (
        df.groupby(["estId", "inspectionDate"], as_index=False)
        .agg(
            status=("status_clean", "first"),
            year=("year", "first"),
            date_dt=("date_dt", "first"),
            fsa=("fsa", "first"),
            infraction_rows=("severity_clean", lambda s: int((s != "NONE/PASS").sum())),
            crucial_rows=("severity_clean", lambda s: int((s == "C - Crucial").sum())),
        )
    )
    unique_inspections = int(len(insp))
    unique_establishments = int(df["estId"].nunique())

    # Latest inspection per unique establishment
    latest_est = (
        insp.sort_values(["estId", "date_dt"])
        .groupby("estId", as_index=False)
        .tail(1)
    )

    def status_breakdown(series: pd.Series) -> dict[str, Any]:
        total = int(len(series))
        vc = series.value_counts().to_dict()
        out = {}
        for k, v in vc.items():
            out[str(k)] = {"count": int(v), "pct": pct(v, total, 2)}
        return out

    raw_status = status_breakdown(df["status_clean"])
    insp_status = status_breakdown(insp["status"])
    est_status = status_breakdown(latest_est["status"])

    sev_vc = df["severity_clean"].value_counts().to_dict()
    infraction_only = df[df["severity_clean"] != "NONE/PASS"]
    infraction_row_count = int(len(infraction_only))

    # Yearly trend
    yearly_rows = []
    for yr, grp in insp.dropna(subset=["year"]).groupby("year"):
        yr_int = int(yr)
        n = int(len(grp))
        vc = grp["status"].value_counts()
        yearly_rows.append(
            {
                "year": yr_int,
                "unique_inspections": n,
                "pass_count": int(vc.get("Pass", 0)),
                "pass_pct": pct(vc.get("Pass", 0), n, 2),
                "conditional_pass_count": int(vc.get("Conditional Pass", 0)),
                "conditional_pass_pct": pct(vc.get("Conditional Pass", 0), n, 2),
                "closed_count": int(vc.get("Closed", 0)),
                "closed_pct": pct(vc.get("Closed", 0), n, 2),
                "crucial_infractions": int(grp["crucial_rows"].sum()),
            }
        )
    yearly_rows.sort(key=lambda r: r["year"])

    # Top 15 aggregate deficiency categories
    def_grp = (
        infraction_only[infraction_only["def_clean"] != ""]
        .groupby("def_clean")
        .agg(
            count=("severity_clean", "size"),
            crucial_count=("severity_clean", lambda s: int((s == "C - Crucial").sum())),
            significant_count=("severity_clean", lambda s: int((s == "S - Significant").sum())),
            minor_count=("severity_clean", lambda s: int((s == "M - Minor").sum())),
        )
        .sort_values("count", ascending=False)
    )
    top_deficiencies = [
        {
            "rank": i,
            "deficiency_category": str(cat),
            "count": int(row["count"]),
            "share_of_infractions_pct": pct(row["count"], infraction_row_count, 2),
            "crucial_count": int(row["crucial_count"]),
            "significant_count": int(row["significant_count"]),
            "minor_count": int(row["minor_count"]),
        }
        for i, (cat, row) in enumerate(def_grp.head(15).iterrows(), start=1)
    ]

    # Top 10 specific regulation infraction types (aggregate)
    type_grp = (
        infraction_only[infraction_only["type_clean"] != ""]
        .groupby("type_clean")
        .agg(
            count=("severity_clean", "size"),
            crucial_count=("severity_clean", lambda s: int((s == "C - Crucial").sum())),
        )
        .sort_values("count", ascending=False)
    )
    top_types = [
        {
            "rank": i,
            "regulation_infraction": str(t),
            "count": int(row["count"]),
            "share_of_infractions_pct": pct(row["count"], infraction_row_count, 2),
            "crucial_count": int(row["crucial_count"]),
        }
        for i, (t, row) in enumerate(type_grp.head(10).iterrows(), start=1)
    ]

    # FSA aggregate non-pass rate (strictly min 500 inspections for privacy & stability)
    fsa_rows = []
    for fsa, grp in insp.dropna(subset=["fsa"]).groupby("fsa"):
        n = int(len(grp))
        if n < 500:
            continue
        vc = grp["status"].value_counts()
        p_cnt = int(vc.get("Pass", 0))
        c_cnt = int(vc.get("Conditional Pass", 0))
        cl_cnt = int(vc.get("Closed", 0))
        fsa_rows.append(
            {
                "fsa": str(fsa),
                "inspections": n,
                "unique_establishments": int(grp["estId"].nunique()),
                "pass_count": p_cnt,
                "pass_pct": pct(p_cnt, n, 2),
                "conditional_pass_count": c_cnt,
                "conditional_pass_pct": pct(c_cnt, n, 2),
                "closed_count": cl_cnt,
                "closed_pct": pct(cl_cnt, n, 2),
                "non_pass_pct": pct(c_cnt + cl_cnt, n, 2),
            }
        )
    fsa_rows.sort(key=lambda r: (-r["non_pass_pct"], -r["inspections"]))
    for i, r in enumerate(fsa_rows, start=1):
        r["rank"] = i

    fined_pos = df[df["fine_num"] > 0]["fine_num"]
    fined_cnt = int(len(fined_pos))
    total_fines = round(float(fined_pos.sum()), 2)

    raw_cond_pct = raw_status.get("Conditional Pass", {}).get("pct", 0.0)
    insp_cond_pct = insp_status.get("Conditional Pass", {}).get("pct", 0.0)

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "BENCH-DINESAFE",
            "slug": "dinesafe-aggregate",
            "title": "DineSafe Toronto Aggregate Inspection Audit (Zero-Defamation Rollup)",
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
            "dinesafe": {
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
                "row_count": raw_rows,
            }
        },
        "headline_metrics": {
            "raw_infraction_rows": raw_rows,
            "unique_inspections": unique_inspections,
            "unique_establishments": unique_establishments,
            "min_inspection_date": str(df["date_dt"].min().date()),
            "max_inspection_date": str(df["date_dt"].max().date()),
            "inspection_pass_count": insp_status.get("Pass", {}).get("count", 0),
            "inspection_pass_pct": insp_status.get("Pass", {}).get("pct", 0.0),
            "inspection_conditional_count": insp_status.get("Conditional Pass", {}).get("count", 0),
            "inspection_conditional_pct": insp_cond_pct,
            "inspection_closed_count": insp_status.get("Closed", {}).get("count", 0),
            "inspection_closed_pct": insp_status.get("Closed", {}).get("pct", 0.0),
            "raw_row_pass_pct": raw_status.get("Pass", {}).get("pct", 0.0),
            "raw_row_conditional_pct": raw_cond_pct,
            "raw_row_closed_pct": raw_status.get("Closed", {}).get("pct", 0.0),
            "raw_vs_dedup_conditional_multiplier": round(raw_cond_pct / insp_cond_pct, 2) if insp_cond_pct else None,
            "latest_est_pass_count": est_status.get("Pass", {}).get("count", 0),
            "latest_est_pass_pct": est_status.get("Pass", {}).get("pct", 0.0),
            "latest_est_conditional_count": est_status.get("Conditional Pass", {}).get("count", 0),
            "latest_est_conditional_pct": est_status.get("Conditional Pass", {}).get("pct", 0.0),
            "latest_est_closed_count": est_status.get("Closed", {}).get("count", 0),
            "latest_est_closed_pct": est_status.get("Closed", {}).get("pct", 0.0),
            "severity_none_count": int(sev_vc.get("NONE/PASS", 0)),
            "severity_none_pct": pct(sev_vc.get("NONE/PASS", 0), raw_rows, 2),
            "severity_minor_count": int(sev_vc.get("M - Minor", 0)),
            "severity_minor_pct": pct(sev_vc.get("M - Minor", 0), raw_rows, 2),
            "severity_significant_count": int(sev_vc.get("S - Significant", 0)),
            "severity_significant_pct": pct(sev_vc.get("S - Significant", 0), raw_rows, 2),
            "severity_crucial_count": int(sev_vc.get("C - Crucial", 0)),
            "severity_crucial_pct": pct(sev_vc.get("C - Crucial", 0), raw_rows, 2),
            "fined_rows_count": fined_cnt,
            "total_fines_cad": total_fines,
            "mean_fine_when_fined_cad": round(total_fines / fined_cnt, 2) if fined_cnt else 0.0,
        },
        "status_audit": {
            "raw_rows": raw_status,
            "unique_inspections": insp_status,
            "latest_per_establishment": est_status,
        },
        "severity_breakdown": {
            k: {"count": int(v), "pct": pct(v, raw_rows, 2)}
            for k, v in sorted(sev_vc.items(), key=lambda kv: -kv[1])
        },
        "yearly_inspection_trends": yearly_rows,
        "top_15_deficiency_categories": top_deficiencies,
        "top_10_regulation_infractions": top_types,
        "top_15_fsa_non_pass_rates_min500": fsa_rows[:15],
        "data_trap_audit": {
            "row_vs_inspection_note": (
                f"Dinesafe.csv emits one row per observed infraction (or 1 row if zero infractions). Counting raw rows "
                f"({raw_rows:,}) inflates Conditional Pass from {insp_cond_pct}% ({insp_status.get('Conditional Pass', {}).get('count', 0):,} "
                f"of {unique_inspections:,} inspections) to {raw_cond_pct}% ({raw_status.get('Conditional Pass', {}).get('count', 0):,} rows)."
            ),
            "conflicting_status_inspections": conflicting_insp,
            "rolling_window_note": (
                f"The live Dinesafe.csv feed holds a rolling window from {df['date_dt'].min().date()} to {df['date_dt'].max().date()} "
                "(roughly 3 years); 2023 is partial (Nov-Dec only) and should not be compared to full calendar years."
            ),
        },
        "caveats": [
            "Strict zero-defamation policy: Individual restaurant names, street addresses, phone numbers, and establishment IDs are completely excluded from this audit. All figures are citywide, yearly, category, or high-volume FSA (>=500 inspections) aggregates.",
            "Re-inspection dynamics: Establishments receiving a Conditional Pass or Closure undergo mandatory rapid re-inspection (usually within 24 to 48 hours), so inspection-level Pass totals include follow-up clearance visits.",
            "Rolling publication window: Live Dinesafe.csv contains roughly 3 years of active records; older historical records live in the separate historical archive.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "dinesafe_aggregate.json", sample_est_ids)
    assert_clean_outputs(md_str, "dinesafe_aggregate.md", sample_est_ids)

    (FINDINGS_DIR / "dinesafe_aggregate.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "dinesafe_aggregate.md").write_text(md_str, encoding="utf-8")

    print(
        f"[dinesafe] rows={raw_rows:,} -> inspections={unique_inspections:,} across {unique_establishments:,} ests | "
        f"Pass={findings['headline_metrics']['inspection_pass_pct']}%, Cond={insp_cond_pct}%, Closed={findings['headline_metrics']['inspection_closed_pct']}% -> findings/dinesafe_aggregate.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
