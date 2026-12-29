"""The two-branch ILP head of paper Eq. 12 with Eq. 4 slots (protocol A1, F2, F3).

  M_k = sum_t softmax(theta_k)_t R(t)                                (Eq. 4)
  x1 = e_a1 M1 M2,  x2 = e_a2 M3 M4,  score = (x1 * x2) M5           (Eq. 12)

The library R(1..T) is the forward, inverse and identity steps of the
relations in the schema given as input (the training vocabulary, L3).
Training (F3): per-candidate binary cross-entropy on sigmoid(8 (s - 0.5)),
Adam, lr 0.05, 2,000 full-batch steps, slot logits N(0, 0.1^2) drawn from the
init seed, no early stopping. Seeds (F2): seed s uses inits 10s, 10s+1, 10s+2;
the init with the lowest training loss is kept.
"""
import torch

N_SLOTS = 5
LR = 0.05
STEPS = 2000
INIT_STD = 0.1
SHARPNESS = 8.0


def library(vocab):
    ops = []
    for r in vocab:
        ops.append(r)
        ops.append(r + "^-1")
    ops.append("id")
    return ops


class Batch:
    """Padded relation tensors of a list of graphs and their queries."""

    def __init__(self, graphs, ops, task, labels=None):
        self.ops = ops
        self.graphs = graphs
        n = max(len(g["entities"]) for g in graphs)
        G, T = len(graphs), len(ops)
        R = torch.zeros(G, T, n, n, dtype=torch.float64)
        self.index = []
        qg, qpos, a1, a2, cand, y, qids = [], [], [], [], [], [], []
        per_graph = [0] * G
        for gi, g in enumerate(graphs):
            ids = sorted(g["entities"])
            ix = {e: i for i, e in enumerate(ids)}
            self.index.append(ids)
            for t, op in enumerate(ops):
                if op == "id":
                    for i in range(len(ids)):
                        R[gi, t, i, i] = 1.0
            pos = {op: t for t, op in enumerate(ops)}
            for r, s, o in g["facts"]:
                if r in pos:
                    R[gi, pos[r], ix[s], ix[o]] = 1.0
                    R[gi, pos[r + "^-1"], ix[o], ix[s]] = 1.0
            for q in g["queries"]:
                if q["task"] != task:
                    continue
                qg.append(gi)
                qpos.append(per_graph[gi])
                per_graph[gi] += 1
                a1.append(ix[q["a1"]])
                a2.append(ix[q["a2"]])
                m = torch.zeros(n, dtype=torch.float64)
                lab = torch.zeros(n, dtype=torch.float64)
                for e in ids:
                    if g["entities"][e] == q["answer_type"]:
                        m[ix[e]] = 1.0
                if labels is not None:
                    for e in labels[q["qid"]]:
                        lab[ix[e]] = 1.0
                cand.append(m)
                y.append(lab)
                qids.append(q["qid"])
        self.R = R
        self.qg = torch.tensor(qg)
        self.qpos = torch.tensor(qpos)
        self.qmax = max(per_graph)
        self.n = n
        self.a1 = torch.tensor(a1)
        self.a2 = torch.tensor(a2)
        self.cand = torch.stack(cand)
        self.y = torch.stack(y)
        self.qids = qids


def _step(x, Mk, b):
    """Row vectors x [Q, n] times their own graph's matrix Mk[g] [G, n, n]."""
    X = torch.zeros(Mk.shape[0], b.qmax, b.n, dtype=x.dtype)
    X = X.index_put((b.qg, b.qpos), x)
    return torch.bmm(X, Mk)[b.qg, b.qpos]


def scores(theta, b):
    W = torch.softmax(theta, dim=1)                       # [5, T]
    M = torch.einsum("kt,gtij->kgij", W, b.R)             # [5, G, n, n]
    x1 = _step(M[0][b.qg, b.a1], M[1], b)                 # e_a1 M1 M2
    x2 = _step(M[2][b.qg, b.a2], M[3], b)                 # e_a2 M3 M4
    return _step(x1 * x2, M[4], b)                        # (x1 * x2) M5


def scores_reference(theta, b):
    """Direct per-query form of Eq. 12 (used by a test to check scores())."""
    W = torch.softmax(theta, dim=1)
    M = torch.einsum("kt,gtij->kgij", W, b.R)
    x1 = torch.einsum("qi,qij->qj", M[0][b.qg, b.a1], M[1][b.qg])
    x2 = torch.einsum("qi,qij->qj", M[2][b.qg, b.a2], M[3][b.qg])
    return torch.einsum("qi,qij->qj", x1 * x2, M[4][b.qg])


def loss_fn(s, b):
    logits = SHARPNESS * (s - 0.5)
    l = torch.nn.functional.binary_cross_entropy_with_logits(logits, b.y, reduction="none")
    return (l * b.cand).sum() / b.cand.sum()


# F3 settings. S0 is F3 as first fixed (c7e8055); S1-S6 are the F3a candidates of
# docs/F3a_PLAN.md (committed before any of them was trained). Weights are
# W_k = softmax(theta_k / T); the returned theta is divided by the final T, so
# softmax(returned theta) are the final weights in every setting.
SETTINGS = {
    "S0": {"init_std": 0.1, "anneal": False, "entropy": 0.0, "noise": False},
    "S1": {"init_std": 1.0, "anneal": False, "entropy": 0.0, "noise": False},
    "S2": {"init_std": 0.1, "anneal": True, "entropy": 0.0, "noise": False},
    "S3": {"init_std": 0.1, "anneal": False, "entropy": 0.05, "noise": False},
    "S4": {"init_std": 0.1, "anneal": False, "entropy": 0.0, "noise": True},
    "S5": {"init_std": 1.0, "anneal": True, "entropy": 0.0, "noise": False},
    "S6": {"init_std": 0.1, "anneal": True, "entropy": 0.05, "noise": False},
}
T_FINAL = 0.1
NOISE_UNTIL = 1500
NOISE_SEED_OFFSET = 7919


def temperature(cfg, t, steps):
    if not cfg["anneal"]:
        return 1.0
    return T_FINAL ** (t / max(steps - 1, 1))


def slot_entropy(logits):
    logp = torch.log_softmax(logits, dim=1)
    return -(logp.exp() * logp).sum(1).mean()


def train_one(b, init_seed, steps=STEPS, setting="S0"):
    """Returns (theta with softmax(theta) = final weights, plain BCE of the final weights)."""
    cfg = SETTINGS[setting]
    g = torch.Generator().manual_seed(init_seed)
    theta = (torch.randn(N_SLOTS, len(b.ops), generator=g, dtype=torch.float64) * cfg["init_std"]).requires_grad_(True)
    gn = torch.Generator().manual_seed(init_seed + NOISE_SEED_OFFSET) if cfg["noise"] else None
    opt = torch.optim.Adam([theta], lr=LR)
    for t in range(steps):
        opt.zero_grad()
        logits = theta / temperature(cfg, t, steps)
        inp = logits
        if gn is not None:
            sigma = max(0.0, 1.0 - t / NOISE_UNTIL)
            if sigma > 0:
                u = torch.rand(theta.shape, generator=gn, dtype=torch.float64).clamp(1e-12, 1 - 1e-12)
                inp = logits + sigma * (-torch.log(-torch.log(u)))
        l = loss_fn(scores(inp, b), b)
        if cfg["entropy"]:
            l = l + cfg["entropy"] * (t / max(steps - 1, 1)) * slot_entropy(logits)
        l.backward()
        opt.step()
    with torch.no_grad():
        theta_f = theta.detach() / temperature(cfg, steps - 1, steps)
        final = float(loss_fn(scores(theta_f, b), b))
    return theta_f, final


def weights_json(theta, ops):
    W = torch.softmax(theta, dim=1)
    return {"slots": [{"ops": list(ops), "weights": [float(x) for x in W[k]]} for k in range(N_SLOTS)]}


def theta_from_weights(wj):
    W = torch.tensor([s["weights"] for s in wj["slots"]], dtype=torch.float64)
    return torch.log(W)
