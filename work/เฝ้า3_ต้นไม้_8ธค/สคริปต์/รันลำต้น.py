"""ขั้น ก (แผนวัดเฝ้า3.md): ป้อนชุดตั้งต้น 15 ใบงานเข้าแล็บไม้บรรทัด เฝ้า 3 แล้ว ▶ (Luna high · ห้ามช่วยกลางทาง)

- ชิ้นที่นำเข้า = ชิ้นที่ 2.4 ของแล็บเฝ้า 2 (แช่แข็ง) ส่งออกจริงในรอบปิดรอบ 3 (ชุดตั้งต้น/_ชิ้น.json · ไฟล์ใน _ชิ้นจริง/)
  อัปไฟล์ขึ้นคลังจากในเครื่องทุกครั้ง (กันไฟล์ในคลังถูกกวาดทิ้ง) แล้ว /inbox/import ที่ช่องรับ t_v2_in_w3
- ก่อนรัน: แล็บไม่มีทางส่งไปโรงงานจริง · ช่องรับไม่เริ่มเอง และว่าง · ท่อทางออกลำต้นไปที่ 📥 หยุดหลังลำต้น
- จดรหัสรอบที่ ../ผล/รอบ<ชื่อ>/run.txt (รหัสรอบ + ป้ายนำเข้า)

python รันลำต้น.py <ชื่อรอบ> [--ข่าว=<รหัส>,<รหัส>…] [--go]   (--ข่าว = ลองเร็วเฉพาะบางข่าว)
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SET = H.parent / "ชุดตั้งต้น"
API = "http://127.0.0.1:8790"
L3, IN3, STOP, EDGE = "แล็บไม้บรรทัด เฝ้า 3", "t_v2_in_w3", "t_w3_stoptrunk", "e_v2w3_040"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
q = urllib.parse.quote


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode("utf-8"))
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1000]}")


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if len(args) != 1:
    sys.exit("บอกชื่อรอบ เช่น ลำต้นรอบ1")
name = args[0]
out = H.parent / "ผล" / f"รอบ{name}"
if (out / "run.txt").exists():
    sys.exit(f"รอบ {name} รันไปแล้ว ใช้ชื่อใหม่")
pieces = json.loads((SET / "_ชิ้น.json").read_text(encoding="utf-8"))
assert len(pieces) == 15
only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--ข่าว=")), None)
if only is not None:
    unknown = set(only) - {p["data"]["folder"] for p in pieces}
    if unknown or not only:
        sys.exit(f"รหัสข่าวไม่อยู่ในชุดตั้งต้น: {unknown or 'ว่าง'}")
    pieces = [p for p in pieces if p["data"]["folder"] in only]
d3 = call("GET", f"/api/flows/{q(L3)}")
N = {n["id"]: n for n in d3["nodes"]}
sends = {(n.get("gate") or {}).get("factory") for n in d3["nodes"] if (n.get("gate") or {}).get("type") == "send"}
if sends & REAL:
    sys.exit(f"หยุด: แล็บเฝ้า 3 มีทางส่งไปโรงงานจริง {sends}")
if N[IN3]["gate"].get("autostart"):
    sys.exit("หยุด: ช่องรับแล็บเฝ้า 3 เปิดการเริ่มเองอยู่")
if not any(e["id"] == EDGE and e["to"]["node"] == STOP for e in d3["edges"]) or N[STOP]["gate"].get("open") is not False:
    sys.exit("หยุด: ทางออกลำต้นไม่ได้ไปที่ 📥 หยุดหลังลำต้น (ช่องออกปิด) · รัน ที่หยุดหลังลำต้น.py --go ก่อน")
waiting = call("GET", f"/api/flows/{q(L3)}/inbox")["waiting"]
if waiting:
    sys.exit(f"หยุด: ช่องรับแล็บเฝ้า 3 มีของรออยู่ {waiting}")
print(f"รอบ {name}: {len(pieces)} ใบงาน · ช่องรับว่าง · ส่งไป {sends or 'ไม่มี'}")
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
for p in pieces:
    for it in p["items"]:
        b = (SET / "_ชิ้นจริง" / p["data"]["folder"] / it["name"]).read_bytes()
        assert hashlib.sha256(b).hexdigest() == it["sha256"], it["name"]
        call("PUT", f"/api/blobs/{it['sha256']}", raw=b, ctype="application/octet-stream")
label = f"ชุดตั้งต้นเฝ้า3 {name}"
print("นำเข้า", call("POST", f"/api/flows/{q(L3)}/inbox/import", {"inbox": IN3, "pieces": pieces, "label": label}))
r = call("POST", "/api/runs", {"flow": L3, "inbox": True, "ai": LUNA})
rid = r.get("run_id") or r.get("id")
out.mkdir(parents=True, exist_ok=True)
(out / "run.txt").write_text(f"{rid} {label}\n", encoding="utf-8")
print("▶", L3, rid)
