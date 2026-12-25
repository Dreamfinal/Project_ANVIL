import pickle,json,re
from collections import Counter,defaultdict
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'));D=pickle.load(open('bk2/dug.pkl','rb'))
Q=defaultdict(dict);lost=Counter();n=0
core=set();corelost=set()
for r in sel:
    if r['b']!='62' or r['port']!='out': continue
    its=r['it']; q=next((s for k,s in its.items() if '_QC-' in k),None); i=next(m[1] for k in its if (m:=re.search(r'([0-9a-f]{10})',k)))
    n+=1; a=any(k.startswith('_แก่นข่าว') for k in its); b=any('ก่อนตรวจ/_แก่นข่าว' in k for k in its)
    core.add(i); 
    if b and not a: corelost.add(i)
    if q: Q[i].update(json.loads(B[q]))
print('ข่าว',len(core),'แก่นถูกถอดหลังตรวจ',len(corelost))
c=Counter()
for i,q in Q.items():
    for k,v in q.items(): c[(k[0],v['ตัดสิน'])]+=1
print(c)
why=Counter()
for q in Q.values():
    for k,v in q.items():
        if v['ตัดสิน']!='ใช้ได้': why[(k[0],str(v.get('เหตุ'))[:50])]+=1
print(why.most_common(8))
# ลูกที่งอกจากข้อที่ภายหลังถูกระงับ
bad=0;tot=0;fam=0
for i,t in T.items():
    for b in t['เลือก']['กิ่ง']:
        m=b.get('แม่')
        if m and m in Q.get(i,{}):
            tot+=1; bad+=Q[i][m]['ตัดสิน'] not in('ใช้ได้','ตัดท่อน','ตัดท่อนท้าย')
print('กิ่งลูกที่รู้ผลแม่',tot,'แม่ถูกระงับ',bad)
# กิ่งที่ส่งแล้วไม่เหลือข้อใช้ได้หลังตรวจ
s=0;z=0
for d in D:
    if d['sent'] and d['facts'] and d['id'] in Q:
        ks=[v['ตัดสิน'] for k,v in Q[d['id']].items() if k.startswith(d['b']+'-')]
        if ks: s+=1; z+=all(x=='ระงับ' for x in ks)
print('กิ่งที่ส่ง',s,'ทุกข้อถูกระงับ',z)
