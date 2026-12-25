import pickle,json,re
from collections import defaultdict,Counter
T=pickle.load(open('bk2/trees.pkl','rb'))
D=[]  # dug branches
Q=Counter();nc=Counter()
for k,b in T.items():
    par={};kind={};info={};cut={}
    for l in b['บันทึก']:
        m=re.match(r'รอบ (\d+) · (B\d+)(?: \(เติมจาก (B\d+)\))? \[([^\]]*)\] ได้ (\d+) ข้อ คำยกตรง (\d+)',l)
        if m:
            kd,_,pa=m[4].partition(' ← '); kind[m[2]]=kd; par[m[2]]=pa.split('-')[0] if pa else ''
            info[m[2]]=(int(m[1]),int(m[5]),int(m[6])); continue
        m=re.match(r'รอบ \d+ · ตัด (B\d+): (.*)',l)
        if m: cut[m[1]]=m[2]; continue
        m=re.match(r'รอบ \d+ · ไม่เจาะ \(([^)]*?)(?: B\d.*| [0-9a-f]{10}.*|\))',l)
        if m: Q[re.sub(r'\d+|\(.*','',m[1]).strip()[:40]]+=1
    def dep(x,s=()):
        p=par.get(x,''); return 1 if not p or p in s else 1+dep(p,s+(x,))
    q={x['รหัส']:x for x in b['เลือก']['กิ่ง']}; rows={x['รหัส']:x for x in b['แถว']}; cq={x['กิ่ง']:x for x in b.get('ตัดแล้ว') or []}
    sent=set(b.get('ส่งแล้ว') or [])
    for x,(r,n,f) in info.items():
        facts=[y for y in b['ข้อเท็จจริง'] if y['กิ่ง']==x and y.get('ตรวจคำยก')=='ตรง' and not y.get('คัดลอกจาก')]
        D.append(dict(id=k,b=x,kind=kind[x],depth=dep(x),round=r,n=n,fine=f,cut=cut.get(x),sent=x in sent,facts=len(facts),q=(rows.get(x) or q.get(x) or cq.get(x) or {}).get('คำถาม',''),ans=(rows.get(x)or{}).get('คำตอบสั้น',''),indirect=(q.get(x) or {}).get('อ้อม')))
pickle.dump(D,open('bk2/dug.pkl','wb'))
print('กิ่งที่เจาะ',len(D),'ต้นไม้',len(T))
print('ชนิด',Counter(d['kind'] for d in D))
print('%5s %5s %6s %6s %6s %6s'%('ชั้น','เจาะ','0คำยก','ตัด','รอด','ส่ง'))
for dp in sorted({d['depth'] for d in D}):
    s=[d for d in D if d['depth']==dp]; print('%5d %5d %6d %6d %6d %6d'%(dp,len(s),sum(d['fine']==0 for d in s),sum(bool(d['cut']) for d in s),sum(not d['cut'] for d in s),sum(d['sent'] for d in s)))
print(Counter((d['cut'] or 'รอด')[:45] for d in D).most_common(20))
print('คำถามที่ตัดก่อนเจาะ',Q.most_common(12))
for kd in {d['kind'] for d in D}:
    s=[d for d in D if d['kind']==kd]; print(kd,len(s),'รอด',sum(not d['cut'] for d in s))
