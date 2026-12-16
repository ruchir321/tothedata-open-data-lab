"""Row-level analysis of Housing & Built Environment (3 datasets) + 2025 Parking Tickets (1 dataset)."""

from __future__ import annotations

import json
from pathlib import Path
import zipfile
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


def analyze_str() -> dict:
    df = pd.read_csv(RAW_DIR / "short_term_rentals.csv", low_memory=False)
    total = int(len(df))
    df["ward_name"] = df["ward_name"].fillna("MISSING").astype(str).str.strip()
    df["property_type"] = df["property_type"].fillna("MISSING").astype(str).str.strip()
    df["postal_code"] = df["postal_code"].fillna("MISSING").astype(str).str.strip().str.upper()
    df["address_clean"] = df["address"].fillna("").astype(str).str.strip().str.upper()

    # Registration year encoded in operator_registration_number (e.g. STR-2201-XXXXXX -> 2022-01)
    df["reg_yymm"] = df["operator_registration_number"].astype(str).str.extract(r"STR-(\d{4})-")[0]
    df["reg_year"] = "20" + df["reg_yymm"].str.slice(0, 2)
    by_reg_year = {str(k): int(v) for k, v in df["reg_year"].value_counts().sort_index().items() if str(k).isdigit()}

    by_ward = [
        {"ward": k, "registrations": int(v), "pct": round(100.0 * v / total, 1)}
        for k, v in df["ward_name"].value_counts().head(10).items()
    ]
    bottom_wards = [
        {"ward": k, "registrations": int(v), "pct": round(100.0 * v / total, 1)}
        for k, v in df["ward_name"].value_counts().tail(5).items()
    ]
    by_prop = [
        {"property_type": k, "count": int(v), "pct": round(100.0 * v / total, 1)}
        for k, v in df["property_type"].value_counts().items()
    ]
    by_fsa = [
        {"fsa": k, "count": int(v), "pct": round(100.0 * v / total, 1)}
        for k, v in df["postal_code"].value_counts().head(10).items()
    ]

    # Top single condo buildings (same address!)
    top_buildings = [
        {"address": k, "registered_units": int(v)}
        for k, v in df[df["address_clean"] != ""]["address_clean"].value_counts().head(10).items()
    ]

    # Downtown concentration (top 3 wards share)
    top3_sum = sum(x["registrations"] for x in by_ward[:3])
    missing_ward = int((df["ward_name"] == "MISSING").sum())
    dup_reg = int(df["operator_registration_number"].duplicated().sum())

    meta = res_meta("short-term-rentals-registration", "9c235257-b09f-441e-bcad-1495607f9a82", "Your Block")
    meta.update({
        "row_count": total,
        "min_date": "Active registry snapshot (2026-12-11)",
        "max_date": "2026-12-11",
        "by_registration_year_prefix": by_reg_year,
        "top_wards": by_ward,
        "bottom_wards": bottom_wards,
        "top3_wards_share_pct": round(100.0 * top3_sum / total, 1),
        "by_property_type": by_prop,
        "top_fsas": by_fsa,
        "top_single_addresses": top_buildings,
        "data_traps": [
            "Only REGISTERED short-term rentals appear — unregistered/illegal listings on Airbnb/Vrbo are absent, so this is the legal floor, not total STR supply.",
            f"Current snapshot only (no listing-level nightly price, occupancy, or revenue); registration year can only be inferred from the STR-YYMM prefix. Duplicate reg numbers: {dup_reg}, missing wards: {missing_ward}.",
            "Multiple rows at the same street address (condo towers) represent individual principal-residence units registered by different hosts, not necessarily one commercial operator.",
        ],
    })
    print(f"[STR] rows={total:,}, #1 ward={by_ward[0]['ward']} ({by_ward[0]['registrations']:,}, {by_ward[0]['pct']}%), #1 bldg={top_buildings[0]}")
    return meta


def analyze_building_permits() -> dict:
    df = pd.read_csv(RAW_DIR / "building_permits_active.csv", low_memory=False)
    total = int(len(df))
    df["app_dt"] = pd.to_datetime(df["APPLICATION_DATE"], errors="coerce")
    df["iss_dt"] = pd.to_datetime(df["ISSUED_DATE"], errors="coerce")
    df["cost"] = pd.to_numeric(df["EST_CONST_COST"].astype(str).str.replace(r"[^0-9.-]", "", regex=True), errors="coerce")
    df["units_created"] = pd.to_numeric(df["DWELLING_UNITS_CREATED"], errors="coerce").fillna(0)
    df["units_lost"] = pd.to_numeric(df["DWELLING_UNITS_LOST"], errors="coerce").fillna(0)

    by_status = {str(k): int(v) for k, v in df["STATUS"].fillna("MISSING").value_counts().head(10).items()}
    by_type = [{"permit_type": str(k), "count": int(v)} for k, v in df["PERMIT_TYPE"].fillna("MISSING").value_counts().head(10).items()]
    by_work = [{"work": str(k), "count": int(v)} for k, v in df["WORK"].fillna("MISSING").value_counts().head(10).items()]
    by_struct = [{"structure": str(k), "count": int(v)} for k, v in df["STRUCTURE_TYPE"].fillna("MISSING").value_counts().head(8).items()]

    # Active permit age (how old are still-active permits?)
    df["app_year"] = df["app_dt"].dt.year
    pre_2015 = int((df["app_year"] < 2015).sum())
    pre_2020 = int((df["app_year"] < 2020).sum())
    oldest_row = df[df["app_dt"].notna()].sort_values("app_dt").iloc[0]

    # Wait time (application to issuance) for permits issued in 2025-2026
    issued_recent = df[(df["iss_dt"] >= "2025-01-01") & (df["app_dt"].notna())].copy()
    issued_recent["wait_days"] = (issued_recent["iss_dt"] - issued_recent["app_dt"]).dt.days
    valid_wait = issued_recent[(issued_recent["wait_days"] >= 0) & (issued_recent["wait_days"] <= 3650)]

    # Top FSAs by active permits
    top_fsas = [{"fsa": str(k), "count": int(v)} for k, v in df["POSTAL"].fillna("MISSING").astype(str).str.strip().value_counts().head(10).items()]

    # Dwelling units & cost (beware multi-permit double counting per project!)
    # Deduplicate by first 9 chars of PERMIT_NUM (project stem) for unit counts
    df["proj_stem"] = df["PERMIT_NUM"].astype(str).str.slice(0, 9)
    total_units_raw = int(df["units_created"].sum())
    total_units_dedup = int(df.groupby("proj_stem")["units_created"].max().sum())
    total_lost_dedup = int(df.groupby("proj_stem")["units_lost"].max().sum())
    do_not_disclose_cost = int(df["EST_CONST_COST"].astype(str).str.contains("DO NOT|DISCLOSE", case=False, na=False).sum())
    valid_cost_sum_b = round(float(df["cost"].dropna().sum()) / 1e9, 2)

    meta = res_meta("building-permits-active-permits", "dfce3b7b-4f17-4a9d-9155-5e390a5ffa97", "Your Block")
    meta.update({
        "row_count": total,
        "min_date": str(df["app_dt"].min().date()),
        "max_date": str(df["app_dt"].max().date()),
        "status_breakdown": by_status,
        "top_permit_types": by_type,
        "top_work_types": by_work,
        "top_structure_types": by_struct,
        "top_fsas": top_fsas,
        "active_permits_applied_before_2020": pre_2020,
        "active_permits_applied_before_2015": pre_2015,
        "oldest_active_permit": {
            "permit_num": str(oldest_row["PERMIT_NUM"]),
            "app_date": str(oldest_row["app_dt"].date()),
            "type": str(oldest_row["PERMIT_TYPE"]),
            "work": str(oldest_row["WORK"]),
            "status": str(oldest_row["STATUS"]),
        },
        "issued_2025_2026_wait_days": {
            "count": int(len(valid_wait)),
            "median_days": round(float(valid_wait["wait_days"].median()), 1),
            "p90_days": round(float(valid_wait["wait_days"].quantile(0.9)), 1),
            "mean_days": round(float(valid_wait["wait_days"].mean()), 1),
        },
        "dwelling_units_created_raw_sum": total_units_raw,
        "dwelling_units_created_project_dedup": total_units_dedup,
        "dwelling_units_lost_project_dedup": total_lost_dedup,
        "est_const_cost_sum_billions": valid_cost_sum_b,
        "do_not_disclose_cost_rows": do_not_disclose_cost,
        "data_traps": [
            f"A single building project spawns multiple permit rows (PLB, DRN, HVAC, BLD, etc.): raw sum of DWELLING_UNITS_CREATED is {total_units_raw:,}, vs project-deduplicated max of {total_units_dedup:,} — naive summing massively double-counts housing supply!",
            f"{pre_2020:,} 'active' permits were applied for BEFORE 2020 ({pre_2015:,} before 2015, oldest {str(oldest_row['app_dt'].date())}) — zombie permits that were never formally closed inflate the active backlog.",
            f"{do_not_disclose_cost:,} rows have 'DO NOT UPDATE OR DELETE' / redacted or non-numeric EST_CONST_COST values.",
            "This file is ACTIVE permits only (in-flight or unclosed); completed/cleared permits live in a separate dataset.",
        ],
    })
    print(f"[Building Permits] rows={total:,}, app={meta['min_date']}..{meta['max_date']}, pre2020={pre_2020:,}, median_wait={meta['issued_2025_2026_wait_days']['median_days']}d")
    return meta


def analyze_rentsafe() -> dict:
    df = pd.read_csv(RAW_DIR / "apartment_evaluations_2023_current.csv", low_memory=False)
    total = int(len(df))
    df["score"] = pd.to_numeric(df["CURRENT BUILDING EVAL SCORE"], errors="coerce")
    df["units"] = pd.to_numeric(df["CONFIRMED UNITS"], errors="coerce")
    df["storeys"] = pd.to_numeric(df["CONFIRMED STOREYS"], errors="coerce")
    df["year_built"] = pd.to_numeric(df["YEAR BUILT"], errors="coerce")
    df["eval_dt"] = pd.to_datetime(df["EVALUATION COMPLETED ON"], errors="coerce")

    valid_score = df[df["score"].notna()]
    by_prop_type = valid_score.groupby("PROPERTY TYPE").agg(
        buildings=("score", "size"),
        units=("units", "sum"),
        mean_score=("score", "mean"),
        median_score=("score", "median"),
        below_60=("score", lambda s: int((s < 60).sum())),
        above_90=("score", lambda s: int((s >= 90).sum())),
    )
    prop_summary = {
        str(k): {
            "buildings": int(r["buildings"]),
            "units": int(r["units"]),
            "mean_score": round(float(r["mean_score"]), 1),
            "median_score": round(float(r["median_score"]), 1),
            "below_60": int(r["below_60"]),
            "above_90": int(r["above_90"]),
        }
        for k, r in by_prop_type.iterrows()
    }

    # Score buckets
    buckets = {
        "under_50_audit_zone": int((valid_score["score"] < 50).sum()),
        "50_to_69": int(((valid_score["score"] >= 50) & (valid_score["score"] < 70)).sum()),
        "70_to_84": int(((valid_score["score"] >= 70) & (valid_score["score"] < 85)).sum()),
        "85_to_100": int((valid_score["score"] >= 85).sum()),
    }

    # Ward rankings (mean score, min 30 buildings)
    ward_stats = valid_score.groupby("WARDNAME").agg(
        buildings=("score", "size"),
        mean_score=("score", "mean"),
        units=("units", "sum"),
    )
    ward_stats = ward_stats[ward_stats["buildings"] >= 30]
    best_wards = [
        {"ward": k, "buildings": int(r["buildings"]), "mean_score": round(float(r["mean_score"]), 1)}
        for k, r in ward_stats.sort_values("mean_score", ascending=False).head(5).iterrows()
    ]
    worst_wards = [
        {"ward": k, "buildings": int(r["buildings"]), "mean_score": round(float(r["mean_score"]), 1)}
        for k, r in ward_stats.sort_values("mean_score", ascending=True).head(5).iterrows()
    ]

    # Lowest-scoring specific inspection categories across all buildings (cols 16..65)
    cat_cols = [
        "EXTERIOR GROUNDS", "BUILDING EXTERIOR", "BALCONY GUARDS", "WINDOWS", "INTERCOM",
        "LOBBY - WALLS AND CEILING", "LAUNDRY ROOM", "GARBAGE/COMPACTOR ROOM",
        "ELEVATOR MAINTENANCE", "INT. HALLWAY - WALLS / CEILING", "STAIRWELL - WALLS AND CEILING",
        "GRAFFITI", "BUILDING CLEANLINESS", "COMMON AREA PESTS", "PEST CONTROL LOG",
        "STATE OF GOOD REPAIR PLAN", "TENANT SERVICE REQUEST LOG",
    ]
    cat_avgs = []
    for c in cat_cols:
        if c in df.columns:
            vals = pd.to_numeric(df[c], errors="coerce").dropna()
            if len(vals) > 100:
                cat_avgs.append({"category": c, "avg_score": round(float(vals.mean()), 2), "scale_max": int(vals.max()), "rated_buildings": int(len(vals))})
    cat_avgs.sort(key=lambda x: x["avg_score"])

    # Building age vs score
    decades = valid_score[(valid_score["year_built"] >= 1900) & (valid_score["year_built"] <= 2026)].copy()
    decades["decade"] = (decades["year_built"] // 10 * 10).astype(int)
    by_decade = [
        {"decade": f"{d}s", "buildings": int(len(g)), "mean_score": round(float(g["score"].mean()), 1)}
        for d, g in decades.groupby("decade") if len(g) >= 20
    ]

    dup_rsn = int(df["RSN"].duplicated().sum())
    missing_score = int(df["score"].isna().sum())

    meta = res_meta("apartment-building-evaluation", "7fa98ab2-7412-43cd-9270-cb44dd75b573", "Your Block")
    meta.update({
        "row_count": total,
        "unique_buildings_rsn": int(df["RSN"].nunique()),
        "total_confirmed_units": int(df["units"].sum()),
        "min_date": str(df["eval_dt"].min().date()),
        "max_date": str(df["eval_dt"].max().date()),
        "overall_mean_score": round(float(valid_score["score"].mean()), 1),
        "overall_median_score": round(float(valid_score["score"].median()), 1),
        "score_buckets": buckets,
        "by_property_type": prop_summary,
        "highest_scoring_wards": best_wards,
        "lowest_scoring_wards": worst_wards,
        "lowest_rated_inspection_categories": cat_avgs[:6],
        "highest_rated_inspection_categories": cat_avgs[-4:],
        "by_construction_decade": by_decade,
        "data_traps": [
            "RentSafeTO ONLY covers purpose-built rental buildings with 3+ storeys and 10+ units — condo rentals, duplexes, and basement apartments are completely excluded.",
            "Scores reflect common-area and paperwork compliance (logs, lobby, stairwells), NOT inside-unit issues like heating, plumbing, or unit-level pests.",
            f"Multiple evaluation cycles can appear per building: {total:,} rows vs {int(df['RSN'].nunique()):,} unique RSNs ({dup_rsn:,} repeat evaluations); {missing_score:,} rows have null scores.",
            "Scores are heavily right-skewed (median around 80+), so a '75' is actually below average, not a solid B.",
        ],
    })
    print(f"[RentSafeTO] rows={total:,}, unique_rsn={df['RSN'].nunique():,}, mean={meta['overall_mean_score']}, median={meta['overall_median_score']}")
    return meta


def analyze_parking_tickets() -> dict:
    zpath = RAW_DIR / "parking_tickets_2025.zip"
    with zipfile.ZipFile(zpath) as zf:
        csv_name = [n for n in zf.namelist() if n.endswith(".csv")][0]
        with zf.open(csv_name) as f:
            total_rows = 0
            fine_sum = 0
            min_date = None
            max_date = None
            infraction_counts = {}
            infraction_fines = {}
            month_counts = {}
            hour_counts = {}
            loc_counts = {}
            prov_counts = {}
            zero_fine = 0
            bad_time = 0

            usecols = [
                "DATE_OF_INFRACTION", "INFRACTION_CODE", "INFRACTION_DESCRIPTION",
                "SET_FINE_AMOUNT", "TIME_OF_INFRACTION", "LOCATION2", "PROVINCE",
            ]
            for chunk in pd.read_csv(f, usecols=usecols, chunksize=500_000, low_memory=False, encoding="latin-1"):
                total_rows += len(chunk)
                d_str = chunk["DATE_OF_INFRACTION"].astype(str).str.slice(0, 8)
                cmin, cmax = d_str.min(), d_str.max()
                if min_date is None or cmin < min_date:
                    min_date = cmin
                if max_date is None or cmax > max_date:
                    max_date = cmax

                fines = pd.to_numeric(chunk["SET_FINE_AMOUNT"], errors="coerce").fillna(0)
                fine_sum += int(fines.sum())
                zero_fine += int((fines == 0).sum())

                for k, v in chunk["INFRACTION_DESCRIPTION"].fillna("UNKNOWN").value_counts().items():
                    infraction_counts[k] = infraction_counts.get(k, 0) + int(v)
                for k, v in chunk.groupby("INFRACTION_DESCRIPTION")["SET_FINE_AMOUNT"].sum().items():
                    infraction_fines[str(k)] = infraction_fines.get(str(k), 0) + int(v)
                for k, v in d_str.str.slice(0, 6).value_counts().items():
                    month_counts[k] = month_counts.get(k, 0) + int(v)

                t_str = chunk["TIME_OF_INFRACTION"].fillna("").astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(4)
                hrs = t_str.str.slice(0, 2)
                valid_hrs = hrs[hrs.isin([f"{i:02d}" for i in range(24)])]
                bad_time += int(len(hrs) - len(valid_hrs))
                for k, v in valid_hrs.value_counts().items():
                    hour_counts[k] = hour_counts.get(k, 0) + int(v)

                for k, v in chunk["LOCATION2"].fillna("").astype(str).str.strip().value_counts().head(100).items():
                    if k:
                        loc_counts[k] = loc_counts.get(k, 0) + int(v)
                for k, v in chunk["PROVINCE"].fillna("MISSING").astype(str).str.strip().value_counts().items():
                    prov_counts[k] = prov_counts.get(k, 0) + int(v)

    top_infractions = [
        {"description": k, "tickets": v, "total_fines_cad": infraction_fines.get(k, 0), "pct": round(100.0 * v / total_rows, 1)}
        for k, v in sorted(infraction_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_fines_by_type = [
        {"description": k, "total_fines_cad": v, "tickets": infraction_counts.get(k, 0)}
        for k, v in sorted(infraction_fines.items(), key=lambda x: x[1], reverse=True)[:8]
    ]
    top_locations = [{"address": k, "tickets": v} for k, v in sorted(loc_counts.items(), key=lambda x: x[1], reverse=True)[:10]]
    top_hours = [{"hour": k, "tickets": v} for k, v in sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:8]]
    top_provs = [{"province": k, "tickets": v, "pct": round(100.0 * v / total_rows, 2)} for k, v in sorted(prov_counts.items(), key=lambda x: x[1], reverse=True)[:8]]

    meta = res_meta("parking-tickets", "0c4aa89c-ec26-45f7-86a1-eee89e9e3fb1", "Receipts")
    meta.update({
        "row_count": total_rows,
        "min_date": f"{min_date[:4]}-{min_date[4:6]}-{min_date[6:8]}",
        "max_date": f"{max_date[:4]}-{max_date[4:6]}-{max_date[6:8]}",
        "total_set_fines_cad": fine_sum,
        "avg_fine_cad": round(fine_sum / total_rows, 2),
        "tickets_per_day": round(total_rows / 365.0, 0),
        "fines_per_day_cad": round(fine_sum / 365.0, 0),
        "top_infractions_by_count": top_infractions,
        "top_infractions_by_total_fines": top_fines_by_type,
        "top_locations": top_locations,
        "peak_hours": top_hours,
        "monthly_tickets": dict(sorted(month_counts.items())),
        "top_provinces": top_provs,
        "data_traps": [
            "SET_FINE_AMOUNT is the ISSUED face value, NOT actual net revenue collected — disputed, cancelled, reduced, and unpaid tickets are not deducted here.",
            "Top single addresses (e.g., 2075 Bayview Ave = Sunnybrook Hospital, 4001 Leslie St = North York General, or large private-property campuses) often represent huge multi-lot properties tagged under one civic address, not a single curb spot.",
            f"CSV has a leading blank line before the header; {zero_fine:,} rows have $0 fine and {bad_time:,} rows have missing/invalid infraction time.",
            "Annual release cadence: 2025 is the latest complete year (2026 will publish in spring 2027).",
        ],
    })
    print(f"[Parking Tickets 2025] rows={total_rows:,}, total_fines=${fine_sum:,}, avg=${meta['avg_fine_cad']}, #1 loc={top_locations[0]}")
    return meta


def main() -> None:
    results = [
        analyze_str(),
        analyze_building_permits(),
        analyze_rentsafe(),
        analyze_parking_tickets(),
    ]
    out = PARTIAL_DIR / "housing_parking.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} housing/parking analyses to {out}")


if __name__ == "__main__":
    main()
