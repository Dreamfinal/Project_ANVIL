"""เทสต์กล่อง "4.1ข News Value · บก.ตัดสิน" แบบไม่เรียก AI (6 ธ.ค. 2569)

ขาเข้าทำแบบที่ 4.1ก ติดป้าย ส่งจริง (ใบข่าว + _data + _ป้ายข่าว-<รหัส>.json · รุ่น 2.7 กล่องนี้อยู่ก่อน 4.1ค)
คำตอบปลอมผ่าน schema_errors ตัวจริงของเครื่องรับงานก่อน
เช็กว่าโปรแกรมให้บัตรคิวตามกติกา · ไฟล์ออกครบตามสัญญาเดิม · ตู้เอกสารเรียงด้วยช่อง "คิว" ได้ (cabinet_rules ตัวจริง)
รุ่น 2.9 (12 ธ.ค.): AI ตอบเลขท่อนแทนพิมพ์คำยก · คำตอบปลอมในเทสต์เขียนข้อความของท่อน แล้ว resolve() แปลงเป็นเลขท่อนจากคำสั่งที่ before ทำจริง
รัน: cd server && PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า1_ด่านประตู_6ธค/ทดสอบ/ทดสอบ_ด่านประตู.py"
"""
import hashlib
import json
import re
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOX = HERE.parent / "ใหม่" / "4.1ข News Value"
RULES = BOX / "ด่านประตู.rules.py"
SCHEMA = json.loads((BOX / "ด่านประตู.schema.json").read_text(encoding="utf-8"))
OLD_TEST = HERE.parents[1] / "v2" / "A_คัดข่าว" / "ทดสอบ"
sys.path.insert(0, str(OLD_TEST))
sys.path.insert(0, str(HERE.parents[2] / "server"))
from ทดสอบ_2โต๊ะ import Job, raw_files, news_id, as_folder_piece  # noqa: E402  โฟลเดอร์งานแบบ worker จริง
from anvil.worker import schema_errors  # noqa: E402
from anvil import cabinet_rules  # noqa: E402

TH = timezone(timedelta(hours=7))
PORTS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน"]
SRC = "12860210"  # ผู้ว่าการ ธปท. แถลง 11 แผนงาน
TREND_NONE = "# ลำดับเทรนด์\n\n1 ทอง: ทอง, gold\n"
TREND_BOT = "# ลำดับเทรนด์\n\n1 ธปท.: ธปท., แบงก์ชาติ\n"
QUEUE_NOTE = "# ลำดับคิว\n\n1 คิวก ติดกระแส: QA1\n2 คิวก: QA2\n3 คิวข ติดกระแส: QB1\n4 คิวข: QB2\n5 คิวรอ: QW\n"
Q_SPEAKER = "นายวิทัย รัตนากร ผู้ว่าการธนาคารแห่งประเทศไทย (ธปท.) เปิดเผยถึงการเดินหน้าภารกิจสำคัญของ ธปท. ในปี 2570"


def files(src=SRC, fresh=True) -> dict[str, bytes]:
    raw = raw_files(src)
    if fresh:  # เวลาในใบข่าวให้เป็นเมื่อชั่วโมงก่อน (ข้อทันเวลา)
        [name] = [n for n in raw if n.endswith(".md")]
        now = datetime.now(TH) - timedelta(hours=1)
        txt = raw[name].decode("utf-8").replace("Monday November 30, 2026 12:04", f"{now:%Y-%m-%d %H:%M}")
        raw[name] = txt.encode("utf-8")
    nid = news_id(src)
    values = json.loads(raw.pop("_data-1.json"))["values"]
    made = {**raw, f"_ป้ายข่าว-{nid}.json": json.dumps(tags(nid), ensure_ascii=False).encode("utf-8")}
    return as_folder_piece(made, {"folder": nid, "values": values})


def tags(nid: str) -> dict:
    """ไฟล์ป้ายข่าวแบบที่ 4.1ก เขียน (ช่องที่กล่องนี้อ่าน: ข่าว เรื่องโดยย่อ เหตุการณ์ในข่าว)"""
    return {"ข่าว": nid, "title": "ผู้ว่าการ ธปท. แถลงแผนงาน", "เรื่องโดยย่อ": "ผู้ว่าการธนาคารกลางแถลงแผนงานปีหน้า",
            "เหตุการณ์ในข่าว": ["ผู้ว่าการธนาคารกลางแถลงแผนงานปีหน้า 11 ข้อ"], "ป้าย": {}, "ชื่อที่ห้ามเอ่ย": [], "เว็บต้นทาง": "ryt9.com"}


def move(**kw) -> dict:
    m = {"ตัวขับ": "นโยบาย", "ชนิด": "ราคา ภาษี ค่าธรรมเนียม หรือกฎที่มีคนตั้ง", "ท่อน": "การแก้ปัญหาหนี้ครัวเรือน โดยเฉพาะสินเชื่อส่วนบุคคล",
         "ตรงหัวข่าว": True, "ถึงใคร": "คนไทยทั่วไปจำนวนมาก",
         "เปอร์เซ็นต์": None, "ค่าก่อน": None, "ค่าหลัง": None, "ขยับเท่าไร": None, "ขึ้นหรือลง": "ลง", "เกิดแล้ว": False, "ตัดสินใจทำแล้ว": True, "ใหม่": "เกิดหรือประกาศในช่วงที่ข่าวรายงาน",
         "เป็นสถิติการซื้อขาย": False}
    m.update(kw)
    return m


KEEP = ("กฎหรือบทลงโทษตลาดหุ้นไทย", "บริษัทเทคระดับโลก")  # ชื่อเดิมใน ชนิดที่เก็บ ที่ 2.0ก ของเฝ้า 2 รู้จัก
# รุ่น 2.8: AI ตอบชนิดตามนโยบายแทนคำถาม 2 ข้อเดิม · ชื่อเดิม → ชนิดตามนโยบาย
TYPE_OF = {"กฎหรือบทลงโทษตลาดหุ้นไทย": "ก.ล.ต. หรือตลาดหลักทรัพย์ไทยลงโทษ ออกกฎ หรือเปิดรับฟังร่างเกณฑ์", "บริษัทเทคระดับโลก": "บริษัทเทคระดับโลก"}
NONE_TYPE = "ไม่ตรงชนิดไหน"
DONE = "ทำแล้วหรือประกาศผลแล้ว"
Q_MONEY = "กำหนดวงเงินสินเชื่อไม่เกิน 20,000 บาท/คน"  # มีตัวเลขและหน่วยเงิน
Q_PEOPLE = "ซึ่งคาดว่าจะช่วยเหลือประชาชนได้ 1-2 ล้านคน"  # ตัวเลขแต่ไม่ใช่เงิน


def ans(moves=None, source=True, side=(), ptype=None, stage=DONE, money="", gold=False, type_quote=Q_SPEAKER, **nv) -> dict:
    """side = ชนิดเดิมที่ข่าวเอ่ยถึงแต่ไม่ใช่เรื่องหลัก (รุ่น 2.8: AI ตอบชนิดของเรื่องหลักจริง = ราคาตลาดรายวัน)
    ชื่อเดิม=True = เรื่องหลักเป็นชนิดนั้น (รุ่น 2.8: ตอบชนิดตามนโยบายที่ตรงกัน)"""
    rec = {"การขยับ": [move()] if moves is None else moves,
           "มีที่มา": Q_SPEAKER if source else 0}
    for k in ("โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน"):
        rec[k] = Q_SPEAKER if nv.get(k, False) else 0
    for k in KEEP:
        if nv.get(k):
            ptype = TYPE_OF[k]
        if k in side:
            ptype = "ราคาตลาดรายวัน"
    ptype = ptype or NONE_TYPE
    rec.update({"เรื่องหลัก": {"ท่อน": Q_SPEAKER, "ขั้น": stage}, "ชนิดตามนโยบาย": ptype,
                "ท่อนชนิด": type_quote if ptype != NONE_TYPE else 0, "ท่อนวงเงิน": money or 0,
                "สินทรัพย์หลักคือทองคำ": gold})
    return {"record": rec, "port": "คิวรอ"}


PIECE_LINE = re.compile(r"^\[(\d+)(?: · มีจำนวนเงิน)?\] (?:\(หัวข่าว\) )?(.*)$")


def pieces_of(prompt: str) -> dict[int, str]:
    """ท่อนที่ before ส่งให้ AI → {เลข: ข้อความ}"""
    return {int(m.group(1)): m.group(2) for ln in prompt.splitlines() if (m := PIECE_LINE.match(ln))}


def resolve(a: dict, pieces: dict[int, str]) -> dict:
    """คำตอบปลอมที่เขียนข้อความของท่อน → เลขท่อนแรกที่มีข้อความนั้น (แบบที่ AI ตอบในรุ่น 2.9) · เลขที่ใส่มาเองคงไว้"""
    flat = lambda t: re.sub(r"\s+", "", t)  # noqa: E731

    def n(v):
        if not isinstance(v, str):
            return v
        hit = [k for k, t in sorted(pieces.items()) if flat(v) in flat(t)]
        assert hit, f"ข้อความนี้ไม่อยู่ในท่อนไหน: {v}"
        return hit[0]
    rec = json.loads(json.dumps(a["record"], ensure_ascii=False))
    for k in ("โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน", "มีที่มา", "ท่อนชนิด", "ท่อนวงเงิน"):
        rec[k] = n(rec[k])
    rec["เรื่องหลัก"]["ท่อน"] = n(rec["เรื่องหลัก"]["ท่อน"])
    for m in rec["การขยับ"]:
        m["ท่อน"] = n(m["ท่อน"])
    return {**a, "record": rec}


class T(unittest.TestCase):
    def setUp(self):
        self.jobs = []

    def tearDown(self):
        for j in self.jobs:
            j.close()

    def go(self, a, trend=TREND_NONE, fresh=True, result=None):
        notes = {"ลำดับเทรนด์": (trend, False)}
        if result is not None:
            notes["ผลคัดข่าว v2"] = (result, True)
        j = Job(RULES, PORTS, files(fresh=fresh), notes)
        self.jobs.append(j)
        before = j.run("before")
        self.assertNotIn("error", before, before)
        a = resolve(a, pieces_of(before["prompt"]))
        self.assertEqual(schema_errors(a, SCHEMA), [], a)
        return j, j.run("after", a)

    def test_policy_with_source_and_three_values_is_card_a(self):
        j, r = self.go(ans(โดดเด่น=True, ความสนใจของคน=True))  # ทันเวลา + โดดเด่น + ความสนใจ = 3 ข้อ
        self.assertEqual(r["port"], "คิวก", r)
        made, data = j.deliver(r)
        nid = news_id(SRC)
        self.assertEqual(sorted(made), sorted([f"ข่าวต้นทาง-{nid}.md", f"ใบคะแนนข่าว-{nid}.md", f"_คัดข่าว-{nid}.json",
                                               f"_ป้ายข่าว-{nid}.json"]), "ส่ง _ป้ายข่าว ต่อให้ 4.1ค (รุ่น 2.7)")
        rec = json.loads(made[f"_คัดข่าว-{nid}.json"])
        self.assertEqual((rec["เรื่องเดียวกับ"], rec["มีอะไรใหม่"]), ("", ""), "ข่าวซ้ำ/ต่อเนื่อง 4.1ค เติมทีหลัง")
        self.assertIn("- ข่าวซ้ำ (4.1ค): ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว\n", made[f"ใบคะแนนข่าว-{nid}.md"].decode("utf-8"))
        rec = json.loads(made[f"_คัดข่าว-{nid}.json"])
        self.assertEqual(rec["บัตรคิว"], "คิวก")
        self.assertTrue(rec["News Value"]["ทันเวลา"]["มี"])
        self.assertEqual(data["values"]["คิว"], "QA2 · คิวก")
        topics, _ = cabinet_rules.read_note(QUEUE_NOTE)
        rx = [(t["rank"], cabinet_rules.matcher(t["words"])) for t in topics]
        self.assertEqual(cabinet_rules.rank_of(data["values"]["คิว"], rx), 2)

    def test_kept_kind_without_moves_passes(self):
        """ชนิดที่คุณTop สั่งเก็บ (7 ธ.ค.): ไม่มีการขยับเลยก็ผ่านด่าน · ยกคำต้องอยู่ในข่าว"""
        _, r = self.go(ans(moves=[]))
        self.assertEqual(r["port"], "ทิ้ง", r)
        for kind in ("กฎหรือบทลงโทษตลาดหุ้นไทย", "บริษัทเทคระดับโลก"):
            j, r = self.go(ans(moves=[], **{kind: True}))
            self.assertEqual(r["port"], "คิวข", r)
            made, _ = j.deliver(r)
            rec = json.loads(made[f"_คัดข่าว-{news_id(SRC)}.json"])
            self.assertTrue(rec["News Value"]["ผลกระทบ"]["มี"])
            self.assertTrue(rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"][kind]["มี"])
        _, r = self.go(ans(moves=[], บริษัทเทคระดับโลก=True, type_quote=999))  # รุ่น 2.9: เลขท่อนที่ไม่มีจริง = ตอบใหม่
        self.assertTrue(r.get("error") and r.get("retry"), r)

    def test_kept_kind_not_main_story_does_not_count(self):
        """รุ่น 2.5: ข่าวสรุปตลาดที่แค่เอ่ยถึงบริษัทเทคหรือ ก.ล.ต. เป็นสาเหตุ ไม่นับเป็นผลกระทบ · แบบฟอร์มบังคับตอบข้อนี้"""
        for kind in KEEP:
            j, r = self.go(ans(moves=[], side=(kind,)))
            self.assertEqual(r["port"], "ทิ้ง", r)
            made, _ = j.deliver(r)
            rec = json.loads(made[f"_คัดข่าว-{news_id(SRC)}.json"])
            self.assertFalse(rec["News Value"]["ผลกระทบ"]["มี"])
            self.assertIn("นโยบายบรรณาธิการไม่ทำข่าวชนิด ราคาตลาดรายวัน", made[f"ใบคะแนนข่าว-{news_id(SRC)}.md"].decode("utf-8"))
        bad = ans(moves=[], **{KEEP[0]: True})
        del bad["record"]["เรื่องหลัก"]["ขั้น"]
        self.assertTrue(schema_errors(bad, SCHEMA))  # แบบฟอร์มบังคับตอบข้อนี้ทุกครั้ง

    # ---- รุ่น 2.8: นโยบายบรรณาธิการ (คุณTop 7 + 11 ธ.ค.) -------------------------------------------------------
    def card(self, a, trend=TREND_NONE):
        j, r = self.go(a, trend=trend)
        if r.get("error"):
            return r, None
        made, _ = j.deliver(r)
        return r, json.loads(made[f"_คัดข่าว-{news_id(SRC)}.json"])

    def test_v28_legacy_kept_kinds_only_two_names(self):
        """2.0ก ของเฝ้า 2 หยุดงานถ้า ชนิดที่เก็บ มีชื่อใหม่ · ทุกชนิดต้องออกเป็นชื่อเดิม 2 ชื่อเท่านั้น"""
        for ptype, money in (("เงินรัฐในโครงการ", Q_MONEY), ("บริษัทจดทะเบียนไทยลงทุนหรือขยายกิจการ", Q_MONEY), ("ผลประชุมธนาคารกลางสหรัฐ", ""),
                             ("บริษัทเทคระดับโลก", ""), ("ก.ล.ต. หรือตลาดหลักทรัพย์ไทยลงโทษ ออกกฎ หรือเปิดรับฟังร่างเกณฑ์", "")):
            r, rec = self.card(ans(moves=[], ptype=ptype, money=money))
            self.assertEqual(r["port"], "คิวข", (ptype, r))
            kinds = rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"]
            self.assertEqual(sorted(kinds), sorted(KEEP))
            self.assertEqual(rec["นโยบาย"]["ผล"], "เก็บ")
            main = [k for k, v in kinds.items() if v["มี"] and v["เป็นเรื่องหลักของข่าว"]]
            self.assertEqual(main, [k for k, t in TYPE_OF.items() if t == ptype], ptype)

    def test_v28_money_types_need_an_amount(self):
        r, rec = self.card(ans(moves=[], ptype="เงินรัฐในโครงการ"))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("ไม่บอกวงเงิน", rec["เหตุผลบัตรคิว"])
        # รุ่น 2.9: ชี้ท่อนที่ไม่มีจำนวนเงิน = ข่าวไม่บอกวงเงิน (ไม่ถามใหม่ · ข่าวทรัมป์–ซาอุ รุ่น 2.8 ถามใหม่ 3 ครั้งแล้วพัก)
        r, rec = self.card(ans(moves=[], ptype="เงินรัฐในโครงการ", money=Q_PEOPLE))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("ไม่บอกวงเงิน", rec["เหตุผลบัตรคิว"])
        # ชนิดที่ไม่ใช้วงเงิน ไม่อ่านช่องนี้เลย แม้ตอบเลขที่ไม่มีจริง
        r, rec = self.card(ans(moves=[], ptype="บริษัทเทคระดับโลก", money=999))
        self.assertEqual(r["port"], "คิวข", r)
        self.assertFalse(rec["นโยบาย"]["วงเงิน"]["มี"])

    def test_v28_keep_needs_the_stage(self):
        for stage in ("ยังเจรจา ศึกษา หรือเสนอ", "เป็นแค่คาดการณ์หรือความเห็น"):
            r, rec = self.card(ans(moves=[], บริษัทเทคระดับโลก=True, stage=stage))
            self.assertEqual(r["port"], "ทิ้ง", (stage, r))
            self.assertFalse(rec["News Value"]["ผลกระทบ"]["ชนิดที่เก็บ"]["บริษัทเทคระดับโลก"]["เป็นเรื่องหลักของข่าว"])
        r, _ = self.card(ans(moves=[], บริษัทเทคระดับโลก=True, stage="ยื่นเอกสาร ยื่นฟ้อง กล่าวหา หรือเปิดรับฟังความเห็นแล้ว"))
        self.assertEqual(r["port"], "คิวข", r)

    def test_v28_drop_types_override_counted_moves(self):
        for ptype in ("IPO หรือกองทุนใหม่ที่เปิดขาย", "คาดการณ์", "ราคาตลาดรายวัน", "ดีลการค้าต่างประเทศที่ยังเจรจา"):
            r, rec = self.card(ans(ptype=ptype))  # การขยับเดิมนับผ่าน (มาตรการรัฐ)
            self.assertEqual(r["port"], "ทิ้ง", (ptype, r))
            self.assertEqual(rec["นโยบาย"]["ผล"], "ทิ้ง")
        r, _ = self.card(ans(ptype="คาดการณ์"), trend=TREND_BOT)
        self.assertEqual(r["port"], "คิวรอ", "ทิ้งตามนโยบายแต่ติดกระแส = คิวรอ เหมือนเดิม")

    def test_v28_gold_price_is_not_dropped(self):
        gold = move(**{"ตัวขับ": "สินทรัพย์", "ชนิด": "ราคาตลาดที่ขึ้นลงทุกวัน", "ถึงใคร": "นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้",
                       "เปอร์เซ็นต์": 3.0, "ขึ้นหรือลง": "ขึ้น", "เกิดแล้ว": True, "ตัดสินใจทำแล้ว": False})  # dict: ชื่อ argument ภาษาไทยที่มี ำ ถูก Python แปลงรูป (NFKC)
        r, _ = self.card(ans(moves=[gold], ptype="ราคาตลาดรายวัน", gold=True))
        self.assertEqual(r["port"], "คิวข", r)
        r, _ = self.card(ans(moves=[gold], ptype="ราคาตลาดรายวัน", gold=False))
        self.assertEqual(r["port"], "ทิ้ง", r)

    def test_v28_no_type_keeps_the_old_gate(self):
        r, rec = self.card(ans())
        self.assertEqual(r["port"], "คิวข", r)
        self.assertEqual(rec["นโยบาย"]["ผล"], "ใช้ด่านเดิม")
        r, _ = self.card(ans(moves=[]))
        self.assertEqual(r["port"], "ทิ้ง", r)

    def test_only_fresh_is_card_b(self):
        _, r = self.go(ans())
        self.assertEqual(r["port"], "คิวข", r)
        _, r = self.go(ans(โดดเด่น=True))  # ทันเวลา + โดดเด่น = 2 ข้อ ยังไม่ถึง A_MIN 3
        self.assertEqual(r["port"], "คิวข", r)

    def test_trend_makes_card_a(self):
        j, r = self.go(ans(), trend=TREND_BOT)
        self.assertEqual(r["port"], "คิวก", r)
        _, data = j.deliver(r)
        self.assertEqual(data["values"]["คิว"], "QA1 · คิวก ติดกระแส")

    def test_small_market_move_is_thrown_away(self):
        m = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", เปอร์เซ็นต์=-0.57, เกิดแล้ว=True)
        _, r = self.go(ans([m]))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("น้อยกว่าเส้น", r["note"])

    def test_big_market_move_passes(self):
        m = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", เปอร์เซ็นต์=-2.7, เกิดแล้ว=True)
        _, r = self.go(ans([m]))
        self.assertIn(r["port"], ("คิวก", "คิวข"), r)

    def test_before_after_values_give_size(self):
        m = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", ค่าก่อน=100, ค่าหลัง=101, เกิดแล้ว=True)
        _, r = self.go(ans([m]))
        self.assertEqual(r["port"], "ทิ้ง", r)  # 1% < 2%

    def test_moves_that_do_not_reach_thai_pockets_are_thrown(self):
        market = dict(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", เปอร์เซ็นต์=6.0, เกิดแล้ว=True)
        cases = [(move(**market, ตรงหัวข่าว=False), "ไม่ใช่เรื่องที่หัวข่าวพูดถึง"),  # หุ้นตัวเดียวในข่าวสรุปตลาด
                 (move(ถึงใคร="คนหรือหน่วยงานในประเทศอื่นเท่านั้น"), "ไม่ถึงคนไทย"),  # กฎหรืองบของประเทศอื่น
                 (move(ถึงใคร="คู่สัญญา พนักงาน หรือคนกลุ่มเล็กของบริษัทเดียว"), "ไม่ถึงคนไทย"),  # สัญญาของบริษัทเดียว
                 (move(ชนิด="ข่าวธุรกิจของบริษัท", ถึงใคร="นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้"), "ข่าวธุรกิจ"),
                 (move(ชนิด="ตัวเลขเศรษฐกิจที่ทางการรายงาน", เกิดแล้ว=True, เปอร์เซ็นต์=0.4), "ตัวเลขเศรษฐกิจขยับ"),
                 (move(ชนิด="ตัวเลขเศรษฐกิจที่ทางการรายงาน", เกิดแล้ว=True), "ไม่บอกว่าขยับกี่ %")]
        for m, word in cases:
            _, r = self.go(ans([m]))
            self.assertEqual(r["port"], "ทิ้ง", (m, r))
            self.assertIn(word, r["note"], r)

    def test_investor_event_and_big_headline_index_pass(self):
        ipo = move(ตัวขับ="สินทรัพย์", ชนิด="เหตุการณ์ที่ผู้ถือหุ้นหรือผู้ลงทุนได้หรือจ่ายตรงๆ",
                   ถึงใคร="นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้")
        index = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", ถึงใคร="นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้",
                     เปอร์เซ็นต์=-5.1, เกิดแล้ว=True)
        for m in (ipo, index):
            _, r = self.go(ans([m]))
            self.assertEqual(r["port"], "คิวข", (m, r))

    def test_v29_unknown_piece_is_retried(self):
        """รุ่น 2.9: เลขท่อนที่ไม่มีจริงเป็นความผิดเดียวที่ยังถามใหม่ · บอกช่วงเลขที่เลือกได้"""
        for a in (ans([move(**{"ท่อน": 999})]), ans([move(**{"ท่อน": 0})]), ans(stage=DONE)):
            if a["record"]["การขยับ"][0]["ท่อน"] not in (999, 0):
                a["record"]["เรื่องหลัก"]["ท่อน"] = 0  # เรื่องหลักต้องชี้เสมอ
            _, r = self.go(a)
            self.assertIs(r.get("retry"), True, r)
            self.assertIn("เลือกเลข 1–", r["error"])

    def test_forecast_range_and_old_story_do_not_count(self):
        for m in (move(**{"เกิดแล้ว": False, "ตัดสินใจทำแล้ว": False}),  # คาดตัวเลข หรือข้อเสนอของคนที่ทำเองไม่ได้
                  move(ใหม่="เรื่องเก่าที่ข่าวเล่าซ้ำ")):
            _, r = self.go(ans([m]))
            self.assertEqual(r["port"], "ทิ้ง", (m, r))

    def test_decided_but_not_started_counts(self):
        """ผู้มีอำนาจบอกว่าจะทำ (ยังไม่เริ่ม) นับ · เกิดแล้วอย่างเดียวก็นับ (รุ่น 2.2 แยกสถานะเป็น 2 ข้อ)"""
        for m in (move(**{"เกิดแล้ว": False, "ตัดสินใจทำแล้ว": True}), move(**{"เกิดแล้ว": True, "ตัดสินใจทำแล้ว": False})):
            _, r = self.go(ans([m]))
            self.assertNotEqual(r["port"], "ทิ้ง", (m, r))

    def test_unchanged_and_trading_stats_do_not_count(self):
        """รุ่น 2.3: คงไว้เท่าเดิม (ตอบเอง หรือค่าก่อน = ค่าหลัง) และสถิติการซื้อขาย ไม่นับเป็นการขยับ"""
        for m, why in ((move(ขึ้นหรือลง="เท่าเดิม"), "เท่าเดิม"), (move(ค่าก่อน=2.0, ค่าหลัง=2.0), "เท่าเดิม"),
                       (move(**{"เป็นสถิติการซื้อขาย": True}), "สถิติการซื้อขาย")):
            _, r = self.go(ans([m]))
            self.assertEqual(r["port"], "ทิ้ง", (m, r))
            self.assertIn(why, r["note"])

    def test_percent_in_quote_is_not_guessed(self):
        """7 ธ.ค.: โปรแกรมไม่เดา % จากคำยก (ไม้บรรทัด: "ทองคำ (96.5%)" คือความบริสุทธิ์ ไม่ใช่การขยับ) · ช่อง % ว่าง = ไม่บอกกี่ %"""
        m = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", เกิดแล้ว=True, **{"ท่อน": "เพดานดอกเบี้ย 25% ต่อปี"})
        _, r = self.go(ans([m]))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("ไม่บอกว่าขยับกี่ %", r["note"])

    def test_change_amount_with_one_price_gives_size(self):
        """แล็บขั้น 3 ข่าวทอง: ข่าวบอก ขึ้นบาทละ 2,100 + ราคาใหม่ 60,750 ไม่มี % → โปรแกรมคิด 3.6% เอง · ขึ้น 500 = 0.8% ตก"""
        big = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", ค่าหลัง=60750, ขยับเท่าไร=2100, ขึ้นหรือลง="ขึ้น", เกิดแล้ว=True)
        _, r = self.go(ans([big]))
        self.assertIn(r["port"], ("คิวก", "คิวข"), r)
        small = move(ตัวขับ="สินทรัพย์", ชนิด="ราคาตลาดที่ขึ้นลงทุกวัน", ค่าหลัง=60750, ขยับเท่าไร=500, ขึ้นหรือลง="ขึ้น", เกิดแล้ว=True)
        _, r = self.go(ans([small]))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("น้อยกว่าเส้น", r["note"])

    def test_no_source_is_thrown_unless_trending(self):
        _, r = self.go(ans(source=False))
        self.assertEqual(r["port"], "ทิ้ง", r)
        _, r = self.go(ans(source=False), trend=TREND_BOT)
        self.assertEqual(r["port"], "คิวรอ", r)

    def test_nothing_moves_is_thrown(self):
        _, r = self.go(ans([]))
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("ไม่ได้บอกว่ามีอะไรขยับ", r["note"])

    def test_old_news_is_not_fresh(self):
        _, r = self.go(ans(โดดเด่น=True), fresh=False)  # ข่าว 30 พ.ย. → ไม่ทันเวลา · เหลือโดดเด่น 1 ข้อ
        self.assertEqual(r["port"], "คิวข", r)

    def test_v29_record_keeps_the_v28_shape_with_exact_text(self):
        """ไฟล์ขาออกรูปเดิมทุกช่อง (4.1ค และ 2.0ก อ่านต่อ) · ยกคำ = ข้อความจริงของท่อนที่ชี้ · 0 = ไม่มี"""
        j, r = self.go(ans(โดดเด่น=True))
        made, _ = j.deliver(r)
        rec = json.loads(made[f"_คัดข่าว-{news_id(SRC)}.json"])
        nv = rec["News Value"]
        self.assertTrue(nv["โดดเด่น"]["มี"])
        self.assertIn(Q_SPEAKER, nv["โดดเด่น"]["ยกคำ"])
        self.assertEqual(nv["ขัดแย้ง"], {"มี": False, "ยกคำ": ""})
        [m] = nv["ผลกระทบ"]["การขยับ"]
        self.assertNotIn("ท่อน", m)
        self.assertIn("สินเชื่อส่วนบุคคล", m["ยกคำ"])
        self.assertIn(Q_SPEAKER, rec["นโยบาย"]["เรื่องหลัก"]["ยกคำ"])
        raw = [v for k, v in files().items() if k.endswith(".md")][0].decode("utf-8")
        flat = lambda t: re.sub(r"\s+", "", t)  # noqa: E731
        self.assertIn(flat(m["ยกคำ"]), flat(raw))

    def test_v29_gold_daily_counts_without_the_line(self):
        """คุณTop 12 ธ.ค.: ข่าวราคาทองรายวัน "รายงานตัวเลขไปตามจริง" → ขยับ 0.42% ก็นับ · ราคาอื่นยังต้องถึงเส้น 2%"""
        gold = move(**{"ตัวขับ": "สินทรัพย์", "ชนิด": "ราคาตลาดที่ขึ้นลงทุกวัน", "ถึงใคร": "นักลงทุนไทยที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้",
                       "เปอร์เซ็นต์": 0.42, "ขึ้นหรือลง": "ขึ้น", "เกิดแล้ว": True, "ตัดสินใจทำแล้ว": False})
        r, _ = self.card(ans(moves=[gold], ptype="ราคาตลาดรายวัน", gold=True))
        self.assertEqual(r["port"], "คิวข", r)
        r, _ = self.card(ans(moves=[gold], ptype=None, gold=True))  # ไม่ใช่ชนิดราคาตลาดรายวัน: ทองคำไม่ถูกอ่าน ใช้เส้นเดิม
        self.assertEqual(r["port"], "ทิ้ง", r)
        self.assertIn("น้อยกว่าเส้น", r["note"])

    def test_v29_pieces_cover_every_old_quote(self):
        """ตัวแบ่งท่อนของกติกาตัวจริง: คำยกที่รุ่นก่อนยอมรับ (ทดสอบ/คำยกเดิม.json · 882 คำ 215 ข่าว) อยู่ครบในท่อนเดียว
        ท่อนยาวไม่เกิน 300 · ไม่ตัดตัวเลขออกจากหน่วย"""
        src = RULES.read_text(encoding="utf-8")
        code = src[src.index("LINK = re.compile"):src.index("def pieces()")]
        g = {"re": re, "PIECE_MAX": 300, "PIECE_STEP": 120}
        exec(code, g)  # noqa: S102  เฉพาะเทสต์: ใช้ฟังก์ชันแบ่งท่อนตัวเดียวกับกล่อง
        corpus = json.loads((HERE / "คำยกเดิม.json").read_text(encoding="utf-8"))
        work, total, miss = HERE.parents[1], 0, []
        for nid, e in corpus.items():
            raw = (work / e["news"]).read_text(encoding="utf-8-sig")
            t = re.search(r"^- หัวข้อข่าว:\s*(.*)$", raw, re.M)
            body = raw[raw.find("## เนื้อข่าว") + len("## เนื้อข่าว"):]
            lines = [x for x in body.splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าว")]
            segs = [t.group(1).strip() if t else "", *[p for ln in lines for p in g["split_line"](ln)]]
            self.assertTrue(all(len(p) <= 300 for p in segs), nid)
            flats = [g["flat"](p) for p in segs]
            for q in e["quotes"]:
                fq = g["flat"](q)
                if fq not in g["flat"](raw):
                    continue
                total += 1
                if not any(fq in f for f in flats):
                    miss.append((nid, q[:80]))
        self.assertGreater(total, 800)
        self.assertEqual(miss, [])
        self.assertEqual(g["split_line"]("ก" * 10 + " ราคา 1,200 ล้านบาท " * 40)[1][:3], "ราค")  # ท่อนถัดไปไม่เริ่มที่ตัวเลข

    def test_result_note_rows_keep_41c_format(self):
        head = ("# ผลคัดข่าว v2\n\nกล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ 48 ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด\n\n"
                "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด\n")
        j, r = self.go(ans(โดดเด่น=True, ความสนใจของคน=True), result=head)
        text = j.note("ผลคัดข่าว v2")
        self.assertIn("✅ ผ่าน คิวก |", text)

    def test_v29_prompt_has_info_lines_then_numbered_pieces(self):
        """4 บรรทัดแรกเหมือนรุ่น 2.6–2.8 · ต่อด้วยข่าวเป็นท่อนมีเลข (ท่อน 1 = หัวข่าว) · ไม่แนบไฟล์ข่าวดิบ"""
        j = Job(RULES, PORTS, files(), {"ลำดับเทรนด์": (TREND_NONE, False)})
        self.jobs.append(j)
        b = j.run("before")
        p = b["prompt"].splitlines()
        self.assertEqual(p[0], "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):")
        self.assertEqual(p[3], "- ผลเช็กเรื่องซ้ำจากโต๊ะ 4.1ค: ไม่ซ้ำเรื่องที่ผ่านไปแล้ว")
        self.assertEqual(b["attach"], [])
        got = pieces_of(b["prompt"])
        self.assertEqual(sorted(got), list(range(1, len(got) + 1)))
        self.assertIn("[1] (หัวข่าว) ", b["prompt"])
        self.assertTrue(all(len(t) <= 300 for t in got.values()))
        self.assertTrue(any(ln.startswith("ท่อนที่มีจำนวนเงิน: ") for ln in p))
        self.assertNotIn("อินโฟเควสท์", b["prompt"])  # ชื่อผู้ส่งในหัวไฟล์ไม่ถูกส่งให้ AI

    def test_v27_news_from_the_old_line_or_without_tags_is_refused(self):
        nid = news_id(SRC)
        old = {k: v for k, v in files().items() if not k.startswith("_ป้ายข่าว-")}
        for extra, word in (({f"_เช็กซ้ำ-{nid}.json": b"{}"}, "อยู่ก่อน 4.1ค"), ({}, "_ป้ายข่าว-")):
            j = Job(RULES, PORTS, {**old, **extra}, {"ลำดับเทรนด์": (TREND_NONE, False)})
            self.jobs.append(j)
            r = j.run("before")
            self.assertIn(word, r.get("error", ""), r)
            self.assertIs(r.get("retry"), False)


if __name__ == "__main__":
    unittest.main(verbosity=1)
