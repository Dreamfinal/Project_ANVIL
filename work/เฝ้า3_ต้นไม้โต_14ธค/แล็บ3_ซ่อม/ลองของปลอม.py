"""ของปลอม: เอาคำยกที่ผ่านแล้วมาแก้ให้ผิดทีละแบบ แล้วดูว่าตัวตรวจเดิมกับตัวตรวจใหม่ปล่อยผ่านไหม · 0 token"""
import json, re, sys, unicodedata  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
t = (H / "53.rules.ซ่อม").read_text(encoding="utf-8")
ns = {"re": re, "unicodedata": unicodedata}
exec(t[t.index("CHECKS = ["):t.index("# ชื่อสำนักข่าวที่ห้ามไปถึงนักเขียน")], ns)
exec(t[t.index("_MINUS = "):t.index("def site_name(")], ns)
UNIT = {"ล้าน": "พันล้าน", "million": "billion", "billion": "million", "万": "億", "%": " จุด"}


def fakes(q):
    for m in re.finditer(r"\d", q):
        yield "แก้เลข", q[:m.start()] + str((int(m[0]) + 1) % 10) + q[m.end():]
    for m in re.finditer(r"(?<=\d)\.(?=\d)", q):
        yield "ทิ้งจุดทศนิยม", q[:m.start()] + q[m.end():]
    for m in re.finditer(r"(?<![\d.,\w-])\d", q):
        yield "ใส่ลบ", q[:m.start()] + "-" + q[m.start():]
    for m in re.finditer(r"(?<!\w)-(?=\d)", q):
        yield "ทิ้งลบ", q[:m.start()] + q[m.end():]
    for a, b in UNIT.items():
        if a in q:
            yield "สลับหน่วย", q.replace(a, b, 1)
    for a, b in ((" is ", " is not "), (" are ", " are not "), (" will ", " will not "), ("มี", "ไม่มี"), ("ได้", "ไม่ได้"), ("ました", "ませんでした"), ("上昇", "低下"), ("低下", "上昇"), ("เพิ่มขึ้น", "ลดลง"), ("ลดลง", "เพิ่มขึ้น")):
        if a in q:
            yield "กลับความ", q.replace(a, b, 1)
    m = re.search("[ก-ฮ][\u0e48\u0e49]", q)
    if m:
        yield "ทิ้งวรรณยุกต์", q[:m.start() + 1] + q[m.end():]


tot, seen = {}, set()
for f in sorted((H / "เดินซ้ำ/ซ่อม").glob("*/ผล.json")):
    d = json.loads(f.read_text(encoding="utf-8"))["_ข้อเท็จจริงกิ่ง"]
    for x in (f_ for f_ in d["ข้อเท็จจริง"] if f_["ตรวจคำยก"] == "ตรง"):
        texts = [p.read_text(encoding="utf-8").split("\n\n", 1)[1] for n in d["แหล่ง"][x["แหล่ง"]]["ไฟล์ต้นฉบับ"] for p in (f.parent / "out").glob("*/" + n)]
        if ns["gap_of"](x["คำยก"], texts):
            print("!! ของจริงไม่ผ่าน", f.parent.name, x["รหัส"])
        for kind, q in fakes(x["คำยก"]):
            if q in seen:
                continue
            seen.add(q)
            c = tot.setdefault(kind, [0, 0, 0, []])
            o, n = not ns["quote_gap"](q, texts), not ns["gap_of"](q, texts)
            c[0] += 1; c[1] += o; c[2] += n  # noqa: E702
            if n:
                c[3].append((f.parent.name, x["รหัส"], q[:90]))
print("แบบ | ของปลอม | เดิมปล่อยผ่าน | ใหม่ปล่อยผ่าน")
for k, c in tot.items():
    print(k, "|", c[0], "|", c[1], "|", c[2], c[3][:6])
