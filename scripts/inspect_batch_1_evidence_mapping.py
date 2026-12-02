import json
import os
from pathlib import Path

with open('data/reports/source_evidence_inventory.json', 'r', encoding='utf-8') as f:
    inv = json.load(f)

with open('data/processed/schemes_batch_1_corrected.json', 'r', encoding='utf-8') as f:
    batch_1 = json.load(f)

records = inv.get('evidence_records', [])
inv_by_scheme = {r.get('scheme_id'): r for r in records if r.get('scheme_id')}

print(f"{'Scheme ID':<25} | {'HTTP':<5} | {'Valid':<5} | {'File Exists':<11} | {'Size KB':<8} | {'Final URL'}")
print("-" * 90)

schemes_with_valid_evidence = []
schemes_without_valid_evidence = []

for s in batch_1:
    sid = s['id']
    inv_rec = inv_by_scheme.get(sid, {})
    http_stat = inv_rec.get('http_status')
    is_valid = inv_rec.get('is_valid_evidence')
    evidence_file = inv_rec.get('evidence_file')
    file_exists = os.path.exists(evidence_file) if evidence_file else False
    size_kb = round(inv_rec.get('file_size_bytes', 0) / 1024, 1) if inv_rec.get('file_size_bytes') else 0
    final_url = inv_rec.get('final_url', 'N/A')
    
    if file_exists and is_valid:
        schemes_with_valid_evidence.append(sid)
    else:
        schemes_without_valid_evidence.append((sid, http_stat, inv_rec.get('error')))
        
    print(f"{sid:<25} | {str(http_stat):<5} | {str(is_valid):<5} | {str(file_exists):<11} | {size_kb:<8} | {final_url}")

print(f"\nTotal Batch 1 schemes with valid local HTML evidence: {len(schemes_with_valid_evidence)}/25")
print(f"Total Batch 1 schemes lacking valid local HTML evidence: {len(schemes_without_valid_evidence)}/25")
if schemes_without_valid_evidence:
    print("\nSchemes without valid local HTML evidence:")
    for sid, stat, err in schemes_without_valid_evidence:
        print(f"  - {sid}: HTTP {stat}, Error: {err}")
