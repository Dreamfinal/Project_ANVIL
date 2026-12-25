"""กติกาของกล่อง "5.3 นักเจาะกิ่ง" (กรุ๊ป 5 · กิ่ง v2 · เฝ้า 3 · ชุด D · 4 ธ.ค. 2569) · AI คิดอย่างเดียว + ค้นเว็บอิสระ
งานเดียวค้นทุกกิ่งที่ 5.2 ตัดแต่งกิ่งให้ "ค้นเอกสาร" (ไม่เกิน 2 กิ่ง · งบรายกิ่ง: ค้นราว 6 ครั้ง อ้างหน้าเว็บไม่เกิน 3 หน้า)
แทน 6.3 ส่งกิ่งไปค้นทีละกิ่ง + ทีมค้น (กรุ๊ป 3) ของต้นไม้ ซึ่งต้องวนกลับและจับคู่ · ที่นี่เป็นเส้นตรง ไม่มีประตูจับคู่
before: ทำคำสั่งจากกิ่งที่เลือก + ลำต้นสั้นๆ (กันค้นซ้ำ) · ไม่มีกิ่งค้นเอกสาร = บอก AI ให้ตอบว่างโดยไม่ค้น
after:  ตรวจลิงก์ทุกลิงก์ด้วยด่านตรวจลิงก์รุ่น 4 ของนักเจาะ (ลอกฟังก์ชันมาตรงตัว ดูหัวข้อ "วางจากนักเจาะ") · ดึงทุกหน้าในช่อง
        ต้นฉบับ มาเขียน <id>/ต้นฉบับ/กิ่ง-<กิ่ง>-<n>-<เว็บ>.md เอง ไม่ผ่าน AI (ตัวดึงฝังของนักเจาะ fetch_text.py) · หาคำยกทุกข้อ
        ในหน้าที่ดึงมา (ไม่สนช่องว่าง) ใส่ ตรวจคำยก · ใส่รหัส B<กิ่ง>-<n> และทะเบียนแหล่ง S ของไฟล์นี้
        → ผลกิ่ง-<id>.md + _ข้อเท็จจริงกิ่ง-<id>.json · ไม่มีกิ่งค้นเอกสาร = ส่งผ่าน (ไม่เพิ่มไฟล์)
ผิดครั้งแรก = ให้ AI ตอบใหม่พร้อมเหตุผล · ครั้งที่สองขึ้นไป: ลิงก์ที่ยังผิดยังตีกลับ (แบบนักเจาะ) ส่วนข้ออื่นปรับเป็นทางที่อ้างน้อยกว่า
"""
#@วาง ชิ้นงาน
import base64
import html.parser
import os
import tempfile
import threading
import time
import types
import urllib.parse
import zlib

PORT = "ผลกิ่ง"
PER_BRANCH, SRC_MAX = 4, 8  # หน้าเว็บที่อ้างได้ต่อกิ่ง · ทั้งงาน (เพดาน 8 หน้าเท่านักเจาะลำต้นของชุด C)
SRC_KINDS = ["ปฐมภูมิ", "ทุติยภูมิ", "ตติยภูมิ"]  # = ชุด C
KINDS_OK = ["ข้อเท็จจริง", "ความเห็น", "คาดการณ์"]
RESULTS = ("ได้คำตอบ", "ได้บางส่วน", "ไม่พบ")
PICK_F, CARD_F = f"_กิ่งที่เลือก-{code}.json", f"_แก่นข่าว-{code}.json"
FACT_F, MD_F = f"_ข้อเท็จจริงกิ่ง-{code}.json", f"ผลกิ่ง-{code}.md"
card_p, pick_p = find(CARD_F), find(PICK_F)
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ผลเจาะ", dig_p), ("ข้อเท็จจริงลำต้น", facts_p),
                                ("ใบแก่นข่าว", card_p), ("กิ่งที่เลือก (5.2)", pick_p)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · นักเจาะกิ่งต้องได้ชิ้นงานที่ผ่าน 5.2 แล้ว จึงพักงานไว้")
if not (caps.get("form_web_search") and caps.get("form_web_pages")):
    stop("เครื่องรับงานนี้ใช้ ANVIL รุ่นก่อน 29 พ.ย. 2569 (ค้นเว็บในโหมดแบบฟอร์มหรือส่งรายการหน้าเว็บไม่ได้) · อัปเดต ANVIL ก่อน")
picked = json_of(pick_p, PICK_F)
card = json_of(card_p, CARD_F)
chosen = [b for b in picked.get("กิ่ง") or [] if b.get("ทาง") == "ค้นเอกสาร" and b.get("ใบค้น")]
if picked.get("ทางค้นเอกสาร") not in ("ค้น", "ข้าม") or (picked["ทางค้นเอกสาร"] == "ค้น") != bool(chosen):
    stop(f"{PICK_F}: ช่อง ทางค้นเอกสาร ไม่ตรงกับกิ่งที่เลือก (ได้ {picked.get('ทางค้นเอกสาร')!r} · กิ่งค้นเอกสาร {len(chosen)} กิ่ง)")

if stage == "before":
    if not chosen:
        answer({"attach": [], "prompt": "## ไม่มีกิ่งให้ค้น\nบก.กิ่งไม่ได้เลือกกิ่งค้นเอกสารสำหรับข่าวนี้ ให้ตอบ กิ่ง เป็น [] และ ต้นฉบับ เป็น [] "
                                       "โดยไม่ต้องค้นเว็บ กติกาจะส่งชิ้นงานผ่านไปเอง"})
        sys.exit(0)
    body = {"วันที่ข่าว": news_time, "ผู้อ่าน": reader,
            "กิ่งที่ต้องค้น": [{"รหัส": b["รหัส"], "คำถาม": b.get("คำถาม"), "ความต้องการแฝง": b.get("ความต้องการแฝง"),
                               "ทิศ": b.get("ทิศ"), "ใบค้น": b["ใบค้น"]} for b in chosen],
            "แก่นข่าว": {"แก่น": card.get("แก่น"), "ยังไม่รู้": card.get("ยังไม่รู้")},
            "ลำต้นสั้นๆ": {"ข่าวต้นทาง": news, "ข้อเท็จจริงลำต้น": [{"รหัส": f["รหัส"], "ข้อความ": f["ข้อความ"]}
                                                                    for f in (trunk or {}).get("ข้อเท็จจริง", [])],
                          "คำตอบสั้นของนักเจาะ": dig.get("คำตอบสั้น", "")}}
    print(f"ข่าว {code} · กิ่งที่ต้องค้น {', '.join(b['รหัส'] for b in chosen)}")
    answer({"attach": [], "prompt": "## งานของรอบนี้\n" + json.dumps(body, ensure_ascii=False)})
    sys.exit(0)

reply = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
r = reply["record"]
if not chosen:
    print(f"ข่าว {code}: ไม่มีกิ่งค้นเอกสาร ส่งผ่าน")
    answer({"port": PORT, "files": keep_all([])})
    sys.exit(0)
last = int(info.get("attempt") or 1) >= 2

# ==== ด่านตรวจลิงก์รุ่น 4: ส่วนเดียวกับนักเจาะลำต้นของชุด C ทุกตัวอักษร (ตรวจลิงก์รุ่น4.py.part · ใส่ r = คำตอบ ตีกลับเองเมื่อผิด) ====
WEB_LINKS = True
#@วาง ลิงก์

# ---- ตรวจคำตอบ
ids = [b["รหัส"] for b in chosen]
got = {}
problems = []
for b in r["กิ่ง"]:
    if b["รหัส"] not in ids:
        problems.append(f"กิ่ง {b['รหัส']} ไม่ได้อยู่ในกิ่งที่ต้องค้น ({', '.join(ids)})")
    elif b["รหัส"] in got:
        problems.append(f"กิ่ง {b['รหัส']} ตอบซ้ำสองครั้ง")
    else:
        got[b["รหัส"]] = b
problems += [f"ยังไม่ได้ตอบกิ่ง {k}" for k in ids if k not in got]
src_by_url, per = {}, {}
for k, x in enumerate(r["ต้นฉบับ"], 1):
    u = one_line(x["url"])
    if not re.fullmatch(r"https?://\S+", u):
        problems.append(f"ต้นฉบับข้อ {k}: url ต้องเป็นลิงก์เต็มที่ขึ้นต้นด้วย http หรือ https")
        continue
    if x["กิ่ง"] not in ids:
        problems.append(f"ต้นฉบับข้อ {k}: กิ่ง {x['กิ่ง']!r} ไม่ใช่กิ่งที่ต้องค้น")
        continue
    if plain(u) in src_by_url:
        problems.append(f"ต้นฉบับข้อ {k}: ลิงก์ซ้ำกับข้อก่อนหน้า ({u[:200]}) ใส่หน้าละครั้ง")
        continue
    if not (one_line(x["แหล่ง"]) and one_line(x["ชื่อเอกสาร"])):
        problems.append(f"ต้นฉบับข้อ {k}: ต้องมี แหล่ง และ ชื่อเอกสาร")
    # เว็บข่าวต้นทาง (เว็บไหนก็ได้ · อ่านจาก _คัดข่าว ช่อง ลิงก์ข่าว และ เว็บต้นทาง) อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง
    if plain(u) == plain(news_link) or host(u).removeprefix("www.") == news_host:
        problems.append(f"ต้นฉบับข้อ {k}: เป็นเว็บข่าวต้นทาง ({news_host}) ที่อยู่ในแฟ้มแล้ว ไม่ใช่เอกสารของกิ่ง "
                        "ให้หาเอกสารของผู้ออกเอกสารหรือคนพูดจริง")
    per.setdefault(x["กิ่ง"], []).append(u)
    src_by_url[plain(u)] = {**x, "url": u}
problems += [f"กิ่ง {k} อ้างหน้าเว็บ {len(v)} หน้า เกิน {PER_BRANCH} หน้า ใช้เฉพาะเอกสารต้นตอที่ใช้จริง" for k, v in per.items() if len(v) > PER_BRANCH]
if len(src_by_url) > SRC_MAX:
    problems.append(f"อ้างหน้าเว็บรวม {len(src_by_url)} หน้า เกิน {SRC_MAX} หน้า")
for k, b in got.items():
    if b["ผล"] == "ไม่พบ":
        if b["ข้อเท็จจริง"]:
            problems.append(f"กิ่ง {k}: ผล ไม่พบ ต้องให้ ข้อเท็จจริง เป็น []")
        if len(one_line(b["ช่องว่าง"])) < 10:
            problems.append(f"กิ่ง {k}: ผล ไม่พบ ต้องบอกใน ช่องว่าง ว่าหาอะไรไม่เจอ และห้ามเขียนเกินตรงไหน")
    elif not b["ข้อเท็จจริง"]:
        problems.append(f"กิ่ง {k}: ผล {b['ผล']} ต้องมีข้อเท็จจริงอย่างน้อยหนึ่งข้อ")
    if not b["คำค้นที่ใช้"]:
        problems.append(f"กิ่ง {k}: ต้องบอก คำค้นที่ใช้")
    for i, f in enumerate(b["ข้อเท็จจริง"], 1):
        if plain(one_line(f["url"])) not in src_by_url:
            problems.append(f"กิ่ง {k} ข้อ {i}: url ต้องเป็นหน้าหนึ่งในช่อง ต้นฉบับ (สคริปต์จะดึงหน้านั้นมาตรวจคำยก)")
        if not one_line(f["คำยก"]) or len(one_line(f["คำยก"])) > QUOTE_MAX:
            problems.append(f"กิ่ง {k} ข้อ {i}: คำยกว่างหรือยาวเกิน {QUOTE_MAX} ตัวอักษร ต้องคัดท่อนสั้นที่สุดที่รองรับตรงตัวจากหน้าเว็บ")
        if outlet_of(f["ข้อความ"]):
            problems.append(f"กิ่ง {k} ข้อ {i}: ข้อความมีชื่อสำนักข่าว ({outlet_of(f['ข้อความ'])}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสาร")
if problems and not last:
    stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(problems[:12]), retry=True)
# ครั้งที่สองขึ้นไป: ทางที่อ้างน้อยกว่า (กิ่งที่ไม่ได้ตอบ = ไม่พบ · ข้อที่ไม่มีหน้าในต้นฉบับ = ตัดออก · หน้าเกินงบ = ไม่ดึง)
for k in ids:
    got.setdefault(k, {"รหัส": k, "ผล": "ไม่พบ", "คำตอบสั้น": "", "ข้อเท็จจริง": [], "คำค้นที่ใช้": [],
                       "ช่องว่าง": "นักเจาะกิ่งไม่ได้ตอบกิ่งนี้ (ระบบใส่ไม่พบ) · ห้ามเขียนเหมือนรู้คำตอบ"})
dropped_facts = []
for k, b in got.items():
    keep = [f for f in b["ข้อเท็จจริง"] if plain(one_line(f["url"])) in src_by_url]
    dropped_facts += [(k, f) for f in b["ข้อเท็จจริง"] if f not in keep]
    b["ข้อเท็จจริง"] = keep
    if not keep and b["ผล"] != "ไม่พบ":
        b.update(ผล="ไม่พบ", ช่องว่าง=(one_line(b["ช่องว่าง"]) + " · ระบบเปลี่ยนเป็นไม่พบ: ไม่มีข้อเท็จจริงที่อ้างหน้าในต้นฉบับ").strip(" ·"))
srcs = []
for k in ids:
    srcs += [src_by_url[plain(u)] for u in per.get(k, [])[:PER_BRANCH]]
skipped = [(u, f"ไม่ได้ดึง (เกิน {PER_BRANCH} หน้าของกิ่ง {k})") for k, v in per.items() for u in v[PER_BRANCH:]]
skipped += [(x["url"], f"ไม่ได้ดึง (เกิน {SRC_MAX} หน้าของงาน)") for x in srcs[SRC_MAX:]]
srcs = srcs[:SRC_MAX]

# ==== ตัวดึงหน้าเว็บ: ค่าตั้งและส่วนเนื้อหาหลักของหน้าเท่านักเจาะลำต้นของชุด C (เนื้อหาหลักของหน้า.py.part · ตัวดึงฝังของคุณBig) ====
FETCH_BUDGET = 80
SUB_MAX = 2  # PDF ที่เปิดดึงเนื้อต่อจากหน้าสารบัญหนึ่งหน้า
SUB_DAYS = 31  # "เดือนที่ผ่านมา": วันที่ในชื่อไฟล์ไม่เก่ากว่านี้
SUB_TOTAL = 300_000  # ไบต์ (UTF-8) รวมของเนื้อ PDF ที่เปิดต่อทั้งงาน เกินแล้วไม่เก็บ ไม่ตัดครึ่ง
SUB_STOP = 10  # วินาทีท้ายงบที่ไม่เริ่มเปิด PDF ใหม่แล้ว
DATE_IN_NAME = re.compile(r"(?<!\d)(20\d\d)[-_]?(0[1-9]|1[0-2])[-_]?(0[1-9]|[12]\d|3[01])(?!\d)")
MAIN_MIN = 200  # เนื้อหาหลักสั้นกว่านี้ = สงสัยว่าเลือกผิดกรอบ เก็บทั้งหน้าแทน
#@วาง ดึงหน้า
ft_src = zlib.decompress(base64.b64decode(FT_B64)).decode("utf-8")
if hashlib.sha256(ft_src.encode("utf-8")).hexdigest() != FT_SHA:
    stop("ตัวดึงหน้าเว็บที่ฝังในกติกาเสีย (sha ไม่ตรง) ต้องให้ผู้ดูแลกล่องแก้")
ft = types.ModuleType("fetch_text")
exec(compile(ft_src, "fetch_text.py", "exec"), ft.__dict__)
asked = {plain(x["url"]) for x in srcs}
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).date()
#@วาง อ่านหน้า
threads, got_page, sub, picks = [], {}, {}, {}


def grab_sub(n: int, k: int, url: str) -> None:
    sub[(n, k)] = read(url)


def grab(n: int, url: str) -> None:
    got_page[n] = read(url)
    found_docs = got_page[n][3]
    if got_page[n][0] is None or not found_docs or time.monotonic() - started > FETCH_BUDGET - SUB_STOP:
        return
    chosen_pdfs, how = pick_pdfs(found_docs)
    picks[n] = (chosen_pdfs, how)
    for k, _, _, u in chosen_pdfs:
        t = threading.Thread(target=grab_sub, args=(n, k, u), daemon=True)
        t.start()
        threads.append(t)


started = time.monotonic()
for n, x in enumerate(srcs, 1):
    t = threading.Thread(target=grab, args=(n, x["url"]), daemon=True)
    t.start()
    threads.append(t)
for t in threads:
    t.join(max(0.0, FETCH_BUDGET - (time.monotonic() - started)))
when = ft.now_ict()
files, registry, page_of, fail = [], {}, {}, []
sub_left = SUB_TOTAL
count = {}
for n, x in enumerate(srcs, 1):
    url, br = x["url"], x["กิ่ง"]
    count[br] = count.get(br, 0) + 1
    sid = f"S{len(registry) + 1}"
    entry = {"url": url, "ผู้ออกเอกสาร": one_line(x["แหล่ง"]), "ชื่อเอกสาร": one_line(x["ชื่อเอกสาร"]),
             "วันที่เผยแพร่": one_line(x["วันที่เผยแพร่"]), "ชนิดแหล่ง": x["ชนิดแหล่ง"], "ไฟล์ต้นฉบับ": [], "ดึง": "", "กิ่ง": br}
    registry[sid] = entry
    page_of[plain(url)] = (sid, [])
    text, err, what, _ = got_page.get(n) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
    if text is None:
        fail.append((url, err))
        entry["ดึง"] = err
        continue
    start, end = one_line(x["คำขึ้นต้น"]), one_line(x["คำปิดท้าย"])
    a_, b_, cut = 0, len(text), []
    hits = ft.find_all(text, start) if start else []
    if hits:
        a_ = hits[0].start(); cut.append("เริ่มที่คำขึ้นต้น")
    elif start:
        cut.append("ไม่พบคำขึ้นต้น จึงเก็บตั้งแต่ต้นหน้า")
    hits = [h for h in ft.find_all(text, end) if h.start() >= a_] if end else []
    if hits:
        b_ = hits[-1].end(); cut.append("จบที่คำปิดท้าย")
    elif end:
        cut.append("ไม่พบคำปิดท้าย จึงเก็บถึงท้ายหน้า")
    part = text[a_:b_].strip()
    if len(part) < 200 and len(text) > len(part):
        part, cut = text, ["จุดตัดเหลือข้อความน้อยเกินไป จึงเก็บทั้งหน้า"]
    site = re.sub(r"[^A-Za-z0-9.-]+", "-", host(url)).strip("-.") or "web"
    name = f"ต้นฉบับ/กิ่ง-{br}-{count[br]}-{site}.md"
    note = " · ".join(["ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI", what, *(cut or ["เก็บทั้งหน้า"]), f"{len(part):,} ตัวอักษร"])
    head = [f"Source: {entry['ผู้ออกเอกสาร']}", f"Document: {entry['ชื่อเอกสาร']}", f"Published: {entry['วันที่เผยแพร่'] or 'ไม่ระบุ'}",
            f"URL: {url}", f"Retrieved: {when}", f"Note: {note}"]
    files.append({"name": f"{code}/{name}", "text": "\n".join(head) + "\n\n" + part + "\n"})
    entry["ไฟล์ต้นฉบับ"].append(name)
    entry["ดึง"] = "ได้"
    page_of[plain(url)][1].append(part)
    chosen_pdfs, how = picks.get(n) or ([], "")
    for k, day, nm, u in chosen_pdfs:
        stext, serr, swhat, _ = sub.get((n, k)) or (None, f"ดึงไม่เสร็จใน {FETCH_BUDGET} วินาที", "", [])
        size = len(stext.encode("utf-8")) if stext is not None else 0
        if stext is not None and size > sub_left:
            stext, serr = None, f"ขนาด {size:,} ไบต์ เกินงบเนื้อ PDF ที่เหลือ ({sub_left:,} จาก {SUB_TOTAL:,} ไบต์)"
        if stext is None:
            fail.append((u, f"PDF บนหน้า {url}: {serr}"))
            continue
        sub_left -= size
        stem = re.sub(r"[^A-Za-z0-9.-]+", "-", urllib.parse.unquote(urllib.parse.urlsplit(u).path.rsplit("/", 1)[-1]))
        stem = re.sub(r"\.pdf$", "", stem, flags=re.I).strip("-.")[:60] or "pdf"
        sname = f"ต้นฉบับ/กิ่ง-{br}-{count[br]}-{k}-{stem}.md"
        shead = [f"Source: {entry['ผู้ออกเอกสาร']}", f"Document: {nm or 'PDF'} · {stem} (เอกสารบนหน้า {entry['ชื่อเอกสาร']})",
                 f"Published: {day + ' (จากวันที่ในชื่อไฟล์)' if day else 'ไม่ระบุ'}", f"URL: {u}", f"Retrieved: {when}",
                 f"Note: ดึงโดยสคริปต์ของกล่อง ไม่ผ่าน AI · {swhat} · เปิดจากลิงก์บนหน้า {url} · {how}"]
        files.append({"name": f"{code}/{sname}", "text": "\n".join(shead) + "\n\n" + stext + "\n"})
        entry["ไฟล์ต้นฉบับ"].append(sname)  # PDF ที่เปิดต่อเป็นไฟล์ต้นฉบับของแหล่งเดียวกัน (แบบชุด C)
        page_of[plain(url)][1].append(stext)
if not files and not last:
    stop("สคริปต์ดึงหน้าในช่อง ต้นฉบับ ไม่ได้เลยสักหน้า: " + " | ".join(f"{u[:200]} → {e}" for u, e in fail[:5])
         + " · ให้เลือกหน้าเอกสารต้นตอที่เปิดได้แทน (เว็บทางการ หน่วยงาน หรือบริษัทเจ้าของเรื่อง)", retry=True)

# ---- ข้อเท็จจริงกิ่ง (รหัส B<กิ่ง>-<n>) · ตรวจคำยกด้วยตัวตรวจของชุด C (quote_gap) ในไฟล์ต้นฉบับของหน้านั้น
facts, rows, lost = [], [], []
for k in ids:
    b, n_ = got[k], k[1:]
    mine = []
    for i, f in enumerate(b["ข้อเท็จจริง"], 1):
        sid, texts = page_of[plain(one_line(f["url"]))]
        why = quote_gap(f["คำยก"], texts) if texts else registry[sid]["ดึง"] or "ไม่ได้ดึง"
        status = "ไม่มีต้นฉบับ" if not texts else ("ตรง" if not why else "ไม่พบในต้นฉบับ")
        fid = f"B{n_}-{i}"
        if status == "ไม่พบในต้นฉบับ":
            lost.append((fid, why))
        facts.append({"รหัส": fid, "หัวข้อ": one_line(f["หัวข้อ"]) or "ข้อเท็จจริง", "ข้อความ": one_line(f["ข้อความ"]), "แหล่ง": sid,
                      "คำยก": one_line(f["คำยก"]), "ตรวจคำยก": status, "ชนิด": f["ชนิด"], "กิ่ง": k,
                      **({"เหตุตรวจคำยก": why} if why and texts else {})})
        mine.append(fid)
    q = next(x for x in chosen if x["รหัส"] == k)
    rows.append({"รหัส": k, "คำถาม": q.get("คำถาม"), "ความต้องการแฝง": q.get("ความต้องการแฝง"), "ผล": b["ผล"],
                 "คำตอบสั้น": one_line(b["คำตอบสั้น"]), "ข้อเท็จจริง": mine, "คำค้นที่ใช้": b["คำค้นที่ใช้"],
                 "ช่องว่าง": one_line(b["ช่องว่าง"]), "ตอบแล้วเมื่อ": (q.get("ใบค้น") or {}).get("ตอบแล้วเมื่อ")})
checkable = sum(1 for f in facts if f["ตรวจคำยก"] != "ไม่มีต้นฉบับ")
if not last and len(lost) >= 2 and len(lost) * 3 > checkable:  # เกณฑ์เดียวกับนักเจาะลำต้นของชุด C
    stop(f"คำยก {len(lost)} จาก {checkable} ข้อที่มีต้นฉบับ หาไม่พบในหน้าที่สคริปต์ดึงมา (คำยกต้องคัดจากเอกสารตรงตัว ในภาษาของเอกสาร "
         "ไม่แปล ไม่เรียบเรียง ท่อนสั้นที่สุดที่รองรับข้อความ ถ้าต้องหลายท่อนคั่นด้วย …): " + " | ".join(f"{k}: {w}" for k, w in lost[:6]), retry=True)
doc = {"ข่าว": code, "หมวด": (trunk or {}).get("หมวด", ""), "แหล่ง": registry, "ข้อเท็จจริง": facts, "กิ่ง": rows,
       "ดึงไม่ได้": [{"url": u, "เหตุ": e} for u, e in fail + skipped],
       **({"ข้อที่ตรวจไม่ผ่าน": problems} if problems else {}),
       **({"ข้อที่ตัดออก": [{"กิ่ง": k, "ข้อความ": f["ข้อความ"], "url": f["url"]} for k, f in dropped_facts]} if dropped_facts else {})}
if len(json.dumps(doc, ensure_ascii=False).encode("utf-8")) > 64 * 1024:
    stop(f"{FACT_F} ใหญ่เกิน 64 KB (สัญญาไฟล์ ข้อ 3) · ให้เขียนข้อเท็จจริงสั้นลงและคำยกท่อนเดียว", retry=not last)
cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
md = [f"# ผลกิ่ง — {code}", "", f"- กิ่งที่ค้น: {', '.join(ids)} · ข้อเท็จจริง {len(facts)} ข้อ (ตรวจคำยกตรง {sum(f['ตรวจคำยก'] == 'ตรง' for f in facts)} ข้อ)", ""]
for row in rows:
    md += [f"## กิ่ง {row['รหัส']} · {cell(row['คำถาม'])}", "", f"- ผล: {row['ผล']} · ความต้องการของคนอ่าน: {cell(row['ความต้องการแฝง'])}",
           f"- คำตอบสั้น: {cell(row['คำตอบสั้น']) or '-'}", ""]
    mine = [f for f in facts if f["กิ่ง"] == row["รหัส"]]
    if mine:
        md += ["| รหัส | หัวข้อ | ข้อความ | คำยกจากเอกสาร | ตรวจคำยก | แหล่ง |", "|---|---|---|---|---|---|",
               *[f"| {f['รหัส']} | {cell(f['หัวข้อ'])} | {cell(f['ข้อความ'])} | {cell(f['คำยก'])} | {f['ตรวจคำยก']} | {f['แหล่ง']} |" for f in mine], ""]
    md += [f"- ช่องว่างที่ห้ามเขียนเกิน: {cell(row['ช่องว่าง']) or '-'}", f"- คำค้นที่ใช้: {cell(' · '.join(row['คำค้นที่ใช้'])) or '-'}", ""]
md += ["## ทะเบียนแหล่ง", "", "| แหล่ง | ผู้ออกเอกสาร | ชื่อเอกสาร | วันที่เผยแพร่ | ไฟล์ต้นฉบับ |", "|---|---|---|---|---|",
       *[f"| {sid} | {cell(s['ผู้ออกเอกสาร'])} | {cell(s['ชื่อเอกสาร'])} | {s['วันที่เผยแพร่'] or '-'} | "
         + (" ".join(f"[{n}]({n})" for n in s["ไฟล์ต้นฉบับ"]) if s["ไฟล์ต้นฉบับ"] else f"ดึงไม่ได้ ({cell(s['ดึง'])})") + " |"
         for sid, s in registry.items()], ""]
if skipped:
    md += [f"- ไม่ได้ดึง: {u} · {e}" for u, e in skipped] + [""]
if problems:
    md += ["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง (ระบบปรับเป็นทางที่อ้างน้อยกว่าแล้ว)", "", *[f"- {cell(x)}" for x in problems], ""]
md += ["## ไฟล์ที่ส่งต่อ", "", f"- ข้อเท็จจริงกิ่งสำหรับโปรแกรม: [{FACT_F}]({FACT_F})", "- ทุกไฟล์ที่รับมาส่งต่อครบตรงทุกไบต์", ""]
mine_names = [FACT_F, MD_F] + [f["name"][len(code) + 1:] for f in files]
out = keep_all(mine_names) + files + [{"name": f"{code}/{FACT_F}", "json": doc}, {"name": f"{code}/{MD_F}", "text": "\n".join(md)}]
print(f"ข่าว {code} → ผลกิ่ง · {len(facts)} ข้อ · ดึงได้ {sum(1 for x in registry.values() if x['ไฟล์ต้นฉบับ'])} หน้า · ดึงไม่ได้ {len(fail)}")
answer({"port": PORT, "files": out})
sys.stdout.flush()
if any(t.is_alive() for t in threads):
    os._exit(0)
