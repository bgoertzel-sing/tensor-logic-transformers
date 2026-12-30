# Gate 2 proposal

Numbers are [M] measured in this task or an earlier one, or [A] assumed.

**In short.** On this split, Phase 2 can't show that weakness helps. With the hard order, weakness on and off give the
same answers on every held-out question, with verified and with predicted facts [M]. With the soft head they differ in
some settings. On class questions weakness then picks a broader, wrong rule. On outcome and arm questions it gives
more exact answers, but the top rule stays the same: only its scores cross 0.5. I propose to run Phase 2 for what it
can still show: whether a rule head inside a language model reads trial facts well enough and exports the right rule.

## (a) What the primary comparison can show
- **Hard order:** 0 of 2,296 class, 5,019 outcome and 1,513 arm questions differ [M]. Fit, or fit and then length,
  already leaves one rule, so the breadth step decides nothing and the paired difference is 0. More seeds don't change
  that unless a seed's grounder makes two rules tie. With random errors at 0 to 3 times the measured rates (20 seeds
  each, one at 0), the count stays 0 in every seed and setting [M].
- **That 0 doesn't mean the picked rule is right.** On outcome questions with the longer rules, 2 of 10 resampled
  grounders make the hard head pick a wrong rule, with weakness on and off alike. It accepts an outcome if the arm and
  the polarity match in two different comparisons. The right rule's lead is -8 to 23 training errors of 8,520 [M]. On
  all other question types and banks the right rule is picked every time.
- **Soft head, longer rules, class questions:** 6 of 40 settings differ with predicted facts, 436 questions in 148 of
  749 families. Weakness on is right in 4, off in 422. For new families it is 34 questions in 14 of 241 families, on
  right in 0. With verified facts it is 5 settings, 750 questions, on right in 0 [M]. So the grounder's errors don't
  create the effect in those 5 settings. They do create it in the sixth (squared error, tau 0.1, arms of up to 3
  drugs). Over the error range 5 to 8 of 40 settings differ, and weakness off is right far more often at every rate
  [M].
- **Soft head, longer rules, outcome and arm questions:** the top rule never changes, and it is the right one. Where
  answers differ, weakness on is right more often than off, because it puts more weight on that rule and scores cross
  0.5 [M]. That is a gain at a fixed threshold, not in which rule is selected, and log loss for outcome questions with
  predicted facts gets better in some settings and worse in others [M]. Reading answers out through the exported rule
  removes it.
- **Soft head, short rules:** with predicted facts the right rule is on top in 0 of 60 settings, with weakness on or
  off [M]. Weakness on gives more exact answers in some of them, but the differences there compare wrong rules.
- **Smallest detectable difference, 10 paired seeds, new families** (80% power, two-sided 5%). Hard order: every one
  of ten resampled grounders gives a difference of exactly 0, so there is nothing to detect. Soft head, longer rules,
  the reading proposed in (d), log loss on minus off, range over the four loss and strength settings:

| questions | mean difference [M] | detectable, seed spread | detectable, family spread |
|---|---|---|---|
| class | +0.0006 to +0.0017 | 0.0000 to 0.0001 | 0.0006 to 0.0018 |
| outcome | -0.0040 to +0.0054 | 0.0010 to 0.0021 | 0.0065 to 0.0155 |
| arm | -0.1299 to -0.0024 | 0.0004 to 0.0022 | 0.0051 to 0.0317 |

The family spread is the one that limits a claim about new trials. That these spreads carry over to Phase 2 is assumed
[A]. A log-loss difference of this size could be detected, but on these questions it would not mean that weakness
selected a better rule.

## (b) Pass mark
Fixed before training, for each base model, all 10 seeds, no selection among seeds:
1. Verified facts: the exported rule is exact on every held-out question, and export and head agree on at least 99%.
2. Predicted facts: the exported rule is the same right rule as in 1. With a grounder as weak as the stand-in this
   would fail on outcome questions (2 of 10 above), so it is a real test of the grounder.
3. Predicted facts, new families: exact answer sets no more than 2 points below the ordinary transformer with the same
   trainable budget (lower end of the family-clustered 95% interval) [A: margin].
4. No shortcut found under (f).

**This mark can be met with no effect of weakness.** Passing says nothing about weakness, and the report has to say
so. The weakness comparison is reported beside it with its interval, as a result and not as a condition.

## (c) BioGPT and Pythia
Each counts on its own and results are never pooled. Gate 2 passes if both pass. If one passes, it is recorded as
passed for that base only. Both may have seen these trials in pretraining, so only the later-period panel is clean.

## (d) Breadth reading
The hard order (fit, then length, then breadth). The paper leaves breadth open for rules that return sets, and in the
soft head that open choice decides the result. The hard order uses breadth only between rules that fit equally well
and are equally long. This is not chosen because it passes: it is the choice that makes the weakness effect 0 here.

The soft head is a secondary arm, trained with weakness off and with one reading: returned drugs over training
questions. That reading uses no held-out input and no invented arms. The other readings are recounted on the CPU from
the trained grounder's facts, as in this task, and all are reported.

## (e) Designed panel
As an overreach check only, reported beside the natural 0 and outside the pass mark. Its training side is too thin (19
questions with several answers, bar 30) [M]. It is not enlarged to fit.

## (f) Noticing a shortcut before the held-out evaluation
On training families only, before any held-out file is opened:
1. List every type-valid rule that fits training as well as the exported one. If the list has a rule with a different
   meaning, stop: the data can't tell them apart. P1c would have stopped here. This is done on verified facts. On
   predicted facts, rules within 1% of the training questions [A] are listed and reported too.
2. Stop if the exported rule uses a display relation. Report the training errors of the best display rule beside those
   of the right rule. For outcome questions this margin shrinks from 0 against 2,567 of 8,520 with verified facts to
   3,810 against 4,043 with predicted facts [M], so a weak grounder makes this shortcut much harder to notice.
3. Reorder the display in training copies. The answers must not change.

## (g) What B3 still needs
- the second, independent curation pass on 20% of families, with kappa per relation;
- endpoint times, without which Q3 can't be asked;
- the later-period panel of 100 trials and its gold answers;
- source pointers for every gold fact, the edits, and leak checks L1 to L7 on the final files.

## (h) Runs, GPU time, disk
Per base model, frozen stage only, 10 seeds:

| system | facts | runs | time per run [A] |
|---|---|---|---|
| rule head (hard order), dense head, output-only adapter | verified, predicted | 60 | 10 min, from cached states |
| ordinary transformer, low-rank updates | verified, predicted | 20 | 40 min |
| rule head, soft, weakness off and on with one reading (secondary) | predicted | 20 | 10 min |

That is 100 runs and about 27 GPU-hours per base, 200 runs and about 53 hours for both [A]. No Phase 2 run has been
timed. The nearest measured times are P1c's rule heads on verified facts, on a CPU: 8 to 9 minutes per head on the
native panels and 17 to 21 minutes with display edits [M]. If the edits double Phase 2's cached runs too, the total is
about 80 hours [A]. So one run of each kind is timed first, and the total is recomputed before the rest starts. Joint
training of the upper layers is not included. The hard head is trained once per seed: weakness on and off differ only
if two rules tie, which is checked in every run.

Disk: one layer of hidden states for 12,434 prompts of 512 tokens is 13.0 GB per base (computed). With one base at a
time, its weights, the source data and 2 GB of outputs [A], the peak is about 17.4 GB, under the 20 GB cap. Two caches
don't fit.

## Questions for the operators
1. Run Phase 2 although it can't show that weakness helps on this split? **Recommend: yes**, for the grounding and
   export question.
2. Use the hard order as the primary head? **Recommend: yes.**
3. Accept the pass mark in (b), which doesn't test weakness? **Recommend: yes.**
4. Must both base models pass? **Recommend: yes.**
5. Keep the designed panel outside the pass mark? **Recommend: yes.**
6. Finish the B3 items in (g) before any GPU run? **Recommend: yes.**
