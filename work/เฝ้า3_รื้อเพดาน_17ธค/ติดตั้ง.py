"""รื้อเพดานต้นไม้ (คุณTop 17 ธ.ค. 2569) · python ติดตั้ง.py v2|Dev = ดูอย่างเดียว · --go ทำจริง · --คืน --go คืนของเดิม
เฝ้า 3: 5.3ค 5.3ง 5.3จ กติกาใหม่ · กล่องใหม่ 5.3ฉ คัดคำถาม + Note ข่าวกิ่งที่ทำแล้ว v2 · 📥 ต้นไม้หยุดโตแล้ว · รับ · ต้นไม้ที่กู้
เฝ้า 4: แตกข่าว.py (ชุดหลังไม่ออกลำต้นซ้ำ) · ต้องเริ่มรอบ "แตกข่าว" ใหม่ก่อนเริ่มรอบต้นไม้"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
F3, F4 = (urllib.parse.quote(f"{n} {SET}") for n in ("เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน"))
G, GROW, DIG, END, PRICE = "g_v2w3_branch", "b_v2w3_53grow", "b_v2w3_53", "b_v2w3_53end", "t_v2w3_priceway"
PICK, STOP, INB = "b_v2w3_53pick", "t_v2w3_treedone", "t_v2w3_rescue"; NOTE = "ข่าวกิ่งที่ทำแล้ว v2"
RULES = {"b_v2w3_53cut": ("ตัด", "ตัดกิ่งอ่อน.rules.py"), GROW: ("แตก", "แตกกิ่งในกิ่ง.rules.py"), END: ("ปิด", "ปิดต้นไม้.rules.py")}
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    r = urllib.request.Request(API + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                               headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def room(q, ops=(), r=None): return call("POST", f"/api/live/{q}/sync", {"cid": "claude-tree", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
def check(q): return call("GET", f"/api/flows/{q}/check")["counts"]


def files(q, pairs, why):
    """เปลี่ยนไฟล์กติกาในกล่อง (ตรวจว่าของเดิมเป็นรุ่นที่คาด) · pairs = [(กล่อง, form_rules|scripts, ชื่อไฟล์, เดิม, ใหม่)]"""
    base, ch = {}, []
    for b, kind, name, old, new in pairs:
        if BACK: old, new = new, old
        x = call("GET", f"/api/flows/{q}/boxes/{b}"); now = x["places"][kind]; now = now[0] if isinstance(now, list) else now
        if x["locked_by"] or now["sha256"] != sha(old): sys.exit(f"ไม่ทำ: {x['label']} มีคนเปิดอยู่หรือไม่ใช่รุ่นที่คาด ({now['sha256'][:10]})")
        call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new); one = {"name": name, "sha256": sha(new)}
        base[b] = x["base"]; ch.append({"do": "set_files", "box": b, "files": {kind: [one] if kind == "scripts" else one}})
    req = {"base": base, "changes": ch}; t = call("POST", f"/api/flows/{q}/changes/try", req)
    if t["new_errors"]: sys.exit(f"ไม่ทำ: {t['new_errors']}")
    return lambda: call("POST", f"/api/flows/{q}/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": list(base) if BACK else [], "why": why})


OLD4 = (H.parent / "แก้จุดรั่ว_v2_17ธค/แตกข่าว.py").read_bytes()
a3 = files(F3, [(b, "form_rules", n, (H / f"เดิม/{k}.rules.py").read_bytes(), (H / f"กล่อง/{k}.rules.py").read_bytes()) for b, (k, n) in RULES.items()], "รื้อเพดานต้นไม้ (คุณTop 17 ธ.ค.)")
a4 = files(F4, [("b_ja9wjj6e9", "scripts", "แตกข่าว.py", OLD4, (H / "กล่อง/แตกข่าว.py").read_bytes())], "ต้นไม้ส่งเป็นชุด ชุดหลังไม่ออกลำต้นซ้ำ")
r = room(F3); N, E = {n["id"]: n for n in r["doc"]["nodes"]}, {e["id"]: e for e in r["doc"]["edges"]}
print("คนในห้องเฝ้า 3", [p["name"] for p in r["people"] if p["cid"] != "claude-tree"], "· ล็อก", r.get("locks") or "ไม่มี", "· กำลังรัน เฝ้า 3", len(call("GET", f"/api/flows/{F3}/going")["runs"]), "เฝ้า 4", len(call("GET", f"/api/flows/{F4}/going")["runs"]))
if r.get("locks"): sys.exit("ไม่ทำ: มีคนล็อกกล่อง")
port = lambda b, side, name: next(p["id"] for p in N[b][side] if p["name"] == name)  # noqa: E731
loop = next(e for e in E.values() if e["from"] == {"node": GROW, "port": port(GROW, "outputs", "ยังโต")})
dig_in, grow_in = port(DIG, "inputs", "รับ"), N[GROW]["inputs"][0]["id"]
if not BACK and (PICK in N or loop["to"]["node"] != DIG): sys.exit("ไม่ทำ: ผังไม่เป็นแบบที่คาด")
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")

c3, c4 = check(F3), check(F4)
save = H / f"เดิม/ผังก่อนติดตั้ง_{SET}.json"
if not BACK:
    if save.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
    save.write_text(json.dumps({"เฝ้า 3": r["doc"], "เฝ้า 4": room(F4)["doc"]}, ensure_ascii=False, indent=1), encoding="utf-8")
a4(); a3()
pipe = lambda i, a, ap, b, bp, hops=None: {"k": "edge", "id": i, "v": {"from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}, **({"maxHops": hops} if hops else {})}}  # noqa: E731
if BACK:
    was = {e["id"]: e for e in json.loads(save.read_text(encoding="utf-8"))["เฝ้า 3"]["edges"]}[loop["id"]]
    ops = [{"k": "node", "id": i, "del": True} for i in (PICK, STOP, INB)] + [{"k": "edge", "id": f"e_tree_{i}", "v": None} for i in range(1, 7)] + [{"k": "edge", "id": loop["id"], "v": {k: v for k, v in was.items() if k != "id"}}]
else:
    notes = {n["name"]: n["id"] for n in call("GET", f"/api/flows/{F3}/notes")["notes"]}
    if NOTE not in notes:
        x = call("POST", f"/api/flows/{F3}/notes", {"name": NOTE, "text": (H / "Noteตั้งต้น.md").read_text(encoding="utf-8")}); notes[NOTE] = (x.get("note") or x)["id"]
    md, schema, rules = ((H / "กล่อง" / f).read_bytes() for f in ("คัด.AGENTS.md", "คัด.schema.json", "คัด.rules.py"))
    for b in (schema, rules): call("PUT", f"/api/blobs/{sha(b)}", raw=b)
    ref = lambda n, b: {"name": n, "sha256": sha(b), "size": len(b)}  # noqa: E731
    d = {"type": "agent", "provider": "codex", "extras": [], "answer": "form", "internet": False, "form": {"schema": ref("คัดคำถาม.schema.json", schema), "rules": ref("คัดคำถาม.rules.py", rules)}, "agents_md": md.decode()}
    a = call("POST", f"/api/flows/{F3}/agents", {"name": "v2 · 5.3ฉ คัดคำถาม", "category": "5 · กิ่ง v2", "total": 1, "def": d}); a = a.get("agent", a)
    gate = lambda i, label, x, y, g, detail: {"id": i, "parent": G, "label": label, "detail": detail, "x": x, "y": y, "kind": "gate", "gate": g, "inputs": [] if g["type"] == "receive" else [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}]}  # noqa: E731
    box = {"id": PICK, "parent": G, "label": "5.3ฉ คัดคำถาม", "x": 2229, "y": 690, "kind": "box", "trigger": "each", "concurrency": None, "requires": [], "on_fail": "p_pick_park", "notes": [{"id": notes[NOTE], "mode": "code_rw"}],
           "detail": "ตัดคำถามที่อ่อน หรือซ้ำกับข่าวที่เว็บทำไปแล้ว ก่อนเสีย token เจาะ · เลือกข้อที่จะเจาะรอบถัดไป · ไม่จำกัดจำนวนกิ่งหรือรอบ ต้นไม้หยุดเมื่อไม่เหลือคำถามที่แข็งแรง · ไฟล์ใกล้เต็ม = ส่งกิ่งชุดนี้ไปเขียนก่อน แล้วโตต่อ (คุณTop 17 ธ.ค.)",
           "inputs": [{"id": "p_pick_in", "name": "รับ", "required": True}], "outputs": [{"id": f"p_pick_{k}", "name": n} for k, n in (("more", "ยังโต"), ("ship", "สุดกิ่ง"), ("done", "จบแล้ว"), ("park", "พักงาน"))],
           "executor": {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}}
    new = [box, gate(STOP, "5.3ช ต้นไม้หยุดโตแล้ว", 2630, 730, {"type": "store", "color": "#3d3b36", "open": False}, "ต้นไม้ที่ส่งกิ่งไปเขียนครบทุกชุดและไม่เหลือคำถามที่แข็งแรง · เก็บไว้ดูประวัติ ไม่ต้องทำอะไร"),
           gate(INB, "รับ · ต้นไม้ที่กู้", 1828, 1400, {"type": "receive", "autostart": False}, "ต้นไม้ที่เคยชนเพดาน 4 รอบ ส่งกลับมาโตต่อ (17 ธ.ค.)")]
    ops = [{"k": "node", "id": n["id"], "set": {k: v for k, v in n.items() if k != "id"}, "new": True} for n in new] + [{"k": "node", "id": G, "set": {"h": max(N[G]["h"], 1620)}}]
    ops += [{"k": "edge", "id": loop["id"], "v": None}, pipe("e_tree_1", GROW, loop["from"]["port"], PICK, "p_pick_in"), pipe("e_tree_2", PICK, "p_pick_more", DIG, dig_in, 300),
            pipe("e_tree_3", PICK, "p_pick_ship", PRICE, "in"), pipe("e_tree_4", PICK, "p_pick_ship", PICK, "p_pick_in", 100), pipe("e_tree_5", PICK, "p_pick_done", STOP, "in"),
            pipe("e_tree_6", PICK, "p_pick_park", END, N[END]["inputs"][0]["id"]), pipe("e_tree_7", INB, "out", GROW, grow_in)]
if BACK: ops.append({"k": "edge", "id": "e_tree_7", "v": None})
s = room(F3, ops, room(F3)); print("ห้องไม่รับ:", s.get("fix") or "ไม่มี"); time.sleep(2)
for q, c, n in ((F3, c3, "เฝ้า 3"), (F4, c4, "เฝ้า 4")): call("POST", f"/api/live/{q}/flush", {}); print(n, "ตรวจผัง ก่อน", c, "หลัง", check(q))
d = room(F3)["doc"]; print("กล่องเดิมที่เปลี่ยน:", [n["label"] for n in d["nodes"] if n["id"] in N and n != N[n["id"]]], "· หาย:", set(N) - {n["id"] for n in d["nodes"]} or "ไม่มี", "· ท่อที่หาย:", set(E) - {e["id"] for e in d["edges"]} or "ไม่มี")
print([(i["level"], i["message"]) for i in call("GET", f"/api/flows/{F3}/check")["issues"] if i["level"] != "info"])
