# P1h lock (commit B): 2 h values and every forecast, before any late outcome is opened

**5 of the 6 contrasts that separate the two tied gates have a forecast. They come from only 2 trials:** four rows from THC + CBD (NCT04360044) and one from sumatriptan + promethazine (NCT01814189). The two THC + CBD interaction rows are the same number in two orientations, and all four rows share arms, so they are not independent cases. The sixth, rizatriptan + caffeine (NCT00471952), has no 2 h value.

**How little can separate the rules.** The weakness-selected and neutral forecasts differ by at most 1.54 points (direct gain) and 1.91 points (interaction). Over the wide range of `PLAN.md` section 5 the largest difference on the grid is 2.62 and 2.70 points, and in parts of that range the two forecasts are equal. This is not evidence that weakness helps.

## What is locked

- All 13 contrasts: 9 have all five forecasts; 4 have none because a 2 h value is missing (caffeine-D, ketorolac-D, naproxen-I, naproxen-D). No trial was replaced.
- The forecasts are in `results/FORECASTS.md` and `results/forecasts.tsv`; the D4 sensitivity is in `results/SENSITIVITY.md`.
- The four other contrasts with a forecast (rofecoxib-D, tolfenamic-D, ibuprofen-D, acetaminophen-D) can't separate the two gates.

| Separating contrast | Early contrast | Weakness-selected | Neutral | Difference |
|---|---|---|---|---|
| thc-cbd-I1 = thc-cbd-I2 | -2.24 | 2.20 | 0.29 | 1.91 |
| thc-cbd-D1 (against THC) | 5.37 | 6.98 | 5.44 | 1.54 |
| thc-cbd-D2 (against CBD) | 11.12 | 11.16 | 9.62 | 1.54 |
| promethazine-D | 13.30 | 12.74 | 11.20 | 1.54 |

## The 2 h values

R1 is protocosmo, R2 is OmegaRunner2. They agree on all 20 arms: 12 with a value, 8 blank.

- **NCT01814189 is not a fully independent double reading.** R2 first left both arms blank; its reviewer quoted the two percentages and R2 then confirmed them in the source. The paper isn't linked to the registry number: it was matched by drugs and sponsor, and the registry's enrolment (350) differs from the paper's 242. Only percentages are printed, so the arithmetic can't be checked against counts.
- **NCT04360044:** the intention-to-treat counts are used, as the plan asks. The modified intention-to-treat counts are only noted; the plan has no sensitivity line for them, so none was added.
- **NCT00758836:** missing values were carried forward, not counted as failure. Events aren't printed, so the printed percentages are used.
- Both readers run the same model family, so their agreement is weaker than that of two unrelated readers.

`late_values.tsv` is blank in this commit. It isn't in `LOCK_SHA256SUMS`, because the last step fills it.
