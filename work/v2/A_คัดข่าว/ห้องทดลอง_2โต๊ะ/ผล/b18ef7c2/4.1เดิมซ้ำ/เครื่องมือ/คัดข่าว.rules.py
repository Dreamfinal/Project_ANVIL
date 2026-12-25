"""กติกาของกล่อง "4.1 บก.คัดข่าว" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 4 · คัดข่าว v2 · AI คิดอย่างเดียว ไม่ออกเน็ต)

ANVIL รัน `python คัดข่าว.rules.py before|after <โฟลเดอร์งาน>`
before: หาใบข่าว (ไฟล์ .md 1 ไฟล์ที่ไม่ขึ้นต้นด้วย _ · มาจากเว็บไหนก็ได้ ต้องมีเนื้อข่าว) อ่านเรื่องใน Note "ลำดับเทรนด์" แบบเดียวกับ 🗂 ตู้เอกสาร
        แล้วบอก AI ว่าผู้อ่านเป้าหมายคือใคร ตอนนี้กี่โมง ข่าวลงเมื่อไร และมีเรื่องเทรนด์อะไรบ้าง
after:  ตรวจคะแนน 8 ข้อของ AI (0–5 ทุกข้อ พร้อมเหตุผลหนึ่งบรรทัด) แล้วกติกาเป็นคนรวมคะแนนและตัดสิน
        คะแนนรวม >= เกณฑ์ผ่าน → ทาง "ผ่าน" · น้อยกว่า → ทาง "ตกรอบ" (ความเห็นของ AI ในช่อง port ใช้แค่จดไว้ดู)
        เช็กข่าวซ้ำ (คุณTop 4 ธ.ค.: ข่าวมาจากหลายเว็บ ต้องมีตัวคัดว่าข่าวเดียวกันไหม): กติกายื่นรายการข่าวที่ส่งต่อแล้ว
        ใน KEEP_HOURS ชั่วโมงล่าสุด (Note "ข่าวที่ส่งต่อแล้ว v2" ที่กติกาเขียนเอง) ให้ AI ดู · AI บอกว่าเป็นเรื่องเดียวกับข่าวไหน
        และมีอะไรใหม่ไหม · เรื่องเดียวกันและไม่มีอะไรใหม่ → ทาง "ซ้ำ" ไม่ว่าคะแนนเท่าไร · มีอะไรใหม่ = ข่าวต่อเนื่อง ตัดสินด้วยคะแนนตามปกติ
        ข่าวที่ผ่านถูกเขียนต่อท้าย Note นั้น (ข่าวเก่ากว่า KEEP_HOURS ถูกลบออก) · กล่องตั้งทำทีละงาน ข่าวถัดไปจึงเห็นข่าวก่อนหน้าเสมอ
        กล่องนี้เป็นประตูเดียวของสาย v2 (สัญญาไฟล์ กติกากลางข้อ 1): รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว
        ชิ้นงานที่ออกเป็นโฟลเดอร์ <รหัสข่าว>/ ตามสัญญาไฟล์ v2 (work/v2/สัญญาไฟล์.md หัวข้อ เฝ้า 1 · กรุ๊ป 4):
            <รหัสข่าว>/ข่าวต้นทาง-<รหัสข่าว>.md   ใบข่าวตรงทุกไบต์ เปลี่ยนแค่ชื่อ (from) · กล่องหลังจากนี้หาด้วยชื่อนี้
            <รหัสข่าว>/<ไฟล์ขาเข้าอื่นทุกไฟล์>      คัดลอกตรงทุกไบต์ (from) เช่น _data-*.json
            <รหัสข่าว>/ใบคะแนนข่าว-<รหัสข่าว>.md   สำหรับคนอ่าน
            <รหัสข่าว>/_คัดข่าว-<รหัสข่าว>.json    สำหรับโปรแกรม (รหัส ลิงก์ข่าว ชื่อที่ห้ามเอ่ย · ช่อง title = หัวข่าว)
        และค่าติดชิ้นงาน (values) = ค่าที่ 1.4 ติดมา (url, title) ตรงตามเดิม ตู้เอกสารอ่านหัวข่าวจากช่อง title ตรงนี้
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดตรงไหน · ขาเข้าผิด = หยุด ไม่เรียก AI (ทำซ้ำก็ไม่ดีขึ้น)
งานที่พังจนครบจำนวนครั้ง ANVIL ส่งไฟล์ขาเข้าออกทางงานพัง ("พักงาน") ของกล่องเอง
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---- ค่าที่ตั้งได้ (ตั้งที่นี่ที่เดียว · คู่มือและกล่องอื่นห้ามเขียนค่าเหล่านี้ไว้เอง) ----------------------------
TARGET_READER = "นักลงทุนไทย"  # ผู้อ่านเป้าหมาย: กล่องหลังจากนี้อ่านจากช่อง "ผู้อ่านเป้าหมาย" ใน _คัดข่าว-<เลขข่าว>.json
PASS_SCORE = 18                # เกณฑ์ผ่าน: คะแนนรวม (เต็ม 40) ตั้งแต่เท่านี้ขึ้นไป = ผ่าน · จูนทีหลังได้ที่บรรทัดนี้บรรทัดเดียว
NOTE_NAME = "ลำดับเทรนด์"       # Note ที่ติดกับกล่องนี้ (Note เดียวกับที่ 🗂 ตู้เอกสาร ใช้เรียงคิว)
SENT_NOTE = "ข่าวที่ส่งต่อแล้ว v2"  # Note ที่ติดแบบให้โปรแกรมอ่านและเขียน: รายการข่าวที่ผ่าน ใช้เช็กข่าวซ้ำ (กติกาเขียนเอง)
KEEP_HOURS = 48                # ข่าวที่ผ่านนานกว่านี้ไม่นับว่าซ้ำแล้ว (ลบออกจาก Note ตอนเขียน)
RESULT_NOTE = "ผลคัดข่าว v2"   # Note ให้คนอ่าน (ไม่บังคับ): ทุกข่าวที่คัด ผล คะแนนรวม คะแนนรายข้อ ข่าวใหม่อยู่บน · เก็บ KEEP_HOURS ชั่วโมง
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชื่อสำนักข่าวที่ห้ามโผล่ในเหตุผล (กติกากลางข้อ 6) · เพิ่มชื่อเว็บกับผู้ส่งของแต่ละข่าวเอง
# ---------------------------------------------------------------------------------------------------------------

CRITERIA = ["กระทบเงิน", "ขนาดตัวเลข", "ความสด", "ความโดดเด่น", "ความขัดแย้ง", "ความแปลก", "ใกล้ตัว", "ตรงเทรนด์"]
PORT_PASS, PORT_CUT, PORT_DUP = "ผ่าน", "ตกรอบ", "ซ้ำ"
NEWS_FILE = "ข่าวต้นทาง-{}.md"  # ชื่อกลางของใบข่าวที่ส่งต่อ (สัญญาไฟล์ กติกากลางข้อ 1)
TH = timezone(timedelta(hours=7))

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool) -> None:
    """เขียนเหตุผลภาษาไทยแล้วจบ · retry True = ให้ AI ตอบใหม่ · False = งานนี้ทำต่อไม่ได้ (ไปทางงานพัง)"""
    write("_form_before.json" if stage == "before" else "_form_result.json", {"error": why, "retry": retry})
    sys.exit(0)


# ---- ตรวจเครื่อง: เครื่องรับงานต้องส่งชิ้นงานเป็นโฟลเดอร์ และคัดลอกไฟล์ตรงทุกไบต์ได้ (ANVIL ข้อ 211) -------------
caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", False)
ports = info.get("ports_out") or []
if not all(x in ports for x in (PORT_PASS, PORT_CUT, PORT_DUP)):
    stop(f"กล่องนี้ต้องมีทางออกชื่อ \"{PORT_PASS}\" \"{PORT_CUT}\" และ \"{PORT_DUP}\" (ตอนนี้มี {', '.join(ports) or 'ไม่มี'})", False)

# ---- ตรวจขาเข้า: ใบข่าว 1 ไฟล์ (เว็บไหนก็ได้) ที่มีเนื้อข่าว และยังไม่เคยผ่านการคัด ------------------------------
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
done_before = [p for p in inputs if Path(p).name.startswith(("_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-"))]
if done_before:
    stop(f"ข่าวนี้ผ่านการคัดมาแล้ว (มี {', '.join(Path(p).name for p in done_before)}) · ไม่คัดซ้ำ", False)
raws = [p for p in inputs if p.lower().endswith(".md") and not Path(p).name.startswith("_")]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีใบข่าว (ไฟล์ .md ที่ไม่ขึ้นต้นด้วย _) 1 ไฟล์ (ได้ {len(raws)}: {', '.join(inputs[:5]) or 'ไม่มีไฟล์'})", False)
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


i = raw_text.find("## เนื้อข่าว")
body = raw_text[i + len("## เนื้อข่าว"):].strip() if i >= 0 else ""
body_lines = [x for x in body.splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")]
if not body_lines:
    stop(f"ใบข่าว {Path(raw_rel).name} ไม่มีเนื้อข่าว (หัวข้อ \"## เนื้อข่าว\" ว่างหรือไม่มี) · คัดจากหัวข้ออย่างเดียวไม่ได้", False)

# ค่าที่กรุ๊ปหาข่าวติดมากับชิ้นงาน (worker เขียนเป็น _data-<n>.json = {"values": {...}}) · ส่งต่อแบบเดิมทุกช่อง
values: dict = {}
for p in inputs:
    if re.fullmatch(r"_data(-\d+)?b?\.json", Path(p).name):
        try:
            d = json.loads((job / p).read_text(encoding="utf-8-sig"))
        except ValueError:
            stop(f"{Path(p).name} ในขาเข้าไม่ใช่ JSON ที่อ่านได้", False)
        if isinstance(d, dict) and isinstance(d.get("values"), dict):
            values = dict(d["values"])
            break
link = str(values.get("url") or field("ลิงก์ต้นทาง")).strip().strip("<>").strip()
if not re.fullmatch(r"https?://[^\s/]+\.[^\s/]+(/\S*)?", link):
    stop(f"หาลิงก์ข่าวไม่เจอ (ไม่มีช่อง url ที่ติดมากับชิ้นงาน และบรรทัด \"- ลิงก์ต้นทาง:\" ในใบข่าวไม่ใช่ลิงก์: {link or 'ไม่มี'})", False)
code = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]  # รหัสข่าว: คิดที่นี่ที่เดียว กล่องอื่นอ่านจาก _คัดข่าว
host = re.sub(r"^www\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
sender = " ".join(field("ผู้ส่ง").split())
labels = host.split(".")[:-1]  # ตัดส่วนท้าย (.com .th) · ชื่อเว็บ = ส่วนก่อนนั้น เช่น news.example.co.th → example
if len(labels) > 1 and labels[-1] in ("co", "or", "go", "ac", "in", "com", "net", "org"):
    labels = labels[:-1]
site = labels[-1] if labels else host
banned = list(OUTLET_WORDS)
for w in (site, host, sender, re.sub(r"^สำนักข่าว\s*", "", sender)):
    # คำสั้นเป็นคำธรรมดาได้ (bot.or.th → bot · สำนักข่าวไทย → ไทย จะตีกลับ "นักลงทุนไทย") จึงไม่ใส่: อังกฤษ/ตัวเลข < 4 · ไทย < 5
    short = len(w) < (4 if re.fullmatch(r"[ -~]+", w) else 5)
    if w and not short and w.lower() not in [b.lower() for b in banned]:
        banned.append(w)
title = " ".join(str(values.get("title") or field("หัวข้อข่าว")).split())
if not title:
    stop("หาหัวข่าวไม่เจอ (ไม่มีช่อง title ที่ติดมากับชิ้นงาน และไม่มีบรรทัด \"- หัวข้อข่าว:\" ในใบข่าว)", False)
if not str(values.get("title") or "").strip():
    values["title"] = title  # ตู้เอกสาร 4.2 ค้นคำในช่องนี้ (field: "title")
values.setdefault("url", link)

# ---- Note "ลำดับเทรนด์": อ่านแบบเดียวกับ server/anvil/cabinet_rules.py read_note (ตู้เอกสาร) ทุกตัวอักษร -------------
_LINE = re.compile(r"^\s*(\d{1,4})\s*[.)]?\s*(.*)$")
_SPLIT = re.compile(r"\s*[,，、;]\s*")


def read_note(text: str) -> list[dict]:
    topics = []
    for n, line in enumerate((text or "").splitlines(), 1):
        mm = _LINE.match(line)
        if not mm:
            continue
        rest = mm.group(2).strip()
        name, _, after = rest.partition(":") if ":" in rest else rest.partition("：")
        name = name.strip()
        if not name:
            continue
        words = [w.strip() for w in _SPLIT.split(after) if w.strip()] if after.strip() else [name]
        topics.append({"rank": int(mm.group(1)), "line": n, "name": name[:80], "words": [w[:80] for w in words[:50]]})
    topics.sort(key=lambda t: (t["rank"], t["line"]))
    return topics[:200]


try:
    pj = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    pj = {}
note = (pj.get("notes") or {}).get(NOTE_NAME)
if not isinstance(note, dict) or not note.get("file"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{NOTE_NAME}\" (ติดได้ที่แถบขวาของกล่อง โหมดให้โปรแกรมอ่าน) "
         "ไม่มี Note ก็ให้คะแนนข้อตรงเทรนด์ไม่ได้", False)
topics = read_note((job / note["file"]).read_text(encoding="utf-8-sig"))
names = [t["name"] for t in topics]

# ---- Note "ข่าวที่ส่งต่อแล้ว v2": หนึ่งบรรทัดต่อข่าวที่ผ่าน
# "- <เวลาไทย> [<รหัส>] <หัวข่าว> :: <เรื่องโดยย่อ> :: เหตุการณ์: <เหตุการณ์ 1> ; <เหตุการณ์ 2> …"
# จดทุกเหตุการณ์ในข่าว ไม่ใช่แค่เรื่องหลัก เพราะข่าวรวม (เช่น ภาวะตลาดน้ำมัน) มีหลายเรื่องในชิ้นเดียว
# ข่าวเดี่ยวที่มาทีหลังต้องเทียบเจอ (4 ธ.ค.: ข่าว EIA สต็อกน้ำมันหลุด เพราะบรรทัดของข่าว WTI มีแค่เรื่องฮอร์มุซ)
SENT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([0-9a-f]{10})\] (.*)$")
sent_note = (pj.get("notes") or {}).get(SENT_NOTE)
if not isinstance(sent_note, dict) or not sent_note.get("file") or not sent_note.get("editable"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{SENT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ไม่มี Note นี้ก็เช็กข่าวซ้ำไม่ได้", False)
sent_path = job / sent_note["file"]
sent_text = sent_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
NOW = datetime.now(TH)
recent: dict = {}  # รหัส → "หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์: …" ของข่าวที่ผ่านใน KEEP_HOURS ชั่วโมงล่าสุด (บรรทัดรุ่นแรกไม่มีเหตุการณ์ ก็อ่านได้)
for ln in sent_text.splitlines():
    mm = SENT_LINE.match(ln)
    if mm and NOW - datetime.strptime(mm.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS):
        recent[mm.group(2)] = mm.group(3)
if code in recent:
    stop(f"ข่าวนี้ (รหัส {code} ลิงก์เดียวกัน) ผ่านและส่งต่อไปแล้วเมื่อไม่เกิน {KEEP_HOURS} ชั่วโมงก่อน · ไม่คัดซ้ำ", False)

if stage == "before":
    now = NOW
    when = field("เวลา")
    age = "คำนวณไม่ได้ (อ่านเวลาในไฟล์ไม่ออก)"
    for fmt in ("%A %B %d, %Y %H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%d/%m/%Y %H:%M"):  # แต่ละเว็บเขียนเวลาไม่เหมือนกัน
        try:
            posted = datetime.strptime(when.split(" (")[0].strip(), fmt).replace(tzinfo=TH)
        except ValueError:
            continue
        h = (now - posted).total_seconds() / 3600
        age = f"ประมาณ {h:.0f} ชั่วโมง" if h >= 0 else "เวลาในไฟล์อยู่หลังเวลาตอนนี้ ให้ถือว่าเป็นข่าวใหม่มาก"
        break
    lines = [f"{k}. {t['name']}: {', '.join(t['words'])}" for k, t in enumerate(topics, 1)]
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):",
        f"- ผู้อ่านเป้าหมาย: {TARGET_READER} · ข้อ \"กระทบเงิน\" และ \"ใกล้ตัว\" ให้มองจากคนกลุ่มนี้",
        f"- เวลาตอนนี้ (เวลาไทย): {now:%Y-%m-%d %H:%M}",
        f"- เวลาของข่าวตามไฟล์: {when or 'ไม่มี'} · ห่างจากตอนนี้ {age} (ถือว่าเวลาในไฟล์เป็นเวลาไทย)",
        f"- เรื่องใน Note \"{NOTE_NAME}\" ตามลำดับ (ชื่อเรื่อง: คำที่ใช้หา) · ช่อง \"เทรนด์ที่ตรง\" ใช้ชื่อเรื่องตามนี้ทุกตัวอักษร:",
        *(["  " + x for x in lines] or ["  (ยังไม่มีเรื่อง: ตอบ \"เทรนด์ที่ตรง\" เป็น [] และให้ \"ตรงเทรนด์\" 0 คะแนน)"]),
        f"- ข่าวที่ส่งต่อไปแล้วใน {KEEP_HOURS} ชั่วโมงล่าสุด (รหัส: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์ทุกเรื่องในข่าวนั้น คั่นด้วย ;) · "
        "ใช้ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" · เทียบเหตุการณ์หลักของข่าวนี้กับทุกเหตุการณ์ของทุกข่าว:",
        *(["  " + f"{k}: {v}" for k, v in recent.items()] or ["  (ยังไม่มี: ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" เป็น \"\")"]),
    ])
    print(f"ข่าว {code} ({host}) · ขาเข้า {len(inputs)} ไฟล์ · เรื่องใน Note {len(topics)}")
    write("_form_before.json", {"attach": [raw_rel], "prompt": prompt})
    sys.exit(0)

# ---- after: ตรวจคำตอบ ----------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
r = answer.get("record") if isinstance(answer, dict) else None
asked = answer.get("port") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
problems = []
if asked not in (PORT_PASS, PORT_CUT):
    problems.append(f"port ต้องเป็น \"{PORT_PASS}\" หรือ \"{PORT_CUT}\" (ได้ {asked!r})")
LINK = re.compile(r"https?://|www\.", re.I)


def line_of(v) -> str:
    return " ".join(v.split()) if isinstance(v, str) else ""


def bad_words(label: str, text: str) -> None:
    if LINK.search(text):
        problems.append(f"{label} มีลิงก์ · กล่องนี้ไม่เขียนลิงก์ ให้เขียนเป็นคำพูดธรรมดา")
    hit = [w for w in banned if w.lower() in text.lower()]
    if hit:
        problems.append(f"{label} เอ่ยชื่อสำนักข่าว ({', '.join(hit)}) · ห้ามเอ่ยชื่อสำนักข่าว ให้พูดถึงตัวข่าวหรือคนพูดจริงแทน")


summary = line_of(r.get("เรื่องโดยย่อ"))
if not 10 <= len(summary) <= 400:
    problems.append("เรื่องโดยย่อ ต้องเป็นประโยคเดียว ยาว 10–400 ตัวอักษร")
bad_words("เรื่องโดยย่อ", summary)
EVENTS_MAX = 6
events = r.get("เหตุการณ์ในข่าว")
if not isinstance(events, list) or not all(isinstance(x, str) for x in events):
    problems.append("เหตุการณ์ในข่าว ต้องเป็นรายการข้อความ (เหตุการณ์หลักเป็นข้อแรก)")
    events = []
events = [line_of(x) for x in events]
if not 1 <= len(events) <= EVENTS_MAX:
    problems.append(f"เหตุการณ์ในข่าว ต้องมี 1–{EVENTS_MAX} ข้อ (ได้ {len(events)}) · ข่าวรวมหลายเรื่องให้เลือกเรื่องที่มีตัวเลขหรือการตัดสินใจ")
for k, ev in enumerate(events, 1):
    if not 8 <= len(ev) <= 160:
        problems.append(f"เหตุการณ์ในข่าว ข้อ {k} ต้องยาว 8–160 ตัวอักษร (ใคร ทำอะไร เมื่อไร ตัวเลขหลัก)")
    elif ";" in ev or "::" in ev:
        problems.append(f"เหตุการณ์ในข่าว ข้อ {k} ห้ามมี ; หรือ :: (ใช้เป็นตัวคั่นใน Note) ให้แยกเป็นอีกข้อแทน")
    bad_words(f"เหตุการณ์ในข่าว ข้อ {k}", ev)
scores = r.get("คะแนน")
clean: dict = {}
if not isinstance(scores, dict):
    problems.append("คะแนน ต้องเป็นแบบฟอร์มที่มีครบ 8 ข้อ")
    scores = {}
extra = [k for k in scores if k not in CRITERIA]
if extra:
    problems.append(f"คะแนนมีข้อที่ไม่รู้จัก: {', '.join(map(str, extra))} (มีได้แค่ {', '.join(CRITERIA)})")
for c in CRITERIA:
    item = scores.get(c)
    if not isinstance(item, dict):
        problems.append(f"คะแนนขาดข้อ {c}")
        continue
    s, why = item.get("คะแนน"), line_of(item.get("เหตุผล"))
    if isinstance(s, bool) or not isinstance(s, int) or not 0 <= s <= 5:
        problems.append(f"{c}: คะแนนต้องเป็นจำนวนเต็ม 0 ถึง 5 (ได้ {s!r})")
        continue
    if not 4 <= len(why) <= 300:
        problems.append(f"{c}: เหตุผลต้องมีหนึ่งบรรทัด ยาว 4–300 ตัวอักษร (คะแนน 0 ก็ต้องบอกเหตุผล)")
        continue
    bad_words(f"เหตุผลข้อ {c}", why)
    clean[c] = {"คะแนน": s, "เหตุผล": why}
got = r.get("เทรนด์ที่ตรง")
if not isinstance(got, list) or not all(isinstance(x, str) for x in got):
    problems.append("เทรนด์ที่ตรง ต้องเป็นรายการชื่อเรื่อง ([] ถ้าไม่ตรงเรื่องไหน)")
    got = []
got = [" ".join(x.split()) for x in got]
unknown = [x for x in got if x not in names]
if unknown:
    problems.append(f"เทรนด์ที่ตรง มีชื่อที่ไม่อยู่ใน Note \"{NOTE_NAME}\": {', '.join(unknown[:5]) or '(ว่าง)'} · "
                    + (f"ใช้ชื่อเรื่องตาม Note ทุกตัวอักษร: {', '.join(names[:30])}" if names else "Note ยังไม่มีเรื่อง ต้องตอบ []"))
trend = (clean.get("ตรงเทรนด์") or {}).get("คะแนน")
if trend is not None and not unknown:
    if got and trend == 0:
        problems.append("บอกว่าตรงเทรนด์ " + ", ".join(got) + " แต่ให้ข้อตรงเทรนด์ 0 คะแนน · ตรงเรื่องไหนต้องได้อย่างน้อย 1")
    if not got and trend > 0:
        problems.append(f"ข้อตรงเทรนด์ได้ {trend} คะแนน แต่ เทรนด์ที่ตรง ว่าง · ไม่ตรงเรื่องไหนใน Note = 0 คะแนน")
same = line_of(r.get("เรื่องเดียวกับ"))
what_new = line_of(r.get("มีอะไรใหม่"))
if not isinstance(r.get("เรื่องเดียวกับ"), str) or not isinstance(r.get("มีอะไรใหม่"), str):
    problems.append("เรื่องเดียวกับ และ มีอะไรใหม่ ต้องเป็นข้อความ (\"\" ถ้าไม่ซ้ำข่าวไหน)")
elif same and same not in recent:
    problems.append(f"เรื่องเดียวกับ ต้องเป็นรหัสข่าวจากรายการข่าวที่ส่งต่อแล้ว (ได้ {same!r})"
                    + (f" · รหัสที่มี: {', '.join(list(recent)[:30])}" if recent else " · รายการยังว่าง ต้องตอบ \"\""))
elif not same and what_new:
    problems.append("ไม่ได้บอกว่าเรื่องเดียวกับข่าวไหน แต่ใส่ มีอะไรใหม่ · ข่าวที่ไม่ซ้ำให้ มีอะไรใหม่ เป็น \"\"")
elif what_new and not 4 <= len(what_new) <= 300:
    problems.append("มีอะไรใหม่ ต้องยาว 4–300 ตัวอักษร (บอกข้อเท็จจริงใหม่ที่ข่าวเดิมไม่มี)")
if what_new:
    bad_words("มีอะไรใหม่", what_new)
if problems:
    stop(" · ".join(problems), True)

# ---- รวมคะแนนและตัดสิน (กติกาทำ ไม่ใช่ AI) ------------------------------------------------------------------
total = sum(clean[c]["คะแนน"] for c in CRITERIA)
dup = bool(same) and not what_new  # เรื่องเดียวกับข่าวที่ส่งไปแล้ว และไม่มีอะไรใหม่ = ซ้ำ ไม่ว่าคะแนนเท่าไร
passed = total >= PASS_SCORE and not dup
port = PORT_DUP if dup else PORT_PASS if passed else PORT_CUT
matched = [n for n in names if n in set(got)]  # ตามลำดับใน Note ไม่ซ้ำ
record = {"ข่าว": code, "ลิงก์ข่าว": link, "เว็บต้นทาง": host, "ไฟล์เดิม": Path(raw_rel).name,
          "ชื่อที่ห้ามเอ่ย": banned, "ผ่าน": passed, "คะแนนรวม": total, "เกณฑ์ผ่าน": PASS_SCORE, "ผู้อ่านเป้าหมาย": TARGET_READER,
          "คะแนน": {c: clean[c] for c in CRITERIA}, "เทรนด์ที่ตรง": matched, "title": values["title"],
          "เรื่องเดียวกับ": same, "มีอะไรใหม่": what_new}
sheet = [f"# ใบคะแนนข่าว — {code}", "",
         f"- หัวข่าว: {values['title']}",
         f"- ผู้อ่านเป้าหมาย: {TARGET_READER}",
         f"- ผล: **{port}** · คะแนนรวม {total} จาก 40 · เกณฑ์ผ่าน {PASS_SCORE}",
         f"- บก.คัดข่าวเห็นว่า: {asked}" + ("" if asked == port or dup else " (ไม่ตรงกับผลจากคะแนน · กติกาตัดสินจากคะแนนรวม)"),
         f"- เทรนด์ที่ตรง: {', '.join(matched) if matched else 'ไม่ตรงเรื่องไหนใน Note ' + NOTE_NAME}",
         ("- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ส่งต่อแล้ว" if not same else
          f"- ข่าวซ้ำ: เรื่องเดียวกับข่าว {same} ({recent[same].split(' :: ')[0]}) · "
          + (f"มีอะไรใหม่: {what_new} → ข่าวต่อเนื่อง ตัดสินด้วยคะแนน" if what_new else "ไม่มีอะไรใหม่ → ส่งทาง ซ้ำ")),
         f"- เรื่องโดยย่อ: {summary}",
         "- เหตุการณ์ในข่าว (ข้อแรกคือเรื่องหลัก · จดลง Note ใช้เช็กข่าวซ้ำ):", *[f"  {k}. {ev}" for k, ev in enumerate(events, 1)], "",
         "## คะแนนรายข้อ (0–5)", "",
         *[f"- {c}: {clean[c]['คะแนน']} — {clean[c]['เหตุผล']}" for c in CRITERIA], "",
         f"รวม {total} คะแนน → {port}" + (" (ซ้ำข่าวที่ส่งต่อแล้ว)" if dup else ""), ""]
# in/<พอร์ต>/<ไฟล์> → <ไฟล์> · ใบข่าวเปลี่ยนชื่อเป็นชื่อกลาง (เนื้อตรงทุกไบต์) ไฟล์ชื่อเดิมไม่ไปต่อ
rel_in = [NEWS_FILE.format(code) if p == raw_rel else Path(*Path(p).parts[2:]).as_posix() for p in inputs]
new = [f"ใบคะแนนข่าว-{code}.md", f"_คัดข่าว-{code}.json"]
files = [{"name": f"{code}/{n}", "from": p} for n, p in zip(rel_in, inputs)]
files += [{"name": f"{code}/{new[0]}", "text": "\n".join(sheet)}, {"name": f"{code}/{new[1]}", "json": record}]
if len(json.dumps(record, ensure_ascii=False, indent=2).encode("utf-8")) >= 64 * 1024:
    stop("_คัดข่าว ใหญ่เกิน 64 KB (เหตุผลยาวเกินไป)", True)
if port == PORT_PASS:  # จดข่าวที่ผ่านลง Note (ตัดข่าวที่เก่ากว่า KEEP_HOURS) · worker ส่ง Note กลับ Server รวมกับที่คนอื่นแก้
    keep = [ln for ln in sent_text.splitlines() if not SENT_LINE.match(ln) or SENT_LINE.match(ln).group(2) in recent]
    keep.append(f"- {NOW:%Y-%m-%d %H:%M} [{code}] {' '.join(values['title'].split())} :: {summary} :: เหตุการณ์: {' ; '.join(events)}")
    sent_path.write_text("\n".join(keep).rstrip("\n") + "\n", encoding="utf-8")
# ---- Note "ผลคัดข่าว v2": ตารางผลให้คนอ่านใน ANVIL (คุณTop ขอ 4 ธ.ค. "ควรดูได้ว่าอะไรกี่คะแนน")
# ไม่บังคับแปะ เพราะไม่มีผลต่อการคัด · ไม่ได้แปะ = ข้ามและบอกใน log · กล่องเขียนทั้งแผ่นใหม่ทุกครั้ง (หัวกระดาษและสรุปคิดใหม่)
RESULT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (✅ ผ่าน|❌ ตก|🔁 ซ้ำ) ")
SHORT = {"กระทบเงิน": "เงิน", "ขนาดตัวเลข": "ตัวเลข", "ความสด": "สด", "ความโดดเด่น": "เด่น",
         "ความขัดแย้ง": "ขัดแย้ง", "ความแปลก": "แปลก", "ใกล้ตัว": "ใกล้ตัว", "ตรงเทรนด์": "เทรนด์"}
result_note = (pj.get("notes") or {}).get(RESULT_NOTE)
if isinstance(result_note, dict) and result_note.get("file") and result_note.get("editable"):
    result_path = job / result_note["file"]
    rows = [ln for ln in result_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").splitlines()
            if RESULT_LINE.match(ln) and NOW - datetime.strptime(RESULT_LINE.match(ln).group(1), "%Y-%m-%d %H:%M")
            .replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS)]
    mark = {PORT_PASS: "✅ ผ่าน", PORT_CUT: "❌ ตก", PORT_DUP: "🔁 ซ้ำ"}[port]
    tail = (f" | เรื่องเดียวกับ {same} ไม่มีอะไรใหม่" if dup else f" | ข่าวต่อเนื่องของ {same}: {what_new}" if same else "")
    rows.insert(0, f"- {NOW:%Y-%m-%d %H:%M} {mark} {total} | {' '.join(values['title'].split())} | "
                   + " ".join(f"{SHORT[c]} {clean[c]['คะแนน']}" for c in CRITERIA) + f" | {code}{tail}")
    count = {m: sum(1 for ln in rows if RESULT_LINE.match(ln).group(2) == m) for m in ("✅ ผ่าน", "❌ ตก", "🔁 ซ้ำ")}
    result_path.write_text("\n".join([
        f"# {RESULT_NOTE}", "",
        f"กล่อง 4.1 บก.คัดข่าว เขียนเองทุกข่าวที่คัด ข่าวล่าสุดอยู่บนสุด · เก็บ {KEEP_HOURS} ชั่วโมง · "
        f"เกณฑ์ผ่านตอนนี้ {PASS_SCORE} จาก 40 · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
        f"สรุป {KEEP_HOURS} ชั่วโมงล่าสุด: " + " · ".join(f"{m} {n}" for m, n in count.items()),
        "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว", "",
        *rows]) + "\n", encoding="utf-8")
else:
    print(f"ไม่ได้แปะ Note \"{RESULT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ข้ามการจดตารางผล (การคัดไม่เปลี่ยน)")
print(f"ข่าว {code}: รวม {total}/40 เกณฑ์ {PASS_SCORE} → {port} · AI เห็นว่า {asked}" + (f" · ซ้ำกับ {same}" if dup else ""))
why = (f"เรื่องเดียวกับข่าว {same} ที่ส่งต่อแล้ว และไม่มีอะไรใหม่ จึงส่งทาง {port}" if dup else
       f"คะแนนรวม {total} เกณฑ์ผ่าน {PASS_SCORE} จึงส่งทาง {port}" if asked != port else "")
write("_form_result.json", {"port": port, "files": files, "values": values, **({"note": why} if why else {})})
