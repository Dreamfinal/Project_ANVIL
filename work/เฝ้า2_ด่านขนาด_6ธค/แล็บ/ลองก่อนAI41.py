"""รอบแก้ 1: รันขั้น before ของ 2.0ก คิดผู้อ่าน (กติกาใน ใหม่/) กับชิ้นจริงทั้ง 41 ข่าวของชุด41 · ไม่เรียก AI ไม่แตะโรงงาน
ดูว่าข่าวไหนจอดตั้งแต่ before (คิวรอ · ราคาตลาดรายวันล้วนที่ไม่ใช่ทองคำ) ข่าวไหนไปถาม AI · เทียบกับเฉลย
รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า2_ด่านขนาด_6ธค/แล็บ/ลองก่อนAI41.py"
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1]
sys.path.insert(0, str(WORK / "v2" / "A_คัดข่าว" / "ทดสอบ"))
sys.path.insert(0, str(WORK.parent / "server"))
from ทดสอบ_2โต๊ะ import Job, as_folder_piece  # noqa: E402

SET = HERE / "ชุด41"
RULES = next((HERE.parent / "ใหม่" / "2.0ก คิดผู้อ่าน").glob("*.rules.py"))
REG = (WORK / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
key = json.loads((SET / "เฉลย.json").read_text(encoding="utf-8"))["เฉลย"]
park, ask, right = {}, [], 0
for code, good in key.items():
    d = SET / "ชิ้น" / code
    files = {p.name: p.read_bytes() for p in d.iterdir() if p.is_file() and not p.name.startswith("_data")}
    values = json.loads((d / "_data-1.json").read_text(encoding="utf-8")).get("values") or {}
    j = Job(RULES, ["กลุ่มผู้อ่าน", "จอด", "พักงาน"], as_folder_piece(files, {"folder": code, "values": values}),
            {"ทะเบียนผู้อ่าน": (REG, False)})
    try:
        b = j.run("before")
    finally:
        j.close()
    if "error" in b:
        print("หยุด", code, b["error"][:200])
        continue
    title = json.loads((d / f"_คัดข่าว-{code}.json").read_text(encoding="utf-8")).get("title", "")[:50]
    if "result" in b:
        park[code] = b["result"]["note"]
        right += not good
        print(f"{'ดี ' if good else 'ทิ้ง'} จอด   {code} {title} | {b['result']['note'][12:90]}")
    else:
        ask.append(code)
        print(f"{'ดี ' if good else 'ทิ้ง'} ถามAI {code} {title}")
print(f"\nจอดตั้งแต่ before {len(park)} ข่าว (ถูก {right}) · ถาม AI {len(ask)} ข่าว (ดี {sum(key[c] for c in ask)} ทิ้ง {sum(not key[c] for c in ask)})")
