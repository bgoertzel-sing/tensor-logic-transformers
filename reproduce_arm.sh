#!/usr/bin/env bash
# P1d arm binding: rebuild every committed number from the frozen records and compare. No network, CPU only.
#   ./reproduce_arm.sh OUT_DIR        everything, including the three ledgered folds (the slow part) and the tests
#   ./reproduce_arm.sh OUT_DIR fast   without the ledgered folds and the tests
# The two readings are inputs (committed tables); they are not redone. OUT_DIR must not exist. It will hold packets
# with article text, so keep it outside the repository. Scoring runs in a clone of HEAD inside OUT_DIR, so the
# committed results are never overwritten.
set -euo pipefail
cd "$(dirname "$0")"
SRC=$PWD
OUT=${1:?usage: reproduce_arm.sh OUT_DIR [fast]}
MODE=${2:-all}
CENSUS=${CENSUS:-/srv/hive-evidence/t-2026-12-28-tlt-p1a-protocol-census/census}
EVID=${EVID:-/srv/hive-evidence/t-2026-12-29-tlt-p1d-arm-binding-test}
TEXTS=${TEXTS:-/home/openclaw/research-agent/projects/tensor-logic-transformers/artifacts/rerun2/tlt/data/evidence-inference/annotations/txt_files}
mkdir "$OUT"
OUT=$(cd "$OUT" && pwd)
git clone -q "$SRC" "$OUT/clone"
cd "$OUT/clone"
P=results_p1d
echo "commit $(git rev-parse HEAD)"

echo "== 1. committed checksums and frozen registry records"
( cd $P && for f in arm_family_list arm_folds arm_scores arm_ledger; do sha256sum -c --quiet $f.SHA256SUMS; done )
( cd "$EVID" && sha256sum -c --quiet "$OUT/clone/$P/ctgov.SHA256SUMS" )

echo "== 2. families, scripted exclusions, sample and packets"
mkdir -p "$OUT/packets" "$OUT/p1d"
python3 arm_candidates.py --census "$CENSUS" --ctgov "$EVID/ctgov" --texts "$TEXTS" --packets "$OUT/packets" \
  --out "$OUT/p1d/arm_candidates.json"
cmp "$OUT/p1d/arm_candidates.json" $P/arm_candidates.json
( cd "$OUT" && sha256sum -c --quiet "$OUT/clone/$P/arm_packets.SHA256SUMS" )

echo "== 3. agreement, final list, folds, predicted values"
cp $P/arm_first_reading.tsv $P/arm_first_reading.SHA256SUMS "$OUT/p1d/"
S2=$(sha256sum $P/arm_second_reading.tsv | cut -d' ' -f1)
python3 arm_finalize.py --packets "$OUT/packets" --second $P/arm_second_reading.tsv --second-sha256 "$S2" --out "$OUT/p1d" > "$OUT/finalize.log"
L=$(sha256sum "$OUT/p1d/arm_family_list.json" | cut -d' ' -f1)
python3 arm_binding.py folds --list $P/arm_family_list.json --list-sha256 "$L" --out "$OUT/p1d"
python3 arm_binding.py predict --out "$OUT/p1d"
for f in arm_agreement arm_family_list arm_folds arm_predicted; do cmp "$OUT/p1d/$f.json" $P/$f.json; done

echo "== 4. first scoring run"
mv $P/arm_scores.json "$OUT/committed_scores.json"
python3 arm_binding.py score --list $P/arm_family_list.json --list-sha256 "$L" --out $P
cmp $P/arm_scores.json "$OUT/committed_scores.json"

if [ "$MODE" != fast ]; then
  echo "== 5. ledgered folds"
  mv $P/arm_ledger "$OUT/committed_ledger"
  mkdir $P/arm_ledger
  pids=()
  for k in 0 1 2; do
    python3 arm_ledger_run.py --list $P/arm_family_list.json --list-sha256 "$L" --p1d $P --fold $k --out $P/arm_ledger/fold$k > "$OUT/fold$k.log" 2>&1 &
    pids+=($!)
  done
  for p in "${pids[@]}"; do wait "$p"; done
  cat "$OUT"/fold?.log
  python3 - "$OUT/committed_ledger" $P/arm_ledger <<'PY'
import json, os, sys
a, b = sys.argv[1:]
n = 0
for k in range(3):
    x, y = (os.path.join(d, "fold%d" % k) for d in (a, b))
    names = [sorted(os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs) for d in (x, y)]
    assert names[0] == names[1], "different files in fold %d" % k
    for f in names[0]:
        p, q = (open(os.path.join(d, f), encoding="utf-8").read() for d in (x, y))
        if f == "ledger.jsonl":          # only the time stamps may differ
            p, q = ([{i: v for i, v in json.loads(l).items() if i != "utc"} for l in t.splitlines()] for t in (p, q))
        assert p == q, "fold %d: %s differs" % (k, f)
        n += 1
print("ledgered folds identical, files compared:", n)
PY
  echo "== 6. tests"
  python3 -m pytest -q
fi
echo "REBUILD OK ($MODE)"
