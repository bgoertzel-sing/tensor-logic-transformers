# F3a: plan for the one amendment of protocol F3 (tlt P1b)

Written and committed **before any candidate setting is trained**. Authority: answer 1 to the P1b question
(workspace@b594fec1e15b:projects/tensor-logic-transformers/questions/2026-12-29-tlt-p1b-head-readouts-export-answer-1.md).
One amendment only; if the final run still fails, the result is posted with the failure and no second amendment is made.

## Why

The run at commit c7e8055 (kept unchanged in `results/`) fails Gate 1: under F3 as first fixed (BCE on
sigmoid(8 (s - 0.5)), Adam lr 0.05, 2,000 full-batch steps, slot logits N(0, 0.1^2)) the optimizer stops in worse
optima. On the training graphs the gold program has loss 0.0181 and 0 errors, while the selected heads of arm_d1,
arm_d2, bib_d1, bib_d2 have 0.030 to 0.150, and 0 of 10 extra inits (1000-1009) reach an exact program on those
four tasks (2 of 10 on bib_d3). F3 is our own assumption (the paper does not give it), so it may be amended once.

## What stays fixed

Eq. 12 and the Eq. 4 slots with the same step library (forward, inverse, identity of the training vocabulary);
per-candidate BCE on sigmoid(8 (s - 0.5)) as the data term; Adam, lr 0.05, 2,000 full-batch steps, float64,
deterministic, 4 threads; three inits per seed (10s, 10s+1, 10s+2), seeds 0, 1, 2, the init with the lowest
**plain BCE at the final temperature, without any penalty** kept; the A5 threshold rule; the A7 metrics; the 100%
and 99% lines of Gate 1; argmax export (ties to the earlier operation); the leak checks and the ledger order.

## Candidate settings (six, in order of simplicity)

Slot weights are W_k = softmax(theta_k / T). Step t runs 0..1999. Unless a setting says otherwise, T = 1,
theta ~ N(0, 0.1^2) and the loss is the plain BCE.

| id | name | change |
|---|---|---|
| S1 | wide init | theta ~ N(0, 1.0^2) |
| S2 | anneal | T_t = 0.1^(t / 1999) (geometric, 1.0 at the first step, 0.1 at the last); weights exported and scored at T = 0.1 |
| S3 | entropy | loss_t = BCE + lambda_t * mean over the 5 slots of the entropy of W_k (nats), lambda_t = 0.05 * t / 1999 |
| S4 | slot noise | in step t the logits are theta + sigma_t * G, G i.i.d. standard Gumbel from a generator seeded with (init seed + 7,919), sigma_t = max(0, 1 - t / 1500); the final weights and loss are noise-free |
| S5 | S1 + S2 | wide init and annealing |
| S6 | S2 + S3 | annealing and the entropy penalty, the entropy taken on the tempered weights softmax(theta / T_t) |

S0 is F3 as first fixed. It is the reference for the "before" counts and cannot be selected.

## Selection (training data only)

- Graphs: the training panel of the c7e8055 run (generator seed `tlt-p1b-constructed-2026-12-29`, 90 graphs per
  world, A4 split rule, 65/35), with the same L5 layout randomization (bibliography display-first redrawn), read from
  a fresh run of the same pipeline up to the frozen sources. No held-out graph (old or new) is opened.
- Init seeds: 2000 to 2011 (12 per task and setting). They are not used in the final run (0-2, 10-12, 20-22) nor
  in the earlier diagnostics (1000-1009).
- An init "reaches a program exact on training" when its argmax program (exporter's tie rule), run crisply, gives the
  gold answer set on every training question of its task.
- **Score of a setting** = number of (task, init) pairs over all seven tasks that reach an exact program (0 to 84).
- **Rule**: the setting with the highest score is F3a. **Tie**: the simplest wins, in the order S1 < S2 < S3 < S4 <
  S5 < S6. A setting must score above S0 to be selectable; if none does, F3a is not adopted and the task stops
  with the failure.
- One setting for all tasks.
- Reported, not used to choose: per-task counts for S0 to S6; the plain BCE; how many of the 21 (task, seed)
  triples in the selection inits (2000-2002, 2003-2005, ...) would keep an exact program under the lowest-BCE rule.

## Extra constructed training tasks (reported, not used to choose)

Six tasks not among the seven, built as questions on the same training graphs, gold by plain set operations:

| task | depth | anchors | answer | rule |
|---|---|---|---|---|
| bib_x1 | 1 | ref, ref | journals | Ans(J) <- inJournal(R, J) |
| bib_x2 | 2 | year, journal | references | Ans(R) <- year(R, Y) & inJournal(R, J) |
| arm_x1 | 1 | arm, arm | names | Ans(N) <- armName(A, N) |
| arm_x3 | 3 | trial, regimen | names | Ans(N) <- armOf(A, T) & receives(A, X) & armName(A, N) |
| evt_x2 | 2 | manuscript, event type | events | Ans(E) <- hasEvent(M, E) & eventType(E, K) |
| evt_x3 | 3 | event type, date | manuscripts | Ans(M) <- eventType(E, K) & eventDate(E, D) & hasEvent(M, E) |

Questions: every (a1, a2) pair of the anchor types in each training graph (a1 = a2 for depth 1). The count of inits
(2000-2011) reaching an exact program is reported for S0 and for the chosen setting.

## Final run

- F3a setting; everything in "What stays fixed".
- Training graphs: the same training panel as c7e8055 (unchanged ids, facts, questions).
- **New held-out graphs**: generator seed string `tlt-p1b-heldout-F3a-2026-12-29`, 90 graphs per world, ids drawn
  disjoint from the original pool; the held-out panel is the graphs that the A4 rule (same seed string, 65/35) puts on
  the held-out side. Gate 1 and Acceptance 2 are judged on these only.
- The old held-out panel is evaluated with the same frozen models and thresholds and reported beside it, marked
  **already seen**.
- If Gate 1 fails on the new held-out graphs, the result is posted with the failure and its causes. No second
  amendment.

## Record

When the selection is done, F3a is recorded as a new F row (what, why, date, commit of this plan) in
`PROTOCOL_AMENDMENTS.md`; it then holds for every later Phase 1 test and is fixed before any PubMed data are used.
