"""เทสต์ขั้น 2 แบบไม่เรียก AI (6 ธ.ค. 2569): 4.1ข News Value → 2.0ก คิดผู้อ่าน → 2.0ข ด่านขนาด → 2.1 → 2.2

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
BOX_21 = NEW / "2.1 บก.กลุ่มผู้อ่าน"
BOX_22 = NEW / "2.2 บก.ตั้งประเด็น"
SCH = {k: json.loads(next(b.glob("*.schema.json")).read_text(encoding="utf-8")) for k, b in
       (("a", BOX_A), ("b", BOX_B), ("21", BOX_21), ("22", BOX_22))}
RULES = {k: next(b.glob("*.rules.py")) for k, b in (("a", BOX_A), ("b", BOX_B), ("21", BOX_21), ("22", BOX_22))}
PORTS = {"a": ["กลุ่มผู้อ่าน", "จอด", "พักงาน"], "b": ["ผ่าน", "จอด", "พักงาน"],
         "21": ["ข้อเสนอพร้อมคำถามผู้อ่าน", "พักงาน"], "22": ["ใบงาน", "พักงาน"]}
REG = (WORK / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
FAKE = json.loads((WORK / "v2" / "B_ตั้งประเด็น" / "ทดสอบ" / "คำตอบปลอม.json").read_text(encoding="utf-8"))["12860210"]
Q_DEBT = "การแก้ปัญหาหนี้ครัวเรือน โดยเฉพาะสินเชื่อส่วนบุคคล"  # อยู่ในข่าว 12860210 (ใช้ในเทสต์ News Value ด้วย)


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

    def from_41(self) -> dict[str, bytes]:
        """ชิ้นงานคิวก จากกล่อง 4.1ข News Value ตัวจริง"""
        j = Job(nv.RULES, nv.PORTS, nv.files(), {"ลำดับเทรนด์": (nv.TREND_NONE, False)})
        self.jobs.append(j)
        j.run("before")
        r = j.run("after", nv.ans(โดดเด่น=True, ความสนใจของคน=True))
        self.assertEqual(r["port"], "คิวก", r)
        return piece(j, r)

    def to_b(self, groups=None) -> tuple[dict, str]:
        p41 = self.from_41()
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

    def test_b_small_or_unborn_moves_park(self):
        cases = [size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=0.6, เกิดแล้ว=True),
                 size_ans(**{"เกิดแล้ว": False, "ตัดสินใจทำแล้ว": False}),
                 size_ans(ใหม่="เรื่องเก่าที่ข่าวเล่าซ้ำ"), size_ans(มีอะไรขยับ=False),
                 size_ans(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=None),  # ไม่บอก %
                 size_ans(**{"ยกคำ": "ตัวเลขที่ไม่มีในข่าว 99%"})]
        pa, code = self.to_b()
        for a in cases:
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(r["port"], "จอด", (a, r))
            made = piece(j, r)
            self.assertNotIn(f"_ผู้อ่าน-{code}.json", made)  # จอดแล้วไม่มีผู้อ่าน ไปต่อเผลอๆ ไม่ได้

    def test_b_big_market_move_and_before_after_pass(self):
        pa, _ = self.to_b()
        for a in (size_ans(ราคาตลาดการเงิน=True, เปอร์เซ็นต์=-5.1, เกิดแล้ว=True),
                  size_ans(ราคาตลาดการเงิน=True, ค่าก่อน=100, ค่าหลัง=103, เกิดแล้ว=True)):
            _, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(r["port"], "ผ่าน", (a, r))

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
        _, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [fc]}, "port": "ผ่าน"})
        self.assertEqual(r["port"], "จอด", r)

    def test_b_decided_but_unsized_parks(self):
        """ตัดสินใจทำแล้วแต่ยังไม่เกิด ต้องบอกขนาด · มีตัวเลขก่อน-หลัง = ผ่าน · ไม่มี = จอด · เกิดแล้วไม่ต้องมีตัวเลข (ราคาที่มีคนตั้ง)"""
        pa, _ = self.to_b()
        no_size = {"ค่าก่อน": None, "ค่าหลัง": None}
        for a, port in ((size_ans(**no_size), "จอด"), (size_ans(ค่าก่อน=50000, ค่าหลัง=75000), "ผ่าน"),
                        (size_ans(เกิดแล้ว=True, **no_size), "ผ่าน")):
            _, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(r["port"], port, (a, r))

    def test_b_v3_reach_unchanged_and_quote_percent(self):
        """รุ่น 3: ไม่ถึงคนไทย = จอด · คงไว้เท่าเดิม = จอด · ช่อง % ว่าง โปรแกรมไม่เดาจากคำยก = จอด"""
        pa, _ = self.to_b()
        small = "คู่สัญญา พนักงาน หรือคนกลุ่มเล็กของบริษัทเดียว"
        for a, port in ((size_ans(ถึงใคร=small), "จอด"), (size_ans(ขึ้นหรือลง="เท่าเดิม"), "จอด"),
                        (size_ans(ค่าก่อน=2.0, ค่าหลัง=2.0), "จอด"),
                        (size_ans(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=None,
                                  **{"ยกคำ": "เพดานดอกเบี้ย 25% ต่อปี"}), "จอด")):  # 7 ธ.ค.: ไม่เดา % จากคำยกแล้ว
            _, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(r["port"], port, (a, r))

    def test_b_change_amount_with_new_price(self):
        """แล็บขั้น 3 ข่าวทอง: ขึ้นบาทละ 2,100 + ราคาใหม่ 60,750 = 3.6% ผ่าน · ลงบาทละ 500 = 0.8% จอด"""
        pa, code = self.to_b()
        gold = dict(ราคาตลาดการเงิน=True, เกิดแล้ว=True, ค่าก่อน=None, ค่าหลัง=60750)
        for a, port in ((size_ans(**gold, ขยับเท่าไร=2100, ขึ้นหรือลง="ขึ้น"), "ผ่าน"),
                        (size_ans(**gold, ขยับเท่าไร=500, ขึ้นหรือลง="ลง"), "จอด")):
            j, _, r = self.run_box("b", pa, {"record": {"กลุ่ม": [a]}, "port": "ผ่าน"})
            self.assertEqual(r["port"], port, (a, r))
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
        self.assertIn("## ทางเงินที่ผ่านด่านขนาด", sheet)
        self.assertEqual(p21[f"ข้อมูลดิบ/_ผู้อ่าน-{code}.json"], pb[f"_ผู้อ่าน-{code}.json"])
        j22, before, r = self.run_box("22", p21, FAKE["2.2"])
        self.assertIn("คนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", before["prompt"])
        self.assertEqual(r["port"], "ใบงาน", r)
        ticket = piece(j22, r)[f"ใบงาน-{code}.md"].decode("utf-8")
        self.assertIn("## ผู้อ่านหลัก\n\nคนที่ผ่อนสินเชื่อส่วนบุคคลกับธนาคาร", ticket)
        self.assertIn(f"_ผู้อ่าน-{code}.json", ticket)

    def test_21_stops_without_the_reader_file(self):
        j = self.job("21", self.from_41())  # ตรงจากเฝ้า 1 ไม่ผ่านด่านขนาด
        r = j.run("before")
        self.assertIs(r.get("retry"), False, r)
        self.assertIn("_ผู้อ่าน-", r["error"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
