"""ใส่ส่วน "ป้ายกลาง" จาก 4.1ก ติดป้าย.rules.py ลงใน เทียบซ้ำ.rules.py (ตรงทุกตัวอักษร) · รันทุกครั้งที่แก้ป้ายกลางใน 4.1ก
ครั้งแรก: แทนบรรทัด "# @@ป้ายกลาง@@" · ครั้งต่อไป: แทนส่วนเดิมระหว่างเครื่องหมายเริ่ม/จบ"""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
src = (H.parent / "4.1ก อ่านข่าว ติดป้าย" / "ติดป้าย.rules.py").read_text(encoding="utf-8")
START, END = "# ==== ป้ายกลาง", "# ==== จบป้ายกลาง ===="
block = src[src.index(START):src.index(END) + len(END)]
dst = H / "เทียบซ้ำ.rules.py"
t = dst.read_text(encoding="utf-8")
if "# @@ป้ายกลาง@@" in t:
    t = t.replace("# @@ป้ายกลาง@@", block)
else:
    t = t[:t.index(START)] + block + t[t.index(END) + len(END):]
dst.write_text(t, encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
print("ใส่ป้ายกลางแล้ว", len(block), "ตัวอักษร")
