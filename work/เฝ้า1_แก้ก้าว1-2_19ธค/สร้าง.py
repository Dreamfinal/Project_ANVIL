"""สร้างฉบับแก้ ก้าว 1–2 ของเฝ้า 1 จาก เดิม/ → ใหม่/ · แก้เฉพาะจุด คำถามที่ถาม AI ไม่เปลี่ยน (แผน ../เฝ้า1_ตรวจทีละกล่อง_19ธค/ข้อสรุป_วิธีแก้.md)
ก้าว 1: 2.5 ความจำ 4 แผ่น จดเฉพาะคิวก/ข ตัดเก่าเองก่อนเต็ม · ก้าว 2: ลำดับ 2.4 → 2.3 → 2.5 · คำต้องห้าม · ทันเวลา · 1.5 เกณฑ์ความยาว"""
import ast, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; OLD, NEW = H / "เดิม", H / "ใหม่"
shutil.rmtree(NEW, ignore_errors=True); shutil.copytree(OLD, NEW)


def patch(rel, pairs):
    p = NEW / rel; s = p.read_bytes().decode("utf-8"); crlf = "\r\n" in s; s = s.replace("\r\n", "\n")
    for a, b, *n in pairs:
        want = n[0] if n else 1
        assert s.count(a) == want, (rel, s.count(a), a[:90]); s = s.replace(a, b)
    ast.parse(s); p.write_bytes((s.replace("\n", "\r\n") if crlf else s).encode("utf-8"))


# ---- ชื่อเว็บที่เป็นคำธรรมดา: ใช้ชื่อเต็มมี .com/.org เท่านั้น (2.4 คิดรายชื่อที่เดียว 2.3 กับ 2.5 อ่านต่อ) --------------------------------
COMMON = '''COMMON_LABELS = ("mining", "gold", "decrypt", "money", "finance", "markets", "news", "business")  # ชื่อโดเมนที่เป็นคำธรรมดา (mining.com gold.org): ห้ามเฉพาะชื่อเต็มที่มีจุด
'''
SITE_OLD = '''site = labels[-1] if labels else host
banned = list(OUTLET_WORDS)
'''
SITE_NEW = '''site = labels[-1] if labels else host
if site in COMMON_LABELS:
    site = host
banned = list(OUTLET_WORDS)
'''
DUP_OLD, DUP_NEW = '"- ข่าวซ้ำ (4.1ค): ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"', '"- ข่าวซ้ำ: ไม่ซ้ำข่าวที่ผ่านเช็กแล้ว"'
SUM = 'SUMMARY_LINE = "- เรื่องโดยย่อ: (รอโต๊ะติดป้ายเติม)"  # บรรทัดในใบคะแนนข่าว ที่โต๊ะติดป้ายแทนด้วยเรื่องจริง (ตรงกันสองกล่อง)\n'

# ================= 2.4 News Value: เป็นกล่องแรก ไม่ต้องมีป้ายข่าว =================
patch("2.4/ด่านประตู.rules.py", [
    ('คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9', '''รุ่น 2.12 (19 ธ.ค. 2569 · คุณTop "เริ่มเลย" · work/เฝ้า1_แก้ก้าว1-2_19ธค/): กล่องนี้อยู่ก่อนโต๊ะติดป้าย (ติดป้ายเฉพาะข่าวที่ผ่าน) · ไม่รับป้ายข่าวแล้ว
  · ทันเวลา ไม่ต้องมีการขยับ ถ้าข่าวผ่านด้วยชนิดที่สั่งเก็บ · ชื่อโดเมนที่เป็นคำธรรมดา (mining gold) ไม่เป็นคำต้องห้าม · คำถามที่ถาม AI ไม่เปลี่ยน
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9'''),
    ('PIECE_MAX = 300 ', COMMON + 'PIECE_MAX = 300 '),
    ('TAGS_FILE = "_ป้ายข่าว-"  # ไฟล์ของ 4.1ก ติดป้าย: อ่านเรื่องโดยย่อและเหตุการณ์ แล้วส่งต่อให้ 4.1ค (รุ่น 2.7)\n', SUM),
    ('OLD_LINE = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # ไฟล์ของ 4.1ค: ข่าวผ่าน 4.1ค มาก่อน = ผังก่อนรุ่น 2.7', 'OLD_LINE = ("_ป้ายข่าว-", "_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # ไฟล์ของโต๊ะหลัง: มีแล้ว = ต่อท่อผิดลำดับ'),
    ('SHEET_DUP_LINE = ' + DUP_OLD + '  # บรรทัดในใบคะแนนข่าว ที่ 4.1ค แทนเมื่อซ้ำหรือต่อเนื่อง', 'SHEET_DUP_LINE = ' + DUP_NEW + '  # บรรทัดในใบคะแนนข่าว ที่โต๊ะเทียบเรื่องซ้ำแทนเมื่อซ้ำหรือต่อเนื่อง'),
    ('# ---- ตรวจขาเข้า: โฟลเดอร์จาก 4.1ก (ป้ายข่าว 1 ไฟล์ · ใบข่าว 1 ไฟล์ที่มีเนื้อข่าว) และยังไม่เคยผ่านการคัด ----------------', '# ---- ตรวจขาเข้า: ใบข่าว 1 ไฟล์ที่มีเนื้อข่าว (จากกล่องทำใบข่าว) และยังไม่เคยผ่านการคัด ----------------'),
    ('''    stop(f"ข่าวนี้ผ่าน 4.1ค เทียบซ้ำ มาก่อน (มี {', '.join(Path(p).name for p in old_line)}) · ตั้งแต่รุ่น 2.7 กล่องนี้อยู่ก่อน 4.1ค · "
         "ต่อท่อจาก 4.1ก ติดป้าย ทาง ติดป้ายแล้ว", False)
tag_files = [p for p in inputs if Path(p).name.startswith(TAGS_FILE) and p.endswith(".json")]
if len(tag_files) != 1:
    stop(f"ขาเข้าต้องมีไฟล์ {TAGS_FILE}<รหัส>.json จาก 4.1ก อ่านข่าว ติดป้าย 1 ไฟล์ (ได้ {len(tag_files)}) · "
         "ต่อท่อจาก 4.1ก ทาง ติดป้ายแล้ว", False)
try:
    tagged = json.loads((job / tag_files[0]).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(tag_files[0]).name} ไม่ใช่ JSON ที่อ่านได้", False)
if not isinstance(tagged, dict) or not all(isinstance(tagged.get(k), str) for k in ("ข่าว", "เรื่องโดยย่อ")) \\
        or not isinstance(tagged.get("เหตุการณ์ในข่าว"), list):
    stop(f"{Path(tag_files[0]).name} ไม่ครบ (ต้องมี ข่าว เรื่องโดยย่อ เหตุการณ์ในข่าว) · ส่งข่าวกลับไปติดป้ายใหม่", False)
''', '''    stop(f"ข่าวนี้ผ่านโต๊ะติดป้ายหรือโต๊ะเทียบเรื่องซ้ำมาก่อน (มี {', '.join(Path(p).name for p in old_line)}) · "
         "ตั้งแต่รุ่น 2.12 กล่องนี้อยู่ก่อนสองโต๊ะนั้น · ต่อท่อจากกล่องทำใบข่าว (ผ่านเกตเช็กซ้ำ)", False)
'''),
    ('''# ส่งต่อ: ไฟล์ทุกไฟล์ที่ 4.1ก ส่งมา (ชื่อในชิ้นโฟลเดอร์ = ชื่อไฟล์ · worker วางไว้ใน in/<ช่อง>/ ตรงๆ) รวม _ป้ายข่าว
# (4.1ค ใช้ แล้วไม่ส่งเข้าตู้ · ชิ้นที่เข้าตู้จึงเหมือนรุ่น 2.6 ทุกไฟล์)
''', '# ส่งต่อ: ไฟล์ทุกไฟล์ที่กล่องทำใบข่าวส่งมา (ชื่อในชิ้นโฟลเดอร์ = ชื่อไฟล์ · worker วางไว้ใน in/<ช่อง>/ ตรงๆ)\n'),
    ('''if code != tagged["ข่าว"]:
    stop(f"รหัสข่าวจากลิงก์ ({code}) ไม่ตรงกับป้ายข่าว ({tagged['ข่าว']}) · ป้ายข่าวเป็นของข่าวอื่น", False)
summary, events = tagged["เรื่องโดยย่อ"], [str(x) for x in tagged["เหตุการณ์ในข่าว"]]
# ข่าวซ้ำและข่าวต่อเนื่อง: 4.1ค ที่อยู่หลังกล่องนี้ตัดสิน''', '# ข่าวซ้ำและข่าวต่อเนื่อง: โต๊ะเทียบเรื่องซ้ำที่อยู่หลังกล่องนี้ตัดสิน'),
    (SITE_OLD, SITE_NEW),
    ('''<= timedelta(hours=FRESH_HOURS)) and any(m["ใหม่"] == NEW_OK for m in moves)''', '''<= timedelta(hours=FRESH_HOURS)) and (any(m["ใหม่"] == NEW_OK for m in moves) or bool(kept_by))  # รุ่น 2.12: ชนิดที่สั่งเก็บไม่ต้องมีการขยับ'''),
    ('SHEET_DUP_LINE,  # 4.1ค แทนบรรทัดนี้เมื่อเป็นข่าวซ้ำหรือข่าวต่อเนื่อง (ต้องตรงกับ SHEET_DUP_LINE ใน 4.1ค ทุกตัวอักษร)', 'SHEET_DUP_LINE,  # โต๊ะเทียบเรื่องซ้ำแทนบรรทัดนี้เมื่อซ้ำหรือต่อเนื่อง (ต้องตรงกันทุกตัวอักษรสองกล่อง)'),
    ('         f"- เรื่องโดยย่อ: {summary}", "",\n', '         SUMMARY_LINE, "",  # โต๊ะติดป้ายเติม\n'),
    ('f"กล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว', 'f"โต๊ะเทียบเรื่องซ้ำ (ข่าวซ้ำ) และโต๊ะ News Value (ผ่าน/ตก) เขียนเองทุกข่าว'),
    ('แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว', 'แต่ละบรรทัด: เวลา ผล บัตรคิว | หัวข่าว | มี (✓) หรือไม่มี (·) รายข้อ | รหัสข่าว'),
])

# ================= 2.3 ติดป้าย: รับเฉพาะข่าวที่ News Value ให้ผ่าน =================
patch("2.3/ติดป้าย.rules.py", [
    ('คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ (retry)', '''19 ธ.ค. 2569 (คุณTop "เริ่มเลย" · work/เฝ้า1_แก้ก้าว1-2_19ธค/): ย้ายมาอยู่หลังโต๊ะ News Value ติดป้ายเฉพาะข่าวที่ได้บัตรคิว
  ขาเข้า = ชิ้นของ News Value (ข่าวต้นทาง + ใบคะแนนข่าว + _คัดข่าว + _data) · ส่งต่อทุกไฟล์ เติมเรื่องโดยย่อในใบคะแนนข่าว + _ป้ายข่าว · คำถามที่ถาม AI ไม่เปลี่ยน
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ (retry)'''),
    ('''OUTLET_WORDS = ("ryt9", "อินโฟเควสท์", "infoquest")  # ชื่อสำนักข่าวที่ห้ามโผล่ในคำตอบ (กติกากลางข้อ 6)
''', SUM),
    ('''MADE_LATER = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-", "_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-")  # มีแล้ว = ข่าวนี้ผ่านโต๊ะหลังไปแล้ว
''', '''MADE_LATER = ("_เช็กซ้ำ-", "ใบเช็กซ้ำ-")  # มีแล้ว = ข่าวนี้ผ่านโต๊ะหลังไปแล้ว
JUDGED, SHEET, NEWS = "_คัดข่าว-", "ใบคะแนนข่าว-", "ข่าวต้นทาง-"  # ไฟล์ของโต๊ะ News Value (สัญญาไฟล์ v2)
KEPT = ("คิวก", "คิวข", "คิวรอ")
'''),
    ('# ---- ตรวจขาเข้า: ใบข่าว 1 ไฟล์ที่มีเนื้อข่าว และยังไม่เคยผ่านโต๊ะนี้หรือโต๊ะหลัง (แบบ 4.1ก เช็กเรื่องซ้ำ เดิม) ---------', '# ---- ตรวจขาเข้า: ชิ้นของโต๊ะ News Value ที่ได้บัตรคิว และยังไม่เคยผ่านโต๊ะนี้หรือโต๊ะหลัง ---------'),
    ('''raws = [p for p in inputs if p.lower().endswith(".md") and not Path(p).name.startswith("_")]
if len(raws) != 1:
    stop(f"ขาเข้าต้องมีใบข่าว (ไฟล์ .md ที่ไม่ขึ้นต้นด้วย _) 1 ไฟล์ (ได้ {len(raws)}: {', '.join(inputs[:5]) or 'ไม่มีไฟล์'})", False)
names_in = [Path(p).name for p in inputs]
''', '''

def worker_side(p: str) -> bool:
    """_data ที่เครื่องรับงานเขียนจากค่าของชิ้นโฟลเดอร์ ({"folder", "values"}) ไม่ใช่ไฟล์ของข่าว: ไม่ส่งต่อ"""
    if not re.fullmatch(r"_data(-\\d+)?b?\\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and "folder" in d


def one_file(prefix: str, ext: str, what: str) -> str:
    got = [p for p in inputs if Path(p).name.startswith(prefix) and p.endswith(ext)]
    if len(got) != 1:
        stop(f"ขาเข้าต้องมี{what} ({prefix}<รหัส>{ext}) จากโต๊ะ News Value 1 ไฟล์ (ได้ {len(got)}) · "
             "ต่อท่อจากโต๊ะ News Value ทาง คิวก คิวข", False)
    return got[0]


judged_rel, sheet_rel, news_rel = one_file(JUDGED, ".json", "ผลคัดข่าว"), one_file(SHEET, ".md", "ใบคะแนนข่าว"), one_file(NEWS, ".md", "ใบข่าว")
try:
    judged = json.loads((job / judged_rel).read_text(encoding="utf-8-sig"))
except ValueError:
    stop(f"{Path(judged_rel).name} ไม่ใช่ JSON ที่อ่านได้", False)
if not isinstance(judged, dict) or judged.get("ผ่าน") is not True or judged.get("บัตรคิว") not in KEPT:
    stop(f"{Path(judged_rel).name} ไม่ใช่ข่าวที่ได้บัตรคิว ({' '.join(KEPT)}) · ข่าวที่ให้ทิ้งไม่ต้องติดป้าย", False)
if not isinstance(judged.get("ชื่อที่ห้ามเอ่ย"), list) or not judged["ชื่อที่ห้ามเอ่ย"]:
    stop(f"{Path(judged_rel).name} ไม่มีรายชื่อที่ห้ามเอ่ย", False)
sheet_text = (job / sheet_rel).read_text(encoding="utf-8-sig")
if sheet_text.count(SUMMARY_LINE) != 1:
    stop(f"{Path(sheet_rel).name} ไม่มีบรรทัด \\"{SUMMARY_LINE}\\" 1 บรรทัด · โต๊ะ News Value ต้องเป็นรุ่น 2.12 ขึ้นไป", False)
carry = [p for p in inputs if not worker_side(p)]
sides = [p for p in inputs if worker_side(p)]
if len(sides) != 1:
    stop(f"ขาเข้าต้องมีค่าติดชิ้นงานจากโต๊ะ News Value 1 ชุด (ได้ {len(sides)})", False)
raws = [news_rel]
names_in = [Path(p).name for p in carry]
'''),
    ('''values: dict = {}
for p in inputs:
    if re.fullmatch(r"_data(-\\d+)?b?\\.json", Path(p).name):
        try:
            d = json.loads((job / p).read_text(encoding="utf-8-sig"))
        except ValueError:
            stop(f"{Path(p).name} ในขาเข้าไม่ใช่ JSON ที่อ่านได้", False)
        if isinstance(d, dict) and isinstance(d.get("values"), dict):
            values = dict(d["values"])
            break
''', '''values = json.loads((job / sides[0]).read_text(encoding="utf-8-sig")).get("values")
if not isinstance(values, dict) or not values.get("คิว"):
    stop("ค่าติดชิ้นงานจากโต๊ะ News Value ไม่มีช่อง คิว · 🗂 ตู้เอกสารเรียงข่าวไม่ได้", False)
values = dict(values)
'''),
    ('''host = re.sub(r"^www\\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
sender = " ".join(field("ผู้ส่ง").split())
labels = host.split(".")[:-1]
if len(labels) > 1 and labels[-1] in ("co", "or", "go", "ac", "in", "com", "net", "org"):
    labels = labels[:-1]
site = labels[-1] if labels else host
banned = list(OUTLET_WORDS)
for w in (site, host, sender, re.sub(r"^สำนักข่าว\\s*", "", sender)):
    short = len(w) < (4 if re.fullmatch(r"[ -~]+", w) else 5)
    if w and not short and w.lower() not in [b.lower() for b in banned]:
        banned.append(w)
''', '''if judged.get("ข่าว") != code:
    stop(f"{Path(judged_rel).name} เป็นของข่าวอื่น (รหัสในไฟล์ {judged.get('ข่าว')} · รหัสจากลิงก์ {code})", False)
host = re.sub(r"^www\\.", "", link.split("/")[2].split("@")[-1].split(":")[0].lower())
banned = [str(w) for w in judged["ชื่อที่ห้ามเอ่ย"]]  # โต๊ะ News Value คิดไว้ที่เดียว (กติกากลางข้อ 6)
'''),
    ('''files = [{"name": f"{code}/{Path(p).name}", "from": p} for p in inputs]  # ไฟล์ขาเข้าทุกไฟล์ ชื่อเดิม ตรงทุกไบต์
''', '''files = [{"name": f"{code}/{Path(p).name}", **({"text": sheet_text.replace(SUMMARY_LINE, f"- เรื่องโดยย่อ: {summary}", 1)} if p == sheet_rel else {"from": p})}
         for p in carry]  # ไฟล์ของโต๊ะ News Value ชื่อเดิม ตรงทุกไบต์ ยกเว้นใบคะแนนข่าวที่เติมเรื่องโดยย่อ
'''),
])

# ================= 2.5 เทียบเรื่องซ้ำ: ความจำ 4 แผ่น =================
patch("2.5/เทียบซ้ำ.rules.py", [
    ('Note ข่าวที่ส่งต่อแล้ว v2 จึงมีเฉพาะข่าวที่ได้บัตรคิว · รุ่น 2 อยู่ที่ ../รุ่น2.6_ก่อนย้าย/4.1ค เทียบซ้ำ/\n', '''Note ข่าวที่ส่งต่อแล้ว v2 จึงมีเฉพาะข่าวที่ได้บัตรคิว · รุ่น 2 อยู่ที่ ../รุ่น2.6_ก่อนย้าย/4.1ค เทียบซ้ำ/

รุ่น 4 (19 ธ.ค. 2569 · คุณTop "เริ่มเลย" · work/เฝ้า1_แก้ก้าว1-2_19ธค/): ความจำหลายแผ่น · เดิมแผ่นเดียวเต็ม 200,000 ตัวอักษรแล้ว ANVIL ตัดท้ายทิ้งเงียบๆ
(17 ธ.ค. 22:43: ข่าวที่ผ่านหลังจากนั้น 343 ข่าวไม่ถูกจำเลย) · ตอนนี้จดลงแผ่นที่ว่างสุด ตัดข่าวเกิน 48 ชม.เอง ถ้าเต็มทุกแผ่นทิ้งข่าวเก่าสุดก่อนและบอกในสถานะ
· จดเฉพาะคิวก/ข (คิวรอไม่มีใครทำ จึงไม่มีสิทธิ์กันข่าวอื่น) · ขาเข้ามาจากโต๊ะติดป้าย · คำถามที่ถาม AI ไม่เปลี่ยน
'''),
    ('KEEP_HOURS = 48                # ข่าวที่จดนานกว่านี้', '''SENT_MORE = tuple(f"{SENT_NOTE} · {n}" for n in (2, 3, 4))  # แผ่นต่อ (ติดกี่แผ่นก็ได้ · แผ่นแรกต้องมี)
NOTE_CAP = 180_000             # ตัวอักษรต่อแผ่น · ANVIL เก็บได้ 200,000 (server/anvil/notes.py MAX_TEXT) เกินแล้วตัดท้ายทิ้งไม่เตือน
REMEMBER = ("คิวก", "คิวข")     # บัตรคิวที่จดลงความจำ
KEEP_HOURS = 48                # ข่าวที่จดนานกว่านี้'''),
    ('SHEET_DUP_LINE = ' + DUP_OLD + '  # บรรทัดในใบคะแนนข่าวของ 4.1ข (ตรงกับ 4.1ข ทุกตัวอักษร)', 'SHEET_DUP_LINE = ' + DUP_NEW + '  # บรรทัดในใบคะแนนข่าว (ตรงกับโต๊ะ News Value ทุกตัวอักษร)'),
    ('''sent_path = job / sent_note["file"]
sent_text = sent_path.read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n")
NOW = datetime.now(TH)
recent: dict = {}  # รหัส → (เวลา, ป้าย|None, ข้อความที่ AI อ่าน: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์)
for ln in sent_text.splitlines():
    mm = SENT_LINE.match(ln)
    if mm and NOW - datetime.strptime(mm.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS):
        text, _, tag_s = mm.group(3).partition(" :: ป้าย: ")
        recent[mm.group(2)] = (mm.group(1), tag_parse(tag_s) if tag_s else None, text)
''', '''STATUS = "สถานะความจำ: "  # บรรทัดเดียวในแผ่นแรก
sheets = []  # [{"path", "head": [บรรทัดหัวกระดาษ], "rows": [(เวลา, รหัส, บรรทัด)], "was": ข้อความเดิม}]
NOW = datetime.now(TH)
for name in (SENT_NOTE, *SENT_MORE):
    n = (pj.get("notes") or {}).get(name)
    if n is None and name != SENT_NOTE:
        continue
    if not isinstance(n, dict) or not n.get("file") or not n.get("editable"):
        stop(f"Note \\"{name}\\" ติดอยู่แต่ไม่ใช่แบบให้โปรแกรมอ่านและเขียน · จดความจำไม่ได้", False)
    was = (job / n["file"]).read_text(encoding="utf-8-sig").replace("\\r\\n", "\\n")
    head, rows = [], []
    for ln in was.splitlines():
        mm = SENT_LINE.match(ln)
        if not mm:
            head.append(ln)
        elif NOW - datetime.strptime(mm.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_HOURS):
            rows.append((mm.group(1), mm.group(2), ln))
    sheets.append({"path": job / n["file"], "head": head, "rows": rows, "was": was})
recent: dict = {}  # รหัส → (เวลา, ป้าย|None, ข้อความที่ AI อ่าน: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์) · เรียงเก่าไปใหม่ข้ามทุกแผ่น
for at_, code_, ln in sorted((r for s in sheets for r in s["rows"]), key=lambda r: r[0]):
    text, _, tag_s = SENT_LINE.match(ln).group(3).partition(" :: ป้าย: ")
    recent[code_] = (at_, tag_parse(tag_s) if tag_s else None, text)


def sheet_size(s: dict) -> int:
    return sum(len(x) + 1 for x in s["head"]) + sum(len(r[2]) + 1 for r in s["rows"])


def remember(line: str) -> str:
    """จดข่าวหนึ่งบรรทัดลงแผ่นที่ว่างสุด · คืนข้อความเตือนเมื่อต้องทิ้งข่าวที่ยังไม่ครบ KEEP_HOURS ("" = ไม่ได้ทิ้ง)"""
    old = next((x for x in sheets[0]["head"] if x.startswith(STATUS)), "")
    m = re.search(r"ทิ้งก่อนเวลาสะสม (\\d+) ข่าว", old)
    total, lost = int(m.group(1)) if m else 0, 0
    sheets[0]["head"] = [x for x in sheets[0]["head"] if not x.startswith(STATUS)]
    room = NOTE_CAP - len(line) - 1 - 300  # 300 = ที่ของบรรทัดสถานะ
    while True:
        s = min(sheets, key=sheet_size)
        if sheet_size(s) <= room:
            break
        full = [x for x in sheets if x["rows"]]
        if not full:  # หัวกระดาษอย่างเดียวก็เต็ม: มีคนวางข้อความยาวไว้
            stop(f"Note ความจำข่าวซ้ำเต็มด้วยข้อความที่ไม่ใช่ข่าว ({len(sheets)} แผ่น) · ลบข้อความที่วางไว้ก่อน", False)
        oldest = min(full, key=lambda x: x["rows"][0][0])
        oldest["rows"].pop(0)
        lost += 1
    s["rows"].append((f"{NOW:%Y-%m-%d %H:%M}", code, line))
    rows = [r for x in sheets for r in x["rows"]]
    sheets[0]["head"] = [*[x for x in sheets[0]["head"]], f"{STATUS}จำได้ {len(rows)} ข่าว ตั้งแต่ {min(r[0] for r in rows)} · {len(sheets)} แผ่น เต็มสุด "
                         f"{max(map(sheet_size, sheets)) * 100 // NOTE_CAP}% · ทิ้งก่อนเวลาสะสม {total + lost} ข่าว"]
    for x in sheets:
        text = "\\n".join([*x["head"], *(r[2] for r in x["rows"])]).rstrip("\\n") + "\\n"
        if text != x["was"]:
            x["path"].write_text(text, encoding="utf-8")
    return f"ความจำข่าวซ้ำเต็ม ต้องทิ้งข่าวเก่าสุด {lost} ข่าวก่อนครบ {KEEP_HOURS} ชั่วโมง · ติด Note เพิ่มหนึ่งแผ่น" if lost else ""


'''),
    ('''    if not dup:  # จดทันที พร้อมป้าย (ตัดข่าวที่เก่ากว่า KEEP_HOURS) · worker ส่ง Note กลับ Server รวมกับที่คนอื่นแก้
        keep = [ln for ln in sent_text.splitlines() if not SENT_LINE.match(ln) or SENT_LINE.match(ln).group(2) in recent]
        keep.append(f"- {NOW:%Y-%m-%d %H:%M} [{code}] {' '.join(values['title'].split())} :: {summary} :: เหตุการณ์: {' ; '.join(events)}"
                    f" :: ป้าย: {tag_text(mine)}")
        sent_path.write_text("\\n".join(keep).rstrip("\\n") + "\\n", encoding="utf-8")
''', '''    full_note = ""
    if not dup and judged["บัตรคิว"] in REMEMBER:  # จดทันที พร้อมป้าย · worker ส่ง Note ที่เปลี่ยนกลับ Server
        full_note = remember(f"- {NOW:%Y-%m-%d %H:%M} [{code}] {' '.join(values['title'].split())} :: {summary} :: เหตุการณ์: {' ; '.join(events)}"
                             f" :: ป้าย: {tag_text(mine)}")
'''),
    ('''    why = verdict if by_link else (f"{verdict} จึงส่งทาง {port}" if asked != port else "")
''', '''    why = " · ".join(x for x in (full_note, verdict if by_link else (f"{verdict} จึงส่งทาง {port}" if asked != port else "")) if x)
'''),
    ('''- ข่าวซ้ำ (4.1ค): เรื่องเดียวกับข่าว''', '''- ข่าวซ้ำ: เรื่องเดียวกับข่าว'''),
    ('''f"- ข่าวซ้ำ (4.1ค): {verdict}"''', '''f"- ข่าวซ้ำ: {verdict}"'''),
    ('f"กล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว', 'f"โต๊ะเทียบเรื่องซ้ำ (ข่าวซ้ำ) และโต๊ะ News Value (ผ่าน/ตก) เขียนเองทุกข่าว'),
    ('แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว', 'แต่ละบรรทัด: เวลา ผล บัตรคิว | หัวข่าว | มี (✓) หรือไม่มี (·) รายข้อ | รหัสข่าว'),
    ('''จาก 4.1ข 1 ไฟล์ (ได้ {len(got)}) · ตั้งแต่รุ่น 3 กล่องนี้อยู่หลัง "
             "4.1ข News Value · ต่อท่อจาก 4.1ข ทาง คิวก คิวข คิวรอ"''', '''จากโต๊ะ News Value 1 ไฟล์ (ได้ {len(got)}) · "
             "ต่อท่อจากโต๊ะติดป้าย ทาง ติดป้ายแล้ว"'''),
    ('''จาก 4.1ก อ่านข่าว ติดป้าย 1 ไฟล์ (ได้ {len(tag_files)}) · "
         "ต่อท่อจาก 4.1ก ทาง ติดป้ายแล้ว"''', '''จากโต๊ะติดป้าย 1 ไฟล์ (ได้ {len(tag_files)}) · "
         "ต่อท่อจากโต๊ะติดป้าย ทาง ติดป้ายแล้ว"'''),
    ('''ขาเข้าต้องมีค่าติดชิ้นงานจาก 4.1ข 1 ชุด (ได้ {len(sides)}) · ต่อท่อจาก 4.1ข ทาง คิวก คิวข คิวรอ''', '''ขาเข้าต้องมีค่าติดชิ้นงานจากโต๊ะติดป้าย 1 ชุด (ได้ {len(sides)})'''),
    ('ค่าติดชิ้นงานจาก 4.1ข ไม่มีช่อง คิว', 'ค่าติดชิ้นงานไม่มีช่อง คิว'),
    ('ข่าวที่ 4.1ข ให้ทิ้งไม่มาที่โต๊ะนี้', 'ข่าวที่ News Value ให้ทิ้งไม่มาที่โต๊ะนี้'),
    ('1 บรรทัด · 4.1ข กับโต๊ะนี้ต้องใช้บรรทัดเดียวกันทุกตัวอักษร', '1 บรรทัด · โต๊ะ News Value กับโต๊ะนี้ต้องใช้บรรทัดเดียวกันทุกตัวอักษร'),
])

# ================= 1.5 ทำใบข่าว: เนื้อครบแต่อยู่ไม่กี่บรรทัดไม่พักแล้ว (ดูความยาวอย่างเดียว) =================
n = 0
for p in sorted((NEW / "1.5").glob("ทำใบข่าว *.py")):
    if "MIN_LINES, MIN_CHARS = 3, 400" in p.read_text(encoding="utf-8"):
        patch(f"1.5/{p.name}", [("MIN_LINES, MIN_CHARS = 3, 400", "MIN_LINES, MIN_CHARS = 1, 400  # 19 ธ.ค. 2569: เดิม 3 บรรทัด พักข่าวเนื้อครบ (4,346 ตัวอักษรในบรรทัดเดียว)")]); n += 1
print("สร้างแล้ว · สคริปต์ใบข่าวที่แก้", n, "เว็บ")
