"""เทสต์ขั้น 2 แบบไม่เรียก AI (6 ธ.ค. 2569): 4.1ข News Value → 2.0ก คิดผู้อ่าน → 2.0ข ด่านขนาด → 2.0ค หัวหน้าประเมิน (8 ธ.ค.) → 2.1 → 2.2

ขาเข้าทำด้วยกติกาตัวจริงทุกกล่อง (คำตอบปลอมผ่าน schema_errors ของเครื่องรับงานก่อน) · ชิ้นงานส่งต่อแบบเครื่องรับงานจริง:
โฟลเดอร์บนสุดหนึ่งโฟลเดอร์ = หนึ่งชิ้น · กล่องถัดไปได้ไฟล์ใต้โฟลเดอร์นั้น + ค่าติดชิ้น _data-1.json (worker._form_write / _prepare)
รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า2_ด่านขนาด_6ธค/ทดสอบ/ทดสอบ_เฝ้า2.py"
"""
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE.parent / "ใหม่"
WORK = HERE.parents[1]
sys.path.insert(0, str(WORK / "v2" / "A_คัดข่าว" / "ทดสอบ"))
sys.path.insert(0, str(WORK / "เฝ้า1_ด่านประตู_6ธค" / "ทดสอบ"))
sys.path.insert(0, str(WORK.parent / "server"))
from ทดสอบ_2โต๊ะ import Job  # noqa: E402
import ทดสอบ_ด่านประตู as nv  # noqa: E402  ชิ้นงานของกล่อง News Value ตัวจริง
from anvil.worker import schema_errors  # noqa: E402

BOX_A = NEW / "2.0ก คิดผู้อ่าน"
BOX_B = NEW / "2.0ข ด่านขนาด"
BOX_C = NEW / "2.0ค หัวหน้าประเมิน"
BOX_21 = NEW / "2.1 บก.กลุ่มผู้อ่าน"
BOX_22 = NEW / "2.2 บก.ตั้งประเด็น"
SCH = {k: json.loads(next(b.glob("*.schema.json")).read_text(encoding="utf-8")) for k, b in
       (("a", BOX_A), ("b", BOX_B), ("c", BOX_C), ("21", BOX_21), ("22", BOX_22))}
RULES = {k: next(b.glob("*.rules.py")) for k, b in (("a", BOX_A), ("b", BOX_B), ("c", BOX_C), ("21", BOX_21), ("22", BOX_22))}
PORTS = {"a": ["กลุ่มผู้อ่าน", "จอด", "พักงาน"], "b": ["ผ่าน", "จอด", "พักงาน"], "c": ["ไปเจาะ", "เขียนสั้น", "หัวหน้าพัก", "พักงาน"],
         "21": ["ข้อเสนอพร้อมคำถามผู้อ่าน", "พักงาน"], "22": ["ใบงาน", "พักงาน"]}
REG = (WORK / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
FAKE = json.loads((WORK / "v2" / "B_ตั้งประเด็น" / "ทดสอบ" / "คำตอบปลอม.json").read_text(encoding="utf-8"))["12860210"]
MONEY22 = "กติกาธุรกิจสินเชื่อรายย่อย"  # อยู่ในคำถามหลักของคำตอบปลอม 2.2


def fake22(**kw) -> dict:
    """คำตอบปลอมของ 2.2 + 3 ช่องของรอบแก้ 2 (ขอบเขตข่าว · ตัวเลขเงินของผู้อ่าน · ตัวเลขนี้รู้ได้เมื่อไร) · kw = แก้ช่องใน record"""
    a = json.loads(json.dumps(FAKE["2.2"], ensure_ascii=False))
    a["record"] = {"ขอบเขตข่าว": "ไม่ใช่เรื่องบริษัท", "ตัวเลขเงินของผู้อ่าน": MONEY22,
                   "ตัวเลขนี้รู้ได้เมื่อไร": "ประกาศกติกาแล้ว คำนวณได้วันนี้", **a["record"], **kw}
    return a


Q_DEBT = "การแก้ปัญหาหนี้ครัวเรือน โดยเฉพาะสินเชื่อส่วนบุคคล"  # อยู่ในข่าว 12860210 (ใช้ในเทสต์ News Value ด้วย)


def chief(owner="ผู้อ่านหลักโดยตรง", where="อยู่ในข่าวนี้แล้ว", wait="ไม่มีอะไรต้องรอ", date="", can=(True, True, True), quote=None,
          fig="ไม่มี", stock=False) -> dict:
    """คำตอบปลอมของ 2.0ค หัวหน้าประเมิน · คำยกใช้ Q_DEBT ที่อยู่ในข่าว 12860210 · fig/stock = 2 ช่องของรุ่น 3"""
    q = Q_DEBT if quote is None else quote
    return {"record": {"นักสืบ": {"ตัวเลขจากด่านขนาด": fig, "หุ้นตัวเดียวที่ผู้อ่านถือ": stock, "ชื่อหุ้น": "KTB" if stock else "",
                                  "ตัวเลขเงิน": "ค่างวดต่อเดือน", "เป็นเงินของ": owner, "อยู่ที่": where, "ยกคำ": q},
                       "คนดูนาฬิกา": {"รอ": wait, "วันที่": date, "ยกคำ": q if date else ""},
                       "นักเขียน": {k: {"ตอบได้": c, "ยกคำ": q if c else ""} for k, c in zip(("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย"), can)}},
            "port": "ไปเจาะ"}


def piece(job: Job, res: dict) -> dict[str, bytes]:
    """ผลของกล่องแบบฟอร์ม → ชิ้นที่กล่องถัดไปได้ (worker._form_write + _collect + _prepare)"""
    made, tops = {}, set()
    for it in res["files"]:
        top, _, name = it["name"].partition("/")
        assert name, f"ไฟล์ต้องอยู่ในโฟลเดอร์ชิ้นงาน: {it['name']}"
        tops.add(top)
        assert name not in made, name
        if "json" in it:
            made[name] = (json.dumps(it["json"], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        elif "text" in it:
            made[name] = it["text"].encode("utf-8")
        else:
            assert it["from"] in job.inputs, it["from"]
            made[name] = (job.dir / it["from"]).read_bytes()
    assert len(tops) == 1, tops
    side = "_data-1b.json" if "_data-1.json" in made else "_data-1.json"
    made[side] = json.dumps({"folder": tops.pop(), "values": res.get("values") or {}}, ensure_ascii=False).encode("utf-8")
    return made


def group(**kw) -> dict:
    g = {"กลุ่มคน": "คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", "เลขบทบาท": 0, "เส้น": "หนี้", "ทิศ": "ได้",
         "ทาง": "ธปท. แก้หนี้ครัวเรือน → เงื่อนไขสินเชื่อส่วนบุคคล → ค่างวด", "ทอด": 1, "ยกคำ": Q_DEBT, "ตัวเลขที่วัดได้": "ค่างวดต่อเดือน"}
    g.update(kw)
    return g


def size_ans(code="G1", **kw) -> dict:
    """ช่องที่มี ำ (เช่น ยกคำ) ส่งแบบ **{"ยกคำ": …} · ส่งเป็น ยกคำ=… Python แปลงรูปชื่อ (NFKC) แล้วค่าไม่เข้า"""
    a = {"รหัส": code, "มีอะไรขยับ": True, "ราคาตลาดการเงิน": False, "ถึงใคร": "คนไทยทั่วไปจำนวนมาก", "ยกคำ": "", "เปอร์เซ็นต์": None,
         "ค่าก่อน": 100, "ค่าหลัง": 90, "ขยับเท่าไร": None, "ขึ้นหรือลง": "ลง",
         "ช่วงเวลา": "ไม่บอก", "เกิดแล้ว": False, "ตัดสินใจทำแล้ว": True, "ใหม่": "เกิดหรือประกาศในช่วงที่ข่าวรายงาน"}
    a.update(kw)
    return a


def v4(answer: dict) -> dict:
    """คำตอบแบบเดิม (แถวต่อกลุ่ม) → แบบรุ่น 4 (ตัวเลขคัดครั้งเดียว + กลุ่มเลือกรหัส) · แถวละตัวเลข 1 ข้อ · มีอะไรขยับ false = กลุ่มไม่เลือกข้อไหน"""
    rec = answer["record"]
    if "ตัวเลข" in rec:
        return answer
    keys = SCH["b"]["properties"]["record"]["properties"]["ตัวเลข"]["items"]["required"]
    figs, groups = [], {}
    for r in rec["กลุ่ม"]:
        picks = groups.setdefault(r["รหัส"], [])
        if r.get("มีอะไรขยับ") is False:
            continue
        n = f"N{len(figs) + 1}"
        figs.append({**{k: r.get(k) for k in keys}, "รหัส": n, "สิ่งที่ขยับ": "ตัวเลขทดสอบ"})
        picks.append(n)
    return {"record": {"ตัวเลข": figs, "กลุ่ม": [{"รหัส": k, "ใช้ตัวเลข": v} for k, v in groups.items()]}, "port": answer["port"]}


class T(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def job(self, k: str, files: dict, notes=None) -> Job:
        j = Job(RULES[k], PORTS[k], files, notes or {})
        self.jobs.append(j)
        return j

    def run_box(self, k: str, files: dict, answer: dict, notes=None) -> tuple[Job, dict, dict]:
        answer = v4(answer) if k == "b" else answer
        self.assertEqual(schema_errors(answer, SCH[k]), [], answer)
        j = self.job(k, files, notes)
        before = j.run("before")
        self.assertNotIn("error", before, before)
        return j, before, j.run("after", answer)

    def from_41(self, queue=None, moves=None, keep=()) -> dict[str, bytes]:
        """ชิ้นงานคิวก จากกล่อง 4.1ข News Value ตัวจริง
        รอบแก้ 1: queue / moves / keep = แก้คำตัดสินใน _คัดข่าว ทีหลัง (แบบที่ 4.1ข รุ่น 2.7 เขียน) ให้ได้ข่าวแต่ละชนิด
        moves = [(ชนิด, ยกคำ, ไม่นับเพราะ)] · keep = ชนิดที่เก็บที่เป็นเรื่องหลัก"""
        j = Job(nv.RULES, nv.PORTS, nv.files(), {"ลำดับเทรนด์": (nv.TREND_NONE, False)})
        self.jobs.append(j)
        b = j.run("before")
        r = j.run("after", nv.resolve(nv.ans(โดดเด่น=True, ความสนใจของคน=True), nv.pieces_of(b["prompt"])))  # 4.1ข รุ่น 2.9: เลขท่อน
        self.assertEqual(r["port"], "คิวก", r)
        made = piece(j, r)
        if queue is None and moves is None and not keep:
            return made
        name = next(n for n in made if n.startswith("_คัดข่าว-"))
        doc = json.loads(made[name])
        imp = doc["News Value"]["ผลกระทบ"]
        if queue is not None:
            doc["บัตรคิว"] = queue
        if moves is not None:
            imp["การขยับ"] = [{**imp["การขยับ"][0], "ชนิด": c, "ยกคำ": q, "ไม่นับเพราะ": why} for c, q, why in moves]
        for k in keep:
            imp["ชนิดที่เก็บ"][k] = {"มี": True, "ยกคำ": nv.Q_SPEAKER, "เป็นเรื่องหลักของข่าว": True}
        made[name] = json.dumps(doc, ensure_ascii=False).encode("utf-8")
        return made

    def moved(self, j: Job, r: dict) -> str:
        """รอบแก้ 1: 2.0ข ส่งทางผ่านเสมอ · "ขยับ" = มีกลุ่มที่ตัวเลขขยับผ่านเส้น · "ไม่ขยับ" = ไม่มี (ทุกทางติด ขยับแล้ว false)"""
        self.assertEqual(r["port"], "ผ่าน", r)
        made = piece(j, r)
        rd = json.loads(next(v for k, v in made.items() if k.startswith("_ผู้อ่าน-")))
        flags = {g["ขยับแล้ว"] for g in rd["ทางเงิน"]}
        self.assertEqual(len(flags), 1, rd)
        return "ขยับ" if flags.pop() else "ไม่ขยับ"

    def to_b(self, groups=None, p41=None) -> tuple[dict, str]:
        p41 = p41 or self.from_41()
        code = next(n for n in p41 if n.startswith("_คัดข่าว-"))[len("_คัดข่าว-"):-5]
        _, _, r = self.run_box("a", p41, {"record": {"กลุ่ม": groups if groups is not None else [group()]}, "port": "กลุ่มผู้อ่าน"},
                               {"ทะเบียนผู้อ่าน": (REG, False)})
        self.assertEqual(r["port"], "กลุ่มผู้อ่าน", r)
        return piece(self.jobs[-1], r), code

    # ---- 2.0ก ----------------------------------------------------------------------------------------------------
    def test_a_lists_the_registry_and_keeps_every_file(self):
        p41 = self.from_41()
        j, before, r = self.run_box("a", p41, {"record": {"กลุ่ม": [group(), group(กลุ่มคน="นักลงทุน"),
                                                                     group(**{"กลุ่มคน": "ผู้ใช้ BNPL", "ยกคำ": "ประโยคที่ไม่มีในข่าว"})]},
                                               "port": "กลุ่มผู้อ่าน"}, {"ทะเบียนผู้อ่าน": (REG, False)})
        self.assertIn("2 · คนผ่อนบ้าน · หนี้ · ดอกเบี้ย นโยบาย", before["prompt"])
        self.assertEqual(r["port"], "กลุ่มผู้อ่าน", r)
        made = piece(j, r)
        code = next(n for n in made if n.startswith("_กลุ่มผู้อ่าน-"))
        doc = json.loads(made[code])
        self.assertEqual([g["โปรแกรม"] for g in doc["กลุ่ม"]], ["ผ่าน", "ตก: กลุ่มกว้างลอยๆ", "ตก: คำยกไม่อยู่ในข่าว"])
        for name, b in p41.items():
            if not name.startswith("_data"):
                self.assertEqual(made[name], b, name)  # ไฟล์ของเฝ้า 1 ไปต่อตรงทุกไบต์
        self.assertEqual(json.loads(made["_data-1.json"])["values"], json.loads(p41["_data-1.json"])["values"])  # values ไม่หาย

    def test_a_no_group_parks(self):
        p41 = self.from_41()
        _, _, r = self.run_box("a", p41, {"record": {"กลุ่ม": []}, "port": "กลุ่มผู้อ่าน"}, {"ทะเบียนผู้อ่าน": (REG, False)})
        self.assertEqual(r["port"], "จอด", r)

    def test_a_needs_the_registry_note(self):
        j = self.job("a", self.from_41())
        r = j.run("before")
        self.assertIs(r.get("retry"), False, r)
        self.assertIn("ทะเบียนผู้อ่าน", r["error"])

    def test_a_outlet_name_is_retried(self):
        p41 = self.from_41()
        _, _, r = self.run_box("a", p41, {"record": {"กลุ่ม": [group(ทาง="ข่าวจากอินโฟเควสท์ → ค่างวด")]}, "port": "กลุ่มผู้อ่าน"},
                               {"ทะเบียนผู้อ่าน": (REG, False)})
        self.assertIs(r.get("retry"), True, r)

    # ---- 2.0ก รอบแก้ 1: อ่านคำตัดสินของเฝ้า 1 ------------------------------------------------------------------------
    MK = "ราคาตลาดที่ขึ้นลงทุกวัน"
    RULE = "ราคา ภาษี ค่าธรรมเนียม หรือกฎที่มีคนตั้ง"

    def a_before(self, p41: dict) -> tuple[Job, dict]:
        j = self.job("a", p41, {"ทะเบียนผู้อ่าน": (REG, False)})
        return j, j.run("before")

    def test_a_fix1_parks_without_ai(self):
        """คิวรอ · ราคาตลาดล้วนที่ไม่ใช่ทอง · ทอง+น้ำมัน = จอดตั้งแต่ before ไม่ถาม AI · ไฟล์เฝ้า 1 ไปต่อครบ + ใบจอด"""
        cases = {"คิวรอ": self.from_41(queue="คิวรอ"),
                 "ดัชนี": self.from_41(moves=[(self.MK, "ดัชนีนิกเกอิปิดร่วง 2.70%", "")]),
                 "ทอง+น้ำมัน": self.from_41(moves=[(self.MK, "ราคาทองสปอตลบ 98 ดอลลาร์", ""), (self.MK, "น้ำมันดิบ WTI ร่วง 3%", "")]),
                 "ตัวประกอบไม่นับ": self.from_41(moves=[(self.MK, "ดาวโจนส์ปิดลบ", ""), (self.RULE, "ภาษีใหม่", "เป็นตัวเลขประกอบ")])}
        for why, p41 in cases.items():
            j, b = self.a_before(p41)
            self.assertNotIn("prompt", b, why)
            res = b["result"]
            self.assertEqual(res["port"], "จอด", why)
            made = piece(j, res)
            code = next(n for n in made if n.startswith("_คัดข่าว-"))[len("_คัดข่าว-"):-5]
            self.assertIn(f"ใบจอดเฝ้า2-{code}.md", made, why)
            for name, raw in p41.items():
                if not name.startswith("_data"):
                    self.assertEqual(made[name], raw, (why, name))

    def test_a_fix1_goes_to_ai(self):
        """ทองล้วน · ตลาด+ชนิดอื่น · ชนิดที่เก็บ+ตลาด · คิวข ปกติ = ถาม AI เหมือนเดิม"""
        for why, p41 in {"ทอง": self.from_41(moves=[(self.MK, "ราคาขายปลีกทองคำ (96.5%) ขึ้นบาทละ 2,100", "")]),
                         "COMEX": self.from_41(moves=[(self.MK, "สัญญา gold ตลาด COMEX ปิดพุ่ง", "")]),
                         "ตลาด+กฎ": self.from_41(moves=[(self.MK, "ดัชนีร่วง 3%", ""), (self.RULE, "ภาษีใหม่", "")]),
                         "เก็บ+ตลาด": self.from_41(moves=[(self.MK, "หุ้น Nvidia ร่วง 7.8%", "")], keep=["บริษัทเทคระดับโลก"]),
                         "คิวข": self.from_41(queue="คิวข")}.items():
            _, b = self.a_before(p41)
            self.assertIn("prompt", b, why)

    def test_a_fix1_keep_kind_gets_a_reader_by_kind(self):
        """ชนิดที่นโยบายสั่งเก็บ แต่ AI ไม่เจอกลุ่ม = ผู้อ่านตามชนิดข่าว ไปต่อ · ชนิดอื่นไม่มีกลุ่ม ยังจอด (test_a_no_group_parks)"""
        p41 = self.from_41(moves=[], keep=["กฎหรือบทลงโทษตลาดหุ้นไทย"])
        j, _, r = self.run_box("a", p41, {"record": {"กลุ่ม": [group(กลุ่มคน="นักลงทุน")]}, "port": "กลุ่มผู้อ่าน"},
                               {"ทะเบียนผู้อ่าน": (REG, False)})
        self.assertEqual(r["port"], "กลุ่มผู้อ่าน", r)
        doc = json.loads(next(v for k, v in piece(j, r).items() if k.startswith("_กลุ่มผู้อ่าน-")))
        self.assertEqual([g["โปรแกรม"] for g in doc["กลุ่ม"]], ["ตก: กลุ่มกว้างลอยๆ", "ผ่าน"])
        self.assertEqual(doc["กลุ่ม"][1]["กลุ่มคน"], "นักลงทุนรายย่อยที่ซื้อขายหุ้นในตลาดหุ้นไทย")
        self.assertIn("นโยบาย", doc["กลุ่ม"][1]["ที่มา"])
        # ไปต่อ 2.0ข: AI ไม่เลือกตัวเลขไหน = ผ่านแบบไม่ขยับ · ผู้อ่านหลัก = กลุ่มตามชนิดข่าว · 2.1 บอก AI ตามจริง
        pa = piece(j, r)
        jb, _, rb = self.run_box("b", pa, {"record": {"ตัวเลข": [], "กลุ่ม": [{"รหัส": "G2", "ใช้ตัวเลข": []}]}, "port": "ผ่าน"})
        self.assertEqual(self.moved(jb, rb), "ไม่ขยับ")
        pb = piece(jb, rb)
        code = doc["ข่าว"]
        self.assertEqual(json.loads(pb[f"_ผู้อ่าน-{code}.json"])["ผู้อ่านเป้าหมาย"], "นักลงทุนรายย่อยที่ซื้อขายหุ้นในตลาดหุ้นไทย")
        _, before, _ = self.run_box("21", pb, FAKE["2.1"])
        self.assertIn("ข่าวยังไม่บอกตัวเลขที่ขยับ", before["prompt"])

    def test_a_fix1_wrong_verdict_stops(self):
        """ช่องคำตัดสินผิด = หยุดก่อนเรียก AI ห้ามเดา · ชนิดที่เก็บที่กล่องไม่รู้จัก = หยุด"""
        for why, p41 in {"บัตรคิว": self.from_41(queue="คิวค"), "ชนิดใหม่": self.from_41(keep=["ข่าวคริปโต"])}.items():
            _, b = self.a_before(p41)
            self.assertIs(b.get("retry"), False, (why, b))

    # ---- 2.0ข ----------------------------------------------------------------------------------------------------
    def test_b_asks_only_groups_that_passed_and_writes_the_reader(self):
        pa, code = self.to_b([group(), group(กลุ่มคน="นักลงทุน"), group(กลุ่มคน="คนผ่อนบ้านกับธนาคารรัฐ", เลขบทบาท=2)])
        j, before, r = self.run_box("b", pa, {"record": {"กลุ่ม": [size_ans("G1"), size_ans("G3")]}, "port": "ผ่าน"})
        self.assertIn("- G1 · คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", before["prompt"])
        self.assertNotIn("G2", before["prompt"])
        self.assertEqual(r["port"], "ผ่าน", r)
        made = piece(j, r)
        rd = json.loads(made[f"_ผู้อ่าน-{code}.json"])
        self.assertEqual(rd["ผู้อ่านเป้าหมาย"], "คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร")
        self.assertEqual([g["รหัส"] for g in rd["ทางเงิน"]], ["G1", "G3"])
        self.assertEqual([g["รหัส"] for g in rd["ไม่ผ่าน"]], ["G2"])
        self.assertIn(f"ใบด่านขนาด-{code}.md", made)

    def test_b_small_or_unborn_moves_go_on_unmoved(self):
        cases = [size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=0.6, เกิดแล้ว=True),
                 size_ans(**{"เกิดแล้ว": False, "ตัดสินใจทำแล้ว": False}),
                 size_ans(ใหม่="เรื่องเก่าที่ข่าวเล่าซ้ำ"), size_ans(มีอะไรขยับ=False),
                 size_ans(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=None),  # ไม่บอก %
                 size_ans(**{"ยกคำ": "ตัวเลขที่ไม่มีในข่าว 99%"})]
        pa, code = self.to_b()
        for a in cases:
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(self.moved(j, r), "ไม่ขยับ", (a, r))  # รอบแก้ 1: ไม่จอด ไปต่อพร้อมป้าย
            rd = json.loads(piece(j, r)[f"_ผู้อ่าน-{code}.json"])
            self.assertEqual(rd["ผู้อ่านเป้าหมาย"], "คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร")
            self.assertEqual(rd["ไม่ผ่าน"][0]["ตกที่"], "2.0ข ด่านขนาด")

    def test_b_big_market_move_and_before_after_pass(self):
        pa, _ = self.to_b()
        for a in (size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=-5.1, เกิดแล้ว=True),
                  size_ans(ราคาตลาดการเงิน=True, ค่าก่อน=100, ค่าหลัง=103, เกิดแล้ว=True)):
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(self.moved(j, r), "ขยับ", (a, r))

    def test_b_actual_and_forecast_rows_program_picks(self):
        """กลุ่มเดียวตอบ 2 แถว (ตัวเลขคาด + ตัวเลขที่เกิดแล้ว) · โปรแกรมเลือกแถวที่ผ่าน ไม่ว่าแถวไหนมาก่อน"""
        pa, code = self.to_b()
        fc = size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=9.0, **{"เกิดแล้ว": False, "ตัดสินใจทำแล้ว": False})
        real = size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=3.0, เกิดแล้ว=True)
        for rows in ([fc, real], [real, fc]):
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": rows}, "port": "ผ่าน"})
            self.assertEqual(r["port"], "ผ่าน", (rows, r))
            rd = json.loads(piece(j, r)[f"_ผู้อ่าน-{code}.json"])
            self.assertEqual(rd["ทางเงิน"][0]["ขนาด %"], 3.0)
            self.assertEqual(rd["ทางเงิน"][0]["สถานะ"], "เกิดแล้ว")
        j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [fc]}, "port": "ผ่าน"})
        self.assertEqual(self.moved(j, r), "ไม่ขยับ", r)

    def test_b_decided_but_unsized_parks(self):
        """ตัดสินใจทำแล้วแต่ยังไม่เกิด ต้องบอกขนาด · มีตัวเลขก่อน-หลัง = ผ่าน · ไม่มี = จอด · เกิดแล้วไม่ต้องมีตัวเลข (ราคาที่มีคนตั้ง)"""
        pa, _ = self.to_b()
        no_size = {"ค่าก่อน": None, "ค่าหลัง": None}
        for a, port in ((size_ans(**no_size), "จอด"), (size_ans(ค่าก่อน=50000, ค่าหลัง=75000), "ผ่าน"),
                        (size_ans(เกิดแล้ว=True, **no_size), "ผ่าน")):
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(self.moved(j, r), {"ผ่าน": "ขยับ", "จอด": "ไม่ขยับ"}[port], (a, r))

    def test_b_v3_reach_unchanged_and_quote_percent(self):
        """รุ่น 3: ไม่ถึงคนไทย = จอด · คงไว้เท่าเดิม = จอด · ช่อง % ว่าง โปรแกรมไม่เดาจากคำยก = จอด"""
        pa, _ = self.to_b()
        small = "คู่สัญญา พนักงาน หรือคนกลุ่มเล็กของบริษัทเดียว"
        for a, port in ((size_ans(ถึงใคร=small), "จอด"), (size_ans(ขึ้นหรือลง="เท่าเดิม"), "จอด"),
                        (size_ans(ค่าก่อน=2.0, ค่าหลัง=2.0), "จอด"),
                        (size_ans(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=None,
                                  **{"ยกคำ": "เพดานดอกเบี้ย 25% ต่อปี"}), "จอด")):  # 7 ธ.ค.: ไม่เดา % จากคำยกแล้ว
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(self.moved(j, r), {"ผ่าน": "ขยับ", "จอด": "ไม่ขยับ"}[port], (a, r))

    def test_b_change_amount_with_new_price(self):
        """แล็บขั้น 3 ข่าวทอง: ขึ้นบาทละ 2,100 + ราคาใหม่ 60,750 = 3.6% ผ่าน · ลงบาทละ 500 = 0.8% จอด"""
        pa, code = self.to_b()
        gold = dict(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=60750)
        for a, port in ((size_ans(**gold, ขยับเท่าไร=2100, ขึ้นหรือลง="ขึ้น"), "ผ่าน"),
                        (size_ans(**gold, ขยับเท่าไร=500, ขึ้นหรือลง="ลง"), "จอด")):
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(self.moved(j, r), {"ผ่าน": "ขยับ", "จอด": "ไม่ขยับ"}[port], (a, r))
            if port == "ผ่าน":
                self.assertEqual(json.loads(piece(j, r)[f"_ผู้อ่าน-{code}.json"])["ทางเงิน"][0]["ขนาด %"], 3.58)

    def test_b_v4_one_figure_shared_by_groups(self):
        """รุ่น 4: ตัวเลขข้อเดียว (ทองขึ้นบาทละ 2,100) สองกลุ่มเลือกรหัสเดียวกัน = ได้ขนาดเท่ากัน ผ่านทั้งคู่
        · กลุ่มที่เลือกรายการว่าง = ไม่มีอะไรขยับ · รหัสที่ไม่มีในรายการ = ไม่ใช้ (ไม่ตีกลับ) แต่บอกในใบด่านขนาด"""
        pa, code = self.to_b([group(), group(กลุ่มคน="คนออมทองคำแท่ง", เลขบทบาท=2), group(กลุ่มคน="คนผ่อนบ้านกับธนาคารรัฐ", เลขบทบาท=3)])
        fig = {k: v for k, v in size_ans(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=60750, ขยับเท่าไร=2100,
                                         ขึ้นหรือลง="ขึ้น").items() if k not in ("มีอะไรขยับ",)}
        fig.update({"รหัส": "N1", "สิ่งที่ขยับ": "ราคาทองคำแท่งขายออก"})
        ans = {"record": {"ตัวเลข": [fig], "กลุ่ม": [{"รหัส": "G1", "ใช้ตัวเลข": ["N1"]}, {"รหัส": "G2", "ใช้ตัวเลข": ["N1", "N9"]},
                                                     {"รหัส": "G3", "ใช้ตัวเลข": []}]}, "port": "ผ่าน"}
        j, _, r = self.run_box("b", pa, ans)
        self.assertEqual(r["port"], "ผ่าน", r)
        made = piece(j, r)
        rd = json.loads(made[f"_ผู้อ่าน-{code}.json"])
        self.assertEqual([(g["รหัส"], g["ขนาด %"]) for g in rd["ทางเงิน"]], [("G1", 3.58), ("G2", 3.58)])
        self.assertEqual(rd["ไม่ผ่าน"][0]["รหัส"], "G3")
        self.assertIn("มีอะไรขยับ", rd["ไม่ผ่าน"][0]["เหตุผล"])
        sheet = made[f"ใบด่านขนาด-{code}.md"].decode("utf-8")
        self.assertIn("N1 ราคาทองคำแท่งขายออก", sheet)
        self.assertIn("N9", sheet)

    def test_b_missing_code_is_retried(self):
        pa, _ = self.to_b([group(), group(กลุ่มคน="คนผ่อนบ้าน", เลขบทบาท=2)])
        _, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [size_ans("G1")]}, "port": "ผ่าน"})
        self.assertIs(r.get("retry"), True, r)
        self.assertIn("G2", r["error"])

    # ---- 2.1 · 2.2 อ่านผู้อ่านจาก _ผู้อ่าน ------------------------------------------------------------------------------
    def chain_to_21(self):
        pa, code = self.to_b([group(), group(กลุ่มคน="คนผ่อนบ้านกับธนาคารรัฐ", เลขบทบาท=2)])
        j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [size_ans("G1"), size_ans("G2")]}, "port": "ผ่าน"})
        return piece(j, r), code

    # ---- 2.0ค หัวหน้าประเมิน (8 ธ.ค.) ------------------------------------------------------------------------------
    def to_c(self, keep=(), fig_quote="") -> tuple[dict, str]:
        """ชิ้นงานจาก 2.0ข ที่กล่อง 2.0ค ได้ · keep = ชนิดที่เก็บที่เป็นเรื่องหลัก (แก้ใน _คัดข่าว ของเฝ้า 1)
        fig_quote = คำยกของตัวเลขที่ขยับ (ว่าง = ด่านขนาดไม่ส่งตัวเลขให้หัวหน้า · รายการ M ว่าง)"""
        p41 = self.from_41(keep=keep) if keep else None
        pa, code = self.to_b([group(), group(กลุ่มคน="คนผ่อนบ้านกับธนาคารรัฐ", เลขบทบาท=2)], p41)
        j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [size_ans("G1", **{"ยกคำ": fig_quote}), size_ans("G2", **{"ยกคำ": fig_quote})]},
                                         "port": "ผ่าน"})
        return piece(j, r), code

    def chief_says(self, answer: dict, keep=(), fig_quote="") -> tuple[str, dict, dict, str]:
        pb, code = self.to_c(keep, fig_quote)
        j, before, r = self.run_box("c", pb, answer)
        self.assertIn("ผู้อ่านหลักของข่าวนี้: คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", before["prompt"])
        self.assertNotIn("error", r, r)
        made = piece(j, r)
        for k, v in pb.items():  # ไฟล์ขาเข้าส่งต่อตรงทุกไบต์ (ค่าติดชิ้นเครื่องเขียนใหม่)
            if not k.startswith("_data-"):
                self.assertEqual(made[k], v, k)
        return r["port"], made, json.loads(made[f"_หัวหน้า-{code}.json"]), code

    def test_c_reader_money_found_goes_to_dig_and_21_reads_it(self):
        for where in ("อยู่ในข่าวนี้แล้ว", "เป็นราคาที่ซื้อขายในตลาด ดูได้วันนี้", "อยู่ในเอกสารที่ข่าวเอ่ยถึง ซึ่งเผยแพร่แล้ว"):
            port, made, doc, code = self.chief_says(chief(where=where))
            self.assertEqual(port, "ไปเจาะ", where)
            self.assertIn("ค่างวดต่อเดือน", doc["เหตุผล"])
        j21, _, r = self.run_box("21", made, FAKE["2.1"])
        self.assertEqual(r["port"], "ข้อเสนอพร้อมคำถามผู้อ่าน", r)

    def test_c_company_money_or_none_parks_with_the_date(self):
        for owner, where in (("บริษัท หน่วยงาน หรือประเทศในข่าว ไม่ใช่ผู้อ่านหลัก", "อยู่ในข่าวนี้แล้ว"),
                             ("ไม่มีตัวเลขแบบนี้", "ยังไม่มีที่ไหน เพราะเงื่อนไขหรือตัวเลขยังไม่ประกาศ"),
                             ("ผู้อ่านหลักโดยตรง", "ยังไม่มีที่ไหน เพราะเงื่อนไขหรือตัวเลขยังไม่ประกาศ")):
            port, made, doc, code = self.chief_says(chief(owner, where, "ข่าวบอกวันที่จะประกาศหรือมีผล", "15 มี.ค. 2570"))
            self.assertEqual(port, "หัวหน้าพัก", owner)
            self.assertEqual(doc["วันที่รอ"], "15 มี.ค. 2570")
            self.assertIn("ข่าวบอกวันที่จะรู้ผล: 15 มี.ค. 2570", made[f"ใบหัวหน้า-{code}.md"].decode("utf-8"))

    def test_c_keep_kind_never_waits(self):
        none = ("ไม่มีตัวเลขแบบนี้", "ยังไม่มีที่ไหน เพราะเงื่อนไขหรือตัวเลขยังไม่ประกาศ", "ข่าวบอกวันที่จะประกาศหรือมีผล", "15 มี.ค. 2570")
        port, _, doc, _ = self.chief_says(chief(*none, can=(True, False, True)), keep=("บริษัทเทคระดับโลก",))
        self.assertEqual((port, doc["ชนิดที่เก็บ"], doc["ตอบได้เอง"]), ("เขียนสั้น", ["บริษัทเทคระดับโลก"], 2))
        port, _, _, _ = self.chief_says(chief(*none, can=(True, False, False)), keep=("บริษัทเทคระดับโลก",))
        self.assertEqual(port, "ไปเจาะ")

    def test_c_quote_not_in_news_is_retried(self):
        pb, _ = self.to_c()
        _, _, r = self.run_box("c", pb, chief(quote="ประโยคที่ไม่มีในข่าว"))
        self.assertIs(r.get("retry"), True, r)
        self.assertIn("นักสืบ.ยกคำ", r["error"])
        self.assertIn("นักเขียน.ทำไม.ยกคำ", r["error"])

    def test_c_moved_figure_or_single_stock_goes_to_dig(self):
        """รุ่น 3: ตัวเลขที่ด่านขนาดนับว่าขยับ (M) หรือหุ้นตัวเดียวที่ผู้อ่านถือ = เจอเงินของผู้อ่าน แม้นักสืบตอบว่าเป็นเงินของบริษัท"""
        company = ("บริษัท หน่วยงาน หรือประเทศในข่าว ไม่ใช่ผู้อ่านหลัก", "ยังไม่มีที่ไหน เพราะเงื่อนไขหรือตัวเลขยังไม่ประกาศ")
        pb, _ = self.to_c(fig_quote=Q_DEBT)
        _, before, _ = self.run_box("c", pb, chief(*company))
        self.assertIn(f"- M1 · {' '.join(Q_DEBT.split())} (ขยับ", before["prompt"])
        self.assertNotIn("M2", before["prompt"])  # 2 กลุ่มยกคำเดียวกัน = ข้อเดียว
        port, made, doc, code = self.chief_says(chief(*company, fig="M1"), fig_quote=Q_DEBT)
        self.assertEqual(port, "ไปเจาะ")
        self.assertIn("ตัวเลขที่ด่านขนาดนับว่าขยับ M1", doc["เหตุผล"])
        self.assertIn("ตัวเลขจากด่านขนาด): M1", made[f"ใบหัวหน้า-{code}.md"].decode("utf-8"))
        port, _, doc, _ = self.chief_says(chief(*company, stock=True))
        self.assertEqual(port, "ไปเจาะ")
        self.assertIn("หุ้นตัวเดียวที่ผู้อ่านถือ: KTB", doc["เหตุผล"])
        port, _, _, _ = self.chief_says(chief(*company), fig_quote=Q_DEBT)
        self.assertEqual(port, "หัวหน้าพัก")

    def test_c_figure_id_not_in_list_is_retried(self):
        pb, _ = self.to_c()  # รายการ M ว่าง
        _, before, r = self.run_box("c", pb, chief(fig="M1"))
        self.assertIn("(ว่าง · ด่านขนาดไม่พบตัวเลขที่ขยับ)", before["prompt"])
        self.assertIs(r.get("retry"), True, r)
        self.assertIn("ตัวเลขจากด่านขนาด", r["error"])

    def test_c_needs_the_reader_file(self):
        pa, _ = self.to_b()  # ตรงจาก 2.0ก ไม่ผ่านด่านขนาด
        r = self.job("c", pa).run("before")
        self.assertIs(r.get("retry"), False, r)
        self.assertIn("_ผู้อ่าน-", r["error"])

    def test_input_block_same_in_a_b_c(self):
        def block(k):
            t = RULES[k].read_text(encoding="utf-8").replace("\r\n", "\n")
            return t[t.index("# ==== ขาเข้าเฝ้า 2"):t.index("# ==== จบบล็อกขาเข้า")]
        self.assertEqual(block("a"), block("b"))
        self.assertEqual(block("a"), block("c"))

    def test_21_and_22_read_the_reader_from_the_size_gate(self):
        pb, code = self.chain_to_21()
        j21, before, r = self.run_box("21", pb, FAKE["2.1"])
        self.assertIn("ผู้อ่านหลักของข่าวนี้", before["prompt"])
        self.assertIn("คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", before["prompt"])
        self.assertIn("คนผ่อนบ้านกับธนาคารรัฐ", before["prompt"])  # ทางเงินที่ผ่านทุกกลุ่ม
        self.assertEqual(r["port"], "ข้อเสนอพร้อมคำถามผู้อ่าน", r)
        p21 = piece(j21, r)
        sheet = p21[f"ใบงานผู้อ่าน-{code}.md"].decode("utf-8")
        self.assertIn("## ผู้อ่านหลัก\n\nคนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", sheet)
        self.assertIn("## ทางเงินของข่าวนี้", sheet)
        self.assertNotIn("ข่าวยังไม่บอกตัวเลขที่ขยับ", sheet)
        self.assertEqual(p21[f"ข้อมูลดิบ/_ผู้อ่าน-{code}.json"], pb[f"_ผู้อ่าน-{code}.json"])
        j22, before, r = self.run_box("22", p21, fake22())
        self.assertIn("คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", before["prompt"])
        self.assertEqual(r["port"], "ใบงาน", r)
        ticket = piece(j22, r)[f"ใบงาน-{code}.md"].decode("utf-8")
        self.assertIn("## ผู้อ่านหลัก\n\nคนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", ticket)
        self.assertIn(f"_ผู้อ่าน-{code}.json", ticket)
        self.assertIn(f"ตัวเลขเงินของผู้อ่าน: {MONEY22} (ประกาศกติกาแล้ว คำนวณได้วันนี้)", ticket)

    def test_22_fix2_money_question_and_category(self):
        """รอบแก้ 2: คำถามหลักต้องมีชื่อตัวเลขเงินตรงตัว · ไม่ถามสาเหตุ · บริษัทเดียว + stock-market = ตอบใหม่"""
        pb, code = self.chain_to_21()
        j21 = self.job("21", pb)
        j21.run("before")
        p21 = piece(j21, j21.run("after", FAKE["2.1"]))
        q = FAKE["2.2"]["record"]["คำถามหลัก"]
        bad = {"ตัวเลขไม่อยู่ในคำถาม": fake22(ตัวเลขเงินของผู้อ่าน="ค่างวดต่อเดือน"),
               "ถามสาเหตุ": fake22(**{"คำถามหลัก": "ทำไม" + q}),  # ชื่อ kw ภาษาไทยที่มีสระอำ Python แปลงตัวอักษร ใช้ dict
               "บริษัทเดียวแต่ภาพรวมตลาด": fake22(ขอบเขตข่าว="บริษัทเดียว", หมวดเจาะ="stock-market", subcat="set-index"),
               "ตัวเลขว่าง": fake22(ตัวเลขเงินของผู้อ่าน="")}
        for why, a in bad.items():
            _, _, r = self.run_box("22", p21, a)
            self.assertIs(r.get("retry"), True, (why, r))
        _, _, r = self.run_box("22", p21, fake22(ตัวเลขเงินของผู้อ่าน=" ".join(MONEY22)[:9].replace(" ", "")))  # ช่องว่างไม่นับ
        self.assertEqual(r["port"], "ใบงาน", r)

    def test_21_22_stop_without_the_moved_flag(self):
        """รอบแก้ 1: _ผู้อ่าน รุ่นก่อน (ทางเงินไม่มีช่อง ขยับแล้ว) = หยุด ห้ามเดา"""
        pb, code = self.chain_to_21()
        rd = json.loads(pb[f"_ผู้อ่าน-{code}.json"])
        for g in rd["ทางเงิน"]:
            g.pop("ขยับแล้ว")
        pb[f"_ผู้อ่าน-{code}.json"] = json.dumps(rd, ensure_ascii=False).encode("utf-8")
        for k in ("21",):  # 2.2 ใช้บล็อกเดียวกันทุกตัวอักษร (เช็กด้วย diff ตอนแก้)
            r = self.job(k, pb).run("before")
            self.assertIs(r.get("retry"), False, (k, r))
            self.assertIn("ขยับแล้ว", r["error"])

    def test_21_stops_without_the_reader_file(self):
        j = self.job("21", self.from_41())  # ตรงจากเฝ้า 1 ไม่ผ่านด่านขนาด
        r = j.run("before")
        self.assertIs(r.get("retry"), False, r)
        self.assertIn("_ผู้อ่าน-", r["error"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
