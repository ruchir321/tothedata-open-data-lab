# Episode 3 Evidence: Toronto's Vertical Condo Hotels (Short-Term Rentals)

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T13:25:14Z`)
- **Short-term rentals dataset:** `short-term-rentals-registration` (package `2ab20f80-3599-486a-8f8a-9cb59117977c`), resource `9c235257-b09f-441e-bcad-1495607f9a82` (`short-term-rental-registrations-data.csv`, CKAN `last_modified`: `2026-12-23T12:03:16.289394`, SHA-256 `087bc2ca22e8bb56e4f6a6026984eb4a4b30a79900163321b6bb318339ad019e`)
- **Official 25-ward reference:** `ward-profiles-25-ward-model` (package `6678e1a6-d25f-4dff-b2b7-aa8f042bc2eb`), resource `ea4cc466-bd4d-40c6-a616-7abfa9d7398f` (`25-WardNames-Numbers`, CKAN `last_modified`: `2024-01-03T16:17:20.250793`, SHA-256 `607e50ce67532853e47c1ce793c7310dcd348c7d5fb013e963668994f03f2d5b`)
- **Raw CSV path (gitignored):** `data/raw/ep03_short_term_rentals/short_term_rental_registrations.csv`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.

## Headline verified numbers

- **Total active registered short-term rentals:** **8,490**
- **Duplicate registration numbers:** **0** (all 8,490 registration numbers unique)
- **Missing ward assignments:** **0** (all 25 official wards matched with 0 name mismatches)
- **Condominium registrations:** **3,529** (41.57% of city total across 432 normalized condo addresses)
- **Top 3 downtown wards share:** **4,279** registrations (**50.40%** of city; **86.51%** of all Condominium STRs) vs **4,211** (**49.60%**) across the remaining 22 wards
- **#1 single Condominium tower:** **251 JARVIS ST** (Toronto Centre) with **267** Condominium-tagged STRs (7.57% of condo STRs, 3.14% of city) and **286** total STRs at that address (19 tagged Apartment)
- **Top 10 Condominium towers:** **1,590** Condominium STRs (**45.06%** of condo STRs, **18.73%** of city)
- **Top 20 Condominium towers:** **2,186** Condominium STRs (**61.94%** of condo STRs, **25.75%** of city)

## Row-level integrity and address normalization audit

| Check | Count |
| --- | ---: |
| Total active rows | 8,490 |
| Unique `_id` values | 8,490 |
| Unique `operator_registration_number` values | 8,490 |
| Duplicate registration numbers | 0 |
| Missing ward rows | 0 |
| Missing address rows | 0 |
| Missing postal code rows | 0 |
| Missing property_type rows | 0 |
| Raw unique address strings | 4,894 |
| After trim + uppercase | 4,876 |
| After internal whitespace collapse | 4,875 |
| After trailing street suffix/direction normalization | 4,870 |
| Fragmented raw strings merged | 24 |
| Canonical addresses with >1 raw spelling | 20 |

Multi-unit Condominium tower examples where raw address casing or suffix variants merged under canonical normalization:

| Canonical Address | Ward | Condo STRs | All STRs at Address | Raw Variants Merged |
| --- | --- | ---: | ---: | --- |
| 251 JARVIS ST | Toronto Centre | 267 | 286 | `251 Jarvis St` (284); `251 JARVIS ST` (1); `251 Jarvis st` (1) |
| 14 YORK ST | Spadina-Fort York | 188 | 194 | `14 York St` (193); `14 York st` (1) |
| 12 YORK ST | Spadina-Fort York | 139 | 145 | `12 York St` (144); `12 York st` (1) |
| 955 BAY ST | Toronto Centre | 67 | 71 | `955 Bay St` (70); `955 BAY ST` (1) |
| 18 YONGE ST | Spadina-Fort York | 35 | 35 | `18 Yonge St` (34); `18 Yonge st` (1) |
| 3 CONCORD CITYPLACE WAY | Spadina-Fort York | 15 | 16 | `3 Concord Cityplace Way` (15); `3 Concord CityPlace Way` (1) |
| 1 CONCORD CITYPLACE WAY | Spadina-Fort York | 10 | 11 | `1 Concord Cityplace Way` (7); `1 Concord CityPlace Way` (2); `1 Concord CityPlace way` (1); `1 Concord Cityplace way` (1) |
| 85 BLOOR ST E | University-Rosedale | 10 | 10 | `85 Bloor St E` (9); `85 BLOOR ST E` (1) |

## Registration-year prefix distribution (`STR-YYMM`)

All 8,490 active rows match `STR-YYMM-*` (`unmatched_prefix_count`: 0), spanning `2020-09` to `2026-12`. Because this file is an active snapshot, earlier years reflect older registrations that remained active through the pull date, while recent years include newly issued registrations.

| Registration Year Prefix | Active Registrations | Share of City |
| --- | ---: | ---: |
| 2020 | 341 | 4.02% |
| 2021 | 248 | 2.92% |
| 2022 | 655 | 7.71% |
| 2023 | 903 | 10.64% |
| 2024 | 1,167 | 13.75% |
| 2025 | 1,383 | 16.29% |
| 2026 | 3,793 | 44.68% |

## Property type breakdown

| Property Type | Active Registrations | Share of City |
| --- | ---: | ---: |
| Condominium | 3,529 | 41.57% |
| Single/Semi-detached House | 3,273 | 38.55% |
| Apartment | 664 | 7.82% |
| Townhouse/ Row House | 579 | 6.82% |
| Duplex/Triplex/Fourplex | 444 | 5.23% |
| Single-family detached | 1 | 0.01% |

## All 25 wards ranked

Top 3 downtown wards (Spadina-Fort York, Toronto Centre, University-Rosedale) account for **4,279** active registrations (**50.40%** of the city), compared with **4,211** (**49.60%**) across the remaining 22 wards.

| Rank | Ward | Active STRs | % of City | Condo STRs | Condo % of Ward |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | 10: Spadina-Fort York | 2,555 | 30.09% | 2,088 | 81.72% |
| 2 | 13: Toronto Centre | 929 | 10.94% | 632 | 68.03% |
| 3 | 11: University-Rosedale | 795 | 9.36% | 333 | 41.89% |
| 4 | 9: Davenport | 566 | 6.67% | 30 | 5.30% |
| 5 | 4: Parkdale-High Park | 402 | 4.73% | 16 | 3.98% |
| 6 | 14: Toronto-Danforth | 398 | 4.69% | 19 | 4.77% |
| 7 | 3: Etobicoke-Lakeshore | 359 | 4.23% | 117 | 32.59% |
| 8 | 19: Beaches-East York | 315 | 3.71% | 8 | 2.54% |
| 9 | 18: Willowdale | 279 | 3.29% | 81 | 29.03% |
| 10 | 12: Toronto-St. Paul's | 224 | 2.64% | 55 | 24.55% |
| 11 | 20: Scarborough Southwest | 185 | 2.18% | 8 | 4.32% |
| 12 | 5: York South-Weston | 159 | 1.87% | 13 | 8.18% |
| 13 | 8: Eglinton-Lawrence | 148 | 1.74% | 19 | 12.84% |
| 14 | 2: Etobicoke Centre | 145 | 1.71% | 19 | 13.10% |
| 15 | 6: York Centre | 138 | 1.63% | 19 | 13.77% |
| 16 | 17: Don Valley North | 127 | 1.50% | 12 | 9.45% |
| 17 | 15: Don Valley West | 113 | 1.33% | 4 | 3.54% |
| 18 | 21: Scarborough Centre | 102 | 1.20% | 6 | 5.88% |
| 19 | 22: Scarborough-Agincourt | 94 | 1.11% | 16 | 17.02% |
| 20 | 1: Etobicoke North | 86 | 1.01% | 4 | 4.65% |
| 21 | 25: Scarborough-Rouge Park | 85 | 1.00% | 4 | 4.71% |
| 22 | 7: Humber River-Black Creek | 74 | 0.87% | 5 | 6.76% |
| 23 | 16: Don Valley East | 73 | 0.86% | 16 | 21.92% |
| 24 | 24: Scarborough-Guildwood | 73 | 0.86% | 4 | 5.48% |
| 25 | 23: Scarborough North | 66 | 0.78% | 1 | 1.52% |

## Top 15 Condominium towers

Filtered strictly to multi-unit Condominium towers (no private house street addresses). Ranked by Condominium-tagged registrations; the final column also shows total registrations at the same street address including units self-reported as Apartment or other types.

| Rank | Tower Address | Ward | Condo STRs | % of City | % of Condo STRs | All STRs at Address |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | 251 JARVIS ST | Toronto Centre | 267 | 3.14% | 7.57% | 286 |
| 2 | 300 FRONT ST W | Spadina-Fort York | 238 | 2.80% | 6.74% | 254 |
| 3 | 21 ICEBOAT TERR | Spadina-Fort York | 188 | 2.21% | 5.33% | 200 |
| 4 | 14 YORK ST | Spadina-Fort York | 188 | 2.21% | 5.33% | 194 |
| 5 | 101 PETER ST | Spadina-Fort York | 154 | 1.81% | 4.36% | 165 |
| 6 | 12 YORK ST | Spadina-Fort York | 139 | 1.64% | 3.94% | 145 |
| 7 | 155 YORKVILLE AVE | University-Rosedale | 137 | 1.61% | 3.88% | 140 |
| 8 | 151 DAN LECKIE WAY | Spadina-Fort York | 128 | 1.51% | 3.63% | 148 |
| 9 | 65 BREMNER BLVD | Spadina-Fort York | 76 | 0.90% | 2.15% | 79 |
| 10 | 231 FORT YORK BLVD | Spadina-Fort York | 75 | 0.88% | 2.13% | 77 |
| 11 | 832 BAY ST | University-Rosedale | 74 | 0.87% | 2.10% | 83 |
| 12 | 215 FORT YORK BLVD | Spadina-Fort York | 68 | 0.80% | 1.93% | 71 |
| 13 | 55 BREMNER BLVD | Spadina-Fort York | 68 | 0.80% | 1.93% | 68 |
| 14 | 30 NELSON ST | Spadina-Fort York | 67 | 0.79% | 1.90% | 73 |
| 15 | 955 BAY ST | Toronto Centre | 67 | 0.79% | 1.90% | 71 |

## Condo-tower concentration metrics

### By strict Condominium-tagged STR threshold

| Threshold (Condo STRs per Building) | Buildings | Condo STRs | % of Condo STRs | % of City STRs |
| --- | ---: | ---: | ---: | ---: |
| 10+ STRs | 57 | 2,889 | 81.86% | 34.03% |
| 50+ STRs | 17 | 2,054 | 58.20% | 24.19% |
| 100+ STRs | 8 | 1,439 | 40.78% | 16.95% |
| 200+ STRs | 2 | 505 | 14.31% | 5.95% |

### By top-N Condominium tower share

| Cohort | Condo STRs | % of Condo STRs | % of City STRs | All STRs at Same Addresses (% of City) |
| --- | ---: | ---: | ---: | ---: |
| Top 10 towers | 1,590 | 45.06% | 18.73% | 1,688 (19.88%) |
| Top 15 towers | 1,934 | 54.80% | 22.78% | 2,054 (24.19%) |
| Top 20 towers | 2,186 | 61.94% | 25.75% | 2,321 (27.34%) |

### Whole-building threshold check (including Apartment-tagged rows at modal Condominium towers)

| Threshold (All STRs at Condo Tower) | Buildings | Total STRs | % of City STRs |
| --- | ---: | ---: | ---: |
| 10+ STRs | 57 | 3,081 | 36.29% |
| 50+ STRs | 18 | 2,238 | 26.36% |
| 100+ STRs | 8 | 1,532 | 18.04% |
| 200+ STRs | 3 | 740 | 8.72% |

## Data caveats and methodological limits

- Legal registered floor only: only active, City-registered short-term rentals appear in this dataset. Unregistered or non-compliant listings on booking platforms are absent, so these counts give the legal registered floor of short-term rental supply.
- Active snapshot only: the registry publishes current active registrations without nightly prices, occupancy rates, nights booked, or host revenue. Registration timing is inferred only from the STR-YYMM prefix in operator_registration_number.
- Principal-residence host structure: multiple rows sharing a condominium tower street address are separate principal-residence unit registrations filed by different hosts, which does not imply a single commercial operator.
- Self-reported property_type overlap at condo towers: some hosts inside high-rise condominium buildings select 'Apartment' instead of 'Condominium' (for example, 251 JARVIS ST has 270 rows tagged Condominium and 19 rows tagged Apartment, 289 total). Both strict Condominium counts and whole-building totals are reported for top condo towers.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
