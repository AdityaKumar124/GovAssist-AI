#!/usr/bin/env python3
"""
GovAssist AI - Source Probe & Network Diagnostic
Tests connectivity to authoritative government scheme portals,
inspects robots/sitemaps, and diagnoses latency or blocking issues.
"""

import sys
import time

print(f"[1] Python executable : {sys.executable}")
print(f"[1] Python version    : {sys.version.split()[0]}")

try:
    import requests
    print(f"[2] Requests library  : Version {requests.__version__} (Installed)")
except ImportError:
    print("[2] Requests library  : NOT installed")
    sys.exit(1)

TARGETS = [
    ("myscheme_sitemap", "https://www.myscheme.gov.in/sitemap.xml"),
    ("myscheme_sitemap0", "https://www.myscheme.gov.in/sitemap-0.xml"),
    ("myscheme_robots", "https://www.myscheme.gov.in/robots.txt"),
    ("india_gov", "https://www.india.gov.in/my-government/schemes"),
]

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

print("\n[3] Testing HTTP connectivity to portals...")
for name, url in TARGETS:
    start_time = time.time()
    try:
        res = requests.get(url, headers=headers, timeout=6)
        elapsed = round(time.time() - start_time, 2)
        print(f"  * {name:<18} -> Status {res.status_code} ({elapsed}s, {len(res.content)} bytes)")
        if res.status_code == 200 and "xml" in url:
            lines = [line.strip() for line in res.text.splitlines() if line.strip()][:5]
            print(f"    Preview: {' '.join(lines)[:100]}...")
    except requests.exceptions.Timeout:
        elapsed = round(time.time() - start_time, 2)
        print(f"  * {name:<18} -> TIMEOUT after {elapsed}s (Server slow or throttling)")
    except requests.exceptions.ConnectionError as e:
        print(f"  * {name:<18} -> CONNECTION ERROR: {e.__class__.__name__}")
    except Exception as e:
        print(f"  * {name:<18} -> ERROR: {type(e).__name__}: {e}")

print("\n[4] Diagnostic complete.\n")
