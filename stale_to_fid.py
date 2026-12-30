import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from compact import read_cboe,unb
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
import json
cb={l.split('|')[0]:l.rstrip('\n').split('|') for l in read_cboe(R+'cboe.txt').split('\n') if l.strip()}
st={}
if os.path.exists(R+'stale.txt'):   # compact pipe format (2026-12-30): SYM|S|t|pbh|hp30|hd40|hd50|hl|pal|lp30|ld40|ld50|ll|b25|b35 ; b25/b35 = target,p90,d40,d50,lvl,under
    for l in unb(open(R+'stale.txt').read()).split('\n'):
        if not l.strip(): continue
        f=l.split('|'); g=lambda x:dict(zip(('target','p90','d40','d50','lvl','under'),x.split(',')))
        b25,b35=g(f[13]),g(f[14])
        for b in (b25,b35): b['under']=(b['under']=='1')
        st[f[0]]=dict(S=f[1],t=f[2],pbh=f[3],hp30=f[4],hd40=f[5],hd50=f[6],hl=f[7],pal=f[8],lp30=f[9],ld40=f[10],ld50=f[11],ll=f[12],b25=b25,b35=b35)
else:
    st=json.load(open(R+'stale.json'))
out=[]
for s,d in st.items():
    f=list(cb[s]); f[1]=str(d['S']); f[2]=d.get('t','')
    f[5]=str(d['pbh']); f[7]=str(d['hp30']); f[8]=d['hd40']; f[9]=d['hd50']; f[10]=d['hl']
    f[13]=str(d['pal']); f[15]=str(d['lp30']); f[16]=d['ld40']; f[17]=d['ld50']; f[18]=d['ll']
    b=lambda x:f"{x['target']},{x['p90']},{x['d40']},{x['d50']},{x['lvl']}"+(',1' if x.get('under') else ',0')
    f[20]=b(d['b25']); f[21]=b(d['b35']); out.append('|'.join(f))
open(R+'stale_fid.txt','w').write('\n'.join(out)+'\n'); print(len(out),'stale lines')
