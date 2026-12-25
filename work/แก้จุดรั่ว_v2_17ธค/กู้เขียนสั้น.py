"""ย้ายข่าวที่เลือกจาก 2.0ค รอเขียนสั้น เข้ากล่อง 2.0ง แล้วรันกล่องนั้นครั้งเดียว · python กู้เขียนสั้น.py <รหัสข่าว> [...] [--go] [--ไม่รัน]
ผลไหลไปเฝ้า 4 เอง (รอบที่เปิดอยู่รับต่อ) · ตัวซ้ำกับข่าวที่ขึ้นเว็บแล้วไม่ต้องใส่ คงอยู่ที่เดิม"""
import json, sys, urllib.parse, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB
F = "เฝ้า 2 ตั้งประเด็น v2"; Q = urllib.parse.quote(F); want = [a for a in sys.argv[1:] if not a.startswith("-")]


def call(p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, None if b is None else json.dumps(b, ensure_ascii=False).encode(), {"Content-Type": "application/json"})
    try: return json.load(urllib.request.urlopen(r, timeout=120))
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:900]}")


here = {p["data"]["folder"]: p["_id"] for p in DB[2].packets.find({"sink_port": "t_v2w2_short:out", "kept": True, "moved_to": {"$exists": False}, "deleted": {"$ne": True}})}
miss = [w for w in want if w not in here]
print("อยู่ในที่พัก", len(here), "· จะย้าย", len(want) - len(miss), "· ไม่พบ", miss or "ไม่มี")
if "--go" not in sys.argv or miss: sys.exit("ดูอย่างเดียว")
v = call(f"/api/flows/{Q}/publish", call(f"/api/flows/{Q}"))["version_id"]
m = call(f"/api/flows/{Q}/stock/to-store", {"version_id": v, "node": "t_v2w2_short", "store": "b_v2w2_20d", "ids": [here[w] for w in want], "move": True}); print(m)
if "--ไม่รัน" in sys.argv: sys.exit("ย้ายแล้ว รอคนกด ▶ ที่เฝ้า 2")
print(call("/api/runs", {"version_id": v, "range": {"boxes": ["b_v2w2_20d"], "label": "กู้ข่าวเขียนสั้น"}, "take": "first",
                         "limits": {"at_once": 2, "feed": {"all": True}}, "ai": {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}}))
