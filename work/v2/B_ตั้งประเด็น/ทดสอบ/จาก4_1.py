"""ทำชิ้นงานขาเข้าของ 2.1 ด้วยกติกาตัวจริงของ 4.1 บก.คัดข่าว (ชุด A) แบบไม่เรียก AI · ข้อมูลทดสอบของชุด B

ทำไมต้องมี: ตั้งแต่ 4 ธ.ค. บ่าย (สัญญาไฟล์ กติกากลางข้อ 1) รหัสข่าวเป็นเลขฐานสิบหก 10 ตัวที่ 4.1 คิดจากลิงก์ข่าว ใบข่าวถูกเปลี่ยนชื่อเป็น
ข่าวต้นทาง-<รหัสข่าว>.md และ _คัดข่าว มีช่องใหม่ · ชุด B จึงไม่เขียนของพวกนี้เอง (จะเดาผิดได้) แต่ให้กติกา 4.1 ตัวจริงทำให้

ขาเข้า = ใบข่าวของทีม (ไฟล์ .md ที่ไม่ขึ้นต้นด้วย _ + _data-1.json) ใน ข่าวจริง/<ข่าว>/ หรือ ข่าวเว็บอื่น/<ข่าว>/
ขาออก = ชิ้นงานที่ 4.1 ส่งทาง ผ่าน: ไฟล์ในโฟลเดอร์ <รหัสข่าว>/ + ค่าติดชิ้นงาน (values) แบบที่เครื่องรับงานเก็บ

รันไฟล์นี้ตรงๆ = เขียนชิ้นงานใหม่ลง ข่าวจาก4.1/<ข่าว>/<รหัสข่าว>/ และ <รหัสข่าว>.values.json (แบบโฟลเดอร์ out/ ของเครื่องรับงาน)
    cd work/v2/B_ตั้งประเด็น/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe จาก4_1.py
test.py เทียบของที่เก็บไว้กับที่กติกา 4.1 ทำได้ตอนนี้ทุกไบต์ (ถ้าชุด A แก้กติกาแล้วผลเปลี่ยน เทสต์จะบอก ให้รันไฟล์นี้ใหม่)
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
A_RULES = H.parents[1] / "A_คัดข่าว" / "ใหม่" / "4.1 บก.คัดข่าว" / "คัดข่าว.rules.py"
OUT = H / "ข่าวจาก4.1"
# ข่าวที่ใช้ทดสอบ: ชื่อเรียก → โฟลเดอร์ใบข่าวของทีม
CARDS = {**{k: H / "ข่าวจริง" / k for k in ("12860150", "12860210", "12860144", "12860183")},
         "เว็บอื่น-01": H / "ข่าวเว็บอื่น" / "เว็บอื่น-01"}
CRIT = ["กระทบเงิน", "ขนาดตัวเลข", "ความสด", "ความโดดเด่น", "ความขัดแย้ง", "ความแปลก", "ใกล้ตัว", "ตรงเทรนด์"]
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True}
NOTE = "# ลำดับเทรนด์\n\nเรื่องที่ใช้จริง (เขียนต่อจากบรรทัดนี้)\n"  # ยังไม่มีเรื่อง (ตรงเทรนด์ 0 คะแนน)
SENT = "# ข่าวที่ส่งต่อแล้ว v2\n"  # Note เช็กข่าวซ้ำของ 4.1 (ชุด A เพิ่ม 4 ธ.ค. สาย) · ว่าง = ไม่ซ้ำข่าวไหน
ANSWER = {"record": {"เรื่องโดยย่อ": "ข่าวทดสอบของชุด B ที่ให้ผ่านการคัดเพื่อไปต่อที่เฝ้า 2",
                     "เหตุการณ์ในข่าว": ["ข่าวทดสอบของชุด B ผ่านการคัดเพื่อไปต่อที่เฝ้า 2"],
                     "คะแนน": {c: {"คะแนน": s, "เหตุผล": f"คะแนนปลอมข้อ{c}สำหรับเทสต์"}
                               for c, s in zip(CRIT, [4, 3, 3, 3, 2, 2, 3, 0])},
                     "เทรนด์ที่ตรง": [], "เรื่องเดียวกับ": "", "มีอะไรใหม่": ""},
          "port": "ผ่าน"}


def make(label: str) -> tuple[str, dict, dict]:
    """รันกติกา 4.1 (before แล้ว after) กับใบข่าวของ label → (รหัสข่าว, {ชื่อไฟล์ในชิ้น: bytes}, values)"""
    d = Path(tempfile.mkdtemp(prefix="b_from41_"))
    try:
        port_in = d / "in" / "ข่าว"
        port_in.mkdir(parents=True)
        for f in sorted(CARDS[label].iterdir()):
            shutil.copyfile(f, port_in / f.name)
        (d / "_note").mkdir()
        (d / "_note" / "ลำดับเทรนด์.md").write_bytes(NOTE.encode("utf-8"))
        (d / "_note" / "ข่าวที่ส่งต่อแล้ว v2.md").write_bytes(SENT.encode("utf-8"))
        ports = ["ผ่าน", "ตกรอบ", "ซ้ำ", "พักงาน"]
        notes = {"ลำดับเทรนด์": {"file": "_note/ลำดับเทรนด์.md", "editable": False},
                 "ข่าวที่ส่งต่อแล้ว v2": {"file": "_note/ข่าวที่ส่งต่อแล้ว v2.md", "editable": True}}
        (d / "ports.json").write_text(json.dumps({"notes": notes,
                                                  "inputs": {"ข่าว": "in/ข่าว"}, "outputs": {p: f"out/{p}" for p in ports}},
                                                 ensure_ascii=False), encoding="utf-8")
        inputs = [f.relative_to(d).as_posix() for f in sorted(port_in.rglob("*")) if f.is_file()]
        (d / "_form_job.json").write_text(json.dumps({"box_id": "b_test", "box_label": "4.1 บก.คัดข่าว", "ports_out": ports,
                                                      "inputs": inputs, "ways": {}, "attempt": 1, "capabilities": CAPS},
                                                     ensure_ascii=False), encoding="utf-8")
        for stage in ("before", "after"):
            if stage == "after":
                (d / "_form_answer.json").write_text(json.dumps(ANSWER, ensure_ascii=False), encoding="utf-8")
            p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(A_RULES), stage, str(d)], cwd=d, capture_output=True)
            if p.returncode:
                raise RuntimeError(f"กติกา 4.1 พัง ({label} {stage}): {(p.stdout + p.stderr).decode('utf-8', 'replace')[-800:]}")
            res = json.loads((d / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8"))
            if "error" in res:
                raise RuntimeError(f"กติกา 4.1 ไม่รับ ({label} {stage}): {res['error']}")
        if res["port"] != "ผ่าน":
            raise RuntimeError(f"กติกา 4.1 ส่ง {label} ทาง {res['port']} (ต้องการ ผ่าน)")
        piece, tops = {}, set()
        for item in res["files"]:  # เขียนแบบเครื่องรับงาน (worker._run_form): json indent 2 · text · from คัดลอกทุกไบต์
            top, _, name = item["name"].partition("/")
            tops.add(top)
            if "json" in item:
                piece[name] = (json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            elif "text" in item:
                t = d / "_t.txt"
                t.write_text(item["text"], encoding="utf-8")  # Windows: บรรทัดลงท้าย \r\n เหมือนเครื่องจริง
                piece[name] = t.read_bytes()
            else:
                piece[name] = (d / item["from"]).read_bytes()
        assert len(tops) == 1, tops
        return tops.pop(), piece, res.get("values") or {}
    finally:
        shutil.rmtree(d, ignore_errors=True)


def load(label: str) -> tuple[str, dict, dict]:
    """ชิ้นงานที่เก็บไว้ใน ข่าวจาก4.1/<label>/ → (รหัสข่าว, {ชื่อไฟล์: bytes}, values)"""
    base = OUT / label
    [top] = [p for p in base.iterdir() if p.is_dir()]
    piece = {f.relative_to(top).as_posix(): f.read_bytes() for f in sorted(top.rglob("*")) if f.is_file()}
    values = json.loads((base / f"{top.name}.values.json").read_text(encoding="utf-8"))
    return top.name, piece, values


if __name__ == "__main__":
    for label in CARDS:
        nid, piece, values = make(label)
        base = OUT / label
        shutil.rmtree(base, ignore_errors=True)
        for name, data in piece.items():
            t = base / nid / name
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(data)
        (base / f"{nid}.values.json").write_text(json.dumps(values, ensure_ascii=False), encoding="utf-8")
        print(f"{label} → {nid}: {', '.join(sorted(piece))}")
