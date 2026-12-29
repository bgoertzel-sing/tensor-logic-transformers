#!/usr/bin/env bash
# F3a amendment of tlt P1b (docs/F3a_PLAN.md): selection on training graphs,
# extra constructed tasks, final run on new held-out graphs, before/after, arm_d2.
#   ./reproduce_f3a.sh            (needs results/ of c7e8055, i.e. ./reproduce.sh results first)
# CPU only; about 1 h selection (7 parallel processes) + 25 min final run on 8 cores.
set -euo pipefail
cd "$(dirname "$0")"
SEL=results_f3a_select
OUT=results_f3a
mkdir -p "$SEL" "$OUT"
for s in S0 S1 S2 S3 S4 S5 S6; do
  python3 select_f3a.py --run results --out "$SEL" --settings $s --threads 1 > "$SEL/log_$s.txt" 2>&1 &
done
wait
python3 summarize_f3a.py --sel "$SEL" > /dev/null
CHOSEN=$(python3 -c "import json;print(json.load(open('$SEL/selection.json'))['chosen'])")
test "$CHOSEN" != "None"
for s in S0 "$CHOSEN"; do
  python3 select_f3a.py --run results --out "$SEL" --extra --settings $s --threads 1 >> "$SEL/log_extra_$s.txt" 2>&1 &
done
/usr/bin/time -v -o "$OUT/time_run_all.txt" python3 run_all.py --out "$OUT" --setting "$CHOSEN" \
  --heldout-seed tlt-p1b-heldout-F3a-2026-12-29 > "$OUT/stdout_run_all.txt" 2>&1
wait
python3 summarize_f3a.py --sel "$SEL"
python3 f3a_before_after.py --before results --after "$OUT" --sel "$SEL" --chosen "$CHOSEN"
python3 analyze_arm_d2.py --run results --seed 0 > "$SEL/arm_d2_split_slots.txt"
python3 analyze_arm_d2.py --run "$OUT" --seed 2 > "$OUT/arm_d2_s2_split_slots.txt"
python3 -m pytest -q > "$OUT/pytest.txt" 2>&1 || { cat "$OUT/pytest.txt"; exit 1; }
for d in "$OUT" "$SEL"; do
  ( cd "$d" && find . -type f ! -name SHA256SUMS ! -name 'time_*.txt' ! -name 'stdout_*.txt' ! -name 'log_*.txt' ! -name pytest.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
done
tail -n 3 "$OUT/run.log"
