# Bench Audit Evidence: City of Toronto PCard Expenditures Audit (Normalized Divisions and Merchant Chains)

## Provenance and pull metadata

- **Pull date:** `2026-12-23` (UTC timestamp `2026-12-23T04:26:01Z`)
- **Dataset:** `pcard-expenditures` (package `ebc3f9c2-2f80-4405-bf4f-5fb309581485`), resource `24b9c441-e6e6-4f81-aea0-315f613c1e6e` (`PCard Expenses.csv`, CKAN `last_modified`: `2026-11-24T18:13:05.824443`, rows: **866,457**, SHA-256 `06f54137bb17d2916a4eedf5de829ebc65d8ce632f7fcdcba60c91609e15a933`)
- **Transaction window:** `2010-02-24` to `2026-07-31`
- **Licence attribution:** Contains information licensed under the Open Government Licence - Toronto.
- **Non-affiliation:** Independent analysis, not affiliated with or endorsed by the City of Toronto.

## Headline verified numbers

- **All-time transaction universe:** **866,457** purchasing-card transactions (**866,456** valid amounts; **1** null) totaling **$254,714,805.24** net spend (gross positive charges: **$261,105,399.49**; negative refunds/reversals: **$-6,390,594.25** across **16,831** rows)
- **Extreme right skew (median vs. mean):** Median transaction is **$91.54** (positive-charge median **$95.91**), whereas the mean is **$293.97** (**3.21x** the median; p75 = **$272.16**, p90 = **$717.64**, p99 = **$2,969.19**)
- **Latest full calendar year (2025):** **81,116** transactions totaling **$28,587,561.42** (**+14.04%** vs. 2024's $25,069,082.98); 2026 YTD (through `2026-07-31`): **52,012** transactions totaling **$17,947,199.92**
- **Division normalization impact:** Raw `Division` holds **138** distinct strings (including **13,686** rows spelled `FACILITIES MANAGEMENT DIVISON` and Parks split between `PARKS, FORESTRY & RECREATION` and `PARKS AND RECREATION`), consolidated to **132** canonical divisions
- **Top Merchant Category (all-time net spend):** **Government Services - Not Elsewhere Clas** at **$23,604,546.20** (**9.27%** of net spend across 22,594 transactions)
- **Top Merchant Chain (normalized store numbers):** **HOME DEPOT** at **$11,911,606.81** across **68,771** transactions

## Annual PCard spend trajectory (2015 to 2026 YTD)

| Year | Transactions | Net Spend (CAD) | Median Txn (CAD) | Mean Txn (CAD) |
| ---: | ---: | ---: | ---: | ---: |
| 2015 | 47,151 | $11,535,158.40 | $75.70 | $244.64 |
| 2016 | 51,204 | $13,633,962.69 | $87.72 | $266.27 |
| 2017 | 54,063 | $15,355,511.06 | $89.61 | $284.03 |
| 2018 | 57,987 | $17,005,292.64 | $90.78 | $293.26 |
| 2019 | 61,307 | $17,887,246.85 | $90.35 | $291.77 |
| 2020 | 45,792 | $16,496,691.44 | $101.59 | $360.25 |
| 2021 | 43,063 | $15,255,674.93 | $112.99 | $354.26 |
| 2022 | 61,307 | $20,311,799.33 | $110.28 | $331.31 |
| 2023 | 72,220 | $24,217,449.45 | $107.62 | $335.33 |
| 2024 | 75,758 | $25,069,082.98 | $101.69 | $330.91 |
| 2025 | 81,116 | $28,587,561.42 | $106.16 | $352.43 |
| 2026 | 52,012 | $17,947,199.92 | $107.34 | $345.06 |

## Top 12 Merchant Type categories by net spend (all-time)

| Rank | Merchant Type Description | Transactions | Net Spend (CAD) | Share of Spend | Median (CAD) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 1 | Government Services - Not Elsewhere Clas | 22,594 | $23,604,546.20 | 9.27% | $135.60 |
| 2 | Home Supply Warehouse | 110,035 | $17,727,763.92 | 6.96% | $82.81 |
| 3 | Industrial Supplies Not Elsewhere Classi | 35,615 | $12,974,676.41 | 5.09% | $177.36 |
| 4 | Grocery Stores, Supermarkets | 103,755 | $8,234,183.01 | 3.23% | $43.84 |
| 5 | Hardware Stores | 36,882 | $8,167,929.51 | 3.21% | $101.67 |
| 6 | Business Services - Not Elsewhere Classi | 12,187 | $6,506,971.72 | 2.55% | $211.93 |
| 7 | Direct Marketing - Catalog Merchants | 5,901 | $5,059,545.25 | 1.99% | $566.15 |
| 8 | Computer Network/Information Services | 58,875 | $4,570,119.77 | 1.79% | $64.29 |
| 9 | Organizations, Membership - Not Elsewher | 6,548 | $3,999,136.32 | 1.57% | $372.90 |
| 10 | Lawn and Garden Supply Stores | 10,031 | $3,959,419.49 | 1.55% | $213.59 |
| 11 | Sporting Goods Stores | 7,831 | $3,591,978.39 | 1.41% | $265.21 |
| 12 | Commercial Equipment Not Elsewhere Class | 5,588 | $3,564,054.63 | 1.40% | $344.06 |

## Top 10 normalized divisions by net spend (all-time)

| Rank | Normalized Division | Transactions | Net Spend (CAD) | Share of Spend |
| ---: | --- | ---: | ---: | ---: |
| 1 | PARKS, FORESTRY & RECREATION (COMBINED) | 432,300 | $97,376,484.84 | 38.23% |
| 2 | TORONTO WATER | 69,330 | $21,469,985.21 | 8.43% |
| 3 | FLEET SERVICES | 7,069 | $20,505,177.83 | 8.05% |
| 4 | ECONOMIC DEVELOPMENT & CULTURE | 57,682 | $19,693,544.34 | 7.73% |
| 5 | FACILITIES MANAGEMENT | 47,930 | $11,842,401.80 | 4.65% |
| 6 | SHELTER, SUPPORT & HOUSING ADMINISTRATION | 16,080 | $9,814,842.36 | 3.85% |
| 7 | PUBLIC HEALTH | 21,262 | $8,222,573.38 | 3.23% |
| 8 | SENIORS SERVICES & LONG-TERM CARE | 23,454 | $6,411,471.60 | 2.52% |
| 9 | FIRE SERVICES | 16,087 | $6,352,234.75 | 2.49% |
| 10 | TORONTO PARAMEDIC SERVICES | 11,619 | $5,892,239.38 | 2.31% |

## Top 10 normalized merchant chains by net spend (store-number consolidated)

| Rank | Normalized Merchant Chain | Transactions | Net Spend (CAD) | Share of Spend |
| ---: | --- | ---: | ---: | ---: |
| 1 | HOME DEPOT | 68,771 | $11,911,606.81 | 4.68% |
| 2 | AMAZON / AMZN | 59,967 | $6,993,186.73 | 2.75% |
| 3 | MTO RUS - SO LAKESHORE | 1,885 | $6,459,814.22 | 2.54% |
| 4 | MTO RUS SERVICEONTARIO | 1,162 | $5,070,691.45 | 1.99% |
| 5 | CANADIAN TIRE | 38,717 | $5,005,644.87 | 1.97% |
| 6 | ULINE | 5,682 | $4,969,575.36 | 1.95% |
| 7 | WALMART | 33,195 | $3,547,201.13 | 1.39% |
| 8 | PAYPAL (AGGREGATOR) | 6,105 | $3,197,913.07 | 1.26% |
| 9 | MTO TSD SO TO DANFORTH | 520 | $2,878,791.07 | 1.13% |
| 10 | COSTCO WHOLESALE | 12,782 | $2,601,976.18 | 1.02% |

## Data-trap audit and caveats

- **Offsetting $2.36M reversal anomaly:** The single largest positive transaction ($2,358,738.54, count=1) is matched by an exact offsetting negative credit ($-2,358,738.54, count=1). Across the full file, 16,831 negative refund/reversal rows total $-6,390,594.25; gross positive spend ($261,105,399.49) must be distinguished from net spend ($254,714,805.24).
- **Division typo & reorganization split:** Raw Division strings contain 138 values, including 13,686 rows misspelled as 'FACILITIES MANAGEMENT DIVISON' and a 2024 Parks reorganization splitting 'PARKS, FORESTRY & RECREATION' and 'PARKS AND RECREATION'. Deterministic normalization consolidates them to 132 canonical division buckets.
- **Store-number merchant fragmentation:** Raw Merchant Name strings contain 105,308 distinct values because retail chains embed store numbers (for example 'LOWES #02640*' or 'HOME DEPOT #7001'). Regex stem consolidation reduces this to 38,085 normalized merchant labels and reveals true chain-level spend.
- **Foreign-currency billing & blank currency rows:** 15,990 transactions originated in non-CAD currencies (primarily USD, EUR, GBP) before CAD settlement; 2,947 rows leave Transaction Currency blank while still reporting CAD settlement amounts.

## Caveats

- Aggregate institutional vendors and categories only: No cardholder names exist in the City dataset, and no individual employee or small business is singled out for misconduct.
- Operational procurement context: Municipal PCards cover routine low-value field operations (hardware supplies for Parks and Toronto Water, groceries for Seniors Services and Long-Term Care homes, library materials, and utility/software fees), explaining the low $91.54 median transaction.
- 2026 YTD is partial: The latest CKAN snapshot covers transactions through July 2026; compare complete calendar years (through 2025) for annual totals.

## Attribution

Contains information licensed under the Open Government Licence - Toronto.
