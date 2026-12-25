"""วงกิ่งใหม่ (ข้อ 1+2) + ตรวจลำต้นก่อนตั้งแก่น (ข้อ 3) ลง "เฝ้า 3 เจาะข้อมูล Dev" เท่านั้น · ต้องใส่ข้อ 4 ก่อน
ไม่มีธง = ซ้อม: ประกอบผังใหม่แล้วให้ Server ตรวจ ไม่บันทึกผัง (ฝากไฟล์กติกาในคลังไฟล์เฉยๆ ให้ตัวตรวจเปิดอ่านได้) · --go = สำรองแล้วใส่ · --คืน --go = ย้อนกลับจาก สำรอง_Dev_ข้อ1-3.json · ไม่สั่งรัน
--ที่=<ชื่อ> = ทำกับโรงงานสำเนาสำหรับซ้อม (ชื่อต้องลงท้าย Dev) ดู ซ้อมในสำเนา.py"""
import copy, hashlib, importlib.util, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; REAL = "เฝ้า 3 เจาะข้อมูล Dev"; FAC = next((x.split("=", 1)[1] for x in sys.argv if x.startswith("--ที่=")), REAL); assert FAC.endswith("Dev"); Q = urllib.parse.quote(FAC, safe=""); SAVE = H / ("สำรอง_Dev_ข้อ1-3.json" if FAC == REAL else "สำรอง_ซ้อม.json"); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
OLD = H.parent / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/กล่องของDev_19ธค"; W, T = H / "วง/ใหม่", H / "ข้อ3_ตรวจลำต้น/ใหม่"
DIG, CUT, GROW, PICK, END, CHECK, NEW = "b_v2w3_53", "b_v2w3_53cut", "b_v2w3_53grow", "b_v2w3_53pick", "b_v2w3_53end", "b_v2w3_61", "b_v2w3_tcheck"
BOX = {DIG: (W / "4.4", "4.4"), CUT: (W / "4.6", "4.6"), GROW: (W / "4.7", "4.7"), PICK: (W / "4.8", "4.8"), END: (W / "4.9", "4.9"), CHECK: (T, "5.1")}
SHIFT = 400; RIGHT = ["g_v2w3_core", "g_v2w3_branch", "g_v2w3_check", "t_v2_send_w3"]  # กรุ๊ป 2 กว้างขึ้นหนึ่งกล่อง ของทางขวาเลื่อนตาม
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
spec = importlib.util.spec_from_file_location("pipes2", H / "ข้อ2_ท่อ.py"); pipes2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(pipes2)


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=90).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": "claude-w3loop", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
agent = lambda i: call("POST", f"/api/flows/{Q}/agents/full", {"ids": [i]})["agents"][0]  # noqa: E731
used = lambda df: {"กติกา": df["form"]["rules"]["sha256"], "แบบฟอร์ม": df["form"]["schema"]["sha256"], "คู่มือ": sha(df["agents_md"].replace("\r\n", "\n").strip().encode())}  # noqa: E731
bare = lambda e: {k: v for k, v in e.items() if k != "id" and v is not None}  # noqa: E731


def new_def(old, d, upload):
    """การตั้งค่าเดิมของกล่อง เปลี่ยนเฉพาะกติกา และแบบฟอร์มกับคู่มือถ้ามีฉบับใหม่"""
    df = copy.deepcopy(old)
    for k, pat in (("rules", "*.rules.py"), ("schema", "*.schema.json")):
        for f in d.glob(pat):
            raw = f.read_bytes(); df["form"][k] = {"name": f.name, "sha256": sha(raw), "size": len(raw)}
            if upload: call("PUT", f"/api/blobs/{sha(raw)}", raw=raw)
    if (d / "AGENTS.md").exists(): df["agents_md"] = (d / "AGENTS.md").read_text(encoding="utf-8")
    return df


def plan(doc, defs, tdef, tagent):
    """ผังใหม่จากผังที่เห็นตอนนี้ · แก้เฉพาะที่เขียนไว้ตรงนี้"""
    N = {n["id"]: copy.deepcopy(n) for n in doc["nodes"]}; E = {e["id"]: copy.deepcopy(e) for e in doc["edges"]}
    five = N[CHECK]
    N[NEW] = {"id": NEW, "kind": "box", "parent": "g_v2w3_trunk", "label": "2.15 ตรวจลำต้น", "x": N["b_v2w3_write"]["x"] + SHIFT, "y": N["b_v2w3_write"]["y"],
              "detail": "ตรวจข้อเท็จจริงลำต้น (T) กับหน้าต้นทางก่อนเลือกแก่นข่าว ข้อที่หน้าไม่รองรับถูกถอดออกตั้งแต่ตรงนี้ แก่นจึงไม่ตั้งจากข้อที่จะตกทีหลัง · ใช้กติกา คู่มือ และ AI รุ่นเดียวกับ 5.1 · 5.1 จำผลไว้ ไม่ตรวจข้อเดิมซ้ำ",
              "inputs": [{"id": "p_v2w3_tcheck_in", "name": "ลำต้น", "required": True}], "outputs": [{"id": "p_v2w3_tcheck_out", "name": five["outputs"][0]["name"]}, {"id": "p_v2w3_tcheck_park", "name": five["outputs"][1]["name"]}],
              "trigger": "each", "concurrency": five["concurrency"], "requires": five["requires"], "on_fail": "p_v2w3_tcheck_park", "ai_lock": five["ai_lock"], "executor": {**tdef, "agent": tagent}}
    N["t_v2w3_unconf"]["label"] = "2.16 จอด · ยืนยันไม่ได้"; N["t_v2w3_hold3"]["label"] = "2.17 พักงาน · ลำต้น"; N["g_v2w3_trunk"]["w"] += SHIFT
    for i in RIGHT: N[i]["x"] += SHIFT
    for i, t in {CUT: "AI ดูของที่เจาะได้จริงทีละกิ่ง แล้วบอกว่าเป็นอะไร: เรื่องของตัวเองที่อ่านเดี่ยวๆ รู้เรื่อง = ข่าวใหม่ · ข้อมูลที่ช่วยให้แม่แน่นขึ้น = เติมให้แม่ · ซ้ำหรือไม่เกี่ยว = ตัด · ลูกของกิ่งที่ตกถูกตัดตามแม่",
                 GROW: "ไม่ค้นเว็บ · กิ่งที่ยังบาง: หาว่าขาดอะไร แล้วตั้งคำถามเติม · กิ่งที่หนาแล้ว: แตกกิ่งในกิ่งด้วยคำถามขนาดเป็นข่าว · ไม่จำกัดจำนวนกิ่งหรือรอบ · ไม่มีคำถามใหม่เลย = สุดกิ่ง",
                 PICK: "ก่อนเสีย token เจาะ: แยกทุกคำถามเป็น ข่าวใหม่ · เติมให้กิ่งไหน · ตัด (อ่อน ตอบแล้ว หรือเว็บทำข่าวไปแล้ว) · เลือกที่จะเจาะรอบถัดไป กิ่งตื้นก่อน · แตกต่อ = คิวหมดแต่มีกิ่งที่หนาพอให้แตกอีก · ข่าวส่งไปเขียนเป็นชุด ไม่จำกัดชั้นหรือรอบ · สมุดจำข่าวที่ทำแล้วมี 4 แผ่น",
                 END: "ไม่ใช้ AI · งานในวงล้มหนึ่งครั้ง = ทิ้งเฉพาะรอบนั้น แล้วโตต่อ · ล้มติดกันเกิน 2 ครั้ง = เอากิ่งที่เสร็จแล้วไปเขียน ไม่ทิ้งทั้งข่าว · ยังไม่มีอะไรเลย = พักงาน"}.items(): N[i]["detail"] = t
    N[PICK]["outputs"].insert(1, {"id": "p_pick_split", "name": "แตกต่อ"}); N[END]["outputs"].insert(1, {"id": "p_v2w3_53end_more", "name": "โตต่อ"})
    for b, df in defs.items(): N[b]["executor"] = {**df, "agent": N[b]["executor"]["agent"]}
    E["e_v2w3_write_out"]["to"] = {"node": NEW, "port": "p_v2w3_tcheck_in"}
    for i, a, ap, b, bp in (("e_v2w3_tcheck_out", NEW, "p_v2w3_tcheck_out", "g_v2w3_trunk", "p_v2w3_g3_out"), ("e_v2w3_tcheck_park", NEW, "p_v2w3_tcheck_park", "t_v2w3_hold3", "in"),
                            ("e_tree_7", PICK, "p_pick_split", GROW, "p_v2w3_53grow_in"), ("e_tree_8", END, "p_v2w3_53end_more", PICK, "p_pick_in")):
        assert i not in E; E[i] = {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}
    pipes2.EXTRA = []; ring, loop = pipes2.loop_edges(list(E.values()))  # ท่อใหม่สองเส้นอยู่ในผังแล้ว
    for e in loop: E[e["id"]]["maxHops"] = 1000
    return N, E, loop


doc_of = lambda N, E: {"schema": "anvil-flow/1", "name": FAC, "nodes": list(N.values()), "edges": list(E.values())}  # noqa: E731
going = call("GET", f"/api/flows/{Q}/going")["runs"]; doc = sync()["doc"]; was = {n["id"]: n for n in doc["nodes"]}; wase = {e["id"]: e for e in doc["edges"]}
aid = {b: was[b]["executor"]["agent"]["id"] for b in BOX}; have = {b: agent(i) for b, i in aid.items()}
assert len(set(aid.values())) == len(aid), "สองกล่องใช้ Agent ตัวเดียวกัน"
base = lambda b: (H / "ข้อ4_สมุดจำ/ใหม่/คัดคำถาม.rules.py") if b == PICK else next(OLD.glob(BOX[b][1] + "_*/*.rules.py"))  # ฉบับที่สอบเทียบไว้ · 4.8 = หลังใส่ข้อ 4  # noqa: E731
target = {b: used(new_def(have[b]["def"], BOX[b][0], False)) for b in BOX}
state = {was[b]["label"]: "ใหม่" if used(have[b]["def"]) == target[b] else "เดิม" if used(have[b]["def"])["กติกา"] == sha(base(b).read_bytes()) else "ไม่รู้จัก" for b in BOX}
four = all(next(n for n in call("GET", f"/api/flows/{Q}/notes")["notes"] if n["name"] == f"ข่าวกิ่งที่ทำแล้ว v2 · {i}")["id"] in {x["id"] for x in was[PICK]["notes"]} for i in (2, 3, 4))
print(state, "| ใส่ข้อ 4 แล้ว", four, "| รอบวิ่ง", len(going), "| มีกล่อง 2.15 ใหม่แล้ว", NEW in was)


def put(defs):
    for b, df in defs.items(): call("PUT", f"/api/flows/{Q}/agents/{aid[b]}", {"def": df, "base": agent(aid[b])["rev"]})
    for _ in range(30):
        call("POST", f"/api/live/{Q}/flush", {}); now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}; left = [b for b, df in defs.items() if used(now[b]["executor"]) != used(df)]
        if not left: return
        time.sleep(1)
    sys.exit(f"หยุด: กล่องยังไม่ได้ของใหม่ {left} · ย้อนกลับด้วย --คืน --go")


def move(N, E):
    """แก้ผังในโรงงานให้เป็น N กับ E: ถอดท่อก่อน ปรับกล่อง แล้วค่อยต่อท่อ (กติกาของกล่องไปทางคลัง Agent แล้ว)"""
    now = sync()["doc"]; n1 = {n["id"]: n for n in now["nodes"]}; e1 = {e["id"]: e for e in now["edges"]}
    sync([{"k": "edge", "id": i, "v": None} for i, e in e1.items() if i not in E or bare(E[i]) != bare(e)], sync())
    sync([{"k": "node", "id": i, "del": True} for i in n1 if i not in N], sync())
    ops = [{"k": "node", "id": i, "new": True, "set": {k: v for k, v in n.items() if k != "id"}} for i, n in N.items() if i not in n1]
    for i, n in N.items():
        ch = {k: n.get(k) for k in {*n, *n1.get(i, {})} - {"id", "executor"} if n.get(k) != n1[i].get(k)} if i in n1 else {}
        if ch: ops.append({"k": "node", "id": i, "set": ch})
    sync(ops, sync()); e2 = {e["id"]: e for e in sync()["doc"]["edges"]}
    sync([{"k": "edge", "id": i, "v": bare(e)} for i, e in E.items() if i not in e2], sync()); call("POST", f"/api/live/{Q}/flush", {})


def same(N, E):
    f = call("GET", f"/api/flows/{Q}"); n2 = {n["id"]: n for n in f["nodes"]}; e2 = {e["id"]: bare(e) for e in f["edges"]}; cut = lambda n: {k: v for k, v in n.items() if k != "executor" and v not in (None, [])}  # noqa: E731
    return {"กล่องครบ": set(n2) == set(N), "ต่างจากแผน": [i for i in N if i in n2 and cut(n2[i]) != cut(N[i])], "ท่อตรง": e2 == {i: bare(e) for i, e in E.items()},
            "กติกาตรง": all(used(n2[i]["executor"]) == used(N[i]["executor"]) for i in N if i in n2 and (N[i].get("executor") or {}).get("form"))}


if BACK:
    if not SAVE.exists(): sys.exit("ไม่มีไฟล์สำรอง ไม่มีอะไรให้คืน")
    s = json.loads(SAVE.read_text(encoding="utf-8")); N, E = {n["id"]: n for n in s["doc"]["nodes"]}, {e["id"]: e for e in s["doc"]["edges"]}
    if not GO: sys.exit("ดูอย่างเดียว (--คืน --go เพื่อย้อนกลับ)")
    if going: sys.exit("หยุด: มีรอบวิ่งอยู่")
    put({b: a["def"] for b, a in s["agents"].items()}); move(N, E)
    if s.get("agent_ใหม่"): call("POST", f"/api/flows/{Q}/agents/delete", {"ids": [s["agent_ใหม่"]]})
else:
    if set(state.values()) != {"เดิม"} or not four or NEW in was: sys.exit("หยุด: โรงงานไม่ใช่ฉบับที่เทียบไว้ หรือยังไม่ได้ใส่ข้อ 4")
    defs = {b: new_def(have[b]["def"], BOX[b][0], True) for b in BOX}; tdef = defs[CHECK]
    if not GO:  # ซ้อม: ถอดป้าย Agent เพื่อให้ตัวตรวจใช้กติกาใหม่ที่อยู่ในกล่อง ไม่ใช่ฉบับในคลัง
        N, E, loop = plan(doc, defs, tdef, None); D = copy.deepcopy(doc_of(N, E))
        for n in D["nodes"]:
            if n["id"] in {*BOX, NEW}: n["executor"].pop("agent")
        before = call("POST", "/api/compile", doc_of(was, wase)); after = call("POST", "/api/compile", D); seen = lambda r: {(i.get("level"), i.get("code"), i.get("node"), i.get("edge")): i.get("message") for i in r["issues"]}  # noqa: E731
        a, b = seen(before), seen(after); print("ตรวจผังเดิม", len(a), "เรื่อง | ผังใหม่ ok", after["ok"], len(b), "เรื่อง | เพิ่มขึ้น:", [(k, v) for k, v in b.items() if k not in a] or "ไม่มี")
        ch = [i for i in N if i not in was or {k: v for k, v in N[i].items() if k != "executor"} != {k: v for k, v in was[i].items() if k != "executor"}]
        print("กล่องที่เปลี่ยน", [N[i]["label"] for i in ch]); print("กติกาที่เปลี่ยน", [was[b]["label"] for b in BOX]); print("ท่อที่เปลี่ยนหรือเพิ่ม", len([i for i in E if i not in wase or bare(E[i]) != bare(wase[i])]), "| ท่อในวงเพดาน 1000:", len(loop), "| AI ของ 2.15", N[NEW]["ai_lock"])
        (H / "ผังใหม่_ซ้อม.json").write_text(json.dumps(D, ensure_ascii=False), encoding="utf-8"); sys.exit("ซ้อมอย่างเดียว ผังในโรงงานยังเหมือนเดิม (--go เพื่อใส่)")
    if going: sys.exit("หยุด: มีรอบวิ่งอยู่")
    if SAVE.exists(): sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ")
    s = {"at": time.strftime("%F %T"), "doc": doc, "agents": have}; SAVE.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8")
    made = call("POST", f"/api/flows/{Q}/agents", {"name": "ตรวจลำต้น", "category": have[DIG]["category"].replace("4 · กิ่ง", was["g_v2w3_trunk"]["label"]), "total": have[CHECK]["total"], "def": tdef}); made = made.get("agent", made)
    s["agent_ใหม่"] = made["id"]; SAVE.write_text(json.dumps(s, ensure_ascii=False), encoding="utf-8"); put(defs)
    N, E, _ = plan(doc, defs, tdef, {k: made[k] for k in ("id", "name", "rev")}); move(N, E)
print(same(N, E)); c = call("GET", f"/api/flows/{Q}/check"); print("ตรวจผัง", c["counts"], [i["message"] for i in c["issues"] if i["level"] != "info"], "|", "ย้อนกลับแล้ว" if BACK else "ใส่แล้ว")
