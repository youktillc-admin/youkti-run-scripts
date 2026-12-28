import json,re
import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
I=json.load(open(R+'inputs.json'))
n=json.load(open(R+'checks_rows.json')); p=json.load(open(R+'checks_prev.json'))
sp=json.load(open(R+'screener_prev.json')); sr=json.load(open(R+'screener_rows.json'))
H=I['hold']; FT=I['fid_time']; CT=I['cboe_time']; RL=I['run_label']
cost=dict(p['cost']); cost.update(I.get('cost_map',{}))
pct=lambda s:float(str(s).replace('%',''))
def alerts(rows,pw=None):
    return [r for r in rows if r['lvl'] not in('none',) and (pw is None or r['pw']==pw)]
def fmt(r,key='p30'): return f"<b>{r['sym']}</b> {r['lvl']} ({r[key]})"
port_items=[]; watch_items=[]
for name,rows in (('2-yr high',n['hi']),('2-yr low',n['lo'])):
    for r in alerts(rows,'Port'): port_items.append(f"{name}: {fmt(r)}")
    for r in alerts(rows,'Watch'): watch_items.append(f"{name}: {fmt(r)}")
for r in n['buy']:
    if r['lvl']!='none': (port_items if r['pw']=='Port' else watch_items).append(f"Buy: <b>{r['sym']}</b> {r['lvl']} ({r['p90_25'] if '-35' not in r['lvl'] else r['p90_35']})")
chg=[]
for k,lab in (('hi','High'),('lo','Low'),('buy','Buy')):
    for s,a,b,pr,pw in n['chgs'][k]: chg.append(f"{lab}: <b>{s}</b> {a} → {b} ({pr}%)")
summary=[{"title":"Holdings on alert","items":port_items or ["none"]},
 {"title":"Changed since the previous page","items":(chg or ["no level changes"])+(["Option lean on holdings: "+"; ".join(n['leanflips'])] if n['leanflips'] else [])},
 {"title":"Watchlist alerts","items":watch_items or ["none"]}]
nst=len(n['stale'])
status=[["ok",f"Symbols from Fidelity: {len(n['hi'])}"],["ok",f"Cboe delayed quotes ~{CT}"],
 ["warn" if nst else "ok",f"{nst} stale Cboe quotes ({' '.join(n['stale'])}) recomputed on Fidelity live chains"],
 ["ok","Earnings dates read (Nasdaq)"],["ok",f"Option-market lean: Fidelity live {len(n['lean'])}/{len(n['hi'])}"],["ok","1-year columns: Fidelity"],
 ["warn" if I.get('cost_map') else "ok","Cost basis: "+("recomputed for "+", ".join(I['cost_map']) if I.get('cost_map') else "carried from the previous page")]]+I['texts'].get('checks_status_extra',[])
errors=["CHANGE notes are shown for alert rows only.","Buy-table dates marked * use understated-IV option prices."]
stamps={k:{"when":f"{RL.split(' · ')[0]}, Cboe ~{CT}","src":"Cboe delayed quotes + Fidelity live chains (stale symbols) · 1-year columns: Fidelity"} for k in ('hi','lo','buy')}
stamps['lean']={"when":f"{RL.split(' · ')[0]}, ~{FT}","src":f"Fidelity live option chains ({len(n['lean'])}/{len(n['hi'])})"}
c=dict(run=RL,quotes=f"Cboe delayed quotes ~{CT}. {nst} symbols had stale Cboe quotes and were recomputed from Fidelity live option chains.",earnings="Next earnings: Nasdaq (Zacks), read today.",status=status,summary=summary,errors=errors,hi=n['hi'],lo=n['lo'],buy=n['buy'],cost=cost,cost_note="Average cost per share from Fidelity Positions (own accounts); symbols not listed in the status chip are carried from the previous page.",lean=n['lean'],lean_note=f"Fidelity live option chains ~{FT}.",stamps=stamps)
json.dump(c,open(R+'checks_new.json','w'))
s=dict(sp)
cnt=lambda rows,m:sum(1 for r in rows if r['m']==m)
thin=[r['sym'] for r in sr['csp'] if r['m']=='Y' and 'THIN' in r['notes']]
s.update(run=RL,quotes=f"Fidelity live option chains and quotes ~{FT} (all rows and the {len(sr['rolls'])} open short options)",
 checks=f"Check context from this run (Cboe ~{CT}; {nst} stale symbols recomputed on Fidelity chains).",cc=sr['cc'],csp=sr['csp'],rolls=sr['rolls'],positions=sr['positions'],swings=sr['swings'])
def _al(rows): return ', '.join(r['sym']+' '+r['lvl'] for r in alerts(rows)) or 'none'
s['status']=[["ok",f"Prices from Fidelity live chains ~{FT}: {len(sr['cc'])} call rows, {len(sr['csp'])} put rows and all {len(sr['rolls'])} open short options"],
 ["ok","Checks this run: "+"; ".join(f"{lab} {_al(rows)}" for lab,rows in (('HIGH',n['hi']),('LOW',n['lo']),('BUY',n['buy'])))],
 ["ok","Fidelity Activity read (Past 30 days); watchlist re-read"]]+([["warn","Thin put rows (open interest very low / wide bid-ask): "+" ".join(thin)]] if thin else [])
s['changes']=I['texts'].get('changes',[])+[f"Rows: {cnt(sr['cc'],'G')} G calls, {cnt(sr['csp'],'G')} G puts; trim stars "+", ".join(sr['trim'])+"; add stars "+", ".join(sr['under'])]
PXo={}
for kv in [l for l in open(R+'picks.txt') if l.startswith('PX ')][0][3:].split():
    k,v=kv.split('='); PXo[k]=float(v.split('/')[0])
hl={r['sym']:r['lvl'] for r in n['hi']}; ll={r['sym']:r['lvl'] for r in n['lo']}
hold_syms=I.get('hold_list',['NKE','NFLX'])
promo=[x for x in hold_syms if hl.get(x,'none')!='none']; lows=[x for x in hold_syms if ll.get(x,'none')!='none']
if promo: h1=f"{' and '.join(promo)} show a 2-yr HIGH alert ({', '.join(hl[x] for x in promo)}) - promote to the trim list"
elif lows: h1=f"{' and '.join(hold_syms)} show only 2-yr LOW alerts (no high-check alert) - no promotion"
else: h1=f"{' and '.join(hold_syms)} have no high-check alert - no promotion"
oavg=H['ORCL'][1]; opx=PXo['ORCL']
s['hold']=f"Hold list: {h1}. ORCL ~{opx:.1f} vs avg ${oavg:.2f} = {(opx/oavg-1)*100:.1f}% (+20% trigger ~${oavg*1.2:.2f} {'REACHED' if opx>=oavg*1.2 else 'not reached'}) - "+("promote to trim (calls allowed)" if opx>=oavg*1.2 else "stays Hold (no calls)")+"; ORCL puts stay on the add list."
s['fidelity']=I['texts']['fidelity']+["Open short options: "+"; ".join(f"{r['sym']} {r['exp']} {r['k']}{r['type']} mid {r['mid']:.2f}, {r['money']}, {r['m']}" for r in sr['rolls']),"Ex-dividend: "+"; ".join(f"{k}: {v}" for k,v in I['divinfo'].items())]
s['errors']=[]+([f"Thin put rows flagged Y: {' '.join(thin)}"] if thin else [])
ck={(r['sym'],r['type'],r['k'],r['expIso']) for r in s['closed']}
s['closed']=s['closed']+[r for r in I.get('closed_add',[]) if (r['sym'],r['type'],r['k'],r['expIso']) not in ck]
import os
if os.path.exists(R+'fills.json'):
    st=[]
    for f in sorted(json.load(open(R+'fills.json')),key=lambda x:x['date'],reverse=True):
        if f['action'] in ('BUY','SELL'):
            st.append(dict(date=f['date'],acct=f['acct'],action='Bought' if f['action']=='BUY' else 'Sold',sym=f['sym'],shares=f.get('shares'),price=f.get('price'),amount=f['amount'],gain=None,notes=f.get('notes','')))
    s['stocks']=st
json.dump(s,open(R+'screener_new.json','w'))
print(len(json.dumps(c)),len(json.dumps(s)),'closed',len(s['closed']))
