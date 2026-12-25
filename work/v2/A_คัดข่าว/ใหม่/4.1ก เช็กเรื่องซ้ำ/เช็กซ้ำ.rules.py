"""กติกาของกล่อง "4.1ก เช็กเรื่องซ้ำ" (เฝ้า 1 เฝ้าคู่แข่ง · กรุ๊ป 4 · คัดข่าว v2 · AI คิดอย่างเดียว ไม่ออกเน็ต)

แบ่งจาก 4.1 บก.คัดข่าว เดิม 4 ธ.ค. 2569 (คุณTop: "ทำไม 4.1 บก.คัดข่าวถึงรันได้ทีละ 1 session … รุมทำ 10 session ไม่ได้เหรอ"
→ แผนแบ่ง 2 โต๊ะ → "โอเค ทำเลย"): โต๊ะนี้ทำแค่เช็กว่าเป็นเรื่องเดียวกับข่าวที่ผ่านเช็กไปแล้วไหม และจดลงสมุดทันที
กล่องตั้งทำทีละงาน (ข่าวถัดไปจึงเห็นข่าวก่อนหน้าเสมอ) · การให้คะแนน (งานหนัก) อยู่ที่ 4.1ข ซึ่งรุมทำพร้อมกันได้

ANVIL รัน `python เช็กซ้ำ.rules.py before|after <โฟลเดอร์งาน>`
before: หาใบข่าว (ไฟล์ .md 1 ไฟล์ที่ไม่ขึ้นต้นด้วย _ · เว็บไหนก็ได้ ต้องมีเนื้อข่าว) คิดรหัสข่าวจากลิงก์
        แล้วยื่นรายการข่าวที่ผ่านเช็กแล้วใน KEEP_HOURS ชั่วโมงล่าสุด (Note "ข่าวที่ส่งต่อแล้ว v2" ที่กติกาเขียนเอง) ให้ AI ดู
        ลิงก์เดียวกับข่าวในรายการ = ส่งทาง "ซ้ำ" เลย ไม่ถาม AI (ANVIL ข้อ 267 · เครื่องรุ่นก่อนนั้น = หยุดลงพักงาน)
after:  ตรวจคำตอบ · เรื่องเดียวกับข่าวในรายการและไม่มีอะไรใหม่ → ทาง "ซ้ำ" · นอกนั้น → ทาง "ไม่ซ้ำ" ไป 4.1ข ให้คะแนน
        ข่าวที่ไม่ซ้ำ (รวมข่าวต่อเนื่องที่มีอะไรใหม่) ถูกจดต่อท้าย Note ทันที ก่อนให้คะแนน (ข่าวที่ตกรอบที่ 4.1ข ก็อยู่ในรายการ
        ข่าวเรื่องเดียวกันจากเว็บอื่นที่มาทีหลังโดยไม่มีอะไรใหม่จึงนับซ้ำ · คุณTop รับข้อนี้ในแผน) · ข่าวเก่ากว่า KEEP_HOURS ถูกลบออก
        ชิ้นงานที่ออกเป็นโฟลเดอร์ <รหัสข่าว>/ : ไฟล์ขาเข้าทุกไฟล์ตรงทุกไบต์ชื่อเดิม (from) + _เช็กซ้ำ-<รหัส>.json (ให้ 4.1ข)
        + ใบเช็กซ้ำ-<รหัส>.md (ให้คนอ่าน) · ค่าติดชิ้นงาน (values) = ค่าที่ 1.4 ติดมา (url, title)
        ข่าวซ้ำจดลง Note "ผลคัดข่าว v2" (ตารางให้คนอ่าน ที่ 4.1ข จดข่าวผ่าน/ตก) ด้วย
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดตรงไหน · ขาเข้าผิด = หยุด ไม่เรียก AI (ทำซ้ำก็ไม่ดีขึ้น)
งานที่พังจนครบจำนวนครั้ง ANVIL ส่งไฟล์ขาเข้าออกทางงานพัง ("พักงาน") ของกล่องเอง
"""
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---- ค่าที่ตั้งได้ ----------------------------------------------------------------------------------------------
SENT_NOTE = "ข่าวที่ส่งต่อแล้ว v2"  # Note ที่ติดแบบให้โปรแกรมอ่านและเขียน: รายการข่าวที่ผ่านเช็กซ้ำ (กติกาเขียนเอง)
KEEP_HOURS = 24                # ข่าวที่จดนานกว่านี้ไม่นับว่าซ้ำแล้ว (ลบออกจาก Note ตอนเขียน) · เดิม 48 · คุณTop 5 ธ.ค. 2569 "ปรับให้เป็น 24ชมแทน" (Note ที่ AI อ่านทุกข่าวยาวขึ้นตามจำนวนข่าว)
RESULT_NOTE = "ผลคัดข่าว v2"   # Note ให้คนอ่าน (ไม่บังคับ) · 4.1ก จดข่าวซ้ำ · 4.1ข จดข่าวผ่าน/ตก
OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชื่อสำนักข่าวที่ห้ามโผล่ในคำตอบ (กติกากลางข้อ 6) · เพิ่มชื่อเว็บกับผู้ส่งเอง
# ---------------------------------------------------------------------------------------------------------------

PORT_NEW, PORT_DUP = "ไม่ซ้ำ", "ซ้ำ"
MADE_HERE = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # ไฟล์ที่โต๊ะนี้ทำ (4.1ข อ่าน _เช็กซ้ำ แล้วไม่ส่งต่อทั้งสองไฟล์)
MADE_LATER = ("_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-")  # ไฟล์ที่ 4.1ข ทำ: มีแล้ว = ข่าวนี้คัดไปแล้ว
TH = timezone(timedelta(hours=7))
EVENTS_MAX = 6

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str, retry: bool) -> None:
    """เขียนเหตุผลภาษาไทยแล้วจบ · retry True = ให้ AI ตอบใหม่ · False = งานนี้ทำต่อไม่ได้ (ไปทางงานพัง)"""
    write("_form_before.json" if stage == "before" else "_form_result.json", {"error": why, "retry": retry})
    sys.exit(0)


# ---- ตรวจเครื่อง: ส่งชิ้นงานเป็นโฟลเดอร์ และคัดลอกไฟล์ตรงทุกไบต์ได้ (ANVIL ข้อ 211) ------------------------------
caps = info.get("capabilities") or {}
if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว", False)
ports = info.get("ports_out") or []
if not all(x in ports for x in (PORT_NEW, PORT_DUP)):
    stop(f"กล่องนี้ต้องมีทางออกชื่อ \"{PORT_NEW}\" และ \"{PORT_DUP}\" (ตอนนี้มี {', '.join(ports) or 'ไม่มี'})", False)

# ---- ตรวจขาเข้า: ใบข่าว 1 ไฟล์ (เว็บไหนก็ได้) ที่มีเนื้อข่าว และยังไม่เคยผ่านโต๊ะนี้หรือการคัด ----------------------
inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]
done_before = [p for p in inputs if Path(p).name.startswith(MADE_HERE + MADE_LATER)]
if done_before:
    stop(f"ข่าวนี้ผ่านการเช็กซ้ำหรือการคัดมาแล้ว (มี {', '.join(Path(p).name for p in done_before)}) · ไม่เช็กซ้ำอีก", False)
raws = [p for p in inputs if p.lower().endswith(".md") and not Path(p).name.startswith("_")]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีใบข่าว (ไฟล์ .md ที่ไม่ขึ้นต้นด้วย _) 1 ไฟล์ (ได้ {len(raws)}: {', '.join(inputs[:5]) or 'ไม่มีไฟล์'})", False)
names_in = [Path(p).name for p in inputs]
if len(set(names_in)) != len(names_in):
    stop(f"ขาเข้ามีไฟล์ชื่อซ้ำกัน ({', '.join(sorted({n for n in names_in if names_in.count(n) > 1}))}) · "
         "ส่งต่อในโฟลเดอร์เดียวไม่ได้", False)
raw_rel = raws[0]
raw_text = (job / raw_rel).read_text(encoding="utf-8-sig")


def field(label: str) -> str:
    m = re.search(rf"^- {re.escape(label)}:\s*(.*)$", raw_text, re.M)
    return m.group(1).strip() if m else ""


i = raw_text.find("## เนื้อข่าว")
body = raw_text[i + len("## เนื้อข่าว"):].strip() if i >= 0 else ""
if not [x for x in body.splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")]:
    stop(f"ใบข่าว {Path(raw_rel).name} ไม่มีเนื้อข่าว (หัวข้อ \"## เนื้อข่าว\" ว่างหรือไม่มี) · เช็กจากหัวข้ออย่างเดียวไม่ได้", False)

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
code = hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]  # รหัสข่าว (สัญญาไฟล์ข้อ 1) · 4.1ข คิดอีกครั้งแล้วเทียบ
host = re.sub(r"^www\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
sender = " ".join(field("ผู้ส่ง").split())
labels = host.split(".")[:-1]
if len(labels) > 1 and labels[-1] in ("co", "or", "go", "ac", "in", "com", "net", "org"):
    labels = labels[:-1]
site = labels[-1] if labels else host
banned = list(OUTLET_WORDS)
for w in (site, host, sender, re.sub(r"^สำนักข่าว\s*", "", sender)):
    # คำสั้นเป็นคำธรรมดาได้ (bot.or.th → bot · สำนักข่าวไทย → ไทย) จึงไม่ใส่: อังกฤษ/ตัวเลข < 4 · ไทย < 5 (แบบ 4.1 เดิม)
    short = len(w) < (4 if re.fullmatch(r"[ -~]+", w) else 5)
    if w and not short and w.lower() not in [b.lower() for b in banned]:
        banned.append(w)
title = " ".join(str(values.get("title") or field("หัวข้อข่าว")).split())
if not title:
    stop("หาหัวข่าวไม่เจอ (ไม่มีช่อง title ที่ติดมากับชิ้นงาน และไม่มีบรรทัด \"- หัวข้อข่าว:\" ในใบข่าว)", False)
if not str(values.get("title") or "").strip():
    values["title"] = title  # ตู้เอกสาร 4.2 ค้นคำในช่องนี้ (field: "title")
values.setdefault("url", link)

# ---- Note "ข่าวที่ส่งต่อแล้ว v2": หนึ่งบรรทัดต่อข่าวที่ผ่านเช็กซ้ำ (แบบเดียวกับ 4.1 เดิม ข่าวที่ 4.1 เดิมจดไว้อ่านได้)
# "- <เวลาไทย> [<รหัส>] <หัวข่าว> :: <เรื่องโดยย่อ> :: เหตุการณ์: <เหตุการณ์ 1> ; <เหตุการณ์ 2> …"
# จดทุกเหตุการณ์ในข่าว ไม่ใช่แค่เรื่องหลัก เพราะข่าวรวม (เช่น ภาวะตลาดน้ำมัน) มีหลายเรื่องในชิ้นเดียว
SENT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([0-9a-f]{10})\] (.*)$")
try:
    pj = json.loads((job / "ports.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    pj = {}
sent_note = (pj.get("notes") or {}).get(SENT_NOTE)
if not isinstance(sent_note, dict) or not sent_note.get("file") or not sent_note.get("editable"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{SENT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ไม่มี Note นี้ก็เช็กข่าวซ้ำไม่ได้", False)
sent_path = job / sent_note["file"]
sent_text = sent_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
NOW = datetime.now(TH)
recent: dict = {}  # รหัส → "หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์: …" ของข่าวที่จดใน KEEP_HOURS ชั่วโมงล่าสุด
for ln in sent_text.splitlines():
    mm = SENT_LINE.match(ln)
    if mm and NOW - datetime.strptime(mm.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS):
        recent[mm.group(2)] = mm.group(3)

# ---- ส่งผล (กติกาตัดสิน) · ใช้ทั้งทางปกติ (after) และข่าวลิงก์เดียวกันที่จบเองตั้งแต่ before ---------------------------
RESULT_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) (✅ ผ่าน|❌ ตก|🔁 ซ้ำ) ")
RESULT_ANCHOR = "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด"
RESULT_HEAD = [f"# {RESULT_NOTE}", "",
               f"กล่อง 4.1ก (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ {KEEP_HOURS} ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
               RESULT_ANCHOR]


def send(same: str, what_new: str, asked: str | None, summary: str, events: list, by_link: bool = False) -> None:
    """ตัดสินจากสองช่อง (เรื่องเดียวกับ / มีอะไรใหม่) แล้วเขียนผลและจบ · by_link = ลิงก์เดียวกับข่าวที่ผ่านแล้ว
    ไม่ได้ถาม AI: ผลไปใน _form_before.json {"result": …} (ANVIL ข้อ 267) ไม่ใช่ _form_result.json"""
    dup = bool(same) and not what_new  # เรื่องเดียวกับข่าวที่ผ่านเช็กแล้ว และไม่มีอะไรใหม่ = ซ้ำ
    port = PORT_DUP if dup else PORT_NEW
    was = recent[same].split(" :: ")[0] if same else ""
    check = {"ข่าว": code, "ลิงก์ข่าว": link, "เว็บต้นทาง": host, "title": values["title"], "ซ้ำ": dup,
             "เรื่องโดยย่อ": summary, "เหตุการณ์ในข่าว": events, "เรื่องเดียวกับ": same, "ข่าวเดิม": was, "มีอะไรใหม่": what_new,
             "ชื่อที่ห้ามเอ่ย": banned, "เวลาเช็ก": f"{NOW:%Y-%m-%d %H:%M}", **({"ลิงก์เดียวกัน": True} if by_link else {})}
    verdict = (f"ลิงก์เดียวกับข่าว {same} ({was}) ที่ผ่านเช็กไปแล้ว → ซ้ำ ไม่ไปต่อ (ไม่ได้ถาม AI)" if by_link else
               "ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว" if not same else
               f"เรื่องเดียวกับข่าว {same} ({was}) · " + (f"มีอะไรใหม่: {what_new} → ข่าวต่อเนื่อง ไปให้คะแนน" if what_new
                                                         else "ไม่มีอะไรใหม่ → ซ้ำ ไม่ไปต่อ"))
    sheet = [f"# ใบเช็กซ้ำ — {code}", "",
             f"- หัวข่าว: {values['title']}",
             f"- ผล: **{port}** · {verdict}",
             "- โต๊ะเช็กซ้ำเห็นว่า: ไม่ได้ถาม (ลิงก์เดียวกัน)" if by_link else
             f"- โต๊ะเช็กซ้ำเห็นว่า: {asked}" + ("" if asked == port else " (ไม่ตรงกับผลจากช่องเรื่องเดียวกับ/มีอะไรใหม่ · กติกาตัดสินจากสองช่องนั้น)"),
             *([] if by_link else [f"- เรื่องโดยย่อ: {summary}",
                                   "- เหตุการณ์ในข่าว (ข้อแรกคือเรื่องหลัก):", *[f"  {k}. {ev}" for k, ev in enumerate(events, 1)]]), ""]
    files = [{"name": f"{code}/{Path(p).name}", "from": p} for p in inputs]  # ไฟล์ขาเข้าทุกไฟล์ ชื่อเดิม ตรงทุกไบต์
    files += [{"name": f"{code}/_เช็กซ้ำ-{code}.json", "json": check}, {"name": f"{code}/ใบเช็กซ้ำ-{code}.md", "text": "\n".join(sheet)}]
    if not dup:  # จดทันที (ตัดข่าวที่เก่ากว่า KEEP_HOURS) · worker ส่ง Note กลับ Server รวมกับที่คนอื่นแก้
        keep = [ln for ln in sent_text.splitlines() if not SENT_LINE.match(ln) or SENT_LINE.match(ln).group(2) in recent]
        keep.append(f"- {NOW:%Y-%m-%d %H:%M} [{code}] {' '.join(values['title'].split())} :: {summary} :: เหตุการณ์: {' ; '.join(events)}")
        sent_path.write_text("\n".join(keep).rstrip("\n") + "\n", encoding="utf-8")
    # Note "ผลคัดข่าว v2" (ตารางให้คนอ่าน): ข่าวซ้ำจดที่นี่ ข่าวผ่าน/ตกจดที่ 4.1ข
    # 4.1ข หลายงานเขียนพร้อมกัน ANVIL รวมทีละบรรทัด (server/anvil/notes.py merge): หัวกระดาษคงที่ทุกตัวอักษรทั้งสองกล่อง
    # ไม่มีบรรทัดสรุปนับ (บรรทัดที่ทุกงานแก้จะชนกัน) · บรรทัดใหม่แทรกใต้บรรทัด RESULT_ANCHOR ที่มีบรรทัดเดียว
    result_note = (pj.get("notes") or {}).get(RESULT_NOTE)
    if dup and isinstance(result_note, dict) and result_note.get("file") and result_note.get("editable"):
        result_path = job / result_note["file"]
        rows = [ln for ln in result_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").splitlines()
                if RESULT_LINE.match(ln) and NOW - datetime.strptime(RESULT_LINE.match(ln).group(1), "%Y-%m-%d %H:%M")
                .replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS)]
        rows.insert(0, f"- {NOW:%Y-%m-%d %H:%M} 🔁 ซ้ำ - | {' '.join(values['title'].split())} | "
                       + (f"ลิงก์เดียวกับ {same}" if by_link else f"เรื่องเดียวกับ {same} ไม่มีอะไรใหม่") + f" | {code}")
        result_path.write_text("\n".join([*RESULT_HEAD, *rows]) + "\n", encoding="utf-8")
    elif dup:
        print(f"ไม่ได้แปะ Note \"{RESULT_NOTE}\" แบบให้โปรแกรมอ่านและเขียน · ข้ามการจดตารางผล (การเช็กไม่เปลี่ยน)")
    print(f"ข่าว {code}: {port} · {verdict}" + ("" if by_link else f" · AI เห็นว่า {asked}"))
    why = verdict if by_link else (f"{verdict} จึงส่งทาง {port}" if asked != port else "")
    result = {"port": port, "files": files, "values": values, **({"note": why} if why else {})}
    if by_link:
        write("_form_before.json", {"result": result})
    else:
        write("_form_result.json", result)
    sys.exit(0)


if code in recent:
    # ลิงก์เดียวกับข่าวที่ผ่านเช็กแล้ว (เช่น ถังจำถูกล้าง แล้ว 1.4 ทำข่าวเดิมออกมาอีก · 4–5 ธ.ค. 2569 พักงาน 7 งาน):
    # ส่งทาง "ซ้ำ" เลย ไม่ถาม AI (ANVIL ข้อ 267 · คุณTop "แก้ ANVIL") · เครื่องรับงานรุ่นก่อนนั้นทำไม่ได้ = หยุดลงพักงานแบบเดิม
    if stage == "before" and caps.get("form_before_result"):
        send(code, "", None, "", [], by_link=True)
    stop(f"ข่าวนี้ (รหัส {code} ลิงก์เดียวกัน) ผ่านเช็กซ้ำไปแล้วเมื่อไม่เกิน {KEEP_HOURS} ชั่วโมงก่อน · ไม่เช็กอีก", False)

if stage == "before":
    when = field("เวลา")
    prompt = "\n".join([
        "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):",
        f"- เวลาตอนนี้ (เวลาไทย): {NOW:%Y-%m-%d %H:%M}",
        f"- เวลาของข่าวตามไฟล์: {when or 'ไม่มี'} (ถือว่าเป็นเวลาไทย · ใช้แยกเหตุการณ์คนละวัน)",
        f"- ข่าวที่ผ่านเช็กซ้ำไปแล้วใน {KEEP_HOURS} ชั่วโมงล่าสุด (รหัส: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์ทุกเรื่องในข่าวนั้น คั่นด้วย ;) · "
        "ใช้ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" · เทียบเหตุการณ์หลักของข่าวนี้กับทุกเหตุการณ์ของทุกข่าว:",
        *(["  " + f"{k}: {v}" for k, v in recent.items()] or ["  (ยังไม่มี: ตอบ \"เรื่องเดียวกับ\" และ \"มีอะไรใหม่\" เป็น \"\")"]),
    ])
    print(f"ข่าว {code} ({host}) · ขาเข้า {len(inputs)} ไฟล์ · รายการที่ผ่านเช็กแล้ว {len(recent)} ข่าว")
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
if asked not in (PORT_NEW, PORT_DUP):
    problems.append(f"port ต้องเป็น \"{PORT_NEW}\" หรือ \"{PORT_DUP}\" (ได้ {asked!r})")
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
elif "::" in summary:
    problems.append("เรื่องโดยย่อ ห้ามมี :: (ใช้เป็นตัวคั่นใน Note)")
bad_words("เรื่องโดยย่อ", summary)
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
same = line_of(r.get("เรื่องเดียวกับ"))
what_new = line_of(r.get("มีอะไรใหม่"))
if not isinstance(r.get("เรื่องเดียวกับ"), str) or not isinstance(r.get("มีอะไรใหม่"), str):
    problems.append("เรื่องเดียวกับ และ มีอะไรใหม่ ต้องเป็นข้อความ (\"\" ถ้าไม่ซ้ำข่าวไหน)")
elif same and same not in recent:
    problems.append(f"เรื่องเดียวกับ ต้องเป็นรหัสข่าวจากรายการข่าวที่ผ่านเช็กแล้ว (ได้ {same!r})"
                    + (f" · รหัสที่มี: {', '.join(list(recent)[:30])}" if recent else " · รายการยังว่าง ต้องตอบ \"\""))
elif not same and what_new:
    problems.append("ไม่ได้บอกว่าเรื่องเดียวกับข่าวไหน แต่ใส่ มีอะไรใหม่ · ข่าวที่ไม่ซ้ำให้ มีอะไรใหม่ เป็น \"\"")
elif what_new and not 4 <= len(what_new) <= 300:
    problems.append("มีอะไรใหม่ ต้องยาว 4–300 ตัวอักษร (บอกข้อเท็จจริงใหม่ที่ข่าวเดิมไม่มี)")
if what_new:
    bad_words("มีอะไรใหม่", what_new)
if problems:
    stop(" · ".join(problems), True)

# ---- ตัดสิน (กติกาทำ) -------------------------------------------------------------------------------------------
send(same, what_new, asked, summary, events)
