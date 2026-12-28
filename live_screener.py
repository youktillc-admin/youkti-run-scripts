import json,re,datetime as dt
from decimal import Decimal,ROUND_HALF_UP
import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
F=json.load(open(R+'facts.json'))
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def fe(i): return f"{MON[int(i[5:7])-1]} {int(i[8:10])}"
def ff(i): return fe(i)+', '+i[:4]
lab=json.load(open(R+'labels.json')); FT=lab['fid_time']; CT=lab['cboe_time']; RL=lab['run_label']
prev=json.load(open(R+'screener_prev.json'))
ck=json.load(open(R+'live_checks.json'))
pos=json.load(open(R+'positions.json')); qd=json.load(open(R+'quotes_div.json'))
earn=dict(kv.split('=',1) for kv in open(R+'earn.txt').read().strip().split(';'))
hi={r['sym']:r for r in ck['hi']}; lo={r['sym']:r for r in ck['lo']}; buy={r['sym']:r for r in ck['buy']}
pn=lambda s:float(str(s).replace('%',''))
rows=[l.strip().split('|') for l in open(R+'rows_new.txt') if l.strip()]
PX={r[0]:(float(r[4]),float(r[5])) for r in rows}
# own holdings
acc={}
for l in pos['stocks']:
    if l.get('swing'): continue
    a=acc.setdefault((l['sym'],l['acct']),[0,0]); a[1]=(a[0]*a[1]+l['shares']*l['avg'])/(a[0]+l['shares']); a[0]+=l['shares']
HOLD={}
for (s,a),v in acc.items():
    if s not in HOLD or v[0]>HOLD[s][0]: HOLD[s]=(v[0],v[1])
PORT=set(HOLD)
COV={"AVGO":0,"GOOGL":8,"AMZN":2,"AMAT":3,"NVDA":43,"MSFT":3,"AAPL":2,"COST":0,"SPY":0}
NOHOLD={'META'}
# ranks for stars
syms=list(hi)
def rank(d,rev=False):
    o=sorted(d.items(),key=lambda kv:kv[1],reverse=rev);rk={};i=0
    while i<len(o):
        j=i
        while j+1<len(o) and o[j+1][1]==o[i][1]: j+=1
        for k in range(i,j+1): rk[o[k][0]]=(i+j)/2+1
        i=j+1
    return rk
ra=rank({s:pn(hi[s]['pct']) for s in syms}); rb=rank({s:pn(buy[s]['p90_25']) for s in syms},True)
comb=sorted(syms,key=lambda s:((ra[s]+rb[s])/2,ra[s]))
trim=[s for s in comb if s in PORT][:5]
def addk(s):
    l=pn(lo[s]['p30']); g=0 if l<40 else 1 if l<50 else 2
    return (g,int(pn(lo[s]['pct'])//10),-pn(hi[s]['pct']))
under=[s for s in sorted(syms,key=addk) if pn(lo[s]['p30'])<40][:7]
stale=set(s for s in syms if 'stale' in (hi[s]['notes'] or ''))
def day(s):
    c=PX[s][1]; return f"{s} {c:+.1f}% today ("+("UP" if c>0.5 else "down" if c<-0.5 else "flat")+" day"+(" - calls pay more" if c>0.5 else "")+")"
def fails(r):
    s,e,K,t,p,chg,b,a,mid,pc,asg,ret,cd,ex,sp,pct,days,oi,spr,yr,mult=r
    b,a=float(b),float(a);m=(b+a)/2;sp_=(a-b)/m*100;f=[];call=t=='C'
    if float(yr)<(8 if call else 12): f.append('yr<8' if call else 'yr<12')
    if int(oi)<100: f.append('oi<100')
    if sp_>10: f.append(f'spr {sp_:.0f}%')
    if float(asg)>30: f.append(f'assign {float(asg):.0f}%')
    if call and float(pct)<5: f.append('sell<5%')
    if (not call) and float(pct)>-5: f.append('buy<5%')
    return f
def iso(lbl): m,d=lbl.split(); return f"2027-{MON.index(m)+1:02d}-{int(d):02d}"
ROW_NOTES={"cc:AVGO":"; 0 free shares: all 3 AVGO calls open already (300 of 308 sh); shown for reference","cc:AMZN":"; your trim plan: 300 of 540 sh in 3 tranches ($278-287 / $305-325 / $340-365), 240 core uncovered; this call = tranche 1 ($278-287); 2 contracts still free (1 open Jan 29 285C)","cc:COST":"; 0 free shares: 1 COST call open on 100 sh; reference only","cc:SPY":"; only ~68 SPY shares: 0 contracts coverable (need 100); reference only"}
def mkrow(r):
    s,e,K,t,p,chg,b,a,mid,pc_,asg,ret_,cd_,ex_,sp,pct,days,oi,spr,yr,mult=r
    call=t=='C'; K=float(K);b=float(b);a=float(a);days=int(days);p=float(p);prem=(b+a)/2
    tied=p if call else K
    cdr=tied*100*0.05*days/365; pcr=prem*100
    row=dict(m=None,sym=s,earn=earn.get(s,'?'),price=round(p,2),exp=e,k=K,bid=b,ask=a,prem=round(prem,3),pc=round(pcr),assign=round(float(asg),1),ret=round(prem/tied*100,2),cd=round(cdr),extra=round(pcr-cdr))
    h,l,bu=hi[s],lo[s],buy[s]; st=' · Cboe quote stale, recomputed on Fidelity' if s in stale else ''
    spct=(a-b)/prem*100; yr_=prem/tied*100*365/days; mu=pcr/cdr
    f=fails(r); thin=(not call) and int(oi)<100
    if call:
        sell=K+prem; row.update(cb=HOLD.get(s,(0,None))[1] if s in HOLD else None,cov=COV.get(s,0),sell=round(sell,2),sellPct=round((sell/p-1)*100,1),ctx=f"high {h['lvl']} (P30 {h['p30']}, {h['pct']} below 2-yr high){st}")
        row['cb']=round(HOLD[s][1],2) if s in HOLD else None
    else:
        bp=K-prem; bl=bu['lvl']
        row.update(t25=bu['t25'],cash=int(round(K*100)),buy=round(bp,2),buyPct=round((bp/p-1)*100,1),cbCur=None,cbNew=round(bp,2),ctx=f"buy -25% {bl.replace('-25% ','').split(';')[0] if bl!='none' else 'none'} ({bu['p90_25']}); low {l['lvl']} ({l['p30']}, {l['pct']} above 2-yr low){st}")
        if s in HOLD and s not in NOHOLD:
            sh,avg=HOLD[s]; row['cbCur']=round(avg,2); row['cbNew']=round((sh*avg+100*bp)/(sh+100),2)
    notes=[f"Fidelity ~{FT}; {day(s)}; ~{yr_:.0f}%/yr for {days} days (~{mu:.1f}× CD · ~{yr_:.0f}%/yr)",f"earnings {earn.get(s,'?')}"]
    m='G' if not f else 'Y'
    if thin: m='Y'; notes.append(f"THIN: open interest only {oi}, bid/ask {b}/{a} very wide - premium not reliable; not rated")
    else:
        lock=(sell<(HOLD[s][1] if s in HOLD else 0)) if call else ((K-prem)>p)
        if lock: m='R'; notes.append('locks in a loss')
        elif f:
            al=(call and h['lvl'] in('ALERT-40','ALERT-50','NEW HIGH')) or ((not call) and (bu['lvl']!='none' or l['lvl'] in('ALERT-40','ALERT-50','NEW LOW')))
            liq=int(oi)>=100 and spct<=15
            if al and liq:
                m='B'; why=f"high {h['lvl']}" if call else (f"buy -25% {bu['lvl']}" if bu['lvl']!='none' else f"low {l['lvl']}")
                notes.append(f"blue: {why}, fails a green test ({', '.join(f)})")
            else: notes.append('Y because: '+', '.join(f))
    row['m']=m
    row['star']='trim' if (call and s in trim) else 'add' if ((not call) and s in under) else None
    if row['star']=='add' and not thin: notes.append('near a good price already: buying shares outright is an alternative to the put')
    row['notes']='; '.join(notes)
    return row
cc=[];csp=[]
nvc=f"{COV['NVDA']} contracts coverable on main-IRA NVDA ({HOLD['NVDA'][0]:,.0f} sh)"
for r in rows:
    s,t,K=r[0],r[3],float(r[2])
    if t=='P': continue
    row=mkrow(r)
    if s=='NVDA' and K<230: row['notes']+=f"; Income call: low assignment chance; your trim price is $230; 1-2 contracts only; {nvc}; the 400 swing shares in the second IRA are NOT covered by any call now"
    if s=='NVDA' and K<230 and not any(l.split('|')[0]=='NVDA' and l.split('|')[3]=='C' and float(l.split('|')[2])>=230 for l in ["|".join(x) for x in rows]): row['notes']+='; No liquid $230 trim call today (21-60 day window: bid/ask spread over 15% or open interest under 100), so no trim row'
    elif s=='NVDA': row['notes']+=f"; Trim call at your $230 level (21-60 day window); premium is small; {nvc}"
    elif s=='AAPL' and K in(370.0,380.0):
        row['m']='Y'; row['star']='trim' if 'AAPL' in trim else None
        row['notes']=f"Her watch row: {day('AAPL')}; ~{row['ret']*365/int(r[16]):.1f}%/yr for {r[16]} days; sells ~${row['sell']:.2f} if assigned ({row['sellPct']}% above price)"+("; Feb 19 is outside the 15-50 day window; shown because it is your chosen contract; Q4 earnings (~late Jan) likely inside" if int(r[16])>50 else '')
    else: row['notes']+=ROW_NOTES.get('cc:'+s,'')
    cc.append(row)
for r in rows:
    if r[3]!='P': continue
    row=mkrow(r); s=r[0]
    if s=='NVDA': row['notes']+=f"; holds {HOLD['NVDA'][0]:.0f} sh @ ${HOLD['NVDA'][1]:.2f}: new avg ${row['cbNew']} with 1 contract; pairs with the NVDA call rows; second-IRA swing shares are separate"
    elif s=='ORCL':
        sh,avg=HOLD['ORCL']; bp=row['buy']; c=lambda n:round((sh*avg+100*n*bp)/(sh+100*n),2)
        row['notes']+=f"; cost basis if assigned: 1 contract ${c(1)}, 2 contracts ${c(2)}, 3 contracts ${c(3)} (current avg ${avg}); premium stays as cash (net of premium = strike - premium = ${bp:.2f}); ORCL {(PX['ORCL'][0]/avg-1)*100:.0f}% vs avg cost, Hold list (puts only)"
    elif s in HOLD and s not in NOHOLD: row['notes']+=f"; holds {HOLD[s][0]:g} sh @ ${HOLD[s][1]:.2f}: new avg ${row['cbNew']} with 1 contract"
    csp.append(row)
order={'G':0,'B':1,'R':2,'Y':3}; ROWORD={(r[0],r[1],float(r[2])):i for i,r in enumerate(rows)}
for L in (cc,csp): L.sort(key=lambda x:(order[x['m']],ROWORD[(x['sym'],x['exp'],x['k'])]))
# rolls
hist={(p['sym'],int(p['k']),p['expIso']):p for p in prev['positions']}
today=F['date_iso']
def divtxt(s,t,e):
    q=qd.get(s)
    if not q or not q.get('exdate'): return 'no ex-dividend date listed' if t=='C' else 'put: no ex-dividend date listed'
    m,d,y=q['exdate'].split('/'); ex=f"{y}-{m}-{d}"
    if t=='C':
        if today<=ex<=e: return f"ex-dividend {fe(ex)} ${q['rate']} before expiry (check early-assignment risk)"
        return f"ex-dividend {fe(ex)} ${q['rate']} already passed; next ex-dividend date not listed" if ex<today else f"ex-dividend {fe(ex)} is after expiry"
    return f"{s} ex-dividend {fe(ex)} is after expiry" if ex>e else f"{s} ex-dividend {fe(ex)} ${q['rate']} before expiry" if ex>=today else f"last ex-dividend {int(m)}/{int(d)} (before today)"
rolls=[];BB=[]
def leg(x):
    a=x.split(' ',1)[1].split(',') if not x.endswith('none') else None
    return None if a is None else dict(exp=a[0],k=float(a[1]),b=float(a[2]),a=float(a[3]),d=float(a[4]),days=int(a[5]),net=float(a[6]))
for ln in open(R+'rolls_raw.txt'):
    f=ln.strip().split('|'); s,t,e,K,q=f[0],f[1],f[2],float(f[3]),int(f[4]); cb,ca,dl,oi,days=float(f[6]),float(f[7]),float(f[8]),int(f[9]),int(f[10])
    info=hist[(s,int(K),e)]; p=PX[s][0]; mid=(cb+ca)/2
    intr=max(0,p-K) if t=='C' else max(0,K-p); tv=mid-intr; otm=(K-p) if t=='C' else (p-K); pv=otm/p*100
    money=f"OTM ${otm:.2f} ({pv:.1f}%)" if otm>=0 else f"ITM ${-otm:.2f} ({-pv:.1f}%)"
    asg=round(dl*100,2); watch=asg>25 or (t=='C' and pv<5); m='Y' if watch else 'G'
    if otm<0: m='R'
    flag=("watch - " if watch else "out of the money; no action needed; ")+(f"assignment chance {asg:.0f}% > 25%; " if asg>25 else '')+((f"within 5% of the strike ({pv:.1f}%); " if t=='C' else f"within {pv:.1f}% of the strike; ") if 0<=pv<5 else '')+f"time value ~${tv:.2f}; {divtxt(s,t,e)}"+('; no early-assignment risk (out of the money)' if (t=='C' and otm>=0) else '')
    kept=info['kept']; ksh=info['keptSh']; eff=(K+ksh) if t=='C' else (K-ksh)
    def mk(x):
        l=leg(x)
        if not l: return None
        nm=(l['b']+l['a'])/2; net=l['net']; fees=round(0.65*2*q,2)
        est=round(net*100*q-fees,2); ka=round(kept+est,2); kas=round(ka/(100*q),2)
        e2=(l['k']+kas) if t=='C' else (l['k']-kas)
        return dict(exp=fe(l['exp']),k=l['k'],bid=l['b'],ask=l['a'],assign=round(l['d']*100,2),days=l['days'],btc=dict(c=f"{s} {fe(e)} {K:g}{t}",bid=cb,ask=ca,mid=round(mid,3)),sto=dict(c=f"{s} {fe(l['exp'])} {l['k']:g}{t}",bid=l['b'],ask=l['a'],mid=round(nm,2)),type='Net Credit' if net>=0 else 'Net Debit',nBid=round(l['b']-ca,2),nMid=round(net,3),nAsk=round(l['a']-cb,2),fees=fees,est=est,keptAfter=ka,keptAfterSh=kas,eff=round(e2,2),net=int(Decimal(str(round(net*100*q,6))).quantize(Decimal(1),rounding=ROUND_HALF_UP)),nat=None)
    even,deb,near=mk(f[11]),mk(f[12]),mk(f[13])
    n=[]
    if even is None: n.append('no later expiry inside the 60-day window (next listed expiry is beyond Feb 21), so no roll pick')
    else:
        if deb and deb['k']==even['k'] and deb['exp']==even['exp']: n.append(f"even and <=$1-debit picks are the same: {even['exp']} {even['k']:g}{t}")
        else:
            n.append(f"even pick: {even['exp']} {even['k']:g}{t} ({even['nMid']:+.2f}/sh at mid)")
            if deb: n.append(f"<=$1 debit pick: {deb['exp']} {deb['k']:g}{t} ({deb['nMid']:+.2f}/sh at mid)")
        if near and near['exp']!=even['exp']: n.append(f"nearest later expiry at about even: {near['exp']} {near['k']:g}{t} ({near['nMid']:+.2f}/sh at mid)")
    if s=='AMZN': n.append('assignment = planned trim (tranche 1); rolling is optional')
    n.append(f'quotes ~{FT}')
    left=round(kept-mid*100*q,2); pk=left/kept*100 if kept else 0
    bb=(f"buy back now keeps ~${max(left,0):,.0f} ({pk:.1f}%) of the premium kept so far"+(' - OK tier (50-60%)' if 50<=pk<60 else '')) if pk>0 else 'buy back not attractive (costs more than kept)'
    if pk>=60 and days>=7 and mid>=0.10: BB.append((s,K,fe(e),t,left,round(pk,1)))
    rolls.append(dict(sym=s,type=t,qty=q,exp=fe(e),expFull=ff(e),k=int(K) if K==int(K) else K,acct=info['acct'],earn=earn.get(s,'?'),opened=info['opened'],rolled=info['rolled'],days=days,price=round(p,2),money=money,mid=round(mid,3),assign=asg,kept=kept,keptSh=ksh,eff=round(eff,2),cb=info['cb'],shares=info['shares'],m=m,notes='; '.join(n),start=info['start'],expIso=e,bid=cb,ask=ca,tv=round(tv,3),flag=flag,even=even,deb=deb,buyback=bb))
pk_=['sym','type','qty','exp','expFull','k','acct','earn','opened','rolled','days','price','money','mid','assign','kept','keptSh','eff','cb','shares','m','notes','start','expIso']
positions=[{k:r[k] for k in pk_} for r in rolls]
swings=[]
for l in [x for x in pos['stocks'] if x.get('swing')]:
    px=PX[l['sym']][0]; av=l['avg']
    lots=F['lots'][l['sym']]
    swings.append(dict(sym=l['sym'],acct=l['acct'],lots=lots,shares=l['shares'],cost=round(l['cost'],2),price=px,levels=[3,5,7.5],asof=f"Fidelity ~{FT} "+F["date_short"],notes=f"{(px/av-1)*100:+.1f}% vs average ${av:.2f}; +3% level ${av*1.03:.2f}, +5% ${av*1.05:.2f}, +7.5% ${av*1.075:.2f}. Not covered by calls."))
al=lambda rr:', '.join(f"{r['sym']} {r['lvl']}" for r in rr if r['lvl']!='none') or 'none'
hold_t=f"Hold list: NKE shows a 2-yr LOW alert only ({lo['NKE']['lvl']}); NFLX none; neither has a high-check alert - no promotion. ORCL ~{PX['ORCL'][0]:.1f} vs avg ${HOLD['ORCL'][1]:.2f} = {(PX['ORCL'][0]/HOLD['ORCL'][1]-1)*100:.1f}% (+20% trigger ~${HOLD['ORCL'][1]*1.2:.2f} not reached) - stays Hold (no calls); ORCL puts stay on the add list."
cnt=lambda L,m:sum(1 for r in L if r['m']==m)
s=dict(prev)
s.update(run=RL,quotes=f"Fidelity live option chains and quotes ~{FT} (all {len(cc)} call rows, {len(csp)} put rows, the {len(rolls)} open short options and their roll candidates).",
 checks=f"Check context from this run (Cboe 38/38 at ~{CT}; {len(stale)} stale symbols recomputed on Fidelity chains).",cc=cc,csp=csp,rolls=rolls,positions=positions,swings=swings)
s['status']=[["ok",f"Prices from Fidelity live chains ~{FT}: {len(cc)} call rows, {len(csp)} put rows and all {len(rolls)} open short options re-priced"],
 ["ok","Checks (Cboe + Fidelity recompute): HIGH "+al(ck['hi'])+"; LOW "+al(ck['lo'])+"; BUY "+al(ck['buy'])],
 ["ok",F["activity_status"]],
 ["warn",F["gaps"]],
 ["warn",F["order_status"]]]
s['changes']=[f"Rows now: {cnt(cc,'G')} G calls + {cnt(cc,'B')} B, {cnt(csp,'G')} G puts + {cnt(csp,'B')} B; trim stars {', '.join(trim)}; add stars {', '.join(under)}",F["changes2"]]
s['hold']=hold_t
oo=[]
for r in rolls: oo.append(f"{r['sym']} {r['exp']} {r['k']}{r['type']} mid {r['mid']:.2f}, {r['money']}, {r['m']}")
s['fidelity']=[F['cash_orders'],"Open short options (all main Rollover IRA): "+"; ".join(oo)+".",F['exdiv']]
s['errors']=[f"Thin put rows (open interest under 100 / wide bid-ask) are rated Y: "+' '.join(r['sym'] for r in csp if 'THIN' in r['notes']),"Activity page 2 (Nov 24-30) not read","Feb 5 and Feb 12 expiries are not listed; roll picks use Jan 29 / Feb 19 only"]
s.pop('stocks',None)
json.dump(s,open(R+'live_screener.json','w'))
json.dump(dict(trim=trim,under=under,bb=BB),open(R+'live_screener_meta.json','w'))
print('cc',[(r['sym'],r['exp'],r['k'],r['m'],r['star']) for r in cc]); print('csp',[(r['sym'],r['k'],r['m'],r['star']) for r in csp])
print('rolls',[(r['sym'],r['k'],r['m'],r['assign'],r['buyback'][:40]) for r in rolls]); print('BB',BB,'trim',trim,'add',under)
