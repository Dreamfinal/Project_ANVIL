"""รันข่าวไม้บรรทัดบางข่าวผ่านแล็บไม้บรรทัด เฝ้า 2 อีกรอบ โดยไม่ให้แล็บเฝ้า 3 เริ่มเอง (ใบงานที่ได้รอในช่องรับแล็บเฝ้า 3)
ใช้หลังแก้ด่านขนาด เพื่อดูว่าข่าวที่เคยจอดยังจอดไหม (7 ธ.ค. 2569 · ข่าวทอง)
python รันเฝ้า2ซ้ำ.py <รหัสข่าว> … [--go]
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
L2, L3 = "แล็บไม้บรรทัด เฝ้า 2", "แล็บไม้บรรทัด เฝ้า 3"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read() or b"null")


ids = [a for a in sys.argv[1:] if not a.startswith("--")]
pieces = [p for p in json.load(open(H.parent / "เฝ้า123_วางทฤษฎี_5ธค" / "ไม้บรรทัด_รอบ1" / "สคริปต์" / "pieces.json", encoding="utf-8"))
          if p["data"]["folder"] in ids]
assert len(pieces) == len(ids), "ไม่รู้จักรหัสข่าว"
print("ข่าว:", [p["data"]["values"]["title"][:40] for p in pieces])
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
d = call("GET", f"/api/flows/{q(L3)}")
n = next(n for n in d["nodes"] if n["id"] == "t_v2_in_w3")
if n["gate"].get("autostart"):
    n["gate"]["autostart"] = False
    call("PUT", f"/api/flows/{q(L3)}", d)
    print("แล็บเฝ้า 3: ปิดการเริ่มเอง (ใบงานจะรอในช่องรับ)")
print(call("POST", f"/api/flows/{q(L2)}/inbox/import", {"inbox": "t_v2_in_w2", "pieces": pieces, "label": "ไม้บรรทัด · รันเฝ้า 2 ซ้ำหลังแก้ด่านขนาด"}))
r = call("POST", "/api/runs", {"flow": L2, "inbox": True, "ai": LUNA})
print("▶", L2, r.get("run_id"))
