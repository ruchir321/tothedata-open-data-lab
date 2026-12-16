"""Row-level analysis of 5 Transit & Mobility datasets from Toronto Open Data."""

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


def res_meta(slug: str, res_id: str) -> dict:
    pkg = SCAN[slug]
    res = next(r for r in pkg["resources"] if r["id"] == res_id)
    return {
        "slug": slug,
        "title": pkg["title"],
        "pillar": "Getting Around",
        "resource_id": res_id,
        "resource_name": res["name"],
        "last_modified": res["last_modified"],
        "package_last_refreshed": pkg["last_refreshed"],
    }


def load_code_map(path: Path) -> dict[str, str]:
    df = pd.read_csv(path)
    cols = {c.lower().strip(): c for c in df.columns}
    code_col = cols.get("code") or df.columns[1]
    desc_col = cols.get("description") or df.columns[2]
    return dict(zip(df[code_col].astype(str).str.strip(), df[desc_col].astype(str).str.strip()))


def analyze_ttc_mode(slug: str, res_id: str, csv_name: str, code_csv: str, mode_label: str) -> dict:
    df = pd.read_csv(RAW_DIR / csv_name, low_memory=False)
    code_map = load_code_map(RAW_DIR / code_csv)

    df["Date_dt"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Min Delay"] = pd.to_numeric(df["Min Delay"], errors="coerce").fillna(0)
    df["Min Gap"] = pd.to_numeric(df["Min Gap"], errors="coerce").fillna(0)
    df["Hour"] = df["Time"].astype(str).str.slice(0, 2)
    df["Code_Clean"] = df["Code"].astype(str).str.strip()
    df["Code_Desc"] = df["Code_Clean"].map(code_map).fillna(df["Code_Clean"])

    total_rows = int(len(df))
    zero_delay_rows = int((df["Min Delay"] == 0).sum())
    nonzero = df[df["Min Delay"] > 0]
    total_delay_mins = int(nonzero["Min Delay"].sum())

    # Split 2025 vs 2026
    df["Year"] = df["Date_dt"].dt.year
    by_year = df.groupby("Year").agg(
        incidents=("Min Delay", "size"),
        nonzero_incidents=("Min Delay", lambda s: int((s > 0).sum())),
        total_delay_mins=("Min Delay", "sum"),
    ).to_dict(orient="index")
    by_year = {str(int(k)): {kk: int(vv) for kk, vv in v.items()} for k, v in by_year.items() if pd.notna(k)}

    # Top lines/routes by total delay mins & incident count
    top_lines_mins = (
        nonzero.groupby("Line")["Min Delay"]
        .agg(["count", "sum", "mean"])
        .sort_values("sum", ascending=False)
        .head(8)
    )
    top_lines = [
        {"line": str(idx), "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"]), "avg_delay_mins": round(float(r["mean"]), 1)}
        for idx, r in top_lines_mins.iterrows()
    ]

    # Top causes (code descriptions)
    top_causes_df = (
        nonzero.groupby(["Code_Clean", "Code_Desc"])["Min Delay"]
        .agg(["count", "sum", "mean"])
        .sort_values("count", ascending=False)
        .head(10)
    )
    top_causes = [
        {"code": idx[0], "description": idx[1], "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"]), "avg_delay_mins": round(float(r["mean"]), 1)}
        for idx, r in top_causes_df.iterrows()
    ]

    # Top stations/locations (nonzero)
    top_stations_df = (
        nonzero.groupby("Station")["Min Delay"]
        .agg(["count", "sum"])
        .sort_values("count", ascending=False)
        .head(8)
    )
    top_stations = [
        {"station": str(idx), "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"])}
        for idx, r in top_stations_df.iterrows()
    ]

    # Hour of day
    by_hour = nonzero.groupby("Hour")["Min Delay"].agg(["count", "sum"]).sort_values("count", ascending=False).head(5)
    peak_hours = [{"hour": str(idx), "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"])} for idx, r in by_hour.iterrows()]

    # Day of week
    by_day = nonzero.groupby("Day")["Min Delay"].agg(["count", "sum"]).sort_values("count", ascending=False)
    by_day_list = [{"day": str(idx), "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"])} for idx, r in by_day.iterrows()]

    # Worst single days
    worst_days = nonzero.groupby(nonzero["Date_dt"].dt.strftime("%Y-%m-%d"))["Min Delay"].agg(["count", "sum"]).sort_values("sum", ascending=False).head(5)
    worst_days_list = [{"date": str(idx), "nonzero_incidents": int(r["count"]), "total_delay_mins": int(r["sum"])} for idx, r in worst_days.iterrows()]

    # Extreme outliers
    max_delay_row = nonzero.sort_values("Min Delay", ascending=False).iloc[0]
    outlier_over_180 = int((nonzero["Min Delay"] >= 180).sum())
    unmapped_codes = int((~df["Code_Clean"].isin(code_map)).sum())

    meta = res_meta(slug, res_id)
    meta.update({
        "row_count": total_rows,
        "nonzero_delay_rows": int(len(nonzero)),
        "zero_delay_rows": zero_delay_rows,
        "zero_delay_pct": round(100.0 * zero_delay_rows / total_rows, 1),
        "min_date": str(df["Date_dt"].min().date()),
        "max_date": str(df["Date_dt"].max().date()),
        "total_delay_minutes": total_delay_mins,
        "total_delay_days": round(total_delay_mins / 1440.0, 1),
        "by_year": by_year,
        "top_lines": top_lines,
        "top_causes": top_causes,
        "top_stations": top_stations,
        "peak_hours": peak_hours,
        "by_day": by_day_list,
        "worst_days": worst_days_list,
        "max_single_delay": {
            "date": str(max_delay_row["Date"]),
            "line": str(max_delay_row["Line"]),
            "station": str(max_delay_row["Station"]),
            "code": str(max_delay_row["Code_Clean"]),
            "desc": str(max_delay_row["Code_Desc"]),
            "min_delay": int(max_delay_row["Min Delay"]),
        },
        "data_traps": [
            f"{zero_delay_rows:,} of {total_rows:,} rows ({round(100.0*zero_delay_rows/total_rows,1)}%) have Min Delay = 0 (logged incidents with no recorded service gap); counting raw rows inflates delay counts dramatically.",
            f"Station/location strings are free-text and unnormalized (e.g., mixed casing, 'STN' vs 'STATION', 'YU' line-wide entries) — top station counts must note string fragmentation.",
            f"{outlier_over_180:,} incidents have Min Delay >= 180 minutes (max {int(max_delay_row['Min Delay'])} mins), which heavily skew mean delay; median is {float(nonzero['Min Delay'].median()):.1f} mins.",
            f"Unmapped delay codes in code lookup table: {unmapped_codes:,} rows. Partial-year 2026 coverage ends {str(df['Date_dt'].max().date())}.",
        ],
    })
    print(f"[{mode_label}] rows={total_rows:,} (nonzero={len(nonzero):,}), {meta['min_date']}..{meta['max_date']}, total_delay={meta['total_delay_days']} days")
    return meta


def analyze_bikeshare() -> dict:
    zpath = RAW_DIR / "bikeshare_2026.zip"
    with zipfile.ZipFile(zpath) as zf:
        csv_name = [n for n in zf.namelist() if n.endswith(".csv")][0]
        with zf.open(csv_name) as f:
            # Read in chunks to keep memory super fast and clean
            total_rows = 0
            min_dt = None
            max_dt = None
            dur_sum = 0
            dur_over_1h = 0
            dur_under_60s = 0
            zero_dur = 0
            missing_end = 0
            round_trips = 0
            user_counts = {}
            model_counts = {}
            month_counts = {}
            hour_counts = {}
            dow_counts = {}
            start_station_counts = {}
            pair_counts = {}
            day_counts = {}

            usecols = [
                "Trip_Duration", "Start_Station_Id", "Start_Time", "Start_Station_Name",
                "End_Station_Id", "End_Station_Name", "User_Type", "Bike_Model",
            ]
            for chunk in pd.read_csv(f, usecols=usecols, chunksize=500_000, low_memory=False):
                total_rows += len(chunk)
                st = pd.to_datetime(chunk["Start_Time"], errors="coerce")
                cmin, cmax = st.min(), st.max()
                if pd.notna(cmin) and (min_dt is None or cmin < min_dt):
                    min_dt = cmin
                if pd.notna(cmax) and (max_dt is None or cmax > max_dt):
                    max_dt = cmax

                dur = pd.to_numeric(chunk["Trip_Duration"], errors="coerce").fillna(0)
                dur_sum += int(dur.sum())
                dur_over_1h += int((dur > 3600).sum())
                dur_under_60s += int((dur < 60).sum())
                zero_dur += int((dur <= 0).sum())
                missing_end += int(chunk["End_Station_Name"].isna().sum())
                round_trips += int((chunk["Start_Station_Name"] == chunk["End_Station_Name"]).sum())

                for k, v in chunk["User_Type"].fillna("UNKNOWN").value_counts().items():
                    user_counts[k] = user_counts.get(k, 0) + int(v)
                for k, v in chunk["Bike_Model"].fillna("UNKNOWN").value_counts().items():
                    model_counts[k] = model_counts.get(k, 0) + int(v)
                for k, v in st.dt.strftime("%Y-%m").value_counts().items():
                    month_counts[k] = month_counts.get(k, 0) + int(v)
                for k, v in st.dt.hour.value_counts().items():
                    hour_counts[int(k)] = hour_counts.get(int(k), 0) + int(v)
                for k, v in st.dt.day_name().value_counts().items():
                    dow_counts[k] = dow_counts.get(k, 0) + int(v)
                for k, v in st.dt.strftime("%Y-%m-%d").value_counts().items():
                    day_counts[k] = day_counts.get(k, 0) + int(v)
                for k, v in chunk["Start_Station_Name"].dropna().value_counts().items():
                    start_station_counts[k] = start_station_counts.get(k, 0) + int(v)
                pairs = (
                    chunk["Start_Station_Name"].fillna("") + " -> " + chunk["End_Station_Name"].fillna("")
                )
                valid_pairs = pairs[chunk["Start_Station_Name"].notna() & chunk["End_Station_Name"].notna()]
                for k, v in valid_pairs.value_counts().head(50).items():
                    pair_counts[k] = pair_counts.get(k, 0) + int(v)

    top_stations = sorted(start_station_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    top_pairs = sorted(pair_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    top_days = sorted(day_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    lowest_days = sorted(day_counts.items(), key=lambda x: x[1])[:5]
    top_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)[:6]

    meta = res_meta("bike-share-toronto-ridership-data", "6124836d-a7ce-4f95-82ea-105fecaecd1a")
    meta.update({
        "row_count": total_rows,
        "min_date": str(min_dt),
        "max_date": str(max_dt),
        "avg_trip_duration_mins": round((dur_sum / total_rows) / 60.0, 2),
        "total_ride_years": round(dur_sum / (3600 * 24 * 365.25), 1),
        "user_types": user_counts,
        "bike_models": model_counts,
        "monthly_trips": dict(sorted(month_counts.items())),
        "day_of_week_trips": dow_counts,
        "peak_hours": [{"hour": h, "trips": c} for h, c in top_hours],
        "top_start_stations": [{"station": s, "trips": c} for s, c in top_stations],
        "top_routes": [{"route": r, "trips": c} for r, c in top_pairs],
        "busiest_days": [{"date": d, "trips": c} for d, c in top_days],
        "quietest_days": [{"date": d, "trips": c} for d, c in lowest_days],
        "round_trip_count": round_trips,
        "round_trip_pct": round(100.0 * round_trips / total_rows, 2),
        "trips_under_60s": dur_under_60s,
        "trips_over_1h": dur_over_1h,
        "missing_end_station": missing_end,
        "data_traps": [
            f"{dur_under_60s:,} trips ({round(100.0*dur_under_60s/total_rows,2)}%) lasted under 60 seconds (often faulty-bike re-docks or false starts), and {zero_dur:,} have <=0s duration.",
            f"{missing_end:,} trips ({round(100.0*missing_end/total_rows,2)}%) have a missing End_Station_Name (unclosed or system-rebalanced trips).",
            f"{round_trips:,} trips ({round(100.0*round_trips/total_rows,2)}%) start and end at the exact same station (especially waterfront leisure loops), which can dominate naive top-route lists unless filtered.",
            f"2026 file covers {str(min_dt)[:10]} through {str(max_dt)[:10]} (partial year; do not extrapolate December).",
        ],
    })
    print(f"[BikeShare 2026] rows={total_rows:,}, {str(min_dt)[:10]}..{str(max_dt)[:10]}, models={model_counts}")
    return meta


def analyze_ferry() -> dict:
    df = pd.read_csv(RAW_DIR / "ferry_tickets.csv", low_memory=False)
    df["ts"] = pd.to_datetime(df["Timestamp"], errors="coerce")
    df["Year"] = df["ts"].dt.year
    df["Month"] = df["ts"].dt.month
    df["Hour"] = df["ts"].dt.hour
    df["Date"] = df["ts"].dt.strftime("%Y-%m-%d")
    df["Redemption Count"] = pd.to_numeric(df["Redemption Count"], errors="coerce").fillna(0)
    df["Sales Count"] = pd.to_numeric(df["Sales Count"], errors="coerce").fillna(0)

    by_year = df.groupby("Year").agg(
        rows=("Redemption Count", "size"),
        redemptions=("Redemption Count", "sum"),
        sales=("Sales Count", "sum"),
    )
    by_year_dict = {
        str(int(y)): {"rows": int(r["rows"]), "redemptions": int(r["redemptions"]), "sales": int(r["sales"])}
        for y, r in by_year.iterrows() if pd.notna(y)
    }

    # 2025 full year & 2026 YTD
    df26 = df[df["Year"] == 2026]
    df25 = df[df["Year"] == 2025]
    by_month_26 = df26.groupby("Month")["Redemption Count"].sum().to_dict()
    by_month_26 = {int(k): int(v) for k, v in by_month_26.items()}

    # Busiest single days in 2025-2026
    recent = df[df["Year"] >= 2025]
    top_days = recent.groupby("Date")[["Redemption Count", "Sales Count"]].sum().sort_values("Redemption Count", ascending=False).head(8)
    top_days_list = [{"date": str(d), "redemptions": int(r["Redemption Count"]), "sales": int(r["Sales Count"])} for d, r in top_days.iterrows()]

    # Busiest 15-min interval ever in 2025-2026
    top_slot = recent.sort_values("Redemption Count", ascending=False).iloc[0]

    # Summer vs Winter ratio (2025 full year)
    summer_25 = int(df25[df25["Month"].isin([6, 7, 8])]["Redemption Count"].sum())
    winter_25 = int(df25[df25["Month"].isin([12, 1, 2])]["Redemption Count"].sum())

    # Peak boarding hours in 2026
    peak_hours_26 = df26.groupby("Hour")["Redemption Count"].sum().sort_values(ascending=False).head(6)
    peak_hours_list = [{"hour": int(h), "redemptions": int(v)} for h, v in peak_hours_26.items()]

    # Sales vs Redemptions gap (pre-purchased online tickets vs gate)
    tot_red_25 = int(df25["Redemption Count"].sum())
    tot_sal_25 = int(df25["Sales Count"].sum())

    meta = res_meta("toronto-island-ferry-ticket-counts", "6c8e7ce0-1961-4c11-ba89-9db5deda88c0")
    meta.update({
        "row_count": int(len(df)),
        "min_date": str(df["ts"].min()),
        "max_date": str(df["ts"].max()),
        "by_year": by_year_dict,
        "monthly_redemptions_2026": by_month_26,
        "summer_2025_redemptions": summer_25,
        "winter_2025_redemptions": winter_25,
        "summer_to_winter_ratio_2025": round(summer_25 / max(winter_25, 1), 1),
        "top_days_2025_2026": top_days_list,
        "busiest_15min_slot_2025_2026": {
            "timestamp": str(top_slot["Timestamp"]),
            "redemptions": int(top_slot["Redemption Count"]),
            "sales": int(top_slot["Sales Count"]),
        },
        "peak_hours_2026": peak_hours_list,
        "sales_vs_redemptions_2025": {"sales": tot_sal_25, "redemptions": tot_red_25, "diff": tot_sal_25 - tot_red_25},
        "data_traps": [
            "Counts are 15-minute intervals of ticket SALES and REDEMPTIONS (boarding scans), not distinct round-trip passengers; Island residents/passholders and free-entry kids under 2 are not captured in ticket sales.",
            "Sales Count != Redemption Count on any given day because online tickets can be bought days/weeks ahead (or unused/refunded) — use Redemption Count for actual crowd volume.",
            f"Historical coverage goes back to {str(df['ts'].min())[:10]}, so always filter by year rather than summing the whole table.",
        ],
    })
    print(f"[Ferry] rows={len(df):,}, {str(df['ts'].min())[:10]}..{str(df['ts'].max())[:10]}, 2025 red={tot_red_25:,}, 2026 YTD red={int(df26['Redemption Count'].sum()):,}")
    return meta


def main() -> None:
    results = [
        analyze_ttc_mode("ttc-subway-delay-data", "0b6e5c52-e993-46d6-8d74-8602ee224457", "ttc_subway_delays_since_2025.csv", "ttc_subway_code_descriptions.csv", "TTC Subway"),
        analyze_ttc_mode("ttc-streetcar-delay-data", "cf2fdd12-6f0e-4644-aae7-0bbfc31df031", "ttc_streetcar_delays_since_2025.csv", "ttc_streetcar_code_descriptions.csv", "TTC Streetcar"),
        analyze_ttc_mode("ttc-bus-delay-data", "b5725365-9252-4bfe-b6f4-cda7ddf74341", "ttc_bus_delays_since_2025.csv", "ttc_bus_code_descriptions.csv", "TTC Bus"),
        analyze_bikeshare(),
        analyze_ferry(),
    ]
    out = PARTIAL_DIR / "transit.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} transit analyses to {out}")


if __name__ == "__main__":
    main()
