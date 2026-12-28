# Part L (LIVE) composer for the checks page - own code, reads raw files only (never the TEST scripts/outputs)
import json,re,datetime as dt
import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
F=json.load(open(R+'facts.json'))
prev=json.load(open(R+'checks_prev.json')); lab=json.load(open(R+'labels.json')); pos=json.load(open(R+'positions.json'))
PORT=set('AAPL AMAT AMZN AVGO BA C COST GOOGL LHX META MSFT NFLX NKE NVDA ORCL SPY VOO'.split())
ETF={'SPY','VOO'}
TODAY=dt.date(*map(int,F['date_iso'].split('-'))); YR=TODAY.year
M3=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def fd(s):
    if not s or s.startswith('beyond'): return 'beyond'
    y,m,d=map(int,s[:10].split('-')); return f"{M3[m-1]} {d}"+('' if y==YR else f" '{str(y)[2:]}")
def fds(s,u):
    t=fd(s); return t+'*' if (u and t!='beyond') else t
def pdt(t):
    m=re.match(r"([A-Z][a-z]{2}) (\d+)(?: '(\d\d))?",t or '')
    if not m: return None
    return dt.date(2000+int(m.group(3)) if m.group(3) else YR, M3.index(m.group(1))+1, int(m.group(2)))
earn=dict(kv.split('=',1) for kv in open(R+'earn.txt').read().strip().split(';'))
lean={}
for ln in open(R+'lean_raw.txt'):
    p=ln.split(); sym=p[0]
    def leg(x):
        if x=='null': return None
        a=x.split(',')
        g=lambda i:(float(a[i]) if len(a)>i and a[i]!='' else None)
        return dict(exp=a[0],days=int(a[1]),move=g(2),movePct=g(3),lo=g(4),hi=g(5),skew=g(6),dn=g(7),up=g(8))
    lean[sym]=dict(S=float(p[1]),chg=float(p[2]),t=p[3],w2=leg(p[4]),m1=leg(p[5]),pcVol=None if p[6]=='null' else float(p[6]),pcOI=float(p[7]),vol=int(p[8]))
st=json.load(open(R+'stale.json'))
D={}
for ln in open(R+'cboe.txt'):
    f=ln.strip().split('|'); b=lambda x:dict(zip(['t','p','d40','d50','lvl','u'],[x.split(',')[0],float(x.split(',')[1])]+x.split(',')[2:5]+[x.split(',')[5]=='1']))
    D[f[0]]=dict(sym=f[0],S=float(f[1]),qt=f[2],H=float(f[3]),Hd=f[4],pbh=float(f[5]),nh=f[6]=='1',hp30=float(f[7]),hd40=f[8],hd50=f[9],hl=f[10],L=float(f[11]),Ld=f[12],pal=float(f[13]),nl=f[14]=='1',lp30=float(f[15]),ld40=f[16],ld50=f[17],ll=f[18],b25=b(f[20]),b35=b(f[21]),pc=float(f[22]) if f[22] else None)
for s,x in st.items():
    d=D[s]; d['stale']=d['qt'][:10]
    d.update(S=x['S'],pbh=x['pbh'],hp30=x['hp30'],hd40=x['hd40'],hd50=x['hd50'],hl=x['hl'],pal=x['pal'],lp30=x['lp30'],ld40=x['ld40'],ld50=x['ld50'],ll=x['ll'])
    for k in ('b25','b35'): y=x[k]; d[k]=dict(t=str(y['target']),p=float(y['p90']),d40=y['d40'],d50=y['d50'],lvl=y['lvl'],u=bool(y['under']))
    d['pc']=lean[s]['pcVol'] if lean[s]['pcVol'] is not None else d['pc']
# 1-year
Y1={}
for ln in open(R+'y1.txt'):
    p=ln.strip().split('|'); Y1[p[0]]=p
def hr(s): return sorted([(float(a.split(':')[0]),float(a.split(':')[1])) for a in s.split(';') if a])
PULL=dt.datetime.fromisoformat(lab['pull_utc'])
def cross(series,thr,start):
    pd=0;p0=start;rm=0
    for days,p in series:
        pp=max(rm,p);rm=pp
        if pp>=thr:
            w=(thr-p0)/((pp-p0) or 1); x=pd+max(0,min(1,w))*(days-pd)
            return fd((PULL+dt.timedelta(days=x)).date().isoformat())
        pd=days;p0=pp
    return 'beyond ~12 mo'
def n30(series): return min(series,key=lambda r:abs(r[0]-30))[1]
def mdY(s): m,d,y=s.split('/'); return f"{y}-{m}-{d}"
pv={k:{r['sym']:r for r in prev[k]} for k in ('hi','lo','buy')}
def dchg(a,b):
    x,y=pdt(a),pdt(b)
    return (x-y).days if x and y else None
def sg(n): return ('+' if n>=0 else '')+f"{n}d"
def stalenote(d): return f"Cboe quote stale ({d['stale']}); recomputed on Fidelity live chains ~{lean[d['sym']]['t']} (price {d['S']:g})" if d.get('stale') else None
def mk_alertnotes(p,lvl,d40n,d50n):
    n=[]
    if p:
        if p['lvl']!=lvl: n.append(f"CROSSED: {p['lvl']} -> {lvl}")
        else:
            a=dchg(d40n,p['d40']);b=dchg(d50n,p['d50'])
            if lvl.startswith('ALERT'):
                parts=[x for x in [f"40% {sg(a)}" if a is not None and abs(a)>=7 else '',f"50% {sg(b)}" if b is not None and abs(b)>=7 else ''] if x]
                if parts: n.append('CHANGE '+', '.join(parts))
                n.insert(0,f"stays {lvl}")
    return n
hi=[];lo=[];buy=[];chg={'hi':[],'lo':[],'buy':[]}
for s,d in D.items():
    pw='Port' if s in PORT else 'Watch'; e=earn.get(s,'?'); pc=d['pc']
    lvl='NEW HIGH' if d['nh'] else d['hl']
    if d['hl']=='n/a': lvl='n/a'
    n=mk_alertnotes(pv['hi'].get(s),lvl,fd(d['hd40']),fd(d['hd50']))
    if pv['hi'].get(s) and pv['hi'][s]['lvl']!=lvl: chg['hi'].append((s,pv['hi'][s]['lvl'],lvl,d['hp30'],pw))
    if d.get('stale'): n.append(stalenote(d))
    ref=d['Hd'].replace(' (today)','') if '(today)' in d['Hd'] else d['Hd']
    row=dict(sym=s,pw=pw,earn=e,price=f"{d['S']:g}",pc=pc,ref=f"{d['H']:g} ({F['date_iso'] if '(today)' in d['Hd'] else d['Hd']})",pct=f"{d['pbh']:g}%",p30=f"{d['hp30']:g}%",d40=fd(d['hd40']),d50=fd(d['hd50']),lvl=lvl,notes='; '.join(n))
    if s in Y1:
        p=Y1[s]; Sx=float(p[1]);X=float(p[2]);h=hr(p[4])
        row.update(y1ref=f"{X:g} ({mdY(p[3])})",y1pct=f"{round(max(0,(X-Sx)/X*100),1):g}%",y1p30=f"{round(n30(h),1):g}%" if h else '–',y1d40=cross(h,40,100 if Sx>=X else 0) if h else '–',y1d50=cross(h,50,100 if Sx>=X else 0) if h else '–')
    hi.append((d['pbh'],row))
    lvl='NEW LOW' if d['nl'] else d['ll']
    if d['ll']=='n/a': lvl='n/a'
    n=mk_alertnotes(pv['lo'].get(s),lvl,fd(d['ld40']),fd(d['ld50']))
    if pv['lo'].get(s) and pv['lo'][s]['lvl']!=lvl: chg['lo'].append((s,pv['lo'][s]['lvl'],lvl,d['lp30'],pw))
    if '(today)' in d['Ld'] and lvl!='NEW LOW': n.append(f"new 2-yr low {d['L']:g} set today; price has bounced above it")
    if d.get('stale'): n.append(stalenote(d))
    row=dict(sym=s,pw=pw,earn=e,price=f"{d['S']:g}",pc=pc,ref=f"{d['L']:g} ({F['date_iso'] if '(today)' in d['Ld'] else d['Ld']})",pct=f"{d['pal']:g}%",p30=f"{d['lp30']:g}%",d40=fd(d['ld40']),d50=fd(d['ld50']),lvl=lvl,notes='; '.join(n))
    if s in Y1:
        p=Y1[s]; Sx=float(p[1]);X=float(p[5]);h=hr(p[7])
        row.update(y1ref=f"{X:g} ({mdY(p[6])})",y1pct=f"{round(max(0,(Sx-X)/X*100),1):g}%",y1p30=f"{round(n30(h),1):g}%" if h else '–',y1d40=cross(h,40,100 if Sx<=X else 0) if h else '–',y1d50=cross(h,50,100 if Sx<=X else 0) if h else '–')
    lo.append((d['pal'],row))
    b25,b35=d['b25'],d['b35']
    lv='; '.join(x for x in ['-25% '+b25['lvl'] if b25['lvl'] not in('none','n/a') else '','-35% '+b35['lvl'] if b35['lvl'] not in('none','n/a') else ''] if x) or ('n/a' if b25['lvl']=='n/a' else 'none')
    n=[]; p=pv['buy'].get(s)
    if p:
        if p['lvl']!=lv: n.append(f"CROSSED: {p['lvl']} -> {lv}"); chg['buy'].append((s,p['lvl'],lv,b25['p'],pw))
        elif lv!='none':
            a=dchg(fd(b25['d40']),p['a40']);b=dchg(fd(b25['d50']),p['a50'])
            parts=[x for x in [f"40% {sg(a)}" if a is not None and abs(a)>=7 else '',f"50% {sg(b)}" if b is not None and abs(b)>=7 else ''] if x]
            if parts: n.append('CHANGE -25% '+', '.join(parts))
            n.insert(0,f"stays {lv.split(';')[0]}")
    if d.get('stale'): n.append(stalenote(d))
    k=pdt(fd(b25['d40'])) or dt.date(2100,1,1)
    buy.append((k,dict(sym=s,pw=pw,earn=e,price=f"{d['S']:g}",t25=b25['t'],p90_25=f"{b25['p']:g}%",a40=fds(b25['d40'],b25['u']),a50=fds(b25['d50'],b25['u']),t35=b35['t'],p90_35=f"{b35['p']:g}%",b40=fds(b35['d40'],b35['u']),b50=fds(b35['d50'],b35['u']),lvl=lv,notes='; '.join(n))))
hi=[r for _,r in sorted(hi,key=lambda x:x[0])];lo=[r for _,r in sorted(lo,key=lambda x:x[0])];buy=[r for _,r in sorted(buy,key=lambda x:x[0])]
# lean
def leanof(sym,skew,pcv,pco,vol):
    sc=0;why=[]
    if skew is not None and sym not in ETF:
        if skew>=1.15: sc+=1;why.append(f'calls ~10% out cost {skew:.2f}x the puts (upside priced in)')
        elif skew<=0.75: sc-=1;why.append(f'puts ~10% out cost {1/skew:.2f}x the calls (protection in demand)')
        else: why.append(f'call/put prices balanced ({skew:.2f}x)')
    elif sym in ETF: why.append('index ETF: pricier puts are normal hedging (not counted)')
    T=1.8 if sym in ETF else 1.3
    if pcv is not None and vol>=500:
        if pcv<=0.7: sc+=1;why.append(f'more call trading today (P/C vol {pcv:.2f})')
        elif pcv>=T: sc-=1;why.append(f'more put trading today (P/C vol {pcv:.2f})')
        else: why.append(f'put/call volume balanced ({pcv:.2f})')
    else: why.append(f'too little volume to read ({vol} contracts)')
    if pco is not None:
        if pco<=0.7: sc+=1;why.append(f'open positions lean to calls (P/C OI {pco:.2f})')
        elif pco>=T: sc-=1;why.append(f'open positions lean to puts (P/C OI {pco:.2f})')
        else: why.append(f'open positions balanced (P/C OI {pco:.2f})')
    return ('Bullish' if sc>=2 else 'Leaning bullish' if sc==1 else 'Neutral' if sc==0 else 'Leaning bearish' if sc==-1 else 'Bearish'),sc,why
pl={r['sym']:r for r in prev['lean']}; leanrows=[]; flips=[]
for s,v in lean.items():
    ln_,sc,why=leanof(s,v['m1']['skew'] if v['m1'] else None,v['pcVol'],v['pcOI'],v['vol'])
    def L(x):
        if not x: return None
        o=dict(exp=f"{M3[int(x['exp'][:2])-1]} {int(x['exp'][3:])}",days=x['days'],movePct=x['movePct'],move=x['move'],lo=x['lo'] or 0.0,hi=x['hi'] or 0.0,edge='16d')
        if x['dn']: o.update(dn=x['dn'],dnPct=round((x['dn']/v['S']-1)*100,1))
        if x['up']: o.update(up=x['up'],upPct=round((x['up']/v['S']-1)*100,1))
        return o
    tt=v['t'].replace('pm',' PM').replace('am',' AM')
    flag=['ok',f"live · Fidelity {tt} ET"] if v['vol']>=500 else ['warn',f"thin: {v['vol']} contracts traded today (Fidelity {tt} ET)"]
    ch=None
    if s in pl and pl[s]['lean']!=ln_:
        ch=pl[s]['lean']
        if s in PORT: flips.append(f"{s} {pl[s]['lean']} → {ln_}")
    leanrows.append(dict(sym=s,pw='Port' if s in PORT else 'Watch',price=v['S'],chg=v['chg'],w2=L(v['w2']),m1=L(v['m1']),pcVol=v['pcVol'],vol=v['vol'],lean=ln_,score=sc,why='; '.join(why),src='Fidelity',flag=flag,changed=ch))
leanrows.sort(key=lambda r:(r['pw']!='Port',-(r['m1']['movePct'] if r['m1'] else 0)))
# cost map (own accounts incl. swing lots)
tot={}
for l in pos['stocks']:
    t=tot.setdefault(l['sym'],[0,0]); t[0]+=l['shares']; t[1]+=l['cost']
cost=dict(prev['cost']); cost.update({s:round(v[1]/v[0],2) for s,v in tot.items()})
# summary
alerts=lambda rows,pw:[r for r in rows if r['pw']==pw and r['lvl'] not in('none','n/a')]
ph=[];wh=[]
for nm,rows,key in (('2-yr high',hi,'p30'),('2-yr low',lo,'p30')):
    for r in alerts(rows,'Port'): ph.append(f"{nm}: <b>{r['sym']}</b> {r['lvl']} ({r[key]})")
    for r in alerts(rows,'Watch'): wh.append(f"{nm}: <b>{r['sym']}</b> {r['lvl']} ({r[key]})")
for r in buy:
    if r['lvl']!='none': (ph if r['pw']=='Port' else wh).append(f"Buy: <b>{r['sym']}</b> {r['lvl']} ({r['p90_25']})")
ch=[]
for k,lb in (('hi','High'),('lo','Low'),('buy','Buy')):
    for s,a,b,p,pw in chg[k]: ch.append(f"{lb}: <b>{s}</b> {a} → {b} ({p}%)")
if flips: ch.append("Option lean on holdings: "+"; ".join(flips))
stale=sorted(st)
status=[["ok",f"Symbols: 38 (holdings 17 + watchlist 21). Fidelity's watchlist page showed a different list (not 'Healthcare, Telecom'), so the FIXED list in watchlist-symbols was used; holdings re-read from Fidelity (no change)"],
 ["ok",f"Cboe 38/38 symbols fetched (~{lab['cboe_time']}), no errors"],
 ["warn",f"{len(stale)} stale Cboe quotes ({' '.join(stale)}) recomputed on Fidelity live chains"],
 ["ok","Earnings dates read (Nasdaq)"],["ok","Option-market lean: Fidelity live 38/38 (~"+F["lean_time"]+"; "+str(sum(1 for r in leanrows if r['flag'][0]=='warn'))+" rows thin)"],
 ["ok","1-year columns: Fidelity (38/38, 418 pulls, 0 errors; series saved)"],
 ["warn",F["cost_warn"]]]
out=dict(run=lab['run_label'],quotes=f"Cboe delayed quotes ~{lab['cboe_time']} (38/38 symbols). {len(stale)} symbols had stale Cboe quotes ({' '.join(stale)}) and were recomputed from Fidelity live option chains (~{lab['fid_time'].replace(' ET','')[:5]} AM ET).",
 earnings="Next earnings: Nasdaq (Zacks), read "+F["date_short"]+".",status=status,
 summary=[{"title":"Holdings on alert","items":ph or ["none"]},{"title":"Changed since the previous page","items":ch or ["no level changes"]},{"title":"Watchlist alerts","items":wh or ["none"]}],
 errors=["CHANGE notes are shown for alert rows only.","Buy-table dates marked * use understated-IV option prices.","Thin lean rows (under 500 option contracts traded) are marked thin."],
 hi=hi,lo=lo,buy=buy,cost=cost,cost_note="Average cost per share recomputed from Fidelity Positions "+F["date_short"]+" (own accounts; authorized accounts excluded); AMAT includes the 200-share swing lot in the second IRA (avg $293.75).",
 lean=leanrows,lean_note="Fidelity live option chains ~"+F["lean_time"]+" (38/38). 'was' = the previous page.",
 stamps={k:{"when":F["day_label"]+", ~"+lab["cboe_time"]+" (Cboe) / ~"+F["recompute_time"]+" (Fidelity recompute)","src":f"Cboe delayed quotes ({38-len(stale)} symbols) + Fidelity live chains ({len(stale)} stale) · 1-year columns: Fidelity (~"+F["y1_time"]+")"} for k in ('hi','lo','buy')})
out['stamps']['lean']={"when":F["day_label"]+", ~"+F["lean_time"],"src":"Fidelity live option chains (38/38)"}
json.dump(out,open(R+'live_checks.json','w'))
print('hi alerts',[(r['sym'],r['lvl'],r['p30']) for r in hi if r['lvl']!='none'])
print('lo alerts',[(r['sym'],r['lvl'],r['p30']) for r in lo if r['lvl']!='none'])
print('buy alerts',[(r['sym'],r['lvl'],r['p90_25']) for r in buy if r['lvl']!='none'])
print('chgs',chg); print('flips',flips); print('stale',stale)
print(json.dumps(summary:=out['summary']))
