"""ติดตั้งการแก้จุดรั่ว 2 จุด (คุณTop 17 ธ.ค. 2569 "ลงมือเลย" · "ใส่ใน Dev ด้วย") · python ติดตั้ง.py v2|Dev = ดูอย่างเดียว · ทำจริง: --go · คืนของเดิม: --คืน --go
เฝ้า 4: แตกข่าว.py รุ่นย่อเอกสาร · บก วางโครง งานที่ล้มไปช่อง พักงาน (เดิมหายเงียบ)
เฝ้า 2: กล่อง 2.0ง ทำชุดเขียนสั้น ต่อจาก 2.0ค ช่อง เขียนสั้น → ส่งตรงไปเฝ้า 4 · 2.0ค รอเขียนสั้น ยังอยู่ (ของที่ค้างย้ายเข้ากล่องใหม่ได้)
รอบรันที่เปิดอยู่ใช้ผังรุ่นเดิมของมันเอง ต้องเริ่มรอบใหม่จึงได้ของใหม่"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SET = next((a for a in sys.argv[1:] if a in ("v2", "Dev")), None) or sys.exit("บอกชุดโรงงาน: v2 หรือ Dev")
N2F, N4F = f"เฝ้า 2 ตั้งประเด็น {SET}", f"เฝ้า 4 เขียน {SET}"; F2, F4 = urllib.parse.quote(N2F), urllib.parse.quote(N4F)
G, SHORT, PARK, CHIEF, BOX, SEND = "g_v2w2_g", "t_v2w2_short", "t_v2w2_park", "b_v2w2_20c", "b_v2w2_20d", "t_v2w2_send_short"
SPLIT, PLAN = "b_ja9wjj6e9", "b_9fa9rffrk"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    r = urllib.request.Request(API + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(),
                               headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=300).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def put(b): call("PUT", f"/api/blobs/{sha(b)}", raw=b); return sha(b)
def room(q, ops=(), r=None): return call("POST", f"/api/live/{q}/sync", {"cid": "claude-v2fix", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
def check(q): c = call("GET", f"/api/flows/{q}/check"); return c["counts"], [i for i in c.get("issues", []) if i.get("level") == "error"]


r2, r4 = room(F2), room(F4)
for n, r in (("เฝ้า 2", r2), ("เฝ้า 4", r4)):
    print(n, "· คนในห้อง", [p["name"] for p in r.get("people", []) if p["cid"] != "claude-v2fix"], "· ล็อก", r.get("locks") or "ไม่มี")
    if r.get("locks"): sys.exit("ไม่ทำ: มีคนเปิดตั้งค่ากล่องอยู่")
if GO and not BACK:
    s = H / ("เดิม/ผังก่อนติดตั้ง.json" if SET == "v2" else f"เดิม/ผังก่อนติดตั้ง_{SET}.json")
    if s.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
    s.write_text(json.dumps({"เฝ้า 2": r2["doc"], "เฝ้า 4": r4["doc"]}, ensure_ascii=False, indent=1), encoding="utf-8")

# ---- เฝ้า 4
old, new = (H / "เดิม/แตกข่าว.py").read_bytes(), (H / "แตกข่าว.py").read_bytes()
if BACK: old, new = new, old
x, y = (call("GET", f"/api/flows/{F4}/boxes/{b}") for b in (SPLIT, PLAN))
now = [f["sha256"] for f in x["places"]["scripts"]]
if now != [sha(old)]: sys.exit(f"ไม่ทำ: แตกข่าว.py ในผังไม่ใช่รุ่นที่คาด {now}")
call("PUT", f"/api/tool/blobs/{sha(new)}", raw=new)
req = {"base": {SPLIT: x["base"]}, "changes": [
    {"do": "set_files", "box": SPLIT, "files": {"scripts": [{"name": "แตกข่าว.py", "sha256": sha(new)}]}},
    {"do": "set_fail_port", "box": PLAN, "port": None if BACK else "พักงาน"}]}
t = call("POST", f"/api/flows/{F4}/changes/try", req)
print("เฝ้า 4 ลอง · ข้อผิดใหม่", t["new_errors"])
if t["new_errors"]: sys.exit("ไม่ทำ")

# ---- เฝ้า 2
D = H / "ชุดเขียนสั้น"; N2 = {n["id"]: n for n in r2["doc"]["nodes"]}; E2 = {e["id"]: e for e in r2["doc"]["edges"]}
chief = N2[CHIEF]["executor"]
rules, schema, md = ((D / f).read_bytes() for f in ("ทำชุดเขียนสั้น.rules.py", "ทำชุดเขียนสั้น.schema.json", "AGENTS.md"))
ref = lambda n, b: {"name": n, "sha256": sha(b), "size": len(b)}  # noqa: E731
DEF = {"type": "agent", "provider": "codex", "extras": [], "answer": "form", "internet": False,
       "form": {"schema": ref("ทำชุดเขียนสั้น.schema.json", schema), "rules": ref("ทำชุดเขียนสั้น.rules.py", rules)}, "agents_md": md.decode("utf-8")}
pipe = lambda i, a, ap, b, bp: {"k": "edge", "id": i, "v": {"from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}}  # noqa: E731
OLD_PIPE, OUT = "e_s2_8", {"id": "p_v2w2_gshort", "name": "ชุดเขียนสั้น"}
if not BACK:
    if BOX in N2 or SEND in N2: sys.exit("ไม่ทำ: มีกล่องใหม่ในผังแล้ว")
    if E2.get(OLD_PIPE, {}).get("to", {}).get("node") != SHORT: sys.exit("ไม่ทำ: ท่อ เขียนสั้น → รอเขียนสั้น ไม่เป็นแบบที่คาด")
print("เฝ้า 2 จะ", "คืนของเดิม" if BACK else "เพิ่มกล่อง 2.0ง · เกตส่งไปเฝ้า 4 · ย้ายท่อ เขียนสั้น เข้ากล่องใหม่ · เปิดช่องออก รอเขียนสั้น")
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")

b4, b2 = check(F4), check(F2)
call("POST", f"/api/flows/{F4}/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": [SPLIT] if BACK else [],
                                          "why": "คืนแตกข่าวรุ่นเดิม" if BACK else "ย่อเอกสารเล่มใหญ่ก่อนถึง บก วางโครง · งานที่ล้มเข้าช่องพักงาน"})
if BACK:
    ops = [{"k": "node", "id": BOX, "del": True}, {"k": "node", "id": SEND, "del": True}] + [{"k": "edge", "id": f"e_v2short_{i}", "v": None} for i in range(1, 6)]
    ops += [pipe(OLD_PIPE, CHIEF, "p_20c_short", SHORT, "in"), {"k": "node", "id": G, "set": {"outputs": [o for o in N2[G]["outputs"] if o["id"] != OUT["id"]]}}]
else:
    for b in (rules, schema): put(b)
    a = call("POST", f"/api/flows/{F2}/agents", {"name": "2.0ง ทำชุดเขียนสั้น · 17ธค", "category": "2 · ตั้งประเด็น v3", "total": 1, "def": DEF}); a = a.get("agent", a)
    print("Agent", a["id"])
    box = {"id": BOX, "parent": G, "label": "2.0ง ทำชุดเขียนสั้น", "x": 980, "y": 640, "kind": "box", "trigger": "each", "concurrency": None, "requires": [],
           "detail": "ข่าวที่หัวหน้าสั่ง เขียนสั้น ไม่ผ่านเฝ้า 3 · AI เลือกหมวดและตั้งคำถามหลัก โปรแกรมทำใบงาน ผลคัดหลักฐาน ผลเจาะ จากข่าวต้นทางตรงตัว แล้วส่งตรงไปเฝ้า 4 (คุณTop 17 ธ.ค.)",
           "inputs": [{"id": "p_20d_in", "name": "ข่าวเขียนสั้น", "required": True}], "outputs": [{"id": "p_20d_ok", "name": "ชุดเขียนสั้น"}, {"id": "p_20d_park", "name": "พักงาน"}],
           "on_fail": "p_20d_park", "executor": {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}}
    send = {"id": SEND, "parent": None, "label": f"ส่งไป เฝ้า 4 {SET} · ชุดเขียนสั้น", "x": 1726, "y": 2280, "kind": "gate", "detail": "ทางลัดของข่าวเขียนสั้น ไม่ผ่านเฝ้า 3",
            "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [], "gate": {"type": "send", "factory": N4F, "inbox": "t_v2_in_w4"}}
    ops = [{"k": "node", "id": n["id"], "set": {k: v for k, v in n.items() if k != "id"}, "new": True} for n in (box, send)]
    ops += [{"k": "node", "id": G, "set": {"outputs": N2[G]["outputs"] + [OUT]}}, {"k": "edge", "id": OLD_PIPE, "v": None},
            pipe("e_v2short_1", CHIEF, "p_20c_short", BOX, "p_20d_in"), pipe("e_v2short_2", SHORT, "out", BOX, "p_20d_in"),
            pipe("e_v2short_3", BOX, "p_20d_ok", G, OUT["id"]), pipe("e_v2short_4", G, OUT["id"], SEND, "in"), pipe("e_v2short_5", BOX, "p_20d_park", PARK, "in")]
s = room(F2, ops, room(F2)); print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
call("POST", "/api/valves", {"flow": N2F, "gate": SHORT, "open": not BACK})
time.sleep(2)
for n, q, b in (("เฝ้า 4", F4, b4), ("เฝ้า 2", F2, b2)):
    call("POST", f"/api/live/{q}/flush", {}); print(n, "ตรวจผัง ก่อน", b[0], "หลัง", *check(q))
d2, d4 = room(F2)["doc"], room(F4)["doc"]; was2, was4 = ({n["id"]: n for n in r["doc"]["nodes"]} for r in (r2, r4))
print("กล่องเดิมที่เปลี่ยน เฝ้า 2:", [n["label"] for n in d2["nodes"] if n["id"] in was2 and n != was2[n["id"]]], "· หาย:", set(was2) - {n["id"] for n in d2["nodes"]} or "ไม่มี")
print("กล่องเดิมที่เปลี่ยน เฝ้า 4:", [n["label"] for n in d4["nodes"] if n["id"] in was4 and n != was4[n["id"]]], "· หาย:", set(was4) - {n["id"] for n in d4["nodes"]} or "ไม่มี")
