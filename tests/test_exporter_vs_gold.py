"""The exporter's answers equal the independent gold implementation (plain
sets) when given the slot weights of the gold rule; witnesses are valid paths;
the exporter refuses inputs other than slot weights (U2)."""
import pytest

from tlt import gold as G
from tlt.head import library
from tlt.metrics import witness_ok
from tlt.worlds import SCHEMAS, TASKS, generate_pool
from tlt_export.exporter import ExportInputError, choose_ops, export

from .rules import TRUE_OPS, one_hot

POOL = generate_pool(15)


@pytest.mark.parametrize("task", sorted(TASKS))
def test_export_of_gold_rule_matches_gold(task):
    world = TASKS[task]["world"]
    ops = library(sorted(SCHEMAS[world]))
    graphs = [g for g, _ in POOL if g["world"] == world]
    gold = {}
    for g in graphs:
        gold.update(G.gold_answers(g))
    gq = [dict(g, queries=[q for q in g["queries"] if q["task"] == task]) for g in graphs]
    out = export(one_hot(TRUE_OPS[task], ops), gq)
    n = nonempty = 0
    for g in gq:
        fs = {tuple(f) for f in g["facts"]}
        for q in g["queries"]:
            r = out["graphs"][g["graph_id"]][q["qid"]]
            assert set(r["answers"]) == gold[q["qid"]], q
            for y in r["answers"]:
                assert witness_ok(r["witness"][y], fs, q["a1"], q["a2"], y)
            n += 1
            nonempty += bool(r["answers"])
    assert n > 0 and 0 < nonempty < n


def test_join_at_year_is_a_near_miss_that_differs():
    """Branches meeting at the year instead of the reference (in-template near miss)."""
    ops = library(sorted(SCHEMAS["bib"]))
    graphs = [dict(g, queries=[q for q in g["queries"] if q["task"] == "bib_d3"]) for g, _ in POOL if g["world"] == "bib"]
    near = export(one_hot(["cites", "year", "inJournal^-1", "year", "id"], ops), graphs)
    diff = 0
    for g in graphs:
        gd = G.gold_answers(g)
        for q in g["queries"]:
            diff += set(near["graphs"][g["graph_id"]][q["qid"]]["answers"]) != gd[q["qid"]]
    assert diff > 0


def test_exporter_refuses_extra_inputs():
    ops = library(sorted(SCHEMAS["bib"]))
    w = one_hot(TRUE_OPS["bib_d3"], ops)
    w["tau"] = 0.5
    with pytest.raises(ExportInputError):
        choose_ops(w)


def test_witness_check_rejects_a_fabricated_edge():
    g = POOL[0][0]
    fs = {tuple(f) for f in g["facts"]}
    p = next(e for e, t in g["entities"].items() if t == "Paper")
    j = next(e for e, t in g["entities"].items() if t == "Journal")
    y = next(e for e, t in g["entities"].items() if t == "Year")
    fake = [["cites", p, "zzzzzzzzzz"], ["id", "zzzzzzzzzz", "zzzzzzzzzz"], ["inJournal^-1", j, "zzzzzzzzzz"],
            ["id", "zzzzzzzzzz", "zzzzzzzzzz"], ["year", "zzzzzzzzzz", y]]
    assert not witness_ok(fake, fs, p, j, y)
