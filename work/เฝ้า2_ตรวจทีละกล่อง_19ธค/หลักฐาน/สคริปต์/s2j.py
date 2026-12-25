import pickle,json,re,statistics as st
from collections import Counter,defaultdict
rows,B=pickle.load(open("bk2/rows.pkl","rb")); D=pickle.load(open("bk2/down.pkl","rb")); tk=json.load(open("bk2/tickets.json",encoding="utf8"))
G3=D["e9daadbf"]; G4=D["8371ccf2"]
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
lab={n["id"]:n.get("label") for n in json.load(open("f3now/flow.json",encoding="utf8"))["nodes"]}
done={c for c,v in G3.items() if any(t[1]=="b_v2w3_62" and "p_v2w3_62_out" in t[2] for t in v)}
T={x[0]:x for x in tk}; A,Bb=[],[]
for c,v in G3.items():
    if c in T and c in done: (A if T[c][6] else Bb).append(sum(t[4] or 0 for t in v))
q=lambda L:(len(L),round(st.mean(L)/1e3),round(st.median(L)/1e3),round(max(L)/1e3)) if L else None
print("เฝ้า 3 พัน token ต่อข่าว (จำนวน เฉลี่ย กลาง สูงสุด) ลำต้นอย่างเดียว",q(A),"แตกกิ่ง",q(Bb))
g=defaultdict(float)
for c in done:
    if c in T:
        for t in G3[c]: g[("ลำต้น" if T[c][6] else "กิ่ง",(lab.get(t[1]) or t[1]).split(" ")[0].split(".")[0])]+=t[4] or 0
print("แยกกรุ๊ป",{k:round(v/1e6,1) for k,v in sorted(g.items())})
un=[c for c,v in G3.items() if any("unconf" in p for t in v for p in t[2])]; print("เคยยืนยันเหตุไม่ได้",len(un),"จบที่นั่น",sum(1 for c in un if c not in done))
tt={r["ข่าว"]:r["หัวข่าว"] for r in rows if r["หัวข่าว"]}; s15={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.5"}
for c in un:
    s=F(s15[c],"ใบงาน-") if c in s15 else ""; m=re.search(r"## สิ่งที่ต้องยืนยันจากต้นทาง\s*\n+1\. (.*)",s or ""); print("  ",c in done,(tt.get(c) or "")[:80],"| ข้อ1:",(m and m.group(1)[:150]))
import random; random.seed(19); S=random.sample([tuple(x) for x in tk],60)
print("\nข้อ 1 ของ 60 ใบสุ่ม")
for x in S:
    m=re.search(r"## สิ่งที่ต้องยืนยันจากต้นทาง\s*\n+1\. (.*)",F(s15[x[0]],"ใบงาน-")); print("-",(x[1] or "")[:75],"|",m.group(1)[:140] if m else "-")
