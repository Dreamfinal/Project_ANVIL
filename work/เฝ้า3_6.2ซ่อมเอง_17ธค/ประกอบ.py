"""ประกอบกติกา 6.2 ฉบับซ่อมจุดเล็กเอง จาก เดิม/ → ใหม่/ (ทุกจุดแก้ต้องเจอครั้งเดียวพอดี)"""
from pathlib import Path
H = Path(__file__).resolve().parent; NAME = "บก.คัดหลักฐาน.rules.py"
t = (H / "เดิม" / NAME).read_bytes().decode("utf-8")
nl = "\r\n" if "\r\n" in t else "\n"
t = t.replace("\r\n", "\n")


def sub(old: str, new: str) -> None:
    global t
    assert t.count(old) == 1, f"เจอ {t.count(old)} ครั้ง: {old[:80]}"
    t = t.replace(old, new)


# 0. คำอธิบายบนหัวไฟล์
sub('คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย\n"""',
    'คำตอบใช้ไม่ได้ = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไรเป็นภาษาไทย\n'
    'ซ่อมจุดเล็กเองโดยไม่ให้ตอบใหม่ (คุณTop 17 ธ.ค. 2569 "แก้เลย"): รหัสซ้ำในช่อง คัด · ลืมคัดไม่เกิน 3 รหัส · คำยก R ไม่ตรงต้นฉบับ\n'
    '    · ชื่อสำนักข่าวในข้อความ → ดูส่วน "ซ่อมจุดเล็กเอง" ก่อนตรวจคำตอบ\n"""')

# 1. ส่วนซ่อม ก่อนเริ่มตรวจ
sub('problems = []\npicks = [x for x in (r.get("คัด") or []) if isinstance(x, dict)]\n',
    '''problems = []
# --- ซ่อมจุดเล็กเอง (คุณTop 17 ธ.ค. 2569 "แก้เลย") · ส่วนนี้เฉพาะ 6.2 ไม่อยู่ในของกลางสาย v2
# เดิมพลาดจุดเดียว = ทิ้งทั้งคำตอบให้ AI ทำใหม่ทั้งหมด แล้ว AI ไปพลาดจุดอื่น ครบ 3 ครั้งพักงาน (4 ข่าวใน 6.3 · 12 ครั้ง · ราว 370,000 token
# ต่อข่าว) · ต้นไม้ยิ่งโต คำตอบยิ่งยาว ยิ่งพลาดสักจุด · จุดที่โปรแกรมตัดสินแทนได้โดยไม่ต้องเดา ให้โปรแกรมซ่อม ที่เหลือยังให้ตอบใหม่เหมือนเดิม
# ชื่อดัชนีหุ้นสิงคโปร์ (Straits Times Index · STI · ภาษาไทยเขียน "ดัชนี Straits Times") มีชื่อสำนักข่าวอยู่ในชื่อ: ไม่ใช่สำนักข่าว (ข่าว d70b755bcb ตก 3 ครั้งเพราะคำนี้) · เฉพาะจุดนี้ ของกลางยังไม่รู้จัก
INDEX_NAMES = re.compile(r"straits\\s+times\\s+index|ดัชนี\\s*straits\\s+times|\\bSTI\\b", re.I)
LACK_MAX = 3  # ลืมคัดเกินนี้ = AI ข้ามงานจริง ให้ตอบใหม่
mend_log = []


def no_outlet(t):
    """ชื่อสำนักข่าวในข้อความ → ข่าวต้นทาง (เว้นชื่อดัชนี)"""
    keep = []
    t = INDEX_NAMES.sub(lambda m: keep.append(m.group(0)) or f"\\x00{len(keep) - 1}\\x00", str(t))
    t = _OUTLET.sub("ข่าวต้นทาง", t)
    return re.sub("\\x00(\\\\d+)\\x00", lambda m: keep[int(m.group(1))], t)


def outlet_name(t) -> str:
    return outlet_in(INDEX_NAMES.sub(" ", str(t or "")))


_named = 0
if isinstance(r.get("แก่นข่าวสำรอง"), str) and outlet_name(r["แก่นข่าวสำรอง"]):
    r["แก่นข่าวสำรอง"] = no_outlet(r["แก่นข่าวสำรอง"]); _named += 1
for _x, _flds in [(x, ("ถ้อยคำที่ใช้ได้", "เงื่อนไข", "เหตุผล")) for x in (r.get("คัด") or []) if isinstance(x, dict)] + \\
        [(x, ("ข้อความ", "ผู้พูด", "ถ้อยคำที่ใช้ได้", "เงื่อนไข")) for x in (r.get("ข่าวต้นทาง") or []) if isinstance(x, dict)]:
    for _f in _flds:
        if isinstance(_x.get(_f), str) and outlet_name(_x[_f]):
            _x[_f] = no_outlet(_x[_f]); _named += 1
if isinstance(r.get("ช่องว่างที่ห้ามเขียนเกิน"), list):
    for _i, _g in enumerate(r["ช่องว่างที่ห้ามเขียนเกิน"]):
        if isinstance(_g, str) and outlet_name(_g):
            r["ช่องว่างที่ห้ามเขียนเกิน"][_i] = no_outlet(_g); _named += 1
if _named:
    mend_log.append(f"ชื่อสำนักข่าว → ข่าวต้นทาง {_named} ช่อง")
# --- จบส่วนซ่อม (ส่วนรหัสซ้ำ ลืมคัด และคำยก R อยู่ตรงที่ตรวจแต่ละเรื่อง)
picks = [x for x in (r.get("คัด") or []) if isinstance(x, dict)]
''')

# 2. รหัสซ้ำ + ลืมคัด
sub('''    got = [s(x.get("รหัส")) for x in picks]
    dup = sorted({k for k in got if got.count(k) > 1})
    if dup:
        problems.append(f"รหัส {', '.join(dup)} มีมากกว่าหนึ่งรายการในช่อง คัด")
    lack = [k for k in ids if k not in got]
    if lack:
        problems.append(f"ยังไม่ได้คัดรหัส {', '.join(lack[:12])} ทุกรหัสต้องมีกอง")
''', '''    # รหัสซ้ำ (ซ่อมเอง): เก็บรายการที่ระวังกว่า ตัดเพราะผิด > ใช้โดยมีเงื่อนไข > ผ่าน · ข่าว 99485b4731 ต้นไม้ 40 รหัส AI เขียนกลุ่มกิ่งซ้ำ 8–17 รหัส
    careful = {"ตัดเพราะผิด": 0, "ใช้โดยมีเงื่อนไข": 1, "ผ่าน": 2}
    got = [s(x.get("รหัส")) for x in picks]
    dup = sorted({k for k in got if got.count(k) > 1})
    one = {}
    for x in picks:
        k = s(x.get("รหัส"))
        if k not in one or careful.get(x.get("กอง"), 3) < careful.get(one[k].get("กอง"), 3):
            one[k] = x
    picks = list(one.values())
    if dup:
        mend_log.append(f"รหัสซ้ำ {len(dup)} รหัส เก็บรายการที่ระวังกว่า")
    got = [s(x.get("รหัส")) for x in picks]
    lack = [k for k in ids if k not in got]
    if len(lack) > LACK_MAX:
        problems.append(f"ยังไม่ได้คัดรหัส {', '.join(lack[:12])} ทุกรหัสต้องมีกอง")
    elif lack:  # ลืมไม่กี่รหัส (ซ่อมเอง): ไม่ปล่อยผ่านเงียบ ๆ · ผลตรวจตัวเลขบอกว่าผิด = ตัด · ที่เหลือ = ใช้โดยมีเงื่อนไข ติดป้ายว่า บก. ไม่ได้ตัดสิน
        for k in lack:
            v = verdict(k)
            note = "บก.คัดหลักฐานไม่ได้ตัดสินข้อนี้ (โปรแกรมใส่) ใช้เฉพาะเมื่อจำเป็น และบอกที่มาให้ชัด"
            picks.append({"รหัส": k, "กอง": "ตัดเพราะผิด", "ถ้อยคำที่ใช้ได้": "", "เงื่อนไข": "",
                          "เหตุผล": f"ผลตรวจตัวเลขยืนยันว่าไม่ตรง ค่าที่ถูก {v['ค่าที่ถูก']} (โปรแกรมใส่ บก.คัดหลักฐานไม่ได้คัดข้อนี้)"}
                         if v["ผล"] == "ไม่ตรง" else {"รหัส": k, "กอง": "ใช้โดยมีเงื่อนไข", "ถ้อยคำที่ใช้ได้": "", "เงื่อนไข": note, "เหตุผล": note})
        mend_log.append(f"ลืมคัด {', '.join(lack)} โปรแกรมใส่กองให้")
''')

# 3. คำยก R ไม่ตรง
sub('''        gap = quote_gap(x.get("คำยก"), [raw_text])
        if gap:
            problems.append(f"{k}: คำยกต้องคัดจากข่าวต้นทาง {rel[raw]} ตรงตัว ({gap})")
''', '''        gap = quote_gap(x.get("คำยก"), [raw_text])
        if gap and not quote_gap(x.get("คำยก"), [_OUTLET.sub(" ", raw_text)]):
            gap = ""  # ต่างจากต้นฉบับแค่ชื่อสำนักข่าวที่ AI ตัดออกเพราะกฎห้ามเอ่ย (ข่าว 9f63febc8d) = ตรง
        if gap:  # ซ่อมเอง: ตัดเฉพาะคำยก ข้อเท็จจริงยังอยู่แต่ลดเป็น ใช้โดยมีเงื่อนไข · ข้อเท็จจริงจากข่าวต้นทางยังต้องเหลือหนึ่งข้อ (ตรวจข้างล่าง)
            r_unquoted[k] = gap
            x["คำยก"] = ""
            x["กอง"] = "ใช้โดยมีเงื่อนไข"
            x["เงื่อนไข"] = "ประโยคที่ยกมาไม่ตรงข่าวต้นทาง (โปรแกรมตัดออก) เทียบกับข่าวต้นทางก่อนใช้" + (f" · {s(x.get('เงื่อนไข'))}" if s(x.get("เงื่อนไข")) else "")
            mend_log.append(f"{k} คำยกไม่ตรงต้นฉบับ ตัดคำยก ลดเป็นใช้โดยมีเงื่อนไข")
''')
sub('r_full, r_note = [], {}\n', 'r_full, r_note, r_unquoted = [], {}, {}\n')

# 4. ตรวจชื่อสำนักข่าวด้วยตัวที่เว้นชื่อดัชนี (หลังซ่อมแล้วไม่ควรเจอ เหลือไว้กันพลาด)
sub('''        if outlet_in(t):
            problems.append(f"{where}: เอ่ยชื่อสำนักข่าว \\"{outlet_in(t)}\\" ให้อ้างคนพูดจริงหรือผู้ออกเอกสาร (ข่าวต้นทางเรียกว่า ข่าวต้นทาง)")''',
    '''        if outlet_name(t):
            problems.append(f"{where}: เอ่ยชื่อสำนักข่าว \\"{outlet_name(t)}\\" ให้อ้างคนพูดจริงหรือผู้ออกเอกสาร (ข่าวต้นทางเรียกว่า ข่าวต้นทาง)")''')

# 5. ไฟล์ออก: R ที่ไม่มีคำยก
sub('''            + f" · คำยกจากข่าวต้นทาง: “{s(x.get('คำยก'))}”")''',
    '''            + (f" · คำยกจากข่าวต้นทาง: “{s(x.get('คำยก'))}”" if s(x.get("คำยก")) else " · ไม่มีคำยก (ประโยคที่ยกมาไม่ตรงข่าวต้นทาง)"))''')
sub('''"คำยก": s(x.get("คำยก")), "ตรวจคำยก": "ตรง",''',
    '''"คำยก": s(x.get("คำยก")), "ตรวจคำยก": "ไม่พบในต้นฉบับ" if s(x.get("รหัส")) in r_unquoted else "ตรง",''')
sub('''R ที่เอกสารเขียนต่าง {len(r_note)} · ส่ง {len(files)} ไฟล์")''',
    '''R ที่เอกสารเขียนต่าง {len(r_note)} · ส่ง {len(files)} ไฟล์"
      + (f" · โปรแกรมซ่อมเอง: {' · '.join(mend_log)}" if mend_log else ""))''')
(H / "ใหม่").mkdir(exist_ok=True)
(H / "ใหม่" / NAME).write_bytes(t.replace("\n", nl).encode("utf-8"))
print("ประกอบแล้ว", len(t))
