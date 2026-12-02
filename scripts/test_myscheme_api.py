import requests, certifi

session = requests.Session()
session.verify = certifi.where()
session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 GovAssist-AI/1.0'

endpoints = [
    'https://www.myscheme.gov.in/api/v1/schemes/pm-kisan',
    'https://api.myscheme.gov.in/api/v1/schemes/pm-kisan',
    'https://www.myscheme.gov.in/_next/data/schemes/pm-kisan.json',
]

for ep in endpoints:
    try:
        r = session.get(ep, timeout=10)
        print(f'{ep}: status={r.status_code}, len={len(r.content)}')
    except Exception as e:
        print(f'{ep}: error={e}')
