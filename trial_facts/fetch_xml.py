"""Freeze the open-access XML of the 100 panel trials and the reserve. Run after screen_later.py has finished.

  python3 fetch_xml.py            download what is missing, check it, write later/xml.tsv
  python3 fetch_xml.py --check    offline: recompute every SHA-256 and compare with later/xml.tsv

Each file must match the MD5 that the PMC open-access cloud publishes for it, parse as XML and carry the PMID that was
screened. Nothing from the text is printed. At most 3 requests a second.
"""
import csv, hashlib, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
import screen_later as s

DIR, TSV = s.EV + "/later/xml", s.HERE + "/later/xml.tsv"
sha = lambda b: hashlib.sha256(b).hexdigest()


def get(url, md5):
    for a in range(5):
        time.sleep(0.4 + 3 * a)
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"}), timeout=60).read()
        except OSError:
            continue
        if hashlib.md5(b).hexdigest() == md5:
            return b
    raise RuntimeError("no reply with the published MD5: " + url)


def main():
    if "--check" in sys.argv:
        rows = list(csv.DictReader(open(TSV), delimiter="\t"))
        assert len(rows) == s.N_PANEL + s.N_RESERVE
        for r in rows:
            assert sha(open(f"{DIR}/{r['file']}", "rb").read()) == r["sha256"], r["file"]
        print(len(rows), "files match later/xml.tsv")
        return
    got = [r for r in json.load(open(s.HERE + "/later/screen.json"))["screened"] if r["fails"] is None]
    assert len(got) == s.N_PANEL + s.N_RESERVE
    os.makedirs(DIR, exist_ok=True)
    out = []
    for i, r in enumerate(got):
        key, md5 = re.fullmatch(r"s3://pmc-oa-opendata/(.+\.xml)\?md5=([0-9a-f]{32})", r["xml_url"]).groups()
        fp = f"{DIR}/{os.path.basename(key)}"
        if not os.path.exists(fp):
            b = get(s.S3 + key, md5)
            open(fp + ".tmp", "wb").write(b)
            os.replace(fp + ".tmp", fp)
        b = open(fp, "rb").read()
        assert hashlib.md5(b).hexdigest() == md5, fp
        x = ET.fromstring(b)
        ids = {e.text for e in x.iter() if e.tag.split("}")[-1] == "article-id" and e.get("pub-id-type") == "pmid"}
        assert not ids or r["pmid"] in ids, (fp, "another PMID")
        body = any(e.tag.split("}")[-1] == "body" for e in x.iter())
        out.append({"n": i + 1, "use": "panel" if i < s.N_PANEL else "reserve", "rank": r["rank"], "pmid": r["pmid"],
                    "pmcid": r["pmcid"], "version": r["version"], "nct": r["nct"], "licence": r["licence"],
                    "file": os.path.basename(fp), "bytes": len(b), "sha256": sha(b), "has_body": int(body)})
    with open(TSV, "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(len(out), "files,", sum(r["bytes"] for r in out), "bytes, without a body:", [r["pmcid"] for r in out if not r["has_body"]])


if __name__ == "__main__":
    main()
