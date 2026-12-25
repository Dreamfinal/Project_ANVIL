"""ข้อ 4 สมุดจำหลายแผ่น ลง "เฝ้า 3 เจาะข้อมูล Dev" เท่านั้น · ไม่มีธง = ดูก่อน · --go = ใส่ · --คืน --go = ย้อนกลับจาก สำรอง_Dev.json
เปลี่ยนกติกากล่อง 4.8 และ 4.1/4.2 (ใช้ไฟล์เดียวกัน) · เพิ่ม Note 3 แผ่น ติดที่ 4.8 (อ่านเขียน) และ 4.2 (อ่าน) · ไม่แตะท่อ คู่มือ หรือกล่องอื่น ไม่สั่งรัน"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; FAC = "เฝ้า 3 เจาะข้อมูล Dev"; assert FAC.endswith("Dev"); Q = urllib.parse.quote(FAC, safe=""); SAVE = H / "สำรอง_Dev.json"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SPLIT, PRUNE, PICK = "b_v2w3_51", "b_v2w3_52", "b_v2w3_53pick"; BOX = {SPLIT: "กิ่ง.rules.py", PRUNE: "กิ่ง.rules.py", PICK: "คัดคำถาม.rules.py"}; N = "ข่าวกิ่งที่ทำแล้ว v2"; MORE = [f"{N} · {i}" for i in (2, 3, 4)]
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=90).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": "claude-w3note", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
agent = lambda i: call("POST", f"/api/flows/{Q}/agents/full", {"ids": [i]})["agents"][0]  # noqa: E731
rule = lambda df: df["form"]["rules"]["sha256"]  # noqa: E731
going = call("GET", f"/api/flows/{Q}/going")["runs"]; r = sync(); doc = r["doc"]; was = {n["id"]: n for n in doc["nodes"]}; aid = {b: was[b]["executor"]["agent"]["id"] for b in BOX}; have = {b: agent(i) for b, i in aid.items()}
of = lambda ed, b: (H / ed / BOX[b]).read_bytes()  # noqa: E731
state = {b: next((ed for ed in ("เดิม", "ใหม่") if rule(have[b]["def"]) == sha(of(ed, b))), "ไม่รู้จัก") for b in BOX}; notes = {n["name"]: n for n in call("GET", f"/api/flows/{Q}/notes")["notes"]}
print({was[b]["label"]: s for b, s in state.items()}, "| รอบวิ่ง", len(going), "| Note ที่จะเพิ่ม", [n for n in MORE if n not in notes], "| Agent แยกกัน", len(set(aid.values())) == len(aid))
if not GO: sys.exit("ดูอย่างเดียว ยังไม่ได้เปลี่ยนอะไร (--go เพื่อใส่)")
if going: sys.exit("หยุด: มีรอบวิ่งอยู่")
if len(set(aid.values())) != len(aid): sys.exit("หยุด: สองกล่องใช้ Agent ตัวเดียวกัน ต้องดูก่อน")
if not BACK and set(state.values()) != {"เดิม"}: sys.exit("หยุด: กติกาในโรงงานไม่ใช่ฉบับที่เทียบไว้")


def put(defs):
    for b, df in defs.items(): call("PUT", f"/api/flows/{Q}/agents/{aid[b]}", {"def": df, "base": agent(aid[b])["rev"]})
    for _ in range(30):
        call("POST", f"/api/live/{Q}/flush", {}); now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}; left = [b for b, df in defs.items() if rule(now[b]["executor"]) != rule(df)]
        if not left: return
        time.sleep(1)
    sys.exit(f"หยุด: กล่องยังไม่ได้ของใหม่ {left} · ย้อนกลับด้วย --คืน --go")


if BACK:
    s = json.loads(SAVE.read_text(encoding="utf-8")); on = {n["id"]: n for n in s["doc"]["nodes"]}; put({b: a["def"] for b, a in s["agents"].items()}); sync([{"k": "node", "id": b, "set": {"notes": on[b]["notes"]}} for b in (PRUNE, PICK)], sync())
else:
    if SAVE.exists(): sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%F %T"), "doc": doc, "agents": have}, ensure_ascii=False), encoding="utf-8"); defs = {}
    for n in MORE:  # แผ่นก่อนกติกา: กติกาใหม่อ่านได้ทั้งแผ่นเดียวและหลายแผ่น
        if n not in notes: x = call("POST", f"/api/flows/{Q}/notes", {"name": n, "text": f"# {n}\n\nแผ่นต่อจาก \"{N}\" · กล่อง 4.8 คัดคำถาม เขียนเอง ห้ามแก้มือ\n"}); notes[n] = x.get("note", x)
    for b in BOX: raw, df = of("ใหม่", b), json.loads(json.dumps(have[b]["def"])); call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); df["form"]["rules"] = {**df["form"]["rules"], "sha256": sha(raw), "size": len(raw)}; defs[b] = df
    put(defs); stick = lambda b, mode: [*was[b]["notes"], *[{"id": notes[n]["id"], "mode": mode} for n in MORE if notes[n]["id"] not in {x["id"] for x in was[b]["notes"]}]]  # noqa: E731
    sync([{"k": "node", "id": PICK, "set": {"notes": stick(PICK, "code_rw")}}, {"k": "node", "id": PRUNE, "set": {"notes": stick(PRUNE, "code")}}], sync())
call("POST", f"/api/live/{Q}/flush", {}); now = call("GET", f"/api/flows/{Q}"); n2 = {n["id"]: n for n in now["nodes"]}; s = json.loads(SAVE.read_text(encoding="utf-8")); on = {n["id"]: n for n in s["doc"]["nodes"]}
print("กล่องอื่นไม่เปลี่ยน", all(n2[i] == n for i, n in on.items() if i not in BOX), "| ท่อไม่เปลี่ยน", {e["id"]: e for e in now["edges"]} == {e["id"]: e for e in s["doc"]["edges"]}, "| Note ที่ 4.8 / 4.2", len(n2[PICK]["notes"]), len(n2[PRUNE]["notes"]), "| กติกา", all(rule(n2[b]["executor"]) == (rule(s["agents"][b]["def"]) if BACK else sha(of("ใหม่", b))) for b in BOX))
print("ตรวจผัง", call("GET", f"/api/flows/{Q}/check")["counts"], "|", "ย้อนกลับแล้ว" if BACK else "ใส่แล้ว")
