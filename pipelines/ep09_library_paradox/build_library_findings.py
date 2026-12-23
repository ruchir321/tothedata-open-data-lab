#!/usr/bin/env python3
"""Reproducible Episode 9 ETL: The Toronto Public Library Paradox (Digital Surge vs. Physical Visits).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. library-branch-general-information (tpl-branch-general-information - 4326.csv)
  2. library-visits (tpl-visits-annual-by-branch.csv)
  3. library-circulation (tpl-circulation-annual-by-branch.csv)
  4. library-card-registrations (tpl-card-registrations-annual-by-branch.csv)
  5. library-workstation-usage (tpl-workstation-usage-annual-by-branch.csv)

Outputs:
  - findings/ep09_library_paradox.json
  - findings/ep09_library_paradox.md

Run from repository root:
  uv run python pipelines/ep09_library_paradox/build_library_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep09_library_paradox/.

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

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep09_library_paradox"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

DATASETS = {
    "branch_info": {
        "slug": "library-branch-general-information",
        "resource_id": "e69b6ebb-8688-4533-8fd9-b63bff1cacdd",
        "filename": "tpl_branch_general_information_4326.csv",
    },
    "visits": {
        "slug": "library-visits",
        "resource_id": "9800b615-d7da-46cf-bb41-d26521e09853",
        "filename": "tpl_visits_annual_by_branch.csv",
    },
    "circulation": {
        "slug": "library-circulation",
        "resource_id": "d27bb12b-2575-442f-a410-a720e1de09bf",
        "filename": "tpl_circulation_annual_by_branch.csv",
    },
    "card_registrations": {
        "slug": "library-card-registrations",
        "resource_id": "e6930f18-ce6d-46ba-a7e2-39724cc5fb7f",
        "filename": "tpl_card_registrations_annual_by_branch.csv",
    },
    "workstation_usage": {
        "slug": "library-workstation-usage",
        "resource_id": "5389fbea-a340-407e-89a1-52edf9e31e76",
        "filename": "tpl_workstation_usage_annual_by_branch.csv",
    },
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


def pct_change(new_val: int | float, old_val: int | float, digits: int = 2) -> float | None:
    if not old_val:
        return None
    return round(100.0 * (float(new_val) - float(old_val)) / float(old_val), digits)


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
    srcs = findings["sources"]
    traps = findings["data_trap_audit"]

    lines: list[str] = [
        f"# Episode 9 Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
    ]
    for k, s in srcs.items():
        lines.append(
            f"- **{k}:** `{s['dataset_slug']}` (resource `{s['resource_id']}`, `{s['resource_name']}`, CKAN `last_modified`: `{s['resource_last_modified']}`, rows: **{s['row_count']:,}**, SHA-256 `{s['sha256']}`)"
        )
    lines.extend(
        [
            f"- **Licence attribution:** {ATTRIBUTION}",
            f"- **Non-affiliation:** {NON_AFFILIATION}",
            "",
            "## Headline verified numbers (2012 to 2025)",
            "",
            f"- **The Library Paradox (2025 vs. 2019 pre-COVID):** Total Toronto Public Library circulation hit **{hm['latest_total_circulation']:,}** in {hm['latest_year']} (**{hm['circulation_vs_2019_pct']:+.2f}%** above 2019's {hm['circulation_2019']:,}), while in-person visits stood at **{hm['latest_total_visits']:,}** (**{hm['visits_vs_2019_pct']:+.2f}%** below 2019's {hm['visits_2019']:,})",
            f"- **Digital (`VIR`) crossed the majority threshold in {hm['first_year_digital_majority']}:** Virtual Library (`VIR`) circulation reached **{hm['latest_digital_circulation']:,}** in {hm['latest_year']} (**{hm['latest_digital_share_pct']}%** of all TPL circulation), up **{hm['digital_growth_2012_to_latest_x']}x** from **{hm['digital_2012_circulation']:,}** ({hm['digital_2012_share_pct']}%) in 2012",
            f"- **Physical branch circulation contraction:** Physical-branch and mobile circulation fell from **{hm['physical_2012_circulation']:,}** in 2012 (and **{hm['physical_2019_circulation']:,}** in 2019) to **{hm['latest_physical_circulation']:,}** in {hm['latest_year']} (**{hm['physical_circ_vs_2019_pct']:+.2f}%** vs. 2019)",
            f"- **In-person rebound underway:** Annual visits recovered **{hm['visits_rebound_from_2021_x']}x** from the 2021 trough (**{hm['visits_2021_trough']:,}**) to **{hm['latest_total_visits']:,}** in {hm['latest_year']} (**{hm['visits_yoy_latest_pct']:+.2f}%** YoY from 2024)",
            f"- **New card registrations ({hm['latest_year']}):** **{hm['latest_card_registrations']:,}** new/renewed registrations (**{hm['cards_vs_2019_pct']:+.2f}%** vs. 2019; **{hm['latest_digital_card_share_pct']}%** registered via `VIR`)",
            f"- **Busiest physical branches ({hm['latest_year']}):** **{hm['top_visit_branch_name']}** leads in-person visits (**{hm['top_visit_branch_visits']:,}**, {hm['top_visit_branch_share_pct']}% of system), while **{hm['top_physical_circ_branch_name']}** leads physical checkouts (**{hm['top_physical_circ_branch_count']:,}**)",
            "",
            "## Annual trajectory: visits vs. digital and physical circulation (2012 to 2025)",
            "",
            "| Year | In-Person Visits | Total Circulation | Digital (`VIR`) Circ | Physical / Other Circ | Digital Share | Card Registrations |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["yearly_system_trends"]:
        lines.append(
            f"| {r['year']} | {r['total_visits']:,} | {r['total_circulation']:,} | {r['digital_vir_circulation']:,} | {r['physical_other_circulation']:,} | {r['digital_share_pct']:.2f}% | {r['card_registrations']:,} |"
        )

    lines.extend(
        [
            "",
            f"## Top 10 physical branches by in-person visits ({hm['latest_year']})",
            "",
            "| Rank | Code | Branch Name | Ward | Visits | Share of Visits | Physical Circ | Circ / Visit |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_physical_branches_by_visits_latest"][:10]:
        cpv = f"{r['circulation_per_visit']:.2f}" if r["circulation_per_visit"] is not None else "N/A"
        lines.append(
            f"| {r['rank']} | `{r['branch_code']}` | {r['branch_name']} | {r['ward_name']} | {r['visits']:,} | {r['share_of_visits_pct']:.2f}% | {r['circulation']:,} | {cpv} |"
        )

    lines.extend(
        [
            "",
            f"## Top 10 physical branches by circulation ({hm['latest_year']}, excluding `VIR`)",
            "",
            "| Rank | Code | Branch Name | Ward | Circulation | Share of Physical Circ | Visits |",
            "| ---: | --- | --- | --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_15_physical_branches_by_circulation_latest"][:10]:
        lines.append(
            f"| {r['rank']} | `{r['branch_code']}` | {r['branch_name']} | {r['ward_name']} | {r['circulation']:,} | {r['share_of_physical_circ_pct']:.2f}% | {r['visits']:,} |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit and caveats",
            "",
            f"- **Virtual Library (`VIR`) branch-code trap:** {traps['virtual_library_trap']}",
            f"- **Unmatched historical branch codes:** Visits table contains codes not in current branch info (`{traps['visits_unmatched_codes']}`); circulation table contains unmatched codes (`{traps['circulation_unmatched_codes']}`).",
            f"- **Workstation dataset lag:** `library-workstation-usage` stops at **{traps['workstation_latest_year']}** (latest total: **{traps['workstation_latest_sessions']:,}** sessions, vs. **{traps['workstation_2019_sessions']:,}** in 2019), trailing the 2025 visits/circulation release by two years.",
            f"- **2023 cyberattack dip:** Total circulation dipped from 26.60M (2022) to 24.99M (2023) during the October 2023 TPL ransomware outage before rebounding to 28.12M (2024) and 31.19M (2025).",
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
    parser = argparse.ArgumentParser(description="Build EP09 Toronto Public Library Paradox findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN CSV files.")
    args = parser.parse_args()

    sources: dict[str, Any] = {}
    dfs: dict[str, pd.DataFrame] = {}

    for key, cfg in DATASETS.items():
        pkg = fetch_ckan_package(cfg["slug"])
        res_by_id = {r["id"]: r for r in pkg.get("resources", [])}
        res = res_by_id[cfg["resource_id"]]
        dest = RAW_DIR / cfg["filename"]
        if args.refresh or not dest.exists() or dest.stat().st_size == 0:
            download_file(res["url"], dest)
        df = pd.read_csv(dest)
        dfs[key] = df
        sources[key] = {
            "dataset_slug": cfg["slug"],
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
            "row_count": int(len(df)),
        }

    b_df = dfs["branch_info"].copy()
    v_df = dfs["visits"].copy()
    c_df = dfs["circulation"].copy()
    r_df = dfs["card_registrations"].copy()
    w_df = dfs["workstation_usage"].copy()

    b_df["BranchCode"] = b_df["BranchCode"].astype(str).str.strip()
    v_df["BranchCode"] = v_df["BranchCode"].astype(str).str.strip()
    c_df["BranchCode"] = c_df["BranchCode"].astype(str).str.strip()
    r_df["BranchCode"] = r_df["BranchCode"].astype(str).str.strip()
    w_df["BranchCode"] = w_df["BranchCode"].astype(str).str.strip()

    v_df["Visits"] = pd.to_numeric(v_df["Visits"], errors="coerce").fillna(0).astype(int)
    c_df["Circulation"] = pd.to_numeric(c_df["Circulation"], errors="coerce").fillna(0).astype(int)
    r_df["Registrations"] = pd.to_numeric(r_df["Registrations"], errors="coerce").fillna(0).astype(int)
    w_df["Sessions"] = pd.to_numeric(w_df["Sessions"], errors="coerce").fillna(0).astype(int)

    branch_meta: dict[str, dict[str, Any]] = {}
    for _, row in b_df.iterrows():
        code = row["BranchCode"]
        branch_meta[code] = {
            "branch_name": str(row.get("BranchName") or code).strip(),
            "physical_branch": int(row["PhysicalBranch"]) == 1 if pd.notna(row.get("PhysicalBranch")) else False,
            "ward_no": int(row["WardNo"]) if pd.notna(row.get("WardNo")) and str(row["WardNo"]).isdigit() else None,
            "ward_name": str(row.get("WardName") or "").strip(),
            "service_tier": str(row.get("Service Tier") or "").strip(),
            "square_footage": float(row["SquareFootage"]) if pd.notna(row.get("SquareFootage")) and str(row["SquareFootage"]).replace(".", "", 1).isdigit() else None,
        }

    years = sorted(set(v_df["Year"].astype(int)).union(set(c_df["Year"].astype(int))))
    latest_year = max(years)

    yearly_rows: list[dict[str, Any]] = []
    first_digital_majority_year: int | None = None
    for yr in years:
        vy = v_df[v_df["Year"] == yr]
        cy = c_df[c_df["Year"] == yr]
        ry = r_df[r_df["Year"] == yr]

        tot_v = int(vy["Visits"].sum())
        tot_c = int(cy["Circulation"].sum())
        vir_c = int(cy.loc[cy["BranchCode"] == "VIR", "Circulation"].sum())
        phys_c = tot_c - vir_c
        dig_share = pct(vir_c, tot_c, 2)
        if first_digital_majority_year is None and dig_share >= 50.0:
            first_digital_majority_year = yr

        tot_r = int(ry["Registrations"].sum())
        vir_r = int(ry.loc[ry["BranchCode"] == "VIR", "Registrations"].sum())

        yearly_rows.append(
            {
                "year": yr,
                "total_visits": tot_v,
                "total_circulation": tot_c,
                "digital_vir_circulation": vir_c,
                "physical_other_circulation": phys_c,
                "digital_share_pct": dig_share,
                "physical_share_pct": pct(phys_c, tot_c, 2),
                "card_registrations": tot_r,
                "digital_vir_registrations": vir_r,
                "digital_registration_share_pct": pct(vir_r, tot_r, 2),
                "circulation_per_visit_total": round(tot_c / tot_v, 2) if tot_v else None,
                "physical_circulation_per_visit": round(phys_c / tot_v, 2) if tot_v else None,
            }
        )

    yr_map = {r["year"]: r for r in yearly_rows}
    y_latest = yr_map[latest_year]
    y_prev = yr_map.get(latest_year - 1)
    y_2019 = yr_map[2019]
    y_2012 = yr_map[2012]
    y_2021 = yr_map[2021]

    # Latest-year branch rankings (physical branches only for physical tables)
    v_lat = v_df[v_df["Year"] == latest_year].groupby("BranchCode")["Visits"].sum().to_dict()
    c_lat = c_df[c_df["Year"] == latest_year].groupby("BranchCode")["Circulation"].sum().to_dict()
    v_2019_by_b = v_df[v_df["Year"] == 2019].groupby("BranchCode")["Visits"].sum().to_dict()

    physical_codes = [code for code, m in branch_meta.items() if m["physical_branch"]]
    phys_rows = []
    for code in physical_codes:
        m = branch_meta[code]
        vis = int(v_lat.get(code, 0))
        circ = int(c_lat.get(code, 0))
        vis19 = int(v_2019_by_b.get(code, 0))
        sqft = m["square_footage"]
        phys_rows.append(
            {
                "branch_code": code,
                "branch_name": m["branch_name"],
                "ward_no": m["ward_no"],
                "ward_name": m["ward_name"],
                "service_tier": m["service_tier"],
                "square_footage": sqft,
                "visits": vis,
                "visits_2019": vis19,
                "visits_vs_2019_pct": pct_change(vis, vis19, 2),
                "share_of_visits_pct": pct(vis, y_latest["total_visits"], 2),
                "circulation": circ,
                "share_of_physical_circ_pct": pct(circ, y_latest["physical_other_circulation"], 2),
                "circulation_per_visit": round(circ / vis, 2) if vis else None,
                "visits_per_sqft": round(vis / sqft, 2) if sqft and sqft > 0 else None,
            }
        )

    top_visits = sorted(phys_rows, key=lambda r: -r["visits"])[:15]
    for i, r in enumerate(top_visits, start=1):
        r["rank"] = i

    top_phys_circ = [dict(r) for r in sorted(phys_rows, key=lambda r: -r["circulation"])[:15]]
    for i, r in enumerate(top_phys_circ, start=1):
        r["rank"] = i

    # Workstation summary
    ws_by_year = (
        w_df.groupby("Year")["Sessions"].sum().sort_index().to_dict()
    )
    ws_latest_yr = int(max(ws_by_year.keys()))
    ws_latest_val = int(ws_by_year[ws_latest_yr])
    ws_2019_val = int(ws_by_year.get(2019, 0))

    # Data-trap audit
    unmatched_v = sorted(set(v_df["BranchCode"]) - set(branch_meta.keys()))
    unmatched_c = sorted(set(c_df["BranchCode"]) - set(branch_meta.keys()))

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "EP09",
            "slug": "ep09-library-paradox",
            "title": "The Toronto Public Library Paradox: Record Circulation While Physical Visits Trail 2019",
            "pillar": "Ask the Data",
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
            "latest_year": latest_year,
            "physical_branch_count": len(physical_codes),
            "non_physical_service_units": len(branch_meta) - len(physical_codes),
            "latest_total_visits": y_latest["total_visits"],
            "visits_2019": y_2019["total_visits"],
            "visits_2021_trough": y_2021["total_visits"],
            "visits_vs_2019_pct": pct_change(y_latest["total_visits"], y_2019["total_visits"], 2),
            "visits_yoy_latest_pct": pct_change(y_latest["total_visits"], y_prev["total_visits"], 2) if y_prev else None,
            "visits_rebound_from_2021_x": round(y_latest["total_visits"] / y_2021["total_visits"], 2),
            "latest_total_circulation": y_latest["total_circulation"],
            "circulation_2019": y_2019["total_circulation"],
            "circulation_vs_2019_pct": pct_change(y_latest["total_circulation"], y_2019["total_circulation"], 2),
            "latest_digital_circulation": y_latest["digital_vir_circulation"],
            "latest_digital_share_pct": y_latest["digital_share_pct"],
            "digital_2012_circulation": y_2012["digital_vir_circulation"],
            "digital_2012_share_pct": y_2012["digital_share_pct"],
            "digital_growth_2012_to_latest_x": round(
                y_latest["digital_vir_circulation"] / y_2012["digital_vir_circulation"], 2
            ),
            "first_year_digital_majority": first_digital_majority_year,
            "latest_physical_circulation": y_latest["physical_other_circulation"],
            "physical_2012_circulation": y_2012["physical_other_circulation"],
            "physical_2019_circulation": y_2019["physical_other_circulation"],
            "physical_circ_vs_2019_pct": pct_change(
                y_latest["physical_other_circulation"], y_2019["physical_other_circulation"], 2
            ),
            "latest_card_registrations": y_latest["card_registrations"],
            "cards_vs_2019_pct": pct_change(y_latest["card_registrations"], y_2019["card_registrations"], 2),
            "latest_digital_card_share_pct": y_latest["digital_registration_share_pct"],
            "top_visit_branch_code": top_visits[0]["branch_code"],
            "top_visit_branch_name": top_visits[0]["branch_name"],
            "top_visit_branch_visits": top_visits[0]["visits"],
            "top_visit_branch_share_pct": top_visits[0]["share_of_visits_pct"],
            "top_physical_circ_branch_code": top_phys_circ[0]["branch_code"],
            "top_physical_circ_branch_name": top_phys_circ[0]["branch_name"],
            "top_physical_circ_branch_count": top_phys_circ[0]["circulation"],
        },
        "yearly_system_trends": yearly_rows,
        "workstation_usage_yearly": {str(k): int(v) for k, v in ws_by_year.items()},
        "top_15_physical_branches_by_visits_latest": top_visits,
        "top_15_physical_branches_by_circulation_latest": top_phys_circ,
        "data_trap_audit": {
            "virtual_library_trap": (
                f"BranchCode 'VIR' (Virtual Library, PhysicalBranch=0) accounts for {y_latest['digital_vir_circulation']:,} "
                f"checkouts ({y_latest['digital_share_pct']}% of system total) in {latest_year} with 0 in-person visits. "
                "Ranking top branches without separating PhysicalBranch=1 turns Virtual Library into a fake #1 building."
            ),
            "visits_unmatched_codes": unmatched_v,
            "circulation_unmatched_codes": unmatched_c,
            "workstation_latest_year": ws_latest_yr,
            "workstation_latest_sessions": ws_latest_val,
            "workstation_2019_sessions": ws_2019_val,
            "workstation_vs_2019_pct": pct_change(ws_latest_val, ws_2019_val, 2),
        },
        "caveats": [
            "Virtual Library (VIR) vs. physical branches: Digital e-books, audiobooks, magazines, and streaming checkouts are aggregated under BranchCode VIR (PhysicalBranch=0). Physical branch circulation totals exclude VIR.",
            "October 2023 cyberattack impact: TPL experienced a major ransomware outage in late October 2023 that disrupted branch systems and reporting into early 2024, explaining the 2023 dip in total circulation.",
            "Branch renovations and temporary closures: Individual branch year-over-year visit changes reflect scheduled State of Good Repair closures as well as underlying demand.",
            "Workstation usage lag: The published library-workstation-usage CSV ends at 2023, two years behind the 2025 visits and circulation tables.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "ep09_library_paradox.json")
    assert_clean_outputs(md_str, "ep09_library_paradox.md")

    (FINDINGS_DIR / "ep09_library_paradox.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "ep09_library_paradox.md").write_text(md_str, encoding="utf-8")

    print(
        f"[ep09] {latest_year} visits={y_latest['total_visits']:,} ({findings['headline_metrics']['visits_vs_2019_pct']:+.2f}% vs 2019) | "
        f"circ={y_latest['total_circulation']:,} (VIR={y_latest['digital_share_pct']}%) -> findings/ep09_library_paradox.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
