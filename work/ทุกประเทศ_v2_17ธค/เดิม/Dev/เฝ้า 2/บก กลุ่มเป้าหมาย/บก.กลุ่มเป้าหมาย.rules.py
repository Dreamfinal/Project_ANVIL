"""กติกาของกล่อง "บก กลุ่มเป้าหมาย" (เฝ้า 2 ตั้งประเด็น · กรุ๊ป 1 · บก.ตั้งประเด็น v2 · AI คิดอย่างเดียว · ไม่ออกเน็ต)
ทำ 14 ธ.ค. 2569 (คุณBig): หัวหน้าเห็นว่ากล่องนี้อ่านไฟล์ตัวอย่างไม่ครบ → เปลี่ยนเป็นโหมดซิ่ง ANVIL แนบตัวอย่างทุกไฟล์ในคำสั่งเอง
ลอกแบบจาก "2.1 บก.กลุ่มผู้อ่าน" (กรุ๊ป 2 ของหัวหน้า) แต่ชิ้นงานออกเหมือนกล่องเดิมทุกอย่าง กล่องถัดไปไม่ต้องแก้

ANVIL รัน `python บก.กลุ่มเป้าหมาย.rules.py before|after <โฟลเดอร์งาน>`
before: หาไฟล์ข่าว .md 1 ไฟล์ (ชื่ออะไรก็ได้ เช่น ryt9-12861371.md · cna-58ba1c4259.md) แนบให้ AI อ่าน
after:  ตรวจคำตอบ แล้วทำชิ้นงานแบบกล่องเดิม
    ส่ง:    <ชื่อไฟล์ข่าวตัดนามสกุล>-<เลขเรื่อง>-<รหัสมุม>/<ไฟล์ข่าว>  คัดลอกตรงต้นฉบับทุกไบต์ (from)
            <ชื่อไฟล์ข่าวตัดนามสกุล>-<เลขเรื่อง>-<รหัสมุม>/ข้อเสนอผู้อ่าน.md  ใบเดียวต่อโฟลเดอร์ (กติกาเขียนจากคำตอบ)
            หนึ่งโฟลเดอร์ = หนึ่งงานของ บก ตั้งประเด็น (ANVIL ส่งชื่อโฟลเดอร์ไปใน _data-*.json)
    พักงาน: <ชื่อไฟล์ข่าวตัดนามสกุล>-0-00/ ไฟล์ข่าว + ข้อเสนอผู้อ่าน.md สามบรรทัด (ทั้งไฟล์ไม่มีเรื่องที่ทำใบได้)
แทนตัวตรวจหลังงานเดิม check_news_attachment.py (ใช้คู่กับโหมดซิ่งไม่ได้): สำเนาข่าวตรงทุกไบต์เพราะใช้ from
คำตอบผิดกติกา = ให้ AI ตอบใหม่ (retry) พร้อมบอกว่าผิดอะไร · ขาเข้าผิด = หยุดก่อนเรียก AI (retry False)
"""
import json
import re
import sys
from pathlib import Path

SEND, HOLD = "ส่ง", "พักงาน"
CARD_FILE = "ข้อเสนอผู้อ่าน.md"
ANGLES = {
    "00": "ยังระบุมุมไม่ได้",
    "01": "นักเทรด Forex / CFD ระยะสั้น",
    "02": "นักลงทุนหุ้นระยะยาว",
    "03": "ผู้ลงทุนในกองทุนและ ETF",
    "04": "นักลงทุนคริปโท",
    "05": "ผู้ออมเงินและผู้ฝากเงิน",
    "06": "ผู้กู้และผู้ผ่อน (บ้าน รถ บัตร)",
    "07": "ผู้บริโภคทั่วไป (ค่าครองชีพ)",
    "08": "เจ้าของธุรกิจและ SME",
    "09": "ผู้นำเข้า–ส่งออก",
    "10": "ลูกจ้างและคนทำงาน",
    "11": "ผู้ถือทองคำรูปพรรณ/ทองแท่ง (ซื้อขายร้านทอง)",
    "12": "ผู้วางแผนเกษียณ",
    "13": "ผู้โอนเงินและใช้เงินต่างประเทศ (เรียน ท่องเที่ยว ทำงานต่างแดน)",
    "14": "เกษตรกรและผู้ค้าสินค้าเกษตร",
    "15": "นักลงทุนหุ้นต่างประเทศ (ทุกตลาดนอกไทย เช่น สหรัฐฯ จีน ญี่ปุ่น เกาหลีใต้ อินโดนีเซีย)",
    "16": "นักเทรดหุ้นระยะสั้น / เดย์เทรด",
    "17": "นักลงทุนเน้นปันผล",
    "18": "นักลงทุนพันธบัตรและหุ้นกู้",
    "19": "นักเทรดทองคำ น้ำมัน และสินค้าโภคภัณฑ์",
    "20": "ผู้ถือหุ้นของบริษัทในข่าว",
    "21": "ผู้สนใจหุ้น IPO และหุ้นเข้าใหม่",
    "22": "ผู้ถือสเตเบิลคอยน์และผู้ใช้ DeFi",
    "23": "ผู้เริ่มต้นลงทุน (มือใหม่)",
    "24": "ผู้ซื้อบ้านและผู้ลงทุนอสังหาริมทรัพย์",
    "25": "ผู้ใช้รถและผู้ซื้อรถ (น้ำมัน / EV)",
    "26": "ผู้ประกอบการขนส่งและโลจิสติกส์",
    "27": "ผู้ประกอบการท่องเที่ยวและบริการ",
    "28": "โรงงานและผู้ผลิต",
    "29": "ผู้ค้าปลีกและร้านค้าออนไลน์",
    "30": "คนทำงานและธุรกิจสายเทคโนโลยี / AI",
    "31": "ผู้เสียภาษีและผู้รับสวัสดิการรัฐ",
    "32": "ผู้ถือและผู้ซื้อประกัน",
    "33": "ผู้ติดตามภาพใหญ่เศรษฐกิจและนโยบาย",
}

stage, job = sys.argv[1], Path(sys.argv[2])
info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
caps = info.get("capabilities") or {}
OUT = "_form_before.json" if stage == "before" else "_form_result.json"


def write(name: str, doc: dict) -> None:
    (job / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def stop(why: str) -> None:
    """ขาเข้าผิด: ทำซ้ำก็ไม่ดีขึ้น"""
    write(OUT, {"error": why, "retry": False})
    sys.exit(0)


def again(problems: list) -> None:
    """คำตอบผิดกติกา: ให้ AI ตอบใหม่พร้อมเหตุผล"""
    write(OUT, {"error": " · ".join(problems), "retry": True})
    sys.exit(0)


if not (caps.get("form_result_folders") and caps.get("form_result_from")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 ส่งชิ้นงานเป็นโฟลเดอร์ไม่ได้ · อัปเดต ANVIL ของเครื่องนี้ก่อน "
         "หรือรันกล่องนี้บนเครื่องที่อัปเดตแล้ว")

inputs = [p for p in info["inputs"] if not p.endswith(".values.json")]


def folder_note(p: str) -> bool:
    """บันทึกโฟลเดอร์ที่ ANVIL เขียนเอง ({"folder": ...} อย่างเดียว) ไม่ใช่ไฟล์ของข่าว"""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", Path(p).name):
        return False
    try:
        d = json.loads((job / p).read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


inputs = [p for p in inputs if not folder_note(p)]
# ขาเข้า 2 แบบ (14 ธ.ค. 2569 คุณBig ทาง ข · หัวหน้าเปลี่ยนเกตรับเป็น "รับ · ข่าวคัดแล้ว v2"):
#   แบบเดิม: ไฟล์ข่าว .md 1 ไฟล์ ชื่อ <เว็บ>-<เลขข่าว>.md
#   แบบ v2 (ชุดเดียวกับที่ 2.0ก รับ): _คัดข่าว-<รหัส>.json + ข่าวต้นทาง-<รหัส>.md + ใบคะแนนข่าว-<รหัส>.md
#     ข่าวคือ ข่าวต้นทาง-<รหัส>.md เท่านั้น · ใบคะแนนกับ _คัดข่าว ไม่แนบให้ AI และไม่ส่งต่อ (ชิ้นงานออกเหมือนเดิม)
#     สำเนาข่าวในชิ้นงานใช้ชื่อไฟล์ข่าวเดิมจากช่อง "ไฟล์เดิม" ของ _คัดข่าว (4.1ข เขียน เช่น ryt9-12861426.md)
#     เพราะ บก ตั้งประเด็น (N4) และเฝ้า 3 (นักเจาะ 2.1 บก.คัดหลักฐาน) หาข่าวดิบจากชื่อเว็บหน้าชื่อไฟล์
#     ชิ้นงานจึงออกชื่อเดียวกับแบบเดิมทุกตัว (CC รอบ 1 FAIL: ชื่อ news-<รหัส> ทำให้ 2.1 เฝ้า 3 พักงาน)
PICK = re.compile(r"_คัดข่าว-([0-9a-f]{10})\.json")
picks = [p for p in inputs if PICK.fullmatch(Path(p).name)]
if picks:
    if len(picks) != 1:
        stop(f"ขาเข้าแบบ v2 ต้องมี _คัดข่าว-<รหัสข่าว>.json 1 ไฟล์ (ได้ {len(picks)}) · กล่องนี้รับข่าวทีละชิ้น")
    code = PICK.fullmatch(Path(picks[0]).name).group(1)
    news = [p for p in inputs if Path(p).name == f"ข่าวต้นทาง-{code}.md"]
    if len(news) != 1:
        stop(f"ขาเข้าแบบ v2 ต้องมีไฟล์ข่าว ข่าวต้นทาง-{code}.md 1 ไฟล์ (ได้ {len(news)}: "
             f"{', '.join(Path(p).name for p in inputs[:8])})")
    NEWS = news[0]
    try:
        judged = json.loads((job / picks[0]).read_text(encoding="utf-8-sig"))
    except ValueError:
        stop(f"{Path(picks[0]).name} ไม่ใช่ JSON ที่ถูกต้อง")
    orig = judged.get("ไฟล์เดิม") if isinstance(judged, dict) else None
    if not isinstance(orig, str) or not re.fullmatch(r"[A-Za-z0-9]+-[0-9A-Za-z]+\.md", orig):
        stop(f"{Path(picks[0]).name} ช่อง ไฟล์เดิม ต้องเป็นชื่อไฟล์ข่าวแบบ <เว็บ>-<เลขข่าว>.md เช่น ryt9-12861426.md "
             f"(ได้ {orig!r}) · ใช้ตั้งชื่อสำเนาข่าวให้ บก ตั้งประเด็น และเฝ้า 3")
    NEWS_NAME = orig
    extra = [Path(p).name for p in inputs if p.lower().endswith(".md") and p != NEWS
             and not Path(p).name.startswith("ใบคะแนนข่าว-")]
    if extra:
        print(f"ขาเข้าแบบ v2 มีไฟล์ .md อื่นที่ไม่ใช้: {', '.join(extra[:8])}")
else:
    news = [p for p in inputs if p.lower().endswith(".md")]
    if len(news) != 1:
        stop(f"ขาเข้าต้องมีไฟล์ข่าว .md 1 ไฟล์ (ได้ {len(news)}: {', '.join(Path(p).name for p in inputs[:8])}) "
             "· กล่องนี้รับข่าวทีละชิ้นจากเฝ้า 1")
    NEWS = news[0]
    NEWS_NAME = Path(NEWS).name
STEM = Path(NEWS_NAME).stem
if not re.fullmatch(r"[A-Za-z0-9]+-[0-9A-Za-z]+", STEM):  # รูปเดียวกับที่ บก ตั้งประเด็น รับ (N4)
    stop(f"ชื่อไฟล์ข่าว {NEWS_NAME} ต้องเป็นแบบ <เว็บ>-<เลขข่าว>.md เช่น ryt9-12861426.md เพราะใช้เป็นชื่อโฟลเดอร์ของใบ "
         "และ บก ตั้งประเด็น ใช้ตั้งชื่อใบงาน")
others = [Path(p).name for p in inputs if p != NEWS]
raw_text = (job / NEWS).read_text(encoding="utf-8-sig", errors="replace")

if stage == "before":
    print(f"ข่าว {NEWS_NAME} · ขาเข้าอื่น {len(others)} ไฟล์")
    write("_form_before.json", {
        "attach": [NEWS],
        "prompt": f"ไฟล์ข่าวของชิ้นนี้: {Path(NEWS).name}\n"
                  f"กติกาของกล่องจะตั้งชื่อโฟลเดอร์ของแต่ละใบเป็น {STEM}-<เลขเรื่อง>-<รหัสมุม> และคัดลอกไฟล์ข่าวให้เอง"})
    sys.exit(0)

# ---------------- after ----------------
answer = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, r = answer["port"], answer["record"]
one = lambda v: " ".join(str(v).split()) if isinstance(v, str) else ""  # noqa: E731
stories = r.get("เรื่องที่พบ") or []
cards = r.get("ใบ") or []
problems = []

# --- เรื่องที่พบ: เลขเรื่องเรียง 1, 2, 3… ไม่ซ้ำ
nums = [s.get("เลขเรื่อง") for s in stories]
if sorted(nums) != list(range(1, len(nums) + 1)):
    problems.append(f"เรื่องที่พบ ต้องมีเลขเรื่อง 1, 2, 3… เรียงตามลำดับในเนื้อข่าว ไม่ซ้ำและไม่ข้าม (ได้ {nums})")
story = {s.get("เลขเรื่อง"): s for s in stories}
for s in stories:
    if len(one(s.get("เรื่อง"))) < 3:
        problems.append(f"เรื่องที่พบ เรื่อง {s.get('เลขเรื่อง')} ต้องบอกว่าเป็นเรื่องอะไร")
    if not s.get("ทำใบ") and len(one(s.get("เหตุที่ไม่ทำใบ"))) < 2:
        problems.append(f"เรื่องที่พบ เรื่อง {s.get('เลขเรื่อง')} ไม่ทำใบ ต้องบอกเหตุที่ไม่ทำใบ")

# --- ใบ: เรื่องต้องมีอยู่และทำใบ · เรื่องที่ทำใบต้องมีใบ · ไม่ซ้ำ · 00 อยู่ใบเดียวในเรื่อง
by_story = {}
for c in cards:
    by_story.setdefault(c.get("เลขเรื่อง"), []).append(c)
for n, cs in by_story.items():
    if n not in story:
        problems.append(f"มีใบของเรื่อง {n} แต่ไม่มีเรื่อง {n} ใน เรื่องที่พบ")
    elif not story[n].get("ทำใบ"):
        problems.append(f"เรื่อง {n} ระบุว่าไม่ทำใบ แต่มีใบของเรื่องนี้ · แก้ ทำใบ เป็น true หรือตัดใบออก")
    codes = [c.get("รหัสมุม") for c in cs]
    dup = sorted({x for x in codes if codes.count(x) > 1})
    if dup:
        problems.append(f"เรื่อง {n} มีมุม {', '.join(dup)} ซ้ำ · หนึ่งมุมต่อเรื่องได้ใบเดียว ให้รวมใบตามกติการวมใบ")
    if "00" in codes and len(codes) > 1:
        problems.append(f"เรื่อง {n} มีใบรหัส 00 คู่กับมุมอื่น · ห้ามใช้ 00 ร่วมกับมุมอื่นในเรื่องเดียวกัน")
for n, s in story.items():
    if s.get("ทำใบ") and n not in by_story:
        problems.append(f"เรื่อง {n} ({one(s.get('เรื่อง'))[:60]}) ระบุว่าทำใบ แต่ไม่มีใบของเรื่องนี้ · ทำใบ หรือแก้ ทำใบ เป็น false พร้อมเหตุผล")

# --- เนื้อในใบ
FIRST_Q = lambda t: one(t).split("?", 1)[0].strip()  # noqa: E731  คำถามแรก = ข้อความถึง ? ตัวแรก
for c in cards:
    tag = f"ใบ {c.get('เลขเรื่อง')}-{c.get('รหัสมุม')}"
    zero = c.get("รหัสมุม") == "00"
    for k, n in (("หัวข้อ", 10), ("ต้นทางบอก", 20), ("ผู้อ่าน", 0 if zero else 10)):
        if len(one(c.get(k))) < n:
            problems.append(f"{tag} ช่อง {k} ว่างหรือสั้นเกินไป")
    if "\n" in (c.get("หัวข้อ") or "").strip():
        problems.append(f"{tag} หัวข้อต้องเป็นบรรทัดเดียว")
    ask = one(c.get("อยากรู้ต่อ"))
    if not zero and (not ask or not ask.rstrip("”\"' ").endswith("?")):
        problems.append(f"{tag} อยากรู้ต่อ ต้องเป็นคำถาม ปิดทุกคำถามด้วย ?")
    if not zero and len(one(c.get("ประโยคเฉพาะ"))) < 5:
        problems.append(f"{tag} ต้องมีประโยคเฉพาะที่ยกจากเนื้อข่าวตามเกณฑ์แยกใบข้อ 3 · ถ้าไม่มี ให้รวมใบกับมุมที่ซ้ำกัน")
    if not zero and len(one(c.get("ข้อความที่รองรับ"))) < 5:
        problems.append(f"{tag} ต้องมีข้อความในเนื้อข่าวที่รองรับตามเกณฑ์แยกใบข้อ 1")
for n, cs in by_story.items():
    live = [c for c in cs if c.get("รหัสมุม") != "00"]
    firsts = {}
    for c in live:
        firsts.setdefault(FIRST_Q(c.get("อยากรู้ต่อ")), []).append(c.get("รหัสมุม"))
    for q, codes in firsts.items():
        if q and len(codes) > 1:
            problems.append(f"เรื่อง {n} มุม {', '.join(codes)} มีคำถามแรกเหมือนกัน · ไม่ผ่านเกณฑ์แยกใบข้อ 2 ให้รวมใบ")
    sents = {}
    for c in live:
        sents.setdefault(one(c.get("ประโยคเฉพาะ")), []).append(c.get("รหัสมุม"))
    for t, codes in sents.items():
        if t and len(codes) > 1:
            problems.append(f"เรื่อง {n} มุม {', '.join(codes)} ใช้ประโยคเฉพาะเดียวกัน · ไม่ผ่านเกณฑ์แยกใบข้อ 3 ให้รวมใบ")

# --- พอร์ต: มีใบ = ส่ง · ไม่มีใบเลย = พักงาน
if cards and port != SEND:
    problems.append(f"มีใบ {len(cards)} ใบ ต้องตอบ port เป็น ส่ง · พักงานใช้เฉพาะไฟล์ที่ไม่มีเรื่องที่ทำใบได้เลย")
if not cards and port != HOLD:
    problems.append("ไม่มีใบเลย ต้องตอบ port เป็น พักงาน")
if not cards and any(s.get("ทำใบ") for s in stories):
    problems.append("พักงานได้เฉพาะเมื่อทุกเรื่องในเรื่องที่พบ ทำใบ เป็น false")

if problems:
    again(problems)

quote = lambda v: v.strip() if isinstance(v, str) and v.strip() else '""'  # noqa: E731  ช่องว่าง = "" ตามรูปแบบเดิม
skipped = [s for s in stories if not s.get("ทำใบ")]
overall = (r.get("ข้อจำกัดภาพรวม") or "").strip()
if skipped and cards:
    note = "เรื่องในไฟล์ที่ไม่ทำใบ: " + " · ".join(f"{one(s['เรื่อง'])} ({one(s['เหตุที่ไม่ทำใบ'])})" for s in skipped)
    overall = f"{overall} {note}".strip() if overall not in ("", '""') else note
files = []
if port == HOLD:
    folder = f"{STEM}-0-00"
    text = (f"## พักงาน: {NEWS_NAME}\n"
            "**เรื่องที่พบ:** " + " · ".join(one(s.get("เรื่อง")) for s in stories) + "\n"
            "**เหตุที่ไม่ทำใบ:** " + " · ".join(f"เรื่อง {s['เลขเรื่อง']} {one(s['เรื่อง'])}: {one(s['เหตุที่ไม่ทำใบ'])}"
                                              for s in stories) + "\n")
    files = [{"name": f"{folder}/{NEWS_NAME}", "from": NEWS}, {"name": f"{folder}/{CARD_FILE}", "text": text}]
else:
    for _, c in sorted(enumerate(cards), key=lambda ic: (ic[1]["เลขเรื่อง"], ic[0])):
        n, cc = c["เลขเรื่อง"], c["รหัสมุม"]
        folder = f"{STEM}-{n}-{cc}"
        head = re.sub(r"^#*\s*(ใบ\s*\d+-\d\d\s*:\s*)?", "", one(c["หัวข้อ"]))
        text = "\n\n".join([
            f"## ใบ {n}-{cc}: {head}",
            f"**มุม:** {cc} {ANGLES[cc]}",
            f"**ต้นทางบอก:** {quote(c.get('ต้นทางบอก'))}",
            f"**ผู้อ่าน:** {quote(c.get('ผู้อ่าน'))}",
            f"**อยากรู้ต่อ:** {quote(one(c.get('อยากรู้ต่อ')))}",  # บรรทัดเดียว: บก ตั้งประเด็น นับคำถามจากบรรทัดนี้ (N2)
            f"**ข้อจำกัด:** {quote(c.get('ข้อจำกัด'))}",
            f"**ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว:** {quote(r.get('ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว'))}",
            f"**ข้อจำกัดภาพรวม:** {quote(overall)}",
        ]) + "\n"
        files += [{"name": f"{folder}/{NEWS_NAME}", "from": NEWS}, {"name": f"{folder}/{CARD_FILE}", "text": text}]

print(f"ข่าว {NEWS_NAME}: {len(stories)} เรื่อง · {len(cards)} ใบ · พอร์ต {port}")
write("_form_result.json", {"port": port, "files": files})
