"""Candidates of the P1b-2 plan (docs/P1b2_PLAN.md); fixed before any trial.

A candidate = a recipe (how one start is trained; tlt.train_p1b2) and a start
policy (how many starts a seed gets and which one is kept).
  policy "A16": 16 starts trained 2,000 steps; keep the lowest final plain BCE.
  policy "B32x4": 32 starts trained 100 steps; the 4 with the lowest plain BCE at
                  step 100 are trained on to step 2,000 (the same run, not a
                  restart); keep the lowest final plain BCE.
"""
RECIPES = {
    "R1": {"name": "F3a start", "init_std": 1.0, "id_bias": 0.0, "pos_weight": "none"},
    "R2": {"name": "class-balanced loss", "init_std": 1.0, "id_bias": 0.0, "pos_weight": "balanced"},
    "R3": {"name": "identity-leaning start", "init_std": 1.0, "id_bias": 2.5, "pos_weight": "none"},
    "R4": {"name": "class-balanced loss + identity-leaning start", "init_std": 1.0, "id_bias": 2.5, "pos_weight": "balanced"},
}

POLICIES = {
    "A16": {"probes": 16, "keep_after_probe": 16},
    "B32x4": {"probes": 32, "keep_after_probe": 4},
}

# order of simplicity (ties)
CANDIDATES = {
    "C1": ("R1", "A16"), "C2": ("R1", "B32x4"),
    "C3": ("R2", "A16"), "C4": ("R2", "B32x4"),
    "C5": ("R3", "A16"), "C6": ("R3", "B32x4"),
    "C7": ("R4", "A16"), "C8": ("R4", "B32x4"),
}

DEV_INITS = list(range(3000, 3032))          # 32 development starts per (recipe, rule)
BOOTSTRAP = 4000                             # resampled seeds per (candidate, rule)
BOOTSTRAP_SEED = "tlt-p1b2-bootstrap-2026-12-29"
BAR = 0.95                                   # per development rule: P(kept head exact) >= BAR

GATE_HELDOUT_SEED = "tlt-p1b2-heldout-F3b-2026-12-29"


def gate_inits(seed, n):
    """Starts of seed s in the F3b gate run: 4000 + 100 s + i, i < n."""
    return [4000 + 100 * seed + i for i in range(n)]
