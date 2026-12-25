"""ด่านลิงก์รุ่น 4 ใน นักเจาะ.rules.py ใส่ให้ นักตรวจตัวเลข.rules.py กับ บก.คัดหลักฐาน.rules.py ด้วย (ส่วนลิงก์ของสามไฟล์เหมือนกันทุกบรรทัด
ยกเว้น WEB_LINKS ซึ่งอยู่นอกส่วนนี้) · ส่วนนี้ = ตั้งแต่ "import difflib" ถึง sys.exit(0) ของ if wrong"""
import re
from pathlib import Path
H = Path(__file__).resolve().parent
def block(t):
    m = re.search(r"^import difflib\n.*?^if wrong:\n.*?^    sys\.exit\(0\)\n", t, re.M | re.S)
    assert m, "หาส่วนลิงก์ไม่เจอ"
    return m.group(0)
old = block((H / "เดิม" / "นักเจาะ.rules.py").read_text(encoding="utf-8"))
new = block((H / "ใหม่" / "นักเจาะ.rules.py").read_text(encoding="utf-8"))
for name in ("นักตรวจตัวเลข.rules.py", "บก.คัดหลักฐาน.rules.py"):
    p = H / "ใหม่" / name
    t = p.read_text(encoding="utf-8")
    assert block(t) == old, f"{name}: ส่วนลิงก์ไม่เหมือนของนักเจาะเดิม"
    p.write_bytes(t.replace(old, new).encode("utf-8"))
    print("ใส่แล้ว", name)
