"""ลองย้อนหลัง (อ่านอย่างเดียว ไม่เรียก AI ไม่แตะแล็บ) สำหรับแผนแก้ลำต้น 4 · 8 ธ.ค. 2569
คำถาม: โปรแกรมล้วนตัดสินได้ไหมว่าลำต้นมีข้อที่ยืนยันเหตุการณ์หลักแล้ว
วิธี: เอาตัวเลขจากใบงาน (บรรทัด "1. เกิดอะไรขึ้น" + ข้อ 1 ของ "สิ่งที่ต้องยืนยันจากต้นทาง") ไปหาในข้อเท็จจริงหัวข้อ เกิดอะไรขึ้น
เทียบกับคำตัดสินข้อ "ยืนยันเหตุการณ์" ของกรรมการ 2 คน บน 42 ใบของ กรรมการ_เขียน (ชิ้นแช่แข็ง ชุดคนเขียน/บัญชีรอบ1-3)
รัน: cd สคริปต์ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองด่านเหตุการณ์.py > ../ผล/ลองด่านเหตุการณ์.out.txt
"""
import json, re
from pathlib import Path

R = Path(__file__).resolve().parent.parent
res = json.loads((R / "กรรมการ_เขียน/ผล.json").read_text(encoding="utf-8"))
JJ = [{x["รหัส"]: x for x in json.loads((R / f"กรรมการ_เขียน/กรรมการ-{i}.json").read_text(encoding="utf-8"))} for i in (1, 2)]
NUM = re.compile(r"(?<![\d.])\d[\d,]*(?:\.\d+)?")


def nums(t: str) -> set:
    out = set()
    for m in NUM.findall(t):
        v = m.replace(",", "").rstrip(".")
        if not v or re.fullmatch(r"25[67]\d|202\d", v):  # ปี พ.ศ./ค.ศ. ไม่นับ
            continue
        if len(v.replace(".", "")) < 3 and "." not in v:  # เลขวันที่ เลขสั้น ไม่นับ
            continue
        out.add(v)
    return out


def anchors(code: str) -> set:
    t = (R / f"ชุดตั้งต้น/{code}/ใบงาน-{code}.md").read_text(encoding="utf-8")
    ev = re.search(r"^1\. เกิดอะไรขึ้น:(.*)$", t, re.M)
    sec = t.split("## สิ่งที่ต้องยืนยันจากต้นทาง")[1].split("\n## ")[0] if "## สิ่งที่ต้องยืนยันจากต้นทาง" in t else ""
    it = re.search(r"^1\.(.*)$", sec, re.M)
    return nums(ev.group(1) if ev else "") | nums(it.group(1) if it else "")


rows, tally = [], {"ตก": [0, 0], "ดี": [0, 0]}
for L, v in sorted(res.items(), key=lambda kv: (kv[1]["รอบ"], kv[1]["ข่าว"])):
    code = v["ข่าว"]
    P = R / "ชุดคนเขียน" / v["รอบ"].replace("เขียน", "บัญชี") / code
    facts = json.loads((P / f"_ข้อเท็จจริงคัด-{code}.json").read_text(encoding="utf-8"))["ข้อเท็จจริง"]
    ev = [f for f in facts if f["หัวข้อ"] == "เกิดอะไรขึ้น"]
    A = anchors(code)
    hit = A & set().union(*[nums(f["ข้อความ"] + " " + f["คำยก"]) for f in ev]) if ev else set()
    judge = [JJ[i][L]["ยืนยันเหตุการณ์"] for i in (0, 1)]
    bad = "ไม่ใช่" in judge
    tally["ตก" if bad else "ดี"][0] += 1
    tally["ตก" if bad else "ดี"][1] += 0 if hit else 1
    rows.append(f"| {v['รอบ'][-1]} | {code} | {' / '.join(judge)} | {len(ev)} | {len(A)} | {len(hit)} | {'ไม่ผ่านด่าน' if not hit else 'ผ่านด่าน'} |")
print("| รอบ | ข่าว | กรรมการ: ยืนยันเหตุการณ์ | ข้อหัวข้อ เกิดอะไรขึ้น | ตัวเลขจากใบงาน | ตัวเลขที่เจอในข้อ | ด่านตัวเลข |")
print("|---|---|---|---|---|---|---|")
print("\n".join(rows))
print()
print(f"ใบที่กรรมการว่ายืนยันเหตุการณ์ไม่ได้ {tally['ตก'][0]} ใบ: ด่านตัวเลขจับได้ {tally['ตก'][1]}")
print(f"ใบที่กรรมการว่ายืนยันได้ {tally['ดี'][0]} ใบ: ด่านตัวเลขเข้าใจผิดว่าไม่ผ่าน {tally['ดี'][1]}")
