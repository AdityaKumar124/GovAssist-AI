import json

with open('data/processed/schemes_pilot_corrected.json', 'r', encoding='utf-8') as f:
    pilot = json.load(f)
with open('data/processed/schemes_batch_1_corrected.json', 'r', encoding='utf-8') as f:
    b1 = json.load(f)
with open('data/processed/schemes_batch_2_corrected.json', 'r', encoding='utf-8') as f:
    b2 = json.load(f)
with open('data/processed/state_schemes.json', 'r', encoding='utf-8') as f:
    st = json.load(f)

p_ids = {s['id'] for s in pilot}
b1_ids = {s['id'] for s in b1}
b2_ids = {s['id'] for s in b2}
st_ids = {s['id'] for s in st}

print("Overlap Pilot & B1:", p_ids & b1_ids)
print("Overlap Pilot & B2:", p_ids & b2_ids)
print("Overlap B1 & B2:", b1_ids & b2_ids)
print("Overlap Pilot & State:", p_ids & st_ids)
print("Overlap B1 & State:", b1_ids & st_ids)
print("Overlap B2 & State:", b2_ids & st_ids)
