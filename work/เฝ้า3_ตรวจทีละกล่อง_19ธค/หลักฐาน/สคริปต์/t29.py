import pickle,json,re,sys
from collections import Counter,defaultdict
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'));D=pickle.load(open('bk2/dug.pkl','rb'))
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
# 1 แก่นที่ถูกถอด: ส่วนประกอบอ้างข้อที่ระงับไหม
seen={};c=Counter()
for r in sorted(sel,key=lambda r:r['at']):
    if r['b']!='62' or r['port']!='out': continue
    its=r['it'];i=next(m[1] for k in its if (m:=re.search(r'([0-9a-f]{10})',k)))
    if i in seen: continue
    seen[i]=1; old=next((s for k,s in its.items() if 'ก่อนตรวจ/_แก่นข่าว' in k),None); now=any(k.startswith('_แก่นข่าว') for k in its)
    if now or not old: continue
    q=json.loads(B[next(s for k,s in its.items() if '_QC-' in k)]); k=json.loads(B[old]); bad={a for a,b in q.items() if b['ตัดสิน']=='ระงับ'}; trim={a for a,b in q.items() if b['ตัดสิน']=='ตัดท้าย'}
    used={x for p in k.get('ส่วนประกอบ') or [] for x in re.findall(r'\b[TB]\d+(?:-\d+)?\b',json.dumps(p.get('รหัส'),ensure_ascii=False))}
    c['แก่นอ้างข้อที่ระงับจริง' if used&bad else 'แก่นอ้างข้อที่ถูกตัดท้าย' if used&trim else 'แก่นไม่ได้ใช้ข้อนั้น']+=1
print(1,c)
# 3 สำรองค้างในคิว
w=Counter()
for t in T.values():
    for b in t['คิว']+t['กำลังเจาะ']: w[b['ชนิด']]+=1
print(3,'ในคิวตอนจบ',w)
# 5 กติกาย้าย: อ่านผลคัด
m=Counter()
for i,d in S.items():
    if 'ผลคัดหลักฐาน' not in d: continue
    t=B[d['ผลคัดหลักฐาน']].decode(); 
    for l in t.splitlines():
        if 'กติกาย้ายจากผ่าน' in l: m['กติกาย้าย']+=1
print(5,m)
# 99
Q=defaultdict(dict)
for r in sel:
    if r['b']=='62' and r['port']=='out':
        s=next((s for k,s in r['it'].items() if '_QC-' in k),None); i=next(m[1] for k in r['it'] if (m:=re.search(r'([0-9a-f]{10})',k))); 
        if s: Q[i].update(json.loads(B[s]))
tot=bad=0
for i,t in T.items():
    for b in t['เลือก']['กิ่ง']:
        m_=b.get('แม่')
        if m_ and m_ in Q.get(i,{}): tot+=1; bad+=Q[i][m_]['ตัดสิน']=='ระงับ'
print('แม่ระงับ',bad,tot)
# 5 แยก: ชนิด/เงื่อนไขเหตุผล
import random
x=[]
for i,d in S.items():
    if not {'_หลักฐาน','_ผลตรวจตัวเลข','_ข้อเท็จจริงลำต้น'}<=set(d): continue
    h=json.loads(B[d['_หลักฐาน']]);v=json.loads(B[d['_ผลตรวจตัวเลข']])
    for f in json.loads(B[d['_ข้อเท็จจริงลำต้น']])['ข้อเท็จจริง']:
        if h.get(f['รหัส'])=='ใช้โดยมีเงื่อนไข' and f['ชนิด']=='ข้อเท็จจริง': 
            l=next((l for l in B[d['ผลคัดหลักฐาน']].decode().splitlines() if re.search(rf"\b{f['รหัส']}\b",l) and 'เงื่อนไข' in l),''); x.append(('กติกาย้าย' in l,l[:260]))
print(Counter(a for a,_ in x)); random.seed(1); [print('  ',l) for _,l in random.sample(x,4)]
# 805 อ่านตัวอย่าง 14 ข้อที่ตัดเพราะความหมาย
y=[(i,k,v) for i,q in Q.items() for k,v in q.items() if v['ตัดสิน']=='ระงับ' and 'ไม่มีคำยก' not in str(v.get('เหตุ'))]
print('ระงับเพราะความหมาย',len(y)); random.seed(9)
for i,k,v in random.sample(y,16): print('-',k,'|',v['เดิม'][:200],'|| เหตุ:',v['เหตุ'][:190])
