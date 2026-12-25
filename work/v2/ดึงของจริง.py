"""ดึงของจริงจาก Server มาเก็บไว้อ่าน (อ่านอย่างเดียว ไม่แก้โรงงาน)

เก็บที่ work/v2/_ของจริง_<วันที่>/<โรงงาน>/
- ผัง.json            ผังที่บันทึกไว้ของโรงงาน (GET /api/flows/<ชื่อ>)
- <ป้ายกล่อง>/AGENTS.md  คู่มือของกล่อง
- <ป้ายกล่อง>/กล่อง.json  ข้อมูลกล่องจาก /boxes/<id> (ไม่รวมคู่มือ) + โหนดในผัง
- <ป้ายกล่อง>/<ชื่อไฟล์>  ไฟล์ทุกไฟล์ของกล่อง (แบบฟอร์ม กติกา สคริปต์ ตัวอย่าง) ตรงทุกไบต์
- เกต.json            ทุกเกตในผัง (รวมข้อความโจทย์ในเกต 📝)
รัน: PYTHONIOENCODING=utf-8 python ดึงของจริง.py
"""
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

API = "http://127.0.0.1:8790"
FLOWS = ["เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 3.1 ต้นไม้"]
# ใส่ชื่อต่อท้ายได้ เช่น `ดึงของจริง.py ก่อนติดตั้ง` → _ของจริง_<วันที่>_ก่อนติดตั้ง (ไม่ทับชุดที่ดึงไว้ก่อน)
OUT = Path(__file__).resolve().parent / ("_ของจริง_" + f"{datetime.now():%Y%m%d}" + (f"_{sys.argv[1]}" if len(sys.argv) > 1 else ""))


def get(path: str) -> bytes:
    with urllib.request.urlopen(API + path, timeout=120) as r:
        return r.read()


def safe(s: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "_", s).strip() or "_"


for flow in FLOWS:
    qf = urllib.parse.quote(flow)
    d = json.loads(get(f"/api/flows/{qf}"))
    doc = d.get("doc", d)
    fdir = OUT / safe(flow)
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / "ผัง.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    nodes = doc["nodes"]
    labels = {n["id"]: n.get("label") or n["id"] for n in nodes}
    gates = [n for n in nodes if n.get("kind") == "gate"]
    (fdir / "เกต.json").write_text(json.dumps(gates, ensure_ascii=False, indent=1), encoding="utf-8")
    nbox = 0
    for n in nodes:
        if n.get("kind") != "box":
            continue
        try:
            b = json.loads(get(f"/api/flows/{qf}/boxes/{n['id']}"))
        except Exception as e:  # noqa: BLE001 - one box that cannot be read is reported, the rest go on
            print("อ่านกล่องไม่ได้", flow, n["id"], e)
            continue
        bdir = fdir / safe(f"{labels[n['id']]} ({n['id']})")
        bdir.mkdir(parents=True, exist_ok=True)
        (bdir / "AGENTS.md").write_text(b.get("agents_md") or "", encoding="utf-8")
        rest = {k: v for k, v in b.items() if k != "agents_md"}
        (bdir / "กล่อง.json").write_text(json.dumps({"box": rest, "node": n}, ensure_ascii=False, indent=1), encoding="utf-8")
        refs = {}
        for f in b.get("files") or []:
            refs[f["sha256"]] = f["what"].split(" ", 1)[-1]
        pl = b.get("places") or {}
        for ex in pl.get("examples") or []:
            if isinstance(ex, dict) and ex.get("sha256"):
                refs[ex["sha256"]] = "ตัวอย่าง/" + (ex.get("name") or ex["sha256"][:12])
        for sha, name in refs.items():
            p = bdir / name
            p.parent.mkdir(parents=True, exist_ok=True)
            try:
                p.write_bytes(get(f"/api/flows/{qf}/boxes/{n['id']}/files/{sha}"))
            except Exception as e:  # noqa: BLE001
                print("อ่านไฟล์ไม่ได้", flow, labels[n["id"]], name, e)
        nbox += 1
    print(flow, "กล่อง", nbox, "เกต", len(gates))
print("เก็บที่", OUT)
