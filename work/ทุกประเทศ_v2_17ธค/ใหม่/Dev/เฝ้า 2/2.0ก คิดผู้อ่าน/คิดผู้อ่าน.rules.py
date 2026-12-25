"""กติกาของกล่อง "2.0ก คิดผู้อ่าน" (เฝ้า 2 · กรุ๊ป 2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)

6 ธ.ค. 2569 ขั้น 2 ของ work/เฝ้า123_วางทฤษฎี_5ธค/แผนลงผัง.md (แผนเต็ม work/เฝ้า2_ด่านขนาด_6ธค/แผนขั้น2.md)
แทนผู้อ่านตายตัวที่ 4.1 เฝ้า 1 เดิมเขียนลง _คัดข่าว (ช่อง ผู้อ่านเป้าหมาย) · กล่อง News Value ตัวใหม่ไม่เขียนช่องนั้นแล้ว
AI คิดกลุ่มคนที่เงินขยับเอง (≤ 6 กลุ่ม · ทะเบียนผู้อ่านจาก Note เป็นเมนูช่วยคิด) = แบบ ค ของแล็บ 24.4 (ขยะ 2%)
โปรแกรมตรวจแบบแล็บ: คำยกต้องอยู่ในข่าว · กลุ่มห้ามกว้างลอยๆ → กลุ่มที่ตกเก็บไว้พร้อมเหตุผล ไม่ส่งไปด่านขนาด

ANVIL รัน `python คิดผู้อ่าน.rules.py before|after <โฟลเดอร์งาน>`
ขาเข้า: ชิ้นงานจากเฝ้า 1 (_คัดข่าว-<รหัส>.json + ข่าวต้นทาง-<รหัส>.md + ไฟล์อื่น) · Note "ทะเบียนผู้อ่าน" (ตาราง | เลข | ชื่อ | เส้น | ตัวขับ | … |)
ขาออก: ชิ้นงานโฟลเดอร์ <รหัส>/ = ไฟล์ขาเข้าทุกไฟล์ (from · ไม่นับค่าติดชิ้น _data ของเครื่อง · values ส่งต่อ)
        + <รหัส>/_กลุ่มผู้อ่าน-<รหัส>.json {"ข่าว", "กลุ่ม": [... "โปรแกรม": "ผ่าน" | "ตก: เหตุผล"]}
ทาง: กลุ่มผู้อ่าน (มีกลุ่มผ่านอย่างน้อย 1) → 2.0ข ด่านขนาด · จอด (ไม่มีกลุ่มไหน · คุณTop 6 ธ.ค. "จอดได้")
รอบแก้ 1 (7 ธ.ค.): ก่อนเรียก AI โปรแกรมอ่านคำตัดสินของเฝ้า 1 · คิวรอ หรือราคาตลาดรายวันล้วนที่ไม่ใช่ทองคำ = จอดเลย 0 token
      · ชนิดที่นโยบายสั่งเก็บแต่ AI ไม่เจอกลุ่ม = ผู้อ่านตามชนิดข่าว ไปต่อ · รุ่นก่อนอยู่ที่ ../../สำรอง/ก่อนรอบแก้1/
คำตอบผิด (ขาดช่อง เอ่ยชื่อสำนักข่าว) = ให้ AI ตอบใหม่ · ขาเข้าผิด = หยุดก่อนเรียก AI (ไปทางงานพัง)
"""
import json
import re
import sys
from pathlib import Path

PORT_OK, PORT_STOP = "กลุ่มผู้อ่าน", "จอด"
NOTE_NAME = "ทะเบียนผู้อ่าน"
OUT_PREFIX = "_กลุ่มผู้อ่าน-"
MAX_GROUPS = 6
LINES = ["รายได้", "รายจ่าย", "ทรัพย์สิน", "หนี้", "รัฐ"]
VAGUE = {"ประชาชน", "คนไทย", "ทุกคน", "ผู้บริโภค", "นักลงทุน", "ประชาชนทั่วไป", "คนทั่วไป", "ภาคธุรกิจ", "ธุรกิจ"}  # แล็บ 24.4
NAME_MAX = 80  # 2.1 กับ 2.2 รับผู้อ่านหลักไม่เกิน 100 ตัวอักษร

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
    stop(f"ขาเข้ามี {OUT_PREFIX}… อยู่แล้ว (ข่าวนี้ผ่านกล่องคิดผู้อ่านไปแล้ว) · ส่งข่าวจากเฝ้า 1 ใหม่")

# ---- ทะเบียนผู้อ่าน (Note ที่ติดกับกล่อง · คุณTop แก้ได้เองโดยไม่ต้องแก้โค้ด)
try:
    pj = json.loads((job / "ports.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    pj = {}
note = (pj.get("notes") or {}).get(NOTE_NAME)
if not isinstance(note, dict) or not note.get("file"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{NOTE_NAME}\" (ติดได้ที่แถบขวาของกล่อง โหมดให้โปรแกรมอ่าน)")
ROW = re.compile(r"^\| (\d+) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$")
REG = []
for ln in (job / note["file"]).read_text(encoding="utf-8-sig").splitlines():
    m = ROW.match(ln.strip())
    if m:
        REG.append({"เลข": int(m.group(1)), "ชื่อ": m.group(2).strip(), "เส้น": m.group(3).strip(),
                    "ตัวขับ": [d.strip() for d in m.group(4).split("·")]})
if not REG:
    stop(f"Note \"{NOTE_NAME}\" ไม่มีแถวบทบาท (แถวต้องเป็น | เลข | ชื่อ | เส้น | ตัวขับ | การตัดสินใจ | ข้อมูลที่ใช้วัด |)")
NUMS = {r["เลข"] for r in REG}

# ---- รอบแก้ 1 (7 ธ.ค. 2569 · คุณTop "เอาตามมุมมองนายเลย" · แผน ../../แผนแก้_1.md): ด่านมีที่เดียวคือเฝ้า 1
# โปรแกรมอ่านคำตัดสินที่เฝ้า 1 เขียนไว้ใน _คัดข่าว ไม่ให้ AI ตัดสินซ้ำ (ตั้งต้น: สองด่านเห็นไม่ตรงกัน ข่าวดีหาย 10/22)
#   คิวรอ (เฝ้า 1 บอกเองว่าไม่ผ่านด่าน แต่ติดกระแส) = จอด
#   ราคาตลาดรายวันล้วน ที่ไม่ใช่ทองคำ = จอด (นโยบาย 7 ธ.ค.: ราคาเป็นหลักฐานของข่าวต้นเหตุ ไม่ทำเป็นข่าวเดี่ยว · ทองคำคนไทยถือตรงๆ)
#   ชนิดที่นโยบายสั่งเก็บ แต่ AI ไม่เจอกลุ่มที่เงินขยับ = ผู้อ่านตามชนิดข่าว (KEEP_READER) แล้วไปต่อ
# ข้อ "ตลาดล้วน" ยังไม่มีในเฝ้า 1 รุ่นแช่แข็ง 2.7 · อยู่ในรายการ 20% ให้ย้ายขึ้นไปเฝ้า 1 ทีหลัง (กติกาสองโรงงานต้องตรงกัน)
QUEUES = ("คิวก", "คิวข", "คิวรอ")
MARKET = "ราคาตลาดที่ขึ้นลงทุกวัน"   # ชนิดการขยับของ 4.1ข News Value เฝ้า 1
GOLD = re.compile(r"ทองคำ|ราคาทอง|gold", re.I)
KEEP_READER = {"กฎหรือบทลงโทษตลาดหุ้นไทย": ("นักลงทุนรายย่อยที่ซื้อขายหุ้นในตลาดหุ้นนั้น", "ราคาหุ้นที่ถือหรือกฎการซื้อขายที่ต้องทำตาม"),  # ชื่อเดิม: ชิ้นที่ค้างในท่อก่อนรุ่น 2.11
               "กฎหรือบทลงโทษตลาดหุ้น": ("นักลงทุนรายย่อยที่ซื้อขายหุ้นในตลาดหุ้นนั้น", "ราคาหุ้นที่ถือหรือกฎการซื้อขายที่ต้องทำตาม"),
               "บริษัทเทคระดับโลก": ("นักลงทุนที่ถือหุ้นหรือกองทุนหุ้นเทคระดับโลก", "ราคาหุ้นหรือมูลค่าหน่วยกองทุนที่ถือ"),
               # 14 ธ.ค. 2569: ชื่อใหม่ของ 4.1ข รุ่น 2.10 · ใส่พร้อมกันทั้งสองโรงงาน
               "ราคาตลาดขยับเกิน 2% ในวันเดียว": ("นักลงทุนที่ถือสินทรัพย์นี้หรือกองทุนที่ลงทุนในสินทรัพย์นี้", "มูลค่าของสิ่งที่ถือ"),
               "บริการล่มหรือข้อมูลผู้ใช้รั่ว": ("คนที่ใช้บริการหรือโปรแกรมที่เกิดเหตุ", "เงิน ข้อมูลส่วนตัว หรือการจองที่ต้องจัดการใหม่"),
               # 17 ธ.ค. 2569: ชื่อใหม่ของ 4.1ข รุ่น 2.11 (ทุกประเทศ) · ใส่พร้อมกันทั้งสองโรงงาน
               "การเมือง สงคราม หรือภัยพิบัติ": ("คนในประเทศที่เกิดเรื่อง", "ราคา รายได้ ค่าเงิน และทรัพย์สินที่ขยับเพราะเรื่องนี้")}



def verdict_of(p: dict) -> tuple[str, list, list]:
    """(บัตรคิว, [ชนิดที่เก็บที่เป็นเรื่องหลัก (ชนิด, ยกคำ)], [การขยับที่เฝ้า 1 นับ]) · ช่องผิด = หยุด ห้ามเดา"""
    where = rel[pick_rel]
    q = p.get("บัตรคิว")
    if q not in QUEUES:
        stop(f"{where} ช่อง บัตรคิว ต้องเป็นหนึ่งใน {' · '.join(QUEUES)} (ได้ {q!r}) · ต้องเป็นผลของ 4.1ข News Value รุ่น 2.7 ขึ้นไป")
    imp = (p.get("News Value") or {}).get("ผลกระทบ") if isinstance(p.get("News Value"), dict) else None
    moves, kinds = (imp or {}).get("การขยับ"), (imp or {}).get("ชนิดที่เก็บ")
    if not isinstance(moves, list) or not isinstance(kinds, dict):
        stop(f"{where} ต้องมี News Value.ผลกระทบ.การขยับ (รายการ) และ ชนิดที่เก็บ (ตาราง)")
    for m in moves:
        if not isinstance(m, dict) or not all(isinstance(m.get(k), str) for k in ("ชนิด", "ยกคำ", "ไม่นับเพราะ")):
            stop(f"{where} การขยับทุกข้อต้องมี ชนิด ยกคำ ไม่นับเพราะ เป็นข้อความ (ได้ {m!r})"[:400])
    keep = []
    for k, v in kinds.items():
        if not isinstance(v, dict) or not isinstance(v.get("มี"), bool) or not isinstance(v.get("เป็นเรื่องหลักของข่าว"), bool):
            stop(f"{where} ชนิดที่เก็บ {k} ต้องมี มี และ เป็นเรื่องหลักของข่าว เป็น true/false")
        if v["มี"] and v["เป็นเรื่องหลักของข่าว"]:
            if k not in KEEP_READER:
                stop(f"{where} ชนิดที่เก็บ {k!r} ยังไม่มีผู้อ่านตามชนิดในกล่องนี้ · เพิ่มใน KEEP_READER ก่อน")
            keep.append((k, str(v.get("ยกคำ") or "")))
    return q, keep, [m for m in moves if not m["ไม่นับเพราะ"]]


QUEUE, KEEP, COUNTED = verdict_of(pick)
PARK_WHY = ""
if QUEUE == "คิวรอ":
    PARK_WHY = f"เฝ้า 1 ให้บัตรคิวรอ คือไม่ผ่านด่าน แต่ติดกระแสจึงไม่ทิ้ง · {str(pick.get('เหตุผลบัตรคิว') or '')[:300]}"
elif not KEEP and COUNTED and all(m["ชนิด"] == MARKET for m in COUNTED) and not all(GOLD.search(m["ยกคำ"]) for m in COUNTED):
    PARK_WHY = ("ข่าวราคาตลาดรายวัน (" + " · ".join(m["ยกคำ"][:60] for m in COUNTED[:3]) + ") "
                "นโยบาย 7 ธ.ค.: ไม่ทำเป็นข่าวเดี่ยว ยกเว้นทองคำ · ราคาเป็นหลักฐานที่เฝ้า 3 ค้นเองตอนทำข่าวต้นเหตุ")

if stage == "before" and PARK_WHY:
    title = " ".join(str(pick.get("title") or "").split())
    sheet = "\n".join([f"# ใบจอดเฝ้า 2 — {code}", "", f"- หัวข่าว: {title}", f"- บัตรคิวจากเฝ้า 1: {QUEUE}",
                       f"- จอดเพราะ: {PARK_WHY}", "- โปรแกรมตัดสินจากคำตัดสินของเฝ้า 1 ไม่ได้เรียก AI", ""])
    print(f"ข่าว {code}: จอด · {PARK_WHY[:120]}")
    write("_form_before.json", {"result": {"port": PORT_STOP, "values": VALUES, "note": f"คิดผู้อ่าน: จอด · {PARK_WHY}"[:500],
                                           "files": carry + [{"name": f"{DIR}ใบจอดเฝ้า2-{code}.md", "text": sheet}]}})
    sys.exit(0)

if stage == "before":
    reg = "\n".join(f"{r['เลข']} · {r['ชื่อ']} · {r['เส้น']} · {' '.join(r['ตัวขับ'])}" for r in REG)
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · ทะเบียน {len(REG)} บทบาท")
    write("_form_before.json", {"attach": [raw_rel], "prompt": (
        f"ทะเบียนผู้อ่าน (เลข · ชื่อ · เส้น · ตัวขับที่โดน):\n{reg}\n\n"
        f"ไฟล์ข่าวของชิ้นนี้: {rel[raw_rel]}\n"
        f"ชื่อที่ห้ามเอ่ยในคำตอบ (ชื่อสำนักข่าว ชื่อเว็บ และผู้ส่งข่าว): {', '.join(BANNED)}")})
    sys.exit(0)

# ---- after ------------------------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
groups = ((answer.get("record") or {}).get("กลุ่ม") if isinstance(answer, dict) else None)
if not isinstance(groups, list) or len(groups) > MAX_GROUPS:
    stop(f"คำตอบต้องมี record.กลุ่ม เป็นรายการ 0–{MAX_GROUPS} กลุ่ม", True)
problems = []
for n, g in enumerate(groups, 1):
    if not isinstance(g, dict) or not all(isinstance(g.get(k), str) for k in ("กลุ่มคน", "ทาง", "ยกคำ", "ตัวเลขที่วัดได้")):
        problems.append(f"กลุ่มที่ {n} ขาดช่องข้อความ")
    elif g.get("เส้น") not in LINES:
        problems.append(f"กลุ่มที่ {n} เส้นต้องเป็น 1 ใน {' · '.join(LINES)}")
    elif g.get("เลขบทบาท") not in NUMS | {0}:
        problems.append(f"กลุ่มที่ {n} เลขบทบาท {g.get('เลขบทบาท')} ไม่มีในทะเบียน (ไม่อยู่ในทะเบียน ใส่ 0)")
said_out = outlet_names(groups, "กลุ่ม")
if said_out:
    problems.append("ห้ามเอ่ยชื่อสำนักข่าว ชื่อเว็บข่าว หรือผู้ส่งข่าว: " + " · ".join(f"{k} มีคำว่า {', '.join(w)}" for k, w in said_out[:5]))
if problems:
    stop(" · ".join(problems), True)

out, ok = [], 0
for n, g in enumerate(groups, 1):
    why = []  # แบบ check() ของแล็บ 24.4 + ความยาวชื่อ
    name = " ".join(g["กลุ่มคน"].split())
    if flat(g["ยกคำ"]) not in BODY:
        why.append("คำยกไม่อยู่ในข่าว")
    if flat(name) in {flat(v) for v in VAGUE}:
        why.append("กลุ่มกว้างลอยๆ")
    if len(name) > NAME_MAX:
        why.append(f"ชื่อกลุ่มยาวเกิน {NAME_MAX} ตัวอักษร")
    ok += not why
    out.append({"รหัส": f"G{n}", "กลุ่มคน": name, **{k: g.get(k) for k in ("เลขบทบาท", "เส้น", "ทิศ", "ทาง", "ทอด", "ยกคำ", "ตัวเลขที่วัดได้")},
                "โปรแกรม": "ผ่าน" if not why else "ตก: " + " · ".join(why)})
by_kind = ""
if not ok and KEEP:  # รอบแก้ 1: ชนิดที่นโยบายสั่งเก็บไม่จอดเพราะ AI ไม่เจอกลุ่ม (ตั้งต้น: OpenAI · Google จอดที่นี่ทุกรอบ)
    kind, quote = KEEP[0]
    name, measure = KEEP_READER[kind]
    out.append({"รหัส": f"G{len(out) + 1}", "กลุ่มคน": name, "เลขบทบาท": 0, "เส้น": "ทรัพย์สิน", "ทิศ": "ยังไม่รู้",
                "ทาง": f"{kind} → {measure} → กระเป๋า", "ทอด": 1, "ยกคำ": quote, "ตัวเลขที่วัดได้": measure,
                "โปรแกรม": "ผ่าน", "ที่มา": f"โปรแกรมใส่ตามชนิดข่าวที่นโยบายสั่งเก็บ ({kind}) เพราะ AI ไม่เจอกลุ่มที่ผ่าน"})
    ok, by_kind = 1, f" · ผู้อ่านตามชนิดข่าว {kind}"
rec = {"ข่าว": code, "กลุ่ม": out}
port = PORT_OK if ok else PORT_STOP
files = carry + [{"name": f"{DIR}{OUT_PREFIX}{code}.json", "json": rec}]
summary = f"กลุ่มผ่าน {ok}/{len(out)}" + by_kind + ("" if ok else (" · ไม่มีกลุ่มไหนที่เงินขยับ" if not out else " · ทุกกลุ่มตกด่านโปรแกรม"))
print(f"ข่าว {code}: {summary}")
write("_form_result.json", {"port": port, "files": files, "values": VALUES, "note": f"คิดผู้อ่าน: {summary}"})
