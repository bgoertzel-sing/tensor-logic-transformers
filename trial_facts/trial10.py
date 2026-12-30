"""Ten prompts for the trial of the rules: training families of the protocol split, outside the 20% sample, one prompt
per article, in seeded hash order. Prints ids only.  python3 trial10.py"""
import hashlib, os, sys
import sample
sys.path.insert(0, os.path.join(sample.HERE, "..", "gate2"))
import facts

_, S, split, _ = facts.load()
a, s = sample.articles()
ok = {r["pmcid"] for r in a if r["status"] == "read" and not r["in_sample"] and split.get(r["pmcid"], ("", ""))[1] == "train"}
h = lambda x: hashlib.sha256(("tlt-p2b-trial10-2026-12-30|" + x).encode()).hexdigest()
got = {}
for p in sorted(sample.table("prompts_merged.csv"), key=lambda p: h(p["PromptID"])):
    if p["PMCID"] in ok and p["PMCID"] not in got:
        got[p["PMCID"]] = p["PromptID"]
    if len(got) == 10:
        break
assert not {r["family"] for r in a if r["pmcid"] in got} & set(s)
for k, v in got.items():
    print(k, v, sep="\t")
