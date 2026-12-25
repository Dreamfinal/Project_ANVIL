"""ประกอบไฟล์ของกล่องชุด C จากต้นแบบในโฟลเดอร์นี้ แล้ววางลง ใหม่/<ป้ายกล่อง>/ (รันซ้ำได้ ผลเหมือนเดิมทุกไบต์)

    server/.venv/Scripts/python.exe "work/v2/C_ลำต้นและตรวจ/ใหม่/_ต้นแบบ/ประกอบ.py"

- กติกา (.rules.py) = ต้นแบบ + ส่วนที่ต้องเหมือนกันทุกบรรทัด ใส่แทนบรรทัด "# @@ชื่อส่วน@@":
    ตรวจลิงก์รุ่น4         ตัดมาจากกติกาจริงบน Server (เหมือนกันทั้งสามกล่องเดิม) ห้ามแก้ที่นี่
    เนื้อหาหลักของหน้า      ตัวเลือกเนื้อหาหลักของหน้า HTML + ตัวดึงที่ฝังไว้ (ของคุณBig 2 ธ.ค.) ห้ามแก้ที่นี่
    ของกลางv2             เทียบคำยก · ชื่อสำนักข่าวที่ห้ามเอ่ย (ของชุด C ใช้ทั้งสามกติกา)
    อ่านรหัสข้อเท็จจริง     อ่านไฟล์ข้อเท็จจริง T/B/P (6.1 และ 6.2)
    ข่าวของชิ้น            รหัสข่าว ลิงก์ข่าว เว็บต้นทาง ชื่อที่ห้ามเอ่ย จาก _คัดข่าว + หาใบข่าว ข่าวต้นทาง-<id>.md (ทั้งสามกติกา)
- คู่มือนักเจาะ 11 หมวด = คู่มือนักเจาะ.md + ส่วนของหมวดจาก หมวด.json (แทนบรรทัด {{หมวด}} {{ความเชี่ยวชาญ}} …)
- ตัวอย่าง: ตัวอย่าง/*.md ใส่ทุกกล่องนักเจาะ (ตัวอย่างสอนวิธีคิด ใช้ได้ทุกหมวด)
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE.parent
ORDER = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment",
         "geopolitics", "people"]  # ลำดับเดียวกับ 1.1–1.11 ของจริง → 3.1–3.11


def compose(name: str) -> str:
    text = (HERE / name).read_text(encoding="utf-8")

    def put(m):
        part = (HERE / f"{m.group(1)}.py.part").read_text(encoding="utf-8")
        return part if part.endswith("\n") else part + "\n"
    out, n = re.subn(r"^# @@([^@\n]+)@@\n", put, text, flags=re.M)
    if re.search(r"^# @@[^@]+@@$", out, re.M) or not n:
        sys.exit(f"{name}: ยังมีที่วางส่วนที่ไม่ได้ใส่ หรือไม่มีที่วางเลย")
    compile(out, name, "exec")
    return out


def box_dir(label: str) -> Path:
    d = NEW / label
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def main() -> None:
    cats = json.loads((HERE / "หมวด.json").read_text(encoding="utf-8"))
    manual = (HERE / "คู่มือนักเจาะ.md").read_text(encoding="utf-8")
    rules = compose("นักเจาะ.rules.py")
    schema = (HERE / "นักเจาะ.schema.json").read_text(encoding="utf-8")
    json.loads(schema)
    examples = sorted((HERE / "ตัวอย่าง").glob("*.md"))
    for k, cat in enumerate(ORDER, 1):
        c = cats[cat]
        d = box_dir(f"3.{k} นักเจาะ · {cat}")
        text = manual
        for key, val in c.items():
            text = text.replace("{{" + key + "}}", val if isinstance(val, str) else "\n".join(f"- {v}" for v in val))
        text = text.replace("{{หมวด}}", cat)
        left = re.findall(r"\{\{[^}]+\}\}", text)
        if left:
            sys.exit(f"คู่มือหมวด {cat} ยังมีช่องว่าง {left}")
        (d / "AGENTS.md").write_text(text, encoding="utf-8")
        (d / "นักเจาะ.rules.py").write_text(rules, encoding="utf-8")
        (d / "นักเจาะ.schema.json").write_text(schema, encoding="utf-8")
        (d / "ตัวอย่าง").mkdir()
        for e in examples:
            shutil.copyfile(e, d / "ตัวอย่าง" / e.name)
    for label, stem in [("6.1 นักตรวจตัวเลข", "นักตรวจตัวเลข"), ("6.2 บก.คัดหลักฐาน", "บก.คัดหลักฐาน")]:
        src = HERE / f"{stem}.rules.py"
        if not src.exists():
            continue
        d = box_dir(label)
        (d / f"{stem}.rules.py").write_text(compose(f"{stem}.rules.py"), encoding="utf-8")
        schema = (HERE / f"{stem}.schema.json").read_text(encoding="utf-8")
        json.loads(schema)
        (d / f"{stem}.schema.json").write_text(schema, encoding="utf-8")
        shutil.copyfile(HERE / f"คู่มือ{stem}.md", d / "AGENTS.md")
        ex = HERE / f"ตัวอย่าง{stem}"
        if ex.exists():
            shutil.copytree(ex, d / "ตัวอย่าง")
    print("ประกอบแล้ว:", ", ".join(sorted(p.name for p in NEW.iterdir() if p.is_dir() and not p.name.startswith("_"))))


if __name__ == "__main__":
    main()
