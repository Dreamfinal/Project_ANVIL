"""จัดผังสายล่าง (v2) ของเฝ้า 3 (คุณTop 18 ธ.ค. 2569: "มันพันกันดูมั่ว และดูยุ่งเหยิงไปหมดเลย" → "จัดผังเลย")
แก้แค่ x y และขนาดกรุ๊ป · ท่อ การตั้งค่า และสายบนของทีมไม่แตะ · ตำแหน่งคิดด้วยตัววางเส้นของจอ (เครื่องมือ/)
  python จัดผัง.py v2|Dev [--go] [--back --go]   --back = คืนตำแหน่งเดิมจาก ของเดิม_<v2|Dev>.json"""
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"; CID = "claude-tidy"
SIDE = sys.argv[1] if len(sys.argv) > 1 else ""
if SIDE not in ("v2", "Dev"): sys.exit("บอกโรงงาน: v2 หรือ Dev")
GO, BACK = "--go" in sys.argv, "--back" in sys.argv
q = urllib.parse.quote(f"เฝ้า 3 เจาะข้อมูล {SIDE}", safe=""); SAVE = H / f"ของเดิม_{SIDE}.json"; KEYS = ("x", "y", "w", "h")
bare = lambda n: {k: v for k, v in n.items() if k not in KEYS}
def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
pos = json.loads(SAVE.read_text(encoding="utf-8")) if BACK else json.loads((H / f"แผน_{SIDE}.json").read_text(encoding="utf-8"))["pos"]
who = [p.get("name") for p in r.get("people") or [] if p.get("cid") != CID and not str(p.get("cid")).startswith("claude")]
print(SIDE, "· คนในห้อง:", who or "ไม่มี", "· ล็อก:", r.get("locks") or "ไม่มี", "· จะขยับ", sum(any(cur[i].get(k) != v for k, v in p.items()) for i, p in pos.items() if i in cur), "ชิ้น")
if set(pos) - set(cur): sys.exit(f"ไม่จัด: ไม่พบ {set(pos) - set(cur)}")
extra = [n["label"] for n in doc["nodes"] if n.get("parent") in pos and n["id"] not in pos and n["parent"] not in ("g_v2w3_core", "g_v2w3_check")]
if extra: sys.exit(f"ไม่จัด: มีของใหม่ที่ยังไม่มีที่วาง {extra}")
if not GO: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
if who or r.get("locks"): sys.exit("ไม่จัด: มีคนเปิดหน้านี้อยู่")
if not BACK:
    if SAVE.exists(): sys.exit("มีไฟล์ของเดิมแล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({i: {k: cur[i][k] for k in p} for i, p in pos.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
s = sync([{"k": "node", "id": i, "set": p} for i, p in pos.items()], r); call("POST", f"/api/live/{q}/flush", {})
a = call("GET", f"/api/flows/{q}"); an = {n["id"]: n for n in a["nodes"]}; by = lambda L: {x["id"]: x for x in L}
print("ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· ตำแหน่งตรง:", all(an[i].get(k) == v for i, p in pos.items() for k, v in p.items()),
      "· ท่อเหมือนเดิม:", by(a["edges"]) == by(doc["edges"]), "· การตั้งค่ากล่องเหมือนเดิม:", {i: bare(n) for i, n in an.items()} == {i: bare(n) for i, n in cur.items()},
      "· ของอื่นไม่ขยับ:", all(an[i] == n for i, n in cur.items() if i not in pos))
print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])
