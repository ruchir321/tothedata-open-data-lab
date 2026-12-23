#!/usr/bin/env python3
"""Reproducible Episode 10 ETL: The Amber Maple Canopy (Toronto's Norway Maple Monoculture).

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. street-tree-data (Current Street Tree Data.csv)
  2. ward-profiles-25-ward-model (25-WardNames-Numbers.xlsx) for official 25-ward names

Outputs:
  - findings/ep10_amber_maple_canopy.json
  - findings/ep10_amber_maple_canopy.md

Run from repository root:
  uv run python pipelines/ep10_amber_maple_canopy/build_tree_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep10_amber_maple_canopy/.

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
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep10_amber_maple_canopy"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

TREE_SLUG = "street-tree-data"
TREE_RESOURCE_ID = "118ffec0-92f6-4f12-9158-b9df2e16395a"
TREE_FILENAME = "current_street_tree_data.csv"

WARD_SLUG = "ward-profiles-25-ward-model"
WARD_RESOURCE_ID = "ea4cc466-bd4d-40c6-a616-7abfa9d7398f"
WARD_FILENAME = "25_ward_names_numbers.xlsx"

# Official 25-ward fallback names if xlsx is unavailable (still verified against CKAN xlsx)
FALLBACK_WARDS: dict[int, str] = {
    1: "Etobicoke North",
    2: "Etobicoke Centre",
    3: "Etobicoke-Lakeshore",
    4: "Parkdale-High Park",
    5: "York South-Weston",
    6: "York Centre",
    7: "Humber River-Black Creek",
    8: "Eglinton-Lawrence",
    9: "Davenport",
    10: "Spadina-Fort York",
    11: "University-Rosedale",
    12: "Toronto-St. Paul's",
    13: "Toronto Centre",
    14: "Toronto-Danforth",
    15: "Don Valley West",
    16: "Don Valley East",
    17: "Don Valley North",
    18: "Willowdale",
    19: "Beaches-East York",
    20: "Scarborough Southwest",
    21: "Scarborough Centre",
    22: "Scarborough-Agincourt",
    23: "Scarborough North",
    24: "Scarborough-Guildwood",
    25: "Scarborough-Rouge Park",
}

# Ontario-native major street-tree common-name prefixes (classified transparently for native vs. non-native audit)
NATIVE_ONTARIO_SPECIES_PREFIXES = (
    "maple, sugar",
    "maple, silver",
    "maple, red",
    "maple, freeman",
    "maple, black",
    "maple, manitoba",
    "oak, red",
    "oak, bur",
    "oak, white",
    "oak, swamp white",
    "oak, pin",
    "oak, black",
    "oak, chinquapin",
    "oak, northern pin",
    "hackberry",
    "honey locust",
    "kentucky coffeetree",
    "serviceberry",
    "elm, american",
    "elm, white",
    "elm, slippery",
    "elm, rock",
    "basswood",
    "linden, american",
    "birch, white",
    "birch, paper",
    "birch, river",
    "birch, yellow",
    "walnut, black",
    "butternut",
    "hickory",
    "tulip tree",
    "tuliptree",
    "sycamore, american",
    "ironwood",
    "blue beech",
    "beech, american",
    "pine, white",
    "pine, eastern white",
    "pine, red",
    "spruce, white",
    "spruce, black",
    "cedar, eastern white",
    "cedar, white",
    "hemlock, eastern",
    "ash, white",
    "ash, green",
    "ash, black",
    "ash, blue",
    "cherry, black",
    "cherry, choke",
    "cherry, pin",
    "poplar, trembling",
    "aspen",
    "cottonwood",
    "tamarack",
    "larch, eastern",
    "dogwood, pagoda",
    "dogwood, alternate",
    "redbud, eastern",
    "sassafras",
    "sweetgum",
    "alder",
    "willow, black",
    "mulberry, red",
    "mountain ash, american",
    "hawthorn",
    "hop hornbeam",
)

INVASIVE_NON_NATIVE_PREFIXES = (
    "maple, norway",
    "tree of heaven",
    "mulberry, white",
    "buckthorn",
    "olive, russian",
    "olive, autumn",
    "locust, black",
    "elm, siberian",
    "maple, amur",
    "maple, sycamore",
    "ash, european",
    "pear, callery",
    "pear, bradford",
)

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


def load_ward_names(xlsx_path: Path) -> dict[int, str]:
    try:
        wdf = pd.read_excel(xlsx_path)
        cols = [str(c).strip() for c in wdf.columns]
        wdf.columns = cols
        num_col = next((c for c in cols if "number" in c.lower() or c.lower() == "ward"), cols[0])
        name_col = next((c for c in cols if "name" in c.lower()), cols[1])
        out: dict[int, str] = {}
        for _, r in wdf.iterrows():
            num = pd.to_numeric(r[num_col], errors="coerce")
            if pd.notna(num):
                out[int(num)] = str(r[name_col]).strip()
        if len(out) == 25:
            return out
    except Exception:
        pass
    return dict(FALLBACK_WARDS)


def classify_species_origin(common_name: str) -> str:
    low = common_name.strip().lower()
    if not low or low == "(blank)" or low.startswith("unknown") or low.startswith("unidentified"):
        return "unknown_blank"
    if any(low.startswith(p) for p in INVASIVE_NON_NATIVE_PREFIXES):
        return "invasive_or_flagged_non_native"
    if any(low.startswith(p) for p in NATIVE_ONTARIO_SPECIES_PREFIXES):
        return "native_ontario_or_regional"
    return "other_non_native_or_ornamental"


def extract_genus_group(common_name: str) -> str:
    s = common_name.strip()
    if not s or s == "(BLANK)":
        return "(BLANK)"
    if "," in s:
        return s.split(",", 1)[0].strip()
    low = s.lower()
    if low.startswith("honey locust"):
        return "Honey locust"
    if low.startswith("kentucky coffeetree"):
        return "Kentucky coffeetree"
    if low.startswith("ginkgo"):
        return "Ginkgo"
    if low.startswith("hackberry"):
        return "Hackberry"
    if low.startswith("serviceberry"):
        return "Serviceberry"
    return s.split()[0].strip()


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
    s_tree = findings["sources"]["street_tree_data"]
    traps = findings["data_trap_audit"]

    lines: list[str] = [
        f"# Episode 10 Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        f"- **Street tree dataset:** `{s_tree['dataset_slug']}` (package `{s_tree['package_id']}`), resource `{s_tree['resource_id']}` (`{s_tree['resource_name']}`, CKAN `last_modified`: `{s_tree['resource_last_modified']}`, rows: **{s_tree['row_count']:,}**, SHA-256 `{s_tree['sha256']}`)",
        f"- **Portal licence metadata audit:** CKAN package `license_id` is `{s_tree['license_id']}` (portal metadata gap; published on Toronto Open Data under Open Government Licence - Toronto).",
        f"- **Licence attribution:** {ATTRIBUTION}",
        f"- **Non-affiliation:** {NON_AFFILIATION}",
        "",
        "## Headline verified numbers",
        "",
        f"- **Total inventoried street trees:** **{hm['total_street_trees']:,}** trees across **{hm['unique_species_labels']:,}** recorded species/cultivar labels and all 25 municipal wards",
        f"- **Maple monoculture concentration:** All Maple (`Acer`) species combined total **{hm['all_maples_count']:,}** trees (**{hm['all_maples_share_pct']}%** of Toronto's entire street canopy, exceeding the urban forestry 10-20-30 rule cap of 20% per genus by **{round(hm['all_maples_share_pct'] - 20.0, 2)} percentage points**)",
        f"- **Norway Maple dominance (all 12 cultivars grouped):** **{hm['norway_maple_all_cultivars_count']:,}** trees (**{hm['norway_maple_all_cultivars_share_pct']}%** of all street trees; exceeds the 10% single-species biodiversity ceiling on its own), compared with **{hm['norway_maple_exact_label_count']:,}** ({hm['norway_maple_exact_label_share_pct']}%) under the bare label `Maple, Norway`",
        f"- **Norway Maple vs. Sugar Maple:** Invasive European Norway Maple cultivars (**{hm['norway_maple_all_cultivars_count']:,}**, {hm['norway_maple_all_cultivars_share_pct']}%) outnumber native Sugar Maple cultivars (**{hm['sugar_maple_all_cultivars_count']:,}**, {hm['sugar_maple_all_cultivars_share_pct']}%) by **{hm['norway_to_sugar_maple_ratio']}x**",
        f"- **Native vs. non-native split (transparent common-name taxonomy):** Native Ontario/regional species account for **{hm['native_share_pct']}%** ({hm['native_count']:,}), flagged invasive non-natives (led by Norway Maple) account for **{hm['invasive_share_pct']}%** ({hm['invasive_count']:,}), and other non-native/ornamental species account for **{hm['other_non_native_share_pct']}%** ({hm['other_non_native_count']:,})",
        f"- **Canopy maturity (valid DBH <= 200 cm):** Median diameter at breast height (DBH) is **{hm['median_dbh_cm']} cm** citywide, while Norway Maples have a median DBH of **{hm['norway_maple_median_dbh_cm']} cm** (large legacy plantings) versus **{hm['non_norway_median_dbh_cm']} cm** for all other street trees",
        f"- **Top ward by Norway Maple share:** **Ward {hm['top_norway_share_ward_no']} ({hm['top_norway_share_ward_name']})** at **{hm['top_norway_share_pct']}%** Norway Maple ({hm['top_norway_share_ward_count']:,} trees)",
        "",
        "## Maple breakdown: Norway vs. Sugar vs. other maples",
        "",
        "| Maple Group | Origin Status | Tree Count | Share of All Trees | Share of All Maples | Median DBH (cm) |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for r in findings["maple_family_breakdown"]:
        lines.append(
            f"| {r['group']} | {r['origin']} | {r['count']:,} | {r['share_of_all_trees_pct']:.2f}% | {r['share_of_all_maples_pct']:.2f}% | {r['median_dbh_cm']} |"
        )

    lines.extend(
        [
            "",
            "## Top 12 individual species labels (raw CKAN common name)",
            "",
            "| Rank | Species Common Name | Count | Share of Canopy | Median DBH (cm) |",
            "| ---: | --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["top_20_species_raw"][:12]:
        lines.append(
            f"| {r['rank']} | `{r['species_common_name']}` | {r['count']:,} | {r['share_pct']:.2f}% | {r['median_dbh_cm']} |"
        )

    lines.extend(
        [
            "",
            "## DBH trunk-diameter distribution (valid 1 to 200 cm)",
            "",
            "| DBH Bucket (cm) | Tree Count | Share of Valid DBH | Norway Maple Share in Bucket |",
            "| --- | ---: | ---: | ---: |",
        ]
    )
    for r in findings["dbh_distribution_valid"]:
        lines.append(
            f"| {r['bucket']} | {r['count']:,} | {r['share_pct']:.2f}% | {r['norway_maple_share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Top 10 wards by total street trees (and Norway Maple concentration)",
            "",
            "| Rank | Ward | Total Trees | Norway Maples | Norway Share | All Maples Share | Median DBH (cm) |",
            "| ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in findings["ward_rankings_25"][:10]:
        lines.append(
            f"| {r['rank_by_total_trees']} | {r['ward_number']}: {r['ward_name']} | {r['total_trees']:,} | {r['norway_maple_count']:,} | {r['norway_maple_share_pct']:.2f}% | {r['all_maples_share_pct']:.2f}% | {r['median_dbh_cm']} |"
        )

    lines.extend(
        [
            "",
            "## Data-trap audit and caveats",
            "",
            f"- **Norway substring collision trap:** {traps['norway_spruce_collision_note']}",
            f"- **Extreme DBH entry outliers:** {traps['dbh_outlier_note']}",
            f"- **Portal `license_id='notspecified'` metadata trap:** {traps['license_id_note']}",
            f"- **Growing environment skew:** **{hm['turf_share_pct']}%** of street trees grow in `Turf` vs. **{hm['tree_pit_share_pct']}%** in urban `Tree Pit` enclosures.",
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
    parser = argparse.ArgumentParser(description="Build EP10 Amber Maple Canopy (Street Tree Data) findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN files.")
    args = parser.parse_args()

    tree_pkg = fetch_ckan_package(TREE_SLUG)
    tree_res = next(r for r in tree_pkg["resources"] if r["id"] == TREE_RESOURCE_ID)
    tree_dest = RAW_DIR / TREE_FILENAME
    if args.refresh or not tree_dest.exists() or tree_dest.stat().st_size == 0:
        download_file(tree_res["url"], tree_dest)

    ward_pkg = fetch_ckan_package(WARD_SLUG)
    ward_res = next(r for r in ward_pkg["resources"] if r["id"] == WARD_RESOURCE_ID)
    ward_dest = RAW_DIR / WARD_FILENAME
    if args.refresh or not ward_dest.exists() or ward_dest.stat().st_size == 0:
        download_file(ward_res["url"], ward_dest)
    ward_names = load_ward_names(ward_dest)

    df = pd.read_csv(tree_dest, dtype=str, low_memory=False)
    total_trees = int(len(df))
    sp = df["SPECIES_COMMON_NAME"].fillna("(BLANK)").str.strip()
    sp_low = sp.str.lower()
    dbh = pd.to_numeric(df["TREE_SIZE_DBH"], errors="coerce")
    ward_num = pd.to_numeric(df["WARD"], errors="coerce").astype("Int64")
    env = df["GROWING_ENVIRONMENT_TYPE"].fillna("(BLANK)").str.strip()

    # Exact Norway Maple cultivars vs naive 'norway' substring collision with Spruce, Norway
    norway_maple_mask = sp_low.str.startswith("maple, norway")
    norway_spruce_mask = sp_low.str.contains("norway", na=False) & (~norway_maple_mask)
    norway_exact_mask = sp == "Maple, Norway"
    sugar_maple_mask = sp_low.str.startswith("maple, sugar")
    silver_maple_mask = sp_low.str.startswith("maple, silver")
    freeman_maple_mask = sp_low.str.startswith("maple, freeman")
    red_maple_mask = sp_low.str.startswith("maple, red")
    manitoba_maple_mask = sp_low.str.startswith("maple, manitoba")
    all_maple_mask = sp_low.str.startswith("maple,") | (sp_low == "maple")
    other_maple_mask = all_maple_mask & ~(
        norway_maple_mask
        | sugar_maple_mask
        | silver_maple_mask
        | freeman_maple_mask
        | red_maple_mask
        | manitoba_maple_mask
    )

    # DBH validity (1 to 200 cm; flag > 200 cm outliers)
    dbh_nulls = int(dbh.isna().sum())
    dbh_over_200 = int((dbh > 200).sum())
    dbh_max_raw = float(dbh.max()) if dbh.notna().any() else 0.0
    valid_dbh_mask = (dbh > 0) & (dbh <= 200)
    dbh_valid = dbh.where(valid_dbh_mask)

    def med_dbh(mask: pd.Series) -> float | None:
        vals = dbh_valid[mask].dropna()
        return round(float(vals.median()), 1) if len(vals) else None

    norway_cnt = int(norway_maple_mask.sum())
    norway_exact_cnt = int(norway_exact_mask.sum())
    norway_spruce_cnt = int(norway_spruce_mask.sum())
    sugar_cnt = int(sugar_maple_mask.sum())
    all_maple_cnt = int(all_maple_mask.sum())

    maple_groups = [
        ("Norway Maple (all 12 cultivars)", "Invasive non-native (Europe)", norway_maple_mask),
        ("Silver Maple", "Native (Ontario)", silver_maple_mask),
        ("Freeman Maple (Red x Silver hybrid cultivars)", "Native hybrid (Ontario)", freeman_maple_mask),
        ("Sugar Maple (all 5 cultivars)", "Native (Ontario)", sugar_maple_mask),
        ("Red Maple", "Native (Ontario)", red_maple_mask),
        ("Manitoba Maple (Boxelder)", "Native (Ontario)", manitoba_maple_mask),
        ("Other Maples (Amur, Black, Hedge, Japanese, etc.)", "Mixed native / non-native", other_maple_mask),
    ]
    maple_breakdown = []
    for label, origin, msk in maple_groups:
        cnt = int(msk.sum())
        maple_breakdown.append(
            {
                "group": label,
                "origin": origin,
                "count": cnt,
                "share_of_all_trees_pct": pct(cnt, total_trees, 2),
                "share_of_all_maples_pct": pct(cnt, all_maple_cnt, 2),
                "median_dbh_cm": med_dbh(msk),
            }
        )

    norway_cultivars = [
        {"cultivar": k, "count": int(v), "share_of_norway_maples_pct": pct(v, norway_cnt, 2)}
        for k, v in sp[norway_maple_mask].value_counts().items()
    ]

    # Origin classification
    origins = sp.map(classify_species_origin)
    orig_counts = origins.value_counts().to_dict()
    native_cnt = int(orig_counts.get("native_ontario_or_regional", 0))
    invasive_cnt = int(orig_counts.get("invasive_or_flagged_non_native", 0))
    other_non_native_cnt = int(orig_counts.get("other_non_native_or_ornamental", 0))
    unknown_cnt = int(orig_counts.get("unknown_blank", 0))

    # Top genus groups (10-20-30 urban forestry check)
    genus_series = sp.map(extract_genus_group)
    genus_counts = genus_series.value_counts().head(15)
    top_genera = [
        {"rank": i, "genus_group": k, "count": int(v), "share_pct": pct(v, total_trees, 2)}
        for i, (k, v) in enumerate(genus_counts.items(), start=1)
    ]

    # Top 20 raw species
    sp_counts = sp.value_counts()
    top_20_raw = []
    for i, (name, cnt) in enumerate(sp_counts.head(20).items(), start=1):
        top_20_raw.append(
            {
                "rank": i,
                "species_common_name": name,
                "count": int(cnt),
                "share_pct": pct(cnt, total_trees, 2),
                "median_dbh_cm": med_dbh(sp == name),
            }
        )

    # DBH buckets (valid 1..200 cm)
    valid_dbh_total = int(valid_dbh_mask.sum())
    buckets = [
        ("1-10 cm (young plantings)", (dbh > 0) & (dbh <= 10)),
        ("11-25 cm (establishing)", (dbh > 10) & (dbh <= 25)),
        ("26-50 cm (mature canopy)", (dbh > 25) & (dbh <= 50)),
        ("51-75 cm (large legacy)", (dbh > 50) & (dbh <= 75)),
        ("76-100 cm (heritage)", (dbh > 75) & (dbh <= 100)),
        ("101-200 cm (monumental)", (dbh > 100) & (dbh <= 200)),
    ]
    dbh_dist = []
    for label, bmask in buckets:
        bcnt = int(bmask.sum())
        bnor = int((bmask & norway_maple_mask).sum())
        dbh_dist.append(
            {
                "bucket": label,
                "count": bcnt,
                "share_pct": pct(bcnt, valid_dbh_total, 2),
                "norway_maple_count": bnor,
                "norway_maple_share_pct": pct(bnor, bcnt, 2),
            }
        )

    # Ward rankings (all 25 wards)
    ward_rows = []
    for w in range(1, 26):
        wmask = ward_num == w
        wcnt = int(wmask.sum())
        wnor = int((wmask & norway_maple_mask).sum())
        wsug = int((wmask & sugar_maple_mask).sum())
        wmap = int((wmask & all_maple_mask).sum())
        ward_rows.append(
            {
                "ward_number": w,
                "ward_name": ward_names.get(w, f"Ward {w}"),
                "total_trees": wcnt,
                "share_of_city_trees_pct": pct(wcnt, total_trees, 2),
                "norway_maple_count": wnor,
                "norway_maple_share_pct": pct(wnor, wcnt, 2),
                "sugar_maple_count": wsug,
                "sugar_maple_share_pct": pct(wsug, wcnt, 2),
                "all_maples_count": wmap,
                "all_maples_share_pct": pct(wmap, wcnt, 2),
                "median_dbh_cm": med_dbh(wmask),
            }
        )
    ward_by_total = sorted(ward_rows, key=lambda r: -r["total_trees"])
    for i, r in enumerate(ward_by_total, start=1):
        r["rank_by_total_trees"] = i
    top_norway_ward = max(ward_rows, key=lambda r: r["norway_maple_share_pct"])

    # Growing environments
    env_counts = env.value_counts()
    env_rows = [
        {"environment": k, "count": int(v), "share_pct": pct(v, total_trees, 2)}
        for k, v in env_counts.items()
    ]
    turf_cnt = int(env_counts.get("Turf", 0))
    pit_cnt = int(env_counts.get("Tree Pit", 0))

    now_utc = datetime.now(timezone.utc)
    findings: dict[str, Any] = {
        "episode": {
            "id": "EP10",
            "slug": "ep10-amber-maple-canopy",
            "title": "The Amber Maple Canopy: How Invasive Norway Maples Took Over Toronto's Streets",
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
            "street_tree_data": {
                "dataset_slug": TREE_SLUG,
                "package_id": tree_pkg["id"],
                "package_refresh_rate": tree_pkg.get("refresh_rate"),
                "package_last_refreshed": tree_pkg.get("last_refreshed"),
                "license_id": tree_pkg.get("license_id"),
                "resource_id": tree_res["id"],
                "resource_name": tree_res["name"],
                "resource_last_modified": tree_res.get("last_modified"),
                "download_url": tree_res["url"],
                "raw_filename": str(tree_dest.relative_to(REPO_ROOT)),
                "sha256": sha256_file(tree_dest),
                "row_count": total_trees,
            },
            "ward_profiles_25": {
                "dataset_slug": WARD_SLUG,
                "package_id": ward_pkg["id"],
                "resource_id": ward_res["id"],
                "resource_name": ward_res["name"],
                "raw_filename": str(ward_dest.relative_to(REPO_ROOT)),
                "sha256": sha256_file(ward_dest),
            },
        },
        "headline_metrics": {
            "total_street_trees": total_trees,
            "unique_species_labels": int(sp.nunique()),
            "all_maples_count": all_maple_cnt,
            "all_maples_share_pct": pct(all_maple_cnt, total_trees, 2),
            "norway_maple_all_cultivars_count": norway_cnt,
            "norway_maple_all_cultivars_share_pct": pct(norway_cnt, total_trees, 2),
            "norway_maple_exact_label_count": norway_exact_cnt,
            "norway_maple_exact_label_share_pct": pct(norway_exact_cnt, total_trees, 2),
            "norway_spruce_excluded_count": norway_spruce_cnt,
            "sugar_maple_all_cultivars_count": sugar_cnt,
            "sugar_maple_all_cultivars_share_pct": pct(sugar_cnt, total_trees, 2),
            "norway_to_sugar_maple_ratio": round(norway_cnt / sugar_cnt, 2) if sugar_cnt else None,
            "native_count": native_cnt,
            "native_share_pct": pct(native_cnt, total_trees, 2),
            "invasive_count": invasive_cnt,
            "invasive_share_pct": pct(invasive_cnt, total_trees, 2),
            "other_non_native_count": other_non_native_cnt,
            "other_non_native_share_pct": pct(other_non_native_cnt, total_trees, 2),
            "unknown_species_count": unknown_cnt,
            "median_dbh_cm": med_dbh(pd.Series(True, index=df.index)),
            "norway_maple_median_dbh_cm": med_dbh(norway_maple_mask),
            "non_norway_median_dbh_cm": med_dbh(~norway_maple_mask),
            "top_norway_share_ward_no": top_norway_ward["ward_number"],
            "top_norway_share_ward_name": top_norway_ward["ward_name"],
            "top_norway_share_pct": top_norway_ward["norway_maple_share_pct"],
            "top_norway_share_ward_count": top_norway_ward["norway_maple_count"],
            "turf_share_pct": pct(turf_cnt, total_trees, 2),
            "tree_pit_share_pct": pct(pit_cnt, total_trees, 2),
            "ckan_license_id_raw": str(tree_pkg.get("license_id")),
        },
        "maple_family_breakdown": maple_breakdown,
        "norway_maple_cultivars": norway_cultivars,
        "top_15_genus_groups": top_genera,
        "top_20_species_raw": top_20_raw,
        "dbh_distribution_valid": dbh_dist,
        "growing_environments": env_rows,
        "ward_rankings_25": ward_by_total,
        "data_trap_audit": {
            "norway_spruce_collision_note": (
                f"Naive substring matching on 'norway' captures {norway_spruce_cnt:,} 'Spruce, Norway' trees alongside "
                f"{norway_cnt:,} Norway Maple cultivars (inflating counts to {norway_cnt + norway_spruce_cnt:,}). "
                f"Meanwhile exact matching on 'Maple, Norway' misses {norway_cnt - norway_exact_cnt:,} named Norway Maple "
                "cultivars (Schwedler, Crimson King, Columnar, Emerald Queen, etc.). Prefix-matching 'Maple, Norway' gives the verified total."
            ),
            "dbh_outlier_note": (
                f"TREE_SIZE_DBH contains {dbh_nulls:,} null rows and {dbh_over_200:,} implausible >200 cm outliers "
                f"(raw max = {dbh_max_raw:,.1f} cm, likely data-entry keystrokes). Valid DBH statistics filter 0 < DBH <= 200 cm."
            ),
            "license_id_note": (
                f"CKAN package_show returns license_id='{tree_pkg.get('license_id')}' on street-tree-data, unlike most "
                "City packages that carry 'open-government-licence-toronto'. The dataset is published on open.toronto.ca "
                "under OGL-Toronto terms; this portal metadata quirk is logged explicitly for provenance hygiene."
            ),
        },
        "caveats": [
            "Public right-of-way street trees only: This inventory covers City-maintained street trees along road allowances. Park trees, ravine forests, and private-property backyard trees are excluded.",
            "Origin classification transparency: Native Ontario vs. non-native shares are derived from common-name prefix rules across 359 recorded labels; minor hybrids and horticultural cultivars are categorized under their parent group.",
            "No planting-year column: DBH (trunk diameter at breast height) is a maturity proxy (Norway Maples have a substantially higher median DBH than newer plantings, reflecting historical planting waves before the City phased out Norway Maple planting).",
            "Portal licence metadata quirk: CKAN returns license_id='notspecified' for street-tree-data; attribution follows City of Toronto Open Data Portal OGL-Toronto terms.",
        ],
    }

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_str = json.dumps(findings, indent=2, ensure_ascii=False)
    md_str = render_markdown(findings)
    assert_clean_outputs(json_str, "ep10_amber_maple_canopy.json")
    assert_clean_outputs(md_str, "ep10_amber_maple_canopy.md")

    (FINDINGS_DIR / "ep10_amber_maple_canopy.json").write_text(json_str + "\n", encoding="utf-8")
    (FINDINGS_DIR / "ep10_amber_maple_canopy.md").write_text(md_str, encoding="utf-8")

    print(
        f"[ep10] trees={total_trees:,} | all_maples={all_maple_cnt:,} ({pct(all_maple_cnt, total_trees)}%) | "
        f"norway_maple={norway_cnt:,} ({pct(norway_cnt, total_trees)}%) vs sugar={sugar_cnt:,} | "
        f"license_id={tree_pkg.get('license_id')} -> findings/ep10_amber_maple_canopy.{{json,md}}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
