# @TOtheData Open Data Lab

Reproducible Python pipelines, verified row-level civic findings, and a live static dashboard built from the City of Toronto Open Data CKAN portal (`ckan0.cf.opendata.inter.prod-toronto.ca`).

Live interactive dashboard: https://ruchir321.github.io/tothedata-open-data-lab/

Every published figure in `findings/` comes directly from downloaded CSV, ZIP, XLSX, and XML source rows with resource IDs, SHA-256 checksums, pull timestamps, and coverage windows recorded alongside each result.

## Independence notice

This repository is an independent civic data project by `@TOtheData`. It is unaffiliated with, unendorsed by, and unsponsored by the City of Toronto or any City agency.

## Data licence and attribution

Contains information licensed under the Open Government Licence - Toronto (https://open.toronto.ca/open-data-license/). All source datasets come directly from the City of Toronto Open Data Portal (https://open.toronto.ca/).

## Live dashboard and automated refresh

The static dashboard in `docs/` (`index.html`, `styles.css`, `app.js`) loads `docs/data/toronto-lab.json` at runtime with zero external CDN dependencies and zero inline scripts.

`scripts/refresh_lab_dashboard.py` rebuilds `docs/data/toronto-lab.json` using the Python standard library (`urllib.request`):

- Live mode (default): queries CKAN `package_list` for the live catalog count, queries `package_show` across 13 core lab datasets for live refresh timestamps, downloads the Short-Term Rentals Registration CSV in memory to recompute live tower and 25-ward statistics, and joins those live feeds with the verified multi-million-row findings in `findings/*.json`.
- Offline mode (`--offline`): builds `docs/data/toronto-lab.json` exclusively from `findings/*.json` with no network requests.

`.github/workflows/refresh-lab.yml` runs on the 6th of every month at 14:00 UTC (and on manual `workflow_dispatch`), refreshes `docs/data/toronto-lab.json`, validates finite floats and payload bounds, skips no-op timestamp-only runs, and commits upstream changes automatically.

## Editorial guardrails

- **TTC trauma and emergency separation:** Trauma, track-level, medical, assault, and police-investigation codes are excluded from all headline TTC operational charts, heatmaps, and route rankings. Those counts appear only in the record classification audit funnel for accounting transparency.
- **Short-term rental privacy:** Top tower rankings filter strictly to high-density multi-unit Condominium buildings (modal `property_type == "Condominium"` with at least 10 Condominium registrations). Zero single-family residential street addresses appear in dashboard or findings outputs.
- **Building permit anonymization:** Private residential street addresses are stripped from all Episode 4 outputs. The oldest active permits report only permit metadata, Ward number and name, and 3-character postal FSA.

## Included studies

| Study | Pipeline | Verified Findings | Scope and Headline Finding |
| --- | --- | --- | --- |
| 1. Catalog Deep-Dive | `pipelines/catalog_deep_dive/` | `findings/catalog_findings.{json,md}` | Scans 557 CKAN packages and audits 20 datasets (11,747,206 rows) across four pillars: Getting Around, Your Block, Receipts, and Ask the Data. |
| 2. Episode 01: 311 Ward Pulse | `pipelines/ep01_311_wrapped/` | `findings/ep01_311_evidence.{json,md}` | Audits 503,139 customer-initiated 311 requests (Jan-Nov 2026) normalized by 2021 Census population across all 25 wards; Toronto-Danforth (2,934.1/10k) calls at 2.56x the rate of Humber River-Black Creek (1,144.7/10k). |
| 3. Issue 01: TTC Heartbeat | `pipelines/issue01_ttc_heartbeat/` | `findings/issue01_ttc_heartbeat.{json,md}` | Audits 189,335 TTC Subway, Streetcar, and Bus delay rows (Jan 2025-Oct 2026) into 103,880 standard operational incidents (1,084.78 delay days), a 7x24 polyrhythm heatmap, and Bus "No Operator Available" staffing trends (518.0/mo in 2025 vs 355.1/mo in 2026 YTD). |
| 4. Episode 03: Vertical Condo Hotels | `pipelines/ep03_short_term_rentals/` | `findings/ep03_short_term_rentals.{json,md}` | Audits active City-registered short-term rentals (live-refreshed in the dashboard) with canonical street-suffix normalization; top 3 downtown wards hold over 50% of all STRs and 86%+ of Condominium STRs. |
| 5. Episode 04: 1987 Zombie Permits | `pipelines/ep04_zombie_permits/` | `findings/ep04_zombie_permits.{json,md}` | Audits 1,100,920 building permit rows (184,792 active + 916,128 deduplicated cleared); 46.96% of active permits predate 2020 (median age 6.14 yrs vs 1.53 yrs for Closed), with a survivorship-bias audit and project-stem housing pipeline deduplication (278,358 active units). |

## Repository layout

```text
tothedata-open-data-lab/
├── .github/workflows/
│   └── refresh-lab.yml                 # Monthly CKAN live refresh and JSON validation workflow
├── docs/
│   ├── index.html                      # Zero-CDN static dashboard shell
│   ├── styles.css                      # Obsidian Cobalt dark-mode default + light toggle styles
│   ├── app.js                          # Accessible SVG charts, heatmaps, and tables (zero innerHTML)
│   └── data/toronto-lab.json           # Compact zero-NaN dashboard payload (< 250 KB)
├── findings/
│   ├── catalog_findings.{json,md}      # 20-dataset catalog deep-dive (11.75M rows)
│   ├── ep01_311_evidence.{json,md}     # 2026 YTD 311 per-capita ward map
│   ├── issue01_ttc_heartbeat.{json,md} # 22-month TTC delay audit and 7x24 polyrhythm
│   ├── ep03_short_term_rentals.{json,md} # Short-term rental condo tower concentration audit
│   └── ep04_zombie_permits.{json,md}   # Active vs cleared building permits and survivorship audit
├── pipelines/
│   ├── catalog_deep_dive/              # 9-step CKAN scan, download, schema check, and compile pipeline
│   ├── ep01_311_wrapped/               # 2026 YTD 311 ward analysis
│   ├── issue01_ttc_heartbeat/          # TTC Subway, Streetcar, Bus + GTFS audit
│   ├── ep03_short_term_rentals/        # Short-term rental registration ETL
│   └── ep04_zombie_permits/            # Active + cleared building permits ETL
├── scripts/
│   └── refresh_lab_dashboard.py        # Live / offline dashboard payload builder
├── pyproject.toml                      # uv-managed Python 3.11+ dependencies
└── uv.lock                             # Locked dependency graph
```

## Reproduction

Install Python 3.11+ and `uv` (https://docs.astral.sh/uv/), then sync dependencies from the repository root:

```bash
uv sync --frozen --no-dev
```

### Refresh and preview the static dashboard

```bash
# Live refresh from City of Toronto Open Data CKAN
uv run python scripts/refresh_lab_dashboard.py

# Offline rebuild from local findings/*.json
uv run python scripts/refresh_lab_dashboard.py --offline

# Local HTTP preview (required for fetch("data/toronto-lab.json"))
python3 -m http.server 8080 --directory docs
```

### Reproduce individual analytical pipelines

Downloaded raw archives stay in gitignored `data/raw/` and intermediates in `data/partial/`.

```bash
# Episode 01: 311 Ward Pulse
uv run python pipelines/ep01_311_wrapped/compute_ep01_stats.py

# Issue 01: TTC Heartbeat
uv run python pipelines/issue01_ttc_heartbeat/build_ttc_heartbeat.py

# Episode 03: Vertical Condo Hotels (Short-Term Rentals)
uv run python pipelines/ep03_short_term_rentals/build_str_findings.py

# Episode 04: 1987 Zombie Permits
uv run python pipelines/ep04_zombie_permits/build_permit_findings.py

# Catalog Deep-Dive (run steps 01 through 09 in order)
uv run python pipelines/catalog_deep_dive/01_scan_catalog.py
uv run python pipelines/catalog_deep_dive/02_inspect_resources.py
uv run python pipelines/catalog_deep_dive/03_download_datasets.py
uv run python pipelines/catalog_deep_dive/04_inspect_schemas.py
uv run python pipelines/catalog_deep_dive/05_analyze_transit.py
uv run python pipelines/catalog_deep_dive/06_analyze_neighbourhood.py
uv run python pipelines/catalog_deep_dive/07_analyze_housing.py
uv run python pipelines/catalog_deep_dive/08_analyze_civic_culture.py
uv run python pipelines/catalog_deep_dive/09_compile_findings.py
```
