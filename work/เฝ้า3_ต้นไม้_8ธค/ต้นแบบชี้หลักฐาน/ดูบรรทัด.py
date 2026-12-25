"""ช่วยทำเฉลยมือ (ขั้น 0ค): พิมพ์บรรทัดของหน้าที่มีตัวเลขในช่วงที่บอก พร้อมเลขบรรทัด (ไม่ใช่ตัวอ่าน · ไม่ตัดสินอะไร)

python ดูบรรทัด.py <ไฟล์หน้า> <ต่ำ> <สูง> [คำต้องมี ...]
  เช่น  python ดูบรรทัด.py ../ชุดคนเขียน/บัญชีรอบ1/767159b5f1/ต้นฉบับ/ต้นฉบับ-3-fxnx.com.md 3500 3900
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
f, lo, hi, *need = sys.argv[1:]
lo, hi = float(lo), float(hi)
NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?")
for i, line in enumerate(Path(f).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
    if need and not any(n.lower() in line.lower() for n in need):
        continue
    vals = [float(m.group().replace(",", "")) for m in NUM.finditer(line)]
    if any(lo <= v <= hi for v in vals):
        print(f"{i}: {line[:300]}")
