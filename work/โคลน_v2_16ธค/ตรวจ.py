"""เทียบ v2 กับ Dev (อ่านอย่างเดียว): ผังต้องเหมือนกันทุกอย่าง ยกเว้นชื่อโรงงานปลายทาง ถังจำ เลข Note เลข Agent ป้าย"""
import json, re, urllib.parse, urllib.request
from pymongo import MongoClient
Q = urllib.parse.quote
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True); a = c.anvil
def call(p, body=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=300))
reg = {d["name"]: d for d in a.factory_dbs.find({"deleted_at": {"$exists": False}})}
B = ["เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"]
flows = {b + s: call("/api/flows/" + Q(b + s)) for b in B for s in (" Dev", " v2")}
inbox = {n: {x["id"] for x in f["nodes"] if (x.get("gate") or {}).get("type") == "receive"} for n, f in flows.items()}
def walk(x, y, at, out):
    if type(x) is not type(y): out.append((at, x, y)); return
    if isinstance(x, dict):
        for k in x.keys() | y.keys(): walk(x.get(k), y.get(k), at + [k], out)
    elif isinstance(x, list):
        if len(x) != len(y): out.append((at, len(x), len(y))); return
        for i, (p, q) in enumerate(zip(x, y)): walk(p, q, at + [i], out)
    elif x != y: out.append((at, x, y))
for b in B:
    d, v = flows[b + " Dev"], flows[b + " v2"]; out = []
    walk({k: d[k] for k in ("nodes", "edges")}, {k: v[k] for k in ("nodes", "edges")}, [], out)
    kinds = {}
    for at, x, y in out:
        k = ".".join(str(i) for i in at if not isinstance(i, int)); kinds.setdefault(k, []).append((x, y))
    print("==", b, {k: len(z) for k, z in kinds.items()})
    for k, z in kinds.items():
        if k not in ("nodes.label", "nodes.gate.factory", "nodes.gate.bucket", "nodes.gate.note", "nodes.notes.id", "nodes.executor.agent.id"): print("   ต่าง", k, str(z[:3])[:300])
    dd, dv = c[reg[b + " Dev"]["db"]], c[reg[b + " v2"]["db"]]
    nt = lambda x: sorted((n["name"], n.get("text") or "") for n in x.notes.find())
    ids = {n["_id"] for n in dv.notes.find()}; ag = {n["_id"] for n in dv.agents.find({}, {"_id": 1})}
    used = {n["id"] for x in v["nodes"] for n in x.get("notes") or []} | {x["gate"]["note"] for x in v["nodes"] if (x.get("gate") or {}).get("note")}
    uag = {x["executor"]["agent"]["id"] for x in v["nodes"] if (x.get("executor") or {}).get("agent")}
    val = lambda n: {g["_id"].split(":", 1)[1]: g["open"] for g in a.gate_controls.find({"_id": {"$regex": "^" + re.escape(n) + ":"}})}
    print("   Note เนื้อตรง", nt(dd) == nt(dv), len(ids), "· Note ที่ใช้มีจริง", used <= ids, "· Agent มีจริง", uag <= ag, len(uag), "· ปนคลัง Dev", len(uag & {n["_id"] for n in dd.agents.find({}, {"_id": 1})}), "· วาล์วตรง", val(b + " Dev") == val(b + " v2"), len(val(b + " v2")))
    for x in v["nodes"]:
        g = x.get("gate") or {}
        if g.get("type") == "send":
            ok = g["inbox"] in inbox.get(g["factory"], {g["inbox"]})
            if not ok or "v2" not in g["factory"]: print("   ส่ง", x["label"], "→", g["factory"], "ช่องรับมีจริง" if ok else "ช่องรับหาย!")
    print("   งานค้าง", dv.jobs.estimated_document_count(), dv.packets.estimated_document_count(), "· ช่องรับรอ", a.factory_inbox.count_documents({"flow": b + " v2", "status": "waiting"}))
    cnt = {}
    for s in (" Dev", " v2"):
        r = call("/api/compile", flows[b + s]); cnt[s] = sorted((i["level"], i["code"]) for i in r["issues"])
    print("   ตรวจผัง ข้อผิด Dev/v2", *[sum(l == "error" for l, _ in cnt[s]) for s in cnt], "· เหมือนกันทุกข้อ", cnt[" Dev"] == cnt[" v2"], [x for x in cnt[" v2"] if x not in cnt[" Dev"]])
bk = {s: {x["gate"]["bucket"] for x in flows[B[0] + s]["nodes"] if (x.get("gate") or {}).get("bucket")} for s in (" Dev", " v2")}
print("ถังที่ใช้ร่วมกัน", bk[" Dev"] & bk[" v2"], "· จำนวน", len(bk[" v2"]))
for k in bk[" v2"]:
    e, y = a.memory_entries.count_documents({"bucket": k}), a.memory_keys.count_documents({"bucket": k})
    if e or y: print("  ", k, e, y, "· กุญแจชี้ถูก", all(a.memory_entries.find_one({"_id": z["entry"], "bucket": k}) for z in a.memory_keys.find({"bucket": k})))
for g in call("/api/projects/overview")["groups"]: print(g["name"], len(g["projects"]))
print("เปิดให้ทีม", [p["name"] for p in call("/api/projects")["projects"] if p["name"].endswith("v2") and p.get("team")])
