#!/usr/bin/env python3
"""
Inspect myscheme.gov.in response
"""
import requests
import re

headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
res = requests.get("https://www.myscheme.gov.in/find-scheme", headers=headers, timeout=10)

build_match = re.search(r'"buildId":"(.*?)"', res.text)
if build_match:
    build_id = build_match.group(1)
    print(f"Next.js buildId: {build_id}")
    next_data_url = f"https://www.myscheme.gov.in/_next/data/{build_id}/find-scheme.json"
    r2 = requests.get(next_data_url, headers=headers, timeout=10)
    print(f"_next/data status: {r2.status_code}, length: {len(r2.text)}, Content-Type: {r2.headers.get('content-type')}")
    print(f"Sample response: {r2.text[:300]}")
