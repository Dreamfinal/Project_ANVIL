"""ใส่ก้าว 1–5 ลง "เฝ้า 1 เฝ้าคู่แข่ง Dev" เท่านั้น · ไม่มีธง = ดูก่อน · --go = ใส่ · --คืน --go = ย้อนกลับทั้งหมดจาก สำรอง_Dev.json
Agent 4 ตัว (2.3 2.4 2.5 1.5) · Note ความจำเพิ่ม 3 แผ่น · สลับลำดับกล่อง · คิวรอ → ข่าวตกรอบ · ไม่แตะกล่องอื่น ไม่สั่งรัน"""
import ast, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; FAC = "เฝ้า 1 เฝ้าคู่แข่ง Dev"; assert FAC.endswith("Dev")
Q = urllib.parse.quote(FAC, safe=""); API = "http://127.0.0.1:8790"; CID = "claude-step12"; SAVE = H / "สำรอง_Dev.json"; P12 = H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค"; DIR = {"เดิม": lambda f: P12 / "เดิม" / f, "ใหม่": lambda f: (P12 / "ใหม่" if f == "1.5" else H / "ใหม่45") / f}; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
TAG, NV, DUP, CARD, MEM, OLDDUP, CUT, G = "b_v2w1_41", "b_v2w1_41b", "b_v2w1_41c", "b_all_xu84tk63d", "t_v2w1_mem", "t_v2w1_dup", "t_v2w1_cut", "g_v2w1_cut"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=90).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
agent = lambda i: call("POST", f"/api/flows/{Q}/agents/full", {"ids": [i]})["agents"][0]  # noqa: E731
going = call("GET", f"/api/flows/{Q}/going")["runs"]; r = sync(); doc = r["doc"]; was = {n["id"]: n for n in doc["nodes"]}
aid = {b: was[b]["executor"]["agent"]["id"] for b in (TAG, NV, DUP, CARD)}; have = {b: agent(i) for b, i in aid.items()}
FOLD = {TAG: "2.3", NV: "2.4", DUP: "2.5", CARD: "1.5"}
files = lambda ed, b: {p.name: p.read_bytes() for p in DIR[ed](FOLD[b]).iterdir() if p.suffix in (".py", ".json")}  # noqa: E731
used = lambda df: {x["name"]: x["sha256"] for x in (df.get("scripts") or []) + ([df["form"]["schema"], df["form"]["rules"]] if df.get("form") else [])}  # noqa: E731
state = {}
for b in FOLD:
    u = used(have[b]["def"]); state[b] = next((ed for ed in ("เดิม", "ใหม่") if u == {n: sha(x) for n, x in files(ed, b).items()}), "ไม่รู้จัก")
    print(was[b]["label"], "| Agent", have[b]["name"], "| ตอนนี้", state[b], "| ไฟล์ที่จะเปลี่ยน", sum(u.get(n) != sha(x) for n, x in files("ใหม่", b).items()))
print("รอบที่วิ่งอยู่", len(going))
pipe = lambda a, ap, b, bp, **k: {"from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}, **k}  # noqa: E731
bare = lambda e: {k: v for k, v in e.items() if k != "id"}  # noqa: E731
key = lambda e: (e["from"]["node"], e["from"]["port"], e["to"]["node"])  # noqa: E731
MOVE = {(MEM, "new", TAG): pipe(MEM, "new", NV, "p_v2w1_41b_in"), (OLDDUP, "out", TAG): pipe(OLDDUP, "out", NV, "p_v2w1_41b_in", maxHops=1), (NV, "p_nv_a", DUP): pipe(NV, "p_nv_a", TAG, "p_v2w1_41_in"),
        (NV, "p_nv_b", DUP): pipe(NV, "p_nv_b", TAG, "p_v2w1_41_in"), (NV, "p_nv_w", DUP): pipe(NV, "p_nv_w", CUT, "in"), (TAG, "p_v2w1_41_tag", NV): pipe(TAG, "p_v2w1_41_tag", DUP, "p_v2w1_41c_in")}
DUP_PORT = {"id": "p_nv_dup", "name": "ซ้ำ"}; NEWPIPE = {"e_nv_dup": pipe(NV, "p_nv_dup", OLDDUP, "in", color="#2e9d5b")}
edges = {e["id"]: e for e in doc["edges"]}; plan = {i: MOVE[key(e)] for i, e in edges.items() if key(e) in MOVE}
TEXT = {
    NV: ("2.3 News Value · บก.ตัดสิน", "รุ่น 2.13 (19 ธ.ค.): กล่อง AI กล่องแรก ตัดสินก่อนจ่ายค่าติดป้าย · สำเนาของข่าวที่รับไปทำแล้ว → 2.9 ข่าวซ้ำ ไม่เรียก AI · AI ตอบว่ามีหรือไม่มี โปรแกรมตัดสิน · ตัวเลขเศรษฐกิจทิ้ง ยกเว้นสถิติสูงสุด/ต่ำสุด · ราคาต้องขยับเกิน: ดัชนี 2% ทอง 3% น้ำมัน คริปโต หุ้นใหญ่ 5% หุ้นอื่น 8% · คิวก คิวข → 2.4 ติดป้าย · คิวรอ (ไม่ผ่านแต่ติดกระแส) กับทิ้ง → 2.8 ข่าวตกรอบ · หัวข่าวตลาดไทยโปรแกรมตัดสินเองไม่เรียก AI · ต้องใช้คู่กับ 1.1 คิดผู้อ่าน รุ่น 17 ธ.ค. ในเฝ้า 2"),
    TAG: ("2.4 อ่านข่าว ติดป้าย", "AI อ่านเฉพาะข่าวที่ 2.3 ให้คิวก/คิวข จดเหตุการณ์และป้าย (ใคร เรื่องอะไร ตัวเลขหลัก คำหลัก วันที่) ให้ 2.5 ใช้ดึงข่าวเก่าที่อาจซ้ำ · เติมเรื่องโดยย่อในใบคะแนนข่าว · รุมทำพร้อมกันได้ · ไม่ออกเน็ต"),
    DUP: (was[DUP]["label"], "รุ่น 4 (19 ธ.ค.): เทียบเรื่องหลักของข่าวนี้กับข่าวที่ส่งต่อแล้วใน 48 ชม. · ตรงเรื่องหลักและไม่มีอะไรใหม่ = ซ้ำ · ตรงแค่เรื่องรอง = ไม่นับซ้ำ · ความจำอยู่ใน Note 4 แผ่น ดูได้ที่บรรทัด \"สถานะความจำ\" ในแผ่นแรก · จดเฉพาะคิวก/คิวข · ทำทีละงาน"),
    CUT: (was[CUT]["label"], "📥 ข่าวที่ 2.3 ให้ทิ้ง และข่าวคิวรอ (ไม่ผ่านแต่ติดกระแส) พร้อมใบคัดข่าวที่บอกเหตุผล ไว้เปิดดูว่าทิ้งถูกไหม · ไม่ไปไหนต่อ"),
    "t_v2w1_cab": (was["t_v2w1_cab"]["label"], "ข่าวคิวก คิวข รอที่นี่ เรียงตาม Note ลำดับคิว: คิวก ติดกระแส → คิวก → คิวข · ส่งเฝ้า 2 เองเมื่อปลายทางมีของรอไม่ถึง 10 ชิ้น · เก็บไม่เกิน 7 วัน"),
    MEM: (was[MEM]["label"], was[MEM].get("detail", "").replace("ให้ 2.3 อ่านเนื้อ แล้ว 2.5 ตัดสิน", "ให้ 2.5 เทียบเนื้อแล้วตัดสิน")),
    OLDDUP: (was[OLDDUP]["label"], was[OLDDUP].get("detail", "")),
    G: (was[G]["label"], "ข่าวจาก 1.5 เข้าวาล์ว 2.1 → เช็กลิงก์ซ้ำ 2.2 → 2.3 คัดด้วย News Value → 2.4 ติดป้ายเฉพาะข่าวที่ผ่าน → 2.5 เทียบเรื่องซ้ำ → 2.6 ตู้ → ส่งเฝ้า 2 · ข่าวตกรอบและข่าวซ้ำเก็บไว้ดู")}
POS = {NV: {"x": was[TAG]["x"], "y": was[TAG]["y"]}, TAG: {"x": was[NV]["x"], "y": was[NV]["y"]}}
MORE = [f"ข่าวที่ส่งต่อแล้ว v2 · {n}" for n in (2, 3, 4)]; notes = {n["name"]: n for n in call("GET", f"/api/flows/{Q}/notes")["notes"]}
if not BACK:
    print("ท่อที่จะย้าย", len(plan), "จาก 6"); [print("  ", was[e["from"]["node"]]["label"], "→ เดิม", was[e["to"]["node"]]["label"], "→ ใหม่", was[plan[i]["to"]["node"]]["label"]) for i, e in edges.items() if i in plan]
    print("Note ใหม่", [n for n in MORE if n not in notes], "· Note ความจำเดิมยาว", len(notes["ข่าวที่ส่งต่อแล้ว v2"]["text"]))
    bad = [b for b in FOLD if state[b] != "เดิม"]
    if bad or len(plan) != 6 or going: print("⚠ ยังใส่ไม่ได้:", {"ไฟล์ไม่ใช่ฉบับเดิม": bad, "ท่อที่เจอ": len(plan), "รอบวิ่งอยู่": len(going)}); GO and sys.exit(1)
if not GO: sys.exit("ดูอย่างเดียว ยังไม่ได้เปลี่ยนอะไร (--go เพื่อใส่)")
if going: sys.exit("หยุด: มีรอบวิ่งอยู่")


def put_agents(defs):
    for b, df in defs.items():
        a = agent(aid[b]); call("PUT", f"/api/flows/{Q}/agents/{aid[b]}", {"def": df, "base": a["rev"]})
    for _ in range(30):
        call("POST", f"/api/live/{Q}/flush", {}); now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}
        left = [b for b, df in defs.items() if used(now[b]["executor"]) != used(df)]
        if not left: return
        time.sleep(1)
    sys.exit(f"หยุด: กล่องยังไม่ได้ของใหม่ {left} · ย้อนกลับด้วย --คืน --go")


if BACK:
    old = json.loads(SAVE.read_text(encoding="utf-8")); on = {n["id"]: n for n in old["doc"]["nodes"]}; oe = {e["id"]: e for e in old["doc"]["edges"]}
    put_agents({b: a["def"] for b, a in old["agents"].items()}); r = sync()
    sync([{"k": "edge", "id": i, "v": None} for i in NEWPIPE] + [{"k": "edge", "id": i, "v": bare(oe[i])} for i in old["plan"]] + [{"k": "node", "id": i, "set": {k: on[i][k] for k in ("label", "detail", "x", "y", "notes", "outputs") if k in on[i]}} for i in TEXT], r)
else:
    if SAVE.exists(): sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%F %T"), "doc": doc, "agents": have, "plan": list(plan)}, ensure_ascii=False), encoding="utf-8")
    defs = {}
    for b in FOLD:
        new, df = files("ใหม่", b), json.loads(json.dumps(have[b]["def"]))
        for x in (df.get("scripts") or []) + ([df["form"]["schema"], df["form"]["rules"]] if df.get("form") else []):
            raw = new[x["name"]]
            if sha(raw) != x["sha256"]: call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); x.update(sha256=sha(raw), size=len(raw))
        defs[b] = df
    put_agents(defs)
    for n in MORE:
        if n not in notes: notes[n] = call("POST", f"/api/flows/{Q}/notes", {"name": n, "text": f"# {n}\n\nความจำข่าวซ้ำ แผ่นต่อจาก \"ข่าวที่ส่งต่อแล้ว v2\" · กล่อง 2.5 เทียบเรื่องซ้ำ เขียนเอง ห้ามแก้มือ\n"}); notes[n] = notes[n].get("note", notes[n])
    stick = [*was[DUP]["notes"], *[{"id": notes[n]["id"], "mode": "code_rw"} for n in MORE if notes[n]["id"] not in {x["id"] for x in was[DUP]["notes"]}]]
    read = [*was[NV]["notes"], *[{"id": notes[n]["id"], "mode": "code"} for n in ("ข่าวที่ส่งต่อแล้ว v2", *MORE)]]
    more = {DUP: {"notes": stick}, NV: {"notes": read, "outputs": [*was[NV]["outputs"], DUP_PORT]}}
    sync([{"k": "node", "id": i, "set": {"label": a, "detail": d, **POS.get(i, {}), **more.get(i, {})}} for i, (a, d) in TEXT.items()], sync())
    ops = [{"k": "edge", "id": i, "v": v} for i, v in {**plan, **NEWPIPE}.items()]
    sync(ops, sync())
call("POST", f"/api/live/{Q}/flush", {}); now = call("GET", f"/api/flows/{Q}"); n2 = {n["id"]: n for n in now["nodes"]}; e2 = {e["id"]: e for e in now["edges"]}
src = json.loads(SAVE.read_text(encoding="utf-8")); want = {i: (src and next(bare(e) for e in src["doc"]["edges"] if e["id"] == i)) if BACK else plan[i] for i in src["plan"]}
tidy = lambda e: {k: v for k, v in bare(e).items() if v is not None and k != "color"}  # noqa: E731
print("ท่อตรงแผน", all(tidy(e2[i]) == tidy(v) for i, v in want.items()), "| ท่ออื่นไม่เปลี่ยน", all(bare(e2[e["id"]]) == bare(e) for e in src["doc"]["edges"] if e["id"] not in want), "| จำนวนกล่องเท่าเดิม", len(n2) == len(src["doc"]["nodes"]),
      "| ท่อใหม่", [i in e2 for i in NEWPIPE], "| กล่องอื่นไม่เปลี่ยน", all(n2[n["id"]] == n for n in src["doc"]["nodes"] if n["id"] not in (*TEXT, *FOLD)), "| Note ที่ 2.5", len(n2[DUP]["notes"]), "ที่ 2.3", len(n2[NV]["notes"]))
print("ตรวจผัง", call("GET", f"/api/flows/{Q}/check")["counts"], "| ผล:", "ย้อนกลับแล้ว" if BACK else "ใส่แล้ว")
