# Toronto Street Litter Bins, 311 Overflow, and the 2027 Astral Cliff

**Pull timestamp (UTC):** `2026-12-22T03:00:27Z`
**Attribution:** Contains information licensed under the Open Government Licence - Toronto.
**Notice:** Independent civic research, not affiliated with or endorsed by the City of Toronto.

## Headline findings

1. **2,501 WR5 bins are missing from Toronto Open Data:** The SWMS GM staff report (`2027.EX1.2`, Nov 17, 2026, Attachment 1) reports **2,501** 2024-generation metal `WR5` litter bins deployed as of July 2026 (`23.9%` of 10,472 bins). Six days later, the Nov 23, 2026 Open Data refresh (`litter-bin-collection-frequency`, `10,469` rows) still records **0 `WR5` bins** and overcounts legacy 2007 plastic `WR1`/`WR2` bins by **+2,518** (`7,658` vs `5,140`).
2. **1 in 10 bins citywide (and 1 in 5 downtown) are `Temporarily Removed`:** Citywide, **1,112 of 10,469** bins (**10.62%**) are `Temporarily Removed` and not collected (representing **5,552** uncollected weekly bin-stops still listed in `DAYS SERVICED`). Inside the downtown core (`Queen` to `College`, `Spadina` to `Yonge`), **59 of 297 bins (19.9%)** are temporarily removed; Ward 10 (`Spadina-Fort York`) leads Toronto at **19.4%**.
3. **The 99.94% reliability denominator masks an 11.4x ward gap:** SWMS Attachment 3 reports `2,016` overflowing-bin 311 calls (Jan-Oct 2026) vs `2,058` (Jan-Oct 2025). Raw 311 CSVs verify `1,840` (Jan-Oct 2026) and `2,051` (Jan-Oct 2025). Dividing by ~2.05M citywide collections yields `99.94%`, while per-capita overflow complaints range **11.4x** from Ward 13 (`Toronto Centre`, `22.7/10k`) and Ward 10 (`Spadina-Fort York`, `20.9/10k`) down to Ward 17 (`Don Valley North`, `2.0/10k`). Even normalizing per **100 existing street bins**, Ward 13 (`48.2`) and Ward 10 (`49.8`) suffer **5.5x to 6.1x** the overflow call rate of suburban wards like Ward 1 (`8.9`) and Ward 17 (`8.2`).
4. **Dec 9-10 Council vote (`2027.EX1.2`) split cleanly along ward waste stress:** On Coun. Holyday's motion to examine extending Astral's contract (`Defeated 7-13`), the **7 councillors voting In Favour** represent suburban wards with a mean of **4.79 overflowing-bin calls/10k** (and **15.84 per 100 existing bins**). The **12 ward councillors voting Opposed** represent wards averaging **9.66/10k** (**1.53x** higher per 100 bins; two-sided permutation `p = 0.1656`).
5. **Single-depot geography (`Ellesmere Yard`, Scarborough) vs bin center of mass:** The `$438.4M` 10-year operational plan (`$4,685`/existing bin/year for inspection, cleaning, and replacement, excluding existing waste collection) proposes deploying ~60 trucks and 105 SWMS FTEs from a single depot at `2000 Midland Ave` (Ward 21). That depot sits **13.72 km** from the collection-weighted centroid of Toronto's litter bins and **15.74 km** from Sankofa Square; **51.9%** of all existing bins sit more than 15 km away.

## 1. Three-Way Inventory Schism: Staff Report vs Transportation Services vs SWMS Open Data

| Asset Type | Year | Material | Liners | Staff Report (Jul 2026) | Transp. Open Data (Nov 24) | SWMS Open Data (Nov 23) | Delta (SWMS - Report) |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| WR1 | 2007 | Plastic | 1 litter, 1 recycling | 2,188 | 2,719 | 3,185 | +997 |
| WR2 | 2007 | Plastic | 1 litter, 2 recycling | 2,952 | 3,742 | 4,473 | +1,521 |
| WR3 | 2013 | Metal (slimmer) | 1 litter, 1 recycling | 475 | 475 | 486 | +11 |
| WR4 | 2015 | Metal (slimmer) | 1 litter, 2 recycling | 2,356 | 2,334 | 2,325 | -31 |
| WR5 | 2024 | Metal (14-in openings) | 2 litter, 1 recycling | 2,501 | 1,187 | 0 | -2,501 |

## 2. Multi-Year 311 Street-Waste Verification (2023-2026)

| Year | Window | All SWMS (Jan-Oct) | SWMS Recycling (Jan-Oct) | Overflowing Litter Bin (Jan-Oct) | Sidewalk Litter (Jan-Oct) | Road Dumping (Jan-Oct) | MLS Wrong Set-Out (Jan-Oct) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2023 | `2023-01-01` to `2023-12-31` | 112,341 | 18,765 | 1,687 | 1,315 | 3,603 | 1,947 |
| 2024 | `2024-01-01` to `2024-12-31` | 131,039 | 20,251 | 1,755 | 1,714 | 5,359 | 2,102 |
| 2025 | `2025-01-01` to `2025-12-31` | 142,510 | 23,285 | 2,051 | 2,038 | 6,023 | 2,306 |
| 2026 | `2026-01-01` to `2026-11-30` | 112,841 | 692 | 1,840 | 2,141 | 6,278 | 2,671 |

## 3. Dec 9-10 Council Vote (`2027.EX1.2`, Holyday Astral-Extension Motion 7-13) vs Ward Metrics

| Metric (2026 YTD) | 7 Wards Voting In Favour (Extend Astral) | 12 Wards Voting Opposed (Do Not Extend) | Ratio (Opposed / In Favour) | Permutation p (2-sided) |
| --- | ---: | ---: | ---: | ---: |
| Overflowing Litter Bin / 10k residents | 4.79 (med 4.03) | 9.66 (med 6.8) | 2.02x | `0.0976` |
| Overflowing Litter Bin / 100 existing bins | 15.84 (med 13.98) | 24.18 (med 21.34) | 1.53x | `0.1656` |
| Sidewalk Litter / 10k residents | 6.58 (med 5.62) | 10.62 (med 8.64) | 1.61x | `0.22` |
| Road-Allowance Dumping / 10k residents | 11.55 (med 10.39) | 36.28 (med 26.85) | 3.14x | `0.016` |
| Temporarily Removed Bins (%) | 9.07 (med 9.24) | 9.15 (med 7.27) | 1.01x | `0.9717` |
| Existing Bins per Ward (mean) | 346.71 (med 344.0) | 421.0 (med 425.5) | 1.21x | `0.1504` |
| 7-Day Serviced Bin Share (%) | 7.29 (med 0.4) | 36.81 (med 30.3) | 5.05x | `0.0485` |
| Mean Distance from Ellesmere Yard (km) | 13.93 (med 11.26) | 14.41 (med 15.54) | 1.03x | `0.8894` |

## 4. All 25 Wards: Bins, Removals, 2026 YTD 311 Overflow, and Dec 9 Vote

| Ward | Councillor (Dec 2026) | Existing Bins | Removed (%) | 7-Day (%) | Overflow 311 | /10k | /100 Bins | Dumping /10k | EX1.2 Extend Astral Vote |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 13 Toronto Centre | Curran Stikuts | 550 | 74 (11.86%) | 59.6% | 265 | 22.66 | 48.18 | 86.72 | Opposed |
| 10 Spadina-Fort York | Ausma Malik | 568 | 137 (19.43%) | 96.5% | 283 | 20.9 | 49.82 | 70.9 | Opposed |
| 11 University-Rosedale | Mike Layton | 510 | 97 (15.98%) | 84.5% | 166 | 16.21 | 32.55 | 64.36 | Opposed |
| 14 Toronto-Danforth | Sara Ehrhardt | 438 | 58 (11.69%) | 70.5% | 153 | 14.63 | 34.93 | 34.72 | Opposed |
| 08 Eglinton-Lawrence | Mike Colle | 370 | 80 (17.78%) | 11.6% | 110 | 9.58 | 29.73 | 18.2 | Absent |
| 04 Parkdale-High Park | Diana Chan McNally | 400 | 32 (7.41%) | 27.5% | 89 | 8.5 | 22.25 | 28.17 | Opposed |
| 18 Willowdale | Lily Cheng | 312 | 15 (4.59%) | 26.9% | 92 | 7.85 | 29.49 | 15.37 | In Favour |
| 19 Beaches-East York | Nate Erskine-Smith | 352 | 27 (7.12%) | 52.3% | 77 | 7.1 | 21.88 | 25.53 | Opposed |
| 22 Scarborough-Agincourt | Nick Mantas | 237 | 47 (16.55%) | 0.0% | 71 | 6.85 | 29.96 | 11.57 | Absent |
| 03 Etobicoke-Lakeshore | Amber Morley | 577 | 30 (4.94%) | 33.1% | 91 | 6.5 | 15.77 | 16.58 | Opposed |
| 12 Toronto-St. Paul's | Josh Matlow | 365 | 52 (12.47%) | 14.5% | 73 | 6.4 | 20.0 | 12.27 | Absent |
| 15 Don Valley West | Rachel Chernos Lin | 275 | 28 (9.24%) | 22.9% | 59 | 5.84 | 21.45 | 10.39 | In Favour |
| 20 Scarborough Southwest | Parthi Kandavel | 307 | 28 (8.36%) | 13.7% | 60 | 5.45 | 19.54 | 24.62 | Absent |
| 06 York Centre | James Pasternak | 415 | 35 (7.78%) | 0.0% | 58 | 5.4 | 13.98 | 16.11 | In Favour |
| 09 Davenport | Alejandra Bravo | 436 | 26 (5.63%) | 17.7% | 51 | 4.87 | 11.7 | 39.15 | Opposed |
| 24 Scarborough-Guildwood | Paul Ainslie | 221 | 11 (4.74%) | 0.0% | 46 | 4.48 | 20.81 | 15.28 | Opposed |
| 16 Don Valley East | Jon Burnside | 252 | 44 (14.86%) | 0.4% | 38 | 4.03 | 15.08 | 8.69 | In Favour |
| 21 Scarborough Centre | Michael Thompson | 344 | 46 (11.79%) | 0.0% | 41 | 3.68 | 11.92 | 14.61 | In Favour |
| 01 Etobicoke North | Vincent Crisanti | 470 | 61 (11.49%) | 0.0% | 42 | 3.65 | 8.94 | 8.69 | In Favour |
| 25 Scarborough-Rouge Park | Neethan Shan | 282 | 12 (4.08%) | 0.0% | 37 | 3.65 | 13.12 | 20.3 | Opposed |
| 23 Scarborough North | Shaun Chen | 303 | 35 (10.36%) | 0.0% | 34 | 3.62 | 11.22 | 14.04 | Opposed |
| 07 Humber River-Black Creek | Anthony Perruzza | 338 | 77 (18.55%) | 0.0% | 37 | 3.33 | 10.95 | 16.1 | Absent |
| 02 Etobicoke Centre | Stephen Holyday | 359 | 14 (3.75%) | 0.8% | 36 | 3.07 | 10.03 | 7.0 | In Favour |
| 05 York South-Weston | Chiara Padovani | 415 | 29 (6.53%) | 0.0% | 33 | 2.85 | 7.95 | 19.62 | Opposed |
| 17 Don Valley North | Shelley Carroll | 260 | 17 (6.14%) | 0.0% | 22 | 1.95 | 8.46 | 9.15 | Absent |

## 5. Statistical Correlations Across All 25 Wards

| X Variable | Y Variable | Pearson r (p) | Spearman rho (p) |
| --- | --- | ---: | ---: |
| `removed_pct` | `overflow_per_10k` | +0.447 (`p=0.0234`) | +0.381 (`p=0.062`) |
| `removed_pct` | `overflow_per_100_existing_bins` | +0.463 (`p=0.0206`) | +0.404 (`p=0.0497`) |
| `existing_bins_per_10k` | `overflow_per_10k` | +0.641 (`p=0.0003`) | +0.459 (`p=0.0234`) |
| `existing_bins_per_10k` | `sidewalk_litter_per_10k` | +0.636 (`p=0.0004`) | +0.658 (`p=0.0004`) |
| `existing_7day_pct` | `overflow_per_100_existing_bins` | +0.799 (`p=0.0001`) | +0.724 (`p=0.0001`) |
| `bia_share_pct` | `overflow_per_100_existing_bins` | +0.574 (`p=0.0026`) | +0.475 (`p=0.0182`) |
| `mean_km_from_ellesmere` | `existing_bins` | +0.698 (`p=0.0002`) | +0.758 (`p=0.0001`) |
| `mean_km_from_ellesmere` | `overflow_per_10k` | +0.133 (`p=0.5316`) | +0.089 (`p=0.6679`) |
| `wrong_setout_mls_per_10k` | `overflow_per_10k` | -0.386 (`p=0.0583`) | -0.477 (`p=0.0164`) |

## Caveats and methodological boundaries

- **311 is customer-initiated demand, not a complete physical litter census:** As the U of T Trash Team submission (`communicationfile-219518.pdf`) notes, physical litter transects and 311 reporting measure different things. Downtown resident-normalized rates (`/10k`) also reflect daytime commuter, student, and visitor foot traffic; normalizing per `100 existing street bins` provides a non-resident cross-check.
- **2026 Circular Materials Blue Box structural break:** Residential Blue Box recycling transitioned from the City to Circular Materials on January 1, 2026. Total SWMS 311 counts in 2026 are not directly comparable to 2023-2025 without excluding residential recycling request types.
- **Council term transition:** Toronto's 2026 municipal election seated a new Council in November 2026. `2027.EX1.2` (Dec 9-10, 2026) reflects the 2026-2030 Council roster; `2026.IA36.1` (Feb 4, 2026) reflects the prior 2022-2026 Council.
- **Civic Lens scope:** `civic-lens.ca` is a secondary index linking back to City of Toronto minutes PDFs; primary financial and technical figures in this study are verified directly against City `backgroundfile-*.pdf` attachments and CKAN raw CSV/ZIP rows.
