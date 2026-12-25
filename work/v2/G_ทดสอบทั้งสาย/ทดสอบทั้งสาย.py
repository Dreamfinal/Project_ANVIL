"""เทสต์ต่อทั้งสาย v2 ในเครื่อง (ชุด G · 4 ธ.ค. 2569 · แก้บ่าย: ข่าวมาจากเว็บไหนก็ได้) · ไม่เรียก AI ไม่แตะ Server ไม่ออกเน็ตจริง

ข่าวสองข่าววิ่งตั้งแต่ต้นจนจบ แบบที่เครื่องรับงานทำ:
  12860144     ข่าวจริงจากเว็บแรก (FORTH เพิ่มทุน PPO / FORTH MRO) · หมวด stocks · มีกิ่งเอกสาร + กิ่งราคา (ราคาปลอม)
  เว็บอื่น-01   ข่าวปลอมจากเว็บที่สอง (ราคาทองในประเทศ · ใบข่าวของชุด A) · หมวด commodity · กิ่งเอกสาร + กิ่งราคาที่ดึงไม่ได้
  A 4.1 บก.คัดข่าว → (ตู้ 4.2 → ส่งไป เฝ้า 2) → B 2.1 → 2.2 → (ส่งไป เฝ้า 3) → ⑂ แยกหมวด → C 3.x นักเจาะลำต้น
  → D 4.1 → 4.2 → 4.3 → 5.1 → 5.2 → 5.3 → 5.4 → 5.5 → 5.6 → C 6.1 → 6.2 → (ส่งไป เฝ้า 4)
  → E 📋 รวมโจทย์นักเขียน v2 (chatbox จริง) → วางคำตอบ → 📋 นักเกลา v2 → วางคำตอบ → F 8.1 → 8.2 → 8.3
ชิ้นที่ออกจากขั้นหนึ่ง (โฟลเดอร์ out/<ช่อง>/<id>/ จริง) คือชิ้นที่เข้าขั้นถัดไปทุกไบต์ · คำตอบของ AI เป็นคำตอบปลอม
(ของชุดนั้นๆ ถ้ามี · ที่เหลือเขียนเองใน คำตอบปลอม/ หรือในไฟล์นี้)
ผลของทุกขั้นอยู่ใน ผล/<ข่าว>/<ลำดับ-กล่อง>/ (โฟลเดอร์งานเต็ม: in/ out/ _form_*.json คำสั่งที่ AI จะเห็น)

รัน: cd work/v2/G_ทดสอบทั้งสาย && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ทดสอบทั้งสาย.py [12860144 | เว็บอื่น-01]
     (ไม่ใส่ = ทั้งสองข่าวต่อกันในรอบเดียว · ข่าวที่สองเห็นข่าวแรกใน Note "ข่าวที่ส่งต่อแล้ว v2" แบบที่ 4.1 ทำงานจริงทีละงาน)
"""
import ast
import hashlib
import importlib.util
import io
import json
import re
import shutil
import sys
import types
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ตัวรับงาน as W  # noqa: E402  (ชื่อไฟล์ไม่มีสระอำ: Python แปลงชื่อที่มีสระอำ แล้ว import ไม่เจอ)
from ตัวรับงาน import Piece, check  # noqa: E402

V2 = W.V2
A, B, C, D, E, F = (V2 / n for n in ("A_คัดข่าว", "B_ตั้งประเด็น", "C_ลำต้นและตรวจ", "D_แก่นและกิ่ง", "E_นักเขียนGPT", "F_QC"))
RES = HERE / "ผล"
FAKE = HERE / "คำตอบปลอม"
OLD_SITE = "ryt9"  # ชื่อเว็บเดียวที่สายเคยผูกไว้ · ต้องไม่อยู่ในชื่อไฟล์ใดของชิ้นหลัง 4.1 (สัญญาไฟล์ กติกากลางข้อ 1)
SENT_NAME = "ข่าวที่ส่งต่อแล้ว v2"
KAD_KEYS = ["ข่าว", "ลิงก์ข่าว", "เว็บต้นทาง", "ไฟล์เดิม", "ชื่อที่ห้ามเอ่ย", "ผ่าน", "คะแนนรวม", "เกณฑ์ผ่าน", "ผู้อ่านเป้าหมาย",
            "คะแนน", "เทรนด์ที่ตรง", "title", "เรื่องเดียวกับ", "มีอะไรใหม่"]  # ลำดับตามสัญญาไฟล์ หัวข้อเฝ้า 1


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(m)
    return m


def pick_from(path: Path, names: set, env: dict | None = None) -> dict:
    """คำตอบปลอมที่ชุดอื่นเขียนไว้ในเทสต์ของตัวเอง (ไฟล์เทสต์รันทั้งไฟล์ไม่ได้ เพราะรันเทสต์ทันทีตอน import):
    ดึงเฉพาะบรรทัดกำหนดค่าชื่อเหล่านี้ (ตามลำดับในไฟล์) มาคำนวณ · env = ค่าที่บรรทัดนั้นอ้าง"""
    tree = ast.parse(path.read_text(encoding="utf-8"))

    def hits(t):
        return isinstance(t, ast.Name) and t.id in names or isinstance(t, ast.Tuple) and any(hits(e) for e in t.elts)
    body = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(hits(t) for t in n.targets)), key=lambda n: n.lineno)
    for n in body:
        n.col_offset = 0
    ns = dict(env or {})
    for n in body:
        exec(compile(ast.Module(body=[n], type_ignores=[]), str(path), "exec"), ns)
    missing = names - set(ns)
    assert not missing, f"{path.name}: หา {missing} ไม่เจอ"
    return ns


def hex_id(link: str) -> str:
    """สูตรของ 4.1 (สัญญาไฟล์ข้อ 1) · เทสต์คิดเองเพื่อเทียบเท่านั้น กล่องหลัง 4.1 ห้ามคิดเอง"""
    return hashlib.sha256(link.strip().strip("<>").strip().encode("utf-8")).hexdigest()[:10]


# ------------------------------------------------------------------ ชื่อสำนักข่าวที่ห้ามเอ่ย: หานอกลิงก์ (แบบ B/F) ไม่นับโดเมนของแหล่งอื่น
DOMAIN = re.compile(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")


def outlet_hits(text: str, banned: list) -> list:
    t = re.sub(r"https?://\S+|<[^<>\s]+>|\]\([^)]*\)", " ", text)
    hosts = [b.lower() for b in banned if DOMAIN.fullmatch(b)]
    found = [d for d in DOMAIN.findall(t) if any(d.lower() == h or d.lower().endswith("." + h) for h in hosts)]
    t = DOMAIN.sub(" ", t)  # ชื่อไฟล์/โดเมนของแหล่งอื่น เช่น assoc-gold.example.or.th ไม่ใช่การเอ่ยชื่อเว็บข่าว
    for b in banned:
        if DOMAIN.fullmatch(b):
            continue
        pat = rf"(?<![A-Za-z0-9]){re.escape(b)}(?![A-Za-z0-9])" if re.fullmatch(r"[ -~]+", b) else re.escape(b)
        if re.search(pat, t, re.I):
            found.append(b)
    return sorted(set(found))


# ================================================================== ของที่ใช้ร่วมทุกข่าว (โหลดครั้งเดียว)
TA = load(A / "ทดสอบ" / "ทดสอบ_คัดข่าว.py", "ชุดA")
FD = load(D / "ทดสอบ" / "ของปลอม.py", "ของปลอมD")
TF = load(F / "ทดสอบ" / "test_qc.py", "ชุดF")
sys.path.insert(0, str(E / "ทดสอบ"))
from สร้างกล่อง import POLISH_EXAMPLES, POLISH_PROMPT, WRITER_EXAMPLES, WRITER_PROMPT  # noqa: E402
from anvil import chatbox  # noqa: E402

FAKE_B = json.loads((B / "ทดสอบ" / "คำตอบปลอม.json").read_text(encoding="utf-8"))
C_IDS = json.loads((C / "ทดสอบ" / "ข้อมูล" / "รหัสข่าว.json").read_text(encoding="utf-8"))
CATS = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment",
        "geopolitics", "people"]
CPAGES = {}
for _f in sorted((C / "ทดสอบ" / "หน้าเว็บ").glob("*.txt")):
    CPAGES[_f.read_text(encoding="utf-8").partition("\n")[0].strip()] = _f
CNEW, DNEW = C / "ใหม่", D / "ใหม่"
FLOW1, FLOW2, FLOW3, FLOW4 = "เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน"
SENT = {"text": TA.SENT_HEAD}  # Note "ข่าวที่ส่งต่อแล้ว v2" ที่ 4.1 เขียนกลับ · ส่งต่อให้ข่าวถัดไปในรอบเดียวกัน (worker ส่ง Note กลับ Server)
BLOBS: dict = {}
canary = lambda prompt: re.search(r"## รหัสห้อง\n(\S+)", prompt).group(1)  # noqa: E731


def row(k, res, quote="", where="", value="", note=""):
    return {"รหัส": k, "ผล": res, "ค่าที่ถูก": value, "คำยกต้นทาง": quote, "ตำแหน่งต้นทาง": where, "วิธีตรวจ": "เทียบถ้อยคำกับต้นฉบับ",
            "หมายเหตุ": note}


def pick(k, pile, words="", cond="", why=""):
    return {"รหัส": k, "กอง": pile, "ถ้อยคำที่ใช้ได้": words or f"ข้อ {k}", "เงื่อนไข": cond, "เหตุผล": why}


# ================================================================== ข่าวแต่ละข่าว: คำตอบปลอมและสิ่งที่ต้องเจอ
class Forth:
    label = "12860144"
    trunk_web = None  # ทุกหน้าที่ชุด C เก็บไว้
    dig_web, dig_pages = {"pages": FD.PAGES}, FD.web_pages()
    price_web, has_prices = {"yahoo": FD.YAHOO}, True
    reach = ("T1", "B1-1", "P1", "R1", "R2", "R4")
    unsure_ok = ("T2", "T3", "T4")   # ไม่มีตัวเลขที่แรงพอ (วันที่ ปี) หรือมีแต่คำทั่วไป: โปรแกรมตัดสินไม่ได้ ต้องไม่ฟ้องว่าหาย
    told_why = ("T6", "T7", "P3")
    unused_n = 3
    core_r = "R4"

    def tags(self):
        return {"ใคร": ["FORTH"], "เรื่องอะไร": ["แผนธุรกิจของบริษัท"], "ตัวเลขหลัก": ["200", "12.00"],
                "คำหลัก": ["ซ่อมบำรุงอากาศยาน", "เพิ่มทุน"], "วันที่เหตุการณ์": "2026-12-04"}

    def a41(self):
        return TA.answer([4, 3, 4, 3, 2, 2, 4, 0], "ผ่าน", summary="FORTH ตั้งเป้ารายได้ธุรกิจซ่อมบำรุงอากาศยานปี 70 ที่ 200 ล้านบาท และเพิ่มทุนขายผู้ถือหุ้นเดิม",
                         events=["FORTH ตั้งเป้ารายได้ธุรกิจซ่อมบำรุงอากาศยานปี 70 ที่ 200 ล้านบาท",
                                 "FORTH เพิ่มทุนขายหุ้นให้ผู้ถือหุ้นเดิม"])

    def trunk(self, way, b22):
        ex2 = json.loads(re.search(r"```json\n(.+?)\n```", next((CNEW / "_ต้นแบบ" / "ตัวอย่าง").glob("ตัวอย่าง-2-*.md"))
                                   .read_text(encoding="utf-8"), re.S).group(1))
        subcats = [s.strip() for s in json.loads((CNEW / "_ต้นแบบ" / "หมวด.json").read_text(encoding="utf-8"))[way]["subcat"].split(",")]
        ex2["record"]["subcat"] = b22["subcat"] if b22["subcat"] in subcats else subcats[0]
        return ex2, list(CPAGES)  # ตัวอย่างที่ 2 ในคู่มือนักเจาะ (คำยก 9 ข้อตรงต้นฉบับจริง)

    def core_parts(self, T):
        # คำตอบปลอมของชุด D ทำไว้กับลำต้นปลอม (T1 "ในราคาหุ้นละ 12 บาท") · ที่นี่ใช้คำยกจากลำต้นจริงของขั้นก่อน
        q = "ราคาจองซื้อ (บาทต่อหุ้น) : 12.00"
        assert q in T["T1"]["คำยก"]
        return [FD.part("ตัวเลข", "เป้า 200 ล้านบาท", "ข่าวต้นทาง", "อยู่ที่ 200 ล้านบาท ในปี 70"), FD.part("เหตุการณ์", "PPO 12 บาท", "T1", q)]

    def sprout(self, a, T):
        for b in a["กิ่ง"]:  # กิ่ง B2 ของชุด D อ้างย่อหน้า T1 ของลำต้นปลอม · ที่นี่คัดจาก T1 จริง
            if b["ที่"] == "T1":
                b["คำจากลำต้น"] = "ราคาจองซื้อ 12.00 บาทต่อหุ้น"
        return a

    def r62(self, T, bdoc, pdoc, body):
        R = [{"รหัส": "R1", "ข้อความ": "ผู้บริหาร FORTH MRO ตั้งเป้ารายได้ปี 70 ที่ 200 ล้านบาท จากปีนี้ราว 100 ล้านบาท",
              "ผู้พูด": "นายสิทธิโชค อมตานนท์ ACCOUNTABLE MANAGER ของ FORTH MRO", "คำยก": "อยู่ที่ 200 ล้านบาท ในปี 70 จากปีนี้ที่คาดว่าจะมีรายได้อยู่ที่ 100 ล้านบาท",
              "ชนิด": "คาดการณ์", "กอง": "ข่าวต้นทางรายงาน", "ถ้อยคำที่ใช้ได้": "ผู้บริหาร FORTH MRO ตั้งเป้ารายได้ปี 2570 ที่ 200 ล้านบาท", "เงื่อนไข": ""},
             {"รหัส": "R2", "ข้อความ": "ผู้บริหารคาดว่าจะได้เงินเพิ่มทุนราว 300 ล้านบาท และจะใส่ใน FORTH MRO ทั้งหมด",
              "ผู้พูด": "ผู้บริหาร FORTH MRO ในคำสัมภาษณ์", "คำยก": "คาดว่าจะได้รับเงินเพิ่มทุนราว 300 ล้านบาท", "ชนิด": "คาดการณ์",
              "กอง": "ข่าวต้นทางรายงาน", "ถ้อยคำที่ใช้ได้": "ผู้บริหารคาดว่าจะได้เงินเพิ่มทุนราว 300 ล้านบาท", "เงื่อนไข": ""},
             {"รหัส": "R3", "ข้อความ": "ผู้บริหารมั่นใจว่าถ้าจองไม่เต็ม โครงการ MRO จะไม่ล่าช้า", "ผู้พูด": "ผู้บริหาร FORTH MRO ในคำสัมภาษณ์",
              "คำยก": "มั่นใจว่าจะไม่ส่งผลกระทบให้โครงการ MRO ต้องล่าช้าหรือสะดุดแต่อย่างใด", "ชนิด": "ความเห็น", "กอง": "ใช้โดยมีเงื่อนไข",
              "ถ้อยคำที่ใช้ได้": "ผู้บริหารยืนยันว่าโครงการจะไม่ล่าช้า แต่เอกสารสรุปสาระสำคัญของบริษัทเขียนว่าอาจล่าช้า", "เงื่อนไข": "ต้องวางคู่กับ T8"}]
        cut = [pick(k, "ผ่าน", T[k]["ข้อความ"]) for k in T if k != "T6"]
        cut.append(pick("T6", "ใช้โดยมีเงื่อนไข", T["T6"]["ข้อความ"], "เป็นประมาณการก่อนเคาะราคาสุดท้าย"))
        cut += [pick(x["รหัส"], "ผ่าน", x["ข้อความ"]) for x in bdoc["ข้อเท็จจริง"]]
        cut += [pick(x["รหัส"], "ผ่าน", x["ข้อความ"]) for x in pdoc["ข้อเท็จจริง"][:2]]
        cut += [pick(x["รหัส"], "ใช้โดยมีเงื่อนไข", x["ข้อความ"], "ราคาขยับไม่ได้ยืนยันว่าข่าวเป็นสาเหตุ") for x in pdoc["ข้อเท็จจริง"][2:]]
        A62 = {"port": "หลักฐาน", "record": {"แก่นข่าวสำรอง": "", "ข่าวต้นทาง": R,
                                              "ช่องว่างที่ห้ามเขียนเกิน": ["ยังไม่มีผลการจองและยอดเงินที่ได้จริง เพราะการจองเริ่มหลังวันข่าว"], "คัด": cut}}
        return R, A62

    def pre62(self, run62, R, A62, body):
        # ครั้งแรก: R ทุกข้อในกองข่าวต้นทางรายงานเป็นคาดการณ์ (กติกาย้ายไปใช้โดยมีเงื่อนไขหมด) → ต้องถูกตีกลับ ไม่ใช่ผ่านโดยหัวข้อว่าง
        r = run62(A62)
        check(r.error and "ชนิด ข้อเท็จจริง" in r.error and (r.result or {}).get("retry") is True,
              "C 6.2 R ที่เป็นคาดการณ์ทั้งหมด = ตีกลับให้ดึงเรื่องที่เกิดขึ้นแล้ว (เดิมผ่านโดยหัวข้อ ข่าวต้นทางรายงาน ว่าง)", str(r.error)[:300])
        R.append({"รหัส": "R4", "ข้อความ": "FORTH เสนอขายหุ้นเพิ่มทุน PPO ราคา 12 บาทต่อหุ้น เปิดจองซื้อวันที่ 8 ธ.ค. 69",
                  "ผู้พูด": "บมจ.ฟอร์ท คอร์ปอเรชั่น ตามที่ผู้บริหารให้สัมภาษณ์", "คำยก": "ที่ราคาเสนอขาย 12 บาทต่อหุ้น เปิดจองซื้อวันที่ 8 ธ.ค. 69",
                  "ชนิด": "ข้อเท็จจริง", "กอง": "ข่าวต้นทางรายงาน",
                  "ถ้อยคำที่ใช้ได้": "FORTH เสนอขายหุ้นเพิ่มทุนให้ผู้ถือหุ้นเดิมราคา 12 บาทต่อหุ้น เปิดจอง 8 ธ.ค. 2569", "เงื่อนไข": ""})

    def qc82(self, rec):
        rec["แกนข่าว"]["เกิดอะไรขึ้น"] = TF.core("ครบ", "สำหรับการเสนอขายหุ้นเพิ่มทุนแบบมอบอำนาจทั่วไป (PPO) จำนวนไม่เกิน 27.13 ล้านหุ้น",
                                                "FORTH เตรียมเสนอขายหุ้นเพิ่มทุนให้ผู้ถือหุ้นเดิม 27,131,783 หุ้น ราคา 12.00 บาทต่อหุ้น", "บอกเรื่องเพิ่มทุนและเป้ารายได้")
        rec["แกนข่าว"]["ทำไม"] = TF.core("ครบ", "เพื่อรองรับการลงทุนก่อสร้างศูนย์ซ่อมอากาศยานและขยายธุรกิจในกลุ่ม Enterprise",
                                         "แบบรายงานการเพิ่มทุนระบุว่าเงินจะใช้กับโครงการศูนย์ซ่อมบำรุงอากาศยานพาณิชย์ (MRO)", "มีวัตถุประสงค์ของเงิน")
        rec["แกนข่าว"]["ใครได้รับผลกระทบ"] = TF.core("ครบ", "", "ผู้ถือหุ้นที่มีที่อยู่รับเอกสารในสหรัฐอเมริกา ญี่ปุ่น สิงคโปร์ ฮ่องกง และออสเตรเลีย จะไม่ได้รับการจัดสรร",
                                                      "บอกผู้ถือหุ้นที่ได้และไม่ได้สิทธิ")
        rec["ข้อมูลใหม่ที่ใช้"] = [{"ข้อมูล": "วันจองและอัตราส่วน", "รหัส": "T2", "มาจาก": "ผลเจาะ", "บทความว่า": "เปิดจองและชำระเงินวันที่ 8–15 ธ.ค. 2569",
                                   "มีประโยชน์": "มาก", "เหตุผล": "ผู้ถือหุ้นต้องรู้กำหนดจอง"},
                                  {"ข้อมูล": "รายได้รวมปี 2568", "รหัส": "B1-1", "มาจาก": "ผลกิ่ง", "บทความว่า": "FORTH รายงานรายได้รวมปี 2568 ที่ 9,850 ล้านบาท",
                                   "มีประโยชน์": "มาก", "เหตุผล": "ให้ผู้อ่านเทียบขนาดเป้า 200 ล้านบาท"}]
        rec["เบื้องหลัง"] = {"ผล": "มี", "บทความว่า": "ที่ประชุมวิสามัญผู้ถือหุ้นวันที่ 11 พ.ย. 2569 อนุมัติการจัดสรรหุ้นเพิ่มทุนแบบ PPO", "เหตุผล": "มีที่มาของการเพิ่มทุน"}
        rec["ผลกระทบ"] = {"ผล": "มี", "บทความว่า": "บริษัทอาจต้องทบทวนแผนหรือหาแหล่งเงินอื่น และแผนอาจล่าช้า", "เหตุผล": "บอกความเสี่ยงถ้าจองไม่เต็ม"}
        rec["ข้อมูลหาย"] = [{"ขั้น": "ร่างแรก", "ข้อมูล": "ประมาณการเงินเพิ่มทุน 350.00–455.81 ล้านบาท", "รหัส": "T6",
                             "ไฟล์ก่อนหน้าว่า": "ประมาณว่าบริษัทจะได้เงินราว 350.00–455.81 ล้านบาท", "ผลต่อข่าว": "ผู้อ่านไม่เห็นว่าเงินที่ได้ต่ำกว่าที่บริษัทเคยประมาณ"}]
        rec["คะแนน"] = {"แกนข่าว": {"คะแนน": 5, "เหตุผล": "ครบทั้งเกิดอะไร ทำไม ใครได้เสีย"}, "ข้อมูลใหม่": {"คะแนน": 4, "เหตุผล": "ใช้ข้อมูลทางการและรายได้รวม"},
                        "เบื้องหลัง": {"คะแนน": 4, "เหตุผล": "มีมติผู้ถือหุ้น"}, "ผลกระทบ": {"คะแนน": 4, "เหตุผล": "บอกความเสี่ยงล่าช้า"},
                        "ไม่หายระหว่างทาง": {"คะแนน": 4, "เหตุผล": "หายแค่ข้อที่นักเขียนบอกเหตุผล"}}
        rec["สรุป"] = "บทความเก็บแกนข่าวจากข่าวต้นทางและข้อมูลทางการที่เจาะมาได้ครบ เสียแค่ประมาณการเงินเพิ่มทุนที่นักเขียนเลือกไม่ใช้"


class Gold:
    """ข่าวปลอมจากเว็บที่สอง · คำตอบปลอมของชุด B (คำตอบปลอม.json) · ชุด C (test_ลำต้น AG · test_ตรวจ R3 A3) · ชุด D (ของปลอม.py GOLD)
    ที่เขียนเองที่นี่: คะแนน 4.1 · ผลตรวจ 6.1 · กองของ B1-1 · บทความ (คำตอบปลอม/) · คำตอบกรรมการ 8.2"""
    label = "เว็บอื่น-01"
    dig_web, dig_pages = {"pages": FD.GOLD_PAGES}, FD.web_pages(FD.GOLD_PAGES)
    price_web, has_prices = {"offline": True}, False  # ราคาทองโลกดึงไม่ได้ (เน็ตปิด) → ไม่มีรหัส P แต่ข่าวเดินต่อ (สัญญาข้อ 5.5)
    reach = ("T1", "T2", "T3", "T4", "B1-1", "R1")
    unsure_ok = ()
    told_why = ("T5",)
    unused_n = 1
    core_r = "R1"

    def tags(self):
        return {"ใคร": ["ทองคำ", "สมาคมค้าทองคำ"], "เรื่องอะไร": ["ราคาทองและโลหะมีค่า"], "ตัวเลขหลัก": ["300"],
                "คำหลัก": ["ทองคำแท่ง"], "วันที่เหตุการณ์": "2026-12-04"}

    def a41(self):
        return TA.answer([4, 3, 5, 3, 1, 1, 4, 0], "ผ่าน", summary="ราคาทองคำแท่งในประเทศรอบแรกวันที่ 4 ธ.ค. 2569 ขึ้น 300 บาท ตามราคาทองโลกที่ฟื้นหลังดอลลาร์อ่อน",
                         events=["ราคาทองคำแท่งในประเทศประกาศรอบแรก 4 ธ.ค. 2569 ขึ้น 300 บาท"])

    def trunk(self, way, b22):
        ns = pick_from(C / "ทดสอบ" / "test_ลำต้น.py", {"GOLD1", "GOLD2", "AG"})
        return ns["AG"], [ns["GOLD1"], ns["GOLD2"]]

    def core_parts(self, T):
        # คำตอบปลอมของชุด D (GOLD) ทำไว้กับลำต้นปลอมของชุด D · ที่นี่คัดคำยกจากลำต้นจริงของชุด C
        q1, q2 = "ขายออกบาทละ 59,850.00 บาท", T["T2"]["คำยก"]
        assert q1 in T["T1"]["คำยก"]
        return [FD.part("ตัวเลข", "ขายออก 59,850 บาท", "T1", q1), FD.part("ตัวเลข", "ขึ้น 300 บาท", "T2", q2),
                FD.part("สาเหตุ", "ทองโลกฟื้นหลังดอลลาร์อ่อน", "ข่าวต้นทาง", "ตามราคาทองคำในตลาดโลกที่ฟื้นตัวขึ้นหลังดอลลาร์อ่อนค่า")]

    def sprout(self, a, T):
        for b in a["กิ่ง"]:
            if b["ที่"] == "T1":
                assert b["คำจากลำต้น"] in T["T1"]["ข้อความ"], b
        return a

    def r62(self, T, bdoc, pdoc, body):
        ns = pick_from(C / "ทดสอบ" / "test_ตรวจ.py", {"R3", "A3"}, {"pickx": pick, "t3": list(T.values())})
        A62 = ns["A3"]
        A62["record"]["แก่นข่าวสำรอง"] = ""  # มีใบแก่นข่าวของชุด D แล้ว (ชุด C เทสต์ 6.2 โดยไม่มีกรุ๊ป 4–5)
        A62["record"]["คัด"] += [pick(x["รหัส"], "ผ่าน", x["ข้อความ"]) for x in bdoc["ข้อเท็จจริง"]]
        A62["record"]["คัด"] += [pick(x["รหัส"], "ผ่าน", x["ข้อความ"]) for x in pdoc["ข้อเท็จจริง"]]
        return A62["record"]["ข่าวต้นทาง"], A62

    def pre62(self, run62, R, A62, body):
        pass

    def qc82(self, rec):
        rec["แกนข่าว"]["เกิดอะไรขึ้น"] = TF.core("ครบ", "ทองคำแท่งรับซื้อบาทละ 59,700 บาท ขายออกบาทละ 59,850 บาท",
                                                "ทองคำแท่งรับซื้อบาทละ 59,700 บาท ขายออกบาทละ 59,850 บาท", "บอกราคาประกาศและส่วนที่ขึ้น")
        rec["แกนข่าว"]["ทำไม"] = TF.core("ครบ", "ตามราคาทองคำในตลาดโลกที่ฟื้นตัวขึ้นหลังดอลลาร์อ่อนค่า",
                                         "ราคาทองโลกขึ้น 0.8% ไปที่ 2,710.40 ดอลลาร์ต่อออนซ์", "มีตัวเลขทองโลกเป็นเหตุ")
        rec["แกนข่าว"]["ใครได้รับผลกระทบ"] = TF.core("บางส่วน", "", "คนที่ถือทองคำแท่งขายคืนได้ราคาสูงขึ้น ส่วนคนที่จะซื้อต้องจ่ายแพงขึ้น",
                                                      "บอกคนถือและคนจะซื้อ ไม่บอกร้านทอง")
        rec["ข้อมูลใหม่ที่ใช้"] = [{"ข้อมูล": "ราคาทองโลก", "รหัส": "T3", "มาจาก": "ผลเจาะ", "บทความว่า": "ราคาทองโลกขึ้น 0.8% ไปที่ 2,710.40 ดอลลาร์ต่อออนซ์",
                                   "มีประโยชน์": "มาก", "เหตุผล": "ข่าวต้นทางไม่มีตัวเลขทองโลก"},
                                  {"ข้อมูล": "ราคาเฉลี่ยเดือน พ.ย.", "รหัส": "B1-1", "มาจาก": "ผลกิ่ง", "บทความว่า": "ราคาขายออกเฉลี่ยของเดือน พ.ย. 2569 อยู่ที่บาทละ 59,120 บาท",
                                   "มีประโยชน์": "มาก", "เหตุผล": "ให้ผู้อ่านเห็นว่าราคาวันนี้สูงกว่าค่าเฉลี่ยแค่ไหน"}]
        rec["เบื้องหลัง"] = {"ผล": "มี", "บทความว่า": "ราคาขายออกเฉลี่ยของเดือน พ.ย. 2569 อยู่ที่บาทละ 59,120 บาท", "เหตุผล": "มีฐานเทียบเดือนก่อน"}
        rec["ผลกระทบ"] = {"ผล": "มี", "บทความว่า": "คนที่ถือทองคำแท่งขายคืนได้ราคาสูงขึ้น", "เหตุผล": "บอกผลต่อคนถือทอง"}
        rec["ข้อมูลหาย"] = [{"ขั้น": "ร่างแรก", "ข้อมูล": "ราคาทองรูปพรรณขายออก 60,650 บาท", "รหัส": "T5",
                             "ไฟล์ก่อนหน้าว่า": "ทองรูปพรรณ 96.5% ขายออกบาทละ 60,650 บาท", "ผลต่อข่าว": "คนจะซื้อทองรูปพรรณไม่รู้ราคาที่ต้องจ่าย"}]
        rec["คะแนน"] = {"แกนข่าว": {"คะแนน": 4, "เหตุผล": "ครบเกิดอะไรและทำไม ผู้ได้เสียบางส่วน"}, "ข้อมูลใหม่": {"คะแนน": 4, "เหตุผล": "มีทองโลกและค่าเฉลี่ยเดือน"},
                        "เบื้องหลัง": {"คะแนน": 3, "เหตุผล": "มีฐานเทียบเดือนก่อน"}, "ผลกระทบ": {"คะแนน": 3, "เหตุผล": "บอกคนถือทอง"},
                        "ไม่หายระหว่างทาง": {"คะแนน": 4, "เหตุผล": "หายแค่ราคาทองรูปพรรณที่นักเขียนบอกเหตุผล"}}
        rec["สรุป"] = "บทความเก็บราคาประกาศจากข่าวต้นทางและเติมตัวเลขทองโลกกับค่าเฉลี่ยเดือนที่เจาะมาได้ เสียแค่ราคาทองรูปพรรณที่นักเขียนเลือกไม่ใช้"


CASES = {c.label: c for c in (Forth(), Gold())}


# ================================================================== วิ่งหนึ่งข่าว
def run(case) -> tuple[int, int]:
    W.checks.clear()
    OUT = RES / case.label
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    n = [0]

    def job(tag: str) -> Path:
        n[0] += 1
        return OUT / f"{n[0]:02d}-{tag.split()[0]}"

    def summary() -> tuple[int, int]:
        bad = [w for ok, w in W.checks if not ok]
        lines = [f"ข่าว {case.label} (รหัส {NID}) · ผ่าน {len(W.checks) - len(bad)} / {len(W.checks)} ข้อ", ""]
        lines += [("✓ " if ok else "✗ ") + w for ok, w in W.checks]
        (RES / f"ผลทดสอบ-{case.label}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n" + lines[0])
        for w in bad:
            print("✗", w)
        return len(W.checks) - len(bad), len(W.checks)

    class Stop(Exception):
        pass

    def stop(res, what):
        print(f"\n!! หยุดที่ {what}: {res.error}\n   โฟลเดอร์งาน {res.job}")
        check(False, f"วิ่งผ่าน {what}", str(res.error)[:500])
        raise Stop

    # ---------------------------------------------------------------- ข้อมูลเริ่มต้น: ชิ้นจากกรุ๊ปหาข่าว (เว็บไหนก็ได้) เข้า 4.1
    src = A / "ทดสอบ" / "ข้อมูล" / case.label
    [card_f] = [f for f in src.iterdir() if f.suffix == ".md" and not f.name.startswith("_")]
    CARD = card_f.read_bytes()
    data0 = json.loads((src / "_data-1.json").read_text(encoding="utf-8"))
    NID = hex_id(data0["values"]["url"])
    CARD_NAME = f"ข่าวต้นทาง-{NID}.md"
    card_body = CARD.decode("utf-8").split("## เนื้อข่าว", 1)[1]
    sender = (re.search(r"^- ผู้ส่ง:\s*(.+)$", CARD.decode("utf-8"), re.M) or [None, ""])[1].strip()
    start = Piece({card_f.name: CARD}, data0, "กรุ๊ปหาข่าว")
    stages: list[tuple[str, Piece]] = []  # ทุกชิ้นหลัง 4.1 → ตรวจรอยต่อเรื่องเว็บข่าวทีเดียวตอนท้าย
    ids_seen: list[tuple[str, str]] = []  # (ที่ไหน, รหัส) → รหัสต้องเหมือนกันตั้งแต่ 4.1 ถึง QC
    print(f"\n########## ข่าว {case.label} · ใบข่าว {card_f.name} · รหัสที่ควรได้ {NID}")
    try:
        return _run(case, job, stop, summary, src, card_f, CARD, CARD_NAME, card_body, sender, data0, NID, start, stages, ids_seen, OUT)
    except Stop:
        return summary()


def _run(case, job, stop, summary, src, card_f, CARD, CARD_NAME, card_body, sender, data0, NID, start, stages, ids_seen, OUT):
    # ================================================================== เฝ้า 1 · A 4.1ก ติดป้าย → 4.1ค เทียบเรื่องซ้ำ → 4.1ข ให้คะแนน
    # (แบ่ง 2 โต๊ะ 4 ธ.ค. · แผนป้ายข่าว 5 ธ.ค.) 4.1ก: อ่านข่าว จดเหตุการณ์และป้าย (รุมได้) · 4.1ค: คิดรหัส ดึงข่าวใน Note ที่ป้ายตรง
    # จดทันทีพร้อมป้าย · 4.1ข: ให้คะแนน คิดรหัสซ้ำแล้วเทียบ เปลี่ยนชื่อใบข่าว ทำ _คัดข่าว
    print("== เฝ้า 1 · A 4.1ก อ่านข่าว ติดป้าย → 4.1ค เทียบเรื่องซ้ำ → 4.1ข ให้คะแนน")
    full = case.a41()  # คำตอบรวมแบบ 4.1 เดิม → แยกช่องให้แต่ละโต๊ะ
    at = {"record": {"เรื่องโดยย่อ": full["record"]["เรื่องโดยย่อ"], "เหตุการณ์ในข่าว": full["record"]["เหตุการณ์ในข่าว"],
                     "ป้าย": case.tags()}, "port": "ติดป้ายแล้ว"}
    a1 = {"record": {k: full["record"][k] for k in ("เรื่องเดียวกับ", "มีอะไรใหม่")}, "port": "ไม่ซ้ำ"}
    a2 = {"record": {k: full["record"][k] for k in ("คะแนน", "เทรนด์ที่ตรง")}, "port": full["port"]}
    tag_box, desk1 = A / "ใหม่" / "4.1ก อ่านข่าว ติดป้าย", A / "ใหม่" / "4.1ค เทียบเรื่องซ้ำ"
    ports1 = ["ไม่ซ้ำ", "ซ้ำ", "พักงาน"]
    prior = re.findall(r"\[([0-9a-f]{10})\]", SENT["text"])
    r = W.form_box(job("4.1ก"), tag_box, "4.1ก อ่านข่าว ติดป้าย", start, "ข่าว", ["ติดป้ายแล้ว", "พักงาน"], at)
    if r.error:
        stop(r, "A 4.1ก")
    check(r.port == "ติดป้ายแล้ว", "A 4.1ก ส่งทาง ติดป้ายแล้ว", r.port)
    pT, job1 = r.one(), r.job
    check(pT.data.get("folder") == NID and pT.files.get(card_f.name) == CARD and f"_ป้ายข่าว-{NID}.json" in pT.files,
          f"A 4.1ก ส่งโฟลเดอร์ {NID}/ ใบข่าวชื่อเดิมตรงทุกไบต์ + _ป้ายข่าว", str(sorted(pT.files)))
    r = W.form_box(job("4.1ค"), desk1, "4.1ค เทียบเรื่องซ้ำ", pT, "ข่าว", ports1, a1,
                   notes={SENT_NAME: SENT["text"]}, editable_notes=(SENT_NAME,))
    if r.error:
        stop(r, "A 4.1ค")
    check(r.port == "ไม่ซ้ำ", "A 4.1ค ส่งทาง ไม่ซ้ำ", r.port)
    if prior:
        check(f"ทั้งหมด {len(prior)} ข่าว" in r.before["prompt"],
              f"A 4.1ค นับข่าวที่ผ่านเช็กแล้วก่อนหน้าครบ {len(prior)} ข่าว (ตัวดึงยื่นเฉพาะข่าวที่ป้ายตรง)", r.before["prompt"][-400:])
    pK = r.one()
    check(pK.data.get("folder") == NID and pK.files.get(card_f.name) == CARD and f"_เช็กซ้ำ-{NID}.json" in pK.files
          and not any(n.startswith("_ป้ายข่าว-") for n in pK.files),
          f"A 4.1ค ส่งโฟลเดอร์ {NID}/ ใบข่าวชื่อเดิมตรงทุกไบต์ + _เช็กซ้ำ (ไม่ส่ง _ป้ายข่าว ต่อ)", str(sorted(pK.files)))
    sent_after = (r.job / "_note" / f"{SENT_NAME}.md").read_text(encoding="utf-8")
    check(f"[{NID}]" in sent_after and " :: ป้าย: ใคร=" in sent_after.rstrip("\n").splitlines()[-1]
          and sent_after.startswith(SENT["text"].rstrip("\n")),
          f"A 4.1ค จดข่าวลง Note \"{SENT_NAME}\" ต่อท้ายของเดิมทันที พร้อมป้าย (ก่อนให้คะแนน)", sent_after[-300:])
    SENT["text"] = sent_after
    r2 = W.form_box(job("4.1ค-ซ้ำ"), desk1, "4.1ค เทียบเรื่องซ้ำ", pT, "ข่าว", ports1, a1,
                    notes={SENT_NAME: sent_after}, editable_notes=(SENT_NAME,))
    check(r2.error and r2.error.startswith("before:") and "ผ่านเช็กซ้ำไปแล้ว" in r2.error and r2.before.get("retry") is False,
          "A 4.1ค ข่าวลิงก์เดียวกันเข้ามาอีก = หยุดก่อนเรียก AI (Note จดไว้แล้ว)", str(r2.error or r2.port)[:200])
    r = W.form_box(job("4.1ข"), A / "ใหม่" / "4.1 บก.คัดข่าว", "4.1ข บก.คัดข่าว · ให้คะแนน", pK, "ข่าว",
                   ["ผ่าน", "ตกรอบ", "พักงาน"], a2, notes={"ลำดับเทรนด์": TA.NOTE_EMPTY})
    if r.error:
        stop(r, "A 4.1ข")
    check(r.port == "ผ่าน", "A 4.1ข ส่งทาง ผ่าน", r.port)
    check("ข่าวที่ผ่านเช็กซ้ำไปแล้วใน" not in r.before["prompt"], "A 4.1ข ไม่เห็นรายการข่าวที่ผ่านเช็กแล้ว (ให้คะแนนอย่างเดียว)")
    pA = r.one()
    placed = (job1 / "in" / "ข่าว" / "_data-1.json").read_bytes()  # ค่าติดชิ้นของกรุ๊ปหาข่าวที่ worker วางเป็นไฟล์ (ไม่ใช่ใบข่าว)
    W.contract("A 4.1ข", NID, Piece({"_data-1.json": placed}, None), pA)
    check(pA.files.get(CARD_NAME) == CARD and card_f.name not in pA.files and not any(n.startswith(("_เช็กซ้ำ-", "ใบเช็กซ้ำ-", "_data-1b")) for n in pA.files),
          f"A 4.1ข ใบข่าว {card_f.name} ไปต่อเป็น {CARD_NAME} ตรงทุกไบต์ ชื่อเดิมและไฟล์ของ 4.1ค ไม่ไปต่อ", str(sorted(pA.files)))
    kad = json.loads(pA.text(f"_คัดข่าว-{NID}.json"))
    ids_seen.append(("A 4.1ข _คัดข่าว", kad.get("ข่าว")))
    check(kad.get("ข่าว") == NID == hex_id(kad.get("ลิงก์ข่าว", "")), f"A 4.1ข รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว ({NID})", str(kad.get("ข่าว")))
    check(list(kad) == KAD_KEYS, "A 4.1ข _คัดข่าว มีช่องครบตามสัญญา เรียงตามลำดับ (ลิงก์ข่าว เว็บต้นทาง ไฟล์เดิม ชื่อที่ห้ามเอ่ย … เรื่องเดียวกับ มีอะไรใหม่)",
          str(list(kad)))
    check(kad["ไฟล์เดิม"] == card_f.name and kad["เว็บต้นทาง"] == data0["values"]["url"].split("/")[2].removeprefix("www."),
          "A 4.1ข _คัดข่าว จด ไฟล์เดิม และ เว็บต้นทาง", f"{kad['ไฟล์เดิม']} {kad['เว็บต้นทาง']}")
    BANNED = kad["ชื่อที่ห้ามเอ่ย"]
    check(sender and sender in BANNED, f"A 4.1ข ชื่อที่ห้ามเอ่ย มีผู้ส่งในใบข่าว ({sender})", str(BANNED))
    check(kad.get("ผู้อ่านเป้าหมาย") and kad.get("title"), "A 4.1ข _คัดข่าว มี ผู้อ่านเป้าหมาย และ title", str(kad)[:200])
    check((pA.data.get("values") or {}).get("title"), "A 4.1ข ชิ้นที่ส่งต่อมี values.title ให้ตู้ 4.2 อ่านหัวข่าว", str(pA.data)[:200])

    # ⊘ / 🗂 ตู้ 4.2 / ส่งไป เฝ้า 2 → รับ · ข่าวคัดแล้ว v2: เกตส่งต่อชิ้นทั้งชิ้น (items + data) ไม่แก้
    print("== เฝ้า 2 · B 2.1 บก.กลุ่มผู้อ่าน → 2.2 บก.ตั้งประเด็น")
    fb = FAKE_B[case.label]
    r = W.form_box(job("2.1"), B / "ใหม่" / "2.1 บก.กลุ่มผู้อ่าน", "2.1 บก.กลุ่มผู้อ่าน", pA, "ข้อเสนอข่าว",
                   ["ข้อเสนอพร้อมคำถามผู้อ่าน", "พักงาน"], fb["2.1"])
    if r.error:
        stop(r, "B 2.1")
    p21 = r.one()
    check(all(f"ข้อมูลดิบ/{k}" in p21.files and p21.files[f"ข้อมูลดิบ/{k}"] == b for k, b in pA.files.items()),
          "B 2.1 ไฟล์ของเฝ้า 1 ทุกไฟล์อยู่ใน ข้อมูลดิบ/ ตรงทุกไบต์ (รวม _คัดข่าว)")
    check(kad["ผู้อ่านเป้าหมาย"] in p21.text(f"ใบงานผู้อ่าน-{NID}.md"), "B 2.1 ใบงานผู้อ่านใช้ผู้อ่านเป้าหมายจาก _คัดข่าว")
    r = W.form_box(job("2.2"), B / "ใหม่" / "2.2 บก.ตั้งประเด็น", "2.2 บก.ตั้งประเด็น", p21, "ข้อเสนอ", ["ใบงาน", "พักงาน"], fb["2.2"])
    if r.error:
        stop(r, "B 2.2")
    p22 = r.one()
    check(all(f"ข้อเสนอเดิม/{k}" in p22.files and p22.files[f"ข้อเสนอเดิม/{k}"] == b for k, b in p21.files.items()),
          "B 2.2 ไฟล์ของ 2.1 ทุกไฟล์อยู่ใน ข้อเสนอเดิม/ ตรงทุกไบต์")
    ws = p22.text(f"ใบงาน-{NID}.md")
    heads = [h.rstrip("\r") for h in re.findall(r"^#{1,2} .+$", ws, re.M)]  # text ที่เครื่องรับงานเขียน = บรรทัดลงท้าย \r\n
    want = [f"# ใบงานตั้งประเด็น v3 — {NID}", "## หมวด", "## ผู้อ่านหลัก", "## คำถามลำต้น", "## สิ่งที่ต้องยืนยันจากต้นทาง",
            "## ทิศที่น่าแตกกิ่ง", "## ข้อมูลตั้งต้นจากข่าว", "## ข้อจำกัดและสถานะ", "## ไฟล์ที่ส่งต่อ"]
    check(heads == want, "B 2.2 หัวข้อใบงาน v3 ตรงสัญญาทุกตัวอักษร", " | ".join(heads))
    check(kad["ลิงก์ข่าว"] in ws, "B 2.2 ใบงานใช้ลิงก์ข่าวจาก _คัดข่าว")

    print("== เฝ้า 3 · ⑂ แยกหมวด → C นักเจาะลำต้น")
    way = W.switch_way(p22, "หมวดเจาะ", CATS)
    check(way == fb["2.2"]["record"]["หมวดเจาะ"], f"⑂ แยกหมวด ส่งไปทาง {way} (ตามที่ 2.2 ตั้ง ไม่ปนกับไฟล์ .json อื่นในชิ้น)")
    holders = [k for k, b in p22.files.items() if k.endswith(".json") and "หมวดเจาะ" in json.loads(b.decode("utf-8-sig"))]
    check(holders == [f"_หมวดเจาะ-{NID}.json"], "มีไฟล์เดียวในชิ้นที่มีช่อง หมวดเจาะ", str(holders))
    num = {c: i for i, c in enumerate(CATS, 1)}[way]
    trunk_box = C / "ใหม่" / f"3.{num} นักเจาะ · {way}"
    ans3, pages3 = case.trunk(way, fb["2.2"]["record"])
    r = W.form_box(job(trunk_box.name), trunk_box, trunk_box.name, p22, "ใบงาน", ["ผลเจาะ", "พักงาน"], ans3, runner="C",
                   web_pages=[{"url": u, "seen": "เปิดอ่าน"} for u in pages3])
    if r.error:
        stop(r, "C ลำต้น")
    p3 = r.one()
    W.contract("C ลำต้น", NID, p22, p3)
    facts = json.loads(p3.text(f"_ข้อเท็จจริงลำต้น-{NID}.json"))
    ids_seen.append(("C ลำต้น _ข้อเท็จจริงลำต้น", facts.get("ข่าว")))
    bad = [f"{x['รหัส']}={x['ตรวจคำยก']}" for x in facts["ข้อเท็จจริง"] if x["ตรวจคำยก"] != "ตรง"]
    check(not bad, f"C ลำต้น คำยกตรงต้นฉบับทุกข้อ ({len(facts['ข้อเท็จจริง'])} ข้อ)", " ".join(bad))
    T = {x["รหัส"]: x for x in facts["ข้อเท็จจริง"]}

    # ================================================================== เฝ้า 3 · D กรุ๊ป 4 แก่นข่าว v2 → กรุ๊ป 5 กิ่ง v2
    print("== เฝ้า 3 · D 4.1 → 4.2 → 4.3 แก่นข่าว")
    check(C_IDS.get(case.label) == NID and NID in {FD.FORTH_ID, FD.GOLD},
          f"รหัสที่ 4.1 คิด ({NID}) = รหัสในข้อมูลทดสอบของชุด C และ D (คำตอบปลอมของชุดอื่นใช้ได้)", str(C_IDS.get(case.label)))

    def dstep(k, label, piece, port_in, ports, rec, web=None, web_pages=None):
        r = W.form_box(job(label), DNEW / label, label, piece, port_in, ports,
                       lambda before, j: {"port": ports[0], "record": rec(before["prompt"]) if callable(rec) else rec},
                       web=web, web_pages=web_pages)
        if r.error:
            stop(r, f"D {k}")
        check(r.port == ports[0], f"D {k} ส่งทาง {ports[0]}", r.port)
        nxt = r.one()
        W.contract(f"D {k}", NID, piece, nxt)
        return r, nxt

    def core_rec(code_canary):
        a = FD.core_answer(NID, code_canary)
        a["ส่วนประกอบ"] = case.core_parts(T)
        return a

    r41, p41 = dstep("4.1", "4.1 นักข่าวบอกแก่นข่าว", p3, "ผลเจาะ", ["ส่งต่อ", "พักงาน"], lambda p: core_rec(canary(p)))
    r42, p42 = dstep("4.2", "4.2 ผิดจากที่คาดไหม", p41, "รับ", ["ส่งต่อ", "พักงาน"], lambda p: FD.expect_answer(NID, canary(p)))
    check(r41.before["prompt"].count(canary(r41.before["prompt"])) and "_ห้องแก่น" not in r42.before["prompt"],
          "D 4.2 ห้องความคาดหมายไม่เห็นคำตอบของห้องแก่น")

    def editor(prompt):
        a = FD.editor_answer(NID)
        a["ส่วนประกอบ"] = case.core_parts(T)
        voters = [r_["ห้อง"] for r_ in json.loads(prompt.split("\n", 1)[1])["ห้อง"] if r_["ข้อเสนอ"].get("แก่น")]
        a["ห้องที่หนุน"] = voters[:1]
        a["คู่ที่ตัดสิน"] = [{"ก": voters[0], "ข": voters[1], "ความสัมพันธ์": "เสริมกัน", "คำที่ชี้": a["ส่วนประกอบ"][0]["ข้อความ"].split()[-2]}] \
            if len(voters) == 2 else []
        return a

    r43, p43 = dstep("4.3", "4.3 บก.ชั่งน้ำหนักแก่นข่าว", p42, "รับ", ["แก่นข่าว", "พักงาน"], editor)
    card = json.loads(p43.text(f"_แก่นข่าว-{NID}.json"))
    check(all(k in card for k in ("แก่น", "เปลี่ยนอะไร", "ให้ใคร", "ส่วนประกอบ", "ผิดจากที่คาด")), "D 4.3 _แก่นข่าว มีช่องครบตามสัญญา")
    check(all(x.get("ตรวจคำยก") == "ตรง" for x in card["ส่วนประกอบ"]), "D 4.3 คำยกของส่วนประกอบแก่นข่าวเจอในต้นฉบับจริงของลำต้นและข่าวต้นทาง",
          str([(x.get("รหัส"), x.get("ตรวจคำยก")) for x in card["ส่วนประกอบ"]]))
    check(not outlet_hits(card["แก่น"] + " " + p43.text(f"ใบแก่นข่าว-{NID}.md"), BANNED), "D 4.3 แก่นข่าวไม่เอ่ยชื่อที่ห้ามเอ่ย")

    print("== เฝ้า 3 · D 5.1 → 5.6 กิ่ง")
    r51, p51 = dstep("5.1", "5.1 แตกกิ่ง", p43, "แก่นข่าว", ["ส่งตัดแต่งกิ่ง", "พักงาน"], lambda p: case.sprout(FD.sprout_answer(NID), T))
    r52, p52 = dstep("5.2", "5.2 ตัดแต่งกิ่ง", p51, "รับ", ["ส่งค้นกิ่ง", "พักงาน"], lambda p: FD.prune_answer(NID))
    r53, p53 = dstep("5.3", "5.3 นักเจาะกิ่ง", p52, "รับ", ["ผลกิ่ง", "พักงาน"], lambda p: FD.dig_answer(NID),
                     web=case.dig_web, web_pages=case.dig_pages)
    r54, p54 = dstep("5.4", "5.4 เลือกหุ้นก่อนดูราคา", p53, "รับ", ["ล็อกรายชื่อ", "พักงาน"], lambda p: FD.market_answer(NID))
    r = W.python_box(job("5.5"), DNEW / "5.5 ดึงราคาจริง", "ดึงราคา.py", "5.5 ดึงราคาจริง", p54, "รับ", ["ราคา", "พักงาน"], web=case.price_web)
    if r.error or r.port != "ราคา":
        stop(r, "D 5.5")
    p55 = r.one("ราคา")
    W.contract("D 5.5", NID, p54, p55)
    r = W.python_box(job("5.6"), DNEW / "5.6 รวมผลกิ่ง", "รวมผลกิ่ง.py", "5.6 รวมผลกิ่ง", p55, "รับ", ["รวมผลกิ่ง", "พักงาน"])
    if r.error or r.port != "รวมผลกิ่ง":
        stop(r, "D 5.6")
    p56 = r.one("รวมผลกิ่ง")
    W.contract("D 5.6", NID, p55, p56)
    md = p56.text(f"รวมผลกิ่ง-{NID}.md")
    check(all(h in md for h in ("## ข้อเท็จจริงใหม่ที่ตรวจแล้ว", "## รอดูเมื่อถึงวัน", "## ช่องว่างที่ห้ามเขียนเกิน")),
          "D 5.6 รวมผลกิ่งมี 3 รายการตามสัญญา")
    bdoc = json.loads(p56.text(f"_ข้อเท็จจริงกิ่ง-{NID}.json"))
    pdoc = json.loads(p56.text(f"_ราคา-{NID}.json"))
    bfacts, pfacts = bdoc["ข้อเท็จจริง"], pdoc["ข้อเท็จจริง"]
    ids_seen += [("D 5.3 _ข้อเท็จจริงกิ่ง", bdoc.get("ข่าว")), ("D 5.5 _ราคา", pdoc.get("ข่าว"))]
    check(bfacts and all(re.fullmatch(r"B\d+-\d+", x["รหัส"]) for x in bfacts), "D รหัสกิ่งเป็น B<กิ่ง>-<n>", str([x["รหัส"] for x in bfacts]))
    if case.has_prices:
        check(pfacts and all(re.fullmatch(r"P\d+", x["รหัส"]) for x in pfacts), "D รหัสราคาเป็น P<n>", str([x["รหัส"] for x in pfacts]))
    else:
        check(pfacts == [] and pdoc.get("สถานะ") != "compared", "D 5.5 ดึงราคาไม่ได้ (เน็ตปิด) = ไม่มีรหัส P แต่ข่าวเดินต่อถึง 5.6",
              str(pdoc)[:200])

    # ================================================================== เฝ้า 3 · C กรุ๊ป 6 ตรวจตัวเลขและหลักฐาน v2
    print("== เฝ้า 3 · C 6.1 นักตรวจตัวเลข → 6.2 บก.คัดหลักฐาน")

    def src_file(doc: dict, fact: dict) -> str:
        files = doc["แหล่ง"].get(fact.get("แหล่ง") or "", {}).get("ไฟล์ต้นฉบับ") or []
        return files[0] if isinstance(files, list) and files else (files or "")

    ALL_IDS = [*T, *[x["รหัส"] for x in bfacts], *[x["รหัส"] for x in pfacts]]
    rows = [row(k, "ตรง", x["คำยก"], src_file(facts, x)) for k, x in T.items()]
    rows += [row(x["รหัส"], "ตรง", x["คำยก"], src_file(bdoc, x)) for x in bfacts]
    rows += [row(x["รหัส"], "ตรง", x["คำยก"], src_file(pdoc, x)) for x in pfacts]
    A61 = {"port": "ตรวจแล้ว", "record": {"ข้อสรุป": "ตัวเลขทุกข้อตรงกับต้นฉบับที่ดึงมา", "ผลตรวจ": rows}}
    r = W.form_box(job("6.1"), CNEW / "6.1 นักตรวจตัวเลข", "6.1 นักตรวจตัวเลข", p56, "ผลกิ่ง", ["ตรวจแล้ว", "พักงาน"], A61, runner="C",
                   web_pages=[{"url": u, "seen": "เปิดอ่าน"} for u in CPAGES])
    if r.error:
        stop(r, "C 6.1")
    check(all(k in r.before.get("prompt", "") for k in ALL_IDS), f"C 6.1 คำสั่งบอกรหัสครบทุกตัวจากลำต้น กิ่ง ราคา ({len(ALL_IDS)})",
          str([k for k in ALL_IDS if k not in r.before.get("prompt", "")]))
    p61 = r.one()
    W.contract("C 6.1", NID, p56, p61)
    v61 = json.loads(p61.text(f"_ผลตรวจตัวเลข-{NID}.json"))
    check(set(v61) == set(ALL_IDS), "C 6.1 _ผลตรวจตัวเลข มีทุกรหัส T B P", str(sorted(set(ALL_IDS) ^ set(v61))))
    moved = {k: (v["ผล"], v.get("กติกาย้าย")) for k, v in v61.items() if v["ผล"] != "ตรง"}
    check(not moved, "C 6.1 คำยกของรหัส B และ P (ไฟล์ของชุด D) ยืนยันได้ในต้นฉบับของชิ้น", str(moved)[:600])

    R, A62 = case.r62(T, bdoc, pdoc, card_body)

    def run62(answer):
        return W.form_box(job("6.2"), CNEW / "6.2 บก.คัดหลักฐาน", "6.2 บก.คัดหลักฐาน", p61, "ตรวจแล้ว", ["หลักฐาน", "พักงาน"], answer, runner="C")

    case.pre62(run62, R, A62, card_body)
    for x in R:
        assert x["คำยก"] in card_body, x["รหัส"]
    r = run62(A62)
    if r.error:
        stop(r, "C 6.2")
    p62 = r.one()
    W.contract("C 6.2", NID, p61, p62)
    pick_md = p62.text(f"ผลคัดหลักฐาน-{NID}.md")
    heads = [h.rstrip("\r") for h in re.findall(r"^#{1,2} .+$", pick_md, re.M)]
    want = [f"# ผลคัดหลักฐาน v2 — {NID}", "## แก่นข่าว", "## ผ่าน", "## ข่าวต้นทางรายงาน", "## ใช้โดยมีเงื่อนไข", "## จากกิ่ง",
            "## ตัดเพราะผิด", "## ช่องว่างที่ห้ามเขียนเกิน", "## ไฟล์ในแพ็ก"]
    check(heads == want, "C 6.2 หัวข้อผลคัดหลักฐาน v2 ตรงสัญญาทุกตัวอักษร", " | ".join(heads))
    piles = json.loads(p62.text(f"_หลักฐาน-{NID}.json"))
    need = set(ALL_IDS) | {x["รหัส"] for x in R}
    check(need <= set(piles), "C 6.2 _หลักฐาน มีกองของทุกรหัส T B P R", str(sorted(need - set(piles))))
    check(card["แก่น"] in pick_md, "C 6.2 หัวข้อ แก่นข่าว มาจากใบแก่นข่าวของชุด D")
    check(any(x["รหัส"] in pick_md for x in bfacts) and "## จากกิ่ง" in pick_md, "C 6.2 ข้อเท็จจริงกิ่ง (ชุด D) อยู่ในกองจากกิ่ง")
    news_part = re.split(r"\n## ", pick_md.split("## ข่าวต้นทางรายงาน", 1)[1], maxsplit=1)[0]
    check(f"**{case.core_r}**" in news_part, f"C 6.2 หัวข้อ ข่าวต้นทางรายงาน มีแกนข่าว ({case.core_r}) ไม่ว่าง")
    rdoc = json.loads(p62.text(f"_ข้อเท็จจริงข่าวต้นทาง-{NID}.json"))
    ids_seen.append(("C 6.2 _ข้อเท็จจริงข่าวต้นทาง", rdoc.get("ข่าว")))
    s1 = rdoc["แหล่ง"]["S1"]
    check(s1.get("url") == kad["ลิงก์ข่าว"] and s1.get("ไฟล์ต้นฉบับ") == [f"ข้อมูลดิบ/{CARD_NAME}"],
          f"C 6.2 แหล่งของรหัส R = ลิงก์ข่าวจาก _คัดข่าว + ไฟล์ ข้อมูลดิบ/{CARD_NAME}", str(s1)[:300])
    check(not re.search(r"(?i)yahoo|เว็บข่าว", pick_md), "C 6.2 ผลคัดหลักฐานไม่เอ่ยชื่อเว็บผู้ให้ราคา และไม่เรียกราคาว่าเว็บข่าว")
    check(not re.search(r"(?i)yahoo", p62.text(f"รวมผลกิ่ง-{NID}.md")), "D 5.6 รวมผลกิ่งไม่เอ่ยชื่อเว็บผู้ให้ราคา")
    hit = outlet_hits(pick_md.split("## ไฟล์ในแพ็ก")[0], BANNED)
    check(not hit, "C 6.2 ส่วนที่นักเขียนอ่านในผลคัดหลักฐานไม่มีคำใน ชื่อที่ห้ามเอ่ย", ", ".join(hit))
    stages += [("A 4.1", pA), ("B 2.1", p21), ("B 2.2", p22), ("C ลำต้น", p3), ("D 4.1", p41), ("D 4.2", p42), ("D 4.3", p43),
               ("D 5.1", p51), ("D 5.2", p52), ("D 5.3", p53), ("D 5.4", p54), ("D 5.5", p55), ("D 5.6", p56), ("C 6.1", p61), ("C 6.2", p62)]

    # ================================================================== เฝ้า 4 · E นักเขียนและนักเกลา GPT v2 (ทางก๊อปวาง)
    print("== เฝ้า 4 · E 📋 รวมโจทย์ นักเขียน v2 → วางคำตอบ → 📋 นักเกลา v2 → วางคำตอบ")

    def as_packet(piece: Piece, trace="tr_ทดสอบทั้งสาย") -> dict:
        for name, b in piece.files.items():
            BLOBS[hashlib.sha256(b).hexdigest()] = b
        return {"items": piece.items(), "data": piece.data, "trace": trace}

    def chat_box(tag: str, piece: Piece, prompt_file: Path, examples: list, answer_md: Path) -> tuple[Piece, str, bytes, str]:
        """📋 รวมโจทย์ (chatbox.make_zip / prompt ตัวจริง แทนแค่ตัวอ่านคลัง) → 📝 วางคำตอบ (chatbox.answer_file ตัวจริง)"""
        pkt = as_packet(piece)
        team = prompt_file.read_text(encoding="utf-8")
        refs = []
        for x in examples:
            b = (E / "ใหม่" / "ตัวอย่าง" / x).read_bytes()
            h = hashlib.sha256(b).hexdigest()
            BLOBS[h] = b
            refs.append({"name": x, "sha256": h, "size": len(b)})
        chatbox.blobs = types.SimpleNamespace(Missing=KeyError, read=lambda f, sha: BLOBS[sha])
        chatbox._team_gate = lambda f, j: {"text": team, "examples": refs}
        chatbox._packets = lambda f, j: [pkt]
        zb = chatbox.make_zip(None, [pkt], chatbox.team_head(None, {}))
        text, story = chatbox.prompt(None, {"trace": pkt["trace"]})
        d = job(tag)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{story}.zip").write_bytes(zb)
        (d / "ข้อความที่ส่งAPI.txt").write_text(text, encoding="utf-8")
        name, body = chatbox.answer_file(story, answer_md.read_text(encoding="utf-8"))
        (d / "คำตอบที่วาง.md").write_text(body, encoding="utf-8")
        return Piece({name: body.encode("utf-8")}, {"folder": story}, tag), text, zb, story

    draft, wtext, wzip, story = chat_box("6.5 รวมโจทย์นักเขียน", p62, WRITER_PROMPT, WRITER_EXAMPLES, FAKE / f"ร่างนักเขียน-{NID}.md")
    ids_seen.append(("E 📋 ชื่อเรื่องของ chatbox", story))
    with zipfile.ZipFile(io.BytesIO(wzip)) as z:
        names = z.namelist()
        same = all(z.read(k) == b for k, b in p62.files.items())
        zcard = [k for k in names if k.rsplit("/", 1)[-1] == CARD_NAME]
        zcard_ok = bool(zcard) and all(z.read(k) == CARD for k in zcard)
    check(same and all(k in names for k in p62.files), f"E 6.5 zip มีไฟล์แพ็ก v2 ครบ {len(p62.files)} ไฟล์ ตรงทุกไบต์")
    check(zcard_ok, f"E 6.5 zip มีใบข่าว {CARD_NAME} ตรงทุกไบต์", str(zcard))
    size = len(wtext.encode("utf-8"))
    check(size <= chatbox.PROMPT_MAX, f"E ข้อความทาง API ของแพ็ก v2 ยาว {size:,} ไบต์ ไม่เกิน PROMPT_MAX {chatbox.PROMPT_MAX:,}")
    left = re.search(r"\(ไฟล์ที่ไม่ได้แนบ: (.+)\)", wtext)
    check(not left, "E ทาง API แนบไฟล์ข้อความของแพ็กครบ (ไม่มีไฟล์ใหญ่เกิน FILE_MAX)", left.group(1)[:300] if left else "")
    for f in (f"ผลคัดหลักฐาน-{NID}.md", f"ใบแก่นข่าว-{NID}.md", f"รวมผลกิ่ง-{NID}.md", f"_หลักฐาน-{NID}.json", f"ข้อมูลดิบ/{CARD_NAME}"):
        check(f"=== ไฟล์: {f} ===" in wtext or f"=== ไฟล์: {NID}/{f} ===" in wtext, f"E นักเขียนเห็น {f} ในข้อความ")
    # ชื่อที่ห้ามเอ่ยในข้อความที่ส่งนักเขียน: มีได้เฉพาะในไฟล์ภายในที่ต้องมีชื่อนั้นเอง (ใบข่าว · _คัดข่าว · รายละเอียดข่าวที่ยกเนื้อข่าว ·
    # ไฟล์ข้างชิ้น · ต้นฉบับดิบ) · ไฟล์ที่กล่อง v2 เรียบเรียงให้นักเขียนอ่าน ต้องไม่มี (สัญญาข้อ 6)
    sections = re.split(r"^=== ไฟล์: (.+?) ===$", wtext, flags=re.M)
    internal = re.compile(r"(^|/)(ข่าวต้นทาง-|_คัดข่าว-|_data-|รายละเอียดข่าว-|ใบคะแนนข่าว-)|(^|/)ต้นฉบับ/")
    leaks = {}
    for k in range(1, len(sections) - 1, 2):
        nm, body = sections[k], sections[k + 1]
        hit = outlet_hits(body, BANNED)
        if hit:
            leaks[nm] = hit
    bad_leaks = {k: v for k, v in leaks.items() if not internal.search(k)}
    print("    ชื่อที่ห้ามเอ่ยในข้อความที่ส่งนักเขียน (ไฟล์ภายใน):", {k: v for k, v in leaks.items() if internal.search(k)})
    check(not bad_leaks, "E ข้อความที่ส่งนักเขียน: ไฟล์ที่กล่อง v2 เรียบเรียงไม่มีคำใน ชื่อที่ห้ามเอ่ย (มีได้แค่ในใบข่าวและไฟล์ภายใน)",
          json.dumps(bad_leaks, ensure_ascii=False)[:500])
    check(list(draft.files) == [f"บทความ/{NID}.md"], "E คำตอบที่วางเป็น บทความ/<id>.md ไฟล์เดียว (chatbox.answer_file)", str(list(draft.files)))
    final, ptext, pzip, story2 = chat_box("7.5 รวมโจทย์นักเกลา", draft, POLISH_PROMPT, POLISH_EXAMPLES, FAKE / f"ฉบับเกลา-{NID}.md")
    ids_seen.append(("E 📋 นักเกลา", story2))
    check(f"=== ไฟล์: บทความ/{NID}.md ===" in ptext and "## ข้อที่ไม่ได้ใช้" in ptext, "E นักเกลาได้ร่าง (มีส่วนข้อที่ไม่ได้ใช้ให้ตัด)")
    art = final.text(f"บทความ/{NID}.md")
    check("## ข้อที่ไม่ได้ใช้" not in art, "E ฉบับเกลาไม่มีส่วนข้อที่ไม่ได้ใช้")
    hit = sorted(set(outlet_hits(draft.text(f"บทความ/{NID}.md"), BANNED)) | set(outlet_hits(art, BANNED)))
    check(not hit, "E ร่างและฉบับเกลาไม่มีคำใน ชื่อที่ห้ามเอ่ย (นอกลิงก์)", ", ".join(hit))

    # ================================================================== เฝ้า 4 · F กรุ๊ป 8 QC
    print("== เฝ้า 4 · F 8.1 ตรวจครบ → 8.2 กรรมการ QC → 8.3 ทำหน้าผลตรวจ QC")
    TF.OUT = OUT / "F_งาน"  # job82 ของชุด F เขียนโฟลเดอร์งานใต้ TF.OUT · ให้อยู่ในชุด G ไม่ไปเขียนในชุด F
    STATIONS = [  # (ป้าย, รหัสกล่อง, โรงงาน, ชิ้นที่ได้รับ, ชิ้นที่ทำออก, ช่องออก, token ปลอม)
        ("4.1ก อ่านข่าว ติดป้าย", "b_a41", FLOW1, start, pT, "ติดป้ายแล้ว", 4000),
        ("4.1ค เทียบเรื่องซ้ำ", "b_a41c", FLOW1, pT, pK, "ไม่ซ้ำ", 3000),
        ("4.1ข บก.คัดข่าว · ให้คะแนน", "b_a41b", FLOW1, pK, pA, "ผ่าน", 7000),
        ("2.1 บก.กลุ่มผู้อ่าน", "b_b21", FLOW2, pA, p21, "ข้อเสนอพร้อมคำถามผู้อ่าน", 30000),
        ("2.2 บก.ตั้งประเด็น", "b_b22", FLOW2, p21, p22, "ใบงาน", 35000),
        (trunk_box.name, "b_c3x", FLOW3, p22, p3, "ผลเจาะ", 120000),
        ("4.1 นักข่าวบอกแก่นข่าว", "b_d41", FLOW3, p3, p41, "ส่งต่อ", 20000),
        ("4.2 ผิดจากที่คาดไหม", "b_d42", FLOW3, p41, p42, "ส่งต่อ", 15000),
        ("4.3 บก.ชั่งน้ำหนักแก่นข่าว", "b_d43", FLOW3, p42, p43, "แก่นข่าว", 15000),
        ("5.1 แตกกิ่ง", "b_d51", FLOW3, p43, p51, "ส่งตัดแต่งกิ่ง", 25000),
        ("5.2 ตัดแต่งกิ่ง", "b_d52", FLOW3, p51, p52, "ส่งค้นกิ่ง", 20000),
        ("5.3 นักเจาะกิ่ง", "b_d53", FLOW3, p52, p53, "ผลกิ่ง", 90000),
        ("5.4 เลือกหุ้นก่อนดูราคา", "b_d54", FLOW3, p53, p54, "ล็อกรายชื่อ", 10000),
        ("5.5 ดึงราคาจริง", "b_d55", FLOW3, p54, p55, "ราคา", 0),
        ("5.6 รวมผลกิ่ง", "b_d56", FLOW3, p55, p56, "รวมผลกิ่ง", 0),
        ("6.1 นักตรวจตัวเลข", "b_c61", FLOW3, p56, p61, "ตรวจแล้ว", 40000),
        ("6.2 บก.คัดหลักฐาน", "b_c62", FLOW3, p61, p62, "หลักฐาน", 45000),
    ]

    def items_of(piece: Piece) -> list:
        as_packet(piece)
        return piece.items()

    def path_steps(lane: str) -> list:
        """เส้นทาง 🧭 แบบ lineage._walk (เก่าสุดก่อน) ของบทความที่เข้า QC
        api   = 🔌 6.3 / 🔌 7.3 เป็นกล่องที่มีงาน → เดินย้อนถึงเฝ้า 1 ได้
        paste = ทางก๊อปวางหลัง ANVIL ข้อ 258: คำตอบที่วางมี origin.packet = ชิ้นที่รออยู่ที่เกต → _walk ใส่ขั้น "paste"
                แล้วเดินต่อผ่านกล่อง 📋 รวมโจทย์ ถึงเฝ้า 1 (เทสต์ของ Server: tests/test_chatbox.py)
        paste-old = คำตอบที่วางก่อนข้อ 258 (origin มีแค่ gate) → _walk จบที่ "start" ตรงเกตนั้น"""
        if lane == "paste-old":
            return [{"kind": "start", "flow": FLOW4, "run_id": "r_test", "gate": "7.6 📝 วางคำตอบ · นักเกลา v2",
                     "items": items_of(final), "trace": "tr_ทดสอบทั้งสาย", "packet": "pk_final"}]
        steps = []
        for k, (label, bid, flow, got, made, port, tok) in enumerate(STATIONS):
            if k and STATIONS[k - 1][2] != flow:
                steps.append(TF.cross(items_of(got), inbox={FLOW2: "รับ · ข่าวคัดแล้ว v2", FLOW3: "รับ · ใบงาน v2"}[flow]))
                steps[-1].update({"flow": flow, "from_flow": STATIONS[k - 1][2]})
            steps.append(TF.box(label, bid, flow, items_of(made), items_of(got), tok, port))
        steps.append(TF.cross(items_of(p62), inbox="รับ · ผลเจาะ v2"))
        if lane == "paste":
            steps.append(TF.box("6.5 📋 รวมโจทย์ · นักเขียน v2", "b_e65", FLOW4, items_of(p62), items_of(p62), 0, "โจทย์"))
            steps.append(TF.paste("6.6 📝 วางคำตอบ · นักเขียน v2", items_of(draft)))
            steps.append(TF.box("7.5 📋 รวมโจทย์ · นักเกลา v2", "b_e75", FLOW4, items_of(draft), items_of(draft), 0, "โจทย์"))
            steps.append(TF.paste("7.6 📝 วางคำตอบ · นักเกลา v2", items_of(final)))
            return steps
        steps.append(TF.box("6.3 🔌 ChatGPT API · นักเขียน v2", "b_e63", FLOW4, items_of(draft), items_of(p62), 60000, "ผลงาน"))
        steps.append(TF.box("7.3 🔌 ChatGPT API · นักเกลา v2", "b_e73", FLOW4, items_of(final), items_of(draft), 15000, "ผลงาน"))
        return steps

    def qc81(lane: str):
        root = job(f"8.1-{lane}")
        items = items_of(final)
        steps = path_steps(lane)
        TF.BLOBS.update(BLOBS)  # put_inputs และ fake_server ของชุด F อ่านไบต์จากคลังของมันเอง
        in_dir = TF.put_inputs(root, "รับงานตรวจ", items, NID)
        out = root / "out"
        TF.QC1.main(fetch=TF.fake_server(steps, items), in_dir=in_dir, out_dir=out)
        return steps, out

    steps_api, out81 = qc81("api")
    q, qf = TF.qc1_of(out81)
    ids_seen.append(("F 8.1 _QCครบ ช่อง ข่าว", q.get("ข่าว")))
    check(qf.name == f"_QCครบ-{NID}-v2.json" and q.get("รหัสข่าวมาจาก", "").startswith("อ่านจาก _คัดข่าว-"),
          f"F 8.1 อ่านรหัสข่าวจาก _คัดข่าว (ไม่คิดเอง) ไฟล์ _QCครบ-{NID}-v2.json", f"{qf.name} · {q.get('รหัสข่าวมาจาก')}")
    check(q.get("ลิงก์ข่าว") == kad["ลิงก์ข่าว"] and q.get("เว็บต้นทาง") == kad["เว็บต้นทาง"] and q.get("ชื่อที่ห้ามเอ่ย") == [b for b in BANNED if len(b) >= 3],
          "F 8.1 ลิงก์ข่าว เว็บต้นทาง ชื่อที่ห้ามเอ่ย ตรงกับ _คัดข่าว ของ 4.1", f"{q.get('ลิงก์ข่าว')} {q.get('ชื่อที่ห้ามเอ่ย')}")
    qcard = [f for f in (out81 / "ตรวจแล้ว").rglob("*") if f.is_file() and f.name == CARD_NAME]
    check(qcard and all(f.read_bytes() == CARD for f in qcard), f"F 8.1 หาใบข่าวบนเส้นทางเจอเป็น {CARD_NAME} ตรงทุกไบต์ (ไฟล์ใน ทางเดิน/)",
          str([f.relative_to(out81).as_posix() for f in (out81 / "ตรวจแล้ว").rglob("*ข่าว*") if f.is_file()]))
    check((q["สาย"], q["แพ็ก"]) == ("v2", "v2"), "F 8.1 (ทาง API) รู้ว่าเป็นสาย v2 แพ็ก v2", f"{q['สาย']} {q['แพ็ก']}")
    check(q["ขั้นที่ขาด"] == [], "F 8.1 (ทาง API) หาไฟล์ครบทุกขั้นจากเส้นทาง", str(q["ขั้นที่ขาด"]))
    ids = {x["รหัส"]: x for x in q["รหัสข้อเท็จจริง"]["รายการ"]}
    check(set(ALL_IDS) | {x["รหัส"] for x in R} <= set(ids), "F 8.1 ตามรหัสข้อเท็จจริงได้ครบ T B P R จากแพ็กจริง",
          str(sorted((set(ALL_IDS) | {x["รหัส"] for x in R}) - set(ids))))
    print("    ผลตามรหัส:", {k: v["ผล"] for k, v in ids.items()})
    for k in case.reach:
        check(ids.get(k, {}).get("ผล") in ("ถึง", "บางส่วน"), f"F 8.1 {k} ถึงบทความ", str(ids.get(k)))
    for k in case.unsure_ok:
        check(ids.get(k, {}).get("ผล") in ("ถึง", "บางส่วน", "ตรวจด้วยโปรแกรมไม่ได้") and not ids[k].get("หายที่"),
              f"F 8.1 {k} ไม่ถูกฟ้องว่าหายทั้งที่อยู่ในบทความ", str(ids.get(k)))
    for k in case.told_why:
        check("บอกเหตุผล" in str(ids.get(k, {}).get("หายที่", "")), f"F 8.1 {k} ไม่ถึง และรู้ว่านักเขียนบอกเหตุผลไว้", str(ids.get(k))[:300])
    check(not q["ชื่อสำนักข่าวหลุด"] or all(x.get("ความแรง") != "แน่" for x in q["ชื่อสำนักข่าวหลุด"]), "F 8.1 ไม่มีชื่อสำนักข่าวหลุดในบทความ",
          str(q["ชื่อสำนักข่าวหลุด"])[:300])
    check(q["ชื่อสำนักข่าวหลุด"] == [], "F 8.1 ไม่รายงานชื่อใน ชื่อที่ห้ามเอ่ย เลยแม้แต่ข้อที่ไม่แน่ (ผู้ส่ง ชื่อเว็บ โดเมน)",
          str(q["ชื่อสำนักข่าวหลุด"])[:300])
    check(q["ลิงก์"]["ไม่มีในแพ็ก"] == [], "F 8.1 ลิงก์ในบทความมีอยู่ในแพ็กทุกลิงก์", str(q["ลิงก์"]))
    check(len(q["ข้อที่ไม่ได้ใช้"]["รายการ"]) == case.unused_n and not q["ข้อที่ไม่ได้ใช้"]["ส่วนนี้หลุดในบทความ"],
          f"F 8.1 อ่านส่วนข้อที่ไม่ได้ใช้ของร่างแรกได้ {case.unused_n} ข้อ และไม่หลุดในฉบับเกลา", str(q["ข้อที่ไม่ได้ใช้"])[:300])
    print("    สรุปสั้น:", q["สรุปสั้น"])

    steps_paste, out81p = qc81("paste")
    qp = TF.qc1_of(out81p)[0] if (out81p / "ตรวจแล้ว").exists() else None
    print("    ทางก๊อปวาง:", qp["สรุปสั้น"] if qp else "พักงาน")
    check(qp is not None and (qp["สาย"], qp["แพ็ก"]) == ("v2", "v2") and qp["ขั้นที่ขาด"] == [] and qp["ข่าว"] == NID,
          "F 8.1 (ทางก๊อปวาง หลัง ANVIL ข้อ 258) เดินผ่านเกต 📝 ถึงแพ็กผลเจาะ: สาย v2 แพ็ก v2 ไม่มีขั้นขาด รหัสเดียวกัน",
          str(qp and (qp["สาย"], qp["แพ็ก"], qp["ขั้นที่ขาด"], qp["ข่าว"])))
    pids = {x["รหัส"]: x["ผล"] for x in (qp or {}).get("รหัสข้อเท็จจริง", {}).get("รายการ", [])}
    check(pids == {k: v["ผล"] for k, v in ids.items()}, "F 8.1 ทางก๊อปวางให้ผลตามรหัสเท่ากับทาง API", str(pids)[:300])
    check(qp is not None and len(qp["ข้อที่ไม่ได้ใช้"]["รายการ"]) == case.unused_n,
          f"F 8.1 ทางก๊อปวางเจอร่างแรกของนักเขียน (ส่วนข้อที่ไม่ได้ใช้ {case.unused_n} ข้อ)", str((qp or {}).get("ข้อที่ไม่ได้ใช้"))[:300])

    steps_old, out81o = qc81("paste-old")
    held = list((out81o / "พักงาน").rglob("*.md")) if (out81o / "พักงาน").exists() else []
    qo = TF.qc1_of(out81o)[0] if (out81o / "ตรวจแล้ว").exists() else None
    check(qo is None and held and "ข้อ 258" in held[0].read_text(encoding="utf-8"),
          "F 8.1 คำตอบที่วางก่อน ANVIL ข้อ 258 (เส้นทางจบที่เกต) = พักงานพร้อมเหตุผล ไม่ออกรายงานผิด",
          (qo or {}).get("สรุปสั้น", "ไม่มีใบพักงาน"))

    # 8.2 กรรมการ QC (คำตอบปลอม · คำยกคัดจากบทความและไฟล์จริง) · 8.3 ทำหน้า
    job82 = TF.job82("ทั้งสาย", out81)
    before = TF.rules(job82, "before")
    check("error" not in before, "F 8.2 before ผ่าน (ได้ _QCครบ และไฟล์ทางเดิน)", str(before.get("error"))[:300])
    check(CARD_NAME in json.dumps(before, ensure_ascii=False), f"F 8.2 แนบใบข่าว {CARD_NAME} ให้กรรมการ (ชื่อที่ 8.1 หาได้)",
          str(before.get("attach"))[:300])
    a = TF.good_v2()
    case.qc82(a["record"])
    res82 = TF.answer(job82, a)
    if not check("error" not in res82 and res82.get("port") == "ผลQC", "F 8.2 คำตอบกรรมการผ่านกติกา ส่งทาง ผลQC", str(res82.get("error"))[:500]):
        return summary()
    res_dir = job("8.2-ผล")
    TF.write_result(job82, res82, res_dir)
    src81 = next((out81 / "ตรวจแล้ว").iterdir())
    files81 = [TF.blob(f.relative_to(src81).as_posix(), f.read_bytes()) for f in sorted(src81.rglob("*")) if f.is_file()]
    d82 = res_dir / NID
    files82 = [TF.blob(f.relative_to(d82).as_posix(), f.read_bytes()) for f in sorted(d82.rglob("*")) if f.is_file()]
    check(all(any(x["name"] == y["name"] and x["sha256"] == y["sha256"] for y in files82) for x in files81),
          "F 8.2 ส่งต่อไฟล์ที่ 8.1 ส่งมาครบตรงทุกไบต์")
    qc2 = next(d82.glob("_QC-*.json"), None)
    ids_seen.append(("F 8.2 ชื่อไฟล์ _QC", qc2.name.split("-")[1] if qc2 else None))
    steps83 = steps_api + [TF.box("8.1 ตรวจครบ", "b_qc81", FLOW4, files81, items_of(final), 0, "ตรวจแล้ว"),
                           TF.box("8.2 กรรมการ QC", "b_qc82", FLOW4, files82, files81, 15000, "ผลQC")]
    root83 = job("8.3")
    in83 = TF.put_inputs(root83, "รับ", files82, NID)
    page = TF.QC3.main(fetch=TF.fake_server(steps83, files82), in_dir=in83, out_dir=root83 / "out")[0]
    html = page.read_text(encoding="utf-8")
    data = json.loads(re.search(r'<script id="data" type="application/json">([\s\S]*?)</script>', html).group(1))
    ids_seen += [("F 8.3 หน้า QC data.news", data.get("news")), ("F 8.3 ชื่อหน้า", page.name.split("-")[1])]
    check(data["news"] == NID and data["lanes"][0]["สาย"] == "v2", f"F 8.3 ทำหน้า QC ของข่าว {NID} สาย v2 ({page.name}, {len(html):,} ตัวอักษร)")
    shutil.copyfile(page, RES / page.name)
    print("    คะแนนรวม:", json.loads(qc2.read_text(encoding="utf-8")).get("คะแนนรวม") if qc2 else None)

    # ================================================================== รอยต่อเรื่อง "ข่าวมาจากเว็บไหนก็ได้" ทุกขั้น
    print("== รอยต่อ: ใบข่าว ชื่อไฟล์ และรหัสข่าวตลอดสาย")
    for stage, pc in stages:
        names = list(pc.files)
        cards = [k for k in names if k.rsplit("/", 1)[-1] == CARD_NAME]
        other = [k for k in names if re.search(r"(^|/)ข่าวต้นทาง-", k) and k.rsplit("/", 1)[-1] != CARD_NAME]
        oldn = [k for k in names if OLD_SITE in k.lower() or k.rsplit("/", 1)[-1] == card_f.name]
        check(cards and all(pc.files[k] == CARD for k in cards) and not other and not oldn and (pc.data or {}).get("folder") == NID,
              f"{stage}: ใบข่าว {CARD_NAME} ตรงทุกไบต์ ({len(cards)} ที่) · ไม่มีชื่อไฟล์เว็บเดิม/ชื่อเดิม · โฟลเดอร์ {NID}/",
              f"ใบข่าว {cards} อื่น {other} ชื่อเก่า {oldn[:4]}")
    qnames = [f.relative_to(out81).as_posix() for f in out81.rglob("*") if f.is_file()]
    qnames += [f.relative_to(res_dir).as_posix() for f in res_dir.rglob("*") if f.is_file()] + [page.name]
    oldq = [k for k in qnames if OLD_SITE in k.lower() or k.rsplit("/", 1)[-1] == card_f.name]
    check(not oldq, "E/F: ชื่อไฟล์ของบทความ QC และหน้า QC ไม่มีชื่อเว็บเดิม/ชื่อใบข่าวเดิม", str(oldq[:6]))
    diff = [(w, i) for w, i in ids_seen if i != NID]
    check(not diff, f"รหัสข่าว {NID} เหมือนกันตั้งแต่ 4.1 ถึง QC ({len(ids_seen)} จุด: _คัดข่าว ไฟล์ข้อเท็จจริง chatbox _QCครบ _QC หน้า QC)",
          str(diff))
    return summary()


# ================================================================== เลือกข่าว
if __name__ == "__main__":
    want = sys.argv[1:] or list(CASES)
    unknown = [w for w in want if w not in CASES]
    if unknown:
        sys.exit(f"ไม่รู้จักข่าว {unknown} · เลือกได้: {', '.join(CASES)}")
    for old in RES.glob("ผลทดสอบ-*.txt"):
        if old.stem.removeprefix("ผลทดสอบ-") in want:
            old.unlink()
    total = [run(CASES[w]) for w in want]
    print("\n== รวม: " + " · ".join(f"{w} ผ่าน {a}/{b}" for w, (a, b) in zip(want, total)))
    sys.exit(0 if all(a == b for a, b in total) else 1)
