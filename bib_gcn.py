"""B1.7 (b): the relational GCN control (F10), for the P1c bibliography test.

Four layers of relation-specific maps with residual updates and ReLU, hidden width 64, Adam lr 1e-3, 300 full-batch
epochs; sum aggregation is the declared primary arm and mean aggregation (neighbours averaged within each relation)
the declared secondary arm. Same evidence as the head: the panel graph (every relation of the training vocabulary,
forward and inverse, as separate relations), the two anchors (input flags) and the entity types (one-hot over the
training roster); no ids. Same supervision: per-candidate BCE on sigmoid(8 (s - 0.5)) over the candidates of the
query's answer type; same threshold procedure (A5 on training single-answer questions). Each query gets its own copy
of its panel graph, because its anchors are input features. float32, torch.manual_seed(seed) for the init.
"""
import torch

HIDDEN, LAYERS, LR, EPOCHS = 64, 4, 1e-3, 300


class QGraphs:
    """Query-local graph copies of a list of (graph, query) pairs."""

    def __init__(self, items, rels, types, labels=None):
        self.rels = rels
        rpos = {r: i for i, r in enumerate(rels)}
        tpos = {t: i for i, t in enumerate(types)}
        feats, src, dst, rel, cand, y = [], [], [], [], [], []
        self.slices, self.qids, self.ids = [], [], []
        off = 0
        cache = {}
        for g, q in items:
            key = id(g)
            if key not in cache:
                ids = sorted(g["entities"])
                ix = {e: i for i, e in enumerate(ids)}
                es, ed, er = [], [], []
                for r, s, o in g["facts"]:
                    if r + "+" in rpos:
                        es.append(ix[s]); ed.append(ix[o]); er.append(rpos[r + "+"])
                        es.append(ix[o]); ed.append(ix[s]); er.append(rpos[r + "-"])
                cache[key] = (ids, ix, es, ed, er)
            ids, ix, es, ed, er = cache[key]
            n = len(ids)
            for e in ids:
                v = [0.0] * (2 + len(types))
                v[0] = 1.0 if e == q["a1"] else 0.0
                v[1] = 1.0 if e == q["a2"] else 0.0
                t = g["entities"][e]
                if t in tpos:
                    v[2 + tpos[t]] = 1.0
                feats.append(v)
                cand.append(1.0 if t == q["answer_type"] else 0.0)
                y.append(1.0 if labels is not None and e in labels[q["qid"]] else 0.0)
            src.extend(off + s for s in es)
            dst.extend(off + d for d in ed)
            rel.extend(er)
            self.slices.append((off, n))
            self.qids.append(q["qid"])
            self.ids.append(ids)
            off += n
        self.N = off
        self.x = torch.tensor(feats, dtype=torch.float32)
        self.cand = torch.tensor(cand, dtype=torch.float32)
        self.y = torch.tensor(y, dtype=torch.float32)
        src, dst, rel = torch.tensor(src, dtype=torch.long), torch.tensor(dst, dtype=torch.long), torch.tensor(rel, dtype=torch.long)
        self.groups = []
        for r in range(len(rels)):
            m = rel == r
            if not bool(m.any()):
                continue
            s_r, d_r = src[m], dst[m]
            rows, inv = torch.unique(d_r, return_inverse=True)
            deg = torch.zeros(len(rows)).index_add(0, inv, torch.ones(len(inv)))
            self.groups.append((r, s_r, inv, rows, 1.0 / deg))


def relations(vocab):
    out = []
    for r in vocab:
        out += [r + "+", r + "-"]
    return out


class RGCN(torch.nn.Module):
    def __init__(self, n_in, n_rel, agg):
        super().__init__()
        self.agg = agg
        self.inp = torch.nn.Linear(n_in, HIDDEN)
        self.W = torch.nn.Parameter(torch.randn(LAYERS, n_rel, HIDDEN, HIDDEN) * (1.0 / HIDDEN ** 0.5))
        self.self_ = torch.nn.ModuleList([torch.nn.Linear(HIDDEN, HIDDEN) for _ in range(LAYERS)])
        self.out = torch.nn.Linear(HIDDEN, 1)

    def forward(self, b):
        h = self.inp(b.x)
        for l in range(LAYERS):
            m = self.self_[l](h)
            for r, s_r, inv, rows, invdeg in b.groups:
                a = torch.zeros(len(rows), HIDDEN).index_add(0, inv, h[s_r])
                if self.agg == "mean":
                    a = a * invdeg[:, None]
                m = m.index_add(0, rows, a @ self.W[l, r])
            h = h + torch.relu(m)
        return self.out(h).squeeze(-1)


def loss_fn(s, b):
    l = torch.nn.functional.binary_cross_entropy_with_logits(8.0 * (s - 0.5), b.y, reduction="none")
    return (l * b.cand).sum() / b.cand.sum()


def train(b, n_in, n_rel, agg, seed, epochs=EPOCHS, log=None):
    torch.manual_seed(seed)
    model = RGCN(n_in, n_rel, agg)
    opt = torch.optim.Adam(model.parameters(), lr=LR)
    for ep in range(epochs):
        opt.zero_grad()
        l = loss_fn(model(b), b)
        l.backward()
        opt.step()
        if log and (ep + 1) % 100 == 0:
            log("  gcn %s seed %d epoch %d loss %.5f" % (agg, seed, ep + 1, float(l)))
    with torch.no_grad():
        final = float(loss_fn(model(b), b))
    return model, final


def query_scores(model, b):
    with torch.no_grad():
        s = model(b)
    out = {}
    for k, qid in enumerate(b.qids):
        off, n = b.slices[k]
        ids = b.ids[k]
        out[qid] = {ids[i]: float(s[off + i]) for i in range(n) if b.cand[off + i] > 0}
    return out
