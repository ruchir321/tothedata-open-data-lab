"""Row-level analysis of 5 Everyday Neighbourhood Life datasets from Toronto Open Data."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "catalog_deep_dive"
PARTIAL_DIR = REPO_ROOT / "data" / "partial" / "catalog_deep_dive"
PARTIAL_DIR.mkdir(parents=True, exist_ok=True)
SCAN = {p["name"]: p for p in json.loads((PARTIAL_DIR / "catalog_scan.json").read_text())["packages"]}


def res_meta(slug: str, res_id: str, pillar: str = "Your Block") -> dict:
    pkg = SCAN[slug]
    res = next(r for r in pkg["resources"] if r["id"] == res_id)
    return {
        "slug": slug,
        "title": pkg["title"],
        "pillar": pillar,
        "resource_id": res_id,
        "resource_name": res["name"],
        "last_modified": res["last_modified"],
        "package_last_refreshed": pkg["last_refreshed"],
    }


def analyze_licensed_pets() -> dict:
    df = pd.read_csv(RAW_DIR / "licensed_dogs_and_cats.csv", low_memory=False)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["ANIMAL_TYPE"] = df["ANIMAL_TYPE"].astype(str).str.strip().str.upper()
    df["FSA"] = df["FSA"].astype(str).str.strip().str.upper()
    df["PRIMARY_BREED"] = df["PRIMARY_BREED"].astype(str).str.strip().str.upper()

    by_year = df.groupby(["Year", "ANIMAL_TYPE"]).size().unstack(fill_value=0)
    by_year_dict = {
        str(int(y)): {col: int(by_year.loc[y, col]) for col in by_year.columns}
        for y in by_year.index if pd.notna(y)
    }

    # Latest complete year (2025) and 2026 YTD
    latest_yr = int(df["Year"].max())
    df_latest = df[df["Year"] == latest_yr]
    df_2025 = df[df["Year"] == 2025]

    # Top dog breeds & cat breeds in latest year
    dogs_latest = df_latest[df_latest["ANIMAL_TYPE"] == "DOG"]
    cats_latest = df_latest[df_latest["ANIMAL_TYPE"] == "CAT"]
    top_dog_breeds = [{"breed": k, "count": int(v)} for k, v in dogs_latest["PRIMARY_BREED"].value_counts().head(10).items()]
    top_cat_breeds = [{"breed": k, "count": int(v)} for k, v in cats_latest["PRIMARY_BREED"].value_counts().head(8).items()]

    # FSA Dog vs Cat ratios in 2026 (filter FSAs with >= 200 pets)
    fsa_counts = df_latest.groupby(["FSA", "ANIMAL_TYPE"]).size().unstack(fill_value=0)
    fsa_counts["TOTAL"] = fsa_counts.sum(axis=1)
    valid_fsa = fsa_counts[(fsa_counts["TOTAL"] >= 200) & (fsa_counts.index.str.startswith("M"))].copy()
    valid_fsa["DOG_PCT"] = (100.0 * valid_fsa.get("DOG", 0) / valid_fsa["TOTAL"]).round(1)
    valid_fsa["CAT_PCT"] = (100.0 * valid_fsa.get("CAT", 0) / valid_fsa["TOTAL"]).round(1)

    top_pet_fsas = [
        {"fsa": idx, "total": int(r["TOTAL"]), "dogs": int(r.get("DOG", 0)), "cats": int(r.get("CAT", 0)), "dog_pct": float(r["DOG_PCT"])}
        for idx, r in valid_fsa.sort_values("TOTAL", ascending=False).head(8).iterrows()
    ]
    most_dog_fsas = [
        {"fsa": idx, "total": int(r["TOTAL"]), "dogs": int(r.get("DOG", 0)), "cats": int(r.get("CAT", 0)), "dog_pct": float(r["DOG_PCT"])}
        for idx, r in valid_fsa.sort_values("DOG_PCT", ascending=False).head(5).iterrows()
    ]
    most_cat_fsas = [
        {"fsa": idx, "total": int(r["TOTAL"]), "dogs": int(r.get("DOG", 0)), "cats": int(r.get("CAT", 0)), "cat_pct": float(r["CAT_PCT"])}
        for idx, r in valid_fsa.sort_values("CAT_PCT", ascending=False).head(5).iterrows()
    ]

    non_m_fsas = int((~df_latest["FSA"].str.startswith("M")).sum())
    mixed_breed_dogs = int(dogs_latest["PRIMARY_BREED"].str.contains("MIX|CROSS|OTHER", na=False).sum())

    meta = res_meta("licensed-dogs-and-cats", "1a273925-a7b3-4311-a8ed-6f67168a1393", "Your Block")
    meta.update({
        "row_count": int(len(df)),
        "min_date": str(int(df["Year"].min())),
        "max_date": str(latest_yr),
        "by_year": by_year_dict,
        "latest_year_analyzed": latest_yr,
        "latest_year_totals": {"total": int(len(df_latest)), "dogs": int(len(dogs_latest)), "cats": int(len(cats_latest))},
        "top_dog_breeds_latest": top_dog_breeds,
        "top_cat_breeds_latest": top_cat_breeds,
        "top_pet_fsas_latest": top_pet_fsas,
        "most_dog_heavy_fsas": most_dog_fsas,
        "most_cat_heavy_fsas": most_cat_fsas,
        "data_traps": [
            "Only LICENSED pets appear — cat licensing compliance in Toronto is historically far lower than dog licensing, so the ~3:1 dog-to-cat ratio reflects licensing behavior rather than true pet ownership.",
            f"Breed strings are truncated/abbreviated legacy codes (e.g., 'GOLDEN RETR', 'LABRADOR RETR', 'GERM SHEPHERD'), and {mixed_breed_dogs:,} dogs in {latest_yr} are generic mix/cross/other labels.",
            f"{non_m_fsas:,} rows in {latest_yr} have non-Toronto ('non-M') or missing FSAs (owners who moved or invalid postal codes).",
            f"File contains multi-year stacked annual snapshots ({int(df['Year'].min())}–{latest_yr}); summing across years double-counts renewed pets.",
        ],
    })
    print(f"[Licensed Pets] rows={len(df):,}, years={int(df['Year'].min())}..{latest_yr}, {latest_yr} dogs={len(dogs_latest):,}, cats={len(cats_latest):,}")
    return meta


def analyze_pet_names() -> dict:
    df = pd.read_csv(RAW_DIR / "licensed_pet_names_since_2020.csv", low_memory=False)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["AnimalCnt"] = pd.to_numeric(df["AnimalCnt"], errors="coerce").fillna(0)
    df["ANIMAL_TYPE"] = df["ANIMAL_TYPE"].astype(str).str.strip().str.upper()
    df["ANIMAL_NAME"] = df["ANIMAL_NAME"].astype(str).str.strip().str.upper()

    years = sorted(int(y) for y in df["Year"].dropna().unique())
    latest_yr = max(years)

    def top_names(animal: str, yr: int, n: int = 10) -> list[dict]:
        sub = df[(df["ANIMAL_TYPE"] == animal) & (df["Year"] == yr)].sort_values("AnimalCnt", ascending=False).head(n)
        return [{"rank": int(r["Rank"]), "name": str(r["ANIMAL_NAME"]), "count": int(r["AnimalCnt"])} for _, r in sub.iterrows()]

    # Track #1 name per year
    yearly_champs = {}
    for yr in years:
        d1 = top_names("DOG", yr, 3)
        c1 = top_names("CAT", yr, 3)
        yearly_champs[str(yr)] = {"dogs_top3": d1, "cats_top3": c1}

    # Fastest risers & fallers 2020 vs latest_yr
    def movers(animal: str) -> dict:
        p = df[df["ANIMAL_TYPE"] == animal].pivot_table(index="ANIMAL_NAME", columns="Year", values="AnimalCnt", aggfunc="sum")
        if 2020 in p.columns and latest_yr in p.columns:
            both = p[[2020, latest_yr]].dropna()
            both["change"] = both[latest_yr] - both[2020]
            both["pct_change"] = ((both[latest_yr] - both[2020]) / both[2020] * 100.0).round(1)
            risers = [
                {"name": idx, "y2020": int(r[2020]), f"y{latest_yr}": int(r[latest_yr]), "change": int(r["change"]), "pct": float(r["pct_change"])}
                for idx, r in both.sort_values("pct_change", ascending=False).head(5).iterrows()
            ]
            fallers = [
                {"name": idx, "y2020": int(r[2020]), f"y{latest_yr}": int(r[latest_yr]), "change": int(r["change"]), "pct": float(r["pct_change"])}
                for idx, r in both.sort_values("pct_change", ascending=True).head(5).iterrows()
            ]
            return {"risers": risers, "fallers": fallers}
        return {}

    # Shared names in top 10 of BOTH dogs and cats in latest year
    d_top10 = {x["name"] for x in top_names("DOG", latest_yr, 10)}
    c_top10 = {x["name"] for x in top_names("CAT", latest_yr, 10)}
    shared_top10 = sorted(d_top10 & c_top10)

    # Check how many rows per year/animal (is it truncated to top 100?)
    rows_per_group = df.groupby(["Year", "ANIMAL_TYPE"]).size().to_dict()
    rows_per_group_str = {f"{int(k[0])}_{k[1]}": int(v) for k, v in rows_per_group.items()}

    meta = res_meta("licensed-dog-and-cat-names", "cad71142-964a-4b2d-a86c-d34b5d2a5369", "Ask the Data")
    meta.update({
        "row_count": int(len(df)),
        "min_date": str(min(years)),
        "max_date": str(latest_yr),
        "latest_year": latest_yr,
        "dogs_top10_latest": top_names("DOG", latest_yr, 10),
        "cats_top10_latest": top_names("CAT", latest_yr, 10),
        "shared_dog_cat_top10": shared_top10,
        "yearly_champions": yearly_champs,
        "dog_movers_2020_to_latest": movers("DOG"),
        "cat_movers_2020_to_latest": movers("CAT"),
        "rows_per_year_animal": rows_per_group_str,
        "data_traps": [
            "The 'Since 2020' table only publishes ranked top names per year/species (not the long tail of rare/funny 1-off names), so you cannot count unique rare names from this resource.",
            "Spelling variants (e.g., 'MILO' vs 'MYLO', 'BELLA' vs 'BELA') are not merged.",
            f"Counts represent active licensed pets in each year ({min(years)}–{latest_yr}), so a dog licensed for 5 years is counted in all 5 years.",
        ],
    })
    print(f"[Pet Names] rows={len(df):,}, years={min(years)}..{latest_yr}, #1 dog={top_names('DOG', latest_yr, 1)[0]}, #1 cat={top_names('CAT', latest_yr, 1)[0]}")
    return meta


def analyze_street_trees() -> dict:
    df = pd.read_csv(RAW_DIR / "street_trees_current.csv", low_memory=False)
    df["DBH"] = pd.to_numeric(df["TREE_SIZE_DBH"], errors="coerce")
    df["WARD_NUM"] = pd.to_numeric(df["WARD"], errors="coerce")
    df["WARD_CLEAN"] = df["WARD_NUM"].apply(lambda x: f"{int(x):02d}" if pd.notna(x) and 1 <= x <= 25 else "INVALID")
    df["SPECIES_COMMON_NAME"] = df["SPECIES_COMMON_NAME"].fillna("UNKNOWN").astype(str).str.strip()

    total_trees = int(len(df))
    unique_species = int(df["SPECIES_COMMON_NAME"].nunique())

    top_species = [
        {"species": k, "count": int(v), "pct": round(100.0 * v / total_trees, 2)}
        for k, v in df["SPECIES_COMMON_NAME"].value_counts().head(12).items()
    ]

    # Maples combined share
    maple_count = int(df["SPECIES_COMMON_NAME"].str.contains("Maple", case=False, na=False).sum())
    norway_maple_count = int(df["SPECIES_COMMON_NAME"].str.contains("Norway", case=False, na=False).sum())
    ash_count = int(df["SPECIES_COMMON_NAME"].str.contains("Ash", case=False, na=False).sum())

    # Ward rankings (filter valid 01..25)
    valid_wards = df[df["WARD_CLEAN"].isin([f"{i:02d}" for i in range(1, 26)])]
    ward_stats = valid_wards.groupby("WARD_CLEAN").agg(
        trees=("DBH", "size"),
        median_dbh=("DBH", "median"),
        mean_dbh=("DBH", "mean"),
    )
    top_wards = [
        {"ward": w, "trees": int(r["trees"]), "median_dbh_cm": round(float(r["median_dbh"]), 1)}
        for w, r in ward_stats.sort_values("trees", ascending=False).head(5).iterrows()
    ]
    bottom_wards = [
        {"ward": w, "trees": int(r["trees"]), "median_dbh_cm": round(float(r["median_dbh"]), 1)}
        for w, r in ward_stats.sort_values("trees", ascending=True).head(5).iterrows()
    ]

    # Growing environments
    env_counts = {str(k): int(v) for k, v in df["GROWING_ENVIRONMENT_TYPE"].fillna("MISSING").value_counts().head(8).items()}

    # Giant trees (DBH) & outliers
    zero_dbh = int((df["DBH"] == 0).sum())
    missing_dbh = int(df["DBH"].isna().sum())
    over_200_dbh = int((df["DBH"] > 200).sum())
    valid_dbh = df[(df["DBH"] > 0) & (df["DBH"] <= 200)]
    giant_trees = valid_dbh.sort_values("DBH", ascending=False).head(5)[
        ["SPECIES_COMMON_NAME", "DBH", "ADDRESS_STREET_NAME", "WARD_CLEAN"]
    ].to_dict(orient="records")

    meta = res_meta("street-tree-data", "118ffec0-92f6-4f12-9158-b9df2e16395a", "Your Block")
    meta.update({
        "row_count": total_trees,
        "min_date": "Current snapshot (as of 2026-12-08)",
        "max_date": "2026-12-08",
        "unique_species": unique_species,
        "maple_total": maple_count,
        "maple_pct": round(100.0 * maple_count / total_trees, 1),
        "norway_maple_count": norway_maple_count,
        "norway_maple_pct": round(100.0 * norway_maple_count / total_trees, 1),
        "ash_count": ash_count,
        "median_dbh_cm": round(float(valid_dbh["DBH"].median()), 1),
        "top_species": top_species,
        "top_wards_by_trees": top_wards,
        "bottom_wards_by_trees": bottom_wards,
        "growing_environments": env_counts,
        "giant_trees_under_200cm": giant_trees,
        "data_traps": [
            "Street trees ONLY — excludes park trees, ravines, and private-yard trees (which make up the majority of Toronto's ~11.5M total urban forest).",
            f"{zero_dbh:,} rows have DBH = 0, {missing_dbh:,} have missing DBH, and {over_200_dbh:,} have DBH > 200 cm (max {float(df['DBH'].max()):.0f} cm — likely data-entry/mm typos), so giant-tree rankings must filter implausible DBH.",
            "Ward tree counts reflect ward land area and suburban street mileage as much as canopy richness; downtown wards have far fewer street trees per ward.",
            "No planting date column in the CSV, so you cannot compute exact tree age without estimating from DBH + species.",
        ],
    })
    print(f"[Street Trees] rows={total_trees:,}, species={unique_species}, maples={maple_count:,} ({meta['maple_pct']}%), norway={norway_maple_count:,}")
    return meta


def analyze_beaches() -> dict:
    df = pd.read_csv(RAW_DIR / "beaches_water_quality.csv", low_memory=False)
    df["dt"] = pd.to_datetime(df["collectionDate"], errors="coerce")
    df["Year"] = df["dt"].dt.year
    df["eColi"] = pd.to_numeric(df["eColi"], errors="coerce")

    total_rows = int(len(df))
    missing_ecoli = int(df["eColi"].isna().sum())
    valid = df[df["eColi"].notna()].copy()

    # Note: Toronto Public Health beach advisory threshold is E. coli >= 100 CFU/100mL (geometric mean per beach-day)
    daily_beach = (
        valid.groupby(["Year", "beachName", "collectionDate"])["eColi"]
        .agg(sample_count="size", mean_ecoli="mean", max_ecoli="max")
        .reset_index()
    )
    # Use geometric mean approximation or daily mean; let's compute exact geometric mean per beach-day!
    import numpy as np
    daily_geomean = (
        valid.assign(log_ecoli=np.log(valid["eColi"].clip(lower=1.0)))
        .groupby(["Year", "beachName", "collectionDate"])["log_ecoli"]
        .mean()
        .pipe(np.exp)
        .reset_index(name="geomean_ecoli")
    )
    daily_geomean["exceeds_100"] = daily_geomean["geomean_ecoli"] >= 100.0

    # 2026 season (and 2025 comparison)
    d26 = daily_geomean[daily_geomean["Year"] == 2026]
    d25 = daily_geomean[daily_geomean["Year"] == 2025]

    beach_26 = d26.groupby("beachName").agg(
        days_sampled=("geomean_ecoli", "size"),
        advisory_days=("exceeds_100", "sum"),
        median_geomean=("geomean_ecoli", "median"),
        max_geomean=("geomean_ecoli", "max"),
    )
    beach_26["safe_pct"] = (100.0 * (1.0 - beach_26["advisory_days"] / beach_26["days_sampled"])).round(1)
    beach_rankings_26 = [
        {
            "beach": b,
            "days_sampled": int(r["days_sampled"]),
            "advisory_days_ge100": int(r["advisory_days"]),
            "safe_pct": float(r["safe_pct"]),
            "median_geomean": round(float(r["median_geomean"]), 1),
            "max_geomean": round(float(r["max_geomean"]), 1),
        }
        for b, r in beach_26.sort_values("safe_pct", ascending=False).iterrows()
    ]

    # Multi-year trend (2019-2026)
    yr_trend = daily_geomean[daily_geomean["Year"] >= 2019].groupby("Year").agg(
        beach_days=("geomean_ecoli", "size"),
        advisory_days=("exceeds_100", "sum"),
    )
    yr_trend["safe_pct"] = (100.0 * (1.0 - yr_trend["advisory_days"] / yr_trend["beach_days"])).round(1)
    yearly_safe = {
        str(int(y)): {"beach_days": int(r["beach_days"]), "advisory_days": int(r["advisory_days"]), "safe_pct": float(r["safe_pct"])}
        for y, r in yr_trend.iterrows()
    }

    # Worst single reading in 2026
    v26 = valid[valid["Year"] == 2026]
    worst_26 = v26.sort_values("eColi", ascending=False).iloc[0]

    meta = res_meta("toronto-beaches-water-quality", "fa96223e-ccf8-4c0a-817b-6f5039311287", "Your Block")
    meta.update({
        "row_count": total_rows,
        "valid_ecoli_rows": int(len(valid)),
        "missing_ecoli_rows": missing_ecoli,
        "missing_ecoli_pct": round(100.0 * missing_ecoli / total_rows, 1),
        "min_date": str(df["dt"].min().date()),
        "max_date": str(df["dt"].max().date()),
        "beach_rankings_2026": beach_rankings_26,
        "yearly_safe_pct_2019_2026": yearly_safe,
        "worst_single_sample_2026": {
            "beach": str(worst_26["beachName"]),
            "date": str(worst_26["collectionDate"]),
            "site": str(worst_26["siteName"]),
            "ecoli": float(worst_26["eColi"]),
        },
        "data_traps": [
            f"{missing_ecoli:,} of {total_rows:,} rows ({round(100.0*missing_ecoli/total_rows,1)}%) have blank/null eColi values (weather/lab/non-sampling days); must drop nulls before averaging.",
            "Each beach has multiple sampling buoys (siteName) per day; Toronto Public Health issues swim advisories using the daily GEOMETRIC mean (>=100 E. coli CFU/100mL), not raw arithmetic mean or single buoy spikes.",
            "Sampling runs only during swim season (roughly June–September); 2026 data ends 2026-09-16.",
        ],
    })
    print(f"[Beaches] rows={total_rows:,} (valid={len(valid):,}), {meta['min_date']}..{meta['max_date']}, 2026 beaches={len(beach_rankings_26)}")
    return meta


def analyze_marriages() -> dict:
    df = pd.read_csv(RAW_DIR / "marriage_licences.csv", low_memory=False)
    df["MARRIAGE_LICENSES"] = pd.to_numeric(df["MARRIAGE_LICENSES"], errors="coerce").fillna(0)
    df["dt"] = pd.to_datetime(df["TIME_PERIOD"] + "-01", errors="coerce")
    df["Year"] = df["dt"].dt.year
    df["Month"] = df["dt"].dt.month

    by_year = df.groupby("Year")["MARRIAGE_LICENSES"].sum()
    by_year_dict = {str(int(y)): int(v) for y, v in by_year.items() if pd.notna(y)}

    # By civic centre (all time & 2025-2026)
    recent = df[df["Year"] >= 2025]
    by_centre_recent = {str(k): int(v) for k, v in recent.groupby("CIVIC_CENTRE")["MARRIAGE_LICENSES"].sum().sort_values(ascending=False).items()}

    # Seasonality (2015-2025 excluding 2020-2021 COVID distortion)
    normal = df[(df["Year"].between(2015, 2025)) & (~df["Year"].isin([2020, 2021]))]
    by_month = normal.groupby("Month")["MARRIAGE_LICENSES"].mean().round(0)
    monthly_avg = {int(m): int(v) for m, v in by_month.items()}

    # Peak single month ever & lowest single month ever
    monthly_totals = df.groupby("TIME_PERIOD")["MARRIAGE_LICENSES"].sum()
    peak_month = monthly_totals.idxmax()
    low_month = monthly_totals.idxmin()

    # 2026 YTD vs 2025 same months
    months_26 = sorted(df[df["Year"] == 2026]["Month"].unique())
    ytd_26 = int(df[(df["Year"] == 2026)]["MARRIAGE_LICENSES"].sum())
    ytd_25_same = int(df[(df["Year"] == 2025) & (df["Month"].isin(months_26))]["MARRIAGE_LICENSES"].sum())

    meta = res_meta("marriage-licence-statistics", "61cb68b6-2085-4d7f-a044-7da8ea935b18", "Ask the Data")
    meta.update({
        "row_count": int(len(df)),
        "min_date": str(df["TIME_PERIOD"].min()),
        "max_date": str(df["TIME_PERIOD"].max()),
        "by_year": by_year_dict,
        "by_civic_centre_2025_2026": by_centre_recent,
        "monthly_avg_excluding_2020_2021": monthly_avg,
        "peak_month_all_time": {"period": str(peak_month), "licences": int(monthly_totals[peak_month])},
        "lowest_month_all_time": {"period": str(low_month), "licences": int(monthly_totals[low_month])},
        "ytd_2026_vs_2025_same_months": {
            "months_count": len(months_26),
            "ytd_2026": ytd_26,
            "ytd_2025_same_months": ytd_25_same,
            "pct_change": round(100.0 * (ytd_26 - ytd_25_same) / max(ytd_25_same, 1), 1),
        },
        "data_traps": [
            "Counts marriage LICENCES ISSUED by Toronto civic centres (TO=City Hall, NY=North York, SC=Scarborough, ET=Etobicoke), not ceremonies performed — licences are valid 90 days anywhere in Ontario.",
            "Civic centre codes ('TO', 'NY', 'SC', 'ET') reflect where couples picked up the licence, not where they live or marry; City Hall ('TO') dominates because of appointment capacity and downtown location.",
            "2020–2021 show severe COVID-19 closure troughs (e.g., April 2020) followed by a 2022–2023 backlog boom; seasonal averages must exclude 2020–2021.",
        ],
    })
    print(f"[Marriages] rows={len(df):,}, {meta['min_date']}..{meta['max_date']}, 2025={by_year_dict.get('2025')}, 2026 YTD={ytd_26}")
    return meta


def main() -> None:
    results = [
        analyze_licensed_pets(),
        analyze_pet_names(),
        analyze_street_trees(),
        analyze_beaches(),
        analyze_marriages(),
    ]
    out = PARTIAL_DIR / "neighbourhood.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} neighbourhood analyses to {out}")


if __name__ == "__main__":
    main()
