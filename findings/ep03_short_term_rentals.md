# Episode 3 Evidence: Toronto's Vertical Condo Hotels (Short-Term Rentals)

## Provenance and pull metadata

- **Pull date:** `2026-12-12` (UTC timestamp `2026-12-12T19:12:29Z`)
- **Short-term rentals dataset:** `short-term-rentals-registration` (package `2ab20f80-3599-486a-8f8a-9cb59117977c`), resource `9c235257-b09f-441e-bcad-1495607f9a82` (`short-term-rental-registrations-data.csv`, CKAN `last_modified`: `2026-12-12T15:00:13.036849`, SHA-256 `e91645f5a83494b8e476c08e03d77f1154a88ac2579e1993cdb7236f2452d3bd`)
- **Official 25-ward reference:** `ward-profiles-25-ward-model` (package `6678e1a6-d25f-4dff-b2b7-aa8f042bc2eb`), resource `ea4cc466-bd4d-40c6-a616-7abfa9d7398f` (`25-WardNames-Numbers`, CKAN `last_modified`: `2024-01-03T16:17:20.250793`, SHA-256 `607e50ce67532853e47c1ce793c7310dcd348c7d5fb013e963668994f03f2d5b`)
- **Raw CSV path (gitignored):** `data/raw/ep03_short_term_rentals/short_term_rental_registrations.csv`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.

## Headline verified numbers

- **Total active registered short-term rentals:** **8,564**
- **Duplicate registration numbers:** **0** (all 8,564 registration numbers unique)
- **Missing ward assignments:** **0** (all 25 official wards matched with 0 name mismatches)
- **Condominium registrations:** **3,579** (41.79% of city total across 436 normalized condo addresses)
- **Top 3 downtown wards share:** **4,344** registrations (**50.72%** of city; **86.56%** of all Condominium STRs) vs **4,220** (**49.28%**) across the remaining 22 wards
- **#1 single Condominium tower:** **251 JARVIS ST** (Toronto Centre) with **270** Condominium-tagged STRs (7.54% of condo STRs, 3.15% of city) and **289** total STRs at that address (19 tagged Apartment)
- **Top 10 Condominium towers:** **1,610** Condominium STRs (**44.98%** of condo STRs, **18.80%** of city)
- **Top 20 Condominium towers:** **2,221** Condominium STRs (**62.06%** of condo STRs, **25.93%** of city)

## Row-level integrity and address normalization audit

| Check | Count |
| --- | ---: |
| Total active rows | 8,564 |
| Unique `_id` values | 8,564 |
| Unique `operator_registration_number` values | 8,564 |
| Duplicate registration numbers | 0 |
| Missing ward rows | 0 |
| Missing address rows | 0 |
| Missing postal code rows | 0 |
| Missing property_type rows | 0 |
| Raw unique address strings | 4,908 |
| After trim + uppercase | 4,890 |
| After internal whitespace collapse | 4,889 |
| After trailing street suffix/direction normalization | 4,884 |
| Fragmented raw strings merged | 24 |
| Canonical addresses with >1 raw spelling | 20 |

Multi-unit Condominium tower examples where raw address casing or suffix variants merged under canonical normalization:

| Canonical Address | Ward | Condo STRs | All STRs at Address | Raw Variants Merged |
| --- | --- | ---: | ---: | --- |
| 251 JARVIS ST | Toronto Centre | 270 | 289 | `251 Jarvis St` (287); `251 JARVIS ST` (1); `251 Jarvis st` (1) |
| 14 YORK ST | Spadina-Fort York | 188 | 194 | `14 York St` (193); `14 York st` (1) |
| 12 YORK ST | Spadina-Fort York | 137 | 143 | `12 York St` (142); `12 York st` (1) |
| 955 BAY ST | Toronto Centre | 69 | 73 | `955 Bay St` (72); `955 BAY ST` (1) |
| 18 YONGE ST | Spadina-Fort York | 35 | 35 | `18 Yonge St` (34); `18 Yonge st` (1) |
| 3 CONCORD CITYPLACE WAY | Spadina-Fort York | 15 | 16 | `3 Concord Cityplace Way` (15); `3 Concord CityPlace Way` (1) |
| 85 BLOOR ST E | University-Rosedale | 11 | 11 | `85 Bloor St E` (10); `85 BLOOR ST E` (1) |
| 1 CONCORD CITYPLACE WAY | Spadina-Fort York | 10 | 11 | `1 Concord Cityplace Way` (7); `1 Concord CityPlace Way` (2); `1 Concord CityPlace way` (1); `1 Concord Cityplace way` (1) |

## Registration-year prefix distribution (`STR-YYMM`)

All 8,564 active rows match `STR-YYMM-*` (`unmatched_prefix_count`: 0), spanning `2020-09` to `2026-12`. Because this file is an active snapshot, earlier years reflect older registrations that remained active through the pull date, while recent years include newly issued registrations.

| Registration Year Prefix | Active Registrations | Share of City |
| --- | ---: | ---: |
| 2020 | 343 | 4.01% |
| 2021 | 250 | 2.92% |
| 2022 | 660 | 7.71% |
| 2023 | 909 | 10.61% |
| 2024 | 1,188 | 13.87% |
| 2025 | 1,432 | 16.72% |
| 2026 | 3,782 | 44.16% |

## Property type breakdown

| Property Type | Active Registrations | Share of City |
| --- | ---: | ---: |
| Condominium | 3,579 | 41.79% |
| Single/Semi-detached House | 3,283 | 38.33% |
| Apartment | 674 | 7.87% |
| Townhouse/ Row House | 582 | 6.80% |
| Duplex/Triplex/Fourplex | 445 | 5.20% |
| Single-family detached | 1 | 0.01% |

## All 25 wards ranked

Top 3 downtown wards (Spadina-Fort York, Toronto Centre, University-Rosedale) account for **4,344** active registrations (**50.72%** of the city), compared with **4,220** (**49.28%**) across the remaining 22 wards.

| Rank | Ward | Active STRs | % of City | Condo STRs | Condo % of Ward |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 10: Spadina-Fort York | 2,602 | 30.38% | 2,124 | 81.63% |
| 2 | 13: Toronto Centre | 936 | 10.93% | 637 | 68.06% |
| 3 | 11: University-Rosedale | 806 | 9.41% | 337 | 41.81% |
| 4 | 9: Davenport | 567 | 6.62% | 31 | 5.47% |
| 5 | 4: Parkdale-High Park | 405 | 4.73% | 17 | 4.20% |
| 6 | 14: Toronto-Danforth | 396 | 4.62% | 19 | 4.80% |
| 7 | 3: Etobicoke-Lakeshore | 360 | 4.20% | 117 | 32.50% |
| 8 | 19: Beaches-East York | 318 | 3.71% | 8 | 2.52% |
| 9 | 18: Willowdale | 280 | 3.27% | 82 | 29.29% |
| 10 | 12: Toronto-St. Paul's | 226 | 2.64% | 55 | 24.34% |
| 11 | 20: Scarborough Southwest | 185 | 2.16% | 8 | 4.32% |
| 12 | 5: York South-Weston | 160 | 1.87% | 14 | 8.75% |
| 13 | 2: Etobicoke Centre | 146 | 1.70% | 19 | 13.01% |
| 14 | 8: Eglinton-Lawrence | 146 | 1.70% | 19 | 13.01% |
| 15 | 6: York Centre | 137 | 1.60% | 19 | 13.87% |
| 16 | 17: Don Valley North | 129 | 1.51% | 13 | 10.08% |
| 17 | 15: Don Valley West | 112 | 1.31% | 4 | 3.57% |
| 18 | 21: Scarborough Centre | 103 | 1.20% | 6 | 5.83% |
| 19 | 22: Scarborough-Agincourt | 93 | 1.09% | 16 | 17.20% |
| 20 | 1: Etobicoke North | 87 | 1.02% | 4 | 4.60% |
| 21 | 25: Scarborough-Rouge Park | 84 | 0.98% | 4 | 4.76% |
| 22 | 7: Humber River-Black Creek | 74 | 0.86% | 5 | 6.76% |
| 23 | 16: Don Valley East | 73 | 0.85% | 16 | 21.92% |
| 24 | 24: Scarborough-Guildwood | 73 | 0.85% | 4 | 5.48% |
| 25 | 23: Scarborough North | 66 | 0.77% | 1 | 1.52% |

## Top 15 Condominium towers

Filtered strictly to multi-unit Condominium towers (no private house street addresses). Ranked by Condominium-tagged registrations; the final column also shows total registrations at the same street address including units self-reported as Apartment or other types.

| Rank | Tower Address | Ward | Condo STRs | % of City | % of Condo STRs | All STRs at Address |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 251 JARVIS ST | Toronto Centre | 270 | 3.15% | 7.54% | 289 |
| 2 | 300 FRONT ST W | Spadina-Fort York | 242 | 2.83% | 6.76% | 259 |
| 3 | 21 ICEBOAT TERR | Spadina-Fort York | 196 | 2.29% | 5.48% | 208 |
| 4 | 14 YORK ST | Spadina-Fort York | 188 | 2.20% | 5.25% | 194 |
| 5 | 101 PETER ST | Spadina-Fort York | 155 | 1.81% | 4.33% | 169 |
| 6 | 12 YORK ST | Spadina-Fort York | 137 | 1.60% | 3.83% | 143 |
| 7 | 155 YORKVILLE AVE | University-Rosedale | 136 | 1.59% | 3.80% | 139 |
| 8 | 151 DAN LECKIE WAY | Spadina-Fort York | 131 | 1.53% | 3.66% | 151 |
| 9 | 231 FORT YORK BLVD | Spadina-Fort York | 78 | 0.91% | 2.18% | 80 |
| 10 | 832 BAY ST | University-Rosedale | 77 | 0.90% | 2.15% | 88 |
| 11 | 65 BREMNER BLVD | Spadina-Fort York | 77 | 0.90% | 2.15% | 80 |
| 12 | 215 FORT YORK BLVD | Spadina-Fort York | 71 | 0.83% | 1.98% | 75 |
| 13 | 30 NELSON ST | Spadina-Fort York | 69 | 0.81% | 1.93% | 78 |
| 14 | 955 BAY ST | Toronto Centre | 69 | 0.81% | 1.93% | 73 |
| 15 | 55 BREMNER BLVD | Spadina-Fort York | 68 | 0.79% | 1.90% | 68 |

## Condo-tower concentration metrics

### By strict Condominium-tagged STR threshold

| Threshold (Condo STRs per Building) | Buildings | Condo STRs | % of Condo STRs | % of City STRs |
| --- | ---: | ---: | ---: | ---: |
| 10+ STRs | 57 | 2,926 | 81.75% | 34.17% |
| 50+ STRs | 17 | 2,086 | 58.28% | 24.36% |
| 100+ STRs | 8 | 1,455 | 40.65% | 16.99% |
| 200+ STRs | 2 | 512 | 14.31% | 5.98% |

### By top-N Condominium tower share

| Cohort | Condo STRs | % of Condo STRs | % of City STRs | All STRs at Same Addresses (% of City) |
| --- | ---: | ---: | ---: | ---: |
| Top 10 towers | 1,610 | 44.98% | 18.80% | 1,720 (20.08%) |
| Top 15 towers | 1,964 | 54.88% | 22.93% | 2,094 (24.45%) |
| Top 20 towers | 2,221 | 62.06% | 25.93% | 2,364 (27.60%) |

### Whole-building threshold check (including Apartment-tagged rows at modal Condominium towers)

| Threshold (All STRs at Condo Tower) | Buildings | Total STRs | % of City STRs |
| --- | ---: | ---: | ---: |
| 10+ STRs | 58 | 3,139 | 36.65% |
| 50+ STRs | 18 | 2,277 | 26.59% |
| 100+ STRs | 8 | 1,552 | 18.12% |
| 200+ STRs | 3 | 756 | 8.83% |

## Data caveats and methodological limits

- Legal registered floor only: only active, City-registered short-term rentals appear in this dataset. Unregistered or non-compliant listings on booking platforms are absent, so these counts give the legal registered floor of short-term rental supply.
- Active snapshot only: the registry publishes current active registrations without nightly prices, occupancy rates, nights booked, or host revenue. Registration timing is inferred only from the STR-YYMM prefix in operator_registration_number.
- Principal-residence host structure: multiple rows sharing a condominium tower street address are separate principal-residence unit registrations filed by different hosts, which does not imply a single commercial operator.
- Self-reported property_type overlap at condo towers: some hosts inside high-rise condominium buildings select 'Apartment' instead of 'Condominium' (for example, 251 JARVIS ST has 270 rows tagged Condominium and 19 rows tagged Apartment, 289 total). Both strict Condominium counts and whole-building totals are reported for top condo towers.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
