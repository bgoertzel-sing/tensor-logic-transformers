#!/usr/bin/env bash
# P1c: rebuild the final numbers (tables.md, summary.json, u1.json, misses.json) from the frozen run files, without network.
# Copies results_p1c to a temp dir, checks SHA256SUMS, keeps the ledger up to the 'evaluate' step (bib_report records
# its own 'report' step and refuses a second one), reruns bib_report.py and compares its outputs with the committed ones.
set -euo pipefail
cd "$(dirname "$0")"
SRC=${1:-results_p1c}
T=$(mktemp -d)
cp -a "$SRC" "$T/results_p1c"
( cd "$T/results_p1c" && sha256sum -c --quiet SHA256SUMS ) || { echo "SUMS_FAIL"; rm -rf "$T"; exit 3; }
echo "SUMS_OK"
python3 - "$T/results_p1c/ledger.jsonl" <<'EOF'
import json, sys
p = sys.argv[1]
rows = [l for l in open(p) if l.strip()]
keep = []
for l in rows:
    keep.append(l)
    if json.loads(l)["step"] == "evaluate":
        break
else:
    sys.exit("no evaluate step in the ledger")
open(p, "w").writelines(keep)
print("ledger cut to %d rows (through evaluate)" % len(keep))
EOF
for f in tables.md summary.json u1.json misses.json; do rm -f "$T/results_p1c/$f"; done
python3 bib_report.py --out "$T/results_p1c"
rc=0
for f in tables.md summary.json u1.json misses.json; do
  if cmp -s "$SRC/$f" "$T/results_p1c/$f"; then echo "SAME $f"; else echo "DIFF $f"; rc=1; fi
done
[ $rc -eq 0 ] && echo "REPRODUCED" || echo "NOT_REPRODUCED"
rm -rf "$T"
exit $rc
