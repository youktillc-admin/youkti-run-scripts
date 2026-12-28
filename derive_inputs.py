import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
import json,sys,datetime as dt,math
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
fe=lambda iso:f"{MON[int(iso[5:7])-1]} {int(iso[8:10])}"
pos=json.load(open(sys.argv[1])); fills=json.load(open(sys.argv[2])); qd=json.load(open(sys.argv[3])); prev=json.load(open(sys.argv[4]))
now=dt.datetime.now(dt.timezone(dt.timedelta(hours=-6))); today=now.date().isoformat()
I=dict(prev)
I['today']=today; I['run_utc']=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M')
byacct={};swing=[]
for l in pos['stocks']:
    if l.get('swing'): swing.append(l); continue
    t=byacct.setdefault((l['sym'],l['acct']),[0,0]); t[1]=(t[0]*t[1]+l['shares']*l['avg'])/(t[0]+l['shares']); t[0]+=l['shares']
tot={}
for (sym,acct),v in byacct.items():
    if sym not in tot or v[0]>tot[sym][0]: tot[sym]=[v[0],v[1],acct]
allsh={}
for l in pos['stocks']:
    t=allsh.setdefault(l['sym'],[0,0]); t[1]=(t[0]*t[1]+l['shares']*l['avg'])/(t[0]+l['shares']); t[0]+=l['shares']
I['port']=sorted(allsh)
I['cost_map']={s:round(v[1],2) for s,v in allsh.items()}
I['hold']={s:[round(v[0],3),round(v[1],2)] for s,v in tot.items()}
I['cb']={s:round(v[1],2) for s,v in tot.items()}
swacc={l['acct'] for l in pos['stocks'] if l.get('swing')}
opencalls={}
for o in pos['options']:
    if o['type']=='C' and o['acct'] not in swacc and o['acct']==tot.get(o['sym'],[0,0,None])[2]: opencalls[o['sym']]=opencalls.get(o['sym'],0)+o['qty']
ov=prev.get('cov_override',{})
I['cov']={s:ov.get(s,max(0,int(v[0]//100)-opencalls.get(s,0))) for s,v in tot.items()}
okey=lambda sym,k,exp:f"{sym}:{int(k)}:{exp}"
hist={}
for k,h in prev.get('open_opts',{}).items():
    if k.count(':')==1 and h.get('expIso'): k=f"{k}:{h['expIso']}"
    hist[k]=h
new={}; warn=[]; consumed=set()
fl=sorted([f for f in fills if f['action'] in ('STO','BTC','BTO','STC','EXPIRED','ASSIGNED')],key=lambda f:f['date'])
for o in pos['options']:
    key=okey(o['sym'],o['strike'],o['exp']); h=hist.get(key)
    if h: new[key]=h; continue
    sto=[f for f in fl if f['action']=='STO' and f['sym']==o['sym'] and f['type']==o['type'] and int(f['strike'])==int(o['strike']) and f['exp']==o['exp']]
    if not sto: warn.append(f"{key}: no opening fill found - history unknown"); new[key]=dict(opened='?',rolled=None,kept=0,keptSh=0,cb=I['cb'].get(o['sym']),shares=tot.get(o['sym'],[None])[0],start=today,acct=o['acct'],expIso=o['exp'],verify=True); continue
    f=sto[-1]; kept=f['amount']; opened=fe(f['date']); rolled=None; start=f['date']
    if f.get('roll_id'): btc=[b for b in fl if b['action']=='BTC' and b.get('roll_id')==f['roll_id']]
    else: btc=[b for b in fl if b['action']=='BTC' and b['date']==f['date'] and b['sym']==o['sym'] and b['type']==o['type'] and (int(b['strike']),b['exp'])!=(int(o['strike']),o['exp'])]
    ph=None
    if btc:
        b=btc[-1]; bk=okey(b['sym'],b['strike'],b['exp']); ph=hist.get(bk)
        if ph:
            consumed.add(bk); kept+=b['amount']+ph['kept']; start=ph.get('start',start)
            opened=ph['opened'] if ph.get('rolled') else f"{ph['opened']} ({int(b['strike'])}{b['type']} {fe(b['exp'])})"
            rolled=(ph['rolled']+', ' if ph.get('rolled') else '')+fe(f['date'])
    q=o['qty']
    new[key]=dict(opened=opened,rolled=rolled,kept=round(kept,2),keptSh=round(kept/(100*q),2),cb=(next((l['avg'] for l in swing if l['acct']==o['acct'] and l['sym']==o['sym']),None) or I['cb'].get(o['sym'])),shares=(next((l['shares'] for l in swing if l['acct']==o['acct'] and l['sym']==o['sym']),None) or tot.get(o['sym'],[None])[0]),start=start,acct=o['acct'],expIso=o['exp'],verify=True)
I['open_opts']=new; I['n_open']=len(pos['options'])
closed=[]
for k,h in hist.items():
    if k in new or k in consumed: continue
    sym,K,xe=k.split(':'); K=int(K)
    ev=[f for f in fl if f['sym']==sym and int(f['strike'])==K and f['exp']==xe and f['action'] in('EXPIRED','BTC','ASSIGNED') and f['date']>=h.get('start','0000')]
    if not ev: warn.append(f"{k}: left positions, no closing fill found"); continue
    e=ev[-1]; res={'EXPIRED':'Expired worthless','BTC':'Bought back','ASSIGNED':'Assigned'}[e['action']]
    kept=round(h['kept']+(e['amount'] if e['action']=='BTC' else 0),2); q=e.get('qty',1)
    closed.append(dict(sym=sym,type=e['type'],qty=q,k=K,exp=fe(e['exp']),expFull=fe(e['exp'])+', '+e['exp'][:4],acct=h.get('acct','?'),opened=h['opened'],start=h.get('start',''),expIso=e['date'] if e['action']=='BTC' else e['exp'],kept=kept,keptSh=round(kept/(100*q),2),result=res,notes=f"{res} {fe(e['date'])}; from fills (verify)"))
I['closed_add']=closed
div={}
for o in pos['options']:
    if o['type']!='C': continue
    q=qd.get(o['sym'])
    if not q or not q.get('exdate'): div[o['sym']]='no ex-dividend date listed'; continue
    m,d,y=q['exdate'].split('/'); ex=f"{y}-{m}-{d}"
    if today<=ex<=o['exp']: div[o['sym']]=f"ex-dividend {fe(ex)} ${q['rate']} before expiry (check early-assignment risk)"
    else: div[o['sym']]=f"ex-dividend {fe(ex)} ${q['rate']} already passed; next ex-dividend date not listed" if ex<today else f"ex-dividend {fe(ex)} is after expiry"
for o in pos['options']:
    if o['type']=='P' and o['sym'] not in div:
        q=qd.get(o['sym'])
        if q and q.get('exdate'):
            m,d,y=q['exdate'].split('/'); ex=f"{y}-{m}-{d}"
            div[o['sym']]=(f"{o['sym']} ex-dividend {fe(ex)} is after expiry" if ex>o['exp'] else f"{o['sym']} ex-dividend {fe(ex)} ${q['rate']} before expiry" if ex>=today else f"last ex-dividend {int(m)}/{int(d)} (before today)")
        else: div[o['sym']]='put: no ex-dividend date listed'
I['divinfo']=div
I['swing_lots']=[dict(sym=l['sym'],acct=l['acct'],shares=l['shares'],avg=l['avg'],cost=l.get('cost'),covered=any(o['type']=='C' and o['acct']==l['acct'] and o['sym']==l['sym'] for o in pos['options'])) for l in swing]
if swing:
    s=swing[0]; call=next((o for o in pos['options'] if o['acct']==s['acct'] and o['sym']==s['sym'] and o['type']=='C'),None)
    sw=dict(prev.get('swing',{})); sw.update(sym=s['sym'],acct=s['acct'],shares=s['shares'],avg=s['avg'],lots=f"{s['shares']:g} sh, average ${s['avg']}")
    sw.update(covered=None)
    if call:
        h=new.get(okey(call['sym'],call['strike'],call['exp']),{}); sw.update(covered=f"the {call['qty']}x {fe(call['exp'])} {int(call['strike'])}C",assign_strike=int(call['strike']),premium=h.get('kept',0))
    I['swing']=sw
I['texts']=dict(prev.get('texts',{}))
I['texts']['fidelity']=[f"Cash: "+"; ".join(f"{a} ${v:,.2f}" for a,v in pos.get('cash',{}).items())+". Open orders: "+("; ".join(pos.get('orders',[])) or 'none')]
I['texts']['checks_status_extra']=[["warn","VERIFY: "+"; ".join(warn)]] if warn else []
I['texts']['changes']=[f"Closed since the last run: "+", ".join(f"{c['sym']} {c['k']}{c['type']} {c['result']}" for c in closed)] if closed else []
json.dump(I,open(R+'inputs.json','w'),indent=1)
print('inputs.json written; warnings:',warn or 'none'); print('closed_add',[(c['sym'],c['k'],c['result'],c['kept']) for c in closed])
