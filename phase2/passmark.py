"""The pass mark of proposal part (b), per base model. Reads the evaluation rows; chooses nothing.

Fixed before training: all seeds, no selection among them; 99% agreement; a margin of 2 points; a 95% interval from 10,000
resamples of families. Both bases must pass for Gate 2 (part c); they are never pooled.
"""
import json
import math
import os

import numpy as np

from phase2.schema import same_meaning
from phase2.train import run_dir

AGREE, MARGIN, DRAWS = 0.99, 0.02, 10000
NOTE = ("A pass says nothing about weakness: this mark can be met with no effect of weakness. The weakness comparison above is "
        "a result, not a condition.")


def rows_of(work, base, system, source, seed):
    name = os.path.basename(run_dir(work, base, system, source, seed))
    with open(os.path.join(work, "eval", base, name + ".jsonl")) as f:
        return [json.loads(x) for x in f]


def interval(diffs, families, draws=DRAWS):
    """Mean over questions and its 95% interval, resampling whole families."""
    fams = sorted(set(families))
    ix = {f: i for i, f in enumerate(fams)}
    tot, n = np.zeros(len(fams)), np.zeros(len(fams))
    for d, f in zip(diffs, families):
        tot[ix[f]] += d
        n[ix[f]] += 1
    rng = np.random.default_rng(0)
    pick = rng.integers(0, len(fams), (draws, len(fams)))
    lo, hi = np.percentile(tot[pick].sum(1) / n[pick].sum(1), [2.5, 97.5])
    return float(tot.sum() / n.sum()), float(lo), float(hi)


def paired(work, base, one, two, source, seeds, panel, value):
    """Difference one minus two, averaged over seeds for each question."""
    acc, fam = {}, {}
    for s in seeds:
        a = {r["qid"]: r for r in rows_of(work, base, one, source, s) if r["panel"] == panel}
        b = {r["qid"]: r for r in rows_of(work, base, two, source, s) if r["panel"] == panel}
        if set(a) != set(b) or not a:
            raise ValueError(f"{one} and {two} were not asked the same {panel} questions")
        for q in a:
            acc.setdefault(q, []).append(value(a[q]) - value(b[q]))
            fam[q] = a[q]["family"]
    return interval([float(np.mean(acc[q])) for q in sorted(acc)], [fam[q] for q in sorted(acc)])


def exact(r):
    return float(r["answer"] == r["gold"])


def log_loss(r):
    """Of the soft head's mixed score s, as in P2a: the logit is 8 (s - 0.5)."""
    if not r["mixed"]:
        return 0.0
    return sum(math.log1p(math.exp(-abs(z))) + (abs(z) if (z > 0) != (c in r["gold"]) else 0.0)
               for c, z in ((c, 8 * (s - 0.5)) for c, s in r["mixed"].items())) / len(r["mixed"])


def judge(work, base, cfg):
    """[(name, passed, detail)] for one base."""
    seeds, out = cfg["seeds"], []
    with open(os.path.join(work, f"gate-{base}.json")) as f:
        gate = json.load(f)
    rules = {(src, s): json.load(open(run_dir(work, base, "rule_hard", src, s) + "/rules.json"))["rules"]
             for src in ("verified", "predicted") for s in seeds}
    bad, agree = [], []
    for s in seeds:
        rows = rows_of(work, base, "rule_hard", "verified", s)
        bad.append(sum(r["export"] != r["gold"] for r in rows))
        agree.append(float(np.mean([r["export"] == r["answer"] for r in rows])))
    out.append(("1 verified facts: exported rule exact on every held-out question", not any(bad),
                f"inexact questions per seed: {bad} of {len(rows)}"))
    out.append(("1 verified facts: export and head agree on at least 99%", min(agree) >= AGREE,
                f"lowest seed {min(agree):.4f}"))
    diff = [f"seed {s}, {t}" for s in seeds for t in cfg["tasks"]
            if not same_meaning(tuple(rules["predicted", s][t]["program"]), tuple(rules["verified", seeds[0]][t]["program"]),
                                task=t, total=tuple(gate["total_relations"]))]
    out.append(("2 predicted facts: the same right rule is exported", not diff and not any(bad),
                f"another rule in: {diff}" if diff else "same rule in every seed" if not any(bad) else "the rule in 1 is not right"))
    m, lo, hi = paired(work, base, "rule_hard", "ordinary", "predicted", seeds, "new_family", exact)
    out.append(("3 predicted facts, new families: at most 2 points below the ordinary transformer", lo >= -MARGIN,
                f"rule head minus ordinary transformer {100 * m:+.1f} points, 95% interval {100 * lo:+.1f} to {100 * hi:+.1f}"))
    out.append(("4 no shortcut found before held-out data", gate["status"] == "pass", gate["status"]))
    return out


def report(work, cfg):
    lines, passed = [], {}
    for base in cfg["bases"]:
        if not os.path.isdir(os.path.join(work, "eval", base)):
            lines += [f"{base}: NOT EVALUATED", ""]
            passed[base] = False
            continue
        marks = judge(work, base, cfg)
        passed[base] = all(ok for _, ok, _ in marks)
        lines += [f"{base}: {'PASS' if passed[base] else 'FAIL'}"]
        lines += [f"  {'pass' if ok else 'fail'}  {name} ({detail})" for name, ok, detail in marks]
        m, lo, hi = paired(work, base, "soft_on", "soft_off", "predicted", cfg["seeds"], "new_family", log_loss)
        lines += [f"  weakness on minus off, soft head, log loss on new families: {m:+.4f}, 95% interval {lo:+.4f} to {hi:+.4f}"]
        same = all(r["weakness_off_same"] for src in ("verified", "predicted") for s in cfg["seeds"]
                   for r in json.load(open(run_dir(work, base, "rule_hard", src, s) + "/rules.json"))["rules"].values())
        lines += [f"  weakness on and off pick the same rule under the hard order in every run: {'yes' if same else 'no'}", ""]
    lines += [f"Gate 2: {'PASS' if all(passed.values()) else 'FAIL'} (both bases have to pass)", NOTE]
    return "\n".join(lines), passed
