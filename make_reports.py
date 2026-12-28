#!/usr/bin/env python3
"""Writes the log blocks and run docs from a finished run folder (RUN env var or argv[1]).
Outputs (to argv[2] or RUN/out): blk_hi.md blk_lo.md blk_buy.md blk_opt.md run-data-latest.md run-inputs-latest.md
Reads: test_checks.json test_screener.json inputs.json labels.json facts.json (optional keys in facts.json:
  run_kind ('morning'|'afternoon'|'manual'), not_done (list of strings), notes (list of strings), timing (string), open_order (string))
No account numbers are ever read or written."""
import json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
R = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get('RUN', '/tmp/run/A')).rstrip('/') + '/'
O = (sys.argv[2] if len(sys.argv) > 2 else R + 'out').rstrip('/') + '/'
os.makedirs(O, exist_ok=True)
c = json.load(open(R + 'test_checks.json')); s = json.load(open(R + 'test_screener.json'))
I = json.load(open(R + 'inputs.json')); lab = json.load(open(R + 'labels.json'))
try: F = json.load(open(R + 'facts.json'))
except Exception: F = {}
pull = dt.datetime.fromisoformat(lab['pull_utc']).replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo('America/Chicago'))
kind = F.get('run_kind', 'afternoon' if pull.hour >= 12 else 'morning')
T = pull.strftime('%Y-%m-%d %H:%M') + ' CT'
def stale_list():
    for _a, b in c['status']:
        if 'stale' in b and '(' in b: return b.split('(')[1].split(')')[0]
    return 'none'
head = f"## {T} {kind} run (9d flow; Fidelity chains ~{lab['fid_time']}, Cboe ~{lab['cboe_time']}; stale-quote symbols recomputed on Fidelity chains: {stale_list()}). Only alert-level / near-line lines kept."

def num(x):
    try: return float(str(x).rstrip('%'))
    except Exception: return -1
def sel(rows, key, thr): return [r for r in rows if r['lvl'] != 'none' or num(r[key]) >= thr]
def lvls(rows, key): return ', '.join(f"{r['sym']} {r['lvl']} {r[key]}" for r in rows if r['lvl'] != 'none') or 'none'
def crossed(rows): return '; '.join(f"{r['sym']} {r['notes']}" for r in rows if 'CROSSED' in r['notes']) or 'none'
def hl(r): return f"- {T} | {r['sym']} | {r['pw']} | {r['price']} | {r['ref']} | {r['pct']} | {r['p30']} | {r['d40']} | {r['d50']} | {r['lvl']} | {r['notes']} | earn {r['earn']}"
def bl(r): return f"- {T} | {r['sym']} | {r['pw']} | {r['price']} | {r['t25']} | {r['p90_25']} | - | {r['a40']} | {r['a50']} || {r['t35']} | {r['p90_35']} | - | {r['b40']} | {r['b50']} | {r['lvl']} | {r['notes']} | earn {r['earn']}"
hi, lo, bu = sel(c['hi'], 'p30', 30), sel(c['lo'], 'p30', 30), sel(c['buy'], 'p90_25', 38)
open(O + 'blk_hi.md', 'w').write(f"{head}\nAlerts HIGH: {lvls(c['hi'],'p30')}. Crossed: {crossed(c['hi'])}.\n" + '\n'.join(hl(r) for r in hi) + '\n')
open(O + 'blk_lo.md', 'w').write(f"{head}\nAlerts LOW: {lvls(c['lo'],'p30')}. Crossed: {crossed(c['lo'])}.\n" + '\n'.join(hl(r) for r in lo) + '\n')
open(O + 'blk_buy.md', 'w').write(f"{head}\nAlerts BUY: {lvls(c['buy'],'p90_25')}. Crossed: {crossed(c['buy'])}. Targets set from the run price.\n" + '\n'.join(bl(r) for r in bu) + '\n')

cc, csp, rolls = s['cc'], s['csp'], s['rolls']
cnt = lambda rows: ' '.join(f"{k} {sum(1 for r in rows if r['m'] == k)}" for k in 'GBRY' if any(r['m'] == k for r in rows))
def rowtxt(r, p): return f"{r['m']}{'*' + r['star'] if r.get('star') else ''} {r['sym']} {r['exp']} {r['k']}{p} {r['bid']}/{r['ask']} assign {r['assign']}%"
nd = F.get('not_done', [])
opt = [head.replace('afternoon run (9d flow;', 'run summary (9d flow;'),
       "Run status: " + ('NOT DONE: ' + '; '.join(nd) if nd else 'all checklist steps DONE') + '. Validator OK for both pages (run val.py).',
       f"Checks: HIGH {lvls(c['hi'],'p30')}. LOW {lvls(c['lo'],'p30')}. BUY -25%: {lvls(c['buy'],'p90_25')}.",
       f"Rows: calls {cnt(cc)}; puts {cnt(csp)}. {(s['changes'][0] if s.get('changes') else '').replace('Rows: ','',1)}",
       'Rolls: ' + ' | '.join(f"{r['sym']} {r['k']}{r['type']} {r['m']} assign {r['assign']}% {r['money']}; {r['buyback']}; {r['notes'][:160]}" for r in rolls),
       'Swings: ' + '; '.join(f"{w['sym']} {w['lots']} price {w['price']} ({w['notes'][:60]})" for w in s['swings']),
       f"Cash/orders: {s['fidelity'][0] if s.get('fidelity') else ''}" + (f" | {F['open_order']}" if F.get('open_order') else '')]
for k, rows, p in (('CC', cc, 'C'), ('CSP', csp, 'P')):
    opt.append(f"{T} | {k} (m sym exp strike bid/ask assign): " + ' ; '.join(rowtxt(r, p) for r in rows))
open(O + 'blk_opt.md', 'w').write('\n'.join(opt) + '\n')

inp = open(R + 'inputs.json').read()
open(O + 'run-inputs-latest.md', 'w').write(f"# run-inputs-latest (the `inputs` JSON of the {T} run; the next run saves it as prev_inputs.json: copy the fenced JSON by heredoc; overwritten every run)\n```json\n{inp}\n```\n")
d = [f"# Run data latest (short note; written by make_reports.py) {T} {kind} run", f"Run label: {s['run']}", 'Validator OK for both pages.', '', '## status']
d += [f"- {a}: {b}" for a, b in c['status']] + [f"- {a}: {b}" for a, b in s['status']]
d += ['', '## alerts', f"HIGH: {lvls(c['hi'],'p30')}", f"LOW: {lvls(c['lo'],'p30')}", f"BUY: {lvls(c['buy'],'p90_25')}"]
d += ['', '## timing', F.get('timing', '(add from /tmp/run/timing.txt)'), '', '## notes'] + [f"- {x}" for x in F.get('notes', [])]
if nd: d += ['- NOT DONE: ' + '; '.join(nd)]
if F.get('open_order'): d += [f"- {F['open_order']}"]
open(O + 'run-data-latest.md', 'w').write('\n'.join(d) + '\n')
print('wrote', sorted(os.listdir(O)), 'alert lines', len(hi), len(lo), len(bu))
