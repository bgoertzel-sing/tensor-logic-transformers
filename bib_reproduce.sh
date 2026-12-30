#!/usr/bin/env bash
# P1c: rebuild the final numbers from the frozen source records, without network.
#
#   ./bib_reproduce.sh            chain (minutes on 4 CPU threads): checksums of the census and fetch records and of
#                                 results_p1c; bib_build.py from the records (graphs, split, keys, leak checks), compared
#                                 file by file with the committed ones; bib_run.py --phase evaluate on the rebuilt graphs
#                                 with the committed (frozen) heads, GCN controls and thresholds, compared row by row
#                                 with rows.json.gz, programs.json, exports and held-out labels; bib_report.py on that
#                                 output, compared byte for byte with tables.md, summary.json, u1.json and misses.json
#   ./bib_reproduce.sh train      the chain, with the heads and controls retrained instead of read: bib_run.py --phase
#                                 train from the rebuilt graphs (long: the 18 heads took 1.4 h with 3 jobs on pop-os,
#                                 the 36 GCN controls several hours more), then the head, threshold and control
#                                 comparison, then evaluate and report on the retrained state, compared as above
#   ./bib_reproduce.sh report     the report step only, from the committed rows.json.gz (the earlier fast check)
#
# Records: CENSUS (P1a census evidence) and FETCH (this task's fetch cache); both are read-only and checked against
# their SHA256SUMS. Nothing is written outside a temporary directory, which is removed at the end (KEEP=1 keeps it).
set -euo pipefail
cd "$(dirname "$0")"
MODE=${1:-chain}
SRC=results_p1c
CENSUS=${CENSUS:-/srv/hive-evidence/t-2026-12-28-tlt-p1a-protocol-census}
FETCH=${FETCH:-/srv/hive-evidence/t-2026-12-29-tlt-p1c-bibliography-test/fetch}
JOBS=${JOBS:-3}
T=$(mktemp -d)
cleanup() { if [ "${KEEP:-0}" = 1 ]; then echo "kept $T"; else rm -rf "$T"; fi; }
trap cleanup EXIT
rc=0

( cd "$SRC" && sha256sum -c --quiet SHA256SUMS ) || { echo "SUMS_FAIL $SRC"; exit 3; }
echo "SUMS_OK $SRC"

compare_report() {   # $1: directory holding a ledger through 'evaluate' and its outputs
  python3 bib_report.py --out "$1" > "$T/report.log"
  for f in tables.md summary.json u1.json misses.json; do
    python3 bib_reproduce_check.py report "$SRC" "$1" "$f" || rc=1
  done
}

if [ "$MODE" = report ]; then
  cp -a "$SRC" "$T/r"
  python3 bib_reproduce_check.py cut "$T/r/ledger.jsonl" evaluate
  for f in tables.md summary.json u1.json misses.json; do rm -f "$T/r/$f"; done
  compare_report "$T/r"
  if [ $rc -eq 0 ]; then echo "REPRODUCED"; else echo "NOT_REPRODUCED"; fi
  exit $rc
fi
[ "$MODE" = chain ] || [ "$MODE" = train ] || { echo "usage: $0 [chain|train|report]"; exit 2; }

for d in "$CENSUS" "$FETCH"; do
  ( cd "$d" && sha256sum -c --quiet SHA256SUMS ) || { echo "SUMS_FAIL $d"; exit 3; }
  echo "SUMS_OK $d ($(wc -l < "$d/SHA256SUMS") files)"
done

# 1. build from the frozen records
python3 bib_build.py --census "$CENSUS" --fetch "$FETCH" --out "$T/build" > "$T/build.log"
python3 bib_reproduce_check.py build "$SRC" "$T/build" || rc=1

if [ "$MODE" = train ]; then
  # 2t. retrain heads and controls from the rebuilt graphs, then calibrate and freeze, as in the run
  cp -a "$T/build" "$T/run"
  python3 bib_run.py --out "$T/run" --phase train --jobs "$JOBS" > "$T/train.log" 2>&1
  python3 bib_reproduce_check.py heads "$SRC" "$T/run" || rc=1
else
  # 2. the committed frozen state (heads, controls, thresholds) on the rebuilt graphs
  python3 bib_reproduce_check.py overlay "$SRC" "$T/build" "$T/run"
fi

# 3. the single evaluation, then the report
python3 bib_run.py --out "$T/run" --phase evaluate > "$T/evaluate.log" 2>&1
python3 bib_reproduce_check.py eval "$SRC" "$T/run" || rc=1
compare_report "$T/run"
if [ $rc -eq 0 ]; then echo "REPRODUCED"; else echo "NOT_REPRODUCED"; fi
exit $rc
