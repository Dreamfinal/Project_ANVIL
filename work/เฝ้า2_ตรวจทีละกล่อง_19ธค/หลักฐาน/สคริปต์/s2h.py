import pickle,json,re,random
from collections import Counter
rows,B=pickle.load(open("bk2/rows.pkl","rb"))
def F(r,pre):
    for n,s in r["ไฟล์"].items():
        if n.split("/")[-1].startswith(pre):
            t=B[s].decode("utf8","replace"); return json.loads(t) if n.endswith(".json") else t
T="2026-12-17 22:15"
t15={r["ข่าว"]:r for r in rows if r["กล่อง"]=="1.5" and r["ทาง"]=="p_v2w2_22ok" and r["เวลา"]>=T}
tt={r["ข่าว"]:r["หัวข่าว"] for r in rows if r["หัวข่าว"]}
out=[]
for c,r in t15.items():
    s=F(r,"ใบงาน-"); g=lambda p:(re.search(p,s,re.M) or [0,""])[1].strip()
    out.append((c,tt.get(c),g(r"^- category: (.*)"),F(r,"_ผู้อ่าน-")["ผู้อ่านเป้าหมาย"],g(r"^คำถามหลัก: (.*)"),g(r"^ตัวเลขเงินของผู้อ่าน: (.*)"),(F(r,"_หัวหน้า-") or {}).get("เจาะลำต้น")))
json.dump(out,open("bk2/tickets.json","w",encoding="utf8"),ensure_ascii=False)
print(len(out),Counter(x[2] for x in out),"ลำต้นอย่างเดียว",sum(1 for x in out if x[6]),Counter(re.search(r"\((.*)\)$",x[5]).group(1) if re.search(r"\((.*)\)$",x[5]) else "?" for x in out))
rd=Counter(x[3] for x in out); print(rd.most_common(8))
random.seed(19); 
for x in random.sample(out,60): print("-",x[0][:4],"ลำต้น" if x[6] else "","|",(x[1] or "")[:100],"|",x[2],"|",x[3][:55],"|",x[4][:210])
