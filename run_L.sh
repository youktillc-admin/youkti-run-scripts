#!/bin/bash
# Part L (LIVE composer, independent code). usage: run_L.sh <rundir>  -> <rundir>/live_checks.json, live_screener.json
set -e
S="$(cd "$(dirname "$0")" && pwd)"; export RUN="$1"; cd "$RUN"
python3 $S/live_checks.py >/dev/null; python3 $S/live_screener.py >/dev/null; ls -l live_checks.json live_screener.json
