"""กติกาของกล่อง "4.1ข บก.คัดข่าว · ให้คะแนน" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 4 · คัดข่าว v2 · AI คิดอย่างเดียว ไม่ออกเน็ต)

แบ่ง 2 โต๊ะ 4 ธ.ค. 2569 (คุณTop: "รุมทำ 10 session ไม่ได้เหรอ" → "โอเค ทำเลย"): การเช็กว่าเรื่องซ้ำไหม (ต้องทำทีละงาน)
ย้ายไปโต๊ะแรก "4.1ค เทียบเรื่องซ้ำ" · โต๊ะนี้ให้คะแนนอย่างเดียว ไม่อ่านไม่เขียนรายการข่าวที่ผ่านแล้ว จึงรุมทำพร้อมกันได้
รุ่นก่อนแบ่ง: work/v2/A_คัดข่าว/เดิม/4.1_ก่อนแบ่ง2โต๊ะ/

ANVIL รัน `python คัดข่าว.rules.py before|after <โฟลเดอร์งาน>`
before: ขาเข้า = โฟลเดอร์ <รหัสข่าว>/ จาก 4.1ค: ใบข่าว (ไฟล์ .md 1 ไฟล์ที่ไม่ขึ้นต้นด้วย _) + _เช็กซ้ำ-<รหัส>.json + ใบเช็กซ้ำ
        อ่านเรื่องใน Note "ลำดับเทรนด์" แบบเดียวกับ 🗂 ตู้เอกสาร แล้วบอก AI ว่าผู้อ่านเป้าหมายคือใคร ตอนนี้กี่โมง ข่าวลงเมื่อไร
        มีเรื่องเทรนด์อะไรบ้าง และผลเช็กซ้ำ (ข่าวต่อเนื่อง: มีอะไรใหม่ · ใช้กับข้อความสด)
after:  ตรวจคะแนน 8 ข้อของ AI (0–5 ทุกข้อ พร้อมเหตุผลหนึ่งบรรทัด) แล้วกติกาเป็นคนรวมคะแนนและตัดสิน
        คะแนนรวม >= เกณฑ์ผ่าน → ทาง "ผ่าน" · น้อยกว่า → ทาง "ตกรอบ" (ความเห็นของ AI ในช่อง port ใช้แค่จดไว้ดู)
        รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว (คิดอีกครั้งแล้วต้องตรงกับ _เช็กซ้ำ)
        ชิ้นงานที่ออกเป็นโฟลเดอร์ <รหัสข่าว>/ ตามสัญญาไฟล์ v2 (work/v2/สัญญาไฟล์.md หัวข้อ เฝ้า 1 · กรุ๊ป 4) เหมือนก่อนแบ่งทุกไฟล์:
            <รหัสข่าว>/ข่าวต้นทาง-<รหัสข่าว>.md   ใบข่าวตรงทุกไบต์ เปลี่ยนแค่ชื่อ (from) · กล่องหลังจากนี้หาด้วยชื่อนี้
            <รหัสข่าว>/<ไฟล์ขาเข้าอื่นทุกไฟล์>      คัดลอกตรงทุกไบต์ (from) เช่น _data-*.json · ไม่ส่งต่อไฟล์ของ 4.1ค
            <รหัสข่าว>/ใบคะแนนข่าว-<รหัสข่าว>.md   สำหรับคนอ่าน (มีผลเช็กซ้ำจาก 4.1ค)
            <รหัสข่าว>/_คัดข่าว-<รหัสข่าว>.json    สำหรับโปรแกรม (ช่องเดิมทุกช่อง · เรื่องเดียวกับ / มีอะไรใหม่ มาจาก 4.1ค)
        และค่าติดชิ้นงาน (values) = ค่าที่ 1.4 ติดมา (url, title) ตรงตามเดิม ตู้เอกสารอ่านหัวข่าวจากช่อง title ตรงนี้
        จดข่าวผ่าน/ตกลง Note "ผลคัดข่าว v2" (ตารางให้คนอ่าน · หลายงานเขียนพร้อมกันได้ ดูข้างล่าง)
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
PASS_SCORE = 21                # เกณฑ์ผ่าน: คะแนนรวม (เต็ม 40) ตั้งแต่เท่านี้ขึ้นไป = ผ่าน · 4.1 เดิม 18 · 4 ธ.ค. แบ่ง 2 โต๊ะ ห้องทดลองพบ 4.1ข ให้คะแนนสูงกว่าเดิมเฉลี่ย +3 จึงตั้ง 21 (ห้องทดลอง_2โต๊ะ/ผล/สรุป.md)
NOTE_NAME = "ลำดับเทรนด์"       # Note ที่ติดกับกล่องนี้ (Note เดียวกับที่ 🗂 ตู้เอกสาร ใช้เรียงคิว)
KEEP_HOURS = 48                # ตารางผลเก็บแถวไว้เท่านี้ชั่วโมง (เท่ากับที่ 4.1ค ใช้ · แผนป้ายข่าว 5 ธ.ค. 2569: โต๊ะเช็กซ้ำคือ 4.1ค)
RESULT_NOTE = "ผลคัดข่าว v2"   # Note ให้คนอ่าน (ไม่บังคับ): 4.1ข จดข่าวผ่าน/ตก · 4.1ค จดข่าวซ้ำ · เก็บ KEEP_HOURS ชั่วโมง
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชื่อสำนักข่าวที่ห้ามโผล่ในเหตุผล (กติกากลางข้อ 6) · เพิ่มชื่อเว็บกับผู้ส่งของแต่ละข่าวเอง
# ---------------------------------------------------------------------------------------------------------------

CRITERIA = ["กระทบเงิน", "ขนาดตัวเลข", "ความสด", "ความโดดเด่น", "ความขัดแย้ง", "ความแปลก", "ใกล้ตัว", "ตรงเทรนด์"]
PORT_PASS, PORT_CUT = "ผ่าน", "ตกรอบ"
FROM_DESK1 = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # ไฟล์ของ 4.1ค: อ่าน _เช็กซ้ำ แล้วไม่ส่งต่อทั้งสองไฟล์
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
if not all(x in ports for x in (PORT_PASS, PORT_CUT)):
    stop(f"กล่องนี้ต้องมีทางออกชื่อ \"{PORT_PASS}\" และ \"{PORT_CUT}\" (ตอนนี้มี {', '.join(ports) or 'ไม่มี'})", False)

# ---- ตรวจขาเข้า: โฟลเดอร์จาก 4.1ค (ผลเช็กซ้ำ 1 ไฟล์ · ใบข่าว 1 ไฟล์ที่มีเนื้อข่าว) และยังไม่เคยผ่านการคัด ---------------
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
done_before = [p for p in inputs if Path(p).name.startswith(("_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-"))]
if done_before:
    stop(f"ข่าวนี้ผ่านการคัดมาแล้ว (มี {', '.join(Path(p).name for p in done_before)}) · ไม่คัดซ้ำ", False)
checks = [p for p in inputs if Path(p).name.startswith("_เช็กซ้ำ-") and p.endswith(".json")]
if len(checks) != 1:
    stop(f"ขาเข้าต้องมีผลเช็กซ้ำจาก 4.1ค (_เช็กซ้ำ-<รหัส>.json) 1 ไฟล์ (ได้ {len(checks)}) · ข่าวต้องผ่าน 4.1ค เทียบเรื่องซ้ำ ก่อน", False)
try:
    chk = json.loads((job / checks[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(checks[0]).name} ไม่ใช่ JSON ที่อ่านได้", False)
if not isinstance(chk, dict) or chk.get("ซ้ำ") is not False or not all(
        isinstance(chk.get(k), str) for k in ("ข่าว", "เรื่องโดยย่อ", "เรื่องเดียวกับ", "ข่าวเดิม", "มีอะไรใหม่")) \
        or not isinstance(chk.get("เหตุการณ์ในข่าว"), list):
    stop(f"{Path(checks[0]).name} ไม่ใช่ผลของข่าวที่ไม่ซ้ำ (ต้องมี ซ้ำ: false และช่องของ 4.1ค ครบ) · ข่าวซ้ำไม่มาที่โต๊ะนี้", False)


def worker_side(p: str) -> bool:
    """_data ที่ worker เขียนจากค่าติดชิ้นงานโฟลเดอร์ของ 4.1ค ({"folder": <รหัส>, "values"} · ชื่อ _data-1b.json เพราะ
    ใบเดิม _data-1.json มากับชิ้นแล้ว · server/anvil/worker.py _prepare) ไม่ใช่ไฟล์ของข่าว จึงไม่ส่งต่อ"""
    if not re.fullmatch(r"_data(-\d+)?b?\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and "folder" in d


# ส่งต่อ: ไฟล์ทุกไฟล์ที่ 4.1ค ส่งมา (ชื่อในชิ้นโฟลเดอร์ = ชื่อไฟล์ · worker วางไว้ใน in/<ช่อง>/ ตรงๆ) ไม่รวมไฟล์ของ 4.1ค
carry = [p for p in inputs if not Path(p).name.startswith(FROM_DESK1) and not worker_side(p)]
names_out = [Path(p).name for p in carry]
if len(set(names_out)) != len(names_out):
    stop(f"ขาเข้ามีไฟล์ชื่อซ้ำกัน ({', '.join(sorted({n for n in names_out if names_out.count(n) > 1}))}) · ส่งต่อในโฟลเดอร์เดียวไม่ได้", False)
raws = [p for p in carry if p.lower().endswith(".md") and not Path(p).name.startswith("_")]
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
code = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]  # รหัสข่าว (สัญญาไฟล์ข้อ 1) · กล่องหลังจากนี้อ่านจาก _คัดข่าว
if code != chk["ข่าว"]:
    stop(f"รหัสข่าวจากลิงก์ ({code}) ไม่ตรงกับผลเช็กซ้ำ ({chk['ข่าว']}) · ผลเช็กซ้ำเป็นของข่าวอื่น", False)
summary, events, same, what_new = chk["เรื่องโดยย่อ"], [str(x) for x in chk["เหตุการณ์ในข่าว"]], chk["เรื่องเดียวกับ"], chk["มีอะไรใหม่"]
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

NOW = datetime.now(TH)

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
        "- ผลเช็กเรื่องซ้ำจากโต๊ะ 4.1ค: " + (f"ข่าวต่อเนื่องของเรื่องที่ผ่านไปแล้ว ({chk['ข่าวเดิม']}) · ที่ใหม่: {what_new} · "
                                            "ข้อ \"ความสด\" ให้ดูจากส่วนที่ใหม่นี้" if same else "ไม่ซ้ำเรื่องที่ผ่านไปแล้ว"),
    ])
    print(f"ข่าว {code} ({host}) · ขาเข้า {len(inputs)} ไฟล์ · เรื่องใน Note {len(topics)} · " + ("ข่าวต่อเนื่อง" if same else "ไม่ซ้ำ"))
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
if problems:
    stop(" · ".join(problems), True)

# ---- รวมคะแนนและตัดสิน (กติกาทำ ไม่ใช่ AI) ------------------------------------------------------------------
total = sum(clean[c]["คะแนน"] for c in CRITERIA)
passed = total >= PASS_SCORE  # ข่าวซ้ำไม่มาถึงโต๊ะนี้ (4.1ค ส่งทาง ซ้ำ ไปแล้ว)
port = PORT_PASS if passed else PORT_CUT
matched = [n for n in names if n in set(got)]  # ตามลำดับใน Note ไม่ซ้ำ
record = {"ข่าว": code, "ลิงก์ข่าว": link, "เว็บต้นทาง": host, "ไฟล์เดิม": Path(raw_rel).name,
          "ชื่อที่ห้ามเอ่ย": banned, "ผ่าน": passed, "คะแนนรวม": total, "เกณฑ์ผ่าน": PASS_SCORE, "ผู้อ่านเป้าหมาย": TARGET_READER,
          "คะแนน": {c: clean[c] for c in CRITERIA}, "เทรนด์ที่ตรง": matched, "title": values["title"],
          "เรื่องเดียวกับ": same, "มีอะไรใหม่": what_new}
sheet = [f"# ใบคะแนนข่าว — {code}", "",
         f"- หัวข่าว: {values['title']}",
         f"- ผู้อ่านเป้าหมาย: {TARGET_READER}",
         f"- ผล: **{port}** · คะแนนรวม {total} จาก 40 · เกณฑ์ผ่าน {PASS_SCORE}",
         f"- บก.คัดข่าวเห็นว่า: {asked}" + ("" if asked == port else " (ไม่ตรงกับผลจากคะแนน · กติกาตัดสินจากคะแนนรวม)"),
         f"- เทรนด์ที่ตรง: {', '.join(matched) if matched else 'ไม่ตรงเรื่องไหนใน Note ' + NOTE_NAME}",
         ("- ข่าวซ้ำ (4.1ค): ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว" if not same else
          f"- ข่าวซ้ำ (4.1ค): เรื่องเดียวกับข่าว {same} ({chk['ข่าวเดิม']}) · มีอะไรใหม่: {what_new} → ข่าวต่อเนื่อง ตัดสินด้วยคะแนน"),
         f"- เรื่องโดยย่อ: {summary}",
         "- เหตุการณ์ในข่าว (จาก 4.1ค · ข้อแรกคือเรื่องหลัก):", *[f"  {k}. {ev}" for k, ev in enumerate(events, 1)], "",
         "## คะแนนรายข้อ (0–5)", "",
         *[f"- {c}: {clean[c]['คะแนน']} — {clean[c]['เหตุผล']}" for c in CRITERIA], "",
         f"รวม {total} คะแนน → {port}", ""]
# in/<พอร์ต>/<ไฟล์> → <ไฟล์> · ใบข่าวเปลี่ยนชื่อเป็นชื่อกลาง (เนื้อตรงทุกไบต์) ไฟล์ชื่อเดิมไม่ไปต่อ
rel_in = [NEWS_FILE.format(code) if p == raw_rel else Path(p).name for p in carry]
new = [f"ใบคะแนนข่าว-{code}.md", f"_คัดข่าว-{code}.json"]
files = [{"name": f"{code}/{n}", "from": p} for n, p in zip(rel_in, carry)]
files += [{"name": f"{code}/{new[0]}", "text": "\n".join(sheet)}, {"name": f"{code}/{new[1]}", "json": record}]
if len(json.dumps(record, ensure_ascii=False, indent=2).encode("utf-8")) >= 64 * 1024:
    stop("_คัดข่าว ใหญ่เกิน 64 KB (เหตุผลยาวเกินไป)", True)
# ---- Note "ผลคัดข่าว v2": ตารางผลให้คนอ่านใน ANVIL (คุณTop ขอ 4 ธ.ค. "ควรดูได้ว่าอะไรกี่คะแนน") · ไม่บังคับแปะ
# หลายงานเขียนพร้อมกัน ANVIL รวมทีละบรรทัด (server/anvil/notes.py merge): หัวกระดาษคงที่ทุกตัวอักษรทั้ง 4.1ค และ 4.1ข
# ไม่มีบรรทัดสรุปนับ (บรรทัดที่ทุกงานแก้จะชนกันจนซ้ำ) · บรรทัดใหม่แทรกใต้บรรทัด RESULT_ANCHOR ที่มีบรรทัดเดียว
RESULT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (✅ ผ่าน|❌ ตก|🔁 ซ้ำ) ")
RESULT_ANCHOR = "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด"
RESULT_HEAD = [f"# {RESULT_NOTE}", "",
               f"กล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ {KEEP_HOURS} ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
               RESULT_ANCHOR]
SHORT = {"กระทบเงิน": "เงิน", "ขนาดตัวเลข": "ตัวเลข", "ความสด": "สด", "ความโดดเด่น": "เด่น",
         "ความขัดแย้ง": "ขัดแย้ง", "ความแปลก": "แปลก", "ใกล้ตัว": "ใกล้ตัว", "ตรงเทรนด์": "เทรนด์"}
result_note = (pj.get("notes") or {}).get(RESULT_NOTE)
if isinstance(result_note, dict) and result_note.get("file") and result_note.get("editable"):
    result_path = job / result_note["file"]
    rows = [ln for ln in result_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").splitlines()
            if RESULT_LINE.match(ln) and NOW - datetime.strptime(RESULT_LINE.match(ln).group(1), "%Y-%m-%d %H:%M")
            .replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS)]
    mark = {PORT_PASS: "✅ ผ่าน", PORT_CUT: "❌ ตก"}[port]
    tail = f" | ข่าวต่อเนื่องของ {same}: {what_new}" if same else ""
    rows.insert(0, f"- {NOW:%Y-%m-%d %H:%M} {mark} {total} | {' '.join(values['title'].split())} | "
                   + " ".join(f"{SHORT[c]} {clean[c]['คะแนน']}" for c in CRITERIA) + f" | {code}{tail}")
    result_path.write_text("\n".join([*RESULT_HEAD, *rows]) + "\n", encoding="utf-8")
else:
    print(f"ไม่ได้แปะ Note \"{RESULT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ข้ามการจดตารางผล (การคัดไม่เปลี่ยน)")
print(f"ข่าว {code}: รวม {total}/40 เกณฑ์ {PASS_SCORE} → {port} · AI เห็นว่า {asked}" + (f" · ข่าวต่อเนื่องของ {same}" if same else ""))
why = f"คะแนนรวม {total} เกณฑ์ผ่าน {PASS_SCORE} จึงส่งทาง {port}" if asked != port else ""
write("_form_result.json", {"port": port, "files": files, "values": values, **({"note": why} if why else {})})
