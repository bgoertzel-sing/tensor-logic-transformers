"""Graphs of the P1b-2 development rules (docs/P1b2_PLAN.md).

  dev_pool()  -> {"train": [graph, ...], "check": [graph, ...]}

New generator seed tlt.dev_rules.DEV_SEED, 90 graphs per world, ids disjoint
from the original P1b pool and from the whole F3a held-out pool. The A4 split
rule (run_all.panel_of, same seed string, 65/35) puts each graph on the training
side ("train") or the development-check side ("check"). Only "train" graphs are
used to choose. As in the P1b training panel (run.log, L5), the bibliography
graphs get the seeded display-first re-draw (run_all._randomize_layout); arm and
event graphs are left as generated. The gate tasks' questions are dropped; the
development rules' questions are built by tlt.p1b2.build_questions.
"""
from .worlds import generate_pool

F3A_HELDOUT_SEED = "tlt-p1b-heldout-F3a-2026-12-29"


def earlier_ids(per_world=90):
    used = set()
    pool = generate_pool(per_world)
    for g, _ in pool:
        used.update(g["entities"])
        used.add(g["graph_id"][1:])
    fresh = generate_pool(per_world, seed=F3A_HELDOUT_SEED, used=used)
    for g, _ in fresh:
        used.update(g["entities"])
        used.add(g["graph_id"][1:])
    return used


def dev_pool(seed=None, per_world=90):
    from run_all import _randomize_layout, panel_of
    from .dev_rules import DEV_SEED
    seed = seed or DEV_SEED
    pool = generate_pool(per_world, seed=seed, used=earlier_ids(per_world))
    out = {"train": [], "check": []}
    for g, _ in pool:
        g["queries"] = []
        if g["world"] == "bib":
            _randomize_layout(g)
        side = "train" if panel_of(g["graph_id"]) == "train" else "check"
        out[side].append(g)
    return out
