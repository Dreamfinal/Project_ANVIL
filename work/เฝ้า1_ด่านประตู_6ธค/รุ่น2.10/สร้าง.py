"""สร้างสำเนารุ่น 2.10 จาก ใหม่/ (= 2.9 ตัวเดียวกับโรงงานจริง) · ทุกจุดที่แทนต้องเจอครั้งเดียว ไม่งั้นหยุด
  python สร้าง.py   → รุ่น2.10/เฝ้า1/4.1ข News Value/ · รุ่น2.10/เฝ้า2/2.0ก … 2.0ข …"""
import json, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; W1 = H.parent; W2 = W1.parent / "เฝ้า2_ด่านขนาด_6ธค"
rd = lambda p: p.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
def sub(t, pairs):
    for a, b in pairs:
        assert t.count(a) == 1, (t.count(a), a[:120]); t = t.replace(a, b)
    return t
def save(p, t): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(t, encoding="utf-8", newline="\n"); print(p.relative_to(H), len(t))
DAY, USER = "ราคาตลาดขยับเกิน 2% ในวันเดียว", "บริการล่มหรือข้อมูลผู้ใช้รั่ว"
WHAT = ["บริการหยุดหรือใช้ไม่ได้แล้ว", "ข้อมูลหรือเงินของผู้ใช้รั่วหรือถูกขโมยแล้ว", "ระบบหรือโปรแกรมถูกโจมตีจริงแล้ว", "ไม่มี"]
WHO = ["คนไทยใช้ได้โดยตรง", "เฉพาะคนในประเทศอื่น", "ไม่มีผู้ใช้ทั่วไป"]
SPAN = ["วันเดียว", "นานกว่าหนึ่งวัน", "ข่าวไม่บอก"]
# ---------------- 4.1ข กติกา ----------------
src = W1 / "ใหม่" / "4.1ข News Value"; out = H / "เฝ้า1" / "4.1ข News Value"
t = sub(rd(src / "ด่านประตู.rules.py"), [
 ('คำตอบผิดหรือขาด = ให้ AI ตอบใหม่', f'''รุ่น 2.10 (14 ธ.ค. 2569 · คุณTop "วางแผนเลย" "เริ่มเลย" · แผน work/เฝ้า1_ด่านประตู_6ธค/แผน_รุ่น2.10_บริการล่ม_และ2เปอร์เซ็นต์.md):
  · ตัวเลขตลาดรายวันทุกชนิดใช้เส้นเดียว เกิน 2% ในวันเดียว = ผ่าน (ชนิดที่เก็บ "{DAY}") ไม่ถึง = ทิ้งแม้ติดกระแส · ไม่มีข้อยกเว้นทองคำแล้ว
    หัวข่าวตลาดไทยโปรแกรมตัดสินเองในขั้น before ไม่เรียก AI (daily_market) · ที่เหลือ AI ตอบช่อง ช่วงเวลา ของการขยับ
  · AI ตอบเพิ่ม เหตุกับผู้ใช้ (เกิดอะไร · ผู้ใช้คือใคร · ท่อน) → ชนิดที่เก็บ "{USER}"
  · **ชื่อใหม่ 2 ชื่อใน ชนิดที่เก็บ ต้องใส่พร้อมเฝ้า 2 (2.0ก KEEP_READER)** ไม่งั้นเฝ้า 2 หยุดงาน
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่'''),
 ('GOLD_DAILY_COUNTS = True ', 'GOLD_DAILY_COUNTS = False'),
 ('การขยับราคาทองนับโดยไม่ต้องถึงเส้น LINE % (คุณTop 12 ธ.ค.) · False = ใช้เส้นเหมือนราคาอื่น', 'ใช้เส้นเดียวกับราคาอื่น (คุณTop 13 ธ.ค. แทนคำสั่ง 12 ธ.ค.)'),
 ('KEEP_KINDS = ["กฎหรือบทลงโทษตลาดหุ้นไทย", "บริษัทเทคระดับโลก"]\n', f'''# หุ้นของบริษัทเทคระดับโลกที่หัวข่าวเอ่ยชื่อ (คุณTop 14 ธ.ค. "มันชัดเจนมากเลยนะว่าควรทำ" · ข่าว Nvidia ร่วง 8% ทั้งสัปดาห์)
# AI บางครั้งตอบชนิดเป็นราคาตลาดรายวัน ทั้งที่คู่มือบอกให้ตอบบริษัทเทค โปรแกรมแก้ให้ · รายการนี้มีแต่ทำให้ผ่านเพิ่ม ไม่ใช้ตัดข่าว
TECH = re.compile(r"\\b(?:nvidia|apple|microsoft|alphabet|google|amazon|meta|tesla|openai|anthropic|spacex|tsmc|broadcom|amd|intel|netflix|oracle|samsung|softbank|alibaba|tencent)\\b"
                  r"|เอ็นวิเดีย|อินวิเดีย|แอปเปิล|ไมโครซอฟท์|อัลฟาเบท|กูเกิล|อเมซอน|แอมะซอน|เมตา|เทสลา|โอเพนเอไอ|ซัมซุง|อาลีบาบา|เทนเซ็นต์", re.I)
WHOLE_MARKET = re.compile(r"ดัชนี|ตลาดหุ้น|ภาวะตลาด|ดาวโจนส์|แนสแด|นิกเกอิ|\\b(?:index|nasdaq|s&p|dow|nikkei|kospi|stock market|wall street)\\b", re.I)
KIND_DAY, KIND_USER = "{DAY}", "{USER}"  # รุ่น 2.10
KEEP_KINDS = ["กฎหรือบทลงโทษตลาดหุ้นไทย", "บริษัทเทคระดับโลก", KIND_DAY, KIND_USER]
ONE_DAY = "{SPAN[0]}"
USER_WHAT = {json.dumps(WHAT, ensure_ascii=False)}
USER_WHO = {json.dumps(WHO, ensure_ascii=False)}
'''),
 ('trend_hits = [t["name"] for t in topics if matcher(t["words"]).search(values["title"])]\n',
  'trend_hits = [t["name"] for t in topics if matcher(t["words"]).search(values["title"])]\n\n' + rd(H / "ตลาดรายวัน.py").rstrip() + '''


def own_answer(d: dict) -> dict:
    """คำตอบที่โปรแกรมกรอกเองเมื่อ daily_market ตัดสินได้ · ผ่านด่านเดียวกับคำตอบของ AI ทุกข้อ"""
    at = next((p["n"] for p in PIECES if d["บรรทัด"] and p["text"] in d["บรรทัด"] and "%" in p["text"]), None) \\
        or next((p["n"] for p in PIECES if d["บรรทัด"] and p["text"] in d["บรรทัด"]), 1)
    move = {"ตัวขับ": "ค่าเงิน" if d["ทาง"] == "บาท" else "สินทรัพย์", "ชนิด": KIND_MARKET, "ท่อน": at, "ตรงหัวข่าว": True, "ถึงใคร": REACH_OK[1],
            "เปอร์เซ็นต์": round(d["%"], 2) if d["%"] else None, "ค่าก่อน": None, "ค่าหลัง": None, "ขยับเท่าไร": None, "ขึ้นหรือลง": "ข่าวไม่บอก",
            "เกิดแล้ว": True, "ตัดสินใจทำแล้ว": False, "ใหม่": NEW_OK, "เป็นสถิติการซื้อขาย": False, "ช่วงเวลา": ONE_DAY}
    return {"การขยับ": [move] if d["ผ่าน"] else [], **{k: 0 for k in ASKED}, "มีที่มา": at, "เรื่องหลัก": {"ท่อน": at, "ขั้น": STAGES[0]},
            "ชนิดตามนโยบาย": DAILY_PRICE, "ท่อนชนิด": 0, "ท่อนวงเงิน": 0, "สินทรัพย์หลักคือทองคำ": False,
            "เหตุกับผู้ใช้": {"เกิดอะไร": USER_WHAT[-1], "ผู้ใช้คือใคร": USER_WHO[-1], "ท่อน": 0}}


MARKET = daily_market(values["title"], [" ".join(ln.split()) for ln in body_lines]) if PIECES else None
'''),
 ('if stage == "before":\n    posted, when', 'if stage == "before" and not MARKET:\n    posted, when'),
 ('''# ---- after: ตรวจคำตอบ ----------------------------------------------------------------------------------------
try:
    answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
except (OSError, ValueError):
    stop("คำตอบไม่ใช่ JSON", True)
''', '''# ---- after: ตรวจคำตอบ (รุ่น 2.10: ข่าวตลาดที่โปรแกรมตัดสินได้ มาถึงตรงนี้ตั้งแต่ขั้น before ด้วยคำตอบที่โปรแกรมกรอก) ------------------
if MARKET:
    answer = {"record": own_answer(MARKET)}
else:
    try:
        answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        stop("คำตอบไม่ใช่ JSON", True)
'''),
 ('if problems:\n    stop(" · ".join(problems), True)\n', f'''# รุ่น 2.10: เหตุที่เกิดกับผู้ใช้ (บริการหยุด ข้อมูลรั่ว ถูกโจมตี) · ตอบว่ามีแต่ไม่ชี้ท่อน = ตอบใหม่
user = r.get("เหตุกับผู้ใช้")
if not isinstance(user, dict) or user.get("เกิดอะไร") not in USER_WHAT or user.get("ผู้ใช้คือใคร") not in USER_WHO:
    problems.append("เหตุกับผู้ใช้ ต้องมี เกิดอะไร และ ผู้ใช้คือใคร ตามตัวเลือกในคู่มือ")
    user = {{"เกิดอะไร": USER_WHAT[-1], "ผู้ใช้คือใคร": USER_WHO[-1], "ท่อน": 0}}
user_quote = piece("เหตุกับผู้ใช้", user.get("ท่อน"), False) if user["เกิดอะไร"] != USER_WHAT[-1] else ""
user_hit = bool(user_quote) and user["ผู้ใช้คือใคร"] == USER_WHO[0]
if problems:
    stop(" · ".join(problems), True)
'''),
 ('''        return ""  # ข่าวราคาทองรายวัน''', '''        return ""  # ข่าวราคาทองรายวัน (ปิดใช้แล้วในรุ่น 2.10)'''),
 ('''        if s < LINE:
            return f"{what}ขยับ {s:.2f}% น้อยกว่าเส้น {LINE:g}%"
''', '''        if s < LINE or (m["ชนิด"] == KIND_MARKET and s == LINE):  # ราคาตลาดต้อง "เกิน" เส้น (คุณTop 13 ธ.ค.)
            return f"{what}ขยับ {s:.2f}% น้อยกว่าเส้น {LINE:g}%" if s < LINE else f"{what}ขยับ {s:.2f}% พอดีเส้น ยังไม่เกิน"
        if m["ชนิด"] == KIND_MARKET and m.get("ช่วงเวลา") != ONE_DAY:
            return f"{what}ขยับ {s:.2f}% แต่ไม่ใช่ของวันเดียว ({m.get('ช่วงเวลา')})"
'''),
 ('kept_by, dropped_by, keep_miss = "", "", ""\n', '''kept_by, dropped_by, keep_miss = "", "", ""
# หัวข่าวเอ่ยชื่อบริษัทเทคระดับโลก ไม่ใช่ข่าวทั้งตลาด และหุ้นขยับเกินเส้นในช่วงที่ข่าวรายงาน (วันเดียวหรือหลายวัน) = ชนิดบริษัทเทค ตามที่คู่มือสั่ง
tech_fix = next((m for m in judged if m["ชนิด"] == KIND_MARKET and m.get("ตรงหัวข่าว") is True and m["สถานะ"] in STATUS_OK and m["ใหม่"] == NEW_OK
                 and m.get("ถึงใคร") in REACH_OK and m.get("เป็นสถิติการซื้อขาย") is not True and (m["ขนาด %"] or 0) > LINE), None) \\
    if ptype == DAILY_PRICE and not MARKET and TECH.search(values["title"]) and not WHOLE_MARKET.search(values["title"]) else None
if tech_fix:
    ptype, type_quote = "บริษัทเทคระดับโลก", tech_fix["ยกคำ"]
'''),
 ('elif ptype in POLICY_DROP and not (ptype == DAILY_PRICE and gold):\n    dropped_by = ptype\n', '''elif ptype in POLICY_DROP and ptype != DAILY_PRICE:
    dropped_by = ptype
day_moves = [m for m in counted if m["ชนิด"] == KIND_MARKET]
if ptype == DAILY_PRICE and not day_moves:
    dropped_by = DAILY_PRICE
extra = {}  # รุ่น 2.10: ชนิดที่เก็บชื่อใหม่ → คำยก
if not dropped_by and day_moves:
    extra[KIND_DAY] = day_moves[0]["ยกคำ"]
if not dropped_by and user_hit:
    extra[KIND_USER] = user_quote
kept_by = kept_by or next(iter(extra), "")
'''),
 ('''    nv[k] = {"มี": legacy == k, "ยกคำ": type_quote if legacy == k else "", MAIN: legacy == k and bool(kept_by)}
''', '''    nv[k] = {"มี": True, "ยกคำ": extra[k], MAIN: True} if k in extra else \\
        {"มี": legacy == k, "ยกคำ": type_quote if legacy == k else "", MAIN: legacy == k and bool(kept_by) and not keep_miss}
'''),
 ('"ทองคำ": gold, "ผล":', '"ทองคำ": gold, "เหตุกับผู้ใช้": {**user, "ยกคำ": user_quote}, "โปรแกรมตัดสินเอง": MARKET["เหตุ"] if MARKET else "แก้ชนิดเป็นบริษัทเทคระดับโลก (AI ตอบราคาตลาดรายวัน)" if tech_fix else "", "ผล":'),
 ('if dropped_by:\n    why.append(f"นโยบายบรรณาธิการไม่ทำข่าวชนิด {dropped_by}")', '''if dropped_by:
    why.append(f"นโยบายบรรณาธิการไม่ทำข่าวชนิด {dropped_by}" + (f" · {MARKET['เหตุ']}" if MARKET else "")
               + ("" if MARKET or dropped_by != DAILY_PRICE or not judged else " · " + " · ".join(sorted({m["ไม่นับเพราะ"] for m in judged if m["ไม่นับเพราะ"]}))))'''),
 ('elif trend:\n    card = "คิวรอ"', 'elif trend and dropped_by != DAILY_PRICE:  # ตัวเลขตลาดที่ไม่ถึงเส้น ทิ้งแม้ติดกระแส (คุณTop 13 ธ.ค.)\n    card = "คิวรอ"'),
 ('write("_form_result.json", {"port": port, "files": files, "values": values, "note": f"บก.ตัดสิน: {card} · {reason}"[:500]})',
  '''done = {"port": port, "files": files, "values": values, "note": f"บก.ตัดสิน: {card} · {reason}"[:500]}
write(*(("_form_before.json", {"result": done}) if stage == "before" else ("_form_result.json", done)))  # before = โปรแกรมจบงานเอง ไม่เรียก AI'''),
])
save(out / "ด่านประตู.rules.py", t)
# ---------------- 4.1ข แบบฟอร์ม ----------------
s = json.loads(rd(src / "ด่านประตู.schema.json")); rec = s["properties"]["record"]; mv = rec["properties"]["การขยับ"]["items"]
enum = lambda v: {"type": "string", "enum": v}
mv["properties"]["ช่วงเวลา"] = enum(SPAN); mv["required"].append("ช่วงเวลา")
rec["properties"]["เหตุกับผู้ใช้"] = {"type": "object", "additionalProperties": False, "required": ["เกิดอะไร", "ผู้ใช้คือใคร", "ท่อน"],
    "properties": {"เกิดอะไร": enum(WHAT), "ผู้ใช้คือใคร": enum(WHO), "ท่อน": {"type": "integer"}}}
rec["required"].append("เหตุกับผู้ใช้")
save(out / "ด่านประตู.schema.json", json.dumps(s, ensure_ascii=False, indent=2) + "\n")
# ---------------- 4.1ข คู่มือ ----------------
m = sub(rd(src / "AGENTS.md"), [
 ('- `เป็นสถิติการซื้อขาย` (true/false):', f'''- `ช่วงเวลา`: ตัวเลขที่ขยับนี้เป็นของช่วงไหน เลือกหนึ่ง
  - `{SPAN[0]}` เมื่อเทียบกับวันก่อนหรือภายใน 24 ชั่วโมง · ดูช่วงที่ใช้เทียบ ไม่ใช่เวลาที่รายงาน (ข่าวเช้านี้อาจบอกตัวเลขตั้งแต่ต้นปี)
  - `{SPAN[1]}` เช่น สัปดาห์นี้ เดือนนี้ ตั้งแต่ต้นปี เทียบปีก่อน
  - `{SPAN[2]}` รวมราคา ค่าธรรมเนียม หรือมาตรการที่ไม่ใช่การขึ้นลงตามวัน
- `เป็นสถิติการซื้อขาย` (true/false):'''),
 ('\n## ตัวอย่าง (ข่าวสมมุติ ใช้ดูวิธีตอบ)\n', f'''
## เหตุที่เกิดกับผู้ใช้ (`เหตุกับผู้ใช้`) · ตอบทุกข่าว
ดูเฉพาะ **เรื่องหลักของข่าว** ว่ามีเหตุเกิดกับสิ่งที่คนใช้อยู่ไหม ตอบ 3 ช่อง
- `เกิดอะไร` เลือกหนึ่ง · ต้อง **เกิดขึ้นแล้ว** ตามที่ข่าวเขียน
  - `{WHAT[0]}` รวมหยุดบางส่วน ชั่วคราว กลับมาใช้ได้แล้ว หรือเจ้าของปิดเองเพื่อความปลอดภัย เช่น เว็บจองล่ม แอปโอนเงินใช้ไม่ได้
  - `{WHAT[1]}` เช่น ชื่อ เบอร์โทร เลขหนังสือเดินทาง หรือเงินในบัญชีของลูกค้า · รวมการยืนยันว่าคนนอกเข้าถึงข้อมูลโดยไม่ได้รับอนุญาต
  - `{WHAT[2]}` เช่น พบคนใช้ช่องโหว่เจาะเข้าโปรแกรมแล้ว
  - `{WHAT[3]}` แค่เตือนว่าอาจเกิด กำลังตรวจว่าเกิดหรือไม่ แผนป้องกัน หรือเหตุเก่าที่ข่าวเล่าประกอบ
  - เข้าหลายข้อ เลือกข้อที่หัวข่าวพูดถึง
- `ผู้ใช้คือใคร` คนที่ใช้สิ่งที่เกิดเหตุ เลือกหนึ่ง
  - `{WHO[0]}` บริการในไทย แอปหรือโปรแกรมที่ใช้กันหลายประเทศ หรือบริการสำหรับผู้เดินทาง เช่น สายการบิน สนามบิน โรงแรม รถไฟ · ไม่นับร้านค้าท้องถิ่นเพียงเพราะนักท่องเที่ยวอาจใช้ได้
  - `{WHO[1]}` เช่น ห้าง ร้านส่งอาหาร โรงเรียน หรือระบบของรัฐ ที่ให้บริการแค่คนในประเทศนั้น
  - `{WHO[2]}` ระบบที่ใช้เฉพาะภายในบริษัท โรงงาน หรือหน่วยงานนั้น · ไม่รวมโปรแกรมที่ธุรกิจในไทยซื้อหรือนำมาใช้เองได้
  - `เกิดอะไร` เป็น `{WHAT[3]}` ให้ตอบ `{WHO[2]}`
- `ท่อน` เลขท่อนที่บอกว่าเกิดเหตุนั้นแล้ว · `เกิดอะไร` เป็น `{WHAT[3]}` ให้ตอบ `0`

## ตัวอย่าง (ข่าวสมมุติ ใช้ดูวิธีตอบ)
'''),
 ('\n**ตัวอย่างเป็นคู่ (ข่าวสมมุติ', f'''
**ข่าว ก ถึง ฌ ข้างบน · ช่วงเวลาของการขยับ:** ข (1) ดัชนีปิดบวก = {SPAN[0]} · ข (2) กรอบที่คาดสัปดาห์หน้า = {SPAN[1]} · ค = {SPAN[1]} (ตัวเลขรายเดือน) · ง (1) = {SPAN[0]} · ช (1) เงินเฟ้อเดือนที่แล้ว และ (2) ทั้งปีหน้า = {SPAN[1]} · ซ (2) = {SPAN[0]} · ฌ = {SPAN[0]} · รายการที่เหลือ = {SPAN[2]}
**ข่าว ก ถึง ฌ ข้างบน · เหตุกับผู้ใช้:** ทุกข่าว เกิดอะไร {WHAT[3]} · ผู้ใช้คือใคร {WHO[2]} · ท่อน 0

**ตัวอย่างเป็นคู่ (ข่าวสมมุติ'''),
 ('\nชนิดที่เหลือ (ข่าวเดี่ยว)\n', f'''
คู่ 9 · ผู้ใช้หลายประเทศ กับ ประเทศเดียว
- ถ1 "เครือโรงแรม K ที่มีสาขา 60 ประเทศ ยอมรับว่าชื่อและเลขหนังสือเดินทางของผู้เข้าพัก 2 ล้านคนถูกขโมย" → เกิดอะไร {WHAT[1]} · ผู้ใช้คือใคร {WHO[0]}
- ถ2 "ร้านขายยา M ที่มีสาขาเฉพาะในประเทศ X ยอมรับว่าชื่อและเบอร์โทรของสมาชิก 2 ล้านคนถูกขโมย" → เกิดอะไร {WHAT[1]} · ผู้ใช้คือใคร {WHO[1]}

คู่ 10 · เกิดแล้ว กับ แค่เตือน
- ท1 "ผู้ผลิตโปรแกรมประชุมออนไลน์ N ออกตัวแก้ด่วน หลังพบผู้ไม่หวังดีเจาะเข้าเครื่องผู้ใช้ผ่านช่องโหว่แล้ว" → เกิดอะไร {WHAT[2]} · ผู้ใช้คือใคร {WHO[0]}
- ท2 "ผู้เชี่ยวชาญเตือนโปรแกรมประชุมออนไลน์ N มีช่องโหว่ที่อาจถูกใช้เจาะเครื่องผู้ใช้ ยังไม่พบการโจมตี" → เกิดอะไร {WHAT[3]} · ผู้ใช้คือใคร {WHO[2]} · ท่อน 0

คู่ 11 · บริการลูกค้าหยุด กับ ระบบภายในหยุด
- ธ1 "รถไฟระหว่างประเทศ R หยุดขายตั๋วทางเว็บตั้งแต่เช้า หลังระบบขัดข้อง" → เกิดอะไร {WHAT[0]} · ผู้ใช้คือใคร {WHO[0]}
- ธ2 "โรงงานเหล็ก S หยุดสายการผลิตหนึ่งวัน หลังระบบบัญชีภายในขัดข้อง" → เกิดอะไร {WHAT[0]} · ผู้ใช้คือใคร {WHO[2]}

ชนิดที่เหลือ (ข่าวเดี่ยว)
'''),
])
save(out / "AGENTS.md", m)
# ---------------- เฝ้า 2 ----------------
a = W2 / "ใหม่" / "2.0ก คิดผู้อ่าน"; b = W2 / "ใหม่" / "2.0ข ด่านขนาด"
for d in (a, b): shutil.copytree(d, H / "เฝ้า2" / d.name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
save(H / "เฝ้า2" / a.name / "คิดผู้อ่าน.rules.py", sub(rd(a / "คิดผู้อ่าน.rules.py"), [
 ('"ราคาหุ้นหรือมูลค่าหน่วยกองทุนที่ถือ")}', f'''"ราคาหุ้นหรือมูลค่าหน่วยกองทุนที่ถือ"),
               # 14 ธ.ค. 2569: ชื่อใหม่ของ 4.1ข รุ่น 2.10 · ใส่พร้อมกันทั้งสองโรงงาน
               "{DAY}": ("นักลงทุนไทยที่ถือสินทรัพย์นี้หรือกองทุนที่ลงทุนในสินทรัพย์นี้", "มูลค่าของสิ่งที่ถือ"),
               "{USER}": ("คนไทยที่ใช้บริการหรือโปรแกรมที่เกิดเหตุ", "เงิน ข้อมูลส่วนตัว หรือการจองที่ต้องจัดการใหม่")}}''')]))
save(H / "เฝ้า2" / b.name / "ด่านขนาด.rules.py", sub(rd(b / "ด่านขนาด.rules.py"), [
 ('''        if s < LINE:
            return f"ราคาตลาดขยับ {s:.2f}% น้อยกว่าเส้น {LINE:g}%"''', '''        if s <= LINE:  # ต้อง "เกิน" เส้น เท่ากับ 4.1ข รุ่น 2.10 (คุณTop 13 ธ.ค.)
            return f"ราคาตลาดขยับ {s:.2f}% ไม่เกินเส้น {LINE:g}%"''')]))
