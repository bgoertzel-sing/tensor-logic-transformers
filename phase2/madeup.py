"""Made-up studies in the format of data.py, for tests and dry runs. No real trial, drug or article is used.

make(n, seed, shortcut) builds random studies. `shortcut` plants a training set that can't tell the right rule from a
wrong one:
  "split"    every outcome has one comparison, so "the arm and the polarity match in two different comparisons" fits as
             well as the right outcome rule. This is the P1c shortcut.
  "display"  the intervention arm is always shown first.
"""
import json
import os
import random

from phase2.guard import HELDOUT
from phase2.schema import RELATIONS, TASKS
from tlt_export.exporter import Facts, run_program

CLASSES = {"class-a": ["amor", "avel", "azin"], "class-b": ["bemol", "borin", "bucap"], "class-c": ["cidol", "corex"]}
CLASS_OF = {d: k for k, ds in CLASSES.items() for d in ds}
ENDPOINTS = ["pain score", "fever", "sleep time", "heart rate", "weight", "walking speed"]
POLARITY = {"increase": "higher", "decrease": "lower", "no difference": "similar"}
TIMES = ["week 4", "week 12"]
PANELS = ("new_family", "unseen_pair")


def study(i, panel, rng, shortcut=None, name=None):
    sid, name = f"{panel}-{i}", f"study {i if name is None else name}"
    drugs = sorted(CLASS_OF)
    arms = {}
    for k in range(rng.choice([2, 3, 3, 4])):
        ds = tuple(sorted(rng.sample(drugs, rng.choice([1, 1, 2]))))
        if ds not in arms.values():
            arms[f"{sid}/arm{k}"] = ds
    if len(arms) < 2:
        arms[f"{sid}/armx"] = tuple(d for d in drugs if (d,) not in arms.values())[:1]
    present = sorted({d for ds in arms.values() for d in ds})
    ent = [[sid, "Study", name]] + [[f"{sid}/{p}", "Polarity", p] for p in POLARITY]
    ent += [[a, "Arm", " plus ".join(ds)] for a, ds in arms.items()]
    F = {("armOf", a, sid): "true" for a in arms}
    text = []
    for a, ds in arms.items():
        text.append(f"One group of {name} received {' plus '.join(ds)}.")
        F.update({("receives", a, f"{sid}/{d}"): "true" if d in ds else "false" for d in present})
    used, n_con = [], rng.choice([3, 4, 5])
    ends = rng.sample(ENDPOINTS, n_con if shortcut == "split" else 2)
    for c in range(n_con):
        cid = f"{sid}/c{c}"
        x, z = rng.sample(sorted(arms), 2)
        o = ends[c] if shortcut == "split" else rng.choice(ends)
        p, t = rng.choice(sorted(POLARITY)), rng.choice(TIMES)
        used.append((o, t))
        ent.append([cid, "Contrast", ""])
        first = x if shortcut == "display" or rng.random() < 0.5 else z
        F.update({("cI", cid, a): "true" if a == x else "false" for a in arms})
        F.update({("cC", cid, a): "true" if a == z else "false" for a in arms})
        F.update({("polarity", cid, f"{sid}/{q}"): "true" if q == p else "false" for q in POLARITY})
        F.update({("firstShown", cid, first): "true", ("endpointOf", cid, f"{sid}/{o}"): "true",
                  ("timeOf", cid, f"{sid}/{t}"): "true"})
        nx, nz = " plus ".join(arms[x]), " plus ".join(arms[z])
        text.append(f"At {t} {o} was {POLARITY[p]} with {nx} than with {nz}." if first == x
                    else f"Against {nz}, at {t} {o} was {POLARITY[p]} with {nx}.")
    ent += [[f"{sid}/{o}", "Endpoint", o] for o in sorted({u[0] for u in used})]
    ent += [[f"{sid}/{d}", "Intervention", d] for d in present]
    ent += [[f"{sid}/{k}", "DrugClass", k] for k in sorted(CLASSES)]
    ent += [[f"{sid}/{t}", "Time", t] for t in sorted({u[1] for u in used})]
    F.update({("classOf", f"{sid}/{d}", f"{sid}/{k}"): "true" if CLASS_OF[d] == k else "false"
              for d in present for k in CLASSES})
    F[("listedFirst", sid, f"{sid}/{rng.choice(present)}")] = "true"
    facts = [[r, s, o, v] for (r, s, o), v in sorted(F.items())]
    rec = {"study": sid, "family": f"{panel}-f{i // 2}", "panel": panel, "passage": " ".join(text), "entities": ent,
           "facts": facts}
    rec["questions"] = questions(rec)
    return rec


def questions(rec):
    types = {e[0]: e[1] for e in rec["entities"]}
    fx = Facts([f[:3] for f in rec["facts"] if f[3] == "true"])
    out = []
    for task, t in TASKS.items():
        pairs = [(a, b) for a in types if types[a] == t["a1"] for b in types if types[b] == t["a2"]]
        for k, (a, b) in enumerate(pairs):
            ans = sorted(run_program(t["gold"], fx, types, a, b, t["answer"]))
            out.append({"qid": f"{rec['study']}:{task}:{k}", "task": task, "a1": a, "a2": b, "answers": ans})
    return out


def make(n, seed=0, panel="train", shortcut=None, distinct=None):
    """distinct=k: only k different texts and fact sets, repeated in different families and panels. A random tiny model
    can't read, but its states differ between texts, so its grounder can learn these by heart. For dry runs only."""
    if distinct:
        return [study(i, panel, random.Random(f"{seed}|{i % distinct}"), shortcut, i % distinct) for i in range(n)]
    rng = random.Random(f"{seed}|{panel}")
    return [study(i, panel, rng, shortcut) for i in range(n)]


def write(data, n_train=40, n_heldout=12, seed=0, shortcut=None, distinct=None):
    os.makedirs(os.path.join(data, HELDOUT), exist_ok=True)
    files = {os.path.join(data, "train.jsonl"): make(n_train, seed, "train", shortcut, distinct)}
    files.update({os.path.join(data, HELDOUT, p + ".jsonl"): make(n_heldout, seed, p, None, distinct) for p in PANELS})
    for path, recs in files.items():
        with open(path, "w") as f:
            f.writelines(json.dumps(r, sort_keys=True) + "\n" for r in recs)


assert {r for r in RELATIONS} >= {"cI", "cC"}
