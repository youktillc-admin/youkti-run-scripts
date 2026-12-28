import json, re, datetime as dt
import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
I=json.load(open(R+'inputs.json'))
TODAY=dt.date.fromisoformat(I['today']); FT=I['fid_time']
MON=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec']
def fe(iso):
    y,m,d=map(int,iso.split('-')); return f"{MON[m-1]} {d}"
def fefull(iso):
    y,m,d=map(int,iso.split('-')); return f"{MON[m-1]} {d}, {y}"
prev=json.load(open(R+'screener_prev.json'))
rows=json.load(open(R+'checks_rows.json'))
earn={}
for kv in open(R+'earn.txt').read().strip().split(';'):
    k,v=kv.split('=',1); earn[k]=v
hi={r['sym']:r for r in rows['hi']}; lo={r['sym']:r for r in rows['lo']}; buy={r['sym']:r for r in rows['buy']}
def pnum(s): return float(str(s).replace('%',''))
PX={}
for kv in [l for l in open(R+'picks.txt') if l.startswith('PX ')][0][3:].split():
    k,v=kv.split('='); p,c=v.split('/'); PX[k]=(float(p),float(c))
syms=list(hi.keys())
def rank(vals,rev=False):
    order=sorted(vals.items(),key=lambda kv:kv[1],reverse=rev); rk={}
    i=0
    while i<len(order):
        j=i
        while j+1<len(order) and order[j+1][1]==order[i][1]: j+=1
        for k in range(i,j+1): rk[order[k][0]]=(i+j)/2+1
        i=j+1
    return rk
ra=rank({s:pnum(hi[s]['pct']) for s in syms}); rb=rank({s:pnum(buy[s]['p90_25']) for s in syms},True)
comb=sorted(syms,key=lambda s:((ra[s]+rb[s])/2,ra[s]))
PORT=set(I['port'])
trim=[s for s in comb if s in PORT][:5]
def addkey(s):
    l=pnum(lo[s]['p30']); g=0 if l<40 else 1 if l<50 else 2
    return (g,int(pnum(lo[s]['pct'])//10),-pnum(hi[s]['pct']))
under=[s for s in sorted(syms,key=addkey) if pnum(lo[s]['p30'])<40][:7]
CB=I['cb']; COV=I['cov']; HOLD={k:tuple(v) for k,v in I['hold'].items()}
def parse(line):
    f=line.split('|');
    return dict(sym=f[0].split()[-1],type=f[1],exp=f[2],K=float(f[3]),b=float(f[4]),a=float(f[5]),d=float(f[6]),oi=int(f[7]),days=int(f[8]),yr=float(f[9]),fails=f[10],thin=len(f)>11 and f[11]=='THIN')
picks={'CC':[],'PUT':[],'INC':None,'AAPLW':[],'TRIM':None}
for ln in open(R+'picks.txt'):
    ln=ln.strip()
    if ln.startswith('CC '): picks['CC'].append(parse(ln[3:]))
    elif ln.startswith('PUT '): picks['PUT'].append(parse(ln[4:]))
    elif ln.startswith('NVDAINC '): picks['INC']=parse(ln[8:])
    elif ln.startswith('AAPLW '): picks['AAPLW'].append(parse(ln[6:]))
    elif ln.startswith('TRIM '): picks['TRIM']=parse(ln[5:])
trimcall=picks['TRIM']  # no stale carry-forward: if no liquid trim call today, no row
ROWORD={}
for i,l in enumerate(open(R+'rows_new.txt')):
    f=l.strip().split('|')
    if len(f)>3: ROWORD[(f[0],f[1],float(f[2]))]=i
def daytxt(s,call):
    c=PX[s][1]
    return f"{s} {c:+.1f}% today ("+("UP" if c>0.5 else "down" if c<-0.5 else "flat")+" day"+(" - calls pay more" if c>0.5 else "")+")"
def build(o,call,kind=None,watch=False):
    s=o['sym']; p=PX[s][0]; prem=(o['b']+o['a'])/2; days=o['days']
    tied=p if call else o['K']
    cdr=tied*100*0.05*days/365; cd=round(cdr); pcr=prem*100; pc=round(pcr); extra=round(pcr-cdr)
    ret=prem/tied*100; yr=ret*365/days; mult=pcr/cdr if cdr else 0
    spr=(o['a']-o['b'])/prem*100
    row=dict(sym=s,earn=earn.get(s,'?'),price=round(p,2),exp=fe(o['exp']),k=o['K'],bid=o['b'],ask=o['a'],prem=round(prem,3),pc=pc,assign=round(o['d']*100,1),ret=round(ret,2),cd=cd,extra=extra)
    h=hi[s]; l=lo[s]; b=buy[s]
    stale=' · Cboe quote stale, recomputed on Fidelity' if s in rows['stale'] else ''
    if call:
        sell=o['K']+prem; row.update(cb=CB.get(s),cov=COV.get(s,0),sell=round(sell,2),sellPct=round((sell/p-1)*100,1),ctx=f"high {h['lvl']} (P30 {h['p30']}, {h['pct']} below 2-yr high){stale}")
    else:
        buyp=o['K']-prem; row.update(t25=b['t25'],cash=int(round(o['K']*100)),buy=round(buyp,2),buyPct=round((buyp/p-1)*100,1),cbCur=None,cbNew=round(buyp,2),ctx=f"buy -25% {b['lvl'].replace('-25% ','').split(';')[0] if b['lvl']!='none' else 'none'} ({b['p90_25']}); low {l['lvl']} ({l['p30']}, {l['pct']} above 2-yr low){stale}")
        if s in HOLD and s not in I.get('put_no_hold',[]):
            sh,avg=HOLD[s]; row['cbCur']=avg; row['cbNew']=round((sh*avg+100*buyp)/(sh+100),2)
    notes=[f"Fidelity ~{FT}; {daytxt(s,call)}; ~{yr:.0f}%/yr for {days} days (~{mult:.1f}× CD · ~{yr:.0f}%/yr)",f"earnings {earn.get(s,'?')}"]
    fails=[x for x in o['fails'].split('/') if x]
    m='G' if not fails else 'Y'
    if o['thin']:
        m='Y'; notes.append(f"THIN: open interest only {o['oi']}, bid/ask {o['b']}/{o['a']} very wide - premium not reliable; not rated")
    else:
        cl=(call and sell<CB.get(s,0)) if call else ((o['K']-prem)>p)
        if cl: m='R'; notes.append('locks in a loss')
        elif fails:
            alert=(call and h['lvl'] in('ALERT-40','ALERT-50','NEW HIGH')) or ((not call) and (b['lvl']!='none' or l['lvl'] in('ALERT-40','ALERT-50','NEW LOW')))
            liquid=o['oi']>=100 and spr<=15
            if alert and liquid:
                m='B'; why=(f"high {h['lvl']}" if call else (f"buy -25% {b['lvl']}" if b['lvl']!='none' else f"low {l['lvl']}"))
                notes.append(f"blue: {why}, fails a green test ({', '.join(fails)})")
            else: notes.append('Y because: '+', '.join(fails))
    row['m']=m
    row['star']=('trim' if (call and s in trim) else 'add' if ((not call) and s in under) else None)
    row['_star_note']=(row['star']=='add' and not o['thin'])
    row['notes']='; '.join(notes)
    row['_o']=o
    return row
cc=[]; csp=[]
for o in picks['CC']:
    r=build(o,True); s=o['sym']
    r['notes']+=I['row_notes'].get('cc:'+s,'')
    cc.append(r)
nvc=f"{COV.get('NVDA',0)} contracts coverable on main-IRA NVDA ({HOLD['NVDA'][0]:,.0f} sh)"
swn=[l for l in I.get('swing_lots',[]) if l['sym']=='NVDA']
swtxt=(f"the {swn[0]['shares']:g} swing shares in the second IRA are "+("covered by the open NVDA call" if swn[0]['covered'] else "NOT covered by any call now")) if swn else "no NVDA swing lot"
inc=build(picks['INC'],True); inc['notes']+=f'; Income call: low assignment chance; your trim price is $230; 1-2 contracts only; {nvc}; {swtxt}'; cc.append(inc)
if trimcall:
    tr=build(trimcall,True); tr['notes']+=f"; Trim call at your $230 level (21-60 day window); premium is small; {nvc}"; cc.append(tr)
else:
    inc['notes']+='; No liquid $230 trim call today (21-60 day window: bid/ask spread over 15% or open interest under 100), so no trim row'
for o in picks['AAPLW']:
    r=build(o,True); r['m']='Y'; r['star']='trim' if 'AAPL' in trim else None
    r['notes']=f"Her watch row: {daytxt('AAPL',True)}; ~{r['ret']*365/o['days']:.1f}%/yr for {o['days']} days; sells ~${r['sell']:.2f} if assigned ({r['sellPct']}% above price)"+("; Feb 19 is outside the 15-50 day window; shown because it is your chosen contract; Q4 earnings (~late Jan) likely inside" if o['days']>50 else "")
    cc.append(r)
order={'G':0,'B':1,'R':2,'Y':3}
cc=sorted(cc,key=lambda r:(order[r['m']],ROWORD.get((r['sym'],r['exp'],float(r['k'])),999)))
for o in picks['PUT']:
    r=build(o,False); s=o['sym']
    if s=='NVDA': r['notes']+=f"; holds {HOLD['NVDA'][0]} sh @ ${HOLD['NVDA'][1]}: new avg ${r['cbNew']} with 1 contract; pairs with the NVDA call rows; second-IRA swing shares are separate"
    if s=='ORCL':
        sh,avg=HOLD['ORCL']; buyp=r['buy']
        c=lambda n:round((sh*avg+100*n*buyp)/(sh+100*n),2)
        r['notes']+=f"; cost basis if assigned: 1 contract ${c(1)}, 2 contracts ${c(2)}, 3 contracts ${c(3)} (current avg ${avg}); premium stays as cash (net of premium = strike - premium = ${buyp:.2f}); ORCL {(PX['ORCL'][0]/avg-1)*100:.0f}% vs avg cost, Hold list (puts only)"
    if s in HOLD and s not in('NVDA','ORCL'): r['notes']+=f"; holds {HOLD[s][0]} sh @ ${HOLD[s][1]}: new avg ${r['cbNew']} with 1 contract"
    csp.append(r)
csp=sorted(csp,key=lambda r:(order[r['m']],ROWORD.get((r['sym'],r['exp'],float(r['k'])),999)))
for r in cc+csp:
    if r.pop('_star_note',False): r['notes']+='; near a good price already: buying shares outright is an alternative to the put'
    r.pop('_o',None)
cm={tuple([k.split(':')[0],int(k.split(':')[1]),k.split(':')[2]]):v for k,v in I['open_opts'].items()}
divinfo=I['divinfo']
rolls=[]; BUYBACK=[]
def rleg(s):
    a=s.split(','); return dict(exp=a[0],k=float(a[1]),b=float(a[2]),a=float(a[3]),d=float(a[4]),days=int(a[5]),net=float(a[6]))
for ln in open(R+'rolls_raw.txt'):
    f=ln.strip().split('|'); s,t,e,K,q=f[0],f[1],f[2],float(f[3]),int(f[4])
    cb,ca,cd_,coi,days=float(f[6]),float(f[7]),float(f[8]),int(f[9]),int(f[10])
    p=PX[s][0]; mid=(cb+ca)/2; info=cm[(s,int(K),e)]
    intr=max(0,p-K) if t=='C' else max(0,K-p); tv=mid-intr
    otm=(K-p) if t=='C' else (p-K); pctv=otm/p*100
    money=(f"OTM ${otm:.2f} ({pctv:.1f}%)" if otm>=0 else f"ITM ${-otm:.2f} ({-pctv:.1f}%)")
    assign=round(cd_*100,2)
    watch=(assign>25) or (t=='C' and pctv<5)
    m='Y' if watch else 'G'
    if otm<0: m='R'
    flag=("watch - " if watch else "out of the money; no action needed; ")
    flag+=(f"assignment chance {assign:.0f}% > 25%; " if assign>25 else '')+((f"within 5% of the strike ({pctv:.1f}%); " if t=='C' else f"within {pctv:.1f}% of the strike; ") if 0<=pctv<5 else '')+f"time value ~${tv:.2f}; {divinfo[s]}"+('; no early-assignment risk (out of the money)' if (t=='C' and otm>=0) else '')
    kept=info['kept']; eff=(K+info['keptSh']) if t=='C' else (K-info['keptSh'])
    def mk(x,label):
        if x.endswith('none'): return None
        l=rleg(x.split(' ',1)[1]); nm=(l['b']+l['a'])/2
        net=l['net']; fees=round(0.65*2*q,2); est=round(net*100*q-fees,2)
        ka=round(kept+est,2); kash=round(ka/(100*q),2)
        eff2=(l['k']+kash) if t=='C' else (l['k']-kash)
        d=dict(exp=fe(l['exp']),k=l['k'],bid=l['b'],ask=l['a'],assign=round(l['d']*100,2),days=l['days'],
               btc=dict(c=f"{s} {fe(e)} {K:g}{t}",bid=cb,ask=ca,mid=round(mid,3)),sto=dict(c=f"{s} {fe(l['exp'])} {l['k']:g}{t}",bid=l['b'],ask=l['a'],mid=round(nm,2)),
               type='Net Credit' if net>=0 else 'Net Debit',nBid=round(l['b']-ca,2),nMid=round(net,3),nAsk=round(l['a']-cb,2),fees=fees,est=est,keptAfter=ka,keptAfterSh=kash,eff=round(eff2,2),net=int(__import__('decimal').Decimal(str(round(net*100*q,6))).quantize(__import__('decimal').Decimal(1),rounding=__import__('decimal').ROUND_HALF_UP)),nat=None)
        return d
    even=mk(f[11],'even'); deb=mk(f[12],'deb'); near=mk(f[13],'near')
    notes=[]
    if even is None: notes.append('no later expiry inside the 60-day window (next listed expiry is beyond Feb 21), so no roll pick')
    else:
        if deb and even and (deb['k']==even['k'] and deb['exp']==even['exp']): notes.append(f"even and <=$1-debit picks are the same: {even['exp']} {even['k']:g}{t}")
        else:
            notes.append(f"even pick: {even['exp']} {even['k']:g}{t} ({even['nMid']:+.2f}/sh at mid)")
            if deb: notes.append(f"<=$1 debit pick: {deb['exp']} {deb['k']:g}{t} ({deb['nMid']:+.2f}/sh at mid)")
        if near and (not even or near['exp']!=even['exp']): notes.append(f"nearest later expiry at about even: {near['exp']} {near['k']:g}{t} ({near['nMid']:+.2f}/sh at mid)")
    if s=='AMZN': notes.append('assignment = planned trim (tranche 1); rolling is optional')
    notes.append(f'quotes ~{FT}')
    left=round(kept-mid*100*q,2); pctk=left/kept*100 if kept else 0
    bb=(f"buy back now keeps ~${max(left,0):,.0f} ({pctk:.1f}%) of the premium kept so far"+(' - OK tier (50-60%)' if 50<=pctk<60 else '')) if pctk>0 else 'buy back not attractive (costs more than kept)'
    if pctk>=60 and days>=7 and mid>=0.10: BUYBACK.append((s,K,fe(e),t,left,round(pctk,1)))
    r=dict(sym=s,type=t,qty=q,exp=fe(e),expFull=fefull(e),k=int(K) if K==int(K) else K,acct=info['acct'],earn=earn.get(s,'?'),opened=info['opened'],rolled=info['rolled'],days=days,price=round(p,2),money=money,mid=round(mid,3),assign=assign,kept=kept,keptSh=info['keptSh'],eff=round(eff,2),cb=info['cb'],shares=info['shares'],m=m,notes='; '.join(notes),start=info['start'],expIso=e,bid=cb,ask=ca,tv=round(tv,3),flag=flag,even=even,deb=deb,buyback=bb)
    rolls.append(r)
posk=['sym','type','qty','exp','expFull','k','acct','earn','opened','rolled','days','price','money','mid','assign','kept','keptSh','eff','cb','shares','m','notes','start','expIso']
positions=[{k:r[k] for k in posk} for r in rolls]
SW=I['swing']
swings=[]
for l in (I.get('swing_lots') or [dict(sym=SW['sym'],acct=SW['acct'],shares=SW['shares'],avg=SW['avg'],covered=bool(SW.get('covered')))]):
    nvp=PX[l['sym']][0]; av=l['avg']
    first=(l['sym']==SW['sym'] and l['acct']==SW['acct'])
    cov_txt=(f"Covered by {SW['covered']}; assignment sells all {SW['shares']:g} sh at ${SW['assign_strike']} ({(SW['assign_strike']/av-1)*100:+.1f}% vs average) plus ${SW['premium']:,.2f} premium.") if (first and SW.get('covered')) else "Not covered by calls."
    swings.append(dict(sym=l['sym'],acct=l['acct'],lots=(SW['lots'] if first else f"{l['shares']:g} sh, average ${av}"),shares=l['shares'],cost=round(l['cost'] if l.get('cost') else l['shares']*av,2),price=nvp,levels=[3,5,7.5],asof=f'Fidelity ~{FT} {TODAY.strftime("%b")} {TODAY.day}',notes=f"{(nvp/av-1)*100:+.1f}% vs average ${av:.2f}; +3% level ${av*1.03:.2f}, +5% ${av*1.05:.2f}, +7.5% ${av*1.075:.2f}. {cov_txt}"))
json.dump(dict(cc=cc,csp=csp,rolls=rolls,positions=positions,swings=swings,trim=trim,under=under,buyback=BUYBACK),open(R+'screener_rows.json','w'))
print('cc',[(r['sym'],r['exp'],r['k'],r['m'],r['star']) for r in cc])
print('csp',[(r['sym'],r['exp'],r['k'],r['m'],r['star']) for r in csp])
print('rolls',[(r['sym'],r['k'],r['m'],r['assign']) for r in rolls]); print('trim',trim,'add',under)
