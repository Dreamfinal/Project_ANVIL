"""ใส่กติกา 4.1ข ที่แก้เรื่องหุ้นเทคโลกลงเฝ้า 1 ของจริง · เปลี่ยนไฟล์กติกาไฟล์เดียว · ใช้ตัวต่อเดียวกับ ../../แก้_4.1ก_14ธค/ติดตั้ง.py
  ติดตั้ง.py = ดู · --go = ใส่ · --back --go = กลับเป็น 2.10 ก่อนแก้"""
from pathlib import Path
H = Path(__file__).resolve().parent; t = (H.parents[1] / "แก้_4.1ก_14ธค" / "ติดตั้ง.py").read_text(encoding="utf-8")
for a, b in (('"b_v2w1_41", "claude-41k-format"', '"b_v2w1_41b", "claude-210-tech"'), ('(H / "ติดป้าย.rules.py")', '(H.parent / "เฝ้า1" / "4.1ข News Value" / "ด่านประตู.rules.py")'),
             ('(H / "ติดป้าย.rules.ก่อนแก้.py")', '(H / "ด่านประตู.rules.ก่อนแก้.py")'), ('print("4.1ก",', 'print("4.1ข",')):
    assert t.count(a) == 1, a; t = t.replace(a, b)
exec(compile(t, "ติดตั้ง", "exec"))
