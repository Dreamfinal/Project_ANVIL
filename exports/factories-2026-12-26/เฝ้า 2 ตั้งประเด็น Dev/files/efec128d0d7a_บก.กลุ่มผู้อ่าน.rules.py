"""กติกาของกล่อง "2.1 บก.กลุ่มผู้อ่าน" (เฝ้า 2 ตั้งประเด็น · กรุ๊ป 2 · ตั้งประเด็น v3 · AI คิดอย่างเดียว · ไม่ออกเน็ต)
ลอกจาก "1.1 บก.กลุ่มผู้อ่าน v2" (b__2l1ig1b2a, ของจริง 4 ธ.ค. 2569) แล้วเปลี่ยนตามสัญญาไฟล์สาย v2 ข้อ "เฝ้า 2 · กรุ๊ป 2"

ANVIL รัน `python บก.กลุ่มผู้อ่าน.rules.py before|after <โฟลเดอร์งาน>`
before: หาผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json ของเฝ้า 1 กล่อง 4.1 (ต้องมี 1 ไฟล์พอดี) อ่านรหัสข่าว ลิงก์ข่าว
        และชื่อที่ห้ามเอ่ยจากไฟล์นั้น แล้วหาไฟล์ข่าวด้วยชื่อ ข่าวต้นทาง-<รหัสข่าว>.md (ต้องมี 1 ไฟล์พอดี)
        ข่าวมาจากเว็บไหนก็ได้ (สัญญาไฟล์ กติกากลางข้อ 1): กล่องนี้ไม่คิดรหัสข่าวเอง ไม่แกะเลขจากชื่อไฟล์หรือลิงก์
        บอก AI ในคำสั่งว่าผู้อ่านหลักคือใคร และชื่อไหนห้ามเอ่ย · แนบไฟล์ขาเข้าทุกไฟล์ที่เป็นข้อความให้ AI อ่าน
after:  ตรวจคำตอบของ AI แล้วทำชิ้นงานหนึ่งชิ้นเป็นโฟลเดอร์ <รหัสข่าว>/
    <รหัสข่าว>/ข้อมูลดิบ/<ไฟล์ขาเข้าทุกไฟล์>   คัดลอกตรงต้นฉบับทุกไบต์ (from) ชื่อและโฟลเดอร์ย่อยเดิม รวม _คัดข่าว และใบคะแนนข่าว
    <รหัสข่าว>/รายละเอียดข่าว-<รหัสข่าว>.md     หัวเรื่องจากช่องข้อมูลในไฟล์ข่าว + เนื้อข่าวทั้งหมดตามต้นฉบับทุกตัวอักษร
                                              (ไม่เขียนชื่อสำนักข่าวหรือผู้ส่ง · สัญญาไฟล์ข้อ 1.6)
    <รหัสข่าว>/ใบงานผู้อ่าน-<รหัสข่าว>.md       จากคำตอบของ AI · ผู้อ่านหลักและทางเงินกติกาใส่เองจาก _ผู้อ่าน-<รหัสข่าว>.json
                                              ที่ 2.0ข ด่านขนาดเขียน (AI ไม่ได้เลือก · แก้ 6 ธ.ค. 2569 เดิมอ่านจาก _คัดข่าว)
คำตอบไม่ครบ หรือเอ่ยชื่อสำนักข่าว = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร
ขาเข้าผิด (ไม่มีไฟล์ข่าว ไม่มี/มีหลาย _คัดข่าว _คัดข่าว รุ่นเก่าหรือช่องผิด ผู้อ่านเป้าหมายว่าง มีใบข่าวอีกไฟล์
    มีไฟล์ที่มีช่อง หมวดเจาะ อยู่แล้ว) = หยุดก่อนเรียก AI ไม่ทำซ้ำ (retry False) ชิ้นงานออกทาง ⚠ งานพัง ไป 2.3 พักงาน พร้อมเหตุผล
"""
import json
import re
import sys
from pathlib import Path

PORT = "ข้อเสนอพร้อมคำถามผู้อ่าน"
PICK_PREFIX = "_คัดข่าว-"         # ผลคัดข่าวของ 4.1 เฝ้า 1: _คัดข่าว-<รหัสข่าว>.json (ชื่อตามสัญญาไฟล์ ไม่ใช่ชื่อของเว็บข่าว)
NEWS_FILE = "ข่าวต้นทาง-{}.md"    # ใบข่าวที่ 4.1 เปลี่ยนชื่อให้ (เนื้อตรงทุกไบต์ · เว็บไหนก็ได้) · หาด้วยชื่อนี้เท่านั้น
NEWS_ID = re.compile(r"[0-9a-f]{10}")  # รหัสข่าวตามสัญญาไฟล์ข้อ 1 · 4.1 คิดที่เดียว กล่องนี้แค่ตรวจรูปของค่าที่อ่านจาก _คัดข่าว
# ชื่อสำนักข่าวที่ห้ามโผล่ในคำตอบ (สัญญาไฟล์ข้อ 6) · รายการคงที่ชุดเดียวกับ 4.1 เฝ้า 1 รวมกับ ชื่อที่ห้ามเอ่ย ของแต่ละข่าว
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")
CAT_KEY = "หมวดเจาะ"  # ⑂ แยกหมวดของเฝ้า 3 อ่านช่องนี้ · ต้องมีไฟล์เดียวในชิ้นที่มีช่องนี้ และ 2.2 เป็นคนเขียน
FOUR = ("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย", "ต่อไปต้องจับตาอะไร")
# คำถามบริการส่วนตัว (ผลตรวจข่าว 6 ชิ้น 4 ธ.ค.: ใบงานถาม "สัญญาที่ฉันใช้อยู่จะเปลี่ยนอย่างไร" ให้คนกลุ่มเล็ก) ถามเรื่องตัวข่าวแทน
FIRST_PERSON = re.compile(r"ฉัน(?!ท)|ของผม|ผมจะ|ผมควร|ผมต้อง|ผมได้|ผมมี|ถ้าผม")  # ฉันท์ = ฉันทามติ (ความเห็นตรงกันของตลาด) ใช้ได้
stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str) -> None:
    """ขาเข้าผิด: ทำซ้ำก็ไม่ดีขึ้น ไม่เรียก AI (before) หรือไม่ทำไฟล์ (after)"""
    write(OUT, {"error": why, "retry": False})
    sys.exit(0)


# --- ด่านเครื่อง (ของเดิม): เครื่องรับงานก่อน ANVIL ข้อ 211 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว")
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
if not inputs:
    stop("ไม่มีไฟล์ขาเข้า")
base = "/".join(Path(inputs[0]).parts[0:2])  # in/<port>
rel = {p: (p[len(base) + 1:] if p.startswith(base + "/") else Path(p).name) for p in inputs}


def folder_note(p: str) -> bool:
    """บันทึกโฟลเดอร์ที่ ANVIL เขียนเองจากข้อมูลของชิ้น ({"folder": ...} อย่างเดียว ที่ชั้นบนสุด) ไม่ใช่ไฟล์ของข่าว"""
    if "/" in rel[p] or not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


inputs = [p for p in inputs if not folder_note(p)]

# --- ผลคัดข่าว: _คัดข่าว-<รหัสข่าว>.json 1 ไฟล์พอดี · รหัสข่าว ลิงก์ข่าว ผู้อ่านเป้าหมาย และชื่อที่ห้ามเอ่ย อ่านจากไฟล์นี้
# (สัญญาไฟล์ กติกากลางข้อ 1: 4.1 เฝ้า 1 คิดรหัสข่าวที่เดียว กล่องนี้ห้ามคิดรหัสหรือแกะเลขจากชื่อไฟล์หรือลิงก์เอง)
picks = [p for p in inputs if Path(p).name.startswith(PICK_PREFIX) and p.lower().endswith(".json")]
if len(picks) != 1:
    stop(f"ขาเข้าต้องมีผลคัดข่าว _คัดข่าว-<รหัสข่าว>.json จากเฝ้า 1 กล่อง 4.1 1 ไฟล์ (ได้ {len(picks)}"
         + (f": {', '.join(rel[p] for p in picks)}" if picks else "") + ") · ข่าวที่ยังไม่ผ่าน บก.คัดข่าว ส่งมากรุ๊ปนี้ไม่ได้")
pick_rel = picks[0]
try:
    pick = json.loads((job / pick_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{rel[pick_rel]} ไม่ใช่ JSON ที่ถูกต้อง")
if not isinstance(pick, dict):
    stop(f"{rel[pick_rel]} ต้องเป็น JSON แบบ {{...}}")
code = pick.get("ข่าว")
if not isinstance(code, str) or not NEWS_ID.fullmatch(code):
    stop(f"{rel[pick_rel]} ช่อง ข่าว ต้องเป็นรหัสข่าว 10 ตัว (0-9 กับ a-f) ที่ 4.1 เฝ้า 1 คิดให้ (ได้ {code!r}) "
         "· ผลคัดข่าวรุ่นก่อน 4 ธ.ค. 2569 บ่ายใช้เลขข่าวของเว็บเดียว ส่งข่าวผ่าน 4.1 รุ่นใหม่ก่อน")
if Path(pick_rel).name != f"{PICK_PREFIX}{code}.json":
    stop(f"ชื่อไฟล์ {rel[pick_rel]} ไม่ตรงกับช่อง ข่าว ในไฟล์ ({code}) · ผลคัดข่าวของข่าวนี้ต้องชื่อ {PICK_PREFIX}{code}.json")
link = pick.get("ลิงก์ข่าว")
if not isinstance(link, str) or not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link.strip()):
    stop(f"{rel[pick_rel]} ช่อง ลิงก์ข่าว ต้องเป็นลิงก์ของข่าว (ได้ {link!r}) · ลิงก์ข่าวอ่านจากช่องนี้ที่เดียว")
link = link.strip()
said = pick.get("ชื่อที่ห้ามเอ่ย")
if not isinstance(said, list) or not all(isinstance(w, str) for w in said):
    stop(f"{rel[pick_rel]} ช่อง ชื่อที่ห้ามเอ่ย ต้องเป็นรายการข้อความ (ได้ {said!r}) · 4.1 เฝ้า 1 รุ่นใหม่ใส่ชื่อเว็บและผู้ส่งข่าวไว้ที่นี่")
BANNED: list = []
for w in (*OUTLET_WORDS, *said):
    w = " ".join(w.split())
    if w and w.lower() not in [b.lower() for b in BANNED]:
        BANNED.append(w)
# คำที่ใช้ตรวจคำตอบ: คำสั้นเกินไปไม่ตรวจ เพราะจะไปตรงกับคำธรรมดา (เช่น ผู้ส่ง "สำนักข่าวไทย" ตัดคำนำหน้าแล้วเหลือ "ไทย"
# ซึ่งอยู่ในผู้อ่านเป้าหมายเอง) · ชื่อเต็มยังตรวจ · ทุกคำยังอยู่ในคำสั่งที่บอก AI
CHECKED = [w for w in BANNED if len(w) >= (3 if w.isascii() else 5)]

# --- ด่านไฟล์ข่าว: ข่าวต้นทาง-<รหัสข่าว>.md 1 ไฟล์พอดี (หาด้วยชื่อ ไม่ใช่ด้วยจำนวนไฟล์ · ข่าวมาจากเว็บไหนก็ได้)
news_name = NEWS_FILE.format(code)
raws = [p for p in inputs if Path(p).name == news_name]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ข่าว {news_name} 1 ไฟล์ (ได้ {len(raws)}: {', '.join(rel[p] for p in inputs[:8])}) "
         "· 4.1 เฝ้า 1 ส่งใบข่าวในชื่อนี้")
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def card_like(p: str) -> bool:
    """ไฟล์ .md ที่หน้าตาเป็นใบข่าวของทีม (บรรทัด - ลิงก์ต้นทาง: และหัวข้อ ## เนื้อข่าว) ไม่ว่าชื่ออะไร"""
    if not p.lower().endswith(".md"):
        return False
    t = (job / p).read_text(encoding="utf-8-sig", errors="replace")
    return bool(re.search(r"^- ลิงก์ต้นทาง:", t, re.M) and re.search(r"^## เนื้อข่าว", t, re.M))


# ใบข่าวอีกไฟล์ (ข่าวอื่น หรือใบข่าวชื่อเดิมที่ 4.1 ไม่ส่งต่อแล้ว) = เนื้อข่าวสองชุดในชิ้นเดียว · AI อาจอ่านผิดไฟล์
others = [rel[p] for p in inputs if p != raw_rel and (Path(p).name.startswith("ข่าวต้นทาง-") or card_like(p))]
if others:
    stop(f"ขาเข้ามีใบข่าวอีกไฟล์นอกจาก {news_name} ({', '.join(others[:5])}) · ชิ้นงานหนึ่งชิ้นต้องมีข่าวเดียว "
         "และ 4.1 เฝ้า 1 ไม่ส่งใบข่าวชื่อเดิมต่อ (สัญญาไฟล์ กติกากลางข้อ 1)")

# ---- ผู้อ่านหลัก: จาก _ผู้อ่าน-<รหัสข่าว>.json ที่ 2.0ข ด่านขนาดเขียน (6 ธ.ค. 2569 · บล็อกนี้เหมือนกันทุกตัวอักษรใน 2.1 และ 2.2)
# เดิมอ่านช่อง ผู้อ่านเป้าหมาย ใน _คัดข่าว ที่ 4.1 เฝ้า 1 ใส่ค่าตายตัว · กล่อง News Value ตัวใหม่ไม่เขียนช่องนั้น เฝ้า 2 คิดผู้อ่านเอง
# ห้ามเดา ห้ามมีค่าตั้งต้น · สำเนาซ้ำในโฟลเดอร์ย่อยได้ถ้าเนื้อตรงกันทุกไบต์
import hashlib as _hl
READER_PREFIX = "_ผู้อ่าน-"
_rd = [p for p in inputs if Path(p).name == f"{READER_PREFIX}{code}.json"]
if not _rd or len({_hl.sha256((job / p).read_bytes()).hexdigest() for p in _rd}) != 1:
    stop(f"ขาเข้าต้องมี {READER_PREFIX}{code}.json จากกล่อง 2.0ข ด่านขนาด ฉบับเดียว (ได้ {len(_rd)} ไฟล์) "
         "· ข่าวต้องผ่าน 2.0ก คิดผู้อ่าน และ 2.0ข ด่านขนาด ก่อน")
try:
    _rdoc = json.loads((job / _rd[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(_rd[0]).name} ไม่ใช่ JSON ที่ถูกต้อง")
READER = _rdoc.get("ผู้อ่านเป้าหมาย") if isinstance(_rdoc, dict) and _rdoc.get("ข่าว") == code else None
if not isinstance(READER, str) or not READER.strip() or len(READER.strip()) > 100:
    stop(f"{Path(_rd[0]).name} ต้องมี ข่าว = {code} และ ผู้อ่านเป้าหมาย เป็นข้อความไม่ว่าง ไม่เกิน 100 ตัวอักษร (ได้ {READER!r})")
READER = " ".join(READER.split())
PATHS = [g for g in (_rdoc.get("ทางเงิน") or []) if isinstance(g, dict) and g.get("กลุ่มคน")]
if not PATHS:
    stop(f"{Path(_rd[0]).name} ไม่มีทางเงิน · 2.0ข ด่านขนาดต้องใส่อย่างน้อย 1 ทาง")
# รอบแก้ 1 (7 ธ.ค.): ด่านขนาดไม่จอดแล้ว · ทางที่ข่าวยังไม่บอกตัวเลขที่ขยับ ติด ขยับแล้ว false · ทุกทางต้องมีช่องนี้ ห้ามเดา
if not all(isinstance(g.get("ขยับแล้ว"), bool) for g in PATHS):
    stop(f"{Path(_rd[0]).name} ทางเงินทุกทางต้องมีช่อง ขยับแล้ว เป็น true/false · ต้องเป็นผลของ 2.0ข รอบแก้ 1 ขึ้นไป")
PATH_LINES = [f"- {g.get('กลุ่มคน')} · เส้น{g.get('เส้น')} · {g.get('ทิศ')} · ทาง: {g.get('ทาง')}"
              + (f" · ขยับ {g['ขนาด %']}%" if g.get("ขนาด %") is not None else "")
              + ("" if g["ขยับแล้ว"] else " · ข่าวยังไม่บอกตัวเลขที่ขยับ") + f" · วัดด้วย: {g.get('ตัวเลขที่วัดได้')}"
              for g in PATHS]
READER_SAID = (f"ผู้อ่านหลักของข่าวนี้ (กติกาของกล่องอ่านจาก {Path(_rd[0]).name} ที่ด่านขนาดเลือกไว้ ไม่ต้องเลือกเอง): {READER}\n"
               "ทางเงินของข่าวนี้ (กลุ่มแรกคือผู้อ่านหลัก · กลุ่มอื่นใช้เป็นมุมเสริมหรือกิ่งได้):\n" + "\n".join(PATH_LINES) + "\n")

# --- ช่อง หมวดเจาะ ต้องเกิดที่ 2.2 ที่เดียว (⑂ แยกหมวดอ่านทุกไฟล์ .json เล็กของชิ้น · สองค่าที่ไม่ตรงกัน = ทาง other)
def has_cat(p: str) -> bool:
    if not p.lower().endswith(".json"):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and (CAT_KEY in d or (isinstance(d.get("values"), dict) and CAT_KEY in d["values"]))


dup = [rel[p] for p in inputs if has_cat(p)]
if dup:
    stop(f"ขาเข้ามีไฟล์ที่มีช่อง \"{CAT_KEY}\" อยู่แล้ว ({', '.join(dup[:5])}) · ช่องนี้ต้องมีไฟล์เดียวในชิ้น และ 2.2 เป็นคนเขียน "
         "ถ้าส่งต่อไป ⑂ แยกหมวดของเฝ้า 3 อาจเห็นสองค่าแล้วส่งข่าวไปทาง other · ส่งข่าวจากเฝ้า 1 ใหม่ (ชิ้นที่ยังไม่ผ่านกรุ๊ปนี้)")

if stage == "before":
    print(f"ข่าว {code} · ขาเข้า {len(inputs)} ไฟล์ · ผู้อ่านหลัก {READER}")
    write("_form_before.json", {
        "attach": [p for p in inputs if p.endswith((".md", ".json", ".txt"))],
        "prompt": READER_SAID + f"ไฟล์ข่าวของชิ้นนี้: {rel[raw_rel]}\n"
                  f"ชื่อที่ห้ามเอ่ยในคำตอบ (ชื่อสำนักข่าว ชื่อเว็บ และผู้ส่งข่าว · อยู่ในลิงก์ได้): {', '.join(BANNED)}"})
    sys.exit(0)


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = answer["record"]
WEB_LINKS = False
# --- links: ด่านตรวจลิงก์รุ่น 4 (ลอกจากกติกานักเจาะ 11 หมวดของเฝ้า 3, 1 ธ.ค. 2569 · สัญญาไฟล์ข้อ 1.10) แบบกล่องที่ไม่ออกเน็ต
# an AI does not copy a link, it types it again: long links that spell Thai in %E0%B8%.. come out bent, cut short, with
# letters left out, or with other marks between the words (12860013, 12859681, 12860076). Every link in the answer is
# checked here, where it is born, against the links in this job's files: a link that fits exactly one of them becomes
# that link, letter for letter; no clear match = answer again, with the nearest known link and where the two part.
import difflib
import urllib.parse
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
THAI = re.compile(r"[฀-๿]")
bent = lambda u: bool(re.search(r"%(?![0-9A-Fa-f]{2})", u) or (THAI.search(u) and re.search(r"%E0%B[89]", u, re.I)))  # noqa: E731
plain = lambda u: urllib.parse.unquote(u).rstrip("/")  # noqa: E731
host = lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""  # noqa: E731
good = {u.rstrip(".,;:") for p in inputs if p.endswith((".md", ".txt", ".json"))
        for u in LINK.findall((job / p).read_text(encoding="utf-8-sig", errors="replace")) if not bent(u.rstrip(".,;:"))}
known = set(good)
by_plain = {}
for g in known:
    by_plain.setdefault(plain(g), set()).add(g)


def parts(u: str) -> tuple:
    """(site without www., path without .html/.htm/.aspx/.php and the last /, query) of a link, decoded"""
    s = urllib.parse.urlsplit(urllib.parse.unquote(u))
    return (s.netloc.lower().removeprefix("www."), re.sub(r"\.(html?|aspx|php)$", "", s.path.rstrip("/"), flags=re.I),
            s.query)


def only(found: list):
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None


def dropped(u: str, g: str) -> bool:
    """u = g with a few letters left out (not digits), same site."""
    a, b = plain(u), plain(g)
    if host(u) != host(g) or not 0 < len(b) - len(a) <= 12:
        return False
    ops = difflib.SequenceMatcher(None, b, a, autojunk=False).get_opcodes()
    return all(o[0] in ("equal", "delete") for o in ops) and \
        not any(ch.isdigit() for o in ops if o[0] == "delete" for ch in b[o[1]:o[2]])


def same_page(u: str):
    """the page written with or without www., .html, the last /, a 2-letter language folder (/en/): the known address"""
    h, p, q = parts(u)
    lang = lambda path: re.sub(r"^/[a-z]{2}(?=/)", "", path)  # noqa: E731
    g = only([g for g in known if parts(g)[0] == h and parts(g)[1] == p and (not q or parts(g)[2] == q)])
    # no ?query in the answer: the known address whole (this box has no web tool: the query of a file link is part of
    # the page, e.g. a report's ?file=…&n=…, so it is never cut off as the digger's ?trk= is)
    return g or only([g for g in known if parts(g)[0] == h and lang(parts(g)[1]) == lang(p) and parts(g)[2] == q])


def same_id(u: str):
    """the page's own id (16+ hex letters with digits) in one known address of the site"""
    h, p, _ = parts(u)
    ids = [t for t in re.findall(r"(?<![0-9a-z])[0-9a-f]{16,}(?![0-9a-z])", p.lower())
           if re.search(r"\d", t) and re.search(r"[a-f]", t)]
    return only([g for t in ids for g in known if parts(g)[0] == h and t in parts(g)[1].lower()])


SEP = re.compile(r"[+\s ​]+")
words = lambda u: SEP.sub(" ", urllib.parse.unquote(u)).strip().rstrip("/")  # noqa: E731


def same_words(u: str):
    """the same address with other marks between its words (+ · %2B · %20 · %C2%A0 · a space): the one known address"""
    w = words(u)
    return only([g for g in known if parts(g)[0] == parts(u)[0] and words(g) == w])


def same_stem(u: str):
    """a long address typed again wrong after its last folder with a number: the one known address that starts so"""
    h, p, _ = parts(u)
    m = re.match(r"^(.*/[^/]*\d[^/]*)/[^/]{20,}$", p)
    return only([g for g in known if m and parts(g)[0] == h and parts(g)[1].startswith(m.group(1) + "/")])


def fewer_words(u: str):
    """the last folder with up to 6 words (no numbers) left out of a known one: same site and folders before it"""
    h, p, q = parts(u)
    head, _, last = p.rpartition("/")
    mine = last.lower().split("-")

    def fits(g: str) -> bool:
        gh, gp, gq = parts(g)
        ghead, _, glast = gp.rpartition("/")
        theirs = glast.lower().split("-")
        if gh != h or ghead != head or gq != q or not 0 < len(theirs) - len(mine) <= 6 or len(mine) < 3:
            return False
        it = iter(theirs)
        if not all(w in it for w in mine):
            return False
        left = list(theirs)
        for w in mine:
            left.remove(w)
        return not any(ch.isdigit() for w in left for ch in w)
    return only([g for g in known if fits(g)])


def mend(u: str):
    if u in known:
        return u
    same = by_plain.get(plain(u)) or set()
    if len(same) == 1:
        return next(iter(same))
    g = same_page(u)
    if g:
        return g
    longer = [g for g in known if g.startswith(u) and len(g) > len(u)]
    if len(longer) == 1 and not bent(re.sub(r"%[0-9A-Fa-f]?$", "", u)) and u.split("://", 1)[-1].strip("/").count("/"):
        return longer[0]
    twins = [g for g in known if dropped(u, g)]
    if len(twins) == 1:
        return twins[0]
    for g in [same_words(u), same_id(u), same_stem(u), fewer_words(u)]:
        if g:
            return g
    if bent(u):
        near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                       if g.split("?", 1)[0] == u.split("?", 1)[0]), reverse=True)
        if near and near[0][0] >= 0.8 and (len(near) == 1 or near[0][0] - near[1][0] >= 0.05):
            return near[0][1]
        return None
    return u if WEB_LINKS else None


def nearest(u: str):
    """the known address of the same site closest to u (for the message only, never to mend)"""
    near = sorted(((difflib.SequenceMatcher(None, u, g, autojunk=False).ratio(), g) for g in known
                   if parts(g)[0] == parts(u)[0]), reverse=True)
    return near[0][1] if near and near[0][0] >= 0.8 else None


def where_apart(u: str, g: str) -> str:
    i = next((k for k, (a, b) in enumerate(zip(u, g)) if a != b), min(len(u), len(g)))
    j = 0
    while j < min(len(u), len(g)) - i and u[-1 - j] == g[-1 - j]:
        j += 1
    cut = lambda s: s[max(0, i - 8):len(s) - max(0, j - 8)]  # noqa: E731
    return f"ต่างกันตั้งแต่ตัวที่ {i + 1}: ลิงก์ที่ส่งมาตรวจ `{cut(u)}` · ลิงก์ในไฟล์ที่แนบ `{cut(g)}` (ทั้งเส้น: {g[:300]})"


wrong = []


def mended(x):
    if isinstance(x, str):
        def one(m):
            u = m.group(0).rstrip(".,;:")
            g = mend(u)
            if g is None:
                wrong.append(u)
                return m.group(0)
            return g + m.group(0)[len(u):]
        return LINK.sub(one, x)
    if isinstance(x, list):
        return [mended(v) for v in x]
    if isinstance(x, dict):
        return {k: mended(v) for k, v in x.items()}
    return x


r = mended(r)
if wrong:
    u = wrong[0]
    why = ("ลิงก์นี้เพี้ยน (ตัวอักษรไทยหรือ % แทรกในรหัสลิงก์) และไม่ตรงกับลิงก์ใดในไฟล์ที่แนบ" if bent(u) else
           "กล่องนี้ไม่ได้เปิดเว็บ ลิงก์ต้องคัดจากไฟล์ที่แนบ แต่ลิงก์นี้ไม่มีในไฟล์ใดเลย")
    write("_form_result.json", {"error": f"{why}: {u[:300]} · คัดลอกลิงก์จากไฟล์ที่แนบทุกตัวอักษร"
                                         " ถ้าหาไม่เจอ ให้อ้างชื่อไฟล์หรือหน้าที่มีอยู่แทน ห้ามพิมพ์ลิงก์ขึ้นเอง"
                                         + (f" (มีลิงก์แบบนี้ {len(set(wrong))} ลิงก์)" if len(set(wrong)) > 1 else "")
                                         + (f" · {where_apart(u, nearest(u))}" if nearest(u) else ""),
                                "retry": True})
    sys.exit(0)

# --- ตรวจคำตอบ
def outlet_names(x, key: str = "") -> list:
    """[(ช่อง, [ชื่อที่ห้ามเอ่ยที่เจอ])] ในข้อความทุกช่องของคำตอบ ไม่นับในลิงก์ (ลิงก์ข่าวต้นทางเป็นไฟล์ภายใน สัญญาไฟล์ข้อ 6)
    ชื่ออังกฤษหรือโดเมนต้องเป็นคำเต็ม (example ใน example-… เจอ · bot ใน robot ไม่เจอ) · ชื่อภาษาไทยหาแบบคำย่อยในประโยค"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in outlet_names(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in outlet_names(v, key)]
    if not isinstance(x, str):
        return []
    t = LINK.sub(" ", x).lower()
    found = [w for w in CHECKED if (re.search(rf"(?<![a-z0-9]){re.escape(w.lower())}(?![a-z0-9])", t)
                                   if re.fullmatch(r"[a-z0-9 .\-]+", w.lower()) else w.lower() in t)]
    return [(key, found)] if found else []


one_line =lambda v: " ".join(v.split()) if isinstance(v, str) else ""  # noqa: E731
flat = {k: one_line(v) for k, v in r.items() if isinstance(v, str)}
four = {k: one_line((r.get("คำถามสี่ข้อ") or {}).get(k)) for k in FOUR}
checks = [("สิ่งที่เกิดขึ้น", 20), ("ทำไมผู้อ่านหลักต้องรู้", 20), ("ใครได้ใครเสีย", 10), ("คำถามหลัก", 10),
          ("คำตอบที่ต้นทางให้แล้ว", 10)]
short = [k for k, n in checks if len(flat.get(k) or "") < n] + [f"คำถามสี่ข้อ.{k}" for k in FOUR if len(four[k]) < 10]
todo = [one_line(x) for x in r.get("สิ่งที่ควรตรวจต่อ") or [] if len(one_line(x)) >= 10]
problems = []
if short:
    problems.append("ช่องที่ว่างหรือสั้นเกินไป: " + ", ".join(short))
if not todo:
    problems.append("สิ่งที่ควรตรวจต่อ ต้องมีอย่างน้อย 1 ข้อ ข้อละหนึ่งเรื่อง")
asks = [("คำถามหลัก", flat.get("คำถามหลัก") or "")] + [(f"คำถามสี่ข้อ.{k}", four[k]) for k in FOUR]
not_q = [k for k, q in asks if q and not q.rstrip("”\"' ").endswith("?")]
if not_q:
    problems.append("ต้องเป็นคำถามลงท้ายด้วย ?: " + ", ".join(not_q))
mine = [k for k, q in asks if FIRST_PERSON.search(q)]
if mine:
    problems.append("คำถามต้องถามเรื่องตัวข่าวแทนผู้อ่านหลัก ไม่ใช่คำถามบริการส่วนตัวที่มีคำว่า ฉัน/ผม (" + ", ".join(mine)
                    + ") · ดูหัวข้อ \"ตั้งคำถามจากมุมผู้อ่านหลัก\" ในคู่มือ")
said_out = outlet_names(r)
if said_out:
    problems.append("ห้ามเอ่ยชื่อสำนักข่าว ชื่อเว็บข่าว หรือผู้ส่งข่าว (สัญญาไฟล์ข้อ 6): "
                    + " · ".join(f"{k} มีคำว่า {', '.join(ws)}" for k, ws in said_out[:5])
                    + " · ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน ส่วนลิงก์ข่าวใช้ได้ตามเดิม")
i = raw_text.find("## เนื้อข่าว")
body = raw_text[i + len("## เนื้อข่าว"):].strip("\r\n") if i >= 0 else ""
if not body.strip() and r.get("สถานะการอ่าน") == "อ่านจากเนื้อข่าวที่เฝ้า 1 คัดจากลิงก์ต้นทาง":
    problems.append("ไฟล์ข่าวไม่มีเนื้อข่าว แต่สถานะการอ่านบอกว่าอ่านจากเนื้อข่าว ให้เลือก “ไม่มีเนื้อข่าว” และเขียนข้อจำกัด")
# --- ปี พ.ศ. (5 ธ.ค. 2569 คุณTop ตรวจ 2.1: ใบงานเขียน "4 ธ.ค. 2026" คู่กับ "ปี 2593" ในใบเดียว เพราะเวลาเผยแพร่บนหัวใบข่าว
# เป็น ค.ศ. ภาษาอังกฤษ "December 5, 2026") · บล็อกนี้เหมือนกันทุกตัวอักษรในกติกา 2.1 และ 2.2
# ปี 20xx ที่ต่อจากชื่อเดือนไทย คำว่า ปี หรือ ค.ศ. = ตอบใหม่ · เว้นปีที่เนื้อข่าว (ใต้ ## เนื้อข่าว) เขียนไว้เอง เช่น "Vision 2030"
# ไม่นับหัวใบข่าว (ที่มาของปีผิด) และไม่นับในลิงก์ · ปีที่อยู่เดี่ยว ๆ ไม่จับ เพราะเป็นชื่อแผนหรือรุ่นได้
CE_YEAR = re.compile(r"(?:(?:ม\.ค|ก\.พ|มี\.ค|เม\.ย|พ\.ค|มิ\.ย|ก\.ค|ส\.ค|ก\.ย|ต\.ค|พ\.ย|ธ\.ค)\.?|มกราคม|กุมภาพันธ์|มีนาคม"
                     r"|เมษายน|พฤษภาคม|มิถุนายน|กรกฎาคม|สิงหาคม|กันยายน|ตุลาคม|พฤศจิกายน|ธันวาคม|ปี|ค\.ศ\.)\s*(20\d\d)(?!\d)")
_at = raw_text.find("## เนื้อข่าว")
BODY_YEARS = set(re.findall(r"(?<!\d)20\d\d(?!\d)", raw_text[_at:] if _at >= 0 else ""))


def ce_years(x, key: str = "") -> list:
    """[(ช่อง, ข้อความ)] ปี ค.ศ. ในทุกช่องข้อความของคำตอบ ที่เนื้อข่าวไม่ได้เขียนไว้เอง"""
    if isinstance(x, dict):
        return [hit for k, v in x.items() for hit in ce_years(v, f"{key}.{k}" if key else k)]
    if isinstance(x, list):
        return [hit for v in x for hit in ce_years(v, key)]
    if not isinstance(x, str):
        return []
    return [(key, m.group(0)) for m in CE_YEAR.finditer(LINK.sub(" ", x)) if m.group(1) not in BODY_YEARS]


ce = ce_years(r)
if ce:
    problems.append("ปีต้องเขียนเป็น พ.ศ. (ค.ศ. + 543 เช่น 4 ธ.ค. 2569): "
                    + " · ".join(f"{k} มี \"{t}\"" for k, t in ce[:8])
                    + " · ถ้าเนื้อข่าวไม่บอกปี ใช้ปีของเวลาเผยแพร่แล้วแปลงเป็น พ.ศ.")
if problems:
    write("_form_result.json", {"error": " · ".join(problems), "retry": True})
    sys.exit(0)

# หัวข่าว: บรรทัด - หัวข้อข่าว: ของใบข่าว → ช่อง title ของ _คัดข่าว → หัวเรื่องบรรทัดแรก (ตัด "<ชื่อเว็บ> — " ที่นำหน้าออก
# ไม่ว่าเว็บไหน เพราะใบข่าวของทีมขึ้นต้นแบบ "# <ชื่อเว็บ> — <หัวข่าว>")
title = field("หัวข้อข่าว") or " ".join(str(pick.get("title") or "").split()) or \
    re.sub(r"^#\s*(?:[^—\n]{1,40}?\s—\s)?", "", (raw_text.splitlines() or [""])[0]).strip()
status = r["สถานะการอ่าน"]
raw_names = [rel[p] for p in inputs]

# รายละเอียดข่าว: แบบ 1.1 v2 แต่ไม่มีบรรทัด สำนักข่าว / ผู้ส่ง (ชื่อสำนักข่าวห้ามไปถึงนักเขียน สัญญาไฟล์ข้อ 6 ·
# ของเดิมเขียนชื่อเว็บเดียวตายตัว) · ชื่อเว็บและผู้ส่งยังอยู่ในใบข่าวกับ _คัดข่าว ใน ข้อมูลดิบ/ สำหรับโปรแกรม
detail = (f"# {title}\n\n"
          "- ที่มา: ใบข่าวต้นทางที่เฝ้า 1 คัดมา (ไม่เขียนชื่อสำนักข่าวหรือผู้ส่ง เพราะห้ามเอ่ยชื่อสำนักข่าว)\n"
          f"- เวลาเผยแพร่: {field('เวลา') or 'ไม่พบข้อมูล'}\n"
          f"- หมวดหมู่: {field('หมวดหมู่') or 'ไม่พบข้อมูล'}\n"
          f"- แท็ก: {field('แท็ก') or 'ไม่พบข้อมูล'}\n"
          f"- ลิงก์ต้นทาง: <{link}>\n"
          f"- สถานะการอ่าน: {status}\n"
          f"- ต้นฉบับ: [ข้อมูลดิบ/{rel[raw_rel]}](ข้อมูลดิบ/{rel[raw_rel]})\n\n"
          "## เนื้อข่าว\n\n"
          + (body + "\n" if body.strip() else f"ไฟล์ข่าวจากเฝ้า 1 ไม่มีเนื้อข่าว · ลิงก์ต้นทาง <{link}> · ข้อจำกัด: {flat.get('ข้อจำกัด') or 'ไม่ได้ระบุ'}\n"))


def para(k: str) -> str:
    v = r.get(k)
    return v.strip() if isinstance(v, str) else ""


sheet = [f"# ใบงานผู้อ่าน — {code}", "", f"รหัสข่าว: {code}", "",
         "## ไฟล์ต้นฉบับที่แนบ", "",
         *[f"- [ข้อมูลดิบ/{n}](ข้อมูลดิบ/{n})" for n in raw_names],
         f"- [รายละเอียดข่าว-{code}.md](รายละเอียดข่าว-{code}.md)", "",
         "## ที่มาและสถานะการอ่าน", "", f"ข่าวต้นทาง: [ลิงก์]({link})", "", status, "",
         "## สิ่งที่เกิดขึ้น", "", para("สิ่งที่เกิดขึ้น"), "",
         "## ผู้อ่านหลัก", "", READER, "", f"(กติกาของกล่องอ่านจาก [ข้อมูลดิบ/{rel[_rd[0]]}](ข้อมูลดิบ/{rel[_rd[0]]}) ที่ 2.0ข ด่านขนาดเขียน)", "",
         "## ทางเงินของข่าวนี้", "", *PATH_LINES, "",
         "## ทำไมผู้อ่านหลักต้องรู้", "", para("ทำไมผู้อ่านหลักต้องรู้"), "",
         "## ใครได้ใครเสีย", "", para("ใครได้ใครเสีย"), "",
         "## คำถามหลักของผู้อ่าน", "", f"“{para('คำถามหลัก').strip('“”')}”", "",
         "## คำถามสี่ข้อ", "", *[f"{k}. {name}: {four[name]}" for k, name in enumerate(FOUR, 1)], "",
         "## คำตอบที่ต้นทางให้แล้ว", "", para("คำตอบที่ต้นทางให้แล้ว"), "",
         "## สิ่งที่ควรตรวจต่อและหลักฐานที่ต้องหา", "", *[f"- {t}" for t in todo], ""]
for k, head in (("สินทรัพย์และราคาที่เกี่ยวข้อง", "สินทรัพย์และราคาที่เกี่ยวข้อง"),
                ("ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว", "ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว"), ("ข้อจำกัด", "ข้อจำกัด")):
    if para(k):
        sheet += [f"## {head}", "", para(k), ""]
sheet += ["## รายการไฟล์ในชิ้นงาน", "",
          "- ข้อมูลดิบ: " + ", ".join(f"[ข้อมูลดิบ/{n}](ข้อมูลดิบ/{n})" for n in raw_names),
          f"- รายละเอียดข่าว: [รายละเอียดข่าว-{code}.md](รายละเอียดข่าว-{code}.md)",
          f"- ใบงานผู้อ่าน: [ใบงานผู้อ่าน-{code}.md](ใบงานผู้อ่าน-{code}.md)",
          "- ผลเจาะ: ยังไม่ถึงขั้นผลิต", ""]

files = [{"name": f"{code}/ข้อมูลดิบ/{rel[p]}", "from": p} for p in inputs]
files += [{"name": f"{code}/รายละเอียดข่าว-{code}.md", "text": detail},
          {"name": f"{code}/ใบงานผู้อ่าน-{code}.md", "text": "\n".join(sheet)}]
print(f"ข่าว {code}: ผู้อ่าน {READER[:60]} · ตรวจต่อ {len(todo)} ข้อ")
write("_form_result.json", {"port": PORT, "files": files})
