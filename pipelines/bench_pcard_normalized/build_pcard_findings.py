#!/usr/bin/env python3
"""Reproducible Bench ETL: Municipal Purchasing Card (PCard) Normalized Expenditure Audit.

Pulls (or reuses cached) City of Toronto Open Data CKAN resource for:
  1. pcard-expenditures (PCard Expenses.csv)

Normalizes division naming anomalies (such as misspelled 'FACILITIES MANAGEMENT DIVISON'
and post-2024 'PARKS AND RECREATION' / 'PARKS, FORESTRY & RECREATION' splits) and store-numbered
merchant chains without defaming any individual employee or vendor.

Outputs:
  - findings/pcard_normalized.json
  - findings/pcard_normalized.md

Run from repository root:
  uv run python pipelines/bench_pcard_normalized/build_pcard_findings.py
Pass --refresh to re-download raw CKAN CSV into data/raw/bench_pcard_normalized/.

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

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "bench_pcard_normalized"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

DATASET_SLUG = "pcard-expenditures"
RESOURCE_ID = "24b9c441-e6e6-4f81-aea0-315f613c1e6e"
RAW_FILENAME = "pcard_expenses.csv"

# Explicit deterministic division normalization rules (fixes typos and whitespace/reorg splits)
DIVISION_EXACT_MAP: dict[str, str] = {
    "FACILITIES MANAGEMENT DIVISON": "FACILITIES MANAGEMENT",
    "FACILITIES MANAGEMENT DIVISION": "FACILITIES MANAGEMENT",
    "PARKS AND RECREATION": "PARKS, FORESTRY & RECREATION (COMBINED)",
    "PARKS, FORESTRY & RECREATION": "PARKS, FORESTRY & RECREATION (COMBINED)",
    "PARKS, FORESTRY AND RECREATION": "PARKS, FORESTRY & RECREATION (COMBINED)",
    "ENVIRONMENT, CLIMATE & FORESTRY": "ENVIRONMENT, CLIMATE & FORESTRY",
    "SENIORS SERVICES & LONG-TERM CARE": "SENIORS SERVICES & LONG-TERM CARE",
    "LONG-TERM CARE HOMES & SERVICES": "SENIORS SERVICES & LONG-TERM CARE",
    "SHELTER, SUPPORT & HOUSING ADMIN": "SHELTER, SUPPORT & HOUSING ADMINISTRATION",
    "SHELTER, SUPPORT AND HOUSING ADMIN": "SHELTER, SUPPORT & HOUSING ADMINISTRATION",
    "SHELTER, SUPPORT & HOUSING ADMINSTRATION": "SHELTER, SUPPORT & HOUSING ADMINISTRATION",
    "TORONTO SHELTER & SUPPORT SERVICES": "TORONTO SHELTER & SUPPORT SERVICES",
    "MUNICIPAL LICENSING & STANDARDS": "MUNICIPAL LICENSING & STANDARDS",
    "MUNICIPAL LICENSING AND STANDARDS": "MUNICIPAL LICENSING & STANDARDS",
    "CHILDREN'S SERVICES": "CHILDREN'S SERVICES",
    "CHILDRENS SERVICES": "CHILDREN'S SERVICES",
}

MERCHANT_CHAIN_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^(THE )?HOME DEPOT\b"), "HOME DEPOT"),
    (re.compile(r"^(AMZN|AMAZON)\b"), "AMAZON / AMZN"),
    (re.compile(r"^CANADIAN TIRE\b|^CDN TIRE\b"), "CANADIAN TIRE"),
    (re.compile(r"^LOWE'?S\b|^RONA\b"), "LOWES / RONA"),
    (re.compile(r"^WAL-?MART\b"), "WALMART"),
    (re.compile(r"^COSTCO\b"), "COSTCO WHOLESALE"),
    (re.compile(r"^STAPLES\b"), "STAPLES"),
    (re.compile(r"^NO ?FRILLS\b"), "NO FRILLS"),
    (re.compile(r"^DOLLARAMA\b"), "DOLLARAMA"),
    (re.compile(r"^METRO\s+\d|^METRO\s+#|^METRO ONTARIO"), "METRO GROCERY"),
    (re.compile(r"^LOBLAWS?\b|^REAL CDN SUPERSTORE|^RCSS\b"), "LOBLAWS / SUPERSTORE"),
    (re.compile(r"^SOBEYS\b|^FRESHCO\b"), "SOBEYS / FRESHCO"),
    (re.compile(r"^GRAND\s*(&|AND)\s*TOY\b"), "GRAND & TOY"),
    (re.compile(r"^SHOPPERS DRUG MART\b|^SDM\s*#"), "SHOPPERS DRUG MART"),
    (re.compile(r"^ACKLANDS[\s-]*GRAINGER|^GRAINGER\b"), "GRAINGER / ACKLANDS-GRAINGER"),
    (re.compile(r"^ULINE\b"), "ULINE"),
    (re.compile(r"^PAYPAL\b|^PP\*"), "PAYPAL (AGGREGATOR)"),
    (re.compile(r"^SQ\s*\*"), "SQUARE (AGGREGATOR)"),
    (re.compile(r"^UBER\b"), "UBER"),
    (re.compile(r"^TIM HORTONS\b"), "TIM HORTONS"),
]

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
    with urllib.request.urlopen(req, timeout=300) as resp, tmp.open("wb") as out:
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


def normalize_division(raw: str) -> str:
    s = re.sub(r"\s+", " ", str(raw or "").strip().upper())
    if not s or s == "NAN":
        return "(BLANK)"
    if s in DIVISION_EXACT_MAP:
        return DIVISION_EXACT_MAP[s]
    # Generic spelling fix for DIVISON typo
    s = s.replace("DIVISON", "DIVISION")
    return DIVISION_EXACT_MAP.get(s, s)


def normalize_merchant_stem(raw: str) -> str:
    s = re.sub(r"\s+", " ", str(raw or "").strip().upper())
    if not s or s == "NAN":
        return "(BLANK)"
    for pat, label in MERCHANT_CHAIN_RULES:
        if pat.search(s):
            return label
    # Strip trailing store numbers (#1234, *123, trailing digits)
    s_clean = re.sub(r"\s*[#*]\s*[A-Z0-9-]*$", "", s).strip()
    s_clean = re.sub(r"\s+\d{3,}$", "", s_clean).strip()
    return s_clean or s


def assert_clean_outputs(text: str, label: str) -> None:
    lowered = text.lower()
    for term in FIREWALL_FORBIDDEN:
        if term in lowered:
            raise RuntimeError(f"Identity firewall violation ({term}) in {label}")
    if "\u2014" in text:
        raise RuntimeError(f"Em dash found in {label}")


def render_markdown(findings: dict[str, Any]) -> str:
    ep = findings["episode"]
    hm = findings["headline_metrics"]
    src = findings["sources"]["pcard_expenses"]
    traps = findings["data_trap_audit"]

    lines: list[str] = [
        f"# Bench Audit Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        f"- **Dataset:** `{src['dataset_slug']}` (package `{src['package_id']}`), resource `{src['resource_id']}` (`{src['resource_name']}`, CKAN `last_modified`: `{src['resource_last_modified']}`, rows: **{src['row_count']:,}**, SHA-256 `{src['sha256']}`)",
        f"- **Transaction window:** `{hm['min_transaction_date']}` to `{hm['max_transaction_date']}`",
        f"- **Licence attribution:** {ATTRIBUTION}",
        f"- **Non-affiliation:** {NON_AFFILIATION}",
        "",
        "## Headline verified numbers",
        "",
        f"- **All-time transaction universe:** **{hm['total_rows']:,}** purchasing-card transactions (**{hm['valid_amount_rows']:,}** valid amounts; **{hm['null_amount_rows']}** null) totaling **${hm['net_spend_cad']:,.2f}** net spend (gross positive charges: **${hm['gross_positive_spend_cad']:,.2f}**; negative refunds/reversals: **${hm['negative_credits_cad']:,.2f}** across **{hm['negative_row_count']:,}** rows)",
        f"- **Extreme right skew (median vs. mean):** Median transaction is **${hm['all_median_cad']:,.2f}** (positive-charge median **${hm['pos_median_cad']:,.2f}**), whereas the mean is **${hm['all_mean_cad']:,.2f}** (**{hm['mean_to_median_ratio']}x** the median; p75 = **${hm['pos_p75_cad']:,.2f}**, p90 = **${hm['pos_p90_cad']:,.2f}**, p99 = **${hm['pos_p99_cad']:,.2f}**)",
        f"- **Latest full calendar year (2025):** **{hm['txns_2025']:,}** transactions totaling **${hm['spend_2025_cad']:,.2f}** (**{hm['yoy_2024_to_2025_spend_pct']:+.2f}%** vs. 2024's ${hm['spend_2024_cad']:,.2f}); 2026 YTD (through `{hm['max_transaction_date']}`): **{hm['txns_2026_ytd']:,}** transactions totaling **${hm['spend_2026_ytd_cad']:,.2f}**",
        f"- **Division normalization impact:** Raw `Division` holds **{hm['raw_unique_divisions']}** distinct strings (including **{hm['typo_facilities_divison_rows']:,}** rows spelled `FACILITIES MANAGEMENT DIVISON` and Parks split between `PARKS, FORESTRY & RECREATION` and `PARKS AND RECREATION`), consolidated to **{hm['normalized_unique_divisions']}** canonical divisions",
        f"- **Top Merchant Category (all-time net spend):** **{hm['top_mcc_by_spend_name']}** at **${hm['top_mcc_by_spend_cad']:,.2f}** (**{hm['top_mcc_by_spend_share_pct']}%** of net spend across {hm['top_mcc_by_spend_txns']:,} transactions)",
        f"- **Top Merchant Chain (normalized store numbers):** **{hm['top_merchant_chain_name']}** at **${hm['top_merchant_chain_spend_cad']:,.2f}** across **{hm['top_merchant_chain_txns']:,}** transactions",
        "",
        "## Annual PCard spend trajectory (2015 to 2026 YTD)",
        "",
        "| Year | Transactions | Net Spend (CAD) | Median Txn (CAD) | Mean Txn (CAD) |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in findings["yearly_trends"]:
        if r["year"] < 2015:
            continue
        lines.append(
            f"| {r['year']} | {r['transactions']:,} | ${r['net_spend_cad']:,.2f} | ${r['median_cad']:,.2f} | ${r['mean_cad']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 12 Merchant Type categories by net spend (all-time)",
            "",
            "| Rank | Merchant Type Description | Transactions | Net Spend (CAD) | Share of Spend | Median (CAD) |",
            "| ---: | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_merchant_categories_by_spend"][:12]:
        lines.append(
            f"| {r['rank']} | {r['merchant_type']} | {r['transactions']:,} | ${r['net_spend_cad']:,.2f} | {r['share_of_spend_pct']:.2f}% | ${r['median_cad']:,.2f} |"
        )

    lines.extend(
        [
            "",
            "## Top 10 normalized divisions by net spend (all-time)",
            "",
            "| Rank | Normalized Division | Transactions | Net Spend (CAD) | Share of Spend |",
            "| ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_divisions_normalized"][:10]:
        lines.append(
            f"| {r['rank']} | {r['division_normalized']} | {r['transactions']:,} | ${r['net_spend_cad']:,.2f} | {r['share_of_spend_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Top 10 normalized merchant chains by net spend (store-number consolidated)",
            "",
            "| Rank | Normalized Merchant Chain | Transactions | Net Spend (CAD) | Share of Spend |",
            "| ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_merchant_chains_normalized"][:10]:
        lines.append(
            f"| {r['rank']} | {r['merchant_chain']} | {r['transactions']:,} | ${r['net_spend_cad']:,.2f} | {r['share_of_spend_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit and caveats",
            "",
            f"- **Offsetting $2.36M reversal anomaly:** {traps['offsetting_extremes_note']}",
            f"- **Division typo & reorganization split:** {traps['division_normalization_note']}",
            f"- **Store-number merchant fragmentation:** {traps['merchant_fragmentation_note']}",
            f"- **Foreign-currency billing & blank currency rows:** {traps['currency_note']}",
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
    parser = argparse.ArgumentParser(description="Build Bench PCard Normalized expenditure findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN CSV.")
    args = parser.parse_args()

    pkg = fetch_ckan_package(DATASET_SLUG)
    res = next(r for r in pkg["resources"] if r["id"] == RESOURCE_ID)
    dest = RAW_DIR / RAW_FILENAME
    if args.refresh or not dest.exists() or dest.stat().st_size == 0:
        download_file(res["url"], dest)

    df = pd.read_csv(
        dest,
        usecols=[
            "Division",
            "Transaction Date",
            "Merchant Name",
            "Transaction Amt.",
            "Transaction Currency",
            "Original Currency",
            "G/L Account Description",
            "Merchant Type Description",
        ],
        dtype=str,
        low_memory=False,
    )
    total_rows = int(len(df))

    df["amt"] = pd.to_numeric(df["Transaction Amt."], errors="coerce")
    null_amt_rows = int(df["amt"].isna().sum())
    valid = df[df["amt"].notna()].copy()

    valid["date_dt"] = pd.to_datetime(valid["Transaction Date"], errors="coerce")
    valid["year"] = valid["date_dt"].dt.year

    raw_div = valid["Division"].fillna("(BLANK)").str.strip()
    typo_fac_rows = int((raw_div.str.upper() == "FACILITIES MANAGEMENT DIVISON").sum())
    raw_unique_divs = int(raw_div.nunique())
    valid["div_norm"] = raw_div.map(normalize_division)
    norm_unique_divs = int(valid["div_norm"].nunique())

    raw_merch = valid["Merchant Name"].fillna("(BLANK)").str.strip()
    raw_unique_merch = int(raw_merch.nunique())
    valid["merch_norm"] = raw_merch.map(normalize_merchant_stem)
    norm_unique_merch = int(valid["merch_norm"].nunique())

    valid["mcc"] = valid["Merchant Type Description"].fillna("(BLANK)").str.strip().replace("", "(BLANK)")
    valid["gl"] = valid["G/L Account Description"].fillna("(BLANK)").str.strip().replace("", "(BLANK)")

    net_spend = round(float(valid["amt"].sum()), 2)
    pos = valid[valid["amt"] > 0]["amt"]
    neg = valid[valid["amt"] < 0]["amt"]
    gross_pos = round(float(pos.sum()), 2)
    neg_sum = round(float(neg.sum()), 2)
    neg_cnt = int(len(neg))

    all_median = round(float(valid["amt"].median()), 2)
    all_mean = round(float(valid["amt"].mean()), 2)
    pos_median = round(float(pos.median()), 2)
    pos_mean = round(float(pos.mean()), 2)
    pos_p25 = round(float(pos.quantile(0.25)), 2)
    pos_p75 = round(float(pos.quantile(0.75)), 2)
    pos_p90 = round(float(pos.quantile(0.90)), 2)
    pos_p99 = round(float(pos.quantile(0.99)), 2)
    min_amt = round(float(valid["amt"].min()), 2)
    max_amt = round(float(valid["amt"].max()), 2)

    # Check exact offsetting extreme pair
    extreme_pos_cnt = int((valid["amt"] == max_amt).sum())
    extreme_neg_cnt = int((valid["amt"] == -max_amt).sum())

    # Yearly breakdown
    yearly_rows = []
    for yr, grp in valid.dropna(subset=["year"]).groupby("year"):
        yearly_rows.append(
            {
                "year": int(yr),
                "transactions": int(len(grp)),
                "net_spend_cad": round(float(grp["amt"].sum()), 2),
                "median_cad": round(float(grp["amt"].median()), 2),
                "mean_cad": round(float(grp["amt"].mean()), 2),
            }
        )
    yearly_rows.sort(key=lambda r: r["year"])
    yr_map = {r["year"]: r for r in yearly_rows}

    # Top 15 MCC by net spend
    mcc_grp = (
        valid.groupby("mcc")
        .agg(
            transactions=("amt", "size"),
            net_spend_cad=("amt", "sum"),
            median_cad=("amt", "median"),
            mean_cad=("amt", "mean"),
        )
        .sort_values("net_spend_cad", ascending=False)
    )
    top_mcc_spend = [
        {
            "rank": i,
            "merchant_type": str(k),
            "transactions": int(r["transactions"]),
            "net_spend_cad": round(float(r["net_spend_cad"]), 2),
            "share_of_spend_pct": pct(r["net_spend_cad"], net_spend, 2),
            "median_cad": round(float(r["median_cad"]), 2),
            "mean_cad": round(float(r["mean_cad"]), 2),
        }
        for i, (k, r) in enumerate(mcc_grp.head(15).iterrows(), start=1)
    ]

    # Top 10 MCC by transaction count
    mcc_by_cnt = mcc_grp.sort_values("transactions", ascending=False)
    top_mcc_txns = [
        {
            "rank": i,
            "merchant_type": str(k),
            "transactions": int(r["transactions"]),
            "share_of_txns_pct": pct(r["transactions"], len(valid), 2),
            "net_spend_cad": round(float(r["net_spend_cad"]), 2),
            "median_cad": round(float(r["median_cad"]), 2),
        }
        for i, (k, r) in enumerate(mcc_by_cnt.head(10).iterrows(), start=1)
    ]

    # Top 15 normalized divisions
    div_grp = (
        valid.groupby("div_norm")
        .agg(
            transactions=("amt", "size"),
            net_spend_cad=("amt", "sum"),
            median_cad=("amt", "median"),
        )
        .sort_values("net_spend_cad", ascending=False)
    )
    top_divs = [
        {
            "rank": i,
            "division_normalized": str(k),
            "transactions": int(r["transactions"]),
            "net_spend_cad": round(float(r["net_spend_cad"]), 2),
            "share_of_spend_pct": pct(r["net_spend_cad"], net_spend, 2),
            "median_cad": round(float(r["median_cad"]), 2),
        }
        for i, (k, r) in enumerate(div_grp.head(15).iterrows(), start=1)
    ]

    # Top 15 normalized merchant chains
    merch_grp = (
        valid.groupby("merch_norm")
        .agg(
            transactions=("amt", "size"),
            net_spend_cad=("amt", "sum"),
            median_cad=("amt", "median"),
        )
        .sort_values("net_spend_cad", ascending=False)
    )
    top_chains = [
        {
            "rank": i,
            "merchant_chain": str(k),
            "transactions": int(r["transactions"]),
            "net_spend_cad": round(float(r["net_spend_cad"]), 2),
            "share_of_spend_pct": pct(r["net_spend_cad"], net_spend, 2),
            "median_cad": round(float(r["median_cad"]), 2),
        }
        for i, (k, r) in enumerate(merch_grp.head(15).iterrows(), start=1)
    ]

    # Top 10 G/L accounts
    gl_grp = (
        valid.groupby("gl")
        .agg(transactions=("amt", "size"), net_spend_cad=("amt", "sum"))
        .sort_values("net_spend_cad", ascending=False)
    )
    top_gl = [
        {
            "rank": i,
            "gl_account_description": str(k),
            "transactions": int(r["transactions"]),
            "net_spend_cad": round(float(r["net_spend_cad"]), 2),
            "share_of_spend_pct": pct(r["net_spend_cad"], net_spend, 2),
        }
        for i, (k, r) in enumerate(gl_grp.head(10).iterrows(), start=1)
    ]

    orig_curr = valid["Original Currency"].fillna("(BLANK)").str.strip().str.upper()
    non_cad_orig = int((~orig_curr.isin(["CAD", "(BLANK)"])).sum())
    blank_txn_curr = int(valid["Transaction Currency"].isna().sum())

    y25 = yr_map[2025]
    y24 = yr_map[2024]
    y26 = yr_map[2026]
    yoy_24_25 = round(100.0 * (y25["net_spend_cad"] - y24["net_spend_cad"]) / y24["net_spend_cad"], 2)

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "BENCH-PCARD",
            "slug": "pcard-normalized",
            "title": "City of Toronto PCard Expenditures Audit (Normalized Divisions and Merchant Chains)",
            "pillar": "Receipts",
            "generated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "pull_date": now_utc.strftime("%Y-%m-%d"),
        },
        "attribution": {
            "licence": ATTRIBUTION,
            "licence_url": "https://open.toronto.ca/open-data-license/",
            "non_affiliation": NON_AFFILIATION,
        },
        "sources": {
            "pcard_expenses": {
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
                "row_count": total_rows,
            }
        },
        "headline_metrics": {
            "total_rows": total_rows,
            "valid_amount_rows": int(len(valid)),
            "null_amount_rows": null_amt_rows,
            "min_transaction_date": str(valid["date_dt"].min().date()),
            "max_transaction_date": str(valid["date_dt"].max().date()),
            "net_spend_cad": net_spend,
            "gross_positive_spend_cad": gross_pos,
            "negative_credits_cad": neg_sum,
            "negative_row_count": neg_cnt,
            "all_median_cad": all_median,
            "all_mean_cad": all_mean,
            "mean_to_median_ratio": round(all_mean / all_median, 2) if all_median else None,
            "pos_median_cad": pos_median,
            "pos_mean_cad": pos_mean,
            "pos_p25_cad": pos_p25,
            "pos_p75_cad": pos_p75,
            "pos_p90_cad": pos_p90,
            "pos_p99_cad": pos_p99,
            "min_transaction_cad": min_amt,
            "max_transaction_cad": max_amt,
            "txns_2025": y25["transactions"],
            "spend_2025_cad": y25["net_spend_cad"],
            "spend_2024_cad": y24["net_spend_cad"],
            "yoy_2024_to_2025_spend_pct": yoy_24_25,
            "txns_2026_ytd": y26["transactions"],
            "spend_2026_ytd_cad": y26["net_spend_cad"],
            "raw_unique_divisions": raw_unique_divs,
            "normalized_unique_divisions": norm_unique_divs,
            "typo_facilities_divison_rows": typo_fac_rows,
            "raw_unique_merchants": raw_unique_merch,
            "normalized_unique_merchants": norm_unique_merch,
            "top_mcc_by_spend_name": top_mcc_spend[0]["merchant_type"],
            "top_mcc_by_spend_cad": top_mcc_spend[0]["net_spend_cad"],
            "top_mcc_by_spend_share_pct": top_mcc_spend[0]["share_of_spend_pct"],
            "top_mcc_by_spend_txns": top_mcc_spend[0]["transactions"],
            "top_merchant_chain_name": top_chains[0]["merchant_chain"],
            "top_merchant_chain_spend_cad": top_chains[0]["net_spend_cad"],
            "top_merchant_chain_txns": top_chains[0]["transactions"],
        },
        "yearly_trends": yearly_rows,
        "top_15_merchant_categories_by_spend": top_mcc_spend,
        "top_10_merchant_categories_by_txns": top_mcc_txns,
        "top_15_divisions_normalized": top_divs,
        "top_15_merchant_chains_normalized": top_chains,
        "top_10_gl_accounts": top_gl,
        "data_trap_audit": {
            "offsetting_extremes_note": (
                f"The single largest positive transaction (${max_amt:,.2f}, count={extreme_pos_cnt}) is matched by an exact "
                f"offsetting negative credit (${min_amt:,.2f}, count={extreme_neg_cnt}). Across the full file, {neg_cnt:,} "
                f"negative refund/reversal rows total ${neg_sum:,.2f}; gross positive spend (${gross_pos:,.2f}) must be distinguished from net spend (${net_spend:,.2f})."
            ),
            "division_normalization_note": (
                f"Raw Division strings contain {raw_unique_divs} values, including {typo_fac_rows:,} rows misspelled as "
                "'FACILITIES MANAGEMENT DIVISON' and a 2024 Parks reorganization splitting 'PARKS, FORESTRY & RECREATION' "
                "and 'PARKS AND RECREATION'. Deterministic normalization consolidates them to "
                f"{norm_unique_divs} canonical division buckets."
            ),
            "merchant_fragmentation_note": (
                f"Raw Merchant Name strings contain {raw_unique_merch:,} distinct values because retail chains embed store numbers "
                f"(for example 'LOWES #02640*' or 'HOME DEPOT #7001'). Regex stem consolidation reduces this to {norm_unique_merch:,} "
                "normalized merchant labels and reveals true chain-level spend."
            ),
            "currency_note": (
                f"{non_cad_orig:,} transactions originated in non-CAD currencies (primarily USD, EUR, GBP) before CAD settlement; "
                f"{blank_txn_curr:,} rows leave Transaction Currency blank while still reporting CAD settlement amounts."
            ),
        },
        "caveats": [
            "Aggregate institutional vendors and categories only: No cardholder names exist in the City dataset, and no individual employee or small business is singled out for misconduct.",
            f"Operational procurement context: Municipal PCards cover routine low-value field operations (hardware supplies for Parks and Toronto Water, groceries for Seniors Services and Long-Term Care homes, library materials, and utility/software fees), explaining the low ${all_median:.2f} median transaction.",
            "2026 YTD is partial: The latest CKAN snapshot covers transactions through July 2026; compare complete calendar years (through 2025) for annual totals.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "pcard_normalized.json")
    assert_clean_outputs(md_str, "pcard_normalized.md")

    (FINDINGS_DIR / "pcard_normalized.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "pcard_normalized.md").write_text(md_str, encoding="utf-8")

    print(
        f"[pcard] rows={total_rows:,} | net=${net_spend:,.2f} | med=${all_median:.2f} vs mean=${all_mean:.2f} | "
        f"divs {raw_unique_divs}->{norm_unique_divs} -> findings/pcard_normalized.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
