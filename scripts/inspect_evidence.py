from pathlib import Path
import re

text = Path('data/raw/evidence/pm-ujjwala-yojana.html').read_text(encoding='utf-8', errors='ignore')
print('PMUY File length:', len(text))

patterns = [r'1,?600', r'1,?150', r'security deposit', r'regulator', r'demonstration', r'consumer card', r'first refill', r'hotplate', r'stove', r'300', r'refill']
for pat in patterns:
    matches = list(re.finditer(pat, text, re.IGNORECASE))
    print(f'Pattern "{pat}": {len(matches)} matches')
    for m in matches[:2]:
        start = max(0, m.start() - 80)
        end = min(len(text), m.end() + 80)
        snippet = " ".join(text[start:end].split())
        print(f'   Snippet: {snippet}')

print("\n--- Inspect PMAY ---")
text_pmay = Path('data/raw/evidence/pm-awas-yojana.html').read_text(encoding='utf-8', errors='ignore')
print('PMAY File length:', len(text_pmay))
pmay_patterns = [r'1\.50', r'1\.80', r'8\.5', r'npv', r'net present value', r'instalment', r'installment', r'50%', r'outstanding', r'12 year']
for pat in pmay_patterns:
    matches = list(re.finditer(pat, text_pmay, re.IGNORECASE))
    print(f'Pattern "{pat}": {len(matches)} matches')
    for m in matches[:2]:
        start = max(0, m.start() - 80)
        end = min(len(text_pmay), m.end() + 80)
        snippet = " ".join(text_pmay[start:end].split())
        print(f'   Snippet: {snippet}')
