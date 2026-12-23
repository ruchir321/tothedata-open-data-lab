# Bench Audit Evidence: DineSafe Toronto Aggregate Inspection Audit (Zero-Defamation Rollup)

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T04:23:38Z`)
- **Dataset:** `dinesafe` (package `b6b4f3fb-2e2c-47e7-931d-b87d22806948`), resource `af0f5b8a-4b73-4a50-8781-65e949792b40` (`Dinesafe.csv`, CKAN `last_modified`: `2026-12-22T08:19:23.783431`, raw rows: **135,168**, SHA-256 `5721bcf5d3da0c605e81a0ab4d21a5a77814f6c0fbcae658ad97f906a9de9197`)
- **Inspection window:** `2023-11-10` to `2026-12-21`
- **Zero-defamation guardrail:** Strictly aggregate by status, severity, infraction category, year, and Toronto FSA. Zero individual restaurant names, addresses, phone numbers, or establishment IDs appear in this receipt.
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers (deduplicated inspection level)

- **Inspection universe:** **21,067** unique food establishments across **90,522** unique inspections (deduplicated from **135,168** raw infraction-level rows)
- **True inspection-level outcomes:** **Pass 93.83%** (84,940), **Conditional Pass 6.06%** (5,490), **Closed 0.1%** (91)
- **Mandatory row-level inflation trap:** Counting raw CSV rows without deduplicating `(estId, inspectionDate)` inflates Conditional Pass from **6.06%** to **16.22%** (**2.68x** distortion) because Conditional Pass visits log multiple infraction rows
- **Latest status per establishment:** Of **21,067** establishments, **99.57%** (20,976) hold a current Pass, **0.41%** (87) Conditional Pass, and **0.02%** (4) Closed on their most recent recorded inspection
- **Infraction severity distribution (all 135,168 rows):** No infraction (**55,780**, 41.27%), Minor (**48,895**, 36.17%), Significant (**26,675**, 19.73%), Crucial (**3,818**, 2.82%)
- **Court fines recorded:** **285** infraction rows with positive fines totaling **$170,497.50** (mean **$598.24** per fined infraction)

## Deduplication audit: raw rows vs. unique inspections vs. latest establishment status

| Unit of Analysis | Total | Pass (%) | Conditional Pass (%) | Closed (%) |
| --- | ---: | ---: | ---: | ---: |
| Raw CSV rows (infraction-level) | 135,168 | 83.36% | 16.22% | 0.42% |
| **Unique Inspections (`estId` + `inspectionDate`)** | **90,522** | **93.83%** | **6.06%** | **0.10%** |
| Latest Status per Unique Establishment | 21,067 | 99.57% | 0.41% | 0.02% |

## Yearly inspection outcomes (2024 to 2026)

| Year | Unique Inspections | Pass (%) | Conditional Pass (%) | Closed (%) | Crucial Infractions |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2023 | 3,022 | 95.00% | 5.00% | 0.00% | 100 |
| 2024 | 26,148 | 94.66% | 5.26% | 0.08% | 1,063 |
| 2025 | 28,615 | 93.86% | 6.03% | 0.12% | 1,226 |
| 2026 | 32,737 | 93.04% | 6.84% | 0.11% | 1,429 |

## Top 12 aggregate deficiency categories (all logged infractions)

| Rank | Deficiency Category | Infraction Rows | Share of Infractions | Crucial Rows |
| ---: | --- | ---: | ---: | ---: |
| 1 | 5C. Proper maintenance / washing of rooms (including washrooms) | 30,511 | 38.43% | 0 |
| 2 | 05. MAINTENANCE / SANITATION OF NON-FOOD CONTACT SURFACES / EQUIPMENT | 18,415 | 23.20% | 0 |
| 3 | 3A. Separate and convenient hand washing sink(s) | 4,420 | 5.57% | 0 |
| 4 | 03. EMPLOYEE HYGIENE AND HANDWASHING | 3,007 | 3.79% | 157 |
| 5 | 04. MAINTENANCE / SANITATION OF FOOD CONTACT SURFACES / UTENSILS / EQUIPMENT | 2,908 | 3.66% | 0 |
| 6 | 2C. Proper utensils/equipment and/or procedures used to ensure | 2,708 | 3.41% | 0 |
| 7 | 02. FOOD PROTECTED FROM CONTAMINATION | 2,223 | 2.80% | 826 |
| 8 | 4C. Provision and proper use of sinks and supplies for manual | 1,853 | 2.33% | 0 |
| 9 | 4D. Properly equipped / maintained mechanical washer for | 1,825 | 2.30% | 0 |
| 10 | 5B. Accurate indicating and easily readable thermometers | 1,672 | 2.11% | 0 |
| 11 | 8A. Adequate pest control | 1,409 | 1.77% | 0 |
| 12 | 08. PEST CONTROL | 1,221 | 1.54% | 0 |

## Top 10 Toronto FSAs by Conditional Pass + Closed rate (min 500 inspections, aggregate only)

| Rank | FSA | Inspections | Pass (%) | Conditional Pass (%) | Closed (%) | Non-Pass (%) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | `M9N` | 829 | 84.08% | 15.44% | 0.48% | 15.92% |
| 2 | `M6A` | 1,419 | 89.43% | 10.36% | 0.21% | 10.57% |
| 3 | `M1V` | 2,153 | 90.34% | 9.66% | 0.00% | 9.66% |
| 4 | `M5M` | 646 | 90.56% | 9.13% | 0.31% | 9.44% |
| 5 | `M4C` | 1,049 | 90.66% | 9.25% | 0.10% | 9.34% |
| 6 | `M4P` | 978 | 90.90% | 9.10% | 0.00% | 9.10% |
| 7 | `M3M` | 607 | 90.94% | 8.73% | 0.16% | 8.90% |
| 8 | `M1K` | 670 | 91.19% | 8.51% | 0.30% | 8.81% |
| 9 | `M6M` | 992 | 91.23% | 8.77% | 0.00% | 8.77% |
| 10 | `M1J` | 633 | 91.31% | 8.37% | 0.32% | 8.69% |

## Data-trap audit and caveats

- **Row-level vs. inspection-level inflation:** Dinesafe.csv emits one row per observed infraction (or 1 row if zero infractions). Counting raw rows (135,168) inflates Conditional Pass from 6.06% (5,490 of 90,522 inspections) to 16.22% (21,926 rows).
- **Conflicting statuses within same inspection:** 0 inspections had >1 status on the same date.
- **Rolling 3-year window:** The live Dinesafe.csv feed holds a rolling window from 2023-11-10 to 2026-12-21 (roughly 3 years); 2023 is partial (Nov-Dec only) and should not be compared to full calendar years.

## Caveats

- Strict zero-defamation policy: Individual restaurant names, street addresses, phone numbers, and establishment IDs are completely excluded from this audit. All figures are citywide, yearly, category, or high-volume FSA (>=500 inspections) aggregates.
- Re-inspection dynamics: Establishments receiving a Conditional Pass or Closure undergo mandatory rapid re-inspection (usually within 24 to 48 hours), so inspection-level Pass totals include follow-up clearance visits.
- Rolling publication window: Live Dinesafe.csv contains roughly 3 years of active records; older historical records live in the separate historical archive.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
