#!/bin/sh
# Offline rerun from the saved design table and class cache: paper reproduction, tests, count, no-outcome check.
set -eu
cd "$(dirname "$0")"
export CENSUS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
python3 reproduce_paper.py
python3 -W ignore -m unittest test_census
python3 pubmeta.py check
python3 census_count.py
python3 check_no_outcomes.py
