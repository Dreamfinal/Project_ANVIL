"""ของกลางสาย v2: ชื่อดัชนีหุ้นสิงคโปร์ไม่ใช่สำนักข่าว (คุณTop 17 ธ.ค. 2569 "แก้เลย") · เดิม/ → ใหม่/ ทุกไฟล์ที่มี outlet_in
แก้สองจุดเหมือนกันทุกไฟล์: เพิ่ม NOT_OUTLET ก่อน def outlet_in · outlet_in ไม่นับชื่อดัชนี · 6.2 ใช้ NOT_OUTLET แทน INDEX_NAMES ของตัวเอง"""
from pathlib import Path
H = Path(__file__).resolve().parent
NEW_DEF = '''# ชื่อที่มีชื่อสำนักข่าวอยู่ข้างใน แต่ไม่ใช่สำนักข่าว: ดัชนีหุ้นสิงคโปร์ (Straits Times Index · STI · ภาษาไทยเขียน "ดัชนี Straits Times")
# ข่าว d70b755bcb ตก 6.2 ครบ 3 ครั้งเพราะคำนี้ (17 ธ.ค. 2569) · เจอแบบใหม่ เพิ่มที่นี่ที่เดียวแล้วประกอบใหม่
NOT_OUTLET = re.compile(r"straits\\s+times\\s+index|ดัชนี\\s*straits\\s+times|\\bSTI\\b", re.I)


def outlet_in(t) -> str:'''
(H / "ใหม่").mkdir(exist_ok=True)
for f in sorted((H / "เดิม").iterdir()):
    raw = f.read_bytes().decode("utf-8"); nl = "\r\n" if "\r\n" in raw else "\n"; t = raw.replace("\r\n", "\n")
    for old, new in (("def outlet_in(t) -> str:", NEW_DEF), ('    m = _OUTLET.search(str(t or ""))', '    m = _OUTLET.search(NOT_OUTLET.sub(" ", str(t or "")))')):
        assert t.count(old) == 1, (f.name, old, t.count(old)); t = t.replace(old, new)
    if "INDEX_NAMES = re.compile(" in t:  # 6.2: รายการเดียวกับของกลาง ไม่ให้มีสองที่
        line = next(x for x in t.split("\n") if x.startswith("INDEX_NAMES = re.compile("))
        t = t.replace(line, "INDEX_NAMES = NOT_OUTLET  # ของกลาง (เดิมเขียนรายการเองที่นี่ เช้า 17 ธ.ค.)")
        t = t.replace('# ชื่อดัชนีหุ้นสิงคโปร์ (Straits Times Index · STI · ภาษาไทยเขียน "ดัชนี Straits Times") มีชื่อสำนักข่าวอยู่ในชื่อ: ไม่ใช่สำนักข่าว (ข่าว d70b755bcb ตก 3 ครั้งเพราะคำนี้) · เฉพาะจุดนี้ ของกลางยังไม่รู้จัก\n', "")
    (H / "ใหม่" / f.name).write_bytes(t.replace("\n", nl).encode("utf-8"))
    print("ประกอบ", f.name)
