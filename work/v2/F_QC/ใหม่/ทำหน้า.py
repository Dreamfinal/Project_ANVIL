"""ทำไฟล์หน้าตาของกรุ๊ป 8 · QC จาก 8.3 ทำหน้าผลตรวจ QC/template.html (แก้หน้าตาที่ template.html แล้วรันไฟล์นี้)

- 8.3 ทำหน้าผลตรวจ QC/qc_page.py  = HTML = "..." ให้กล่อง 8.3 ใช้ (กล่องรับแค่ไฟล์ .py) · __DATA__ ถูกแทนด้วยข้อมูลของข่าว
- หน้าอ่าน QC.html                = หน้าเดียวกัน ข้อมูลเป็น null = หน้าอ่านของ 🔗 ลิงก์อ่าน ของกล่อง 8.4 (อ่านรายการชิ้นในกล่องเอง)
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
t = (HERE / "8.3 ทำหน้าผลตรวจ QC" / "template.html").read_text(encoding="utf-8")
assert t.count("__DATA__") == 1 and t.count("__TITLE__") == 1
(HERE / "8.3 ทำหน้าผลตรวจ QC" / "qc_page.py").write_text(
    '"""หน้าตาของรีพอท QC: ทำจาก template.html โดย ทำหน้า.py · อย่าแก้มือ"""\nHTML = ' + repr(t) + "\n", encoding="utf-8")
(HERE / "หน้าอ่าน QC.html").write_text(t.replace("__TITLE__", "ANVIL · ผลตรวจ QC").replace("__DATA__", "null"), encoding="utf-8")
print("ทำ qc_page.py และ หน้าอ่าน QC.html แล้ว")
