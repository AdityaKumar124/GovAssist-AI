#!/usr/bin/env python3
"""
Inspect the actual contents of the 15 HTML evidence snapshots in data/raw/evidence/
Check if specific policy claims appear in the raw HTML files.
"""

import json
import os
from pathlib import Path

base_dir = Path(".")
evidence_dir = base_dir / "data/raw/evidence"

with open(base_dir / "data/reports/source_evidence_inventory.json", "r", encoding="utf-8") as f:
    inv = json.load(f)

records = {r["scheme_id"]: r for r in inv.get("evidence_records", []) if r.get("scheme_id")}

# Schemes to inspect
test_schemes = [
    ("pm-awas-yojana", ["pmay", "housing", "urban", "subsidy", "ews"]),
    ("nrega", ["mgnrega", "rural", "employment", "wage", "guarantee"]),
    ("jan-dhan", ["jan dhan", "pmjdy", "overdraft", "rupay", "insurance"]),
    ("pm-ujjwala-yojana", ["ujjwala", "lpg", "subsidy", "cylinder", "refill"]),
    ("pm-gkay-food-security", ["garib kalyan", "anna yojana", "foodgrain", "nfsa"]),
    ("atal-pension-yojana", ["atal pension", "apy", "pfrda", "income tax"]),
    ("pmjjby", ["jeevan jyoti", "pmjjby", "436", "premium"]),
    ("pmsby", ["suraksha bima", "pmsby", "20", "premium"]),
    ("pm-fby", ["fasal bima", "pmfby", "crop", "insurance"]),
    ("pm-svanidhi", ["svanidhi", "street vendor", "urban"]),
    ("soil-health-card", ["soil health", "nutrient", "fertilizer"]),
    ("pm-kusum", ["kusum", "solar", "pump"]),
    ("pm-matsya-sampada", ["matsya", "fisheries", "aquaculture"]),
    ("jal-jeevan-mission", ["jal jeevan", "water", "tap"]),
    ("swachh-bharat-gramin", ["swachh bharat", "sanitation", "toilet"])
]

print("=== INSPECTING RAW HTML EVIDENCE FILES FOR KEY TERMS ===")
for sid, terms in test_schemes:
    rec = records.get(sid, {})
    efile = rec.get("evidence_file")
    if not efile or not os.path.exists(efile):
        print(f"[-] {sid}: Snapshot file missing!")
        continue
    
    with open(efile, "r", encoding="utf-8", errors="ignore") as f:
        html_text = f.read().lower()
    
    matched = [t for t in terms if t in html_text]
    file_size_kb = round(os.path.getsize(efile) / 1024, 1)
    print(f"[+] {sid:<22} ({file_size_kb:>6} KB): Matched {len(matched)}/{len(terms)} terms -> {matched}")
