import json

with open('data/processed/schemes_batch_1_corrected.json', 'r', encoding='utf-8') as f:
    batch_1 = json.load(f)

with open('data/processed/schemes_standardized.json', 'r', encoding='utf-8') as f:
    std = json.load(f)
std_by_id = {s['id']: s for s in std}

with open('data/processed/schemes_pilot_corrected.json', 'r', encoding='utf-8') as f:
    pilot = json.load(f)
pilot_ids = {s['id'] for s in pilot}

print(f"Batch 1 schemes count: {len(batch_1)}")
batch_1_ids = [s['id'] for s in batch_1]
print("Unique IDs count:", len(set(batch_1_ids)))
print("Overlaps with pilot:", set(batch_1_ids).intersection(pilot_ids))
print("Missing from standardized:", set(batch_1_ids) - set(std_by_id.keys()))

with open('data/reports/phase_2_8_batch_1_claims.json', 'r', encoding='utf-8') as f:
    claims_data = json.load(f)

print("\nClaims metadata:", claims_data.get('metadata'))
claims_list = claims_data.get('claims', [])
print(f"Total claims count: {len(claims_list)}")
if claims_list:
    print("Claim 0 fields:", list(claims_list[0].keys()))
    print("Sample claim:", json.dumps(claims_list[0], indent=2))

with open('data/reports/phase_2_8_batch_1_summary.json', 'r', encoding='utf-8') as f:
    summary = json.load(f)
print("\nSummary metrics:", json.dumps(summary.get('metrics'), indent=2))

with open('data/reports/phase_2_8_batch_1_corrections.json', 'r', encoding='utf-8') as f:
    corrections = json.load(f)
print("\nCorrections count:", len(corrections.get('corrections', [])))
if corrections.get('corrections'):
    print("Sample correction:", json.dumps(corrections['corrections'][0], indent=2))

with open('data/reports/phase_2_8_batch_1_manual_review.json', 'r', encoding='utf-8') as f:
    mr = json.load(f)
print("\nManual review count:", len(mr.get('manual_review_items', [])))
print("Manual review schemes:", [item.get('scheme_id') for item in mr.get('manual_review_items', [])])

print("\n--- 25 Schemes Details (ID, Name, Category, Ministry from std) ---")
for s in batch_1:
    sid = s['id']
    orig = std_by_id.get(sid, {})
    ministry = orig.get('ministry', s.get('verification_meta', {}).get('ministry', 'Unknown'))
    print(f"{sid} | {s.get('name')} | {s.get('category')} | {ministry}")
