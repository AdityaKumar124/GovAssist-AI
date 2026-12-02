import json
from pathlib import Path

batch_2_ids = [
    "amrut-mission",
    "pm-janman",
    "van-dhan-yojana",
    "pmgdisha",
    "pm-egp",
    "pmkvy",
    "janani-suraksha-yojana",
    "pmsma",
    "pm-national-dialysis",
    "pmbjp-generic-medicines",
    "mission-indradhanush",
    "rashtriya-aarogya-nidhi",
    "pm-abhim",
    "cgtmse-msme-credit",
    "post-matric-sc",
    "national-handloom-dev",
    "samarth-textiles",
    "pm-gram-sadak-yojana",
    "khelo-india",
    "fit-india-movement",
    "national-apprenticeship-promotion",
    "tele-law-scheme",
    "nyaya-bandhu",
    "mahila-samman-certificate",
    "senior-citizen-savings"
]

with open('data/processed/schemes_standardized.json', encoding='utf-8') as f:
    std = {s['id']: s for s in json.load(f)}

print(f"Target count: {len(batch_2_ids)}")
found = [sid for sid in batch_2_ids if sid in std]
print(f"Found in standardized dataset: {len(found)}")
missing = [sid for sid in batch_2_ids if sid not in std]
print(f"Missing: {missing}")

for i, sid in enumerate(batch_2_ids, 1):
    s = std[sid]
    name = s.get('name') or s.get('scheme_name')
    cat = s.get('category')
    url = s.get('applicationUrl')
    docs = s.get('documents', [])
    print(f"{i}. [{sid}] {name} | Category: {cat} | URL: {url} | Docs: {len(docs)}")
