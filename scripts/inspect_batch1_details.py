import json

batch_1_ids = [
    "pmay-gramin",
    "pm-awas-yojana",
    "nrega",
    "jan-dhan",
    "pm-fby",
    "pm-poshan",
    "pm-ujjwala-yojana",
    "pm-gkay-food-security",
    "nsap-ignops",
    "nsap-ignwps",
    "nsap-igndps",
    "atal-pension-yojana",
    "pmjjby",
    "pmsby",
    "pm-svanidhi",
    "stand-up-india",
    "kisan-credit-card",
    "pm-kmy",
    "pmmvy",
    "soil-health-card",
    "e-nam",
    "pm-kusum",
    "pm-matsya-sampada",
    "jal-jeevan-mission",
    "swachh-bharat-gramin"
]

with open("data/processed/schemes_standardized.json", "r", encoding="utf-8-sig") as f:
    schemes = {s["id"]: s for s in json.load(f)}

print(f"Total Batch 1 selected: {len(batch_1_ids)}")
for i, sid in enumerate(batch_1_ids, 1):
    s = schemes.get(sid, {})
    elig = s.get("eligibility", {})
    print(f"{i:2d}. {sid:<24} | minAge={str(elig.get('minAge')):<4} maxAge={str(elig.get('maxAge')):<4} maxInc={str(elig.get('maxIncome')):<8} | {s.get('name')[:35]}")
