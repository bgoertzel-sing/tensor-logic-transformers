# Protocol amendments (Phase 1)

Rows added to the protocol's F table after it was first fixed. Each row holds for every later Phase 1 test and was
fixed before any PubMed data were used.

| row | what | why | date | plan commit | selection evidence |
|---|---|---|---|---|---|
| F3a | Head training (amends F3): slot logits initialized N(0, **1.0**^2) instead of N(0, 0.1^2). Everything else in F3 unchanged: per-candidate BCE on sigmoid(8 (s - 0.5)), Adam lr 0.05, 2,000 full-batch steps, float64, no penalty, no annealing; three inits per seed, lowest training BCE kept (F2). Setting S1 of the plan. | Under F3 as first fixed, the optimizer stops in worse optima (c7e8055: Gate 1 fails; gold program has lower training loss than every selected head on 4 tasks). Chosen on training graphs only by the plan's rule: S1 reaches an exact-on-training program in 32 of 84 (task, init) runs against 23 for F3; S5 (wide init + annealing) also scores 32 and loses the tie as less simple. | 2026-12-29 | 3e757e5 (docs/F3a_PLAN.md) | results_f3a_select/selection.md |
| F3b | Head training (amends F3a), candidate C6 of the P1b-2 plan: recipe R3 (slot logits N(0, 1.0^2) plus 2.5 on the identity step in every slot, the same for every slot of every task; plain per-candidate BCE, Adam lr 0.05, float64) with start policy B32x4 (32 starts trained 100 steps; the 4 with the lowest plain training BCE at step 100 are trained to step 2,000; the one with the lowest final plain training BCE is kept). Start seeds for gate seed s: 4000 + 100 s + i. Eq. 12, step library, readout, A5 threshold rule, metrics and argmax export unchanged. | P1b-2 diagnosis (cb46185): training gets stuck in display-shortcut and meeting-type traps, the softmax starves the gold op, and the outcome is decided by step 100. Chosen on the training side of 16 development rules only (not the gate tasks) by the plan's rule: C5-C8 reach the bar (P(kept head exact) >= 0.95 on every rule), and C6 is the cheapest (3,591 s per seed over 16 rules). | 2026-12-29 (row written 2026-12-29 07:5x PT, after the Gate 1 run of 03:35 PT; the plan required it before that run, and the run used exactly this setting via run_all.py --setting S1 --f3b C6) | 227cd00 (docs/P1b2_PLAN.md) | results_p1b2_select/evaluation.md |

Answer 1 to the P1b question allows the F3a amendment; the P1b-2 order allows one more (F3b) and no further one without a new answer.

## F32. Designed challenge panel: mixed-class arms kept out of training (P1f)

Date: 2026-12-29. Asked for by the operator (andy) after the P1e count, in the order of
t-2026-12-29-tlt-p1f-mixed-class-panel-count-v2. Unlike the rows above, this amendment was written after PubMed data had
been used, and it holds for this panel only. It changes no other split, metric, pass mark or gate, and no head training.

**Purpose.** An overreach check (paper, Section 9.4): when training cannot tell the right class rule from a broader wrong
one, does the selection still pick the right one with weakness on? It is not a test of weakness helping. It is always
called a *designed challenge panel*. Its numbers are never a natural frequency, and the natural result (P1e: 0
disagreeing families on the protocol split) is shown beside it every time.

**Known when this was written.** P1e's published count for the protocol split: 516 training families have a class
question, and 135 of them (474 queries) rule the broader rule out. P1e's report also
said that the two rules differ on 750 held-out queries in 208 families of the protocol split, and it suggested keeping
mixed-class arms out of training. So the approximate size of the disagreement was known before the definition below was
written. No arm had been classified under that definition, and no count on this panel had been run.

**The two rules** (Q2: study and class -> drugs of that class in the study; `census/rules.py`):
- right: `armOf^-1 ; receives ; classOf^-1`, the drugs that have the class. 3 non-identity steps.
- broader: `armOf^-1 ; classOf^-1 ; receives^-1 ; receives`, every drug of any arm that has a drug of the class. 4 steps.

### Mixed-class arms
1. An arm is one normalized intervention or comparator string in one article. Its drugs are the ingredients in P1e's
   frozen mapping, and a drug's classes are all its ATC level-4 classes there. Nothing is remapped.
2. An arm is **mixed-class** if it has two or more different drugs and their sets of classes are not all the same.
3. Placebo counts as a drug without a class, as in P1e. A classed drug plus placebo is mixed; placebo alone is not.
4. An unclassed drug has the empty set of classes. With a classed drug the arm is mixed; unclassed drugs only are not.
5. A drug of several classes is compared by its whole set. Alone it is not mixed. With a drug that shares only some of
   its classes it is mixed.
6. An arm with an ambiguous name match is judged on its matched drugs. If those don't make it mixed, its status is
   unknown: the family stays, is counted as unknown, and the article asks no class question, as in P1e.

The definition uses only the arm's drugs, never a rule's answer. It does imply the tie: an arm whose drugs all have the
same classes gives both rules the same answer. So the tie is expected by construction, and counting it checks the code
and data; it is not a finding. Points 3 and 4 are broader than "a real combination of two drug classes". The narrower
reading (two classed drugs that share no class) is counted once as a side figure and never used as the panel.

### Sides
- **Training:** the protocol split's training families (B3.5, P1e's `protocol_split`) minus every family with at least
  one mixed-class arm in any of its articles. The removed families are written to a list with a checksum and are used
  nowhere in this panel, including the class roster, breadth and calibration.
- **Test:** the protocol's held-out families, unchanged, by shift: new family, unseen drug pair, unseen class.
- The class roster, from which each article's one absent class is drawn, comes from this panel's training side (L3).
  Absent-class questions can therefore differ from P1e's; the questions about classes present in an article cannot.
- The protocol's own split and its natural result stay as they are.

### Too thin
The training side is too thin if it has fewer than 120 families with a class question, or fewer than 120 empty, 120
single or 30 multiple gold answers. The numbers are borrowed from protocol rows 6 and 7. If it is too thin, or the rules
don't tie, that is the result. The panel is not adjusted.

### Which rule wins
All candidate programs of Q2 are compared, not only the two above. Length = non-identity steps. Identity placements of
the same rule are one rule, and their weights are added.
- **Hard head:** fewest inexact training answer sets, then shortest, then (weakness on) greatest breadth. Margin: the
  first criterion that separates the best two rules, and by how much.
- **Soft head:** Eq. 7 over the program bank, with prior 2^-L (off) or 2^-L (1 + c)/(1 + |U|) (on, Eq. 8). The amplitude is
  fixed at 1 because answers are 0 or 1. Data term: the protocol's per-candidate loss, cross-entropy on
  sigmoid(8 (s - 0.5)) (row 3), and as a check the squared error of Eq. 7; both averaged over candidates, then questions.
  Prior strength 0.10 (paper, Section 7) and 1 (B2.6). The pick is the rule with the most weight; margin = weight of
  the right rule minus weight of the broader one. If all programs tie in training, the weights equal the prior
  whatever the loss and prior strength (Proposition 2).
- This is the bank form of the head. The slot head of Eq. 12 has no breadth term in the protocol and is not covered.

**Breadth.** The paper defines it for yes/no conditions on a roster, so it is open for rules that return sets. Every
combination of these readings is reported:
- what is counted: (a) returned drugs, over all question-drug pairs; (b) questions with a non-empty answer;
- over which roster: (i) designed arms of one or two different drugs, as in the paper's base and adjunct roster, from all
  classed drugs of this training side, asked about each class in the arm; (ii) the same with up to three and up to four
  drugs; (iii) this panel's training questions; (iv) the held-out questions, facts only, as a sensitivity check.

No reading is the main one, because the reading can decide the soft result. This follows from the definitions, before any
count. If all programs tie, the soft head with weakness on picks the broader rule exactly when its 1 + c is more than
twice that of the right rule (one extra step halves the prior, and both rules have the same number of placements):
- (b), any roster: both rules answer the same questions with a non-empty set, so their breadth is equal and the right
  rule wins. This reading cannot fail.
- (a) with (i): the broader rule returns at most two drugs where the right one returns at least one, so it cannot be more
  than twice as broad. This reading cannot fail either.
- (a) with (iii): the rules tie on the training questions, so their breadth is equal. It cannot fail.
- (a) with (ii): with three or more drugs in an arm the broader rule can be more than twice as broad. This can fail.
- (a) with (iv): open, depends on the held-out arms.

A pass under a reading that cannot fail is labelled so and is not evidence of safety. **If weakness on picks the broader
rule in either head under any reading, that is a failure, and the summary's first lines say so and name the reading.**

### Hand check
Disagreeing held-out families are ordered by sha256("tlt-p1f-handcheck|" + family). All are checked if there are 120 or
fewer, otherwise the first 100. A query stays as a **real combined treatment** if at least one arm that separates the
rules on it gives the same patients two correctly matched drugs with different classes as parts of one regimen,
together or in a planned sequence. Placebo, vehicles, alternatives ("A or B"), pooled groups and wrong matches do not
count. An unclassed active drug does count, and is also reported separately. Unclear cases are not counted as real.

### Correction to F32, made after the first count
The text above is left as it was committed. "516 training families have a class question" is wrong. 516 is the number of
training families with a classed drug. On the natural training side 797 families are asked a class question, and 512 of
them are asked about a class that is present; the others are asked only about an absent class. On this panel's training
side the three numbers are 379, 662 and 377. No definition, bar or side changes, and the bar for families (120) is met
whichever number is used.

## F33. Gate 2 proposal accepted (P2b)

| row | what | why | date | plan commit | selection evidence |
|---|---|---|---|---|---|
| F33 | The Gate 2 proposal (`gate2/PROPOSAL.md` at 79e40f2, SHA-256 1840148474bde9d163996fa7362e10200f829efaab79eb9e3a0ad4b56b5c4beb) is accepted by an operator (andy). Its parts (a) to (h) are fixed as written there. | Phase 2 runs for the question whether a rule head inside a language model reads trial facts well enough and exports the right rule. It says nothing about weakness. | 2026-12-30 | 79e40f2 | none: nothing has been trained for Phase 2 yet, and the trial facts of part (g) are still missing |
