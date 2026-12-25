import json,pickle,re
from pathlib import Path
H=Path(__file__).resolve().parent; W=H.parents[1]; S="C:/Users/win11/AppData/Local/Temp/claude/s/673676184554/scratchpad/bk2/"
T=pickle.load(open(S+"trees.pkl","rb")); E=W/"เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน"; X=json.load(open(E/"อ่าน60กิ่ง.json",encoding="utf8")); D={(d["id"],d["b"]):d for d in pickle.load(open(S+"dug.pkl","rb"))}
root=lambda m:str(m or "").split("-")[0]; o=[(H/"หัวจดหมาย.md").read_text(encoding="utf8"),(H/"ท้ายจดหมาย.md").read_text(encoding="utf8")]
import zipfile; z=zipfile.ZipFile(H.parent/"ชิ้นก่อนเข้า4.8_v2.zip"); U=json.loads(z.read("ชิ้น.json"))
def core(c):
    for k in (c+"/ท้าย",c+"/แรก"):
        for n,s in (U.get(k) or {}).items():
            if n.startswith("_แก่นข่าว-"): return json.loads(z.read("b/"+s)).get("แก่น","")
    return ""
o.append("\n## ภาคผนวก ก · 60 กิ่งที่ส่งเขียนจริง\nเรียงสุ่ม · แก่น = แก่นข่าวหลัก · แม่ = คำถามของกิ่งแม่ · [ ] = ผมอ่านว่า\n")
for i,x in enumerate(X,1):
    t=T[x["id"]]; s={b["รหัส"]:b for b in t["เลือก"]["กิ่ง"]}; q={r["รหัส"]:r["คำถาม"] for r in t["แถว"]}; m=root((s.get(x["b"]) or {}).get("แม่"))
    o.append(f"{i}. ชั้น {x['depth']} [{x['ผมอ่านว่า']}] {x['q']}\n   - ได้: {(x['ans'] or '-')[:330]}\n   - แม่: {(q.get(m) or 'ลำต้น')[:170]}\n   - แก่น: {core(x['id'])[:200]}")
big=sorted(T,key=lambda c:-T[c]["รอบ"]); pick=[next(c for c in big if 8<=T[c]["รอบ"]<=10 and 'icron' not in core(c)),next(c for c in big if 4<=T[c]["รอบ"]<=5)]
o.append("\n## ภาคผนวก ข · ต้นไม้จริงสองต้น (ทุกกิ่งที่เจาะ)\n")
for c in pick:
    o.append(f"### แก่น: {core(c)}\nชั้น | รหัส ← แม่ | คำถาม | ผล")
    s={b["รหัส"]:b for b in T[c]["เลือก"]["กิ่ง"]}
    for (i,b),d in D.items():
        if i==c: o.append(f"- {d['depth']} | {b} ← {root((s.get(b) or {}).get('แม่')) or '-'} | {d['q'][:170]} | {'ตัด: '+d['cut'] if d['cut'] else 'ส่งเขียน' if d['sent'] else 'ค้าง'} · {d['fine']} ข้อ")
B=E/"กล่องของDev_19ธค"
for b,f in (("4.6_b_v2w3_53cut","AGENTS.md"),("4.7_b_v2w3_53grow","AGENTS.md"),("4.8_b_v2w3_53pick","AGENTS.md"),("4.8_b_v2w3_53pick","คัดคำถาม.schema.json"),("5.1_b_v2w3_61","AGENTS.md")):
    o.append(f"\n## ภาคผนวก · {b[:3]} {f}\n```\n{(B/b/f).read_text(encoding='utf8')}\n```")
t="\n".join(o).replace("คุณTop","เจ้าของ").replace("คุณBig","อีกทีม").replace("ANVIL","ระบบ")
for n in ("infoquest","อินโฟเควสท์","ryt9"): t=re.sub(n,"สำนักข่าว",t,flags=re.I)
assert not re.search(r"toptop|win11|C:/|C:\\|10\.0\.0\.",t); (H/"โจทย์_รอบ1.md").write_text(t,encoding="utf8"); print(len(t),"ตัวอักษร",pick)
