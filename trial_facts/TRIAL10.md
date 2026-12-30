# Ten-item trial of the rules

Done on 2026-12-30 by protocosmo2, an AI agent, with the draft rules of commit b3b4c88. Items: `ei/trial10.tsv`, one prompt per article, from
training families outside the 20% sample, in seeded hash order (`trial10.py`). I searched each article for the passages
on the item and did not read every article from start to end. The values are in the evidence folder under
`not_for_readers/`. No packet existed yet.

| PMCID | what the draft left open | rule now |
|---|---|---|
| 3775615 | the two strings are two parts of one combined treatment | both strings get that arm; contrast is false; endpoint and time are unknown; polarity has its own rule |
| 4710520 | crossover: the strings describe the order of all treatments | the arms are the treatment conditions; an order string is `none`; contrast, endpoint and time are unknown; polarity has its own rule |
| 4713062 | continuous recording; I also took the polarity for unknown, which was a reading error (see below) | a recording is a window; read abstract, methods and results in full before searching |
| 4199615 | the strings name one factor of a 2 x 2 design; "no difference among the four trials" | a factor level is all cells with it; "no groups differed" covers every pair |
| 5749033 | changes inside each arm are reported beside the comparison of arms | a before-to-after change is not a comparison of arms |
| 5506697 | outcome worded as "improvement", while the score goes down | the direction follows the outcome string as worded |
| 5506697 | table cells run together without spaces | point from the row's name to its last number |
| 3050701, 5351968 | single dose or session: time from start or from the dose | `start` if the dose is the compared treatment; another named event keeps its name |
| 5466093, 3491047 | nothing | - |

## Comparison with the Evidence Inference majority
Made after the first fix of the rules, on these ten items only. It led to two more changes, before any packet was used.
- Polarity: 7 of 10 the same. In the other 3 I had `unknown` and the annotators `no difference`. For 3775615 and 4710520
  that follows from the rules, because the strings don't name two arms. For 4713062 I was wrong: the abstract says the
  two groups did not differ, and my word search missed it. The value file keeps my original answer. Hence the rule to
  read before searching.
- Evidence: of the 7 with the same polarity, 3 passages overlap, 3 don't, and 1 has no annotator offsets. The same
  result stands in several places, and the annotators often pointed at the abstract. Hence the rule to give up to 3 places.

- The two polarity differences that came from the rules would have lowered kappa for a reason that has nothing to do with
  reading: the annotators answered every prompt, the rules forbade it when an arm was unclear. So polarity no longer
  depends on arm and contrast. A fact is used in a question only if its contrast is gold too.

## Found later, while writing the format check
`receives` had no rule for a string that is no group, for an observed group, or for several arms together. Added before
any packet was used. The packets also got a format check, so a reader sees a missing value or pointer at once.

The rules were changed after the trial, so the trial does not show that two readers agree under the final text.
