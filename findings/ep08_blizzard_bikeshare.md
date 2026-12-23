# Episode 8 Evidence: Blizzard Bike Share: Who Rides Bike Share Toronto on the Coldest Days of the Year

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T04:27:37Z`)
- **2025 full-year dataset:** `bike-share-toronto-ridership-data` (package `7e876c24-177c-4605-9cef-e50dd74c617f`), resource `dedb033b-b6e9-45d1-baa4-836d1e0c7f1b` (`bikeshare-ridership-2025.zip`, CKAN `last_modified`: `2026-12-22T11:01:56`, raw rows: **7,812,520**, clean rider trips: **7,792,568**, SHA-256 `516b1ade12f1551d8b75a42a495885e85130b6c48c85c39d132b907a398e1c62`)
- **2026 YTD dataset:** `bike-share-toronto-ridership-data`, resource `6124836d-a7ce-4f95-82ea-105fecaecd1a` (`bikeshare-ridership-2026.zip`, CKAN `last_modified`: `2026-12-22T11:02:09`, raw rows: **6,830,174**, clean rider trips: **6,807,505**, window `2026-01-01 00:00:26` to `2026-09-30 23:59:47`, SHA-256 `95f9ca97f8859378ba582819785d1274e45a19c67c9bc56ef705178f6d119a75`)
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers (2025 full year + 2026 YTD winter check)

- **2025 total ridership:** **7,792,568** verified rider trips (**7,812,520** raw rows before filtering **19,952** zero-second, sub-60s, or >24h maintenance/glitch rows)
- **Winter vs. summer chasm (2025):** Median summer day (Jun to Aug) logged **37,135.0** trips versus **6,419.0** on a median winter day (Dec, Jan, Feb), a **5.79x** seasonal swing
- **Lowest snowstorm/freeze day in 2025:** **2025-02-16** (Sunday) still recorded **158** verified trips (**2.46%** of a median winter day; **90.51%** Annual Members), compared with the 2025 summer peak of **48,705** trips on **2025-06-14**
- **2026 winter freeze check:** Lowest day in 2026 YTD (`2026-01-26`, Monday) recorded **237** trips
- **Winter riders are hardcore commuters on classic pedal bikes:** Annual Members account for **91.15%** of 2025 winter trips versus **65.91%** in summer, while E-Bike (`EFIT` + `EFIT G5`) share drops to **4.27%** in winter versus **20.42%** in summer (consistent with seasonal e-bike battery fleet reduction in sub-zero months)
- **#1 winter start station (2025):** **Bay St / College St (East Side)** with **4,892** winter trips

## 2025 monthly ridership and powertrain split

| Month | Clean Trips | Trips/Day | Classic (ICONIC) | E-Bike (EFIT/G5) | E-Bike Share | Member Share | Mean Min |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `2025-01` | 202,434 | 6,530.1 | 192,544 | 9,890 | 4.89% | 92.21% | 11.29 |
| `2025-02` | 125,065 | 4,466.6 | 119,863 | 5,202 | 4.16% | 92.60% | 12.31 |
| `2025-03` | 311,489 | 10,048.0 | 286,388 | 25,101 | 8.06% | 87.35% | 12.49 |
| `2025-04` | 470,439 | 15,681.3 | 364,058 | 106,381 | 22.61% | 80.06% | 14.49 |
| `2025-05` | 698,102 | 22,519.4 | 525,012 | 173,090 | 24.79% | 73.16% | 16.56 |
| `2025-06` | 978,193 | 32,606.4 | 755,496 | 222,697 | 22.77% | 67.56% | 18.28 |
| `2025-07` | 1,189,749 | 38,379.0 | 951,387 | 238,362 | 20.03% | 65.87% | 18.43 |
| `2025-08` | 1,162,755 | 37,508.2 | 943,796 | 218,959 | 18.83% | 64.55% | 18.39 |
| `2025-09` | 1,059,948 | 35,331.6 | 859,369 | 200,579 | 18.92% | 69.98% | 16.49 |
| `2025-10` | 869,568 | 28,050.6 | 683,027 | 186,541 | 21.45% | 74.09% | 14.90 |
| `2025-11` | 509,764 | 16,992.1 | 393,987 | 115,777 | 22.71% | 82.53% | 12.34 |
| `2025-12` | 215,062 | 6,937.5 | 207,002 | 8,060 | 3.75% | 89.32% | 11.73 |

## 10 lowest-ridership winter days in 2025 (blizzard / extreme cold floor)

| Rank | Date | Day | Clean Trips | E-Bike Share | Member Share | Mean Duration (min) |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | `2025-02-16` | Sunday | 158 | 7.59% | 90.51% | 18.32 |
| 2 | `2025-02-17` | Monday | 486 | 5.97% | 93.21% | 21.99 |
| 3 | `2025-12-26` | Friday | 619 | 2.58% | 91.60% | 11.31 |
| 4 | `2025-02-15` | Saturday | 1,194 | 5.61% | 92.29% | 13.82 |
| 5 | `2025-02-13` | Thursday | 1,351 | 5.48% | 92.89% | 15.87 |
| 6 | `2025-02-18` | Tuesday | 1,366 | 2.49% | 94.66% | 19.75 |
| 7 | `2025-12-27` | Saturday | 1,366 | 2.78% | 91.51% | 13.55 |
| 8 | `2025-12-28` | Sunday | 1,426 | 2.81% | 90.32% | 11.73 |
| 9 | `2025-02-19` | Wednesday | 1,683 | 3.15% | 93.94% | 18.26 |
| 10 | `2025-02-20` | Thursday | 1,882 | 1.70% | 93.68% | 15.69 |

## 5 lowest-ridership winter days in 2026 YTD

| Rank | Date | Day | Clean Trips | E-Bike Share | Member Share | Mean Duration (min) |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | `2026-01-26` | Monday | 237 | 2.11% | 94.09% | 18.40 |
| 2 | `2026-01-15` | Thursday | 418 | 2.39% | 92.11% | 15.06 |
| 3 | `2026-01-25` | Sunday | 442 | 6.11% | 90.95% | 11.37 |
| 4 | `2026-01-27` | Tuesday | 635 | 6.46% | 92.60% | 18.11 |
| 5 | `2026-01-28` | Wednesday | 1,310 | 4.89% | 93.59% | 19.05 |

## Top 10 winter start stations (2025 Dec/Jan/Feb)

| Rank | Start Station | Winter Clean Trips | Winter Share | Summer Clean Trips |
| ---: | --- | ---: | ---: | ---: |
| 1 | Bay St / College St (East Side) | 4,892 | 0.90% | 13,959 |
| 2 | Bay St / Wellesley St W | 3,705 | 0.68% | 13,049 |
| 3 | Spadina Ave / Harbord St - SMART | 3,640 | 0.67% | 9,791 |
| 4 | Richmond St E / Yonge St | 3,513 | 0.65% | 13,324 |
| 5 | Widmer St / Adelaide St W - SMART | 3,369 | 0.62% | 16,948 |
| 6 | College St / Major St | 3,330 | 0.61% | 15,847 |
| 7 | King St W / Portland St - SMART | 3,096 | 0.57% | 15,610 |
| 8 | College St / Huron St | 3,077 | 0.57% | 10,914 |
| 9 | College Park - Yonge St Entrance | 3,062 | 0.56% | 12,423 |
| 10 | Dundas St E / Regent Park Blvd | 2,972 | 0.55% | 12,814 |

## Data-trap audit: zero-duration, maintenance trips, and fleet-label drift

- **Zero-second trips (2025):** **5,479** rows (`Trip_Duration == 0`)
- **Short <60s nonzero trips (2025):** **14,434** rows (total same-station <60s dock checks / immediate redocks: **2,191**)
- **Over-24h unreturned/outlier trips (2025):** **39** rows (`Trip_Duration > 86,400s`)
- **Missing End Station IDs (2025):** **6,761** rows
- **Fleet label drift (2025 vs 2026):** 2025 uses `['ICONIC', 'EFIT', 'EFIT G5']` (`EFIT` + `EFIT G5` for e-bikes), whereas 2026 YTD drops `EFIT G5` and introduces `ASTRO` (`{'ICONIC': 5295188, 'EFIT': 1444108, 'ASTRO': 68209}`).
- **Archive layout drift:** 2025 ZIP ships 12 monthly CSVs, whereas 2026 YTD ZIP ships 1 combined CSV.

## Caveats

- Trip-duration cleaning filter: Verified rider metrics exclude zero-second dock glitches, sub-60-second false starts or maintenance dock checks, and trips exceeding 24 hours (86,400 seconds). Raw counts are reported alongside clean counts for full auditability.
- No built-in weather column: Bike Share Toronto ridership CSVs omit temperature and snowfall columns. Lowest-ridership winter days capture the empirical winter ridership trough (typically major snowstorms or extreme cold alerts) as a ridership signal.
- 2026 YTD is partial-year: 2026 ridership stops at the latest published month in the CKAN archive; full-year seasonal ratios use complete calendar year 2025.
- Fleet model naming changed between 2025 (ICONIC, EFIT, EFIT G5) and 2026 (ICONIC, EFIT, ASTRO); ASTRO is tracked separately from EFIT e-bikes to avoid misclassifying fleet models.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
