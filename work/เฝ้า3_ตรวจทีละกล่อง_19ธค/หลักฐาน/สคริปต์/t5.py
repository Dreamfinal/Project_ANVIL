import pickle,json,re
from collections import defaultdict,Counter
sel,B=pickle.load(open('bk2/files3.pkl','rb'))
sel.sort(key=lambda r:r['at'])
big=[r for r in sel if r['b']=='62' and r['port']=='out']
r=big[40]
for n,s in r['it'].items():
    b=B[s].decode('utf8','replace'); print('#####',n,len(b)); print(b[:1300] if 'ต้นไม้' not in n and 'หลักฐาน' not in n else b[:4500])
