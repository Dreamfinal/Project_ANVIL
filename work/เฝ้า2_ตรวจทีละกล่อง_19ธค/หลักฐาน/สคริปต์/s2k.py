"""จำลองกติกา A ของ astra (มติธนาคารกลาง กฎหมายใหญ่ คว่ำบาตร เปิดแตกกิ่ง) กับข่าวจริงที่ถึงหัวหน้า รุ่นปัจจุบัน · 0 token"""
import pickle,json,random
from collections import Counter
rows,B=pickle.load(open("bk2/rows.pkl","rb")); new=set(json.load(open("bk2/new.json",encoding="utf8"))["new"])
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre): return json.loads(B[s].decode("utf8"))
W=("คนทั่วไปจำนวนมาก","ธุรกิจหรือคนทั้งอาชีพหรือทั้งอุตสาหกรรม","นักลงทุนที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้")
c=Counter(); L={}
for r in rows:
    if r["กล่อง"]!="1.3" or r["เวลา"]<"2026-12-17 23:20" or r["สถานะ"]!="DONE" or r["ข่าว"] not in new: continue
    imp=F(r,"_คัดข่าว-")["News Value"]["ผลกระทบ"]; h=F(r,"_หัวหน้า-")
    rule=[m for m in imp["การขยับ"] if not m["ไม่นับเพราะ"] and m["ชนิด"].startswith("ราคา ภาษี") and m.get("ตรงหัวข่าว") is True and m["ถึงใคร"] in W and m.get("สถานะ") in("เกิดแล้ว","ผู้มีอำนาจตัดสินใจทำแล้ว")]
    old="พัก" if h["คำสั่ง"]=="หัวหน้าพัก" else "ลำต้น" if h.get("เจาะลำต้น") else "กิ่ง"
    k=(old,"A" if rule else "ไม่ใช่ A"); c[k]+=1; L.setdefault(k,[]).append(r["หัวข่าว"][:95])
for k,n in sorted(c.items()): print(k,n)
random.seed(1)
for k in L:
    print("==",k); [print("   ",x) for x in random.sample(L[k],min(9 if k[1]=="A" else 6,len(L[k])))]
