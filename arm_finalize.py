#!/usr/bin/env python3
"""P1d: compare the two readings, drop disagreements (reason D), apply the cap and write the final family list.

  python3 arm_finalize.py --packets DIR --second second_pass.tsv --second-sha256 HEX --out results_p1d

Makes no folds and no scores. The arm-matching verdicts below come from reading the article text at both readers'
offsets for every sampled family that both kept. That check was made by the first reader, who saw both tables.
"""
import argparse
import collections
import hashlib
import json
import math
import os

import arm_binding as A

CAP, MIN_FAMILIES, MAX_DISAGREE = 120, 49, 11
MATCHING_DIFFERS = ()      # families where the readers tie a regimen to different arms: none found


def order(tag, family):
    return hashlib.sha256("|".join((A.SEED, tag, family)).encode()).hexdigest()


def read(path):
    out = {}
    for line in open(path, encoding="utf-8").read().splitlines()[1:]:
        x = (line.split("\t") + [""] * 6)[:6]
        if x[0] in out:
            raise ValueError("family twice: " + x[0])
        out[x[0]] = x
    return out


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = (collections.Counter(p[i] for p in pairs) for i in (0, 1))
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return {"agree": sum(a == b for a, b in pairs), "n": n, "observed": round(po, 4), "kappa": round((po - pe) / (1 - pe), 4)}


def main():
    ap = argparse.ArgumentParser()
    for k in ("packets", "second", "second-sha256", "out"):
        ap.add_argument("--" + k, required=True)
    a = ap.parse_args()
    cand = json.load(open(os.path.join(a.out, "arm_candidates.json")))
    assert cand["seed_sha256"] == A.SEED
    meta = {r["family"]: r for r in cand["families"] if not r["excluded"]}
    sample = sorted(f for f, r in meta.items() if r["second_pass"])
    n = max(12, math.ceil(len(meta) / 4))
    assert sample == sorted(sorted(meta, key=lambda f: order("second", f))[:n]), "sample is not the seeded one"
    fp = os.path.join(a.out, "arm_first_reading.tsv")
    sums = dict(reversed(l.split()) for l in open(os.path.join(a.out, "arm_first_reading.SHA256SUMS")))
    assert A.sha_file(fp) == sums["arm_first_reading.tsv"] and A.sha_file(a.second) == a.second_sha256
    first, second = read(fp), read(a.second)
    assert set(first) == set(meta) and sorted(second) == sample
    dec = [f for f in sample if first[f][1] != second[f][1]]
    both = [f for f in sample if first[f][1] == second[f][1] == "keep"]
    assert set(MATCHING_DIFFERS) <= set(both)
    drop = sorted(set(dec) | set(MATCHING_DIFFERS))
    assert len(drop) <= MAX_DISAGREE, "more than 20% disagree: stop and ask"
    kept = [f for f in meta if first[f][1] == "keep" and f not in drop]
    assert len(kept) >= MIN_FAMILIES, "fewer than 49: stop and ask"
    final = sorted(sorted(kept, key=lambda f: order("cap", f))[:CAP])
    fams = []
    for f in final:
        p = json.load(open(os.path.join(a.packets, f + ".json")))
        assert p["nct"] == meta[f]["nct"] and p["family"] == f
        fams.append({"family": f, "nct": p["nct"], "last_update": meta[f]["last_update"], "pmcid": p["pmcid"],
                     "article_sha256": p["article_sha256"], "second_reading": f in second,
                     "arms": [{"label": x["label"], "type": x["type"], "interventions": x["interventions"],
                               "registry_path": x["path"], "article_offset": int(first[f][3 + i])}
                              for i, x in enumerate(p["arms"])]})
    A.check_families(fams, False)
    agr = {"second_sha256": a.second_sha256, "sample": len(sample),
           "decision": kappa([(first[f][1], second[f][1]) for f in sample]),
           "decision_with_reason": kappa([(first[f][2] or "keep", second[f][2] or "keep") for f in sample]),
           "table_first_second": {"%s/%s" % k: v for k, v in collections.Counter(
               (first[f][1], second[f][1]) for f in sample).items()},
           "decision_differs": dec, "both_keep": len(both), "matching_differs": list(MATCHING_DIFFERS),
           "matching_checked_by": "the first reader, reading the text at both offsets; not blind",
           "first_reader_gave_one_offset_for_both_arms": sum(first[f][3] == first[f][4] for f in both),
           "excluded_as_D": drop}
    cnt = {"screened": len(meta), "first_keep": sum(x[1] == "keep" for x in first.values()),
           "first_exclude": dict(collections.Counter(x[2] for x in first.values() if x[1] == "exclude")),
           "excluded_D": len(drop), "eligible": len(kept), "dropped_by_cap": len(kept) - len(final), "final": len(final),
           "final_in_second_sample": sum(x["second_reading"] for x in fams)}
    A.write_json(os.path.join(a.out, "arm_agreement.json"), agr)
    A.write_json(os.path.join(a.out, "arm_family_list.json"), {"counts": cnt, "seed_sha256": A.SEED, "families": fams})
    print(json.dumps(agr, indent=1))
    print(json.dumps(cnt, indent=1))


if __name__ == "__main__":
    main()
