"""เทสต์ว่าไฟล์ที่ประกอบแล้วตรงกับของจริงในส่วนที่ต้องเหมือนกัน และคู่มือ แบบฟอร์ม กติกา ตัวอย่าง ตรงกัน (ไม่รันกติกา)

    server/.venv/Scripts/python.exe "work/v2/C_ลำต้นและตรวจ/ทดสอบ/test_ส่วนเดียวกัน.py"
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ชุดทดสอบ import NEW, check, summary  # noqa: E402

OLD = NEW.parent / "เดิม" / "เฝ้า 3 เจาะข้อมูล"
PARTS = NEW / "_ต้นแบบ"
link = (PARTS / "ตรวจลิงก์รุ่น4.py.part").read_text(encoding="utf-8")
page = (PARTS / "เนื้อหาหลักของหน้า.py.part").read_text(encoding="utf-8")
mid = (PARTS / "ของกลางv2.py.part").read_text(encoding="utf-8")
facts = (PARTS / "อ่านรหัสข้อเท็จจริง.py.part").read_text(encoding="utf-8")
news = (PARTS / "ข่าวของชิ้น.py.part").read_text(encoding="utf-8")
# 4 ธ.ค. บ่าย (ข่าวมาจากเว็บไหนก็ได้): หมายเหตุสามที่ในตัวเลือกเนื้อหาหลักเลิกเอ่ยชื่อเว็บ ตรรกะเหมือนเดิมทุกตัวอักษร
PAGE_NOTES = [("หน้าไม่มีกรอบ (เช่น ryt9)", "หน้าไม่มีกรอบ (เช่น เว็บข่าวบางเว็บ)"),
              ('(เช่น </p> เกินใน infoquest)', '(เช่น </p> เกินในหน้าข่าวบางเว็บ)'),
              ('(เช่น infoquest: <article> เป็นแค่การ์ดข่าวล่าสุด', '(เช่น เว็บข่าวบางเว็บ: <article> เป็นแค่การ์ดข่าวล่าสุด'),
              ]


def renote(text: str) -> str:
    for x, y in PAGE_NOTES:
        text = text.replace(x, y)
    return text


for old in [OLD / "1.1 นักเจาะ · central-bank (b_y2fcil971)" / "นักเจาะ.rules.py", OLD / "2.1 นักตรวจตัวเลข (b_cvbp7ee89)" / "นักตรวจตัวเลข.rules.py",
            OLD / "2.2 บก.คัดหลักฐาน (b_gztxohe89)" / "บก.คัดหลักฐาน.rules.py"]:
    check(f"ตรวจลิงก์รุ่น 4 ตรงกับของจริงทุกตัวอักษร: {old.parent.name}", link in old.read_text(encoding="utf-8"))
check("ตัวเลือกเนื้อหาหลักของหน้า + ตัวดึงที่ฝังไว้ ตรงกับของจริงทุกตัวอักษร (ยกเว้นหมายเหตุที่เคยเอ่ยชื่อเว็บ)",
      page in renote((OLD / "1.1 นักเจาะ · central-bank (b_y2fcil971)" / "นักเจาะ.rules.py").read_text(encoding="utf-8")))
boxes = sorted(d for d in NEW.iterdir() if d.is_dir() and d.name.startswith("3."))
check("นักเจาะ 11 กล่อง", len(boxes) == 11, ", ".join(d.name for d in boxes))
rules = {(d / "นักเจาะ.rules.py").read_text(encoding="utf-8") for d in boxes}
schemas = {(d / "นักเจาะ.schema.json").read_text(encoding="utf-8") for d in boxes}
check("นักเจาะ 11 กล่องใช้กติกาและแบบฟอร์มไฟล์เดียวกัน", len(rules) == 1 and len(schemas) == 1)
R = rules.pop()
r61 = (NEW / "6.1 นักตรวจตัวเลข" / "นักตรวจตัวเลข.rules.py").read_text(encoding="utf-8")
r62 = (NEW / "6.2 บก.คัดหลักฐาน" / "บก.คัดหลักฐาน.rules.py").read_text(encoding="utf-8")
for name, t in [("นักเจาะ", R), ("6.1", r61), ("6.2", r62)]:
    check(f"{name}: มีตรวจลิงก์รุ่น 4 ของกลาง v2 และข่าวของชิ้น ครบ", link in t and mid in t and news in t)
    check(f"{name}: ส่วนข่าวของชิ้นอยู่ก่อนของกลาง v2 (รายการชื่อที่ห้ามเอ่ยต้องมีก่อน)", t.index(news) < t.index(mid))
    # ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1): ไม่มีชื่อเว็บ ชื่อไฟล์ หรือรูปแบบลิงก์ของเว็บข่าว และไม่แกะเลขข่าวจากชื่อไฟล์
    # ยกเว้นรายการชื่อสำนักข่าวที่ห้ามเอ่ย (OUTLETS) ซึ่งสัญญาอนุญาต
    body = re.sub(r"^OUTLETS = \[.*?\]\n", "", t, flags=re.M | re.S)
    site = re.search(r"(?i)ryt9|infoquest|อินโฟเควสท์|/s/iq/|-\(\\d\+\)\\\.md|เลขข่าว", body)
    check(f"{name}: ไม่มีชื่อเว็บข่าว รูปแบบลิงก์ หรือการแกะเลขข่าวจากชื่อไฟล์ (นอกรายการชื่อที่ห้ามเอ่ย)", not site,
          site.group(0) if site else "")
check("6.1 และ 6.2 อ่านรหัสข้อเท็จจริงด้วยส่วนเดียวกัน", facts in r61 and facts in r62)
check("ตั้งค่า WEB_LINKS: นักเจาะ/6.1 เปิดเว็บ · 6.2 ไม่เปิด", "WEB_LINKS = True" in R and "WEB_LINKS = True" in r61 and "WEB_LINKS = False" in r62)
cats = json.loads((PARTS / "หมวด.json").read_text(encoding="utf-8"))
code_cats = eval(re.search(r"^CATS = (\{.*?^\})", R, re.M | re.S).group(1))  # noqa: S307 (ไฟล์ของเราเอง)
check("subcat ในคู่มือทั้ง 11 หมวดตรงกับกติกา", all(", ".join(code_cats[c]) == cats[c]["subcat"] for c in code_cats) and set(cats) == set(code_cats))
schema = json.loads(schemas.pop())
rec = schema["properties"]["record"]
manual = (boxes[0] / "AGENTS.md").read_text(encoding="utf-8")
check("ทุกช่องในแบบฟอร์มนักเจาะถูกอธิบายในคู่มือ", all(f"\"{k}\"" in manual for k in rec["properties"]), str([k for k in rec["properties"] if f'"{k}"' not in manual]))
for label, stem in [("6.1 นักตรวจตัวเลข", "นักตรวจตัวเลข"), ("6.2 บก.คัดหลักฐาน", "บก.คัดหลักฐาน")]:
    sc = json.loads((NEW / label / f"{stem}.schema.json").read_text(encoding="utf-8"))
    md = (NEW / label / "AGENTS.md").read_text(encoding="utf-8")
    keys = set(sc["properties"]["record"]["properties"])
    for v in sc["properties"]["record"]["properties"].values():
        if v.get("type") == "array" and v["items"].get("properties"):
            keys |= set(v["items"]["properties"])
    check(f"{label}: ทุกช่องในแบบฟอร์มถูกอธิบายในคู่มือ", all(f"\"{k}\"" in md for k in keys), str([k for k in keys if f'"{k}"' not in md]))
OUT = re.compile(r"(?i)ryt9|อินโฟเควสท์|infoquest|reuters|รอยเตอร์|bloomberg|cnbc")
for d in boxes[:1]:
    for e in (d / "ตัวอย่าง").glob("*.md"):
        check(f"ตัวอย่างไม่เอ่ยชื่อสำนักข่าว: {e.name}", not OUT.search(e.read_text(encoding="utf-8")))
bad_manual = []
for d in [*boxes, NEW / "6.1 นักตรวจตัวเลข", NEW / "6.2 บก.คัดหลักฐาน"]:
    t = (d / "AGENTS.md").read_text(encoding="utf-8")
    if OUT.search(t) or "เลขข่าว" in t:
        bad_manual.append(f"{d.name}: {(OUT.search(t) or ['เลขข่าว'])[0]}")
    if "ข่าวต้นทาง-<" not in t:
        bad_manual.append(f"{d.name}: ไม่บอกชื่อไฟล์ข่าวต้นทาง-<id>.md")
check("คู่มือทุกกล่องไม่เอ่ยชื่อสำนักข่าวหรือชื่อไฟล์ของเว็บข่าวเว็บใด และบอกชื่อกลาง ข่าวต้นทาง-<id>.md", not bad_manual, " · ".join(bad_manual))
sys.exit(summary())
