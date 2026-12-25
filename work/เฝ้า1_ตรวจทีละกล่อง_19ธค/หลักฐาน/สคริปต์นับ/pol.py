import zipfile,json
z=zipfile.ZipFile("C:/Users/win11/Desktop/ANVIL/work/เฝ้า1_ตรวจทีละกล่อง_19ธค/หลักฐาน/ผลจริง_v2_16-18ธค.zip")
T=[json.loads(l) for l in z.read("ตาราง.jsonl").decode("utf8").splitlines()]
V=[t for t in T if t["กล่อง"]=="2.4ตัดสิน" and t["เวลา"]>="2026-12-17 22:15"]
P=[]
for v in V:
    if v["ทางออก"] in("คิวก","คิวข"):
        v["d"]=json.loads(z.read(f"2.4ตัดสิน/{v['ข่าว']}-_คัดข.json"));P.append(v)
print("stories",len(V),"passed",len(P))
def cnt(v,k): return [m for m in v["d"]["News Value"]["ผลกระทบ"]["การขยับ"] if m["ชนิด"]==k and not m["ไม่นับเพราะ"]]
def keep(v): return [k for k,q in v["d"]["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"].items() if q["เป็นเรื่องหลักของข่าว"]]
E=[v for v in P if cnt(v,"ตัวเลขเศรษฐกิจที่ทางการรายงาน")]
print("ECON passed",len(E));[print("  ",v["หัวข่าว"][:100],[m["ขนาด %"] for m in cnt(v,"ตัวเลขเศรษฐกิจที่ทางการรายงาน")],v["d"]["นโยบาย"]["ชนิด"][:25]) for v in E]
M=[v for v in P if cnt(v,"ราคาตลาดที่ขึ้นลงทุกวัน") or v["d"]["นโยบาย"]["ชนิด"]=="ราคาตลาดรายวัน"]
print("MARKET passed",len(M));[print("  ",v["หัวข่าว"][:100],[m["ขนาด %"] for m in cnt(v,"ราคาตลาดที่ขึ้นลงทุกวัน")],v["d"]["นโยบาย"]["ชนิด"][:20]) for v in M]
