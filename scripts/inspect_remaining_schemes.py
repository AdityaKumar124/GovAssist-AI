import json

with open('data/processed/schemes_standardized.json', encoding='utf-8') as f:
    std = json.load(f)

pilot_ids = set(s['id'] for s in json.load(open('data/processed/schemes_pilot_corrected.json', encoding='utf-8')))
batch1_ids = set(s['id'] for s in json.load(open('data/processed/schemes_batch_1_corrected.json', encoding='utf-8')))

print(f"Total standardized: {len(std)}")
print(f"Pilot IDs ({len(pilot_ids)}): {pilot_ids}")
print(f"Batch 1 IDs ({len(batch1_ids)}): {batch1_ids}")

remaining = [s for s in std if s['id'] not in pilot_ids and s['id'] not in batch1_ids]
print(f"Remaining schemes: {len(remaining)}")

central = [s for s in remaining if s.get('level') == 'central' or not s.get('state')]
state = [s for s in remaining if s.get('level') == 'state' or s.get('state')]
print(f"Remaining Central: {len(central)}")
print(f"Remaining State: {len(state)}")

print("\nAll Remaining Central Schemes:")
for s in central:
    print(f"- id: {s['id']}, name: {s.get('name') or s.get('scheme_name')}")

print("\nAll Remaining State Schemes:")
for s in state:
    print(f"- id: {s['id']}, state: {s.get('state')}, name: {s.get('name') or s.get('scheme_name')}")
