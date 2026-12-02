import requests
import certifi

session = requests.Session()
session.verify = certifi.where()
session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 GovAssist-AI/1.0'

urls = {
    'pm-kisan': 'https://www.myscheme.gov.in/schemes/pm-kisan',
    'pm-mudra-yojana': 'https://www.myscheme.gov.in/schemes/pmmy',
    'ayushman-bharat': 'https://www.myscheme.gov.in/schemes/pmjay',
    'sukanya-samriddhi': 'https://www.myscheme.gov.in/schemes/ssy',
    'sukanya-indiapost': 'https://www.indiapost.gov.in/Financial/Pages/Content/Post-Office-Saving-Schemes.aspx',
}

for name, u in urls.items():
    try:
        r = session.get(u, timeout=12)
        print(f'{name} ({u}): status={r.status_code}, len={len(r.content)}')
    except Exception as e:
        print(f'{name} ({u}): error={e}')
