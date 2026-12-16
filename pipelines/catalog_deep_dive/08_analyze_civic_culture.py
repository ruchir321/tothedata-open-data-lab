"""Row-level analysis of 6 Civic Money, Influence & Culture datasets from Toronto Open Data."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = REPO_ROOT / "data" / "raw" / "catalog_deep_dive"
PARTIAL_DIR = REPO_ROOT / "data" / "partial" / "catalog_deep_dive"
PARTIAL_DIR.mkdir(parents=True, exist_ok=True)
SCAN = {p["name"]: p for p in json.loads((PARTIAL_DIR / "catalog_scan.json").read_text())["packages"]}


def res_meta(slug: str, res_id: str, pillar: str = "Receipts") -> dict:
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


def analyze_lobbyist_registry() -> dict:
    zpath = RAW_DIR / "lobbyist_registry.zip"
    sm_count = 0
    active_sm = 0
    closed_sm = 0
    comm_count = 0
    comm_2025 = 0
    comm_2026 = 0
    min_comm_date = None
    max_comm_date = None
    subject_counter = Counter()
    type_counter = Counter()
    prev_office_yes = 0
    prev_office_total = 0
    comm_method_counter = Counter()
    poh_counter = Counter()
    poh_2025_2026 = Counter()
    comm_by_year = Counter()
    org_counter_25_26 = Counter()

    with zipfile.ZipFile(zpath) as zf:
        for fname in ("lobbyactivity-active.xml", "lobbyactivity-closed.xml"):
            is_active = "active" in fname
            with zf.open(fname) as f:
                # Stream parse SM elements
                for event, elem in ET.iterparse(f, events=("end",)):
                    if elem.tag == "SM":
                        sm_count += 1
                        if is_active:
                            active_sm += 1
                        else:
                            closed_sm += 1

                        sm_type = (elem.findtext("Type") or "").strip()
                        if sm_type:
                            type_counter[sm_type] += 1

                        subj_raw = (elem.findtext("SubjectMatter") or "").strip()
                        for s in subj_raw.split(";"):
                            s = s.strip()
                            if s:
                                subject_counter[s] += 1

                        # Registrant previous public office holder
                        reg = elem.find("Registrant")
                        if reg is not None:
                            prev = (reg.findtext("PreviousPublicOfficeHolder") or "").strip().lower()
                            if prev:
                                prev_office_total += 1
                                if prev == "yes":
                                    prev_office_yes += 1

                        # Org/client name
                        org_name = ""
                        for tag in ("Client/Name", "Organization/Name", "Beneficiary/Name"):
                            val = elem.findtext(tag)
                            if val and val.strip():
                                org_name = val.strip()
                                break

                        # Communications inside SM
                        for comm in elem.findall(".//Communication"):
                            comm_count += 1
                            cdate = (comm.findtext("CommunicationDate") or "").strip()[:10]
                            if cdate and len(cdate) == 10 and cdate[:4].isdigit():
                                yr = int(cdate[:4])
                                comm_by_year[yr] += 1
                                if yr == 2025:
                                    comm_2025 += 1
                                elif yr == 2026:
                                    comm_2026 += 1
                                if min_comm_date is None or cdate < min_comm_date:
                                    min_comm_date = cdate
                                if max_comm_date is None or cdate > max_comm_date:
                                    max_comm_date = cdate
                            method = (comm.findtext("CommunicationMethod") or "").strip()
                            if method:
                                comm_method_counter[method] += 1

                            poh_name = (comm.findtext("POH_Name") or "").strip()
                            poh_pos = (comm.findtext("POH_Position") or "").strip()
                            poh_office = (comm.findtext("POH_Office") or "").strip()
                            biz = (comm.findtext("LobbyistBusiness") or "").strip() or org_name
                            if poh_name:
                                label = f"{poh_name} ({poh_pos or poh_office})" if (poh_pos or poh_office) else poh_name
                                poh_counter[label] += 1
                                if cdate >= "2025-01-01":
                                    poh_2025_2026[label] += 1
                            if biz and cdate >= "2025-01-01":
                                org_counter_25_26[biz] += 1
                        elem.clear()

    meta = res_meta("lobbyist-registry", "94c1fe59-7247-4b92-b213-950f71e04aff", "Receipts")
    meta.update({
        "row_count": comm_count,
        "subject_matter_registrations_total": sm_count,
        "active_subject_matters": active_sm,
        "closed_subject_matters": closed_sm,
        "min_date": min_comm_date or "N/A",
        "max_date": max_comm_date or "N/A",
        "communications_by_year_recent": {str(k): v for k, v in sorted(comm_by_year.items()) if k >= 2019},
        "communications_2025": comm_2025,
        "communications_2026": comm_2026,
        "lobbyist_types": dict(type_counter.most_common()),
        "revolving_door_prev_public_office_holders": {
            "yes_registrations": prev_office_yes,
            "total_registrations_with_flag": prev_office_total,
            "pct_yes": round(100.0 * prev_office_yes / max(prev_office_total, 1), 1),
        },
        "top_subjects_all_registrations": [{"subject": k, "registrations": v} for k, v in subject_counter.most_common(12)],
        "communication_methods": [{"method": k, "count": v} for k, v in comm_method_counter.most_common(8)],
        "top_lobbied_officials_2025_2026": [{"official": k, "logged_communications": v} for k, v in poh_2025_2026.most_common(12)],
        "top_lobbying_orgs_2025_2026": [{"org": k, "communications": v} for k, v in org_counter_25_26.most_common(10)],
        "data_traps": [
            "XML contains nested Subject Matter registrations (SM) AND individual Communication events — counting <SM> rows vs <Communication> entries yields completely different numbers.",
            "A single mass email to all 25 Councillors + Mayor can generate 26 separate PublicOfficeHolder communication entries, inflating raw contact counts for elected officials.",
            "SubjectMatter is semicolon-delimited multi-tag text (e.g., 'Development;Planning;Zoning'), so summing across subjects exceeds total registrations.",
            "PreviousPublicOfficeHolder counts registrations (a single former official lobbying on 10 files counts 10 times), not unique individuals.",
        ],
    })
    print(f"[Lobbyist Registry] SMs={sm_count:,} (active={active_sm:,}), comms={comm_count:,}, 2025={comm_2025:,}, 2026={comm_2026:,}")
    return meta


def analyze_pcard() -> dict:
    total_rows = 0
    amt_sum = 0.0
    min_dt = None
    max_dt = None
    by_year_amt = {}
    by_year_cnt = {}
    div_25_26_amt = {}
    div_25_26_cnt = {}
    merch_25_26_amt = {}
    merch_25_26_cnt = {}
    mtype_25_26_amt = {}
    neg_rows = 0
    neg_amt = 0.0
    over_5k_25_26 = 0
    max_tx_25_26 = {"amt": 0.0}

    usecols = ["Division", "Transaction Date", "Merchant Name", "Transaction Amt.", "Merchant Type Description", "Purpose"]
    for chunk in pd.read_csv(RAW_DIR / "pcard_expenses.csv", usecols=usecols, chunksize=250_000, low_memory=False):
        total_rows += len(chunk)
        dt = pd.to_datetime(chunk["Transaction Date"], errors="coerce")
        amt = pd.to_numeric(chunk["Transaction Amt."], errors="coerce").fillna(0.0)
        amt_sum += float(amt.sum())
        neg_mask = amt < 0
        neg_rows += int(neg_mask.sum())
        neg_amt += float(amt[neg_mask].sum())

        cmin, cmax = dt.min(), dt.max()
        if pd.notna(cmin) and (min_dt is None or cmin < min_dt):
            min_dt = cmin
        if pd.notna(cmax) and (max_dt is None or cmax > max_dt):
            max_dt = cmax

        yrs = dt.dt.year
        for y, g in chunk.assign(_amt=amt, _yr=yrs).groupby("_yr"):
            if pd.notna(y):
                yi = int(y)
                by_year_amt[yi] = by_year_amt.get(yi, 0.0) + float(g["_amt"].sum())
                by_year_cnt[yi] = by_year_cnt.get(yi, 0) + int(len(g))

        recent = chunk.assign(_amt=amt, _yr=yrs, _dt=dt)
        recent = recent[recent["_yr"] >= 2025]
        if len(recent) > 0:
            over_5k_25_26 += int((recent["_amt"] >= 5000).sum())
            top_r = recent.sort_values("_amt", ascending=False).iloc[0]
            if float(top_r["_amt"]) > max_tx_25_26["amt"]:
                max_tx_25_26 = {
                    "amt": round(float(top_r["_amt"]), 2),
                    "date": str(top_r["_dt"].date()),
                    "division": str(top_r["Division"]),
                    "merchant": str(top_r["Merchant Name"]),
                    "merchant_type": str(top_r["Merchant Type Description"]),
                    "purpose": str(top_r["Purpose"])[:120],
                }
            for k, v in recent.groupby("Division")["_amt"].sum().items():
                div_25_26_amt[str(k)] = div_25_26_amt.get(str(k), 0.0) + float(v)
            for k, v in recent["Division"].value_counts().items():
                div_25_26_cnt[str(k)] = div_25_26_cnt.get(str(k), 0) + int(v)
            for k, v in recent.groupby("Merchant Name")["_amt"].sum().items():
                merch_25_26_amt[str(k)] = merch_25_26_amt.get(str(k), 0.0) + float(v)
            for k, v in recent["Merchant Name"].value_counts().items():
                merch_25_26_cnt[str(k)] = merch_25_26_cnt.get(str(k), 0) + int(v)
            for k, v in recent.groupby("Merchant Type Description")["_amt"].sum().items():
                mtype_25_26_amt[str(k)] = mtype_25_26_amt.get(str(k), 0.0) + float(v)

    top_divs = [
        {"division": k, "spend_cad": round(v, 2), "transactions": div_25_26_cnt.get(k, 0)}
        for k, v in sorted(div_25_26_amt.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_merchs_spend = [
        {"merchant": k, "spend_cad": round(v, 2), "transactions": merch_25_26_cnt.get(k, 0)}
        for k, v in sorted(merch_25_26_amt.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_merchs_cnt = [
        {"merchant": k, "transactions": v, "spend_cad": round(merch_25_26_amt.get(k, 0.0), 2)}
        for k, v in sorted(merch_25_26_cnt.items(), key=lambda x: x[1], reverse=True)[:10]
    ]
    top_mtypes = [
        {"merchant_type": k, "spend_cad": round(v, 2)}
        for k, v in sorted(mtype_25_26_amt.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    meta = res_meta("pcard-expenditures", "24b9c441-e6e6-4f81-aea0-315f613c1e6e", "Receipts")
    meta.update({
        "row_count": total_rows,
        "min_date": str(min_dt.date()),
        "max_date": str(max_dt.date()),
        "all_time_total_spend_cad": round(amt_sum, 2),
        "by_year_recent": {
            str(y): {"transactions": by_year_cnt[y], "spend_cad": round(by_year_amt[y], 2)}
            for y in sorted(by_year_amt) if y >= 2019
        },
        "top_divisions_2025_2026": top_divs,
        "top_merchants_by_spend_2025_2026": top_merchs_spend,
        "top_merchants_by_tx_count_2025_2026": top_merchs_cnt,
        "top_merchant_types_2025_2026": top_mtypes,
        "largest_single_tx_2025_2026": max_tx_25_26,
        "tx_over_5k_2025_2026": over_5k_25_26,
        "negative_refund_rows_all_time": neg_rows,
        "negative_refund_amt_all_time": round(neg_amt, 2),
        "data_traps": [
            f"Contains {neg_rows:,} negative-amount rows (totaling ${neg_amt:,.2f}) representing refunds/credits/reversals; keep them for net spend, exclude for transaction-size distributions.",
            "Merchant names are raw credit-card processor strings (e.g., 'AMZN MKTP CA*...', 'HOME DEPOT #7001', 'HOME DEPOT #7002'), so fragmented franchise locations undercount major retailers unless normalized.",
            "PCards are for small operational purchases (hardware, supplies, training, fleet parts) — NOT major capital contracts or salaries, which live in procurement/budget datasets.",
            f"Spans {str(min_dt.date())} through {str(max_dt.date())} (partial 2026 coverage).",
        ],
    })
    print(f"[PCard] rows={total_rows:,}, {meta['min_date']}..{meta['max_date']}, 2025=${by_year_amt.get(2025,0):,.0f}, 2026=${by_year_amt.get(2026,0):,.0f}")
    return meta


def load_tpl_branches() -> dict[str, str]:
    p = RAW_DIR / "library_branches.csv"
    if not p.exists():
        return {}
    df = pd.read_csv(p, low_memory=False)
    cols = {c.lower(): c for c in df.columns}
    code_c = cols.get("branchcode") or cols.get("branch_code")
    name_c = cols.get("branchname") or cols.get("branch_name")
    if code_c and name_c:
        return dict(zip(df[code_c].astype(str).str.strip(), df[name_c].astype(str).str.strip()))
    return {}


def analyze_library(slug: str, res_id: str, csv_name: str, metric_col: str, label: str) -> dict:
    df = pd.read_csv(RAW_DIR / csv_name, low_memory=False)
    bmap = load_tpl_branches()
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df[metric_col] = pd.to_numeric(df[metric_col], errors="coerce").fillna(0)
    df["BranchCode"] = df["BranchCode"].astype(str).str.strip()
    df["BranchName"] = df["BranchCode"].map(bmap).fillna(df["BranchCode"])

    by_year = df.groupby("Year")[metric_col].sum()
    by_year_dict = {str(int(y)): int(v) for y, v in by_year.items() if pd.notna(y)}

    latest_yr = int(df["Year"].max())
    prev_yr = latest_yr - 1
    df_lat = df[df["Year"] == latest_yr].sort_values(metric_col, ascending=False)
    tot_lat = int(df_lat[metric_col].sum())

    top_branches = [
        {"code": str(r["BranchCode"]), "name": str(r["BranchName"]), metric_col.lower(): int(r[metric_col]), "pct_of_system": round(100.0 * r[metric_col] / max(tot_lat, 1), 1)}
        for _, r in df_lat.head(10).iterrows()
    ]

    # Recovery vs 2019 (pre-COVID)
    tot_2019 = int(by_year.get(2019, 0))
    tot_2020 = int(by_year.get(2020, 0))
    pct_vs_2019 = round(100.0 * (tot_lat - tot_2019) / max(tot_2019, 1), 1) if tot_2019 else None

    # Special non-physical codes (e.g., VIR / digital)
    non_mapped = sorted(set(df_lat["BranchCode"]) - set(bmap.keys()))

    meta = res_meta(slug, res_id, "Ask the Data")
    meta.update({
        "row_count": int(len(df)),
        "min_date": str(int(df["Year"].min())),
        "max_date": str(latest_yr),
        "latest_year": latest_yr,
        "latest_year_total": tot_lat,
        "pre_covid_2019_total": tot_2019,
        "covid_2020_total": tot_2020,
        "latest_vs_2019_pct": pct_vs_2019,
        "by_year": by_year_dict,
        "top_branches_latest_year": top_branches,
        "unmapped_branch_codes_in_latest": non_mapped,
        "data_traps": [
            f"Latest available annual figure is {latest_yr} (TPL publishes annual branch totals with a ~1-year lag; 2026 will publish in late 2027).",
            f"Unmapped/special branch codes in {latest_yr}: {non_mapped} (e.g., virtual/digital/bookmobile/outreach channels can dwarf physical branches in circulation!).",
            "Branch renovation closures cause sudden single-branch drops/zeros in specific years — always check if a branch was closed for renovation before calling it a decline.",
        ],
    })
    print(f"[{label}] rows={len(df):,}, years={int(df['Year'].min())}..{latest_yr}, {latest_yr}={tot_lat:,} (vs 2019: {pct_vs_2019}%)")
    return meta


def analyze_dinesafe() -> dict:
    df = pd.read_csv(RAW_DIR / "dinesafe.csv", low_memory=False)
    total_rows = int(len(df))
    df["dt"] = pd.to_datetime(df["inspectionDate"], errors="coerce")
    df["Year"] = df["dt"].dt.year
    df["fine"] = pd.to_numeric(df["amountFined"], errors="coerce").fillna(0)

    # IMPORTANT: Each row is an INFRACTION (or a Pass inspection with 0 infractions).
    # Deduplicate by (estId, inspectionDate) to count unique INSPECTIONS, and estId for unique establishments!
    unique_ests = int(df["estId"].nunique())
    inspections = df.drop_duplicates(subset=["estId", "inspectionDate"])
    unique_inspections = int(len(inspections))

    status_by_inspection = {
        str(k): int(v) for k, v in inspections["inspectionStatus"].fillna("MISSING").value_counts().items()
    }
    status_pct = {
        k: round(100.0 * v / max(unique_inspections, 1), 2) for k, v in status_by_inspection.items()
    }

    # Severity breakdown (row-level infractions)
    sev_counts = {str(k): int(v) for k, v in df["severity"].fillna("NONE/PASS").value_counts().items()}

    # Top deficiency descriptions (aggregate only, no establishment names!)
    top_deficiencies = [
        {"deficiency": str(k), "count": int(v)}
        for k, v in df["deficiencyDesc"].dropna().value_counts().head(10).items()
    ]

    # Top infraction typeDesc (NOTE: in 2026 DineSafe CSV schema, typeDesc is infraction description, NOT restaurant category!)
    infraction_types = [
        {"infraction_type": str(k), "count": int(v)}
        for k, v in df["typeDesc"].dropna().value_counts().head(8).items()
    ]

    # Fines summary
    fined_rows = df[df["fine"] > 0]
    total_fines = float(fined_rows["fine"].sum())

    # 2026 inspections
    insp_26 = inspections[inspections["Year"] == 2026]
    status_26 = {str(k): int(v) for k, v in insp_26["inspectionStatus"].fillna("MISSING").value_counts().items()}

    meta = res_meta("dinesafe", "af0f5b8a-4b73-4a50-8781-65e949792b40", "Your Block")
    meta.update({
        "row_count": total_rows,
        "unique_establishments": unique_ests,
        "unique_inspections": unique_inspections,
        "min_date": str(df["dt"].min().date()),
        "max_date": str(df["dt"].max().date()),
        "inspection_status_counts": status_by_inspection,
        "inspection_status_pct": status_pct,
        "inspection_status_2026": status_26,
        "infraction_severity_counts": sev_counts,
        "top_deficiencies_aggregate": top_deficiencies,
        "top_infraction_types_aggregate": infraction_types,
        "fines_summary": {
            "fined_infraction_rows": int(len(fined_rows)),
            "total_fines_cad": round(total_fines, 2),
            "avg_fine_when_fined": round(float(fined_rows["fine"].mean()), 2) if len(fined_rows) else 0,
        },
        "data_traps": [
            f"CRITICAL SCHEMA TRAP: 1 row = 1 INFRACTION, not 1 inspection! {total_rows:,} rows collapse to {unique_inspections:,} unique (estId, inspectionDate) inspections across {unique_ests:,} establishments — naive row-counting massively overstates Conditional Pass / Closed rates!",
            "Rolling ~2-year active window (not full history): older closed/historical inspections are archived in a separate historical ZIP.",
            "Editorial rule: aggregate patterns only (pass rates, top infractions, food-premise categories) — never name-and-shame individual small restaurants.",
        ],
    })
    print(f"[DineSafe] rows={total_rows:,}, unique_insp={unique_inspections:,}, unique_ests={unique_ests:,}, {meta['min_date']}..{meta['max_date']}")
    return meta


def analyze_council_attendance() -> dict:
    df = pd.read_csv(RAW_DIR / "council_attendance_2022_2026.csv", low_memory=False)
    total = int(len(df))
    df["dt"] = pd.to_datetime(df["Session Date"], errors="coerce")
    df["Name"] = (df["First Name"].fillna("").astype(str).str.strip() + " " + df["Last Name"].fillna("").astype(str).str.strip()).str.strip()
    df["Present_Flag"] = df["Present"].astype(str).str.strip().str.upper() == "Y"

    overall_rate = round(100.0 * df["Present_Flag"].mean(), 1)

    # Full City Council vs Committees
    council_only = df[df["Committee"] == "City Council"]
    council_rate = round(100.0 * council_only["Present_Flag"].mean(), 1)

    # Per-member attendance (filter members with >= 50 sessions across term)
    mem_stats = df.groupby("Name").agg(
        sessions=("Present_Flag", "size"),
        present=("Present_Flag", "sum"),
    )
    mem_stats["rate_pct"] = (100.0 * mem_stats["present"] / mem_stats["sessions"]).round(1)
    active_mems = mem_stats[mem_stats["sessions"] >= 50]

    highest_att = [
        {"member": k, "sessions": int(r["sessions"]), "present": int(r["present"]), "rate_pct": float(r["rate_pct"])}
        for k, r in active_mems.sort_values(["rate_pct", "sessions"], ascending=[False, False]).head(8).iterrows()
    ]
    lowest_att = [
        {"member": k, "sessions": int(r["sessions"]), "present": int(r["present"]), "rate_pct": float(r["rate_pct"])}
        for k, r in active_mems.sort_values(["rate_pct", "sessions"], ascending=[True, False]).head(8).iterrows()
    ]

    # By Session Type (Morning, Afternoon, Evening)
    by_stype = df.groupby("Session Type").agg(
        sessions=("Present_Flag", "size"),
        rate_pct=("Present_Flag", lambda s: round(100.0 * s.mean(), 1)),
    )
    session_types = {str(k): {"sessions": int(r["sessions"]), "rate_pct": float(r["rate_pct"])} for k, r in by_stype.iterrows()}

    # Top committees by number of attendance records
    by_comm = df.groupby("Committee").agg(
        records=("Present_Flag", "size"),
        rate_pct=("Present_Flag", lambda s: round(100.0 * s.mean(), 1)),
    ).sort_values("records", ascending=False).head(8)
    top_comms = [{"committee": k, "records": int(r["records"]), "rate_pct": float(r["rate_pct"])} for k, r in by_comm.iterrows()]

    meta = res_meta("members-of-toronto-city-council-meeting-attendance", "073189ce-951e-4a18-a466-705abf3802d1", "Receipts")
    meta.update({
        "row_count": total,
        "unique_members": int(df["Name"].nunique()),
        "min_date": str(df["dt"].min().date()),
        "max_date": str(df["dt"].max().date()),
        "overall_attendance_pct": overall_rate,
        "city_council_only_attendance_pct": council_rate,
        "by_session_type": session_types,
        "highest_attendance_members_50plus_sessions": highest_att,
        "lowest_attendance_members_50plus_sessions": lowest_att,
        "top_committees": top_comms,
        "data_traps": [
            "Attendance is recorded per SESSION (Morning, Afternoon, Evening) — missing an evening vote or being at a conflicting committee/city business counts as 'N' without distinguishing medical leave, parental leave, or competing official duties.",
            "Mid-term departures/by-elections and medical leaves (including Councillor Jaye Robinson, who passed away in May 2024 after cancer treatment, plus John Tory's 2023 resignation) create lower rates/unequal session counts — NEVER frame raw lowest-attendance lists as 'skipping work' without checking medical/bereavement context!",
            "Being marked 'Present' only requires checking in during that session block, not staying for 100% of votes.",
        ],
    })
    print(f"[Council Attendance 2022-2026] rows={total:,}, {meta['min_date']}..{meta['max_date']}, overall={overall_rate}%, council={council_rate}%")
    return meta


def main() -> None:
    results = [
        analyze_lobbyist_registry(),
        analyze_pcard(),
        analyze_library("library-visits", "9800b615-d7da-46cf-bb41-d26521e09853", "library_visits.csv", "Visits", "Library Visits"),
        analyze_library("library-circulation", "d27bb12b-2575-442f-a410-a720e1de09bf", "library_circulation.csv", "Circulation", "Library Circulation"),
        analyze_dinesafe(),
        analyze_council_attendance(),
    ]
    out = PARTIAL_DIR / "civic_culture.json"
    out.write_text(json.dumps(results, indent=2))
    print(f"Saved {len(results)} civic/culture analyses to {out}")


if __name__ == "__main__":
    main()
