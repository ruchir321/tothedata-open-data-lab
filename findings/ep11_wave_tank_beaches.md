# Episode 11 Evidence: The Wave Tank: Toronto Beach E. coli Water Quality, Thresholds, and Post-Rain Spikes

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T04:23:26Z`)
- **Water quality dataset:** `toronto-beaches-water-quality` (package `92b0de8f-1ada-44a7-84cf-adc04868e990`), resource `fa96223e-ccf8-4c0a-817b-6f5039311287` (`toronto-beaches-water-quality - 4326.csv`, CKAN `last_modified`: `2026-09-24T21:07:31.074748`, rows: **102,534**, valid E. coli rows: **98,991**, SHA-256 `0a697654e334968cc6b55df9e7b67beab14ba45ecce90073e27924a9795b91e9`)
- **Beach observations dataset:** `toronto-beaches-observations` (package `c8ce3e2f-935d-4ef6-ade2-27e08df239f2`), resource `42551dd8-a3c1-45fa-9e8b-674c43b4d3b7` (`toronto-beaches-observations.csv`, CKAN `last_modified`: `2026-09-07T21:05:25.543370`, rows: **20,270**, SHA-256 `1c7843c9e254347ed555d9e685a9fbe66c7460d4c93d987629a143114d090ecf`)
- **Date coverage:** Water quality `2007-06-03` to `2026-09-07` (19,790 daily beach geometric means across 10 beaches); observations `2008-05-24` to `2026-09-07`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers

- **2026 season SwimSafe rate (Toronto 100 CFU/100mL standard):** Across **1,095** sampled beach-days in 2026, **85.84%** met Toronto's strict `< 100 CFU/100mL` geometric mean standard (**155** advisory days), versus **91.6%** under the older/provincial `200 CFU/100mL` threshold (**92** advisory days)
- **2026 cleanest vs. most-posted beach:** **Gibraltar Point Beach** posted the highest SwimSafe rate at **97.27%** (3 advisories in 110 days), while **Marie Curtis Park East Beach** posted the lowest at **66.67%** (35 advisories, a **30.6 percentage-point** spread)
- **5-year modern baseline (2022 to 2026):** **85.45%** SwimSafe at 100 CFU/100mL across **5,305** beach-days; **Gibraltar Point Beach** leads (**96.09%**) and **Marie Curtis Park East Beach** trails (**67.37%**)
- **Threshold impact (100 vs. 200 CFU/100mL, all-time 2007 to 2026):** Lowering the posting cutoff from 200 to 100 CFU/100mL increases total advisory beach-days from **1,573** (7.95%) to **2,842** (14.36%), a **1.81x** increase in precautionary postings
- **Rain runoff effect (matched 2008 to 2026 observations):** After prior-day rainfall (`rain_prev_day == Yes`), advisory rates jump to **18.8%** (median E. coli **21.7** CFU/100mL) versus **11.59%** on dry prior days (median **16.4** CFU/100mL), a **1.62x** spike in SwimSafe failures

## 2026 beach-by-beach SwimSafe rankings (Toronto 100 vs. 200 CFU/100mL)

| Rank | Beach | Days Sampled | SwimSafe (<100) | Advisories (>=100) | SwimSafe (<200) | Median Geomean | Max Geomean |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | Gibraltar Point Beach | 110 | 97.27% | 3 | 99.09% | 13.5 | 216.1 |
| 2 | Hanlan's Point Beach | 110 | 95.45% | 5 | 97.27% | 10.0 | 741.0 |
| 3 | Woodbine Beaches | 110 | 90.91% | 10 | 95.45% | 15.2 | 1000.0 |
| 4 | Cherry Beach | 110 | 90.00% | 11 | 91.82% | 13.8 | 944.1 |
| 5 | Bluffer's Beach Park | 110 | 88.18% | 13 | 92.73% | 14.3 | 1000.0 |
| 6 | Kew Balmy Beach | 110 | 88.18% | 13 | 92.73% | 14.7 | 1000.0 |
| 7 | Centre Island Beach | 110 | 87.27% | 14 | 95.45% | 26.2 | 1000.0 |
| 8 | Ward's Island Beach | 110 | 83.64% | 18 | 88.18% | 12.8 | 1000.0 |
| 9 | Sunnyside Beach | 110 | 70.00% | 33 | 84.55% | 56.5 | 1000.0 |
| 10 | Marie Curtis Park East Beach | 105 | 66.67% | 35 | 78.10% | 38.2 | 1000.0 |

## 5-year beach-by-beach rankings (2022 to 2026)

| Rank | Beach | Days Sampled | SwimSafe (<100) | Advisories (>=100) | SwimSafe (<200) | Median Geomean |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | Gibraltar Point Beach | 511 | 96.09% | 20 | 98.24% | 13.2 |
| 2 | Hanlan's Point Beach | 522 | 94.25% | 30 | 97.13% | 13.2 |
| 3 | Cherry Beach | 545 | 93.58% | 35 | 95.78% | 13.2 |
| 4 | Woodbine Beaches | 546 | 91.03% | 49 | 95.42% | 17.9 |
| 5 | Ward's Island Beach | 526 | 90.68% | 49 | 93.54% | 12.5 |
| 6 | Bluffer's Beach Park | 535 | 88.97% | 59 | 94.21% | 16.4 |
| 7 | Kew Balmy Beach | 546 | 85.35% | 80 | 93.04% | 22.8 |
| 8 | Centre Island Beach | 517 | 79.50% | 106 | 91.88% | 33.1 |
| 9 | Sunnyside Beach | 536 | 67.54% | 174 | 82.09% | 60.4 |
| 10 | Marie Curtis Park East Beach | 521 | 67.37% | 170 | 80.23% | 44.8 |

## Rainfall and stormwater runoff impact (joined observations 2008 to 2026)

| Condition | Matched Beach-Days | SwimSafe (<100) | Advisory Rate (>=100) | Median Geomean |
| --- | ---: | ---: | ---: | ---: |
| Same-day rain = No | 11,639 | 90.44% | 9.56% | 15.7 |
| Same-day rain = Yes | 6,656 | 77.66% | 22.34% | 26.1 |
| Prior-day rain = No (t-1 dry) | 11,457 | 88.41% | 11.59% | 16.4 |
| Prior-day rain = Yes (t-1 rain) | 6,660 | 81.20% | 18.80% | 21.7 |

## Monthly seasonality across all beaches (2007 to 2026)

| Month | Beach-Days | SwimSafe (<100) | Advisory Rate (>=100) | Median Geomean |
| --- | ---: | ---: | ---: | ---: |
| May | 1,460 | 91.44% | 8.56% | 12.5 |
| June | 5,576 | 86.60% | 13.40% | 16.4 |
| July | 5,838 | 83.86% | 16.14% | 21.1 |
| August | 6,090 | 85.19% | 14.81% | 20.4 |
| September | 826 | 84.75% | 15.25% | 15.8 |

## Data-trap audit and caveats

- **Geometric mean vs. arithmetic mean trap:** Single-site samples reach up to 6,191,768 CFU/100mL. Using a naive arithmetic mean instead of the regulatory geometric mean inflates all-time >=100 CFU advisory beach-days from 2,842 to 3,696 (+854 false advisories).
- **Missing `eColi` rows:** 3,543 of 102,534 rows (3.46%) have blank eColi values (for example end-of-season Sept 16 collection placeholders) and must be excluded before log-transforming.
- **Multi-site daily aggregation:** Each beach is sampled across 5 to 6 spatial monitoring sites per day; raw row counts (~5x daily beach-days) must be aggregated to daily beach-level geometric means before computing SwimSafe rates.

## Caveats

- Toronto vs. Ontario threshold: Toronto Public Health issues SwimSafe beach advisories when the daily geometric mean reaches 100 E. coli CFU/100mL, stricter than Ontario's 200 CFU/100mL provincial guideline.
- Lab turnaround lag: E. coli samples require ~24 hours of laboratory incubation, so posted beach advisories often reflect water collected the previous morning.
- Summer swimming season only: Monitoring runs primarily June through early September (with occasional late-May samples); off-season water quality is not sampled.
- Blue Flag / localized factors: High-advisory beaches (such as Marie Curtis Park East near Etobicoke Creek and Sunnyside behind the Western Breakwall) reflect watershed stormwater runoff, restricted water circulation, and waterfowl presence.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
