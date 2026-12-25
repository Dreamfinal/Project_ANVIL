"""มุมข่าวที่ล้มที่ บก วางโครง เพราะแฟ้มเกิน 600 KB: ย่อด้วยแตกข่าว.py รุ่นใหม่ แล้วนำเข้าช่องรับของเฝ้า 4 ใหม่
เฉพาะชิ้นของงานที่ล้มเท่านั้น (ไม่ใช่ข่าวแม่) · ส่งแล้วจดใน กู้มุมแล้ว.json ไม่ส่งซ้ำ · python กู้มุมที่ล้ม.py <โฟลเดอร์ชั่วคราว> [--go]"""
import hashlib, json, shutil, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent
exec((H / "ทดสอบนอกโรงงาน.py").read_text(encoding="utf-8").split("same = over = 0")[0].split('"""', 2)[2])
DONE = H / "กู้มุมแล้ว.json"; did = json.loads(DONE.read_text(encoding="utf-8")) if DONE.exists() else {}
Q = urllib.parse.quote("เฝ้า 4 เขียน v2"); API = "http://127.0.0.1:8790"


def call(m, p, b, ct="application/json"):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(API + p, method=m, data=b, headers={"Content-Type": ct}), timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


pieces, codes = [], []
for j in DB[4].jobs.find({"box": "b_9fa9rffrk", "status": "FAILED"}).sort("created_at", 1):
    ids = sum(j["inputs"].values(), []); assert len(ids) == 1
    p = DB[4].packets.find_one({"_id": ids[0]}); code = p["data"]["folder"]
    if j["_id"] in did: continue
    s = T / "g"; shutil.rmtree(s, ignore_errors=True); put(s, p["items"])
    out = split(H / "แตกข่าว.py", s, T / "go", code); assert list(out) == [code] and size(out[code]) <= 560, code
    items = []
    for n, b in out[code].items():
        h = hashlib.sha256(b).hexdigest()
        if "--go" in sys.argv: call("PUT", f"/api/blobs/{h}", b, "application/octet-stream")
        items.append({"name": n, "sha256": h, "size": len(b)})
    pieces.append({"items": items, "data": {"folder": code}}); codes.append((j["_id"], code))
print("จะส่ง", len(pieces), [c for _, c in codes])
if "--go" not in sys.argv or not pieces: sys.exit("ดูอย่างเดียว")
r = call("POST", f"/api/flows/{Q}/inbox/import", json.dumps({"inbox": "t_v2_in_w4", "pieces": pieces, "label": "กู้มุมที่แฟ้มเกินงบ 17 ธ.ค."}, ensure_ascii=False).encode())
DONE.write_text(json.dumps({**did, **dict(codes)}, ensure_ascii=False, indent=1), encoding="utf-8"); print(r)
