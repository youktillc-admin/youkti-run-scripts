#!/bin/bash
# Part T (TEST builder). usage: run_T.sh <rundir>   e.g. /tmp/run/B   (scripts live next to this file)
set -e
S="$(cd "$(dirname "$0")" && pwd)"; export RUN="$1"; cd "$RUN"
python3 $S/derive_inputs.py positions.json fills.json quotes_div.json prev_inputs.json
python3 - <<'PY'
import json,os
R=os.environ['RUN'].rstrip('/')+'/'
I=json.load(open(R+'inputs.json')); I.update(json.load(open(R+'labels.json')))
json.dump(I,open(R+'inputs.json','w'),indent=1)
PY
python3 $S/stale_to_fid.py; python3 $S/picks_from_rows.py
python3 $S/build_checks.py >/dev/null; python3 $S/build_screener.py >/dev/null; python3 $S/assemble.py
cp checks_new.json test_checks.json; cp screener_new.json test_screener.json
python3 $S/val.py test_screener.json test_checks.json
