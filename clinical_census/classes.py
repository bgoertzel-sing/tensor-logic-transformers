"""ATC level-3 classes of a drug, from the public NLM RxClass service (design note section 2).

Cached, rate-limited client adapted from census/rxnav.py (t-2026-12-29-tlt-p1e-drug-class-disagreement, itself from
net.py of t-2026-12-28-tlt-p1a-protocol-census). Replies are cached under cache/rxclass/ in this folder, so a rerun
with CENSUS_OFFLINE=1 makes no request.

  python3 classes.py canary          known answers: naproxen M01A, acetaminophen N02B, dexamethasone H02A
  python3 classes.py <drug> ...      print the level-3 classes
"""
from functools import lru_cache
import gzip, hashlib, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", "rxclass")
BASE = "https://rxnav.nlm.nih.gov/REST/rxclass/class/byDrugName.json"
OFFLINE = os.environ.get("CENSUS_OFFLINE") == "1"
GAP = 0.4
_last = 0.0
# ATC groups for local or topical use (deviation D3): A01 mouth, C05 topical vasoprotectives, D skin, G01/G02 local
# gynecological, M02 topical joint and muscle, R01 nasal, R02 throat, S eye and ear.
LOCAL = ("A01", "C05", "D", "G01", "G02", "M02", "R01", "R02", "S")


def _get(drug):
    global _last
    url = BASE + "?" + urllib.parse.urlencode({"drugName": drug.lower(), "relaSource": "ATC"})
    fp = os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest()[:24] + ".json.gz")
    if os.path.exists(fp):
        with gzip.open(fp, "rt", encoding="utf-8") as f:
            return json.load(f)["reply"]
    if OFFLINE:
        raise RuntimeError("not in cache (offline): " + url)
    time.sleep(max(0.0, GAP - (time.time() - _last)))
    _last = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        reply = json.loads(r.read())
    if not isinstance(reply, dict):
        raise ValueError("unexpected reply for " + drug)
    os.makedirs(CACHE, exist_ok=True)
    with gzip.open(fp + ".tmp", "wt", encoding="utf-8") as f:
        json.dump({"url": url, "reply": reply}, f, sort_keys=True)
    os.replace(fp + ".tmp", fp)
    return reply


def atc4(drug):
    """ATC level-4 codes (5 characters) RxClass links to the drug name; empty set = class unknown."""
    rep = _get(drug).get("rxclassDrugInfoList") or {}
    out = set()
    for it in rep.get("rxclassDrugInfo", []):
        if it.get("minConcept", {}).get("tty") != "IN":      # codes reached through a combination product: dropped
            continue
        cid = it.get("rxclassMinConceptItem", {}).get("classId", "")
        if len(cid) >= 4 and not cid.startswith(LOCAL):
            out.add(cid[:5])
    return out


@lru_cache(maxsize=None)
def classes(drug):
    """ATC level-3 classes (4 characters), the class literal values of the design note."""
    return frozenset(c[:4] for c in atc4(drug))


def canary():
    want = {"naproxen": "M01A", "meloxicam": "M01A", "dexketoprofen": "M01A", "acetaminophen": "N02B",
            "dexamethasone": "H02A", "sumatriptan": "N02C", "rizatriptan": "N02C"}
    bad = [d for d, c in want.items() if c not in classes(d)]
    bad += [d for d in ("acetaminophen", "dexamethasone") if "M01A" in classes(d)]
    print("canary", "FAIL " + ",".join(bad) if bad else "ok")
    return not bad


if __name__ == "__main__":
    if sys.argv[1:] == ["canary"]:
        sys.exit(0 if canary() else 1)
    for d in sys.argv[1:]:
        print(d, sorted(classes(d)))
