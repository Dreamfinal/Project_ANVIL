import pickle,json,re
from collections import defaultdict,Counter
sel,B=pickle.load(open('bk2/files3.pkl','rb')); sel.sort(key=lambda r:r['at'])
last={}
for r in sel:
    for n,s in r['it'].items():
        if n.startswith('_ต้นไม้') : 
            b=json.loads(B[s]); k=b['ข่าว']
            if k not in last or b.get('รอบ',0)>=last[k].get('รอบ',0): last[k]=b
pickle.dump(last,open('bk2/trees.pkl','wb'))
print(len(last)); x=last['28eb82a0e0']
print({k:(type(v).__name__,len(v) if hasattr(v,'__len__') else v) for k,v in x.items()})
for k,v in x.items():
    if k in('เลือก',): continue
    print('--',k, json.dumps(v,ensure_ascii=False)[:1500])
print(Counter(b.get('รอบ') for b in last.values()))
