# Protocol amendments (Phase 1)

Rows added to the protocol's F table after it was first fixed. Each row holds for every later Phase 1 test and was
fixed before any PubMed data were used.

| row | what | why | date | plan commit | selection evidence |
|---|---|---|---|---|---|
| F3a | Head training (amends F3): slot logits initialized N(0, **1.0**^2) instead of N(0, 0.1^2). Everything else in F3 unchanged: per-candidate BCE on sigmoid(8 (s - 0.5)), Adam lr 0.05, 2,000 full-batch steps, float64, no penalty, no annealing; three inits per seed, lowest training BCE kept (F2). Setting S1 of the plan. | Under F3 as first fixed, the optimizer stops in worse optima (c7e8055: Gate 1 fails; gold program has lower training loss than every selected head on 4 tasks). Chosen on training graphs only by the plan's rule: S1 reaches an exact-on-training program in 32 of 84 (task, init) runs against 23 for F3; S5 (wide init + annealing) also scores 32 and loses the tie as less simple. | 2026-12-29 | 3e757e5 (docs/F3a_PLAN.md) | results_f3a_select/selection.md |

Answer 1 to the P1b question allows this one amendment and no second one without a new answer.
