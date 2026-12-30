#!/bin/sh
# Recompute the 20% sample, the 100 later trials with the reserve, and every blank packet. Offline, from the seeds, the
# frozen pool and the cached replies. Packets are built in a temporary folder, so filled packets are never touched.
# Passes only if every file in the repository comes out unchanged.
set -e
cd "$(dirname "$0")"
EV=${P2B_EV:-/srv/hive-evidence/t-2026-12-30-tlt-p2b-trial-facts-kit}
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
ln -s "$EV/later" "$T/later"
export P2B_EV="$T"
python3 sample.py
python3 trial10.py | cmp - ei/trial10.tsv
python3 screen_later.py --offline | tail -n 1
python3 check_later.py
python3 fetch_xml.py --check
python3 add_ei_polarity.py --check
python3 build_ei_packets.py
python3 build_later_packets.py
python3 pack.py
git diff --exit-code --stat -- .
echo "reproduce.sh: all files unchanged"
