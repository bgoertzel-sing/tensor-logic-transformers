"""The Eq. 12 head of tlt.head, computed on sparse relations, and F3b training (P1c).

The panels of the bibliography test have hundreds of entities and 25 steps per slot, so the dense tensors of
tlt.head.Batch ([graphs, steps, n, n], float64) would take several GB. This module computes the same function:

  M_k = sum_t softmax(theta_k)_t R(t)          x M_k = sum_t w_kt (x R(t))
  x1 = e_a1 M1 M2,  x2 = e_a2 M3 M4,  score = (x1 * x2) M5

with each R(t) stored as an edge list (forward step r: s -> o for every fact (r, s, o); inverse r^-1: o -> s;
identity: x itself). The step library is tlt.head.library (forward, inverse, identity of the sorted training
vocabulary), the loss is tlt.head's (per-candidate BCE on sigmoid(8 (s - 0.5)), mean over every (question,
candidate) pair of the batch), float64. tests/test_bib_head.py checks scores, loss and a short training run against
tlt.head.scores / tlt.train_p1b2.train_start on dense batches.

F3b (PROTOCOL_AMENDMENTS.md; candidates_p1b2 C6): recipe R3 = slot logits N(0, 1) from the start seed plus 2.5 on the
identity step of every slot; plain BCE; Adam lr 0.05; policy B32x4 = 32 starts (seeds 4000 + 100 s + i) trained 100
steps, the 4 with the lowest plain BCE at step 100 continue the same run to step 2,000, the lowest final plain BCE is
kept. The 32 starts run side by side as one stacked parameter: Adam is elementwise and the summed loss gives each start
its own gradient, so this is the same computation as 32 separate runs (up to float rounding).
"""
import torch

from tlt import head as H
from candidates_p1b2 import CANDIDATES, POLICIES, RECIPES, gate_inits
from tlt.train_p1b2 import PROBE_STEP

STEPS = H.STEPS
LR = H.LR


class SBatch:
    """Sparse batch of graphs for one task. Node index: graphs concatenated. Column j of a graph = its j-th query."""

    def __init__(self, graphs, ops, task, labels=None):
        self.ops = ops
        self.id_ix = ops.index("id")
        pos = {op: t for t, op in enumerate(ops)}
        src, dst, opi = [], [], []
        self.index, self.offset = [], []
        qg, qpos, a1, a2, qids = [], [], [], [], []
        cand_e, y_e = [], []
        off = 0
        qmax = 0
        per = []
        for gi, g in enumerate(graphs):
            ids = sorted(g["entities"])
            ix = {e: off + i for i, e in enumerate(ids)}
            self.index.append(ids)
            self.offset.append(off)
            seen = set()
            for r, s, o in g["facts"]:
                if r in pos and (r, s, o) not in seen:
                    seen.add((r, s, o))
                    src.append(ix[s]); dst.append(ix[o]); opi.append(pos[r])
                    src.append(ix[o]); dst.append(ix[s]); opi.append(pos[r + "^-1"])
            j = 0
            for q in g["queries"]:
                if q["task"] != task:
                    continue
                qg.append(gi); qpos.append(j); a1.append(ix[q["a1"]]); a2.append(ix[q["a2"]]); qids.append(q["qid"])
                for e in ids:
                    if g["entities"][e] == q["answer_type"]:
                        cand_e.append((ix[e], j))
                if labels is not None:
                    for e in labels[q["qid"]]:
                        y_e.append((ix[e], j))
                j += 1
            qmax = max(qmax, j)
            per.append(j)
            off += len(ids)
        self.N, self.Q = off, max(qmax, 1)
        self.src, self.dst, self.opi = torch.tensor(src, dtype=torch.long), torch.tensor(dst, dtype=torch.long), torch.tensor(opi, dtype=torch.long)
        self.qg, self.qpos = torch.tensor(qg, dtype=torch.long), torch.tensor(qpos, dtype=torch.long)
        self.a1, self.a2, self.qids = torch.tensor(a1, dtype=torch.long), torch.tensor(a2, dtype=torch.long), qids
        self.cand = torch.zeros(self.N, self.Q, dtype=torch.float64)
        for n, j in cand_e:
            self.cand[n, j] = 1.0
        self.y = torch.zeros(self.N, self.Q, dtype=torch.float64)
        for n, j in y_e:
            self.y[n, j] = 1.0
        self.ncand = float(self.cand.sum())
        self.graph_of_node = torch.repeat_interleave(torch.arange(len(graphs)), torch.tensor([len(i) for i in self.index]))

    def start(self, anchors):
        X = torch.zeros(self.N, self.Q, dtype=torch.float64)
        X[anchors, self.qpos] = 1.0
        return X


def _apply(Wk, X, b):
    """X [N, Q, S] (S starts side by side), Wk [S, T] -> X M_k."""
    vals = Wk[:, b.opi].t()                                  # [E, S]
    Y = X * Wk[:, b.id_ix][None, None, :]
    return Y.index_add(0, b.dst, vals[:, None, :] * X[b.src])


def scores_multi(theta, b):
    """theta [S, 5, T] -> scores [N, Q, S]."""
    W = torch.softmax(theta, dim=2)
    S = theta.shape[0]
    X1 = b.start(b.a1)[:, :, None].expand(-1, -1, S)
    X2 = b.start(b.a2)[:, :, None].expand(-1, -1, S)
    x1 = _apply(W[:, 1], _apply(W[:, 0], X1, b), b)
    x2 = _apply(W[:, 3], _apply(W[:, 2], X2, b), b)
    return _apply(W[:, 4], x1 * x2, b)


def loss_multi(s, b):
    """Per-start tlt.head.loss_fn: [S]."""
    logits = H.SHARPNESS * (s - 0.5)
    y = b.y[:, :, None].expand_as(s)
    l = torch.nn.functional.binary_cross_entropy_with_logits(logits, y, reduction="none")
    return (l * b.cand[:, :, None]).sum(dim=(0, 1)) / b.ncand


def scores_one(theta, b):
    return scores_multi(theta[None], b)[:, :, 0]


def init_theta(T, init_seed, recipe, id_ix):
    g = torch.Generator().manual_seed(init_seed)
    th = torch.randn(H.N_SLOTS, T, generator=g, dtype=torch.float64) * recipe["init_std"]
    if recipe.get("id_bias", 0.0):
        th[:, id_ix] += recipe["id_bias"]
    return th


def train_f3b(b, seed, cand="C6", steps=STEPS, probe_step=PROBE_STEP, log=None):
    """F3b for one (task, seed). Returns (kept init, theta, final plain BCE, record)."""
    rname, pname = CANDIDATES[cand]
    recipe, pol = RECIPES[rname], POLICIES[pname]
    assert recipe.get("pos_weight", "none") == "none"
    inits = gate_inits(seed, pol["probes"])
    T = len(b.ops)
    th0 = torch.stack([init_theta(T, i, recipe, b.id_ix) for i in inits])
    init_id_weight = torch.softmax(th0, dim=2)[:, :, b.id_ix]
    theta = th0.clone().requires_grad_(True)
    opt = torch.optim.Adam([theta], lr=LR)
    for t in range(probe_step):
        opt.zero_grad()
        loss_multi(scores_multi(theta, b), b).sum().backward()
        opt.step()
    with torch.no_grad():
        probe = loss_multi(scores_multi(theta.detach(), b), b)
    probes = {i: float(probe[k]) for k, i in enumerate(inits)}
    keep = sorted(inits, key=lambda i: (probes[i], i))[:pol["keep_after_probe"]]
    kix = [inits.index(i) for i in sorted(keep)]
    st = opt.state[theta]
    theta2 = theta.detach()[kix].clone().requires_grad_(True)
    opt2 = torch.optim.Adam([theta2], lr=LR)
    opt2.state[theta2] = {"step": st["step"].clone() if torch.is_tensor(st["step"]) else st["step"],
                          "exp_avg": st["exp_avg"][kix].clone(), "exp_avg_sq": st["exp_avg_sq"][kix].clone()}
    for t in range(probe_step, steps):
        opt2.zero_grad()
        loss_multi(scores_multi(theta2, b), b).sum().backward()
        opt2.step()
        if log and (t + 1) % 500 == 0:
            log("  step %d" % (t + 1))
    with torch.no_grad():
        final = loss_multi(scores_multi(theta2.detach(), b), b)
    finals = {i: float(final[k]) for k, i in enumerate(sorted(keep))}
    best = min(sorted(keep), key=lambda i: (finals[i], i))
    th = theta2.detach()[sorted(keep).index(best)].clone()
    rec = {"candidate": cand, "recipe": rname, "policy": pname, "starts": inits, "probe_step": probe_step,
           "steps": steps, "plain_bce_step100": probes, "continued": sorted(keep), "final_plain_bce": finals,
           "kept": best, "initial_identity_weight": {
               "mean": float(init_id_weight.mean()), "median": float(init_id_weight.median()),
               "min": float(init_id_weight.min()), "max": float(init_id_weight.max()), "steps_per_slot": T}}
    return best, th, finals[best], rec


def crisp_loss(prog, b):
    W = torch.zeros(1, H.N_SLOTS, len(b.ops), dtype=torch.float64)
    for k, op in enumerate(prog):
        W[0, k, b.ops.index(op)] = 1.0
    with torch.no_grad():
        Wd = W
        S = 1
        X1 = b.start(b.a1)[:, :, None]
        X2 = b.start(b.a2)[:, :, None]
        x1 = _apply(Wd[:, 1], _apply(Wd[:, 0], X1, b), b)
        x2 = _apply(Wd[:, 3], _apply(Wd[:, 2], X2, b), b)
        s = _apply(Wd[:, 4], x1 * x2, b)
        return float(loss_multi(s, b)[0])


def query_scores(theta, b):
    """{qid: {candidate id: score}} for every query of the batch."""
    with torch.no_grad():
        s = scores_one(theta, b)
    out = {}
    for k, qid in enumerate(b.qids):
        gi, j = int(b.qg[k]), int(b.qpos[k])
        off = b.offset[gi]
        ids = b.index[gi]
        col = s[off:off + len(ids), j]
        cm = b.cand[off:off + len(ids), j]
        out[qid] = {ids[i]: float(col[i]) for i in range(len(ids)) if cm[i] > 0}
    return out
