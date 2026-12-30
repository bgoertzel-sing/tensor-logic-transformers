#!/bin/sh
# End-to-end dry run on the CPU: tiny random models, made-up studies, every system and both fact sources.
# Nothing is downloaded and no GPU is used.   phase2/dry_run.sh <empty folder> [python]
set -eu
W=$1; PY=${2:-python3}
cd "$(dirname "$0")/.."
[ ! -e "$W/data" ] || { echo "$W is not empty"; exit 2; }
export CUDA_VISIBLE_DEVICES="" HF_HUB_OFFLINE=1
$PY -c "import sys; from phase2 import madeup; madeup.write(sys.argv[1], 24, 6, distinct=4)" "$W/data"
$PY phase2/manifest.py "$W/data" > "$W/manifest.txt"
P2="$PY -m phase2"; O="--config phase2/config_tiny.json --data $W/data --work $W/work"
for b in biogpt pythia; do
  echo "== $b"
  $P2 time $O --base $b --source verified
  $P2 drop-cache $O
  $P2 time $O --base $b --source predicted
  $P2 run $O --base $b --source predicted
  $P2 drop-cache $O
  $P2 run $O --base $b --source verified
  echo "-- held-out data before the checks (must be refused)"
  if $P2 evaluate $O --base $b --source verified; then echo "NOT REFUSED"; exit 1; fi
  $P2 check $O --base $b
  for s in verified predicted; do $P2 evaluate $O --base $b --source $s; done
  $P2 drop-cache $O
  for e in "$W"/work/eval/$b/*.export.json.gz; do
    printf '%s: ' "$(basename "$e" .export.json.gz)"
    $PY -m phase2.replay "$e" "${e%.export.json.gz}.jsonl"
  done
done
echo "== pass mark (random models: a FAIL is expected here)"
$P2 passmark $O || true
echo "dry run finished"
