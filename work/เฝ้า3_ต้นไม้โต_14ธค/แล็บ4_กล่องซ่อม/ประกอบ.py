"""สร้างไฟล์กล่องของแล็บ 4 จากกติกา 5.3 ตัวจริง (แล็บ2/53.rules = ตัวในโรงงาน 14 ธ.ค.)
  ใหม่/53.rules.py      = แล็บ3_ซ่อม/ประกอบ.py + ชี้ข้อที่คำยกสั้นไป + ใบรอซ่อมบอกคำตอบแรกของนักเจาะ
  ใหม่/53แล็บ.rules.py  = ตัวเดียวกัน + เก็บคำตอบดิบลงโฟลเดอร์แล็บ (ใช้เทียบกติกาเดิม · ห้ามขึ้นโรงงานจริง)
  ใหม่/53ข.rules.py · ใหม่/53ข.schema.json"""
import json, subprocess, sys  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
N, R3 = H / "ใหม่", H.parent / "แล็บ3_ซ่อม"
subprocess.run([sys.executable, "-X", "utf8", str(R3 / "ประกอบ.py"), str(H.parent / "แล็บ2/53.rules"), str(N / "53.rules.py")], check=True)
t = (N / "53.rules.py").read_text(encoding="utf-8")
sys.path.insert(0, str(H / "ตัวดึง"))
import แก้ตาราง  # noqa: E402  ตัวดึงที่ฝังในกติกา: alt ของรูปในช่องตาราง + ช่องผสาน (15 ธ.ค.)
t = แก้ตาราง.rebuild(t)
part = lambda n: (H / n).read_text(encoding="utf-8")  # noqa: E731


def swap(old, new):
    global t
    assert t.count(old) == 1, (t.count(old), old[:90])
    t = t.replace(old, new)


# ---- 5.3: คำยกสั้นกว่าข้อความ = ข้อยังผ่าน แต่ฝากให้ 5.3ข ขยายคำยก
swap("\n\nfacts, rows = [], []\nfor k in ids:\n", "\n\n" + part("ส่วนเลข.py.part") + "\n\n" + part("ส่วนหางลำต้น.py.part") + "\n\n" + part("ส่วนชื่อผิด.py.part") + "\n\nfacts, rows, widen = [], [], []\nfor k in ids:\n")
swap('''        if not texts:
            hold(k, i, f, "ดึงหน้าไม่ได้: "''', '''        if (cut_ := own_part(one_line(f["ข้อความ"]))) != one_line(f["ข้อความ"]):
            notes.append(f"B{k[1:]}-{i}: ตัดท่อนท้ายที่เทียบกับลำต้นออก: {one_line(f['ข้อความ'])[len(cut_):]}")
            f["ข้อความ"] = cut_
        if not texts:
            hold(k, i, f, "ดึงหน้าไม่ได้: "''')
swap('''            pass_on(k, i, f, sid, "ตรง")
            mine.append(f"B{k[1:]}-{i}")
''', '''            pass_on(k, i, f, sid, "ตรง")
            mine.append(f"B{k[1:]}-{i}")
            if short_ := uncovered(f["ข้อความ"], f["คำยก"], about_of(registry[sid])):
                widen.append({"รหัส": f"B{k[1:]}-{i}", "กิ่ง": k, "หัวข้อ": one_line(f["หัวข้อ"]), "ข้อความ": one_line(f["ข้อความ"]), "คำยก": one_line(f["คำยก"]),
                              "ชนิด": f["ชนิด"], "url": one_line(f["url"]), "เหตุ": f"คำยกตรงแล้ว แต่ยังไม่มีเลขในข้อความ: {', '.join(short_)}", "ซ่อมด้วย": "ขยายคำยก",
                              "ท่อนในหน้า": near(f, texts)})
''')
swap('"เขียนประโยค")\n        elif site_name', '"เขียนประโยค")\n            held[-1]["ท่อนในหน้า"] = near(f, texts)\n        elif site_name')
swap('ซึ่งอาจเป็นสื่อข่าว แต่คำยกตรงแล้ว", "เขียนประโยค")\n', 'ซึ่งอาจเป็นสื่อข่าว แต่คำยกตรงแล้ว", "เขียนประโยค")\n            held[-1]["ท่อนในหน้า"] = near(f, texts)\n')
swap('''"json": {"ข่าว": code, "รอซ่อม": fixable}}] if fixable else []''',
     '''"json": {"ข่าว": code, "รอซ่อม": fixable + widen, "นักเจาะตอบ": {k: got[k]["ผล"] for k in ids}}}] if fixable else []''')
# คำยกสั้นอย่างเดียวไม่คุ้มเรียก AI (แล็บ 4: 10 ใน 22 งานมีแค่เหตุนี้): จดไว้ให้เห็น และฝากไปขยายเฉพาะเมื่อมีข้อที่ต้องซ่อมอยู่แล้ว
swap('''problems = notes + [f"{h['รหัส']}: {h['เหตุ']}" for h in held]
doc = {"ข่าว"''', '''notes += [f"{h['รหัส']}: {h['เหตุ']}" for h in widen]
problems = notes + [f"{h['รหัส']}: {h['เหตุ']}" for h in held]
doc = {"ข่าว"''')
swap("def grab(n: int, url: str) -> None:\n    got_page[n] = read(url)\n", '''def real_doc(url: str) -> str:
    """หน้าเปิดอ่าน PDF (…/viewer.html?file=<ไฟล์>) มีแต่กรอบเปล่า ตัวเอกสารอยู่ที่ file= · เฉพาะไฟล์บนเว็บเดียวกัน (โซลาร์ 16 ธ.ค.)"""
    p = urllib.parse.urlsplit(url)
    f = urllib.parse.parse_qs(p.query).get("file", [""])[0] if p.path.lower().endswith("viewer.html") else ""
    u = urllib.parse.urljoin(url, f) if f else url
    return u if urllib.parse.urlsplit(u)[:2] == p[:2] else url


_one, _one_lock = {}, threading.Lock()


def read_once(url: str) -> tuple:
    """เอกสารเดียวกันที่อ้างหลายหน้า (…pdf#page=6 กับ #page=98) โหลดและอ่านครั้งเดียว · TSMC 16 ธ.ค. PDF 178 หน้าถูกอ่านซ้ำพร้อมกันจนเกินเวลา"""
    u = urllib.parse.urldefrag(real_doc(url))[0]
    with _one_lock:
        mine = u not in _one
        if mine:
            _one[u] = [threading.Event(), None]
    if mine:
        try:
            _one[u][1] = read(u)
        finally:
            _one[u][0].set()
    _one[u][0].wait()
    if plain(u) in locked:
        locked.add(plain(url))
    return _one[u][1] or (None, "ดึงไม่ได้", "", [])


def grab(n: int, url: str) -> None:
    got_page[n] = read_once(url)
''')
swap('''        else:
            pass_on(k, i, f, sid, "ตรง")
''', '''        elif stray := stray_name(f["ข้อความ"], f["คำยก"], texts):
            hold(k, i, f, f"ข้อความอ้าง {stray} แต่เอกสารนี้แค่เอ่ยถึงชื่อนั้น อาจเป็นเอกสารของบริษัทอื่น")
        else:
            pass_on(k, i, f, sid, "ตรง")
''')
(N / "53.rules.py").write_text(t, encoding="utf-8")
compile(t, "53", "exec")
# ---- ฉบับแล็บ: เก็บคำตอบดิบทุกครั้ง (รวมครั้งที่ถูกสั่งใหม่) ไว้เทียบกับกติกาเดิม
KEEP = r'''last = int(info.get("attempt") or 1) >= 2
try:  # เฉพาะแล็บ 4: เก็บโฟลเดอร์งานดิบไว้เทียบกติกาเดิม · ห้ามติดไปโรงงานจริง
    import shutil
    raw_ = Path(r"%s") / f"{code}-{info.get('attempt') or 1}"
    if not raw_.exists():
        shutil.copytree(job / "in", raw_ / "in")
        for n_ in ("_form_answer.json", "_form_web.json", "_form_job.json"):
            shutil.copy(job / n_, raw_ / n_)
except OSError as e_:
    print("เก็บงานดิบไม่ได้", e_)
''' % (H / "งานดิบ")
swap('last = int(info.get("attempt") or 1) >= 2\n', KEEP)
(N / "53แล็บ.rules.py").write_text(t, encoding="utf-8")
compile(t, "53แล็บ", "exec")

# ---- 5.3ข
a, b = t.index("# ==== ชิ้นงาน"), t.index("# ==== จบ ชิ้นงาน ====")
cut = lambda x, y: t[t.index(x):t.index(y, t.index(x))]  # noqa: E731
rules = (part("ซ่อมรายข้อ.ส่วนหัว.py.part") + t[a:b] + "# ==== จบ ชิ้นงาน ====\n" + part("ซ่อมรายข้อ.ส่วนท้าย.py.part")
         + cut("_MINUS = ", "def site_name(") + part("ส่วนเลข.py.part") + "\n\n" + part("ซ่อมรายข้อ.ส่วนตรวจ.py.part")
         + cut("cell = lambda s: one_line(s)", "mine_names = [FACT_F") + part("ซ่อมรายข้อ.ส่วนส่ง.py.part"))
(N / "53ข.rules.py").write_text(rules, encoding="utf-8")
compile(rules, "53ข", "exec")
T = {"type": "string"}
obj = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
row = obj({"รหัส": T, "คำยกใหม่": T, "ส่วนที่คำยกไม่ได้บอก": {"type": "array", "items": T}, "ผู้พูดหรือผู้ออกข้อมูล": T, "ชื่อสื่อข่าวในข้อความเดิม": T, "ข้อความใหม่": T})
(N / "53ข.schema.json").write_text(json.dumps(obj({"port": {"type": "string", "enum": ["ผลกิ่ง"]}, "record": obj({"แถว": {"type": "array", "items": row}})}), ensure_ascii=False, indent=1), encoding="utf-8")
print("เขียนแล้ว", {p.name: len(p.read_text(encoding="utf-8").splitlines()) for p in N.iterdir() if p.is_file()})
