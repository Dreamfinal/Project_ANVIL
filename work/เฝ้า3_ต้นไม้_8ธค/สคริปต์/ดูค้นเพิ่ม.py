"""แผนแก้ลำต้น 5 ขั้น 1: ดูทีละชิ้นว่ารอบค้นเพิ่มได้อะไร (อ่านฐานข้อมูลอย่างเดียว) · python ดูค้นเพิ่ม.py <ชื่อรอบ> …
ต่อชิ้น: ด่านครั้งแรก · แหล่งใหม่ของนักค้นรอบสอง (ดึงได้ไหม) · ข้อใหม่ของคนยกคำ · ด่านครั้งที่สอง"""
import gzip, hashlib, json, sys, urllib.request
from pathlib import Path
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
R = Path(__file__).resolve().parent.parent / "ผล"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def doc(p, pre):
    it = next((i for i in p["items"] if i["name"].rsplit("/", 1)[-1].startswith(pre) and "แนบจากงานก่อน" not in i["name"]), None)
    return json.loads(blob(it["sha256"])) if it else None


for rnd in sys.argv[1:]:
    rid = (R / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
    print(f"\n# {rnd} ({rid})")
    by = {}
    for p in db.packets.find({"run_id": rid}).sort([("created_at", 1), ("_id", 1)]):
        by.setdefault(str((p.get("data") or {}).get("folder", "")).split("/")[0], []).append(p)
    for k, ps in by.items():
        if not k:
            continue
        print(f"\n## {k}")
        for p in ps:
            box, port = p["origin"].get("box", ""), p["origin"].get("port", "")
            if box == "b_v2w3_event":
                g = doc(p, "_ด่านเหตุการณ์-") or {}
                print(f"- ด่าน → {port.rsplit('_', 1)[-1]} · ผล {g.get('ผล')} · รหัส {g.get('รหัสข้อ')} · ขาด: {str(g.get('ขาดอะไร') or '')[:160]}")
            elif box.startswith("b_v2w3_dig_"):
                r = doc(p, "_แหล่งลำต้น-") or {}
                more = r.get("ค้นเพิ่ม") or {}
                print(f"- นักค้นรอบสอง → {port.rsplit('_', 1)[-1]} · ใส่มา {more.get('ใส่มา')} · ตัดก่อนดึง {more.get('ตัดก่อนดึง')} · แหล่งใหม่ {more.get('แหล่งใหม่')}")
                for sid, s in (r.get("แหล่ง") or {}).items():
                    if s.get("รอบ") == 2:
                        print(f"    {sid} ได้ · {s.get('url', '')[:90]} · {s.get('ชื่อเอกสาร', '')[:70]}")
                for sid, s in (r.get("ดึงไม่ได้") or {}).items():
                    if s.get("รอบ") == 2 or sid not in (r.get("แหล่ง") or {}):
                        print(f"    {sid} ดึงไม่ได้ · {s.get('url', '')[:90]} · {s.get('เหตุ', '')[:60]}")
                for x in (r.get("ตัดก่อนดึง") or []):
                    print(f"    ตัดก่อนดึง · {str(x)[:150]}")
            elif box == "b_v2w3_quote":
                q = doc(p, "_ข้อเท็จจริงคัด-") or {}
                new = set((q.get("ค้นเพิ่ม") or {}).get("ข้อใหม่") or [])
                print(f"- คนยกคำ → ข้อใหม่ {sorted(new)}")
                for f in q.get("ข้อเท็จจริง") or []:
                    if f.get("รหัส") in new:
                        print(f"    {f.get('รหัส')} [{f.get('หัวข้อ')}] ({f.get('แหล่ง')}) {f.get('ข้อความ', '')[:150]}")
            elif box == "b_v2w3_write":
                print(f"- คนเขียน → {port.rsplit('_', 1)[-1]}")
