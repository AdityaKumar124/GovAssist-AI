#!/usr/bin/env python3
"""
GovAssist AI - Dataset Inspection System
Analyzes the existing government schemes dataset, reporting structural integrity,
category distribution, missing fields, duplicates, and official source credibility.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse


def load_dataset(file_path: Path) -> list:
    """Load and parse JSON dataset."""
    if not file_path.exists():
        raise FileNotFoundError(f"Dataset not found at {file_path}")
    with open(file_path, "r", encoding="utf-8-sig") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON list of schemes, got {type(data).__name__}")
    return data


def is_official_gov_source(url: str) -> bool:
    """Check if the URL belongs to an official Indian government domain (.gov.in or .nic.in)."""
    if not url or not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url.strip())
        netloc = parsed.netloc.lower()
        # Official Indian domains typically end with .gov.in or .nic.in
        return (
            netloc.endswith(".gov.in")
            or netloc.endswith(".nic.in")
            or netloc.endswith(".gov.in:443")
            or netloc.endswith(".nic.in:443")
            or netloc in ["www.mudra.org.in", "mudra.org.in"]  # Official SIDBI/MUDRA entity
        )
    except Exception:
        return False


def inspect_dataset(schemes: list) -> dict:
    """
    Perform deep statistical and quality inspection of the schemes dataset.
    """
    total = len(schemes)
    central_schemes = []
    state_schemes = []
    state_distribution = Counter()
    category_distribution = Counter()

    missing_descriptions = []
    missing_eligibility = []
    missing_benefits = []
    missing_application_urls = []
    non_gov_urls = []
    missing_documents = []
    missing_keywords = []

    seen_ids = set()
    seen_names = {}
    seen_urls = {}
    duplicate_records = []

    for idx, s in enumerate(schemes):
        scheme_id = s.get("id")
        name = s.get("name")
        desc = s.get("description")
        cat = s.get("category", "unspecified")
        benefits = s.get("benefits")
        eligibility = s.get("eligibility", {})
        url = s.get("applicationUrl")
        state = s.get("state")
        docs = s.get("documents", [])
        keywords = s.get("keywords", [])

        # ID duplicates
        if not scheme_id:
            duplicate_records.append({"index": idx, "reason": "Missing ID", "scheme": name or f"Index {idx}"})
        elif scheme_id in seen_ids:
            duplicate_records.append({"index": idx, "id": scheme_id, "reason": "Duplicate ID", "scheme": name})
        else:
            seen_ids.add(scheme_id)

        # Name duplicates (normalized)
        if name:
            norm_name = re.sub(r"[^a-z0-9]", "", name.lower())
            if norm_name in seen_names:
                duplicate_records.append({
                    "index": idx,
                    "id": scheme_id,
                    "reason": f"Duplicate/Near-identical name with '{seen_names[norm_name]}'",
                    "scheme": name
                })
            else:
                seen_names[norm_name] = name

        # URL duplicates
        if url:
            clean_url = url.strip().rstrip("/")
            if clean_url in seen_urls:
                duplicate_records.append({
                    "index": idx,
                    "id": scheme_id,
                    "reason": f"Duplicate URL with scheme '{seen_urls[clean_url]}'",
                    "url": clean_url
                })
            else:
                seen_urls[clean_url] = name

        # Central vs State
        if state and str(state).strip():
            state_schemes.append(scheme_id or f"index_{idx}")
            state_distribution[str(state).strip().lower()] += 1
        else:
            central_schemes.append(scheme_id or f"index_{idx}")

        # Category
        category_distribution[str(cat).strip().lower()] += 1

        # Missing checks
        if not desc or len(str(desc).strip()) < 20:
            missing_descriptions.append({"id": scheme_id, "name": name, "length": len(str(desc).strip()) if desc else 0})

        if not benefits or len(str(benefits).strip()) < 10:
            missing_benefits.append({"id": scheme_id, "name": name})

        # Eligibility check
        if not eligibility or not isinstance(eligibility, dict):
            missing_eligibility.append({"id": scheme_id, "name": name, "reason": "Eligibility object missing"})
        else:
            # Check if completely empty
            has_criteria = any([
                eligibility.get("minAge") is not None,
                eligibility.get("maxAge") is not None,
                eligibility.get("maxIncome") is not None,
                bool(eligibility.get("occupations")),
                bool(eligibility.get("gender")),
            ])
            if not has_criteria:
                missing_eligibility.append({"id": scheme_id, "name": name, "reason": "All eligibility criteria empty"})

        # URL and source checks
        if not url or not str(url).strip():
            missing_application_urls.append({"id": scheme_id, "name": name})
        else:
            if not is_official_gov_source(url):
                non_gov_urls.append({"id": scheme_id, "name": name, "url": url})

        if not docs or len(docs) == 0:
            missing_documents.append({"id": scheme_id, "name": name})

        if not keywords or len(keywords) == 0:
            missing_keywords.append({"id": scheme_id, "name": name})

    # Completeness calculation
    total_fields = total * 8  # 8 core attributes per scheme
    filled_fields = total_fields - (
        len(missing_descriptions)
        + len(missing_benefits)
        + len(missing_eligibility)
        + len(missing_application_urls)
        + len(missing_documents)
        + len(missing_keywords)
    )
    completeness_score = round((filled_fields / total_fields * 100), 2) if total_fields > 0 else 0.0

    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {
            "total_schemes": total,
            "central_schemes_count": len(central_schemes),
            "state_schemes_count": len(state_schemes),
            "completeness_score_percent": completeness_score,
        },
        "central_schemes": central_schemes,
        "state_schemes": state_schemes,
        "state_distribution": dict(state_distribution),
        "category_distribution": dict(category_distribution),
        "deficiencies": {
            "missing_descriptions_count": len(missing_descriptions),
            "missing_descriptions": missing_descriptions,
            "missing_eligibility_count": len(missing_eligibility),
            "missing_eligibility": missing_eligibility,
            "missing_benefits_count": len(missing_benefits),
            "missing_benefits": missing_benefits,
            "missing_application_urls_count": len(missing_application_urls),
            "missing_application_urls": missing_application_urls,
            "non_official_gov_urls_count": len(non_gov_urls),
            "non_official_gov_urls": non_gov_urls,
            "missing_documents_count": len(missing_documents),
            "missing_documents": missing_documents,
            "missing_keywords_count": len(missing_keywords),
            "missing_keywords": keywords,
            "duplicate_records_count": len(duplicate_records),
            "duplicate_records": duplicate_records,
        },
    }

    return report


def print_human_report(report: dict, source_file: str):
    """Print clean formatted CLI output."""
    summary = report["summary"]
    defs = report["deficiencies"]

    print("\n" + "=" * 65)
    print("      GovAssist AI — Dataset Inspection & Quality Audit")
    print("=" * 65)
    print(f" Source File        : {source_file}")
    print(f" Audit Timestamp    : {report['timestamp']}")
    print("-" * 65)
    print(f" Total Schemes      : {summary['total_schemes']}")
    print(f" Central Schemes    : {summary['central_schemes_count']} ({(summary['central_schemes_count']/summary['total_schemes']*100):.1f}%)")
    print(f" State Schemes      : {summary['state_schemes_count']} ({(summary['state_schemes_count']/summary['total_schemes']*100):.1f}%)")
    print(f" Completeness Score : {summary['completeness_score_percent']}%")
    print("-" * 65)

    print("\n[+] CATEGORY DISTRIBUTION:")
    for cat, count in sorted(report["category_distribution"].items(), key=lambda x: -x[1]):
        pct = (count / summary["total_schemes"]) * 100
        print(f"    - {cat:<18}: {count:>2} scheme(s) ({pct:>5.1f}%)")

    if report["state_distribution"]:
        print("\n[+] STATE DISTRIBUTION:")
        for state, count in sorted(report["state_distribution"].items(), key=lambda x: -x[1]):
            print(f"    - {state.title():<18}: {count:>2} scheme(s)")

    print("\n[+] DEFICIENCY & COMPLIANCE SUMMARY:")
    print(f"    - Missing Descriptions       : {defs['missing_descriptions_count']}")
    print(f"    - Missing / Incomplete Elig. : {defs['missing_eligibility_count']}")
    print(f"    - Missing Benefits           : {defs['benefits' if 'benefits' in defs else 'missing_benefits_count']}")
    print(f"    - Missing Application URLs   : {defs['missing_application_urls_count']}")
    print(f"    - Non-Gov / Unofficial URLs  : {defs['non_official_gov_urls_count']}")
    print(f"    - Missing Required Documents : {defs['missing_documents_count']}")
    print(f"    - Missing Search Keywords    : {defs['missing_keywords_count']}")
    print(f"    - Duplicate Records Detected : {defs['duplicate_records_count']}")

    if defs["duplicate_records_count"] > 0:
        print("\n[!] DUPLICATES FOUND:")
        for dup in defs["duplicate_records"]:
            print(f"    * {dup}")

    if defs["non_official_gov_urls_count"] > 0:
        print("\n[!] NON-GOV / UNOFFICIAL PORTALS DETECTED:")
        for item in defs["non_official_gov_urls"]:
            print(f"    * [{item['id']}] {item['name']}: {item['url']}")

    print("=" * 65 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Inspect GovAssist AI Scheme Dataset")
    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        default=Path("schemes.json"),
        help="Path to dataset JSON file (default: schemes.json)",
    )
    parser.add_argument(
        "--output-report",
        "-o",
        type=Path,
        default=Path("data/reports/dataset_inspection_report.json"),
        help="Path to save JSON report (default: data/reports/dataset_inspection_report.json)",
    )
    args = parser.parse_args()

    try:
        schemes = load_dataset(args.input)
        report = inspect_dataset(schemes)
        print_human_report(report, str(args.input))

        # Ensure reports directory exists
        args.output_report.parent.mkdir(parents=True, exist_ok=True)
        with open(args.output_report, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        print(f"[✓] Detailed inspection report saved to: {args.output_report}\n")

    except Exception as e:
        print(f"\n[ERROR] Inspection failed: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
