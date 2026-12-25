# คัดคำถาม: กรองด้วยเรื่องของข่าวนี้ไหม เทียบแม่ ; คนตัดเห็นผู้อ่านอะไร ; กิ่งที่ส่งที่ไม่มีคำตอบ ; ผู้อ่านของกิ่ง
import pickle,json,re
from collections import Counter,defaultdict
D=pickle.load(open('bk2/dug.pkl','rb'));S=pickle.load(open('bk2/S.pkl','rb'));sel,B=pickle.load(open('bk2/files3.pkl','rb'))
J=lambda d,k: json.loads(B[d[k]]) if k in d else {}
sent=[d for d in D if d['sent']]
ab=re.compile(r'ไม่ได้ระบุ|ไม่ได้แจกแจง|ไม่พบ|ยังระบุ.{0,20}ไม่ได้|ไม่ได้บอก|ยังไม่ประกาศ|ยังประเมิน')
print('ส่ง',len(sent),'คำตอบสั้นขึ้นต้นว่าไม่รู้',sum(bool(ab.search(d['ans'][:90])) for d in sent),'มีคำว่าไม่พบ/ไม่ได้ระบุ',sum(bool(ab.search(d['ans'])) for d in sent))
print('ข้อคำยกตรงต่อกิ่งที่ส่ง',sorted(Counter(d['facts'] for d in sent).items()))
print('อ้อม',Counter(str(d['indirect']) for d in sent))
# 61 ผล
c=Counter();blocked=Counter();nopass=0;tot=0
for i,d in S.items():
    q=J(d,'ก่อน__QC') or {}
    if q: c.update(list(q)[:12]);
print(c.most_common(15))
x=next(J(d,'ก่อน__QC') for d in S.values() if 'ก่อน__QC' in d); print(json.dumps(x,ensure_ascii=False)[:1500])
# หลักฐาน: กองของแต่ละรหัส
g=Counter(); r=Counter(); 
ex=next(d for d in S.values() if '_หลักฐาน' in d); h=J(ex,'_หลักฐาน'); print({k:(len(v) if hasattr(v,'__len__') else v) for k,v in h.items()}); print(json.dumps(h,ensure_ascii=False)[:1200])
# ผลแก่น ห้องคาดหมาย
st=Counter(J(d,'_ห้องคาดหมาย').get('สถานะ') or J(d,'_ห้องคาดหมาย').get('คำตอบ',{}).get('สถานะ') for d in S.values() if '_ห้องคาดหมาย' in d); print('คาดหมาย',st)
y=next(J(d,'_ห้องคาดหมาย') for d in S.values() if '_ห้องคาดหมาย' in d); print(list(y)[:30])
z=next(J(d,'_แก่นข่าว') for d in S.values() if '_แก่นข่าว' in d); print(list(z))
pr=[J(d,'_ราคา') for d in S.values() if '_ราคา' in d]; print('ราคา',len(pr),Counter(str(p.get('สถานะ') or p.get('ผล'))[:60] for p in pr), json.dumps(pr[0],ensure_ascii=False)[:500] if pr else '')
