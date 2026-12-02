import json

with open('data/processed/schemes_standardized.json', encoding='utf-8') as f:
    std = json.load(f)

state_schemes = [s for s in std if s.get('level') == 'state' or s.get('state')]

print(f"Total state schemes: {len(state_schemes)}")
states_map = {}
for s in state_schemes:
    st = s.get('state') or 'unknown'
    states_map.setdefault(st, []).append(s)

print(f"States count: {len(states_map)}")
for st, schemes in sorted(states_map.items()):
    print(f"\n--- {st.upper()} ({len(schemes)} schemes) ---")
    for s in schemes:
        print(f"  ID: {s['id']}")
        print(f"  Name: {s.get('name') or s.get('scheme_name')}")
        print(f"  Category: {s.get('category')}")
        print(f"  Income: {s.get('eligibility', {}).get('maxIncome')}")
        print(f"  URL: {s.get('applicationUrl')}")
