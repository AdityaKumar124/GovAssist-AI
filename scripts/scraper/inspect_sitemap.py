#!/usr/bin/env python3
"""
Inspect URLs in myscheme sitemap-0.xml
"""
import requests
import xml.etree.ElementTree as ET

url = "https://www.myscheme.gov.in/sitemap-0.xml"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

res = requests.get(url, headers=headers, timeout=10)
root = ET.fromstring(res.content)

# Namespaces
ns = {"ns": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [elem.text for elem in root.findall(".//ns:loc", ns)]

print(f"Total URLs in sitemap-0.xml: {len(urls)}")
print("Sample URLs:")
for u in urls[:15]:
    print(" ", u)
