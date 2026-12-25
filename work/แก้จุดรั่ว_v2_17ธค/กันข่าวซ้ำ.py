"""ข่าวที่รออยู่ในเฝ้า 4 v2 ซึ่งซ้ำกับหน้าเว็บหรือซ้ำกันเอง → สำเนาเข้ากล่อง Backup "ข่าวซ้ำที่กันไว้" แล้วเอาออกจากคิว (คืนได้ด้วยปุ่ม ↩ คืนที่เดิม)
python กันข่าวซ้ำ.py <wait.json> [--go]"""
import json, sys, time, urllib.error, urllib.parse, urllib.request
DUP = {"1ef46fc0cf": "TSMC โรงงานเท็กซัส (เว็บ 2455–2460)", "5e131ed0b6": "Google จ่าย 1 พันล้าน (เว็บ 2550 2552)", "5e132c9b69": "Meta มาตรการวัยรุ่น (172a4a916a ในเฝ้า 5)",
       "64b127fe44": "หุ้น Nvidia ร่วงครึ่ง (เว็บ 2469 2614)", "e7d1c7be37": "ชิป Nvidia ในรถที่ถูกขโมย (เก็บ 5d6958c43d)", "f8616f9faf": "4 รัฐฟ้องบริษัท AI (เก็บ fce018add9)",
       "e7fbbdb039": "Tesla ขอใบอนุญาตแคลิฟอร์เนีย (เว็บ 2592–2602)"}
N = "เฝ้า 4 เขียน v2"; F = urllib.parse.quote(N); BK = "t_v2w4_dupes"


def call(p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, None if b is None else json.dumps(b, ensure_ascii=False).encode(), {"Content-Type": "application/json"})
    try: return json.loads(urllib.request.urlopen(r, timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


hit = []
for b, at in (("b_9fa9rffrk", "b_ja9wjj6e9"), ("b_xplq258e0", "b_9fa9rffrk")):
    for x in call(f"/api/flows/{F}/stock/{b}?waiting=1").get("pieces", []):
        c = next((c for c in DUP if any(c + "." in i["name"] for i in x["items"])), None)
        if c: hit.append((at, x["id"], c)); print(b, x["id"], c, DUP[c])
if len({c for *_, c in hit}) != 7 or len(hit) != 7: sys.exit(f"ไม่ทำ: คาด 7 ชิ้น ได้ {len(hit)}")
if call(f"/api/flows/{F}/going")["runs"]: sys.exit("ไม่ทำ: เฝ้า 4 ยังรันอยู่")
if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว")
sync = lambda ops=(), r=None: call(f"/api/live/{F}/sync", {"cid": "claude-dup", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
r = sync(); G = next(n for n in r["doc"]["nodes"] if n["id"] == "t_v2_in_w4")
if not any(n["id"] == BK for n in r["doc"]["nodes"]):
    s = sync([{"k": "node", "id": BK, "new": True, "set": {"parent": None, "label": "ข่าวซ้ำที่กันไว้ 17 ธ.ค.", "detail": "ซ้ำกับข่าวที่ขึ้นเว็บแล้วหรือซ้ำกันเองในคิว · กด ↩ คืนที่เดิม ถ้าอยากให้เขียน", "x": G["x"], "y": G["y"] + 260, "kind": "gate", "gate": {"type": "backup"}, "inputs": [], "outputs": []}}], r)
    print("ห้องไม่รับ", s.get("fix") or "ไม่มี"); time.sleep(1.5); call(f"/api/live/{F}/flush", {})
v = call(f"/api/flows/{F}/publish", call(f"/api/flows/{F}"))["version_id"]; n = 0
for at in dict.fromkeys(a for a, *_ in hit): n += call(f"/api/flows/{F}/stock/backup", {"version_id": v, "node": at, "backup": BK, "ids": [i for a, i, _ in hit if a == at]})["backed_up"]
print("เข้ากล่อง Backup", n)
if n != 7: sys.exit("หยุด: สำเนาไม่ครบ 7 ยังไม่เอาอะไรออก")
print("เอาออกจากคิว", call(f"/api/flows/{F}/stock/delete", {"ids": [i for _, i, _ in hit]}), "· ตรวจผัง", call(f"/api/flows/{F}/check")["counts"])
