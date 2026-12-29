# P1h plan: casewise forecasts for the new trials (commit A, fixed before any 2 h value)

**How little can separate the rules.** The weakness-selected and neutral forecasts can differ by at most **1.54 points** (direct gain) and **1.91 points** (interaction). Their absolute errors can't differ by more. Over the wide range of section 5 the largest difference on the grid is 2.62 points (direct) and 2.70 points (interaction), and in parts of that range the two forecasts are the same.

This is a casewise report on a handful of trials. It is not evidence that weakness helps, and it gives no average and no test. "Ours" marks a choice the paper or order leaves open. "Paper" is Goertzel, Weakness-guided ILP transformer heads (not included here).

## 1. Trials

Rule: a trial is in if the census's committed design fields let us read the randomised arms and a 2 h pain-freedom endpoint. An unreadable late endpoint doesn't exclude it: the trial then gets a forecast and may end up not scored (ours). Development-pair trials stay out. Decisions and reasons for all 13 are in `trials.tsv`: 7 in, 6 out. The arms and orientation of the 13 contrasts are in `contrasts.tsv`.

- **Tied gates give different forecasts:** rizatriptan + caffeine (NCT00471952), THC + CBD (NCT04360044), sumatriptan + promethazine (NCT01814189).
- **Tied gates agree, so the trial can't separate them:** metoclopramide + ketorolac (NCT01596166), rizatriptan + naproxen (NCT04384367), rizatriptan + rofecoxib or tolfenamic acid (PMID 15222892), telcagepant + ibuprofen or acetaminophen (NCT00758836).

## 2. Contrasts

- **Direct gain D** = combination minus base alone. **Interaction I** = combination - base - adjunct + placebo. In points (percent x 100 scale). Four-arm trials give both.
- **Orientation:** the base is the drug given alone in the control arm; in a four-arm trial, the triptan. THC + CBD has no triptan, so both orientations are shown. The interaction is the same number either way; the direct gains have different controls. Neither orientation is preferred after the fact.
- **Two adjuncts sharing one control** stay two contrasts, because the drugs differ. They are marked as sharing a control and never counted as independent. Several doses of the same adjunct in one trial are pooled by summing events and patients, with the control counted once.
- **Crossover trials:** the percentage per arm over all treated attacks, all periods, as the paper did for Bigal. No pairing, period or carry-over correction. The forecast is a point value, so pairing doesn't change it.
- An extra placebo arm in an add-on trial isn't used.

## 3. Values the readers supply

- **Early endpoint:** no headache pain 2 h after the study dose. "Complete headache relief at 2 h" is accepted as the same (NCT01814189). Pain relief (reduction to mild) is not. Other times are not substitutes.
- **Late endpoint, first available level, the same level for all arms of a trial:**
  - L1: pain free at 2 h and continuously to 24 h, without rescue or further study medication.
  - L2: sustained pain freedom to 24 h, or pain free at 24 h, where the report leaves out one or more parts of L1 (continuity, 2 h pain freedom or the rescue rule). The reader notes which.
  - L3: number pain free at 2 h minus those with recurrence by 24 h.
  - 25 h counts as 24 h for NCT01596166 (census D7). 48 h values are not substitutes.
- **Analysis set:** the report's main efficacy set (intention to treat, or all treated attacks with data), missing counted as failure where the report offers that. Early and late values should use the same set; the reader notes any difference.
- **Form:** events and n if printed, otherwise the printed percentage. Raw values before model-adjusted ones; adjusted arm percentages only if nothing else is printed, with a note. Values are not measured off unlabelled figures (ours).
- **Not published:** if any arm of a contrast has no 2 h value, that contrast has no forecast. If any arm has no late value, it isn't scored. Nothing is imputed, no author is contacted, no arm or endpoint is swapped.
- **Two readers:** counts must match exactly; a printed percentage matches within its rounding. If they disagree at 2 h, a forecast is shown for each. If only one reader has a value, the forecast is shown and flagged. If they disagree on a late value, or only one has it, the contrast is reported as not settled.

## 4. Forecasts

Forecast = 0.72622 x early contrast + correction (paper Eq. 15). Each correction depends only on the drug pair and the development data, so all are already in `results/corrections.tsv`. Code: `model.py`, on the census's `gates.py`, `classes.py` and `dev_data.py`. Development pairs have equal weight.

| Name | Correction |
|---|---|
| weakness | the shortest best-fitting gate with the greatest coverage; now "adjunct is not acetaminophen" |
| neutral | mean over all shortest best-fitting gates in the same grammar; now that gate and "adjunct is an NSAID" |
| unconditional | mean residual of the three development pairs, cut at zero, always applied |
| class_pooling | mean residual of development pairs whose adjunct shares an ATC level-3 class; if there is none, the unconditional one |
| mechanism (**ours**) | mean residual of development pairs with an anti-inflammatory adjunct, applied when the new adjunct is anti-inflammatory: ATC M01A (NSAIDs) or H02A (systemic corticosteroids); otherwise zero |

- The paper doesn't define the mechanism-based rule. Cannabidiol, THC, caffeine and promethazine count as not anti-inflammatory here, because the rule goes by ATC class and not by pharmacological argument.
- The class_pooling fallback is inferred: with it, the paper's three-pair pooling error comes out at 2.51 (paper 2.55); with zero instead it would be 1.23.
- If coverage ties, the weakness forecast is the mean over the tied gates.
- Check: the code gives the paper's Table 7 forecasts for dexamethasone, 5.53, 7.07, 8.61 and 7.20 (`test_casewise.py`).

## 5. Sensitivity to census deviation D4

The residuals of sumatriptan + naproxen and rizatriptan + acetaminophen are derived from fits the paper reports, not from arm data. The acetaminophen pair's direct residual, left open by the census, follows from the unconditional 1.67 in Table 7. Rizatriptan + meloxicam uses exact counts and isn't varied. Two ranges, both residuals moved together on a grid:

- **Rounding:** what the printed digits allow.
- **Wide:** value plus or minus 1.96 standard errors.
  - Sumatriptan + naproxen: the standard error of the meloxicam trial's residual (paper Eq. 17). This is probably too wide, since three trials stand behind that pair.
  - Rizatriptan + acetaminophen: 6.5 points (direct), the value at which our simulation comes closest to the paper's 52.5% reselection of the NSAID gate. For the interaction it is scaled by the meloxicam trial's ratio of the two standard errors. This is a calibration and not a measured error.

`results/SENSITIVITY.md` gives, per contrast, each forecast's range and how often the weakness correction switches on or off, and lists where the tie breaks. The nearest break: the acetaminophen pair's residual rising above 1.39 (direct) or 1.72 (interaction), where the always-on gate wins and the weakness-selected and neutral forecasts become equal. Shares of the grid are not probabilities.

## 6. Scoring

`score.py` reads the locked forecasts and `late_values.tsv`, and never refits. Per contrast it gives the absolute error of all five forecasts and the difference weakness minus neutral. Contrasts where the tied gates agree are labelled as not separating them. The late values are opened once, by two other workers, after the lock passes review.

## 7. Blinding

- Decisions used only the committed files of `clinical_census/`. No record, abstract or article of a new trial was opened, and no search was run.
- The forecaster is a language model whose training data may include published reports of these trials; those with a linked or listed publication are NCT04360044, NCT00758836 and PMID 15222892. No result was used for any choice. Exposures go to `exposures.tsv` without the value.

## 8. What stays fixed

Everything listed in `FIXED_SHA256SUMS` is fixed at commit A. Commit B may add the 2 h values, the generated forecasts and the lock's checksums. Any other change is listed in a new `DEVIATIONS.md`. `./rerun.sh` recomputes everything offline and compares.
