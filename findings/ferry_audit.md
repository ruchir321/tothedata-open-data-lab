# Bench Audit Evidence: Toronto Island Ferry Ticket Counts Audit: Seasonality, Sales Gaps, and Hourly Bottlenecks

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T04:26:02Z`)
- **Dataset:** `toronto-island-ferry-ticket-counts` (package `000ec8ae-1231-49ca-b6f8-6eb35b74a7ee`), resource `6c8e7ce0-1961-4c11-ba89-9db5deda88c0` (`Toronto Island Ferry Ticket Counts.csv`, CKAN `last_modified`: `2026-12-23T03:18:30.874934`, rows: **288,582**, SHA-256 `c6a9e2f736fabf67631e1a6f43cf23c5af8ffe8f511d2d60dec78dbea9018cf1`)
- **Time coverage:** `2015-05-01T13:30:00` to `2026-12-22T21:30:00` (15-minute buckets)
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers

- **All-time totals (2015 to 2026):** **14,661,746** tickets sold vs. **14,452,216** tickets redeemed across **288,582** 15-minute intervals (net unredeemed/timing gap: **209,530** tickets; redemption-to-sales ratio: **98.57%**)
- **Latest full calendar year (2025):** **1,525,849** redemptions vs. **1,513,483** sales (redemption/sales ratio **100.82%**); 2026 YTD (through `2026-12-22`): **1,660,350** redemptions vs. **1,683,886** sales
- **Extreme seasonal cliff (2025):** Peak summer months (Jul + Aug) recorded **746,085** redemptions (48.9% of the entire year!) versus **37,046** in Jan + Feb, a **20.14x** crossing surge
- **Peak summer departure bottleneck (2025 Jun to Aug):** Peak boarding redemption hour is **11:00** (11.92% of summer boardings), and ticket sales peak at **12:00** across the 11:00 to 14:00 midday terminal crush
- **Weekend vs. weekday crush (2025 Jun to Aug):** Average Saturday/Sunday summer day handles **16,183** redemptions versus **8,445** on weekdays (**1.92x**)
- **Single-day record (all-time):** **2026-08-03** (Monday) logged **27,885** redemptions and **28,990** sales

## Annual sales vs. redemptions (2015 to 2026)

| Year | 15-Min Buckets | Ticket Sales | Redemptions | Sales - Redemptions | Redemption / Sales |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 14,995 | 1,189,620 | 978,707 | +210,913 | 82.27% |
| 2016 | 23,240 | 1,518,428 | 1,425,779 | +92,649 | 93.90% |
| 2017 | 22,101 | 682,346 | 698,861 | -16,515 | 102.42% |
| 2018 | 24,665 | 1,463,589 | 1,493,560 | -29,971 | 102.05% |
| 2019 | 24,670 | 1,249,725 | 1,278,505 | -28,780 | 102.30% |
| 2020 | 22,741 | 366,606 | 374,546 | -7,940 | 102.17% |
| 2021 | 25,231 | 782,368 | 773,040 | +9,328 | 98.81% |
| 2022 | 25,733 | 1,346,659 | 1,349,778 | -3,119 | 100.23% |
| 2023 | 26,295 | 1,491,473 | 1,502,883 | -11,410 | 100.77% |
| 2024 | 26,261 | 1,373,563 | 1,390,358 | -16,795 | 101.22% |
| 2025 | 26,240 | 1,513,483 | 1,525,849 | -12,366 | 100.82% |
| 2026 | 26,410 | 1,683,886 | 1,660,350 | +23,536 | 98.60% |

## 2025 monthly seasonality (full calendar year)

| Month | Sales | Redemptions | Share of 2025 Redemptions | Avg Daily Redemptions |
| --- | ---: | ---: | ---: | ---: |
| `2025-01` | 14,059 | 17,129 | 1.12% | 552.5 |
| `2025-02` | 16,558 | 19,917 | 1.31% | 711.3 |
| `2025-03` | 23,790 | 27,205 | 1.78% | 877.6 |
| `2025-04` | 56,079 | 58,770 | 3.85% | 1,959.0 |
| `2025-05` | 118,338 | 116,854 | 7.66% | 3,769.5 |
| `2025-06` | 243,932 | 239,766 | 15.71% | 7,992.2 |
| `2025-07` | 370,626 | 365,303 | 23.94% | 11,784.0 |
| `2025-08` | 385,275 | 380,782 | 24.96% | 12,283.3 |
| `2025-09` | 162,632 | 166,671 | 10.92% | 5,555.7 |
| `2025-10` | 81,714 | 85,523 | 5.60% | 2,758.8 |
| `2025-11` | 25,551 | 29,496 | 1.93% | 983.2 |
| `2025-12` | 14,929 | 18,433 | 1.21% | 594.6 |

## 2025 summer (Jun to Aug) hourly bottleneck profile

| Hour (Local) | Summer Sales | Summer Redemptions | Share of Summer Redemptions | Sales / Redemption Ratio |
| ---: | ---: | ---: | ---: | ---: |
| `00:00` | 5,217 | 2 | 0.00% | 2608.50x |
| `01:00` | 2,159 | 0 | 0.00% | N/A |
| `02:00` | 802 | 0 | 0.00% | N/A |
| `03:00` | 503 | 0 | 0.00% | N/A |
| `04:00` | 336 | 0 | 0.00% | N/A |
| `05:00` | 593 | 1 | 0.00% | 593.00x |
| `06:00` | 3,396 | 2,753 | 0.28% | 1.23x |
| `07:00` | 12,229 | 4,963 | 0.50% | 2.46x |
| `08:00` | 30,179 | 15,824 | 1.61% | 1.91x |
| `09:00` | 61,858 | 64,545 | 6.55% | 0.96x |
| `10:00` | 77,835 | 88,887 | 9.02% | 0.88x |
| `11:00` | 104,204 | 117,558 | 11.92% | 0.89x |
| `12:00` | 105,177 | 115,699 | 11.74% | 0.91x |
| `13:00` | 101,819 | 109,404 | 11.10% | 0.93x |
| `14:00` | 101,146 | 106,042 | 10.76% | 0.95x |
| `15:00` | 87,232 | 91,891 | 9.32% | 0.95x |
| `16:00` | 74,464 | 77,765 | 7.89% | 0.96x |
| `17:00` | 60,261 | 59,816 | 6.07% | 1.01x |
| `18:00` | 51,649 | 51,471 | 5.22% | 1.00x |
| `19:00` | 38,721 | 36,613 | 3.71% | 1.06x |
| `20:00` | 27,708 | 21,026 | 2.13% | 1.32x |
| `21:00` | 21,133 | 10,901 | 1.11% | 1.94x |
| `22:00` | 16,838 | 4,979 | 0.51% | 3.38x |
| `23:00` | 14,374 | 5,711 | 0.58% | 2.52x |

## Data-trap audit and caveats

- **15-minute batch/event spike trap:** 31 intervals exceed 1,500 redemptions in 15 minutes (max = 7,216 at 2023-08-15T20:15:00), exceeding single-vessel boarding capacity and reflecting queued scanner batch syncs or multi-vessel/special-event surges.
- **Redemptions exceeding sales in several years:** In multiple calendar years (including 2018, 2019, 2022, 2023, 2024, and 2025), recorded redemptions slightly exceed recorded ticket sales (~100.5% to 102%) because multi-ride season passes, online tickets bought in a prior period, and complimentary/exempt scans count as redemptions without matching point-of-sale rows.
- **Zero-row intervals omitted:** The feed only logs 15-minute intervals with non-zero ticket activity (~26,200 intervals/year out of 35,040 possible 15-minute slots); daily averages must divide by calendar days in the period, not row counts.

## Caveats

- Outbound-only ticketing: Ferry tickets cover a round trip and are scanned only at the Jack Layton Ferry Terminal (city-side departure); return trips from the Toronto Islands are not scanned.
- 2017 Lake Ontario flooding and 2020 COVID-19 closures: Sharp historical dips in 2017 (698,861 redemptions) and 2020 (374,546 redemptions) reflect documented island park closures.
- No route breakdown: The real-time ticket-count feed aggregates Centre Island, Hanlan's Point, and Ward's Island ferries together.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
