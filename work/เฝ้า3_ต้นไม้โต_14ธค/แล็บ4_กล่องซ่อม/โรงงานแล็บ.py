"""python โรงงานแล็บ.py สร้าง [--go] | รัน <รหัสข่าว…> [--go] | เฝ้า | ดูด
แล็บซ่อมกิ่ง เฝ้า 3: 📥 รับ → 5.3 (ซ่อม · ฉบับแล็บ) → 5.3ข → 5.6 ตัวจริง → 📥 ผล · พักงาน → 📥 พัก · ไม่มีเกตส่ง ไม่มีถังจำ ไม่ใช้เครื่องคนอื่น"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, LAB = "http://127.0.0.1:8790", "แล็บซ่อมกิ่ง เฝ้า 3"
ME = "w_dfda652ba408494a9e69"  # เครื่องนี้
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
HALT = 270_000  # รวมที่ใช้ก่อนเข้าโรงงานด้วย
RUN_HALT = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--halt=")), "0"))  # เส้นหยุดนับเฉพาะรอบล่าสุด (รอบโซลาร์ 85,000)
q, sha = urllib.parse.quote, lambda b: hashlib.sha256(b).hexdigest()
mode, GO = (sys.argv + [""])[1], "--go" in sys.argv
F = f"/api/flows/{q(LAB)}"


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            t = x.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2500]}")


def db():
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    return c[c["anvil"].factory_dbs.find_one({"name": LAB})["db"]]


def ledger() -> int:
    return sum(json.loads(x)["tokens"] for x in (H / "บัญชีโทเคน.jsonl").read_text(encoding="utf-8").splitlines())


def used() -> int:
    n = 0
    for j in db().jobs.find({}):
        n += int((j.get("metrics") or {}).get("tokens") or 0) + int((j.get("wasted") or {}).get("tokens") or 0)
    return n + ledger()


def up(name: str, b: bytes) -> dict:
    call("PUT", f"/api/blobs/{sha(b)}", raw=b)
    return {"name": name, "sha256": sha(b), "size": len(b)}


if mode == "สร้าง":
    have = {p["name"] for p in call("GET", "/api/projects").get("projects", [])}
    print("มีแล็บแล้ว" if LAB in have else "จะสร้างแล็บ", LAB)
    if not GO:
        sys.exit("ดูอย่างเดียว")
    if LAB not in have:
        print(call("POST", "/api/projects", {"name": LAB}))
    b53 = json.loads((H / "กล่อง53_จริง.json").read_text(encoding="utf-8"))
    b56 = json.loads((H / "กล่อง56/กล่อง.json").read_text(encoding="utf-8"))
    R = lambda n: (H / "ใหม่" / n).read_bytes()  # noqa: E731
    ex53 = {k: v for k, v in b53["executor"].items() if k != "agent"}
    ex53["form"] = {"schema": ex53["form"]["schema"], "rules": up("นักเจาะกิ่ง.rules.py", R("53แล็บ.rules.py"))}
    ex5b = {**{k: v for k, v in ex53.items() if k != "links"}, "agents_md": R("53ข.AGENTS.md").decode("utf-8"), "internet": False,
            "form": {"schema": up("ซ่อมรายข้อ.schema.json", R("53ข.schema.json")), "rules": up("ซ่อมรายข้อ.rules.py", R("53ข.rules.py"))}}
    lib = {a["name"]: a for a in call("GET", F + "/agents")["agents"]}

    def agent(name, d):
        d = {k: v for k, v in d.items() if k not in ("model", "effort")}
        if name in lib:
            cur = call("POST", F + "/agents/full", {"ids": [lib[name]["id"]]})["agents"][0]
            a = call("PUT", F + f"/agents/{cur['id']}", {"def": d, "base": cur["rev"]})
        else:
            a = call("POST", F + "/agents", {"name": name, "category": "", "total": 1, "def": d})
        a = a.get("agent", a)
        return {"id": a["id"], "name": a["name"], "rev": a["rev"]}

    ex53["agent"], ex5b["agent"] = agent("5.3 นักเจาะกิ่ง (แล็บซ่อม)", ex53), agent("5.3ข ซ่อมรายข้อ (แล็บ)", ex5b)
    ex56 = {k: v for k, v in b56["executor"].items() if k != "agent"}
    gate = lambda i, label, detail, x, y, g, ins=True: {"id": i, "kind": "gate", "parent": None, "label": label, "detail": detail, "x": x, "y": y,  # noqa: E731
                                                       "inputs": [{"id": "in", "name": "เข้า"}] if ins else [], "outputs": [{"id": "out", "name": "ออก"}], "gate": g}
    n53 = {**b53, "parent": None, "x": 450, "y": 100, "executor": ex53, "label": "5.3 นักเจาะกิ่ง (แล็บซ่อม)"}
    n5b = {"id": "b_lab_53k", "kind": "box", "parent": None, "label": "5.3ข ซ่อมรายข้อ", "x": 900, "y": 100,
           "detail": "ซ่อมเฉพาะข้อที่ 5.3 พบแล้วแต่คำยกไม่ตรง มีชื่อสื่อ หรือคำยกสั้นกว่าข้อความ · ไม่ค้นเว็บ · ไม่มีข้อให้ซ่อม = ส่งผ่าน ไม่เรียก AI · ซ่อมไม่ผ่าน = อยู่แบบเดิม",
           "inputs": [{"id": "p_lab_53k_in", "name": "รับ", "required": True}], "outputs": [{"id": "p_lab_53k_out", "name": "ผลกิ่ง"}, {"id": "p_lab_53k_park", "name": "พักงาน"}],
           "trigger": "each", "concurrency": None, "requires": [], "on_fail": "p_lab_53k_park", "executor": ex5b}
    n56 = {**b56, "parent": None, "x": 1350, "y": 100, "executor": ex56}
    d = call("GET", F)
    d["name"] = LAB
    d["nodes"] = [gate("t_lab_in", "รับ · ชิ้นหลัง 5.2 (แล็บ)", "นำเข้าด้วยสคริปต์", 50, 100, {"type": "receive", "autostart": False}, False), n53, n5b, n56,
                  gate("t_lab_out", "ผล (แล็บ ไม่ไปไหนต่อ)", "", 1800, 100, {"type": "store", "open": False}),
                  gate("t_lab_park", "พักงาน (แล็บ)", "", 1350, 450, {"type": "store", "open": False})]
    pipe = lambda i, a, ap, b, bp: {"id": i, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}  # noqa: E731
    d["edges"] = [pipe("e1", "t_lab_in", "out", "b_v2w3_53", "p_v2w3_53_in"), pipe("e2", "b_v2w3_53", "p_v2w3_53_out", "b_lab_53k", "p_lab_53k_in"),
                  pipe("e3", "b_lab_53k", "p_lab_53k_out", "b_v2w3_56", "p_v2w3_56_in"), pipe("e4", "b_v2w3_56", "p_v2w3_56_out", "t_lab_out", "in"),
                  pipe("e5", "b_v2w3_53", "p_v2w3_53_park", "t_lab_park", "in"), pipe("e6", "b_lab_53k", "p_lab_53k_park", "t_lab_park", "in"),
                  pipe("e7", "b_v2w3_56", "p_v2w3_56_park", "t_lab_park", "in")]
    call("PUT", F, d)
    d = call("GET", F)
    chk = call("POST", "/api/compile", d)
    print(len(d["nodes"]), "กล่อง/เกต", len(d["edges"]), "ท่อ · ตรวจผัง ok =", chk.get("ok"), [(i.get("level"), i.get("message", "")[:200]) for i in chk.get("issues", [])])
elif mode == "รัน":
    ids = [x for x in sys.argv[2:] if not x.startswith("--")]
    P = json.loads((H / "ชิ้น.json").read_text(encoding="utf-8"))
    pieces = [{"items": P[k]["items"], "data": P[k]["data"]} for k in ids]
    d = call("GET", F)
    assert not any((n.get("gate") or {}).get("type") == "send" for n in d["nodes"]), "แล็บต้องไม่มีเกตส่ง"
    assert not call("GET", F + "/inbox")["waiting"], "ช่องรับมีของรออยู่"
    w = next(x for x in call("GET", "/api/workers")["workers"] if x["worker_id"] == ME)
    print([P[k]["ข่าว"] for k in ids], "· เครื่องนี้", "ออนไลน์" if w["online"] else "ออฟไลน์", "busy", w["busy"], "slots", w["slots"])
    if not GO or not w["online"] or w["busy"]:
        sys.exit("ยังไม่รัน")
    print(call("POST", F + "/inbox/import", {"inbox": "t_lab_in", "pieces": pieces, "label": "ลองกล่องซ่อม"}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA, "workers": [ME]})
    with open(H / "run.txt", "a", encoding="utf-8") as f:
        f.write(f"{r['run_id']} {' '.join(ids)}\n")
    print("▶", r)
elif mode == "เฝ้า":
    rid = (H / "run.txt").read_text(encoding="utf-8").split("\n")[-2].split()[0]
    seen = {}
    while True:
        D = db()
        js = list(D.jobs.find({"run_id": rid}))
        for j in js:
            k = (j["_id"], j["status"], j["attempt"])
            if seen.get(j["_id"]) != k:
                seen[j["_id"]] = k
                print(j["box"], j["status"], "ครั้งที่", j["attempt"], "token", (j.get("metrics") or {}).get("tokens"), "ทิ้ง", (j.get("wasted") or {}).get("tokens"), str(j.get("error") or "")[:300], flush=True)
        n = sum(int((j.get("metrics") or {}).get("tokens") or 0) + int((j.get("wasted") or {}).get("tokens") or 0) for j in js)
        if (RUN_HALT and n >= RUN_HALT) or (not RUN_HALT and used() >= HALT):
            print("ถึงเส้นหยุด", n, call("POST", f"/api/runs/{rid}/stop", {"how": "now"}), flush=True)
            break
        if js and all(j["status"] in ("DONE", "FAILED", "DEAD", "CANCELLED") for j in js):
            time.sleep(8)
            if len(list(D.jobs.find({"run_id": rid}))) == len(js):
                break
        time.sleep(5)
    print("จบ · token รวมทุกอย่าง", f"{used():,}", flush=True)
elif mode == "ดูด":
    import gridfs
    b = gridfs.GridFSBucket(MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")["anvil"], bucket_name="blobs")
    for ln in (H / "run.txt").read_text(encoding="utf-8").splitlines():
        for p in db().packets.find({"run_id": ln.split()[0], "origin.box": {"$in": ["b_v2w3_53", "b_lab_53k", "b_v2w3_56"]}}):
            o = H / "ผลรัน" / str(p["data"].get("folder")) / (p["origin"]["box"] + "-" + p["origin"]["port"].rsplit("_", 1)[1])
            for i in p["items"]:
                t = o / i["name"]
                t.parent.mkdir(parents=True, exist_ok=True)
                t.write_bytes(b.open_download_stream_by_name(i["sha256"]).read())
            print(o.relative_to(H), len(p["items"]))
