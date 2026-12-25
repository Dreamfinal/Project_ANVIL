"""ข่าวที่ 4.1ข ทิ้งเพราะ "ไม่ถึงคนไทย (ถึง: คนหรือหน่วยงานในประเทศอื่นเท่านั้น)" → เฝ้า 2 v2 (คุณTop 17 ธ.ค. 2569 "กู้")
ตัดสินใหม่ด้วยเกณฑ์รุ่นใหม่จากคำตอบเดิมของ AI · เรื่องเดียวกันเลือกข่าวเดียว (DUP) · ไม่มีที่มา = ยังตกตามเกณฑ์ · python กู้ข่าวต่างประเทศ.py [--go]"""
import hashlib, json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, blob, files, uniq
OLD = "ไม่ถึงคนไทยจำนวนมากหรือนักลงทุนไทย (ถึง: คนหรือหน่วยงานในประเทศอื่นเท่านั้น)"; GO = "--go" in sys.argv
DUP = {**{c: "ค่าธรรมเนียม BBC (เก็บ cba5f58fb1)" for c in "c2e1283262 a3e244d230 ebe0d0f54c a1e0e94538 eef04e5a8c 6a2f7f633b".split()},
       **{c: "ยกเลิกชดเชยสินเชื่อรถ FCA (เก็บ 98acf55dfa)" for c in "01a02b89d3 df98f028c0 7d7c9c6a94".split()},
       **{c: "ดีลการค้าสหรัฐกับอินเดีย/เวียดนาม (เก็บ e2b2bdf4cc c0128d37fd)" for c in "4a55fbee58 dd9d2cbeba".split()},
       **{c: "ค่าเหยียบแผ่นดินไทย 450 บาท (เก็บ 22394ab965)" for c in "397b5f0f95 1d4a0cde4e".split()},
       "de37f8b5c0": "ออสเตรเลียขายทอง (เก็บ dac1554ba7)", "1b1d8ae96a": "ครูสวีเดน (เก็บ 210dfcead9)", "d0333adc26": "อิตาลีกับโซเชียลของเด็ก (เก็บ 7ba4c0edab)",
       "6b9445724c": "อิสราเอลเวสต์แบงก์ (เก็บ ae612bb68b)", "c63cffa54e": "Databricks (มีรออยู่ในเฝ้า 4 แล้ว f971861ac3)"}
WHY = "คุณTop สั่งกู้ 17 ธ.ค. 2569: ทำข่าวให้ทุกคนอ่าน ไม่ใช่แค่คนไทย · เดิมทิ้งเพราะเป็นเรื่องของคนประเทศอื่น"


def call(m, p, b, ct="application/json"):
    try: return json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=b, headers={"Content-Type": ct}), timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


pieces, n, skip = [], 0, {"ซ้ำ": 0, "ไม่มีที่มา": 0, "เคยเข้าเฝ้า 2": 0}
for p in uniq(DB[1], "b_v2w1_41b", "p_nv_cut"):
    k = json.loads(next(iter(files(p, "^_คัดข่าว").values()))); c = k["ข่าว"]; moves = k["News Value"]["ผลกระทบ"]["การขยับ"]
    if not k["เหตุผลบัตรคิว"].startswith("การขยับ") or not any(m.get("ไม่นับเพราะ") == OLD for m in moves): continue
    n += 1
    if c in DUP: skip["ซ้ำ"] += 1; continue
    if not k["มีที่มา"]["มี"]: skip["ไม่มีที่มา"] += 1; continue
    if DB[2].packets.find_one({"data.folder": c}) or DB[2].client.anvil.factory_inbox.find_one({"flow": "เฝ้า 2 ตั้งประเด็น v2", "data.folder": c}): skip["เคยเข้าเฝ้า 2"] += 1; continue
    old_why = k["เหตุผลบัตรคิว"]; nv = k["News Value"]; more = sum(nv[x]["มี"] for x in ("ทันเวลา", "โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน")); hot = nv["กระแส"]["มี"]
    for m in moves:
        if m.get("ไม่นับเพราะ") == OLD: m["ไม่นับเพราะ"] = ""
    nv["ผลกระทบ"]["มี"] = True; card = "คิวก" if hot or more >= 3 else "คิวข"
    q = {("คิวก", True): "QA1 · คิวก ติดกระแส", ("คิวก", False): "QA2 · คิวก"}.get((card, hot), "QB2 · คิวข")
    k.update({"ผ่าน": True, "บัตรคิว": card, "คิว": q, "เหตุผลบัตรคิว": WHY}); items = []
    for i in p["items"]:
        if i["name"].startswith(("_data-", "_ป้ายข่าว-")): continue
        if i["name"] == f"_คัดข่าว-{c}.json": b = (json.dumps(k, ensure_ascii=False, indent=2) + "\n").encode()
        elif i["name"].startswith("ใบคะแนนข่าว-"):
            t = blob(i["sha256"]); a = f"- บัตรคิว: **ทิ้ง** · {old_why}"; assert t.count(a) == 1, (c, t[:400]); b = t.replace(a, f"- บัตรคิว: **{card}** · {WHY}").encode()
        else: items.append({x: i[x] for x in ("name", "sha256", "size")}); continue
        h = hashlib.sha256(b).hexdigest()
        if GO: call("PUT", f"/api/blobs/{h}", b, "application/octet-stream")
        items.append({"name": i["name"], "sha256": h, "size": len(b)})
    pieces.append({"items": items, "data": {"folder": c, "values": {**p["data"]["values"], "คิว": q}}})
print("เข้าเกณฑ์", n, "· ไม่ส่ง", skip, "· ส่ง", len(pieces))
if GO and pieces: print(call("POST", f"/api/flows/{urllib.parse.quote('เฝ้า 2 ตั้งประเด็น v2')}/inbox/import", json.dumps({"inbox": "t_v2_in_w2", "pieces": pieces, "label": "กู้ข่าวต่างประเทศ 17 ธ.ค."}, ensure_ascii=False).encode()))
