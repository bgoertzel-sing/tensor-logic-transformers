# P1b-2 plan: candidate head trainings, development rules, selection rule, bar (written before any trial)

Order: tlt P1b-2 (orders/2026-12-29-tlt-p1b2-head-training.md), step 2. The diagnosis it follows from is
docs/P1b2_DIAGNOSIS.md (commit cb46185). This plan and candidates_p1b2.py are committed before any candidate is
trained. At most one amendment (F3b) results from it.

**Known when this plan was written:** the seven gate tasks' earlier results under F3 (c7e8055) and F3a (3a519ad),
on training and on held-out graphs (P1b result 1: bib_d1 and bib_d2 miss on every seed, arm_d2 on seed 2), and the
diagnosis above, which used the training graphs of bib_d1, bib_d2 and arm_d2. The gate tasks are not used to choose.

## What stays fixed

Eq. 12 with the Eq. 4 slots (tlt.head.scores), the step library (forward, inverse and identity steps of the training
vocabulary, tlt.head.library), the set readout and the A5 threshold rule (tlt.readout), the metrics, the 100% and 99%
lines of Gate 1, argmax export (tlt_export, unchanged), the training panel of c7e8055, float64, deterministic runs.
Per order step 2 a candidate may change only the loss, the optimizer, the schedule, the starting point and the number
of starts. Adam with lr 0.05 and 2,000 full-batch steps per start stay as in F3/F3a for every candidate. A seed's
kept head is always the start with the lowest **plain** training BCE (tlt.head.loss_fn) after its last step.

## Candidates (at most 8): recipe x start policy

Recipes (how one start is trained; tlt/train_p1b2.py, candidates_p1b2.RECIPES):

| recipe | name | change from F3a | follows from |
|---|---|---|---|
| R1 | F3a start | none (slot logits N(0, 1), plain BCE) | reference recipe; diagnosis 4 and 6 (starts, not recipe) |
| R2 | class-balanced loss | training loss weights correct candidates by #wrong / #correct of the task's training candidates | diagnosis 5 |
| R3 | identity-leaning start | slot logits N(0, 1) plus 2.5 on the identity step in every slot (identity weight about 0.4-0.5 at the start) | diagnosis 2, 3 |
| R4 | R2 + R3 | both | diagnosis 2, 3, 5 |

Start policies (candidates_p1b2.POLICIES):

- **A16**: 16 starts, each trained 2,000 steps; keep the lowest final plain BCE.
- **B32x4**: 32 starts trained 100 steps; the 4 with the lowest plain BCE at step 100 are trained to step 2,000
  (deterministic, so this equals the same start run for 2,000 steps); keep the lowest final plain BCE. Follows from
  diagnosis 4 (the BCE at step 100 separates exact from stuck starts).

Candidates: C1 = R1 A16, C2 = R1 B32x4, C3 = R2 A16, C4 = R2 B32x4, C5 = R3 A16, C6 = R3 B32x4, C7 = R4 A16,
C8 = R4 B32x4. Order of simplicity (for ties): C1 < C2 < ... < C8.

Nothing in a candidate depends on the task: no gold program, rule text, rule depth or held-out graph is read. The
identity bias is the same number for every slot of every task.

## Development rules (choice is made on these only)

Sixteen constructed rules on the three P1b worlds (tlt/dev_rules.py), none of them a gate task or a P1b extra task.
Depth 1: 6, depth 2: 7, depth 3: 3. "Fewest identity steps" is the smallest number of identity steps among the gold
class's type-valid programs on the development training graphs (measured before this plan by enumeration; recomputed
in results_p1b2_select/dev_rules.json). Ten rules need identity steps in two or more slots (order: at least 4).

| rule | depth | anchors -> answer | rule text | fewest identity steps |
|---|---|---|---|---|
| dev_bib_a | 1 | Ref = Ref -> Year | Ans(Y) <- year(R, Y) | 0 |
| dev_bib_b | 1 | Journal = Journal -> Ref | Ans(R) <- inJournal(R, J) | 0 |
| dev_bib_f | 1 | Ref = Ref -> Paper | Ans(P) <- cites(P, R) | 2 |
| dev_arm_a | 1 | Trial = Trial -> Arm | Ans(A) <- armOf(A, T) | 0 |
| dev_arm_f | 1 | Regimen = Regimen -> Arm | Ans(A) <- receives(A, X) | 2 |
| dev_evt_a | 1 | Manuscript = Manuscript -> Event | Ans(E) <- hasEvent(M, E) | 0 |
| dev_bib_c | 2 | Paper, Year -> Ref | Ans(R) <- cites(P, R) & year(R, Y) | 3 |
| dev_bib_d | 2 | Paper = Paper -> Journal | Ans(J) <- cites(P, R) & inJournal(R, J) | 1 |
| dev_arm_b | 2 | Trial, Regimen -> Arm | Ans(A) <- armOf(A, T) & receives(A, X) | 3 |
| dev_arm_c | 2 | Name, Regimen -> Arm | Ans(A) <- armName(A, N) & receives(A, X) | 3 |
| dev_arm_d | 2 | Trial = Trial -> Regimen | Ans(X) <- armOf(A, T) & receives(A, X) | 1 |
| dev_evt_b | 2 | Manuscript, Date -> Event | Ans(E) <- hasEvent(M, E) & eventDate(E, D) | 3 |
| dev_evt_c | 2 | EventType, Date -> Event | Ans(E) <- eventType(E, K) & eventDate(E, D) | 3 |
| dev_bib_e | 3 | Paper, Year -> Journal | Ans(J) <- cites(P, R) & year(R, Y) & inJournal(R, J) | 2 |
| dev_arm_e | 3 | Name, Regimen -> Trial | Ans(T) <- armName(A, N) & receives(A, X) & armOf(A, T) | 2 |
| dev_evt_d | 3 | Manuscript, Date -> EventType | Ans(K) <- hasEvent(M, E) & eventDate(E, D) & eventType(E, K) | 2 |

**Graphs (new generator seed):** tlt.dev_data.dev_pool: generator seed `tlt-p1b2-dev-2026-12-29`, 90 graphs per
world, ids disjoint from the original P1b pool and from the whole F3a held-out pool; the A4 rule (same split seed
string, 65/35) gives a training side (59 bib, 57 arm, 58 evt graphs) and a check side. **Only the training side is
read.** Bibliography graphs get the same seeded display-first re-draw as the P1b training panel (L5), the others not.
Questions: every pair of anchor entities of the rule's types per graph (a1 = a2 for same-anchor rules); gold by plain
set operations in tlt/dev_rules.py.

## Trials

For each recipe R1-R4, each development rule, and each start seed 3000-3031 (32 per recipe and rule; not used
before): train one start for 2,000 steps (select_p1b2.py), record the plain BCE at step 100 and at the end, the
argmax program (exporter tie rule), whether it is exact on every training question of the rule, and wall seconds
(1 thread per process). Candidates are scored from these records (evaluate_p1b2.py); policy B32x4's kept starts are
the same 2,000-step runs, so no extra trial is needed.

Per candidate and rule (reported, acceptance 2):
- **share of starts exact** = exact starts / 32 (recipe-level; the same for the A16 and B32x4 candidates of a recipe);
- **cost per start**: mean wall seconds of a 2,000-step start (measured); for B32x4 also the cost per seed
  (32 x 100 + 4 x 1,900 steps = 5.4 full starts; derived from the measured per-start time);
- **chance that one seed's set of starts contains an exact one** and **chance that the kept head is exact**:
  4,000 resampled seeds (seeded RNG, `tlt-p1b2-bootstrap-2026-12-29`), each drawing the policy's number of starts
  with replacement from the 32 records, applying the policy, and checking whether a continued start is exact
  (contains) and whether the kept one is exact (kept). For A16 the closed form 1 - (1 - share)^16 is reported too.

## Bar and selection rule

- **Bar:** a candidate reaches the bar if on **every one** of the 16 development rules the chance that the kept head
  is exact is at least **0.95**.
- **Selection:** among candidates that reach the bar, the lowest total cost per seed over the 16 rules
  (policy steps x measured seconds per step); ties go to the simpler (lower number). If none reaches the bar, no F3b
  is adopted, Gate 1 is not run, and the result reports that (order step 5).

## Reference only (order step 4): exhaustive search

search_p1b2.py scores every type-valid program of each development rule crisply on the training questions (same
plain BCE), keeps the lowest, and reports programs scored, time, and whether it is exact; and it counts the
type-valid programs for random typed schemas with 5-160 relations over 4-16 types, projecting the time from the
measured seconds per program (labelled derived). It is not a candidate and not head training.

## If a candidate reaches the bar: F3b and one Gate 1 run

- Record F3b (what, why, date, this plan's commit) in PROTOCOL_AMENDMENTS.md.
- run_all.py with the F3b recipe and policy, seeds 0, 1, 2; seed s uses start seeds 4000 + 100 s + i (i < 16 or 32),
  never used before. Training panel as c7e8055. Kept head per (task, seed) as above; A5 thresholds; argmax export.
- **New held-out graphs:** generator seed `tlt-p1b2-heldout-F3b-2026-12-29`, 90 per world, ids disjoint from the
  original pool, the F3a held-out pool and the development pool; the A4 rule's held-out side. The original held-out
  panel is reported as already seen, as in F3a. Gate 1 (export exact on every held-out question and agreement >= 99%,
  per seed) is judged on the new graphs only, once, reported pass or fail by depth and task beside F3 and F3a. No
  second try.
