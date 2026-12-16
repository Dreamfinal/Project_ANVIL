"""โรงงาน "เฝ้า 5 ประกอบซ่อม": เอาข่าวที่ค้างใน 4.5 ของเฝ้า 5 (แปลแล้ว รูปมีแล้ว แต่ 4.2 ได้ภาษาไม่ครบ) มาประกอบใหม่ ไม่ใช้ AI
อ่านอย่างเดียวจากเฝ้า 5 · เขียนเฉพาะโรงงานซ่อม · ไม่กดรัน
    สร้าง [--go]   สร้างโรงงานและผัง (มีแล้ว = ไม่ทับ)
    ใส่ [--go]     รวมชุดของข่าวที่ครบภาษา ใส่ช่องรับ · ข่าวที่ใส่แล้ว (ใส่แล้ว.json) ไม่ใส่ซ้ำ · ครั้งแรกแบ่ง 20 ชิ้นเข้าแถว ก · ใส่เลขเรื่อง tr_… ต่อท้ายได้ ถ้าใบแจ้งถูกลบแล้ว
"""
import collections, hashlib, json, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.parse, urllib.request
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, SRC, NEW = "http://127.0.0.1:8790", "เฝ้า 5 รูป-แปล", "เฝ้า 5 ประกอบซ่อม"
WEB, WEB_IN = "โรงงานอัพขึ้นเว็บ WCB", "in_news_watch"
PAIR, PACK, PARK = "b_216ktc89e", "b_74ltn289e", "t_au3lwd89e"  # 4.2 · 4.3 · 4.5 ของเฝ้า 5
P_PIC, HAND = "p_imgu2b89e", "b_w5hand"
DONE = H / "ใส่แล้ว.json"
TEST = 20
ROWS = (("ก", "ชุดทดสอบ 20 ชิ้น", 0), ("ข", "ชุดที่เหลือ", 420))
GO = "--go" in sys.argv
EXTRA = [x for x in sys.argv if x.startswith("tr_")]  # ข่าวที่ใบแจ้งถูกลบไปแล้ว แต่แปลครบทีหลัง: บอกเลขเรื่องเอง
mode = next((x for x in sys.argv[1:] if not x.startswith("-")), "")
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + urllib.parse.quote(p, safe="/?=&"), method=m, data=data,
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as f:
            return json.loads(f.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def call_raw(p, data):
    urllib.request.urlopen(urllib.request.Request(API + p, method="PUT", data=data, headers={"Content-Type": "application/octet-stream"}), timeout=60).read()


def gate(i, label, x, y, cfg, detail=""):
    t = cfg["type"]
    return {"id": i, "kind": "gate", "parent": None, "label": label, "detail": detail, "x": x, "y": y, "gate": cfg,
            "inputs": [] if t == "receive" else [{"id": "in", "name": "เข้า"}],
            "outputs": [] if t == "send" else [{"id": "out", "name": "ออก"}]}


def drawing():
    src = next(n for n in call("GET", f"/api/flows/{SRC}")["nodes"] if n["id"] == PACK)
    nodes, edges = [], []
    pipe = lambda a, ap, b, bp: edges.append({"id": f"e_fix{len(edges) + 1}", "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}})  # noqa: E731
    for k, (row, what, y) in enumerate(ROWS, 1):
        box = json.loads(json.dumps(src))
        box["executor"].pop("agent", None)  # สำเนา: Agent ของเฝ้า 5 อยู่คนละคลัง
        box.update(id=f"b_fix{k}", parent=None, label=f"{row}2 ประกอบ", x=420, y=y, detail="สำเนาของ 4.3 ประกอบ ในเฝ้า 5 · Python ไม่ใช้ AI")
        ports = {p["name"]: p["id"] for p in box["outputs"]}
        nodes += [gate(f"t_in{k}", f"{row}1 รับ · {what}", 0, y, {"type": "receive", "autostart": False}, "รูปกับบทแปลที่จับคู่แล้ว 1 ชิ้น = 1 ภาษา"),
                  box,
                  gate(f"t_ok{k}", f"{row}3 พร้อมส่งเว็บ · {what}", 860, y, {"type": "store", "open": True}, "งานหยุดรอที่นี่ · กด ▶ ปล่อยออก เมื่อจะส่งไปโรงงานอัพขึ้นเว็บ")]
        pipe(f"t_in{k}", "out", box["id"], box["inputs"][0]["id"])
        pipe(box["id"], ports["web-news"], f"t_ok{k}", "in")
        pipe(box["id"], ports["พักงาน"], "t_bad", "in"); pipe(box["id"], ports["output"], "t_copy", "in")
        pipe(f"t_ok{k}", "out", "t_web", "in")
    nodes += [gate("t_copy", "สำเนาไว้ตรวจ", 860, 840, {"type": "store"}, "มีรายการรอยืนยันของแต่ละข่าว · ไม่ส่งไปไหน"),
              gate("t_bad", "พักงาน · ประกอบไม่ได้", 420, 840, {"type": "store", "color": "#3d3b36"}),
              gate("t_web", "ส่งไป อัพขึ้นเว็บ WCB · 1.1ง ข่าวเฝ้าคู่แข่ง", 1300, 210, {"type": "send", "factory": WEB, "inbox": WEB_IN})]
    return {"schema": "anvil-flow/1", "name": NEW, "nodes": nodes, "edges": edges}


def make():
    have = NEW in {p["name"] for p in call("GET", "/api/flows")}
    d = drawing()
    r = call("POST", "/api/compile", d)
    print("มีโรงงานนี้แล้ว" if have else "ยังไม่มีโรงงานนี้", "· กล่อง", len(d["nodes"]), "ท่อ", len(d["edges"]), "· ตรวจผัง", [(i.get("level") or i.get("severity"), i["code"], i.get("message")) for i in r["issues"]])
    if not GO or have:
        return print("ไม่ได้เขียนอะไร")
    print(call("POST", "/api/projects", {"name": NEW}).keys())
    print(call("PUT", f"/api/flows/{NEW}", d))


def sets():
    """[(trace, [(ชื่อชุด, {ไฟล์: เนื้อ})])] ของข่าวใน 4.5 ที่ครบทุกภาษา ด้วยโค้ด 4.2 ตัวจริง"""
    m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
    db = next(m[n] for n in m.list_database_names() if n.startswith("anvil_f_") and m[n].jobs.find_one({"box": PACK})
              and (m[n].about.find_one() or {}).get("name") == SRC)
    rd = lambda i: b.open_download_stream_by_name(i["sha256"]).read()  # noqa: E731
    done, out, short = set(json.loads(DONE.read_text(encoding="utf-8")) if DONE.exists() else []), [], []
    T, seen = Path(tempfile.mkdtemp()), set()
    for p in db.packets.find({"sink": True, "sink_port": f"{PARK}:out", "$or": [{"deleted": {"$ne": True}, "moved_to": {"$exists": False}}, {"trace": {"$in": EXTRA}}]}).sort("created_at", 1):
        t = p["trace"]
        if t in done or t in seen:  # ข่าวเดียวมีใบแจ้งได้หลายใบ: 4.2 ถูกหยุดกลางงานแล้วรันต่อ ได้รูปกับบทแปลมาคนละงาน
            continue
        seen.add(t)
        j = next((x for x in db.jobs.find({"trace": t, "box": PAIR}).sort("created_at", -1) if x["inputs"].get(P_PIC)), None)
        if j is None:
            short.append((t, None)); continue
        pic = db.packets.find_one({"_id": j["inputs"][P_PIC][0]})
        done_jobs = [x["_id"] for x in db.jobs.find({"trace": t, "status": "DONE", "box": {"$nin": [PAIR, PACK, HAND]}}, {"_id": 1})]
        text = {Path(i["name"]).name: i for q in db.packets.find({"trace": t, "origin.job": {"$in": done_jobs}}).sort("created_at", 1)
                for i in q.get("items") or [] if re.search(r"\.[A-Z]{2,3}\.md$", i["name"])}
        w = T / "w"; shutil.rmtree(w, ignore_errors=True)
        for f in (H / "กู้บทแปล" / t).glob("*.md"): (w / "in/t").mkdir(parents=True, exist_ok=True); shutil.copy2(f, w / "in/t" / f.name)  # กู้บทแปล.py
        for port, files in (("t", text.values()), ("p", pic["items"])):
            for i in files: f = w / "in" / port / Path(i["name"]).name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(rd(i))
        (w / "ports.json").write_text(json.dumps({"inputs": {"บทแปล": "in/t", "รูป": "in/p"}, "outputs": {"ชุดพร้อม": "o/ok", "พักงาน": "o/no"}}), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(H / "pair.py")], cwd=w, capture_output=True, text=True, encoding="utf-8",
                           env={**__import__("os").environ, "ANVIL_TRACE": t, "ANVIL_JOB": "ประกอบซ่อม"})
        assert r.returncode == 0, r.stderr
        got = [(d.name, {f.relative_to(d).as_posix(): f.read_bytes() for f in sorted(d.rglob("*")) if f.is_file()}) for d in sorted((w / "o/ok").iterdir())]
        out.append((t, got)) if got else short.append((t, re.search(r"ยังขาด: (.*)", next((w / "o/no").iterdir()).read_text(encoding="utf-8"))))
    shutil.rmtree(T, ignore_errors=True)
    return out, [(t, x and x.group(1)) for t, x in short], done


def pick_test(news):
    """ข่าวทั้งเรื่อง รวม TEST ชิ้นพอดี ให้ได้ภาษาหลากหลายที่สุดก่อน"""
    ed = lambda n: n.split("__")[0].rsplit(".", 1)[1]  # noqa: E731
    left, got, seen = list(news), [], set()
    while (room := TEST - sum(len(s) for _, s in got)) > 0:
        fit = [x for x in left if len(x[1]) <= room and (room - len(x[1]) != 1 or any(len(y[1]) == 1 for y in left if y is not x))]
        if not fit: break
        best = max(fit, key=lambda x: len({ed(n) for n, _ in x[1]} - seen))
        got.append(best); left.remove(best); seen |= {ed(n) for n, _ in best[1]}
    return got, left


def fill():
    news, short, done = sets()
    test, rest = ([], news) if done else pick_test(news)
    for row, part in (("ก", test), ("ข", rest)):
        c = collections.Counter(n.split("__")[0].rsplit(".", 1)[1] for _, s in part for n, _ in s)
        print("แถว", row, len(part), "ข่าว", sum(c.values()), "ชิ้น", dict(c))
    print("ยังไม่ครบภาษา ไม่ใส่:", short, "· ใส่ไปแล้วก่อนหน้า", len(done))
    if not GO:
        return print("ดูอย่างเดียว (ใส่ --go)")
    for k, part in ((1, test), (2, rest)):
        pieces = []
        for t, s in part:
            for name, files in s:
                files.pop("จับคู่.json", None)  # ใบบันทึกของ 4.2 กล่องประกอบไม่ได้อ่าน · ไฟล์ที่เหลืออยู่ในคลังแล้วทุกไฟล์ ไม่ต้องอัปโหลด
                for n, c in files.items():  # บทแปลที่ กู้บทแปล.py ทำขึ้นใหม่ ยังไม่มีในคลัง
                    if (H / "กู้บทแปล" / t / Path(n).name).exists(): call_raw(f"/api/tool/blobs/{sha(c)}", c)
                pieces.append({"items": [{"name": n, "sha256": sha(c), "size": len(c)} for n, c in files.items()], "data": {"folder": name}})
        if pieces:
            print("ใส่แถว", k, call("POST", f"/api/flows/{NEW}/inbox/import", {"inbox": f"t_in{k}", "pieces": pieces, "label": "ซ่อมจากเฝ้า 5 · 4.5"}))
            done |= {t for t, _ in part}; DONE.write_text(json.dumps(sorted(done)), encoding="utf-8")


{"สร้าง": make, "ใส่": fill}.get(mode, lambda: print(__doc__))()
