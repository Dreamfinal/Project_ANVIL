# เทียบคำถามรอบแรก/สำรอง กับลูก: สำรองที่ไม่เคยได้เจาะ · ลำดับเจาะ · เว็บที่ใช้ · จำนวนข้อที่ใช้หน้าเดียวกัน · แปลว่ากิ่งหนาไหม
import pickle,json,re
from collections import Counter,defaultdict
import statistics as st
T=pickle.load(open('bk2/trees.pkl','rb'));D=pickle.load(open('bk2/dug.pkl','rb'))
from urllib.parse import urlparse
lv=defaultdict(Counter)
by={(d['id'],d['b']):d for d in D}
src=Counter()
for i,t in T.items():
    for f in t['ข้อเท็จจริง']:
        s=t['แหล่ง'].get(f['แหล่ง']) or {}; d=by.get((i,f['กิ่ง']))
        if d: lv[min(d['depth'],4)][urlparse(s.get('url','')).netloc]+=1
for k in sorted(lv): n=sum(lv[k].values()); print('ชั้น',k,n,[(a,round(100*b/n)) for a,b in lv[k].most_common(6)])
# ตำแหน่งแรกที่สำรองได้เจาะ
fr=[d['round'] for d in D if d['kind']=='สำรอง']; print('สำรองได้เจาะรอบที่',sorted(Counter(fr).items()))
w=Counter()
for i,t in T.items():
    dug={d['b'] for d in D if d['id']==i}
    for b in t['เลือก']['กิ่ง']:
        if not b.get('แม่') and b.get('ทาง')=='สำรอง': w['สำรองไม่เคยเจาะ']+=1
w2=Counter(re.sub(r' .*','',l.split('ไม่เจาะ (')[1]) for t in T.values() for l in t['บันทึก'] if 'ไม่เจาะ (' in l); print(w,w2.most_common(8))
# ขนาดคำถามที่แตกรวม
print('คำถามที่แตกทั้งหมด',sum(len(t['เคยถาม']) for t in T.values()),'ต่อต้น med',st.median(len(t['เคยถาม']) for t in T.values()))
# ต้นไม้ที่โตจนจบเอง vs ค้าง
print('มีคิวเหลือ',sum(bool(t['คิว']) for t in T.values()),'คิวหมด',sum(not t['คิว'] for t in T.values()))
tr=defaultdict(list)
for d in D: tr[d['id']].append(d)
print('กิ่งที่ส่งต่อต้น med',st.median(sum(x['sent'] for x in v) for v in tr.values()),'max',max(sum(x['sent'] for x in v) for v in tr.values()))
deep=[d for d in D if d['depth']>=3]; print('ชั้น3+ เจาะ',len(deep),'ส่ง',sum(d['sent'] and d['facts']>0 for d in deep),'จากส่งทั้งหมด',sum(d['sent'] and d['facts']>0 for d in D))
