"""กติกาของ 3 กล่อง AI ในกรุ๊ป "4 · แก่นข่าว v2" (เฝ้า 3 · สาย v2 · ชุด D · 4 ธ.ค. 2569) ไฟล์เดียวใช้ทั้ง 3 กล่อง
บอกกล่องจากชื่อกล่อง:
    "...บอกแก่นข่าว..."         4.1 ห้องถามตรง: แก่นชั่วคราวหนึ่งประโยค ทุกส่วนคัดคำจากเอกสารตรงตัว
    "...ผิดจากที่คาด..."         4.2 ห้องความคาดหมาย: เทียบสิ่งที่มีคนคาดไว้ก่อนกับผลจริง · งดตอบได้เมื่อไม่มีหลักฐาน
    "...ชั่งน้ำหนักแก่นข่าว..."   4.3 บก.: เลือกแก่นจากสองห้อง ให้เอกสารตัดสินคำ → ใบแก่นข่าว-<id>.md + _แก่นข่าว-<id>.json
ที่มา: โรงงานต้นไม้ กรุ๊ป 5 (5.4 core_direct · 5.5 core_expect · 5.6 core_editor, core_form.py) ปรับให้อ่านไฟล์ตามสัญญาไฟล์ v2
แทนแฟ้ม JSON ของต้นไม้ · ห้องแยกกันจริง (ตรวจได้ตั้งแต่รอบแรก):
  · 4.2 ทำคำสั่งจากไฟล์ของลำต้นเท่านั้น ไม่เคยอ่าน _ห้องแก่น-<id>.json ของ 4.1 (ไฟล์นั้นติดชิ้นงานไปด้วยตามกติกากลางข้อ 2
    แต่ AI ไม่เห็น เพราะกติกาไม่แนบไฟล์ใดเลย attach = [] แล้วเขียนคำสั่งเอง)
  · ห้องละรหัสห้อง (canary) จากเลขงาน ต้องตอบกลับมาตรงตัว · บก. เห็นคำตอบของห้องโดยตัดรหัสห้องออก และสลับลำดับตามรหัสข่าว
before: ทำคำสั่ง (แฟ้มข่าว: ผู้อ่าน · ข่าวต้นทาง N# · ข้อเท็จจริงลำต้น T# · ต้นฉบับเต็ม · บทสรุปของนักเจาะ)
after:  ตรวจคำตอบ (คำยกตรงตัวในเอกสารของรหัสที่อ้าง · กฎของห้อง · ห้ามชื่อสำนักข่าวในแก่น) · ผิดครั้งแรก = ให้ AI ตอบใหม่
        พร้อมเหตุผล · ครั้งที่สองที่ยังผิด = ใช้ได้แต่จดข้อที่ผิดไว้ และส่วนของแก่นที่พิสูจน์ไม่ได้ถูกย้ายออกจากส่วนประกอบ
"""
#@วาง ชิ้นงาน

ROLES = {"บอกแก่นข่าว": "core", "ผิดจากที่คาด": "expect", "ชั่งน้ำหนักแก่นข่าว": "editor"}
STAGES = ["มีคนเสนอหรือคาดการณ์", "ประกาศหรือตัดสินแล้ว", "เริ่มใช้หรือลงมือแล้ว", "เกิดผลที่วัดได้แล้ว"]
EXPECT = ["เกินคาด", "ต่ำกว่าคาด", "ตามคาด", "งดตอบ"]
BEAT = re.compile(r"(เกิน|ดีกว่า|ต่ำกว่า|สูงกว่า|แย่กว่า|น้อยกว่า|มากกว่า)(ที่)?(ตลาด)?(คาด|ความคาดหมาย|ความคาดหวัง)")
SAID = re.compile(r"(ระบุว่า|รายงานว่า|กล่าวว่า|ระบุ|ชี้แจงว่า|ตามที่)")
ROOM_FILE = {"core": f"_ห้องแก่น-{code}.json", "expect": f"_ห้องคาดหมาย-{code}.json"}
CARD_MD, CARD_JSON = f"ใบแก่นข่าว-{code}.md", f"_แก่นข่าว-{code}.json"

found = [r for k, r in ROLES.items() if k in str(info.get("box_label") or "")]
if len(found) != 1:
    stop(f"ชื่อกล่อง {info.get('box_label')!r} ต้องมีคำใดคำหนึ่ง: {', '.join(ROLES)} (กติกานี้ใช้กับ 4.1–4.3 ของกรุ๊ปแก่นข่าว)")
role = found[0]
missing = [what for what, p in ((f"ข่าวต้นทาง (ข่าวต้นทาง-{code}.md)", raw_p), ("ใบงาน", sheet_p), ("ผลเจาะ", dig_p),
                                ("ข้อเท็จจริงลำต้น", facts_p), ("ผู้อ่านเป้าหมาย (_คัดข่าว)", reader)) if not p]
if missing:
    stop(f"ข่าว {code}: ชิ้นงานขาด {', '.join(missing)} · แก่นข่าวต้องอ่านลำต้นที่ครบ จึงพักงานไว้ (ส่งไฟล์ที่ขาดมาก่อน)")
bad = check_facts(trunk, "ข้อเท็จจริงลำต้น", r"T\d+")
if bad:
    stop("ไฟล์ข้อเท็จจริงลำต้นผิดรูป: " + " · ".join(bad[:8]))
docs = documents([("ลำต้น", trunk["แหล่ง"])])
order = list(dict.fromkeys(f"ลำต้น:{f['แหล่ง']}" for f in trunk["ข้อเท็จจริง"] if f["แหล่ง"])) + \
    [k for k in docs if k not in {f"ลำต้น:{f['แหล่ง']}" for f in trunk["ข้อเท็จจริง"]}]
ev = evidence_of(docs)
DIG_PARTS = ("คำตอบสั้น", "เกิดอะไรขึ้น", "ทำไม / เบื้องหลัง", "ตัวเลขเทียบ", "ใครได้ใครเสีย", "ต่อไปต้องจับตา", "ช่องว่างและข้อขัดกัน")
file_in = {
    "ผู้อ่าน": reader,
    "ผู้อ่านหลักในใบงาน": one_line(sheet.get("ผู้อ่านหลัก")),
    "วันที่ข่าว": news_time,
    "ข่าวต้นทาง": news,
    "คำถามลำต้น": sheet.get("คำถามลำต้น", ""),
    "บทสรุปของนักเจาะ": {k: v for k, v in dig.items() if k.startswith(DIG_PARTS)},
    "ข้อเท็จจริงลำต้น": trunk_facts(),
    "ต้นฉบับเต็ม": full_texts(docs, order),
}


def canary(r: str) -> str:
    return f"{r}-" + hashlib.sha256(f"{info.get('box_id')}|{job}|{code}".encode()).hexdigest()[:8]


def room(r: str) -> dict:
    p = find(ROOM_FILE[r])
    if not p:
        stop(f"ข่าว {code}: ยังไม่มีคำตอบของ {'4.1 ห้องถามตรง' if r == 'core' else '4.2 ห้องความคาดหมาย'} ({ROOM_FILE[r]}) "
             "· บก. ต้องได้ชิ้นงานที่ผ่านทั้งสองห้องก่อน")
    d = json_of(p, ROOM_FILE[r])
    a = dict(d.get("คำตอบ") or {})
    a.pop("รหัสห้อง", None)
    if d.get("ข้อที่ตรวจไม่ผ่าน"):
        a["ข้อที่ระบบตรวจไม่ผ่าน"] = d["ข้อที่ตรวจไม่ผ่าน"]
    if d.get("ลดเป็นงดตอบ"):  # ห้องความคาดหมายที่ตรวจไม่ผ่านสองครั้ง: บก. เห็นเป็นงดตอบ (ทางที่อ้างน้อยกว่า)
        a.update(สถานะ="งดตอบ", แก่น="", ส่วนประกอบ=[], หมายเหตุระบบ=d["ลดเป็นงดตอบ"])
    return a


def shown_rooms() -> list:
    """สองห้องแบบที่ บก. เห็น: ไม่มีรหัสห้อง · ลำดับสลับตามรหัสข่าว (ห้อง 1 ไม่จำเป็นต้องเป็นห้องถามตรง)"""
    rooms = [room("core"), room("expect")]
    if int(hashlib.sha256(code.encode()).hexdigest(), 16) % 2:
        rooms.reverse()
    return [{"ห้อง": f"ห้อง {k}", "ข้อเสนอ": a} for k, a in enumerate(rooms, 1)]


if stage == "before":
    if role == "editor":
        rooms = shown_rooms()
        voters = [r["ห้อง"] for r in rooms if r["ข้อเสนอ"].get("แก่น")]
        prompt = "## แฟ้มข่าวและข้อเสนอของห้อง\n" + json.dumps(
            {"แฟ้ม": file_in, "ห้อง": rooms, "คู่ที่ต้องตัดสิน": [{"ก": a, "ข": b} for i, a in enumerate(voters) for b in voters[i + 1:]]},
            ensure_ascii=False)
    else:
        prompt = f"## รหัสห้อง\n{canary(role)}\n\n## แฟ้มของงานนี้\n" + json.dumps(file_in, ensure_ascii=False)
    print(f"ข่าว {code} · {role} · คำสั่ง {len(prompt):,} ตัวอักษร · ต้นฉบับเต็ม {sum(1 for x in file_in['ต้นฉบับเต็ม'] if x.get('ข้อความ'))} ฉบับ")
    answer({"attach": [], "prompt": prompt})
    sys.exit(0)

reply = json.loads((job / "_form_answer.json").read_text(encoding="utf-8-sig"))
port, a = reply["port"], reply["record"]
last = int(info.get("attempt") or 1) >= 2  # ครั้งที่สองขึ้นไป: คำตอบใช้ได้พร้อมจดข้อที่ผิด (แบบต้นไม้)


def parts_check(items: list, where: str) -> tuple:
    """(ส่วนที่ผ่าน, ส่วนที่ไม่ผ่าน พร้อมเหตุ) · ใส่ ตรวจคำยก ให้ทุกส่วน (โปรแกรมเป็นคนใส่ AI ใส่ไม่ได้)"""
    ok, out = [], []
    for i, p in enumerate(items, 1):
        why = quote_misses(f"{where}", [p], ev)
        status = "ตรง" if not why else ("ไม่มีต้นฉบับ" if p.get("รหัส") not in ev else "ไม่พบในต้นฉบับ")
        q = {**p, "ตรวจคำยก": status}
        (out if why else ok).append({**q, "เหตุ": why[0].replace(f"{where} ข้อ 1", f"{where} ข้อ {i}")} if why else q)
    return ok, out


def finish(name: str, doc: dict, extra: list = ()) -> None:
    files = keep_all([name, *[x["name"] for x in extra]]) + [{"name": f"{code}/{name}", "json": doc}] + \
        [{"name": f"{code}/{x['name']}", **{k: v for k, v in x.items() if k != "name"}} for x in extra]
    answer({"port": port, "files": files})
    sys.exit(0)


problems = []
if role in ("core", "expect"):
    if a.get("รหัสห้อง") != canary(role):
        problems.append(f"รหัสห้อง ต้องคัดจากหัวข้อ \"รหัสห้อง\" ตรงตัว ({canary(role)})")
    good, failed = parts_check(a.get("ส่วนประกอบ") or [], "ส่วนประกอบ")
    _, extra_bad = parts_check(a.get("ข้อเท็จจริงเสริม") or [], "ข้อเท็จจริงเสริม")
    problems += [x["เหตุ"] for x in failed + extra_bad]
    if outlet_of(a.get("แก่น")):
        problems.append(f"แก่นมีชื่อสำนักข่าว ({outlet_of(a.get('แก่น'))}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
    if role == "core":
        if not one_line(a.get("แก่น")):
            problems.append("ไม่มีแก่น")
        elif not a.get("ส่วนประกอบ"):
            problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
    else:
        abstain = a.get("สถานะ") == "งดตอบ"
        if abstain:
            if one_line(a.get("แก่น")) or a.get("ส่วนประกอบ") or any(one_line(a.get(k)) for k in ("ใครคาด", "คาดอะไร", "คำยกฝั่งคาด")):
                problems.append("งดตอบ ต้องตอบ แก่น เป็น \"\" ส่วนประกอบ เป็น [] และ ใครคาด คาดอะไร คำยกฝั่งคาด เป็น \"\" "
                                "(เขียนสิ่งที่ต้องหาไว้ใน ยังไม่รู้)")
            if len(one_line(a.get("ยังไม่รู้"))) < 10:
                problems.append("งดตอบ ต้องบอกใน ยังไม่รู้ ว่าขาดหลักฐานอะไร และต้องหาเอกสารแบบไหน")
        else:
            for k in ("ใครคาด", "คาดเมื่อไร", "คาดอะไร", "ผลจริง", "เทียบกันได้ไหม", "แก่น"):
                if not one_line(a.get(k)):
                    problems.append(f"สถานะ {a.get('สถานะ')} ต้องมี {k} (ถ้าขาดข้อใด ให้งดตอบ)")
            sides = [{"รหัส": a.get("รหัสฝั่งคาด", ""), "คำยก": a.get("คำยกฝั่งคาด", "")},
                     {"รหัส": a.get("รหัสฝั่งจริง", ""), "คำยก": a.get("คำยกฝั่งจริง", "")}]
            problems += [m.replace("ข้อ 1", "ฝั่งคาด").replace("ข้อ 2", "ฝั่งจริง") for m in quote_misses("ความคาดหมาย", sides, ev)]
            if not a.get("ส่วนประกอบ"):
                problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
    if problems and not last:
        stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(problems[:12]), retry=True)
    doc = {"ข่าว": code, "ห้อง": "ถามตรง" if role == "core" else "ความคาดหมาย", "รหัสห้อง": canary(role), "คำตอบ": a,
           **({"ข้อที่ตรวจไม่ผ่าน": problems} if problems else {})}
    if role == "expect" and problems and a.get("สถานะ") != "งดตอบ":
        doc["ลดเป็นงดตอบ"] = "ครั้งที่สองยังตรวจไม่ผ่าน ระบบจึงถือว่างดตอบ (ทางที่อ้างน้อยกว่า)"
    port = "ส่งต่อ"
    finish(ROOM_FILE[role], doc)

# ---- 4.3 บก.ชั่งน้ำหนักแก่นข่าว
rooms = shown_rooms()
expect_doc = json_of(find(ROOM_FILE["expect"]), ROOM_FILE["expect"])
ex = expect_doc.get("คำตอบ") or {}
abstained = ex.get("สถานะ") == "งดตอบ" or bool(expect_doc.get("ลดเป็นงดตอบ"))
if port != "แก่นข่าว":
    stop("4.3 ส่งได้ทางเดียวคือ แก่นข่าว (สาย v2 ไม่พักข่าวเพราะหลักฐานน้อยหรือข้อเท็จจริงขัดกัน: ให้เขียนแก่นที่สั้นแต่จริง "
         "แล้วบอกจุดขัดใน จุดขัดกัน และ ยังไม่รู้)", retry=True)
core = one_line(a.get("แก่น"))
good, failed = parts_check(a.get("ส่วนประกอบ") or [], "ส่วนประกอบ")
problems += [x["เหตุ"] for x in failed]
for where in ("แก่นรอง", "ข้อที่ห้องส่วนน้อยเห็น"):
    _, b2 = parts_check(a.get(where) or [], where)
    problems += [x["เหตุ"] for x in b2]
if not core:
    problems.append("ไม่มีแก่น")
elif not a.get("ส่วนประกอบ"):
    problems.append("มีแก่นแต่ไม่มีส่วนประกอบ")
if outlet_of(core):
    problems.append(f"แก่นมีชื่อสำนักข่าว ({outlet_of(core)}) ให้อ้างคนพูดจริงหรือผู้ออกเอกสารแทน")
if abstained and BEAT.search(core) and not SAID.search(core):
    problems.append("ห้องความคาดหมายงดตอบ: ห้ามเขียนว่าเกินคาด/ต่ำกว่าคาดเป็นข้อเท็จจริง ให้บอกว่าใครเป็นคนพูด หรือตัดออก")
voters = [r["ห้อง"] for r in rooms if r["ข้อเสนอ"].get("แก่น")]
if len(voters) == 2 and not a.get("คู่ที่ตัดสิน"):
    problems.append("ต้องตัดสินคู่ ห้อง 1 กับ ห้อง 2")
if any(s not in voters for s in a.get("ห้องที่หนุน") or []):
    problems.append(f"ห้องที่หนุน ต้องเป็นห้องที่เสนอแก่น ({', '.join(voters) or 'ไม่มี'})")
if problems and not last:
    stop("คำตอบไม่ผ่านการตรวจ: " + " · ".join(problems[:12]), retry=True)


def expectation() -> dict:
    """ผิดจากที่คาด ตามสัญญาไฟล์: จากห้องความคาดหมาย (ห้องที่ไม่เห็นแก่นของห้องอื่น) · แหล่ง = S ของรหัสฝั่งคาด"""
    if abstained:
        return {"สถานะ": "งดตอบ", "ใครคาด": "", "คาดอะไร": "", "ผลจริง": "", "แหล่ง": "", "รหัส": "",
                "เหตุ": one_line(ex.get("ยังไม่รู้")) or one_line(expect_doc.get("ลดเป็นงดตอบ"))}
    k = ex.get("รหัสฝั่งคาด", "")
    f = next((x for x in trunk["ข้อเท็จจริง"] if x["รหัส"] == k), None)
    return {"สถานะ": ex.get("สถานะ"), "ใครคาด": one_line(ex.get("ใครคาด")), "คาดเมื่อไร": one_line(ex.get("คาดเมื่อไร")),
            "คาดอะไร": one_line(ex.get("คาดอะไร")), "ผลจริง": one_line(ex.get("ผลจริง")),
            "แหล่ง": f["แหล่ง"] if f else (NEWS if k == NEWS else ""), "รหัส": k, "คำยก": ex.get("คำยกฝั่งคาด", "")}


part = lambda p: {"ส่วน": p.get("ส่วน", ""), "ข้อความ": p.get("ข้อความ", ""), "รหัส": p.get("รหัส", ""),  # noqa: E731
                  "คำยก": p.get("คำยก", ""), "ตรวจคำยก": p["ตรวจคำยก"]}
exp = expectation()
card = {
    "ข่าว": code, "แก่น": core, "เปลี่ยนอะไร": one_line(a.get("เปลี่ยนอะไร")), "ให้ใคร": one_line(a.get("ให้ใคร")),
    "ขั้นของเหตุการณ์": a.get("ขั้น"), "ณ เมื่อไร": one_line(a.get("ณเมื่อไร")), "เทียบกับ": one_line(a.get("เทียบกับ")),
    "ส่วนประกอบ": [part(p) for p in good],
    "ส่วนที่ตรวจไม่ผ่าน": [{**part(p), "เหตุ": p["เหตุ"]} for p in failed],
    "แก่นผ่านตรวจครบ": not failed and not problems,
    "ผิดจากที่คาด": exp,
    "ยังไม่รู้": one_line(a.get("ยังไม่รู้")), "ถ้าเจอสิ่งนี้ต้องแก้แก่น": one_line(a.get("ถ้าเจอต้องเปลี่ยน")),
    "ตัดออกจากแก่น": one_line(a.get("ตัดออกจากแก่น")), "คำอธิบายอื่นที่ยังตัดไม่ได้": one_line(a.get("คำอธิบายอื่นที่ยังตัดไม่ได้")),
    "แก่นรอง": a.get("แก่นรอง") or [], "ข้อที่ห้องส่วนน้อยเห็น": a.get("ข้อที่ห้องส่วนน้อยเห็น") or [],
    "คำถามชวนอ่าน": one_line(a.get("คำถามชวนอ่าน")), "ฉากเปิด": one_line(a.get("ฉากเปิด")),
    "ห้องที่หนุน": a.get("ห้องที่หนุน") or [], "ที่มาร่วม": one_line(a.get("ที่มาร่วม")),
    **({"ข้อที่ตรวจไม่ผ่าน": problems} if problems else {}),
}
cell = lambda s: one_line(s).replace("|", "/")  # noqa: E731
lines = [f"# ใบแก่นข่าว — {code}", "", "## แก่นข่าว", "", core or "(ไม่มีแก่น)", "",
         f"- เปลี่ยนอะไร: {card['เปลี่ยนอะไร'] or '-'}", f"- ให้ใคร: {card['ให้ใคร'] or '-'}",
         f"- ขั้นของเหตุการณ์: {card['ขั้นของเหตุการณ์'] or '-'} · ณ: {card['ณ เมื่อไร'] or '-'} · เทียบกับ: {card['เทียบกับ'] or '-'}",
         *(["- ⚠ แก่นนี้มีส่วนที่ตรวจกับเอกสารไม่ผ่าน (ดูหัวข้อ ส่วนที่ตรวจไม่ผ่าน) ใช้ได้เฉพาะส่วนที่ผ่าน"] if failed else []), "",
         "## ส่วนประกอบและหลักฐาน", "", "| ส่วน | ข้อความ | รหัส | คำยกจากเอกสาร | ตรวจคำยก |", "|---|---|---|---|---|",
         *[f"| {cell(p['ส่วน'])} | {cell(p['ข้อความ'])} | {p['รหัส']} | {cell(p['คำยก'])} | {p['ตรวจคำยก']} |" for p in card["ส่วนประกอบ"]], ""]
if failed:
    lines += ["## ส่วนที่ตรวจไม่ผ่าน (ห้ามใช้เป็นข้อเท็จจริง)", "",
              *[f"- {cell(p['ข้อความ'])} · {p['รหัส']} · {p['เหตุ']}" for p in card["ส่วนที่ตรวจไม่ผ่าน"]], ""]
lines += ["## ผิดจากที่คาดไหม", "",
          (f"- งดตอบ: ไม่มีหลักฐานว่าใครคาดอะไรไว้ก่อน · ห้ามเขียนว่าเกินคาดหรือต่ำกว่าคาดเป็นข้อเท็จจริง · {exp['เหตุ']}"
           if exp["สถานะ"] == "งดตอบ" else
           f"- {exp['สถานะ']}: {exp['ใครคาด']} คาด {exp['คาดอะไร']} ({exp.get('คาดเมื่อไร') or '-'}) · ผลจริง {exp['ผลจริง']} · {exp['รหัส']}"), "",
          "## ยังไม่รู้ (ห้ามเขียนเกิน)", "", card["ยังไม่รู้"] or "-", "",
          "## ถ้าค้นต่อแล้วเจอสิ่งนี้ ต้องแก้แก่น", "", card["ถ้าเจอสิ่งนี้ต้องแก้แก่น"] or "-", "",
          "## ตัดออกจากแก่น", "", card["ตัดออกจากแก่น"] or "-", "",
          "## คำอธิบายอื่นที่ยังตัดไม่ได้", "", card["คำอธิบายอื่นที่ยังตัดไม่ได้"] or "-", ""]
if card["แก่นรอง"]:
    lines += ["## แก่นรอง", "", *[f"- {cell(x.get('แก่น'))} · {x.get('รหัส')} \"{cell(x.get('คำยก'))}\"" for x in card["แก่นรอง"]], ""]
if card["ข้อที่ห้องส่วนน้อยเห็น"]:
    lines += ["## ข้อเท็จจริงที่ห้องส่วนน้อยเห็น", "",
              *[f"- {cell(x.get('ข้อเท็จจริง'))} · {x.get('รหัส')} · ใช้ในแก่นไหม: {cell(x.get('ใช้ไหม'))}" for x in card["ข้อที่ห้องส่วนน้อยเห็น"]], ""]
lines += ["## ข้อเสนอเปิดเรื่อง", "", f"- คำถามชวนอ่าน: {card['คำถามชวนอ่าน'] or '-'}", f"- ฉากเปิด: {card['ฉากเปิด'] or '-'}", "",
          "## ห้องที่เห็นด้วยและจุดขัดกัน", "", f"- ห้องที่หนุนแก่นนี้: {', '.join(card['ห้องที่หนุน']) or 'ไม่มี'}",
          *[f"- {x.get('ก')} กับ {x.get('ข')}: {x.get('ความสัมพันธ์')} ({cell(x.get('คำที่ชี้'))})" for x in a.get("คู่ที่ตัดสิน") or []],
          *[f"- ขัดกันเรื่อง {cell(x.get('เรื่อง'))}: เอกสาร {x.get('รหัส')} บอกว่า \"{cell(x.get('คำยก'))}\" → {cell(x.get('ตัดสิน'))}"
            for x in a.get("จุดขัดกัน") or []], ""]
if problems:
    lines += ["## ข้อที่ตรวจไม่ผ่านหลังตอบสองครั้ง", "", *[f"- {cell(x)}" for x in problems], ""]
lines += ["## ไฟล์ที่ส่งต่อ", "", f"- ใบแก่นข่าวสำหรับโปรแกรม: [{CARD_JSON}]({CARD_JSON})",
          f"- คำตอบของสองห้อง: [{ROOM_FILE['core']}]({ROOM_FILE['core']}) · [{ROOM_FILE['expect']}]({ROOM_FILE['expect']})",
          f"- ผลเจาะ: [ผลเจาะ-{code}.md](ผลเจาะ-{code}.md) · ทุกไฟล์ที่รับมาส่งต่อครบตรงทุกไบต์", ""]
print(f"ข่าว {code} → แก่นข่าว · ส่วนประกอบ {len(good)} ผ่าน / {len(failed)} ไม่ผ่าน · ความคาดหมาย {exp['สถานะ']}")
port = "แก่นข่าว"
finish(CARD_JSON, card, [{"name": CARD_MD, "text": "\n".join(lines)}])
