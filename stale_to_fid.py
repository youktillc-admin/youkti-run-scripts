import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
import json
cb={l.split('|')[0]:l.rstrip('\n').split('|') for l in open(R+'cboe.txt') if l.strip()}
st=json.load(open(R+'stale.json')); out=[]
for s,d in st.items():
    f=list(cb[s]); f[1]=str(d['S']); f[2]=d.get('t','')
    f[5]=str(d['pbh']); f[7]=str(d['hp30']); f[8]=d['hd40']; f[9]=d['hd50']; f[10]=d['hl']
    f[13]=str(d['pal']); f[15]=str(d['lp30']); f[16]=d['ld40']; f[17]=d['ld50']; f[18]=d['ll']
    b=lambda x:f"{x['target']},{x['p90']},{x['d40']},{x['d50']},{x['lvl']}"+(',1' if x.get('under') else ',0')
    f[20]=b(d['b25']); f[21]=b(d['b35']); out.append('|'.join(f))
open(R+'stale_fid.txt','w').write('\n'.join(out)+'\n'); print(len(out),'stale lines')
