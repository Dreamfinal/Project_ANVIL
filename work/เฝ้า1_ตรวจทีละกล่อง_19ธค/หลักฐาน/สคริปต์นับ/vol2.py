import json,sys,statistics as st,re
src=open(sys.argv[1]+"/vol.py",encoding="utf8").read();exec(src.split("A=[s for v")[0])
from concurrent.futures import ThreadPoolExecutor
R=json.load(open(sys.argv[1]+"/vol.json"));A=[s for v in G.values() for s in v.split()]
miss=[s for s in A if s not in R]
with ThreadPoolExecutor(3) as ex:
    for s,r in ex.map(get,miss):
        if not isinstance(r,str) and len(r)>=100:R[s]=r
json.dump(R,open(sys.argv[1]+"/vol.json","w"));print("still missing",[s for s in A if s not in R],"have",len(R))
def q(x,p): x=sorted(x);return x[min(len(x)-1,int(len(x)*p))]
ix=[R[s] for s in G["ดัชนี"].split() if s in R];p=st.mean(sum(abs(x)>2 for x in r)/len(r) for r in ix);print("index >2% days/yr",round(p*252,1))
for g,v in G.items():
    L=[R[s] for s in v.split() if s in R]
    if not L: continue
    mid=lambda pr:(round(q([q([abs(x) for x in r],pr) for r in L],.25),1),round(st.median(q([abs(x) for x in r],pr) for r in L),1),round(q([q([abs(x) for x in r],pr) for r in L],.75),1))
    print(g,len(L),"equal to index2% (q25,med,q75)",mid(1-p),"| 1 day in 20",mid(.95),"| 1 in 40",mid(.975),"| days/yr >2,3,5,8,10",[round(st.mean(sum(abs(x)>t for x in r)/len(r) for r in L)*252) for t in(2,3,5,8,10)])
