"""พิสูจน์ข่าวใหม่ ขั้น 3 (ครึ่งหลัง): ส่งข่าวที่แล็บเฝ้า 1 ส่งเข้าตู้ ไปแล็บเฝ้า 2 (หัวหน้ารุ่น 3 แช่แข็ง) แล้ว ▶ หนึ่งรอบ (10 ธ.ค. 2569)

ลอกวิธีจาก work/เฝ้า2_ด่านขนาด_6ธค/แล็บ/ชุด41.py + รันชุด41.py:
  หยิบ: อ่านฐานข้อมูล "แล็บผัง เฝ้า 1" อย่างเดียว · ชิ้นที่ 4.1ค ส่งทาง "ไม่ซ้ำ" (p_v2w1_41c_new) ของรอบใน <ชุด>/เฝ้า1/run.txt
        ข่าวละ 1 ชิ้น (ในฐานข้อมูลมีชิ้นที่ออกจากกล่อง + สำเนาที่ตู้เก็บ · สคริปต์เช็กว่าไฟล์ตรงกัน) · เช็ก sha ทุกไฟล์
        เซฟ <ชุด>/เฝ้า2/pieces.json · <ชุด>/เฝ้า2/ชิ้น/<รหัสข่าว>/<ไฟล์>
  รัน:  ด่านก่อนรัน แล้วนำเข้าช่องรับ t_v2_in_w2 · ▶ Luna high · ห้ามช่วยกลางทาง
        1. ผังแล็บเฝ้า 2 ตรง เฝ้า2_ด่านขนาด_6ธค/แช่แข็ง/ผังแล็บ.json ทุกกล่อง (ไม่นับตำแหน่ง) ทุกท่อ (ล็อกกติกา ก9)
        2. เกตส่งไปแค่แล็บเฝ้า 3 · ช่องรับแล็บเฝ้า 3 ปิดการเริ่มเอง (ใบงานรอในช่องรับ ไม่ไหลไปเจาะ)
        3. ช่องรับแล็บเฝ้า 2 ว่าง · ไม่มีงานค้างในแล็บเฝ้า 2 · จดจำนวนที่รออยู่ในช่องรับแล็บเฝ้า 3 ก่อนรัน
        4. ชุดนี้ยังไม่เคยรันเฝ้า 2 (ชุดหนึ่งรันได้ครั้งเดียว)

  python รันแล็บเฝ้า2.py ชุด1 หยิบ
  python รันแล็บเฝ้า2.py ชุด1 รัน [--go]
รัน: cd work/เฝ้า3_ต้นไม้_8ธค/พิสูจน์ข่าวใหม่/สคริปต์ && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe รันแล็บเฝ้า2.py …
"""
import gzip
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
FROZEN = H.parents[2] / "เฝ้า2_ด่านขนาด_6ธค" / "แช่แข็ง" / "ผังแล็บ.json"
API = "http://127.0.0.1:8790"
L1, L2, L3 = "แล็บผัง เฝ้า 1", "แล็บไม้บรรทัด เฝ้า 2", "แล็บไม้บรรทัด เฝ้า 3"
IN2, IN3 = "t_v2_in_w2", "t_v2_in_w3"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
LAYOUT_ONLY = {"x", "y", "w", "h", "position", "size", "width", "height", "collapsed"}
q = urllib.parse.quote
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}")


def blob(sha):
    with urllib.request.urlopen(f"{API}/api/blobs/{sha}", timeout=60) as r:
        b = r.read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha, f"ไฟล์ {sha[:10]} ที่ได้ไม่ตรงรหัส"
    return b


def factory_db(c, name):
    return c[c["anvil"].factory_dbs.find_one({"name": name})["db"]]


def same(a, b):
    return json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)


def edge_key(e):
    return (json.dumps(e.get("source") or e.get("from"), sort_keys=True, ensure_ascii=False),
            json.dumps(e.get("target") or e.get("to"), sort_keys=True, ensure_ascii=False))


def check_version(flow):
    frozen = J(FROZEN)
    lab = {n["id"]: n for n in flow["nodes"]}
    bad = []
    for n in frozen["nodes"]:
        m = lab.get(n["id"])
        if m is None:
            bad.append(f"ไม่มีกล่อง {n['id']}")
            continue
        bad += [f"{n['id']} ({n.get('label')}) ช่อง {k} ไม่ตรง" for k in set(n) | set(m)
                if k not in LAYOUT_ONLY and not same(n.get(k), m.get(k))]
    extra = set(lab) - {n["id"] for n in frozen["nodes"]}
    if extra:
        bad.append(f"มีกล่องเกิน {sorted(extra)}")
    if set(map(edge_key, frozen["edges"])) != set(map(edge_key, flow["edges"])):
        bad.append("ท่อไม่ตรงกับรุ่นแช่แข็ง")
    return bad


def files_of(p):
    return sorted((i["name"], i["sha256"]) for i in p["items"])


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(args) < 2:
    sys.exit(__doc__)
batch, mode = args[0], args[1]
S = H.parent / batch
OUT = S / "เฝ้า2"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")

if mode == "หยิบ":
    if (OUT / "pieces.json").exists():
        sys.exit(f"หยิบไปแล้ว ({OUT / 'pieces.json'}) · ห้ามหยิบซ้ำ")
    rid = (S / "เฝ้า1" / "run.txt").read_text(encoding="utf-8").strip()
    st = call("GET", f"/api/runs/{rid}")
    if st.get("state") != "finished":
        sys.exit(f"หยุด: รอบแล็บเฝ้า 1 ยังไม่จบ ({st.get('state')})")
    db1 = factory_db(c, L1)
    by_news = {}
    for p in db1.packets.find({"run_id": rid, "origin.box": "b_v2w1_41c", "origin.port": "p_v2w1_41c_new"}):
        by_news.setdefault(p["data"]["folder"], []).append(p)
    pieces = []
    for k, ps in sorted(by_news.items()):
        if len({json.dumps(files_of(x)) for x in ps}) != 1:
            sys.exit(f"ข่าว {k}: ชิ้นที่ออกจาก 4.1ค ไฟล์ไม่ตรงกัน หยุดดูก่อน")
        p = ps[0]
        d = OUT / "ชิ้น" / k
        d.mkdir(parents=True, exist_ok=True)
        for name, sha in files_of(p):
            (d / name).write_bytes(blob(sha))
        pieces.append({"items": [{"name": i["name"], "sha256": i["sha256"], "size": i["size"]} for i in p["items"]], "data": p["data"]})
    (OUT / "pieces.json").write_text(json.dumps(pieces, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"รอบ {rid}: 4.1ค ส่งเข้าตู้ {len(pieces)} ข่าว · {sum(len(x['items']) for x in pieces)} ไฟล์ (เช็ก sha ครบ) → {OUT / 'pieces.json'}")

elif mode == "รัน":
    pieces = J(OUT / "pieces.json")
    if (OUT / "run.txt").exists():
        sys.exit(f"หยุด: {batch} รันแล็บเฝ้า 2 ไปแล้ว ({(OUT / 'run.txt').read_text(encoding='utf-8').strip()})")
    d2, d3 = call("GET", f"/api/flows/{q(L2)}"), call("GET", f"/api/flows/{q(L3)}")
    d2, d3 = d2.get("flow", d2), d3.get("flow", d3)
    bad = check_version(d2)
    if bad:
        sys.exit("หยุด: แล็บเฝ้า 2 ไม่ตรงรุ่นแช่แข็ง\n  " + "\n  ".join(bad))
    print("ด่าน 1 ผ่าน: ผังแล็บเฝ้า 2 ตรงรุ่นแช่แข็งทุกกล่องทุกท่อ")
    sends = {(n.get("gate") or {}).get("factory") for n in d2["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    if sends != {L3}:
        sys.exit(f"หยุด: แล็บเฝ้า 2 ส่งไปที่ {sends} ไม่ใช่แค่ {L3}")
    if next(n for n in d3["nodes"] if n["id"] == IN3)["gate"].get("autostart"):
        sys.exit("หยุด: ช่องรับแล็บเฝ้า 3 เปิดการเริ่มเองอยู่ ใบงานจะไหลไปเจาะต่อ")
    print("ด่าน 2 ผ่าน: ส่งได้แค่แล็บเฝ้า 3 · ช่องรับแล็บเฝ้า 3 ไม่เริ่มเอง")
    if call("GET", f"/api/flows/{q(L2)}/inbox")["waiting"]:
        sys.exit("หยุด: ช่องรับแล็บเฝ้า 2 มีของรออยู่แล้ว")
    # งาน HELD ของรอบที่ถูกหยุดแล้ว (state stopped) ไม่วิ่งต่อเอง · แล็บนี้มี 2 งานจากรอบ 6 ธ.ค. ค้างอยู่ตลอดรอบชุด 41
    live = [j for j in factory_db(c, L2).jobs.find({"status": {"$nin": ["DONE", "FAILED", "DEAD"]}}, {"run_id": 1, "status": 1})
            if not (j["status"] == "HELD" and call("GET", f"/api/runs/{j['run_id']}").get("state") == "stopped")]
    if live:
        sys.exit(f"หยุด: มีงานที่ยังไม่จบในแล็บเฝ้า 2 {len(live)} งาน")
    w3 = call("GET", f"/api/flows/{q(L3)}/inbox")["waiting"]
    print(f"ด่าน 3 ผ่าน: ช่องรับแล็บเฝ้า 2 ว่าง · ไม่มีงานค้าง · ช่องรับแล็บเฝ้า 3 รออยู่ก่อนรัน {w3}")
    print(f"{batch}: {len(pieces)} ข่าว → {L2}")
    if "--go" not in sys.argv:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    print("นำเข้า", call("POST", f"/api/flows/{q(L2)}/inbox/import", {"inbox": IN2, "pieces": pieces, "label": f"พิสูจน์ข่าวใหม่ {batch}"}))
    r = call("POST", "/api/runs", {"flow": L2, "inbox": True, "ai": LUNA})
    rid = r.get("run_id") or r.get("id")
    (OUT / "run.txt").write_text(f"{rid}\n", encoding="utf-8")
    (OUT / "ช่องรับเฝ้า3_ก่อนรัน.json").write_text(json.dumps(w3, ensure_ascii=False), encoding="utf-8")
    print("▶", L2, rid)
else:
    sys.exit(__doc__)
