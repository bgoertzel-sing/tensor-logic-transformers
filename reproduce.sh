#!/usr/bin/env bash
# One command for every number of tlt P1b (CPU; no network; no real data).
#   ./reproduce.sh [OUT_DIR]      (default: results)
# Runs the protocol pipeline, then the training-only diagnostics, under
# /usr/bin/time -v so wall time and peak memory are logged.
set -euo pipefail
cd "$(dirname "$0")"
OUT="${1:-results}"
mkdir -p "$OUT"
/usr/bin/time -v -o "$OUT/time_run_all.txt" python3 run_all.py --out "$OUT" > "$OUT/stdout_run_all.txt" 2>&1
/usr/bin/time -v -o "$OUT/time_diagnose.txt" python3 diagnose.py --out "$OUT" > "$OUT/stdout_diagnose.txt" 2>&1
python3 -m pytest -q > "$OUT/pytest.txt" 2>&1 || { cat "$OUT/pytest.txt"; exit 1; }
( cd "$OUT" && find . -type f ! -name SHA256SUMS ! -name 'time_*.txt' ! -name 'stdout_*.txt' ! -name pytest.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
grep -E "Elapsed|Maximum resident" "$OUT"/time_*.txt
tail -n 3 "$OUT/run.log"
