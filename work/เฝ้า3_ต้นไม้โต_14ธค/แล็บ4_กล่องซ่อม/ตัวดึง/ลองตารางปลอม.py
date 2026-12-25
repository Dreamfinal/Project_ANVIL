"""0 token · ตารางที่ทำขึ้นเอง: rowspan colspan รูปในช่อง ตารางซ้อน แถวช่องเดียว"""
import sys, types  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import แก้ตาราง  # noqa: E402
src = (Path(__file__).resolve().parent / "เดิม_fetch_text.py").read_text(encoding="utf-8")
A, B = types.ModuleType("a"), types.ModuleType("b")
exec(compile(src, "a", "exec"), A.__dict__)
exec(compile(แก้ตาราง.patch(src), "b", "exec"), B.__dict__)
CASES = {
    "rowspan+colspan": "<table><tr><th rowspan=2>กลุ่ม</th><th colspan=2>รายได้</th><th colspan=2>กำไร</th></tr>"
                       "<tr><th>2568</th><th>2569</th><th>2568</th><th>2569</th></tr>"
                       "<tr><td>ทรัพยากร</td><td>4,651</td><td>5,507</td><td>258</td><td>449</td></tr></table>",
    "rowspan กลางแถว": "<table><tr><td>ก</td><td rowspan=3>ร่วม</td><td>1</td></tr><tr><td>ข</td><td>2</td></tr><tr><td>ค</td><td>3</td></tr><tr><td>ง</td><td>x</td><td>4</td></tr></table>",
    "รูปในหัว / รูปนอกตาราง": "<p><img alt='โลโก้เว็บ'>ข่าว</p><table><tr><th>วัน</th><th><img alt='Gasoline 95'></th></tr><tr><td>3 ธ.ค.</td><td>47.68</td></tr></table>",
    "แถวช่องเดียวมี colspan (กรอบจัดหน้า)": "<table><tr><td colspan=3><p>ย่อหน้าหนึ่ง</p><p>ย่อหน้าสอง</p></td></tr></table>",
    "ตารางซ้อน": "<table><tr><td><table><tr><th colspan=2>หัว</th></tr><tr><td>a</td><td>b</td></tr></table></td><td>นอก</td></tr></table>",
}
for k, h in CASES.items():
    print(f"== {k}\n-- เดิม\n{A.html_text(h.encode(), 'text/html; charset=utf-8')}\n-- ใหม่\n{B.html_text(h.encode(), 'text/html; charset=utf-8')}\n")
