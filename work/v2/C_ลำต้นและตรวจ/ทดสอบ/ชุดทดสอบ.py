"""ของใช้ร่วมของเทสต์ชุด C: จำลองงานหนึ่งงานของกล่องแบบฟอร์มให้เหมือนเครื่องรับงาน (server/anvil/worker.py _run_form)
แล้วรันกติกา before / after ผ่าน ดึงปลอม.py (ไม่ออกเน็ต ไม่เรียก AI) · คำตอบของ AI คือไฟล์ปลอมที่เทสต์เขียนเอง
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE.parent / "ใหม่"
WORK = HERE / "งาน"
DATA = HERE / "ข้อมูล"
# รหัสข่าวของชิ้นทดสอบ (สาย v2 4 ธ.ค. บ่าย: รหัส = 10 ตัวแรกของ sha256 ของลิงก์ข่าว คิดที่ 4.1 เฝ้า 1 ที่เดียว)
# ชื่อเรียกในเทสต์ = เลขข่าวเดิมของข่าวจริง 5 ข่าว + "เว็บอื่น-01" = ข่าวทดสอบจากเว็บที่สอง (ข้อมูลปลอมของชุด A ไม่ใช่ข่าวจริง)
ID = json.loads((DATA / "รหัสข่าว.json").read_text(encoding="utf-8"))
PAGES = {}
for f in sorted((HERE / "หน้าเว็บ").glob("*.txt")):
    PAGES[f.read_text(encoding="utf-8").partition("\n")[0].strip()] = f
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True}
ok_all = []


def box(label: str) -> Path:
    d = NEW / label
    assert d.exists(), d
    return d


def run(label: str, piece: Path, answer: dict, tag: str, port_in: str, web=None, attempt: int = 1) -> dict:
    """งานหนึ่งงาน: ไฟล์ของชิ้น (โฟลเดอร์ <id>/ ของกล่องก่อน) วางที่ in/<ช่องเข้า>/ แบบที่เครื่องรับงานวาง + _data-1.json {"folder"}"""
    d = WORK / tag
    shutil.rmtree(d, ignore_errors=True)
    inp = d / "in" / port_in
    inp.mkdir(parents=True)
    files = sorted(f for f in piece.rglob("*") if f.is_file())
    for f in files:
        t = inp / f.relative_to(piece)
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, t)
    note = inp / "_data-1.json"
    if note.exists():
        note = note.with_name("_data-1b.json")
    note.write_text(json.dumps({"folder": piece.name}, ensure_ascii=False), encoding="utf-8")
    rels = sorted(p.relative_to(d).as_posix() for p in (d / "in").rglob("*") if p.is_file())
    (d / "_form_job.json").write_text(json.dumps({"box_id": "b_test", "box_label": label, "ports_out": [], "inputs": rels,
                                                  "attempt": attempt, "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
    (d / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False, indent=1), encoding="utf-8")
    if web is not None:
        (d / "_form_web.json").write_text(json.dumps({"pages": [{"url": u, "seen": "เปิดอ่าน"} for u in web]}, ensure_ascii=False),
                                          encoding="utf-8")
    rules = next(box(label).glob("*.rules.py"))
    for st in ("before", "after"):
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(HERE / "ดึงปลอม.py"), str(rules), st, str(d)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
        if p.returncode or p.stderr.strip():
            print(f"   !! {tag} {st} exit {p.returncode}: {p.stderr[-1500:]}")
        (d / f"_stdout_{st}.txt").write_text(p.stdout, encoding="utf-8")
    res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    res["_before"] = json.loads((d / "_form_before.json").read_text(encoding="utf-8"))
    res["_dir"] = d
    return res


def unpack(res: dict, tag: str) -> Path:
    """ผลของกล่อง → โฟลเดอร์ชิ้น out/<id>/ (แบบที่ ANVIL ส่งต่อกล่องถัดไป) · คืนโฟลเดอร์ <id>"""
    d = res["_dir"] / "out"
    shutil.rmtree(d, ignore_errors=True)
    top = None
    for f in res["files"]:
        t = d.joinpath(*f["name"].split("/"))
        t.parent.mkdir(parents=True, exist_ok=True)
        if "from" in f:
            shutil.copyfile(res["_dir"] / f["from"], t)
        else:
            t.write_text(f["text"], encoding="utf-8")
        top = f["name"].split("/")[0]
    return d / top


def check(name: str, cond: bool, say: str = "") -> bool:
    ok_all.append(bool(cond))
    print(("ผ่าน    " if cond else "ไม่ผ่าน ") + name + (f" · {say}" if say else ""))
    return bool(cond)


def example_answer(path: Path) -> dict:
    m = re.search(r"```json\n(.+?)\n```", path.read_text(encoding="utf-8"), re.S)
    return json.loads(m.group(1))


def file_of(res: dict, pattern: str):
    for f in res.get("files", []):
        if re.search(pattern, f["name"]):
            return f
    return None


def summary() -> int:
    n, good = len(ok_all), sum(ok_all)
    print(f"\nรวม {good}/{n} ผ่าน")
    return 0 if good == n else 1
