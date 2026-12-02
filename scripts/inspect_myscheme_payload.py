import requests, certifi, json
from bs4 import BeautifulSoup

session = requests.Session()
session.verify = certifi.where()
session.headers['User-Agent'] = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 GovAssist-AI/1.0'

r = session.get('https://www.myscheme.gov.in/schemes/pm-kisan', timeout=10)
soup = BeautifulSoup(r.text, 'html.parser')
next_data = soup.find('script', id='__NEXT_DATA__')
if next_data:
    data = json.loads(next_data.string)
    page_props = data.get('props', {}).get('pageProps', {})
    print('Found __NEXT_DATA__ keys:', list(page_props.keys()))
    scheme_data = page_props.get('schemeData', {})
    if scheme_data:
        print('schemeData keys:', list(scheme_data.keys()))
        en = scheme_data.get('en', {})
        print('English scheme details keys:', list(en.keys()))
        print('Scheme name:', en.get('schemeName'))
        print('Brief description:', en.get('briefDescription'))
        print('Eligibility criteria count:', len(en.get('eligibilityCriteria', [])))
        print('Benefits count:', len(en.get('benefits', [])))
        print('Exclusions count:', len(en.get('exclusions', [])))
    else:
        print('schemeData is empty, dump pageProps:', json.dumps(page_props, indent=2)[:500])
else:
    print('No __NEXT_DATA__ found. Title:', soup.title.string if soup.title else None)
