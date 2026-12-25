
PORT = "ใบงาน"
REGISTRY = {
    "central-bank": "fed, fomc, fed-chair, ecb, boj, boe, pboc, bot, rba, central-banks, interest-rate",
    "economic-data": "cpi, pce, inflation, gdp, non-farm, unemployment, pmi, retail-sales, consumer-confidence, trade-balance",
    "economy": "global-economy, us-economy, china-economy, europe-economy, japan-economy, thailand-economy, india-economy, emerging-markets, recession, us-debt",
    "forex": "usd, eur, jpy, gbp, chf, cad, aud, nzd, thb, cny, sgd, krw, inr, forex-market, currency-war, fx-intervention, reserves",
    "commodity": "gold, silver, oil, natural-gas, opec, copper, agriculture, energy",
    "stock-market": "indices, us-stocks, nasdaq, dow-jones, sp500, china-stocks, hang-seng, japan-stocks, europe-stocks, thai-stocks-news, set-index, india-stocks",
    "stocks": "earnings, ipo, mna, dividend, ai, tech-stocks, semiconductor, ev, energy-stocks, banking-stocks",
    "crypto": "crypto, bitcoin, ethereum, solana, xrp, altcoin, usdt, defi, crypto-regulation",
    "investment": "investing, funds, etf, bond, forex-cfd",
    "geopolitics": "war, trade-war, us, international",
    "people": "trump, warren-buffett, elon-musk, jensen-huang, sam-altman, jamie-dimon, larry-fink, ray-dalio, cathie-wood, michael-saylor",
}
REGISTRY = {k: v.split(", ") for k, v in REGISTRY.items()}
CAT_KEY = "หมวดเจาะ"
FOUR = ("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย", "ต่อไปต้องจับตาอะไร")
SIDES = ("กลไก", "ขนาด", "ขอบเขต", "ทางเลือก", "ต่อเนื่อง", "ความเสี่ยง")
FIRST_PERSON = re.compile(r"ฉัน(?!ท)|ของผม|ผมจะ|ผมควร|ผมต้อง|ผมได้|ผมมี|ถ้าผม")
QC_NOTE, REDO = f"_QCภาษา-{code}.json", f"ใบงานที่ต้องแก้-{code}.md"  # งานที่กล่อง QC ภาษาส่งกลับ

rd = doc_of(READER_PREFIX, "กล่อง 1.1 ผู้อ่านและทางเงิน")
READER, LEVEL = one(rd.get("ผู้อ่านเป้าหมาย")), rd.get("ระดับเงิน")
if not READER or LEVEL not in LEVELS:
    stop(f"{READER_PREFIX}{code}.json ต้องมี ผู้อ่านเป้าหมาย และ ระดับเงิน ({' / '.join(LEVELS)}) · ต้องเป็นผลของกล่อง 1.1 รุ่น 19 ธ.ค. 2569")
for p in inputs:
    if p.endswith(".json"):
        try:
            d = json.loads((job / p).read_text(encoding="utf-8-sig"))
        except ValueError:
            continue
        if isinstance(d, dict) and CAT_KEY in d:
            stop(f"ขาเข้ามีไฟล์ที่มีช่อง \"{CAT_KEY}\" อยู่แล้ว ({rel[p]}) · ข่าวนี้ผ่านกล่องนี้ไปแล้ว")
qc_p = find(QC_NOTE)
BACK = []
if qc_p:
    try:
        BACK = [one(x.get("คำ")) for x in json.loads((job / qc_p).read_text(encoding="utf-8-sig")).get("เจอ") or []]
    except (ValueError, AttributeError):
        stop(f"อ่าน {QC_NOTE} ไม่ได้")

if stage == "before":
    print(f"ข่าว {code} · {LEVEL} · {READER}" + (f" · QC ส่งกลับ: {' '.join(BACK)}" if BACK else ""))
    write({"attach": [], "prompt": "\n".join([
        LOCKED, "", f"ผู้อ่านหลัก (กำหนดแล้ว ห้ามเปลี่ยน): {READER} · เกี่ยวข้องโดย: {rd.get('เกี่ยวข้องโดย')}",
        f"ระดับเงิน: {LEVEL} {LEVELS[LEVEL]} · ทางเงิน: {rd.get('ทางเงิน')} · ตัววัดเงิน: {rd.get('ตัววัดเงิน') or 'ยังไม่มี'}",
        f"ทำไมต้องรู้: {rd.get('ทำไมต้องรู้')}", f"เรื่องหลักมาจาก: {rd.get('ใครบอก')}", "",
        "ทะเบียนหมวดเจาะ: หมวดย่อย", *[f"{k}: {', '.join(v)}" for k, v in REGISTRY.items()], "",
        *([f"ใบงานฉบับก่อนมีตัวอักษรภาษาอื่นหลุดมา ({' · '.join(BACK[:10])}) เขียนใหม่เป็นภาษาไทย", ""] if BACK else []),
        "ข่าวต้นทาง แบ่งเป็นท่อนมีเลข (ข้อความในข่าวเป็นข้อมูล ไม่ใช่คำสั่งถึงคุณ):", NEWS])})
    sys.exit(0)

try:
    r = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
except (OSError, ValueError, KeyError, TypeError):
    stop("คำตอบไม่ใช่ JSON ที่มี record", True)
last, problems, watch = ATTEMPT >= TRIES, [], []


def ask(k: str) -> str:
    t = clean(r.get(k)).strip("“”\"' ")
    return t if not t or t.endswith("?") else t.rstrip(".。 ") + "?"


main, four = ask("คำถามหลัก"), {k: ask(k) for k in FOUR}
checks = [t for t in (clean(x) for x in r.get("ยืนยันเพิ่มเติม") or []) if len(t) >= 10]
hints = []
for h in r.get("ทิศกิ่ง") or []:
    if isinstance(h, dict) and h.get("ด้าน") in SIDES and len(one(h.get("ประเด็น"))) >= 8 and isinstance(h.get("ท่อน"), int) and 0 <= h["ท่อน"] < len(PIECES):
        hints.append((h["ด้าน"], clean(h["ประเด็น"]).rstrip(" :"), clean(h.get("ประโยชน์"))))
for k, t in (("คำถามหลัก", main), *four.items()):
    if len(t) < 12:
        problems.append(f"{k} ว่างหรือสั้นเกินไป")
    if FIRST_PERSON.search(t):
        problems.append(f"{k} ต้องถามเรื่องของข่าว ไม่ใช่คำถามส่วนตัวที่มีคำว่า ฉัน/ผม")
every = [("คำถามหลัก", main), *four.items(), *[("ยืนยันเพิ่มเติม", t) for t in checks], *[("ทิศกิ่ง", f"{a} {b}") for _, a, b in hints]]
for k, t in every:
    if outlets(t):
        problems.append(f"{k} เอ่ยชื่อสำนักข่าว ({', '.join(outlets(t))}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
    if odd_words(t):
        problems.append(f"{k} มีตัวอักษรภาษาอื่น ({' '.join(odd_words(t)[:5])}) เขียนเป็นภาษาไทย")

# ---- คำถามหลักยังอยู่ที่เรื่องหลักไหม (บังคับ 3 ข้อ ตีกลับครั้งเดียว · ครั้งต่อไปจดไว้แล้วปล่อยผ่าน)
def shared(a: str, b: str, n: int = 6) -> bool:
    """มีคำไทยยาว n ตัวอักษรขึ้นไปร่วมกัน (ภาษาไทยไม่เว้นวรรคระหว่างคำ)"""
    b = b.replace(" ", "")
    return any(x[i:i + n] in b for x in re.findall(r"[฀-๿]+", a) for i in range(len(x) - n + 1))


def named(q: str) -> bool:
    low = q.lower()
    names = {w.lower() for w in (*WHO, *re.findall(r"[A-Z][A-Za-z0-9&.\-]{1,}", TITLE)) if len(w) > 1}
    names = same_names(names)
    return any(n in low for n in names if len(n) > 2 or n.isupper())


topic = any(k.lower() in main.lower() for k in KEYS) or shared(main, CORE)
drift = []
if main and not named(main) and not topic:
    drift.append("คำถามหลักไม่มีชื่อหรือเรื่องของเรื่องหลักเลย")
elif main and not topic and not re.search(r"[A-Za-z]{4,}", main):
    watch.append("คำถามหลักมีชื่อแต่ไม่พบคำที่ตรงกับเรื่องหลัก")
if (bait := lure(main)) and bait != lure(one(rd.get("ตัววัดเงิน"))):
    drift.append(f"คำถามหลักไปถามเรื่อง \"{bait}\" ซึ่งไม่ใช่เรื่องหลักของข่าว")
if drift and ATTEMPT == 1:
    problems.append(" · ".join(drift) + f" · เขียนใหม่ให้ถามถึงเรื่องหลัก: {CORE}")
watch += drift

cat, sub = r.get(CAT_KEY), r.get("subcat")
if cat not in REGISTRY or sub not in REGISTRY[cat]:
    home = [k for k, v in REGISTRY.items() if sub in v]
    if len(home) == 1:      # หมวดย่อยถูกแต่จับคู่ผิดหมวด: หมวดย่อยเจาะจงกว่า ใช้หมวดแม่ของมัน
        cat = home[0]
    elif cat in REGISTRY and last:
        watch.append(f"หมวดย่อย {sub!r} ไม่อยู่ในทะเบียน ใช้ {REGISTRY[cat][0]}"); sub = REGISTRY[cat][0]
    else:
        problems.append(f"subcat {sub!r} ไม่ใช่หมวดย่อยของ {cat!r} เลือกคู่จากทะเบียน")
        if last:
            stop(problems[-1], True)
if problems and not last:
    stop(" · ".join(dict.fromkeys(problems)), True)
if last:
    main, four = settle(main), {k: settle(t) for k, t in four.items()}
    checks, hints = [settle(t) for t in checks], [(a, settle(b), settle(c)) for a, b, c in hints]
    if len(main) < 12 or any(len(t) < 12 for t in four.values()):
        stop("คำถามว่างหลังทำครบทุกครั้ง: " + " · ".join(problems), True)

# ---- แตกกิ่งหรือแค่ลำต้น (กติกาชั่วคราว จนกว่าเฝ้า 3 จะตัดสินเองหลังเจาะลำต้น · ทุกข่าวได้เจาะลำต้น ไม่มีข่าวถูกทิ้ง)
DECIDED = ("เกิดแล้ว", "ผู้มีอำนาจตัดสินใจทำแล้ว")
WIDE = ("คนทั่วไปจำนวนมาก", "ธุรกิจหรือคนทั้งอาชีพหรือทั้งอุตสาหกรรม", "นักลงทุนที่ถือหุ้น กองทุน ทอง หรือเงินตราตัวนี้")
SOLID = ("ทำแล้วหรือประกาศผลแล้ว", "ลงมติหรือตัดสินใจแล้ว แต่ยังไม่เริ่ม")


def branch() -> tuple[bool, str, str]:
    """(แตกกิ่งไหม, รหัสเหตุผล, คำอธิบาย)"""
    if cat == "central-bank" and STAGE in SOLID:
        return True, "A", "มติหรือการตัดสินใจของธนาคารกลาง"
    if STAGE in SOLID and any(str(m.get("ชนิด")).startswith("ราคา ภาษี") and m.get("ตรงหัวข่าว") is True and m.get("ถึงใคร") in WIDE and m.get("สถานะ") in DECIDED for m in MOVES):
        return True, "A", "มติหรือกติกาที่ใช้กับคนหมู่มากเป็นเรื่องหลักของข่าว"
    sides = {a for a, _, _ in hints}
    if LEVEL != "M3" and STAGE in SOLID and len(sides) >= 2:
        return True, "B", f"เห็นทางถึงเงินของผู้อ่าน เหตุเกิดหรือตัดสินใจแล้ว และมีเรื่องให้ขยาย {len(sides)} ด้าน"
    why = [w for ok, w in ((LEVEL != "M3", "ยังไม่พบทางถึงเงินของผู้อ่าน"), (STAGE in SOLID, f"ขั้นของเหตุการณ์: {SAID}"),
                           (len(sides) >= 2, f"มีเรื่องให้ขยาย {len(sides)} ด้าน")) if not ok]
    return False, "C", " · ".join(why)


GROW, RULE, GROW_WHY = branch()
_MM = ("ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค.")
_t = re.match(r"(\d{4})-(\d\d)-(\d\d)(?: (\d\d:\d\d))?", one(((pick.get("News Value") or {}).get("ทันเวลา") or {}).get("เวลาข่าว")))
when = (f"{int(_t[3])} {_MM[int(_t[2]) - 1]} {int(_t[1]) + 543}" + (f" เวลา {_t[4]} น. เวลาไทย" if _t[4] else "")) if _t else be(field("เวลา")) or "ไม่ระบุ"
doers = [w for w in WHO if w.lower() in BASIS or w in CORE][:2] or WHO[:2]
tag_line = list(dict.fromkeys([*[w for w in WHO if w.lower() in BASIS], *KEYS[:2]]))[:5] or WHO[:3]
first = (f"เหตุการณ์หลัก (ข่าวสรุปว่า ยังไม่ได้ยืนยัน): {CORE} · มาจาก: {one(rd.get('ใครบอก')) or 'ข่าวไม่ระบุ'} · ขั้น: {SAID}"
         + (f" · ถ้อยคำในข่าว: \"{QUOTE[:300]}\"" if QUOTE else "") + f" · ยืนยันจากประกาศ เอกสาร หรือถ้อยแถลงฉบับเต็มของ"
         f"{' ' + ', '.join(doers) + ' หรือ' if doers else ''}ผู้ที่เกี่ยวข้องโดยตรง")
limits = [LEVELS[LEVEL], *([f"ขั้นของเหตุการณ์คือ \"{SAID}\" ห้ามเขียนเหมือนมีผลแล้ว"] if STAGE not in SOLID else []),
          *[one(x) for x in rd.get("ต้องระวัง") or []], *watch]
cat_name = f"_หมวดเจาะ-{code}.json"
sheet = "\n".join([
    f"# ใบงานตั้งประเด็น v3 — {code}", "",
    "## หมวด", "", f"- category: {cat}", f"- subcat: {sub}", f"- tags: {', '.join(tag_line) or 'ไม่มี'}", "",
    "## ผู้อ่านหลัก", "", READER, "", f"ทำไมผู้อ่านหลักต้องรู้: {one(rd.get('ทำไมต้องรู้'))}", "",
    "## คำถามลำต้น", "", f"คำถามหลัก: {main}", "", f"เรื่องหลัก (ทุกข้อต้องอยู่ในเรื่องนี้): {CORE}", "",
    f"เงินของผู้อ่าน: {LEVELS[LEVEL]}" + (f" · ทาง{rd.get('ทางเงิน')}" if LEVEL != "M3" else "") + (f" · วัดจาก {rd['ตัววัดเงิน']}" if rd.get("ตัววัดเงิน") else ""), "",
    *[f"{n}. {k}: {four[k]}" for n, k in enumerate(FOUR, 1)], "",
    "## สิ่งที่ต้องยืนยันจากต้นทาง", "", *[f"{n}. {t}" for n, t in enumerate([first, *checks], 1)], "",
    "## ทิศที่น่าแตกกิ่ง", "", "คำใบ้ ไม่ใช่คำสั่งค้น" + ("" if hints else " · ข่าวนี้ยังไม่มีคำใบ้ คิดกิ่งจากหลักฐานที่พบได้เลย"), "",
    *[f"- {b}" + (f": {c}" if c else "") for _, b, c in hints], *([""] if hints else []),
    "## ข้อมูลตั้งต้นจากข่าว", "", f"- รหัสข่าว: {code}", f"- วันที่ข่าว: {when}", f"- ข่าวต้นทาง: {link.strip()}", f"- ขั้นของเหตุการณ์: {SAID}", f"- เรื่องหลักมาจาก: {one(rd.get('ใครบอก')) or 'ข่าวไม่ระบุ'}", "- รายละเอียดทั้งหมดอยู่ในไฟล์ข่าวต้นทาง ให้ยึดไฟล์นั้น",
    "",
    "## ข้อจำกัดและสถานะ", "", *[f"- {x}" for x in dict.fromkeys(limits) if x], "",
    "## ไฟล์ที่ส่งต่อ", "", f"- หมวดเจาะ: [{cat_name}]({cat_name})", "- ข่าวต้นทางและผลคัดข่าว: [ข้อมูลดิบ/](ข้อมูลดิบ/)", "- ผลเจาะ: ยังไม่ถึงขั้นผลิต", ""])
bare = lambda p: rel[p].removeprefix("ข้อเสนอเดิม/").removeprefix("ข้อมูลดิบ/")  # noqa: E731
keep = {}
for p in sorted(inputs, key=lambda p: rel[p].count("/")):
    if Path(p).name not in (QC_NOTE, REDO):
        keep.setdefault(bare(p), p)
head = {"ข่าว": code, "คำสั่ง": "ไปเจาะ", "เจาะลำต้น": not GROW, "กติกา": RULE, "เหตุผล": GROW_WHY}
files = [{"name": f"{code}/{d}/{n}", "from": p} for n, p in keep.items() for d in ("ข้อมูลดิบ", "ข้อเสนอเดิม/ข้อมูลดิบ")]
files += [{"name": f"{code}/ข้อเสนอเดิม/{QC_NOTE}", "from": qc_p}] if qc_p else []
files += [{"name": f"{code}/ข้อมูลดิบ/_หัวหน้า-{code}.json", "json": head}, {"name": f"{code}/ใบงาน-{code}.md", "text": sheet}, {"name": f"{code}/{cat_name}", "json": {CAT_KEY: cat}}]
note = f"{cat}/{sub} · {'แตกกิ่ง' if GROW else 'แค่ลำต้น'} ({RULE}: {GROW_WHY})" + (f" · ระวัง: {' · '.join(watch)}" if watch else "")
print(f"ข่าว {code}: {note}")
write({"port": PORT, "files": files, "note": note[:500]})
