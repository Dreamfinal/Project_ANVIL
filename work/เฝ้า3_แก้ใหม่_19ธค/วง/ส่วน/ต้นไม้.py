# ==== ต้นไม้ (วงวนเจาะกิ่ง · แบบ 2 · 19 ธ.ค. 2569) · ส่วนนี้ใช้ร่วมกันสี่กล่อง 4.6 4.7 4.8 4.9 · แก้ที่ work/เฝ้า3_แก้ใหม่_19ธค/วง/ส่วน/ต้นไม้.py แล้วรัน สร้าง.py
# คุณTop 14–19 ธ.ค. 2569: เจาะ → หนา → แตกกิ่งในกิ่ง → ตัดกิ่งอ่อน วนจนแตกไม่ได้อีก · ลูกที่เป็นข่าวได้เองเป็นข่าวแยก ไม่รวมกับแม่ · ข้อเล็กที่งอกจากกิ่ง "เติมให้กิ่งแม่หนา"
# แถว ในสมุด = กิ่งที่เป็นข่าวได้เองเท่านั้น · คำถามเล็กมีช่อง เติมให้ = รหัสกิ่งเจ้าของ หรือ TRUNK (ข่าวลำต้น)
# ไม่มีเพดานชั้น รอบ หรือจำนวนกิ่ง · หยุดเมื่อไม่เหลือคำถามที่แข็งแรงและไม่มีกิ่งไหนพร้อมแตก
PER_ROUND = 2  # ขนาดงานของ 4.4 หนึ่งงาน ไม่ใช่เพดานของต้นไม้
FACTS_FULL = 44 * 1024  # ไฟล์ข้อเท็จจริงกิ่งห้ามเกิน 64 KB (สัญญาไฟล์ ข้อ 3) ชุดที่ส่งไปเขียนจึงไม่เกินนี้ ที่เหลือไปชุดถัดไป
TRUNK = "T"
SLOTS = ["เกิดอะไร", "ทำไม", "ฐานเทียบ", "ผลต่อใคร", "ต่อไป"]  # ห้าช่องของข่าวที่อ่านจบแล้วเข้าใจ
NEW, FILLED, SPLIT = "ใหม่", "เติมแล้ว", "แตกแล้ว"  # ขั้นของกิ่ง: ยังไม่ได้ดูว่าขาดช่องไหน → ดูแล้ว → แตกลูกแล้ว
PICK_F, ALL_F, FACT_F, MD_F = f"_กิ่งที่เลือก-{code}.json", f"_กิ่งทั้งหมด-{code}.json", f"_ข้อเท็จจริงกิ่ง-{code}.json", f"ผลกิ่ง-{code}.md"
BOOK_F = f"_ต้นไม้-{code}.เดิม"
MINE = {PICK_F, FACT_F, MD_F, BOOK_F}
num = lambda k: int(str(k)[1:].split("-")[0])  # noqa: E731
root = lambda k: TRUNK if re.fullmatch(r"T\d*", str(k or "")) else str(k or "").split("-")[0]  # noqa: E731  รหัสกิ่งของข้อ (T7 = ลำต้น)
card = json_of(find(f"_แก่นข่าว-{code}.json"), "ใบแก่นข่าว") if find(f"_แก่นข่าว-{code}.json") else {}
t_doc = trunk or {}
_ABSENT = re.compile(r"ไม่ได้ระบุ|ไม่ได้แจกแจง|ไม่ระบุ|ไม่พบ|ไม่ปรากฏ|ไม่ได้บอก|ไม่มีข้อมูล|ไม่แสดง|ยังไม่ทราบ")
_PRICE = re.compile(r"ราคาปิด|ราคาตลาดของ|ข้อมูลปิด")  # กิ่งสำรองที่ตอบด้วยราคาตลาด เป็นงานของ 4.11 4.12 ไม่ใช่ของคนค้นเอกสาร


def ticket(b: dict, t: dict, kind: str, parent: str, fill: str = "") -> dict:
    """คำถามหนึ่งข้อในรูปที่ 4.4 อ่าน (ทาง ค้นเอกสาร + ใบค้น) พร้อมที่มา · fill = เติมให้ใคร ("" = จะเป็นข่าวเอง)"""
    return {"รหัส": b["รหัส"], "คำถาม": one_line(b["คำถาม"]), "ทิศ": b.get("ทิศ", ""), "ความต้องการแฝง": one_line(b.get("ความต้องการแฝง")), "ฐาน": "อนุมาน",
            "ทาง": "ค้นเอกสาร", "เหตุผล": f"{kind}" + (f" ต่อจาก {parent}" if parent else ""), "ใบค้น": t, "ชนิด": kind, "แม่": parent, "เติมให้": fill}


def new_book() -> dict:
    """สมุดเล่มแรก: จาก 4.2 ตัวเต็ม · กิ่ง สำรอง เข้าคิว ไม่ทิ้ง"""
    full = json_of(find(PICK_F), PICK_F)
    born = {b["รหัส"]: b for b in (json_of(find(ALL_F), ALL_F).get("กิ่ง") if find(ALL_F) else []) or []}
    wait = []
    for b in sorted(full.get("กิ่ง") or [], key=lambda b: b.get("อันดับ") or 99):
        s = born.get(b["รหัส"]) or {}
        if b.get("ทาง") == "สำรอง" and one_line(s.get("คำค้น")) and not _PRICE.search(one_line(s.get("ต้นทางที่น่าจะตอบ"))):
            wait.append(ticket(b, {"หาอะไร": b["คำถาม"], "คำค้น": s["คำค้น"], "คำค้นสำรอง": "", "ตอบแล้วเมื่อ": s.get("ใช้ทำอะไร", ""),
                                   "ต้นทางแบบไหน": s.get("ต้นทางที่น่าจะตอบ", ""), "คนอ่านจะทำอะไรต่างไป": s.get("ใช้ทำอะไร", "")}, "สำรอง", "") | {"ชั้น": 1})
    return {"แบบ": 2, "ข่าว": code, "รอบ": 0, "เลือก": full, "แหล่ง": {}, "ข้อเท็จจริง": [], "แถว": [], "ดึงไม่ได้": [], "พักไว้": [], "คิว": wait, "กำลังเจาะ": [],
            "สถานะ": {}, "สาย": {}, "ตัดแล้ว": [], "ลำต้นเพิ่ม": [], "เคยถาม": [b["คำถาม"] for b in born.values()] or [b["คำถาม"] for b in full.get("กิ่ง") or []], "บันทึก": []}


def load_book() -> dict:
    """สมุดแบบเดิม (ก่อน 19 ธ.ค.) เปิดต่อได้: กิ่งที่มีอยู่นับว่าแตกแล้ว คำถามที่ค้างผ่านการคัดแบบใหม่อีกครั้ง"""
    p = find(BOOK_F)
    if not p:
        return new_book()
    book = json_of(p, BOOK_F)
    if book.get("แบบ") != 2:
        kids = {b["รหัส"]: root(b.get("แม่")) for b in [*book["เลือก"]["กิ่ง"], *book["คิว"], *book["กำลังเจาะ"], *({"รหัส": x["กิ่ง"], **x} for x in book.get("ตัดแล้ว") or [])]}
        deep = lambda k, n=1: deep(kids[k], n + 1) if kids.get(k) and n < 99 else n  # noqa: E731
        book.update({"แบบ": 2, "สาย": kids, "ลำต้นเพิ่ม": book.get("ลำต้นเพิ่ม") or [], "ตัดแล้ว": book.get("ตัดแล้ว") or [],
                     "สถานะ": {x["รหัส"]: {"ขั้น": SPLIT, "ช่อง": {}, "ชั้น": deep(x["รหัส"]), "เห็นแล้ว": [f["รหัส"] for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == x["รหัส"]]} for x in book["แถว"]}})
        for b in book["คิว"]:
            b["ชั้น"] = deep(b["รหัส"])
            b.pop("ตรวจแล้ว", None)
    return book


def log(s: str) -> None:
    book["บันทึก"].append(f"รอบ {book['รอบ']} · {s}")


def top_no(book: dict) -> int:
    return max([num(b["รหัส"]) for b in (book["เลือก"].get("กิ่ง") or []) + book["คิว"] + book["กำลังเจาะ"]] + [num(f["รหัส"]) for f in book["ข้อเท็จจริง"]] + [book.get("เลขสูงสุด", 0)])


def add_fact(book: dict, branch: str, f: dict, **more) -> dict:
    n = max([int(x["รหัส"].split("-")[1]) for x in book["ข้อเท็จจริง"] if x["กิ่ง"] == branch] + [0]) + 1
    f = {**f, "รหัส": f"{branch}-{n}", "กิ่ง": branch, **more}
    book["ข้อเท็จจริง"].append(f)
    return f


def same_source(reg: dict, s: dict) -> str:
    """ใส่แหล่งลงทะเบียน (ของกิ่งในสมุด หรือของลำต้น) · หน้าเดียวกันใช้รหัสเดิม"""
    for sid, x in reg.items():
        if x.get("url") == s.get("url") and (x.get("ไฟล์ต้นฉบับ") or []) == (s.get("ไฟล์ต้นฉบับ") or []):
            return sid
    sid = f"S{max([int(k[1:]) for k in reg if re.fullmatch(r'S[0-9]+', k)] + [0]) + 1}"
    reg[sid] = s
    return sid


def fine(k: str) -> list:
    """ข้อที่ใช้ได้ของกิ่ง (คำยกตรง) ไม่นับข้อที่คัดลอกจากแม่มาให้บริบท"""
    return [f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == k and f.get("ตรวจคำยก") == "ตรง" and not f.get("คัดลอกจาก")]


def unsent() -> list:
    done = set(book.get("ส่งแล้ว") or [])
    return [x["รหัส"] for x in book["แถว"] if x["รหัส"] not in done]


def owners() -> list:
    """ข่าวที่ยังรับของเติมได้: กิ่งที่เป็นข่าวและยังไม่ได้ส่งไปเขียน + ลำต้น (ส่งไปกับชุดแรก หลังจากนั้นเติมไม่ได้)"""
    return ([] if book.get("ชุด") else [TRUNK]) + [k for k in unsent() if fine(k)]


def owner_for(k: str, want: str = "") -> str:
    """เจ้าของที่จะรับของเติมจากกิ่ง k: ที่ AI เลือก (ถ้าอยู่ในรายการ) → แม่ที่ใกล้สุดซึ่งยังรับได้ → ลำต้น → "" (ไม่มีใครรับแล้ว)"""
    can = [x for x in owners() if x != k]
    if want in can:
        return want
    at, seen = book["สาย"].get(k, ""), {k}
    while at and at not in can and at not in seen:
        seen.add(at)
        at = book["สาย"].get(at, "")
    return at if at in can else TRUNK if TRUNK in can else ""


def waiting(k: str) -> list:
    """งานที่ยังค้างและจะกลับมาหาเจ้าของ k: ของเติมของ k และคำถามที่งอกจาก k ซึ่งอาจกลายเป็นของเติม"""
    return [b for b in book["คิว"] + book["กำลังเจาะ"] if (b.get("เติมให้") or root(b.get("แม่")) or TRUNK) == k]


def unseen(k: str) -> list:
    """ข้อที่กิ่งนี้ได้มาหลังจากแตกลูกครั้งก่อน · ลำต้น = ข้อ T ที่เติมในวง (ชุดเดิมของลำต้น 4.1 ใช้แตกไปแล้ว)"""
    if k == TRUNK:
        old = set(book.get("ลำต้นเห็นแล้ว") or [])
        return [{**f, "กิ่ง": TRUNK} for f in t_doc.get("ข้อเท็จจริง") or [] if f["รหัส"] in book["ลำต้นเพิ่ม"] and f["รหัส"] not in old]
    old = set(book["สถานะ"][k].get("เห็นแล้ว") or [])
    return [f for f in fine(k) if f["รหัส"] not in old]


def to_fill() -> list:
    """กิ่งใหม่ที่ยังไม่ได้ดูว่าขาดช่องไหน"""
    return [k for k in unsent() if fine(k) and book["สถานะ"][k]["ขั้น"] == NEW]


def to_split() -> list:
    """กิ่งที่หนาแล้ว พร้อมแตกลูก: ดูช่องครบ ไม่มีงานค้างของตัวเอง และมีข้อที่ยังไม่เคยใช้แตก (ไม่แตกซ้ำจากความรู้ชุดเดิม)"""
    trunk_ready = [TRUNK] if not waiting(TRUNK) and unseen(TRUNK) else []  # ลำต้นที่หนาขึ้นจากของเติม แตกกิ่งชั้นแรกได้อีก
    return trunk_ready + [x["รหัส"] for x in book["แถว"] if fine(x["รหัส"]) and book["สถานะ"][x["รหัส"]]["ขั้น"] != NEW and not book["สถานะ"][x["รหัส"]].get("ขาดบริบท") and not waiting(x["รหัส"]) and unseen(x["รหัส"])]


def close_slot(b: dict, why: str) -> None:
    """ช่องที่ขาดของเจ้าของได้ผลแล้ว (พอ หรือค้นแล้วไม่พบ) จะได้ไม่ถามช่องเดิมด้วยถ้อยคำใหม่ไม่รู้จบ"""
    s = book["สถานะ"].get(b.get("เติมให้"))
    if s and b.get("ช่อง"):
        s["ช่อง"][b["ช่อง"]] = why


def take_in(to: str, facts: list, short: str = "", found: list = ()) -> list:
    """เติมข้อเข้าเจ้าของ: กิ่ง = ข้อของกิ่งนั้น · ลำต้น = ข้อ T ใหม่ในไฟล์ข้อเท็จจริงลำต้น (5.1 5.2 และเฝ้า 4 อ่านไฟล์นั้นอยู่แล้ว) · คืนรหัสใหม่"""
    got = []
    for f in facts:
        if to != TRUNK:
            got.append(add_fact(book, to, {k: v for k, v in f.items() if k not in ("รหัส", "กิ่ง", "รอบ", "คัดลอกจาก")}, รอบ=book["รอบ"], เติมจาก=f["รหัส"])["รหัส"])
            continue
        n = max([int(x["รหัส"][1:]) for x in t_doc["ข้อเท็จจริง"]] + [0]) + 1
        s = {k: v for k, v in (book["แหล่ง"].get(f["แหล่ง"]) or {}).items() if k != "กิ่ง"}
        t_doc["ข้อเท็จจริง"].append({"รหัส": f"T{n}", **{k: f.get(k, "") for k in ("หัวข้อ", "ข้อความ")}, "แหล่ง": same_source(t_doc["แหล่ง"], s) if s else "",
                                     "คำยก": f["คำยก"], "ตรวจคำยก": f["ตรวจคำยก"], "ชนิด": f.get("ชนิด") or "ข้อเท็จจริง"})
        book["ลำต้นเพิ่ม"].append(f"T{n}")
        got.append(f"T{n}")
    row = next((x for x in book["แถว"] if x["รหัส"] == to), None)
    if row and got:
        row["คำตอบสั้น"] = one_line(f"{row.get('คำตอบสั้น') or ''} {short}")
        row["คำค้นที่ใช้"] = [*(row.get("คำค้นที่ใช้") or []), *found]
    return got


def drop_branch(k: str, why: str) -> None:
    """เอากิ่งออกจากสมุด · กิ่งชั้นแรกคงอยู่ในใบที่เลือกเป็น ตัด (กล่องหลังใช้บอกเหตุ)"""
    b = next((x for x in book["เลือก"]["กิ่ง"] if x["รหัส"] == k), None)
    if b and b.get("แม่"):
        book["เลือก"]["กิ่ง"].remove(b)
    elif b:
        b.update({"ทาง": "ตัด", "เหตุผล": why})
        for x in ("ใบค้น", "ใช้ข้อมูล"):
            b.pop(x, None)
    book["แถว"] = [x for x in book["แถว"] if x["รหัส"] != k]
    book["ข้อเท็จจริง"] = [f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] != k]
    book["พักไว้"] = [h for h in book["พักไว้"] if h["กิ่ง"] != k]
    book["สถานะ"].pop(k, None)
    book["เลขสูงสุด"] = max(book.get("เลขสูงสุด", 0), num(k))


def fold_thin() -> None:
    """ก่อนส่ง: กิ่งที่มีเรื่องของตัวเองแต่อ่านเดี่ยวแล้วยังไม่รู้เรื่อง เติมจนหมดทางแล้วก็ยังขาด → ข้อของมันไปเติมเจ้าของ · ไม่มีใครรับ = ตัด ไม่ส่งเป็นข่าว"""
    for k in [k for k in unsent() if book["สถานะ"].get(k, {}).get("ขาดบริบท") and not waiting(k) and k not in to_fill()]:
        to, facts = owner_for(k), fine(k)
        if to:
            row = next(x for x in book["แถว"] if x["รหัส"] == k)
            got = take_in(to, facts, row.get("คำตอบสั้น") or "", row.get("คำค้นที่ใช้") or [])
            log(f"{k} อ่านเดี่ยวไม่รู้เรื่อง เติมให้ {to}: {', '.join(got)}")
        else:
            log(f"ตัด {k}: อ่านเดี่ยวไม่รู้เรื่อง และไม่มีข่าวที่ยังรับของเติมได้")
        book["ตัดแล้ว"].append({"กิ่ง": k, "แม่": book["สาย"].get(k, ""), "เหตุ": f"เติมให้ {to}" if to else "อ่านเดี่ยวไม่รู้เรื่อง", "ข้อเท็จจริง": facts, "เติมแล้ว": bool(to)})
        drop_branch(k, f"เติมให้ {'ลำต้น' if to == TRUNK else to}" if to else "อ่านเดี่ยวไม่รู้เรื่อง")


def final_files(only=None) -> list:
    """สามไฟล์ที่ 4.11 4.13 5.1 5.2 และเฝ้า 4 อ่าน รูปเดิมทุกช่อง · only = เฉพาะกิ่งของชุดนี้ (None = ทุกกิ่งที่ยังไม่ส่ง)"""
    mine = [k for k in unsent() if only is None or k in only]
    rows = [x for x in book["แถว"] if x["รหัส"] in mine]
    facts = [{k: v for k, v in f.items() if k not in ("รอบ", "เติมจาก")} for f in sorted(book["ข้อเท็จจริง"], key=lambda f: (num(f["รหัส"]), int(f["รหัส"].split("-")[1]))) if f["กิ่ง"] in mine]
    used = {f["แหล่ง"] for f in facts}
    reg = {k: s for k, s in book["แหล่ง"].items() if k in used}
    for x in rows:
        x["ข้อเท็จจริง"] = [f["รหัส"] for f in facts if f["กิ่ง"] == x["รหัส"]]
    doc = {"ข่าว": code, "หมวด": t_doc.get("หมวด", ""), "แหล่ง": reg, "ข้อเท็จจริง": facts, "กิ่ง": rows, "ดึงไม่ได้": book["ดึงไม่ได้"]}
    if hold_ := [h for h in book["พักไว้"] if h["กิ่ง"] in mine]:
        doc["พบแต่ตรวจไม่ได้"] = hold_
    cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
    md = [f"# ผลกิ่ง — {code}", "", f"- กิ่งที่ค้น: {', '.join(x['รหัส'] for x in rows) or 'ไม่มี'} · ข้อเท็จจริง {len(facts)} ข้อ (ตรวจคำยกตรง {sum(f['ตรวจคำยก'] == 'ตรง' for f in facts)} ข้อ)", ""]
    for x in rows:
        of = [f for f in facts if f["กิ่ง"] == x["รหัส"]]
        md += [f"## กิ่ง {x['รหัส']} · {cell(x['คำถาม'])}", "", f"- ผล: {x['ผล']} · ความต้องการของคนอ่าน: {cell(x.get('ความต้องการแฝง'))}", f"- คำตอบสั้น: {cell(x.get('คำตอบสั้น')) or '-'}", ""]
        if of:
            md += ["| รหัส | หัวข้อ | ข้อความ | คำยกจากเอกสาร | ตรวจคำยก | แหล่ง |", "|---|---|---|---|---|---|",
                   *[f"| {f['รหัส']} | {cell(f.get('หัวข้อ'))} | {cell(f['ข้อความ'])} | {cell(f['คำยก'])} | {f['ตรวจคำยก']} | {f['แหล่ง']} |" for f in of], ""]
        md += [f"- ช่องว่างที่ห้ามเขียนเกิน: {cell(x.get('ช่องว่าง')) or '-'}", f"- คำค้นที่ใช้: {cell(' · '.join(x.get('คำค้นที่ใช้') or [])) or '-'}", ""]
    md += ["## ทะเบียนแหล่ง", "", "| แหล่ง | ผู้ออกเอกสาร | ชื่อเอกสาร | วันที่เผยแพร่ | ไฟล์ต้นฉบับ |", "|---|---|---|---|---|",
           *[f"| {k} | {cell(s.get('ผู้ออกเอกสาร'))} | {cell(s.get('ชื่อเอกสาร'))} | {s.get('วันที่เผยแพร่') or '-'} | {' '.join(f'[{n}]({n})' for n in s.get('ไฟล์ต้นฉบับ') or []) or 'ดึงไม่ได้'} |" for k, s in reg.items()], "",
           "## ไฟล์ที่ส่งต่อ", "", f"- ข้อเท็จจริงกิ่งสำหรับโปรแกรม: [{FACT_F}]({FACT_F})", ""]
    later = {x["รหัส"] for x in book["แถว"]} - set(mine)  # ส่งไปแล้ว หรือไปชุดหลัง
    sheet = {**book["เลือก"], "กิ่ง": [b for b in book["เลือก"]["กิ่ง"] if b["รหัส"] not in later]}
    if book.get("ชุด"):  # ชุดที่สองเป็นต้นไป: เฉพาะกิ่งใหม่ · ราคาวัดไปแล้วในชุดแรก
        sheet["กิ่ง"] = [b for b in sheet["กิ่ง"] if b["รหัส"] in mine]
    order = [k for k in book["เลือก"].get("ลำดับ") or [] if any(b["รหัส"] == k and b.get("ทาง") != "ตัด" for b in sheet["กิ่ง"])]
    sheet["ลำดับ"] = order + [k for k in mine if k not in order]
    sheet["ทางค้นเอกสาร"] = "ค้น" if any(b.get("ทาง") == "ค้นเอกสาร" for b in sheet["กิ่ง"]) else "ข้าม"
    if book.get("ชุด"):
        sheet["ทางวัดราคา"] = "ข้าม"
    return [{"name": f"{code}/{PICK_F}", "json": sheet}, {"name": f"{code}/{FACT_F}", "json": doc}, {"name": f"{code}/{MD_F}", "text": "\n".join(md)}]


def rest() -> list:
    """ไฟล์อื่นของชิ้นส่งต่อตรงทุกไบต์ · สามไฟล์ของกิ่ง สมุด ใบซ่อม และสำเนาเก่าของมันไม่ส่งต่อ (ของทุกรอบอยู่ในสมุดแล้ว) · ไฟล์ข้อเท็จจริงลำต้นเขียนใหม่เมื่อมีของเติม"""
    old = re.compile(r"แนบจากงานก่อน/(?:_กิ่งที่เลือก|_ข้อเท็จจริงกิ่ง|ผลกิ่ง)-")
    grown = bool(book["ลำต้นเพิ่ม"]) and facts_p
    keep = [f for f in keep_all([]) if rel[f["from"]] not in MINE and not old.match(rel[f["from"]]) and not Path(f["from"]).name.startswith(("_รอซ่อมกิ่ง-", "_ซ่อมกิ่ง-")) and not (grown and f["from"] == facts_p)]
    return keep + ([{"name": f"{code}/{rel[facts_p]}", "json": t_doc}] if grown else [])


def book_file() -> dict:
    return {"name": f"{code}/{BOOK_F}", "text": json.dumps(book, ensure_ascii=False, indent=1) + "\n"}


def known_lines() -> list:
    return [f"- {f['รหัส']} {one_line(f['ข้อความ'])}" for f in t_doc.get("ข้อเท็จจริง") or []] + [f"- {f['รหัส']} {one_line(f['ข้อความ'])}" for x in book["แถว"] for f in fine(x["รหัส"])]


def owner_lines() -> list:
    """รายการข่าวที่รับของเติมได้ ให้ AI เลือก"""
    q = {x["รหัส"]: x["คำถาม"] for x in book["แถว"]}
    return [f"- T ข่าวหลัก: {one_line(card.get('แก่น'))}" if k == TRUNK else f"- {k} {one_line(q[k])}" for k in owners()]
