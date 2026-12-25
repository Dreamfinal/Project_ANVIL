# แก่นก่อน/หลังตรวจ ต่อข่าว + ตัวอย่าง · 6.2 ตีกลับแยกตามวัน · นักค้นดึงไม่ได้จาก log ไม่มี
import pickle,json,re
from collections import Counter,defaultdict
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
st=defaultdict(list)
for r in sorted(sel,key=lambda r:r['at']):
    if r['b']!='62' or r['port']!='out': continue
    its=r['it']; i=next(m[1] for k in its if (m:=re.search(r'([0-9a-f]{10})',k)))
    st[i].append((any(k.startswith('_แก่นข่าว') for k in its),next((s for k,s in its.items() if 'ก่อนตรวจ/_แก่นข่าว' in k),None),next((s for k,s in its.items() if k.startswith('ผลคัดหลักฐาน')),None),next((s for k,s in its.items() if '_QC-' in k),None),r['at']))
print('ข่าว',len(st),'ชุดแรกแก่นถูกถอด',sum(not v[0][0] for v in st.values()),'ทุกชุด',sum(all(not x[0] for x in v) for v in st.values()))
n=0
for i,v in st.items():
    x=v[0]
    if not x[0] and x[1]:
        k=json.loads(B[x[1]]); q=json.loads(B[x[3]]); bad=[a for a,b in q.items() if b['ตัดสิน']!='ใช้ได้' and a[0]=='T']
        new=re.search(r'^## แก่น.*?\n+(.+?)(?:\n\n|\n##)',B[x[2]].decode(),re.S|re.M) or re.search(r'- แก่น:\s*(.+)',B[x[2]].decode())
        print(i,'ข้อที่ตก',[(a,q[a]['ตัดสิน'],q[a].get('เหตุ','')[:90]) for a in bad][:3],'\n  ก่อน:',k.get('แก่น'),'\n  หลัง:',new[1][:260] if new else None); n+=1
    if n>=5: break
d=Counter();t=Counter()
for j in J:
    if j['box']=='b_v2w3_62': a=str(j['created_at'])[:13]; a='ก่อน 17 ธ.ค. 20:00' if a<'2026-12-17 20' else 'หลัง'; t[a]+=1; d[a]+=j['attempt']>1
print('62 ตีกลับ',dict(d),dict(t))
