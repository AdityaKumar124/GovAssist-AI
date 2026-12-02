#!/usr/bin/env python3
"""
GovAssist AI - Dataset Validation Module
Enforces strict schema compliance, data types, value boundaries,
and official source verification for government schemes.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse
from typing import Dict, Any, Tuple, List

CANONICAL_CATEGORIES = {
    "agriculture",
    "health",
    "housing",
    "finance",
    "employment",
    "education",
    "social_welfare",
    "women_and_child",
    "skills_and_training",
    "business",
    "general",
}

CANONICAL_STATES_UTS = {
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh",
    "goa", "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka",
    "kerala", "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram",
    "nagaland", "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu",
    "telangana", "tripura", "uttar pradesh", "uttarakhand", "west bengal",
    "delhi", "jammu and kashmir", "ladakh", "puducherry", "chandigarh",
    "andaman and nicobar islands", "dadra and nagar haveli and daman and diu",
    "lakshadweep"
}


def is_valid_url(url: str) -> bool:
    """Validate URL format and protocol."""
    if not isinstance(url, str) or not url.strip():
        return False
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def is_official_gov_domain(url: str) -> bool:
    """Check if the URL belongs to an official government domain."""
    if not is_valid_url(url):
        return False
    try:
        netloc = urlparse(url.strip()).netloc.lower()
        return (
            netloc.endswith(".gov.in")
            or netloc.endswith(".nic.in")
            or netloc in ("www.mudra.org.in", "mudra.org.in")
        )
    except Exception:
        return False


def validate_scheme(scheme: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
    """
    Validate a single scheme record.
    Returns:
        (is_valid, errors, warnings)
        - errors: critical issues causing record rejection.
        - warnings: issues flagging the record for manual review.
    """
    errors: List[str] = []
    warnings: List[str] = []

    if not isinstance(scheme, dict):
        return False, ["Record is not a JSON dictionary/object"], []

    # 1. ID Check
    scheme_id = scheme.get("id")
    if not scheme_id or not isinstance(scheme_id, str) or not scheme_id.strip():
        errors.append("Field 'id' is required and must be a non-empty string")
    elif not re.match(r"^[a-z0-9-_]+$", scheme_id.strip(), re.IGNORECASE):
        warnings.append(f"Field 'id' '{scheme_id}' should use kebab-case or slug format")

    # 2. Name Check
    name = scheme.get("name")
    if not name or not isinstance(name, str) or len(name.strip()) < 3:
        errors.append("Field 'name' is required and must be at least 3 characters")

    # 3. Description Check
    desc = scheme.get("description")
    if not desc or not isinstance(desc, str) or len(desc.strip()) < 15:
        errors.append("Field 'description' is required and must contain substantive text (>= 15 chars)")

    # 4. Category Check
    cat = scheme.get("category")
    if not cat or not isinstance(cat, str):
        errors.append("Field 'category' is required and must be a string")
    elif cat.strip().lower() not in CANONICAL_CATEGORIES:
        warnings.append(f"Category '{cat}' is not in standard taxonomy: {sorted(CANONICAL_CATEGORIES)}")

    # 5. Benefits Check
    benefits = scheme.get("benefits")
    if not benefits or not isinstance(benefits, str) or len(benefits.strip()) < 5:
        errors.append("Field 'benefits' is required and must be a non-empty string")

    # 6. Eligibility Check
    eligibility = scheme.get("eligibility")
    if eligibility is None:
        errors.append("Field 'eligibility' object is missing")
    elif not isinstance(eligibility, dict):
        errors.append("Field 'eligibility' must be a dictionary")
    else:
        # minAge
        min_age = eligibility.get("minAge")
        if min_age is not None:
            if not isinstance(min_age, (int, float)) or min_age < 0 or min_age > 120:
                errors.append(f"eligibility.minAge must be an integer between 0 and 120, got: {min_age}")

        # maxAge
        max_age = eligibility.get("maxAge")
        if max_age is not None:
            if not isinstance(max_age, (int, float)) or max_age < 0 or max_age > 120:
                errors.append(f"eligibility.maxAge must be an integer between 0 and 120, got: {max_age}")
            if min_age is not None and max_age is not None and max_age < min_age:
                errors.append(f"eligibility.maxAge ({max_age}) cannot be less than minAge ({min_age})")

        # maxIncome
        max_income = eligibility.get("maxIncome")
        if max_income is not None:
            if not isinstance(max_income, (int, float)) or max_income < 0:
                errors.append(f"eligibility.maxIncome must be a non-negative number, got: {max_income}")

        # occupations
        occupations = eligibility.get("occupations")
        if occupations is not None and not isinstance(occupations, list):
            errors.append("eligibility.occupations must be a list of strings")

        # gender
        gender = eligibility.get("gender")
        if gender is not None and gender not in ("any", "male", "female"):
            warnings.append(f"eligibility.gender '{gender}' should be one of 'any', 'male', 'female'")

    # 7. Application URL Check
    app_url = scheme.get("applicationUrl")
    if not app_url:
        warnings.append("Field 'applicationUrl' is missing")
    elif not is_valid_url(app_url):
        errors.append(f"Field 'applicationUrl' '{app_url}' is not a valid HTTP/HTTPS URL")
    elif not is_official_gov_domain(app_url):
        warnings.append(f"Application URL '{app_url}' is not hosted on an official .gov.in / .nic.in domain")

    # 8. Documents Check
    docs = scheme.get("documents")
    if docs is not None and not isinstance(docs, list):
        errors.append("Field 'documents' must be a list of strings")

    # 9. Keywords Check
    keywords = scheme.get("keywords")
    if keywords is not None and not isinstance(keywords, list):
        errors.append("Field 'keywords' must be a list of strings")

    # 10. State Check
    state = scheme.get("state")
    if state is not None and str(state).strip():
        state_str = str(state).strip().lower()
        if state_str not in CANONICAL_STATES_UTS:
            warnings.append(f"State '{state}' does not match canonical Indian states/UTs list")

    is_valid = len(errors) == 0
    return is_valid, errors, warnings


def validate_dataset(schemes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Validate full dataset of schemes."""
    valid_count = 0
    rejected_count = 0
    review_needed_count = 0

    valid_schemes = []
    rejected_schemes = []
    review_needed_schemes = []

    for idx, scheme in enumerate(schemes):
        is_valid, errors, warnings = validate_scheme(scheme)
        scheme_id = scheme.get("id", f"index_{idx}")

        if is_valid:
            valid_count += 1
            valid_schemes.append(scheme)
            if warnings:
                review_needed_count += 1
                review_needed_schemes.append({
                    "id": scheme_id,
                    "name": scheme.get("name"),
                    "warnings": warnings,
                })
        else:
            rejected_count += 1
            rejected_schemes.append({
                "id": scheme_id,
                "name": scheme.get("name", "Unknown"),
                "errors": errors,
                "warnings": warnings,
                "raw_record": scheme,
            })

    return {
        "total": len(schemes),
        "valid_count": valid_count,
        "rejected_count": rejected_count,
        "review_needed_count": review_needed_count,
        "valid_schemes": valid_schemes,
        "rejected_schemes": rejected_schemes,
        "review_needed_schemes": review_needed_schemes,
    }


def main():
    parser = argparse.ArgumentParser(description="Validate GovAssist AI Scheme Dataset")
    parser.add_argument("--input", "-i", type=Path, default=Path("schemes.json"))
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File not found {args.input}", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8-sig") as f:
        schemes = json.load(f)

    result = validate_dataset(schemes)

    print("\n" + "=" * 60)
    print("      GovAssist AI — Dataset Schema Validation")
    print("=" * 60)
    print(f" Total Checked  : {result['total']}")
    print(f" Valid Records  : {result['valid_count']} ({(result['valid_count']/result['total']*100):.1f}%)")
    print(f" Rejected       : {result['rejected_count']}")
    print(f" Review Needed  : {result['review_needed_count']}")
    print("-" * 60)

    if result["rejected_schemes"]:
        print("\n[!] REJECTED SCHEMES:")
        for r in result["rejected_schemes"]:
            print(f"  - [{r['id']}] {r['name']}: {', '.join(r['errors'])}")

    if result["review_needed_schemes"]:
        print("\n[*] SCHEMES FLAGGED FOR REVIEW (Non-critical warnings):")
        for r in result["review_needed_schemes"]:
            print(f"  - [{r['id']}] {r['name']}: {', '.join(r['warnings'])}")

    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
