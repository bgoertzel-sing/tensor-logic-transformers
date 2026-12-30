#!/bin/bash
# Rebuild the P2a count offline in a temporary folder and compare every output with the committed one.
#   gate2/reproduce.sh          everything, including the grounder and its ten resampled versions
#   gate2/reproduce.sh quick    from the stored grounder probabilities (checksums checked), without refitting
# P1E_EVIDENCE, P2A_EVIDENCE and P2A_TEXT override the input folders. One job at a time.
set -euo pipefail
cd "$(dirname "$0")"
mode=${1:-full}
here=$PWD
export P1E_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 OMP_NUM_THREADS=1
export P1E_EVIDENCE="${P1E_EVIDENCE:-/srv/hive-evidence/t-2026-12-29-tlt-p1e-drug-class-disagreement}"
stored="${P2A_EVIDENCE:-/srv/hive-evidence/t-2026-12-30-tlt-p2a-gate2-proposal}"
(cd "$P1E_EVIDENCE" && sha256sum --quiet -c SHA256SUMS) && echo "P1e inputs: checksums pass"
(cd results && sha256sum --quiet -c SHA256SUMS) && echo "committed results: checksums pass"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp -r ../census "$tmp/census"
mkdir -p "$tmp/gate2/results" "$tmp/ev"
cp ./*.py inputs.json "$tmp/gate2/"
cd "$tmp/gate2"
run() { echo "== $*"; python3 "$@" > "$tmp/log" 2>&1 || { tail -n 20 "$tmp/log"; exit 1; }; tail -n 1 "$tmp/log" | cut -c1-200; }
run inputs.py
run bank.py
run heads.py
if [ "$mode" = quick ]; then
  cp "$stored"/pred*.json.gz "$tmp/ev/"
  export P2A_EVIDENCE="$tmp/ev"
else
  export P2A_EVIDENCE="$tmp/ev"
  # the solver's last digits depend on the thread count: the stored main fit used 2 threads, the resampled ones 1
  export OMP_NUM_THREADS=2
  run grounder.py
  export OMP_NUM_THREADS=1
  for i in 0 1 2 3 4 5 6 7 8 9; do run grounder.py boot $i; done
fi
(cd "$tmp/ev" && sha256sum --quiet -c "$here/results/pred.SHA256SUMS") && echo "grounder probabilities: same as the stored ones"
run accuracy.py
run run.py main
run threshold.py
run run.py errors 20
run seeds.py
run margin.py
run tables.py
for f in accuracy.json count.json threshold.json error_range.json seeds.json margin.json TABLES.md; do cmp "results/$f" "$here/results/$f"; echo "same: $f"; done
echo "P2a count reproduced ($mode)"
