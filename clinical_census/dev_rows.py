"""Rows of the open development trials (Brandes 2007, Smith 2005) from a PMC review; nothing else is shown or saved.
usage: python3 dev_rows.py <doi>"""
import json, re, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
KEEP = re.compile(r'^\s*(Brandes\s+2007|Smith\s+2005)', re.I)

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"}), timeout=60).read()

def text(e):
    return re.sub(r'\s+', ' ', ' '.join(e.itertext())).strip()

def main(doi):
    j = json.loads(get("https://pmc.ncbi.nlm.nih.gov/tools/idconv/api/v1/articles/?format=json&ids=" + urllib.parse.quote(doi)))
    pmc = j["records"][0].get("pmcid")
    print("pmcid", pmc)
    if not pmc:
        return
    root = ET.fromstring(get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id=" + pmc[3:]))
    tabs = root.findall('.//table')
    print("tables", len(tabs))
    for n, t in enumerate(tabs):
        rows = t.findall('.//tr')
        hit = [r for r in rows if len(r) and KEEP.match(text(r[0]))]
        if hit:
            print("== table", n)
            for r in t.findall('./thead/tr'):
                print("  H |", " | ".join(text(c) for c in r))
            for r in hit:
                print("  R |", " | ".join(text(c) for c in r))

main(sys.argv[1])
