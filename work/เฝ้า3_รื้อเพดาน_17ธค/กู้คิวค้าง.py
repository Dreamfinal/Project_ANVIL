"""ต้นไม้ที่ชนเพดานและยังมีคำถามค้าง → ช่อง "รับ · ต้นไม้ที่กู้" ของเฝ้า 3 v2 · ใช้ชิ้นที่เข้า 5.3ง ครั้งสุดท้าย (สมุดครบทุกรอบ)
ติดเครื่องหมายว่าลำต้นและกิ่งที่มีอยู่ส่งไปเขียนแล้ว จึงออกเฉพาะกิ่งใหม่ · ส่งแล้วจดใน กู้แล้ว.json · python กู้คิวค้าง.py [--go]"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, blob
GO = "--go" in sys.argv; F = urllib.parse.quote("เฝ้า 3 เจาะข้อมูล v2"); DONE = H / "กู้แล้ว.json"; did = json.loads(DONE.read_text(encoding="utf-8")) if DONE.exists() else {}


def call(m, p, b, ct="application/json"):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=b, headers={"Content-Type": ct}), timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


last = {}
for j in DB[3].jobs.find({"box": "b_v2w3_53grow", "status": "DONE"}).sort("created_at", 1):
    p = DB[3].packets.find_one({"_id": sum(j["inputs"].values(), [])[0]}); last[p["data"]["folder"]] = (j, p)
pieces, codes, qs = [], [], 0
for c, (j, p) in last.items():
    book_i = next(i for i in p["items"] if i["name"] == f"_ต้นไม้-{c}.เดิม"); b = json.loads(blob(book_i["sha256"]))
    out = DB[3].packets.find_one({"origin.job": j["_id"]}); end = out and json.loads(blob(next(i for i in out["items"] if i["name"] == f"_ต้นไม้-{c}.เดิม")["sha256"]))
    if c in did or not end or not end["คิว"] or not any("ครบเบรก" in x or "ใกล้เต็ม" in x for x in end["บันทึก"]): continue
    if not DB[4].packets.find_one({"origin.box": "t_v2_in_w4", "data.folder": c}): print("ยังไม่ถึงเฝ้า 4 ข้ามไปก่อน", c); continue
    b["ส่งแล้ว"], b["ชุด"] = [x["รหัส"] for x in b["แถว"]], 1; b["บันทึก"].append("17 ธ.ค. กู้ต้นไม้ที่ชนเพดาน · กิ่งที่มีอยู่ส่งไปเขียนแล้ว")
    raw = (json.dumps(b, ensure_ascii=False, indent=1) + "\n").encode(); h = hashlib.sha256(raw).hexdigest(); qs += len(end["คิว"])
    if GO: call("PUT", f"/api/blobs/{h}", raw, "application/octet-stream")
    items = [{"name": book_i["name"], "sha256": h, "size": len(raw)}] + [{k: i[k] for k in ("name", "sha256", "size")} for i in p["items"] if i["name"] != book_i["name"] and not i["name"].startswith("_data-")]
    pieces.append({"items": items, "data": {k: v for k, v in p["data"].items() if k in ("folder", "values")}}); codes.append(c)
print("ต้นไม้", len(codes), "คำถามค้าง", qs, codes)
if not GO or not pieces: sys.exit(0)
print(call("POST", f"/api/flows/{F}/inbox/import", json.dumps({"inbox": "t_v2w3_rescue", "pieces": pieces, "label": "กู้ต้นไม้ที่ชนเพดาน 17 ธ.ค."}, ensure_ascii=False).encode()))
DONE.write_text(json.dumps({**did, **{c: last[c][0]["_id"] for c in codes}}, ensure_ascii=False, indent=1), encoding="utf-8")
