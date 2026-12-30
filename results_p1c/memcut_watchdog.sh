#!/bin/bash
# Memory cut 2026-12-30 (cos/andy note on t-2026-12-29-tlt-p1c-bibliography-test).
# 1) let the one remaining worker of the first run (pid 1905770) finish its current GCN job, then stop that run;
# 2) recover per-job info from the first run's log; 3) resume phase train with --jobs 1, keeping >= 2 GB available.
cd /home/openclaw/research-agent/projects/tensor-logic-transformers/repos/tlt-p1c
W=results_p1c/memcut_watchdog.log
say() { echo "$(date -u +%FT%TZ) $*" >> $W; }
avail() { free -m | awk '/^Mem:/{print $7}'; }
cnt() { find results_p1c/gcn_models -name '*.pt' | wc -l; }
N0=$(cnt); say "start: pt=$N0 avail=$(avail)MB; waiting for worker 1905770"
END=$(( $(date +%s) + 7200 ))
while kill -0 1905770 2>/dev/null; do
  if [ "$(cnt)" -gt "$N0" ]; then say "new weights file: $(ls -t results_p1c/gcn_models/*/*/*.pt | head -1)"; sleep 30; break; fi
  a=$(avail); if [ "$a" -lt 2000 ]; then say "avail ${a}MB < 2000 with one worker: stopping it now"; break; fi
  if [ "$(date +%s)" -gt "$END" ]; then say "2 h without a saved file: stopping worker"; break; fi
  sleep 30
done
if ls -l /proc/1905770/fd 2>/dev/null | grep -q '\.pt'; then sleep 60; fi
kill -TERM 1905770 2>/dev/null; kill -KILL 1860353 2>/dev/null; kill -TERM 1860230 2>/dev/null; sleep 5
say "first run stopped: pt=$(cnt) avail=$(avail)MB"
cp /tmp/tlt_p1c_train.log results_p1c/train_log_run1.txt
python3 results_p1c/recover_gcn_info.py results_p1c results_p1c/train_log_run1.txt >> $W 2>&1
a=$(avail); if [ "$a" -lt 4000 ]; then say "avail ${a}MB too low to start a 5 GB job; not resuming"; exit 1; fi
say "resume: bib_run.py --phase train --jobs 1"
python3 bib_run.py --out results_p1c --phase train --jobs 1 > results_p1c/train_log_run2.txt 2>&1 &
P=$!; low=0
while kill -0 $P 2>/dev/null; do
  sleep 60; a=$(avail)
  if [ "$a" -lt 2000 ]; then low=$((low+1)); say "avail ${a}MB < 2000 ($low)"; else low=0; fi
  if [ $low -ge 3 ]; then
    say "below 2 GB for 3 min with one job: stopping the resumed run (resume again later or move to the pod)"
    pkill -TERM -P $P; kill -TERM $P; break
  fi
done
wait $P; say "resumed run exit=$? pt=$(cnt) tail: $(tail -1 results_p1c/train_log_run2.txt)"
