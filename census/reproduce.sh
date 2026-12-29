#!/bin/bash
# Rerun the mapping and the count from the cached replies; makes no network request.
# Usage: census/reproduce.sh   (P1E_EVIDENCE overrides the evidence folder)
set -euo pipefail
cd "$(dirname "$0")"
export P1E_OFFLINE=1 P1E_EVIDENCE="${P1E_EVIDENCE:-/srv/hive-evidence/t-2026-12-29-tlt-p1e-drug-class-disagreement}"
(cd "$P1E_EVIDENCE" && sha256sum --quiet -c SHA256SUMS)
ev="$P1E_EVIDENCE"
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/ev" "$tmp/code"
ln -s "$P1E_EVIDENCE"/{cache,inputs,terms_raw.txt} "$tmp/ev/"
cp ./*.py "$tmp/code/"
export P1E_EVIDENCE="$tmp/ev"
cd "$tmp/code"
python3 map_all.py
python3 count.py
python3 verify.py
python3 tables.py
python3 l8.py
python3 power.py
cd - > /dev/null
cmp "$tmp/ev/mapping.json" "$ev/mapping.json"; echo "same: mapping.json"
for f in count.json examples.json coverage.json TABLES.md power.json; do cmp "$tmp/code/results/$f" "results/$f"; echo "same: $f"; done
