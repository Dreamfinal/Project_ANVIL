"""ขั้น 2 ข้อ 3: รันจริงในโรงงานแล็บ 4 ข่าว (แล็บผัง เฝ้า 1 → แล็บไม้บรรทัด เฝ้า 2) เพื่อดูว่าต่อท่อถูกจนได้ใบงาน (6 ธ.ค. 2569)

ข่าว: 4 ข่าวจากชุด 2/3 ของแล็บเฝ้า 1 ที่คาดผลต่างกัน (โซลาร์ = ผ่านหลายกลุ่ม · เงินเฟ้อ = ผ่าน · แผนแก้หนี้ ธปท. = จอดที่ด่านขนาด
· BIG LOT = ทิ้งหรือจอด) · ใบข่าวตรงทุกไบต์กับที่ห้องทดลองใช้ · ค่าติดชิ้น url/title แบบที่ 1.4 ติดมา
ทำ: อัปโหลดใบข่าว → เปิดช่องออกของ 🗂 ตู้ในแล็บเฝ้า 1 (แล็บเท่านั้น ให้ข่าวไหลไปแล็บเฝ้า 2) → นำเข้าช่องรับ "รับ · ข่าวแล็บ" → ▶ แล็บเฝ้า 1 (Luna high)
แล็บเฝ้า 2 ช่องรับไม่เริ่มเอง: เมื่อข่าวไปถึงแล้วรัน `python รันจริง.py --w2`
python รันจริง.py (ดูอย่างเดียว) · --go · --w2
"""
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
LAB1 = H.parent / "เฝ้า1_ด่านประตู_6ธค" / "แล็บ"
API = "http://127.0.0.1:8790"
W1, W2 = "แล็บผัง เฝ้า 1", "แล็บไม้บรรทัด เฝ้า 2"
IN1, CAB = "t_lab1_in", "t_v2w1_cab"
NEWS = {"7596b36dd5": "ชุด2", "fd3bc9c100": "ชุด3", "6a51464666": "ชุด3", "c3021ea5b1": "ชุด2"}
q = urllib.parse.quote


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:400]}")


if "--w2" in sys.argv:
    print("รอในช่องรับแล็บเฝ้า 2:", call("GET", f"/api/flows/{q(W2)}/inbox"))
    r = call("POST", "/api/runs", {"flow": W2, "inbox": True})
    print("▶", W2, r.get("run_id") or r)
    sys.exit(0)

pieces = []
for fid, s in NEWS.items():
    b = (LAB1 / s / "ข่าว" / fid / "ข่าวต้นทาง.md").read_bytes()
    t = b.decode("utf-8")
    link = re.search(r"^- ลิงก์ต้นทาง:\s*<?([^>\s]+)>?", t, re.M).group(1)
    title = re.search(r"^- หัวข้อข่าว:\s*(.*)$", t, re.M).group(1).strip()
    assert hashlib.sha256(link.encode("utf-8")).hexdigest()[:10] == fid, fid
    pieces.append((fid, b, {"values": {"url": link, "title": title}}))
    print(fid, title[:60])
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")

d = call("GET", f"/api/flows/{q(W1)}")
cab = next(n for n in d["nodes"] if n["id"] == CAB)
if cab["gate"].get("open") is not True:
    cab["gate"]["open"] = True
    cab["detail"] = cab.get("detail", "").replace("ช่องออกปิด (แล็บ)", "ช่องออกเปิด (แล็บ · รันจริงขั้น 2)")
    call("PUT", f"/api/flows/{q(W1)}", d)
    print("เปิดช่องออกของตู้ในแล็บเฝ้า 1")
items = []
for fid, b, data in pieces:
    sha = hashlib.sha256(b).hexdigest()
    call("PUT", f"/api/blobs/{sha}", raw=b, ctype="application/octet-stream")
    items.append({"items": [{"name": f"ข่าวแล็บ-{fid}.md", "sha256": sha, "size": len(b)}], "data": data})
print("นำเข้า", call("POST", f"/api/flows/{q(W1)}/inbox/import", {"inbox": IN1, "pieces": items, "label": "ขั้น 2 รันจริง"}))
r = call("POST", "/api/runs", {"flow": W1, "inbox": True})
print("▶", W1, r.get("run_id") or r)
