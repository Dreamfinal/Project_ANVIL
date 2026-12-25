# ลำต้นตอบคำถามหลักไหม (คำตอบสั้น/ช่องว่าง) · ข่าวที่ลำต้นไม่มีข้อยืนยันเหตุการณ์ · กิ่งที่ตัดแต่ดี (ดู 30 กิ่ง) · ข่าวที่ไม่มีกิ่งส่งเลย
import pickle,json,re,random
from collections import Counter,defaultdict
S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'));D=pickle.load(open('bk2/dug.pkl','rb'));T=pickle.load(open('bk2/trees.pkl','rb'))
cut=[]
for i,t in T.items():
    for x in t.get('ตัดแล้ว') or []:
        fs=[f for f in x.get('ข้อเท็จจริง') or [] if f.get('ตรวจคำยก')=='ตรง']
        if fs and x['เหตุ']!='เจาะแล้วไม่พบ': cut.append((i,x['กิ่ง'],x['เหตุ'],x['คำถาม'],len(fs)))
print('กิ่งที่ตัดทั้งที่มีข้อคำยกตรง',len(cut),Counter(c[2] for c in cut))
random.seed(21)
for c in random.sample(cut,26):
    h=re.search(r'หัวข้อข่าว:\s*(.*)',B[S[c[0]]['ข่าวต้นทาง']].decode()) if c[0] in S else None
    d=next((d for d in D if d['id']==c[0] and d['b']==c[1]),{}); print(f"ชั้น{d.get('depth')} [{c[2]}] {h[1][:75] if h else ''} :: {c[3][:170]}")
