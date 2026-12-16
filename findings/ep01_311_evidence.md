# Episode 1 Evidence: Toronto 311 Per-Capita Ward Map (2026 YTD)

## Provenance and pull metadata

- **Pull timestamp (UTC):** `2026-12-10T17:52:17Z`
- **311 dataset:** `311-service-requests-customer-initiated` (package `2e54bc0e-4399-4076-b717-351df5918ae7`), resource `99b7f283-7345-4f5a-a126-d078ed4f3419` (`311 Service Requests 2026`, CKAN `last_modified`: `2026-12-08T21:00:18`, SHA-256 `4aaaf3a739e16fce...`)
- **Ward population dataset:** `ward-profiles-25-ward-model` (package `6678e1a6-d25f-4dff-b2b7-aa8f042bc2eb`), resource `16a31e1d-b4d9-4cf0-b5b3-2e3937cb4121` (`2023-WardProfiles-2011-2021-CensusData`, sheet `2021 One Variable`, SHA-256 `2e01e86c0be60a11...`)
- **Ward names resource:** `ea4cc466-bd4d-40c6-a616-7abfa9d7398f` (`25-WardNames-Numbers`, SHA-256 `607e50ce67532853...`)
- **Verified 2026 date range:** `2026-01-01 00:21:51.0000000` to `2026-11-30 23:56:01.0000000` (11 months; `extrapolation_used: false`)

## Headline verified numbers

- **Total 2026 YTD requests (2026-01-01 to 2026-11-30):** **503,139**
- **Requests assigned to a 25-ward boundary:** **503,122** (100.00%)
- **Unassigned / blank ward requests:** **17** (0.00%)
- **Citywide rate (assigned requests / sum of 25 ward populations):** **1,822.1** per 10,000 residents (all requests / reported Toronto 2021 Census pop 2,761,285: **1,822.1** per 10,000)
- **Highest per-capita ward:** **Ward 14 (Toronto-Danforth)** at **2,934.1** per 10,000 (30,677 requests / 104,555 residents)
- **Lowest per-capita ward:** **Ward 7 (Humber River-Black Creek)** at **1,144.7** per 10,000 (12,729 requests / 111,200 residents)
- **Highest-to-lowest per-capita ratio:** **2.56x**

## Monthly volume (verified 2026 records)

| Month | Requests |
| --- | ---: |
| 2026-01 | 59,284 |
| 2026-02 | 45,807 |
| 2026-03 | 41,514 |
| 2026-04 | 43,770 |
| 2026-05 | 47,139 |
| 2026-06 | 51,710 |
| 2026-07 | 47,772 |
| 2026-08 | 44,125 |
| 2026-09 | 49,327 |
| 2026-10 | 39,153 |
| 2026-11 | 33,538 |

## Top 10 citywide service request types (2026 YTD)

| Rank | Service Request Type | Requests | Share of Total |
| ---: | --- | ---: | ---: |
| 1 | Road Pothole / Road Damage | 25,522 | 5.07% |
| 2 | Property Standards and Maintenance Violations | 19,328 | 3.84% |
| 3 | Residential Bin Lid Damaged | 17,541 | 3.49% |
| 4 | Injured - Wildlife | 15,150 | 3.01% |
| 5 | Pick up Dead Wildlife | 12,927 | 2.57% |
| 6 | General Pruning | 12,540 | 2.49% |
| 7 | Tree Emergency Clean-Up | 12,172 | 2.42% |
| 8 | Sidewalk Snow Clearing Required | 11,262 | 2.24% |
| 9 | Road Plowing Request | 10,933 | 2.17% |
| 10 | Amplified or Musical Instrument Noise | 7,854 | 1.56% |

## Ward-by-ward rankings (sorted by requests per 10,000 residents)

Standout over-indexed complaint uses `lift = ward_share / city_assigned_share` filtered to types with at least 50 requests in the ward and 200 assigned requests citywide.

| Per-10k Rank | Ward | Raw Requests | 2021 Pop | Req / 10k | Top Raw Complaint (Share) | Standout Over-Indexed Complaint (Lift, Ward Count) |
| ---: | --- | ---: | ---: | ---: | --- | --- |
| 1 | 14: Toronto-Danforth | 30,677 | 104,555 | 2,934.1 | Road Pothole / Road Damage (4.0%) | Animal Noise (5.85x, 870) |
| 2 | 11: University-Rosedale | 28,030 | 102,385 | 2,737.7 | Property Standards and Maintenance Violations (4.0%) | Traffic Signal Equipment - Graffiti Complaint (8.22x, 450) |
| 3 | 9: Davenport | 28,392 | 104,730 | 2,711.0 | Property Standards and Maintenance Violations (4.1%) | Residential - Garbage Night Collection - Not Picked Up (4.61x, 57) |
| 4 | 19: Beaches-East York | 26,525 | 108,500 | 2,444.7 | Road Plowing Request (5.5%) | Disabled Persons' Parking Space (3.35x, 52) |
| 5 | 4: Parkdale-High Park | 25,308 | 104,715 | 2,416.8 | Injured - Wildlife (4.3%) | Res / Garbage / Multiple Addresses Not Picked Up (3.52x, 173) |
| 6 | 8: Eglinton-Lawrence | 25,525 | 114,820 | 2,223.0 | Road Pothole / Road Damage (5.3%) | Restoration Related (2.46x, 98) |
| 7 | 12: Toronto-St. Paul's | 24,197 | 114,095 | 2,120.8 | Road Pothole / Road Damage (6.1%) | Multi-residential Front-end Loaded Organics Not Picked Up (2.70x, 56) |
| 8 | 20: Scarborough Southwest | 21,735 | 110,095 | 1,974.2 | Property Standards and Maintenance Violations (4.5%) | Multi-Tenant Houses Licensing and Violations (3.53x, 100) |
| 9 | 15: Don Valley West | 19,882 | 101,025 | 1,968.0 | Road Pothole / Road Damage (7.3%) | Res / Garbage / Not Picked Up (2.09x, 235) |
| 10 | 6: York Centre | 20,925 | 107,355 | 1,949.1 | Moving Motor Vehicle Noise (14.6%) | Moving Motor Vehicle Noise (18.64x, 3,053) |
| 11 | 3: Etobicoke-Lakeshore | 25,626 | 139,920 | 1,831.5 | Road Pothole / Road Damage (6.2%) | Culverts - Blocked (6.18x, 80) |
| 12 | 2: Etobicoke Centre | 21,095 | 117,200 | 1,799.9 | Road Pothole / Road Damage (5.4%) | Culverts - Blocked (7.32x, 78) |
| 13 | 5: York South-Weston | 20,541 | 115,675 | 1,775.8 | Property Standards and Maintenance Violations (5.0%) | Water Meter Strong Leak or Burst (2.19x, 67) |
| 14 | 13: Toronto Centre | 20,753 | 116,930 | 1,774.8 | Property Standards and Maintenance Violations (6.0%) | Biohazard Human Waste Removal (8.25x, 206) |
| 15 | 25: Scarborough-Rouge Park | 17,711 | 101,485 | 1,745.2 | Road Pothole / Road Damage (5.3%) | Boulevards-Grass Cutting (2.93x, 163) |
| 16 | 10: Spadina-Fort York | 22,414 | 135,400 | 1,655.4 | Amplified or Musical Instrument Noise (4.6%) | Staff Service - Complaint - 311 Toronto (22.45x, 582) |
| 17 | 21: Scarborough Centre | 17,582 | 111,560 | 1,576.0 | Road Pothole / Road Damage (4.9%) | Long Grass and Prohibited Plants on Private Property (2.38x, 571) |
| 18 | 24: Scarborough-Guildwood | 14,907 | 102,755 | 1,450.7 | Property Standards and Maintenance Violations (5.0%) | Election Signs (8.39x, 328) |
| 19 | 18: Willowdale | 15,249 | 117,130 | 1,301.9 | Road Pothole / Road Damage (6.2%) | Non-residential Garbage Bag/s Not Picked Up (5.48x, 52) |
| 20 | 1: Etobicoke North | 14,926 | 115,120 | 1,296.6 | Road Pothole / Road Damage (6.2%) | Residential Bin Wheel Damaged (3.34x, 140) |
| 21 | 16: Don Valley East | 11,617 | 94,335 | 1,231.5 | Road Pothole / Road Damage (8.4%) | Dead Animal On Expressway (7.08x, 58) |
| 22 | 23: Scarborough North | 11,530 | 94,025 | 1,226.3 | Road Pothole / Road Damage (9.1%) | Walkway Snow Clearing/Salting Request (4.46x, 54) |
| 23 | 22: Scarborough-Agincourt | 12,352 | 103,690 | 1,191.2 | Road Pothole / Road Damage (11.1%) | Multi-residential Front End Loaded Oversized Items Not Picked Up (3.19x, 199) |
| 24 | 17: Don Valley North | 12,894 | 112,590 | 1,145.2 | Road Pothole / Road Damage (4.8%) | Catch Basin - Debris / Litter (5.14x, 97) |
| 25 | 7: Humber River-Black Creek | 12,729 | 111,200 | 1,144.7 | Road Pothole / Road Damage (7.9%) | Stray - At Large (2.57x, 63) |

## Data caveats and methodological limits

- Partial-year 2026 window: records span 2026-01-01 to 2026-11-30 (11 complete months published on 2026-12-08). December 2026 is not included and no values are extrapolated.
- Unassigned wards: 17 of 503,139 requests (0.00%) have no 25-ward assignment (breakdown: {'Unknown': 17}). These are included in citywide totals and excluded from ward-level counts and lift denominators.
- Population denominator lag: Toronto Open Data's latest official 25-ward population table is the 2021 Census (population in private households: 2,761,285 citywide; sum of 25 rounded wards: 2,761,290). Fast-growing downtown and waterfront wards (e.g., Ward 10 Spadina-Fort York, Ward 13 Toronto Centre) have higher 2026 actual populations than in 2021, which inflates their 2026-per-2021-census rates relative to slower-growing wards.
- Reporting propensity bias: 311 measures resident and passerby reporting activity, not true underlying problem rates. Higher counts can reflect higher civic engagement, commuter/visitor foot traffic, or familiarity with 311 channels.
- Urban form and service scope bias: the dataset covers customer-initiated requests in only 6 of 45 City divisions (Solid Waste, Transportation, Toronto Water, Municipal Licensing & Standards, Environment/Climate/Forestry, Parks & Recreation) and represents a subset of 311 contacts. Curbside waste and tree complaints skew toward low-rise residential wards compared to high-rise condo/apartment wards.
