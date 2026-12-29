# Casewise forecasts for the clinical replication (P1h)

Start with `PLAN.md`. Offline rerun: `./rerun.sh`. Built on `clinical_census/` (P1g): gates, ATC classes (NLM RxClass), development data (the paper; FDA review of NDA 215431).

| File | What it is |
|---|---|
| `trials.tsv`, `contrasts.tsv` | decision for all 13 trials; arms and orientation of each contrast |
| `model.py`, `forecast.py`, `score.py` | five forecasts, their table, casewise scores |
| `sensitivity.py` | sensitivity to census deviation D4 |
| `early_values.tsv`, `late_values.tsv` | the readers' values; empty until supplied |
| `results/` | generated tables |
| `exposures.tsv` | log of accidental exposures, never the value |
