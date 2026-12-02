import json

pilot_ids = {'pm-kisan', 'pm-mudra-yojana', 'ayushman-bharat', 'sukanya-samriddhi', 'up-kanya-sumangala'}

with open('data/processed/schemes_standardized.json', 'r', encoding='utf-8-sig') as f:
    schemes = json.load(f)

central_schemes = [s for s in schemes if s.get('level') == 'central' and s.get('id') not in pilot_ids]
state_schemes = [s for s in schemes if s.get('level') == 'state' and s.get('id') not in pilot_ids]

print(f"Total schemes in standardized dataset: {len(schemes)}")
print(f"Pilot schemes excluded: {len(pilot_ids)}")
print(f"Remaining central schemes: {len(central_schemes)}")
print(f"Remaining state schemes: {len(state_schemes)}")

print("\nListing first 35 remaining central schemes:")
for i, s in enumerate(central_schemes[:35], 1):
    sid = s.get("id")
    name = s.get("name")
    cat = s.get("category")
    app_url = s.get("applicationUrl")
    print(f"{i:2d}. {sid:<32} | {cat:<18} | {name[:45]}")
