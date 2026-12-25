# 1) ทางเข้าเช็กซ้ำ มีจริงในรอบนี้ไหม 2) พักงาน/ตัด/ค้าง ไปไหน 3) แก่น: ทางที่ทุกข่าวได้ห้องเดียว 4) 5.1 ทาง 'ตัด' 'สำรอง' 5) นาทีต่อกลุ่ม
import pickle,json,re
from collections import Counter,defaultdict
import statistics as st
J,P,lab=pickle.load(open('bk2/w3.pkl','rb'))
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
jd=lambda d,k: json.loads(B[d[k]]) if k in d else {}
print('w3dup packets',Counter(p['origin'].get('box') for p in P if 'w3dup' in str(p['origin'].get('box'))), Counter(j['box'] for j in J if 'w3dup' in j['box']))
# ก่อน/หลัง: แก่นใช้ห้องไหน
c=Counter()
for d in S.values():
    k=jd(d,'_แก่นข่าว'); 
    if k: c[(json.dumps(k.get('ห้องที่หนุน'),ensure_ascii=False),)]+=1
print('ห้องที่หนุน',c.most_common(8))
same=0;n=0
for d in S.values():
    a=(jd(d,'_ห้องแก่น').get('คำตอบ') or {}).get('แก่น'); b=jd(d,'_แก่นข่าว').get('แก่น')
    if a and b:
        n+=1; same+= a.strip()==b.strip()
print('บก. ใช้แก่นห้องแรกคำต่อคำ',same,'จาก',n)
# ทาง 5.2
w=Counter(); kinds=Counter(); nb=[]
for d in S.values():
    x=jd(d,'_กิ่งทั้งหมด'); nb.append(len(x.get('กิ่ง') or []))
print('กิ่งที่ 5.1 แตกต่อข่าว (ที่มี)',st.median([x for x in nb if x]),'ไม่มีกิ่ง',nb.count(0))
T=pickle.load(open('bk2/trees.pkl','rb'))
for t in T.values():
    for b in t['เลือก']['กิ่ง']:
        if not b.get('แม่'): w[b.get('ทาง')]+=1
print(w)
print('ท่อวนต่อรอบ 1 รอบใช้กี่นาที: ')
# เวลารวมในแต่ละกลุ่ม
gp={'dig':'ลำต้น','quote':'ลำต้น','write':'ลำต้น','41':'แก่น','42':'แก่น','43':'แก่น','51':'แตก','52':'แตก','61':'ตรวจ','62':'ตรวจ'}
sec=defaultdict(lambda:defaultdict(float)); tok=defaultdict(lambda:defaultdict(int))
for j in J:
    k=j['box'].replace('b_v2w3_',''); k='dig' if k.startswith('dig') else k
    a=gp.get(k,'วงกิ่ง'); m=j.get('metrics')or{}; sec[a][j['trace']]+=(m.get('seconds')or 0)+(j.get('wasted')or{}).get('seconds',0); tok[a][j['trace']]+=(m.get('tokens')or 0)
for a in sec: v=list(sec[a].values()); t=[x for x in tok[a].values() if x]; print(a,'ข่าว',len(v),'นาที med',round(st.median(v)/60,1),'token med',int(st.median(t)),'รวม',round(sum(t)/1e6,1))
