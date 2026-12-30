"""The checks before held-out data (proposal, part f), for one base. Training files only.

Writes <work>/gate-<base>.json with status "pass" or "stop". guard.unlock() opens the held-out files only on "pass".
  1  a rule with another meaning fits the verified training facts as well as the exported one -> stop
     (on predicted facts, rules within 1% of the training questions are listed and reported)
  2  the exported rule uses a display relation -> stop; errors of the best display rule beside the right rule's
  3  display relations reordered in copies of the training facts: an answer changes -> stop
Also a stop, for technical reasons: a missing or changed run, another config, or a write-back that does not repeat its rule.
"""
import json
import os

import numpy as np

from phase2 import guard, rulehead as R
from phase2.data import load_train, tasks_of, total_relations
from phase2.schema import DISPLAY, MAX_SLOTS, RELATIONS, TASKS, same_meaning, uses_display
from phase2.train import SYSTEMS, run_dir, unpack, write_json


def reorder_display(study, facts):
    """Every display fact moves to the next possible object."""
    out = {k: v for k, v in facts.items() if k[0] not in DISPLAY}
    for (r, s, o), v in facts.items():
        if r in DISPLAY and v == 1:
            if r == "firstShown":
                pool = sorted({b for (q, a, b), w in study.facts.items() if q in ("cI", "cC") and a == s and w == 1} | {o})
            else:
                pool = sorted(e for e, t in study.types.items() if t == RELATIONS[r][1])
            out[r, s, pool[(pool.index(o) + 1) % len(pool)]] = 1
    return out


def look(task, program, studies, facts, total, near):
    """What the training facts say about one exported rule."""
    T = R.Table(studies, facts, task)
    err = T.errors()
    e = int(err[T.programs.index(program)])
    same = lambda p: same_meaning(p, program, task=task, total=total)
    names = lambda pick: [{"rule": " ; ".join(p), "errors": int(x), "same_meaning": same(p)}
                          for p, x in zip(T.programs, err) if pick(x)]
    display = [(int(x), p) for p, x in zip(T.programs, err) if uses_display(p)]
    gold = int(err[T.programs.index(TASKS[task]["gold"])])
    moved = [reorder_display(s, f) for s, f in zip(studies, facts)]
    a, b = (R.export_answers(program, studies, f, task)[0] for f in (facts, moved))
    return {"rule": " ; ".join(program), "errors": e, "questions": len(T.qids), "right_rule_errors": gold,
            "best_display_rule": {"errors": min(display)[0], "rule": " ; ".join(min(display)[1])} if display else None,
            "fit_as_well": names(lambda x: x <= e), "within_1_percent": names(lambda x: x <= e + near * len(T.qids)),
            "uses_display": uses_display(program),
            "changed_by_reordering": sum(a[q]["answers"] != b[q]["answers"] for q in a)}


def check(work, base, data, cfg):
    guard.refuse_after_heldout(work, base)
    studies = load_train(data, cfg["tasks"])
    total = total_relations(studies)
    stops, report, files = [], {}, {}
    for f in ("train.jsonl", "manifest.json"):
        files[f] = guard.sha_file(os.path.join(data, f))
    with open(os.path.join(data, "manifest.json")) as f:
        man = json.load(f)
    if man["train.jsonl"]["sha256"] != files["train.jsonl"]:
        stops.append("the training file is not the one in the manifest")
    stops += [f"{f}: a record has {m['most_entities']} entities" for f, m in man.items() if m["most_entities"] > MAX_SLOTS]
    if set(tasks_of(studies)) != set(cfg["tasks"]):
        stops.append("a question type of the config has no training question")
    for system, source in SYSTEMS:
        for seed in cfg["seeds"]:
            d = run_dir(work, base, system, source, seed)
            if not os.path.exists(f"{d}/done.json"):
                stops.append(f"not finished: {system}, {source}, seed {seed}")
                continue
            with open(f"{d}/done.json") as f:
                done = json.load(f)
            if done["config_sha"] != cfg["sha"]:
                stops.append(f"{system}, {source}, seed {seed} was trained with another config")
            rel = os.path.relpath(d, work)
            files[f"{rel}/done.json"] = guard.sha_file(f"{d}/done.json")
            for f, sha in done["files"].items():
                files[f"{rel}/{f}"] = sha
                if guard.sha_file(f"{d}/{f}") != sha:
                    stops.append(f"{rel}/{f} changed after training")
            with open(f"{d}/rules.json") as f:
                info = json.load(f)
            if not all(x["faithful"] for x in info.get("write_back", [])):
                stops.append(f"{system}, {source}, seed {seed}: the write-back does not repeat what the rule returned")
            if system not in ("rule_hard", "output_only"):
                continue
            rules = info["rules"]
            facts = [s.facts for s in studies]
            if source == "predicted":
                facts = unpack(studies, np.load(f"{d}/facts_train.npz")["v"])
            for task, r in rules.items():
                key = f"{task}, {source}, " + ("any seed" if source == "verified" else f"seed {seed}") + f": {' ; '.join(r['program'])}"
                if key in report:
                    continue
                report[key] = x = look(task, tuple(r["program"]), studies, facts, total, cfg["check"]["near"])
                other = [y["rule"] for y in x["fit_as_well"] if not y["same_meaning"]]
                if source == "verified" and other:
                    stops.append(f"1: {key} | fits no better than a rule with another meaning: {other}")
                if x["uses_display"]:
                    stops.append(f"2: {key} | uses a display relation")
                if x["changed_by_reordering"]:
                    stops.append(f"3: {key} | {x['changed_by_reordering']} answers change when the display is reordered")
    gate = {"base": base, "status": "stop" if stops else "pass", "stops": stops, "report": report, "files": files,
            "config_sha": cfg["sha"], "code_sha": cfg["code_sha"], "total_relations": total}
    write_json(guard.gate_path(work, base), gate)
    return gate
