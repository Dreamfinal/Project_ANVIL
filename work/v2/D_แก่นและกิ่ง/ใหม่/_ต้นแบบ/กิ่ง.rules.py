"""กติกาของ 3 กล่อง AI คิดอย่างเดียวในกรุ๊ป "5 · กิ่ง v2" (เฝ้า 3 · สาย v2 · ชุด D · 4 ธ.ค. 2569) ไฟล์เดียวใช้ 3 กล่อง
บอกกล่องจากชื่อกล่อง:
    "...แตกกิ่ง..."      5.1 คิดกิ่งให้ครบ (คำถามที่คนอ่านยังค้าง · ทิศ · ความต้องการแฝง · อนุมาน/มีเสียงผู้อ่าน)
                         → _กิ่งทั้งหมด-<id>.json + กิ่งทั้งหมด-<id>.md
    "...ตัดแต่งกิ่ง..."   5.2 เรียงแล้วเลือก 1–2 กิ่งไปค้น (ข้อเสนอท้ายแล็บ T1) · ค้นเอกสาร ≤ 2 · วัดราคา ≤ 1
                         → _กิ่งที่เลือก-<id>.json + ตัดแต่งกิ่ง-<id>.md
    "...เลือกหุ้น..."     5.4 ล็อกตราสาร ตัวเทียบ และช่วงเวลา ก่อนเห็นราคา (โต๊ะตลาด 4.1 ของต้นไม้, price_lock.py)
                         → _ล็อกราคา-<id>.json · ไม่มีกิ่งราคา = ส่งผ่าน
ที่มา: โรงงานต้นไม้ 6.1 wide_w1 (คำสั่งรอบแก้ของแล็บ T1 ที่เจอทิศของนักข่าว 94%) · 6.2 wide_w2 + ข้อเสนอ "เรียงแล้วเลือก"
· 4.1 team_market · อ่านไฟล์ตามสัญญาไฟล์ v2 แทนแฟ้ม JSON ของต้นไม้ · ทุกกล่องส่งต่อทุกไฟล์ที่ได้รับตรงทุกไบต์
คำตอบที่ผิดครั้งแรก = ให้ AI ตอบใหม่พร้อมเหตุผล · ครั้งที่สองที่ยังผิด: 5.1 ใช้ได้พร้อมจดข้อที่ผิด · 5.2 ปรับเป็นทางที่ทำน้อยกว่า
(กิ่งที่เกินงบหรือไม่มีใบค้นเป็นสำรอง) แล้วจดไว้ · 5.4 ตราสารที่ล็อกไม่ครบไม่ถูกวัด (แบบต้นไม้)
"""
#@วาง ชิ้นงาน
from datetime import date, time, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROLES = {"แตกกิ่ง": "sprout", "ตัดแต่งกิ่ง": "prune", "เลือกหุ้น": "market"}
DIRS = ["ขั้นถัดไปและเงื่อนไขอนาคต", "ผลต่างระหว่างคนที่ได้รับผล", "กรณีเทียบหรือฐานอ้างอิงอื่น", "ฐานเดิมและอดีต",
        "กติกา สิทธิ และผู้รับผิดชอบ", "ทางเลือกที่ผู้อ่านลงมือได้", "ธุรกิจและกลไกส่งผ่าน",
        "มุมของอีกฝ่ายหรืออีกคำอธิบาย", "ราคาและตลาดทุน"]  # = 6.1 wide_w1 ของต้นไม้ (สะกดตามตารางในคู่มือ)
SIGNALS = [f"S{i}" for i in range(1, 16)]
ROUTES = ["ใช้ข้อมูลที่มี", "ค้นเอกสาร", "วัดราคา", "รอวันข้อมูลออก", "สำรอง", "ตัด"]  # = สัญญาไฟล์ 5.2
CUTS = ["ไม่มีสัญญาณในลำต้น", "เดาอนาคตหรือราคาในอนาคต", "กว้างเกินจนตอบไม่ได้", "ตั้งธงก่อนโดยไม่มีหลักฐาน",
        "กระโดดข้ามห่วงโซ่", "คำแนะนำเฉพาะรายบุคคล", "ต้องลงพื้นที่หรือตามเส้นเงิน",
        "ไม่เปลี่ยนการตัดสินใจของคนอ่านกลุ่มนี้", "ซ้ำกับคำถามอื่นหรือซ้ำกับลำต้น"]
MAX_DOC, MAX_PRICE = 2, 1  # งบของสถานีกว้าง (ต้นไม้ 6.2: ค้นเอกสารใบละ ~67k token · ราคา ~21k)
ALL_F, PICK_F, LOCK_F = f"_กิ่งทั้งหมด-{code}.json", f"_กิ่งที่เลือก-{code}.json", f"_ล็อกราคา-{code}.json"
ALL_MD, PICK_MD = f"กิ่งทั้งหมด-{code}.md", f"ตัดแต่งกิ่ง-{code}.md"
BRANCH_F, CARD_F, VOICE_F = f"_ข้อเท็จจริงกิ่ง-{code}.json", f"_แก่นข่าว-{code}.json", f"_เสียงผู้อ่าน-{code}.json"

found = [r for k, r in ROLES.items() if k in str(info.get("box_label") or "")]
if len(found) != 1:
    stop(f"ชื่อกล่อง {info.get('box_label')!r} ต้องมีคำใดคำหนึ่ง: {', '.join(ROLES)} (กติกานี้ใช้กับ 5.1 5.2 5.4 ของกรุ๊ปกิ่ง)")
role = found[0]
card_p = find(CARD_F)
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ใบงาน", sheet_p), ("ผลเจาะ", dig_p),
                                ("ข้อเท็จจริงลำต้น", facts_p), ("ผู้อ่านเป้าหมาย (_คัดข่าว)", reader),
                                ("ใบแก่นข่าว (_แก่นข่าว)", card_p)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · กรุ๊ปกิ่งต้องได้ชิ้นงานที่ผ่านลำต้นและแก่นข่าวแล้ว จึงพักงานไว้")
bad = check_facts(trunk, "ข้อเท็จจริงลำต้น", r"T\d+")
if bad:
    stop("ไฟล์ข้อเท็จจริงลำต้นผิดรูป: " + " · ".join(bad[:8]))
card = json_of(card_p, CARD_F)
SKIP_DIG = ("สมุดคิด", "ทะเบียนแหล่ง", "ไฟล์ที่ส่งต่อ")
paras = news + [{"รหัส": f["รหัส"], "ข้อความ": f"{f['ข้อความ']} · คำยก: {f['คำยก']}"} for f in trunk["ข้อเท็จจริง"]] + \
    [{"รหัส": f"J{k}", "หัวข้อ": t, "ข้อความ": one_line(v)} for k, (t, v) in
     enumerate(((t, v) for t, v in dig.items() if not t.startswith(SKIP_DIG)), 1)] + \
    [{"รหัส": "C1", "หัวข้อ": "แก่นข่าว", "ข้อความ": one_line(card.get("แก่น"))},
     {"รหัส": "C2", "หัวข้อ": "ยังไม่รู้", "ข้อความ": one_line(card.get("ยังไม่รู้"))},
     {"รหัส": "C3", "หัวข้อ": "ถ้าเจอสิ่งนี้ต้องแก้แก่น", "ข้อความ": one_line(card.get("ถ้าเจอสิ่งนี้ต้องแก้แก่น"))}]
paras = [p for p in paras if p["ข้อความ"]]
para_text = {p["รหัส"]: flat(p["ข้อความ"]) for p in paras}
voices = []
if find(VOICE_F):
    v = json_of(find(VOICE_F), VOICE_F)
    voices = [x for x in (v.get("เสียง") if isinstance(v, dict) else None) or []
              if isinstance(x, dict) and re.fullmatch(r"V\d+", str(x.get("รหัส")))]
wide_in = {"ผู้อ่าน": reader, "วันที่ข่าว": news_time, "ลำต้น": paras, "คำใบ้จากใบงาน": hints,
           "ลำต้นถามไปแล้ว": dig.get("สมุดคิด", "")[:6000], "เสียงผู้อ่าน": voices}


def in_para(where: str, quote: str) -> bool:
    return where in para_text and len(flat(quote)) >= 2 and flat(quote) in para_text[where]


cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731


def done(name: str, doc, md_name: str = "", md: str = "", port: str = "") -> None:
    files = keep_all([name] + ([md_name] if md_name else [])) + [{"name": f"{code}/{name}", "json": doc}]
    if md_name:
        files.append({"name": f"{code}/{md_name}", "text": md})
    answer({"port": port, "files": files})
    sys.exit(0)


last = int(info.get("attempt") or 1) >= 2
# ============================================================ 5.1 แตกกิ่ง
if role == "sprout":
    if stage == "before":
        answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(wide_in, ensure_ascii=False)})
        sys.exit(0)
    a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
    miss = []
    got = [s.get("รหัส") for s in a["สัญญาณ"]]
    if sorted(got, key=lambda x: (len(str(x)), str(x))) != SIGNALS:
        miss.append(f"สัญญาณ ต้องมี S1–S15 ข้อละครั้ง (ได้ {', '.join(map(str, got))})")
    for s in a["สัญญาณ"]:
        if s["พบ"] and not in_para(s["ที่"], s["คำยก"]):
            miss.append(f"{s['รหัส']}: คำยก ต้องคัดจากย่อหน้า {s['ที่'] or '(ว่าง)'} ของลำต้นตรงตัว")
    ids = [b["รหัส"] for b in a["กิ่ง"]]
    if len(set(ids)) != len(ids) or not all(re.fullmatch(r"B\d+", i) for i in ids):
        miss.append("รหัสกิ่ง ต้องเป็น B1, B2, … ไม่ซ้ำกัน")
    hint_ids, voice_ids = {h["รหัส"] for h in hints}, {v["รหัส"] for v in voices}
    for b in a["กิ่ง"]:
        k = b["รหัส"]
        if b["ทิศ"] not in DIRS or any(x not in DIRS for x in b["ทิศรอง"]):
            miss.append(f"{k}: ทิศ และ ทิศรอง ต้องเป็นทิศในตาราง สะกดตรงตัว")
        if not in_para(b["ที่"], b["คำจากลำต้น"]):
            miss.append(f"{k}: คำจากลำต้น ต้องคัดจากย่อหน้า {b['ที่'] or '(ว่าง)'} ตรงตัว")
        if len(one_line(b["ความต้องการแฝง"])) < 6 or len(one_line(b["ใช้ทำอะไร"])) < 6:
            miss.append(f"{k}: ต้องบอก ความต้องการแฝง และ ใช้ทำอะไร")
        if b["ฐาน"] == "มีเสียงผู้อ่าน" and b["เสียงผู้อ่าน"] not in voice_ids:
            miss.append(f"{k}: ฐาน มีเสียงผู้อ่าน ต้องอ้างรหัส V ที่มีในแฟ้ม (แฟ้มนี้มี {', '.join(sorted(voice_ids)) or 'ไม่มีเสียงผู้อ่าน'}) "
                        "ไม่มีให้ใช้ อนุมาน")
        if b["ฐาน"] == "อนุมาน" and b["เสียงผู้อ่าน"]:
            miss.append(f"{k}: ฐาน อนุมาน ต้องให้ เสียงผู้อ่าน เป็น \"\"")
        if b["คำใบ้"] and b["คำใบ้"] not in hint_ids:
            miss.append(f"{k}: คำใบ้ {b['คำใบ้']} ไม่มีในใบงาน")
        if b["ข้อเท็จจริงเดียวกับ"] is not None and (b["ข้อเท็จจริงเดียวกับ"] not in ids or b["ข้อเท็จจริงเดียวกับ"] == k):
            miss.append(f"{k}: ข้อเท็จจริงเดียวกับ ชี้กิ่งที่ไม่มี")
    opened, closed = set(a["ทิศที่เปิด"]), {d["ทิศ"] for d in a["ทิศที่ปิด"]}
    if opened & closed or (opened | closed) != set(DIRS) or len(a["ทิศที่ปิด"]) != len(closed):
        miss.append("ทั้ง 9 ทิศต้องอยู่ใน ทิศที่เปิด หรือ ทิศที่ปิด อย่างใดอย่างหนึ่ง ไม่ซ้ำกัน")
    used = {b["ทิศ"] for b in a["กิ่ง"]} | {x for b in a["กิ่ง"] for x in b["ทิศรอง"]}
    if opened - used:
        miss.append(f"ทิศที่เปิดต้องมีกิ่งอย่างน้อยหนึ่งกิ่ง (ไม่มีกิ่ง: {', '.join(sorted(opened - used))})")
    if {b["ทิศ"] for b in a["กิ่ง"]} & closed:
        miss.append("ทิศหลักของกิ่งต้องอยู่ใน ทิศที่เปิด")
    rows = {h["รหัส"]: h for h in a["คำใบ้"]}
    if sorted(rows) != sorted(hint_ids) or len(rows) != len(a["คำใบ้"]):
        miss.append(f"คำใบ้ ต้องมีทุกข้อจากใบงานข้อละครั้ง ({', '.join(sorted(hint_ids)) or 'ใบงานไม่มีคำใบ้'})")
    for h in a["คำใบ้"]:
        if any(x not in ids for x in h["กิ่ง"]) or bool(h["กิ่ง"]) == bool(one_line(h["เหตุผลที่ไม่แตก"])):
            miss.append(f"คำใบ้ {h['รหัส']}: บอกรหัสกิ่งที่แตก หรือเหตุผลที่ไม่แตก อย่างใดอย่างหนึ่ง")
    for b in a["กิ่ง"]:
        if b["คำใบ้"] in rows and b["รหัส"] not in rows[b["คำใบ้"]]["กิ่ง"]:
            miss.append(f"{b['รหัส']} บอกว่ามาจาก {b['คำใบ้']} แต่แถวคำใบ้นั้นไม่มีกิ่งนี้")
    if miss and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(miss[:12]), retry=True)
    doc = {"ข่าว": code, "ผู้อ่าน": reader, "กิ่ง": a["กิ่ง"], "สัญญาณ": a["สัญญาณ"], "ทิศที่เปิด": a["ทิศที่เปิด"],
           "ทิศที่ปิด": a["ทิศที่ปิด"], "คำใบ้": a["คำใบ้"], "จำนวนกิ่ง": len(a["กิ่ง"]),
           **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {})}
    hint_text = {h["รหัส"]: h["ข้อความ"] for h in hints}
    md = [f"# กิ่งทั้งหมด — {code}", "", f"ผู้อ่าน: {reader} · {len(a['กิ่ง'])} กิ่ง · ทิศที่เปิด {len(opened)} จาก 9", "",
          "## กิ่ง (คำถามที่คนอ่านยังค้าง)", "", "| กิ่ง | คำถาม | ทิศ | ความต้องการแฝง | ฐาน | ชี้จากลำต้น |", "|---|---|---|---|---|---|",
          *[f"| {b['รหัส']} | {cell(b['คำถาม'])} | {b['ทิศ']} | {cell(b['ความต้องการแฝง'])} | {b['ฐาน']} | {b['ที่']} \"{cell(b['คำจากลำต้น'])}\" |"
            for b in a["กิ่ง"]], "", "## ทิศที่ไม่เปิด", "", *[f"- {d['ทิศ']}: {cell(d['เหตุผล'])}" for d in a["ทิศที่ปิด"]], "",
          "## คำใบ้จากใบงาน", "", *[f"- {h['รหัส']} {cell(hint_text.get(h['รหัส']))} → "
                                     + (", ".join(h["กิ่ง"]) if h["กิ่ง"] else f"ไม่แตก: {cell(h['เหตุผลที่ไม่แตก'])}") for h in a["คำใบ้"]],
          *([] if hints else ["- ใบงานไม่มีคำใบ้"]), "",
          *(["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง", "", *[f"- {cell(x)}" for x in miss], ""] if miss else [])]
    done(ALL_F, doc, ALL_MD, "\n".join(md), "ส่งตัดแต่งกิ่ง")

all_p = find(ALL_F)
if not all_p:
    stop(f"ข่าว {code}: ยังไม่ผ่าน 5.1 แตกกิ่ง (ไม่มี {ALL_F})")
sprout = json_of(all_p, ALL_F)
branches = {b["รหัส"]: b for b in sprout.get("กิ่ง") or []}


# ============================================================ 5.2 ตัดแต่งกิ่ง
def prune_misses(a) -> list:
    out = []
    routed = [r["กิ่ง"] for r in a["ทาง"]]
    if sorted(routed) != sorted(branches):
        out.append(f"ทาง ต้องมีทุกกิ่งของ 5.1 กิ่งละครั้ง (5.1 มี {', '.join(branches) or 'ไม่มี'} · ได้ {', '.join(routed) or 'ไม่มี'})")
    route = {r["กิ่ง"]: r for r in a["ทาง"]}
    for r in a["ทาง"]:
        k = r["กิ่ง"]
        if r["ทาง"] == "ใช้ข้อมูลที่มี" and (not r["ใช้ข้อมูล"] or any(x not in para_text for x in r["ใช้ข้อมูล"])):
            out.append(f"{k}: ใช้ข้อมูลที่มี ต้องบอกรหัสย่อหน้าที่ตอบ (T… N… J… ที่มีในลำต้น)")
        if r["ทาง"] == "ตัด" and r["เหตุตัด"] not in CUTS:
            out.append(f"{k}: ตัด ต้องมี เหตุตัด จากรายการ")
        if r["ทาง"] != "ตัด" and r["เหตุตัด"]:
            out.append(f"{k}: ไม่ได้ตัด แต่มี เหตุตัด ให้ใส่ \"\"")
        if r["ทาง"] == "รอวันข้อมูลออก" and not (one_line(r["รออะไร"]) and one_line(r["รู้ได้เมื่อ"])):
            out.append(f"{k}: รอวันข้อมูลออก ต้องบอก รออะไร และ รู้ได้เมื่อ")
        if len(one_line(r["เหตุผล"])) < 4:
            out.append(f"{k}: ต้องมีเหตุผล")
    alive = {k for k, r in route.items() if r["ทาง"] != "ตัด"}
    if sorted(a["ลำดับ"]) != sorted(alive) or len(set(a["ลำดับ"])) != len(a["ลำดับ"]):
        out.append("ลำดับ ต้องมีทุกกิ่งที่ไม่ได้ตัด กิ่งละครั้ง เรียงจากที่ช่วยคนอ่านมากที่สุด")
    rank = {k: i for i, k in enumerate(a["ลำดับ"])}
    docs_ = [k for k in a["ลำดับ"] if route.get(k, {}).get("ทาง") == "ค้นเอกสาร"]
    spare = [k for k in a["ลำดับ"] if route.get(k, {}).get("ทาง") == "สำรอง"]
    if docs_ and spare and max(rank[k] for k in docs_) > min(rank[k] for k in spare):
        out.append("กิ่งที่ค้นเอกสารทุกกิ่งต้องอยู่อันดับสูงกว่ากิ่งสำรองทุกกิ่ง (เรียงแล้วเลือกจากอันดับต้น)")
    prices = [k for k, r in route.items() if r["ทาง"] == "วัดราคา"]
    if len(docs_) > MAX_DOC or len(prices) > MAX_PRICE:
        out.append(f"เกินงบ: ค้นเอกสาร {len(docs_)} กิ่ง (ได้ไม่เกิน {MAX_DOC}) · วัดราคา {len(prices)} กิ่ง (ได้ไม่เกิน {MAX_PRICE})")
    tk = [t["กิ่ง"] for t in a["ใบค้น"]]
    if sorted(tk) != sorted(k for k, r in route.items() if r["ทาง"] == "ค้นเอกสาร"):
        out.append("ใบค้น ต้องมีใบเดียวพอดีต่อกิ่งที่ค้นเอกสาร และไม่มีใบของกิ่งอื่น")
    for t in a["ใบค้น"]:
        if not all(one_line(t[x]) for x in ("หาอะไร", "คำค้น", "ตอบแล้วเมื่อ")):
            out.append(f"ใบค้น {t['กิ่ง']}: ต้องมี หาอะไร คำค้น และ ตอบแล้วเมื่อ")
    pk = [t["กิ่ง"] for t in a["ใบราคา"]]
    if sorted(pk) != sorted(prices):
        out.append("ใบราคา ต้องมีใบเดียวพอดีต่อกิ่งที่วัดราคา และไม่มีใบของกิ่งอื่น")
    for t in a["ใบราคา"]:
        if not one_line(t["คำถามราคา"]):
            out.append(f"ใบราคา {t['กิ่ง']}: ต้องมี คำถามราคา")
    short = a["เหตุผลข่าวสั้น"]
    if not docs_ and not (one_line(short["ลำต้นครบในตัว"]) and one_line(short["ที่เหลือเป็นรายละเอียด"])):
        out.append("ไม่ค้นเอกสารเลย = ข่าวสั้น ต้องเขียน เหตุผลข่าวสั้น ทั้งสองข้อ (ลำต้นครบในตัวตรงไหน · ทำไมกิ่งที่เหลือเป็นแค่รายละเอียด)")
    if docs_ and (one_line(short["ลำต้นครบในตัว"]) or one_line(short["ที่เหลือเป็นรายละเอียด"])):
        out.append("มีกิ่งค้นเอกสาร ต้องให้ เหตุผลข่าวสั้น เป็น \"\" ทั้งสองช่อง")
    if a["ชนิดข่าว"] != ("มีกิ่ง" if docs_ or prices else "ข่าวสั้น"):
        out.append("ชนิดข่าว ต้องเป็น มีกิ่ง เมื่อมีกิ่งค้นเอกสารหรือวัดราคา และ ข่าวสั้น เมื่อไม่มีเลย")
    return out


def made_safe(a) -> dict:
    """คำตอบครั้งที่สองที่ยังผิด: ใช้ทางที่ทำน้อยกว่า (กิ่งที่ขาดทาง เกินงบ หรือไม่มีใบ = สำรอง) ไม่เคยเพิ่มการค้น"""
    route = {}
    for r in a["ทาง"]:
        if r["กิ่ง"] in branches and r["กิ่ง"] not in route:
            route[r["กิ่ง"]] = dict(r)
    for k in branches:
        route.setdefault(k, {"กิ่ง": k, "ทาง": "สำรอง", "เหตุผล": "5.2 ไม่ได้จัดทางให้กิ่งนี้ (ระบบใส่สำรอง)", "ใช้ข้อมูล": [],
                             "เหตุตัด": "", "รออะไร": "", "รู้ได้เมื่อ": ""})
    order = [k for k in dict.fromkeys(a["ลำดับ"]) if k in route and route[k]["ทาง"] != "ตัด"]
    order += [k for k in branches if k not in order and route[k]["ทาง"] != "ตัด"]
    tickets = {t["กิ่ง"]: t for t in a["ใบค้น"] if all(one_line(t[x]) for x in ("หาอะไร", "คำค้น", "ตอบแล้วเมื่อ"))}
    pricing = {t["กิ่ง"]: t for t in a["ใบราคา"] if one_line(t["คำถามราคา"])}
    n_doc = n_price = 0
    for k in order:
        r = route[k]
        if r["ทาง"] == "ค้นเอกสาร":
            if k in tickets and n_doc < MAX_DOC:
                n_doc += 1
            else:
                r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่มีใบค้นที่ใช้ได้ หรือเกินงบ)")
        elif r["ทาง"] == "วัดราคา":
            if k in pricing and n_price < MAX_PRICE:
                n_price += 1
            else:
                r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่มีใบราคาที่ใช้ได้ หรือเกินงบ)")
        elif r["ทาง"] == "ใช้ข้อมูลที่มี" and not [x for x in r["ใช้ข้อมูล"] if x in para_text]:
            r.update(ทาง="สำรอง", เหตุผล=r["เหตุผล"] + " (ระบบย้ายเป็นสำรอง: ไม่ได้บอกย่อหน้าที่ตอบ)")
    docs_ = [k for k in order if route[k]["ทาง"] == "ค้นเอกสาร"]
    short = dict(a["เหตุผลข่าวสั้น"])
    if not docs_:
        short = {"ลำต้นครบในตัว": one_line(short.get("ลำต้นครบในตัว")) or "ระบบตัดสิน: ไม่มีกิ่งค้นเอกสารที่ใช้ได้หลังตรวจ",
                 "ที่เหลือเป็นรายละเอียด": one_line(short.get("ที่เหลือเป็นรายละเอียด")) or "ระบบตัดสิน: ไม่มีกิ่งค้นเอกสารที่ใช้ได้หลังตรวจ"}
    else:
        short = {"ลำต้นครบในตัว": "", "ที่เหลือเป็นรายละเอียด": ""}
    prices = [k for k in order if route[k]["ทาง"] == "วัดราคา"]
    return {**a, "ทาง": [route[k] for k in branches], "ลำดับ": order, "ใบค้น": [tickets[k] for k in docs_],
            "ใบราคา": [pricing[k] for k in prices], "เหตุผลข่าวสั้น": short,
            "ชนิดข่าว": "มีกิ่ง" if docs_ or prices else "ข่าวสั้น"}


if role == "prune":
    if stage == "before":
        answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(
            {**wide_in, "กิ่งจาก51": {k: sprout.get(k) for k in ("กิ่ง", "ทิศที่เปิด", "ทิศที่ปิด", "คำใบ้")}}, ensure_ascii=False)})
        sys.exit(0)
    a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
    miss = prune_misses(a)
    if miss and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(miss[:12]), retry=True)
    if miss:
        a = made_safe(a)
    route = {r["กิ่ง"]: r for r in a["ทาง"]}
    tickets, pricing = {t["กิ่ง"]: t for t in a["ใบค้น"]}, {t["กิ่ง"]: t for t in a["ใบราคา"]}
    rows = []
    for k, b in branches.items():
        r = route[k]
        rows.append({"รหัส": k, "คำถาม": b.get("คำถาม"), "ทิศ": b.get("ทิศ"), "ความต้องการแฝง": b.get("ความต้องการแฝง"),
                     "ฐาน": b.get("ฐาน"), "ทาง": r["ทาง"], "เหตุผล": r["เหตุผล"],
                     "อันดับ": (a["ลำดับ"].index(k) + 1) if k in a["ลำดับ"] else None,
                     **({"ใช้ข้อมูล": r["ใช้ข้อมูล"]} if r["ทาง"] == "ใช้ข้อมูลที่มี" else {}),
                     **({"เหตุตัด": r["เหตุตัด"]} if r["ทาง"] == "ตัด" else {}),
                     **({"รออะไร": r["รออะไร"], "รู้ได้เมื่อ": r["รู้ได้เมื่อ"]} if r["ทาง"] == "รอวันข้อมูลออก" else {}),
                     **({"ใบค้น": {x: v for x, v in tickets[k].items() if x != "กิ่ง"}} if k in tickets else {}),
                     **({"ใบราคา": {x: v for x, v in pricing[k].items() if x != "กิ่ง"}} if k in pricing else {})})
    doc = {"ข่าว": code, "ชนิดข่าว": a["ชนิดข่าว"], "ลำดับ": a["ลำดับ"], "กิ่ง": rows,
           "ทางค้นเอกสาร": "ค้น" if tickets else "ข้าม", "ทางวัดราคา": "วัด" if pricing else "ข้าม",
           "เหตุผลข่าวสั้น": a["เหตุผลข่าวสั้น"], "ตกหล่น": a["ตกหล่น"], **({"ข้อที่ตรวจไม่ผ่าน": miss} if miss else {})}
    md = [f"# ตัดแต่งกิ่ง — {code}", "", f"ชนิดข่าว: {a['ชนิดข่าว']} · ค้นเอกสาร {len(tickets)} กิ่ง · วัดราคา {len(pricing)} กิ่ง", "",
          "| อันดับ | กิ่ง | คำถาม | ทาง | เหตุผล |", "|---|---|---|---|---|",
          *[f"| {x['อันดับ'] or '-'} | {x['รหัส']} | {cell(x['คำถาม'])} | {x['ทาง']}{(' · ' + x['เหตุตัด']) if x.get('เหตุตัด') else ''} | {cell(x['เหตุผล'])} |"
            for x in sorted(rows, key=lambda x: (x["อันดับ"] is None, x["อันดับ"] or 0))], ""]
    for k, t in tickets.items():
        md += [f"## ใบค้น {k}", "", f"- หาอะไร: {cell(t['หาอะไร'])}", f"- คำค้น: {cell(t['คำค้น'])} · สำรอง: {cell(t['คำค้นสำรอง'])}",
               f"- ตอบแล้วเมื่อ: {cell(t['ตอบแล้วเมื่อ'])}", f"- ต้นทางแบบไหน: {cell(t['ต้นทางแบบไหน'])}", ""]
    for k, t in pricing.items():
        md += [f"## ใบราคา {k}", "", f"- คำถามราคา: {cell(t['คำถามราคา'])}", f"- ทำไมต้องวัด: {cell(t['ทำไมต้องวัด'])}", ""]
    if not tickets:
        md += ["## ทำไมไม่ค้นเอกสาร", "", f"- ลำต้นครบในตัว: {cell(a['เหตุผลข่าวสั้น']['ลำต้นครบในตัว'])}",
               f"- ที่เหลือเป็นรายละเอียด: {cell(a['เหตุผลข่าวสั้น']['ที่เหลือเป็นรายละเอียด'])}", ""]
    if miss:
        md += ["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง (ระบบปรับเป็นทางที่ทำน้อยกว่าแล้ว)", "", *[f"- {cell(x)}" for x in miss], ""]
    done(PICK_F, doc, PICK_MD, "\n".join(md), "ส่งค้นกิ่ง")

# ============================================================ 5.4 เลือกหุ้นก่อนดูราคา (ลอกโต๊ะตลาด 4.1 ของต้นไม้)
pick_p = find(PICK_F)
if not pick_p:
    stop(f"ข่าว {code}: ยังไม่ผ่าน 5.2 ตัดแต่งกิ่ง (ไม่มี {PICK_F})")
picked = json_of(pick_p, PICK_F)
price_rows = [x for x in picked.get("กิ่ง") or [] if x.get("ทาง") == "วัดราคา" and x.get("ใบราคา")]
if stage == "before" and not price_rows:
    answer({"attach": [], "prompt": "## ไม่มีกิ่งราคา\nบก.กิ่งไม่ได้เลือกกิ่งวัดราคาสำหรับข่าวนี้ ให้ตอบ measure เป็น false universe เป็น [] "
                                   "และช่องข้อความอื่นเป็น \"\" กติกาจะส่งชิ้นงานผ่านไปเอง"})
    sys.exit(0)
if stage == "after" and not price_rows:
    print(f"ข่าว {code}: ไม่มีกิ่งราคา ส่งผ่าน")
    answer({"port": "ล็อกรายชื่อ", "files": keep_all([])})
    sys.exit(0)
# ต้นฉบับ D1… ที่โต๊ะตลาดอ่าน: ข่าวต้นทาง · เอกสารของลำต้น · เอกสารของกิ่ง (ถ้า 5.3 ดึงมา) · ตัดตามงบเดียวกับแก่นข่าว
branch = None
if find(BRANCH_F):
    branch = json_of(find(BRANCH_F), BRANCH_F)
    if check_facts(branch, "ข้อเท็จจริงกิ่ง", r"B\d+-\d+"):
        branch = None
docs = documents([("ลำต้น", trunk["แหล่ง"])] + ([("กิ่ง", branch["แหล่ง"])] if branch else []))
day = news_day()
sources, where = {}, {}
sources["D1"] = {"title": news_title, "issuer": "ข่าวต้นทาง (รายงานข่าว)", "published_at": day.isoformat() if day else None,
                 "excerpt": "\n\n".join(x["ข้อความ"] for x in news[1:])}
where["D1"] = {"ไฟล์": rel[raw_p], "แหล่ง": NEWS}
left = DOCS_MAX
for key, d in docs.items():
    if not d["ข้อความ"]:
        continue
    k = f"D{len(sources) + 1}"
    take = d["ข้อความ"][:min(DOC_MAX, max(0, left))]
    left -= len(take)
    pub = d["วันที่เผยแพร่"]
    sources[k] = {"title": d["ชื่อเอกสาร"], "issuer": d["ผู้ออกเอกสาร"],
                  "published_at": pub if re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", pub) else None,
                  **({"date_precision": "ไม่ครบวัน"} if pub and not re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", pub) else {}),
                  "text": take}
    where[k] = {"ไฟล์": d["ไฟล์"], "แหล่ง": d["แหล่ง"], "ชุด": key.split(":")[0]}
ticket = {**price_rows[0]["ใบราคา"], "กิ่ง": price_rows[0]["รหัส"], "คำถามของคนอ่าน": price_rows[0]["คำถาม"]}
now = datetime.datetime.now(timezone.utc)
if stage == "before":
    answer({"attach": [], "prompt": "## แฟ้มของงานนี้\n" + json.dumps(
        {"ใบราคา": ticket, "ต้นฉบับ": sources, "ตัดข้อมูล": now.isoformat()}, ensure_ascii=False)})
    sys.exit(0)

# ---- ตรวจใบล็อก: ลอกจาก price_lock.py ของต้นไม้ (รอบ 4 และ 6 ของการทดสอบบันไดคิด) ทุกตัวอักษรของหลักตรวจ
normal = lambda v: " ".join(str(v).casefold().split())  # noqa: E731
DAY_KINDS = ("daily_close", "daily_yield")
MONTHS = {m: i for i, names in enumerate((
    ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
    ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"), ("october", "oct"), ("november", "nov"),
    ("december", "dec")), 1) for m in names}
THAI_M = {m: i for i, names in enumerate((
    ("มกราคม", "ม.ค."), ("กุมภาพันธ์", "ก.พ."), ("มีนาคม", "มี.ค."), ("เมษายน", "เม.ย."), ("พฤษภาคม", "พ.ค."),
    ("มิถุนายน", "มิ.ย."), ("กรกฎาคม", "ก.ค."), ("สิงหาคม", "ส.ค."), ("กันยายน", "ก.ย."), ("ตุลาคม", "ต.ค."),
    ("พฤศจิกายน", "พ.ย."), ("ธันวาคม", "ธ.ค.")), 1) for m in names}


def says_day(text, d):
    t = normal(text)
    if d.isoformat() in t:
        return True
    for m, n in MONTHS.items():
        if n == d.month and re.search(rf"\b{m}\.?\s+0?{d.day}\b|\b0?{d.day}(st|nd|rd|th)?\s+(of\s+)?{m}\b", t):
            return True
    return any(n == d.month and re.search(rf"(?<!\d)0?{d.day}\s*{re.escape(m)}", t) for m, n in THAI_M.items())


def day_only(s):
    v = str(s.get("published_at") or "")
    if s.get("date_precision") or not re.fullmatch(r"\d{4}-\d{2}-\d{2}([T ].*)?", v):
        return None
    return date.fromisoformat(v[:10])


def event_gaps(a):
    try:
        event = date.fromisoformat(a["event_date"])
    except ValueError:
        return None, [f"event_date ต้องเป็น YYYY-MM-DD ได้ {a['event_date']!r}"]
    k, line = a["date_source"].strip(), a["date_quote"].strip()
    if k not in sources:
        return event, [f"date_source ต้องเป็นรหัสต้นฉบับรหัสเดียวที่บอกวันเกิดเหตุ ({', '.join(sources)}) ได้ {k!r}"]
    pub = day_only(sources[k])
    if not line:
        if pub is None:
            return event, [f"ต้นฉบับ {k} ไม่มีวันเผยแพร่ที่ครบวัน ใช้วันเผยแพร่เป็นวันเกิดเหตุไม่ได้ ให้ยก date_quote ท่อนที่บอกวันเกิดเหตุ"]
        if pub != event:
            return event, [f"event_date {event} ไม่ตรงกับวันเผยแพร่ของ {k} ({pub}) ถ้าวันเกิดเหตุมาจากเนื้อความ ให้ยก date_quote ท่อนที่บอกวันนั้น"]
        return event, []
    if len(normal(line)) < 8 or not any(normal(line) in normal(v) for v in sources[k].values()):
        return event, [f"หา date_quote ในต้นฉบับ {k} ไม่ได้ (คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)"]
    if not says_day(line, event):
        return event, [f"date_quote ไม่ได้บอกวันที่ {event} (ต้องมีวันกับเดือน เช่น October 8 หรือ 8 ต.ค.)"]
    if pub and event > pub:
        return event, [f"วันเกิดเหตุ {event} อยู่หลังวันเผยแพร่ของ {k} ({pub})"]
    return event, []


def zone_of(w):
    try:
        return ZoneInfo(str(w["zone"]).strip())
    except (ZoneInfoNotFoundError, ValueError):
        return None


def locked_window(u, event):
    w = dict(u["window"])
    sym = u["symbol"]
    unit = str(w["unit"]).strip()
    gaps = []
    if (u["feed"] == "chart" and not re.fullmatch(r"[A-Z]{3}", unit)) or (u["feed"] == "fred_yield" and unit != "PERCENT"):
        gaps.append(f"unit ของ {sym} ต้องเป็นสกุลเงินของใบเสนอราคา 3 ตัวอักษร เช่น USD CAD EUR (yield ใช้ PERCENT) ได้ {unit!r}")
    if not all(str(w[k]).strip() for k in ("zone", "unit", "basis")):
        gaps.append(f"window ของ {sym} ต้องมี zone unit และ basis")
    zone = zone_of(w)
    if zone is None:
        return w, gaps + [f"zone ของ {sym} ต้องเป็นชื่อเขตเวลา IANA ของตลาด เช่น America/New_York Asia/Bangkok ได้ {w['zone']!r} "
                          "(ถ้าชื่อถูกแล้ว เครื่องรับงานนี้อาจไม่มีแพ็กเกจ tzdata)"]
    dk = w["kind"] in DAY_KINDS
    ats = []
    for k in ("before_at", "after_at"):
        v = str(w[k]).strip()
        try:
            if dk and re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                at = datetime.datetime.combine(date.fromisoformat(v), time(23, 59, 59), zone)
            else:
                at = datetime.datetime.fromisoformat(v.replace("Z", "+00:00"))
                if at.tzinfo is None or (w["kind"] == "minute_close" and (at.second or at.microsecond)):
                    raise ValueError
                if dk:
                    at = datetime.datetime.combine(at.astimezone(zone).date(), time(23, 59, 59), zone)
            w[k] = at.isoformat()
            ats.append(at)
        except (ValueError, TypeError):
            gaps.append(f"{k} ของ {sym} ใช้ไม่ได้ {v!r} (ราคาปิดรายวันใส่วันซื้อขาย YYYY-MM-DD · ราคารายนาทีใส่เวลา ISO 8601 มี UTC offset)")
    if len(ats) == 2:
        days = [x.astimezone(zone).date() for x in ats]
        if not ats[0] < ats[1] or (dk and days[0] == days[1]):
            gaps.append(f"วันเวลาก่อนกับหลังของ {sym} ต้องเรียงกัน (ราคาปิดรายวันต้องเป็นคนละวัน)")
        elif event and (not days[0] < event < days[1] if dk else w["kind"] == "minute_close" and not days[0] <= event <= days[1]):
            gaps.append(f"ช่วง {days[0]} → {days[1]} ไม่ครอบวันเกิดเหตุ {event}")
    return w, gaps


def pair_of(t, c):
    return (t["window"]["kind"] == c["window"]["kind"] and str(t["window"]["unit"]).strip() == str(c["window"]["unit"]).strip()
            and all(datetime.datetime.fromisoformat(t["window"][k].replace("Z", "+00:00")) ==
                    datetime.datetime.fromisoformat(c["window"][k].replace("Z", "+00:00")) for k in ("before_at", "after_at")))


a = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))["record"]
src = sources.get(a["source"], {})
quote = normal(a["quote"])
whole, gaps = [], []
if a["measure"]:
    if a["source"] not in sources:
        whole.append(f"source ต้องเป็นรหัสต้นฉบับรหัสเดียว ({', '.join(sources)}) ได้ {a['source']!r}")
    elif len(quote) < 8 or not any(quote in normal(v) for v in src.values()):
        whole.append(f"หาเนื้อความที่ใช้อ้างเหตุในต้นฉบับ {a['source']} ไม่ได้ (quote คัดตรงตัวท่อนเดียว ไม่ใส่เครื่องหมายคำพูดครอบ)")
    event, why = event_gaps(a)
    whole += why
    event = None if why else event
    roles = [u["role"] for u in a["universe"]]
    keys = [(u["feed"], u["symbol"].upper().strip()) for u in a["universe"]]
    if set(roles) != {"target", "control"} or len(keys) != len(set(keys)):
        whole.append("รายชื่อซ้ำหรือขาดตัวศึกษาหรือตัวเปรียบเทียบ")
    outside = []
    for u in a["universe"]:
        u["window"], mine = locked_window(u, event)
        if mine:
            u["lock_gaps"] = mine
        gaps += [g for g in mine if "ไม่ครอบวันเกิดเหตุ" not in g]
        outside += [u["symbol"]] if any("ไม่ครอบวันเกิดเหตุ" in g for g in mine) else []
    if outside:
        gaps.insert(0, f"ช่วงของ {', '.join(outside)} ไม่ครอบวันเกิดเหตุ {event}: ใช้ราคาปิดของวันซื้อขายก่อนวันเกิดเหตุ "
                       "และของวันซื้อขายหลังวันเกิดเหตุ (ไม่รู้ชั่วโมงที่ประกาศ ข่าวที่ออกหลังตลาดปิดจะไม่อยู่ในราคาปิดของวันนั้น)")
    good = [u for u in a["universe"] if not u.get("lock_gaps")]
    for t in good:
        if t["role"] == "target" and not any(c["role"] == "control" and pair_of(t, c) for c in good):
            gaps.append(f"{t['symbol']} ({t['window']['unit']}) ไม่มีตัวเปรียบเทียบที่ชนิดราคา สกุลเงิน และวันเวลาตรงกัน "
                        "เพิ่มตัวเทียบของตลาดเดียวกัน เช่น ดัชนีหลักหรือกองทุนดัชนีของตลาดนั้น")
            t["unpaired"] = True
if (whole or gaps) and not last:
    stop("ใบล็อกยังใช้ไม่ได้: " + " · ".join((whole + gaps)[:6]), retry=True)
a["published_at"] = src.get("published_at")
a["window_rule"] = "exact-window/1"
a["lock_sha256"] = hashlib.sha256(json.dumps(a, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
a["locked_at"] = now.isoformat()
lock = {"ข่าว": code, "กิ่ง": ticket["กิ่ง"], "ใบราคา": ticket, "แผน": a, "ปัญหาทั้งใบ": whole, "ปัญหารายตัว": gaps,
        "เอกสาร": {k: where[k] for k in sources}}
print(f"ข่าว {code} → ล็อกราคา {len(a['universe'])} ตัว · วัด {a['measure']} · ปัญหาทั้งใบ {len(whole)} · รายตัว {len(gaps)}")
done(LOCK_F, lock, port="ล็อกรายชื่อ")
