# P2a plan: how often do weakness on and weakness off answer differently with predicted facts?

Written and committed before any count with predicted facts. Changes after the first count go under "Deviations", dated.

**Known when written.** P1e: 0 disagreeing questions with verified facts on the protocol split. P1f: on the designed
panel the soft head picks the broader rule under 2 of 10 breadth readings; the hard head never does. No grounder has been
trained and no rule has been run on predicted facts.

## 1. Data, split, questions
- P1e's frozen inputs and mapping, and its `protocol_split` unchanged: training, new family, unseen drug pair, unseen
  class. The later-period panel doesn't exist yet and isn't counted.
- Article text: the Evidence Inference text files. They stay outside the repository; their checksums go in.
- Questions and gold answers come from verified facts and are the same in every condition. Only the facts the rules read
  change. Q1: (arm, polarity) -> outcomes. Q2: (study, class) -> drugs. S1: (study, drug) -> arms.

## 2. Rule space
**Short bank (paper 9.2: one or two body literals, fixed output projection).** All signed single literals and all signed
pairs of different predicates. A positive literal fires on true only, a negated one on false only, neither on unknown.
- Q2, candidate drug d: `inStudy(s,d)`, `inInt(s,d)`, `inCmp(s,d)`, `classOf(d,k)`, `firstDrug(s,d)` (first named in the
  text, a layout cue): 10 + 40 bodies. Two chains with a witness d': `sameArm(d,d') & classOf(d',k)` and
  `sameStudy(d,d') & classOf(d',k)`. 52 rules. Right: `inStudy & classOf`. The same-arm chain is P1f's broader rule, and
  here it has the **same length** as the right rule, so length can't separate them.
- Q1, candidate contrast c, projected to its outcome: `intArm(c,a)`, `cmpArm(c,a)`, `firstShown(c,a)`, `label(c,l)`,
  `opposite(c,l)`: 50 rules. Right: `intArm & label`.

**Long bank.** P1e's type-valid Eq. 12 programs: Q1 15, Q2 4, S1 46. Identity placements of one rule are one rule.

## 3. Stand-in grounder (CPU, scikit-learn, logistic regression on TF-IDF)
| relation | item | input |
|---|---|---|
| receives | arm string x drug named in the article or in the arm | word windows around the drug's mentions, overlap with the arm string |
| classOf | drug in article x class of the training roster | character n-grams of the name, words around its mentions |
| intArm / cmpArm | prompt x its two arms | sentences nearest the outcome and arm strings |
| label | prompt x polarity | the same sentences, with the prompt's strings |

`armOf`, `outcomeOf`, `reportOf` and `evidenceSpan` are given with the question's entities. `firstShown` and `firstDrug`
are read off the text. `inStudy`, `inInt`, `inCmp` and `sameArm` are derived from receives and the arm roles; a derived
literal is unknown when an unknown premise could change it.
- True if p >= 2/3, false if p <= 1/3, otherwise unknown. Fixed here, not tuned. A class absent from training is unknown.
- Fitted on training families only. Training families get 5-fold out-of-fold predictions, fold =
  sha256(`tlt-p2a-oof-2026-12-30|` + family) mod 5; held-out families get the model fitted on all training families.
  Vocabulary and IDF are fitted inside each fit. The code asserts that no family is predicted by a model that saw it, and
  that no held-out family reaches any fit.
- Limit: the drug-name list comes from P1e's mapping, which covers held-out families' drugs too. It gives names only.
- Reported per relation and shift: accuracy, unknown rate, true/false/unknown confusion, and a majority baseline.

## 4. Selection
- **Hard:** fewest inexact training answer sets, then fewest literals (long bank: non-identity steps), then, with weakness
  on, greatest breadth. Rules still tied share the weight equally. Off skips the breadth step.
- **Soft:** Eq. 7 with amplitude 1; prior 2^-L off, 2^-L (1+c)/(1+|U|) on. Cross-entropy on sigmoid(8(s-0.5)) and squared
  error, each at tau 0.1 and 1. No setting is the main one: all are reported, and the headline gives the range.
- Answer: candidates with score > 0.5.

**Breadth readings.** (a) returned candidates over question-candidate pairs, (b) questions with a non-empty answer; each
on:
- Q2: designed arms of up to 2, 3 and 4 drugs, training questions, held-out questions (P1f's ten). For the short bank a
  designed arm is intervention or comparator with probability 1/2 each, and each of its drugs is equally likely first.
- Q1: training questions, held-out questions, and one uniform grid (role x first shown x label x asked polarity).
- S1: training and held-out questions.

Question rosters use the facts the head sees. The held-out roster uses test inputs, so it is reported for comparison with
P1f and can't be recommended.

## 5. What is counted
For each bank, query, head, setting and reading, by kind of shift:
1. held-out questions and families where the answer with weakness on differs from off (the count), with the denominators;
2. where they differ: on right, off right, both wrong;
3. whether the top rule changes, and which rules they are;
4. the paired change in log loss, averaged as in paper 9.4 (candidates, questions, families equally). The soft head can
   move this without changing any answer, so it is reported even where the count is 0.

The verified-fact count stands beside every row, computed by the same code.

## 6. Do the grounder's errors make the disagreements?
- **Two by two:** training facts verified or predicted x held-out facts verified or predicted. A disagreement that needs
  predicted training facts comes from selection under noise; one that needs predicted held-out facts comes from reading.
- **Error range:** verified facts corrupted at random with the measured confusion of each relation times 0, 0.25, 0.5, 1,
  1.5, 2 and 3 (wrong-or-unknown share capped at 0.9), 20 seeds each. 0 must give the verified count. 1 against the real
  grounder shows whether its errors behave like random ones.
- If the count is above 0 only with predicted facts, the report says in its summary that the errors make it.

## 7. Size of effect that 10 paired seeds can show
Ten grounders, each fitted on a bootstrap sample of training families, stand in for seeds. The smallest detectable
difference in log loss is (t(0.975, 9) + t(0.80, 9)) x SD / sqrt(10), with the family-clustered interval beside it. That
the spread carries over to Phase 2 is assumed, not measured.

## 8. Checks before any number is trusted
1. Verified facts through the full path give P1e's 0 and P1f's picks on its panel.
2. A planted tie with a separating held-out study is counted; adding a separating training study removes it.
3. A planted wrong fact changes the count where it must, through the same path.
4. Refuse to report if a relation has an empty class in training, a family crosses sides, a soft fit hasn't converged, or
   question counts differ between conditions.
5. Pilot on one query and one setting before the full run.

## 9. Not allowed
Changing the split, thresholds, error range, bank or readings after seeing counts in order to get disagreements; GPU;
language-model calls; Phase 2 training.

## Deviations
- 2026-12-30, code changed before the first count (the pilot), written down here just after it. Verified `classOf` facts
  now cover every candidate drug, including drugs only named in the text. With the study's own drugs only, `classOf`
  alone was exactly right on verified facts, because the table itself gave away which drugs are in the study. A planted
  case in `disagree.py` failed and showed this. The grounder's `classOf` targets already covered every named drug, so its
  predictions don't change.
- 2026-12-30, before the first count. `intArm` and `cmpArm` have opposite labels on a prompt's two arms, so one model
  serves both.
- 2026-12-30, after the first count. With verified facts the soft head already differs in many settings, on the short and
  on the long bank. P1e's 0 is a count over equally supported rules and matches the hard head only. The soft head's
  verified count is therefore shown as its own baseline, not as 0.
- 2026-12-30, after the first count. `threshold.py` is added as a diagnostic: it separates a change of the top rule from
  soft scores that only cross 0.5. It replaces no planned count. No setting, reading, bank or threshold was changed.
- 2026-12-30, after the first count. `margin.py` is added as a diagnostic: which rule the hard head picks and its lead in
  training errors, for the main grounder and the ten resampled ones. The reason is a thin lead on the long bank's outcome
  questions with predicted facts (3,810 errors against 3,814). It replaces no planned count.
- 2026-12-30, after the first count. The grounder's probabilities depend on the thread count. The main fit used 2 threads,
  and a second fit with 2 threads is byte-identical. A fit with 1 thread changes 350 of 49,736 arm-role values and 6 of
  37,302 label values between true, false and unknown. `reproduce.sh` therefore pins 2 threads for the main fit and 1 for
  the resampled ones. Sensitivity, count repeated on the 1-thread fit: the hard head's count stays 0 everywhere and no
  count on the long bank changes. On the short bank the soft head's counts change by at most 245 questions (outcomes)
  and 17 (classes), and the top rule changes in 1 of 60 soft settings.
