# Episode 6 Evidence: The RentSafeTO 75% Score Trap (RentSafeTO Apartment Building Evaluations)

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T00:06:09Z`)
- **2023 to current dataset:** `apartment-building-evaluation` (package `4ef82789-e038-44ef-a478-a8f3590c3eb1`), resource `7fa98ab2-7412-43cd-9270-cb44dd75b573` (`Apartment Building Evaluations 2023 - current.csv`, CKAN `last_modified`: `2026-12-22T09:35:00.611582`, raw rows: **7,162**, unique RSNs: **3,612**, SHA-256 `b567051af6a1e83c1d33a82ebbabb2771aa95d51158c410b5967654be05e4c02`)
- **Pre-2023 legacy dataset:** `apartment-building-evaluation`, resource `979fb513-5186-41e9-bb23-7b5cc6b89915` (`Pre-2023 Apartment Building Evaluations.csv`, CKAN `last_modified`: `2026-11-23T20:03:45.173891`, raw rows: **11,760**, unique RSNs: **3,513**, SHA-256 `9ddfb28db7d3545340ad60ab3c2e2791dc2faf3dca053e02eccf9fb247219b8d`)
- **Official 25-ward reference:** `ward-profiles-25-ward-model`, resource `ea4cc466-bd4d-40c6-a616-7abfa9d7398f` (`25-WardNames-Numbers`, SHA-256 `607e50ce67532853e47c1ce793c7310dcd348c7d5fb013e963668994f03f2d5b`)
- **Evaluation date windows:** 2023+ `2023-06-05` to `2026-12-17`; Pre-2023 `2017-09-13` to `2023-05-30`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers

- **2023+ deduplicated building universe:** **3,612** unique apartment buildings (`RSN`) covering **330,292** confirmed rental units (deduplicated from **7,162** raw evaluation rows / 650,753 naive unit sum)
- **Why a 75% score is a trap:** Under the 2023+ rubric, the median building scores **92.0** (mean **90.94**, p25 **88.0**, p75 **96.0**, p90 **98.0**). Only **121** of 3,612 buildings (**3.35%**, 8,246 units) score **<= 75**, giving a 75 score a midpoint percentile rank of **3.02** (bottom 3.35% of Toronto apartment buildings)
- **Score inflation at the top:** **2,455** buildings (**67.97%**, 236,275 units) score **90 or higher**, while only **244** (**6.76%**) score below 80 and only **2** (0.06%) hit the <= 50 Building Audit threshold
- **Paired 2023 rubric jump:** Across **3,445** identical buildings evaluated under both rubrics, scores jumped by a median of **+10.0 points** (mean **+10.21**), from a Pre-2023 median of **81.0** to **92.0**; **86.33%** of buildings saw their score rise
- **Common-area blind spot:** All **50** rubric items inspect exteriors, common areas, or 8 administrative logs/plans (0 inside-unit items). **96.51%** of buildings score a perfect 3/3 on `COMMON AREA PESTS`, **97.72%** score 3/3 on `ELEVATOR MAINTENANCE`, and **87.76%** have zero reactive penalty

## Deduplication audit: raw evaluations vs. latest per unique RSN

| Cohort | Rows / Buildings | Min | p05 | p10 | p25 | Median | Mean | p75 | p90 | Max | <= 75 (%) | < 80 (%) | >= 90 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023+ RAW (all rows) | 7,162 | 11 | 75.0 | 79.0 | 85.0 | 91.0 | 89.17 | 95.0 | 97.0 | 100 | 414 (5.78%) | 796 (11.11%) | 4,120 (57.53%) |
| **2023+ DEDUP (latest RSN)** | **3,612** | **11** | **78.0** | **82.0** | **88.0** | **92.0** | **90.94** | **96.0** | **98.0** | **100** | **121 (3.35%)** | **244 (6.76%)** | **2,455 (67.97%)** |
| Pre-2023 DEDUP (latest RSN) | 3,513 | 41 | 66.0 | 69.0 | 74.0 | 81.0 | 80.54 | 87.0 | 92.0 | 100 | 975 (27.75%) | 1,559 (44.38%) | 556 (15.83%) |
| All-time 2017-2026 DEDUP | 3,680 | 11 | 76.0 | 81.0 | 87.0 | 92.0 | 90.59 | 96.0 | 98.0 | 100 | 163 (4.43%) | 300 (8.15%) | 2,460 (66.85%) |

## Score distribution buckets (2023+ latest evaluation per unique RSN)

| Score Bucket | Buildings | Building Share | Confirmed Units | Unit Share |
| --- | ---: | ---: | ---: | ---: |
| 0-50 (Building Audit threshold) | 2 | 0.06% | 32 | 0.01% |
| 51-65 | 5 | 0.14% | 532 | 0.16% |
| 66-70 | 21 | 0.58% | 1,438 | 0.44% |
| 71-75 | 93 | 2.57% | 6,244 | 1.89% |
| 76-79 | 123 | 3.41% | 8,663 | 2.62% |
| 80-84 | 301 | 8.33% | 26,125 | 7.91% |
| 85-89 | 612 | 16.94% | 50,983 | 15.44% |
| 90-94 | 1,224 | 33.89% | 108,256 | 32.78% |
| 95-100 | 1,231 | 34.08% | 128,019 | 38.76% |

## Property type split (2023+ latest evaluation per unique RSN)

| Property Type | Buildings | Confirmed Units | Median | Mean | p10 | <= 75 (%) | < 80 (%) | >= 90 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| PRIVATE | 3,046 | 262,689 | 93.0 | 90.95 | 81.0 | 114 (3.74%) | 219 (7.19%) | 2,079 (68.25%) |
| TCHC | 326 | 47,566 | 91.5 | 90.52 | 83.0 | 2 (0.61%) | 11 (3.37%) | 208 (63.8%) |
| SOCIAL HOUSING | 240 | 20,037 | 93.0 | 91.45 | 82.9 | 5 (2.08%) | 14 (5.83%) | 168 (70.0%) |

## Year-by-year evaluation scores across rubric eras (2017 to 2026)

| Rubric | Eval Year | Evaluations | Median Score | Mean Score | <= 75 (%) | >= 90 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pre-2023 | 2017 | 3,005 | 65.0 | 65.54 | 89.08% | 0.30% |
| Pre-2023 | 2018 | 751 | 68.0 | 67.99 | 75.90% | 0.67% |
| Pre-2023 | 2019 | 3,051 | 76.0 | 75.77 | 46.54% | 7.54% |
| Pre-2023 | 2020 | 1,473 | 78.0 | 77.10 | 39.10% | 4.62% |
| Pre-2023 | 2021 | 1,471 | 78.0 | 76.69 | 40.04% | 5.23% |
| Pre-2023 | 2022 | 1,987 | 81.0 | 80.88 | 27.08% | 20.28% |
| Pre-2023 | 2023 | 22 | 89.0 | 88.36 | 13.64% | 50.00% |
| 2023+ | 2023 | 1,749 | 89.0 | 87.57 | 8.63% | 48.03% |
| 2023+ | 2024 | 1,805 | 89.0 | 87.16 | 7.87% | 45.71% |
| 2023+ | 2025 | 1,731 | 93.0 | 91.07 | 2.83% | 68.98% |
| 2023+ | 2026 | 1,877 | 92.0 | 90.86 | 3.84% | 67.18% |

## Common-area evaluation sub-scores (2023+ rubric, 0 to 3 scale)

All 50 scored items in the 2023+ RentSafeTO proactive evaluation inspect building exteriors, common areas (lobbies, hallways, stairwells, parking, garbage rooms, elevators), or the presence of 8 administrative logs/plans. Zero rubric items score conditions inside tenant apartments (in-unit heat, plumbing, mold, or in-unit pests).

### Featured common-area vs. tenant-pain-point sub-scores

| Sub-Score Item | Category | Evaluated Buildings | Mean (of 3.0) | Perfect 3/3 (%) | Score <= 1 (%) |
| --- | --- | ---: | ---: | ---: | ---: |
| `PARKING AREAS` | physical_common_area | 3,222 (89.2%) | 2.163 | 36.69% | 20.30% |
| `BUILDING EXTERIOR` | physical_common_area | 3,602 (99.72%) | 2.231 | 37.95% | 14.85% |
| `INT. HALLWAY - WALLS / CEILING` | physical_common_area | 3,601 (99.7%) | 2.293 | 45.43% | 16.08% |
| `STAIRWELL - WALLS AND CEILING` | physical_common_area | 3,604 (99.78%) | 2.411 | 53.36% | 12.18% |
| `GARBAGE/COMPACTOR ROOM` | physical_common_area | 1,643 (45.49%) | 2.645 | 70.97% | 6.27% |
| `LOBBY - WALLS AND CEILING` | physical_common_area | 3,523 (97.54%) | 2.784 | 81.58% | 3.12% |
| `LOBBY FLOORS` | physical_common_area | 3,524 (97.56%) | 2.837 | 85.78% | 2.01% |
| `PEST CONTROL LOG` | administrative_log_or_plan | 3,612 (100.0%) | 2.841 | 91.56% | 6.53% |
| `COMMON AREA PESTS` | physical_common_area | 3,612 (100.0%) | 2.956 | 96.51% | 0.83% |
| `ELEVATOR MAINTENANCE` | physical_common_area | 2,190 (60.63%) | 2.969 | 97.72% | 0.73% |

## Top 10 wards by share of buildings scoring <= 75 (2023+ dedup)

| Rank | Ward | Buildings | Confirmed Units | Median | Mean | <= 75 (%) | >= 90 (%) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 11: University-Rosedale | 149 | 13,744 | 91.0 | 89.22 | 13 (8.72%) | 88 (59.06%) |
| 2 | 14: Toronto-Danforth | 151 | 9,985 | 92.0 | 89.56 | 13 (8.61%) | 100 (66.23%) |
| 3 | 24: Scarborough-Guildwood | 78 | 12,515 | 90.0 | 89.17 | 5 (6.41%) | 42 (53.85%) |
| 4 | 18: Willowdale | 47 | 7,222 | 93.0 | 90.91 | 3 (6.38%) | 33 (70.21%) |
| 5 | 9: Davenport | 95 | 6,859 | 89.0 | 87.71 | 6 (6.32%) | 47 (49.47%) |
| 6 | 5: York South-Weston | 238 | 18,354 | 89.0 | 88.05 | 15 (6.30%) | 115 (48.32%) |
| 7 | 21: Scarborough Centre | 136 | 11,835 | 90.0 | 88.85 | 7 (5.15%) | 73 (53.68%) |
| 8 | 20: Scarborough Southwest | 163 | 13,186 | 91.0 | 89.83 | 7 (4.29%) | 100 (61.35%) |
| 9 | 7: Humber River-Black Creek | 103 | 15,116 | 92.0 | 90.74 | 4 (3.88%) | 69 (66.99%) |
| 10 | 13: Toronto Centre | 214 | 29,436 | 92.0 | 90.15 | 7 (3.27%) | 132 (61.68%) |

## Data integrity audit and caveats

- **Malformed `YEAR EVALUATED` rows in 2023+ CSV:** 1 (`{'202510': 1}`)
- **Rows where `CURRENT BUILDING EVAL SCORE != PROACTIVE + REACTIVE`:** 1
- **Blank `YEAR_EVALUATED` rows in Pre-2023 CSV:** 2,009 (all resolved via `EVALUATION_COMPLETED_ON`)
- **Bylaw scope check (2023+ dedup):** 0 buildings with < 3 storeys; 0 buildings with < 10 units

- Purpose-built rental scope only: RentSafeTO applies exclusively to purpose-built apartment buildings with 3 or more storeys and 10 or more rental units (3,612 unique buildings / 330,292 units in the 2023+ dataset). Condominium rentals, basement apartments, houses, duplexes, and small walk-ups are excluded.
- Common-area and paperwork rubric: Proactive RentSafeTO scores measure exterior and common-area conditions plus 8 administrative binder/log requirements (pest control log, maintenance log, cleaning log, vital service plan, etc.). Inspectors do not enter individual tenant units during proactive evaluations, so inside-unit heating failures, plumbing leaks, mold, or in-unit pests are not captured in the proactive score (96.51% of buildings score a perfect 3/3 on Common Area Pests).
- 2023 rubric shift: Comparing 2023+ scores directly against pre-2023 scores mixes two different grading rubrics. Across 3,445 identical buildings evaluated under both rubrics, scores jumped by a median of +10.0 points (mean +10.21) under the 2023+ rubric, pushing the citywide median from 81 to 92 and making a score of 75 sit in the bottom 3.35% (3rd percentile).
- Deduplication required: Lower-scoring buildings are re-inspected more often. Analyzing raw 2023+ rows (7,162) instead of latest evaluation per unique RSN (3,612) inflates the share of <= 75 scores from 3.35% to 5.78% and nearly doubles confirmed unit counts from 330,292 to 650,753.
- Zero single-building defamation guardrail: All individual street addresses and building-level RSN identifiers are stripped from published findings; all metrics are aggregated by score tier, property type, or municipal ward.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
