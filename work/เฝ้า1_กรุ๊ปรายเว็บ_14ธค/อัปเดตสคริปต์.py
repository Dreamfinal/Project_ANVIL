"""เฝ้า 1 · เอาสคริปต์ใน กล่อง/ ไปใส่กล่องของกรุ๊ปรายเว็บในโรงงาน (เฉพาะกล่องที่สคริปต์ไม่ตรง) · ไม่แตะอย่างอื่น
python อัปเดตสคริปต์.py = ดูอย่างเดียว · --go = สำรองแล้วใส่ · --คืน <ไฟล์สำรอง> = ใส่ของในไฟล์สำรองคืน
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่องที่จะแก้ หรือกล่องถูกแก้จากหน้าจอหลังสคริปต์ชุดนี้ใส่ครั้งล่าสุด"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from สร้างไฟล์ import build  # noqa: E402

API, QF, CID = "http://127.0.0.1:8790", urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง"), "claude-site-scripts"
REC = H / "สร้างแล้ว.json"
GO, BACK = "--go" in sys.argv, sys.argv[sys.argv.index("--คืน") + 1] if "--คืน" in sys.argv else None


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


rec, sites = json.loads(REC.read_text(encoding="utf-8")), build()
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=30")
for x in rs if isinstance(rs, list) else rs["runs"]:
    if call("GET", f"/api/runs/{x['run_id']}")["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยังทำงานอยู่ · รอให้จบก่อน")
r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
N = {n["id"]: n for n in r0["doc"]["nodes"]}
old = json.loads(Path(BACK).read_text(encoding="utf-8")) if BACK else None
todo, bad = [], []
for slug, s in rec["sites"].items():
    for src, f in (("b_p85y4w63d", "ดูรายชื่อ"), ("b_xu84tk63d", "ทำใบข่าว")):
        aid = s["agents"][src]["id"]
        n = next(x for x in N.values() if ((x.get("executor") or {}).get("agent") or {}).get("id") == aid)
        ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
        if old:
            d = old["agents"].get(aid)
            if d is None:
                continue
        else:
            name = f"{f} {sites[slug]['name']}.py"
            b = (H / "กล่อง" / slug / name).read_bytes()
            d = {**ag["def"], "scripts": [{"name": name, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b)}], "main": name}
            if d == ag["def"]:
                continue
            if GO:
                call("PUT", f"/api/blobs/{d['scripts'][0]['sha256']}", raw=b)
        if not old and not (ag["rev"] == s["agents"][src]["rev"] == n["executor"]["agent"]["rev"]):
            bad.append(f"{n['label']}: ถูกแก้หลังใส่ครั้งล่าสุด")
        if [k for k in r0["locks"] if k.get("key") == n["id"]]:
            bad.append(f"{n['label']}: มีคนเปิดตั้งค่าอยู่")
        todo.append((s["agents"][src], n, ag, d))
        print("จะใส่:", n["label"], ag["def"]["scripts"][0]["sha256"][:10], "→", d["scripts"][0]["sha256"][:10])
print("ติดปัญหา:", bad or "ไม่มี")
if not GO:
    sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
if bad or not todo:
    sys.exit("ไม่ทำ" if bad else "ไม่มีอะไรต้องแก้")
bak = H / "สำรอง" / f"สคริปต์_{datetime.now():%Y%m%d-%H%M%S}.json"
bak.parent.mkdir(exist_ok=True)
bak.write_text(json.dumps({"agents": {a["id"]: a["def"] for _, _, a, _ in todo}}, ensure_ascii=False, indent=1), encoding="utf-8")
ops = []
for mine, n, ag, d in todo:
    a = call("PUT", f"/api/flows/{QF}/agents/{ag['id']}", {"def": d, "base": ag["rev"]})
    a = a.get("agent", a)
    mine.update(name=a["name"], rev=a["rev"])
    ops.append({"k": "node", "id": n["id"], "set": {"executor": {**d, "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}}})
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· flush", call("POST", f"/api/live/{QF}/flush", {}))
REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
now = {n["id"]: n for n in call("GET", f"/api/flows/{QF}")["nodes"]}
touched = {o["id"]: o["set"]["executor"] for o in ops}
print("ใส่ครบ:", all(now[k]["executor"] == v for k, v in touched.items()), f"({len(touched)} กล่อง) · กล่องอื่นไม่เปลี่ยน:",
      all(now.get(k) == v for k, v in N.items() if k not in touched), "· ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
print("ย้อนกลับ: python อัปเดตสคริปต์.py --คืน", f'"{bak}"', "--go")
