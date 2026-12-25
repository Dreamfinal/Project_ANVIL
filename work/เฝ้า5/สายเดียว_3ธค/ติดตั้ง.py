"""ติดตั้งสายเดียวในเฝ้า 5 จริง (3 ธ.ค. 2569 · คุณTop "โอเคลุยเลย" กับแผน ../ตรวจ2.1_3ธค/แผนทำให้แข็งแรง_3ธค.md ทาง ข)
  · Agent ของทุกกล่องที่ใช้ w5_desk.py → ใหม่/w5_desk.py ฉบับเดียว · 2.1 2.2 แบบฟอร์มใหม่ · 2.1 2.2 2.4 คู่มือใหม่
  · Agent ใหม่ "2.5ข หยิบใบสั่งแปล" (Python · piece-path) · ผังตาม line_layout.layout_ops
หยุดเองถ้า: มีรอบรัน · มีคนเปิดตั้งค่ากล่อง · กล่องที่จะแก้ถูกแก้หลังผมอ่าน (rev ไม่ตรง คลัง_ที่อ่าน.json) · ผังใหม่มีข้อผิดพลาด
สำรองก่อน (สำรอง_ก่อนติดตั้ง.json: ผังทั้งหมด + Agent ทุกตัวที่แก้) · ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: ย้อนกลับ.py --go
  python ติดตั้ง.py --read     อ่าน rev ของ Agent ตอนนี้เก็บไว้ (ทำตอนตรวจ) · python ติดตั้ง.py [--go]"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from api import F, QF, call, doc  # noqa: E402
import line_layout as T  # noqa: E402

H = Path(__file__).resolve().parent
SEEN = H / "คลัง_ที่อ่าน.json"
BACKUP = H / "สำรอง_ก่อนติดตั้ง.json"
GO = "--go" in sys.argv


def library(d: dict) -> dict:
    ids = [n["executor"]["agent"]["id"] for n in d["nodes"] if (n.get("executor") or {}).get("agent")]
    return {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": ids})["agents"]}


def idle() -> None:
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
    rs = call("GET", f"/api/flows/{QF}/runs")
    for x in (rs if isinstance(rs, list) else rs["runs"])[:20]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")


if "--read" in sys.argv:
    lib = library(doc()["doc"])
    SEEN.write_text(json.dumps({k: v["rev"] for k, v in lib.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(f"เก็บ rev ของ {len(lib)} Agent แล้ว")

idle()
r0 = doc()
if r0["locks"]:
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
d = r0["doc"]
lib = library(d)
seen = json.loads(SEEN.read_text(encoding="utf-8"))
plan, bad = [], []
for n in d["nodes"]:
    ex = n.get("executor") or {}
    if not ex.get("agent"):
        continue
    aid = ex["agent"]["id"]
    want = T.new_def(lib[aid]["def"], n["id"])
    if want == lib[aid]["def"]:
        continue
    if lib[aid]["rev"] != seen.get(aid):
        bad.append(f"{n['label']} (ถูกแก้หลังผมอ่าน)")
    if ex["agent"]["rev"] != lib[aid]["rev"]:
        bad.append(f"{n['label']} (กล่องไม่ได้ใช้ Agent ฉบับล่าสุด)")
    plan.append((n, aid, want))
print(f"Agent ที่จะแก้ {len(plan)} ตัว:", ", ".join(n["label"] for n, _, _ in plan))
if bad:
    sys.exit(f"ไม่แก้: {bad}")

# trial on a copy: same check as the lab (executors inline)
trial = T.apply(d, T.layout_ops(d, T.PICK_DEF))
for n in trial["nodes"]:
    ex = n.get("executor") or {}
    if ex.get("agent"):
        n["executor"] = T.new_def(lib[ex["agent"]["id"]]["def"], n["id"])
c = call("POST", "/api/compile", {"schema": "anvil-flow/1", "name": F, **trial})
errs = sorted({(i["level"], i["code"], i["message"][:200]) for i in c["issues"] if i["level"] != "info"})
print("ตรวจผังใหม่ (สำเนา):", errs or "ไม่มีข้อผิดพลาดหรือคำเตือน")
if errs:
    sys.exit("ไม่แก้: ผังใหม่มีข้อผิดพลาดหรือคำเตือน")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อติดตั้ง)")

BACKUP.write_text(json.dumps({"rev": r0["rev"], "doc": d, "agents": {aid: lib[aid] for _, aid, _ in plan}}, ensure_ascii=False, indent=1),
                  encoding="utf-8")
for data in T.BLOBS.values():
    call("PUT", f"/api/blobs/{T.sha(data)}", raw=data, ctype="application/octet-stream")
ops = []
for n, aid, want in plan:
    r = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": want, "base": lib[aid]["rev"]})
    r = r.get("agent", r)
    ops.append({"k": "node", "id": n["id"], "set": {"executor": {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}}})
a = call("POST", f"/api/flows/{QF}/agents", {"name": "2.5ข หยิบใบสั่งแปล", "category": "2 · ทำรูป", "total": 1, "def": T.PICK_DEF})
a = a.get("agent", a)
print("Agent ใหม่", a["id"], a["name"])
ops += T.layout_ops(d, {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}})
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-w5line", "epoch": r0["epoch"], "since": r0["rev"], "ops": ops, "selected": [], "want": []})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

# ---------------------------------------------------------------- check what the room kept
g = doc()["doc"]
GN = {n["id"]: n for n in g["nodes"]}
want_doc = T.apply(d, ops)
miss = []
for n in want_doc["nodes"]:
    got = GN.get(n["id"])
    if got is None or any(got.get(k) != v for k, v in n.items()):
        miss.append(n.get("label") or n["id"])
miss += [f"ยังมี {x}" for x in GN if x not in {n["id"] for n in want_doc["nodes"]}]
ge = {e["id"]: e for e in g["edges"]}
miss += [f"ท่อ {e['id']}" for e in want_doc["edges"] if ge.get(e["id"], {}).get("from") != e["from"] or ge.get(e["id"], {}).get("to") != e["to"]]
miss += [f"ท่อเกิน {x}" for x in ge if x not in {e["id"] for e in want_doc["edges"]}]
print("ไม่ตรง:", miss or "ไม่มี")
files = {}
for n in g["nodes"]:
    ex = n.get("executor") or {}
    for f in [((ex.get("form") or {}).get("rules") or {}), *(ex.get("scripts") or [])]:
        if f.get("name") == "w5_desk.py":
            files.setdefault(f["sha256"][:10], []).append(n["label"])
print("w5_desk.py ในโรงงาน:", {k: len(v) for k, v in files.items()})
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
