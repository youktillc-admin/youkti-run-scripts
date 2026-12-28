import os
R=os.environ.get('RUN','/tmp/run').rstrip('/')+'/'
import json,sys
REQ_S={"run":str,"quotes":str,"checks":str,"status":list,"changes":list,"hold":str,"cc":list,"csp":list,"fidelity":list,"errors":list,"rolls":list,"positions":list,"closed":list,"swings":list}
REQ_C={"run":str,"quotes":str,"earnings":str,"status":list,"summary":list,"errors":list,"hi":list,"lo":list,"buy":list,"cost":dict,"cost_note":str,"lean":list,"lean_note":str,"stamps":dict}
CC="m sym earn price cb cov exp k bid ask prem pc assign ret cd extra sell sellPct ctx notes star".split()
CSP="m sym earn price t25 exp k bid ask prem pc cash assign ret cd extra buy buyPct cbCur cbNew ctx notes star".split()
ROLL="sym type qty exp expFull k acct earn opened rolled days price money mid assign kept keptSh eff cb shares m notes bid ask tv flag even deb".split()
POS="sym type qty exp expFull k acct earn opened rolled days price money mid assign kept keptSh eff cb shares m notes".split()
NOPEN=json.load(open(R+'inputs.json'))['n_open']
def check(path,kind):
    d=json.load(open(path));err=[]
    req=REQ_S if kind=="screener" else REQ_C
    for k,t in req.items():
        if k not in d: err.append("missing "+k)
        elif not isinstance(d[k],t): err.append("bad type "+k)
    if kind=="screener":
        if "week" in d: err.append("week")
        if "stocks" not in d: err.append("no stocks")
        for name,keys in (("cc",CC),("csp",CSP),("rolls",ROLL),("positions",POS)):
            for i,r in enumerate(d.get(name,[])):
                for k in keys:
                    if k not in r: err.append(f"{name}[{i}] {r.get('sym')} missing {k}")
        for r in d['cc']+d['csp']:
            if r.get('m') not in 'GBRY': err.append('rating '+r['sym'])
        ks=lambda a:{(r['sym'],r['type'],r['exp'],r['k']) for r in d[a]}
        if ks('rolls')!=ks('positions'): err.append('rolls != positions')
        if len(d['rolls'])!=NOPEN: err.append(f"rolls {len(d['rolls'])} != open short options {NOPEN}")
    else:
        for t in ("hi","lo","buy","lean"):
            if t not in d.get("stamps",{}): err.append("no stamp "+t)
        for t in ('hi','lo','buy','lean'):
            if len(d[t])!=len(d['hi']): err.append(t+' count')
    return err
for p,k in ((sys.argv[1],'screener'),(sys.argv[2],'checks')): print(k,check(p,k) or 'OK')
