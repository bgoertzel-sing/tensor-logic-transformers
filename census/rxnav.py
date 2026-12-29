"""Cached, rate-limited client for the public NLM RxNorm and RxClass services (no key, no email).

Adapted from net.py of t-2026-12-28-tlt-p1a-protocol-census (worker.protocosmopopos): generic client name, one
request at a time, at least 0.4 s between request starts (at most 2.5 per second). Every reply is cached by URL, so
a rerun makes no request. A reply that isn't JSON with the expected top-level field is refused, never cached.

  python3 rxnav.py canary              known-answer check through the same path as the full run
  python3 rxnav.py approx <terms.txt>  approximate match for every line (the raw reply is stored; no rule applied)
"""
import gzip, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request

EV = os.environ.get("P1E_EVIDENCE", "/srv/hive-evidence/t-2026-12-29-tlt-p1e-drug-class-disagreement")
CACHE = EV + "/cache/rxnav"
LOG = EV + "/logs/rxnav_requests.log"
BASE = "https://rxnav.nlm.nih.gov/REST/"
GAP = 0.4
OFFLINE = os.environ.get("P1E_OFFLINE") == "1"
_last = 0.0


def get(path, field, **params):
    """GET BASE+path; returns the parsed JSON. `field` must be a key of the reply."""
    global _last
    url = BASE + path + ("?" + urllib.parse.urlencode(sorted(params.items())) if params else "")
    fp = f"{CACHE}/{hashlib.sha256(url.encode()).hexdigest()[:24]}.gz"
    if os.path.exists(fp):
        with gzip.open(fp, "rt", encoding="utf-8") as f:
            return json.load(f)["reply"]
    if OFFLINE:
        raise RuntimeError("not in cache (offline): " + url)
    err = None
    for a in range(6):
        time.sleep(max(0.0, GAP - (time.time() - _last)))
        _last = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "census-client/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                reply = json.loads(r.read())
            if field is not None and field not in reply:
                raise ValueError(f"reply lacks {field}: {str(reply)[:200]}")
            with gzip.open(fp + ".tmp", "wt", encoding="utf-8") as f:
                json.dump({"url": url, "t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "reply": reply}, f)
            os.replace(fp + ".tmp", fp)
            with open(LOG, "a") as f:
                f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + url[:300] + "\n")
            return reply
        except (urllib.error.URLError, OSError, ValueError) as e:
            err = e
            time.sleep(2 * (a + 1))
    raise RuntimeError(f"failed: {url[:200]}: {err}")


def approx(term):
    return get("approximateTerm.json", "approximateGroup", term=term, maxEntries=10, option=1)


def candidates(term):
    return approx(term)["approximateGroup"].get("candidate") or []


def canary():
    assert candidates("metformin")[0]["rxcui"] == "6809"
    assert candidates("placebo")[0]["rxcui"] == "8375"
    assert "389132" in {c["rxcui"] for c in candidates("budesonide/formoterol")}
    assert not candidates("exercise")
    print("canary ok")


if __name__ == "__main__":
    canary()
    if sys.argv[1] == "approx":
        terms = [t.rstrip("\n") for t in open(sys.argv[2], encoding="utf-8") if t.strip()]
        fails = []
        for i, t in enumerate(terms):
            try:
                approx(t)
            except RuntimeError as e:
                fails.append(t)
                print("FAIL", repr(t)[:120], str(e)[-160:], flush=True)
            if i % 500 == 0:
                print(time.strftime("%H:%M:%S"), i, "/", len(terms), flush=True)
        print("finished", len(terms), "terms,", len(fails), "failed", flush=True)
