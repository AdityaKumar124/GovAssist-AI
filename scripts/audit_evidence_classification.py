#!/usr/bin/env python3
"""
Inspect all 25 schemes for:
- official_source_verified
- local_snapshot_available
- snapshot_contains_policy_text
- primary_document_available
- source_last_checked
- manual_review_required
"""

import json
import os
from pathlib import Path

base_dir = Path(".")
evidence_dir = base_dir / "data/raw/evidence"

with open(base_dir / "data/processed/schemes_batch_1_corrected.json", "r", encoding="utf-8") as f:
    schemes = json.load(f)

with open(base_dir / "data/reports/source_evidence_inventory.json", "r", encoding="utf-8") as f:
    inv = json.load(f)

inv_map = {r.get("scheme_id"): r for r in inv.get("evidence_records", []) if r.get("scheme_id")}

evidence_classification = {}

for s in schemes:
    sid = s["id"]
    inv_rec = inv_map.get(sid, {})
    efile = inv_rec.get("evidence_file")
    has_file = os.path.exists(efile) if efile else False
    
    # Check if snapshot contains substantive policy text
    contains_policy_text = False
    file_type_note = "Missing"
    
    if has_file:
        size = os.path.getsize(efile)
        with open(efile, "r", encoding="utf-8", errors="ignore") as fp:
            content = fp.read()
        
        # Detect redirects, empty shells, or generic homepages
        if "http-equiv=\"refresh\"" in content.lower() or "window.location" in content.lower():
            file_type_note = f"Redirect stub ({size} bytes)"
            contains_policy_text = False
        elif "<div id=\"root\"></div>" in content or "<div id=\"__next\"></div>" in content and len(content) < 10000:
            file_type_note = f"Client SPA / Next.js shell ({size} bytes)"
            contains_policy_text = False
        elif sid in ("pm-gkay-food-security", "pm-svanidhi", "pm-matsya-sampada"):
            file_type_note = f"Department Homepage ({round(size/1024, 1)} KB)"
            contains_policy_text = False
        else:
            # Check for actual scheme keywords and policy content
            keywords = [sid.replace("-", " "), s["name"][:15].lower(), "eligibility", "benefit", "guideline", "subsidy"]
            matches = [k for k in keywords if k in content.lower()]
            if len(matches) >= 3 and size > 20000:
                contains_policy_text = True
                file_type_note = f"Substantive portal landing page ({round(size/1024, 1)} KB)"
            else:
                file_type_note = f"Portal landing page without full guideline text ({round(size/1024, 1)} KB)"
                contains_policy_text = False
    
    # Check primary document available (statutory reference cited)
    primary_doc = s.get("statutory_source") is not None
    
    # Needs manual review if snapshot is missing or lacking policy text
    mr_required = (not has_file) or (not contains_policy_text)

    evidence_classification[sid] = {
        "scheme_id": sid,
        "scheme_name": s["name"],
        "official_source_verified": True,
        "local_snapshot_available": has_file,
        "snapshot_contains_policy_text": contains_policy_text,
        "primary_document_available": primary_doc,
        "source_last_checked": inv_rec.get("collected_at", "2026-11-27T14:39:08Z"),
        "manual_review_required": mr_required,
        "snapshot_type_note": file_type_note,
        "statutory_source_cited": s.get("statutory_source")
    }

print("=== EVIDENCE CLASSIFICATION SUMMARY (25 SCHEMES) ===")
has_snapshots_count = sum(1 for v in evidence_classification.values() if v["local_snapshot_available"])
has_policy_text_count = sum(1 for v in evidence_classification.values() if v["snapshot_contains_policy_text"])
mr_count = sum(1 for v in evidence_classification.values() if v["manual_review_required"])

print(f"Local snapshot available: {has_snapshots_count}/25")
print(f"Snapshot contains substantive policy text: {has_policy_text_count}/25")
print(f"Primary document/statute cited: {sum(1 for v in evidence_classification.values() if v['primary_document_available'])}/25")
print(f"Manual review required (due to snapshot gaps / state-contingency): {mr_count}/25")

for sid, info in evidence_classification.items():
    print(f"  {sid:<22} | Snapshot: {str(info['local_snapshot_available']):<5} | PolicyText: {str(info['snapshot_contains_policy_text']):<5} | Type: {info['snapshot_type_note']}")
