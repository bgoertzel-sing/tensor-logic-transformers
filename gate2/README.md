# P2a: how often do weakness on and weakness off answer differently with predicted facts?

A CPU-only count that comes before any Phase 2 GPU time. No model of Phase 2 is trained and no language model is called.
The plan was committed before the count (`PLAN.md`; later changes are listed there under "Deviations").

```
gate2/reproduce.sh          # everything, offline, including the stand-in grounder
gate2/reproduce.sh quick    # from the stored grounder probabilities
```

| path | what |
|---|---|
| `PLAN.md` | rule space, grounder, folds, breadth readings, error range, checks |
| `facts.py`, `inputs.py`, `inputs.json` | P1e's verified facts and split, unchanged; pinned digest of the article texts |
| `grounder.py` | stand-in grounder: TF-IDF and logistic regression, out of fold for training families |
| `accuracy.py` | its accuracy per relation and kind of shift; checks which families the held-out fit used |
| `bank.py` | short rule bank (one or two literals) on true / false / unknown facts |
| `heads.py` | hard and soft selection, breadth readings, long rule bank; must reproduce every P1f pick |
| `disagree.py`, `run.py` | the count, planted cases, two by two (verified or predicted facts), range of error rates |
| `threshold.py` | separates a change of the top rule from soft scores that only cross 0.5 |
| `seeds.py` | smallest detectable difference, with ten resampled grounders in place of seeds |
| `margin.py` | which rule the hard head picks, and its lead in training errors, for all eleven grounders |
| `tables.py`, `results/` | `results/TABLES.md` and the result files, with checksums |
| `PROPOSAL.md` | the Gate 2 proposal |

The article texts and the grounder's probabilities stay outside the repository; `reproduce.sh` checks both by checksum.

## Limits
- The grounder is a stand-in. Its errors are not those of the Phase 2 grounder, so the count is repeated over a range of
  error rates.
- The list of drug names comes from P1e's mapping, which also covers drugs of held-out families. It gives names only.
- The later-period panel does not exist yet and is not counted.

## Credit
Facts, split, questions and Eq. 12 programs: P1e and P1f (`census/`), which build on the P1a census. Data: Evidence
Inference 2.0, PubMed records, RxNorm and RxClass (ATC). Libraries: NumPy, SciPy, scikit-learn. The selection formulas
follow the ILP-heads paper, which is not included here.
