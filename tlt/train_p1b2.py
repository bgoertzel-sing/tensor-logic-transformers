"""Candidate head trainings of the P1b-2 plan (docs/P1b2_PLAN.md).

Every candidate trains the same head: tlt.head.scores (Eq. 12 with Eq. 4 slots)
over tlt.head.library (forward, inverse, identity steps of the training
vocabulary). What a candidate may change (order step 2): the loss, the
optimizer, the schedule, the starting point and the number of starts. The final
weights are softmax(theta); the plain BCE of tlt.head.loss_fn on them is what a
start reports and what the lowest-loss selection among a seed's starts uses.
No candidate reads gold programs, rule text or held-out graphs: the only inputs
are the training batch (relation tensors, candidates, labels) and the seed.

Recipe keys (candidates_p1b2.RECIPES):
  init_std    slot logits N(0, init_std^2)                        (F3a: 1.0)
  id_bias     added to the identity step's logit in every slot at the start (0)
  pos_weight  "none" or "balanced": in the training loss, correct candidates are
              weighted by (#wrong / #correct candidates of the task's training
              questions); selection and reports use the plain BCE
Fixed for every recipe: Adam, lr 0.05, 2,000 full-batch steps, float64.
"""
import torch

from tlt import head as H

PROBE_STEP = 100


def make_loss(b, pos_weight):
    if pos_weight == "none":
        return lambda s: H.loss_fn(s, b)
    npos = float((b.y * b.cand).sum())
    nneg = float(((1 - b.y) * b.cand).sum())
    w = b.cand * (1 + (nneg / npos - 1) * b.y)
    tot = w.sum()

    def f(s):
        logits = H.SHARPNESS * (s - 0.5)
        l = torch.nn.functional.binary_cross_entropy_with_logits(logits, b.y, reduction="none")
        return (l * w).sum() / tot
    return f


def init_theta(b, init_seed, recipe):
    g = torch.Generator().manual_seed(init_seed)
    th = torch.randn(H.N_SLOTS, len(b.ops), generator=g, dtype=torch.float64) * recipe["init_std"]
    if recipe.get("id_bias", 0.0):
        th[:, b.ops.index("id")] += recipe["id_bias"]
    return th


def plain_bce(theta, b):
    with torch.no_grad():
        return float(H.loss_fn(H.scores(theta, b), b))


def train_start(b, init_seed, recipe, steps=H.STEPS, probe_step=PROBE_STEP):
    """One start. Returns (theta after `steps` Adam steps, its plain BCE, plain BCE after `probe_step` steps).
    Deterministic: the first `probe_step` steps of a long run equal a run of `probe_step` steps, so a probe
    that is kept is simply rerun with more steps."""
    theta = init_theta(b, init_seed, recipe).requires_grad_(True)
    opt = torch.optim.Adam([theta], lr=H.LR)
    loss = make_loss(b, recipe.get("pos_weight", "none"))
    probe = None
    for t in range(steps):
        if t == probe_step:
            probe = plain_bce(theta.detach(), b)
        opt.zero_grad()
        loss(H.scores(theta, b)).backward()
        opt.step()
    th = theta.detach()
    final = plain_bce(th, b)
    if steps == probe_step:
        probe = final
    return th, final, probe
