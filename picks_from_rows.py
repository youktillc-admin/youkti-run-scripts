import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
MON={'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
rows=[l.strip().split('|') for l in open(R+'rows_new.txt') if l.strip()]
def iso(lbl): m,d=lbl.split(); return f"2027-{MON[m]:02d}-{int(d):02d}"
def fails(r):
    s,e,K,t,p,chg,b,a,mid,pc,asg,ret,cd,ex,sp,pct,days,oi,spr,yr,mult=r
    b,a=float(b),float(a);mid=(b+a)/2;sp_=(a-b)/mid*100;f=[];call=t=='C'
    if float(yr)<(8 if call else 12): f.append('yr<8' if call else 'yr<12')
    if int(oi)<100: f.append('oi<100')
    if sp_>10: f.append(f'spr {sp_:.0f}%')
    if float(asg)>30: f.append(f'assign {float(asg):.0f}%')
    if call and float(pct)<5: f.append('sell<5%')
    if (not call) and float(pct)>-5: f.append('buy<5%')
    return '/'.join(f)
px={};L={'CC':[],'PUT':[],'NVDAINC':[],'AAPLW':[],'TRIM':[]}
for r in rows:
    s,e,K,t,p,chg,b,a,mid,pc,asg,ret,cd,ex,sp,pct,days,oi,spr,yr,mult=r
    px[s]=(p,chg); thin=(t=='P') and int(oi)<100
    line=f"{s}|{t}|{iso(e)}|{K}|{b}|{a}|{float(asg)/100:.5f}|{oi}|{days}|{yr}|{fails(r)}"+('|THIN' if thin else '')
    if t=='P': L['PUT'].append(line)
    elif s=='NVDA' and float(K)>=230: L['TRIM'].append(line)
    elif s=='NVDA': L['NVDAINC'].append(line)
    elif s=='AAPL' and K in('370','380'): L['AAPLW'].append(line)
    else: L['CC'].append(line)
out=['PX '+' '.join(f"{s}={p}/{c}" for s,(p,c) in px.items())]
for k in ('CC','PUT','NVDAINC','AAPLW','TRIM'): out+=[k+' '+l for l in L[k]]
open(R+'picks.txt','w').write('\n'.join(out)+'\n'); print(len(out),'lines')
