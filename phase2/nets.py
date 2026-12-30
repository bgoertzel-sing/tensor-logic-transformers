"""Trainable parts and the parameter budget. Low-rank updates set the budget; the other widths are solved to match it."""
import torch
from torch import nn

from phase2.bases import low_rank_count
from phase2.schema import PREDICTED, TYPES, VOCAB, TASKS

TOLERANCE = 0.02
MARKS = 3                                                    # is anchor 1, is anchor 2, is the candidate
DENSE_IN = len(VOCAB) * 2 * MARKS * 3 + len(TYPES) + MARKS + len(TASKS)


class Grounder(nn.Module):
    """Slot states [B, 32, width] -> logits for (true, false, unknown) of every type-valid pair."""

    def __init__(self, width, p):
        super().__init__()
        self.norm = nn.LayerNorm(width, elementwise_affine=False)
        self.head, self.tail = nn.Linear(width, p, bias=False), nn.Linear(width, p, bias=False)
        self.scorer = nn.ModuleList(nn.Linear(3 * p, 3) for _ in PREDICTED)

    def forward(self, slots, ok):
        """ok [B, relation, 32, 32]: the type-valid pairs. One [pairs, 3] tensor per relation, in the order of ok.nonzero()."""
        x = self.norm(slots)
        h, t, out = self.head(x), self.tail(x), []
        for r, scorer in enumerate(self.scorer):
            b, i, j = ok[:, r].nonzero(as_tuple=True)
            out.append(scorer(torch.cat([h[b, i], t[b, j], h[b, i] * t[b, j]], -1)))
        return out

    @staticmethod
    def count(width, p):
        return 2 * width * p + len(PREDICTED) * 3 * (3 * p + 1)


class WriteBack(nn.Module):
    """Phi -> an update of the layer's state. Phi is its only input."""

    def __init__(self, width, w):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, w), nn.Tanh(), nn.Linear(w, width))

    def forward(self, phi):
        return self.net(phi)

    @staticmethod
    def count(width, w):
        return 3 * w + (w + 1) * width


class OutputAdapter(nn.Module):
    """Phi -> a number added to the fixed prompt's score."""

    def __init__(self, width, w):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(2, w), nn.Tanh(), nn.Linear(w, w), nn.Tanh(), nn.Linear(w, 1))

    def forward(self, phi):
        return self.net(phi)[..., 0]

    @staticmethod
    def count(width, w):
        return 3 * w + (w + 1) * w + w + 1


class Dense(nn.Module):
    """Per slot: its relation probabilities to and from the anchors and the candidate, its type, the marks and the question
    type. A network over slots, a sum, and an update of the layer's state."""

    def __init__(self, width, w):
        super().__init__()
        self.slot = nn.Sequential(nn.Linear(DENSE_IN, w), nn.ReLU(), nn.Linear(w, w), nn.ReLU())
        self.out = nn.Linear(w, width)

    def forward(self, x, mask):
        return self.out((self.slot(x) * mask[..., None]).sum(-2) / 8.0)

    @staticmethod
    def count(width, w):
        return (DENSE_IN + 1) * w + (w + 1) * w + (w + 1) * width


NETS = {"rule_hard": WriteBack, "soft_off": WriteBack, "soft_on": WriteBack, "output_only": OutputAdapter, "dense": Dense}


def solve(count, target):
    w = 1
    while count(w + 1) <= target:
        w += 1
    return min((w, w + 1), key=lambda v: abs(count(v) - target))


def budget(spec, layer, ranks):
    """{(system, source): {"params", "rank" | "width", "grounder"}}; refuses anything outside the 2%."""
    out = {}
    d = spec["config"]["width"]
    for source in ("verified", "predicted"):
        target = low_rank_count(spec, layer, ranks[source])
        out["ordinary", source] = {"params": target, "rank": ranks[source]}
        p = solve(lambda v: Grounder.count(d, v), target // 2) if source == "predicted" else 0
        g = Grounder.count(d, p) if p else 0
        for name, net in NETS.items():
            w = solve(lambda v: net.count(d, v), target - g)
            out[name, source] = {"params": g + net.count(d, w), "width": w, "grounder": p}
        bad = {k: v["params"] for k, v in out.items() if k[1] == source and abs(v["params"] / target - 1) > TOLERANCE}
        if bad:
            raise ValueError(f"trainable parameters outside 2% of {target}: {bad}")
    return out
