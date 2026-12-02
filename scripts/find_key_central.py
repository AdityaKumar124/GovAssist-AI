import json

pilot_ids = {'pm-kisan', 'pm-mudra-yojana', 'ayushman-bharat', 'sukanya-samriddhi', 'up-kanya-sumangala'}

with open('data/processed/schemes_standardized.json', 'r', encoding='utf-8-sig') as f:
    schemes = json.load(f)

print("Searching for NSAP, PMAY, PMFBY, PM-POSHAN, etc.:")
for s in schemes:
    sid = s.get("id")
    if sid in pilot_ids:
        continue
    name = s.get("name", "").lower()
    cat = s.get("category")
    if any(k in sid or k in name for k in ["nsap", "pmay", "fby", "poshan", "awas", "nrega", "dhan", "atal", "stand-up", "svanidhi"]):
        print(f"  {sid:<30} | {s.get('level'):<8} | {s.get('name')}")
