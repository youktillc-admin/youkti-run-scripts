import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
import json,re,sys
def blk(h): return json.loads(re.search(r'<script id="report-data" type="application/json">(.*?)</script>',h,re.S).group(1))
t=json.load(open(sys.argv[1])); l=blk(open(sys.argv[2]).read())
SKIP={'stocks'}
KEYS={'cc':('sym','exp','k'),'csp':('sym','exp','k'),'rolls':('sym','exp','k'),'positions':('sym','exp','k'),'closed':('sym','exp','k','expIso'),'hi':('sym',),'lo':('sym',),'buy':('sym',),'lean':('sym',),'swings':('sym',)}
n=0;diffs=[];tdiffs=[]
TEXT={'notes','ctx','flag','status','summary','items','title','errors','changes','hold','fidelity','quotes','checks','run','earnings','cost_note','lean_note','when','src','lots','why','buyback','c'}
import re as _re
def nv(x):
    m=_re.fullmatch(r'\s*([-+]?\d+(?:\.\d+)?)\s*%?\*?\s*',str(x))
    return float(m.group(1)) if m else None
def same(a,b):
    if a==b: return True
    x,y=nv(a),nv(b)
    return x is not None and y is not None and abs(x-y)<=0.011+0.0006*abs(y)
def cmp(a,b,path):
    global n
    if isinstance(a,dict) and isinstance(b,dict):
        for k in set(a)|set(b):
            if k not in a: diffs.append((path+'.'+k,'<missing in TEST>',b[k]));n+=1
            elif k not in b: diffs.append((path+'.'+k,a[k],'<missing in LIVE>'));n+=1
            else: cmp(a[k],b[k],path+'.'+k)
    elif isinstance(a,list) and isinstance(b,list) and a and isinstance(a[0],dict):
        ks=None
        for k in KEYS:
            if path.endswith(k) or path==k: ks=KEYS[k]
        if ks:
            ka=lambda r:tuple(str(r.get(x)) for x in ks)
            A={ka(r):r for r in a};B={ka(r):r for r in b}
            for k in set(A)|set(B):
                if k not in A: diffs.append((path+str(k),'<row only in LIVE>',''));n+=1
                elif k not in B: diffs.append((path+str(k),'<row only in TEST>',''));n+=1
                else: cmp(A[k],B[k],path+str(k))
            if [ka(r) for r in a]!=[ka(r) for r in b]: diffs.append((path+' ORDER','row order differs',''));n+=1
        else:
            if len(a)!=len(b): diffs.append((path+' len',len(a),len(b)));n+=1
            for i,(x,y) in enumerate(zip(a,b)): cmp(x,y,f"{path}[{i}]")
    else:
        k=path.split('.')[-1]
        if k in TEXT or path.split('[')[0] in TEXT:
            if a!=b: tdiffs.append((path,a,b))
            return
        n+=1
        if not same(a,b): diffs.append((path,a,b))
for k in set(t)|set(l):
    if k in SKIP: continue
    if k not in t: diffs.append((k,'<missing in TEST>',''));n+=1
    elif k not in l: diffs.append((k,'','<missing in LIVE>'));n+=1
    else: cmp(t[k],l[k],k)
print(f"{n} structured fields compared, {len(diffs)} differ; {len(tdiffs)} free-text fields differ (wording, listed separately)")
json.dump([[str(x) for x in d] for d in tdiffs],open(R+'tdiffs_'+sys.argv[1].split('/')[-1],'w'),indent=0)
json.dump([[str(x) for x in d] for d in diffs],open(R+'diffs_'+sys.argv[1].split('/')[-1],'w'),indent=0)
for d in diffs[:int(sys.argv[3]) if len(sys.argv)>3 else 12]: print(' ',d[0],'| TEST:',str(d[1])[:110],'| LIVE:',str(d[2])[:110])
