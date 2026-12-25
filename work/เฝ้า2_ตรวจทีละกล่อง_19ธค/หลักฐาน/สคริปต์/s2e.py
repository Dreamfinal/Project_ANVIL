import pickle,json,re
from collections import Counter,defaultdict
rows,B=pickle.load(open("bk2/rows.pkl","rb"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
T1="2026-12-17 22:15"; T3="2026-12-17 23:20"
print("== ทำซ้ำ: เหตุผล")
for b in("1.1","1.2","1.3","1.4","1.5"):
    c=Counter()
    for r in rows:
        if r["กล่อง"]==b:
            for e in r["ผิดครั้งก่อน"]:
                e=e.split("after:")[-1]
                for part in e.split(" · "):
                    part=re.sub(r"[\"“].*?[\"”]","…",part)[:75]; c[part]+=1
    print(b,c.most_common(9))
cur=[r for r in rows if r["เวลา"]>=T1]
print("\n== 1.2"); n=Counter();chg=0;why=Counter();ng=[]
for r in cur:
    if r["กล่อง"]!="1.2":continue
    d=F(r,"_ผู้อ่าน-");g=F(r,"_กลุ่มผู้อ่าน-"); ok=[x for x in g["กลุ่ม"] if x["โปรแกรม"]=="ผ่าน"]; ng.append(len(ok))
    mv=any(x.get("ขยับแล้ว") for x in d["ทางเงิน"]); n["ขยับ" if mv else "ไม่มีตัวเลข"]+=1
    if d["ผู้อ่านเป้าหมาย"]!=ok[0]["กลุ่มคน"]: n["เปลี่ยนผู้อ่านหลักจากกลุ่มแรก"]+=1
    for f in d["ไม่ผ่าน"]: why[re.sub(r"[\d.]+|\(.*?\)","",f["เหตุผล"])[:60]]+=1
print(n,"กลุ่มเฉลี่ย",sum(ng)/len(ng),why.most_common(12))
print("\n== 1.3 ทาง × มีตัวเลขขยับ × ชนิดเก็บ (รุ่นปัจจุบัน)"); c=Counter();rd=Counter()
for r in rows:
    if r["กล่อง"]!="1.3" or r["เวลา"]<T3 or r["สถานะ"]!="DONE":continue
    h=F(r,"_หัวหน้า-");d=F(r,"_ผู้อ่าน-"); mv=any(x.get("ขยับแล้ว") for x in d["ทางเงิน"])
    c[(h["คำสั่ง"],"เจาะลำต้น" if h.get("เจาะลำต้น") else "", "ขยับ" if mv else "ไม่ขยับ","เก็บ" if h["ชนิดที่เก็บ"] else "ไม่ใช่ชนิดเก็บ")]+=1
for x in sorted(c.items(),key=lambda x:-x[1]): print("  ",x)
k=re.compile(r"\bBOJ\b|Bank of Japan|Japan.*(interest )?rate|ECB|central bank|\bFed\b|ธนาคารกลาง|rate (hike|cut)|interest rate|raises rate",re.I)
print("\n== ข่าวธนาคารกลาง ทั้งหมดที่ 1.3")
for r in sorted(rows,key=lambda r:r["หัวข่าว"] or ""):
    if r["กล่อง"]=="1.3" and r["สถานะ"]=="DONE" and k.search(r["หัวข่าว"] or ""):
        h=F(r,"_หัวหน้า-");print("  ",h["คำสั่ง"][:9],"ลำต้น" if h.get("เจาะลำต้น") else "","|",r["หัวข่าว"][:90],"|",F(r,"_ผู้อ่าน-")["ผู้อ่านเป้าหมาย"][:50])
