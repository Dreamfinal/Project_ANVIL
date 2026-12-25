import pickle,json,re,random
sel,B=pickle.load(open('bk2/files3.pkl','rb'))
S={}
for r in sorted(sel,key=lambda r:r['at']):
    for n,s in r['it'].items():
        m=re.search(r'([0-9a-f]{10})',n)
        if not m: continue
        d=S.setdefault(m[1],{})
        k=n.split('/')[-1].split('-')[0]
        if n.startswith('ก่อนตรวจ'): k='ก่อน_'+k
        d[k]=s
pickle.dump(S,open('bk2/S.pkl','wb'))
J=lambda d,k: json.loads(B[d[k]]) if k in d else {}
tx=lambda d,k: B[d[k]].decode('utf8') if k in d else ''
out=[]
from collections import Counter
nt=Counter();head=Counter()
for i,d in S.items():
    t=J(d,'_ข้อเท็จจริงลำต้น').get('ข้อเท็จจริง',[])
    ok=[f for f in t if f.get('ตรวจคำยก')=='ตรง']; nt[len(ok)]+=1
    head['มีข้อเกิดอะไรขึ้น' if any(f.get('หัวข้อ')=='เกิดอะไรขึ้น' for f in ok) else 'ไม่มี']+=1
print('ข่าว',len(S)); print(sorted(nt.items())); print(head)
random.seed(3)
ids=[i for i in S if '_แก่นข่าว' in S[i]]; print(len(ids))
for i in random.sample(ids,32):
    d=S[i]; news=tx(d,'ข่าวต้นทาง'); h=re.search(r'หัวข้อข่าว:\s*(.*)',news); q=re.search(r'คำถามหลัก:\s*(.*)',tx(d,'ใบงาน')); c=J(d,'_แก่นข่าว')
    t=J(d,'_ข้อเท็จจริงลำต้น').get('ข้อเท็จจริง',[])
    print(f"== {i}\n หัว: {h[1][:150] if h else news[:100]}\n ถาม: {q[1][:170] if q else '-'}\n แก่น: {c.get('แก่น','')[:260]}  (T {len(t)})")
