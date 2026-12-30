"""One training run: <work>/runs/<base>/<system>-<source>-s<seed>/. Stages are saved as they finish; a stopped run resumes.

Only training studies are read. No stage looks at a held-out file (guard.py), and no choice is made here: every setting is
in the config, training lasts a fixed number of passes, and the last step is kept.
"""
import hashlib
import json
import os
import time

import numpy as np
import torch
from torch.nn import functional as nnf

from phase2 import guard, rulehead as R
from phase2.data import tasks_of
from phase2.nets import DENSE_IN, NETS, Grounder
from phase2.schema import MAX_SLOTS, PREDICTED, RELATIONS, TASKS, TYPES, VOCAB, bank

SYSTEMS = [("rule_hard", "verified"), ("rule_hard", "predicted"), ("dense", "verified"), ("dense", "predicted"),
           ("output_only", "verified"), ("output_only", "predicted"), ("ordinary", "verified"), ("ordinary", "predicted"),
           ("soft_off", "predicted"), ("soft_on", "predicted")]
RULE_SYSTEMS = ("rule_hard", "output_only", "soft_off", "soft_on")
FOLD_KEY = "tlt-p2c-oof-2026-12-30|"


class Stopped(RuntimeError):
    """The time limit was reached. What is finished is saved."""


class Clock:
    """Seconds spent, kept across stops. check() stops the run above the limit."""

    def __init__(self, limit_s=None, spent=0.0):
        self.limit, self.spent, self.t0 = limit_s, spent, time.monotonic()

    def total(self):
        return self.spent + time.monotonic() - self.t0

    def check(self):
        if self.limit is not None and self.total() > self.limit:
            raise Stopped(f"stopped: {self.total() / 3600:.3f} hours is above the limit of {self.limit / 3600:.3f}")


def write_json(path, obj):
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f, sort_keys=True)
    os.replace(path + ".tmp", path)


def save(path, obj):
    torch.save(obj, path + ".tmp")
    os.replace(path + ".tmp", path)


def run_dir(work, base, system, source, seed):
    return os.path.join(work, "runs", base, f"{system}-{source}-s{seed}")


def fold(family, n):
    return int(hashlib.sha256((FOLD_KEY + family).encode()).hexdigest(), 16) % n


def fit(path, params, loss_of, n, opt, seed, clock):
    """Adam for opt["epochs"] passes over n items. Saved after every pass (or save_every passes); the order of items depends on (seed, pass) only."""
    adam = torch.optim.Adam(params, lr=opt["lr"])
    start = 0
    if os.path.exists(path):
        st = torch.load(path, weights_only=True)
        start = st["epoch"]
        with torch.no_grad():
            for p, v in zip(params, st["params"]):
                p.copy_(v)
        adam.load_state_dict(st["adam"])
    for ep in range(start, opt["epochs"]):
        clock.check()
        order = torch.randperm(n, generator=torch.Generator().manual_seed(seed * 100003 + ep))
        for i in range(0, n, opt["batch"]):
            adam.zero_grad()
            loss_of(order[i:i + opt["batch"]]).backward()
            adam.step()
            clock.check()
        if (ep + 1) % opt.get("save_every", 1) and ep + 1 < opt["epochs"]:
            continue
        save(path, {"epoch": ep + 1, "params": [p.detach().cpu() for p in params], "adam": adam.state_dict()})


# ---------------------------------------------------------------- grounder
def _pairs(studies):
    """Relation labels (0 true, 1 false, 2 unknown) and which slot pairs have the right types."""
    lab = torch.full((len(studies), len(PREDICTED), MAX_SLOTS, MAX_SLOTS), 2)
    ok = torch.zeros_like(lab, dtype=torch.bool)
    for k, s in enumerate(studies):
        for r, rel in enumerate(PREDICTED):
            for a, b in s.pairs(rel):
                ok[k, r, s.slot[a], s.slot[b]] = True
        for (rel, a, b), v in s.facts.items():
            if rel in PREDICTED and v:
                lab[k, PREDICTED.index(rel), s.slot[a], s.slot[b]] = 0 if v == 1 else 1
    return lab, ok


def train_grounder(path, slots, studies, keep, p, seed, opt, clock, device):
    with torch.random.fork_rng():
        torch.manual_seed(seed)
        g = Grounder(slots.shape[-1], p).to(device)
    lab, ok = _pairs(studies)
    keep = torch.tensor(keep)

    def loss_of(ix):
        ix = keep[ix]
        y, m = lab[ix].to(device), ok[ix].to(device)
        per = [nnf.cross_entropy(z, y[:, r][m[:, r]]) for r, z in enumerate(g(slots[ix].to(device), m)) if len(z)]
        return torch.stack(per).mean()                       # every relation counts the same
    fit(path, list(g.parameters()), loss_of, len(keep), opt, seed, clock)
    return g


@torch.no_grad()
def probabilities(g, slots, studies, device, bs=64):
    """[study, relation, 32, 32, 3]; zero where the types don't fit."""
    _, ok = _pairs(studies)
    out = torch.zeros(*ok.shape, 3)
    for i in range(0, len(slots), bs):
        m = ok[i:i + bs]
        for r, z in enumerate(g(slots[i:i + bs].to(device), m.to(device))):
            out[i:i + bs, r][m[:, r]] = z.softmax(-1).cpu()
    return out


def to_facts(studies, prob, cut):
    """Facts a head reads: true or false at `cut` or more, otherwise unknown."""
    out = []
    for s, P in zip(studies, prob):
        v = {}
        for r, rel in enumerate(PREDICTED):
            for a, b in s.pairs(rel):
                t, f, _ = P[r, s.slot[a], s.slot[b]].tolist()
                v[rel, a, b] = 1 if t >= cut else -1 if f >= cut else 0
        out.append(s.with_predicted(v))
    return out


def ground_training(d, studies, slots, p, seed, cfg, clock, device):
    """Out-of-fold probabilities for the training studies (no family is read by a grounder that saw it), and one grounder
    trained on all of them for held-out studies."""
    n, prob = cfg["folds"], torch.zeros(len(studies), len(PREDICTED), MAX_SLOTS, MAX_SLOTS, 3)
    of = [fold(s.family, n) for s in studies]
    for k in range(n):
        inside, rest = [i for i, f in enumerate(of) if f == k], [i for i, f in enumerate(of) if f != k]
        if inside:
            g = train_grounder(f"{d}/grounder{k}.pt", slots, studies, rest, p, seed, cfg["grounder"], clock, device)
            prob[inside] = probabilities(g, slots[inside], [studies[i] for i in inside], device)
    train_grounder(f"{d}/grounder.pt", slots, studies, list(range(len(studies))), p, seed, cfg["grounder"], clock, device)
    return prob


def load_grounder(d, width, p, device):
    g = Grounder(width, p)
    with torch.no_grad():
        for q, v in zip(g.parameters(), torch.load(f"{d}/grounder.pt", weights_only=True)["params"]):
            q.copy_(v)
    return g.to(device)


# ---------------------------------------------------------------- the fixed answer prompt
def through_upper(base, answer, delta, bs=512):
    """Add an update to the last state of the fixed prompt, run the frozen upper layers, read yes minus no.
    This function and the output-only adapter are the only ways from a head to an answer."""
    out, scale = [], answer.pow(2).mean().sqrt()
    for i in range(0, len(delta), bs):
        x = delta[i:i + bs]
        h = answer.expand(len(x), -1, -1).clone()
        h[:, -1] = h[:, -1] + scale * x
        out.append(base.score(h, torch.arange(len(x)), torch.full((len(x),), h.shape[1] - 1)))
    return torch.cat(out)


def head_scores(system, net, base, answer, x):
    if system == "output_only":
        return through_upper(base, answer, torch.zeros(1, answer.shape[-1], device=answer.device)) + net(x)
    return through_upper(base, answer, net(x))


PHI_CASES = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]            # (the rule fired, the candidate was returned): there is no other


def phi_grid():
    """Every Phi a head can produce, and what the rule says there."""
    sq = lambda v: 1 / (1 + np.exp(-R.BETA * (v - R.KAPPA)))
    return (torch.tensor([[sq(f), sq(y)] for f, y in PHI_CASES], dtype=torch.float32),
            torch.tensor([y for _, y in PHI_CASES], dtype=torch.float32))


def train_write_back(path, system, net, base, answer, seed, opt, clock):
    x, y = (v.to(answer.device) for v in phi_grid())
    # the target is what the rule returned, never the gold answer
    fit(path, list(net.parameters()),
        lambda ix: nnf.binary_cross_entropy_with_logits(head_scores(system, net, base, answer, x[ix]), y[ix]),
        len(x), {**opt, "batch": len(x)}, seed, clock)


# ---------------------------------------------------------------- dense control
class DenseInputs:
    """What the dense head sees for a question and candidate. Verified facts are one-hot; predicted ones are the grounder's
    probabilities, which is more than the rule head gets."""

    def __init__(self, studies, prob):
        n = len(VOCAB)
        self.P = torch.zeros(len(studies), n, MAX_SLOTS, MAX_SLOTS, 3)
        self.type, self.mask, self.rows = torch.zeros(len(studies), MAX_SLOTS, len(TYPES)), torch.zeros(len(studies), MAX_SLOTS), []
        for k, s in enumerate(studies):
            for i, (e, t, _) in enumerate(s.entities):
                self.type[k, i, TYPES.index(t)] = 1
                self.mask[k, i] = 1
            for rel in RELATIONS:
                r, given = VOCAB.index(rel), prob is None or rel not in PREDICTED
                for a, b in s.pairs(rel):
                    i, j = s.slot[a], s.slot[b]
                    if given:
                        self.P[k, r, i, j, {1: 0, -1: 1, 0: 2}[s.facts.get((rel, a, b), 0)]] = 1
                    else:
                        self.P[k, r, i, j] = prob[k, PREDICTED.index(rel), i, j]
            for q in s.questions:
                self.rows += [(k, list(TASKS).index(q["task"]), s.slot[q["a1"]], s.slot[q["a2"]], s.slot[c],
                               float(c in q["answers"]), q["qid"], c) for c in s.candidates(q)]
        self.ix = torch.tensor([r[:5] for r in self.rows])
        self.y = torch.tensor([r[5] for r in self.rows])

    def batch(self, ix):
        k, task, a1, a2, c = self.ix[ix].t()
        n, B = torch.arange(MAX_SLOTS), len(k)
        P = self.P[k]
        b = torch.arange(B)
        f = [x.permute(0, 2, 1, 3).reshape(B, MAX_SLOTS, -1) if x.shape[1] == len(VOCAB) else x
             for t in (a1, a2, c) for x in (P[b, :, t], P[b, :, :, t])]
        marks = torch.stack([(n[None] == t[:, None]).float() for t in (a1, a2, c)], -1)
        q = torch.nn.functional.one_hot(task, len(TASKS)).float()[:, None].expand(-1, MAX_SLOTS, -1)
        x = torch.cat(f + [self.type[k], marks, q], -1)
        assert x.shape[-1] == DENSE_IN
        return x, self.mask[k]


# ---------------------------------------------------------------- one run
def rule_scores(system, choice, table):
    """Support score of every (question, candidate) row."""
    if system in ("rule_hard", "output_only"):
        return table.X[:, table.programs.index(tuple(choice["program"]))].astype(float)
    return table.X.astype(float) @ np.array(choice["weights"])


def choose(system, studies, facts, cfg):
    out = {}
    for t in tasks_of(studies):
        T = R.Table(studies, facts, t)
        h = R.hard_order(T, weakness=True)
        h["weakness_off_same"] = R.hard_order(T, weakness=False)["program"] == h["program"]
        if system in ("soft_off", "soft_on"):
            q = R.soft_weights(T, system == "soft_on", cfg["soft"]["tau"], cfg["soft"]["loss"])
            h = {"weights": q.tolist(), "program": T.programs[int(q.argmax())], "hard_program": h["program"],
                 "bank": T.programs}
        out[t] = h
    return out


def reread(d, base, studies, cache, B, cfg, rules, dev):
    """Share of training questions whose answer changes when the roster is read in reverse order (reported, no stop)."""
    n = len(cache.reversed)
    g = load_grounder(d, base.width, B["grounder"], dev)
    facts = [to_facts(studies[:n], probabilities(g, x, studies[:n], dev), cfg["fact_cut"])
             for x in (cache.slots()[:n], torch.from_numpy(cache.reversed).float())]
    changed = asked = 0
    for t in tasks_of(studies[:n]):
        a, b = (R.export_answers(rules[t]["program"], studies[:n], f, t)[0] for f in facts)
        asked += len(a)
        changed += sum(a[q]["answers"] != b[q]["answers"] for q in a)
    return {"questions": asked, "changed": changed}


def new_net(system, width, w, seed, device):
    with torch.random.fork_rng():
        torch.manual_seed(seed)
        return NETS[system](width, w).to(device)


def train_run(work, base, system, source, seed, studies, cfg, cache, bud, clock, reload_base=None):
    """Trains one run or finishes a stopped one. Returns its folder."""
    guard.refuse_after_heldout(work, base.name)
    d = run_dir(work, base.name, system, source, seed)
    if os.path.exists(f"{d}/done.json"):
        return d
    os.makedirs(d, exist_ok=True)
    spent = json.load(open(f"{d}/time.json")) if os.path.exists(f"{d}/time.json") else 0.0
    own = Clock(spent=spent)
    B, dev = bud[system, source], base.device
    info = {}
    try:
        if system == "ordinary":
            model = reload_base()
            params = model.add_low_rank(B["rank"], seed)
            count = sum(p.numel() for p in params)
            fit(f"{d}/net.pt", params, ordinary_loss(model, cache, studies), len(cache.ix["questions"]), cfg["ordinary"], seed, clock)
        else:
            count, prob, facts = 0, None, [s.facts for s in studies]
            if source == "predicted":
                prob = ground_training(d, studies, cache.slots(), B["grounder"], seed, cfg, clock, dev)
                facts = to_facts(studies, prob, cfg["fact_cut"])
                np.savez_compressed(f"{d}/facts_train.npz", v=pack(studies, facts))
                count += Grounder.count(base.width, B["grounder"])
            net = new_net(system, base.width, B["width"], seed, dev)
            count += sum(p.numel() for p in net.parameters())
            answer = answer_of(base)
            if system == "dense":
                X = DenseInputs(studies, prob)
                fit(f"{d}/net.pt", list(net.parameters()), dense_loss(net, base, answer, X), len(X.rows), cfg["dense"], seed, clock)
            else:
                info["rules"] = choose(system, studies, facts, cfg)
                train_write_back(f"{d}/net.pt", system, net, base, answer, seed, cfg["write_back"], clock)
                if system == "rule_hard" and source == "predicted":
                    info["reordered_roster"] = reread(d, base, studies, cache, B, cfg, info["rules"], dev)
                info["write_back"] = write_back_table(system, net, base, answer)
        if count != B["params"]:
            raise ValueError(f"{d}: {count} trainable parameters, planned {B['params']}")
    finally:
        write_json(f"{d}/time.json", own.total())
    write_json(f"{d}/rules.json", info)
    files = sorted(f for f in os.listdir(d) if f.endswith((".pt", ".npz", "rules.json")))
    write_json(f"{d}/done.json", {"system": system, "source": source, "seed": seed, "params": count, "seconds": own.total(),
                                  "config_sha": cfg["sha"], "files": {f: guard.sha_file(f"{d}/{f}") for f in files}})
    return d


def answer_of(base):
    from phase2.cache import answer_state
    return answer_state(base)


@torch.no_grad()
def write_back_table(system, net, base, answer):
    """The whole map from Phi to the score, exported with the rule. It has three rows."""
    x, y = phi_grid()
    z = head_scores(system, net, base, answer, x.to(answer.device)).cpu().tolist()
    return [{"fired": f, "returned": r, "score": s, "faithful": (s > 0) == (t > 0)} for (f, r), s, t in zip(PHI_CASES, z, y.tolist())]


def dense_loss(net, base, answer, X):
    dev = answer.device

    def loss_of(ix):
        x, m = X.batch(ix)
        return nnf.binary_cross_entropy_with_logits(through_upper(base, answer, net(x.to(dev), m.to(dev))), X.y[ix].to(dev))
    return loss_of


def ordinary_loss(model, cache, studies):
    gold = {q["qid"]: set(q["answers"]) for s in studies for q in s.questions}

    def loss_of(ix):
        h, r, c = cache.batch(ix.tolist())
        y = torch.tensor([float(e in gold[cache.ix["questions"][p][0]]) for p in ix.tolist()
                          for e, _ in cache.ix["questions"][p][2]], device=model.device)
        return nnf.binary_cross_entropy_with_logits(model.score(h.to(model.device), r, c), y)
    return loss_of


def pack(studies, facts):
    v = np.full((len(studies), len(VOCAB), MAX_SLOTS, MAX_SLOTS), 0, np.int8)
    for k, (s, f) in enumerate(zip(studies, facts)):
        for (r, a, b), x in f.items():
            v[k, VOCAB.index(r), s.slot[a], s.slot[b]] = x
    return v


def unpack(studies, v):
    out = []
    for s, x in zip(studies, v):
        ids = [e for e, _, _ in s.entities]
        out.append({(VOCAB[r], ids[i], ids[j]): int(x[r, i, j]) for r, i, j in zip(*np.nonzero(x))})
    return out


assert set(NETS) | {"ordinary"} == {s for s, _ in SYSTEMS} and len(bank("outcome")) > 1
