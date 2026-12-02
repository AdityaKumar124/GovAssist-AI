import json

with open('data/processed/schemes_batch_1_corrected.json', 'r', encoding='utf-8') as f:
    schemes = {s['id']: s for s in json.load(f)}

print("=== CHECKING 11 CRITICAL POLICY POINTS ===")

# 1. MGNREGA: no income restriction applies
nrega = schemes.get('nrega', {})
print("\n1. MGNREGA:")
print("  maxIncome:", nrega.get('eligibility', {}).get('maxIncome'))
print("  benefits:", nrega.get('benefits'))
print("  exclusions:", nrega.get('statutory_exclusions'))

# 2. PMAY-G: SECC 2011 deprivation criteria & 13-point exclusion criteria
pmayg = schemes.get('pmay-gramin', {})
print("\n2. PMAY-G:")
print("  maxIncome:", pmayg.get('eligibility', {}).get('maxIncome'))
print("  exclusions:", pmayg.get('statutory_exclusions'))
print("  fin assistance:", pmayg.get('financial_assistance'))

# 3. PMJDY: basic savings account vs overdraft eligibility (18-65, 6 months)
jmdy = schemes.get('jan-dhan', {})
print("\n3. PMJDY:")
print("  maxIncome:", jmdy.get('eligibility', {}).get('maxIncome'))
print("  fin assistance:", jmdy.get('financial_assistance'))
print("  benefits:", jmdy.get('benefits'))

# 4. PMGKAY: NFSA entitlement (5kg/person Priority, 35kg/family AAY) extended to 2028
gkay = schemes.get('pm-gkay-food-security', {})
print("\n4. PMGKAY:")
print("  maxIncome:", gkay.get('eligibility', {}).get('maxIncome'))
print("  fin assistance:", gkay.get('financial_assistance'))
print("  operational status:", gkay.get('benefits'))

# 5. NSAP (IGNOPS, IGNWPS, IGNDPS): BPL requirements & disability percentage thresholds (80% severe, age 18-79)
ignops = schemes.get('nsap-ignops', {})
ignwps = schemes.get('nsap-ignwps', {})
igndps = schemes.get('nsap-igndps', {})
print("\n5. NSAP:")
print("  IGNOAPS age:", ignops.get('eligibility', {}).get('minAge'), "exclusions:", ignops.get('statutory_exclusions'))
print("  IGNWPS age:", ignwps.get('eligibility', {}).get('minAge'), "exclusions:", ignwps.get('statutory_exclusions'))
print("  IGNDPS age:", igndps.get('eligibility', {}).get('minAge'), "to", igndps.get('eligibility', {}).get('maxAge'), "exclusions:", igndps.get('statutory_exclusions'))

# 6. PMUY (Ujjwala 2.0): adult woman BPL, self-declaration migrants, subsidy structure
pmuy = schemes.get('pm-ujjwala-yojana', {})
print("\n6. PMUY:")
print("  maxIncome:", pmuy.get('eligibility', {}).get('maxIncome'))
print("  benefits:", pmuy.get('benefits'))
print("  exclusions:", pmuy.get('statutory_exclusions'))

# 7. PMAY-U: PMAY-U 2.0 (Aug 2024), EWS/LIG/MIG income brackets
pmayu = schemes.get('pm-awas-yojana', {})
print("\n7. PMAY-U 2.0:")
print("  maxIncome:", pmayu.get('eligibility', {}).get('maxIncome'))
print("  benefits:", pmayu.get('benefits'))
print("  fin assistance:", pmayu.get('financial_assistance'))

# 8. PMJJBY and PMSBY: revised premiums (436, 20)
pmjjby = schemes.get('pmjjby', {})
pmsby = schemes.get('pmsby', {})
print("\n8. PMJJBY & PMSBY:")
print("  PMJJBY fin assistance:", pmjjby.get('financial_assistance'))
print("  PMSBY fin assistance:", pmsby.get('financial_assistance'))

# 9. APY: income-tax exclusion (01/10/2022)
apy = schemes.get('atal-pension-yojana', {})
print("\n9. APY:")
print("  exclusions:", apy.get('statutory_exclusions'))

# 10. KCC: 7% normal, 3% subvention, 4% prompt repayment
kcc = schemes.get('kisan-credit-card', {})
print("\n10. KCC:")
print("  fin assistance:", kcc.get('financial_assistance'))

# 11. PMMVY: ₹5,000 1st child, ₹6,000 2nd child girl
pmmvy = schemes.get('pmmvy', {})
print("\n11. PMMVY:")
print("  fin assistance:", pmmvy.get('financial_assistance'))
