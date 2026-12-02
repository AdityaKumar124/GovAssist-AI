import json

pilot_ids = [
    'pm-kisan',
    'pm-mudra-yojana',
    'ayushman-bharat',
    'sukanya-samriddhi',
    'up-kanya-sumangala'
]

with open('data/processed/schemes_standardized.json', 'r', encoding='utf-8-sig') as f:
    schemes = {s['id']: s for s in json.load(f)}

for pid in pilot_ids:
    s = schemes.get(pid, {})
    print('=' * 60)
    print('ID:', pid)
    print('Name:', s.get('name'))
    print('Description:', s.get('description'))
    print('Category:', s.get('category'))
    print('Level:', s.get('level'), 'State:', s.get('state'))
    print('Eligibility:', json.dumps(s.get('eligibility'), indent=2))
    print('Benefits:', s.get('benefits'))
    print('Application URL:', s.get('applicationUrl'))
    print('Documents:', s.get('documents'))
