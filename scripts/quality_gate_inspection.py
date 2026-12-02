#!/usr/bin/env python3
"""
GovAssist AI - Phase 2.8 Batch 1 Final Independent Quality Gate Inspector
"""

import hashlib
import json
import os
from pathlib import Path

base_dir = Path(".")

# 1. Load all relevant files
with open(base_dir / "data/processed/schemes_batch_1_corrected.json", "r", encoding="utf-8") as f:
    schemes = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_claims.json", "r", encoding="utf-8") as f:
    claims_data = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_corrections.json", "r", encoding="utf-8") as f:
    corrections_data = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_manual_review.json", "r", encoding="utf-8") as f:
    mr_data = json.load(f)

with open(base_dir / "data/reports/phase_2_8_batch_1_summary.json", "r", encoding="utf-8") as f:
    summary_data = json.load(f)

with open(base_dir / "data/reports/source_evidence_inventory.json", "r", encoding="utf-8") as f:
    evidence_inv = json.load(f)

with open(base_dir / "data/reports/phase_2_8_1_independent_review.json", "r", encoding="utf-8") as f:
    independent_review = json.load(f)

evidence_map = {r.get("scheme_id"): r for r in evidence_inv.get("evidence_records", []) if r.get("scheme_id")}

print(f"Loaded {len(schemes)} schemes, {len(claims_data.get('claims', []))} claims, {len(corrections_data.get('corrections', []))} corrections.")

# 2. Scheme Type Classification: Central Sector (CS) vs Centrally Sponsored (CSS)
SCHEME_FINANCING_TYPE = {
    "pmay-gramin": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "60:40 (90:10 for NER/Himalayan)"},
    "pm-awas-yojana": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "Grant / Interest Subsidy via Central & State implementation"},
    "nrega": {"type": "Statutory Demand-Driven Scheme", "sharing": "100% unskilled wage by Centre; 25% material by State"},
    "jan-dhan": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (Banking Initiative)"},
    "pm-fby": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "50:50 premium subsidy (90:10 for NER)"},
    "pm-poshan": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "60:40 (90:10 for NER/Himalayan)"},
    "pm-ujjwala-yojana": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (MoPNG)"},
    "pm-gkay-food-security": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (NFSA Foodgrain Subsidy)"},
    "nsap-ignops": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "Fixed Central Assistance (₹200/₹500) + State Top-ups"},
    "nsap-ignwps": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "Fixed Central Assistance (₹300) + State Top-ups"},
    "nsap-igndps": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "Fixed Central Assistance (₹300) + State Top-ups"},
    "atal-pension-yojana": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (PFRDA/DFS)"},
    "pmjjby": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (DFS)"},
    "pmsby": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (DFS)"},
    "pm-svanidhi": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (MoHUA Interest Subsidy)"},
    "stand-up-india": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (DFS/SIDBI Credit Guarantee)"},
    "kisan-credit-card": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (Interest Subvention Scheme)"},
    "pm-kmy": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (MoA&FW / LIC)"},
    "pmmvy": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "60:40 (90:10 for NER/Himalayan; 100% UTs)"},
    "soil-health-card": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "60:40 (90:10 for NER/Himalayan)"},
    "e-nam": {"type": "Central Sector Scheme (CS)", "sharing": "100% Central (SFAC)"},
    "pm-kusum": {"type": "Demand-Driven Central / State Scheme", "sharing": "30% Central Subsidy, 30% State, 40% Farmer"},
    "pm-matsya-sampada": {"type": "Central Sector & Centrally Sponsored Components", "sharing": "CSS 60:40 / CS 100% Central"},
    "jal-jeevan-mission": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "50:50 (90:10 for NER/Himalayan; 100% UTs)"},
    "swachh-bharat-gramin": {"type": "Centrally Sponsored Scheme (CSS)", "sharing": "60:40 (90:10 for NER/Himalayan; 100% UTs)"},
}

print("\n--- Scheme Financing Types Audit ---")
cs_count = sum(1 for v in SCHEME_FINANCING_TYPE.values() if "Central Sector" in v["type"])
css_count = sum(1 for v in SCHEME_FINANCING_TYPE.values() if "Centrally Sponsored" in v["type"])
other_count = len(SCHEME_FINANCING_TYPE) - cs_count - css_count
print(f"Central Sector Schemes (CS): {cs_count}")
print(f"Centrally Sponsored Schemes (CSS): {css_count}")
print(f"Statutory/Demand-Driven/Hybrid Schemes: {other_count}")

# 3. Monetary Amounts & Boundaries Verification
print("\n--- Monetary & Quantitative Boundaries Audit ---")
discrepancies = []
for s in schemes:
    sid = s["id"]
    fin = s.get("financial_assistance", {})
    elig = s.get("eligibility", {})
    
    # Check maxIncome
    max_inc = elig.get("maxIncome")
    if max_inc is not None and not isinstance(max_inc, (int, float)):
        discrepancies.append(f"{sid}: maxIncome is non-numeric string: {max_inc}")
        
    # Check Age Boundaries
    min_age = elig.get("minAge")
    max_age = elig.get("maxAge")
    if min_age is not None and min_age < 0:
        discrepancies.append(f"{sid}: negative minAge: {min_age}")
    if min_age is not None and max_age is not None and min_age > max_age:
        discrepancies.append(f"{sid}: minAge {min_age} > maxAge {max_age}")

if not discrepancies:
    print("All quantitative boundaries (ages, incomes) are structurally valid and consistent.")
else:
    for d in discrepancies:
        print("  DISCREPANCY:", d)

# 4. Evidence Grounding Audit
print("\n--- Evidence Grounding & Snapshot Status ---")
schemes_with_snapshot = []
schemes_without_snapshot = []

for s in schemes:
    sid = s["id"]
    inv_rec = evidence_map.get(sid, {})
    has_snapshot = inv_rec.get("is_valid_evidence", False) and os.path.exists(inv_rec.get("evidence_file", ""))
    if has_snapshot:
        schemes_with_snapshot.append(sid)
    else:
        schemes_without_snapshot.append((sid, inv_rec.get("http_status"), inv_rec.get("error")))

print(f"Schemes with verified local HTML snapshot: {len(schemes_with_snapshot)}/25")
print(f"Schemes lacking local HTML snapshot: {len(schemes_without_snapshot)}/25")

# 5. Check if Manual Review items were kept flagged
print("\n--- Manual Review Integrity Check ---")
mr_verdicts = independent_review.get("scheme_verdicts", [])
flagged_in_review = [s["scheme_id"] for s in mr_verdicts if s["classification"] == "MANUAL_REVIEW_REQUIRED"]
print(f"Schemes classified as MANUAL_REVIEW_REQUIRED in independent review: {len(flagged_in_review)}")
missing_snapshot_ids = [sid for sid, _, _ in schemes_without_snapshot]
mr_match = set(flagged_in_review) == set(missing_snapshot_ids)
print(f"All schemes lacking snapshots are strictly held in MANUAL_REVIEW_REQUIRED: {mr_match}")
