import pickle,json,re
from collections import Counter,defaultdict
rows,B=pickle.load(open("bk2/rows.pkl","rb"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
T1="2026-12-17 22:15"; T3="2026-12-17 23:20"
print("ช่วงรุ่นปัจจุบัน: 1.1",Counter(r["ทาง"] for r in rows if r["กล่อง"]=="1.1" and r["เวลา"]>=T1),"1.3",Counter(r["ทาง"] for r in rows if r["กล่อง"]=="1.3" and r["เวลา"]>=T3))
print("\n== 1.1 จอด (ทุกช่วง)"); c=Counter()
for r in rows:
    if r["กล่อง"]=="1.1" and r["ทาง"]=="p_20a_stop":
        t=F(r,"ใบจอดเฝ้า2-"); k="คิวรอ" if t and "บัตรคิวรอ" in t else "ราคาตลาด" if t else "AI ไม่เจอกลุ่ม/ตกหมด"; c[(k,r["เวลา"]>=T1)]+=1
        if k!="คิวรอ": print(" ",k,"|",r["เวลา"][5:16],"|",r["หัวข่าว"][:110], "|", [(g["กลุ่มคน"][:30],g["โปรแกรม"]) for g in (F(r,"_กลุ่มผู้อ่าน-") or {}).get("กลุ่ม",[])][:3])
print(c)
print("\n== 1.3 หัวหน้าพัก รุ่นปัจจุบัน")
for r in rows:
    if r["กล่อง"]=="1.3" and r["ทาง"]=="p_20c_stop" and r["เวลา"]>=T3:
        h=F(r,"_หัวหน้า-"); rd=F(r,"_ผู้อ่าน-"); k=F(r,"_คัดข่าว-")
        mv=[m["ชนิด"] for m in k["News Value"]["ผลกระทบ"]["การขยับ"] if not m["ไม่นับเพราะ"]]
        print(" -",r["คิว"][:3],"|",r["หัวข่าว"][:115],"| ผู้อ่าน:",rd["ผู้อ่านเป้าหมาย"][:60],"|",h["คำตอบ"]["นักสืบ"]["ตัวเลขเงิน"][:45],"·",h["คำตอบ"]["นักสืบ"]["อยู่ที่"][:18],"| เฝ้า1:",sorted(set(mv)))
