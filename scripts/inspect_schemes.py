import json

with open('data/processed/schemes_standardized.json', 'r', encoding='utf-8') as f:
    std = json.load(f)
with open('data/processed/schemes_pilot_corrected.json', 'r', encoding='utf-8') as f:
    pilot = json.load(f)
with open('data/processed/schemes_batch_1_corrected.json', 'r', encoding='utf-8') as f:
    b1 = json.load(f)
with open('data/processed/schemes_batch_2_corrected.json', 'r', encoding='utf-8') as f:
    b2 = json.load(f)
with open('data/processed/state_schemes.json', 'r', encoding='utf-8') as f:
    st = json.load(f)

print("Standardized item keys:", list(std[0].keys()))
print("Pilot item keys:", list(pilot[0].keys()))
print("B1 item keys:", list(b1[0].keys()))
print("B2 item keys:", list(b2[0].keys()))
print("State item keys:", list(st[0].keys()))

def get_id(s):
    return s.get('id') or s.get('slug')

std_ids = {get_id(s) for s in std}
pilot_ids = {get_id(s) for s in pilot}
b1_ids = {get_id(s) for s in b1}
b2_ids = {get_id(s) for s in b2}
st_ids = {get_id(s) for s in st}

covered = pilot_ids | b1_ids | b2_ids | st_ids
remaining = std_ids - covered
print(f"Total std: {len(std_ids)}")
print(f"Pilot: {len(pilot_ids)}, B1: {len(b1_ids)}, B2: {len(b2_ids)}, State: {len(st_ids)}")
print(f"Total covered: {len(covered)}")
print(f"Remaining ({len(remaining)}): {sorted(list(remaining))}")
