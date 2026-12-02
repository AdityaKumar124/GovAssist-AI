# GovAssist AI — Dataset Engineering Pipeline (Phase 1)

This directory and the accompanying `scripts/` suite form the **Dataset Engineering Pipeline** for GovAssist AI. The pipeline cleans, validates, deduplicates, standardizes, and audits Indian government scheme datasets while preserving the original dataset and strictly prohibiting any fabricated or synthetic government scheme details.

---

## 1. Directory Structure

```
GovAssist AI/
├── data/
│   ├── raw/
│   │   └── schemes_original.json      # Immutable backup of the original dataset
│   ├── processed/
│   │   ├── schemes_cleaned.json       # Normalized and typed schemes
│   │   ├── schemes_deduplicated.json  # Schemes after duplicate resolution
│   │   └── schemes_standardized.json  # Final production-ready standardized dataset
│   ├── rejected/
│   │   └── rejected_schemes.json      # Records rejected due to critical schema errors
│   └── reports/
│       ├── dataset_inspection_report.json # Statistical profile and deficiency summary
│       ├── data_quality_report.json       # Granular quality metrics & availability rates
│       ├── data_quality_report.md         # Formatted quality audit report
│       ├── deduplication_report.json      # Log of duplicate clusters detected
│       └── manual_review_needed.json      # Schemes flagged for human verification
├── scripts/
│   ├── inspect_dataset.py             # Dataset statistical profiler and audit tool
│   ├── clean_dataset.py               # Text, category, state, and type normalizer
│   ├── validate_dataset.py            # Strict schema validator and rule engine
│   ├── deduplicate_dataset.py         # Identifier, name, and URL deduplication engine
│   ├── export_dataset.py              # End-to-end pipeline runner and report generator
│   └── ingest_scraped.py              # Batch ingestion tool for future Python scrapers
├── schemes.json                       # Active project dataset (preserved)
└── schemes.backup.json                # Root backup of the original dataset
```

---

## 2. Prerequisites & Installation

The dataset engineering pipeline was intentionally developed using **pure Python 3 (standard library only)**. It requires **no third-party pip packages** (such as pandas, pydantic, or numpy), making it instantly portable across Windows, macOS, Linux, and Google Colab.

- **Python:** Python 3.8+ (tested on Python 3.14 on Windows)
- **Dependencies:** None (Uses standard modules: `json`, `pathlib`, `re`, `argparse`, `urllib.parse`, `difflib`, `collections`, `datetime`)

### Windows / PowerShell Setup
If Python is located in AppData or a custom path:
```powershell
$env:PATH = "C:\Users\ALOK SINGH\AppData\Local\Python\bin;$env:PATH"
python --version
```

---

## 3. Pipeline Workflow & Running Scripts

The pipeline can be executed as a complete end-to-end suite or script-by-script.

### Option A: Complete End-to-End Execution (Recommended)

Run `export_dataset.py`, which coordinates cleaning, validation, deduplication, standardization, and quality report generation:

```bash
python scripts/export_dataset.py --input schemes.json
```

To also safely update the root `schemes.json` with the standardized format:
```bash
python scripts/export_dataset.py --input schemes.json --sync-root
```

---

### Option B: Step-by-Step Modular Execution

#### Step 1: Inspect the Dataset
Analyzes field completeness, category distribution, central vs. state breakdown, missing values, and official government portal validation:
```bash
python scripts/inspect_dataset.py --input schemes.json
```
*Output Report:* `data/reports/dataset_inspection_report.json`

#### Step 2: Clean and Normalize Data
Performs whitespace collapsing, quote/dash standardization, category mapping (e.g., `agri` -> `agriculture`), state canonicalization, URL cleaning, and numeric type coercion (`minAge`, `maxAge`, `maxIncome`):
```bash
python scripts/clean_dataset.py --input schemes.json
```
*Outputs:*
- Cleaned: `data/processed/schemes_cleaned.json`
- Rejected: `data/rejected/rejected_schemes.json`
- Flagged for Review: `data/reports/manual_review_needed.json`

#### Step 3: Validate Against Schema Rules
Validates data types, boundaries (`minAge` >= 0, `maxAge` <= 120, `maxIncome` >= 0), and identifies non-official URLs:
```bash
python scripts/validate_dataset.py --input data/processed/schemes_cleaned.json
```

#### Step 4: Detect and Resolve Duplicates
Checks for duplicate IDs, normalized scheme names, and shared application URLs:
```bash
python scripts/deduplicate_dataset.py --input data/processed/schemes_cleaned.json
```
*Outputs:*
- Deduplicated: `data/processed/schemes_deduplicated.json`
- Audit Log: `data/reports/deduplication_report.json`

---

## 4. Ingesting New Scraped Schemes (Future Scraper Integration)

When future scrapers (e.g., scraping `myscheme.gov.in`) produce a batch of raw records, save the batch as `data/raw/batch_<date>.json` and ingest it:

```bash
python scripts/ingest_scraped.py --batch data/raw/batch_20261127.json
```

**Ingestion Guarantees:**
1. **Zero Overwrite of Valid Data:** Merges richer details (new keywords, documents, expanded descriptions) into existing schemes without overwriting established fields.
2. **Rejection Logging:** Invalid records (missing titles, empty descriptions) are segregated into `data/rejected/rejected_ingest_<timestamp>.json` with specific failure reasons.
3. **Automatic Deduplication:** Schemes with matching IDs or near-identical titles are merged rather than duplicated.

---

## 5. Standard Scheme Data Schema

Every scheme in `data/processed/schemes_standardized.json` adheres to this standardized layout:

```json
{
  "id": "pm-kisan",
  "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
  "description": "A Central Sector scheme that provides income support of Rs. 6,000 per year...",
  "category": "agriculture",
  "level": "central",
  "state": null,
  "eligibility": {
    "minAge": 18,
    "maxAge": null,
    "maxIncome": 200000,
    "occupations": ["farmer", "agriculture"],
    "gender": "any"
  },
  "benefits": "Rs. 6,000 per year (Rs. 2,000 every 4 months) direct bank transfer...",
  "applicationUrl": "https://pmkisan.gov.in",
  "is_official_source": true,
  "documents": ["Aadhaar Card", "Land ownership documents", "Bank account details"],
  "keywords": ["farmer", "kisan", "agriculture", "farming", "crop", "land"],
  "last_verified": "2026-11-26"
}
```

### Schema Rules & Categories:
- **`category`:** Must map to canonical taxonomy:
  `["agriculture", "health", "housing", "finance", "employment", "education", "social_welfare", "women_and_child", "skills_and_training", "business", "general"]`
- **`level`:** `"central"` (if scheme applies nationwide) or `"state"`.
- **`state`:** Canonical lowercase Indian state/UT (e.g., `"karnataka"`, `"maharashtra"`, `"tamil nadu"`), or `null` for central schemes.
- **`is_official_source`:** Automatically verified against `.gov.in`, `.nic.in`, or recognized statutory portal domains.

---

## 6. Data Quality Scoring

The pipeline evaluates every scheme on a **100-point scale**:
- **Identification & Structure (20 pts):** Valid ID, formal scheme title, category, and level.
- **Content Substance (25 pts):** Clear description (>= 30 chars) and detailed benefit outline.
- **Eligibility Accuracy (25 pts):** Age thresholds, income limits, occupation requirements, and gender criteria.
- **Application Portal & Source (20 pts):** Valid HTTP/HTTPS application URL and official `.gov.in`/`.nic.in` domain verification.
- **Search Metadata (10 pts):** Document checklist and relevant search keywords.

Detailed reports are output in both machine-readable JSON (`data/reports/data_quality_report.json`) and formatted Markdown (`data/reports/data_quality_report.md`).
