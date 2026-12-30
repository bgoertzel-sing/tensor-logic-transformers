"""Known-answer check of the later-period screen, through screen_later.screen itself. Run before the full screen.

1. Evidence Inference reports with one NCT id must never pass. As the protocol stands they stop at E4 or earlier, so E5
   would never be exercised. With the start date moved to 1900 (here only), those that get past E3 must stop at E5.
2. A trial that passes must stop at E6 once it is marked as selected.
"""
import collections, json
import screen_later as s

EI = s.ei_ids()
rec = json.load(open(s.CENSUS + "/out_rev2/pubmed_records.json"))
ps = sorted(p for p, r in rec.items() if sum(str(a).startswith("NCT") for _, a in r["databanks"]) == 1)[:40]
R, C = s.pubmed(ps), s.pmcids(ps)
none = {"nct": set(), "pmid": set()}
real = collections.Counter(s.screen(p, R[p], C.get(p), EI, none)[0] for p in ps)
s.START = "1900-01-01"
moved = collections.Counter(s.screen(p, R[p], C.get(p), EI, none)[0] for p in ps)
s.START = "2022-01-01"
print("start 2022:", dict(real), "| start 1900:", dict(moved))
assert None not in real and None not in moved, "an Evidence Inference trial passed"
assert real["E4"] and moved["E5"] and not moved["E4"], "E4 or E5 was not exercised"
p = "39548582"  # passed in the pilot
r, c = s.pubmed([p]), s.pmcids([p])
rule, _, f = s.screen(p, r[p], c[p], EI, none)
assert rule is None
assert s.screen(p, r[p], c[p], EI, {"nct": {f["nct"]}, "pmid": set()})[0] == "E6"
print("canary passed")
