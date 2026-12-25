"""เดินต้นไม้จริงตั้งแต่หลังเจาะรอบแรกจนจบ ด้วยคำตอบ AI สุ่ม (0 token) · สุ่มงานล้ม · ตรวจ: จบเอง ไม่ส่งซ้ำ ไม่มีคำถามหายเงียบ ของเติมไปถึงงานเขียน ชุดไม่เกินขนาด
และกล่อง แตกข่าว ของเฝ้า 4 ได้จำนวนข่าว = ลำต้น + กิ่งที่จัดเป็นข่าว พอดี · python เดินวง.py [จำนวนต้น] [เมล็ด]"""
from ห้องวง import *; import random, time
from concurrent.futures import ThreadPoolExecutor
SPLIT_PY = W / "เฝ้า3_รื้อเพดาน_17ธค/กล่อง/แตกข่าว.py"; MERGE = next(DEV.glob("4.13*")); SLOTS = ["เกิดอะไร", "ทำไม", "ฐานเทียบ", "ผลต่อใคร", "ต่อไป"]
pickw = lambda R, **k: R.choices(list(k), list(k.values()))[0]  # noqa: E731
word = lambda R: "".join(R.choice("กขคงจฉชซฌญฎฏฐฑฒณดตถทธนบปผฝพฟภมยรลวศษสหอฮ") for _ in range(24))  # noqa: E731


def brain(R, big, rich=0):
    """rich = จำนวนครั้งแรกที่ตอบแบบแตกเก่ง (ต้นไม้ลึก) หลังจากนั้นตอบแบบทั่วไป ต้นไม้จึงหยุดเอง"""
    left = [rich]; hot = lambda: left[0] > 0  # noqa: E731
    own = re.compile(r"^- (T|B\d+) ", re.M)
    def ask(no, said):
        left[0] -= 1
        if no == "4.6":
            fs = re.findall(r"^- (G\d+-\d+) ", said, re.M); gs = re.findall(r"^### กิ่ง (G\d+)", said, re.M); can = own.findall(said.split("## ข่าวที่รับของเติมได้")[1].split("# กิ่งที่เพิ่งเจาะได้")[0]) + ["ไม่มี", "B999"]
            return {"port": "ตัดแล้ว", "record": {"ข้อ": [{"รหัส": f, "ซ้ำกับ": pickw(R, ไม่ซ้ำ=9, T1=1), "ช่อง": R.choice(SLOTS + ["ไม่มี"]), "ขาดแบบไหน": pickw(R, ขาดคำตอบหลัก=5, ขาดรายละเอียดเสริม=3, ไม่ขาดอะไร=2)} for f in fs],
                    "แถว": [{"กิ่ง": g, "ใจความ": "x", "เรื่องของใคร": pickw(R, ผู้อ่านของข่าวนี้=9, คนกลุ่มอื่น=1), "เกี่ยวกับเหตุการณ์ของข่าวนี้": pickw(R, ใช่=9, ไม่ใช่=1), "มีเรื่องของตัวเอง": pickw(R, เหตุการณ์=2, ผลกระทบ=1, ไม่มี=.4 if hot() else 3), "อ่านเดี่ยว": pickw(R, ได้=5, ขาดบริบท=3, ไม่ได้=.4 if hot() else 2), "เติมให้": R.choice(can)} for g in gs]}}
        if no == "4.7":
            b = json.loads(said[said.index("{"):said.rindex("}") + 1]); ev = {}; rows, gaps = [], []
            for f in b["หลักฐานใหม่"]: ev.setdefault("T" if f["รหัส"][0] == "T" else f["รหัส"].split("-")[0], []).append(f["รหัส"])
            Q = lambda k, p: {"คำถาม": (f"{word(R)}?" if R.random() < p else ""), "ผู้อ่านได้อะไร": "x", "หลักฐาน": R.choice(ev[k]), "เอกสารที่มีคำตอบ": "รายงาน", "โอกาสเจอ": pickw(R, สูง=6, กลาง=3, ต่ำ=1), "คำค้น": "q", "คำค้นสำรอง": "q", "ช่องที่ต้องได้": "x"}  # noqa: E731
            for x in b["กิ่งที่ต้องดูช่อง"]: gaps += [{"กิ่ง": x["กิ่ง"], "ช่อง": s, "สถานะ": pickw(R, พอ=4, ไม่จำเป็น=2, ขาดสำคัญ=4), **Q(x["กิ่ง"], .95)} for s in SLOTS]
            for x in b["กิ่งที่พร้อมแตก"]: rows += [{"กิ่ง": x["กิ่ง"], "ทิศ": d, **Q(x["กิ่ง"], .6), "ใกล้ข่าว": pickw(R, ตรง=7, อ้อม=3), "เหตุที่ไม่แตก": ""} for d in ["ขั้นถัดไปและเงื่อนไขอนาคต", "ฐานเดิมและอดีต", "ธุรกิจและกลไกส่งผ่าน", "ทางเลือกที่ผู้อ่านลงมือได้", "กติกา สิทธิ และผู้รับผิดชอบ"]]
            return {"port": "ยังโต", "record": {"อ่านเพิ่ม": [], "ช่องว่าง": gaps, "แถว": rows}}
        qs = re.findall(r"^- (Q\d+) ", said, re.M); can = own.findall(said.split("## ข่าวที่รับของเติมได้")[1].split("## คำถามที่รอเจาะ")[0]) + ["ไม่มี"]
        return {"port": "ยังโต", "record": {"แถว": [{"รหัส": q, "ทำข่าวแล้วใน": "ไม่มี", "ตอบแล้วใน": pickw(R, ไม่มี=19, T1=1), "ซ้ำกับ": R.choice(qs) if R.random() < .05 else "ไม่มี", "เรื่องของข่าวนี้ไหม": pickw(R, ใช่=8, ไม่=0 if hot() else 2), "ผู้อ่านได้อะไร": R.choice(["เข้าใจเหตุการณ์ของข่าวดีขึ้น", "รู้ว่าต้องทำอะไรหรือกระทบตัวเองแค่ไหน"] + ["แค่รายละเอียดปลีกย่อย"] * (not hot())),
                "มีคำตอบเผยแพร่แล้วไหม": pickw(R, น่าจะมี=8, ยังไม่เกิดหรือไม่มีใครเปิดเผย=0 if hot() else 2), "มีเรื่องของตัวเอง": pickw(R, เหตุการณ์=2, ผลกระทบ=2, ไม่มี=1 if hot() else 4), "คนไม่ได้อ่านข่าวแม่อยากอ่านไหม": pickw(R, อยากอ่าน=6, ไม่=1 if hot() else 4), "เติมช่อง": R.choice(SLOTS + ["ไม่มี"]), "เติมให้": R.choice(can)} for q in qs]}}
    return ask


def dig(R, code, files, big):
    sheet = J(files, "_กิ่งที่เลือก-"); assert 1 <= len(sheet["กิ่ง"]) <= 2; facts, rows = [], []
    for i, b in enumerate(sheet["กิ่ง"]):
        n = R.choice([0, 1, 2, 3, 3]); files = {**files, f"ต้นฉบับ/กิ่ง-{b['รหัส']}-1-x.md": f"Source: x\n\nหน้า {b['รหัส']}".encode()}
        facts += [{"รหัส": f"{b['รหัส']}-{j + 1}", "กิ่ง": b["รหัส"], "หัวข้อ": "x", "ข้อความ": f"ข้อปลอม {b['รหัส']} ที่ {j} {word(R)}", "แหล่ง": f"S{i + 1}", "คำยก": f"quote {b['รหัส']} {j} {word(R)} " * big, "ตรวจคำยก": "ตรง" if R.random() < .9 else "ไม่พบในต้นฉบับ", "ชนิด": "ข้อเท็จจริง"} for j in range(n)]
        rows.append({"รหัส": b["รหัส"], "คำถาม": b["คำถาม"], "ผล": "ได้คำตอบ" if n else "ไม่พบ", "คำตอบสั้น": f"คำตอบ {b['รหัส']}" if n else "", "ช่องว่าง": "", "คำค้นที่ใช้": ["q"], "ความต้องการแฝง": "", "ข้อเท็จจริง": []})
    reg = {f"S{i + 1}": {"url": f"https://{b['รหัส']}.test", "ผู้ออกเอกสาร": "x", "ชื่อเอกสาร": "x", "วันที่เผยแพร่": "", "ไฟล์ต้นฉบับ": [f"ต้นฉบับ/กิ่ง-{b['รหัส']}-1-x.md"], "กิ่ง": b["รหัส"]} for i, b in enumerate(sheet["กิ่ง"])}
    return {**files, f"_ข้อเท็จจริงกิ่ง-{code}.json": dump({"ข่าว": code, "หมวด": "", "แหล่ง": reg, "ข้อเท็จจริง": facts, "กิ่ง": rows, "ดึงไม่ได้": []}), f"ผลกิ่ง-{code}.md": b"x"}


def downstream(code, f, first):
    """4.13 รวมผลกิ่ง และ แตกข่าว ตัวจริง → รหัสข่าวที่ได้"""
    d = Path(tempfile.mkdtemp(prefix="anvil-s-"))
    try:
        for k, v in f.items(): p = d / "in/รับ" / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
        for o in ("ข่าว", "รวมผลกิ่ง"): (d / "out" / o).mkdir(parents=True)
        (d / "in/รับ/_data-1.json").write_text(json.dumps({"folder": code}), encoding="utf-8"); (d / "ports.json").write_text(json.dumps({"inputs": {"รับ": "in/รับ"}, "outputs": {"ข่าว": "out/ข่าว", "รวมผลกิ่ง": "out/รวมผลกิ่ง"}}, ensure_ascii=False), encoding="utf-8")
        for s in (MERGE / "รวมผลกิ่ง.py", SPLIT_PY):
            run_here(s, [], f"{code} {s.name}", cwd=d)
        return sorted(x.name for x in (d / "out/ข่าว").iterdir())
    finally: shutil.rmtree(d, ignore_errors=True)


def walk(code, seed, fall=.03, big=1, rich=0, limit=250):
    R = random.Random(f"{code}{seed}"); ask, notes = brain(R, big, rich), {N: f"# {N}\n", f"{N} · 2": "# x\n"}; f = start(code); own0 = {k: v for k, v in f.items() if not k.startswith(("_ข้อเท็จจริงลำต้น", "_กิ่งที่เลือก", "_ข้อเท็จจริงกิ่ง", "ผลกิ่ง"))}
    ships, at, n, fell, ended = [], "4.6", 0, 0, False
    while True:
        n += 1; assert n < limit * 4, f"{code} ไม่หยุด"
        if n > 1 and R.random() < fall: at, fell = "4.9", fell + 1
        port, f = step(at, code, f, ask, notes if at == "4.8" else None)
        if at == "4.9":
            if port == "ไปต่อ": ships.append(f)
            if port != "โตต่อ": ended = True; break
            at = "4.8"; continue
        if at in ("4.6", "4.7"): at = {"4.6": "4.7", "4.7": "4.8"}[at]; continue
        if port == "จบแล้ว": break
        if port == "สุดกิ่ง": ships.append(f); continue
        if port == "แตกต่อ": at = "4.7"; continue
        f = dig(R, code, f, big); at = "4.6"
    bk = J(f, "_ต้นไม้-"); got = []
    for i, s in enumerate(ships):
        doc = J(s, "_ข้อเท็จจริงกิ่ง-"); rows = [x["รหัส"] for x in doc["กิ่ง"] if any(y["กิ่ง"] == x["รหัส"] and y["ตรวจคำยก"] == "ตรง" for y in doc["ข้อเท็จจริง"])]; got += rows
        hand = [b["รหัส"] for b in J(s, "_กิ่งที่เลือก-")["กิ่ง"] if b.get("ทาง") == "ใช้ข้อมูลที่มี"] if not i else []
        assert len(json.dumps(doc["ข้อเท็จจริง"], ensure_ascii=False, indent=2).encode()) <= 64 * 1024, "ชุดใหญ่เกิน"
        odd = [k for k, v in own0.items() if s.get(k) != v]; assert not odd, ("ไฟล์อื่นเปลี่ยน", odd[:4], len(odd))
        news = downstream(code, s, not i); want = ([code] if not i else []) + [f"{code}-{x.lower()}" for x in rows]
        extra = {x.lower() for x in news} - set(want) - {f"{code}-{x.lower()}" for x in hand}; assert set(want) <= {x.lower() for x in news} and not extra, (code, i, "ข่าวที่แตกได้", news, "ควรได้", want, hand)
    assert len(got) == len(set(got)), "ส่งกิ่งซ้ำ"; assert not bk["คิว"] and not bk["กำลังเจาะ"], "คำถามค้าง"
    trunk = {x["ข้อความ"] for x in J(ships[0], "_ข้อเท็จจริงลำต้น-")["ข้อเท็จจริง"]}; sent = [y["ข้อความ"] for s in ships for y in J(s, "_ข้อเท็จจริงกิ่ง-")["ข้อเท็จจริง"]] + list(trunk)
    assert len(J(ships[0], "_ข้อเท็จจริงลำต้น-")["ข้อเท็จจริง"]) == len(J(f, "_ข้อเท็จจริงลำต้น-")["ข้อเท็จจริง"]), "ของเติมลำต้นหลังส่งไปแล้ว"
    held = [y["ข้อความ"] for y in bk["ข้อเท็จจริง"]]; assert set(held) <= set(sent), "ข้อในสมุดไม่ถูกส่ง"
    born = {int(m) for x in bk["สาย"] for m in re.findall(r"\d+", x)}; seen = {int(x[1:]) for x in got} | {int(x["กิ่ง"][1:]) for x in bk["ตัดแล้ว"]} | {int(x["รหัส"][1:]) for x in bk["แถว"]}
    logs = " ".join(bk["บันทึก"]); lost = [x for x in born - seen if not re.search(rf"B{x}\b", logs)]
    fills = sum(1 for x in bk["ตัดแล้ว"] if x.get("เติมแล้ว")); lv = max([bk["สถานะ"][k].get("ชั้น", 1) for k in got if k in bk["สถานะ"]] + [0])
    return {"code": code, "ก้าว": n, "รอบ": bk["รอบ"], "ชุด": len(ships), "ข่าวกิ่ง": len(got), "เติม": fills, "T": len(bk["ลำต้นเพิ่ม"]), "ลึก": lv, "ล้ม": fell, "ล้มจบ": ended, "หาย": len(lost), "จดโน้ต": sum(t.count(f"[{code}") for t in notes.values())}


def safe(x):
    t = time.time()
    try: return {**walk(*x), "วิ": round(time.time() - t)}
    except Exception as e: return {"code": x[0], "ผิด": f"{type(e).__name__}: {str(e)[:1300]}"}  # noqa: BLE001


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor, as_completed
    k, seed = int(sys.argv[1]) if len(sys.argv) > 1 else 12, sys.argv[2] if len(sys.argv) > 2 else "1"; t = time.time()
    todo = [(c, seed, .03, 1 if i % 4 else 12, (0, 15, 40)[i % 3]) for i, c in enumerate(CODES[int(seed) % 7::max(1, len(CODES) // k)][:k])]
    if sys.argv[3:] == ["หนัก"]: todo = [(c, seed, (.03, .45)[i % 2], 25, 22) for i, (c, *_) in enumerate(todo)]  # ข้อใหญ่จนต้องส่งหลายชุด / งานล้มบ่อย
    R = []
    with ProcessPoolExecutor(8) as ex:
        for f in as_completed([ex.submit(safe, x) for x in todo]): R.append(f.result()); print(f"✗ {R[-1]['code']} {R[-1]['ผิด']}" if "ผิด" in R[-1] else R[-1], flush=True)
    print("ผ่าน", sum("ผิด" not in r for r in R), "/", len(R), "วินาที", round(time.time() - t))
