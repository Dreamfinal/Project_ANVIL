"""ข้อ 4: สมุด "ข่าวกิ่งที่ทำแล้ว" จดหลายแผ่น ไม่หยุดจำเงียบๆ (วิธีเดียวกับกล่อง 2.5 ของเฝ้า 1 Dev) · แก้เฉพาะสามจุดใน คัดคำถาม.rules.py"""
from pathlib import Path
H = Path(__file__).resolve().parent; t = (H / "เดิม/คัดคำถาม.rules.py").read_text(encoding="utf-8")


def swap(old, new):
    global t
    assert t.count(old) == 1, (t.count(old), old[:80]); t = t.replace(old, new)


swap('''NOTE_LINE = re.compile(r"^- (\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}) \\[([^\\]]+)\\] (.*)$")
''', '''NOTE_LINE = re.compile(r"^- (\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}) \\[([^\\]]+)\\] (.*)$")
NOTE_MORE = tuple(f"{NOTE} · {n}" for n in (2, 3, 4))  # แผ่นต่อ ติดกี่แผ่นก็ได้ แผ่นแรกต้องมี
NOTE_CAP = 180_000  # ตัวอักษรต่อแผ่น · ANVIL เก็บได้ 200,000 เกินแล้วตัดท้ายทิ้งไม่เตือน (18 ธ.ค. 05:20 สมุดของ v2 หยุดจำเพราะแบบนี้)
STATUS = "สถานะความจำ: "
''')
a = t.index('if not (notes_.get(NOTE) or {}).get("file")'); b = t.index("\n\ndef log(s: str)")
t = t[:a] + '''if not (notes_.get(NOTE) or {}).get("file"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \\"{NOTE}\\" · ไม่มี Note นี้ก็เช็กข่าวที่เคยทำไม่ได้")
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).replace(tzinfo=None)
sheets = []  # [{"path", "head", "rows": [(เวลา, รหัส, ข้อความ, ทั้งบรรทัด)], "was"}] เฉพาะข่าวไม่เกิน KEEP_DAYS วัน
for name_ in (NOTE, *NOTE_MORE):
    if name_ not in notes_:
        continue
    if not notes_[name_].get("file") or not notes_[name_].get("editable"):
        stop(f"Note \\"{name_}\\" ติดอยู่แต่ไม่ใช่แบบให้โปรแกรมอ่านและเขียน · จดข่าวที่ทำแล้วไม่ได้")
    was = (job / notes_[name_]["file"]).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n")
    s_ = {"path": job / notes_[name_]["file"], "head": [], "rows": [], "was": was}
    for ln in was.splitlines():
        m = NOTE_LINE.match(ln)
        if not m:
            s_["head"].append(ln)
        elif now - datetime.datetime.strptime(m[1], "%Y-%m-%d %H:%M") <= datetime.timedelta(days=KEEP_DAYS):
            s_["rows"].append((m[1], m[2], m[3], ln))
    sheets.append(s_)
past = sorted((r[:3] for s_ in sheets for r in s_["rows"]), key=lambda r: r[0])  # [(เวลา, รหัส, ข้อความ)]


def sheet_size(s: dict) -> int:
    return sum(len(x) + 1 for x in s["head"]) + sum(len(r[3]) + 1 for r in s["rows"])


def remember(lines: list) -> str:
    """จดลงแผ่นที่ว่างสุด · เต็มทุกแผ่น = ทิ้งข่าวเก่าสุดก่อน ไม่ใช่ทิ้งของใหม่ · คืนข้อความเตือนเมื่อต้องทิ้งก่อนครบ KEEP_DAYS ("" = ไม่ได้ทิ้ง)"""
    mark = next((m for x in sheets[0]["head"] if (m := re.search(r"ทิ้งก่อนเวลาสะสม (\\d+) เรื่อง", x))), None)
    total, lost = int(mark[1]) if mark else 0, 0
    sheets[0]["head"] = [x for x in sheets[0]["head"] if not x.startswith(STATUS)]
    mine = {NOTE_LINE.match(x)[2] for x in lines}
    for s in sheets:
        s["rows"] = [r for r in s["rows"] if r[1] not in mine]
    add = [(*NOTE_LINE.match(x).groups(), x) for x in lines]
    for s in sheets:  # แผ่นที่ล้นอยู่ก่อน: ยกเรื่องเก่าสุดออกไปวางแผ่นที่ว่าง (ปล่อยไว้ ANVIL ตัดท้ายแผ่นซึ่งเป็นเรื่องใหม่สุด)
        while s["rows"] and sheet_size(s) + 300 > NOTE_CAP:  # 300 = ที่ของบรรทัดสถานะ
            add.append(s["rows"].pop(0))
    for r in sorted(add, key=lambda r: r[0], reverse=True):  # ใหม่ก่อน: ที่ไม่พอ เรื่องเก่าสุดเป็นตัวที่หลุด
        while sheet_size(s := min(sheets, key=sheet_size)) + len(r[3]) + 301 > NOTE_CAP:
            full = [x for x in sheets if x["rows"]]
            if not full:
                stop(f"Note \\"{NOTE}\\" เต็มด้วยข้อความที่ไม่ใช่รายการข่าว ลบข้อความที่วางไว้ก่อน")
            oldest = min(full, key=lambda x: x["rows"][0][0])
            if oldest["rows"][0][0] >= r[0]:
                s = None
                break
            oldest["rows"].pop(0)
            lost += 1
        if s is None:
            lost += 1
            continue
        s["rows"].append(r)
        s["rows"].sort(key=lambda r: r[0])
    rows = [r for s in sheets for r in s["rows"]]
    if rows:
        sheets[0]["head"].append(f"{STATUS}จำได้ {len(rows)} เรื่อง ตั้งแต่ {min(r[0] for r in rows)} · {len(sheets)} แผ่น เต็มสุด {max(map(sheet_size, sheets)) * 100 // NOTE_CAP}% · ทิ้งก่อนเวลาสะสม {total + lost} เรื่อง")
    for s in sheets:
        text = "\\n".join([*s["head"], *(r[3] for r in s["rows"])]).rstrip("\\n") + "\\n"
        if text != s["was"]:
            s["path"].write_text(text, encoding="utf-8")
    return f"สมุดข่าวที่ทำแล้วเต็ม ทิ้งเรื่องเก่าสุด {lost} เรื่องก่อนครบ {KEEP_DAYS} วัน · ติด Note เพิ่มหนึ่งแผ่น" if lost else ""
''' + t[b:]
a = t.index('        old = note_p.read_text('); b = t.index('        print(f"ข่าว {code} → {SHIP} ชุดที่')
t = t[:a] + '''        if lines and (warn := remember(lines)):
            log(warn)
            print(warn)
''' + t[b:]
assert "note_p" not in t
(H / "ใหม่/คัดคำถาม.rules.py").write_text(t, encoding="utf-8", newline="\n"); print("สร้างแล้ว", len(t))

# 4.2 ตัดแต่งกิ่ง อ่านสมุดเดียวกัน: เดิมอ่านแผ่นเดียว → อ่านทุกแผ่น (กล่องนี้อ่านอย่างเดียว)
t = (H / "เดิม/กิ่ง.rules.py").read_text(encoding="utf-8")
swap('''    for _ln in (job / _notes[DONE_NOTE]["file"]).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n").splitlines():
''', '''    _book = [_notes[_n]["file"] for _n in (DONE_NOTE, *(f"{DONE_NOTE} · {_i}" for _i in (2, 3, 4))) if (_notes.get(_n) or {}).get("file")]  # ทุกแผ่นที่ 4.8 จด
    for _ln in "\\n".join((job / _f).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n") for _f in _book).splitlines():
''')
(H / "ใหม่/กิ่ง.rules.py").write_text(t, encoding="utf-8", newline="\n"); print("สร้าง 4.2 แล้ว", len(t))
