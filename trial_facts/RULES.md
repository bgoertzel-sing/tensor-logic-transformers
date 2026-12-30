# Reading rules for the trial facts (P2b)

For every reader, first or second pass. Read only your packet: these rules, the article text and the blank sheet. Don't
look up the trial, other articles, Evidence Inference labels or another reader's sheet. Don't ask another reader. If a
rule doesn't settle a case, write `unknown` and say why in `note`. Never invent a rule. All examples are made up.

## Three values
- **true**: the article states it, or it follows from the article's own words without outside knowledge.
- **false**: the article states something that excludes it.
- **unknown**: the article is silent, unclear or contradicts itself, or the item can't be parsed. Silence is never false.

Some columns hold a value instead (an arm, a list, a time). A filled value means true for that value and false for the
other values of the same item. `unknown` means unknown for all of them.

**Read before you search.** Read the abstract, methods and results of each article in full, tables included. A word search
alone misses statements that use other words.

**Pointers.** Each value needs `start-end`: character offsets in the packet's text file, counted from 0, end not
included. Point at the shortest passage that settles the value, at most 3 passages joined by `;`. `view.py` prints
offsets. When a sheet is finished, `python3 trial_score.py check .` finds missing values and wrong formats. No pointer, no value: write `unknown`.
Only `none` and `unknown` have no pointer.
If your sheet has no `polarity` and `evidence` columns (packets `EI-A-...`), skip sections 6 and 7.

## 1. Arm identity (sheet `arms`, column `arm`)
An arm is a group of participants the article compares: a randomized group, a crossover condition, or an observed group.
First list the article's arms in the order the methods name them: A1, A2, ... Then give each string its arm.
- Same participants under the same treatment = same arm, whatever the wording, dose spelling or time point.
- Different dose, schedule or added drug = different arms, if the article reports them as separate groups.
- A string for several arms together: `A1+A2`. A string that is no group (an outcome, a time point): `none`.
- A string that fits two arms equally well: `unknown`.
- Crossover: the arms are the treatment conditions, not the orders. A string that describes an order of all treatments: `none`.
- Two strings that name parts of one combined treatment both get that arm.
- Factorial design: each cell is an arm. A string that names one factor level is all cells with it: `A1+A2`.

*Example 1.* Groups: drug X 5 mg, drug X 10 mg, placebo. "X 10 mg daily" is A2. "X" is A1+A2 if the article pools the
doses, otherwise `unknown`.
*Example 2.* "Control" and "usual care" in a two-group trial whose control group got usual care: both A2.

## 2. receives (sheet `arms`, column `receives`)
List every intervention that the article says the arm got as part of the compared regimen, joined by `;`, in the
article's words without dose. Placebo, sham and usual care are listed as such.
- Background care given to all arms alike is not listed, unless the string names it.
- Planned sequence or combination: list all parts. "A or B": write `A or B` as one entry.
- An intervention the article says the arm did not get is false. One it doesn't mention is unknown.
- Arm `none`, or an observed group without any treatment of its own: `none`. Arm `unknown`: `unknown`. Several arms
  (`A1+A2`): only what all of them got.

*Example 1.* "Both groups took metformin; one also took drug X, the other a matching placebo." A1: `drug X`. A2:
`placebo`. Metformin is not listed.
*Example 2.* String "drug X plus metformin" in the same trial: `drug X; metformin`, because the string names it.

## 3. contrast (sheet `prompts`, column `contrast`)
Does the article compare the intervention string's arm with the comparator string's arm on this outcome?
- **true**: it reports a test, an estimate or a statement on the difference between these two arms, in this direction
  or the reverse. **false**: it says the two were not compared, or both strings are the same arm. **unknown**: anything else, such as
  results for each arm without any comparison.
- A statement that no groups differed covers every pair: true. An overall test that is significant covers no pair.
- A change from before to after inside one arm is not a comparison of arms.
- If an arm is `none` or `unknown`: contrast, endpoint and time are `unknown`. If contrast is false: endpoint and time
  are `unknown`. If contrast is unknown but both arms are known: fill endpoint and time. Polarity has its own rule (6).

*Example 1.* "Pain was lower with X than with placebo (p = 0.01)", prompt X against placebo: true.
*Example 2.* Three arms, only a significant overall test reported: `unknown` for each pair.

## 4. endpointOf (sheet `prompts`, column `endpoint`)
Is the outcome string something the article measured for this contrast? **true**: yes, in the same or other words.
**false**: the article measured it but not in these arms, or says it was not measured. **unknown**: the string fits two
different measures or none.
- A composite and one of its parts are different endpoints. The same scale at another time is the same endpoint.

*Example 1.* "HbA1c change", article: "change in glycated haemoglobin": true.
*Example 2.* "Quality of life", article uses two scales with different results: `unknown`.

## 5. timeOf (sheet `prompts`, column `time`)
When was the outcome measured for this contrast? Write `<number> <unit> after <event>`.
- Units: `min h d wk mo y`. Write the article's own number and unit; the script converts min/h/d/wk and mo/y.
- Events: `start` (randomization, baseline or first treatment), `end` (last treatment), or a named event in one word:
  `surgery`, `birth`, `exercise`, `meal`, ... If no event is stated: `start`. After a single dose or session that is
  itself the compared treatment: `start`, not `dose`.
- `baseline` before treatment. `end of treatment` when only that is stated; if its length is given, write the number after `start`.
- A window, area under the curve, continuous recording or cumulative count: `0-28 d after start`. Time-to-event outcomes: the planned or median follow-up as window.
- Several times: the one named in the outcome string. If none is named: all times at which this contrast is reported,
  joined by `;`.
- `none` = you read the article and it states no time. `unknown` = a time is stated but it isn't clear which applies.

*Example 1.* "Weight at 6 months", 12-week treatment: `6 mo after start`.
*Example 2.* "Pain", reported at 2 and 24 hours after surgery: `2 h after surgery; 24 h after surgery`.

## 6. polarity (sheet `prompts`, column `polarity`)
The outcome in the intervention arm relative to the comparator arm: `increased`, `decreased`, `no difference`,
`unknown`. It is about the measured quantity, not about benefit.
- Fill it whatever you wrote for arm and contrast. If the strings don't name two separate arms, answer for the comparison
  the article reports between the groups the strings are taken from. If it reports none: `unknown`.
- `increased` or `decreased` needs the article to call the difference significant, or p < 0.05, or an interval that
  excludes no effect. If the article names its own threshold, that one counts.
- The direction follows the outcome string as worded. String "improvement in score" or "decrease in score": more
  improvement or a larger decrease is `increased`, even if the score itself is lower. String "score": lower is `decreased`.
- `no difference`: the article says so, or p is at or above the threshold. A numerical difference without a test: `unknown`.
- Several times and no time in the outcome string: the shared answer if all times agree, otherwise `unknown`.

*Example 1.* "Pain score 3.1 with X, 4.0 with placebo, p = 0.02": `decreased`.
*Example 2.* "Mortality was numerically lower with X (p = 0.21)": `no difference`.

## 7. evidenceSpan (sheet `prompts`, column `evidence`)
The offsets of the passages that state the result behind the polarity, each one sentence or one table row. Give every
place that states it, at most 3, in this order: results text, table row, abstract. Use the discussion only if none of
these states it. With polarity `unknown` it stays empty.
- Tables may be run together on one line: point from the row's name to its last number. A full stop in "vs." doesn't
  end a sentence.
- Two readers agree if any of their passages share at least one character. Copy offsets from `view.py`, never by counting.

*Example 1.* The result is in the abstract and in the results section: give both, the results section first.
*Example 2.* Only a table gives the numbers and p: point at the table row.

## 8. Later-period packets (`LP-...`) only
The texts are XML files: use `view.py`, whose offsets point into the XML file. `registry.tsv` lists each trial's
registered arms (A1, A2, ...) and outcomes (O1, O2, ...). It holds no results.
- **Arms:** use the registry's arm numbers, not your own. An arm the article reports but the registry doesn't list: `none`.
- **`registry_outcome`:** the O number that names the same measure as the outcome string, whatever its time. No match:
  `none`. Two equally good matches: `unknown`. The column `time` still comes from the article.
- **Curator A writes the prompts**, at most 5 per article: first the primary outcomes, then the others in the order the
  results section reports them. Each prompt has one outcome, one intervention and one comparator, and the article must
  report a comparison for it. With several arms, take the comparisons in the article's order.
- Word the outcome as the measured quantity, with its time if the article reports several. No result, direction,
  number or p value in any string. Write each arm string once in `arms.tsv` and use its S number in `prompts.tsv`.
- Leave unused rows blank. No comparison in the whole article: leave all rows blank and say so in your report. The trial
  is then replaced from the reserve list.
- **Curator B** gets the finished prompt texts and fills in everything else. B doesn't change, add or drop a prompt.

*Example 1.* "Drug X lowered HbA1c more than placebo at week 24 (p = 0.01)": outcome `HbA1c at week 24`, intervention
`drug X`, comparator `placebo`. Not `reduction in HbA1c`.
*Example 2.* Registry outcome O1 "Change in HbA1c, week 26"; the article reports HbA1c at week 24: `O1`, time
`24 wk after start`.
