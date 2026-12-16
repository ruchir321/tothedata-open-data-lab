# @TOtheData Open Data Lab

Reproducible Python pipelines and verified row-level findings built from the City of Toronto Open Data CKAN portal (`ckan0.cf.opendata.inter.prod-toronto.ca`).

Every published figure in `findings/` is computed directly from downloaded CSV, ZIP, XLSX, and XML source rows with resource IDs, timestamps, and record windows recorded alongside each result.

## Independence notice

This repository is an independent civic data project by `@TOtheData`. It is not affiliated with, endorsed by, or sponsored by the City of Toronto or any City agency.

## Data licence and attribution

Contains information licensed under the Open Government Licence - Toronto (https://open.toronto.ca/open-data-license/). All source datasets are retrieved directly from the City of Toronto Open Data Portal (https://open.toronto.ca/).

## Repository layout

```text
tothedata-open-data-lab/
├── findings/
│   ├── catalog_findings.json       # Verified machine-readable output (20 datasets, 11,747,206 rows)
│   ├── catalog_findings.md         # Human-readable summary of the 20-dataset catalog deep-dive
│   ├── ep01_311_evidence.json      # Verified machine-readable 2026 YTD 311 ward analysis
│   └── ep01_311_evidence.md        # Human-readable 2026 YTD 311 ward evidence report
├── pipelines/
│   ├── catalog_deep_dive/          # 9-step CKAN scan, download, schema check, analysis, and compile pipeline
│   └── ep01_311_wrapped/           # Standalone 2026 YTD 311 per-capita ward analysis pipeline
├── pyproject.toml                  # uv-managed Python dependencies
└── .gitignore                      # Excludes downloaded raw data (data/raw/) and intermediates (data/partial/)
```

## Included analyses

### 1. Toronto Open Data Catalog Deep-Dive (`pipelines/catalog_deep_dive/`)

Scans the City of Toronto CKAN catalog (557 packages) and downloads and analyzes 20 civic datasets at the row level (11,747,206 rows total) across transit delays, Bike Share Toronto, Toronto Island ferry tickets, licensed pets, street trees, beach water quality, marriage licences, short-term rentals, active building permits, RentSafeTO apartment evaluations, parking tickets, the lobbyist registry, City purchasing-card expenditures, Toronto Public Library visits and circulation, DineSafe inspections, and City Council meeting attendance.

- Verified findings: `findings/catalog_findings.md` and `findings/catalog_findings.json`

### 2. Episode 1: Toronto 311 Per-Capita Ward Map (`pipelines/ep01_311_wrapped/`)

Downloads the 2026 YTD customer-initiated 311 service request archive (`311-service-requests-customer-initiated`) and the 25-ward 2021 Census population workbook (`ward-profiles-25-ward-model`), computes SHA-256 checksums, and calculates exact per-10,000-resident request rates across all 25 wards (503,139 requests from 2026-01-01 through 2026-11-30).

- Verified findings: `findings/ep01_311_evidence.md` and `findings/ep01_311_evidence.json`

## Reproduction

Install Python 3.11+ and `uv` (https://docs.astral.sh/uv/), then sync dependencies from the repository root:

```bash
uv sync
```

### Reproduce the Episode 1 311 ward analysis

```bash
uv run python pipelines/ep01_311_wrapped/compute_ep01_stats.py
```

Pass `--refresh` to re-download raw CKAN files into `data/raw/ep01_311_wrapped/`. Outputs are written to `findings/ep01_311_evidence.json` and `findings/ep01_311_evidence.md`.

### Reproduce the 20-dataset catalog deep-dive

Run the pipeline steps in order from the repository root. Downloaded raw archives are stored in `data/raw/catalog_deep_dive/` and intermediate summaries in `data/partial/catalog_deep_dive/` (both excluded from Git).

```bash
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

Step 9 compiles `findings/catalog_findings.json` and `findings/catalog_findings.md`.
