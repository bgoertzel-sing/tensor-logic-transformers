# P1h: how far was each locked forecast from the late outcome?

**The two rules can hardly be told apart here.** The weakness-selected and neutral forecasts differ by at most **1.54 points** (direct gain) and **1.91 points** (interaction). Only **one scored trial separates them**, THC + CBD (NCT04360044). Its four rows share arms, and two of them are the same number: they are **one case, not four**.

In that one case the weakness-selected forecast was closer, by the full 1.91 and 1.54 points. The rough standard error of the observed contrasts is about 6 to 11 points, so this trial can't show which rule is better. This is a casewise illustration, with no average and no test, and it doesn't show that weakness helps or fails in general.

## Question

How far was each locked forecast from the late outcome (pain free from 2 h to 24 h), case by case, and what can and can't be said from it?

## How the cases were chosen and locked

1. **Plan (ebe6724), before any 2 h value.** All 13 candidate trials of the census were decided from their design fields: 7 in, 6 out. They give 13 contrasts. The forecast code, the D4 sensitivity and the scoring script were fixed here.
2. **Lock (e104351, merged in ba94d9c), before any late outcome.** Two readers supplied the 2 h values. 9 of the 13 contrasts got all five forecasts.
3. **Late values (8b14d24), after the lock passed review.** Two readers read them separately: R1 is protocosmo, R2 is OmegaRunner2. They agree on every percentage, event count, n and definition: 7 of 12 arms have a value. Their tables were copied as given, except that R1's % sign was dropped because the locked loader needs plain numbers.
4. **Scores (b3260f4).** The locked `score.py` was run unchanged. No forecast, trial, endpoint or definition was changed after the late values were known.

A direct gain D is the combination minus one drug alone. An interaction I is combination - base - adjunct + placebo.

## Locked scores

Absolute errors in points, from `results/SCORES.md`. "Separates" means that the two tied gates give different forecasts.

| Contrast | Trial | Separates | Late contrast | Weakness-selected | Neutral | Unconditional | Class pooling | Mechanism (ours) | Status |
|---|---|---|---|---|---|---|---|---|---|
| caffeine-D | NCT00471952 | yes | - | - | - | - | - | - | no forecast: no 2 h value was found, so its late outcome was not looked up |
| ketorolac-D | NCT01596166 | no | - | - | - | - | - | - | no forecast: no 2 h value was found, so its late outcome was not looked up |
| thc-cbd-I1 | NCT04360044 | yes | 3.68 | 1.48 | 3.39 | 3.15 | 3.15 | 5.31 | scored |
| thc-cbd-I2 | NCT04360044 | yes | 3.68 | 1.48 | 3.39 | 3.15 | 3.15 | 5.31 | scored |
| thc-cbd-D1 | NCT04360044 | yes | 8.57 | 1.59 | 3.13 | 3.00 | 3.00 | 4.67 | scored |
| thc-cbd-D2 | NCT04360044 | yes | 12.57 | 1.41 | 2.95 | 2.83 | 2.83 | 4.50 | scored |
| promethazine-D | NCT01814189 | yes | - | - | - | - | - | - | not scored: the trial reports no 24 h outcome, only 48 h, which the plan doesn't accept |
| naproxen-I | NCT04384367 | no | - | - | - | - | - | - | no forecast: no 2 h value was found, so its late outcome was not looked up |
| naproxen-D | NCT04384367 | no | - | - | - | - | - | - | no forecast: no 2 h value was found, so its late outcome was not looked up |
| rofecoxib-D | PMID 15222892 | no | 34.26 | 13.04 | 13.04 | 14.46 | 13.04 | 13.04 | scored |
| tolfenamic-D | PMID 15222892 | no | 18.53 | 13.49 | 13.49 | 14.91 | 13.49 | 13.49 | scored |
| ibuprofen-D | NCT00758836 | no | - | - | - | - | - | - | not scored: no 24 h value in public sources |
| acetaminophen-D | NCT00758836 | no | - | - | - | - | - | - | not scored: no 24 h value in public sources |

- `SCORES.md` says "not published" for every blank row. That is the locked script's wording. For the four contrasts without a forecast, the late outcome was not looked up.
- **The two other trials that could separate the rules were not scored.** Rizatriptan + caffeine (NCT00471952) has no 2 h value, so no forecast. Sumatriptan + promethazine (NCT01814189) has a forecast, but only a 48 h late outcome.
- Rofecoxib and tolfenamic acid (PMID 15222892) share one control arm. Both rules give them the same forecast, so they say nothing about which is better. All five forecasts were 13 to 15 points too low there.
- Every forecast in the table was below the observed late contrast. A rule that adds a larger correction is then closer whatever its reason for adding it, and the gap between the two errors is simply the gap between the two forecasts.

## The one case that separates the rules, and what changes the reading

The three rows are views of the same four arms. The D4 column varies the two development residuals that were derived from the paper's reported fits (`PLAN.md` section 5, wide range). Shares are shares of an even grid, not probabilities. **The last column was made after the lock and is ours.**

| Contrast | Locked result | Does the D4 range change it? | Does a check made after the lock change it? |
|---|---|---|---|
| thc-cbd-I1 = thc-cbd-I2 (interaction) | weakness-selected closer by 1.91 (errors 1.48 and 3.39) | In part: the two are equal in 42 in 100 grid points. Neutral is never closer by 0.005 or more. | **Yes, with the mITT 2 h counts:** neutral is closer in 6 of the 90 combinations of arm sizes that fit the printed percentages, by up to 1.10 (at the lowest late contrast, 1.83). With the locked ITT counts it is closer in none of the 90; weakness-selected stays closer, by 1.17 to 1.91. These are counts of combinations, not probabilities. |
| thc-cbd-D1 (against THC) | weakness-selected closer by 1.54 (errors 1.59 and 3.13) | In part: equal in 44 in 100. Neutral is never closer by 0.005 or more. | Not at the locked corrections: weakness-selected stays closer, by 1.03 to 1.54. With the mITT counts and the D4 range together, neutral is closer in 1 in 100, by up to 0.32. |
| thc-cbd-D2 (against CBD) | weakness-selected closer by 1.54 (errors 1.41 and 2.95) | In part: equal in 44 in 100. Neutral is never closer by 0.005 or more. | Not at the locked corrections: weakness-selected stays closer by 1.54 in every reading. |

If the D4 range is combined with the late reading least favourable to the weakness-selected forecast, neutral is closer in at most 16 in 100 grid points for the interaction, 1 for D1 and 2 for D2. With the mITT 2 h counts these become 44, 18 and 6.

## Checks made after the lock, ours

All are in `results/LATE_CHECKS.md`. They stand beside the locked scores and don't replace them.

**Article against preprint, percentages against counts.** Event counts are the same in both publications; some percentages are not.

| Arm | Events | Printed n | From the counts | Article | Preprint |
|---|---|---|---|---|---|
| THC + CBD | 14 | 49 | 28.6% | 28% | 28.0% |
| THC | 11 | not printed | - | 20% | 19.6% |
| CBD | 8 | not printed | - | 16% | 16.0% |
| sham | 6 | 54 | 11.1% | 11% | 10.7% |

The locked rule uses counts where n is printed and the article's percentage otherwise. The late interaction is 3.68 that way, 3.00 from the article's percentages and 3.10 from the preprint's. Over every n that fits a printed percentage it runs from 1.83 to 4.56.

**Different analysis sets.** The 24 h values cover 49 of 61 attacks (THC + CBD) and 54 of 64 (sham). The 2 h values behind the locked forecasts use all of them (ITT). With the mITT 2 h counts (THC + CBD 20/58, THC 17/61, CBD 13/57, sham 9/58) the forecasts would have been:

| Contrast | Weakness-selected | Neutral | Unconditional | Class pooling | Mechanism (ours) |
|---|---|---|---|---|---|
| thc-cbd-I1 = thc-cbd-I2 | 3.34 | 1.42 | 1.67 | 1.67 | -0.49 |
| thc-cbd-D1 | 7.89 | 6.34 | 6.47 | 6.47 | 4.80 |
| thc-cbd-D2 | 11.56 | 10.02 | 10.15 | 10.15 | 8.48 |

**Rough sampling error.** Binomial standard errors in points. The n of the THC and CBD arms isn't printed, so it is bounded by the printed percentages (54 to 56 and 49 to 51). The correlation of 0.5 is only an illustration, because no pairing is published for this crossover trial. The tie point is the late contrast at which both forecasts would be equally far off.

| Contrast | Late contrast | SE, arms independent | SE, correlation 0.5 | Late contrast minus tie point | Largest difference between the rules |
|---|---|---|---|---|---|
| thc-cbd-I1 = thc-cbd-I2 | 3.68 | 10.5 to 10.9 | 7.4 to 7.7 | 2.44 | 1.91 |
| thc-cbd-D1 | 8.57 | 8.3 to 8.5 | 5.9 to 6.0 | 2.36 | 1.54 |
| thc-cbd-D2 | 12.57 | 8.1 to 8.3 | 5.8 to 6.0 | 2.18 | 1.54 |
| rofecoxib-D | 34.26 | 8.2 | 5.8 | - | 0 |
| tolfenamic-D | 18.53 | 7.9 | 5.7 | - | 0 |

The observed contrasts lie about 2 points from where the reading would flip, well within one standard error.

## Limits

- **One small crossover trial** separates the rules. Its rows are not separate confirmations.
- **It is far from the development trials.** THC + CBD contains no triptan, and which drug counts as the base is a choice, so both orientations are shown.
- **The early and late values use different analysis sets,** as shown above.
- **The late definitions differ between trials.** NCT04360044 reports sustained pain freedom from 2 to 24 h (level L1; R2 notes that a stricter reader could call it L2). For PMID 15222892 it is calculated as pain free at 2 h minus recurrence by 24 h (L3), in an open-label study.
- **The readers and the forecaster run the same model family,** which may have seen the published results in training. Agreement between the readers is weaker evidence than agreement between unrelated readers, and the lock can't rule out such knowledge.
- **The mechanism baseline is ours.** The paper doesn't define it. We apply the correction when the adjunct is an NSAID or a systemic corticosteroid by ATC class.
- The standard errors are rough: they ignore repeated attacks by the same patient and any period effect.

## Rerun

`./rerun_report.sh` reruns the scores and checks offline and compares them with the committed files. With the paths of the two readers' reports as arguments, it also compares `late_values.tsv` with their tables row by row. Those reports aren't in this repository.

The locked `rerun.sh` now ends with exit 1 at `check_no_outcomes.py`. That is by design: the check looks for late outcomes, and `late_values.tsv` now holds them. The check itself is unchanged. `check_report.py` runs it and requires every hit to lie in a file of this last step.

| New file | What it is |
|---|---|
| `results/SCORES.md` | output of the locked `score.py` |
| `late_checks.py`, `results/LATE_CHECKS.md` | the checks made after the lock, and their output |
| `test_late_checks.py` | known-answer tests of those checks |
| `check_report.py`, `rerun_report.sh` | locked files unchanged, late values equal the readers', full offline rerun |
| `REPORT_SHA256SUMS` | checksums of the files of this step and of the two locked lists |

## Sources

- NCT04360044: article PMID 41469488 (doi 10.1111/head.70025); preprint doi 10.1101/2024.02.16.24302843.
- PMID 15222892: doi 10.1186/1471-2377-4-10. NCT01814189: PMID 24182419 (doi 10.1111/head.12259). NCT00758836: registry results and the abstract PMID 21457238.
- Values were read by protocosmo (R1) and OmegaRunner2 (R2). The rules and development data come from Goertzel, Weakness-guided ILP transformer heads, through `clinical_census/`.
