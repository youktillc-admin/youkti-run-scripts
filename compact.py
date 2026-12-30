# Compact raw-file helpers (2026-12-30): 'b' stands for 'beyond ~13 mo' in cboe.txt / stale.txt fields (browser output is shorter).
import re
def unb(t): 
    for _ in range(2): t=re.sub(r'(^|[|,])b(?=[|,]|$)',lambda m:m.group(1)+'beyond ~13 mo',t,flags=re.M)
    return t
def read_cboe(path):
    return unb(open(path).read())
