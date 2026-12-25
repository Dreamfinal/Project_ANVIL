"""กรรมการทุกสายใช้ไฟล์กติกาเดียวกันทุกตัวอักษร (คุณTop 1 ธ.ค. 2569 เย็น: "กรรมการต้องเหมือนกันทุกคนสิ")
ก่อนหน้านี้ 1.4 · 3.5 · Big 1.4 · Nu กรรมการข่าว มีคู่มือ แบบฟอร์ม โมเดลเหมือนกันอยู่แล้ว ต่างแค่ไฟล์กติกา 3 ฉบับ:
รายชื่อกล่อง (BOXES) และกติกาไม่เอ่ยถึงสำนักข่าวที่ใส่แค่ฉบับของ 1.4 / 3.5
ไฟล์ใหม่ = ฉบับของ 1.4 (เดิม/b_q4ump70e4/rules.py) + รายชื่อกล่องของ Big และ Nu → ใหม่/w4_desk.py"""
import sys
from pathlib import Path

H = Path(__file__).resolve().parent
t = (H / "เดิม" / "b_q4ump70e4" / "rules.py").read_bytes().decode("utf-8")
a = ('BOXES = {"b_y3ejkg0e4": "plan", "b_1fvi330e4": "write", "b_0czvf90e4": "polish", "b_q4ump70e4": "judge",\n'
     '         "b_w4judge2": "judge"}\n')
b = ('# one file for every judge of เฝ้า 4, word for word (owner 1 Dec 2026 evening: "กรรมการต้องเหมือนกันทุกคนสิ")\n'
     'BOXES = {"b_y3ejkg0e4": "plan", "b_1fvi330e4": "write", "b_0czvf90e4": "polish", "b_q4ump70e4": "judge",\n'
     '         "b_w4judge2": "judge",\n'
     '         # กรุ๊ป Big (สำเนาของกรุ๊ป 1 · คุณBig 30 พ.ย. 2569) · Big 1.2 / Big 1.3 ใช้ไฟล์ของคุณBig เอง ตัวตัดสินอยู่ที่นี่\n'
     '         "b_8ylhmdgqf": "write", "b_ieigvzgqf": "polish", "b_wkp89cgqf": "judge",\n'
     '         # กรุ๊ป Nu: กรรมการกล่องเดียวหลังนักเขียน 11 คน (คุณTop 30 พ.ย. 2569 "ใส่ให้ Nu ด้วย จะได้อยู่กติกาเดียวกัน")\n'
     '         "b_nujudge": "judge"}\n')
if t.count(a) != 1:
    sys.exit(f"เจอ {t.count(a)} ครั้ง: BOXES")
t = t.replace(a, b)
(H / "ใหม่").mkdir(exist_ok=True)
(H / "ใหม่" / "w4_desk.py").write_bytes(t.encode("utf-8"))
print("ok")
