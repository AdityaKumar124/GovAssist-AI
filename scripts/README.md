# GovAssist AI — Pipeline Scripts

This folder contains the Python scripts for GovAssist AI Dataset Engineering (Phase 1).

## Scripts Overview

| Script | Purpose | Primary Command |
| :--- | :--- | :--- |
| `inspect_dataset.py` | Inspects dataset completeness, distribution, and missing values | `python scripts/inspect_dataset.py --input schemes.json` |
| `clean_dataset.py` | Cleans text, normalizes categories & states, coerces types | `python scripts/clean_dataset.py --input schemes.json` |
| `validate_dataset.py` | Validates schema rules, value limits, and official sources | `python scripts/validate_dataset.py --input data/processed/schemes_cleaned.json` |
| `deduplicate_dataset.py` | Detects duplicates (ID, normalized name, URL) & safely merges | `python scripts/deduplicate_dataset.py --input data/processed/schemes_cleaned.json` |
| `export_dataset.py` | Runs end-to-end pipeline and generates quality reports | `python scripts/export_dataset.py --input schemes.json` |
| `ingest_scraped.py` | Merges new raw batches from scrapers into standardized data | `python scripts/ingest_scraped.py --batch data/raw/<batch_file>.json` |

For full documentation on the data engineering architecture and JSON schema, refer to [data/README.md](../data/README.md).
