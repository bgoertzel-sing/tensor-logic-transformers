# Census for the clinical replication (P1g)

Task t-2026-12-29-tlt-p1g-clinical-replication-census. How many new, independent trial contrasts separate the
weakness-selected gate from an equally short, equally fitting one? No training, no forecasts, no late outcome opened.

Rerun offline from the saved design table: `clinical_census/rerun.sh`

| File | What it does |
|---|---|
| `DESIGN.md` | rules fixed before the search, with every later deviation dated |
| `gates.py`, `dev_data.py`, `reproduce_paper.py` | gate language, development residuals, reproduction of paper 7.2 and 7.3 |
| `classes.py`, `cache/` | ATC classes from the public NLM RxClass service, cached; adapted from `census/rxnav.py` |
| `search.py`, `search_manifest.json` | blinded, design-only search; counts and hashes of the extracts, which are not committed |
| `screen.py`, `contrasts.py` | candidate screens; need the extracts |
| `pubmeta.py`, `cache/pubmeta.json` | publication types, MeSH and chemicals of the PubMed records (no title or abstract); check that every combination trial has a row (D10) |
| `design_table.tsv` | every trial with status and reason; the only input of the count besides classes and development data |
| `census_count.py` | main count and upper bound, kept apart; writes `results/` |
| `check_no_outcomes.py`, `exposures.tsv` | scripted check for result-like tokens; log of what was seen |
| `dev_rows.py` | row filter used once for the open development trials (D2); it found no rows |

Design data: ClinicalTrials.gov, PubMed and PMC. Development data: the paper and the FDA review of NDA 215431.
