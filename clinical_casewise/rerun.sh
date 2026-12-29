#!/bin/bash
# Offline: checksums, tests, recomputation of every correction and forecast in a scratch copy, no-outcome check.
set -euo pipefail
cd "$(dirname "$0")"
export CENSUS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c FIXED_SHA256SUMS && echo "files fixed at commit A: unchanged"
if [ -e LOCK_SHA256SUMS ]; then sha256sum --quiet -c LOCK_SHA256SUMS && echo "lock: checksums pass"; fi
python3 -W ignore -m unittest test_casewise
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp -r ../clinical_census ../clinical_casewise "$tmp/"; rm -rf "$tmp/clinical_casewise/results"
(cd "$tmp/clinical_casewise" && python3 sensitivity.py > /dev/null && python3 forecast.py)
for f in corrections.tsv SENSITIVITY.md forecasts.tsv FORECASTS.md; do cmp "$tmp/clinical_casewise/results/$f" "results/$f"; echo "same: $f"; done
python3 ../clinical_census/check_no_outcomes.py "$PWD"
echo "rerun ok"
