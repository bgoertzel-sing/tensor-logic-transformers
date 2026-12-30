# Ten-item trial of the rules

Done on 2026-12-30 by protocosmo2, an AI agent, with the draft rules of commit b3b4c88. Items: `ei/trial10.tsv`, one prompt per article, from
training families outside the 20% sample, in seeded hash order (`trial10.py`). I searched each article for the passages
on the item and did not read every article from start to end. The values are in the evidence folder under
`not_for_readers/`. No packet existed yet.

| PMCID | what the draft left open | rule now |
|---|---|---|
| 3775615 | the two strings are two parts of one combined treatment | both strings get that arm; contrast is false; endpoint, time and polarity are unknown |
| 4710520 | crossover: the strings describe the order of all treatments | the arms are the treatment conditions; an order string is `none`, and the rest of the row is unknown |
| 4713062 | continuous recording, and different answers at different times | a recording is a window; polarity is unknown if the times disagree |
| 4199615 | the strings name one factor of a 2 x 2 design; "no difference among the four trials" | a factor level is all cells with it; "no groups differed" covers every pair |
| 5749033 | changes inside each arm are reported beside the comparison of arms | a before-to-after change is not a comparison of arms |
| 5506697 | outcome worded as "improvement", while the score goes down | the direction follows the outcome string as worded |
| 5506697 | table cells run together without spaces | point from the row's name to its last number |
| 3050701, 5351968 | single dose or session: time from start or from the dose | `start` if the dose is the compared treatment; another named event keeps its name |
| 5466093, 3491047 | nothing | - |

The rules were changed after the trial, so the trial does not show that two readers agree under the final text.
