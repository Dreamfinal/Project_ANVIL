"""พิสูจน์ข่าวใหม่ ขั้น 3 (ครึ่งแรก): ป้อนข่าวดิบของชุดหนึ่งเข้า "แล็บผัง เฝ้า 1" (รุ่น 2.7 แช่แข็ง) แล้ว ▶ หนึ่งรอบ (10 ธ.ค. 2569)

ลอกวิธีจาก work/เฝ้า1_ด่านประตู_6ธค/แล็บ/ชุด147.py (โหมด "รัน") ทุกขั้น เพิ่มด่านก่อนรัน:
  1. ผังแล็บตรงกับ แช่แข็ง_v2.7/ผังแล็บ_v2.7.json ทุกกล่อง (ไม่นับตำแหน่ง) และทุกท่อ · ไม่ตรง = หยุด (ล็อกกติกา ก9)
  2. ช่องรับแล็บว่าง · ไม่มีรอบที่ยังวิ่งอยู่ในแล็บ · ตู้ปิดช่องออก (ไม่ส่งต่อเอง)
  3. ชุดนี้ยังไม่เคยรัน (มี เฝ้า1/run.txt แล้ว = หยุด · ชุดนี้รันได้ครั้งเดียว)
แล้ว: ล้างความจำแล็บ (ถัง + 2 Note แบบเดียวกับ 147) · นำเข้าทุกชิ้นที่ไม่ถูกตัดซ้ำชั้น 1 · ▶ Luna high · ห้ามช่วยกลางทาง

  python รันแล็บเฝ้า1.py ชุด1          ดูอย่างเดียว (ตรวจด่านทั้งหมด)
  python รันแล็บเฝ้า1.py ชุด1 --go     รันจริง
รัน: cd work/เฝ้า3_ต้นไม้_8ธค/พิสูจน์ข่าวใหม่/สคริปต์ && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe รันแล็บเฝ้า1.py ชุด1
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parent
FROZEN = H.parents[2] / "เฝ้า1_ด่านประตู_6ธค" / "แช่แข็ง_v2.7" / "ผังแล็บ_v2.7.json"
API = "http://127.0.0.1:8790"
LAB = "แล็บผัง เฝ้า 1"
IN1, CAB = "t_lab1_in", "t_v2w1_cab"
BUCKET = "แล็บ · สาย v2 ข่าวเข้าคัด"
LAB_NOTES = ("ข่าวที่ส่งต่อแล้ว v2", "ผลคัดข่าว v2")
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
LAYOUT_ONLY = {"x", "y", "w", "h", "position", "size", "width", "height", "collapsed"}
q = urllib.parse.quote


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}")


def same(a, b):
    return json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)


def edge_key(e):
    return (json.dumps(e.get("source") or e.get("from"), sort_keys=True, ensure_ascii=False),
            json.dumps(e.get("target") or e.get("to"), sort_keys=True, ensure_ascii=False))


def check_version(flow):
    """ด่าน 1: ทุกกล่องและทุกท่อเท่ารุ่น 2.7 ที่แช่แข็ง · ตู้ต่างได้แค่ช่อง open (สคริปต์ปิดเองก่อนรัน)"""
    frozen = json.loads(FROZEN.read_text(encoding="utf-8"))
    lab = {n["id"]: n for n in flow["nodes"]}
    bad = []
    for n in frozen["nodes"]:
        m = lab.get(n["id"])
        if m is None:
            bad.append(f"ไม่มีกล่อง {n['id']}")
            continue
        for k in set(n) | set(m):
            if k in LAYOUT_ONLY:
                continue
            a, b = n.get(k), m.get(k)
            if k == "gate" and n["id"] == CAB:
                a, b = {**(a or {}), "open": None}, {**(b or {}), "open": None}
            if not same(a, b):
                bad.append(f"{n['id']} ({n.get('label')}) ช่อง {k} ไม่ตรง")
    extra = set(lab) - {n["id"] for n in frozen["nodes"]}
    if extra:
        bad.append(f"มีกล่องเกิน {sorted(extra)}")
    if set(map(edge_key, frozen["edges"])) != set(map(edge_key, flow["edges"])):
        bad.append("ท่อไม่ตรงกับรุ่น 2.7")
    return bad


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit(__doc__)
batch = args[0]
S = ROOT / batch
OUT = S / "เฝ้า1"
pieces = [p for p in json.loads((S / "pieces.json").read_text(encoding="utf-8")) if not p.get("ตัดเพราะ")]
print(f"{batch}: {len(pieces)} ข่าว (หลังตัดซ้ำชั้น 1) → {LAB}")

d = call("GET", f"/api/flows/{q(LAB)}")
flow = d.get("flow", d)
bad = check_version(flow)
if bad:
    sys.exit("หยุด: แล็บไม่ตรงรุ่น 2.7\n  " + "\n  ".join(bad))
print("ด่าน 1 ผ่าน: ผังแล็บตรงรุ่น 2.7 ทุกกล่องทุกท่อ")

waiting = call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]
if waiting:
    sys.exit(f"หยุด: ช่องรับแล็บมีของรออยู่ {waiting}")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": LAB})["db"]]
# สถานะรอบไม่ได้เก็บไว้ในรอบ ANVIL คิดจากสถานะงาน (server/anvil/queue.py) · งานที่ยังไม่ DONE/FAILED/DEAD = ยังวิ่ง
live = db.jobs.count_documents({"status": {"$nin": ["DONE", "FAILED", "DEAD"]}})
if live:
    sys.exit(f"หยุด: มีงานที่ยังไม่จบในแล็บ {live} งาน")
print("ด่าน 2 ผ่าน: ช่องรับว่าง · ไม่มีรอบค้าง")

if (OUT / "run.txt").exists():
    sys.exit(f"หยุด: {batch} รันแล็บเฝ้า 1 ไปแล้ว ({(OUT / 'run.txt').read_text(encoding='utf-8').strip()}) · ชุดหนึ่งรันได้ครั้งเดียว")
print("ด่าน 3 ผ่าน: ชุดนี้ยังไม่เคยรัน")

if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
print("ล้างถัง", BUCKET, call("POST", f"/api/memory/{q(BUCKET)}/delete", {"all": True}))
notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(LAB)}/notes")["notes"]}
for name in LAB_NOTES:
    n = notes[name]
    head = "\n".join(ln for ln in n["text"].splitlines() if not ln.startswith("- ")).rstrip() + "\n"
    call("PUT", f"/api/flows/{q(LAB)}/notes/{n['id']}", {"text": head})
    print("ล้าง Note", name)
cab = next(n for n in flow["nodes"] if n["id"] == CAB)
if cab["gate"].get("open") is not False:
    cab["gate"]["open"] = False  # วัดเฝ้า 1 อย่างเดียว ไม่ส่งต่อแล็บเฝ้า 2 เอง (ส่งต่อด้วยสคริปต์ทีหลัง)
    call("PUT", f"/api/flows/{q(LAB)}", d)
    print("ปิดช่องออกของตู้ในแล็บเฝ้า 1")
items = [{"items": p["items"], "data": p["data"]} for p in pieces]
print("นำเข้า", call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN1, "pieces": items, "label": f"พิสูจน์ข่าวใหม่ {batch}"}))
r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
rid = r.get("run_id")
OUT.mkdir(exist_ok=True)
(OUT / "run.txt").write_text(str(rid), encoding="utf-8")
print("▶", LAB, rid)
