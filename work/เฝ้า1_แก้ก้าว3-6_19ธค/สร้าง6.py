"""ก้าว 6: News Value แบบฟอร์มสั้น 14 ช่อง (เดิมได้ถึง 92) ต่อจาก ใหม่45 → ใหม่6/2.4
คำตอบใหม่ถูกแปลงเป็นรูปเดิม แล้วใช้ตัวตัดสินเดิมที่เล่นย้อนแล้ว → ใบคัดข่าวที่เฝ้า 2 อ่านหน้าตาเดิม · ก้ำกึ่งถามซ้ำหนึ่งครั้งเฉพาะจุด"""
import ast, json; from pathlib import Path
H = Path(__file__).resolve().parent; s = (H / "ใหม่45/2.4/ด่านประตู.rules.py").read_text(encoding="utf-8")
def r(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:90]); s = s.replace(a, b)
TYPE = ["สงครามหรือการเจรจายุติสงคราม", "ภัยพิบัติ อุบัติเหตุใหญ่ หรือโรคระบาด", "การเมืองระดับประเทศ", "ผลประชุมธนาคารกลาง", "หน่วยงานกำกับตลาดทุนลงมือ", "กฎหมาย ภาษี หรือมาตรการรัฐ", "ราคาหรือบริการที่คนใช้เปลี่ยน", "ระบบล่มหรือข้อมูลรั่ว", "ตัวเลขเศรษฐกิจ", "ราคาตลาด",
        "ธุรกิจของบริษัท", "การจ้างงานหรือของขาด", "คดี ค่าปรับ หรือค่าชดเชย", "หุ้นใหม่ หุ้นกู้ หรือกองทุนเปิดขาย", "ความเห็น คาดการณ์ หรือคำเตือน", "สรุปหลายข่าวหรือเล่าเรื่องเก่า", "กีฬา บันเทิง อาชญากรรม หรือเรื่องส่วนตัว", "อื่น", "ไม่แน่ใจ"]
STAGE = ["เกิดหรือประกาศผลแล้ว", "ตัดสินใจแล้ว ยังไม่เริ่ม", "ยื่นหรือเริ่มกระบวนการแล้ว", "ยังเจรจา เสนอ หรือศึกษา", "คาดการณ์หรือความเห็น", "เรื่องเก่าที่เล่าซ้ำ", "ไม่แน่ใจ"]
WHO = ["ประชาชนหรือผู้ใช้บริการ", "คนทั้งอาชีพหรือทั้งอุตสาหกรรม", "ผู้ถือหุ้น กองทุน ทอง หรือคริปโต", "ทั้งประเทศหรือทั้งเศรษฐกิจ", "บริษัทหรือคู่สัญญารายเดียว", "บุคคลหรือกลุ่มเล็ก", "ข่าวไม่บอก", "ไม่แน่ใจ"]
SPEC = ["บริษัทเทคระดับโลกเป็นตัวเรื่อง", "เงินรัฐในโครงการ", "บริษัทจดทะเบียนลงทุนหรือขยายกิจการ", "ประชาชนจองซื้อได้ และข่าวบอกวันจองแล้ว", "ดีลการค้าระหว่างประเทศที่ยังเจรจา"]; SPAN = ["วันเดียว", "สัปดาห์เดียว", "นานกว่านั้น", "ข่าวไม่บอก"]
J = lambda x: json.dumps(x, ensure_ascii=False)  # noqa: E731
r('คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9', '''รุ่น 3.2 (19 ธ.ค. 2569 · work/เฝ้า1_แก้ก้าว3-6_19ธค/): แบบฟอร์มสั้น 14 ช่อง ถามเหตุหลักเหตุเดียว แทนการขยับ 5 รายการ x 15 ช่อง
  เหตุ: ข่าวเนื้อเหมือนกันจากสองเว็บ 17 เรื่องที่มีฉบับผ่าน ถูกตัดสินตรงข้ามกัน 7 เรื่อง · โปรแกรมแปลงคำตอบเป็นรูปเดิม (to_old) แล้วตัดสินด้วยกติกาเดิม
  ข่าวที่กำลังจะทิ้งแต่คำตอบขัดกันหรือไม่แน่ใจ (doubt) ถามซ้ำหนึ่งครั้ง บอกจุดที่สงสัย · ครั้งที่สองยังไม่ชัด = ผ่านเป็นคิวข พร้อมเหตุ
คำตอบผิดหรือขาด = ให้ AI ตอบใหม่ พร้อมบอกว่าผิดตรงไหน (รุ่น 2.9''')
r('               "ราคาตลาดรายวัน", "ตัวเลขเศรษฐกิจที่รัฐแถลงย้อนหลัง", "ดีลการค้าต่างประเทศที่ยังเจรจา"]', '               "ราคาตลาดรายวัน", "ตัวเลขเศรษฐกิจที่รัฐแถลงย้อนหลัง", "ดีลการค้าต่างประเทศที่ยังเจรจา",\n               "สรุปหลายข่าวหรือเล่าเรื่องเก่า", "กีฬา บันเทิง อาชญากรรม หรือเรื่องส่วนตัว"]')
r('''r = answer.get("record") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
problems = []
''', f'''r = answer.get("record") if isinstance(answer, dict) else None
if not isinstance(r, dict):
    stop("คำตอบต้องมี record เป็นแบบฟอร์มตาม schema", True)
problems = []
A_TYPE = {J(TYPE)}
A_STAGE = {J(STAGE)}
A_WHO = {J(WHO)}
A_SPEC = {J(SPEC)}
A_SPAN = {J(SPAN)}
DONE = re.compile(r"\\b(?:approv\\w+|pass(?:es|ed)|vot(?:es|ed)|sign(?:s|ed)|adopt\\w*|ban(?:s|ned)|fin(?:es|ed)|kill(?:s|ed)|dead|hit|launch\\w*|cut(?:s)?|rais(?:es|ed)|shut|halt\\w*|suspend\\w*|oust\\w*|resign\\w*|arrest\\w*|hack\\w*)\\b|อนุมัติ|ลงมติ|ผ่านร่าง|ลงนาม|ประกาศใช้|สั่งปรับ|เสียชีวิต|โจมตี|ปิดบริการ|ขึ้นดอกเบี้ย|ลาออก|ถอดถอน", re.I)
FORM_IN, doubts = None, []


def to_old(a: dict) -> dict:
    """คำตอบ 14 ช่อง → รูปคำตอบเดิม (การขยับ ชนิดตามนโยบาย เหตุใหญ่ เหตุกับผู้ใช้) ให้ตัวตัดสินเดิมใช้ต่อ"""
    T, S, W, X, span = a.get("ชนิดเหตุหลัก"), a.get("ขั้น"), a.get("ผู้ได้รับผล"), a.get("ลักษณะพิเศษ"), a.get("ช่วงเวลา")
    for label, v, ok in (("ชนิดเหตุหลัก", T, A_TYPE), ("ขั้น", S, A_STAGE), ("ผู้ได้รับผล", W, A_WHO), ("ช่วงเวลา", span, A_SPAN)):
        if v not in ok:
            stop(f"{{label}} ต้องเป็นหนึ่งใน {{' · '.join(ok)}}", True)
    if not isinstance(X, list) or any(x not in A_SPEC for x in X):
        stop(f"ลักษณะพิเศษ ต้องเป็นรายการจาก {{' · '.join(A_SPEC)}} หรือ []", True)
    num = lambda k: a.get(k) if isinstance(a.get(k), int) and not isinstance(a.get(k), bool) else None  # noqa: E731
    P = {{k: num(k) for k in ("ท่อนเหตุหลัก", "ท่อนวงเงิน", "ท่อนสถิติ", *ASKED)}}
    bad = [k for k, v in P.items() if v is None or not -1 <= v <= len(PIECES)]
    if bad:
        stop(f"{{', '.join(bad)}} ต้องเป็นเลขท่อน 1–{{len(PIECES)}} หรือ 0 = ไม่มี หรือ -1 = ไม่แน่ใจ", True)
    at = P["ท่อนเหตุหลัก"] if P["ท่อนเหตุหลัก"] > 0 else 1
    done, decided, filed = S == A_STAGE[0], S == A_STAGE[1], S == A_STAGE[2]
    reach = {{A_WHO[0]: REACH_OK[0], A_WHO[3]: REACH_OK[0], A_WHO[1]: REACH_OK[2], A_WHO[2]: REACH_OK[1]}}.get(W, "คู่สัญญา พนักงาน หรือคนกลุ่มเล็กของบริษัทเดียว")
    stage = {{A_STAGE[0]: STAGES[0], A_STAGE[1]: STAGES[1], A_STAGE[2]: STAGES[2], A_STAGE[3]: STAGES[3]}}.get(S, STAGES[4])
    KIND_SET, KIND_OWN = "ราคา ภาษี ค่าธรรมเนียม หรือกฎที่มีคนตั้ง", "เหตุการณ์ที่ผู้ถือหุ้นหรือผู้ลงทุนได้หรือจ่ายตรงๆ"

    def move(driver: str, kind: str, piece_no: int = at, **more) -> dict:
        return {{"ตัวขับ": driver, "ชนิด": kind, "ท่อน": piece_no, "ตรงหัวข่าว": True, "ถึงใคร": reach, "เปอร์เซ็นต์": None, "ค่าก่อน": None, "ค่าหลัง": None, "ขยับเท่าไร": None, "ขึ้นหรือลง": "ข่าวไม่บอก",
                "เกิดแล้ว": done, "ตัดสินใจทำแล้ว": decided, "ใหม่": "เรื่องเก่าที่ข่าวเล่าซ้ำ" if S == A_STAGE[5] else NEW_OK, "ช่วงเวลา": "ข่าวไม่บอก", "เป็นสถิติการซื้อขาย": False, **more}}

    out = {{"การขยับ": [], **{{k: max(0, P[k]) for k in ASKED}}, "เรื่องหลัก": {{"ท่อน": at, "ขั้น": stage}}, "ชนิดตามนโยบาย": POLICY_NONE, "ท่อนชนิด": 0, "ท่อนวงเงิน": max(0, P["ท่อนวงเงิน"]), "สินทรัพย์หลักคือทองคำ": False,
           "เหตุกับผู้ใช้": {{"เกิดอะไร": USER_WHAT[-1], "ผู้ใช้คือใคร": USER_WHO[-1], "ท่อน": 0}}, "เหตุใหญ่": {{"เกิดอะไร": NATION_WHAT[-1], "เป็นเรื่องหลักของข่าว": False, "ท่อน": 0}}}}
    real = done or decided or filed
    if T in A_TYPE[:3] and real:
        out["เหตุใหญ่"] = {{"เกิดอะไร": NATION_WHAT[A_TYPE.index(T)], "เป็นเรื่องหลักของข่าว": True, "ท่อน": at}}
    elif T == A_TYPE[3]:
        out["ชนิดตามนโยบาย"] = "ผลประชุมธนาคารกลาง"
    elif T == A_TYPE[4]:
        out["ชนิดตามนโยบาย"] = "หน่วยงานกำกับตลาดทุนหรือตลาดหลักทรัพย์ลงโทษ ออกกฎ หรือเปิดรับฟังร่างเกณฑ์"
    elif T == A_TYPE[5]:
        out["การขยับ"] = [move("นโยบาย", KIND_SET)]
    elif T == A_TYPE[6]:
        out["การขยับ"] = [move("ราคา", KIND_SET)]
    elif T == A_TYPE[7] and (done or filed):
        out["เหตุกับผู้ใช้"] = {{"เกิดอะไร": USER_WHAT[0], "ผู้ใช้คือใคร": USER_WHO[0] if W in (A_WHO[0], A_WHO[1], A_WHO[2], A_WHO[3]) else USER_WHO[1], "ท่อน": at}}
    elif T == A_TYPE[8]:
        out["การขยับ"] = [move("งาน", KIND_STAT, P["ท่อนสถิติ"] if P["ท่อนสถิติ"] > 0 else at, สถิติ=P["ท่อนสถิติ"] > 0 and not SECOND.search(PIECES[P["ท่อนสถิติ"] - 1]["text"]), ถึงใคร=REACH_OK[0])]
    elif T == A_TYPE[9]:
        pct = a.get("เปอร์เซ็นต์")
        out["ชนิดตามนโยบาย"] = DAILY_PRICE
        out["การขยับ"] = [move("สินทรัพย์", KIND_MARKET, เปอร์เซ็นต์=pct if isinstance(pct, (int, float)) and not isinstance(pct, bool) else None, ช่วงเวลา=span, ถึงใคร=REACH_OK[1])]
    elif T == A_TYPE[10]:
        out["การขยับ"] = [move("งาน", KIND_BIZ)]
    elif T == A_TYPE[11]:
        out["การขยับ"] = [move("ของขาด", "ตัวขับจริงของคนทั้งกลุ่ม")]
    elif T == A_TYPE[12]:
        out["การขยับ"] = [move("นโยบาย", "ตัวขับจริงของคนทั้งกลุ่ม", เกิดแล้ว=done or filed)]
    elif T == A_TYPE[13]:
        out["การขยับ"], out["ชนิดตามนโยบาย"] = ([move("สินทรัพย์", KIND_OWN, ถึงใคร=REACH_OK[1])], POLICY_NONE) if A_SPEC[3] in X else ([], "IPO หรือกองทุนใหม่ที่เปิดขาย")
    elif T == A_TYPE[14]:
        out["ชนิดตามนโยบาย"] = "คาดการณ์"
    elif T in A_TYPE[15:17]:
        out["ชนิดตามนโยบาย"] = T
    if T not in (A_TYPE[9], A_TYPE[14], A_TYPE[15], A_TYPE[16]):  # ลักษณะพิเศษใช้กับเหตุจริงเท่านั้น
        if A_SPEC[0] in X:
            out["ชนิดตามนโยบาย"] = "บริษัทเทคระดับโลก"
        elif A_SPEC[4] in X and S == A_STAGE[3]:
            out["ชนิดตามนโยบาย"] = "ดีลการค้าต่างประเทศที่ยังเจรจา"
        elif out["ชนิดตามนโยบาย"] == POLICY_NONE and P["ท่อนวงเงิน"] > 0 and (A_SPEC[1] in X or A_SPEC[2] in X):
            out["ชนิดตามนโยบาย"] = "เงินรัฐในโครงการ" if A_SPEC[1] in X else "บริษัทจดทะเบียนลงทุนหรือขยายกิจการ"
    # ---- จุดที่น่าสงสัย: ใช้เฉพาะเมื่อกำลังจะทิ้ง (โปรแกรมเช็กได้เอง) ----
    main_text = " ".join((values["title"], PIECES[at - 1]["text"]))
    if T == A_TYPE[18]: doubts.append("ชนิดเหตุหลัก ตอบว่าไม่แน่ใจ · อ่านหัวข่าวอีกครั้งว่าใครทำอะไร แล้วเลือกข้อที่ใกล้ที่สุด")
    if S == A_STAGE[6]: doubts.append("ขั้น ตอบว่าไม่แน่ใจ · เหตุหลักเกิดหรือตัดสินใจแล้ว หรือยังเป็นแค่ข้อเสนอ")
    if W in A_WHO[6:] and T in (A_TYPE[5], A_TYPE[6], A_TYPE[7], A_TYPE[11], A_TYPE[12]): doubts.append("ผู้ได้รับผล ยังไม่ชัด · กฎ ราคา บริการ หรือเหตุนี้ ใช้กับใคร")
    if T in A_TYPE[:8] and S in A_STAGE[3:6] and DONE.search(main_text): doubts.append(f"ขั้น ตอบ \\"{{S}}\\" แต่หัวข่าวหรือท่อนเหตุหลักมีคำที่แปลว่าทำหรือเกิดแล้ว · ดูเหตุที่เกิดครั้งนี้ ไม่ใช่สิ่งที่อาจเกิดต่อ")
    if T in (A_TYPE[10], A_TYPE[17]) and W in (A_WHO[0], A_WHO[1]) and real: doubts.append(f"ชนิดเหตุหลัก ตอบ \\"{{T}}\\" แต่ผู้ได้รับผลคือ {{W}} · มีชนิดอื่นที่ตรงกว่าไหม เช่น บริการเปลี่ยน กฎหมาย ระบบล่ม การจ้างงาน")
    if T in (A_TYPE[5], A_TYPE[10]) and (A_SPEC[1] in X or A_SPEC[2] in X) and P["ท่อนวงเงิน"] <= 0 and MONEY.search(main_text): doubts.append("ท่อนวงเงิน ว่าง แต่หัวข่าวหรือท่อนเหตุหลักมีจำนวนเงิน")
    if T == A_TYPE[8] and P["ท่อนสถิติ"] == -1: doubts.append("ท่อนสถิติ ตอบว่าไม่แน่ใจ · ข่าวบอกไหมว่าตัวเลขหลักสูงสุดหรือต่ำสุดในรอบกี่ปี")
    return out


if not MARKET:
    FORM_IN = dict(r)
    r = to_old(r)
''')
r('    return m["ชนิด"] == KIND_STAT and any(', '    return m["ชนิด"] == KIND_STAT and (m.get("สถิติ") is True or any(')
r('''for x in (values["title"], m["ยกคำ"], *body_lines[:3]))


def move_verdict''', '''for x in (values["title"], m["ยกคำ"])))  # ประโยคนำ AI ดูให้แล้วในช่อง ท่อนสถิติ


def move_verdict''')
r('if m.get("ช่วงเวลา") != ONE_DAY and not (IS_STOCK and WEEK.search(m["ยกคำ"] + " " + values["title"])):', 'if m.get("ช่วงเวลา") != ONE_DAY and not (IS_STOCK and (m.get("ช่วงเวลา") == "สัปดาห์เดียว" or WEEK.search(m["ยกคำ"] + " " + values["title"]))):')
r('queue = QUEUE_KEY.get((card, trend))', '''# ก้ำกึ่ง: กำลังจะทิ้งแต่คำตอบขัดกันหรือไม่แน่ใจ → ครั้งแรกถามซ้ำเฉพาะจุด · ครั้งที่สองยังไม่ชัด = ผ่าน (หลัก: ไม่แน่ใจให้ผ่าน)
unsure = ""
if card in ("ทิ้ง", "คิวรอ") and doubts and not dropped_by and not MARKET:
    if int(info.get("attempt") or 1) < 2:
        stop("ตรวจใหม่เฉพาะจุดที่ยังไม่ชัด ช่องอื่นตอบตามข่าวเหมือนเดิม: " + " · ".join(doubts), True)
    if source:  # ไม่บอกที่มา = ทิ้ง (คุณTop 19 ธ.ค. 2569)
        card, impact, unsure = "คิวข", True, " · ".join(doubts)
queue = QUEUE_KEY.get((card, trend))''')
r('''          "ทิ้ง": " · ".join(why)}[card]
''', '''          "ทิ้ง": " · ".join(why)}[card]
if unsure:
    reason = f"ก้ำกึ่ง ถามซ้ำแล้วยังไม่ชัด จึงให้ผ่าน ({unsure})"
''')
r('"เส้นราคาตลาด %": PRICE_LINE,', '"คำตอบของ AI": FORM_IN, "เส้นราคาตลาด %": PRICE_LINE,')
ast.parse(s); (H / "ใหม่6/2.4/ด่านประตู.rules.py").write_text(s, encoding="utf-8", newline="\n")
E = lambda v: {"type": "string", "enum": v}; I = {"type": "integer", "minimum": -1}  # noqa: E731
props = {"ชนิดเหตุหลัก": E(TYPE), "ท่อนเหตุหลัก": I, "ขั้น": E(STAGE), "ผู้ได้รับผล": E(WHO), "ลักษณะพิเศษ": {"type": "array", "items": E(SPEC)}, "ท่อนวงเงิน": I, "เปอร์เซ็นต์": {"type": ["number", "null"]}, "ช่วงเวลา": E(SPAN), "ท่อนสถิติ": I,
         "มีที่มา": I, "โดดเด่น": I, "ขัดแย้ง": I, "ผิดจากที่มีคนคาดไว้": I, "ความสนใจของคน": I}
(H / "ใหม่6/2.4/ด่านประตู.schema.json").write_text(json.dumps({"type": "object", "additionalProperties": False, "required": ["record", "port"], "properties": {"record": {"type": "object", "additionalProperties": False, "required": list(props), "properties": props}, "port": {"type": "string"}}}, ensure_ascii=False, indent=2), encoding="utf-8")
print("สร้าง ใหม่6/2.4 แล้ว · ช่อง", len(props), "· คู่มือ", len((H / "ใหม่6/2.4/AGENTS.md").read_text(encoding="utf8")), "ตัวอักษร")
