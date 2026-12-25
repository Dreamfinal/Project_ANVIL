
# ==== กล่อง 4.8 "คัดคำถาม": ตัดคำถามที่อ่อนหรือซ้ำกับข่าวที่เคยทำ ก่อนเสีย token เจาะ → เลือกข้อที่จะเจาะรอบถัดไป → ส่งกิ่งออกเป็นชุด
# คุณTop 17 ธ.ค. 2569: แตกไปเรื่อยๆ ก่อน แล้วค่อยตัดกิ่งที่ไม่แข็งแรง ห้ามจำกัดจำนวนตั้งแต่แรก · เช็กซ้ำกับข่าวที่เคยขึ้นเว็บ ก่อนเจาะ
# ไม่มีเพดาน: หยุดเมื่อคิวว่างและไม่มีกิ่งพร้อมแตก · คำถามทุกข้อถูกจัดเป็น ข่าวใหม่ / เติมให้ใคร / ตัด ก่อนเสีย token เจาะ (คุณTop 18–19 ธ.ค.)
GROW, MORE, SHIP, DONE = "ยังโต", "แตกต่อ", "สุดกิ่ง", "จบแล้ว"  # ไปเจาะ · กลับไป 4.7 (คิวหมดแต่มีกิ่งที่หนาพอจะแตก) · ไปเขียนข่าวและวนกลับมากล่องนี้ · จบต้นไม้
NOTE, KEEP_DAYS, SHOW = "ข่าวกิ่งที่ทำแล้ว v2", 7, 30  # ยื่นให้ AI เทียบเฉพาะข่าวที่คำใกล้กันที่สุด
NOTE_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[([^\]]+)\] (.*)$")
NOTE_MORE = tuple(f"{NOTE} · {n}" for n in (2, 3, 4))  # แผ่นต่อ ติดกี่แผ่นก็ได้ แผ่นแรกต้องมี
NOTE_CAP = 180_000  # ตัวอักษรต่อแผ่น · ANVIL เก็บได้ 200,000 เกินแล้วตัดท้ายทิ้งไม่เตือน (18 ธ.ค. 05:20 สมุดของ v2 หยุดจำเพราะแบบนี้)
STATUS = "สถานะความจำ: "
BARREN = 2    # กิ่งที่ลูกเจาะแล้วตายครบเท่านี้โดยไม่มีลูกรอด = หมดแรง ลูกที่ยังรอในคิวตกตาม
WARN_EVERY = 15  # รอบ: แค่จดเตือนให้คนเห็นว่าต้นไม้โตนาน ไม่หยุดต้นไม้
if not find(BOOK_F):
    stop(f"ข่าว {code}: ไม่มีสมุดต้นไม้ ({BOOK_F}) กล่องนี้รับต่อจาก 4.7 เท่านั้น")
book = load_book()
try:
    notes_ = json.loads((job / "ports.json").read_text(encoding="utf-8-sig")).get("notes") or {}
except (OSError, ValueError):
    notes_ = {}
if not (notes_.get(NOTE) or {}).get("file"):
    stop(f"กล่องนี้ยังไม่ได้ติด Note \"{NOTE}\" · ไม่มี Note นี้ก็เช็กข่าวที่เคยทำไม่ได้")
now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).replace(tzinfo=None)
sheets = []  # [{"path", "head", "rows": [(เวลา, รหัส, ข้อความ, ทั้งบรรทัด)], "was"}] เฉพาะข่าวไม่เกิน KEEP_DAYS วัน
for name_ in (NOTE, *NOTE_MORE):
    if name_ not in notes_:
        continue
    if not notes_[name_].get("file") or not notes_[name_].get("editable"):
        stop(f"Note \"{name_}\" ติดอยู่แต่ไม่ใช่แบบให้โปรแกรมอ่านและเขียน · จดข่าวที่ทำแล้วไม่ได้")
    was = (job / notes_[name_]["file"]).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    s_ = {"path": job / notes_[name_]["file"], "head": [], "rows": [], "was": was}
    for ln in was.splitlines():
        m = NOTE_LINE.match(ln)
        if not m:
            s_["head"].append(ln)
        elif now - datetime.datetime.strptime(m[1], "%Y-%m-%d %H:%M") <= datetime.timedelta(days=KEEP_DAYS):
            s_["rows"].append((m[1], m[2], m[3], ln))
    sheets.append(s_)
past = sorted((r[:3] for s_ in sheets for r in s_["rows"]), key=lambda r: r[0])  # [(เวลา, รหัส, ข้อความ)]


def sheet_size(s: dict) -> int:
    return sum(len(x) + 1 for x in s["head"]) + sum(len(r[3]) + 1 for r in s["rows"])


def remember(lines: list) -> str:
    """จดลงแผ่นที่ว่างสุด · เต็มทุกแผ่น = ทิ้งข่าวเก่าสุดก่อน ไม่ใช่ทิ้งของใหม่ · คืนข้อความเตือนเมื่อต้องทิ้งก่อนครบ KEEP_DAYS ("" = ไม่ได้ทิ้ง)"""
    mark = next((m for x in sheets[0]["head"] if (m := re.search(r"ทิ้งก่อนเวลาสะสม (\d+) เรื่อง", x))), None)
    total, lost = int(mark[1]) if mark else 0, 0
    sheets[0]["head"] = [x for x in sheets[0]["head"] if not x.startswith(STATUS)]
    mine = {NOTE_LINE.match(x)[2] for x in lines}
    for s in sheets:
        s["rows"] = [r for r in s["rows"] if r[1] not in mine]
    add = [(*NOTE_LINE.match(x).groups(), x) for x in lines]
    for s in sheets:  # แผ่นที่ล้นอยู่ก่อน: ยกเรื่องเก่าสุดออกไปวางแผ่นที่ว่าง (ปล่อยไว้ ANVIL ตัดท้ายแผ่นซึ่งเป็นเรื่องใหม่สุด)
        while s["rows"] and sheet_size(s) + 300 > NOTE_CAP:  # 300 = ที่ของบรรทัดสถานะ
            add.append(s["rows"].pop(0))
    for r in sorted(add, key=lambda r: r[0], reverse=True):  # ใหม่ก่อน: ที่ไม่พอ เรื่องเก่าสุดเป็นตัวที่หลุด
        while sheet_size(s := min(sheets, key=sheet_size)) + len(r[3]) + 301 > NOTE_CAP:
            full = [x for x in sheets if x["rows"]]
            if not full:
                stop(f"Note \"{NOTE}\" เต็มด้วยข้อความที่ไม่ใช่รายการข่าว ลบข้อความที่วางไว้ก่อน")
            oldest = min(full, key=lambda x: x["rows"][0][0])
            if oldest["rows"][0][0] >= r[0]:
                s = None
                break
            oldest["rows"].pop(0)
            lost += 1
        if s is None:
            lost += 1
            continue
        s["rows"].append(r)
        s["rows"].sort(key=lambda r: r[0])
    rows = [r for s in sheets for r in s["rows"]]
    if rows:
        sheets[0]["head"].append(f"{STATUS}จำได้ {len(rows)} เรื่อง ตั้งแต่ {min(r[0] for r in rows)} · {len(sheets)} แผ่น เต็มสุด {max(map(sheet_size, sheets)) * 100 // NOTE_CAP}% · ทิ้งก่อนเวลาสะสม {total + lost} เรื่อง")
    for s in sheets:
        text = "\n".join([*s["head"], *(r[3] for r in s["rows"])]).rstrip("\n") + "\n"
        if text != s["was"]:
            s["path"].write_text(text, encoding="utf-8")
    return f"สมุดข่าวที่ทำแล้วเต็ม ทิ้งเรื่องเก่าสุด {lost} เรื่องก่อนครบ {KEEP_DAYS} วัน · ติด Note เพิ่มหนึ่งแผ่น" if lost else ""


def grams(s: str) -> set:
    s = "".join(ch for ch in s if ch.isalnum()).lower()
    return {s[i:i + 4] for i in range(max(1, len(s) - 3))}


def tidy() -> None:
    """ลูกตกตามแม่ · ของเติมอยู่หรือไปตามเจ้าของ · กิ่งที่หมดแรง (ลูกที่ตั้งใจให้เป็นข่าวตายครบ BARREN ไม่มีประโยชน์สักข้อ) ลูกที่เหลือตกตาม"""
    alive = {TRUNK} | {x["รหัส"] for x in book["แถว"]}
    died, lived = {}, {root(b["แม่"]) for b in book["เลือก"]["กิ่ง"] if b.get("แม่")}
    for x in book["ตัดแล้ว"]:
        if x.get("แม่") and x.get("ชนิด") not in ("เติม", "ล้ม"):
            if x.get("เติมแล้ว"):
                lived.add(root(x["แม่"]))
            else:
                died[root(x["แม่"])] = died.get(root(x["แม่"]), 0) + 1
    tired = {k for k, n in died.items() if n >= BARREN and k not in lived}
    keep, can = [], owners()
    for b in book["คิว"]:
        if b["เติมให้"]:
            if b["เติมให้"] not in can:
                b["เติมให้"] = owner_for(b["รหัส"])
            if b["เติมให้"]:
                keep.append(b)
            else:
                log(f"ไม่เจาะ {b['รหัส']} (ไม่มีข่าวที่ยังรับของเติมได้): {b['คำถาม']}")
            continue
        if b["แม่"] and root(b["แม่"]) not in alive:
            log(f"ไม่เจาะ {b['รหัส']} (กิ่งแม่ {root(b['แม่'])} ไม่อยู่แล้ว): {b['คำถาม']}")
            continue
        if b["แม่"] and root(b["แม่"]) in tired:
            log(f"ไม่เจาะ {b['รหัส']} (กิ่งแม่ {root(b['แม่'])} หมดแรง ลูกตาย {died[root(b['แม่'])]}): {b['คำถาม']}")
            continue
        keep.append(b)
    book["คิว"] = keep
    fold_thin()


def weigh(k: str) -> int:
    return len(json.dumps([f for f in book["ข้อเท็จจริง"] if f["กิ่ง"] == k], ensure_ascii=False, indent=2).encode("utf-8"))


def batch(ks: list) -> list:
    """กิ่งของชุดนี้ ไม่เกิน FACTS_FULL · กิ่งเดียวที่ใหญ่กว่านั้นไปคนเดียว"""
    out, size = [], 0
    for k in ks:
        if out and size + weigh(k) > FACTS_FULL:
            break
        out.append(k)
        size += weigh(k)
    return out


def next_dig() -> list:
    """สองที่ต่อรอบ: ที่หนึ่งของเติม อีกที่ของข่าวใหม่หรือกิ่งสำรอง ตื้นก่อนลึก · ฝั่งไหนว่างยกที่ให้อีกฝั่ง"""
    at = {b["รหัส"]: i for i, b in enumerate(book["คิว"])}
    fill = sorted((b for b in book["คิว"] if b["เติมให้"]), key=lambda b: (b["เติมให้"] != TRUNK, b.get("ชั้น", 1), num(b["เติมให้"]) if b["เติมให้"] != TRUNK else 0, at[b["รหัส"]]))
    story = sorted((b for b in book["คิว"] if not b["เติมให้"]), key=lambda b: (b.get("ชั้น", 1), b.get("อ้อม", False), at[b["รหัส"]]))
    half = PER_ROUND // 2
    a = fill[:max(half, PER_ROUND - len(story))]
    return a + story[:PER_ROUND - len(a)]


def decide() -> dict:
    """คิวยังมี = เจาะต่อ · คิวหมดแต่มีกิ่งพร้อมแตก = กลับ 4.7 · ไม่เหลืองาน หรือกิ่งที่โตเสร็จแล้วรวมกันเต็มชุด = ส่งไปเขียนทีละชุด · ไม่เหลืออะไร = จบ"""
    ready = set(to_fill() + to_split())
    ripe = [k for k in unsent() if fine(k) and k not in ready and not waiting(k) and not book["สถานะ"][k].get("ขาดบริบท")]  # โตเสร็จแล้ว ไม่มีอะไรจะกลับมาเติมอีก
    full = sum(map(weigh, ripe)) > FACTS_FULL and (book.get("ชุด") or not waiting(TRUNK))  # ลำต้นไปกับชุดแรก จึงต้องไม่มีของเติมลำต้นค้าง
    if book["คิว"] and not full:
        pick = next_dig()
        book["คิว"] = [b for b in book["คิว"] if b not in pick]
        book["กำลังเจาะ"] = pick
        if book["รอบ"] and book["รอบ"] % WARN_EVERY == 0:
            log(f"เตือน: ต้นไม้โตมา {book['รอบ']} รอบแล้ว ยังเหลือคิว {len(book['คิว'])}")
        facts = [one_line(f["ข้อความ"]) for x in book["แถว"] for f in fine(x["รหัส"])]
        sheet = {**{k: v for k, v in book["เลือก"].items() if k not in ("กิ่ง", "ลำดับ", "ตกหล่น")}, "ทางค้นเอกสาร": "ค้น", "ลำดับ": [b["รหัส"] for b in pick],
                 "กิ่ง": [{**{k: v for k, v in b.items() if k != "ตรวจแล้ว"}, "อันดับ": i, "ใบค้น": {**b["ใบค้น"], "รู้แล้วไม่ต้องค้น": facts}} for i, b in enumerate(pick, 1)]}
        print(f"ข่าว {code} → {GROW} · รอบถัดไปเจาะ " + " · ".join(f"{b['รหัส']}" + (f" (เติม {b['เติมให้']})" if b["เติมให้"] else "") for b in pick) + f" · คิวเหลือ {len(book['คิว'])}")
        return {"port": GROW, "files": rest() + [{"name": f"{code}/{PICK_F}", "json": sheet}, book_file()]}
    if ready and not full:
        print(f"ข่าว {code} → {MORE} · กิ่งที่พร้อม {', '.join(sorted(ready))}")
        return {"port": MORE, "files": rest() + final_files() + [book_file()]}
    has = batch(ripe if full else [k for k in unsent() if fine(k)])
    if has or not book.get("ชุด"):
        first = not book.get("ชุด")
        new = has + ([k for k in unsent() if not fine(k)] if first else [])  # กิ่งชั้นแรกที่เจาะแล้วไม่พบ ไปกับชุดแรก บอกช่องว่าง
        files = rest() + final_files(set(new))
        book["ส่งแล้ว"], book["ชุด"] = (book.get("ส่งแล้ว") or []) + new, (book.get("ชุด") or 0) + 1
        log(f"ส่งชุดที่ {book['ชุด']} ไปเขียน: {', '.join(has) or 'ลำต้นอย่างเดียว'} · คิวเหลือ {len(book['คิว'])}")
        stamp, rows = f"{now:%Y-%m-%d %H:%M}", {x["รหัส"]: x for x in book["แถว"]}
        lines = ([f"- {stamp} [{code}] {one_line(card.get('แก่น'))[:300]}"] if first and one_line(card.get("แก่น")) else []) + \
                [f"- {stamp} [{code}-{k}] {one_line(rows[k]['คำถาม'])} :: {one_line(rows[k].get('คำตอบสั้น'))[:200]}" for k in has]
        if lines and (warn := remember(lines)):
            log(warn)
            print(warn)
        print(f"ข่าว {code} → {SHIP} ชุดที่ {book['ชุด']} · กิ่ง {', '.join(has) or '-'} · ลำต้นได้ของเติม {len(book['ลำต้นเพิ่ม'])} ข้อ · คิวเหลือ {len(book['คิว'])}")
        return {"port": SHIP, "files": files + [book_file()], "note": f"ส่งชุดที่ {book['ชุด']} ไปเขียน · คิวเหลือ {len(book['คิว'])}"}
    log(f"จบต้นไม้: ไม่เหลือคำถามที่แข็งแรง · ส่งไปทั้งหมด {book['ชุด']} ชุด {len(book['ส่งแล้ว'])} กิ่ง")
    print(f"ข่าว {code} → {DONE} · เจาะทั้งหมด {book['รอบ']} รอบ · ส่ง {book['ชุด']} ชุด")
    return {"port": DONE, "files": rest() + final_files() + [book_file()], "note": f"ต้นไม้หยุดโตเอง หลัง {book['รอบ']} รอบ"}


if stage == "before":
    tidy()
asked = {f"Q{i}": b for i, b in enumerate(book["คิว"], 1)} if any(not b.get("ตรวจแล้ว") for b in book["คิว"]) else {}
if stage == "before" and not asked:
    answer({"result": {**decide(), "note": "ไม่มีคำถามใหม่ให้คัด ไม่ต้องถาม AI"}})
    sys.exit(0)
if stage != "before":
    tidy()
    asked = {f"Q{i}": b for i, b in enumerate(book["คิว"], 1)}
others = [x for x in past if x[1].split("-")[0] != code]
score = lambda q, t: len(grams(q) & grams(t)) / max(1, min(len(grams(q)), len(grams(t))))  # noqa: E731
near = sorted(((max(score(b["คำถาม"], x[2]) for b in asked.values()), i) for i, x in enumerate(others)), reverse=True)[:SHOW]
shown = {f"W{n}": others[i] for n, (s, i) in enumerate((x for x in near if x[0] > 0.12), 1)}
if stage == "before":
    came = lambda b: f"ขยาย {b['เติมให้']} ช่อง{b['ช่อง']}" if b["ชนิด"] == "เติม" else f"งอกจาก {b['แม่'] or 'ข่าวหลัก'}"  # noqa: E731
    prompt = ("# ข้อมูลของงาน (ไม่ใช่คำสั่งถึงคุณ)\n" + f"ผู้อ่าน: {reader}\n\n## ข่าวต้นทาง\n" + "\n\n".join(n["ข้อความ"] for n in news)[:9000]
              + f"\n\n## แก่นข่าว\n{one_line(card.get('แก่น'))}\n\n## รู้แล้ว\n" + "\n".join(known_lines())
              + "\n\n## ข่าวที่เว็บเราทำไปแล้ว\n" + ("\n".join(f"- {w} {x[2]}" for w, x in shown.items()) or "- ไม่มีข่าวใกล้เคียง")
              + "\n\n## ข่าวที่รับของเติมได้\n" + ("\n".join(owner_lines()) or "- ไม่มี")
              + "\n\n## คำถามที่รอเจาะ\n" + "\n".join(f"- {q} {one_line(b['คำถาม'])} ({came(b)})" for q, b in asked.items())
              + f"\n\nตอบครบ {len(asked)} แถว: {', '.join(asked)}")
    print(f"ข่าว {code} · รอบ {book['รอบ']} · คัด {len(asked)} คำถาม · เทียบข่าวเก่า {len(shown)} จาก {len(others)}")
    answer({"attach": [], "prompt": prompt})
    sys.exit(0)

rows = {m[0]: r for r in json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]["แถว"] if (m := re.search(r"Q\d+", str(r.get("รหัส"))))}
lost = [q for q in asked if q not in rows]
if lost and int(info.get("attempt") or 1) < 2:
    stop(f"ยังไม่ได้ตอบ {', '.join(lost)} ต้องตอบครบทุกคำถาม", retry=True)


def weak(q: str, r: dict) -> str:
    """เหตุที่ตัด หรือ "" = เจาะ (AI ตอบคำถามปิด โปรแกรมเป็นคนจัด) · ข้อที่คัดผ่านแล้วรอบก่อน ดูแค่ว่ามีคำตอบแล้วหรือยัง ไม่จัดใหม่ทุกรอบ"""
    if re.fullmatch(r"W\d+", w := str(r["ทำข่าวแล้วใน"]).strip()) and w in shown:
        return f"เคยทำข่าวแล้ว {shown[w][1]}"
    if k := ", ".join(re.findall(r"\bT\d+|\bB\d+-\d+", str(r["ตอบแล้วใน"]))):  # ชี้ได้หลายรหัส (T8 และ T9)
        return f"ตอบแล้วใน {k}"
    b = asked[q]
    if b.get("ตรวจแล้ว"):
        return ""
    own = r["มีเรื่องของตัวเอง"] != "ไม่มี" and r["คนไม่ได้อ่านข่าวแม่อยากอ่านไหม"] == "อยากอ่าน"
    if r["เรื่องของข่าวนี้ไหม"] != "ใช่" and not own:  # ข่าวที่ยืนเองได้ไม่ต้องวนกลับมาอธิบายเหตุการณ์เดิม (กิ่งในกิ่งเป็นข่าวของตัวเอง)
        return "คนละเรื่อง"
    if r["มีคำตอบเผยแพร่แล้วไหม"] != "น่าจะมี":
        return "ยังไม่มีใครเปิดเผยคำตอบ"
    if r["ผู้อ่านได้อะไร"] == "แค่รายละเอียดปลีกย่อย":
        return "แค่รายละเอียดปลีกย่อย"
    if b["ชนิด"] == "เติม":  # 4.7 ขอมาเพราะข่าวนั้นขาดช่องนี้ เจ้าของรู้แล้ว
        return ""
    if own:
        b["เติมให้"] = ""
        return ""
    if r["เติมช่อง"] not in SLOTS:
        return "เล็กเกินเป็นข่าว และเติมข่าวไหนก็ไม่ช่วย"
    b["เติมให้"] = owner_for(b["รหัส"], one_line(r["เติมให้"]))
    return "" if b["เติมให้"] else "เล็กเกินเป็นข่าว และไม่มีข่าวที่ยังรับของเติมได้"


for b in book["คิว"]:
    book["สาย"].setdefault(b["รหัส"], root(b["แม่"]).removeprefix(TRUNK))
drop = {q: weak(q, r) for q, r in rows.items() if q in asked}
drop |= {q: "AI ไม่ได้ตัดสิน" for q in asked if q not in rows and not asked[q].get("ตรวจแล้ว")}
twin = {q: m[0] for q, r in rows.items() if q in asked and (m := re.fullmatch(r"Q\d+", str(r["ซ้ำกับ"]).strip())) and m[0] in asked and m[0] != q}
for q in asked:  # ตามสายซ้ำไปจนถึงข้อปลายทาง · วนกลับมาที่เดิม = เก็บข้อเลขน้อยสุดของวง
    if drop.get(q) or q not in twin:
        continue
    path, at = [q], twin[q]
    while at in twin and at not in path and not drop.get(at):
        path.append(at)
        at = twin[at]
    if at in path:
        at = min(path[path.index(at):], key=lambda x: int(x[1:]))
    if at != q:
        drop[q] = f"ซ้ำกับคำถาม {asked[at]['รหัส']}" if not drop.get(at) else drop[at]
for q, b in asked.items():
    if drop.get(q):
        log(f"ไม่เจาะ {b['รหัส']} ({drop[q]}): {b['คำถาม']}")
        close_slot(b, "พอ" if drop[q].startswith(("ตอบแล้ว", "ซ้ำ")) else "ไม่คุ้มค้น")
    elif not b.get("ตรวจแล้ว"):
        log(f"จัด {b['รหัส']} = " + (f"เติม {b['เติมให้']}" if b["เติมให้"] else "ข่าวใหม่") + f": {b['คำถาม']}")
    b["ตรวจแล้ว"] = True
gone = {b["รหัส"] for q, b in asked.items() if drop.get(q)}
book["คิว"] = [b for b in book["คิว"] if b["รหัส"] not in gone]
book["เลขสูงสุด"] = max([book.get("เลขสูงสุด", 0), *map(num, gone)])
print(f"ข่าว {code} · ตัดคำถาม {len(gone)} จาก {len(asked)} · เหลือข่าวใหม่ {sum(not b['เติมให้'] for b in book['คิว'])} เติม {sum(bool(b['เติมให้']) for b in book['คิว'])}")
answer(decide())
