"""ก้าว 4–5 ต่อจากฉบับก้าว 1–2 (โปรแกรมล้วน คำถามที่ถาม AI ไม่เปลี่ยน) → ใหม่45/
4: ตัวเลขเศรษฐกิจทิ้ง ยกเว้นสถิติสูงสุด/ต่ำสุด · เส้นราคาตามสถิติ · ไม่บอกที่มาทิ้ง แต่โปรแกรมช่วยหาคำบอกที่มาก่อน (คุณTop 19 ธ.ค. 2569)
5: สำเนาของข่าวที่รับไปทำแล้ว (หัวตรงทุกตัววันเดียวกัน หรือเนื้อเหมือนกัน) = ซ้ำ ก่อนเรียก AI · ฉบับก่อนถูกทิ้ง = ได้โอกาสใหม่"""
import ast, json, shutil, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; SRC = H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค/ใหม่"; NEW = H / "ใหม่45"; STOCK = H.parent / "เฝ้า1_ตรวจทีละกล่อง_19ธค/กติกาหุ้น"
shutil.rmtree(NEW, ignore_errors=True); shutil.copytree(SRC, NEW, ignore=shutil.ignore_patterns("1.5"))


def patch(rel, pairs):
    p = NEW / rel; s = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
    for a, b in pairs:
        assert s.count(a) == 1, (rel, s.count(a), a[:100]); s = s.replace(a, b)
    ast.parse(s); p.write_text(s, encoding="utf-8", newline="\n")


B = json.loads((STOCK / "รายชื่อหุ้นใหญ่.json").read_text(encoding="utf8")); ONLY = B["ชื่อย่อที่ใช้เฉพาะหัวข่าวไทย"]
names = list(dict.fromkeys(w for g in ("โลกและแบรนด์", "ไทย") for v in B[g].values() for w in v))
rows, line = [], "    "
for w in names:
    t = json.dumps(w, ensure_ascii=False) + ", "
    if len(line) + len(t) > 150: rows.append(line.rstrip()); line = "    "
    line += t
PRICE = '''# ---- เส้นราคาตามสถิติ (คุณTop 19 ธ.ค. 2569 "ใช้ตามสถิติ" · ราคาจริง 2 ปี 97 รายการ ขยับแรงผิดปกติราว 1 ใน 40 วัน · work/เฝ้า1_ตรวจทีละกล่อง_19ธค/) ----
PRICE_LINES = {"ดัชนี": 2.0, "ทอง": 3.0, "น้ำมัน": 5.0, "คริปโต": 5.0, "หุ้นใหญ่": 5.0, "หุ้นอื่น": 8.0, "อื่น": 2.0}  # ต้องขยับ "เกิน" เส้น
ONLY_TH = ''' + json.dumps(ONLY, ensure_ascii=False) + '''  # ชื่อย่อหุ้นไทยที่เป็นคำอังกฤษ ใช้เฉพาะหัวข่าวภาษาไทย
BIG_STOCKS = [  # หุ้นใหญ่ ใช้เส้น 5% (ที่เหลือ 8%) · อันดับมูลค่า 19 ธ.ค. 2569: โลก 300 + ไทย 30 + แบรนด์ดัง · แก้ที่ กติกาหุ้น/รายชื่อหุ้นใหญ่
''' + "\n".join(rows + [line.rstrip()]) + '''
]
'''
src = (STOCK / "เส้นราคา.py").read_text(encoding="utf-8"); body = src[src.index("CRYPTO = re"):src.index("LINES = {")]; subj = src[src.index("def subject"):].replace("TH.search(head)", "THAI.search(head)")
import re as _re
for _n in ("CRYPTO", "OIL", "GOLD", "INDEX", "STOCK", "MONEY", "WHY"):  # ชื่อพวกนี้กติกาเดิมใช้กับเรื่องอื่นอยู่ (MONEY INDEX)
    body, subj = (_re.sub(rf"\b{_n}\b", f"ABOUT_{_n}", x) for x in (body, subj))
SUBJECT = '''THAI = re.compile(r"[\\u0e00-\\u0e7f]")


def _name(w: str) -> str:
    return rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])" if not THAI.search(w) else re.escape(w)


BIG = {t: re.compile("|".join(_name(w) for w in sorted(BIG_STOCKS, key=len, reverse=True) if t or w not in ONLY_TH)) for t in (True, False)}
''' + body + "\n\n" + subj.replace('"""ดู', '"""หัวข่าวราคาพูดถึงอะไร (กุญแจของ PRICE_LINES) · ดู') + '''

PRICE_VERB = r"rise|rises|rose|jump|jumps|fall|falls|fell|drop|drops|slide|slides|surge|surges|tumble|tumbles|gain|gains|sink|sinks|rally|rallies|soar|soars|slump|slumps|climb|climbs|dip|dips|plunge|plunges|rebound|rebounds|hits? (?:fresh|new|record|52)"
EVENT_HEAD = re.compile(r"\\b(?:posts?|reports?|beats?|misses|announces?|confirms?|launch(?:es)?|acquires?|to acquire|agrees|cuts? jobs|lays? off|files?|sues?|fined|pays?)\\b|รายได้|กำไร|ขาดทุน|งบ ?Q|เผยงบ|ประกาศ|ปลดพนักงาน|ซื้อกิจการ", re.I)
PRICE_HEAD = re.compile(rf"\\b(?:stocks?|shares?)\\b.*\\b(?:{PRICE_VERB})\\b|\\b(?:{PRICE_VERB})\\b.*\\b(?:stocks?|shares?)\\b|หุ้น.{{0,40}}(?:ร่วง|พุ่ง|บวก|ลบ|ดิ่ง|ปิด|ทะยาน|วิ่ง)", re.I)
FLAT = re.compile(r"\\b(?:steady|flat|little changed|mixed|muted)\\b|ทรงตัว|แทบไม่เปลี่ยน|แกว่งแคบ", re.I)
WEEK = re.compile(r"\\b(?:this|last|the|for the|past|a) week\\b|\\bweekly\\b|\\b(?:five|5)[- ](?:day|session)s?\\b|สัปดาห์", re.I)
# สถิติสูงสุด/ต่ำสุดในรอบ 1 ปีขึ้นไป (คุณTop 19 ธ.ค. 2569 "สูงสุด / ต่ำสุด แบบนี้ควรทำอยู่นะ") · เรื่องที่แค่คาดไม่นับ เพราะการขยับต้องเกิดแล้ว
_TOP = r"(?:highest|lowest|most|least|fastest|slowest|biggest|largest|smallest|strongest|weakest|steepest|sharpest|worst|best|quickest|greatest)"
_SPAN = r"(?:(?:in|for|of)\\b.{0,30}?\\b(?:years?|decades?|generation|century|history)\\b|since\\b.{0,30}?(?:\\b(?:19|20)\\d\\d\\b|\\brecords? began\\b))"
RECORD = re.compile(rf"\\b(?:record[- ](?:high|low|pace|level|monthly|annual)s?|on record|all[- ]time (?:high|low)|{_TOP} ever)\\b|\\b(?:hits?|sets?|to|at|reach(?:es)?) (?:a |an? new )?record\\b"
                    rf"|\\b(?:[\\d/-]+|one|two|three|four|five|multi|more than [\\d-]+)[- ]?(?:and-a-half-)?(?:year|decade)[- ](?:high|low|peak|trough)s?\\b|\\b{_TOP}\\b.{{0,60}}?\\b{_SPAN}|ประวัติการณ์"
                    r"|(?:สูงสุด|ต่ำสุด|มากที่สุด|มากสุด|น้อยที่สุด|น้อยสุด|เร็วที่สุด|แรงที่สุด|แรงสุด).{0,25}(?:ในรอบ|นับตั้งแต่|ตั้งแต่).{0,25}(?:ปี|ทศวรรษ|25\\d\\d|20\\d\\d|19\\d\\d)", re.I)
SECOND = re.compile(r"\\b(?:second|third|fourth|fifth)[- ](?:highest|lowest|largest|biggest|most|worst|best)\\b.{0,60}|(?:สูง|ต่ำ)สุดเป็นอันดับ ?[2-9].{0,40}", re.I)  # อันดับสองขึ้นไปไม่ใช่สถิติ
# คำบอกที่มา: AI ตอบว่าไม่มี แต่ข่าวมีคนหรือหน่วยงานพูดชัด = โปรแกรมหาให้ (17 ข่าวใน 46 ชม. ถูกทิ้งเพราะช่องนี้ว่าง · ครึ่งหนึ่งมีที่มาจริง)
SAID = re.compile(r"\\b(?:said|says|told|according to|announced|data showed|figures showed|showed on|in a (?:statement|filing|report)|confirmed)\\b|กล่าวว่า|เปิดเผย|ระบุว่า|แถลง|ประกาศว่า|ตามข้อมูล|จากข้อมูล|รายงานว่า", re.I)
NAMELESS = re.compile(r"\\bsources?\\b|\\bpeople (?:familiar|with)\\b|\\breportedly\\b|แหล่งข่าว|มีรายงานว่า", re.I)
'''
# ลายนิ้วมือของข่าว: ต้องเหมือนกันทุกตัวอักษรใน News Value และเทียบเรื่องซ้ำ
PRINT = '''# ==== ลายข่าว: ต้องตรงกันทุกตัวอักษรในโต๊ะ News Value และโต๊ะเทียบเรื่องซ้ำ (เทสต์เช็ก) ====
PRINT_KEY, PRINT_N, PRINT_SAME = " :: ลาย: ", 32, 28  # เลขย่อ 32 ตัวต่อข่าว ตรงกัน ≥ 28 = เนื้อเหมือนกันราว 88% ขึ้นไป
SALT = [(2 * k + 1) * 0x9E3779B97F4A7C15 % (1 << 61) for k in range(1, PRINT_N + 1)]


def news_print(head: str, when: str, lines: list) -> str:
    """"<วันที่ข่าว>.<ลายหัวข่าว>.<ลายตัวเลข>.<ลายเนื้อ>" · ตัวเลขในหัวและ 3 บรรทัดแรกต่าง (ตาย 33 → 42) = คนละลายตัวเลข ไม่ใช่สำเนา"""
    h8 = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()[:8]  # noqa: E731
    m = re.search(r"\\d{4}-\\d{2}-\\d{2}", when)
    for fmt in ("%A %B %d, %Y",):
        if not m:
            try:
                m = re.search(r"\\S+", datetime.strptime(re.sub(r"\\s+\\d{1,2}:\\d{2}.*$", "", when).strip(), fmt).strftime("%Y-%m-%d"))
            except ValueError:
                m = None
    flat = re.sub(r"[\\W_]+", "", head.casefold())
    nums = sorted(set(re.findall(r"\\d[\\d,]*(?:\\.\\d+)?", " ".join([head, *lines[:3]]))))
    words = re.findall(r"[a-z0-9]+|[\\u0e00-\\u0e7f]+", " ".join(lines).casefold())
    text = "".join(words)
    thai = sum("\\u0e00" <= ch <= "\\u0e7f" for ch in text) * 2 > len(text)
    grams = {text[i:i + 25] for i in range(0, max(0, len(text) - 24), 3)} if thai else {" ".join(words[i:i + 6]) for i in range(len(words) - 5)}
    base = [int.from_bytes(hashlib.blake2b(g.encode("utf-8"), digest_size=7).digest(), "big") for g in grams]
    body = "".join(f"{min(b * s % ((1 << 61) - 1) for b in base) & 0xFFF:03x}" for s in SALT) if len(base) >= 30 else "-"
    return f"{m.group(0) if m else '-'}.{h8(flat)}.{h8(' '.join(nums))}.{body}"


def same_print(a: str, b: str) -> str:
    """"" = ไม่ใช่สำเนา · ไม่งั้นบอกเหตุ"""
    (da, ta, na, ba), (db, tb, nb, bb) = a.split("."), b.split(".")
    if ta == tb and da == db != "-":
        return "หัวข่าวเหมือนกันทุกตัวอักษรในวันเดียวกัน"
    if na == nb and "-" not in (ba, bb) and sum(ba[i:i + 3] == bb[i:i + 3] for i in range(0, 3 * PRINT_N, 3)) >= PRINT_SAME:
        return "เนื้อข่าวเหมือนกัน"
    return ""
# ==== จบลายข่าว ====
'''
patch("2.4/ด่านประตู.rules.py", [
    ('คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9', '''รุ่น 2.13 (19 ธ.ค. 2569 · work/เฝ้า1_แก้ก้าว3-6_19ธค/ · คำถามที่ถาม AI ไม่เปลี่ยน):
  · ข่าวรายงานตัวเลขเศรษฐกิจ ทิ้ง ยกเว้นตัวเลขเป็นสถิติสูงสุดหรือต่ำสุดในรอบ 1 ปีขึ้นไป · เส้นราคาแยกตามสิ่งที่หัวข่าวพูดถึง (PRICE_LINES) แทนเส้น 2% เส้นเดียว
  · ช่อง มีที่มา ว่าง โปรแกรมหาคำบอกที่มาในข่าวก่อน ไม่เจอจริงค่อยทิ้ง · สำเนาของข่าวที่รับไปทำแล้ว ออกทาง "ซ้ำ" ไม่เรียก AI (อ่านความจำของโต๊ะเทียบเรื่องซ้ำ)
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9'''),
    ('LINE = 2.0                     # ราคาตลาดที่ขึ้นลงทุกวันต้องขยับอย่างน้อยกี่ % (แล็บ 24.9: 1.5–5% ผลใกล้กัน · ต่ำกว่า 1.5 ของไกลหลุดเยอะ) · คุณTop เปลี่ยนได้\n', PRICE),
    ('CARDS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง"]\n', '''CARDS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง"]
PORT_DUP = "ซ้ำ"  # สำเนาของข่าวที่รับไปทำแล้ว (ไม่มีทางออกนี้ หรือไม่ติด Note ความจำ = ไม่เช็กที่นี่ โต๊ะเทียบเรื่องซ้ำจับเอง)
SENT_NOTES = ("ข่าวที่ส่งต่อแล้ว v2", *(f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)))
KEEP_SENT = 48  # ชั่วโมง (เท่ากับโต๊ะเทียบเรื่องซ้ำ)
'''),
    ('stage, job = sys.argv[1], Path(sys.argv[2])\n', SUBJECT + "\n" + PRINT + '\nstage, job = sys.argv[1], Path(sys.argv[2])\n'),
    # ตลาดรายวันที่โปรแกรมตัดสินเอง ใช้เส้นของแต่ละอย่าง
    ('    got = []  # (%, บรรทัด) ราคาปิดวันเดียวของสิ่งที่หัวข่าวพูดถึง\n', '    line = PRICE_LINES[{"ทองไทย": "ทอง", "น้ำมันดิบ": "น้ำมัน", "คริปโต": "คริปโต"}.get(way, "ดัชนี")]\n    got = []  # (%, บรรทัด) ราคาปิดวันเดียวของสิ่งที่หัวข่าวพูดถึง\n'),
    ('''        if pct > LINE:
            return {"ผ่าน": True, "เหตุ": f"{way}ขยับ {pct:.2f}% ในวันเดียว เกิน {LINE:g}%", "ทาง": way, "%": pct, "บรรทัด": ln}
        return no(way, f"{way}ขยับ {pct:.2f}% ไม่เกิน {LINE:g}%")
    big = lambda s: any(n(m.group(2)) > LINE or (m.group(1) in ("กว่า", "เกิน") and n(m.group(2)) >= LINE) for m in HEAD_PCT.finditer(s))  # noqa: E731''',
     '''        if pct > line:
            return {"ผ่าน": True, "เหตุ": f"{way}ขยับ {pct:.2f}% ในวันเดียว เกิน {line:g}%", "ทาง": way, "%": pct, "บรรทัด": ln}
        return no(way, f"{way}ขยับ {pct:.2f}% ไม่เกิน {line:g}%")
    big = lambda s: any(n(m.group(2)) > line or (m.group(1) in ("กว่า", "เกิน") and n(m.group(2)) >= line) for m in HEAD_PCT.finditer(s))  # noqa: E731'''),
    ('any(n(m.group(1)) > LINE for m in CLOSE.finditer(ln))', 'any(n(m.group(1)) > line for m in CLOSE.finditer(ln))'),
    ('MARKET = daily_market(', '''SUBJECT = subject(values["title"])  # หัวข่าวราคาพูดถึงอะไร → เส้นที่ต้องขยับเกิน
PRICE_LINE = PRICE_LINES[SUBJECT]
IS_STOCK = SUBJECT.startswith("หุ้น")


# ---- สำเนาของข่าวที่รับไปทำแล้ว (ก่อนเรียก AI) · ฉบับก่อนที่ถูกทิ้งไม่อยู่ในความจำ ฉบับใหม่จึงได้โอกาสเต็ม ----------------------------
def copy_of() -> tuple[str, str]:
    """(หัวข่าวเดิม, เหตุ) · ("", "") = ไม่ใช่สำเนา"""
    if PORT_DUP not in ports:
        return "", ""
    mine = news_print(values["title"], field("เวลา"), body_lines)
    for name in SENT_NOTES:
        n = (pj.get("notes") or {}).get(name)
        if not isinstance(n, dict) or not n.get("file"):
            continue
        for ln in (job / n["file"]).read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"^- (\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}) \\[([0-9a-f]{10})\\] (.*?) :: .*" + re.escape(PRINT_KEY) + r"(\\S+)$", ln)
            if m and m.group(2) != code and NOW - datetime.strptime(m.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=TH) <= timedelta(hours=KEEP_SENT):
                why = same_print(mine, m.group(4))
                if why:
                    return f"{m.group(2)} {m.group(3)}", why
    return "", ""


if stage == "before":
    was, why_dup = copy_of()
    if was:
        text = "\\n".join([f"# ใบเช็กซ้ำ — {code}", "", f"- หัวข่าว: {values['title']}", f"- ผล: **ซ้ำ** · {why_dup} กับข่าว {was} ที่ส่งต่อไปแล้ว (โปรแกรมตัดสิน ไม่ได้ถาม AI)", ""])
        write("_form_before.json", {"result": {"port": PORT_DUP, "values": values, "note": f"ซ้ำ: {why_dup} กับข่าว {was}"[:500],
                                               "files": [*({"name": f"{code}/{Path(p).name}", "from": p} for p in carry), {"name": f"{code}/ใบเช็กซ้ำ-{code}.md", "text": text}]}})
        print(f"ข่าว {code}: ซ้ำ · {why_dup} กับ {was}")
        sys.exit(0)

MARKET = daily_market('''),
    # การขยับ: เส้นราคาตามสิ่งที่พูดถึง · ตัวเลขเศรษฐกิจนับเฉพาะสถิติ
    ('def move_verdict(m: dict) -> str:\n', '''def is_record(m: dict) -> bool:
    """ตัวเลขเศรษฐกิจที่หัวข่าว ท่อนที่ AI ชี้ หรือสามบรรทัดแรก บอกว่าเป็นสถิติสูงสุด/ต่ำสุดในรอบ 1 ปีขึ้นไป"""
    return m["ชนิด"] == KIND_STAT and any(RECORD.search(SECOND.sub("", x)) for x in (values["title"], m["ยกคำ"], *body_lines[:3]))


def move_verdict(m: dict) -> str:
'''),
    ('''    if m.get("ขึ้นหรือลง") == SAME or (''', '''    if not is_record(m) and m.get("ขึ้นหรือลง") == SAME or not is_record(m) and ('''),
    ('''    if m["ชนิด"] in SIZED:
        what = "ราคาตลาด" if m["ชนิด"] == KIND_MARKET else "ตัวเลขเศรษฐกิจ"
        s = size(m)
        if s is None:
            return f"{what}ที่ไม่บอกว่าขยับกี่ %"
        if s < LINE or (m["ชนิด"] == KIND_MARKET and s == LINE):  # ราคาตลาดต้อง "เกิน" เส้น (คุณTop 13 ธ.ค.)
            return f"{what}ขยับ {s:.2f}% น้อยกว่าเส้น {LINE:g}%" if s < LINE else f"{what}ขยับ {s:.2f}% พอดีเส้น ยังไม่เกิน"
        if m["ชนิด"] == KIND_MARKET and m.get("ช่วงเวลา") != ONE_DAY:
            return f"{what}ขยับ {s:.2f}% แต่ไม่ใช่ของวันเดียว ({m.get('ช่วงเวลา')})"
    return ""
''', '''    if m["ชนิด"] == KIND_STAT:
        return "" if is_record(m) else "เป็นข่าวรายงานตัวเลขเศรษฐกิจ ที่ไม่ใช่สถิติสูงสุดหรือต่ำสุดในรอบ 1 ปีขึ้นไป"
    if m["ชนิด"] == KIND_MARKET:
        s = size(m)
        if s is None:
            return "ราคาตลาดที่ไม่บอกว่าขยับกี่ %"
        if SUBJECT == "ดัชนี" and FLAT.search(values["title"]):
            return "หัวข่าวบอกว่าตลาดทรงตัว ตัวเลขนี้เป็นของสินทรัพย์อื่นในข่าว"
        if s <= PRICE_LINE:
            return f"{SUBJECT}ขยับ {s:.2f}% ไม่เกินเส้น {PRICE_LINE:g}%"
        if m.get("ช่วงเวลา") != ONE_DAY and not (IS_STOCK and WEEK.search(m["ยกคำ"] + " " + values["title"])):
            return f"{SUBJECT}ขยับ {s:.2f}% แต่ไม่ใช่ของวันเดียว" + (" หรือสัปดาห์เดียว" if IS_STOCK else "") + f" ({m.get('ช่วงเวลา')})"
    return ""
'''),
    ('''and m.get("ถึงใคร") in REACH_OK and m.get("เป็นสถิติการซื้อขาย") is not True and (m["ขนาด %"] or 0) > LINE), None) \\''', '''and m.get("ถึงใคร") in REACH_OK and m.get("เป็นสถิติการซื้อขาย") is not True and not m["ไม่นับเพราะ"]), None) \\'''),
    ('''elif ptype in POLICY_DROP and ptype != DAILY_PRICE:
    dropped_by = ptype
''', '''elif ptype in POLICY_DROP and ptype != DAILY_PRICE:
    dropped_by = ptype
# รุ่น 2.13: หัวข่าวเทคระดับโลกที่รายงานแค่ราคาหุ้น ใช้เส้นราคาเดียวกับหุ้นอื่น (เหตุการณ์ของบริษัทมีข่าวของตัวเอง)
price_only = next((m for m in judged if m["ชนิด"] == KIND_MARKET and m.get("ตรงหัวข่าว") is True and m["ไม่นับเพราะ"]), None) if IS_STOCK and PRICE_HEAD.search(values["title"]) and not EVENT_HEAD.search(values["title"]) else None
if kept_by == "บริษัทเทคระดับโลก" and price_only and not counted:
    kept_by, dropped_by = "", DAILY_PRICE
'''),
    ('''source = nv["มีที่มา"]["มี"]
''', '''if impact and not nv["มีที่มา"]["มี"]:  # AI หาไม่เจอ: โปรแกรมหาคำบอกที่มาในข่าว (AI หา โปรแกรมซ่อม) · ไม่มีจริงค่อยทิ้ง
    found = next((p["text"] for p in PIECES[1:] if SAID.search(p["text"]) and not NAMELESS.search(p["text"])), "")
    nv["มีที่มา"] = {"มี": bool(found), "ยกคำ": found, **({"โปรแกรมหาเจอ": True} if found else {})}
source = nv["มีที่มา"]["มี"]
'''),
    ('"เส้นราคาตลาด %": LINE, ', '"เส้นราคาตลาด %": PRICE_LINE, "หัวข่าวราคาพูดถึง": SUBJECT, '),
])
patch("2.5/เทียบซ้ำ.rules.py", [
    ("PORT_NEW, PORT_DUP = ", PRINT + "\nPORT_NEW, PORT_DUP = "),
    ('''recent: dict = {}  # รหัส → (เวลา, ป้าย|None, ข้อความที่ AI อ่าน: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์) · เรียงเก่าไปใหม่ข้ามทุกแผ่น
for at_, code_, ln in sorted((r for s in sheets for r in s["rows"]), key=lambda r: r[0]):
    text, _, tag_s = SENT_LINE.match(ln).group(3).partition(" :: ป้าย: ")
''', '''recent: dict = {}  # รหัส → (เวลา, ป้าย|None, ข้อความที่ AI อ่าน: หัวข่าว :: เรื่องโดยย่อ :: เหตุการณ์) · เรียงเก่าไปใหม่ข้ามทุกแผ่น
prints: dict = {}  # รหัส → ลายข่าว (บรรทัดก่อน 19 ธ.ค. 2569 ไม่มี)
for at_, code_, ln in sorted((r for s in sheets for r in s["rows"]), key=lambda r: r[0]):
    text, _, mark = SENT_LINE.match(ln).group(3).partition(PRINT_KEY)
    if mark:
        prints[code_] = mark.strip()
    text, _, tag_s = text.partition(" :: ป้าย: ")
'''),
    ('''                             f" :: ป้าย: {tag_text(mine)}")
''', '''                             f" :: ป้าย: {tag_text(mine)}{PRINT_KEY}{my_print}")
'''),
    ('''    verdict = (f"ลิงก์เดียวกับข่าว {same} ({was}) ที่ผ่านเช็กไปแล้ว → ซ้ำ ไม่ไปต่อ (ไม่ได้ถาม AI)" if by_link else''', '''    verdict = (f"{by_link if isinstance(by_link, str) else 'ลิงก์เดียวกัน'}กับข่าว {same} ({was}) ที่ผ่านเช็กไปแล้ว → ซ้ำ ไม่ไปต่อ (ไม่ได้ถาม AI)" if by_link else'''),
    ('''f"ลิงก์เดียวกับ {same}" if by_link''', '''f"{by_link if isinstance(by_link, str) else 'ลิงก์เดียวกัน'}กับ {same}" if by_link'''),
    ('''mine_text = f"{title} ::''', '''if stage == "before" and caps.get("form_before_result"):  # สำเนาของข่าวที่รับแล้ว (หลุดจาก News Value เพราะทำพร้อมกัน) จบที่นี่ ไม่ถาม AI
    for c_, mark in prints.items():
        if c_ in recent and same_print(my_print, mark):
            send(c_, "", None, by_link=same_print(my_print, mark))
mine_text = f"{title} ::'''),
    ('''if code in recent:
    # ลิงก์เดียวกับ''', '''_body = raw_text.partition("## เนื้อข่าว")[2]
my_print = news_print(title, field("เวลา"), [x for x in _body.strip().splitlines() if x.strip() and not x.startswith("คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม")])
if code in recent:
    # ลิงก์เดียวกับ'''),
])
a, b = ((NEW / p).read_text(encoding="utf-8") for p in ("2.4/ด่านประตู.rules.py", "2.5/เทียบซ้ำ.rules.py")); cut = lambda s: s[s.index("# ==== ลายข่าว"):s.index("# ==== จบลายข่าว")]  # noqa: E731
assert cut(a) == cut(b); print("สร้าง ใหม่45 แล้ว · หุ้นใหญ่", len(names), "ชื่อ")
