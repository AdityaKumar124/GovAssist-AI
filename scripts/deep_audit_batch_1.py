#!/usr/bin/env python3
"""
Deep Forensic Inspection of Phase 2.8 Batch 1 Implementation, Reports, Claims & Evidence
"""

import json
from collections import Counter
from pathlib import Path

base_dir = Path(".")

# Load files
with open(base_dir / "data/processed/schemes_batch_1_corrected.json", "r", encoding="utf-8") as f:
    corrected_schemes = json.load(f)

with open(base_dir / "data/processed/schemes_standardized.json", "r", encoding="utf-8") as f:
    standardized_schemes = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_claims.json", "r", encoding="utf-8") as f:
    claims_doc = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_corrections.json", "r", encoding="utf-8") as f:
    corrections_doc = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_manual_review.json", "r", encoding="utf-8") as f:
    manual_review_doc = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_summary.json", "r", encoding="utf-8") as f:
    summary_doc = json.load(f)

with open(base_dir / "data/reports/source_evidence_inventory.json", "r", encoding="utf-8") as f:
    evidence_inv = json.load(f)

claims = claims_doc.get("claims", [])
corrections = corrections_doc.get("corrections", [])
review_items = manual_review_doc.get("review_items", [])
evidence_records = {r.get("scheme_id"): r for r in evidence_inv.get("evidence_records", []) if r.get("scheme_id")}

print("=== 1. CLAIM COUNT AND STATUS MATHEMATICAL AUDIT ===")
print(f"Total claims in report: {len(claims)}")
status_counter = Counter(c["verification_status"] for c in claims)
print(f"Status counts calculated from claims list: {dict(status_counter)}")
print(f"Status counts in metadata: {claims_doc.get('metadata', {}).get('status_distribution')}")
status_match = dict(status_counter) == claims_doc.get("metadata", {}).get("status_distribution")
print(f"Claims metadata matches actual claims: {status_match}")

print("\n=== 2. INVESTIGATE THE 12 CONTRADICTIONS ===")
contradicted = [c for c in claims if c["verification_status"] == "CONTRADICTED"]
print(f"Actual contradicted claims count: {len(contradicted)}")
for idx, c in enumerate(contradicted, 1):
    print(f"  {idx}. Scheme: {c['scheme_id']} | Category: {c['claim_category']} | Orig: {c['original_dataset_value']} | Corrected: {c['official_verified_value']}")
    print(f"     Reason: {c['reason_for_decision']}")

print("\n=== 3. INVESTIGATE THE 4 OUTDATED CLAIMS ===")
outdated = [c for c in claims if c["verification_status"] == "OUTDATED"]
print(f"Actual outdated claims count: {len(outdated)}")
for idx, c in enumerate(outdated, 1):
    print(f"  {idx}. Scheme: {c['scheme_id']} | Category: {c['claim_category']} | Orig: {c['original_dataset_value']}")
    print(f"     Reason: {c['reason_for_decision']}")

print("\n=== 4. INVESTIGATE MISSING_IN_DATASET (25) & PARTIALLY_VERIFIED (25) ===")
missing_ds = [c for c in claims if c["verification_status"] == "MISSING_IN_DATASET"]
print(f"Missing in dataset count: {len(missing_ds)} (all categories: {set(c['claim_category'] for c in missing_ds)})")
partially_v = [c for c in claims if c["verification_status"] == "PARTIALLY_VERIFIED"]
print(f"Partially verified count: {len(partially_v)} (all categories: {set(c['claim_category'] for c in partially_v)})")

print("\n=== 5. INVESTIGATE MANUAL REVIEW FLAGS ===")
print(f"Manual review items count: {len(review_items)}")
flagged_schemes = set(item["scheme_id"] for item in review_items)
print(f"Distinct schemes flagged in manual review: {len(flagged_schemes)}")
flags_by_status = Counter(item["status"] for item in review_items)
print(f"Manual review breakdown by status: {dict(flags_by_status)}")

print("\n=== 6. CHECK CORRECTIONS TRACEABILITY ===")
print(f"Logged corrections in phase_2_8_batch_1_corrections.json: {len(corrections)}")
# Check if every scheme's verification_meta.corrections_applied maps to a logged correction
std_map = {s["id"]: s for s in standardized_schemes}
for s in corrected_schemes:
    sid = s["id"]
    applied = s.get("verification_meta", {}).get("corrections_applied", [])
    scheme_corrections = [c["claim_category"] for c in corrections if c["scheme_id"] == sid]
    unlogged = set(applied) - set(scheme_corrections)
    if unlogged:
        print(f"  WARNING: Scheme {sid} applied unlogged corrections: {unlogged}")

print("\n=== 7. SILENT UNRESTRICTED ELIGIBILITY CHECK ===")
for s in corrected_schemes:
    sid = s["id"]
    elig = s.get("eligibility", {})
    excl = s.get("statutory_exclusions", [])
    min_age = elig.get("minAge")
    max_age = elig.get("maxAge")
    max_income = elig.get("maxIncome")
    occupations = elig.get("occupations", [])
    domicile = elig.get("domicile")
    
    if (min_age is None or min_age == 0) and max_age is None and max_income is None and not occupations and not excl:
        print(f"  ALARM: {sid} has completely unconstrained eligibility with zero exclusions!")
print("Silent unrestricted eligibility check completed.")
