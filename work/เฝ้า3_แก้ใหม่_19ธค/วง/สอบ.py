"""สอบ 4.8 (ก่อนเจาะ) ต่อด้วย 4.6 (หลังเจาะ) กับกิ่งจริง ด้วยกติกาจริงและ Luna high จริง · python สอบ.py <ชุด> [รุ่น]
ใบงานทำให้เหมือนเวลานั้น: เห็นแค่ข้อที่ได้มาก่อนรอบที่กิ่งนี้ถูกเจาะ (ไม่งั้น "ตอบแล้วใน" รู้คำตอบล่วงหน้า) · แม่และบรรพบุรุษเป็นแถวในสมุด ของกิ่งอื่นอยู่ในลำต้นตามแบบใหม่"""
from เฉลย import *
KEYS = json.loads((H / "ข้อมูลสอบ/เฉลย.json").read_text(encoding="utf-8"))
LABEL = {"4.6": ["ตัดแล้ว", "พักงาน"], "4.7": ["ยังโต", "พักงาน"], "4.8": ["ยังโต", "แตกต่อ", "สุดกิ่ง", "จบแล้ว", "พักงาน"]}


def ticket_of(c, b, kind="ลูก"):
    d, m = DUG[c, b], mother(c, b); x = next((x for x in TREES[c]["เลือก"]["กิ่ง"] if x["รหัส"] == b), {})
    return {"รหัส": b, "คำถาม": one(d["q"]), "ทิศ": x.get("ทิศ", ""), "ความต้องการแฝง": "", "ฐาน": "อนุมาน", "ทาง": "ค้นเอกสาร", "เหตุผล": "", "ใบค้น": x.get("ใบค้น") or {"หาอะไร": d["q"], "คำค้น": "-", "คำค้นสำรอง": "", "ตอบแล้วเมื่อ": "", "ต้นทางแบบไหน": "", "คนอ่านจะทำอะไรต่างไป": ""}, "ชนิด": kind if m else "สำรอง", "แม่": m, "เติมให้": "", "งอกรอบ": 1, "อ้อม": False, "ชั้น": d["depth"]}


def scene(c, bs, dug=None):
    """ชิ้นงานก่อนเข้า 4.8 (dug=None) หรือก่อนเข้า 4.6 (dug = ตั๋วที่ 4.8 จัดแล้ว) ณ รอบก่อนที่ bs จะถูกเจาะ"""
    t, f = TREES[c], piece(c, "ท้าย"); r = min(DUG[c, b]["round"] for b in bs); up = []
    for b in bs:
        m = mother(c, b).split("-")[0]
        while m and m not in up: up.append(m); m = mother(c, m).split("-")[0]
    every = [x for x in t["ข้อเท็จจริง"] + [y for z in t.get("ตัดแล้ว") or [] for y in z["ข้อเท็จจริง"]] if x.get("ตรวจคำยก") == "ตรง" and not x.get("คัดลอกจาก") and 0 < abs(x.get("รอบ", 1)) < r and x["กิ่ง"] not in bs]
    stay = [x for x in every if x["กิ่ง"] in up]; T = J(f, "_ข้อเท็จจริงลำต้น-"); n = max([int(x["รหัส"][1:]) for x in T["ข้อเท็จจริง"]] + [0]); live = {x["กิ่ง"] for x in t["ข้อเท็จจริง"]}
    for x in every:
        if x["กิ่ง"] not in up and x["กิ่ง"] in live: n += 1; T["ข้อเท็จจริง"].append({"รหัส": f"T{n}", "หัวข้อ": x.get("หัวข้อ", ""), "ข้อความ": x["ข้อความ"], "แหล่ง": "", "คำยก": x["คำยก"], "ตรวจคำยก": "ตรง", "ชนิด": x.get("ชนิด") or "ข้อเท็จจริง"})
    row = lambda k: {"รหัส": k, "คำถาม": one(DUG[c, k]["q"]), "ความต้องการแฝง": "", "ผล": "ได้คำตอบ", "สถานะหลักฐาน": "ตรวจผ่าน", "คำตอบสั้น": one(DUG[c, k]["ans"]), "ข้อเท็จจริง": [], "คำค้นที่ใช้": [], "ช่องว่าง": ""}  # noqa: E731
    up = [k for k in up if (c, k) in DUG and any(x["กิ่ง"] == k for x in stay)]; pick = {**t["เลือก"], "กิ่ง": [b for b in t["เลือก"]["กิ่ง"] if b["รหัส"] in up and b.get("แม่")] + [{**b, "ทาง": "ค้นเอกสาร" if b["รหัส"] in up else "ตัด"} for b in t["เลือก"]["กิ่ง"] if not b.get("แม่")]}
    pick["กิ่ง"] += [{"รหัส": k, "คำถาม": one(DUG[c, k]["q"]), "ทาง": "ค้นเอกสาร", "แม่": mother(c, k)} for k in up if k not in {b["รหัส"] for b in pick["กิ่ง"]}]
    q = [ticket_of(c, b) for b in bs]; dig1 = dug is not None and r == 1
    book = {"แบบ": 2, "ข่าว": c, "รอบ": max(r - 1, 1) if not dig1 else 0, "เลือก": pick, "แหล่ง": t["แหล่ง"], "ข้อเท็จจริง": stay, "แถว": [row(k) for k in up], "ดึงไม่ได้": [], "พักไว้": [], "คิว": [] if dug is not None else q, "กำลังเจาะ": dug or [], "สาย": {k: mother(c, k).split("-")[0] for k in [*up, *bs]}, "ตัดแล้ว": [], "ลำต้นเพิ่ม": [], "เคยถาม": [], "บันทึก": [],
            "สถานะ": {k: {"ขั้น": "แตกแล้ว", "ช่อง": {}, "ชั้น": DUG[c, k]["depth"], "เห็นแล้ว": [x["รหัส"] for x in stay]} for k in up}, "เลขสูงสุด": 900}
    f = {**f, f"_ต้นไม้-{c}.เดิม": dump(book), f"_ข้อเท็จจริงลำต้น-{c}.json": dump(T)}
    if dug is None: return f
    got = [{k: v for k, v in x.items() if k != "รอบ"} for b in bs for x in facts_of(c, b)]
    if dig1: f[f"_กิ่งที่เลือก-{c}.json"] = dump({**pick, "กิ่ง": [{**b, "ทาง": "ค้นเอกสาร", "ใบค้น": ticket_of(c, b["รหัส"])["ใบค้น"]} for b in t["เลือก"]["กิ่ง"] if b["รหัส"] in bs]}); del f[f"_ต้นไม้-{c}.เดิม"]
    return {**f, f"_ข้อเท็จจริงกิ่ง-{c}.json": dump({"ข่าว": c, "หมวด": "", "แหล่ง": t["แหล่ง"], "ข้อเท็จจริง": got, "กิ่ง": [row(b) for b in bs], "ดึงไม่ได้": []})}


def luna(no, code, files, ed, again=0):
    """หนึ่งกล่องแบบเครื่องรับงาน ไม่เกิน 3 ครั้ง → (สมุดหลังกล่องนี้, คำตอบ, token)"""
    d = next(ed.glob(f"{no}*")); md = (d / "AGENTS.md").read_text(encoding="utf-8"); sch = json.loads(next(d.glob("*.schema.json")).read_text(encoding="utf-8")); notes = {N: f"# {N}\n"} if no == "4.8" else None
    b, out, _ = sub(no, code, files, "before", None, notes, 1, ed)
    if "prompt" not in b: assert "result" in b, b; return J(out, "_ต้นไม้-"), None, 0, "ไม่ถาม"
    said, tok = b["prompt"], 0
    for k in (1, 2, 3):
        a = LU.ask(f"{no}-{code}", LU.build(f"{no} {BOX[no]}", LABEL[no], md, said), sch, again); tok += 0 if a.get("เก่า") else a.get("tokens") or 0
        if "ตอบ" not in a: err = a.get("พัง"); continue
        x, out, _ = sub(no, code, files, "after", a["ตอบ"], dict(notes) if notes else None, k, ed)
        if "error" not in x: return J(out, "_ต้นไม้-"), a["ตอบ"], tok, x.get("note")
        err = x["error"]; said = b["prompt"] + f"\nครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ: {err[:2000]}\nตอบใหม่ให้ครบตามที่บอก\n"
    raise RuntimeError(f"{no} {code}: {err}")


_PP = None
def sub(*a):  # กติกาหนึ่งขั้นในโปรเซสแยก (ห้องวง.job ใช้ทีละงานต่อโปรเซส)
    return _PP.submit(job, *a).result()


def groups(items):
    """กิ่งของต้นเดียวกันที่งอกจากแม่เดียวกันอยู่ใบเดียวกัน แบบของจริง · 4.6 ใบละไม่เกิน 2"""
    g = {}
    for c, b in items: g.setdefault((c, mother(c, b).split("-")[0], DUG[c, b]["round"] if DUG[c, b]["depth"] == 1 else 0), []).append(b)
    return [(k[0], v) for k, v in g.items()]


def exam(items, ed=NEW, again=0):
    """→ {(ข่าว, กิ่ง): {"4.8": ข่าวใหม่|เติม|ตัด, "เหตุ8", "4.6": …, "เหตุ6", "จบ"}}"""
    R, tok = {}, [0]
    def pre(x):
        c, bs = x; need = [b for b in bs if mother(c, b) or DUG[c, b]["kind"] == "สำรอง"]
        for b in bs:
            if b not in need: R[c, b] = {"4.8": "ไม่ผ่านกล่องนี้", "ตั๋ว": None}
        if not need: return
        bk, a, n, _ = luna("4.8", c, scene(c, need), ed, again); tok[0] += n; left = {b["รหัส"]: b for b in bk["คิว"] + bk["กำลังเจาะ"]}; log = bk["บันทึก"]
        for b in need:
            t = left.get(b); why = next((l for l in log if f"ไม่เจาะ {b} " in l), ""); R[c, b] = {"4.8": "ตัด" if not t else "เติม" if t["เติมให้"] else "ข่าวใหม่", "ให้": (t or {}).get("เติมให้", ""), "เหตุ8": why.split("(", 1)[-1].split("):")[0] if why else "", "ตั๋ว": t}
    def post(x):
        c, bs = x; first = [b for b in bs if R[c, b]["ตั๋ว"] is None]; bk, a, n, _ = luna("4.6", c, scene(c, bs, [] if first else [R[c, b]["ตั๋ว"] for b in bs]), ed, again); tok[0] += n; rows = {x["รหัส"] for x in bk["แถว"]}; cut = {x["กิ่ง"]: x for x in bk["ตัดแล้ว"]}
        for b in bs: R[c, b].update({"4.6": "ข่าวใหม่" if b in rows else "เติม" if cut.get(b, {}).get("เติมแล้ว") else "ตัด", "เหตุ6": cut.get(b, {}).get("เหตุ", "")})
    with ThreadPoolExecutor(16) as ex:
        list(ex.map(pre, groups(items))); go = [(c, bs[i:i + 2]) for c, bs in groups([k for k in items if R[k]["4.8"] != "ตัด"]) for i in range(0, len(bs), 2)]; list(ex.map(post, go))
    for k in items: R[k]["จบ"] = R[k].get("4.6", "ตัด")
    return R, tok[0]


MINE = json.loads(p.read_text(encoding="utf-8")) if (p := H / "ข้อมูลสอบ/ผมตัดสิน.json").exists() else {}


def truth(x):
    """ป้าย: สองกรรมการตรงกัน = ใช้เลย · ต่างกันเรื่องเป็นข่าวไหม = ที่ผมอ่านตัดสิน (ก้ำกึ่ง ไม่นับคะแนน) · ต่างกันแค่เติมหรือตัด = ไม่ใช่ข่าว"""
    if "ป้าย" in x: return x["ป้าย"]
    a, b = (x[m]["ทาง"] if x.get(m) else None for m in ("terra", "sol")); k = f"{x['id']}-{x['b']}"
    return MINE[k] if k in MINE else a if a == b else "ไม่ตรงกัน" if "ข่าวใหม่" in (a, b) else "ไม่ใช่ข่าว"


def sets():
    """ปรับ / จริง แบ่งตามข่าวแม่ (ต้นเดียวกันอยู่ชุดเดียวกัน) ข่าวครบทุกกิ่ง ที่เหลือสุ่มให้ได้ชุดละ 40 · เดิม = ข่าว 7 กิ่งจากชุด 60 ที่ผมกับ astra เห็นตรงกัน + อื่น 13"""
    half = lambda x: int(hashlib.sha256(x["id"].encode()).hexdigest(), 16) % 2; out = {}  # noqa: E731
    old = [x for x in json.loads((H / "ข้อมูลสอบ/เฉลย60เดิม.json").read_text(encoding="utf-8")) if x["ป้าย"] != "ก้ำกึ่ง" and f"{x['id']}/ท้าย" in USE and facts_of(x["id"], x["b"])]
    for name, mine, n in (("ปรับ", [x for x in KEYS if half(x) == 0], 40), ("จริง", [x for x in KEYS if half(x) == 1], 40), ("เดิม", old, 20)):
        mine = [x for x in mine if truth(x) != "ก้ำกึ่ง"]; s = [x for x in mine if truth(x) == "ข่าวใหม่"]; rest = [x for x in mine if x not in s]; random.Random(7).shuffle(rest); out[name] = s + rest[:n - len(s)]
    # รอบสอง = ข่าวทุกกิ่งที่ไม่ซ้ำของเดิม (ผมเปิดดูแล้วว่า 5 กิ่งซ้ำจริง) + ไม่ใช่ข่าวอีก 28: ที่เคยหลุดทุกกิ่ง แล้วสุ่ม
    dups = {"168b39-B8", "b5a94c-B36", "017506-B21", "a1d96b-B3", "a1d96b-B2"}; leaked = {"cba5f5-B4", "682882-B15", "bd3ddc-B8", "bd3ddc-B2", "fee103-B18", "391c44-B12"}; every = sum(out.values(), []); nm = lambda x: f"{x['id'][:6]}-{x['b']}"  # noqa: E731
    no = [x for x in every if truth(x) != "ข่าวใหม่"]; random.Random(11).shuffle(no); no.sort(key=lambda x: nm(x) not in leaked); out["รอบสอง"] = [x for x in every if truth(x) == "ข่าวใหม่" and nm(x) not in dups] + no[:28]
    return out


def report(X, R, tok, t):
    T = {(x["id"], x["b"]): truth(x) for x in X}; print("กิ่ง", len(X), "เฉลย", dict(Counter(T.values())), "· token", tok, "· วินาที", round(time.time() - t))
    for col in ("4.8", "จบ"): print(col, {g: dict(Counter(R[k][col] for k in T if T[k] == g)) for g in sorted(set(T.values()))})
    yes, no = [k for k in T if T[k] == "ข่าวใหม่"], [k for k in T if T[k] in ("เติม", "ตัด", "ไม่ใช่ข่าว")]; print(f"ข่าวที่หาย {sum(R[k]['จบ'] != 'ข่าวใหม่' for k in yes)}/{len(yes)} · ไม่ใช่ข่าวแต่หลุดไปเขียน {sum(R[k]['จบ'] == 'ข่าวใหม่' for k in no)}/{len(no)} · ของเติมที่ไม่ถึงแม่ {sum(R[k]['จบ'] == 'ตัด' for k in T if T[k] == 'เติม')}/{sum(v == 'เติม' for v in T.values())}")
    for k in T:
        if (T[k] == "ข่าวใหม่") != (R[k]["จบ"] == "ข่าวใหม่") and T[k] != "ไม่ตรงกัน": print(f"  {'หาย' if T[k] == 'ข่าวใหม่' else 'หลุด'} {k[0][:6]}-{k[1]} 4.8={R[k]['4.8']} {R[k].get('เหตุ8', '')} 4.6={R[k].get('4.6')} {R[k].get('เหตุ6', '')} | {one(DUG[k]['q'])[:110]}")


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    t = time.time(); X = sets()[sys.argv[1]]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 999; X = X[:n]
    with ProcessPoolExecutor(6) as _PP: R, tok = exam([(x["id"], x["b"]) for x in X])
    report(X, R, tok, t); (H / f"ข้อมูลสอบ/ผล_{sys.argv[1]}.json").write_text(json.dumps([{"id": k[0], "b": k[1], **{a: b for a, b in v.items() if a != "ตั๋ว"}} for k, v in R.items()], ensure_ascii=False, indent=0), encoding="utf-8")
