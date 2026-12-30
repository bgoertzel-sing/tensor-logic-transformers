# Trial facts kit (P2b, step 1)

Rules, blind sheets and the 100 later-period trials for the missing trial facts (Gate 2 proposal, part g). No reading has been
done with it yet. No article text is in this repository; packets are in `/srv/hive-evidence/t-2026-12-30-tlt-p2b-trial-facts-kit/`.

- `RULES.md` reading rules (4 A4 pages as plain text); `TRIAL10.md` the ten-item trial that shaped them
- `RELATIONS.md` values that exist and are missing, and which relations may fail; `READERS.md` packets, times, who reads what
- `sample.py`, `ei/` the 20% family sample; `screen_later.py`, `later/` the 100 trials, 30 in reserve, every rejection with its reason
- `check_later.py` asserts E1 to E6, L1, L7 and L10; `canary_later.py` known-answer check of the screen; `fetch_xml.py` frozen XML files
- `build_ei_packets.py`, `build_later_packets.py`, `pack.py` blank packets, blindness checks, zips
- `trial_score.py`, `add_ei_polarity.py` format check, agreement, kappa, the 0.8 rule, gold; tests in `tests/test_trial_facts.py`

`./reproduce.sh` recomputes the sample, the trials and all packets offline and fails if any file here changes.

**Credit.** Evidence Inference 2.0 (Lehman et al. 2019; DeYoung et al. 2020, https://github.com/jayded/evidence-inference, commit
a661e8c): prompts, labels, texts and prompt-writing instructions. PubMed, PMC Open Access subset, ClinicalTrials.gov.
