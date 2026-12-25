"""Add the ruler judge (🔒 Terra high, outside the line: it only measures) to the lab เฝ้า 3: the pack leaving group 6
goes both to the store ผลไม้บรรทัด (kept) and to the judge; the judge's verdict goes to its own store."""
import json, sys, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"
L3 = "แล็บไม้บรรทัด เฝ้า 3"
q = urllib.parse.quote(L3)
LOCK = {"provider": "codex", "model": "gpt-6.1-terra", "effort": "high"}

def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"null")

md = open("judge_AGENTS.md", encoding="utf-8").read()
d = call("GET", f"/api/flows/{q}")
if any(n["id"] == "b_ruler_judge" for n in d["nodes"]):
    sys.exit("judge already there")
defn = {"type": "agent", "provider": "codex", "model": "gpt-6.1-terra", "effort": "high", "agents_md": md, "internet": False}
a = call("POST", f"/api/flows/{q}/agents", {"name": "ไม้บรรทัด · ผู้ตรวจ Terra", "category": "ไม้บรรทัด", "def": defn})
agent = a.get("agent") or a
print("agent", agent.get("id"), agent.get("rev"))
store = next(n for n in d["nodes"] if n["id"] == "t_v2_send_w3")
into = [e for e in d["edges"] if e["to"]["node"] == "t_v2_send_w3"]
assert len(into) == 1, into
x, y = store.get("x", 0), store.get("y", 0)
d["nodes"].append({"id": "b_ruler_judge", "kind": "box", "parent": None, "label": "ผู้ตรวจไม้บรรทัด (Terra)",
                   "detail": "วัดอย่างเดียว ไม่ส่งกลับ · ชั้น 1 ต้องมี · ชั้น 2 ยิ่งชัดยิ่งดี · ชั้น 3 ข้อเทียบ · ผู้อ่านได้อะไร · ทางเงิน · แก่นกับลำต้น · คะแนนรวม",
                   "x": x, "y": y + 220, "inputs": [{"id": "in", "name": "ชุดวัตถุดิบ", "required": True}],
                   "outputs": [{"id": "out", "name": "ผลตรวจ"}], "trigger": "each", "requires": [],
                   "executor": {**defn, "agent": {"id": agent["id"], "name": agent.get("name"), "rev": agent.get("rev")}},
                   "ai_lock": LOCK})
d["nodes"].append({"id": "t_ruler_judged", "kind": "gate", "parent": None, "label": "ผลผู้ตรวจไม้บรรทัด",
                   "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
                   "gate": {"type": "store", "color": "#6b4f9c"}, "x": x + 360, "y": y + 220})
src = into[0]["from"]
d["edges"] += [{"id": "e_ruler_j1", "from": dict(src), "to": {"node": "b_ruler_judge", "port": "in"}},
               {"id": "e_ruler_j2", "from": {"node": "b_ruler_judge", "port": "out"}, "to": {"node": "t_ruler_judged", "port": "in"}}]
r = call("POST", "/api/compile", d)
bad = [i for i in r.get("issues", []) if i.get("severity") in ("error", "warning")]
print("check:", bad or "no error / warning")
if bad and any(i.get("severity") == "error" for i in bad):
    sys.exit("not saved")
call("PUT", f"/api/flows/{q}", d)
back = call("GET", f"/api/flows/{q}")
j = next(n for n in back["nodes"] if n["id"] == "b_ruler_judge")
print("saved · lock:", j.get("ai_lock"), "· agent:", j["executor"].get("agent", {}).get("id"))
