#!/usr/bin/env python3
"""
GovAssist AI - Dataset Deduplication & Merge Engine
Detects duplicates by ID, normalized name, and canonical URL.
Provides safe merging and future scraper integration without data loss.
"""

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Dict, Any, List, Tuple, Set


def simplify_name(name: str) -> str:
    """Normalize a scheme name for similarity comparison."""
    if not name:
        return ""
    # Remove parenthetical acronyms like (Pradhan Mantri Awas Yojana)
    s = re.sub(r"\(.*?\)", "", name.lower())
    # Remove common prefix/suffix words for government schemes
    stopwords = ["scheme", "yojana", "pradhan", "mantri", "national", "central", "state", "the", "mission"]
    tokens = re.findall(r"[a-z0-9]+", s)
    filtered = [t for t in tokens if t not in stopwords]
    return "".join(filtered) if filtered else "".join(tokens)


def normalize_url_key(url: str) -> str:
    """Normalize URL for duplicate identification."""
    if not url:
        return ""
    u = url.strip().lower()
    u = re.sub(r"^https?://(www\.)?", "", u)
    return u.rstrip("/")


def find_duplicates(schemes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Find duplicate schemes in a list based on ID, normalized name, and URL.
    Returns list of duplicate pairs/clusters with reason and similarity score.
    """
    duplicates = []
    seen_ids: Dict[str, Dict[str, Any]] = {}
    seen_names: Dict[str, Dict[str, Any]] = {}
    seen_urls: Dict[str, Dict[str, Any]] = {}

    for idx, s in enumerate(schemes):
        scheme_id = s.get("id")
        name = s.get("name", "")
        url = s.get("applicationUrl", "")

        # 1. Exact ID Match
        if scheme_id:
            if scheme_id in seen_ids:
                duplicates.append({
                    "type": "exact_id",
                    "id": scheme_id,
                    "primary_index": seen_ids[scheme_id]["index"],
                    "primary_name": seen_ids[scheme_id]["name"],
                    "duplicate_index": idx,
                    "duplicate_name": name,
                    "reason": f"Exact matching ID '{scheme_id}'",
                })
            else:
                seen_ids[scheme_id] = {"index": idx, "name": name, "record": s}

        # 2. Name Similarity Match
        simple_name = simplify_name(name)
        if simple_name:
            if simple_name in seen_names:
                duplicates.append({
                    "type": "exact_normalized_name",
                    "id": scheme_id,
                    "primary_index": seen_names[simple_name]["index"],
                    "primary_name": seen_names[simple_name]["name"],
                    "duplicate_index": idx,
                    "duplicate_name": name,
                    "reason": f"Normalized name match with '{seen_names[simple_name]['name']}'",
                })
            else:
                # Check fuzzy similarity with existing names
                for prev_simple, prev_info in seen_names.items():
                    ratio = difflib.SequenceMatcher(None, simple_name, prev_simple).ratio()
                    if ratio >= 0.88 and scheme_id != prev_info["record"].get("id"):
                        duplicates.append({
                            "type": "fuzzy_name_match",
                            "id": scheme_id,
                            "similarity": round(ratio, 3),
                            "primary_index": prev_info["index"],
                            "primary_name": prev_info["name"],
                            "duplicate_index": idx,
                            "duplicate_name": name,
                            "reason": f"High name similarity ({round(ratio*100, 1)}%) with '{prev_info['name']}'",
                        })
                seen_names[simple_name] = {"index": idx, "name": name, "record": s}

        # 3. Exact URL Match
        url_key = normalize_url_key(url)
        if url_key:
            if url_key in seen_urls:
                # Only flag as duplicate if not same scheme
                if scheme_id != seen_urls[url_key]["record"].get("id"):
                    duplicates.append({
                        "type": "shared_url",
                        "id": scheme_id,
                        "primary_index": seen_urls[url_key]["index"],
                        "primary_name": seen_urls[url_key]["name"],
                        "duplicate_index": idx,
                        "duplicate_name": name,
                        "url": url,
                        "reason": f"Shares identical application URL with '{seen_urls[url_key]['name']}'",
                    })
            else:
                seen_urls[url_key] = {"index": idx, "name": name, "record": s}

    return duplicates


def merge_scheme_records(primary: Dict[str, Any], secondary: Dict[str, Any]) -> Dict[str, Any]:
    """
    Safely merge two duplicate records, retaining the richest information
    without fabricating or overwriting valid existing values.
    """
    merged = dict(primary)

    # Longer description is preferred
    if len(secondary.get("description", "")) > len(merged.get("description", "")):
        merged["description"] = secondary["description"]

    # Combine unique documents
    docs = set(merged.get("documents", []))
    for d in secondary.get("documents", []):
        docs.add(d)
    merged["documents"] = list(docs)

    # Combine unique keywords
    kws = set(merged.get("keywords", []))
    for k in secondary.get("keywords", []):
        kws.add(k)
    merged["keywords"] = list(kws)

    # Merge eligibility details if missing in primary
    prim_elig = merged.get("eligibility", {})
    sec_elig = secondary.get("eligibility", {})
    if isinstance(sec_elig, dict):
        if prim_elig.get("minAge") is None and sec_elig.get("minAge") is not None:
            prim_elig["minAge"] = sec_elig["minAge"]
        if prim_elig.get("maxAge") is None and sec_elig.get("maxAge") is not None:
            prim_elig["maxAge"] = sec_elig["maxAge"]
        if prim_elig.get("maxIncome") is None and sec_elig.get("maxIncome") is not None:
            prim_elig["maxIncome"] = sec_elig["maxIncome"]
        # Merge occupations
        occs = set(prim_elig.get("occupations", []))
        for o in sec_elig.get("occupations", []):
            occs.add(o)
        prim_elig["occupations"] = list(occs)
        merged["eligibility"] = prim_elig

    if not merged.get("applicationUrl") and secondary.get("applicationUrl"):
        merged["applicationUrl"] = secondary["applicationUrl"]

    return merged


def deduplicate_dataset(schemes: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Deduplicate a list of schemes.
    Returns:
        (unique_schemes, duplicates_log)
    """
    duplicates_log = find_duplicates(schemes)
    duplicate_indices = {d["duplicate_index"] for d in duplicates_log if d["type"] in ("exact_id", "exact_normalized_name")}

    unique_schemes = []
    for idx, s in enumerate(schemes):
        if idx not in duplicate_indices:
            unique_schemes.append(s)

    return unique_schemes, duplicates_log


def deduplicate_and_merge(
    existing_schemes: List[Dict[str, Any]], new_schemes: List[Dict[str, Any]]
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Ingest new schemes (e.g. from future scrapers) and merge with existing dataset without creating duplicates.
    """
    existing_ids = {s.get("id"): i for i, s in enumerate(existing_schemes) if s.get("id")}
    existing_names = {simplify_name(s.get("name", "")): i for i, s in enumerate(existing_schemes) if s.get("name")}

    merged_dataset = [dict(s) for s in existing_schemes]
    added_count = 0
    updated_count = 0
    skipped_count = 0
    merge_log = []

    for new_s in new_schemes:
        new_id = new_s.get("id")
        new_name_key = simplify_name(new_s.get("name", ""))

        target_idx = None
        match_type = None

        if new_id and new_id in existing_ids:
            target_idx = existing_ids[new_id]
            match_type = "id"
        elif new_name_key and new_name_key in existing_names:
            target_idx = existing_names[new_name_key]
            match_type = "name"

        if target_idx is not None:
            # Merge with existing
            old_record = merged_dataset[target_idx]
            merged_dataset[target_idx] = merge_scheme_records(old_record, new_s)
            updated_count += 1
            merge_log.append({
                "action": "merged",
                "matched_by": match_type,
                "scheme_id": new_id or old_record.get("id"),
                "name": new_s.get("name"),
            })
        else:
            # Add as new scheme
            merged_dataset.append(new_s)
            added_count += 1
            if new_id:
                existing_ids[new_id] = len(merged_dataset) - 1
            if new_name_key:
                existing_names[new_name_key] = len(merged_dataset) - 1
            merge_log.append({
                "action": "added",
                "scheme_id": new_id,
                "name": new_s.get("name"),
            })

    stats = {
        "existing_total": len(existing_schemes),
        "new_input_total": len(new_schemes),
        "added_count": added_count,
        "updated_count": updated_count,
        "final_total": len(merged_dataset),
        "merge_log": merge_log,
    }

    return merged_dataset, stats


def main():
    parser = argparse.ArgumentParser(description="Deduplicate GovAssist AI Scheme Dataset")
    parser.add_argument("--input", "-i", type=Path, default=Path("data/processed/schemes_cleaned.json"))
    parser.add_argument("--output", "-o", type=Path, default=Path("data/processed/schemes_deduplicated.json"))
    parser.add_argument("--report", "-r", type=Path, default=Path("data/reports/deduplication_report.json"))
    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: File not found {args.input}", file=sys.stderr)
        sys.exit(1)

    with open(args.input, "r", encoding="utf-8-sig") as f:
        schemes = json.load(f)

    unique_schemes, duplicates_log = deduplicate_dataset(schemes)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(unique_schemes, f, indent=2, ensure_ascii=False)

    with open(args.report, "w", encoding="utf-8") as f:
        json.dump({
            "total_input": len(schemes),
            "unique_schemes_count": len(unique_schemes),
            "duplicates_detected_count": len(duplicates_log),
            "duplicates": duplicates_log,
        }, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("      GovAssist AI — Deduplication Summary")
    print("=" * 60)
    print(f" Total Input Schemes  : {len(schemes)}")
    print(f" Unique Schemes       : {len(unique_schemes)}")
    print(f" Duplicates Detected  : {len(duplicates_log)}")
    print("-" * 60)
    print(f" [✓] Deduplicated dataset: {args.output}")
    print(f" [✓] Deduplication report: {args.report}")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
