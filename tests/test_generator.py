from tlt import gold as G
from tlt.worlds import TASKS, generate_pool


def test_deterministic_and_disjoint():
    a = generate_pool(10)
    b = generate_pool(10)
    assert [g for g, _ in a] == [g for g, _ in b]
    seen = set()
    for g, _ in a:
        ids = set(g["entities"]) | {g["graph_id"]}
        assert not (ids & seen)
        seen |= ids


def test_every_task_has_empty_single_and_multiple_answers():
    pool = generate_pool(30)
    cards = {t: set() for t in TASKS}
    for g, _ in pool:
        gd = G.gold_answers(g)
        for q in g["queries"]:
            n = len(gd[q["qid"]])
            cards[q["task"]].add(min(n, 2))
    for t, c in cards.items():
        assert c == {0, 1, 2}, (t, c)


def test_shared_witnesses_exist():
    pool = generate_pool(30)
    shared = 0
    for g, _ in pool:
        if g["world"] != "bib":
            continue
        citers = {}
        for r, s, o in g["facts"]:
            if r == "cites":
                citers.setdefault(o, set()).add(s)
        shared += sum(len(v) > 1 for v in citers.values())
    assert shared > 0
