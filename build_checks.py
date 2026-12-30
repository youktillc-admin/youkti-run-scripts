import json, re, datetime as dt, sys
import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
I=json.load(open(R+'inputs.json'))
PORT=set(I['port'])
ETF={'SPY','VOO'}
prev=json.load(open(R+'checks_prev.json'))
TODAY=dt.date.fromisoformat(I['today']); YR=TODAY.year
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def fd(iso):
    if not iso or iso.startswith('beyond'): return 'beyond'
    y,m,d=map(int,iso[:10].split('-'))
    return f"{MON[m-1]} {d}" + ("" if y==YR else f" '{str(y)[2:]}")
def sd(iso,u):
    t=fd(iso)
    return t+'*' if (u and t!='beyond') else t
def pd_(s):
    try:
        mm=re.match(r"([A-Z][a-z]{2}) (\d+)(?: '(\d\d))?",s);
        return dt.date(2000+int(mm.group(3)) if mm.group(3) else YR, MON.index(mm.group(1))+1, int(mm.group(2)))
    except Exception: return None
earn={}
for kv in open(R+'earn.txt').read().strip().split(';'):
    k,v=kv.split('=',1); earn[k]=v
lean_raw={}
for ln in open(R+'lean_raw.txt'):
    p=ln.split()
    sym=p[0]
    def leg(x):
        if x=='null': return None
        a=x.split(',')
        return dict(exp=a[0],days=int(a[1]),move=float(a[2]),movePct=float(a[3]),lo=float(a[4]),hi=float(a[5]),skew=float(a[6]) if a[6] else None,dn=float(a[7]) if len(a)>7 and a[7] else None,up=float(a[8]) if len(a)>8 and a[8] else None)
    lean_raw[sym]=dict(S=float(p[1]),chg=float(p[2]),t=p[3],w2=leg(p[4]),m1=leg(p[5]),pcVol=(None if p[6]=='null' else float(p[6])),pcOI=float(p[7]),vol=int(p[8]))
def parse(line,stale):
    f=line.strip().split('|')
    b25=f[20].split(','); b35=f[21].split(',')
    d=dict(sym=f[0],S=float(f[1]),qt=f[2],H=float(f[3]),Hd=f[4],pbh=float(f[5]),nh=f[6]=='1',hp30=float(f[7]),hd40=f[8],hd50=f[9],hl=f[10],
           L=float(f[11]),Ld=f[12],pal=float(f[13]),nl=f[14]=='1',lp30=float(f[15]),ld40=f[16],ld50=f[17],ll=f[18],lu=f[19],
           b25=dict(t=b25[0],p=float(b25[1]),d40=b25[2],d50=b25[3],lvl=b25[4],u=(len(b25)>5 and b25[5]=='1')),b35=dict(t=b35[0],p=float(b35[1]),d40=b35[2],d50=b35[3],lvl=b35[4],u=(len(b35)>5 and b35[5]=='1')),
           pc=float(f[22]) if len(f)>22 and f[22] else None)
    return d
res={}
import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from compact import read_cboe
for ln in read_cboe(R+'cboe.txt').split('\n'):
    if ln.strip(): d=parse(ln,False); res[d['sym']]=d
STALE=set()
for ln in open(R+'stale_fid.txt'):
    if ln.strip():
        d=parse(ln,True); old=res[d['sym']]; d['Hd']=old['Hd']; d['Ld']=old['Ld']; lp=lean_raw[d['sym']]['pcVol']; d['pc']=lp if lp is not None else old['pc']; d['stale']=True; d['qt_old']=old['qt']; d['tfid']=lean_raw[d['sym']]['t']
        res[d['sym']]=d; STALE.add(d['sym'])
y1={}
try:
    for ln in open(R+'y1.txt'):
        p=ln.strip().split('|')
        if len(p)>=8: y1[p[0]]=p
except Exception as e: print('no y1',e)
def cross(hr,thr,start):
    pd=0;pp0=start;rm=0
    for days,p in sorted(hr):
        pp=max(rm,p);rm=pp
        if pp>=thr:
            w=(thr-pp0)/((pp-pp0) or 1); x=pd+max(0,min(1,w))*(days-pd)
            return fd((dt.datetime.fromisoformat(I.get('pull_utc') or I['run_utc'])+dt.timedelta(days=x)).date().isoformat())
        pd=days;pp0=pp
    return 'beyond ~12 mo'
def y1c(s,hr,thr,start):
    # compact y1 field "=p30,x40,x50" (computed in the browser): x = days from pull time or 'b' (beyond)
    v=s[1:].split(',')[{40:1,50:2}[thr]]
    if v=='b': return 'beyond ~12 mo'
    return fd((dt.datetime.fromisoformat(I.get('pull_utc') or I['run_utc'])+dt.timedelta(days=float(v))).date().isoformat())
def y1ser(s):
    # returns hr list for the old series format; [] when absent; the compact format returns ['C'] marker
    if s.startswith('='): return ['C']
    return hrparse(s) if s else []
def hrparse(s):
    return [(float(a.split(':')[0]),float(a.split(':')[1])) for a in s.split(';') if a]
def nearp(hr):
    return min(hr,key=lambda r:abs(r[0]-30))[1] if hr else None
def refd(s):
    if not s: return ''
    if '(today)' in s: return I['today']
    return s
def mdY(s):
    m,d,y=s.split('/'); return f"{y}-{m}-{d}"
prevmap={k:{r['sym']:r for r in prev[k]} for k in ('hi','lo','buy')}
def datechg(newtxt,oldtxt):
    a,b=pd_(newtxt),pd_(oldtxt)
    if a and b: return (a-b).days
    return None
def sgn(n): return ('+' if n>=0 else '')+str(n)+'d'
hi=[];lo=[];buy=[]
chgs={'hi':[],'lo':[],'buy':[]}
for sym,d in res.items():
    pw='Port' if sym in PORT else 'Watch'
    e=earn.get(sym,'?')
    pc=d['pc']
    stale=d.get('stale')
    lvl=d['hl'] if not d['nh'] else 'NEW HIGH'
    if d['hl']=='n/a': lvl='n/a'
    notes=[]
    pv=prevmap['hi'].get(sym)
    if pv:
        if pv['lvl']!=lvl:
            notes.append(f"CROSSED: {pv['lvl']} -> {lvl}"); chgs['hi'].append((sym,pv['lvl'],lvl,d['hp30'],pw))
        else:
            c40=datechg(fd(d['hd40']),pv['d40']);c50=datechg(fd(d['hd50']),pv['d50'])
            if lvl.startswith('ALERT') and ((c40 is not None and abs(c40)>=7) or (c50 is not None and abs(c50)>=7)):
                notes.append('CHANGE '+', '.join(x for x in [f"40% {sgn(c40)}" if c40 is not None and abs(c40)>=7 else '',f"50% {sgn(c50)}" if c50 is not None and abs(c50)>=7 else ''] if x))
            if lvl.startswith('ALERT'): notes.insert(0,f"stays {lvl}")
    if stale: notes.append(f"Cboe quote stale ({d['qt_old'][:10]}); recomputed on Fidelity live chains ~{d['tfid']} (price {d['S']:g})")
    row=dict(sym=sym,pw=pw,earn=e,price=f"{d['S']:g}",pc=pc,ref=f"{d['H']:g} ({refd(d['Hd'])})",pct=f"{d['pbh']:g}%",p30=f"{d['hp30']:g}%",d40=fd(d['hd40']),d50=fd(d['hd50']),lvl=lvl,notes='; '.join(notes))
    if sym in y1:
        p=y1[sym]; Sx=float(p[1]); X=float(p[2]); hr=y1ser(p[4]) if len(p)>4 else []
        if hr and hr[0]=='C':
            q=p[4][1:].split(','); row.update(y1ref=f"{X:g} ({mdY(p[3])})",y1pct=f"{round(max(0,(X-Sx)/X*100),1):g}%",y1p30=(f"{round(float(q[0]),1):g}%" if q[0]!='-' else '–'),y1d40=y1c(p[4],hr,40,0) if q[0]!='-' else '–',y1d50=y1c(p[4],hr,50,0) if q[0]!='-' else '–')
        else:
            row.update(y1ref=f"{X:g} ({mdY(p[3])})",y1pct=f"{round(max(0,(X-Sx)/X*100),1):g}%",y1p30=(f"{round(nearp(hr),1):g}%" if hr else '–'),y1d40=cross(hr,40,100 if Sx>=X else 0) if hr else '–',y1d50=cross(hr,50,100 if Sx>=X else 0) if hr else '–')
    hi.append((d['pbh'],row))
    lvl=d['ll'] if not d['nl'] else 'NEW LOW'
    if d['ll']=='n/a': lvl='n/a'
    notes=[]
    pv=prevmap['lo'].get(sym)
    if pv:
        if pv['lvl']!=lvl:
            notes.append(f"CROSSED: {pv['lvl']} -> {lvl}"); chgs['lo'].append((sym,pv['lvl'],lvl,d['lp30'],pw))
        else:
            c40=datechg(fd(d['ld40']),pv['d40']);c50=datechg(fd(d['ld50']),pv['d50'])
            if lvl.startswith('ALERT') and ((c40 is not None and abs(c40)>=7) or (c50 is not None and abs(c50)>=7)):
                notes.append('CHANGE '+', '.join(x for x in [f"40% {sgn(c40)}" if c40 is not None and abs(c40)>=7 else '',f"50% {sgn(c50)}" if c50 is not None and abs(c50)>=7 else ''] if x))
            if lvl.startswith('ALERT'): notes.insert(0,f"stays {lvl}")
    if d.get('Ld','') and '(today)' in d['Ld'] and lvl!='NEW LOW': notes.append(f"new 2-yr low {d['L']:g} set today; price has bounced above it")
    if stale: notes.append(f"Cboe quote stale ({d['qt_old'][:10]}); recomputed on Fidelity live chains ~{d['tfid']} (price {d['S']:g})")
    row=dict(sym=sym,pw=pw,earn=e,price=f"{d['S']:g}",pc=pc,ref=f"{d['L']:g} ({refd(d['Ld'])})",pct=f"{d['pal']:g}%",p30=f"{d['lp30']:g}%",d40=fd(d['ld40']),d50=fd(d['ld50']),lvl=lvl,notes='; '.join(notes))
    if sym in y1:
        p=y1[sym]; Sx=float(p[1]); X=float(p[5]); hr=y1ser(p[7]) if len(p)>7 else []
        if hr and hr[0]=='C':
            q=p[7][1:].split(','); row.update(y1ref=f"{X:g} ({mdY(p[6])})",y1pct=f"{round(max(0,(Sx-X)/X*100),1):g}%",y1p30=(f"{round(float(q[0]),1):g}%" if q[0]!='-' else '–'),y1d40=y1c(p[7],hr,40,0) if q[0]!='-' else '–',y1d50=y1c(p[7],hr,50,0) if q[0]!='-' else '–')
        else:
            row.update(y1ref=f"{X:g} ({mdY(p[6])})",y1pct=f"{round(max(0,(Sx-X)/X*100),1):g}%",y1p30=(f"{round(nearp(hr),1):g}%" if hr else '–'),y1d40=cross(hr,40,100 if Sx<=X else 0) if hr else '–',y1d50=cross(hr,50,100 if Sx<=X else 0) if hr else '–')
    lo.append((d['pal'],row))
    l25,l35=d['b25']['lvl'],d['b35']['lvl']
    parts=[]
    if l25 not in('none','n/a'): parts.append('-25% '+l25)
    if l35 not in('none','n/a'): parts.append('-35% '+l35)
    lv='; '.join(parts) if parts else ('n/a' if l25=='n/a' else 'none')
    notes=[]
    pv=prevmap['buy'].get(sym)
    if pv:
        if pv['lvl']!=lv:
            notes.append(f"CROSSED: {pv['lvl']} -> {lv}"); chgs['buy'].append((sym,pv['lvl'],lv,d['b25']['p'],pw))
        else:
            c40=datechg(fd(d['b25']['d40']),pv['a40']);c50=datechg(fd(d['b25']['d50']),pv['a50'])
            if lv!='none' and ((c40 is not None and abs(c40)>=7) or (c50 is not None and abs(c50)>=7)):
                notes.append('CHANGE -25% '+', '.join(x for x in [f"40% {sgn(c40)}" if c40 is not None and abs(c40)>=7 else '',f"50% {sgn(c50)}" if c50 is not None and abs(c50)>=7 else ''] if x))
            if lv!='none': notes.insert(0,f"stays {lv.split(';')[0]}")
    if stale: notes.append(f"Cboe quote stale ({d['qt_old'][:10]}); recomputed on Fidelity live chains ~{d['tfid']} (price {d['S']:g})")
    key=dt.date(2100,1,1)
    dd=pd_(fd(d['b25']['d40']))
    buy.append(((dd or key),dict(sym=sym,pw=pw,earn=e,price=f"{d['S']:g}",t25=d['b25']['t'],p90_25=f"{d['b25']['p']:g}%",a40=sd(d['b25']['d40'],d['b25']['u']),a50=sd(d['b25']['d50'],d['b25']['u']),t35=d['b35']['t'],p90_35=f"{d['b35']['p']:g}%",b40=sd(d['b35']['d40'],d['b35']['u']),b50=sd(d['b35']['d50'],d['b35']['u']),lvl=lv,notes='; '.join(notes))))
hi=[r for _,r in sorted(hi,key=lambda x:x[0])]
lo=[r for _,r in sorted(lo,key=lambda x:x[0])]
buy=[r for _,r in sorted(buy,key=lambda x:x[0])]
def lean_of(sym,skew,pcv,pco,vol):
    s=0;why=[]
    if skew is not None and sym not in ETF:
        if skew>=1.15: s+=1;why.append(f'calls ~10% out cost {skew:.2f}x the puts (upside priced in)')
        elif skew<=0.75: s-=1;why.append(f'puts ~10% out cost {1/skew:.2f}x the calls (protection in demand)')
        else: why.append(f'call/put prices balanced ({skew:.2f}x)')
    elif sym in ETF: why.append('index ETF: pricier puts are normal hedging (not counted)')
    hiT=1.8 if sym in ETF else 1.3
    if pcv is not None and vol>=500:
        if pcv<=0.7: s+=1;why.append(f'more call trading today (P/C vol {pcv:.2f})')
        elif pcv>=hiT: s-=1;why.append(f'more put trading today (P/C vol {pcv:.2f})')
        else: why.append(f'put/call volume balanced ({pcv:.2f})')
    else: why.append(f'too little volume to read ({vol} contracts)')
    if pco is not None:
        if pco<=0.7: s+=1;why.append(f'open positions lean to calls (P/C OI {pco:.2f})')
        elif pco>=hiT: s-=1;why.append(f'open positions lean to puts (P/C OI {pco:.2f})')
        else: why.append(f'open positions balanced (P/C OI {pco:.2f})')
    lean='Bullish' if s>=2 else 'Leaning bullish' if s==1 else 'Neutral' if s==0 else 'Leaning bearish' if s==-1 else 'Bearish'
    return lean,s,why
prevlean={r['sym']:r for r in prev['lean']}
lean=[]; leanflips=[]
for sym,v in lean_raw.items():
    skew=v['m1']['skew'] if v['m1'] else None
    ln,sc,why=lean_of(sym,skew,v['pcVol'],v['pcOI'],v['vol'])
    def L(x):
        if not x: return None
        S=v['S']
        o=dict(exp=f"{MON[int(x['exp'][:2])-1]} {int(x['exp'][3:])}",days=x['days'],movePct=x['movePct'],move=x['move'],lo=x['lo'],hi=x['hi'],edge='16d')
        if x['dn']: o.update(dn=x['dn'],dnPct=round((x['dn']/S-1)*100,1))
        if x['up']: o.update(up=x['up'],upPct=round((x['up']/S-1)*100,1))
        return o
    tt=v['t'].replace('pm',' PM').replace('am',' AM')
    flag=['ok',f"live · Fidelity {tt} ET"] if v['vol']>=500 else ['warn',f"thin: {v['vol']} contracts traded today (Fidelity {tt} ET)"]
    pl=prevlean.get(sym); ch=None
    if pl and pl['lean']!=ln:
        ch=pl['lean']
        if sym in PORT: leanflips.append(f"{sym} {pl['lean']} -> {ln}")
    lean.append(dict(sym=sym,pw='Port' if sym in PORT else 'Watch',price=v['S'],chg=v['chg'],w2=L(v['w2']),m1=L(v['m1']),pcVol=v['pcVol'],vol=v['vol'],lean=ln,score=sc,why='; '.join(why),src='Fidelity',flag=flag,changed=ch))
lean.sort(key=lambda r:(r['pw']!='Port',-(r['m1']['movePct'] if r['m1'] else 0)))
json.dump(dict(hi=hi,lo=lo,buy=buy,lean=lean,chgs=chgs,leanflips=leanflips,stale=sorted(STALE)),open(R+'checks_rows.json','w'))
print(len(hi),len(lo),len(buy),len(lean),'y1',len(y1))
print('hi alerts',[(r['sym'],r['lvl'],r['p30']) for r in hi if r['lvl']!='none'])
print('lo alerts',[(r['sym'],r['lvl'],r['p30']) for r in lo if r['lvl']!='none'])
print('buy alerts',[(r['sym'],r['lvl'],r['p90_25']) for r in buy if r['lvl']!='none'])
print('chgs',chgs); print('leanflips',leanflips)
