# Episode 4 Evidence: The 1987 Zombie Permit Tower (Toronto Building Permits)

## Provenance and pull metadata

- **Pull date:** `2026-12-15` (UTC timestamp `2026-12-15T21:00:14Z`)
- **Active permits dataset:** `building-permits-active-permits` (package `108c2bd1-6945-46f6-af92-02f5658ee7f7`), resource `dfce3b7b-4f17-4a9d-9155-5e390a5ffa97` (`building-permits-active-permits.csv`, CKAN `last_modified`: `2026-12-15T10:23:26.846128`, rows: **184,792**, SHA-256 `0eed3e586e7c0a340de11d352d9db8c3c6728710542d1376fab8bb6b59bc2fb2`)
- **Cleared permits (2017 to present):** `building-permits-cleared-permits` (package `9e42a85b-180f-4dc5-b0d7-d46661a6c0ec`), resource `b41c3e9e-4d2d-4b09-a789-9569d8da407c` (`Cleared Building Permits since 2017.csv`, CKAN `last_modified`: `2026-12-15T11:24:26.739975`, rows: **468,052**, SHA-256 `a4931070c9a08f34f9de84efe95a752e63e30c24592ca7d3cbc6efb2c4632a0d`)
- **Cleared permits (2000 to 2016 archive):** `building-permits-cleared-permits`, resource `c647bdae-0127-425e-86e6-2d88ff0e2adf` (`Cleared Permits 2000 to 2016`, CKAN `last_modified`: `2025-07-08T16:18:22.175020`, rows: **448,093**, SHA-256 `3abea56690ef095992c3b9be2eecc09c975c81a77ed5109def403ef750ddd5f2`)
- **Official 25-ward reference:** `ward-profiles-25-ward-model`, resource `ea4cc466-bd4d-40c6-a616-7abfa9d7398f` (`25-WardNames-Numbers`, SHA-256 `607e50ce67532853e47c1ce793c7310dcd348c7d5fb013e963668994f03f2d5b`)
- **Active application window:** `1987-04-08` to `2026-12-11`
- **Cleared completion window (valid):** `2001-01-01` to `2026-12-12`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers

- **Total permit rows analyzed (active + deduplicated cleared):** **1,100,920** (184,792 active + 916,128 cleared)
- **Pre-2020 active backlog:** **86,781** of 184,792 active permits (**46.96%**) were applied for before 2020 (**48,293** or **26.13%** before 2015; **21,670** or **11.73%** before 2010; **1,192** before 2000)
- **Oldest still-active permit (anonymized):** `87 251012 BLD` applied `1987-04-08` (**39.69 years** open), status `Inspection`, descriptor: SFD - Semi-Detached - Addition(s) in Ward 16 (Don Valley East), FSA M3A (street address anonymized)
- **Active age vs. cleared completion duration:** Still-active permits have a median age of **6.14 years** (2,241.0 days), compared with **1.53 years** (559.0 days) for normally `Closed` permits since 2017
- **Administrative dormant cleanups since 2017:** **26,337** permits were cleared as `Closed - Dormant` at a median age of **22.07 years**
- **Survivorship-bias-corrected 2025-2026 issuance wait:** Combining active and cleared permits issued in 2025-2026 (`n = 73,505`) yields a median wait of **28.0 days** (p90 **164.0 days**), compared with **32.0 days** (p90 **210.0 days**) from active permits alone (+4.0 days / +14.29% median overstatement)
- **Project-deduplicated active housing pipeline:** **278,358** proposed dwelling units created across **96,920** unique active projects (removing 3,998 within-project duplicate units from the raw sum of 282,356); **155,065** units (**55.71%**) come from pre-2020 applications

## Survivorship bias audit: active vs. cleared wait times

### Permits issued in 2025-2026 (application date to issued date)

| Cohort | Permits Issued | Median Wait (Days) | Mean Wait (Days) | 75th Pct (Days) | 90th Pct (Days) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Active-only (biased) | 42,174 | 32.0 | 98.5 | 73.0 | 210.0 |
| Cleared-only | 31,331 | 21.0 | 61.5 | 46.0 | 111.0 |
| **Combined (Active + Cleared)** | **73,505** | **28.0** | **82.7** | **60.0** | **164.0** |

### Active permit age vs. cleared permit completion duration (since 2017)

| Permit Group | Count | Median Days | Median Years | 90th Pct Years |
| --- | ---: | ---: | ---: | ---: |
| All currently active permits (age as of 2026-12-15) | 184,792 | 2,241.0 | 6.14 | 17.91 |
| Cleared since 2017: `Closed` (application to completion) | 394,985 | 559.0 | 1.53 | 10.96 |
| Cleared since 2017: `Closed - Dormant` (application to completion) | 26,337 | 8,062.0 | 22.07 | 28.29 |
| Cleared since 2017: `Cancelled` (application to completion) | 44,028 | 241.0 | 0.66 | 6.65 |

### Application-year cohorts (2015 to 2026): open share and wait times

| App Year | Active | Cleared | Total | Still Open % | Active Median Wait | Cleared Median Wait | Combined Median Wait | Cleared Median Completion |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 7,709 | 44,476 | 52,185 | 14.77% | 33.0d | 23.0d | 25.0d | 424.0d |
| 2016 | 6,829 | 47,778 | 54,607 | 12.51% | 28.0d | 27.0d | 27.0d | 462.0d |
| 2017 | 7,413 | 44,343 | 51,756 | 14.32% | 29.0d | 26.0d | 27.0d | 424.0d |
| 2018 | 7,826 | 42,842 | 50,668 | 15.45% | 30.0d | 26.0d | 27.0d | 415.0d |
| 2019 | 8,711 | 40,493 | 49,204 | 17.70% | 34.0d | 28.0d | 29.0d | 437.0d |
| 2020 | 6,952 | 31,734 | 38,686 | 17.97% | 35.0d | 29.0d | 30.0d | 424.0d |
| 2021 | 10,154 | 35,149 | 45,303 | 22.41% | 46.0d | 32.0d | 34.0d | 498.0d |
| 2022 | 10,141 | 32,723 | 42,864 | 23.66% | 46.0d | 35.0d | 37.0d | 455.0d |
| 2023 | 10,930 | 28,992 | 39,922 | 27.38% | 46.0d | 31.0d | 34.0d | 333.0d |
| 2024 | 12,984 | 30,268 | 43,252 | 30.02% | 38.0d | 25.0d | 29.0d | 245.0d |
| 2025 | 18,152 | 24,956 | 43,108 | 42.11% | 35.0d | 20.0d | 27.0d | 186.0d |
| 2026 | 28,698 | 11,043 | 39,741 | 72.21% | 26.0d | 10.0d | 22.0d | 64.0d |

## Residential dwelling unit deduplication

| Aggregation Level (Active Permits) | Dwelling Units Created | Notes |
| --- | ---: | --- |
| Raw row sum (naive, double-counted) | 282,356 | Sums repeated values across revisions and trade permits (PLB, HVA, DRN, BLD) |
| Deduplicated by `PERMIT_NUM` (max) | 280,572 | Collapses revision rows (`REVISION_NUM`) |
| **Deduplicated by project stem (`YY NNNNNN` max)** | **278,358** | **Primary project-level metric (96,920 projects; 155,065 or 55.71% pre-2020)** |
| Conservative floor by normalized street address (max) | 243,843 | Collapses multi-phase towers sharing one street address |
| Conservative floor by non-blank `GEO_ID` (max) | 235,760 | Excludes 5,390 blank-GEO_ID rows and collapses multi-tower blocks |

## Active backlog age cohorts

| Application Cohort | Active Permits | Share of Active |
| --- | ---: | ---: |
| Pre-2000 (1987-1999) | 1,192 | 0.65% |
| 2000-2009 | 20,478 | 11.08% |
| 2010-2014 | 26,623 | 14.41% |
| 2015-2019 | 38,488 | 20.83% |
| 2020-2024 | 51,161 | 27.69% |
| 2025-2026 | 46,850 | 25.35% |

## Oldest 10 still-active permits (strictly anonymized)

All private street numbers, street names, `GEO_ID`s, and free-text descriptions are stripped.

| Permit Num | App Date | Issued Date | Age (Years) | Status | Permit Type | Structure | Ward / FSA |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| `87 251012 BLD` | 1987-04-08 | 1987-12-25 | 39.69 | Inspection | Small Residential Projects | SFD - Semi-Detached | Ward 16 (Don Valley East), M3A |
| `89 012287 BLD` | 1989-01-10 | 1989-01-10 | 37.93 | Permit Issued | Small Residential Projects | Unknown | Ward 4 (Parkdale-High Park), M6R |
| `89 017264 BLD` | 1989-04-20 | 1989-04-20 | 37.65 | Inspection | Small Residential Projects | Unknown | Ward 14 (Toronto-Danforth), M4J |
| `89 017265 PLB` | 1989-04-20 | 1989-04-20 | 37.65 | Inspection | Plumbing(PS) | Unknown | Ward 14 (Toronto-Danforth), M4J |
| `89 251005 BLD` | 1989-06-15 | 1989-12-25 | 37.5 | Inspection | Small Residential Projects | SFD - Detached | Ward 8 (Eglinton-Lawrence), M5M |
| `89 251018 HVA` | 1989-07-04 | 1989-07-25 | 37.45 | Inspection | Mechanical(MS) | SFD - Detached | Ward 18 (Willowdale), M2N |
| `89 251021 PLB` | 1989-10-06 | 1989-10-06 | 37.19 | Inspection | Plumbing(PS) | SFD - Detached | Ward 18 (Willowdale), M2N |
| `89 026985 BLD` | 1989-10-26 | 1990-07-05 | 37.14 | Inspection | Building Additions/Alterations | Unknown | Ward 5 (York South-Weston), M6N |
| `89 027575 BLD` | 1989-11-07 | 1990-05-01 | 37.1 | Inspection | Building Additions/Alterations | Unknown | Ward 14 (Toronto-Danforth), M4M |
| `90 012527 PLB` | 1990-01-16 | 1990-01-17 | 36.91 | Inspection | Plumbing(PS) | Unknown | Ward 14 (Toronto-Danforth), M4K |

## Pre-2020 active backlog by status (top 6)

| Status | Pre-2020 Active Permits | Share of Pre-2020 |
| --- | ---: | ---: |
| Inspection | 62,881 | 72.46% |
| Permit Issued | 10,178 | 11.73% |
| Revision Issued | 8,514 | 9.81% |
| Revocation Pending | 2,013 | 2.32% |
| Application On Hold | 990 | 1.14% |
| Work Not Started | 572 | 0.66% |

## Top 10 wards by active permits (25-ward model via `WARD_GRID`)

Mapped rows: 184,459 (excluded 293 legacy ward > 25 rows and 40 blank/unparsed rows).

| Rank | Ward | Active Permits | Pre-2020 Active | Pre-2020 Share | Median Age (Years) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 11: University-Rosedale | 15,060 | 7,089 | 47.07% | 6.18 |
| 2 | 3: Etobicoke-Lakeshore | 12,604 | 6,187 | 49.09% | 6.63 |
| 3 | 10: Spadina-Fort York | 12,257 | 5,910 | 48.22% | 6.5 |
| 4 | 14: Toronto-Danforth | 11,970 | 6,092 | 50.89% | 7.18 |
| 5 | 4: Parkdale-High Park | 11,165 | 5,669 | 50.77% | 7.14 |
| 6 | 8: Eglinton-Lawrence | 10,636 | 5,538 | 52.07% | 7.19 |
| 7 | 19: Beaches-East York | 9,397 | 4,734 | 50.38% | 7.05 |
| 8 | 9: Davenport | 8,561 | 3,405 | 39.77% | 4.72 |
| 9 | 12: Toronto-St. Paul's | 8,538 | 3,868 | 45.30% | 5.71 |
| 10 | 13: Toronto Centre | 7,595 | 3,564 | 46.93% | 6.08 |

## Data integrity audit and caveats

- **Cleared cross-file exact duplicates removed:** 17
- **Future-dated `COMPLETED_DATE` rows excluded:** 1 (max raw `2028-11-03`)
- **Negative wait/completion durations excluded:** 9 active wait, 838 cleared wait, 148 cleared completion
- **Redacted `EST_CONST_COST` rows (`DO NOT UPDATE OR DELETE`):** 80,511 (total non-numeric: 83,379)

- Open permits are unclosed administrative files, not necessarily active construction sites. 72.46% of pre-2020 active permits sit in Inspection status, where construction may have finished years ago without a final closure sign-off.
- Survivorship bias: measuring 2025-2026 issuance wait times from active permits alone gives a 32.0-day median (210.0-day p90), whereas combining active and cleared permits lowers the true median to 28.0 days (164.0-day p90).
- Residential unit deduplication: summing raw active permit rows yields 282,356 dwelling units created; project-stem deduplication yields 278,358 (of which 55.71% belong to pre-2020 applications). Address-level and GEO_ID-level floors are lower (243,843 and 235,760) because some master-planned multi-tower sites share one GEO_ID while some revised re-applications also reuse a GEO_ID.
- Privacy guardrail: private residential street addresses are stripped from all outputs. The 1987 oldest active permit is reported only by permit metadata, Ward 16 (Don Valley East), and 3-character postal FSA (M3A).
- Legacy dates and codes: the 1987-12-25 issued date on the oldest active permit (and 1989-12-25 on another legacy North York permit) likely reflects a pre-amalgamation database migration placeholder; 293 active rows retain legacy WARD_GRID ward numbers above 25.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
