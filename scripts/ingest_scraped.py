#!/usr/bin/env python3
"""
GovAssist AI - Scraper Data Ingestion & Upsert Utility
Bridge module for future Python scrapers: safely ingests raw scraped scheme batches,
cleans, validates, deduplicates, and merges them into the processed dataset without data loss.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from clean_dataset import clean_dataset
from deduplicate_dataset import deduplicate_and_merge
from validate_dataset import validate_dataset


def ingest_scraped_batch(
    raw_batch_file: Path,
    target_dataset_file: Path = Path("data/processed/schemes_standardized.json"),
    rejected_dir: Path = Path("data/rejected"),
) -> Dict[str, Any]:
    """
    Ingest a new batch of schemes from a scraper, clean, validate, and merge.
    """
    if not raw_batch_file.exists():
        raise FileNotFoundError(f"Scraped batch file not found: {raw_batch_file}")

    with open(raw_batch_file, "r", encoding="utf-8-sig") as f:
        new_raw_data = json.load(f)

    if not isinstance(new_raw_data, list):
        raise ValueError(f"Expected list of schemes in {raw_batch_file}, got {type(new_raw_data).__name__}")

    # Load existing processed dataset if available
    existing_schemes = []
    if target_dataset_file.exists():
        with open(target_dataset_file, "r", encoding="utf-8-sig") as f:
            existing_schemes = json.load(f)

    # 1. Clean the new batch
    cleaned_result = clean_dataset(new_raw_data)
    valid_cleaned = cleaned_result["cleaned_schemes"]
    rejected = cleaned_result["rejected_schemes"]

    # 2. Save any rejected items
    if rejected:
        rejected_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rej_file = rejected_dir / f"rejected_ingest_{timestamp}.json"
        with open(rej_file, "w", encoding="utf-8") as f:
            json.dump(rejected, f, indent=2, ensure_ascii=False)
        print(f"[!] {len(rejected)} invalid records logged to: {rej_file}")

    # 3. Deduplicate and merge with existing dataset
    merged_dataset, stats = deduplicate_and_merge(existing_schemes, valid_cleaned)

    # 4. Save merged dataset
    target_dataset_file.parent.mkdir(parents=True, exist_ok=True)
    with open(target_dataset_file, "w", encoding="utf-8") as f:
        json.dump(merged_dataset, f, indent=2, ensure_ascii=False)

    return {
        "batch_file": str(raw_batch_file),
        "target_file": str(target_dataset_file),
        "input_count": len(new_raw_data),
        "valid_cleaned_count": len(valid_cleaned),
        "rejected_count": len(rejected),
        "added_count": stats["added_count"],
        "updated_count": stats["updated_count"],
        "final_dataset_total": stats["final_total"],
    }


def main():
    parser = argparse.ArgumentParser(description="Ingest Scraped Schemes into GovAssist AI Dataset")
    parser.add_argument("--batch", "-b", type=Path, required=True, help="Path to raw scraped JSON batch file")
    parser.add_argument("--target", "-t", type=Path, default=Path("data/processed/schemes_standardized.json"))
    args = parser.parse_args()

    try:
        res = ingest_scraped_batch(args.batch, args.target)
        print("\n" + "=" * 60)
        print("      GovAssist AI — Scraped Batch Ingestion Summary")
        print("=" * 60)
        print(f" Ingested Batch      : {res['batch_file']}")
        print(f" Records in Batch    : {res['input_count']}")
        print(f" Valid & Cleaned     : {res['valid_cleaned_count']}")
        print(f" Rejected (Invalid)  : {res['rejected_count']}")
        print(f" New Schemes Added   : {res['added_count']}")
        print(f" Schemes Updated     : {res['updated_count']}")
        print(f" Total Active Schemes: {res['final_dataset_total']}")
        print("-" * 60)
        print(f" [✓] Target dataset updated: {res['target_file']}")
        print("=" * 60 + "\n")
    except Exception as e:
        print(f"[ERROR] Ingestion failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
