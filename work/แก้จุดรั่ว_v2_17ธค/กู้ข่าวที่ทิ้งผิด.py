"""ข่าวที่ 4.1ข ทิ้งเพราะช่อง "มีที่มา" ว่าง ทั้งที่นโยบายตอบ เก็บ และมีราคาขยับเกิน 2% ในวันเดียว (คุณTop 17 ธ.ค. "กู้ข่าวที่ควรผ่านมาด้วย")
แก้เฉพาะบัตรคิว พร้อมเขียนว่าใครสั่ง · ตัวข่าวตรงทุกไบต์ · ส่งเข้าช่องรับเฝ้า 2 v2 · python กู้ข่าวที่ทิ้งผิด.py [--go]"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, blob, g
CODES = ["071924b529", "7cfcd524f4", "61024fdebc"]  # REIT สิงคโปร์ · หุ้นโซล · ทองแดง
WHY = "คุณTop สั่งกู้ 17 ธ.ค. 2569: นโยบายตอบ เก็บ และราคาขยับเกิน 2% ในวันเดียว · เดิมทิ้งเพราะช่อง มีที่มา ว่าง"
API = "http://127.0.0.1:8790"; Q = urllib.parse.quote("เฝ้า 2 ตั้งประเด็น v2"); GO = "--go" in sys.argv


def call(m, p, b, ct="application/json"):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request(API + p, method=m, data=b, headers={"Content-Type": ct}), timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


pieces = []
for c in CODES:
    if DB[2].packets.find_one({"data.folder": c}): sys.exit(f"{c} เคยเข้าเฝ้า 2 แล้ว ไม่ส่งซ้ำ")
    p = DB[1].packets.find_one({"origin.box": "b_v2w1_41b", "origin.port": "p_nv_cut", "data.folder": c}); items = []
    for i in p["items"]:
        if i["name"].startswith(("_data-", "_ป้ายข่าว-")): continue
        if i["name"] == f"_คัดข่าว-{c}.json":
            k = json.loads(blob(i["sha256"])); assert k["นโยบาย"]["ผล"] == "เก็บ" and k["เหตุผลบัตรคิว"] == "ข่าวไม่บอกว่าข้อมูลมาจากใคร", c
            k.update({"ผ่าน": True, "บัตรคิว": "คิวข", "คิว": "QB2 · คิวข", "เหตุผลบัตรคิว": WHY}); b = (json.dumps(k, ensure_ascii=False, indent=2) + "\n").encode()
        elif i["name"].startswith("ใบคะแนนข่าว-"):
            t = blob(i["sha256"]); old = "- บัตรคิว: **ทิ้ง** · ข่าวไม่บอกว่าข้อมูลมาจากใคร"; assert t.count(old) == 1, t[:400]
            b = t.replace(old, f"- บัตรคิว: **คิวข** · {WHY}").encode()
        else: items.append({k: i[k] for k in ("name", "sha256", "size")}); continue
        h = hashlib.sha256(b).hexdigest()
        if GO: call("PUT", f"/api/blobs/{h}", b, "application/octet-stream")
        items.append({"name": i["name"], "sha256": h, "size": len(b)})
    v = {**p["data"]["values"], "คิว": "QB2 · คิวข"}; print(c, v["title"], [x["name"] for x in items])
    pieces.append({"items": items, "data": {"folder": c, "values": v}})
if not GO: sys.exit("ดูอย่างเดียว")
print(call("POST", f"/api/flows/{Q}/inbox/import", json.dumps({"inbox": "t_v2_in_w2", "pieces": pieces, "label": "กู้ข่าวที่ทิ้งผิด 17 ธ.ค."}, ensure_ascii=False).encode()))
