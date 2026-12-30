# Relations: what exists, what is missing, what has to be read

Counts are for the readable Evidence Inference (EI) items: 3,331 articles, 12,735 prompts, 8,625 distinct arm strings
(8,646 before HTML codes are decoded). Sample for pass B: 660 articles, 2,523 prompts, 1,706 strings. Not readable, and
unknown everywhere: 8 articles without text, 8 retracted, 25 without a family id (130 prompts).
Later-period panel: 100 trials, at most 5 prompts and 10 strings each, read in full by curators A and B.

| relation | values that exist | made by | missing | to read, EI pass A / pass B | later panel, A and B each |
|---|---|---|---|---|---|
| arm identity | none for EI strings. P1d tied registry arms to article passages in 148 kept families (27 in the sample) | P1d: protocosmo2, an AI agent | all strings | 8,625 / 1,706 strings | up to 1,000 strings |
| receives | drug names matched in 3,102 of 8,646 strings, 53 ambiguous, 5,491 without a drug | P1e: script and RxNorm, from the string alone | reading in the article, non-drug treatments, pointers | 8,625 / 1,706 strings | up to 1,000 strings |
| contrast | the prompt implies one, nobody checked it | EI prompt writers | all, with pointers | 12,735 / 2,523 prompts | up to 500 prompts |
| endpointOf | the outcome string only | EI prompt writers | all, with pointers | 12,735 / 2,523 | up to 500 |
| timeOf | none. About 1 outcome string in 10 contains a time expression (1,249 of 12,865) | - | all, with pointers | 12,735 / 2,523 | up to 500 |
| polarity | 12,435 known, 300 unknown | EI annotators, majority of valid rows | nothing for pass A | 0 / 2,523 | up to 500 |
| evidenceSpan | 12,204 prompts with offsets | EI annotators | 231 known polarities without offsets | 0 / 2,523 | up to 500 |

Not read by anyone: reportOf and armOf follow from the ids and the arm list; classOf comes from RxNorm and RxClass (B3.2).
P1d and P1e values are not used as pass A. They were made for other units and without these rules, so pass A reads anew.

## Which relations may not be reliable enough
1. **evidenceSpan will probably fail the 0.8 rule on EI.** Where two EI annotators gave the same label, their passages
   overlap in 5,795 of 8,412 pairs (0.69, outside the sample). Chance agreement is near 0, so kappa would be near 0.69. The rules now ask
   pass B for up to 3 places, which should help, but this is not measured. If it fails: every evidence pointer is
   unknown, and "a source pointer for every gold fact" (Gate 2 proposal, part g) can't be met for polarity. Q1 can still be
   asked, because polarity is scored separately.
2. **contrast and endpointOf can fail although readers rarely differ.** If 95% of the values are "true", kappa 0.8 needs
   98.1% agreement; at 98% it needs 99.2%. If contrast fails, Q1 can't be asked. If endpointOf fails, neither Q1 nor Q3
   can. The protocol's rule is unchanged; `trial_score.py` prints agreement and the largest share beside kappa.
3. **timeOf is open.** No value exists, so no estimate either. If it fails, Q3 can't be asked. Q1 and Q2 don't need it.
4. **receives** is compared as free text. Different names for one drug count as a disagreement. If it fails, Q2 can't be asked.
5. **Text limits.** EI text files run table cells together and have no figures. A value shown only in a figure is unknown.
