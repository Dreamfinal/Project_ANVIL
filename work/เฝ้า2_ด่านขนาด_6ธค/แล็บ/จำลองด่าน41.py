# -*- coding: utf-8 -*-
"""จำลองกติกาด่านแบบ "โปรแกรมอ่านคำตัดสินของเฝ้า 1" บนผล 3 รอบตั้งต้นที่รันไปแล้ว (ไม่เรียก AI ไม่รันโรงงาน)
ใช้: python จำลองด่าน41.py   · อ่าน ชุด41/เฉลย.json, ชุด41/รอบN/ผล.json, ชุด41/ชิ้น/<id>/_คัดข่าว-<id>.json
กลุ่มของข่าว (จากไฟล์ _คัดข่าว ที่เฝ้า 1 แนบมา):
  เก็บ      = ชนิดที่เก็บตามนโยบาย และเป็นเรื่องหลักของข่าว
  คิวรอ     = เฝ้า 1 บอกเองว่าไม่ผ่านด่าน แต่ติดกระแสจึงไม่ทิ้ง
  ตลาดล้วน  = การขยับที่นับ เป็นราคาตลาดที่ขึ้นลงทุกวันทั้งหมด
  อื่น      = ผ่านด่านด้วยการขยับชนิดอื่น (กฎ ภาษี ค่าธรรมเนียม ตัวเลขทางการ ฯลฯ)
"""
import json, glob, pathlib, collections
H = pathlib.Path(__file__).parent / "ชุด41"
key = json.loads((H / "เฉลย.json").read_text(encoding="utf-8"))["เฉลย"]
R = [json.loads((H / f"รอบ{n}" / "ผล.json").read_text(encoding="utf-8"))["ผล"] for n in (1, 2, 3)]
MK = "ราคาตลาดที่ขึ้นลงทุกวัน"
grp = {}
for i in key:
    d = json.loads(pathlib.Path(glob.glob(str(H / "ชิ้น" / i / "_คัดข่าว-*.json"))[0]).read_text(encoding="utf-8"))
    imp = d["News Value"]["ผลกระทบ"]
    keep = any(v.get("มี") and v.get("เป็นเรื่องหลักของข่าว") for v in imp.get("ชนิดที่เก็บ", {}).values())
    cnt = [m for m in imp.get("การขยับ", []) if not m.get("ไม่นับเพราะ")]
    grp[i] = "เก็บ" if keep else "คิวรอ" if d.get("บัตรคิว") == "คิวรอ" else "ตลาดล้วน" if cnt and all(m["ชนิด"] == MK for m in cnt) else "อื่น"
def score(rule):
    return "  ".join(f"{sum(rule(i, r.get(i) == 'ใบงาน') == g for i, g in key.items())}/41" for r in R)
print("จำนวนต่อกลุ่ม (ดี/ทิ้ง):", {g: (sum(key[i] for i in key if grp[i] == g), sum(not key[i] for i in key if grp[i] == g)) for g in ("เก็บ", "อื่น", "ตลาดล้วน", "คิวรอ")})
print("ตอนนี้ (AI ตัดสินซ้ำ)                 ", score(lambda i, p: p))
print("ไม่มีด่าน ปล่อยผ่านหมด                ", score(lambda i, p: True))
print("ก. เก็บ=ผ่าน ที่เหลือ AI เดิม          ", score(lambda i, p: True if grp[i] == "เก็บ" else p))
print("ข. เชื่อเฝ้า 1 (เก็บ,อื่น=ผ่าน คิวรอ=จอด) ตลาดล้วน AI เดิม", score(lambda i, p: p if grp[i] == "ตลาดล้วน" else grp[i] in ("เก็บ", "อื่น")))
print("ค. ข + ตลาดล้วนจอดหมด                 ", score(lambda i, p: grp[i] in ("เก็บ", "อื่น")))
