"""ขั้น 0ค (วัดเพิ่มตามที่ปรึกษา): ชี้ค่าจริงด้วยบทบาทผิด ตัวอ่านต้องปฏิเสธ
ทุกค่าในเฉลยที่ตัวอ่านรับ × บทบาทอื่นในกลุ่มเดียวกัน ({เปิด ปิด สูงสุด ต่ำสุด} · {รับซื้อ ขายออก}) · ราคา ณ เวลา × {เปิด ปิด สูงสุด ต่ำสุด} · ไม่แก้ตัวอ่าน วัดอย่างเดียว"""
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.argv = ["x"] + [a for a in sys.argv[1:] if a == "ทดสอบ"]
src = (H / "ลองตัวอ่าน.py").read_text(encoding="utf-8").split("tally, rows = Counter(), []")[0]
g = {"__file__": str(H / "ลองตัวอ่าน.py"), "__name__": "x"}
exec(src, g)
GROUPS = [["เปิด", "ปิด", "สูงสุด", "ต่ำสุด"], ["รับซื้อ", "ขายออก"]]
tested = acc = 0
bad = []
for k in g["KEY"]:
    if k["ผล"] != "อ่าน":
        continue
    p = g["pointer"](k)
    r = g["read"](dict(p))
    if not r["รับ"]:
        continue
    for grp in GROUPS:
        if p["บทบาท"] not in grp and not (p["บทบาท"] == "ราคา ณ เวลา" and grp[0] == "เปิด"):
            continue
        for other in grp:
            if other == p["บทบาท"]:
                continue
            q = dict(p, บทบาท=other)
            tested += 1
            rr = g["read"](q)
            if rr["รับ"]:
                acc += 1
                bad.append((k["รอบ"], k["หน้า"][:34], k["บรรทัด"], k["ค่า"], p["บทบาท"], other, rr.get("คำที่เจอ")))
print(f"ชี้บทบาทผิด {tested} ครั้ง · ตัวอ่านรับผิด {acc} ครั้ง")
for b in bad:
    print("  รับผิด:", b)
