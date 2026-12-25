"""ล้างความจำข่าวเก่าของเฝ้า 1 v2 (คุณTop 16 ธ.ค. 2569 "ล้างเลย"): ถังจำ "โรงงาน v2 · " และบรรทัดข่าวใน Note ประวัติ
เก็บสำเนาไว้ที่ ความจำก่อนล้าง.json ก่อน · หัวแผ่นของ Note ยังอยู่ · Note เทรนด์ ลำดับคิว เว็บที่เปิด ไม่แตะ"""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path
from pymongo import MongoClient
GO = "--go" in sys.argv; N = "เฝ้า 1 เฝ้าคู่แข่ง v2"; Q = lambda s: urllib.parse.quote(s, safe="")
a = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True).anvil
def call(p, b=None, m=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, None if b is None else json.dumps(b).encode(), {"Content-Type": "application/json"}, method=m or ("GET" if b is None else "POST"))
    return json.load(urllib.request.urlopen(r, timeout=120))
HIST = re.compile(r"ที่ส่งในรายการแล้ว$|^ข่าวที่ส่งต่อแล้ว|^ผลคัดข่าว v2$")
DATA = re.compile(r"^(- )?20\d\d-\d\d-\d\d|^ตั้งค่ารอบก่อน")
F = f"/api/flows/{Q(N)}"
notes = [n for n in call(F + "/notes")["notes"] if HIST.search(n["name"])]
bks = [b["_id"] for b in a.memory_buckets.find({"_id": {"$regex": "^โรงงาน v2 · "}})]
assert len(notes) == 15 and len(bks) == 3, (len(notes), bks)
assert not call(F + "/going")["runs"], "มีรอบกำลังวิ่ง"
flow = call(F); mine = {x["gate"]["bucket"] for x in flow["nodes"] if (x.get("gate") or {}).get("bucket")}
assert set(bks) <= mine
new = {}
for n in notes:
    L = n["text"].split("\n"); i = next((k for k, l in enumerate(L) if DATA.match(l)), len(L))
    new[n["id"]] = "\n".join(L[:i]).rstrip("\n") + "\n"; print(n["name"], len(L), "→", len(new[n["id"]].split("\n")) - 1, "บรรทัด")
for b in bks: print(b, a.memory_entries.count_documents({"bucket": b}))
if not GO: sys.exit()
bak = Path(__file__).with_name("ความจำก่อนล้าง.json"); assert not bak.exists()
bak.write_text(json.dumps({"notes": notes, "entries": list(a.memory_entries.find({"bucket": {"$in": bks}})), "keys": list(a.memory_keys.find({"bucket": {"$in": bks}}))}, ensure_ascii=False, default=str), encoding="utf8")
for n in notes:
    if new[n["id"]] != n["text"]: call(f"{F}/notes/{n['id']}", {"text": new[n["id"]]}, "PUT")
for b in bks: print("ล้างถัง", b, call(f"/api/memory/{Q(b)}/delete", {"all": True}))
