"""สอบตัวเดิม 4.1ข รุ่น 2.9 ในโรงงานแล็บ "แล็บ 4.1ข รุ่น 2.8" (ไม่แตะโรงงานจริง อ่านอย่างเดียว)
  python สอบ29.py เตรียม [--go]  เปลี่ยนกล่องในแล็บเป็น 2.9 ตัวเดียวกับโรงงานจริงทุกไบต์
  python สอบ29.py รัน [--go]     นำเข้าชิ้นที่ 4.1ก จริงส่งให้ 4.1ข ตาม ข้อสอบ_ล็อก.json แล้วรัน Luna high
  python สอบ29.py นับ"""
import gzip, hashlib, json, sys, urllib.error, urllib.parse, urllib.request
from collections import Counter
from pathlib import Path
from pymongo import MongoClient
H = Path(__file__).resolve().parent
API, REAL, LAB, BOX, IN = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง", "แล็บ 4.1ข รุ่น 2.8", "b_v2w1_41b", "t_m28_in"
AG = "4.1ข News Value รุ่น 2.9 (สอบ 14 ธ.ค.)"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote
def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=180).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"{m} {p} {e.code} {e.read().decode('utf-8','replace')[:1500]}")
def flow(n): d = call("GET", f"/api/flows/{q(n)}"); return d.get("flow", d)
def blob(s): b = urllib.request.urlopen(f"{API}/api/blobs/{s}", timeout=60).read(); return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
box = lambda d: next(n for n in d["nodes"] if n["id"] == BOX)
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); DB = lambda n: c[c["anvil"].factory_dbs.find_one({"name": n})["db"]]
mode, GO = sys.argv[1], "--go" in sys.argv
same = lambda a, b: a["agents_md"] == b["agents_md"] and all(a["form"][k]["sha256"] == b["form"][k]["sha256"] for k in ("schema", "rules"))
if mode == "เตรียม":
    real, d = box(flow(REAL))["executor"], flow(LAB)
    print("แล็บตรงกับโรงงานจริงแล้ว" if same(real, box(d)["executor"]) else "ต้องเปลี่ยน", "· เกตส่ง", sum((n.get("gate") or {}).get("type") == "send" for n in d["nodes"]))
    if not GO: sys.exit()
    adef = {k: real[k] for k in ("type", "provider", "agents_md", "extras", "answer", "internet", "form") if k in real}
    lib = {a["name"]: a for a in call("GET", f"/api/flows/{q(LAB)}/agents")["agents"]}
    if AG in lib: ag = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [lib[AG]["id"]]})["agents"][0]
    else:
        ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": AG, "category": "", "total": 1, "def": adef}); ag = ag.get("agent", ag)
    box(d).update({"label": "4.1ข News Value รุ่น 2.9 (สอบ)", "detail": "ตัวเดียวกับโรงงานจริง ใช้สอบเทียบ 14 ธ.ค.", "executor": {**adef, "agent": {k: ag[k] for k in ("id", "name", "rev")}}})
    call("PUT", f"/api/flows/{q(LAB)}", d); d = flow(LAB)
    chk = call("POST", "/api/compile", d)
    print("ตรงกับโรงงานจริง", same(real, box(d)["executor"]), "· ตรวจผัง", chk.get("ok"))
elif mode == "รัน":
    if not same(box(flow(REAL))["executor"], box(flow(LAB))["executor"]): sys.exit("แล็บไม่ตรงกับโรงงานจริง")
    ids = list(json.loads((H / "ข้อสอบ_ล็อก.json").read_text(encoding="utf-8"))["ข้อสอบ"])
    got = {}
    for p in DB(REAL).packets.find({"origin.box": "b_v2w1_41", "data.folder": {"$in": ids}}).sort("_id", -1):
        if any("_ป้ายข่าว-" in i["name"] for i in p["items"]): got.setdefault(p["data"]["folder"], p)
    print("เจอชิ้น", len(got), "ขาด", [i for i in ids if i not in got])
    if len(got) != len(ids): sys.exit("ไม่ครบ")
    X = {x["รหัส"]: x["ใบ"] for x in json.loads((H / "ผู้สมัคร.json").read_text(encoding="utf-8"))}
    for k in ids:
        md = next(i for i in got[k]["items"] if i["name"].endswith(".md") and not i["name"].split("/")[-1].startswith("_"))
        if blob(md["sha256"]).decode().replace("\r\n", "\n") != X[k].replace("\r\n", "\n"): sys.exit(f"เนื้อข่าวไม่ตรงกับข้อสอบ {k}")
    if call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]: sys.exit("ช่องรับแล็บมีของรอ")
    if (H / "run29.txt").exists(): sys.exit("รันไปแล้ว")
    if not GO: sys.exit("ดูอย่างเดียว")
    pcs = [{"items": [{k2: i[k2] for k2 in ("name", "sha256", "size")} for i in got[k]["items"]], "data": got[k]["data"]} for k in ids]
    print(call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN, "pieces": pcs, "label": "สอบ 12 ข่าว"}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA}); (H / "run29.txt").write_text(r["run_id"]); print(r["run_id"])
else:
    rid = (H / "run29.txt").read_text().strip(); db = DB(LAB); out = {}
    js = list(db.jobs.find({"run_id": rid})); tok = sum(int((j.get("metrics") or {}).get("tokens") or 0) for j in js)
    print(dict(Counter(j["status"] for j in js)), f"{tok:,}")
    for p in db.packets.find({"run_id": rid, "origin.box": BOX}):
        it = next((i for i in p["items"] if i["name"].split("/")[-1].startswith("_คัดข่าว-")), None)
        if it: r = json.loads(blob(it["sha256"])); out[r["ข่าว"]] = r
    (H / "ผล29.json").write_text(json.dumps({"run": rid, "tokens": tok, "ผล": out}, ensure_ascii=False, indent=1), encoding="utf-8")
    for k, r in out.items(): print(k, r["บัตรคิว"], "|", r["title"][:60], "|", r["เหตุผลบัตรคิว"][:200], "|", r["นโยบาย"]["ชนิด"])
