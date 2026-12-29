#!/bin/bash
# Rerun the designed challenge panel of amendment F32 offline and compare every output with the committed one.
# Usage: census/reproduce_panel.sh   (P1E_EVIDENCE overrides the folder with P1e's frozen inputs)
set -euo pipefail
cd "$(dirname "$0")"
export P1E_OFFLINE=1 P1E_EVIDENCE="${P1E_EVIDENCE:-/srv/hive-evidence/t-2026-12-29-tlt-p1e-drug-class-disagreement}"
(cd "$P1E_EVIDENCE" && sha256sum --quiet -c SHA256SUMS) && echo "P1e inputs: checksums pass"
(cd results_panel && sha256sum --quiet -c SHA256SUMS) && echo "panel outputs: checksums pass"
here=$PWD; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
cp ./*.py panel_verdicts.tsv "$tmp/"; cp -r results "$tmp/results"
cd "$tmp"
for s in panel panel_verify panel_hand panel_tables; do python3 $s.py > $s.log || { tail -n 20 $s.log; exit 1; }; tail -n 1 $s.log | cut -c1-200; done
for f in panel.json disagreements.json removed_families.txt handcheck.json TABLES.md; do cmp "results_panel/$f" "$here/results_panel/$f"; echo "same: $f"; done
echo "panel reproduced"
