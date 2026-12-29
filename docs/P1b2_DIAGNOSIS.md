# P1b-2 diagnosis: why does head training get stuck? (training graphs only)

Order step 1. Written and committed before the plan (docs/P1b2_PLAN.md) and before any candidate trial.
Code: diagnose_p1b2.py (one task per process), summarize_diag_p1b2.py. Tables: results_p1b2_diag/diagnosis.md,
raw: results_p1b2_diag/diag_<task>.json. All numbers are measured.

## Setup

- Graphs: the training panel of the c7e8055 run (results/data, the L5 layout-randomized bibliography copies), the
  same panel as F3 and F3a. No held-out graph is opened.
- Training: F3a (setting S1: slot logits N(0, 1), per-candidate BCE on sigmoid(8 (s - 0.5)), Adam 0.05, 2,000
  full-batch steps), inits 2000-2011, i.e. the starts of the F3a selection. All 84 (task, init) runs reproduce the
  committed selection losses exactly (diagnosis.md, section 8).
- Tasks: the two gate tasks the order names (bib_d1, bib_d2), the depth-2 gate task that missed on seed 2 (arm_d2),
  the two extra depth-2 rules (bib_x2, evt_x2) and, for contrast, two extra rules that train well (bib_x1, evt_x3).
  The gate tasks enter only this diagnosis; they are not used to choose (order step 3).

## What was measured

Per init: the trajectory (loss, largest slot weight, argmax program at steps 0-1999); the final head; the gold class on
training (type-valid programs exact on every training question) and the slot Hamming distance from the argmax
program to the nearest gold program; the loss along the straight line in weight space from the head (and from its
crisp argmax program) to that gold program; the crisp 1-slot and type-valid 2-slot neighbourhoods; the per-slot
gradient dL/dW and what the softmax passes on to the gold op's logit; the loss split into correct and wrong
candidates; and, as a diagnostic only, the same 12 inits with the display relations' steps removed from the library
(not a candidate: the slots' step types may not change).

## Findings

1. **Not a data problem, an optimization one** (repeats P1b with more detail). Every gold program has a far lower
   training BCE (0.013-0.018) than the stuck heads (bib_d1 about 0.030; the depth-2 two-anchor rules 0.13-0.16).
   The stuck depth-2 heads are barely better than answering the empty set everywhere (0.22-0.35).

2. **Two kinds of trap.**
   - *bib_d1: a display shortcut.* All 11 stuck inits sit near one of two programs built from the display relations
     (listedUnder^-1 listedUnder ... cites, listedFirst cites^-1 ... cites), crisp BCE 0.0345. A 2-slot change reaches
     an exact program in 11/11, but the straight line to it rises by 0.027-0.051 first. Without the display steps,
     12/12 inits are exact (with them 1/12).
   - *Depth-2 two-anchor rules (bib_d2, arm_d2, bib_x2, evt_x2): a meeting-type trap.* The gold programs meet the two
     branches at the answer entity with identity steps in three slots (e.g. cites id inJournal^-1 id id). The stuck heads
     meet at another type: at the paper/trial/manuscript through a display round trip (listedFirst^-1 ... listedFirst,
     shownFirst shownFirst^-1, firstEvent firstEvent^-1), or at the journal/name type through a functional round trip
     (cites inJournal id id inJournal^-1). The nearest gold program is 3 to 4 slots away (median 3), and no 2-slot
     change reaches an exact program (0 of 45 stuck inits). The display steps are part of the trap but not all of it:
     without them only 3-7 of 12 inits are exact.

3. **The stuck heads are mixtures, and the softmax starves the gold op.** At step 200 the median slot's largest weight
   in stuck runs is 0.43-0.70 (exact runs: 0.76-0.98). At the end the gold op's weight in a wrong slot has a median of
   2e-4 to 6e-3, and the gradient that reaches its logit is 1e-8 to 2e-6 (it is proportional to that weight). In
   bib_d2 and bib_x2 moving weight to the gold op would lower the loss to first order in 23/36 and 22/33 slot pairs,
   but the logits receive almost nothing. Several stuck argmax programs are much worse crisp (0.39-0.90) than the
   mixture head (0.13-0.17), which is how the P1b export/head disagreement arose.

4. **The outcome is decided in the first 50-100 steps.** In bib_d1 and the depth-2 rules, exact inits reach their final program by step 25-50 and have
   BCE 0.018-0.020 at step 100; stuck inits are at 0.039 or more (bib_d1) and 0.097 or more (depth-2 rules) then. On
   every task with both kinds, except bib_x1 (where one exact init is slow), the BCE at step 100 puts every exact init
   below every stuck one (diagnosis.md, section 7). So a start can be judged cheaply long before step 2,000.

5. **Class imbalance shapes the trap.** Correct candidates are 5-8% of the candidates in the depth-2 rules (25-31% in
   the depth-1 rules). In the stuck depth-2 heads most of the loss is on correct candidates (median 0.065-0.117 out of
   0.13-0.16, against 0.001-0.002 at the gold program): the trap is a head that misses answers, and in the plain mean
   over candidates the wrong candidates, about 12-19 times as many, dominate the gradient early.

6. **Initial width matters (P1b) but the share of good starts stays low.** Under F3a the depth-2 two-anchor rules are
   reached by 0 or 1 of 12 inits, so with three starts per seed a seed contains an exact start with probability about
   0.2 or less.

## What follows for the plan (hypotheses, to be tested on development rules only)

- (from 4 and 6) More starts, judged early: many short starts, keep the few with the lowest training BCE at step 100
  and train only those to the end. Cost grows little because most starts stop at step 100.
- (from 5) A class-balanced loss: weight correct candidates by (#wrong / #correct) in training (the plain BCE still
  selects among starts), so that a head that misses answers is no longer nearly as good as one that answers nothing.
- (from 2 and 3) A start that favours the identity step in every slot: gold programs of these rules need identity
  steps in two or more slots, and the traps are round trips that stand in for an identity; a start with more weight on
  identity makes the meeting at the answer type available from the beginning instead of after the gold op has been
  starved. This is the same for every rule and every task; it is not told the rule.
- Not repeated: temperature annealing, entropy penalty and their combination had no effect in P1b (p1b-review Notes).
  Changing the step library (the display ablation) is not allowed.
