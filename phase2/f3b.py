"""Cross-check beside the runs: the verified head, trained with F3b (bib_head.train_f3b, unchanged) on the verified training
facts, exports a rule with the same meaning as the hard order's pick. CPU only; reported, not part of the pass mark."""
import json
import os

import torch

import bib_head
from phase2 import rulehead as R
from phase2.data import graph, load_train, tasks_of, total_relations
from phase2.schema import same_meaning
from phase2.train import write_json
from tlt.head import weights_json
from tlt_export.exporter import choose_ops


def train(studies, task, seed, steps=bib_head.STEPS):
    gold = {q["qid"]: q["answers"] for s in studies for q in s.questions}
    b = bib_head.SBatch([graph(s) for s in studies], R.OPS, task, gold)
    _, theta, bce, _ = bib_head.train_f3b(b, seed, steps=steps)
    return tuple(choose_ops(json.loads(json.dumps(weights_json(theta, R.OPS))))), float(bce)


def cross_check(data, work, cfg, say=print):
    studies, out, ok = load_train(data, cfg["tasks"]), {}, True
    total = total_relations(studies)
    path = os.path.join(work, "f3b.json")
    for t in tasks_of(studies):
        pick = R.hard_order(R.Table(studies, [s.facts for s in studies], t))["program"]
        for seed in cfg["seeds"]:
            prog, bce = train(studies, t, seed)
            same = same_meaning(prog, pick, task=t, total=total)
            ok &= same
            out[f"{t}, seed {seed}"] = {"f3b": prog, "hard_order": pick, "same_meaning": same, "training_loss": bce}
            write_json(path, out)
            say(f"{t}, seed {seed}: {'same rule' if same else 'ANOTHER RULE'}: {' ; '.join(prog)}")
    return ok


assert torch.get_default_dtype() == torch.float32
