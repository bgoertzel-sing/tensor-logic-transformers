#!/bin/bash
# Offline: the last step of P1h. Reruns the locked scores and the checks made after the lock, and compares. About a minute.
# Optional arguments: the two readers' reports, to compare late_values.tsv with them row by row.
# The locked rerun.sh now ends with exit 1 at its no-outcome check, by design: late_values.tsv is filled.
set -euo pipefail
cd "$(dirname "$0")"
export CENSUS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
sha256sum --quiet -c REPORT_SHA256SUMS && echo "report files: checksums pass"
python3 -W ignore -m unittest test_casewise test_late_checks
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp -r ../clinical_census ../clinical_casewise "$tmp/"; rm -rf "$tmp/clinical_casewise/results"
(cd "$tmp/clinical_casewise" && python3 sensitivity.py > /dev/null && python3 forecast.py \
  && python3 score.py late_values.tsv results/forecasts.tsv results/SCORES.md > /dev/null && python3 late_checks.py results/LATE_CHECKS.md > /dev/null)
for f in corrections.tsv SENSITIVITY.md forecasts.tsv FORECASTS.md SCORES.md LATE_CHECKS.md; do cmp "$tmp/clinical_casewise/results/$f" "results/$f"; echo "same: $f"; done
python3 check_report.py "$@"
echo "rerun ok"
