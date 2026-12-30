"""Held-out answers of every run of one base and fact source. The files open only after the checks passed (guard.unlock).

  <work>/eval/<base>/<run>.jsonl     one row per question: gold, answer, score per candidate, exported rule's answer
  <work>/eval/<base>/<run>.export.json.gz   rules, the write-back's table and the true facts: all that replay.py reads
"""
import gzip
import json
import os

import numpy as np
import torch

from phase2 import cache as C, guard, rulehead as R, train as T
from phase2.data import graph, load_heldout, tasks_of
from phase2.nets import budget


@torch.no_grad()
def answers_of_run(d, system, source, seed, base, studies, cfg, cached, bud, reload_base):
    """{question: {candidate: score}}, {question: exported rule's answer}, the export record (None without a rule)."""
    B, dev, out = bud[system, source], base.device, {}
    if system == "ordinary":
        model = reload_base()
        params = model.add_low_rank(B["rank"], seed)
        for p, v in zip(params, torch.load(f"{d}/net.pt", weights_only=True)["params"]):
            p.copy_(v)
        n = len(cached.ix["questions"])
        for i in range(0, n, 16):
            parts = range(i, min(i + 16, n))
            h, r, c = cached.batch(parts)
            z = iter(model.score(h.to(dev), r, c).cpu().tolist())
            for p in parts:
                qid, _, at = cached.ix["questions"][p]
                out.setdefault(qid, {}).update({e: next(z) for e, _ in at})
        return out, {}, None
    facts, prob = [s.facts for s in studies], None
    if source == "predicted":
        prob = T.probabilities(T.load_grounder(d, base.width, B["grounder"], dev), cached.slots(), studies, dev)
        facts = T.to_facts(studies, prob, cfg["fact_cut"])
    net, answer = T.new_net(system, base.width, B["width"], seed, dev), T.answer_of(base)
    for p, v in zip(net.parameters(), torch.load(f"{d}/net.pt", weights_only=True)["params"]):
        p.copy_(v)
    if system == "dense":
        X = T.DenseInputs(studies, prob)
        for i in range(0, len(X.rows), 256):
            ix = torch.arange(i, min(i + 256, len(X.rows)))
            x, m = X.batch(ix)
            for j, z in zip(ix.tolist(), T.through_upper(base, answer, net(x.to(dev), m.to(dev))).cpu().tolist()):
                out.setdefault(X.rows[j][6], {})[X.rows[j][7]] = z
        return out, {}, None
    with open(f"{d}/rules.json") as f:
        info = json.load(f)
    exported, record = {}, {"system": system, "rules": {}, "write_back": info["write_back"], "mixed": {},
                            "graphs": [graph(s, f) for s, f in zip(studies, facts)]}
    for t in tasks_of(studies):
        rule = info["rules"][t]
        tab = R.Table(studies, facts, t)
        support = T.rule_scores(system, rule, tab)
        phi = R.phi(support, tab.start, tab.sizes)
        u, inv = np.unique(phi, axis=0, return_inverse=True)
        z = T.head_scores(system, net, base, answer, torch.tensor(u, dtype=torch.float32, device=dev)).cpu().numpy()[inv.ravel()]
        i = 0
        for qid, cands in zip(tab.qids, tab.cands):
            out[qid] = dict(zip(cands, z[i:i + len(cands)].tolist()))
            if "weights" in rule:
                record["mixed"][qid] = dict(zip(cands, support[i:i + len(cands)].tolist()))
            i += len(cands)
        ans, text = R.export_answers(tuple(rule["program"]), studies, facts, t)
        exported.update({q: a["answers"] for q, a in ans.items()})
        record["rules"][t] = {"weights": R.weights_file(tuple(rule["program"])), "program": text}
        if "weights" in rule:
            record["rules"][t]["mixture"] = [[p, w] for p, w in zip(rule["bank"], rule["weights"])]
    return out, exported, record


def evaluate(work, base_name, source, data, cfg, load_base):
    guard.unlock(work, base_name, data, cfg["sha"])
    studies = [s for _, ss in sorted(load_heldout(data, cfg["tasks"]).items()) for s in ss]
    base = load_base(base_name)
    bud = budget(base.spec, cfg["layer"], cfg["rank"])
    root = os.path.join(work, "cache")
    keep = os.path.basename(C.folder(work, base_name, source, "heldout"))
    if os.path.isdir(root) and all(x.startswith(base_name + "-") for x in os.listdir(root)) and keep not in os.listdir(root):
        C.drop(work)                                         # this base trains no more
    cached = C.build(base, studies, source, "heldout", work, cfg)
    out_dir = os.path.join(work, "eval", base_name)
    os.makedirs(out_dir, exist_ok=True)
    done = []
    for system, src in T.SYSTEMS:
        for seed in cfg["seeds"] if src == source else ():
            d = T.run_dir(work, base_name, system, src, seed)
            path = os.path.join(out_dir, os.path.basename(d) + ".jsonl")
            done.append(path)
            if os.path.exists(path):
                continue
            z, exported, record = answers_of_run(d, system, src, seed, base, studies, cfg, cached, bud, lambda: load_base(base_name))
            mixed = record.pop("mixed") if record else {}        # goes into the rows, not into the export
            if record:
                with gzip.open(path[:-6] + ".export.json.gz", "wt") as f:
                    json.dump(record, f, sort_keys=True)
            with open(path + ".tmp", "w") as f:
                for s in studies:
                    for q in s.questions:
                        sc = z.get(q["qid"], {})
                        f.write(json.dumps({"panel": s.panel, "family": s.family, "study": s.id, "qid": q["qid"],
                                            "task": q["task"], "gold": sorted(q["answers"]), "scores": sc,
                                            "answer": sorted(c for c, v in sc.items() if v > 0),
                                            "export": exported.get(q["qid"]), "mixed": mixed.get(q["qid"])}, sort_keys=True) + "\n")
            os.replace(path + ".tmp", path)
    return done
