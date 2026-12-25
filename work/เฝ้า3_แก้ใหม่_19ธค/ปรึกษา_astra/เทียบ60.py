import json,re
from collections import Counter
from pathlib import Path
H=Path(__file__).resolve().parent; R=json.loads((H/"ผมจัด60.json").read_text(encoding="utf8")); A={}
for l in (H/"คำตอบ_รอบ1.md").read_text(encoding="utf8").splitlines()[909:996]:
    m=re.match(r"\| *(\d+) *\| *([^|]+)\|",l)
    if m: A[int(m[1])]="ใหม่" if "ข่าวใหม่" in m[2] else "เติม" if "เติม" in m[2] else "ตัด" if "ตัด" in m[2] else m[2]
c=Counter((r["ทาง"],A.get(r["ข้อ"])) for r in R); print("astra",Counter(A.values()),"| ผม",Counter(r["ทาง"] for r in R)); print("ตรงกัน",sum(v for (a,b),v in c.items() if a==b),"/ 60"); print(c); print("ข่าวใหม่ทั้งคู่",[r["ข้อ"] for r in R if r["ทาง"]=="ใหม่" and A.get(r["ข้อ"])=="ใหม่"],"ฝ่ายเดียว",[(r["ข้อ"],r["ทาง"],A.get(r["ข้อ"])) for r in R if (r["ทาง"]=="ใหม่")!=(A.get(r["ข้อ"])=="ใหม่")]); print("เติมหรือตัดไม่ตรง",[(r["ข้อ"],r["ทาง"],A.get(r["ข้อ"])) for r in R if {r["ทาง"],A.get(r["ข้อ"])}=={"เติม","ตัด"}])
