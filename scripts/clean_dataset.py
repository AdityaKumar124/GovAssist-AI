#!/usr/bin/env python3
"""
GovAssist AI - Dataset Cleaning Pipeline
Normalizes text, categories, states, URLs, and data types across scheme records.
Separates invalid/rejected records and identifies records requiring manual review.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse

# Import validation logic
from validate_dataset import (
    validate_scheme,
    CANONICAL_CATEGORIES,
    CANONICAL_STATES_UTS,
)

# Category alias mappings
CATEGORY_MAPPINGS = {
    "agri": "agriculture",
    "kisan": "agriculture",
    "farming": "agriculture",
    "health": "health",
    "medical": "health",
    "healthcare": "health",
    "housing": "housing",
    "awas": "housing",
    "home": "housing",
    "shelter": "housing",
    "finance": "finance",
    "financial": "finance",
    "banking": "finance",
    "loan": "finance",
    "business": "finance",
    "employment": "employment",
    "job": "employment",
    "labor": "employment",
    "labour": "employment",
    "work": "employment",
    "education": "education",
    "scholarship": "education",
    "student": "education",
    "study": "education",
    "social_welfare": "social_welfare",
    "welfare": "social_welfare",
    "women": "women_and_child",
    "child": "women_and_child",
    "women and child": "women_and_child",
    "skills": "skills_and_training",
    "training": "skills_and_training",
}

# State name aliases/corrections
STATE_MAPPINGS = {
    "karnataka": "karnataka",
    "maharashtra": "maharashtra",
    "tamil nadu": "tamil nadu",
    "tamilnadu": "tamil nadu",
    "tn": "tamil nadu",
    "up": "uttar pradesh",
    "uttar pradesh": "uttar pradesh",
    "mp": "madhya pradesh",
    "madhya pradesh": "madhya pradesh",
    "ap": "andhra pradesh",
    "andhra pradesh": "andhra pradesh",
    "west bengal": "west bengal",
    "wb": "west bengal",
    "nct of delhi": "delhi",
    "delhi": "delhi",
    "all india": None,
    "central": None,
    "national": None,
    "none": None,
    "": None,
}


def normalize_text(text: Optional[str]) -> str:
    """Normalize whitespace, typography, and quotes in text strings."""
    if not text or not isinstance(text, str):
        return ""
    # Standardize unicode quotes and dashes
    s = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    s = s.replace("–", "-").replace("—", "-")
    # Collapse multiple whitespaces/newlines into clean spacing
    s = re.sub(r"\r\n", "\n", s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def normalize_category(cat: Optional[str]) -> str:
    """Map category string to canonical classification."""
    if not cat or not isinstance(cat, str):
        return "general"
    clean_cat = cat.strip().lower()
    return CATEGORY_MAPPINGS.get(clean_cat, clean_cat)


def normalize_state(state: Optional[str]) -> Optional[str]:
    """Map state to standard lowercase state name or None for central schemes."""
    if not state or not isinstance(state, str):
        return None
    clean_state = state.strip().lower()
    if clean_state in STATE_MAPPINGS:
        return STATE_MAPPINGS[clean_state]
    if clean_state in CANONICAL_STATES_UTS:
        return clean_state
    return clean_state


def normalize_url(url: Optional[str]) -> Optional[str]:
    """Clean and validate URL format."""
    if not url or not isinstance(url, str):
        return None
    cleaned = url.strip()
    if not cleaned.startswith("http://") and not cleaned.startswith("https://"):
        cleaned = "https://" + cleaned
    # Remove trailing slash
    return cleaned.rstrip("/")


def normalize_list(items: Optional[List[Any]]) -> List[str]:
    """Clean and deduplicate list of strings."""
    if not items or not isinstance(items, list):
        return []
    seen = set()
    result = []
    for item in items:
        if isinstance(item, str) and item.strip():
            clean_item = normalize_text(item)
            key = clean_item.lower()
            if key not in seen:
                seen.add(key)
                result.append(clean_item)
    return result


def clean_scheme(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Clean and standardize a single scheme record.
    Preserves all existing data while applying normalization.
    """
    cleaned: Dict[str, Any] = {}

    # ID
    raw_id = raw.get("id", "")
    if raw_id:
        cleaned["id"] = str(raw_id).strip().lower().replace(" ", "-")
    else:
        # Fallback to slugified name if ID missing
        raw_name = raw.get("name", "unnamed-scheme")
        cleaned["id"] = re.sub(r"[^a-z0-9]+", "-", str(raw_name).lower()).strip("-")

    # Name
    cleaned["name"] = normalize_text(raw.get("name", ""))

    # Description
    cleaned["description"] = normalize_text(raw.get("description", ""))

    # Category
    cleaned["category"] = normalize_category(raw.get("category"))

    # Eligibility
    raw_elig = raw.get("eligibility", {})
    if isinstance(raw_elig, dict):
        cleaned_elig: Dict[str, Any] = {}
        # minAge
        if "minAge" in raw_elig and raw_elig["minAge"] is not None:
            try:
                cleaned_elig["minAge"] = int(raw_elig["minAge"])
            except (ValueError, TypeError):
                cleaned_elig["minAge"] = None
        # maxAge
        if "maxAge" in raw_elig and raw_elig["maxAge"] is not None:
            try:
                cleaned_elig["maxAge"] = int(raw_elig["maxAge"])
            except (ValueError, TypeError):
                cleaned_elig["maxAge"] = None
        # maxIncome
        if "maxIncome" in raw_elig and raw_elig["maxIncome"] is not None:
            try:
                cleaned_elig["maxIncome"] = int(float(raw_elig["maxIncome"]))
            except (ValueError, TypeError):
                cleaned_elig["maxIncome"] = None
        # occupations
        cleaned_elig["occupations"] = normalize_list(raw_elig.get("occupations", []))
        # gender
        if "gender" in raw_elig and raw_elig["gender"]:
            gender_val = str(raw_elig["gender"]).strip().lower()
            if gender_val in ("any", "male", "female"):
                cleaned_elig["gender"] = gender_val

        cleaned["eligibility"] = cleaned_elig
    else:
        cleaned["eligibility"] = {"occupations": []}

    # Benefits
    cleaned["benefits"] = normalize_text(raw.get("benefits", ""))

    # Application URL
    app_url = normalize_url(raw.get("applicationUrl"))
    if app_url:
        cleaned["applicationUrl"] = app_url

    # Documents
    cleaned["documents"] = normalize_list(raw.get("documents", []))

    # Keywords
    cleaned["keywords"] = normalize_list(raw.get("keywords", []))

    # State (None if Central)
    normalized_state = normalize_state(raw.get("state"))
    if normalized_state:
        cleaned["state"] = normalized_state

    # Add standard metadata
    cleaned["level"] = "state" if normalized_state else "central"

    return cleaned


def clean_dataset(raw_schemes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Process full dataset through cleaning, schema validation, and separation.
    """
    cleaned_schemes = []
    rejected_schemes = []
    review_needed_schemes = []

    for idx, raw in enumerate(raw_schemes):
        cleaned = clean_scheme(raw)
        is_valid, errors, warnings = validate_scheme(cleaned)

        if is_valid:
            cleaned_schemes.append(cleaned)
            if warnings:
                review_needed_schemes.append({
                    "id": cleaned.get("id"),
                    "name": cleaned.get("name"),
                    "warnings": warnings,
                    "scheme": cleaned,
                })
        else:
            rejected_schemes.append({
                "index": idx,
                "id": raw.get("id", f"index_{idx}"),
                "name": raw.get("name", "Unknown"),
                "errors": errors,
                "raw_record": raw,
            })

    return {
        "total_input": len(raw_schemes),
        "cleaned_count": len(cleaned_schemes),
        "rejected_count": len(rejected_schemes),
        "review_needed_count": len(review_needed_schemes),
        "cleaned_schemes": cleaned_schemes,
        "rejected_schemes": rejected_schemes,
        "review_needed_schemes": review_needed_schemes,
    }


def main():
    parser = argparse.ArgumentParser(description="Clean GovAssist AI Scheme Dataset")
    parser.add_argument("--input", "-i", type=Path, default=Path("schemes.json"))
    parser.add_argument("--output", "-o", type=Path, default=Path("data/processed/schemes_cleaned.json"))
    parser.add_argument("--rejected-output", "-r", type=Path, default=Path("data/rejected/rejected_schemes.json"))
    parser.add_argument("--review-output", "-m", type=Path, default=Path("data/reports/manual_review_needed.json"))
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: Input file {args.input} does not exist", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8-sig") as f:
        raw_data = json.load(f)

    result = clean_dataset(raw_data)

    # Ensure parent directories exist
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.rejected_output.parent.mkdir(parents=True, exist_ok=True)
    args.review_output.parent.mkdir(parents=True, exist_ok=True)

    # Save cleaned schemes
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result["cleaned_schemes"], f, indent=2, ensure_ascii=False)

    # Save rejected schemes
    with open(args.rejected_output, "w", encoding="utf-8") as f:
        json.dump(result["rejected_schemes"], f, indent=2, ensure_ascii=False)

    # Save review-needed schemes
    with open(args.review_output, "w", encoding="utf-8") as f:
        json.dump(result["review_needed_schemes"], f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("      GovAssist AI — Dataset Cleaning Summary")
    print("=" * 60)
    print(f" Total Input Records : {result['total_input']}")
    print(f" Successfully Cleaned: {result['cleaned_count']} records")
    print(f" Rejected Records    : {result['rejected_count']} records")
    print(f" Flagged for Review  : {result['review_needed_count']} records")
    print("-" * 60)
    print(f" [✓] Cleaned dataset saved to : {args.output}")
    print(f" [✓] Rejected records saved to: {args.rejected_output}")
    print(f" [✓] Review list saved to     : {args.review_output}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
