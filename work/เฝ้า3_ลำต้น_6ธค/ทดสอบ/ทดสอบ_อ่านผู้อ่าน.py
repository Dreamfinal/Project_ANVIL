"""เทสต์ แก่นข่าว · กิ่ง · นักเจาะกิ่ง อ่านผู้อ่านหลักจาก _ผู้อ่าน-<รหัส>.json (ขั้น 3 · 6 ธ.ค. 2569) แบบไม่เรียก AI

ขาเข้า = ใบงานเงินเฟ้อ (fd3bc9c100) ที่แล็บไม้บรรทัด เฝ้า 2 ทำจริงรอบ run_fd3bef96 (ไฟล์ทุกไฟล์ของชิ้นจาก 2.2)
ยังไม่มีผลเจาะ (ยังไม่ผ่านนักเจาะ) กติกาจึงหยุดที่ "ชิ้นงานขาด" · เทสต์ดูแค่ว่าผู้อ่านไม่อยู่ในรายการที่ขาด
และถ้าเอา _ผู้อ่าน ออก ต้องบอกว่าขาดผู้อ่าน · กติกาเดิมจะบอกว่าขาดผู้อ่านทั้งที่มีไฟล์ (เพราะไปอ่าน _คัดข่าว)
รัน: cd work/เฝ้า3_ลำต้น_6ธค/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ทดสอบ_อ่านผู้อ่าน.py
"""
import gzip
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
RUN, CODE = "run_fd3bef96_f9c6c38cd9f946f3a0ab", "fd3bc9c100"
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True}
BOXES = {"แก่นข่าว": "4.1 นักข่าวบอกแก่นข่าว", "กิ่ง": "5.1 แตกกิ่ง", "นักเจาะกิ่ง": "5.3 นักเจาะกิ่ง"}


def get(p: str) -> bytes:
    b = urllib.request.urlopen(API + p, timeout=60).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def ticket_items() -> list[dict]:
    run = json.loads(get(f"/api/runs/{RUN}"))
    box = next(k for k, v in run["boxes"].items() if v["label"].startswith("2.2"))
    jobs = json.loads(get(f"/api/runs/{RUN}/boxes/{box}/jobs"))["jobs"]
    return next(m["items"] for j in jobs for m in j["made"] if any(CODE in i["name"] for i in m["items"]))


ITEMS = ticket_items()


def run(which: str, rules: Path, drop_reader: bool = False) -> dict:
    d = Path(tempfile.mkdtemp(prefix="อ่านผู้อ่าน-"))
    for it in ITEMS:
        if drop_reader and Path(it["name"]).name.startswith("_ผู้อ่าน-"):
            continue
        f = d / "in" / "ใบงาน" / it["name"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(get(f"/api/blobs/{it['sha256']}"))
    ports = ["ผล", "พักงาน"]
    (d / "ports.json").write_text(json.dumps({"notes": {}, "inputs": {"ใบงาน": "in/ใบงาน"}, "outputs": {p: f"out/{p}" for p in ports}},
                                             ensure_ascii=False), encoding="utf-8")
    inputs = [f.relative_to(d).as_posix() for f in sorted((d / "in").rglob("*")) if f.is_file()]
    (d / "_form_job.json").write_text(json.dumps({"box_id": "b_test", "box_label": BOXES[which], "ports_out": ports, "inputs": inputs,
                                                  "ways": {}, "attempt": 1, "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
    (d / "เครื่องมือ").mkdir()
    shutil.copyfile(rules, d / "เครื่องมือ" / rules.name)
    p = subprocess.run([sys.executable, "-X", "utf8", f"เครื่องมือ/{rules.name}", "before", str(d)], cwd=d, capture_output=True, timeout=120)
    try:
        res = json.loads((d / "_form_before.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        res = {"error": "กติกาพัง: " + (p.stdout + p.stderr).decode("utf-8", "replace")[-600:]}
    shutil.rmtree(d, ignore_errors=True)
    return res


class T(unittest.TestCase):
    def test_reader_read_from_size_gate_file(self):
        for which in ("แก่นข่าว", "กิ่ง"):
            new = run(which, H.parent / "ใหม่" / which / f"{which}.rules.py")
            old = run(which, H.parent / "ของจริง" / f"{which}.rules.py")
            self.assertIn("ผลเจาะ", new.get("error", ""), (which, new))  # ยังไม่ผ่านนักเจาะ: ขาดผลเจาะ
            self.assertNotIn("ผู้อ่าน", new["error"], (which, new))
            self.assertIn("ผู้อ่านเป้าหมาย (_คัดข่าว)", old.get("error", ""), (which, old))  # กติกาเดิมพลาดตรงนี้
            gone = run(which, H.parent / "ใหม่" / which / f"{which}.rules.py", drop_reader=True)
            self.assertIn("ผู้อ่านหลัก (_ผู้อ่าน จากด่านขนาด)", gone.get("error", ""), (which, gone))

    def test_branch_digger_stops_without_reader(self):
        r = H.parent / "ใหม่" / "นักเจาะกิ่ง" / "นักเจาะกิ่ง.rules.py"
        self.assertIn("_ผู้อ่าน-fd3bc9c100.json", run("นักเจาะกิ่ง", r, drop_reader=True).get("error", ""))
        self.assertNotIn("_ผู้อ่าน-", run("นักเจาะกิ่ง", r).get("error", ""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
