"""กติกาของกล่อง "2.0ข ด่านขนาด" (เฝ้า 2 · กรุ๊ป 2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)

6 ธ.ค. 2569 ขั้น 2 ของ work/เฝ้า123_วางทฤษฎี_5ธค/แผนลงผัง.md (แผนเต็ม work/เฝ้า2_ด่านขนาด_6ธค/แผนขั้น2.md)
AI คัดตัวเลขที่ขยับของข่าวครั้งเดียว (รุ่น 4) แล้วแต่ละกลุ่มเลือกรหัสตัวเลข · ตัวเลขแต่ละตัวตอบคำถามปิด (มีอะไรขยับ · ราคาตลาดการเงิน · ถึงใคร · ยกคำตัวเลข · % · ค่าก่อน/หลัง · ขึ้นหรือลง · ช่วงเวลา · เกิดแล้วไหม · ตัดสินใจทำแล้วไหม · ใหม่ไหม) · ไม่ตัดสิน
โปรแกรมตัดสินทีละกลุ่ม = decide() ของแล็บ 24.9 (ขนาด.py) ที่ถูก 86% เก็บกลุ่มดีครบ 15/15 · ไม่ถามข้อ "วัด" (AI ตอบไม่นิ่ง)
  ตก: คำยกไม่อยู่ในข่าว · ไม่มีอะไรขยับ · ยังไม่เกิดและไม่มีผู้มีอำนาจตัดสินใจทำ · ตัดสินใจทำแล้วแต่ยังไม่เกิดและไม่บอกขนาด
      · เรื่องเก่า · ราคาตลาดรายวันไม่มีตัวเลขหรือขยับน้อยกว่า LINE %
  แยกสถานะ (6 ธ.ค.): AI ตอบ เกิดแล้ว · ตัดสินใจทำแล้ว แยกกัน โปรแกรมรวม (status()) · ตอบหลายแถวต่อรหัสได้ โปรแกรมเลือก (choose_row())
      รุ่นก่อนอยู่ที่ ../../สำรอง/2.0ข_ก่อนแยกสถานะ/
  รุ่น 3 (6 ธ.ค. · แก้ 5 ข้อที่ติดไว้): ตกเพิ่ม: ไม่ถึงคนทั่วไปจำนวนมากหรือนักลงทุน (เดิมวัดจากคนไทย · เลิกแล้ว 17 ธ.ค.) · คงไว้เท่าเดิม · (อ่าน % จากคำยก ถอดออก 7 ธ.ค.: ไปอ่าน "ทองคำ (96.5%)" เป็นการขยับ)
      รุ่นก่อนอยู่ที่ ../../สำรอง/2.0ข_ก่อนแก้5ข้อ/
  รุ่น 4 (7 ธ.ค.): คัดตัวเลขครั้งเดียว กลุ่มเลือกด้วยรหัส · รุ่น 3 อยู่ที่ ../../สำรอง/2.0ข_รุ่น3/

ANVIL รัน `python ด่านขนาด.rules.py before|after <โฟลเดอร์งาน>`
ขาเข้า: ชิ้นงานจาก 2.0ก (ไฟล์เฝ้า 1 ทุกไฟล์ + _กลุ่มผู้อ่าน-<รหัส>.json)
ขาออก: ชิ้นงานโฟลเดอร์ <รหัส>/ = ไฟล์ขาเข้าทุกไฟล์ (from · values ส่งต่อ) + ใบด่านขนาด-<รหัส>.md (ให้คนอ่าน ทุกกลุ่มพร้อมเหตุผล)
        + ทางผ่าน: _ผู้อ่าน-<รหัส>.json {"ข่าว", "ผู้อ่านเป้าหมาย", "ทางเงิน": [กลุ่มที่ผ่าน], "ไม่ผ่าน": [...], "เส้น %"}
          ผู้อ่านเป้าหมาย = กลุ่มแรกที่ผ่าน (2.0ก เรียงจากโดนแรงสุด) · 2.1 2.2 อ่านไฟล์นี้แทนช่อง ผู้อ่านเป้าหมาย ใน _คัดข่าว
ทาง: ผ่าน → 2.1 ทุกข่าว (รอบแก้ 1 · 7 ธ.ค. คุณTop: ด่านมีที่เดียวคือเฝ้า 1 · เฝ้า 2 หาผู้อ่านอย่างเดียว ไม่จอดซ้ำ)
      กลุ่มที่มีตัวเลขขยับผ่านเส้นขึ้นก่อน (ขยับแล้ว true) · ไม่มีกลุ่มไหน = ทุกกลุ่มจาก 2.0ก ตามลำดับเดิม ขยับแล้ว false
      ทางจอดยังอยู่ในผัง แต่กติกาไม่ส่งไปแล้ว · รุ่นก่อนอยู่ที่ ../../สำรอง/ก่อนรอบแก้1/
คำตอบไม่ครบทุกรหัส = ให้ AI ตอบใหม่ · ขาเข้าผิด = หยุดก่อนเรียก AI
"""
import json
import re
import sys
from pathlib import Path

LINE = 2.0                     # ราคาตลาดที่ขึ้นลงทุกวันต้องขยับอย่างน้อยกี่ % (เท่ากับเส้นของ 4.1ข News Value · แล็บ 24.9: 1.5–5% ผลใกล้กัน)
PORT_OK = "ผ่าน"  # ทาง "จอด" ยังอยู่ในผัง แต่รอบแก้ 1 กติกาไม่ส่งไปแล้ว
IN_PREFIX, OUT_PREFIX = "_กลุ่มผู้อ่าน-", "_ผู้อ่าน-"
# รุ่น 3 (6 ธ.ค. · แก้ 5 ข้อที่ติดไว้): คำถาม ชนิด (เลือก 4 ทาง แกว่ง: ราคาอาหารเป็นราคาตลาดหรือราคาที่มีคนตั้ง) แยกเป็น
# มีอะไรขยับ + ราคาตลาดการเงิน (ใช่/ไม่ใช่) · เพิ่ม ถึงใคร (ชุดเดียวกับ 4.1ข News Value) และ ขึ้นหรือลง (เท่าเดิม = ไม่นับ)
REACH_OK = ("คนทั่วไปจำนวนมาก", "นักลงทุนที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้", "ธุรกิจหรือคนทั้งอาชีพหรือทั้งอุตสาหกรรม")  # 17 ธ.ค. 2569 ทุกประเทศ: ชุดเดียวกับ 4.1ข รุ่น 2.11
SAME = "เท่าเดิม"
STATUS_OK = ("เกิดแล้ว", "ผู้มีอำนาจตัดสินใจทำแล้ว")  # สถานะที่นับ (โปรแกรมรวมจากคำตอบ 2 ข้อ ดู status())
NEW_OK = "เกิดหรือประกาศในช่วงที่ข่าวรายงาน"

# ==== ขาเข้าเฝ้า 2 (บล็อกนี้เหมือนกันทุกตัวอักษรใน 2.0ก 2.0ข และ 2.0ค · แก้ต้องแก้พร้อมกัน) ====================
PICK_PREFIX = "_คัดข่าว-"
NEWS_FILE = "ข่าวต้นทาง-{}.md"
NEWS_ID = re.compile(r"[0-9a-f]{10}")
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชุดเดียวกับ 4.1 เฝ้า 1 และ 2.1 (สัญญาไฟล์ข้อ 6)
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool = False) -> None:
    """retry False = ขาเข้าผิด ทำซ้ำก็ไม่ดีขึ้น (ไปทางงานพัง) · True = ให้ AI ตอบใหม่"""
    write(OUT, {"error": why, "retry": retry})
    sys.exit(0)


caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน")
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def piece_data(p: str) -> dict | None:
    """ค่าติดชิ้นที่เครื่องรับงานเขียนเอง (_data-N.json ชั้นบนสุด ที่มีช่อง folder) ไม่ใช่ไฟล์ของข่าว · ไม่ส่งต่อเป็นไฟล์
    (ส่งต่อแค่ values ให้เครื่องรับงานเขียนใหม่ · ถ้าส่งไฟล์ต่อ กล่องถัดไปจะได้ _data-1.json ซ้อน _data-1b.json)"""
    if "/" in rel[p] or not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return None
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return None
    return d if isinstance(d, dict) and "folder" in d else None


datas = sorted((p for p in inputs if piece_data(p) is not None), key=lambda p: Path(p).stem.endswith("b"), reverse=True)
VALUES = (piece_data(datas[0]).get("values") if datas else None) or {}  # ชิ้นที่พกไฟล์ชื่อ _data-1.json เอง เครื่องเขียนของตัวเองเป็น …b
VALUES = VALUES if isinstance(VALUES, dict) else {}
inputs = [p for p in inputs if p not in datas]
picks = [p for p in inputs if Path(p).name.startswith(PICK_PREFIX) and p.lower().endswith(".json")]
if len(picks) != 1:
    stop(f"ขาเข้าต้องมีผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json จากเฝ้า 1 1 ไฟล์ (ได้ {len(picks)})")
pick_rel = picks[0]
try:
    pick = json.loads((job / pick_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[pick_rel]} ไม่ใช่ JSON ที่ถูกต้อง")
code = pick.get("ข่าว") if isinstance(pick, dict) else None
if not isinstance(code, str) or not NEWS_ID.fullmatch(code) or Path(pick_rel).name != f"{PICK_PREFIX}{code}.json":
    stop(f"{rel[pick_rel]} ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัวที่ตรงกับชื่อไฟล์ (ได้ {code!r})")
said = pick.get("ชื่อที่ห้ามเอ่ย")
if not isinstance(said, list) or not all(isinstance(w, str) for w in said):
    stop(f"{rel[pick_rel]} ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการข้อความ (ได้ {said!r})")
BANNED: list = []
for w in (*OUTLET_WORDS, *said):
    w = " ".join(w.split())
    if w and w.lower() not in [b.lower() for b in BANNED]:
        BANNED.append(w)
CHECKED = [w for w in BANNED if len(w) >= (3 if w.isascii() else 5)]  # คำสั้นเกินไปจะไปตรงคำธรรมดา (แบบ 2.1)
raws = [p for p in inputs if Path(p).name == NEWS_FILE.format(code)]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว {NEWS_FILE.format(code)} 1 ไฟล์ (ได้ {len(raws)})")
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")
DIR = f"{code}/"  # ชิ้นงานหนึ่งชิ้น = โฟลเดอร์บนสุดโฟลเดอร์เดียว (worker._form_write) · ไฟล์ในชิ้นถึงกล่องถัดไปโดยไม่มีชื่อโฟลเดอร์นี้
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")


def flat(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


BODY = flat(raw_text)


def outlet_names(x, key: str = "") -> list:
    """[(ช่อง, [ชื่อที่เจอ])] ไม่นับในลิงก์ · ชื่ออังกฤษต้องตรงทั้งคำ (แบบ 2.1)"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in outlet_names(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for i, v in enumerate(x, 1) for hit in outlet_names(v, f"{key}[{i}]")]
    if not isinstance(x, str):
        return []
    t = LINK.sub(" ", x).lower()
    found = [w for w in CHECKED if (re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", t)
                                   if re.fullmatch(r"[a-z0-9 .\-]+", w.lower()) else w.lower() in t)]
    return [(key, found)] if found else []


carry = [{"name": f"{DIR}{rel[p]}", "from": p} for p in inputs]
# ==== จบบล็อกขาเข้า ===================================================================================================

if any(Path(p).name.startswith(OUT_PREFIX) for p in inputs):
    stop(f"ขาเข้ามี {OUT_PREFIX}… อยู่แล้ว (ข่าวนี้ผ่านด่านขนาดไปแล้ว) · ส่งข่าวจากเฝ้า 1 ใหม่")
groups_f = [p for p in inputs if Path(p).name == f"{IN_PREFIX}{code}.json"]
if len(groups_f) != 1:
    stop(f"ขาเข้าต้องมี {IN_PREFIX}{code}.json จากกล่อง 2.0ก คิดผู้อ่าน 1 ไฟล์ (ได้ {len(groups_f)})")
try:
    gdoc = json.loads((job / groups_f[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[groups_f[0]]} ไม่ใช่ JSON ที่ถูกต้อง")
if not isinstance(gdoc, dict) or gdoc.get("ข่าว") != code or not isinstance(gdoc.get("กลุ่ม"), list):
    stop(f"{rel[groups_f[0]]} ต้องมี ข่าว = {code} และ กลุ่ม เป็นรายการ")
ALL = [g for g in gdoc["กลุ่ม"] if isinstance(g, dict) and isinstance(g.get("รหัส"), str)]
TODO = [g for g in ALL if g.get("โปรแกรม") == "ผ่าน"]
if not TODO:
    stop("ไม่มีกลุ่มที่ผ่านกล่องคิดผู้อ่าน · ข่าวแบบนี้ 2.0ก ต้องส่งทางจอด ไม่ใช่มาที่นี่")

if stage == "before":
    lst = "\n".join(f"- {g['รหัส']} · {g.get('กลุ่มคน')} · ทาง: {g.get('ทาง')} · วัดด้วย: {g.get('ตัวเลขที่วัดได้')}" for g in TODO)
    print(f"ข่าว {code} · {len(TODO)} กลุ่ม")
    write("_form_before.json", {"attach": [raw_rel], "prompt": f"ไฟล์ข่าวของชิ้นนี้: {rel[raw_rel]}\n\nกลุ่ม:\n{lst}"})
    sys.exit(0)

# ---- after ------------------------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
rec = (answer.get("record") or {}) if isinstance(answer, dict) else {}
figs_in, items = rec.get("ตัวเลข"), rec.get("กลุ่ม")
if not isinstance(figs_in, list) or not isinstance(items, list):
    stop("คำตอบต้องมี record.ตัวเลข และ record.กลุ่ม เป็นรายการ", True)


def size(a: dict) -> float | None:
    """ขนาดการขยับเป็น % · ข่าวไม่บอก % แต่บอกค่าก่อน-หลัง โปรแกรมคิดเอง"""
    if a.get("เปอร์เซ็นต์") is not None:
        return abs(float(a["เปอร์เซ็นต์"]))
    if a.get("ค่าก่อน") and a.get("ค่าหลัง") is not None:
        return abs(float(a["ค่าหลัง"]) - float(a["ค่าก่อน"])) / abs(float(a["ค่าก่อน"])) * 100
    if a.get("ขยับเท่าไร") and (a.get("ค่าก่อน") or a.get("ค่าหลัง")):
        # ข่าวบอกขยับกี่หน่วยกับราคาตัวเดียว (แล็บขั้น 3: "ขึ้นบาทละ 2,100 บาท" ราคาใหม่ 60,750) · AI คัดตัวเลข โปรแกรมคิด %
        step = abs(float(a["ขยับเท่าไร"]))
        if a.get("ค่าก่อน"):
            base = abs(float(a["ค่าก่อน"]))
        else:
            now = abs(float(a["ค่าหลัง"]))
            base = now - step if a.get("ขึ้นหรือลง") == "ขึ้น" else now + step if a.get("ขึ้นหรือลง") == "ลง" else now
        if base > 0:
            return step / base * 100
    return None



# รุ่น 4 (7 ธ.ค. · หลัก "หายาก ตรวจง่าย" ข้อ 3: ข้อมูลเดียวกันคัดครั้งเดียว): AI คัดตัวเลขที่ขยับของข่าวครั้งเดียว (N1 N2 …)
# แล้วแต่ละกลุ่มแค่เลือกรหัสตัวเลขที่ใช้ · เดิมคัดซ้ำทีละกลุ่มแล้วแกว่ง (ไม้บรรทัดรอบ 2 ข่าวทอง: กลุ่มคนซื้อทองได้ "ขยับ 2,100"
# แต่กลุ่มคนออมทองไม่ได้ ทั้งที่ตัวเลขเดียวกัน) · ตัวเลขตัวเดียวกันจึงได้ผลเดียวกันทุกกลุ่ม
NOTHING = {"มีอะไรขยับ": False, "ยกคำ": "", "ช่วงเวลา": "ไม่บอก", "ใหม่": "", "สิ่งที่ขยับ": ""}
figs: dict = {}
for x in figs_in:
    n = str(x.get("รหัส") or "").strip() if isinstance(x, dict) else ""
    if re.fullmatch(r"N\d+", n) and n not in figs:  # รหัสผิดรูปหรือซ้ำ = ไม่ใช้ตัวนั้น (ไม่ตีกลับทั้งคำตอบ)
        figs[n] = {**x, "มีอะไรขยับ": True}
got: dict = {}
dropped_ids: list = []
for x in items:
    m = re.match(r"\s*(G\d+)", str(x.get("รหัส") or "")) if isinstance(x, dict) else None
    if m:
        ids = [str(i).strip() for i in (x.get("ใช้ตัวเลข") or [])]
        dropped_ids += [i for i in ids if i not in figs]
        got.setdefault(m.group(1), []).extend(figs[i] for i in ids if i in figs)
got = {k: (v or [NOTHING]) for k, v in got.items()}  # กลุ่มที่ไม่ได้เลือกตัวเลขข้อไหน = ไม่มีอะไรขยับในทางเงินของกลุ่มนี้
missing = [g["รหัส"] for g in TODO if g["รหัส"] not in got]
if missing:
    stop(f"ตอบไม่ครบทุกรหัส ขาด {', '.join(missing)} · ตอบทุกรหัสที่ได้รับ ใช้รหัสตามที่ได้รับ", True)


def quote_ok(q: str) -> bool:
    """คำยกที่ AI ต่อหลายท่อนด้วย ... ให้เช็กทีละท่อน (แบบแล็บ)"""
    return all(flat(x) in BODY for x in re.split(r"\s*(?:\.\.\.|…)\s*", q) if x.strip())


def status(m: dict) -> str:
    """สถานะที่โปรแกรมรวมเองจากคำถามปิด 2 ข้อ (เกิดแล้ว · ตัดสินใจทำแล้ว)
    แทนคำถามเลือก 4 ทางเดิม ที่ AI ตอบไม่นิ่งเมื่อข่าวมีทั้งตัวเลขเกิดแล้วกับตัวเลขคาด
    (แล็บ 6 ธ.ค.: ถามซ้ำ 3 รอบ ทั้ง Luna และ Terra ยกประโยคเดียวกันแต่ตอบสถานะต่างกัน)"""
    if m.get("เกิดแล้ว") is True:
        return STATUS_OK[0]
    if m.get("ตัดสินใจทำแล้ว") is True:
        return STATUS_OK[1]
    return "ยังเป็นแค่คาดการณ์หรือข้อเสนอ"


def decide(a: dict) -> str:
    """"" = เก็บ · ไม่งั้นเหตุผลที่ตก (decide ของแล็บ 24.9 ไม่มีข้อ วัด)"""
    if (a.get("ยกคำ") or "").strip() and not quote_ok(a["ยกคำ"]):
        return "คำยกไม่อยู่ในข่าว"
    if a.get("มีอะไรขยับ") is not True:
        return "ข่าวไม่ได้บอกว่ามีอะไรขยับในทางเงินของกลุ่มนี้"
    if a.get("ถึงใคร") not in REACH_OK:
        return f"สิ่งที่ขยับเป็นเรื่องของคนกลุ่มเล็ก (ถึง: {a.get('ถึงใคร')})"
    if status(a) not in STATUS_OK:
        return "ยังไม่เกิด และยังไม่มีผู้มีอำนาจตัดสินใจทำ เป็นแค่คาดการณ์หรือข้อเสนอ"
    if a.get("เกิดแล้ว") is not True and size(a) is None:  # แล็บ 6 ธ.ค.: "จะออกโครงการแก้หนี้ 10 โครงการ" กรรมการว่ายังไกล
        return "ตัดสินใจทำแล้วแต่ยังไม่เกิด และข่าวยังไม่บอกขนาด (ไม่มีตัวเลขก่อน-หลังหรือ %)"
    if a["ใหม่"] != NEW_OK:
        return "เป็นเรื่องเก่าที่ข่าวเล่าซ้ำ"
    if a.get("ขึ้นหรือลง") == SAME or (a.get("ค่าก่อน") is not None and a.get("ค่าก่อน") == a.get("ค่าหลัง")):
        return "คงไว้เท่าเดิม ไม่มีอะไรขยับ"
    if a.get("ราคาตลาดการเงิน") is True:
        s = size(a)
        if s is None:
            return "ราคาตลาดที่ไม่บอกว่าขยับกี่ %"
        if s <= LINE:  # ต้อง "เกิน" เส้น เท่ากับ 4.1ข รุ่น 2.10 (คุณTop 13 ธ.ค.)
            return f"ราคาตลาดขยับ {s:.2f}% ไม่เกินเส้น {LINE:g}%"
    return ""


def choose_row(rows: list) -> dict:
    """แถวที่ใช้ตัดสินของรหัสหนึ่ง: แถวที่ผ่าน (ขยับมากสุดก่อน) · ไม่มีแถวผ่าน = แถวที่ขยับมากสุด
    ข่าวที่มีทั้งตัวเลขเกิดแล้วกับตัวเลขคาด AI ตอบทั้งสองแถวได้ ไม่ต้องเลือกเอง (เดิม AI เลือกเองแล้วเลือกไม่นิ่ง)"""
    rows = sorted(rows, key=lambda x: size(x) or 0, reverse=True)
    return next((x for x in rows if not decide(x)), rows[0])


passed, failed = [], []
for g in ALL:
    if g.get("โปรแกรม") != "ผ่าน":
        failed.append({"รหัส": g["รหัส"], "กลุ่มคน": g.get("กลุ่มคน"), "ตกที่": "2.0ก คิดผู้อ่าน", "เหตุผล": g.get("โปรแกรม", "")[4:]})
        continue
    a = choose_row(got[g["รหัส"]])
    why = decide(a)
    s = size(a)
    row = {**g, "ชนิด": "ราคาตลาดการเงิน" if a.get("ราคาตลาดการเงิน") else "ราคา กฎ หรือเรื่องที่มีคนตั้งหรือทำ",
           "ถึงใคร": a.get("ถึงใคร"), "ขึ้นหรือลง": a.get("ขึ้นหรือลง"), "ยกคำตัวเลข": a.get("ยกคำ") or "", "ขนาด %": None if s is None else round(s, 2),
           "ช่วงเวลา": a["ช่วงเวลา"], "สถานะ": status(a), "ใหม่": a["ใหม่"]}
    row.pop("โปรแกรม", None)
    if why:
        failed.append({"รหัส": g["รหัส"], "กลุ่มคน": g.get("กลุ่มคน"), "ตกที่": "2.0ข ด่านขนาด", "เหตุผล": why, "คำตอบ": row})
    else:
        passed.append({**row, "ขยับแล้ว": True})
# รอบแก้ 1: ไม่มีกลุ่มไหนที่ตัวเลขขยับผ่านเส้น = ไม่จอด (เฝ้า 1 ให้ผ่านแล้ว) · ใช้กลุ่มจาก 2.0ก ตามลำดับเดิม ติดป้าย ขยับแล้ว false
# ให้ 2.1 2.2 บอก AI ตามจริงว่าข่าวยังไม่บอกตัวเลขที่ขยับ · เหตุผลที่ตกของแต่ละกลุ่มยังอยู่ใน ไม่ผ่าน และใบด่านขนาด
MOVED = bool(passed)
paths = passed or [{**{k: v for k, v in g.items() if k != "โปรแกรม"}, "ขนาด %": None, "ขยับแล้ว": False} for g in TODO]
title = " ".join(str(pick.get("title") or "").split())
fig_lines = []
for n, x in figs.items():
    why_f, s_f = decide(x), size(x)
    fig_lines.append(f"- {n} {x.get('สิ่งที่ขยับ') or ''} · \"{x.get('ยกคำ') or ''}\"" + (f" · {s_f:.2f}%" if s_f is not None else "")
                     + f" · {status(x)} → " + (f"ไม่นับ: {why_f}" if why_f else "นับ"))
sheet = [f"# ใบด่านขนาด — {code}", "", f"- หัวข่าว: {title}", f"- เส้นราคาตลาดรายวัน: {LINE:g}%",
         f"- ผล: **{'มีตัวเลขขยับ ' + str(len(passed)) + ' กลุ่ม' if passed else 'ไปต่อ · ข่าวยังไม่บอกตัวเลขที่ขยับของกลุ่มไหน (เฝ้า 1 ให้ผ่านแล้ว)'}**", ""]
if passed:
    sheet += [f"- ผู้อ่านหลัก (กลุ่มแรกที่ผ่าน): {passed[0]['กลุ่มคน']}", "", "## ทางเงินที่ผ่าน", ""]
    sheet += [f"- {p['รหัส']} {p['กลุ่มคน']} · เส้น{p['เส้น']} · {p['ทิศ']} · ทาง: {p['ทาง']} · {p['ชนิด']}"
              + (f" · {p['ขนาด %']}%" if p["ขนาด %"] is not None else "") + f" · {p['สถานะ']}" for p in passed]
    sheet.append("")
else:
    sheet += [f"- ผู้อ่านหลัก (กลุ่มแรกของ 2.0ก): {paths[0]['กลุ่มคน']}", ""]
sheet += ["## ตัวเลขที่ขยับในข่าว (AI คัดครั้งเดียว · โปรแกรมตัดสินทีละตัว)", "", *(fig_lines or ["- ไม่มี"]), ""]
if dropped_ids:
    sheet += [f"- รหัสตัวเลขที่กลุ่มเลือกแต่ไม่มีในรายการ (ไม่ใช้): {', '.join(sorted(set(dropped_ids)))}", ""]
if failed:
    sheet += ["## กลุ่มที่ไม่ผ่าน", ""] + [f"- {f['รหัส']} {f['กลุ่มคน']} · ตกที่ {f['ตกที่']}: {f['เหตุผล']}" for f in failed] + [""]
files = carry + [{"name": f"{DIR}ใบด่านขนาด-{code}.md", "text": "\n".join(sheet)}]
files.append({"name": f"{DIR}{OUT_PREFIX}{code}.json", "json": {
    "ข่าว": code, "ผู้อ่านเป้าหมาย": paths[0]["กลุ่มคน"], "ทางเงิน": paths, "ไม่ผ่าน": failed, "เส้น %": LINE}})
summary = (f"ตัวเลขขยับ {len(passed)}/{len(ALL)} กลุ่ม" if MOVED else "ยังไม่มีตัวเลขขยับ") + f" · ผู้อ่านหลัก {paths[0]['กลุ่มคน']}"
print(f"ข่าว {code}: {summary}")
write("_form_result.json", {"port": PORT_OK, "files": files, "values": VALUES, "note": f"ด่านขนาด: {summary}"[:500]})
