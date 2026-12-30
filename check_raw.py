#!/usr/bin/env python3
"""Sanity-check the raw run files BEFORE the build. Usage: python3 -I check_raw.py [RUN_DIR]  (default /tmp/run/A)
Prints ERROR / WARN lines and 'RAW CHECK: OK' (exit 0) or 'RAW CHECK: FAILED' (exit 1)."""
import json, os, re, sys, datetime
from zoneinfo import ZoneInfo
R = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('RUN', '/tmp/run/A')
err, warn = [], []
def rd(n):
    p = os.path.join(R, n)
    if not os.path.exists(p): err.append(f'{n} missing'); return None
    return open(p).read()
def js(n):
    t = rd(n)
    if t is None: return None
    try: return json.loads(t)
    except Exception as e: err.append(f'{n} not valid JSON: {e}'); return None
def num(x):
    try: return float(x)
    except: return None
def stale_map():
    if os.path.exists(os.path.join(R, 'stale.txt')):   # compact format (2026-12-30): one pipe line per symbol
        return {l.split('|')[0]: 1 for l in open(os.path.join(R, 'stale.txt')).read().split('\n') if l.strip()}
    return js('stale.json')
prev = js('checks_prev.json')
exp = [r['sym'] for r in prev['hi']] if prev else []
prevp = {r['sym']: num(r['price']) for r in prev['hi']} if prev else {}
E = set(exp)
def first_syms(n):
    t = rd(n)
    if t is None: return None
    out = []
    for l in t.split('\n'):
        m = re.match(r'\s*([A-Z][A-Z0-9.\-]{0,5})\b', l)
        if m: out.append(m.group(1))
    return out, t
def cover(n, syms):
    if syms is None: return
    s = syms[0]
    miss = sorted(E - set(s)); extra = sorted(set(s) - E - {'Cb'})
    dup = sorted({x for x in s if s.count(x) > 1})
    if miss: err.append(f'{n}: missing symbols {miss}')
    if extra: warn.append(f'{n}: symbols not on the previous page {extra}')
    if dup: err.append(f'{n}: duplicate symbols {dup}')
today = datetime.datetime.now(ZoneInfo('America/Chicago')).date().isoformat()
cb = first_syms('cboe.txt'); cover('cboe.txt', cb)
cboe = {}; stale_n = 0
if cb:
    for l in cb[1].split('\n'):
        f = l.split('|')
        if len(f) < 3: continue
        if len(f) < 20: err.append(f'cboe.txt: {f[0]} has only {len(f)} fields (truncated line?)')
        p = num(f[1]); cboe[f[0]] = p
        if p is None or p <= 0: err.append(f'cboe.txt: {f[0]} bad price {f[1]}')
        if not f[2].startswith(today): stale_n += 1
    sj = stale_map()
    if sj is not None and abs(stale_n - len(sj)) > 3:
        warn.append(f'cboe.txt shows {stale_n} quotes not dated {today} but stale.json has {len(sj)}')
    if stale_n > 25: warn.append(f'{stale_n} of {len(cboe)} Cboe quotes are not from today (market closed or data old?)')
cover('lean_raw.txt', first_syms('lean_raw.txt'))
cover('y1.txt', first_syms('y1.txt'))
t = rd('lean_raw.txt')
fidp = {}
if t:
    for l in t.split('\n'):
        f = l.split()
        if len(f) > 2 and num(f[1]): fidp[f[0]] = num(f[1])
# price plausibility
for s, p in cboe.items():
    q = prevp.get(s)
    if p and q and abs(p / q - 1) > 0.12: warn.append(f'{s}: Cboe price {p} moved {100*(p/q-1):+.1f}% vs previous page {q}')
    f = fidp.get(s)
    if p and f and abs(p / f - 1) > 0.05 and s not in (stale_map() or {}): warn.append(f'{s}: Cboe {p} vs Fidelity {f} differ {100*(p/f-1):+.1f}% (not marked stale)')
for s, f in fidp.items():
    q = prevp.get(s)
    if f and q and abs(f / q - 1) > 0.12: warn.append(f'{s}: Fidelity price {f} moved {100*(f/q-1):+.1f}% vs previous page {q}')
e = rd('earn.txt')
if e is not None and e.count('=') < 15: warn.append(f'earn.txt has only {e.count("=")} symbols')
rn = rd('rows_new.txt')
if rn is not None:
    L = [l for l in rn.split('\n') if l.strip()]
    if len(L) < 8: warn.append(f'rows_new.txt has only {len(L)} rows')
    w = {len(l.split('|')) for l in L}
    if len(w) > 2: warn.append(f'rows_new.txt rows have different field counts {sorted(w)}')
pos = js('positions.json')
if pos is not None:
    st = pos.get('stocks', [])
    if not st: err.append('positions.json has no stocks')
    for x in st:
        if x.get('shares', 0) <= 0: err.append(f'positions.json: bad shares {x}')
        if abs(x.get('shares', 0) * x.get('avg', 0) - x.get('cost', 0)) > max(5, 0.002 * x.get('cost', 0)): warn.append(f'positions.json: {x["sym"]} {x["acct"]} shares*avg != cost')
    if re.search(r'\b[XZ]?\d{8,9}\b', json.dumps(pos)): err.append('positions.json seems to contain an account number')
fl = js('fills.json')
if fl is not None and not isinstance(fl, (list, dict)): err.append('fills.json wrong type')
lb = js('labels.json')
if lb:
    pu = lb.get('pull_utc', '')
    try:
        d = datetime.datetime.fromisoformat(pu).replace(tzinfo=datetime.timezone.utc).astimezone(ZoneInfo('America/Chicago')).date().isoformat()
        if d != today: warn.append(f'labels.json pull_utc is {pu} (not today in CT)')
    except Exception: err.append(f'labels.json pull_utc unreadable: {pu!r}')
for m in err: print('ERROR', m)
for m in warn: print('WARN ', m)
print('RAW CHECK:', 'FAILED' if err else 'OK', f'({len(err)} errors, {len(warn)} warnings; {len(E)} expected symbols)')
sys.exit(1 if err else 0)
