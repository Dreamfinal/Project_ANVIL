"""สร้าง 53.rules.ซ่อม จากกติกา 5.3 เดิม โดยเปลี่ยนเฉพาะท่อนที่ระบุ (ทุกท่อนต้องเจอพอดีหนึ่งที่ ไม่งั้นหยุด)
  python ประกอบ.py            จาก ../แล็บ2/53.rules.แล็บ → 53.rules.ซ่อม
  python ประกอบ.py เดิม ใหม่   ไฟล์อื่น (ใช้ตอนขึ้นโรงงานกับกติกาตัวจริงในวันนั้น)"""
import sys
from pathlib import Path
H = Path(__file__).resolve().parent
src = Path(sys.argv[1]) if len(sys.argv) > 2 else H.parent / "แล็บ2/53.rules.แล็บ"
dst = Path(sys.argv[2]) if len(sys.argv) > 2 else H / "53.rules.ซ่อม"
t = src.read_text(encoding="utf-8")


def swap(old: str, new: str) -> None:
    global t
    assert t.count(old) == 1, (t.count(old), old[:90])
    t = t.replace(old, new)


def between(a: str, b: str, new: str) -> None:
    """แทนตั้งแต่ a ถึงก่อน b"""
    global t
    assert t.count(a) == 1, (t.count(a), a)
    i = t.index(a)
    j = t.index(b, i)
    t = t[:i] + new + t[j:]


# ---------------------------------------------------------------- 1. ลิงก์เพี้ยน: พักเฉพาะข้อที่ใช้ลิงก์นั้น
swap("""r = mended(r)
if wrong:
""", """r = mended(r)
# ซ่อมรายข้อ (15 ธ.ค. 2569): ลิงก์ที่ไม่ใช่ของที่เครื่องมือให้มา ทำให้เสียเฉพาะข้อที่อ้างลิงก์นั้น · สั่งใหม่ทั้งงานเมื่อไม่มีข้อไหนใช้ลิงก์ที่ถูกเลย
BAD_LINKS = set(wrong)
good_rows = sum(" ".join(f["url"].split()) not in BAD_LINKS for b in r["กิ่ง"] for f in b["ข้อเท็จจริง"])
if wrong and not last and not good_rows:
""")

# ---------------------------------------------------------------- 2. ตรวจทีละข้อ
CHECK = '''# ---- ตรวจคำตอบทีละข้อ (15 ธ.ค. 2569 · แล็บ 3): ข้อที่ผิดเสียเฉพาะข้อนั้น ไม่ล้มทั้งงาน
# เดิมผิดข้อเดียว = ให้ AI ค้นและตอบใหม่ทั้งงาน ซึ่งคือการสุ่มใหม่: ข่าว Meta 14 ธ.ค. เสีย 4 ข้อที่คำยกตรงทุกข้อ เพราะประโยคเดียวมีชื่อสำนักข่าว
ids = [b["รหัส"] for b in chosen]
got, notes, held = {}, [], []  # notes = สิ่งที่โปรแกรมปรับเอง · held = ข้อที่พบแต่ยังใช้ไม่ได้ พร้อมเหตุและวิธีซ่อม
for b in r["กิ่ง"]:
    if b["รหัส"] not in ids:
        notes.append(f"กิ่ง {b['รหัส']} ไม่ได้อยู่ในกิ่งที่ต้องค้น ไม่ใช้")
    elif b["รหัส"] in got:
        notes.append(f"กิ่ง {b['รหัส']} ตอบซ้ำ ใช้คำตอบแรก")
    else:
        got[b["รหัส"]] = b
unanswered = [k for k in ids if k not in got]
for k in unanswered:
    got[k] = {"รหัส": k, "ผล": "ไม่พบ", "คำตอบสั้น": "", "ข้อเท็จจริง": [], "คำค้นที่ใช้": [],
              "ช่องว่าง": "นักเจาะกิ่งยังไม่ได้ตอบกิ่งนี้ · ห้ามเขียนเหมือนรู้คำตอบ"}


def is_news(u: str) -> bool:
    """เว็บข่าวต้นทาง (อ่านจาก _คัดข่าว) อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง"""
    return plain(u) == plain(news_link) or host(u).removeprefix("www.") == news_host


titles = {plain(p["url"]): one_line(p.get("title")) for p in pages}
src_by_url = {}


def add_source(x: dict) -> None:
    u = one_line(x["url"])
    if not re.fullmatch(r"https?://\\S+", u) or u in BAD_LINKS or is_news(u):
        notes.append(f"ไม่ใช้หน้า {u[:200]}: " + ("เป็นเว็บข่าวต้นทางที่อยู่ในแฟ้มแล้ว" if u and is_news(u) else "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา"))
    elif plain(u) not in src_by_url:  # ลิงก์ซ้ำ = รวมเป็นหน้าเดียว
        src_by_url[plain(u)] = {**x, "url": u, "แหล่ง": one_line(x["แหล่ง"]) or host(u), "ชื่อเอกสาร": one_line(x["ชื่อเอกสาร"]) or titles.get(plain(u)) or host(u)}


for x in r["ต้นฉบับ"]:
    if x["กิ่ง"] in ids:
        add_source(x)
used = {}  # {กิ่ง: [หน้าที่ข้อเท็จจริงของกิ่งนั้นอ้าง ตามลำดับ]}
live = {k: [] for k in ids}  # [(ลำดับเดิม, ข้อเท็จจริง)] ที่จะไปตรวจกับหน้า


def hold(k: str, i: int, f: dict, why: str, fix: str = "") -> None:
    """fix: เขียนประโยค / หาคำยก = AI ซ่อมเฉพาะข้อได้ · ว่าง = ซ่อมไม่ได้ในกล่องนี้"""
    held.append({"รหัส": f"B{k[1:]}-{i}", "กิ่ง": k, "หัวข้อ": one_line(f["หัวข้อ"]), "ข้อความ": one_line(f["ข้อความ"]), "คำยก": one_line(f["คำยก"]),
                 "ชนิด": f["ชนิด"], "url": one_line(f["url"]), "เหตุ": why, "ซ่อมด้วย": fix})


for k in ids:
    for i, f in enumerate(got[k]["ข้อเท็จจริง"], 1):
        u = one_line(f["url"])
        if is_news(u):
            hold(k, i, f, "อ้างเว็บข่าวต้นทางที่อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง")
        elif not re.fullmatch(r"https?://\\S+", u) or u in BAD_LINKS:
            hold(k, i, f, "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา")
        else:
            if plain(u) not in src_by_url:  # อ้างหน้าที่เครื่องมือให้มาจริง แต่ไม่ได้ใส่ในรายการ: โปรแกรมเติมรายการให้ แล้วตรวจหน้ากับคำยกตามปกติ
                if web is not None and u not in known:
                    hold(k, i, f, "ลิงก์ไม่ใช่หน้าที่เครื่องมือค้นเว็บให้มา")
                    continue
                notes.append(f"กิ่ง {k} ข้อ {i}: โปรแกรมเติมหน้าในรายการให้ ({u[:150]})")
                add_source({"กิ่ง": k, "url": u, "แหล่ง": "", "ชื่อเอกสาร": "", "วันที่เผยแพร่": "", "ชนิดแหล่ง": "ทุติยภูมิ", "คำขึ้นต้น": "", "คำปิดท้าย": ""})
            live[k].append((i, f))
            if plain(u) not in used.setdefault(k, []):
                used[k].append(plain(u))
# หน้าที่ข้อเท็จจริงอ้างมาก่อน แล้วจึงหน้าที่แค่ใส่ไว้ในรายการ · เกินงบ = ไม่ดึง (บอกไว้ ไม่เงียบ)
srcs, skipped = [], []
for k in ids:
    mine_u = used.get(k, []) + [p for p, x in src_by_url.items() if x["กิ่ง"] == k and p not in used.get(k, [])]
    mine_u = [p for p in mine_u if p not in {plain(x["url"]) for x in srcs}]
    srcs += [src_by_url[p] for p in mine_u[:PER_BRANCH]]
    skipped += [(src_by_url[p]["url"], f"ไม่ได้ดึง (เกิน {PER_BRANCH} หน้าของกิ่ง {k})") for p in mine_u[PER_BRANCH:]]
skipped += [(x["url"], f"ไม่ได้ดึง (เกิน {SRC_MAX} หน้าของงาน)") for x in srcs[SRC_MAX:]]
srcs = srcs[:SRC_MAX]

'''
between("# ---- ตรวจคำตอบ\n", "# ==== ตัวดึงหน้าเว็บ: ค่าตั้ง", CHECK)

# ---------------------------------------------------------------- 3. ตัวดึงหน้า
swap("def main_text(page: str) -> tuple:\n", '''LOCKED = re.compile(r"\\"isAccessibleForFree\\"\\s*:\\s*\\"?false", re.I)  # หน้าประกาศเองว่าเนื้อส่วนหนึ่งเป็นของสมาชิก
ALT_MARK = "[คำบรรยายภาพในหน้า]"
ALT_MIN = 20  # คำบรรยายภาพสั้นกว่านี้เป็นชื่อไฟล์หรือโลโก้


def without_hidden(page: str) -> str:
    """หน้าที่ประกาศว่าเนื้อเป็นของสมาชิก: ทิ้งกล่องที่เว็บซ่อนไว้ (hidden) · ไม่อ่านของที่เว็บล็อก"""
    tree = Tree()
    tree.feed(page)
    tree.close()

    def walk(node) -> str:
        tag, start, kids, a = node
        if "hidden" in a:
            return ""
        body_ = "".join(k if isinstance(k, str) else walk(k) for k in kids)
        return f"{start}{body_}</{tag}>" if tag and tag not in VOID_TAGS else start + body_
    return walk(tree.root)


def alt_lines(page: str) -> list:
    """คำบรรยายภาพ (alt) ในกรอบเนื้อหาหลัก เช่น กราฟที่เว็บราชการเขียนตัวเลขไว้ให้คนมองไม่เห็นภาพอ่าน ตรงตัวจากหน้าเว็บ"""
    for pick in (lambda tag, a: tag == "article", lambda tag, a: tag == "main" or a.get("role") == "main"):
        try:
            p = MainPart(pick)
            p.feed(page)
            p.close()
        except Exception:  # noqa: BLE001  หน้าเว็บโครงเสีย
            continue
        if p.found:
            alts = [one_line(html.unescape(m[2])) for m in re.finditer(r"<img\\b[^>]*?\\balt=([\\"'])(.*?)\\1", cut_links("".join(p.out)), re.I | re.S)]
            return list(dict.fromkeys(x for x in alts if len(x) >= ALT_MIN))
    return []


def main_text(page: str) -> tuple:
''')
swap("""            core, how_core = main_text(decode_page(raw_b, kind))
            if core and len(core) < len(text):
                text, what = core, f"หน้า HTML เฉพาะเนื้อหาหลัก ({how_core} · ตัดเมนู ส่วนด้านข้าง ปุ่ม โฆษณา และข่าวอื่นของเว็บ)"
""", """            page_h = decode_page(raw_b, kind)
            if LOCKED.search(page_h):  # ส่วนที่เว็บล็อกไว้ให้สมาชิกไม่อ่าน แม้อยู่ในไฟล์ที่ส่งมา
                page_h = without_hidden(page_h)
                text, what = ft.html_text(page_h.encode("utf-8"), "text/html; charset=utf-8"), "หน้า HTML"
                locked.add(plain(url))
            core, how_core = main_text(page_h)
            if core and len(core) < len(text):
                text, what = core, f"หน้า HTML เฉพาะเนื้อหาหลัก ({how_core} · ตัดเมนู ส่วนด้านข้าง ปุ่ม โฆษณา และข่าวอื่นของเว็บ)"
            if plain(url) in locked:
                what += " · เว็บล็อกเนื้อบางส่วนไว้ให้สมาชิก เก็บเฉพาะส่วนที่เปิดให้อ่าน"
            if alts := alt_lines(page_h):
                text += f"\\n\\n{ALT_MARK}\\n" + "\\n".join(alts)
""")
swap("""                Path(tmp).write_bytes(raw_b)
                pages_p, bad = ft.pdf_pages(tmp)
""", """                Path(tmp).write_bytes(raw_b)
                try:
                    pages_p, bad = ft.pdf_pages(tmp)
                except Exception:  # noqa: BLE001  เช่น PDF เข้ารหัส AES ที่ใครก็เปิดอ่านได้ แต่ pypdf ต้องมีโมดูล cryptography: ใช้ pypdfium2 ทั้งฉบับ
                    import pypdfium2
                    n_pages = len(pypdfium2.PdfDocument(tmp))
                    pages_p = [ft.other_reader_page(tmp, n) for n in range(n_pages)]
                    bad = [n for n, x in enumerate(pages_p, 1) if x is None]
""")
# NUL: บางฟอนต์ไทยใน PDF ถอดสระและวรรณยุกต์เป็น \\x00 · ตัวเทียบ (flat) ไม่นับสระและวรรณยุกต์บน/ล่างอยู่แล้ว จึงแค่ทิ้งตัวว่างนี้ ก่อนซ่อมสระอำ
swap("""text, what = "\\n\\n".join(ft.clean_pdf(p) for p in pages_p if p), f"PDF {len(pages_p)} หน้า\"""",
     """text, what = "\\n\\n".join(ft.clean_pdf(p.replace("\\x00", "")) for p in pages_p if p), f"PDF {len(pages_p)} หน้า\"""")
swap("threads, got_page, sub, picks = [], {}, {}, {}\n", "threads, got_page, sub, picks = [], {}, {}, {}\nlocked = set()  # หน้าที่เว็บล็อกเนื้อบางส่วนไว้ให้สมาชิก\n")
swap("""    start, end = one_line(x["คำขึ้นต้น"]), one_line(x["คำปิดท้าย"])
""", """    start, end = one_line(x["คำขึ้นต้น"]), one_line(x["คำปิดท้าย"])
    text, _, alt_part = text.partition(f"\\n\\n{ALT_MARK}\\n")
""")
swap("""        part, cut = text, ["จุดตัดเหลือข้อความน้อยเกินไป จึงเก็บทั้งหน้า"]
""", """        part, cut = text, ["จุดตัดเหลือข้อความน้อยเกินไป จึงเก็บทั้งหน้า"]
    # คำยกที่อยู่ในเนื้อหน้าแต่นอกจุดตัดของ AI: เก็บทั้งหน้าแทนจุดตัด (จุดตัดเป็นแค่ความสะดวก ไม่ใช่เหตุให้ข้อที่จริงตก)
    if part != text and any(quote_gap(f["คำยก"], [part]) and not quote_gap(f["คำยก"], [text])
                            for k in ids for _, f in live[k] if plain(one_line(f["url"])) == plain(url)):
        part, cut = text, ["คำยกอยู่นอกจุดตัด จึงเก็บทั้งหน้า"]
    if alt_part:
        part += f"\\n\\n{ALT_MARK}\\n{alt_part}"
""")
between("if not files and not last:\n", "# ---- ข้อเท็จจริงกิ่ง (รหัส", "")

# ---------------------------------------------------------------- 4. สถานะรายข้อและรายกิ่ง
between("# ---- ข้อเท็จจริงกิ่ง (รหัส", "if len(json.dumps(doc, ensure_ascii=False)", '''# ---- ข้อเท็จจริงกิ่ง (รหัส B<กิ่ง>-<n>) · ตรวจคำยกด้วยตัวตรวจของชุด C (quote_gap) ในไฟล์ต้นฉบับของหน้านั้น


def near(f: dict, texts: list) -> list:
    """ท่อนในหน้าที่น่าจะเป็นที่มาของข้อนี้ (ให้ AI หาคำยกใหม่): ย่อหน้าที่มีตัวเลขหรือคำของข้อนี้มากที่สุด ไม่เกิน 4 ท่อน"""
    want = set(re.findall(r"\\d[\\d.,]*\\d|\\d", f["คำยก"] + " " + f["ข้อความ"])) | {w.casefold() for w in re.findall(r"[^\\W\\d_]{4,}", f["คำยก"])}
    blocks = [one_line(x) for t in texts for x in re.split(r"\\n\\s*\\n", t)]
    blocks = [b[i:i + 900] for b in blocks for i in range(0, len(b), 700)]
    score = [(sum(w in b.casefold() for w in want), -n, b) for n, b in enumerate(blocks)]
    return [b for s, _, b in sorted(score, reverse=True)[:4] if s >= 2]


_MINUS = re.compile(r"(?<![\\w\\d)])[-\u2212\u2013](?=[\\d.])")  # ลบหน้าตัวเลข (ไม่ใช่ช่วงปี 2024-2026 หรือยัติภังค์ในคำ)


def gap_of(q: str, texts: list) -> str:
    """quote_gap + เครื่องหมายลบหน้าตัวเลขต้องตรงด้วย (flat ของกลางทิ้ง - ทุกตัว "-1%" กับ "1%" จึงเคยผ่านสลับกันได้)"""
    signed = lambda s: _MINUS.sub("\u00ac", str(s))  # noqa: E731
    return quote_gap(q, texts) or (quote_gap(signed(q), [signed(x) for x in texts]) and "เครื่องหมายลบหน้าตัวเลขไม่ตรงกับหน้า")


def site_name(f: dict, sid: str) -> str:
    """ชื่อเว็บของหน้าที่อ้าง โผล่ในข้อความ และหน้านั้นไม่ใช่เอกสารต้นตอ = อาจเป็นชื่อสื่อที่ไม่อยู่ในรายชื่อห้ามเอ่ย (เช่น เว็บข่าวท้องถิ่น)"""
    if registry[sid]["ชนิดแหล่ง"] == "ปฐมภูมิ":
        return ""
    labels = [x for x in re.split(r"[.-]", host(registry[sid]["url"])) if len(x) >= 5 and x not in ("status", "online", "media")]
    text_ = f["ข้อความ"].casefold()
    return next((w for x in labels for w in (x, x.removeprefix("the")) if len(w) >= 5 and w in re.sub(r"\\s+", "", text_)), "")


def pass_on(k: str, i: int, f: dict, sid: str, status: str) -> None:
    """ส่งข้อนี้ต่อ · ข้อที่ยังไม่ ตรง ไปให้ 6.1 อ่านต้นฉบับหาคำยกเอง (14 ธ.ค. 6.1 ยืนยันได้ 4 จาก 8 ข้อแบบนี้) · ชื่อสื่อในข้อความ = ไม่ส่ง"""
    if status != "ตรง" and (outlet_of(f["ข้อความ"]) or site_name(f, sid)):
        return
    facts.append({"รหัส": f"B{k[1:]}-{i}", "หัวข้อ": one_line(f["หัวข้อ"]) or "ข้อเท็จจริง", "ข้อความ": one_line(f["ข้อความ"]), "แหล่ง": sid,
                  "คำยก": one_line(f["คำยก"]), "ตรวจคำยก": status, "ชนิด": f["ชนิด"], "กิ่ง": k})


facts, rows = [], []
for k in ids:
    b, mine = got[k], []
    for i, f in live[k]:
        sid, texts = page_of.get(plain(one_line(f["url"])), ("", []))
        if not texts:
            hold(k, i, f, "ดึงหน้าไม่ได้: " + (registry[sid]["ดึง"] if sid else "เกินงบหน้าของงาน"))
            if sid:
                pass_on(k, i, f, sid, "ไม่มีต้นฉบับ")
            continue
        why = gap_of(f["คำยก"], texts)
        if why and plain(one_line(f["url"])) in locked:
            hold(k, i, f, "เว็บล็อกเนื้อส่วนนี้ไว้ให้สมาชิก โปรแกรมจึงตรวจคำยกไม่ได้")
        elif why:
            hold(k, i, f, f"คำยกไม่พบในหน้าที่ดึงมา ({why})", "หาคำยก" if near(f, texts) else "")
            held[-1]["ท่อนในหน้า"] = near(f, texts)
            pass_on(k, i, f, sid, "ไม่พบในต้นฉบับ")
        elif outlet_of(f["ข้อความ"]):
            hold(k, i, f, f"ข้อความมีชื่อสำนักข่าว ({outlet_of(f['ข้อความ'])}) แต่คำยกตรงแล้ว", "เขียนประโยค")
        elif site_name(f, sid):
            hold(k, i, f, f"ข้อความมีชื่อเว็บที่อ้าง ({site_name(f, sid)}) ซึ่งอาจเป็นสื่อข่าว แต่คำยกตรงแล้ว", "เขียนประโยค")
        else:
            pass_on(k, i, f, sid, "ตรง")
            mine.append(f"B{k[1:]}-{i}")
    out_k = [h for h in held if h["กิ่ง"] == k]
    state = ("ตรวจผ่าน" if mine else "พบแต่ตรวจไม่ได้" if out_k else "ยังไม่ได้ตอบ" if k in unanswered
             else "ค้นแล้วไม่พบ" if b["ผล"] == "ไม่พบ" else "ตอบโดยไม่มีหลักฐาน")
    # คำตอบสั้นของ AI พูดรวมข้อที่ยังใช้ไม่ได้ด้วย จึงใช้ต่อเมื่อทุกข้อผ่าน ไม่งั้นเรียงจากข้อที่ผ่านเท่านั้น
    short = one_line(b["คำตอบสั้น"]) if mine and not out_k or state == "ค้นแล้วไม่พบ" else " ".join(f["ข้อความ"] for f in facts if f["รหัส"] in mine)
    if outlet_of(short) or any(site_name({"ข้อความ": short}, page_of[plain(one_line(f["url"]))][0]) for _, f in live[k] if plain(one_line(f["url"])) in page_of):
        short = " ".join(f["ข้อความ"] for f in facts if f["รหัส"] in mine)
    result = b["ผล"] if not out_k else ("ได้บางส่วน" if mine else "ไม่พบ")
    if any(f["กิ่ง"] == k for f in facts) and b["ผล"] != "ไม่พบ":
        result = b["ผล"] if not out_k else "ได้บางส่วน"
    elif not mine:
        result = "ไม่พบ"  # สัญญาไฟล์มี 3 ค่า กล่องหลังจึงไม่เขียนเกิน · ความจริงว่าพบหรือไม่พบ อ่านที่ สถานะหลักฐาน
    gap = one_line(b["ช่องว่าง"])
    if out_k:
        gap = (gap + " · " if gap else "") + f"มี {len(out_k)} ข้อที่พบแล้วแต่ยังตรวจไม่ผ่าน ห้ามเขียนว่าไม่มีข้อมูลเรื่องนี้ และห้ามเขียนเหมือนรู้แล้ว"
    q = next(x for x in chosen if x["รหัส"] == k)
    rows.append({"รหัส": k, "คำถาม": q.get("คำถาม"), "ความต้องการแฝง": q.get("ความต้องการแฝง"), "ผล": result, "สถานะหลักฐาน": state,
                 "คำตอบสั้น": short, "ข้อเท็จจริง": [f["รหัส"] for f in facts if f["กิ่ง"] == k], "คำค้นที่ใช้": b["คำค้นที่ใช้"],
                 "ช่องว่าง": gap, "ตอบแล้วเมื่อ": (q.get("ใบค้น") or {}).get("ตอบแล้วเมื่อ")})
# สั่งใหม่ทั้งงานเหลือกรณีเดียว: ไม่มีข้อไหนผ่าน ไม่มีข้อไหนซ่อมรายข้อได้ และ AI ไม่ได้บอกตรงๆ ว่าค้นแล้วไม่พบ
fixable = [h for h in held if h["ซ่อมด้วย"]]
honest = all(x["สถานะหลักฐาน"] == "ค้นแล้วไม่พบ" and x["คำค้นที่ใช้"] and len(x["ช่องว่าง"]) >= 10 for x in rows)
if not last and not any(f["ตรวจคำยก"] == "ตรง" for f in facts) and not fixable and not honest:
    stop("ยังไม่มีข้อเท็จจริงที่ใช้ได้สักข้อ: " + (" | ".join(f"{h['รหัส']}: {h['เหตุ'][:200]}" for h in held[:6]) or "ไม่มีหลักฐานในคำตอบ")
         + " · ให้หาเอกสารต้นตอที่เปิดอ่านได้ (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่อง) หรือตอบว่าไม่พบพร้อมบอกช่องว่าง", retry=True)
problems = notes + [f"{h['รหัส']}: {h['เหตุ']}" for h in held]
doc = {"ข่าว": code, "หมวด": (trunk or {}).get("หมวด", ""), "แหล่ง": registry, "ข้อเท็จจริง": facts, "กิ่ง": rows,
       "ดึงไม่ได้": [{"url": u, "เหตุ": e} for u, e in fail + skipped],
       **({"โปรแกรมปรับให้": notes} if notes else {}),
       **({"พบแต่ตรวจไม่ได้": [{x: v for x, v in h.items() if x != "ท่อนในหน้า"} for h in held]} if held else {})}
FIX_F = f"_รอซ่อมกิ่ง-{code}.json"  # ใบงานของกล่องซ่อมรายข้อ (มีเฉพาะเมื่อมีข้อที่ซ่อมได้)
''')
swap("mine_names = [FACT_F, MD_F] +", "mine_names = [FACT_F, MD_F, FIX_F] +")
swap("""{"name": f"{code}/{MD_F}", "text": "\\n".join(md)}]""", """{"name": f"{code}/{MD_F}", "text": "\\n".join(md)}]
out += [{"name": f"{code}/{FIX_F}", "json": {"ข่าว": code, "รอซ่อม": fixable}}] if fixable else []""")
swap("## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง (ระบบปรับเป็นทางที่อ้างน้อยกว่าแล้ว)", "## ข้อที่โปรแกรมปรับหรือพักไว้ (ไม่ใช้เขียน)")
dst.write_text(t, encoding="utf-8")
compile(t, str(dst), "exec")
print("เขียนแล้ว", dst.name, len(t.splitlines()), "บรรทัด")
