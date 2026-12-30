"""Phase 2 code (P2c): tiny random models, made-up studies, no GPU, no download."""
import ast
import copy
import glob
import itertools
import json
import os
import random
import subprocess
import sys

import numpy as np
import pytest
import torch

pytest.importorskip("transformers")

from phase2 import cache as C, guard, madeup, nets, prompts, rulehead as R, schema as S, timing, train as T  # noqa: E402
from phase2.__main__ import load_config, main  # noqa: E402
from phase2.bases import Base  # noqa: E402
from phase2.check import check, look  # noqa: E402
from phase2.data import DataError, Study, graph, load_train, total_relations  # noqa: E402
from phase2.replay import replay  # noqa: E402
from tlt.p1b2 import type_valid_programs  # noqa: E402
from tlt.worlds import SCHEMAS, TASKS as WORLD_TASKS  # noqa: E402
from tlt_export import exporter  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TINY = os.path.join(ROOT, "phase2", "config_tiny.json")
KEEP = ("outcome", "class", "arm")


def studies(n=24, shortcut=None, tasks=KEEP):
    return [Study(r, tasks) for r in madeup.make(n, 0, "train", shortcut)]


@pytest.fixture(scope="module")
def cfg():
    return load_config(TINY)


@pytest.fixture(scope="module", params=["biogpt", "pythia"])
def base(request, cfg):
    return Base(request.param, cfg["bases"][request.param], cfg["layer"])


# ---------------------------------------------------------------- base models
def test_split_model_gives_the_whole_models_score(base):
    ids = torch.randint(2, 2000, (3, 40))
    y, n = base.tok.yes_no
    full = base.model(input_ids=ids, use_cache=False).logits
    rows, cols = torch.tensor([0, 1, 2]), torch.tensor([3, 20, 39])
    got = base.score(base.states(ids), rows, cols)
    assert torch.allclose(got, full[rows, cols, y] - full[rows, cols, n], atol=1e-5)
    padded = torch.cat([ids, torch.zeros(3, 9, dtype=torch.long)], 1)
    assert torch.allclose(base.score(base.states(padded), rows, cols), got, atol=1e-5)


def test_low_rank_updates_start_at_zero_and_stay_above_the_layer(cfg):
    for name, spec in cfg["bases"].items():
        b = Base(name, spec, cfg["layer"])
        ids = torch.randint(2, 2000, (2, 12))
        at = (torch.tensor([0, 1]), torch.tensor([5, 11]))
        h = b.states(ids)
        before = b.score(h, *at)
        params = b.add_low_rank(4, 0)
        assert torch.allclose(before, b.score(h, *at), atol=1e-6)
        with torch.no_grad():
            for p in params:
                p.add_(0.1)
        assert torch.equal(h, b.states(ids)) and not torch.allclose(before, b.score(h, *at), atol=1e-4)


@pytest.mark.parametrize("path", ["config.json", "config_tiny.json"])
def test_trainable_parameters_match_within_two_percent(path):
    c = load_config(os.path.join(ROOT, "phase2", path))
    for name, spec in c["bases"].items():
        bud = nets.budget(spec, c["layer"], c["rank"])
        for source in ("verified", "predicted"):
            n = [b["params"] for (_, src), b in bud.items() if src == source]
            assert max(n) / min(n) <= 1.02
        # the real shapes, counted on modules and not by formula
        d = spec["config"]["width"]
        for (system, source), b in bud.items():
            if system == "ordinary":
                m = Base(name, spec, c["layer"], meta=True).add_low_rank(b["rank"], 0)
            else:
                m = list(nets.NETS[system](d, b["width"]).parameters())
                m += list(nets.Grounder(d, b["grounder"]).parameters()) if b["grounder"] else []
            assert sum(p.numel() for p in m) == b["params"]


# ---------------------------------------------------------------- rules
def test_same_meaning():
    kw = {"task": "outcome", "total": ("armOf", "cI", "cC")}
    gold = S.TASKS["outcome"]["gold"]
    assert S.same_meaning(gold, ("id", "cI^-1", "polarity^-1", "id", "endpointOf"), **kw)
    assert not S.same_meaning(gold, ("cI^-1", "endpointOf", "polarity^-1", "endpointOf", "id"), **kw)
    assert not S.same_meaning(gold, ("cC^-1", "id", "polarity^-1", "id", "endpointOf"), **kw)
    # every arm of a graph is in its one study, so "of the study" adds nothing
    assert S.same_meaning(S.TASKS["arm"]["gold"], ("armOf^-1", "receives", "id", "id", "receives^-1"), task="arm", total=("armOf",))
    assert not S.same_meaning(S.TASKS["arm"]["gold"], ("armOf^-1", "receives", "id", "id", "receives^-1"), task="arm")


def test_rules_of_one_meaning_never_differ_and_other_rules_do():
    ss = studies(60)
    total = total_relations(ss)
    assert total == ("armOf", "cI", "cC")
    for task in KEEP:
        T_ = R.Table(ss, [s.facts for s in ss], task)
        for i, j in itertools.combinations(range(len(T_.programs)), 2):
            if S.same_meaning(T_.programs[i], T_.programs[j], task=task, total=total):
                assert (T_.X[:, i] == T_.X[:, j]).all(), (T_.programs[i], T_.programs[j])


def test_hard_order_is_fit_then_length_then_breadth():
    class Fake:
        qids = [0, 1]
        programs = [("a", "b", "id", "id", "id"), ("a", "id", "id", "id", "id"), ("b", "id", "id", "id", "id"), ("c",) + ("id",) * 4]
        errors = lambda self: np.array([1, 1, 1, 2])
        breadth = lambda self: np.array([9, 3, 5, 99])
    assert R.hard_order(Fake())["program"][0] == "b"                       # breadth decides between equals only
    off = R.hard_order(Fake(), weakness=False)
    assert off["program"] == Fake.programs[1] and len(off["tied"]) == 2


def test_right_rule_is_picked_on_madeup_studies():
    ss = studies(40)
    for task in KEEP:
        h = R.hard_order(R.Table(ss, [s.facts for s in ss], task))
        assert h["errors"] == 0 and S.same_meaning(h["program"], S.TASKS[task]["gold"], task=task, total=total_relations(ss))


GATE = os.path.join(ROOT, "results_p1b2_gate")


@pytest.mark.parametrize("task", sorted(WORLD_TASKS))
def test_same_rule_as_the_verified_head_on_constructed_graphs(task):
    """Facts given directly: the hard order over the Eq. 12 bank picks the rule that the F3b-trained heads of Gate 1 export
    (seeds 0 to 2, committed weights), and tlt_export gives the same answers for both on held-out graphs."""
    with open(os.path.join(GATE, "data", "split.json")) as f:
        split = json.load(f)
    with open(os.path.join(GATE, "labels_train.json")) as f:
        gold = json.load(f)
    graphs = {}
    for p in sorted(glob.glob(os.path.join(GATE, "data", "graphs", "*.json"))):
        with open(p) as f:
            g = json.load(f)
        g["queries"] = [q for q in g["queries"] if q["task"] == task]
        if g["queries"]:
            graphs[g["graph_id"]] = g
    train = [g for k, g in graphs.items() if split[k] == "train"]
    held = [g for k, g in graphs.items() if split[k] != "train"]
    assert train and held
    world = train[0]["world"]
    q0 = train[0]["queries"][0]
    ents = train[0]["entities"]
    spec = {"a1": ents[q0["a1"]], "a2": ents[q0["a2"]], "answer": q0["answer_type"]}
    one_anchor = all(q["a1"] == q["a2"] for g in train for q in g["queries"])
    with open(os.path.join(GATE, "models", f"{task}_s0.weights.json")) as f:
        ops = json.load(f)["slots"][0]["ops"]
    vocab = {r: t for r, t in SCHEMAS[world].items() if r in ops}

    class G:                                                                # what R.Table needs of a study
        def __init__(self, g):
            self.id, self.types, self.slot, self.g = g["graph_id"], g["entities"], g["entities"], g
            self.questions = [{**q, "answers": gold[self.id][q["qid"]]}
                              for q in g["queries"]]
    ss = [G(g) for g in train]
    old = S.TASKS.get(task)
    S.TASKS[task] = {**spec, "gold": None}
    try:
        tab = R.Table(ss, [{tuple(f): 1 for f in g["facts"]} for g in train], task, type_valid_programs(spec, vocab), ops)
    finally:
        S.TASKS.pop(task) if old is None else S.TASKS.update({task: old})
    pick = R.hard_order(tab)
    assert pick["errors"] == 0
    mine = exporter.export(R.weights_file(pick["program"], ops), held)
    for seed in range(3):
        with open(os.path.join(GATE, "models", f"{task}_s{seed}.weights.json")) as f:
            w = json.load(f)
        w = {"slots": w["slots"]}
        theirs = exporter.export(w, held)
        assert S.same_meaning(tuple(exporter.choose_ops(w)), pick["program"], functional=(), same_anchor=one_anchor)
        assert {k: {q: a["answers"] for q, a in v.items()} for k, v in mine["graphs"].items()} \
            == {k: {q: a["answers"] for q, a in v.items()} for k, v in theirs["graphs"].items()}


def test_f3b_on_madeup_facts_exports_the_same_rule():
    from phase2 import f3b
    ss = studies(12)
    prog, _ = f3b.train(ss, "class", 0, steps=400)
    pick = R.hard_order(R.Table(ss, [s.facts for s in ss], "class"))["program"]
    assert S.same_meaning(prog, pick, task="class", total=total_relations(ss))


# ---------------------------------------------------------------- three-valued facts
@pytest.mark.parametrize("value", [-1, 0, None])
def test_a_false_or_missing_fact_never_fires_a_rule(value):
    """Every rule of every bank, every proof: once a fact of each proof is false, unknown or absent, the answer is gone."""
    s = studies(3)[2]
    for task in KEEP:
        for prog in S.bank(task):
            ans, _ = R.export_answers(prog, [s], [s.facts], task)
            done = 0
            for q in s.questions:
                if q["task"] != task:
                    continue
                for y in ans[q["qid"]]["answers"][:1]:
                    f = dict(s.facts)
                    for _ in range(200):                                    # break one proof after another
                        a = R.export_answers(prog, [s], [f], task)[0][q["qid"]]
                        steps = [(op, x, z) for op, x, z in a["witness"].get(y, []) if op != "id"]
                        if not steps:
                            break
                        op, x, z = steps[-1]
                        key = (op[:-3], z, x) if op.endswith("^-1") else (op, x, z)
                        assert f[key] == 1                                  # only true facts are ever used
                        if value is None:
                            del f[key]
                        else:
                            f[key] = value
                    b = R.export_answers(prog, [s], [f], task)[0][q["qid"]]["answers"]
                    tab = R.Table([s], [f], task, [prog])
                    k = tab.qids.index(q["qid"])
                    at = tab.sizes[:k].sum() + tab.cands[k].index(y)
                    if y in b:                                              # only a rule without any literal may still fire
                        assert S.length(prog) == 0
                    else:
                        assert not tab.X[at, 0]                             # the tensor head agrees with the exporter
                    done += 1
                if done >= 2:
                    break


def test_unlisted_is_unknown_and_bad_files_are_refused():
    rec = madeup.make(1)[0]
    r2 = copy.deepcopy(rec)
    gone = next(f for f in r2["facts"] if f[0] == "receives" and f[3] == "true")
    r2["facts"].remove(gone)
    s = Study(r2)
    assert tuple(gone[:3]) not in s.facts and gone[:3] not in graph(s)["facts"]
    lab, ok = T._pairs([s])
    i = (0, S.PREDICTED.index("receives"), s.slot[gone[1]], s.slot[gone[2]])
    assert lab[i] == 2 and ok[i]
    many = copy.deepcopy(rec)
    many["entities"] += [[f"x{i}", "Endpoint", "x"] for i in range(40)]
    with pytest.raises(DataError, match="at most 32"):
        Study(many)
    two = copy.deepcopy(rec)
    two["facts"].append(gone[:3] + ["false"])
    with pytest.raises(DataError, match="two values"):
        Study(two)


def test_the_prompt_does_not_show_the_roles_or_the_result(cfg, base):
    """Swapping intervention and comparator, or changing a polarity, changes facts but no roster line and no question."""
    s = studies(5)[4]
    t = copy.deepcopy(s)
    swap = {"cI": "cC", "cC": "cI"}
    t.facts = {(swap.get(r, r), a, b): v for (r, a, b), v in s.facts.items() if r != "polarity"}
    assert t.facts != s.facts
    assert prompts.study_part(base.tok, s, "predicted", cfg["limits"]) == prompts.study_part(base.tok, t, "predicted", cfg["limits"])
    for q in s.questions:
        assert prompts.question_parts(base.tok, s, q, 64) == prompts.question_parts(base.tok, t, q, 64)


# ---------------------------------------------------------------- nothing hidden in the write-back
def trained_head(base, system="rule_hard"):
    net = T.new_net(system, base.width, 40, 0, "cpu")
    answer = T.answer_of(base)
    T.train_write_back(os.path.join(os.environ["P2C_TMP"], f"{base.name}-{system}.pt"), system, net, base, answer, 0,
                       {"epochs": 200, "lr": 0.003}, T.Clock())
    return net, answer


@pytest.fixture(autouse=True)
def _tmp(tmp_path_factory, monkeypatch):
    monkeypatch.setenv("P2C_TMP", str(tmp_path_factory.mktemp("p2c")))


@pytest.mark.parametrize("system", ["rule_hard", "output_only", "soft_on"])
def test_answer_depends_on_phi_only(base, system):
    net, answer = trained_head(base, system)
    table = T.write_back_table(system, net, base, answer)
    assert len(table) == 3 and all(r["faithful"] for r in table)
    # the fixed prompt has no text of a study: its state is the same whatever was read before
    assert torch.equal(answer, T.answer_of(base))
    ss = studies(6)
    names = {w.lower() for s in ss for n in s.names.values() for w in n.split()}
    assert not names & set(prompts.ANSWER.lower().replace("?", "").replace(":", "").split())
    # equal Phi, equal score, for candidates of different studies, questions and names
    want, rng = {(r["fired"], r["returned"]): r["score"] for r in table}, np.random.default_rng(0)
    for task in KEEP:
        tab = R.Table(ss, [s.facts for s in ss], task)
        x = tab.X[:, tab.programs.index(R.hard_order(tab)["program"])].astype(float)
        if system == "soft_on":                                              # any mixed score: only the side of 0.5 passes
            x = np.where(x > 0, 0.5 + 0.5 * rng.random(len(x)) + 1e-9, 0.5 * rng.random(len(x)))
        phi = R.phi(x, tab.start, tab.sizes)
        x = (x > 0.5).astype(float)
        assert len(np.unique(phi, axis=0)) <= 3
        z = T.head_scores(system, net, base, answer, torch.tensor(phi, dtype=torch.float32)).tolist()
        fired = np.repeat(np.maximum.reduceat(x, tab.start), tab.sizes[tab.sizes > 0])
        assert all(abs(want[f, r] - v) < 1e-4 for f, r, v in zip(fired, x, z))


def test_write_back_never_sees_a_gold_answer():
    """Its training inputs come from phi_grid(), which has no data argument, and the target is what the rule returned."""
    import inspect
    assert not inspect.signature(T.phi_grid).parameters
    src = inspect.getsource(T.train_write_back)
    assert "gold" not in src.split("# the target")[0] and "answers" not in src
    x, y = T.phi_grid()
    assert T.PHI_CASES == [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)] and y.tolist() == [0.0, 0.0, 1.0]


# ---------------------------------------------------------------- the checks before held-out data
def test_p1c_shortcut_is_caught():
    """P1c exported "matches the first anchor in one place and the second in another". When every outcome has one comparison
    that rule fits training as well as the right one."""
    split = "cI^-1 ; endpointOf ; polarity^-1 ; endpointOf ; id"
    for shortcut, caught in ((None, False), ("split", True)):
        ss = studies(40, shortcut)
        prog = R.hard_order(R.Table(ss, [s.facts for s in ss], "outcome"))["program"]
        x = look("outcome", prog, ss, [s.facts for s in ss], total_relations(ss), 0.01)
        other = [r["rule"] for r in x["fit_as_well"] if not r["same_meaning"]]
        assert (split in other) == caught and bool(other) == caught
        wrong = look("outcome", tuple(split.split(" ; ")), ss, [s.facts for s in ss], total_relations(ss), 0.01)
        assert any(not r["same_meaning"] for r in wrong["fit_as_well"])      # also if the wrong rule was exported


def test_display_rule_is_caught():
    ss = studies(40, "display")
    facts, total = [s.facts for s in ss], total_relations(ss)
    x = look("outcome", ("firstShown^-1", "id", "polarity^-1", "id", "endpointOf"), ss, facts, total, 0.01)
    assert x["uses_display"] and x["changed_by_reordering"] > 0 and x["errors"] == 0 and x["best_display_rule"]["errors"] == 0
    y = look("outcome", S.TASKS["outcome"]["gold"], ss, facts, total, 0.01)
    assert not y["uses_display"] and y["changed_by_reordering"] == 0


# ---------------------------------------------------------------- the whole path
def run(work, data, *args, config=TINY):
    """The command line in its own process, as on the pod."""
    env = {**os.environ, "OMP_NUM_THREADS": "2", "HF_HUB_OFFLINE": "1", "CUDA_VISIBLE_DEVICES": ""}
    r = subprocess.run([sys.executable, "-m", "phase2", *args, "--config", config, "--data", data, "--work", work], cwd=ROOT,
                       env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def small_config(path, **change):
    with open(TINY) as f:
        c = json.load(f)
    c["bases"], c["seeds"] = {"pythia": c["bases"]["pythia"]}, [0]
    c.update(change)
    with open(path, "w") as f:
        json.dump(c, f)
    return str(path)


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    """One base, one seed, trained through the command line; the held-out data still closed."""
    root = tmp_path_factory.mktemp("whole")
    data, work, conf = str(root / "data"), str(root / "work"), small_config(root / "c.json")
    madeup.write(data, 24, 4, distinct=4)
    subprocess.run([sys.executable, os.path.join(ROOT, "phase2", "manifest.py"), data], check=True, capture_output=True)
    for source in ("verified", "predicted"):
        code, out = run(work, data, "time", "--base", "pythia", "--source", source, config=conf)
        assert code == 0, out
        assert run(work, data, "drop-cache", config=conf)[0] == 0
    assert "recomputed total for all 10 runs" in out
    return data, work, conf


def test_heldout_files_stay_closed_until_the_checks_pass(finished, tmp_path):
    data, work, conf = finished
    ev = ("evaluate", "--base", "pythia", "--source", "verified")
    code, out = run(work, data, *ev, config=conf)
    assert code == 3 and "run `check` first" in out
    # any library, any code in the process
    probe = ("import sys, numpy, pathlib; from phase2 import guard; guard.install(); p = sys.argv[1]\n"
             "for f in (open, numpy.memmap, lambda p: pathlib.Path(p).read_text(), lambda p: __import__('gzip').open(p)):\n"
             "    try: f(p)\n"
             "    except guard.HeldoutClosed: continue\n"
             "    sys.exit('opened')")
    p = os.path.join(data, "heldout", "new_family.jsonl")
    with open(p, "a"):                                                       # its makers may write it
        pass
    assert subprocess.run([sys.executable, "-c", probe, p], cwd=ROOT).returncode == 0
    # a stop keeps them closed: one run is missing
    c = load_config(conf)
    moved = T.run_dir(work, "pythia", "dense", "verified", 0)
    os.rename(moved, moved + "-away")
    try:
        code, out = run(work, data, "check", "--base", "pythia", config=conf)
        assert code == 1 and "not finished: dense, verified, seed 0" in out
        assert run(work, data, *ev, config=conf)[0] == 3
    finally:
        os.rename(moved + "-away", moved)
    # a pass for other files or another config opens nothing
    code, out = run(work, data, "check", "--base", "pythia", config=conf)
    assert code == 0, out
    code, out = run(work, data, *ev, config=small_config(tmp_path / "other.json", fact_cut=0.5))
    assert code == 3 and "config changed" in out
    rules = os.path.join(T.run_dir(work, "pythia", "rule_hard", "verified", 0), "rules.json")
    with open(rules) as f:
        old = f.read()
    try:
        with open(rules, "w") as f:
            f.write(old + " ")
        code, out = run(work, data, *ev, config=conf)
        assert code == 3 and "changed after the checks" in out
    finally:
        with open(rules, "w") as f:
            f.write(old)
    assert not os.path.exists(guard.mark_path(work, "pythia")) and c["sha"]


def test_evaluation_replay_and_pass_mark(finished):
    data, work, conf = finished
    assert run(work, data, "check", "--base", "pythia", config=conf)[0] == 0
    for source in ("verified", "predicted"):
        code, out = run(work, data, "evaluate", "--base", "pythia", "--source", source, config=conf)
        assert code == 0, out
        run(work, data, "drop-cache", config=conf)
    import gzip
    for system, source in T.SYSTEMS:
        name = os.path.join(work, "eval", "pythia", f"{system}-{source}-s0")
        with open(name + ".jsonl") as f:
            rows = [json.loads(x) for x in f]
        assert {r["panel"] for r in rows} == set(madeup.PANELS)
        if system in T.RULE_SYSTEMS:
            with gzip.open(name + ".export.json.gz", "rt") as f:
                record = json.load(f)
            r = replay(record, rows)
            assert r["questions"] == len(rows) and not r["not_reproduced"]
            record["graphs"][0]["facts"] = []                                # the facts do matter to the replay
            assert replay(record, rows)["not_reproduced"]
            if source == "verified":
                assert all(r["answer"] == r["gold"] == r["export"] for r in rows)
    code, out = run(work, data, "passmark", config=conf)
    assert "A pass says nothing about weakness" in out and "Gate 2: " in out and "pythia: " in out
    assert "pass  1 verified facts: exported rule exact" in out
    # nothing may be trained or checked after held-out data was read
    for cmd in (("check",), ("run", "--source", "verified"), ("time", "--source", "verified")):
        code, out = run(work, data, *cmd, "--base", "pythia", config=conf)
        assert code == 3 and "already opened" in out


def test_shortcut_stops_the_command(tmp_path, cfg):
    data, work, conf = str(tmp_path / "data"), str(tmp_path / "work"), small_config(tmp_path / "c.json", tasks=["outcome"])
    madeup.write(data, 24, 2, shortcut="split")
    subprocess.run([sys.executable, os.path.join(ROOT, "phase2", "manifest.py"), data], check=True, capture_output=True)
    c = load_config(conf)
    b = Base("pythia", c["bases"]["pythia"], c["layer"])
    bud = nets.budget(b.spec, c["layer"], c["rank"])
    os.makedirs(work)
    T.train_run(work, b, "rule_hard", "verified", 0, load_train(data, c["tasks"]), c, None, bud, T.Clock())
    d = T.run_dir(work, "pythia", "rule_hard", "verified", 0)
    assert not any("write-back" in s for s in check(work, "pythia", data, c)["stops"])
    with open(d + "/rules.json") as f:
        info = json.load(f)
    info["write_back"][0]["faithful"] = False
    T.write_json(d + "/rules.json", info)
    g = check(work, "pythia", data, c)
    assert any("does not repeat what the rule returned" in s for s in g["stops"])
    assert g["status"] == "stop" and any(s.startswith("1: outcome") and "polarity^-1 ; endpointOf ; id" in s for s in g["stops"])
    assert run(work, data, "evaluate", "--base", "pythia", "--source", "verified", config=conf)[0] == 3


@pytest.mark.parametrize("system,source", [("rule_hard", "predicted"), ("dense", "predicted"), ("ordinary", "verified")])
def test_a_stopped_run_resumes_to_the_same_result(system, source, cfg, tmp_path):
    ss = studies(10)
    c = copy.deepcopy(cfg)
    c["ordinary"]["epochs"], c["dense"]["epochs"] = 2, 2
    b = Base("pythia", c["bases"]["pythia"], c["layer"])
    bud = nets.budget(b.spec, c["layer"], c["rank"])
    again = lambda: Base("pythia", c["bases"]["pythia"], c["layer"])
    cached = C.build(b, ss, source, "train", str(tmp_path / "c"), c)

    class Stop(T.Clock):
        left = 10 ** 9

        def check(self):
            self.left -= 1
            if self.left < 0:
                raise T.Stopped("test")
    whole = Stop()
    d1 = T.train_run(str(tmp_path / "a"), b, system, source, 0, ss, c, cached, bud, whole, again)
    steps = 10 ** 9 - whole.left
    stops = 0
    while True:
        clock = Stop()
        clock.left = steps * 6 // 10                                     # more than one pass, less than all
        try:
            d2 = T.train_run(str(tmp_path / "b"), b, system, source, 0, ss, c, cached, bud, clock, again)
            break
        except T.Stopped:
            stops += 1
            assert stops < 20
    assert stops >= 1
    one, two = (torch.load(f"{d}/net.pt", weights_only=True)["params"] for d in (d1, d2))
    assert all(torch.equal(x, y) for x, y in zip(one, two))


def test_time_limit_and_total(tmp_path, cfg):
    data, work = str(tmp_path / "data"), str(tmp_path / "work")
    madeup.write(data, 8, 2)
    conf = small_config(tmp_path / "c.json", limit_gpu_hours={"timing": 1e-6, "total": 5})
    code, out = run(work, data, "time", "--base", "pythia", "--source", "verified", config=conf)
    assert code == 3 and "above the limit" in out
    code, out = run(work, data, "run", "--base", "pythia", "--source", "verified", config=conf)
    assert code == 3 and "no recomputed total" in out
    # ten kinds of 360 s and 36 s of answering per 100 questions, 10 seeds, two bases
    c = {**cfg, "seeds": list(range(10)), "expected": {"heldout_questions": 1000, "train_questions": 1000, "studies": 1}}
    t = {"kinds": {f"pythia:{src}:{sy}": {"train_s": 360, "answer_s": 36, "answered": 100} for sy, src in T.SYSTEMS},
         "cache_s": {"pythia:verified": 1800}}
    total, per = timing.total_hours(t, c)
    assert per == {"pythia": pytest.approx(10 * 10 * 720 / 3600 + 1)} and total == pytest.approx(2 * 21)
    T.write_json(timing.timing_path(work), {**t, "spent_s": 0, "config_sha": c["sha"], "total_hours": total})
    with pytest.raises(T.Stopped, match="above the limit"):
        timing.allow_runs(work, {**c, "limit_gpu_hours": {"total": 41}})
    timing.allow_runs(work, {**c, "limit_gpu_hours": {"total": 43}})


def test_a_timing_limit_stop_continues_after_raising_the_limit(tmp_path):
    """Review 1, finding 1: the GPU-hour limits are out of the config checksum, so a stop at the timing limit is
    continued by raising the limit, and runs finished before the change stay valid."""
    data, work = str(tmp_path / "data"), str(tmp_path / "work")
    madeup.write(data, 8, 2)
    low = small_config(tmp_path / "low.json", limit_gpu_hours={"timing": 1e-6, "total": 5})
    high = small_config(tmp_path / "high.json", limit_gpu_hours={"timing": 1000, "total": 5})
    assert load_config(low)["sha"] == load_config(high)["sha"]
    assert load_config(low)["sha"] != load_config(small_config(tmp_path / "other.json", rank=3))["sha"]
    for _ in range(2):  # the stop repeats while the limit stays where it is
        code, out = run(work, data, "time", "--base", "pythia", "--source", "verified", config=low)
        assert code == 3 and "above the limit" in out
    code, out = run(work, data, "time", "--base", "pythia", "--source", "verified", config=high)
    assert code == 0, out
    assert run(work, data, "drop-cache", config=high)[0] == 0  # as in the runbook's step 2
    code, out = run(work, data, "time", "--base", "pythia", "--source", "predicted", config=low)
    assert code == 3 and "above the limit" in out  # cumulative: the verified hours count against the limit
    code, out = run(work, data, "time", "--base", "pythia", "--source", "predicted", config=high)
    assert code == 0, out
    assert run(work, data, "drop-cache", config=high)[0] == 0
    code, out = run(work, data, "run", "--base", "pythia", "--source", "verified", config=high)
    assert code == 0 and "time again" not in out, out
    code, out = run(work, data, "check", "--base", "pythia", config=high)
    assert "another config" not in out, out


def test_one_cache_at_a_time_and_under_the_cap(cfg, tmp_path):
    ss, w = studies(3), str(tmp_path)
    b, other = (Base(n, cfg["bases"][n], cfg["layer"]) for n in ("pythia", "biogpt"))
    with pytest.raises(C.CacheRefused, match="cap"):
        C.build(b, ss, "verified", "train", w, {**cfg, "disk_cap_gb": 1e-5})
    c = C.build(b, ss, "verified", "train", w, cfg)
    width = b.width
    assert c.ix["bytes"] >= (len(c.study) + len(c.question)) * width * 2
    for args in ((other, ss, "verified"), (b, ss, "predicted")):
        with pytest.raises(C.CacheRefused, match="another cache"):
            C.build(*args, "train", w, cfg)
    C.drop(w)
    C.build(other, ss, "verified", "train", w, cfg)


def test_cached_states_are_those_of_the_whole_prompt(cfg, base, tmp_path):
    ss = studies(3)
    c = C.build(base, ss, "predicted", "train", str(tmp_path), cfg)
    h, r, k = c.batch([0, 7])
    for row, p in enumerate([0, 7]):
        qid, si, at = c.ix["questions"][p]
        s = ss[si]
        q = next(q for q in s.questions if q["qid"] == qid)
        ids = prompts.study_part(base.tok, s, "predicted", cfg["limits"])[0]
        part = next(x for x in prompts.question_parts(base.tok, s, q, cfg["limits"]["question"]) if [list(a) for a in x[1]] == at)
        whole = base.states(torch.tensor([ids + part[0]]))[0]
        assert torch.allclose(h[row, :len(whole)], whole, rtol=2e-3, atol=5e-3)  # 16-bit rounding
        assert [int(x) for x, y in zip(k, r) if y == row] == [len(ids) + a[1] for a in at]


def test_no_family_is_read_by_a_grounder_that_saw_it():
    f = [T.fold(f"train-f{i}", 5) for i in range(500)]
    assert set(f) == set(range(5)) and min(f.count(k) for k in range(5)) > 60
    ss = studies(24)
    by = {}
    for s in ss:
        by.setdefault(s.family, set()).add(T.fold(s.family, 2))
    assert all(len(v) == 1 for v in by.values()) and len(by) < len(ss)


def test_gate2_soft_head_is_used_unchanged():
    ss = studies(20)
    tab = R.Table(ss, [s.facts for s in ss], "outcome")
    on, off = R.soft_weights(tab, True, 0.1), R.soft_weights(tab, False, 0.1)
    assert abs(on.sum() - 1) < 1e-9 and (on > 0).all()
    gold = lambda q: sum(w for w, p in zip(q, tab.programs) if S.same_meaning(p, S.TASKS["outcome"]["gold"], task="outcome"))
    assert gold(on) > 0.5 and gold(off) > 0.5 and not np.allclose(on, off)
    for n in ("heads", "bank", "facts", "count"):
        assert n not in sys.modules or "gate2" not in str(getattr(sys.modules[n], "__file__", ""))


def test_held_out_folder_is_named_in_the_guard_only():
    """No other module of phase2 spells the folder (madeup.py writes it, manifest.py is run by the makers of the files)."""
    for p in glob.glob(os.path.join(ROOT, "phase2", "*.py")):
        if os.path.basename(p) in ("guard.py", "madeup.py", "manifest.py"):
            continue
        with open(p) as f:
            tree = ast.parse(f.read())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "join"]
        for call in calls:
            assert not any(isinstance(a, ast.Constant) and a.value == "heldout" for a in call.args), p


def test_pass_mark_on_planted_rows(tmp_path):
    """Known answers: everything right passes; one inexact question, another rule or a 5-point gap fails the right line."""
    from phase2 import passmark
    gold = {t: S.TASKS[t]["gold"] for t in KEEP}
    c = {"seeds": [0, 1], "tasks": list(KEEP), "bases": {"b": {}}}

    def plant(name, wrong=0, rule=gold, behind=0):
        work = str(tmp_path / name)
        os.makedirs(os.path.join(work, "eval", "b"))
        T.write_json(os.path.join(work, "gate-b.json"), {"status": "pass", "total_relations": ["armOf", "cI", "cC"]})
        for system, source in T.SYSTEMS:
            for seed in c["seeds"]:
                d = T.run_dir(work, "b", system, source, seed)
                os.makedirs(d)
                pick = rule if source == "predicted" else gold
                T.write_json(d + "/rules.json", {"rules": {t: {"program": pick[t], "weakness_off_same": True} for t in KEEP}})
                with open(os.path.join(work, "eval", "b", os.path.basename(d) + ".jsonl"), "w") as f:
                    for i in range(200):
                        bad = (system == "rule_hard" and source == "verified" and seed == 1 and i < wrong) \
                            or (system == "rule_hard" and source == "predicted" and i < behind)
                        a = [] if bad else ["y"]
                        f.write(json.dumps({"qid": i, "family": f"f{i // 2}", "panel": "new_family", "gold": ["y"], "answer": a,
                                            "export": a, "mixed": {"y": 0.9}}) + "\n")
        marks = passmark.judge(work, "b", c)
        text, passed = passmark.report(work, c)
        assert passmark.NOTE in text and passed["b"] == all(ok for _, ok, _ in marks)
        return [ok for _, ok, _ in marks]
    assert plant("right") == [True] * 5
    assert plant("inexact", wrong=1) == [False, True, False, True, True]
    assert plant("rule", rule={**gold, "outcome": ("cC^-1", "id", "polarity^-1", "id", "endpointOf")}) == [True, True, False, True, True]
    assert plant("behind", behind=10) == [True, True, True, False, True]
    m, lo, hi = passmark.interval([0.0] * 50 + [1.0] * 50, [i // 10 for i in range(100)])
    assert m == 0.5 and 0.1 <= lo < 0.3 and 0.7 < hi <= 0.9


def test_plan_prints_disk_and_memory(capsys):
    assert main(["plan"]) == 0
    out = capsys.readouterr().out
    assert out.count("disk, train") == 2 and "total 13.8 GB" in out


assert random and WORLD_TASKS
