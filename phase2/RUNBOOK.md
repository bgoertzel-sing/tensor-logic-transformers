# Runbook for the pod (one page)

Run from the repository root. `D` is the folder with the finished trial facts, `W` an empty work folder, `B` is `biogpt`
or `pythia`. Every command can be repeated: finished parts are skipped and a stopped run resumes.

**0. Install and test on the pod, no GPU used**
```
pip install torch transformers==5.26.0 sacremoses numpy pytest   # needs Python 3.11 or later; on 3.10 use 5.20.2
python3 -m pytest -q tests/test_phase2.py          # all pass
phase2/dry_run.sh /tmp/p2c-dry                     # ends with "dry run finished"
python3 -m phase2 plan                             # parameters, disk (13.8 and 13.2 GB, cap 20), memory
```
**1. Files.** `D/train.jsonl` and `D/heldout/<panel>.jsonl` in the format at the top of `phase2/data.py`. The
new-family panel must be named exactly `new_family` (file `D/heldout/new_family.jsonl`, panel field `new_family`); pass
mark (b)3 and the weakness comparison read only that panel. Whoever puts them
there runs `python3 phase2/manifest.py D` once. Nobody opens `D/heldout` by hand after that.

**2. Time one run of each kind, then stop and read the total**
```
O="--data D --work W --base B"
python3 -m phase2 time $O --source verified   &&  python3 -m phase2 drop-cache --work W
python3 -m phase2 time $O --source predicted
```
Prints minutes per kind and "recomputed total for all 200 runs: ... within the limit". A base that isn't timed yet counts
as the slowest timed one. Limits are in `config.json` (`limit_gpu_hours`: 8 for timing, 80 in total). The 8 timing hours count
cumulatively over both bases and both fact sources. Above them `time` stops with exit code 3; to go on, raise
`limit_gpu_hours.timing` in `config.json` and repeat the same `time` command: it continues where it stopped, and runs
already finished stay valid (the GPU-hour limits are not part of the config checksum). Above the total, `run` refuses to
start. **Post the total before going on.**

**3. The other seeds** (the cache from step 2 is still there)
```
python3 -m phase2 run $O --source predicted   &&  python3 -m phase2 drop-cache --work W
python3 -m phase2 run $O --source verified    # prints "done <run>" 40 times; 60 with predicted facts
```
**4. Checks before held-out data**
```
python3 -m phase2 check $O                    # "B: PASS", or "B: STOP" with the reasons
```
On STOP nothing held-out can be opened. Don't change anything to make it pass: post the output.

**5. Held-out answers, once.** After this command, training and checks refuse to run again for that base.
```
python3 -m phase2 evaluate $O --source verified; python3 -m phase2 drop-cache --work W
python3 -m phase2 evaluate $O --source predicted; python3 -m phase2 drop-cache --work W
for e in W/eval/B/rule_hard-*.export.json.gz; do python3 -m phase2.replay $e ${e%.export.json.gz}.jsonl; done
```
Then steps 2 to 5 for the other base, and `python3 -m phase2 passmark --work W` (PASS or FAIL per base).
On the CPU at any time: `python3 -m phase2 f3b --data D --work W` (F3b head against the hard order; slow, reported only).

**To stop:** Ctrl-C or `kill`. What was done since the last save is lost: one pass over the data, or 50 of the
write-back's short passes. To free the disk: `drop-cache`.

**Not tested until the pod**
- the real weights and tokenizers. The code refuses to start if " yes" and " no" are not one token each;
- anything on a GPU: speed, memory (estimate: 11 GB) and whether real states fit 16-bit floats (it stops if not);
- real trial facts, passages above 512 tokens and studies with more than 32 entities (refused);
- the run lengths in `config.json`. They were set without any trial result. Changing one after step 2 means timing again.
