#!/usr/bin/env bash
# tlt P1b-2 (docs/P1b2_DIAGNOSIS.md, docs/P1b2_PLAN.md): diagnosis, candidate trials on the development rules,
# exhaustive-search reference, selection, and (if a candidate reaches the bar) the one Gate 1 run with F3b.
#   ./reproduce_p1b2.sh          everything (about 4-5 h on 8 cores: diagnosis 0.5 h, trials 3 h, gate run)
#   ./reproduce_p1b2.sh final    the final numbers only: selection from the committed trial records, the reference
#                                search, the Gate 1 run, the comparison table, tests and checksums
# CPU only. Reads the c7e8055 training panel committed in results/.
set -euo pipefail
cd "$(dirname "$0")"
MODE=${1:-all}
DIAG=results_p1b2_diag
SEL=results_p1b2_select
OUT=results_p1b2_gate
if [ "$MODE" = all ]; then
  mkdir -p "$DIAG" "$SEL"
  for t in bib_d1 bib_d2 bib_x2 evt_x2 bib_x1 evt_x3 arm_d2; do
    python3 diagnose_p1b2.py --task $t --out "$DIAG" > "$DIAG/log_$t.txt" 2>&1 &
  done
  wait
  python3 summarize_diag_p1b2.py "$DIAG" > /dev/null
  H1="dev_bib_a dev_bib_b dev_bib_c dev_bib_d dev_bib_e dev_bib_f dev_arm_a dev_arm_b"
  H2="dev_arm_c dev_arm_d dev_arm_e dev_arm_f dev_evt_a dev_evt_b dev_evt_c dev_evt_d"
  for R in R1 R2 R3 R4; do
    python3 select_p1b2.py --recipes $R --rules $H1 --out "$SEL" > "$SEL/log_${R}_1.txt" 2>&1 &
    python3 select_p1b2.py --recipes $R --rules $H2 --out "$SEL" > "$SEL/log_${R}_2.txt" 2>&1 &
  done
  wait
fi
python3 search_p1b2.py --out "$SEL" > "$SEL/log_search.txt" 2>&1
python3 evaluate_p1b2.py --sel "$SEL" > /dev/null
CHOSEN=$(python3 -c "import json;print(json.load(open('$SEL/evaluation.json'))['chosen'])")
echo "chosen: $CHOSEN"
if [ "$CHOSEN" != "None" ]; then
  mkdir -p "$OUT"
  /usr/bin/time -v -o "$OUT/time_run_all.txt" python3 run_all.py --out "$OUT" --setting S1 --f3b "$CHOSEN" \
    --heldout-seed tlt-p1b2-heldout-F3b-2026-12-29 \
    --exclude-pool-seeds tlt-p1b-heldout-F3a-2026-12-29 tlt-p1b2-dev-2026-12-29 > "$OUT/stdout_run_all.txt" 2>&1
  python3 compare_p1b2.py --f3 results --f3a results_f3a --f3b "$OUT" > "$OUT/compare.md"
fi
python3 -m pytest -q > "$SEL/pytest.txt" 2>&1 || { cat "$SEL/pytest.txt"; exit 1; }
for d in "$DIAG" "$SEL" "$OUT"; do
  [ -d "$d" ] || continue
  ( cd "$d" && find . -type f ! -name SHA256SUMS ! -name 'time_*.txt' ! -name 'stdout_*.txt' ! -name 'log_*.txt' ! -name pytest.txt -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
done
[ -f "$OUT/run.log" ] && tail -n 3 "$OUT/run.log" || true
