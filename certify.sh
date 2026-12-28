#!/bin/bash
# usage: certify.sh <A dir> <B dir>   (each already has run_L.sh and run_T.sh done; /tmp/run/live_*_prev.html = previous pages)
# Check 1: A-built vs B-built data (TEST of A vs TEST of B, and LIVE(A) vs TEST(B)); Check 4: validator OK both pages.
S="$(cd "$(dirname "$0")" && pwd)"; A="$1"; B="$2"; P=/tmp/run
for k in checks screener; do
  python3 $S/mk_live_html.py $P/live_${k}_prev.html $A/live_$k.json $A/live_$k.html >/dev/null
  python3 $S/mk_live_html.py $P/live_${k}_prev.html $A/test_$k.json $A/testA_$k.html >/dev/null
done
for k in checks screener; do
  echo "== LIVE(A) vs TEST(B): $k"; RUN=$B python3 $S/compare.py $B/test_$k.json $A/live_$k.html | tail -4
  echo "== TEST(A) vs TEST(B): $k"; RUN=$B python3 $S/compare.py $B/test_$k.json $A/testA_$k.html | tail -4
done
echo "== validator"; for d in $A $B; do RUN=$d python3 $S/val.py $d/test_screener.json $d/test_checks.json; done
