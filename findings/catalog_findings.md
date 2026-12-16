# Toronto Open Data: Row-Level Catalog Deep-Dive (Dec 12, 2026)

Every number below was computed directly from downloaded CKAN CSV/ZIP/XML rows (no metadata guesses, no extrapolations).

## Sprint summary

- **CKAN catalog scanned:** 557 total datasets (386 refreshed in 2025-2026)
- **Datasets downloaded & analyzed at row level:** 20 diverse civic datasets across `Getting Around`, `Your Block`, `Receipts`, and `Ask the Data`
- **Total rows crunched:** 11,747,206
- **Exclusions applied:** Trauma, homelessness, crime, and fatality datasets excluded per brand guardrails.

## Quick-reference matrix

| # | Pillar | Dataset Slug | Rows Analyzed | Exact Record Window | Headline Verified Stat |
|---|---|---|---:|---|---|
| 1 | Getting Around | `ttc-subway-delay-data` | 50,682 | 2025-01-01 to 2026-10-31 | Of 50,682 logged subway incidents (Jan 2025 to Oct 2026), 33,386 (65.9%) recorded 0 minutes of delay; the 1... |
| 2 | Getting Around | `ttc-streetcar-delay-data` | 25,882 | 2025-01-01 to 2026-10-31 | Streetcars accumulated 452,654 delay minutes (314.3 full days, nearly a full year!) across 20,090 nonzero i... |
| 3 | Getting Around | `ttc-bus-delay-data` | 112,771 | 2025-01-01 to 2026-10-31 | TTC buses racked up 2,429,865 delay minutes (1,687.4 days, equal to 4.62 YEARS of waiting!) across 98,214 n... |
| 4 | Getting Around | `bike-share-toronto-ridership-data` | 6,830,174 | 2026-01-01 00:00:26 to 2026-09-30 23:59:47 | In just the first 9 months of 2026 (Jan 1 to Sep 30), Torontonians took 6,830,174 Bike Share trips totallin... |
| 5 | Getting Around | `toronto-island-ferry-ticket-counts` | 287,859 | 2015-05-01 13:30:00 to 2026-12-11 17:45:00 | 2026 YTD ferry redemptions (1,651,363 through Dec 11) already surpassed full-year 2025 (1,525,849) by +125,... |
| 6 | Your Block | `licensed-dogs-and-cats` | 260,771 | 2023 to 2026 | Toronto has 68,874 licensed pets in 2026: 47,274 dogs (68.6%) vs 21,600 cats (31.4%). |
| 7 | Ask the Data | `licensed-dog-and-cat-names` | 2,800 | 2020 to 2026 | LUNA sweeps #1 for BOTH Toronto dogs (546) AND cats (231) in 2026. |
| 8 | Your Block | `street-tree-data` | 663,411 | Current snapshot (as of 2026-12-08) to 2026-12-08 | Toronto manages 663,411 street trees across 359 distinct species, with a median trunk diameter (DBH) of 15.... |
| 9 | Your Block | `toronto-beaches-water-quality` | 102,534 | 2007-06-03 to 2026-09-16 | In summer 2026, Island beaches dominated cleanliness: #1 Gibraltar Point Beach was safe to swim 97.3% of sa... |
| 10 | Ask the Data | `marriage-licence-statistics` | 596 | 2011-01 to 2026-10 | July 2025 (2025-07) set an ALL-TIME monthly record since 2011 with 2,317 marriage licences issued in a sing... |
| 11 | Your Block | `short-term-rentals-registration` | 8,558 | Active registry snapshot (2026-12-11) to 2026-12-11 | Toronto has 8,558 active registered short-term rentals as of Dec 11, 2026, and 44.0% (3,769) carry a 2026 r... |
| 12 | Your Block | `building-permits-active-permits` | 185,129 | 1987-04-08 to 2026-12-09 | Toronto's 'active' building permit file holds 185,129 open permits, of which 87,029 (47.0%) were applied fo... |
| 13 | Your Block | `apartment-building-evaluation` | 7,159 | 2023-06-05 to 2026-12-09 | Across 3,611 evaluated rental buildings (7,159 inspections covering 650,700 confirmed units since 2023), th... |
| 14 | Receipts | `parking-tickets` | 2,051,176 | 2025-01-01 to 2025-12-31 | Toronto issued 2,051,176 parking tickets in 2025 — 5,620 tickets EVERY DAY — totaling $164,705,020 in set f... |
| 15 | Receipts | `lobbyist-registry` | 142,800 | 2000-02-14 to 2026-12-11 | The registry tracks 14,716 subject-matter files (2,153 active) and 142,800 logged lobbying communications (... |
| 16 | Receipts | `pcard-expenditures` | 866,457 | 2010-02-24 to 2026-07-31 | City of Toronto staff made 866,457 purchasing-card transactions totalling $254,714,805 from 2010 to Jul 202... |
| 17 | Ask the Data | `library-visits` | 1,441 | 2012 to 2025 | Toronto Public Library logged 14,210,799 in-person visits in 2025, rebounding 2.6x from the 2020 lockdown t... |
| 18 | Ask the Data | `library-circulation` | 1,562 | 2012 to 2025 | Even as foot traffic stayed -17.6% below 2019, TPL circulation hit 31,185,648 borrows in 2025 — UP +1.7% ab... |
| 19 | Your Block | `dinesafe` | 131,914 | 2023-11-10 to 2026-12-10 | Across 88,596 unique inspections of 20,686 Toronto food establishments (Nov 2023 to Dec 2026), 93.9% earned... |
| 20 | Receipts | `members-of-toronto-city-council-meeting-attendance` | 13,530 | 2022-11-18 to 2026-11-10 | Across 13,530 session roll-calls in the 2022-2026 council term (Nov 2022 to Nov 2026), overall attendance w... |

---

## 1. TTC Subway Delay Data (`ttc-subway-delay-data`)

- **Pillar:** Getting Around
- **Resource ID:** `0b6e5c52-e993-46d6-8d74-8602ee224457` (`TTC Subway Delay Data since 2025.csv`)
- **Resource last_modified:** 2026-11-23T20:02:35.015801 (package refreshed: 2026-11-23 20:02:37.540436)
- **Rows analyzed:** 50,682
- **Exact record window:** `2025-01-01` to `2026-10-31`

### Verified findings
- Of 50,682 logged subway incidents (Jan 2025 to Oct 2026), 33,386 (65.9%) recorded 0 minutes of delay; the 17,296 real delays totalled 131,842 minutes (91.6 full days).
- #1 delay cause by frequency is DISORDERLY PATRON (SUDP: 2,054 delays, 12,907 mins), followed by PAA - NO TROUBLE FOUND (MUPAA: 1,396 false-alarm emergency pulls).
- Line 1 Yonge-University (70,491 mins across 9,411 delays) logged 26% more delay time than Line 2 Bloor-Danforth (55,815 mins).
- Worst single days in the window were back-to-back winter storm days: 2026-01-26 (2,871 delay mins across 52 incidents) and 2026-01-25 (2,713 mins).
- Peak delay hours are 5 PM (1,125 delays) and 8 AM (1,123), with 6 AM close behind (1,097 morning pull-out delays).

### Row-level data traps & caveats
- 33,386 of 50,682 rows (65.9%) have Min Delay = 0 (logged incidents with no recorded service gap); counting raw rows inflates delay counts dramatically.
- Station/location strings are free-text and unnormalized (e.g., mixed casing, 'STN' vs 'STATION', 'YU' line-wide entries) — top station counts must note string fragmentation.
- 25 incidents have Min Delay >= 180 minutes (max 900 mins), which heavily skew mean delay; median is 5.0 mins.
- Unmapped delay codes in code lookup table: 2,234 rows. Partial-year 2026 coverage ends 2026-10-31.

## 2. TTC Streetcar Delay Data (`ttc-streetcar-delay-data`)

- **Pillar:** Getting Around
- **Resource ID:** `cf2fdd12-6f0e-4644-aae7-0bbfc31df031` (`TTC Streetcar Delay Data since 2025.csv`)
- **Resource last_modified:** 2026-11-23T20:02:48.893739 (package refreshed: 2026-11-23 20:02:51.184874)
- **Rows analyzed:** 25,882
- **Exact record window:** `2025-01-01` to `2026-10-31`

### Verified findings
- Streetcars accumulated 452,654 delay minutes (314.3 full days, nearly a full year!) across 20,090 nonzero incidents from Jan 2025 to Oct 2026, more than 3.4x the subway's total delay minutes.
- 504 King (82,863 mins, avg 23.8m) and 501 Queen (79,923 mins, avg 22.2m) are #1 and #2, followed by 505 DUNDAS (63,976 mins).
- Unlike subways and buses, Saturday is the WORST day of the week for streetcar delays (3,185 incidents, 68,851 mins), ahead of Friday (3,055).
- Top 2 causes are ON DIVERSION (2,472 incidents, avg 45.2 mins each!) and UNSANITARY VEHICLE (2,455 incidents).

### Row-level data traps & caveats
- 5,792 of 25,882 rows (22.4%) have Min Delay = 0 (logged incidents with no recorded service gap); counting raw rows inflates delay counts dramatically.
- Station/location strings are free-text and unnormalized (e.g., mixed casing, 'STN' vs 'STATION', 'YU' line-wide entries) — top station counts must note string fragmentation.
- 206 incidents have Min Delay >= 180 minutes (max 999 mins), which heavily skew mean delay; median is 10.0 mins.
- Unmapped delay codes in code lookup table: 3,986 rows. Partial-year 2026 coverage ends 2026-10-31.

## 3. TTC Bus Delay Data (`ttc-bus-delay-data`)

- **Pillar:** Getting Around
- **Resource ID:** `b5725365-9252-4bfe-b6f4-cda7ddf74341` (`TTC Bus Delay Data since 2025.csv`)
- **Resource last_modified:** 2026-11-23T20:03:09.910027 (package refreshed: 2026-11-23 20:03:12.737324)
- **Rows analyzed:** 112,771
- **Exact record window:** `2025-01-01` to `2026-10-31`

### Verified findings
- TTC buses racked up 2,429,865 delay minutes (1,687.4 days, equal to 4.62 YEARS of waiting!) across 98,214 nonzero incidents between Jan 2025 and Oct 2026.
- Top delayed routes by total minutes: #1 52 LAWRENCE WEST (53,642 mins), #2 97 YONGE (51,028 mins, averaging a massive 52.2 mins per delay!), #3 29 DUFFERIN (49,020 mins).
- 'NO OPERATOR AVAILABLE' (TFCNO) alone caused 9,479 bus delays (139,524 mins, 96.9 days) — behind only generic 'OTHER' (18,233).
- KENNEDY STATION is the #1 bus delay bottleneck in Toronto (3,187 incidents, nearly double #2 KIPLING STATION at 1,642).

### Row-level data traps & caveats
- 14,557 of 112,771 rows (12.9%) have Min Delay = 0 (logged incidents with no recorded service gap); counting raw rows inflates delay counts dramatically.
- Station/location strings are free-text and unnormalized (e.g., mixed casing, 'STN' vs 'STATION', 'YU' line-wide entries) — top station counts must note string fragmentation.
- 1,752 incidents have Min Delay >= 180 minutes (max 999 mins), which heavily skew mean delay; median is 14.0 mins.
- Unmapped delay codes in code lookup table: 8,200 rows. Partial-year 2026 coverage ends 2026-10-31.

## 4. Bike Share Toronto Ridership Data (`bike-share-toronto-ridership-data`)

- **Pillar:** Getting Around
- **Resource ID:** `6124836d-a7ce-4f95-82ea-105fecaecd1a` (`bikeshare-ridership-2026.zip`)
- **Resource last_modified:** 2026-12-08T11:02:16 (package refreshed: 2026-12-08 11:02:27)
- **Rows analyzed:** 6,830,174
- **Exact record window:** `2026-01-01 00:00:26` to `2026-09-30 23:59:47`

### Verified findings
- In just the first 9 months of 2026 (Jan 1 to Sep 30), Torontonians took 6,830,174 Bike Share trips totalling 218.7 years of cumulative pedalling (avg 16.84 mins per trip).
- E-bikes (EFIT) accounted for 1,449,437 rides (21.2% of all trips), while Annual Members made 4,668,402 trips (68.3%) vs 2,161,772 Casual trips.
- Extreme weather contrast: the busiest day (2026-08-15) hit 50,240 rides, which is 204x higher than the quietest blizzard day (2026-01-26, just 246 hardcore winter cyclists!).
- Surprise #1 station in all of Toronto is Centre Island Ferry Dock (89,943 starts), nearly double #2 York St / Queens Quay W (48,345) — and the #1 route is a 40,221-trip Island loop.
- 5 PM is peak cycling hour (726,808 trips), with 4 PM to 7 PM dwarfing the 8 AM morning rush (428,615).

### Row-level data traps & caveats
- 22,655 trips (0.33%) lasted under 60 seconds (often faulty-bike re-docks or false starts), and 11,682 have <=0s duration.
- 12,951 trips (0.19%) have a missing End_Station_Name (unclosed or system-rebalanced trips).
- 226,214 trips (3.31%) start and end at the exact same station (especially waterfront leisure loops), which can dominate naive top-route lists unless filtered.
- 2026 file covers 2026-01-01 through 2026-09-30 (partial year; do not extrapolate December).

## 5. Toronto Island Ferry Ticket Counts (`toronto-island-ferry-ticket-counts`)

- **Pillar:** Getting Around
- **Resource ID:** `6c8e7ce0-1961-4c11-ba89-9db5deda88c0` (`Toronto Island Ferry Ticket Counts.csv`)
- **Resource last_modified:** 2026-12-11T23:26:24.179827 (package refreshed: 2026-12-11 23:26:27.345852)
- **Rows analyzed:** 287,859
- **Exact record window:** `2015-05-01 13:30:00` to `2026-12-11 17:45:00`

### Verified findings
- 2026 YTD ferry redemptions (1,651,363 through Dec 11) already surpassed full-year 2025 (1,525,849) by +125,514 riders (+8.2%).
- Extreme seasonal swing: in 2025, summer (Jun-Aug: 985,851) carried 17.8x more riders than winter (Dec-Feb: 55,479).
- Busiest single day in 2025-2026 was 2026-08-03 (Civic Holiday Monday) with 27,885 boardings; August 2026 alone saw 423,798 riders.
- Peak boarding surge hits right at noon (12 PM: 183,259 in 2026), and the single busiest 15-minute scan window (2025-09-01T17:30:00) logged 5,256 redemptions.

### Row-level data traps & caveats
- Counts are 15-minute intervals of ticket SALES and REDEMPTIONS (boarding scans), not distinct round-trip passengers; Island residents/passholders and free-entry kids under 2 are not captured in ticket sales.
- Sales Count != Redemption Count on any given day because online tickets can be bought days/weeks ahead (or unused/refunded) — use Redemption Count for actual crowd volume.
- Historical coverage goes back to 2015-05-01, so always filter by year rather than summing the whole table.

## 6. Licensed Dogs and Cats (`licensed-dogs-and-cats`)

- **Pillar:** Your Block
- **Resource ID:** `1a273925-a7b3-4311-a8ed-6f67168a1393` (`Licensed Dogs and Cats.csv`)
- **Resource last_modified:** 2026-12-11T15:21:23.049759 (package refreshed: 2026-12-11 15:21:25.680731)
- **Rows analyzed:** 260,771
- **Exact record window:** `2023` to `2026`

### Verified findings
- Toronto has 68,874 licensed pets in 2026: 47,274 dogs (68.6%) vs 21,600 cats (31.4%).
- Top 3 licensed dog breeds in 2026: #1 LABRADOR RETR (4,221), #2 GOLDEN RETR (3,639), and a surprise #3 AIREDALE TERR (2,572) ahead of German Shepherd (2,143).
- Postal-code pet divide: M5V (Downtown West/King West/CityPlace) has the most licensed pets overall (1,831), M4N (Lawrence Park) is 84.1% dogs, while M5G (Discovery District/Bay St) is the only downtown FSA where cats outnumber dogs (53.8% cats).

### Row-level data traps & caveats
- Only LICENSED pets appear — cat licensing compliance in Toronto is historically far lower than dog licensing, so the ~3:1 dog-to-cat ratio reflects licensing behavior rather than true pet ownership.
- Breed strings are truncated/abbreviated legacy codes (e.g., 'GOLDEN RETR', 'LABRADOR RETR', 'GERM SHEPHERD'), and 74 dogs in 2026 are generic mix/cross/other labels.
- 196 rows in 2026 have non-Toronto ('non-M') or missing FSAs (owners who moved or invalid postal codes).
- File contains multi-year stacked annual snapshots (2023–2026); summing across years double-counts renewed pets.

## 7. Licensed Dog and Cat Names (`licensed-dog-and-cat-names`)

- **Pillar:** Ask the Data
- **Resource ID:** `cad71142-964a-4b2d-a86c-d34b5d2a5369` (`Licensed Dog and Cat Names Since 2020.csv`)
- **Resource last_modified:** 2026-12-01T15:17:58.266783 (package refreshed: 2026-12-01 15:18:04.487346)
- **Rows analyzed:** 2,800
- **Exact record window:** `2020` to `2026`

### Verified findings
- LUNA sweeps #1 for BOTH Toronto dogs (546) AND cats (231) in 2026.
- Half of the top 10 names are shared across both species: BELLA, CHARLIE, LUCY, LUNA, MILO.
- Dog top 3 in 2026: #1 LUNA (546), #2 CHARLIE (462), #3 BELLA (386). Cat top 3: #1 LUNA (231), #2 LEO (117), #3 SIMBA (98).
- Fastest-rising names since 2020: 'HAZEL' jumped +120.0% for dogs (50 to 110), and 'LOKI' surged +118.5% for cats (27 to 59).

### Row-level data traps & caveats
- The 'Since 2020' table only publishes ranked top names per year/species (not the long tail of rare/funny 1-off names), so you cannot count unique rare names from this resource.
- Spelling variants (e.g., 'MILO' vs 'MYLO', 'BELLA' vs 'BELA') are not merged.
- Counts represent active licensed pets in each year (2020–2026), so a dog licensed for 5 years is counted in all 5 years.

## 8. Street Tree Data (`street-tree-data`)

- **Pillar:** Your Block
- **Resource ID:** `118ffec0-92f6-4f12-9158-b9df2e16395a` (`Current Street Tree Data.csv`)
- **Resource last_modified:** 2026-12-08T19:08:50.514293 (package refreshed: 2026-12-08 20:32:56.245266)
- **Rows analyzed:** 663,411
- **Exact record window:** `Current snapshot (as of 2026-12-08)` to `2026-12-08`

### Verified findings
- Toronto manages 663,411 street trees across 359 distinct species, with a median trunk diameter (DBH) of 15.0 cm.
- More than 1 in 4 street trees is a Maple (178,175, 26.9%), and 89,862 (13.5%) are Norway Maples (an invasive European species planted heavily mid-century).
- Top 3 individual species: #1 Maple, Norway (60,920, 9.18%), #2 Honey locust (27,114, 4.09%), #3 Oak, red (24,011, 3.62%). Only 10,690 Ash trees remain post-Emerald Ash Borer.
- 5x ward gap: Ward 02 (Etobicoke Centre) has 43,456 street trees vs Ward 13 (Toronto Centre) with just 8,653.

### Row-level data traps & caveats
- Street trees ONLY — excludes park trees, ravines, and private-yard trees (which make up the majority of Toronto's ~11.5M total urban forest).
- 0 rows have DBH = 0, 3,856 have missing DBH, and 81 have DBH > 200 cm (max 100000 cm — likely data-entry/mm typos), so giant-tree rankings must filter implausible DBH.
- Ward tree counts reflect ward land area and suburban street mileage as much as canopy richness; downtown wards have far fewer street trees per ward.
- No planting date column in the CSV, so you cannot compute exact tree age without estimating from DBH + species.

## 9. Toronto Beaches Water Quality (`toronto-beaches-water-quality`)

- **Pillar:** Your Block
- **Resource ID:** `fa96223e-ccf8-4c0a-817b-6f5039311287` (`toronto-beaches-water-quality - 4326.csv`)
- **Resource last_modified:** 2026-09-24T21:07:31.074748 (package refreshed: 2026-09-24 21:07:37.842082)
- **Rows analyzed:** 102,534
- **Exact record window:** `2007-06-03` to `2026-09-16`

### Verified findings
- In summer 2026, Island beaches dominated cleanliness: #1 Gibraltar Point Beach was safe to swim 97.3% of sampled days (only 3 advisory days), followed by #2 Hanlan's Point Beach (95.5%, 5 advisory days).
- West-end breakwater/mouth beaches lagged sharply: Marie Curtis Park East Beach was safe only 66.7% of days (35 advisory days) and Sunnyside Beach hit 70.0% (33 advisory days).
- Overall Toronto beach safe-swim rate in 2026 was 85.8% (155 advisory beach-days out of 1095).
- Single highest E. coli reading in 2026: 1,000 CFU/100mL at Sunnyside Beach on 2026-06-18 (10x the 100 CFU advisory threshold).

### Row-level data traps & caveats
- 3,543 of 102,534 rows (3.5%) have blank/null eColi values (weather/lab/non-sampling days); must drop nulls before averaging.
- Each beach has multiple sampling buoys (siteName) per day; Toronto Public Health issues swim advisories using the daily GEOMETRIC mean (>=100 E. coli CFU/100mL), not raw arithmetic mean or single buoy spikes.
- Sampling runs only during swim season (roughly June–September); 2026 data ends 2026-09-16.

## 10. Marriage Licence Statistics (`marriage-licence-statistics`)

- **Pillar:** Ask the Data
- **Resource ID:** `61cb68b6-2085-4d7f-a044-7da8ea935b18` (`Marriage Licence Statistics.csv`)
- **Resource last_modified:** 2026-12-01T07:26:03.737279 (package refreshed: 2026-12-01 07:26:06.050881)
- **Rows analyzed:** 596
- **Exact record window:** `2011-01` to `2026-10`

### Verified findings
- July 2025 (2025-07) set an ALL-TIME monthly record since 2011 with 2,317 marriage licences issued in a single month (vs the April 2020 lockdown trough of just 47).
- Clear wedding-season wave: July averages 683 licences per month, nearly 2.8x December (245) and January (261).
- Through October 2026 (10 months), Toronto issued 14,503 licences, down -4.3% from the same 10 months of 2025 (15,160).
- Toronto City Hall ('TO') issued 22,002 licences in 2025-2026 vs North York ('NY') at 9,267 (70.4% at City Hall alone; Etobicoke and Scarborough counters no longer appear in 2025-2026).

### Row-level data traps & caveats
- Counts marriage LICENCES ISSUED by Toronto civic centres (TO=City Hall, NY=North York, SC=Scarborough, ET=Etobicoke), not ceremonies performed — licences are valid 90 days anywhere in Ontario.
- Civic centre codes ('TO', 'NY', 'SC', 'ET') reflect where couples picked up the licence, not where they live or marry; City Hall ('TO') dominates because of appointment capacity and downtown location.
- 2020–2021 show severe COVID-19 closure troughs (e.g., April 2020) followed by a 2022–2023 backlog boom; seasonal averages must exclude 2020–2021.

## 11. Short Term Rentals Registration (`short-term-rentals-registration`)

- **Pillar:** Your Block
- **Resource ID:** `9c235257-b09f-441e-bcad-1495607f9a82` (`short-term-rental-registrations-data.csv`)
- **Resource last_modified:** 2026-12-11T15:00:13.795160 (package refreshed: 2026-12-11 15:00:16.359161)
- **Rows analyzed:** 8,558
- **Exact record window:** `Active registry snapshot (2026-12-11)` to `2026-12-11`

### Verified findings
- Toronto has 8,558 active registered short-term rentals as of Dec 11, 2026, and 44.0% (3,769) carry a 2026 registration prefix (World Cup 2026 / annual renewal surge).
- Hyper-concentrated downtown: just 3 wards (Spadina-Fort York, Toronto Centre, University-Rosedale) hold 50.7% of all legal STRs; Spadina-Fort York alone holds 2,600 (30.4%).
- Single condo towers act like vertical hotels: #1 251 JARVIS ST has 288 registered STR units, #2 300 FRONT ST W has 257, #3 21 ICEBOAT TER has 208.
- Condos lead at 41.8% (3,578), closely followed by Single/Semi-detached Houses at 38.3% (3,279).

### Row-level data traps & caveats
- Only REGISTERED short-term rentals appear — unregistered/illegal listings on Airbnb/Vrbo are absent, so this is the legal floor, not total STR supply.
- Current snapshot only (no listing-level nightly price, occupancy, or revenue); registration year can only be inferred from the STR-YYMM prefix. Duplicate reg numbers: 0, missing wards: 0.
- Multiple rows at the same street address (condo towers) represent individual principal-residence units registered by different hosts, not necessarily one commercial operator.

## 12. Building Permits - Active Permits (`building-permits-active-permits`)

- **Pillar:** Your Block
- **Resource ID:** `dfce3b7b-4f17-4a9d-9155-5e390a5ffa97` (`building-permits-active-permits.csv`)
- **Resource last_modified:** 2026-12-11T10:22:04.559062 (package refreshed: 2026-12-11 10:22:08.675231)
- **Rows analyzed:** 185,129
- **Exact record window:** `1987-04-08` to `2026-12-09`

### Verified findings
- Toronto's 'active' building permit file holds 185,129 open permits, of which 87,029 (47.0%) were applied for BEFORE 2020 and 48,422 before 2015!
- The oldest still-active permit in the database (87 251012 BLD) was applied for on 1987-04-08 (nearly 40 years ago) and still sits in 'Inspection' status.
- For 42,206 permits issued in 2025-2026, median wait from application to issuance was 32.0 days, but the 90th percentile waited 211.0 days (7 months).
- Deduplicated by project stem, active permits represent 278,607 proposed dwelling units created vs 2,515 lost (over $142.2B in stated construction cost, even with 80,683 redacted cost rows).

### Row-level data traps & caveats
- A single building project spawns multiple permit rows (PLB, DRN, HVAC, BLD, etc.): raw sum of DWELLING_UNITS_CREATED is 282,613, vs project-deduplicated max of 278,607 — naive summing massively double-counts housing supply!
- 87,029 'active' permits were applied for BEFORE 2020 (48,422 before 2015, oldest 1987-04-08) — zombie permits that were never formally closed inflate the active backlog.
- 80,683 rows have 'DO NOT UPDATE OR DELETE' / redacted or non-numeric EST_CONST_COST values.
- This file is ACTIVE permits only (in-flight or unclosed); completed/cleared permits live in a separate dataset.

## 13. Apartment Building Evaluation (`apartment-building-evaluation`)

- **Pillar:** Your Block
- **Resource ID:** `7fa98ab2-7412-43cd-9270-cb44dd75b573` (`Apartment Building Evaluations 2023 - current.csv`)
- **Resource last_modified:** 2026-12-11T09:35:12.682339 (package refreshed: 2026-12-11 09:35:14.87829)
- **Rows analyzed:** 7,159
- **Exact record window:** `2023-06-05` to `2026-12-09`

### Verified findings
- Across 3,611 evaluated rental buildings (7,159 inspections covering 650,700 confirmed units since 2023), the median RentSafeTO score is 91.0/100 (mean 89.2).
- Only 16 evaluations scored below 50 (mandatory audit threshold) and 130 scored 50-69, while 5,551 (77.5%) scored 85+.
- Counter-intuitive surprise: Social Housing buildings averaged 90.3 (median 92.0), slightly ABOVE Private landlords (89.1, median 91.0), while TCHC averaged 88.8.
- On the 2023+ 1-to-3 category rubric, buildings scored worst on BUILDING EXTERIOR (2.2/3) and INT. HALLWAY - WALLS / CEILING (2.28/3).
- Ward contrast: Don Valley West (91.3) vs Davenport (83.7).

### Row-level data traps & caveats
- RentSafeTO ONLY covers purpose-built rental buildings with 3+ storeys and 10+ units — condo rentals, duplexes, and basement apartments are completely excluded.
- Scores reflect common-area and paperwork compliance (logs, lobby, stairwells), NOT inside-unit issues like heating, plumbing, or unit-level pests.
- Multiple evaluation cycles can appear per building: 7,159 rows vs 3,611 unique RSNs (3,548 repeat evaluations); 0 rows have null scores.
- Scores are heavily right-skewed (median around 80+), so a '75' is actually below average, not a solid B.

## 14. Parking Tickets (`parking-tickets`)

- **Pillar:** Receipts
- **Resource ID:** `0c4aa89c-ec26-45f7-86a1-eee89e9e3fb1` (`parking-tickets-2025`)
- **Resource last_modified:** 2026-05-13T12:25:56.033077 (package refreshed: 2026-05-13 12:25:56.033077)
- **Rows analyzed:** 2,051,176
- **Exact record window:** `2025-01-01` to `2025-12-31`

### Verified findings
- Toronto issued 2,051,176 parking tickets in 2025 — 5,620 tickets EVERY DAY — totaling $164,705,020 in set fines ($451,247/day, avg $80.3).
- #1 infraction is 'PARK ON PRIVATE PROPERTY' (387,885 tickets, 18.9%, $29,091,375 in fines), ahead of 'PARK-SIGNED HWY-PROHIBIT DY/TM' (286,961 tickets, 14.0%).
- #1 single ticketed address in the entire city is 4700 KEELE ST (York University campus) with 31,694 tickets in 2025 (87/day!), 6x higher than #2 2075 BAYVIEW AVE (5,160).
- Peak enforcement hits right at lunchtime: 12 PM (157,398) and 11 AM (153,776). Out-of-province plates: Quebec leads with 30,784 tickets, followed by Arizona (9,502 — U-Haul rental trucks!).

### Row-level data traps & caveats
- SET_FINE_AMOUNT is the ISSUED face value, NOT actual net revenue collected — disputed, cancelled, reduced, and unpaid tickets are not deducted here.
- Top single addresses (e.g., 2075 Bayview Ave = Sunnybrook Hospital, 4001 Leslie St = North York General, or large private-property campuses) often represent huge multi-lot properties tagged under one civic address, not a single curb spot.
- CSV has a leading blank line before the header; 62 rows have $0 fine and 1 rows have missing/invalid infraction time.
- Annual release cadence: 2025 is the latest complete year (2026 will publish in spring 2027).

## 15. Lobbyist Registry (`lobbyist-registry`)

- **Pillar:** Receipts
- **Resource ID:** `94c1fe59-7247-4b92-b213-950f71e04aff` (`Lobbyist Registry Activity`)
- **Resource last_modified:** 2026-12-11T19:28:28 (package refreshed: 2026-12-11 19:28:28)
- **Rows analyzed:** 142,800
- **Exact record window:** `2000-02-14` to `2026-12-11`

### Verified findings
- The registry tracks 14,716 subject-matter files (2,153 active) and 142,800 logged lobbying communications (6,975 in 2025; 5,200 YTD in 2026).
- Zoning & real estate dominate City Hall lobbying: #1 subject is 'Planning and Development Application, Zoning By-law' (2,402 files), #2 'Technology' (1,606), #3 'Planning and Development Application, Site Plan' (1,264).
- Most-contacted officials in 2025-2026: #1 Dianne Saxe (Councillor) (195), #2 Lily Cheng (Councillor) (191), #3 Josh Matlow (Councillor) (149).
- How lobbyists reach City Hall: E-mail (54,193) edges out Meeting (47,127), with Telephone a distant third (11,529). Only 1.2% (171) flag a former public office holder.

### Row-level data traps & caveats
- XML contains nested Subject Matter registrations (SM) AND individual Communication events — counting <SM> rows vs <Communication> entries yields completely different numbers.
- A single mass email to all 25 Councillors + Mayor can generate 26 separate PublicOfficeHolder communication entries, inflating raw contact counts for elected officials.
- SubjectMatter is semicolon-delimited multi-tag text (e.g., 'Development;Planning;Zoning'), so summing across subjects exceeds total registrations.
- PreviousPublicOfficeHolder counts registrations (a single former official lobbying on 10 files counts 10 times), not unique individuals.

## 16. PCard Expenditures (`pcard-expenditures`)

- **Pillar:** Receipts
- **Resource ID:** `24b9c441-e6e6-4f81-aea0-315f613c1e6e` (`PCard Expenses.csv`)
- **Resource last_modified:** 2026-11-24T18:13:05.824443 (package refreshed: 2026-11-24 18:13:17.362251)
- **Rows analyzed:** 866,457
- **Exact record window:** `2010-02-24` to `2026-07-31`

### Verified findings
- City of Toronto staff made 866,457 purchasing-card transactions totalling $254,714,805 from 2010 to Jul 2026 ($28,587,561 in 2025; $17,947,200 Jan-Jul 2026).
- #1 spending division in 2025-2026 is PARKS AND RECREATION ($14,742,676 across 53,246 swipes), 2.5x higher than #2 TORONTO WATER ($5,776,007).
- #1 merchant by spend in 2025-2026 is ULINE ($1,665,894 across 1,591 orders), while #1 by swipe frequency is ONLAND(S) (4,660 land-registry lookups).
- Single largest 2025-2026 PCard swipe: $55,562.10 on 2026-03-31 by REVENUE SERVICES at TERANET INC. (GEOWARHOUSE LIC. ANNUAL RENEWALS FOR 11 RSD STAFF). 520 swipes exceeded $5,000.

### Row-level data traps & caveats
- Contains 16,831 negative-amount rows (totaling $-6,390,594.25) representing refunds/credits/reversals; keep them for net spend, exclude for transaction-size distributions.
- Merchant names are raw credit-card processor strings (e.g., 'AMZN MKTP CA*...', 'HOME DEPOT #7001', 'HOME DEPOT #7002'), so fragmented franchise locations undercount major retailers unless normalized.
- PCards are for small operational purchases (hardware, supplies, training, fleet parts) — NOT major capital contracts or salaries, which live in procurement/budget datasets.
- Spans 2010-02-24 through 2026-07-31 (partial 2026 coverage).

## 17. Library Visits (`library-visits`)

- **Pillar:** Ask the Data
- **Resource ID:** `9800b615-d7da-46cf-bb41-d26521e09853` (`tpl-visits-annual-by-branch.csv`)
- **Resource last_modified:** 2026-11-20T17:23:54.219836 (package refreshed: 2026-11-20 17:23:55.935943)
- **Rows analyzed:** 1,441
- **Exact record window:** `2012` to `2025`

### Verified findings
- Toronto Public Library logged 14,210,799 in-person visits in 2025, rebounding 2.6x from the 2020 lockdown trough (5,557,751) yet still -17.6% below 2019 (17,248,761).
- Two flagship branches tie at the top: #1 Toronto Reference Library (1,135,979, 8.0% of system) and #2 North York Central Library (1,128,794, 7.9%), nearly 2.5x ahead of #3 Bridlewood (406,698).
- Combined, Toronto's libraries see ~38,900 in-person visitors per day — more than a sold-out Rogers Centre game every single day.

### Row-level data traps & caveats
- Latest available annual figure is 2025 (TPL publishes annual branch totals with a ~1-year lag; 2026 will publish in late 2027).
- Unmapped/special branch codes in 2025: [] (e.g., virtual/digital/bookmobile/outreach channels can dwarf physical branches in circulation!).
- Branch renovation closures cause sudden single-branch drops/zeros in specific years — always check if a branch was closed for renovation before calling it a decline.

## 18. Library Circulation (`library-circulation`)

- **Pillar:** Ask the Data
- **Resource ID:** `d27bb12b-2575-442f-a410-a720e1de09bf` (`tpl-circulation-annual-by-branch.csv`)
- **Resource last_modified:** 2026-11-20T17:22:48.670242 (package refreshed: 2026-11-20 17:22:50.320043)
- **Rows analyzed:** 1,562
- **Exact record window:** `2012` to `2025`

### Verified findings
- Even as foot traffic stayed -17.6% below 2019, TPL circulation hit 31,185,648 borrows in 2025 — UP +1.7% above pre-COVID 2019 (30,662,033)!
- The reason: Virtual Library ('VIR') alone accounts for 17,888,424 borrows (57.4% of the entire city!), 27x larger than the #1 physical branch (North York Central Library: 667,667).
- Top physical circulation branches in 2025: #1 North York Central Library (667,667) and #2 Eatonville (299,879).

### Row-level data traps & caveats
- Latest available annual figure is 2025 (TPL publishes annual branch totals with a ~1-year lag; 2026 will publish in late 2027).
- Unmapped/special branch codes in 2025: ['TM'] (e.g., virtual/digital/bookmobile/outreach channels can dwarf physical branches in circulation!).
- Branch renovation closures cause sudden single-branch drops/zeros in specific years — always check if a branch was closed for renovation before calling it a decline.

## 19. Dinesafe™ (`dinesafe`)

- **Pillar:** Your Block
- **Resource ID:** `af0f5b8a-4b73-4a50-8781-65e949792b40` (`Dinesafe.csv`)
- **Resource last_modified:** 2026-12-11T08:17:13.482062 (package refreshed: 2026-12-11 08:17:16.364251)
- **Rows analyzed:** 131,914
- **Exact record window:** `2023-11-10` to `2026-12-10`

### Verified findings
- Across 88,596 unique inspections of 20,686 Toronto food establishments (Nov 2023 to Dec 2026), 93.9% earned a Green Pass, 6.0% got a Yellow Conditional Pass, and just 0.1% (86 inspections) got a Red Closure.
- Schema trap exposed: 131,914 raw rows represent individual infractions (not inspections), including 47,681 Minor, 25,901 Significant, and 3,683 Crucial citations.
- #1 aggregate deficiency across the city is '5C. Proper maintenance / washing of rooms (including washrooms)' (29,899 citations), followed by '05. MAINTENANCE / SANITATION OF NON-FOOD CONTACT SURFACES / EQUIPMENT' (17,804).
- Court fines are rare: only 271 infraction rows resulted in a recorded fine, totalling $166,122.50 (avg $613.00).

### Row-level data traps & caveats
- CRITICAL SCHEMA TRAP: 1 row = 1 INFRACTION, not 1 inspection! 131,914 rows collapse to 88,596 unique (estId, inspectionDate) inspections across 20,686 establishments — naive row-counting massively overstates Conditional Pass / Closed rates!
- Rolling ~2-year active window (not full history): older closed/historical inspections are archived in a separate historical ZIP.
- Editorial rule: aggregate patterns only (pass rates, top infractions, food-premise categories) — never name-and-shame individual small restaurants.

## 20. Members of Toronto City Council - Meeting Attendance (`members-of-toronto-city-council-meeting-attendance`)

- **Pillar:** Receipts
- **Resource ID:** `073189ce-951e-4a18-a466-705abf3802d1` (`councillors-meeting-attendance-2022-2026.csv`)
- **Resource last_modified:** 2026-11-23T20:17:26.015123 (package refreshed: 2026-12-09 18:08:16.662149)
- **Rows analyzed:** 13,530
- **Exact record window:** `2022-11-18` to `2026-11-10`

### Verified findings
- Across 13,530 session roll-calls in the 2022-2026 council term (Nov 2022 to Nov 2026), overall attendance was 89.8% (and 92.5% for full City Council sessions).
- Top attendance iron-members (50+ sessions): #1 Stephen Holyday (99.8%, 406 of 407 sessions!), #2 Frances Nunziata (98.2%, 481/490), #3 Alejandra Bravo (97.0%, 608/627).
- Time-of-day drop-off: Morning sessions averaged 91.9% attendance, Afternoon 89.1%, Evening 87.1%, and Closed Evening sessions fell to 76.2%.

### Row-level data traps & caveats
- Attendance is recorded per SESSION (Morning, Afternoon, Evening) — missing an evening vote or being at a conflicting committee/city business counts as 'N' without distinguishing medical leave, parental leave, or competing official duties.
- Mid-term departures/by-elections and medical leaves (including Councillor Jaye Robinson, who passed away in May 2024 after cancer treatment, plus John Tory's 2023 resignation) create lower rates/unequal session counts — NEVER frame raw lowest-attendance lists as 'skipping work' without checking medical/bereavement context!
- Being marked 'Present' only requires checking in during that session block, not staying for 100% of votes.

---

## Additional 2026 hidden gems discovered in the 557-dataset scan

These datasets were also refreshed in Dec 2026 and are ready for future deep dives:

- `private-transportation-companies-vehicle-operating-data` (refreshed 2026-12-10): Uber/Lyft PTC vehicle operating hours (1.27GB 2026 ZIP) — huge Getting Around episode potential
- `permanent-bicycle-counters` (refreshed 2026-12-11): Automated permanent bike lane counters across Toronto
- `registry-of-declared-interest` (refreshed 2026-12-10): City Councillors' declared conflicts of interest
- `development-applications` (refreshed 2026-12-12): Daily-updated condo/zoning development pipeline
- `bodysafe` (refreshed 2026-12-12): Personal service settings (tattoos, barbers, salons) health inspections
- `swimsafe` (refreshed 2026-12-11): Public pool & spa inspection results
- `parks-drinking-fountains` (refreshed 2026-12-11): Park drinking water sources & seasonal status
- `washroom-facilities` (refreshed 2026-12-11): Park washroom winterization & access
- `rain-gauge-locations-and-precipitation` (refreshed 2026-12-11): City rain gauges (great for pairing with beach water quality & basement flooding)
- `municipal-licensing-and-standards-business-licences-and-permits` (refreshed 2026-12-11): Every licensed business category in Toronto
