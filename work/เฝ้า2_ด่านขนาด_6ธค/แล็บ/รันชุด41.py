"""ขั้น 3–4 ของ แผน_วัดและแช่แข็งเฝ้า2.md: ป้อนข่าวชุด 41 เข้าแล็บไม้บรรทัด เฝ้า 2 แล้ว ▶ (Luna high · ห้ามช่วยกลางทาง)

- นำเข้าช่องรับ "รับ · ข่าวคัดแล้ว v2" (t_v2_in_w2) ด้วยชิ้นจาก ชุด41/pieces.json (ไฟล์ตรงทุกไบต์กับที่เฝ้า 1 รุ่น 2.7 ส่งเข้าตู้)
- ก่อนรัน: เช็กว่าช่องรับแล็บเฝ้า 3 ปิดการเริ่มเอง (ใบงานจะรอในช่องรับ ไม่ไหลต่อ) · ไม่มีรอบค้างในแล็บเฝ้า 2 · เกตส่งไปแค่แล็บเฝ้า 3
- จดรหัสรอบที่ ชุด41/รอบ<ชื่อ>/run.txt

python รันชุด41.py <ชื่อรอบ> [รหัสข่าว …] [--go]   (ไม่ใส่รหัสข่าว = ทั้ง 41 ข่าว)
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
L2, L3 = "แล็บไม้บรรทัด เฝ้า 2", "แล็บไม้บรรทัด เฝ้า 3"
IN2, IN3 = "t_v2_in_w2", "t_v2_in_w3"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote


def call(m, p, b=None):
    req = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1000]}")


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if not args:
    sys.exit("บอกชื่อรอบ เช่น ลอง2 หรือ 1")
name, ids = args[0], args[1:]
pieces = json.loads((H / "ชุด41" / "pieces.json").read_text(encoding="utf-8"))
if ids:
    pieces = [p for p in pieces if p["data"]["folder"] in ids]
    if len(pieces) != len(ids):
        sys.exit("มีรหัสข่าวที่ไม่อยู่ในชุด 41")
out = H / "ชุด41" / f"รอบ{name}"
if (out / "run.txt").exists():
    sys.exit(f"รอบ {name} รันไปแล้ว ({(out / 'run.txt').read_text(encoding='utf-8').strip()}) ใช้ชื่อใหม่")

d2, d3 = call("GET", f"/api/flows/{q(L2)}"), call("GET", f"/api/flows/{q(L3)}")
sends = {(n.get("gate") or {}).get("factory") for n in d2["nodes"] if (n.get("gate") or {}).get("type") == "send"}
if sends != {L3}:
    sys.exit(f"หยุด: แล็บเฝ้า 2 ส่งไปที่ {sends} ไม่ใช่แค่ {L3}")
if next(n for n in d3["nodes"] if n["id"] == IN3)["gate"].get("autostart"):
    sys.exit("หยุด: ช่องรับแล็บเฝ้า 3 เปิดการเริ่มเองอยู่ ใบงานจะไหลไปเจาะต่อ")
waiting = call("GET", f"/api/flows/{q(L2)}/inbox")["waiting"]
if waiting:
    sys.exit(f"หยุด: ช่องรับแล็บเฝ้า 2 มีของรออยู่แล้ว {waiting} (รอบก่อนยังไม่หมด)")
print(f"รอบ {name}: {len(pieces)} ข่าว · ช่องรับแล็บเฝ้า 3 รออยู่ {call('GET', f'/api/flows/{q(L3)}/inbox')['waiting']}")
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
print("นำเข้า", call("POST", f"/api/flows/{q(L2)}/inbox/import", {"inbox": IN2, "pieces": pieces, "label": f"ชุด41 รอบ {name}"}))
r = call("POST", "/api/runs", {"flow": L2, "inbox": True, "ai": LUNA})
rid = r.get("run_id") or r.get("id")
out.mkdir(parents=True, exist_ok=True)
(out / "run.txt").write_text(f"{rid}\n", encoding="utf-8")
print("▶", L2, rid)
