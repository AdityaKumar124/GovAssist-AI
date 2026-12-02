import json
from collections import Counter

with open('data/reports/phase_2_8_batch_1_claims.json', 'r', encoding='utf-8') as f:
    claims_data = json.load(f)

claims = claims_data.get('claims', [])

authorities = Counter(c.get('source_authority') for c in claims)
print("=== SOURCE AUTHORITIES (Total unique: {}) ===".format(len(authorities)))
for auth, count in authorities.most_common():
    print(f"  {count} claims: {auth}")

# Check publication and effective dates
has_pub_date = sum(1 for c in claims if c.get('publication_date'))
has_eff_date = sum(1 for c in claims if c.get('effective_date'))
print(f"\nClaims with publication_date: {has_pub_date}/{len(claims)}")
print(f"Claims with effective_date: {has_eff_date}/{len(claims)}")

# Check if any non-official sources
non_official = [c for c in claims if not any(kw in c.get('source_authority', '').lower() for kw in ['ministry', 'government', 'pfrda', 'dfpd', 'dac', 'dof', 'mnre', 'mord', 'mohua'])]
print(f"Non-official authorities count: {len(non_official)}")
if non_official:
    for c in non_official[:5]:
        print("  Sample non-official:", c['scheme_id'], c['source_authority'])

# Check supporting text types
general_desc_claims = []
statutory_rule_claims = []

for c in claims:
    excerpt = c.get('supporting_text_excerpt', '')
    cat = c.get('claim_category')
    sid = c.get('scheme_id')
    
    if cat in ('description', 'application_procedure', 'required_documents', 'current_operational_status'):
        general_desc_claims.append((sid, cat, excerpt[:60]))
    elif cat in ('statutory_exclusions', 'income_restrictions', 'financial_assistance', 'age_restrictions'):
        statutory_rule_claims.append((sid, cat, excerpt[:60]))

print(f"\nStatutory/Strict Policy Rule Claims: {len(statutory_rule_claims)}")
print(f"General Description / Procedural Claims: {len(general_desc_claims)}")

# Check for empty or generic evidence text
empty_evidence = [c for c in claims if not c.get('supporting_text_excerpt') or len(c.get('supporting_text_excerpt').strip()) < 10]
print(f"\nClaims with empty/trivial evidence: {len(empty_evidence)}")
