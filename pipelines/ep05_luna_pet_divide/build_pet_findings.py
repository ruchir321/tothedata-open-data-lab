#!/usr/bin/env python3
"""Reproducible Episode 5 ETL: The Luna Takeover and Toronto's Dog vs. Cat Postal Divide.

Pulls (or reuses cached) City of Toronto Open Data CKAN resources for:
  1. licensed-dogs-and-cats (Licensed Dogs and Cats.csv, 2023-2026 daily snapshot)
  2. licensed-dog-and-cat-names (Licensed Dog and Cat Names Since 2020.csv, top 200 per species/year)

Outputs:
  - findings/ep05_luna_pet_divide.json
  - findings/ep05_luna_pet_divide.md

Run from repository root:
  uv run python pipelines/ep05_luna_pet_divide/build_pet_findings.py
Pass --refresh to re-download raw CKAN files into data/raw/ep05_luna_pet_divide/.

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
RAW_DIR = REPO_ROOT / "data" / "raw" / "ep05_luna_pet_divide"
FINDINGS_DIR = REPO_ROOT / "findings"

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca/api/3/action"
USER_AGENT = "tothedata-open-data-lab/1.0"
ATTRIBUTION = "Contains information licensed under the Open Government Licence - Toronto."
NON_AFFILIATION = "Independent analysis, not affiliated with or endorsed by the City of Toronto."

PETS_DATASET_SLUG = "licensed-dogs-and-cats"
PETS_RESOURCE_ID = "1a273925-a7b3-4311-a8ed-6f67168a1393"
PETS_RAW_FILENAME = "licensed_dogs_and_cats.csv"

NAMES_DATASET_SLUG = "licensed-dog-and-cat-names"
NAMES_RESOURCE_ID = "cad71142-964a-4b2d-a86c-d34b5d2a5369"
NAMES_RAW_FILENAME = "licensed_dog_and_cat_names_since_2020.csv"

TORONTO_FSA_RE = re.compile(r"^M[0-9][A-Z]$")

TRACKED_NAMES = ["LUNA", "CHARLIE", "LOKI", "BELLA", "MILO", "LEO", "SIMBA", "MAX", "COCO", "LUCY"]

# Descriptive Toronto FSA geographic references (Canada Post FSA labels, not exact municipal wards)
FSA_LABELS: dict[str, str] = {
    "M4N": "Lawrence Park North / Bridle Path / York Mills",
    "M5G": "Central Bay Street / Discovery District",
    "M2L": "York Mills / Silver Hills",
    "M5M": "Bedford Park / Lawrence Manor East",
    "M3B": "Don Mills North",
    "M5N": "Roselawn / Forest Hill North",
    "M2P": "York Mills West",
    "M8X": "The Kingsway / Montgomery Road",
    "M4W": "Rosedale",
    "M4V": "Summerhill West / Rathnelly / South Hill / Forest Hill SE",
    "M4T": "Moore Park / Summerhill East",
    "M3N": "Downsview Northwest / Jane and Finch",
    "M5B": "Garden District / Ryerson",
    "M1J": "Scarborough Village",
    "M3J": "Northwood Park / York University",
    "M1K": "Kennedy Park / Ionview / East Birchmount Park",
    "M1P": "Dorset Park / Wexford Heights / Scarborough Town Centre",
    "M3C": "Flemingdon Park / Don Mills South",
    "M1G": "Woburn",
    "M4Y": "Church and Wellesley",
    "M6P": "High Park / The Junction South",
    "M5V": "CN Tower / King and Spadina / Harbourfront West",
    "M4L": "India Bazaar / The Beaches West",
    "M5A": "Regent Park / Harbourfront",
    "M4C": "Woodbine Heights",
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


def pct(numerator: int | float, denominator: int | float, digits: int = 2) -> float:
    if denominator == 0:
        return 0.0
    return round(100.0 * float(numerator) / float(denominator), digits)


def safe_ratio(numerator: int | float, denominator: int | float, digits: int = 2) -> float | None:
    if denominator == 0:
        return None
    return round(float(numerator) / float(denominator), digits)


def build_fsa_row(fsa: str, dogs: int, cats: int) -> dict[str, Any]:
    total = dogs + cats
    return {
        "fsa": fsa,
        "area_label": FSA_LABELS.get(fsa, ""),
        "dogs": int(dogs),
        "cats": int(cats),
        "total": int(total),
        "dog_share_pct": pct(dogs, total),
        "cat_share_pct": pct(cats, total),
        "dog_to_cat_ratio": safe_ratio(dogs, cats),
    }


def build_breed_top_table(
    sub_df: pd.DataFrame,
    top_n: int = 15,
    artifact_breeds: set[str] | None = None,
) -> list[dict[str, Any]]:
    total = int(len(sub_df))
    vc = sub_df["PRIMARY_BREED_CLEAN"].value_counts()
    rows: list[dict[str, Any]] = []
    for rank, (breed, count) in enumerate(vc.head(top_n).items(), start=1):
        cnt = int(count)
        entry: dict[str, Any] = {
            "rank": rank,
            "primary_breed": str(breed),
            "count": cnt,
            "share_pct": pct(cnt, total),
        }
        if artifact_breeds is not None:
            entry["is_suspected_dropdown_default"] = str(breed) in artifact_breeds
        rows.append(entry)
    return rows


def build_findings(refresh: bool = False) -> dict[str, Any]:
    pull_dt = datetime.now(timezone.utc)
    pull_date = pull_dt.strftime("%Y-%m-%d")
    pull_timestamp_utc = pull_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Fetch CKAN metadata
    pets_pkg = fetch_ckan_package(PETS_DATASET_SLUG)
    pets_res = next(r for r in pets_pkg["resources"] if r["id"] == PETS_RESOURCE_ID)

    names_pkg = fetch_ckan_package(NAMES_DATASET_SLUG)
    names_res = next(r for r in names_pkg["resources"] if r["id"] == NAMES_RESOURCE_ID)

    pets_csv = RAW_DIR / PETS_RAW_FILENAME
    names_csv = RAW_DIR / NAMES_RAW_FILENAME

    for url, dest in [
        (pets_res["url"], pets_csv),
        (names_res["url"], names_csv),
    ]:
        if refresh or not dest.exists():
            download_file(url, dest)

    pets_sha256 = sha256_file(pets_csv)
    names_sha256 = sha256_file(names_csv)

    # Load CSVs
    pets = pd.read_csv(pets_csv, dtype=str, keep_default_na=False)
    names = pd.read_csv(names_csv, dtype=str, keep_default_na=False)

    pets_rows = int(len(pets))
    names_rows = int(len(names))

    # Clean fields
    pets["year_int"] = pd.to_numeric(pets["Year"], errors="coerce").astype("Int64")
    pets["FSA_CLEAN"] = pets["FSA"].str.strip().str.upper()
    pets["ANIMAL_TYPE_CLEAN"] = pets["ANIMAL_TYPE"].str.strip().str.upper()
    pets["PRIMARY_BREED_CLEAN"] = pets["PRIMARY_BREED"].str.strip().str.upper()
    pets["is_toronto_fsa"] = pets["FSA_CLEAN"].str.match(TORONTO_FSA_RE)

    names["year_int"] = pd.to_numeric(names["Year"], errors="coerce").astype("Int64")
    names["rank_int"] = pd.to_numeric(names["Rank"], errors="coerce").astype("Int64")
    names["count_int"] = pd.to_numeric(names["AnimalCnt"], errors="coerce").astype("Int64")
    names["ANIMAL_TYPE_CLEAN"] = names["ANIMAL_TYPE"].str.strip().str.upper()
    names["ANIMAL_NAME_CLEAN"] = names["ANIMAL_NAME"].str.strip().str.upper()

    pet_years = sorted(int(y) for y in pets["year_int"].dropna().unique())
    name_years = sorted(int(y) for y in names["year_int"].dropna().unique())
    latest_year = max(pet_years)
    prior_year = latest_year - 1

    # Yearly license trends
    yearly_trends: list[dict[str, Any]] = []
    prev_tot: int | None = None
    prev_dogs: int | None = None
    prev_cats: int | None = None
    for yr in pet_years:
        sub = pets[pets["year_int"] == yr]
        dogs = int((sub["ANIMAL_TYPE_CLEAN"] == "DOG").sum())
        cats = int((sub["ANIMAL_TYPE_CLEAN"] == "CAT").sum())
        total = int(len(sub))
        yearly_trends.append(
            {
                "year": yr,
                "dogs": dogs,
                "cats": cats,
                "total": total,
                "dog_share_pct": pct(dogs, total),
                "cat_share_pct": pct(cats, total),
                "dog_to_cat_ratio": safe_ratio(dogs, cats),
                "yoy_total_pct": pct(total - prev_tot, prev_tot) if prev_tot is not None else None,
                "yoy_dogs_pct": pct(dogs - prev_dogs, prev_dogs) if prev_dogs is not None else None,
                "yoy_cats_pct": pct(cats - prev_cats, prev_cats) if prev_cats is not None else None,
            }
        )
        prev_tot, prev_dogs, prev_cats = total, dogs, cats

    latest_trend = next(r for r in yearly_trends if r["year"] == latest_year)
    prior_trend = next(r for r in yearly_trends if r["year"] == prior_year)

    # Latest year subsets
    latest_pets = pets[pets["year_int"] == latest_year].copy()
    prior_pets = pets[pets["year_int"] == prior_year].copy()
    latest_dogs = latest_pets[latest_pets["ANIMAL_TYPE_CLEAN"] == "DOG"]
    latest_cats = latest_pets[latest_pets["ANIMAL_TYPE_CLEAN"] == "CAT"]
    prior_dogs = prior_pets[prior_pets["ANIMAL_TYPE_CLEAN"] == "DOG"]
    prior_cats = prior_pets[prior_pets["ANIMAL_TYPE_CLEAN"] == "CAT"]

    # Pet names analysis (latest year + 2020-latest trends)
    names_latest = names[names["year_int"] == latest_year]
    top20_dog_names = [
        {
            "rank": int(r["rank_int"]),
            "name": str(r["ANIMAL_NAME_CLEAN"]),
            "count": int(r["count_int"]),
            "share_of_licensed_dogs_pct": pct(int(r["count_int"]), latest_trend["dogs"]),
        }
        for _, r in names_latest[names_latest["ANIMAL_TYPE_CLEAN"] == "DOG"]
        .sort_values("rank_int")
        .head(20)
        .iterrows()
    ]
    top20_cat_names = [
        {
            "rank": int(r["rank_int"]),
            "name": str(r["ANIMAL_NAME_CLEAN"]),
            "count": int(r["count_int"]),
            "share_of_licensed_cats_pct": pct(int(r["count_int"]), latest_trend["cats"]),
        }
        for _, r in names_latest[names_latest["ANIMAL_TYPE_CLEAN"] == "CAT"]
        .sort_values("rank_int")
        .head(20)
        .iterrows()
    ]

    # Combined top-200 name totals in latest year
    dog_name_map = {
        str(r["ANIMAL_NAME_CLEAN"]): (int(r["rank_int"]), int(r["count_int"]))
        for _, r in names_latest[names_latest["ANIMAL_TYPE_CLEAN"] == "DOG"].iterrows()
    }
    cat_name_map = {
        str(r["ANIMAL_NAME_CLEAN"]): (int(r["rank_int"]), int(r["count_int"]))
        for _, r in names_latest[names_latest["ANIMAL_TYPE_CLEAN"] == "CAT"].iterrows()
    }
    all_latest_names = sorted(set(dog_name_map) | set(cat_name_map))
    combined_names = []
    for nm in all_latest_names:
        dr, dc = dog_name_map.get(nm, (None, 0))
        cr, cc = cat_name_map.get(nm, (None, 0))
        combined_names.append(
            {
                "name": nm,
                "dog_rank": dr,
                "dog_count": dc,
                "cat_rank": cr,
                "cat_count": cc,
                "combined_top200_count": dc + cc,
            }
        )
    combined_names.sort(key=lambda x: (-x["combined_top200_count"], x["name"]))
    top15_combined_names = combined_names[:15]

    dog_top10_set = {r["name"] for r in top20_dog_names[:10]}
    cat_top10_set = {r["name"] for r in top20_cat_names[:10]}
    crossover_top10 = sorted(dog_top10_set & cat_top10_set)

    # Tracked name trends 2020-latest
    tracked_trends: dict[str, list[dict[str, Any]]] = {}
    for nm in TRACKED_NAMES:
        nm_rows: list[dict[str, Any]] = []
        for yr in name_years:
            sub = names[(names["year_int"] == yr) & (names["ANIMAL_NAME_CLEAN"] == nm)]
            d_sub = sub[sub["ANIMAL_TYPE_CLEAN"] == "DOG"]
            c_sub = sub[sub["ANIMAL_TYPE_CLEAN"] == "CAT"]
            d_rank = int(d_sub["rank_int"].iloc[0]) if len(d_sub) else None
            d_cnt = int(d_sub["count_int"].iloc[0]) if len(d_sub) else 0
            c_rank = int(c_sub["rank_int"].iloc[0]) if len(c_sub) else None
            c_cnt = int(c_sub["count_int"].iloc[0]) if len(c_sub) else 0
            nm_rows.append(
                {
                    "year": yr,
                    "dog_rank": d_rank,
                    "dog_count": d_cnt,
                    "cat_rank": c_rank,
                    "cat_count": c_cnt,
                    "combined_count": d_cnt + c_cnt,
                }
            )
        tracked_trends[nm] = nm_rows

    luna_dog_num1_years = [r["year"] for r in tracked_trends["LUNA"] if r["dog_rank"] == 1]
    luna_cat_num1_years = [r["year"] for r in tracked_trends["LUNA"] if r["cat_rank"] == 1]

    # FSA postal divide (latest year)
    blank_fsa_latest = int((latest_pets["FSA_CLEAN"] == "").sum())
    valid_fsa_df = latest_pets[latest_pets["is_toronto_fsa"]]
    invalid_nonblank_fsa_df = latest_pets[(~latest_pets["is_toronto_fsa"]) & (latest_pets["FSA_CLEAN"] != "")]
    invalid_fsa_examples = [
        {"fsa": str(k), "count": int(v)}
        for k, v in invalid_nonblank_fsa_df["FSA_CLEAN"].value_counts().head(10).items()
    ]

    fsa_ct = pd.crosstab(valid_fsa_df["FSA_CLEAN"], valid_fsa_df["ANIMAL_TYPE_CLEAN"])
    for col in ["DOG", "CAT"]:
        if col not in fsa_ct.columns:
            fsa_ct[col] = 0
    fsa_rows_all = [
        build_fsa_row(str(fsa), int(row["DOG"]), int(row["CAT"]))
        for fsa, row in fsa_ct.iterrows()
    ]

    fsa_ge100 = [r for r in fsa_rows_all if r["total"] >= 100]
    fsa_ge200 = [r for r in fsa_rows_all if r["total"] >= 200]

    top15_dog_heavy_100 = sorted(fsa_ge100, key=lambda r: (-r["dog_share_pct"], -r["total"], r["fsa"]))[:15]
    top15_cat_heavy_100 = sorted(fsa_ge100, key=lambda r: (-r["cat_share_pct"], -r["total"], r["fsa"]))[:15]
    top10_dog_heavy_200 = sorted(fsa_ge200, key=lambda r: (-r["dog_share_pct"], -r["total"], r["fsa"]))[:10]
    top10_cat_heavy_200 = sorted(fsa_ge200, key=lambda r: (-r["cat_share_pct"], -r["total"], r["fsa"]))[:10]
    top10_highest_volume = sorted(fsa_rows_all, key=lambda r: (-r["total"], r["fsa"]))[:10]
    cat_majority_100 = sorted(
        [r for r in fsa_ge100 if r["cats"] > r["dogs"]],
        key=lambda r: (-r["cat_share_pct"], -r["total"]),
    )

    m4n_latest = next(r for r in fsa_rows_all if r["fsa"] == "M4N")
    m5g_latest = next(r for r in fsa_rows_all if r["fsa"] == "M5G")

    # Multi-year stability for M4N and M5G
    featured_multi_year: dict[str, list[dict[str, Any]]] = {}
    for code in ["M4N", "M5G"]:
        code_rows = []
        for yr in pet_years:
            sub = pets[(pets["year_int"] == yr) & (pets["FSA_CLEAN"] == code)]
            d = int((sub["ANIMAL_TYPE_CLEAN"] == "DOG").sum())
            c = int((sub["ANIMAL_TYPE_CLEAN"] == "CAT").sum())
            row = build_fsa_row(code, d, c)
            row["year"] = yr
            code_rows.append(row)
        featured_multi_year[code] = code_rows

    # Mandatory breed data-trap audit (Airedale Terrier & Abyssinian dropdown default artifacts)
    def breed_yearly_history(animal_type: str, target_breed: str) -> list[dict[str, Any]]:
        history: list[dict[str, Any]] = []
        prev_cnt: int | None = None
        for yr in pet_years:
            sub = pets[(pets["year_int"] == yr) & (pets["ANIMAL_TYPE_CLEAN"] == animal_type)]
            total = int(len(sub))
            vc = sub["PRIMARY_BREED_CLEAN"].value_counts()
            cnt = int(vc.get(target_breed, 0))
            rank = int(list(vc.index).index(target_breed)) + 1 if target_breed in vc.index else None
            history.append(
                {
                    "year": yr,
                    "rank": rank,
                    "count": cnt,
                    "species_total": total,
                    "share_pct": pct(cnt, total),
                    "yoy_multiplier": safe_ratio(cnt, prev_cnt) if prev_cnt else None,
                }
            )
            prev_cnt = cnt
        return history

    airedale_history = breed_yearly_history("DOG", "AIREDALE TERR")
    abyssinian_history = breed_yearly_history("CAT", "ABYSSINIAN")

    airedale_latest = next(r for r in airedale_history if r["year"] == latest_year)
    airedale_prior = next(r for r in airedale_history if r["year"] == prior_year)
    abyssinian_latest = next(r for r in abyssinian_history if r["year"] == latest_year)
    abyssinian_prior = next(r for r in abyssinian_history if r["year"] == prior_year)

    # Alphabetical-first breeds in latest year
    def alpha_first_breeds(sub_df: pd.DataFrame, n: int = 8) -> list[dict[str, Any]]:
        total = int(len(sub_df))
        vc = sub_df["PRIMARY_BREED_CLEAN"].value_counts()
        breeds = sorted(vc.index.tolist())[:n]
        return [
            {
                "primary_breed": str(b),
                "count": int(vc[b]),
                "share_pct": pct(int(vc[b]), total),
                "popularity_rank": int(list(vc.index).index(b)) + 1,
            }
            for b in breeds
        ]

    # Top YoY breed surges (prior_year -> latest_year) to verify no other dropdown artifacts exist
    def biggest_breed_changes(animal_type: str, n: int = 10) -> list[dict[str, Any]]:
        s_prev = pets[(pets["year_int"] == prior_year) & (pets["ANIMAL_TYPE_CLEAN"] == animal_type)][
            "PRIMARY_BREED_CLEAN"
        ].value_counts()
        s_curr = pets[(pets["year_int"] == latest_year) & (pets["ANIMAL_TYPE_CLEAN"] == animal_type)][
            "PRIMARY_BREED_CLEAN"
        ].value_counts()
        comp = pd.DataFrame({"prior": s_prev, "latest": s_curr}).fillna(0).astype(int)
        comp["diff"] = comp["latest"] - comp["prior"]
        comp = comp.sort_values("diff", ascending=False).head(n)
        out = []
        for breed, row in comp.iterrows():
            p_cnt = int(row["prior"])
            l_cnt = int(row["latest"])
            out.append(
                {
                    "primary_breed": str(breed),
                    "prior_year_count": p_cnt,
                    "latest_year_count": l_cnt,
                    "yoy_diff": int(row["diff"]),
                    "yoy_multiplier": safe_ratio(l_cnt, p_cnt) if p_cnt > 0 else None,
                }
            )
        return out

    dogs_net_diff = latest_trend["dogs"] - prior_trend["dogs"]
    airedale_diff = airedale_latest["count"] - airedale_prior["count"]
    non_airedale_prior = prior_trend["dogs"] - airedale_prior["count"]
    non_airedale_latest = latest_trend["dogs"] - airedale_latest["count"]

    cats_net_diff = latest_trend["cats"] - prior_trend["cats"]
    abyssinian_diff = abyssinian_latest["count"] - abyssinian_prior["count"]
    non_abyssinian_prior = prior_trend["cats"] - abyssinian_prior["count"]
    non_abyssinian_latest = latest_trend["cats"] - abyssinian_latest["count"]

    top_dog_name = top20_dog_names[0]
    top_cat_name = top20_cat_names[0]
    luna_combined_latest = next(r["combined_top200_count"] for r in top15_combined_names if r["name"] == "LUNA")

    findings: dict[str, Any] = {
        "episode": {
            "id": "EP05",
            "slug": "ep05-luna-pet-divide",
            "title": "The Luna Takeover and Toronto's Dog vs. Cat Postal Divide",
            "pillar": "Civic Portrait",
            "generated_at_utc": pull_timestamp_utc,
            "pull_date": pull_date,
        },
        "attribution": {
            "licence": ATTRIBUTION,
            "licence_url": "https://open.toronto.ca/open-data-license/",
            "non_affiliation": NON_AFFILIATION,
        },
        "sources": {
            "licensed_dogs_and_cats": {
                "dataset_slug": PETS_DATASET_SLUG,
                "package_id": pets_pkg["id"],
                "package_last_refreshed": pets_pkg.get("last_refreshed"),
                "resource_id": pets_res["id"],
                "resource_name": pets_res["name"],
                "resource_last_modified": pets_res.get("last_modified"),
                "download_url": pets_res["url"],
                "raw_filename": f"data/raw/ep05_luna_pet_divide/{PETS_RAW_FILENAME}",
                "sha256": pets_sha256,
                "row_count": pets_rows,
                "year_window": {"min": min(pet_years), "max": max(pet_years)},
            },
            "licensed_dog_and_cat_names": {
                "dataset_slug": NAMES_DATASET_SLUG,
                "package_id": names_pkg["id"],
                "package_last_refreshed": names_pkg.get("last_refreshed"),
                "resource_id": names_res["id"],
                "resource_name": names_res["name"],
                "resource_last_modified": names_res.get("last_modified"),
                "download_url": names_res["url"],
                "raw_filename": f"data/raw/ep05_luna_pet_divide/{NAMES_RAW_FILENAME}",
                "sha256": names_sha256,
                "row_count": names_rows,
                "year_window": {"min": min(name_years), "max": max(name_years)},
                "scope_note": "Top 200 dog names and top 200 cat names per calendar year (400 rows per year).",
            },
        },
        "headline_metrics": {
            "latest_year": latest_year,
            "latest_year_total_licensed_pets": latest_trend["total"],
            "latest_year_licensed_dogs": latest_trend["dogs"],
            "latest_year_dog_share_pct": latest_trend["dog_share_pct"],
            "latest_year_licensed_cats": latest_trend["cats"],
            "latest_year_cat_share_pct": latest_trend["cat_share_pct"],
            "latest_year_dog_to_cat_ratio": latest_trend["dog_to_cat_ratio"],
            "all_years_total_rows": pets_rows,
            "all_years_dogs": int((pets["ANIMAL_TYPE_CLEAN"] == "DOG").sum()),
            "all_years_cats": int((pets["ANIMAL_TYPE_CLEAN"] == "CAT").sum()),
            "yoy_prior_to_latest_total_pct": latest_trend["yoy_total_pct"],
            "yoy_prior_to_latest_dogs_pct": latest_trend["yoy_dogs_pct"],
            "yoy_prior_to_latest_cats_pct": latest_trend["yoy_cats_pct"],
            "top_dog_name_latest": top_dog_name["name"],
            "top_dog_name_latest_count": top_dog_name["count"],
            "top_cat_name_latest": top_cat_name["name"],
            "top_cat_name_latest_count": top_cat_name["count"],
            "luna_combined_latest_count": luna_combined_latest,
            "luna_years_num1_cat": len(luna_cat_num1_years),
            "luna_years_num1_dog": len(luna_dog_num1_years),
            "m4n_dog_share_pct": m4n_latest["dog_share_pct"],
            "m4n_total_pets": m4n_latest["total"],
            "m5g_cat_share_pct": m5g_latest["cat_share_pct"],
            "m5g_dog_share_pct": m5g_latest["dog_share_pct"],
            "m5g_total_pets": m5g_latest["total"],
            "m4n_vs_m5g_dog_share_gap_pp": round(m4n_latest["dog_share_pct"] - m5g_latest["dog_share_pct"], 2),
            "valid_toronto_fsas_latest": len(fsa_rows_all),
            "valid_toronto_fsas_min100_latest": len(fsa_ge100),
            "cat_majority_fsas_min100_count": len(cat_majority_100),
            "airedale_latest_rank": airedale_latest["rank"],
            "airedale_latest_count": airedale_latest["count"],
            "airedale_latest_share_pct": airedale_latest["share_pct"],
            "airedale_prior_count": airedale_prior["count"],
            "airedale_yoy_multiplier": airedale_latest["yoy_multiplier"],
            "abyssinian_latest_rank": abyssinian_latest["rank"],
            "abyssinian_latest_count": abyssinian_latest["count"],
            "abyssinian_latest_share_pct": abyssinian_latest["share_pct"],
            "abyssinian_prior_count": abyssinian_prior["count"],
            "abyssinian_yoy_multiplier": abyssinian_latest["yoy_multiplier"],
        },
        "yearly_license_trends": yearly_trends,
        "pet_names_analysis": {
            "latest_year": latest_year,
            "latest_year_top20_dogs": top20_dog_names,
            "latest_year_top20_cats": top20_cat_names,
            "latest_year_top15_combined": top15_combined_names,
            "crossover_names_in_both_top10": crossover_top10,
            "luna_num1_cat_years": luna_cat_num1_years,
            "luna_num1_dog_years": luna_dog_num1_years,
            "tracked_name_trends_2020_to_latest": tracked_trends,
        },
        "fsa_postal_divide": {
            "latest_year": latest_year,
            "audit": {
                "latest_year_total_rows": int(len(latest_pets)),
                "valid_toronto_m_fsa_rows": int(len(valid_fsa_df)),
                "valid_toronto_m_fsa_share_pct": pct(len(valid_fsa_df), len(latest_pets)),
                "blank_fsa_rows": blank_fsa_latest,
                "non_toronto_or_invalid_fsa_rows": int(len(invalid_nonblank_fsa_df)),
                "non_toronto_or_invalid_fsa_top10": invalid_fsa_examples,
                "unique_valid_toronto_fsas": len(fsa_rows_all),
                "fsas_with_min_100_pets": len(fsa_ge100),
                "fsas_with_min_200_pets": len(fsa_ge200),
            },
            "featured_comparison_m4n_vs_m5g": {
                "m4n_latest": m4n_latest,
                "m5g_latest": m5g_latest,
                "dog_share_gap_percentage_points": round(
                    m4n_latest["dog_share_pct"] - m5g_latest["dog_share_pct"], 2
                ),
                "multi_year_stability": featured_multi_year,
            },
            "cat_majority_fsas_min100": cat_majority_100,
            "top15_dog_heavy_fsas_min100": top15_dog_heavy_100,
            "top15_cat_heavy_fsas_min100": top15_cat_heavy_100,
            "top10_dog_heavy_fsas_min200": top10_dog_heavy_200,
            "top10_cat_heavy_fsas_min200": top10_cat_heavy_200,
            "top10_highest_volume_fsas": top10_highest_volume,
        },
        "breed_data_trap_audit": {
            "summary": (
                f"Do NOT report 2026 breed rankings without auditing dropdown defaults. In {latest_year}, "
                f"AIREDALE TERR jumped from rank #{airedale_prior['rank']} ({airedale_prior['count']} dogs, "
                f"{airedale_prior['share_pct']}%) in {prior_year} to rank #{airedale_latest['rank']} "
                f"({airedale_latest['count']:,} dogs, {airedale_latest['share_pct']}%) in {latest_year} "
                f"({airedale_latest['yoy_multiplier']}x). In the same year, ABYSSINIAN jumped from rank "
                f"#{abyssinian_prior['rank']} ({abyssinian_prior['count']} cats, {abyssinian_prior['share_pct']}%) "
                f"to rank #{abyssinian_latest['rank']} ({abyssinian_latest['count']:,} cats, "
                f"{abyssinian_latest['share_pct']}%) ({abyssinian_latest['yoy_multiplier']}x). Both are "
                f"consistent with alphabetical-first default selections in an online pet-licensing form dropdown "
                f"(a licensing-form UI artifact that distorts reported breed popularity)."
            ),
            "airedale_terrier_by_year": airedale_history,
            "abyssinian_by_year": abyssinian_history,
            "net_growth_distortion_prior_to_latest": {
                "dogs_total_change": dogs_net_diff,
                "airedale_change": airedale_diff,
                "non_airedale_dogs_prior": non_airedale_prior,
                "non_airedale_dogs_latest": non_airedale_latest,
                "non_airedale_dogs_change": non_airedale_latest - non_airedale_prior,
                "non_airedale_dogs_change_pct": pct(non_airedale_latest - non_airedale_prior, non_airedale_prior),
                "cats_total_change": cats_net_diff,
                "abyssinian_change": abyssinian_diff,
                "abyssinian_share_of_net_cat_growth_pct": pct(abyssinian_diff, cats_net_diff),
                "non_abyssinian_cats_prior": non_abyssinian_prior,
                "non_abyssinian_cats_latest": non_abyssinian_latest,
                "non_abyssinian_cats_change": non_abyssinian_latest - non_abyssinian_prior,
                "non_abyssinian_cats_change_pct": pct(
                    non_abyssinian_latest - non_abyssinian_prior, non_abyssinian_prior
                ),
            },
            "alphabetical_first_dog_breeds_latest": alpha_first_breeds(latest_dogs, 8),
            "alphabetical_first_cat_breeds_latest": alpha_first_breeds(latest_cats, 8),
            "biggest_dog_breed_surges_prior_to_latest": biggest_breed_changes("DOG", 10),
            "biggest_cat_breed_surges_prior_to_latest": biggest_breed_changes("CAT", 10),
            "top15_dog_breeds_latest_raw": build_breed_top_table(latest_dogs, 15, {"AIREDALE TERR"}),
            "top15_dog_breeds_prior_baseline": build_breed_top_table(prior_dogs, 15),
            "top15_cat_breeds_latest_raw": build_breed_top_table(latest_cats, 15, {"ABYSSINIAN"}),
            "top15_cat_breeds_prior_baseline": build_breed_top_table(prior_cats, 15),
            "secondary_label_fragmentation_note": (
                "Minor breed-code fragmentation also appears in 2026: SHORT HAIRED CH rose from 3 to 54 alongside "
                "CHIHUAHUA SH (1,514), and MINIATURE POODL rose from 11 to 36 alongside POODLE MIN (1,678)."
            ),
        },
        "caveats": [
            "Licensed pets only: City of Toronto pet licensing data captures legally licensed dogs and cats only. Indoor cats and unlicensed pets are substantially underrepresented, so the citywide 68.59% dog vs. 31.41% cat split reflects licensing compliance alongside ownership.",
            (
                f"Breed dropdown-default trap ({latest_year}): AIREDALE TERR jumped 38.91x from 68 dogs (rank #87, 0.14%) "
                f"in {prior_year} to 2,646 dogs (rank #3, 5.46%) in {latest_year}, and ABYSSINIAN jumped 33.00x from 33 cats "
                f"(rank #17, 0.16%) to 1,089 cats (rank #4, 4.90%). Never report these as genuine breed popularity trends; "
                f"use {prior_year} as the clean breed baseline or flag them explicitly as alphabetical form-dropdown artifacts."
            ),
            "Top-200 name truncation: licensed-dog-and-cat-names publishes only the top 200 dog names and top 200 cat names per year. Combined name counts sum only counts appearing inside each species' top-200 table.",
            "Postal FSA geography: 3-character Forward Sortation Areas (FSAs) are Canada Post delivery zones with boundaries that differ from official City of Toronto neighbourhood and ward boundaries. Non-Toronto and blank FSAs are excluded from FSA rankings.",
            "Privacy guardrail: Both City datasets contain only aggregate or anonymized licensing records with no owner names or street addresses.",
        ],
    }
    return findings


def render_markdown(f: dict[str, Any]) -> str:
    ep = f["episode"]
    src = f["sources"]
    hm = f["headline_metrics"]
    names = f["pet_names_analysis"]
    fsa = f["fsa_postal_divide"]
    trap = f["breed_data_trap_audit"]
    net = trap["net_growth_distortion_prior_to_latest"]

    lines: list[str] = [
        f"# Episode 5 Evidence: {ep['title']}",
        "",
        "## Provenance and pull metadata",
        "",
        f"- **Pull date:** `{ep['pull_date']}` (UTC timestamp `{ep['generated_at_utc']}`)",
        (
            f"- **Licensed pets dataset:** `{src['licensed_dogs_and_cats']['dataset_slug']}` "
            f"(package `{src['licensed_dogs_and_cats']['package_id']}`), resource `{src['licensed_dogs_and_cats']['resource_id']}` "
            f"(`{src['licensed_dogs_and_cats']['resource_name']}`, CKAN `last_modified`: `{src['licensed_dogs_and_cats']['resource_last_modified']}`, "
            f"rows: **{src['licensed_dogs_and_cats']['row_count']:,}**, SHA-256 `{src['licensed_dogs_and_cats']['sha256']}`)"
        ),
        (
            f"- **Licensed pet names dataset:** `{src['licensed_dog_and_cat_names']['dataset_slug']}` "
            f"(package `{src['licensed_dog_and_cat_names']['package_id']}`), resource `{src['licensed_dog_and_cat_names']['resource_id']}` "
            f"(`{src['licensed_dog_and_cat_names']['resource_name']}`, CKAN `last_modified`: `{src['licensed_dog_and_cat_names']['resource_last_modified']}`, "
            f"rows: **{src['licensed_dog_and_cat_names']['row_count']:,}**, SHA-256 `{src['licensed_dog_and_cat_names']['sha256']}`)"
        ),
        (
            f"- **Year coverage:** Licenses `{src['licensed_dogs_and_cats']['year_window']['min']}` to "
            f"`{src['licensed_dogs_and_cats']['year_window']['max']}`; top-200 names "
            f"`{src['licensed_dog_and_cat_names']['year_window']['min']}` to `{src['licensed_dog_and_cat_names']['year_window']['max']}`"
        ),
        f"- **Licence attribution:** {f['attribution']['licence']}",
        f"- **Non-affiliation:** {f['attribution']['non_affiliation']}",
        "",
        "## Headline verified numbers",
        "",
        f"- **{hm['latest_year']} licensed pets total:** **{hm['latest_year_total_licensed_pets']:,}** ({hm['latest_year_licensed_dogs']:,} dogs at **{hm['latest_year_dog_share_pct']}%** vs. {hm['latest_year_licensed_cats']:,} cats at **{hm['latest_year_cat_share_pct']}%**; **{hm['latest_year_dog_to_cat_ratio']}x** dogs per cat)",
        f"- **Year-over-year growth (2025 to {hm['latest_year']}):** Total **+{hm['yoy_prior_to_latest_total_pct']}%**, dogs **+{hm['yoy_prior_to_latest_dogs_pct']}%**, cats **+{hm['yoy_prior_to_latest_cats_pct']}%** (total multi-year rows analyzed: **{hm['all_years_total_rows']:,}** across 2023 to {hm['latest_year']})",
        f"- **#1 name for BOTH dogs and cats ({hm['latest_year']}):** **{hm['top_dog_name_latest']}** leads dogs (**{hm['top_dog_name_latest_count']:,}**) and cats (**{hm['top_cat_name_latest_count']:,}**), totaling **{hm['luna_combined_latest_count']:,}** licensed Lunas in {hm['latest_year']} (#1 cat name for **{hm['luna_years_num1_cat']}** straight years since 2021; #1 dog name for **{hm['luna_years_num1_dog']}** straight years since 2023)",
        f"- **Sharpest postal divide (valid FSAs with n >= 100):** **M4N** (Lawrence Park North / Bridle Path / York Mills) is **{hm['m4n_dog_share_pct']}% dogs** ({fsa['featured_comparison_m4n_vs_m5g']['m4n_latest']['dogs']:,} dogs vs. {fsa['featured_comparison_m4n_vs_m5g']['m4n_latest']['cats']:,} cats, n={hm['m4n_total_pets']:,}), while **M5G** (Central Bay Street) is **{hm['m5g_cat_share_pct']}% cats / {hm['m5g_dog_share_pct']}% dogs** ({fsa['featured_comparison_m4n_vs_m5g']['m5g_latest']['cats']:,} cats vs. {fsa['featured_comparison_m4n_vs_m5g']['m5g_latest']['dogs']:,} dogs, n={hm['m5g_total_pets']:,}), a **{hm['m4n_vs_m5g_dog_share_gap_pp']} percentage-point** gap",
        f"- **Mandatory breed data-trap finding:** In {hm['latest_year']}, `AIREDALE TERR` surged **{hm['airedale_yoy_multiplier']}x** (from {hm['airedale_prior_count']} to **{hm['airedale_latest_count']:,}**, rank **#{hm['airedale_latest_rank']}**, **{hm['airedale_latest_share_pct']}%** of dogs) and `ABYSSINIAN` surged **{hm['abyssinian_yoy_multiplier']}x** (from {hm['abyssinian_prior_count']} to **{hm['abyssinian_latest_count']:,}**, rank **#{hm['abyssinian_latest_rank']}**, **{hm['abyssinian_latest_share_pct']}%** of cats), consistent with alphabetical form-dropdown defaults",
        "",
        "## Year-over-year licensed pet totals (2023 to 2026)",
        "",
        "| Year | Licensed Dogs | Licensed Cats | Total Pets | Dog Share | Cat Share | Dog:Cat Ratio | YoY Total |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in f["yearly_license_trends"]:
        yoy = f"{r['yoy_total_pct']:+.2f}%" if r["yoy_total_pct"] is not None else "N/A"
        lines.append(
            f"| {r['year']} | {r['dogs']:,} | {r['cats']:,} | {r['total']:,} "
            f"| {r['dog_share_pct']:.2f}% | {r['cat_share_pct']:.2f}% | {r['dog_to_cat_ratio']:.2f} | {yoy} |"
        )

    lines.extend(
        [
            "",
            f"## Top 10 dog and cat names ({hm['latest_year']})",
            "",
            f"Names appearing in BOTH species' top 10 in {hm['latest_year']}: **{', '.join(names['crossover_names_in_both_top10'])}**.",
            "",
            "| Rank | Dog Name | Dog Count | Cat Name | Cat Count |",
            "| ---: | --- | ---: | --- | ---: |",
        ]
    )
    for i in range(10):
        d = names["latest_year_top20_dogs"][i]
        c = names["latest_year_top20_cats"][i]
        lines.append(f"| {i+1} | {d['name']} | {d['count']:,} | {c['name']} | {c['count']:,} |")

    lines.extend(
        [
            "",
            "### LUNA, CHARLIE, and LOKI multi-year trajectory (2020 to 2026)",
            "",
            "| Year | LUNA Dog (Rank / Cnt) | LUNA Cat (Rank / Cnt) | CHARLIE Dog (Rank / Cnt) | CHARLIE Cat (Rank / Cnt) | LOKI Dog (Rank / Cnt) | LOKI Cat (Rank / Cnt) |",
            "| ---: | --- | --- | --- | --- | --- | --- |",
        ]
    )
    luna_rows = {r["year"]: r for r in names["tracked_name_trends_2020_to_latest"]["LUNA"]}
    charlie_rows = {r["year"]: r for r in names["tracked_name_trends_2020_to_latest"]["CHARLIE"]}
    loki_rows = {r["year"]: r for r in names["tracked_name_trends_2020_to_latest"]["LOKI"]}
    for yr in sorted(luna_rows):
        lu, ch, lo = luna_rows[yr], charlie_rows[yr], loki_rows[yr]
        lines.append(
            f"| {yr} | #{lu['dog_rank']} ({lu['dog_count']}) | #{lu['cat_rank']} ({lu['cat_count']}) "
            f"| #{ch['dog_rank']} ({ch['dog_count']}) | #{ch['cat_rank']} ({ch['cat_count']}) "
            f"| #{lo['dog_rank']} ({lo['dog_count']}) | #{lo['cat_rank']} ({lo['cat_count']}) |"
        )

    lines.extend(
        [
            "",
            f"## Postal-code (FSA) dog vs. cat divide ({hm['latest_year']})",
            "",
            (
                f"Valid Toronto `M`-FSAs account for **{fsa['audit']['valid_toronto_m_fsa_rows']:,}** of "
                f"{fsa['audit']['latest_year_total_rows']:,} rows (**{fsa['audit']['valid_toronto_m_fsa_share_pct']}%**) "
                f"across **{fsa['audit']['unique_valid_toronto_fsas']}** FSAs ({fsa['audit']['fsas_with_min_100_pets']} "
                f"with >= 100 pets; {fsa['audit']['blank_fsa_rows']} blank and {fsa['audit']['non_toronto_or_invalid_fsa_rows']} "
                f"non-Toronto/invalid FSAs excluded)."
            ),
            "",
            "### Top 10 dog-heavy Toronto FSAs (2026, minimum 100 licensed pets)",
            "",
            "| FSA | Area Reference | Dogs | Cats | Total | Dog Share | Cat Share |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in fsa["top15_dog_heavy_fsas_min100"][:10]:
        lines.append(
            f"| `{r['fsa']}` | {r['area_label']} | {r['dogs']:,} | {r['cats']:,} | {r['total']:,} "
            f"| {r['dog_share_pct']:.2f}% | {r['cat_share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### Top 10 cat-heavy Toronto FSAs (2026, minimum 100 licensed pets)",
            "",
            "| FSA | Area Reference | Dogs | Cats | Total | Dog Share | Cat Share |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for r in fsa["top15_cat_heavy_fsas_min100"][:10]:
        lines.append(
            f"| `{r['fsa']}` | {r['area_label']} | {r['dogs']:,} | {r['cats']:,} | {r['total']:,} "
            f"| {r['dog_share_pct']:.2f}% | {r['cat_share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "### M4N vs. M5G multi-year consistency (2023 to 2026)",
            "",
            "| Year | M4N Dogs / Cats (Total) | M4N Dog Share | M5G Dogs / Cats (Total) | M5G Cat Share |",
            "| ---: | --- | ---: | --- | ---: |",
        ]
    )
    m4n_hist = {r["year"]: r for r in fsa["featured_comparison_m4n_vs_m5g"]["multi_year_stability"]["M4N"]}
    m5g_hist = {r["year"]: r for r in fsa["featured_comparison_m4n_vs_m5g"]["multi_year_stability"]["M5G"]}
    for yr in sorted(m4n_hist):
        a, b = m4n_hist[yr], m5g_hist[yr]
        lines.append(
            f"| {yr} | {a['dogs']:,} / {a['cats']:,} ({a['total']:,}) | {a['dog_share_pct']:.2f}% "
            f"| {b['dogs']:,} / {b['cats']:,} ({b['total']:,}) | {b['cat_share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            "## Mandatory data-trap audit: 2026 alphabetical dropdown default artifact",
            "",
            trap["summary"],
            "",
            "| Year | AIREDALE TERR Rank | AIREDALE TERR Count | Dog Share | ABYSSINIAN Rank | ABYSSINIAN Count | Cat Share |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    air_by_yr = {r["year"]: r for r in trap["airedale_terrier_by_year"]}
    aby_by_yr = {r["year"]: r for r in trap["abyssinian_by_year"]}
    for yr in sorted(air_by_yr):
        ar, ab = air_by_yr[yr], aby_by_yr[yr]
        lines.append(
            f"| {yr} | #{ar['rank']} | {ar['count']:,} | {ar['share_pct']:.2f}% "
            f"| #{ab['rank']} | {ab['count']:,} | {ab['share_pct']:.2f}% |"
        )

    lines.extend(
        [
            "",
            (
                f"- **Net growth distortion (2025 to {hm['latest_year']}):** Total dogs rose by **+{net['dogs_total_change']:,}**, "
                f"while `AIREDALE TERR` alone rose by **+{net['airedale_change']:,}** (meaning non-Airedale dogs fell by "
                f"**{net['non_airedale_dogs_change']:,}** or **{net['non_airedale_dogs_change_pct']}%**). Total cats rose by "
                f"**+{net['cats_total_change']:,}**, with `ABYSSINIAN` alone accounting for **+{net['abyssinian_change']:,}** "
                f"(**{net['abyssinian_share_of_net_cat_growth_pct']}%** of net cat license growth)."
            ),
            f"- **Secondary label fragmentation:** {trap['secondary_label_fragmentation_note']}",
            "",
            "## Caveats",
            "",
        ]
    )
    for c in f["caveats"]:
        lines.append(f"- {c}")

    lines.extend(["", "## Attribution", "", f["attribution"]["licence"], ""])
    return "\n".join(lines)


def verify_findings(findings: dict[str, Any], json_text: str, md_text: str) -> None:
    hm = findings["headline_metrics"]
    trap = findings["breed_data_trap_audit"]

    # 1. Basic magnitude & sum checks
    assert hm["latest_year"] >= 2026, f"Expected latest_year >= 2026, got {hm['latest_year']}"
    assert hm["latest_year_total_licensed_pets"] == (
        hm["latest_year_licensed_dogs"] + hm["latest_year_licensed_cats"]
    )
    assert hm["latest_year_total_licensed_pets"] > 50_000

    # 2. Names verification
    assert hm["top_dog_name_latest"] == "LUNA", f"Unexpected top dog name: {hm['top_dog_name_latest']}"
    assert hm["top_cat_name_latest"] == "LUNA", f"Unexpected top cat name: {hm['top_cat_name_latest']}"

    # 3. FSA divide verification
    assert hm["m4n_dog_share_pct"] > 80.0, f"Unexpected M4N dog share: {hm['m4n_dog_share_pct']}"
    assert hm["m5g_cat_share_pct"] > 50.0, f"Unexpected M5G cat share: {hm['m5g_cat_share_pct']}"

    # 4. Data-trap artifact verification
    assert hm["airedale_latest_rank"] == 3, f"Expected Airedale rank #3, got {hm['airedale_latest_rank']}"
    assert hm["abyssinian_latest_rank"] == 4, f"Expected Abyssinian rank #4, got {hm['abyssinian_latest_rank']}"
    assert hm["airedale_yoy_multiplier"] > 20.0
    assert hm["abyssinian_yoy_multiplier"] > 20.0
    assert any(
        r["primary_breed"] == "AIREDALE TERR" and r["is_suspected_dropdown_default"]
        for r in trap["top15_dog_breeds_latest_raw"]
    )
    assert any(
        r["primary_breed"] == "ABYSSINIAN" and r["is_suspected_dropdown_default"]
        for r in trap["top15_cat_breeds_latest_raw"]
    )

    # 5. Formatting, firewall, and attribution checks
    assert "\u2014" not in json_text, "Em dash found in JSON output"
    assert "\u2014" not in md_text, "Em dash found in Markdown output"
    lower_json = json_text.lower()
    lower_md = md_text.lower()
    for token in FIREWALL_FORBIDDEN:
        assert token not in lower_json, f"Identity firewall violation in JSON: {token}"
        assert token not in lower_md, f"Identity firewall violation in Markdown: {token}"
    assert ATTRIBUTION in json_text and ATTRIBUTION in md_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Build EP05 Toronto Licensed Pets findings.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CKAN files.")
    args = parser.parse_args()

    findings = build_findings(refresh=args.refresh)

    FINDINGS_DIR.mkdir(parents=True, exist_ok=True)
    json_path = FINDINGS_DIR / "ep05_luna_pet_divide.json"
    md_path = FINDINGS_DIR / "ep05_luna_pet_divide.md"

    json_text = json.dumps(findings, indent=2, allow_nan=False) + "\n"
    md_text = render_markdown(findings)

    verify_findings(findings, json_text, md_text)

    json_path.write_text(json_text, encoding="utf-8")
    md_path.write_text(md_text, encoding="utf-8")

    hm = findings["headline_metrics"]
    print(f"Wrote {json_path} ({len(json_text):,} bytes)")
    print(f"Wrote {md_path} ({len(md_text):,} bytes)")
    print(
        f"Verified EP05 ({hm['latest_year']}): total={hm['latest_year_total_licensed_pets']:,} "
        f"(dogs={hm['latest_year_licensed_dogs']:,} [{hm['latest_year_dog_share_pct']}%], "
        f"cats={hm['latest_year_licensed_cats']:,} [{hm['latest_year_cat_share_pct']}%]), "
        f"LUNA={hm['top_dog_name_latest_count']} dogs / {hm['top_cat_name_latest_count']} cats, "
        f"M4N={hm['m4n_dog_share_pct']}% dog vs M5G={hm['m5g_cat_share_pct']}% cat, "
        f"traps: AIREDALE=#{hm['airedale_latest_rank']} ({hm['airedale_latest_count']:,}, {hm['airedale_yoy_multiplier']}x), "
        f"ABYSSINIAN=#{hm['abyssinian_latest_rank']} ({hm['abyssinian_latest_count']:,}, {hm['abyssinian_yoy_multiplier']}x)."
    )


if __name__ == "__main__":
    main()
