"""เทสต์กรุ๊ป 8 · QC แบบไม่ต่อ Server ไม่เรียก AI (คำตอบของกรรมการ 8.2 เขียนเองทั้งหมด)

รัน: cd work/v2/F_QC/ทดสอบ && ../../../../server/.venv/Scripts/python.exe -m unittest test_qc -v
(ต้องรัน ทำข้อมูลทดสอบ.py ก่อนครั้งเดียว · ผลที่ได้ (JSON + HTML) เก็บไว้ใน ทดสอบ/ผล/ ให้เปิดดูเองได้)

ปลอมคำตอบของ Server: GET <ANVIL_PATH_URL> = เส้นทางของชิ้น (แบบ lineage.job_paths) · /files/<sha> = ไฟล์จริงจาก ทดสอบ/ข้อมูล/
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE / "ข้อมูล", HERE / "ผล"
NEW = HERE.parent / "ใหม่"
PY = sys.executable
FLOW4, FLOW3 = "เฝ้า 4 เขียน", "เฝ้า 3 เจาะข้อมูล"
BLOBS: dict[str, bytes] = {}


def load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path.parent))
    spec.loader.exec_module(m)
    return m


QC1 = load(NEW / "8.1 ตรวจครบ" / "ตรวจครบ.py", "qc81")
QC3 = load(NEW / "8.3 ทำหน้าผลตรวจ QC" / "ทำหน้าQC.py", "qc83")


def piece(folder: str, only=None, skip=()) -> list[dict]:
    """ไฟล์ของโฟลเดอร์ใน ข้อมูล/ เป็นรายการ item ของชิ้น (ชื่อ sha256 ขนาด) และจำไบต์ไว้ให้ /files/<sha> ตอบ"""
    d = DATA / folder
    items = []
    for f in sorted(d.rglob("*")):
        if not f.is_file() or f.name == "_ชิ้น.json":
            continue
        name = f.relative_to(d).as_posix()
        if (only and not any(name.startswith(o) or name == o for o in only)) or any(name.startswith(s) for s in skip):
            continue
        b = f.read_bytes()
        sha = hashlib.sha256(b).hexdigest()
        BLOBS[sha] = b
        items.append({"name": name, "sha256": sha, "size": len(b)})
    return items


def blob(name: str, data: bytes) -> dict:
    sha = hashlib.sha256(data).hexdigest()
    BLOBS[sha] = data
    return {"name": name, "sha256": sha, "size": len(data)}


def box(label, bid, flow, items, got=(), tokens=0, out="ผ่าน"):
    return {"kind": "box", "flow": flow, "label": label, "box": bid, "round": 1, "status": "DONE", "out_port": out,
            "items": list(items), "got_items": list(got), "metrics": {"tokens": tokens, "seconds": 60.0}, "side": []}


def cross(items, inbox="รับ · ผลเจาะ · เฝ้า 3"):
    return {"kind": "cross", "flow": FLOW4, "inbox": inbox, "from_flow": FLOW3, "send_gate": "ส่งไป เฝ้า 4",
            "found": True, "file_items": list(items)}


def fake_server(steps, items, missing=()):
    path = {"job": "job_test", "flow": FLOW4, "more": 0, "story": [],
            "pieces": [{"packet": "pk_test", "port": "รับงานตรวจ", "items": items, "data": {"folder": "x"},
                        "steps": steps, "cut": False, "total": {"stations": sum(1 for s in steps if s["kind"] == "box")}}]}

    def fetch(tail=""):
        if not tail:
            return json.dumps(path, ensure_ascii=False).encode("utf-8")
        sha = tail.rsplit("/", 1)[-1]
        if sha in BLOBS and sha not in missing:
            return BLOBS[sha]
        raise SystemExit("Server ไม่ให้ข้อมูลเส้นทาง (404): ไฟล์นี้ไม่อยู่ในคลังแล้ว")
    return fetch


def put_inputs(root: Path, port: str, items: list[dict], nid: str) -> Path:
    d = root / "in" / port
    shutil.rmtree(root, ignore_errors=True)
    for it in items:
        f = d / it["name"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(BLOBS[it["sha256"]])
    # ข้อมูลข้างชิ้นที่เครื่องรับงานทำเอง (ไม่ใช่ไฟล์ของข่าว)
    (d / "_data-1.json").write_text(json.dumps({"folder": nid}), encoding="utf-8")
    return root / "in"


# ------------------------------------------------------------------------------------------------- เส้นทางทดสอบ
# รหัสข่าว = 10 ตัวแรกของ sha256 ของลิงก์ข่าว (สัญญาไฟล์ข้อ 1) · เทสต์คิดเองจากลิงก์ เพื่อเทียบกับที่ 8.1 คิด/อ่าน
def hex_id(link: str) -> str:
    return hashlib.sha256(link.encode("utf-8")).hexdigest()[:10]


ID183 = hex_id("https://www.ryt9.com/s/iq/12860183")  # ข่าวเดียวกัน: สายทีม (ไฟล์ใช้เลข 12860183) และสาย v2 (ไฟล์ใช้รหัสนี้)
ID144 = hex_id("https://www.ryt9.com/s/iq/12860144")
ID_SITE2 = hex_id("https://news.example.co.th/economy/gold-price-today")  # ข่าวปลอมจากเว็บที่สอง


def paste(gate: str, items: list[dict]) -> dict:
    """ขั้น "paste" ของเส้นทาง: คำตอบที่คนวางในเกต 📝 วางคำตอบ (ANVIL ข้อ 258 · แบบ lineage._walk)"""
    return {"kind": "paste", "flow": FLOW4, "run_id": "r_test", "gate": gate, "by": "ทดสอบ", "items": list(items),
            "data": "{}", "data_cut": False, "blob_run": "r_test", "packet": "pk_paste"}


def scenario(name: str):
    """(รหัสข่าวที่ควรได้, ไฟล์ที่ QC ได้รับ, เส้นทาง, sha ที่ Server ไม่มีแล้ว)"""
    p183 = piece("ทีม-ต้นทาง-12860183")
    p144 = piece("ทีม-ต้นทาง-12860144")
    v2 = piece(f"v2-{ID183}", skip=("บทความ/",))
    pre3 = lambda pk, lab="2.2 บก.คัดหลักฐาน": box(lab, "b_gztxohe89", FLOW3, pk, pk, 61000, "หลักฐาน")  # noqa: E731
    if name == "Nu-183":  # ชิ้นออกจาก Nu มีแค่บทความ + ใบประเมิน · แพ็กต้นทางเห็นได้ทางเส้นทางเท่านั้น
        nu = piece("ทีม-Nu-12860183")
        draft = {"name": "12860183.md", "sha256": "e1f45a1865a943ec0e8b9e1cc0d39bc07206b10d75a50345eb0adb2d2fc98666", "size": 3191}
        steps = [pre3(p183), cross(p183), box("0.1 บก.วางโครง", "b_y3ejkg0e4", FLOW4, p183, p183, 30000, "แผนข่าว"),
                 box("10 บก.เขียน", "b_ez0l1m9f0", FLOW4, p183, p183, 20000, "ใบสั่งงาน"),
                 box("10 นักเขียน · ค่าเงิน · Toh", "b_w8ys688b5", FLOW4, [draft], p183, 40000, "ร่าง"),
                 box("Nu กรรมการข่าว", "b_nujudge", FLOW4, nu, [draft], 41542)]
        return ID183, nu, steps, {draft["sha256"]}
    if name == "Nu-ทางขาด":  # ทางถูกตัดที่โรงงานที่ไม่ได้เปิดให้ดู: ไม่เห็นใบข่าว ไม่มี _คัดข่าว = รู้รหัสข่าวไม่ได้ ต้องพักงาน ไม่เดา
        nu = piece("ทีม-Nu-12860183")
        steps = [{**cross([]), "hidden": True}, box("Nu กรรมการข่าว", "b_nujudge", FLOW4, nu, [], 41542)]
        return None, nu, steps, set()
    if name == "NuV2-183":
        a = piece("ทีม-NuV2-12860183")
        steps = [pre3(p183), cross(p183), box("0.1 บก.วางโครง", "b_y3ejkg0e4", FLOW4, p183, p183, 30000, "แผนข่าว"),
                 box("10 บก.เขียน", "b_17cd1u8gn", FLOW4, p183, p183, 20000, "ใบสั่งงาน"),
                 box("10 นักเขียน · ค่าเงิน · Toh", "b_02eeck8gn", FLOW4, a, p183, 38000, "ร่าง"),
                 box("รวมงาน · ส่งออก", "b_0pzh59c63", FLOW4, a, a, 0, "ผลงาน")]
        return ID183, a, steps, set()
    if name == "Da-144":  # นักเขียน Da ส่งแพ็กเต็มมากับบทความ (มีแผนข่าว)
        da = piece("ทีม-NuV2Da-12860144")
        plan = [it for it in da if it["name"].startswith("แผนข่าว-")]
        steps = [pre3(p144), cross(p144), box("0.1 บก.วางโครง", "b_y3ejkg0e4", FLOW4, p144 + plan, p144, 30000, "แผนข่าว"),
                 box("10 บก.เขียน", "b_17cd1u8gn", FLOW4, p144 + plan, p144 + plan, 20000, "ใบสั่งงาน"),
                 box("10 นักเขียน · หุ้นรายบริษัท · Da", "b_b1h7ol8gn", FLOW4, da, p144 + plan, 52357, "ร่าง")]
        return ID144, da, steps, set()
    if name in ("v2-183", "v2-183-พลาด", "v2-183-วาง", "v2-183-วางก่อน258", "v2-183-คัดข่าวรุ่นเก่า"):
        draft = piece(f"v2-ร่าง-{ID183}")
        final = piece(f"v2-{ID183}", only=("บทความ/",))
        if name == "v2-183-พลาด":  # นักเกลาลืมตัดส่วนข้อที่ไม่ได้ใช้ + ใส่ลิงก์ที่ไม่มีในแพ็ก + แพ็กไม่มีผลกิ่ง
            text = BLOBS[draft[0]["sha256"]].decode("utf-8") + "\n- [ข่าวเพิ่มเติม](https://example-news.test/boj-hike)\n"
            final = [blob(f"บทความ/{ID183}.md", text.encode("utf-8"))]
            v2 = [it for it in v2 if not it["name"].startswith(("ผลกิ่ง-", "_ข้อเท็จจริงกิ่ง-"))]
        if name == "v2-183-คัดข่าวรุ่นเก่า":  # _คัดข่าว จาก 4.1 รุ่นก่อน 4 ธ.ค. บ่าย (ข่าว = เลขของเว็บ) = ไม่เดา ต้องพักงาน
            kd = next(it for it in v2 if it["name"].endswith(".json") and "_คัดข่าว-" in it["name"])
            doc = json.loads(BLOBS[kd["sha256"]])
            doc["ข่าว"] = "12860183"
            v2 = [it for it in v2 if it is not kd] + [blob(kd["name"], json.dumps(doc, ensure_ascii=False).encode("utf-8"))]
        if name == "v2-183-วาง":  # ทางก๊อปวางหลัง ANVIL ข้อ 258: เส้นทางเดินผ่านขั้น paste ต่อถึงกล่อง 📋 และแพ็กผลเจาะ
            steps = [pre3(v2, "6.2 บก.คัดหลักฐาน v2"), cross(v2, "รับ · ผลเจาะ v2"),
                     box("6.5 📋 รวมโจทย์ · นักเขียน v2", "b_e65", FLOW4, v2, v2, 0, "โจทย์"),
                     paste("6.6 📝 วางคำตอบ · นักเขียน v2", draft),
                     box("7.5 📋 รวมโจทย์ · นักเกลา v2", "b_e75", FLOW4, draft, draft, 0, "โจทย์"),
                     paste("7.6 📝 วางคำตอบ · นักเกลา v2", final)]
            return ID183, final, steps, set()
        if name == "v2-183-วางก่อน258":  # วางก่อนข้อ 258: เส้นทางจบที่เกต (ขั้น start) ไม่รู้ว่ามาจากแพ็กไหน
            return None, final, [{"kind": "start", "flow": FLOW4, "run_id": "r_test", "gate": "7.6 📝 วางคำตอบ · นักเกลา v2",
                                  "items": final, "trace": "tr_test", "packet": "pk_final"}], set()
        steps = [pre3(v2, "6.2 บก.คัดหลักฐาน v2"), cross(v2, "รับ · ผลเจาะ v2"),
                 box("นักเขียน GPT v2 · 📋 รวมโจทย์", "b_v2write", FLOW4, draft, v2, 0, "โจทย์"),
                 box("นักเกลา GPT v2 · 🔌 ส่ง API", "b_v2polish", FLOW4, final, draft, 9000, "ผลงาน")]
        return (None if name == "v2-183-คัดข่าวรุ่นเก่า" else ID183), final, steps, set()
    if name == "E-144":  # ตัวอย่างของชุด E: นักเขียน v2 ที่ใช้ผลเจาะแบบทีม (ไฟล์ใช้เลขของทีม · ไม่มี _คัดข่าว)
        e = DATA / "E-ตัวอย่าง-12860144"
        draft = [blob("บทความ/12860144.md", (e / "ตัวอย่างร่าง-FORTH-12860144.md").read_bytes())]
        final = [blob("บทความ/12860144.md", (e / "ตัวอย่างเกลา-FORTH-12860144-ฉบับเกลา.md").read_bytes())]
        steps = [pre3(p144), cross(p144), box("นักเขียน GPT v2 · 📋 รวมโจทย์", "b_v2write", FLOW4, draft, p144, 0, "โจทย์"),
                 box("นักเกลา GPT v2 · 🔌 ส่ง API", "b_v2polish", FLOW4, final, draft, 9000, "ผลงาน")]
        return ID144, final, steps, set()
    if name == "เว็บอื่น-v2":  # ข่าวจากเว็บที่สอง สาย v2: ใบข่าว ข่าวต้นทาง-<รหัส>.md + _คัดข่าว (ชื่อที่ห้ามเอ่ย)
        pk = piece(f"v2-เว็บอื่น-{ID_SITE2}", skip=("บทความ/",))
        final = piece(f"v2-เว็บอื่น-{ID_SITE2}", only=("บทความ/",))
        steps = [pre3(pk, "6.2 บก.คัดหลักฐาน v2"), cross(pk, "รับ · ผลเจาะ v2"),
                 box("6.3 🔌 ChatGPT API · นักเขียน v2", "b_e63", FLOW4, final, pk, 30000, "ผลงาน")]
        return ID_SITE2, final, steps, set()
    if name == "เว็บอื่น-ทีม":  # ข่าวเดียวกันจากเว็บที่สอง สายทีม: ใบข่าวชื่อตามเว็บ เลขของทีม 0412 ไม่มี _คัดข่าว
        pk = piece("ทีม-เว็บอื่น-0412")
        a = piece("ทีม-เว็บอื่น-บทความ-0412")
        steps = [pre3(pk), cross(pk), box("10 บก.เขียน", "b_17cd1u8gn", FLOW4, pk, pk, 20000, "ใบสั่งงาน"),
                 box("10 นักเขียน · ทองคำ", "b_02eeck8gn", FLOW4, a, pk, 38000, "ร่าง"),
                 box("รวมงาน · ส่งออก", "b_0pzh59c63", FLOW4, a, a, 0, "ผลงาน")]
        return ID_SITE2, a, steps, set()
    if name == "ใบประเมินอย่างเดียว":
        nu = piece("ทีม-Nu-12860183", only=("_ผลประเมิน-รอบ1",))
        return None, nu, [box("Nu กรรมการข่าว", "b_nujudge", FLOW4, nu, [], 100)], set()
    raise KeyError(name)


def run81(name: str):
    nid, items, steps, missing = scenario(name)
    root = OUT / "งาน" / f"8.1-{name}"
    in_dir = put_inputs(root, "รับงานตรวจ", items, nid or "ไม่ทราบรหัส")
    out = root / "out"
    QC1.main(fetch=fake_server(steps, items, missing), in_dir=in_dir, out_dir=out)
    return nid, items, steps, out


def qc1_of(out: Path) -> tuple[dict, Path]:
    f = next((out / "ตรวจแล้ว").rglob("_QCครบ-*.json"))
    return json.loads(f.read_text(encoding="utf-8")), f


# ------------------------------------------------------------------------------------------------- 8.2 กติกา
RULES = NEW / "8.2 กรรมการ QC" / "กรรมการQC.rules.py"
SCHEMA = json.loads((NEW / "8.2 กรรมการ QC" / "กรรมการQC.schema.json").read_text(encoding="utf-8"))
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True}


def job82(name: str, out81: Path) -> Path:
    """โฟลเดอร์งานของ 8.2: ไฟล์ที่ 8.1 ส่งต่อ (โฟลเดอร์ <id>/ หายไปตอนเข้ากล่อง แบบเครื่องรับงาน)"""
    src = next((out81 / "ตรวจแล้ว").iterdir())
    job = OUT / "งาน" / f"8.2-{name}"
    shutil.rmtree(job, ignore_errors=True)
    d = job / "in" / "ตรวจแล้ว"
    shutil.copytree(src, d)
    (d / "_data-1.json").write_text(json.dumps({"folder": src.name}), encoding="utf-8")
    inputs = sorted(f.relative_to(job).as_posix() for f in d.rglob("*") if f.is_file())
    (job / "_form_job.json").write_text(json.dumps({"box_id": "b_qc82", "box_label": "8.2 กรรมการ QC", "ports_out": ["ผลQC", "พักงาน"],
                                                    "inputs": inputs, "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
    return job


def rules(job: Path, stage: str) -> dict:
    out = job / ("_form_before.json" if stage == "before" else "_form_result.json")
    out.unlink(missing_ok=True)
    r = subprocess.run([PY, "-X", "utf8", str(RULES), stage, str(job)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    return json.loads(out.read_text(encoding="utf-8"))


def answer(job: Path, a: dict) -> dict:
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "server"))
    from anvil.worker import schema_errors  # ตัวตรวจ schema ของเครื่องรับงานจริง (อ่านอย่างเดียว)
    bad = schema_errors(a, SCHEMA)
    assert not bad, bad
    (job / "_form_answer.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8")
    return rules(job, "after")


def write_result(job: Path, res: dict, dest: Path) -> None:
    """ทำแบบที่เครื่องรับงานทำกับ _form_result.json: from = ก๊อปทุกไบต์ · json · text"""
    shutil.rmtree(dest, ignore_errors=True)
    for f in res["files"]:
        t = dest / f["name"]
        t.parent.mkdir(parents=True, exist_ok=True)
        if "from" in f:
            shutil.copyfile(job / f["from"], t)
        elif "json" in f:
            t.write_text(json.dumps(f["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            t.write_text(f["text"], encoding="utf-8")


def core(res, src, art, why):
    return {"ผล": res, "ต้นทางว่า": src, "บทความว่า": art, "เหตุผล": why}


def good_nu() -> dict:
    """คำตอบที่ดีของกรรมการสำหรับบทความ Nu ข่าว 12860183 (ลอกข้อความจากไฟล์จริง)"""
    return {"port": "ผลQC", "record": {
        "แกนข่าว": {
            "เกิดอะไรขึ้น": core("บางส่วน", "คาซูโอะ อุเอดะ ผู้ว่าการ BOJ กล่าวว่า BOJ จะพิจารณาแนวโน้มปรับขึ้นอัตราดอกเบี้ยในการประชุมนโยบายการเงินทุกครั้ง",
                                 "BOJ จะวิเคราะห์ข้อมูลเศรษฐกิจ ราคา และภาวะการเงินเพื่อประกอบการตัดสินใจนโยบายในการประชุมแต่ละครั้ง",
                                 "บอกคำกล่าวของอุเอดะ แต่ไม่บอกว่าเป็นสัญญาณขึ้นดอกเบี้ยและค่าเงินไม่ขยับ"),
            "ทำไม": core("ไม่มี", "การรักษาเสถียรภาพของอัตราเงินเฟ้อพื้นฐานให้อยู่ที่ระดับประมาณ 2% มีความสำคัญมากยิ่งขึ้น", "", "ไม่มีเรื่องเงินเฟ้อพื้นฐานเลย"),
            "ใครได้รับผลกระทบ": core("ไม่มี", "", "", "ไม่บอกว่าใครได้หรือเสีย")},
        "ข้อมูลใหม่ที่ใช้": [],
        "เบื้องหลัง": {"ผล": "ไม่มี", "บทความว่า": "", "เหตุผล": "ไม่มีดอกเบี้ย 1.25% หรือการขึ้นครั้งก่อน"},
        "ผลกระทบ": {"ผล": "ไม่มี", "บทความว่า": "", "เหตุผล": "ไม่บอกผลต่อค่าเงินหรือผู้ถือเยน"},
        "ข้อมูลหาย": [
            {"ขั้น": "บทความ", "ข้อมูล": "ตลาดให้โอกาสขึ้นดอกเบี้ย 86.4%", "รหัส": "-",
             "ไฟล์ก่อนหน้าว่า": "ตลาดให้น้ำหนักโอกาสขึ้น 25 จุดฐานไว้ที่ 86.4% วันที่ 30 พ.ย. เพิ่มจาก 78.9% วันที่ 27 พ.ย.",
             "ผลต่อข่าว": "ผู้อ่านไม่รู้ว่าตลาดเชื่อเกือบเต็มที่"},
            {"ขั้น": "บทความ", "ข้อมูล": "ราคา USD/JPY ณ เที่ยงโตเกียว", "รหัส": "-",
             "ไฟล์ก่อนหน้าว่า": "ดอลลาร์สหรัฐเคลื่อนไหวที่ 159.50-159.51 เยน", "ผลต่อข่าว": "ข่าวค่าเงินที่ไม่มีราคาค่าเงิน"}],
        "คะแนน": {"แกนข่าว": {"คะแนน": 2, "เหตุผล": "มีแค่คำกล่าว ขาดเหตุและผู้ได้เสีย"},
                  "ข้อมูลใหม่": {"คะแนน": 0, "เหตุผล": "ไม่ใช้ข้อมูลใหม่ที่นักเจาะหามาเลย"},
                  "เบื้องหลัง": {"คะแนน": 0, "เหตุผล": "ไม่มีเบื้องหลัง"},
                  "ผลกระทบ": {"คะแนน": 0, "เหตุผล": "ไม่มีผลกระทบ"},
                  "ไม่หายระหว่างทาง": {"คะแนน": 1, "เหตุผล": "ข้อที่ บก.คัดให้ใช้ได้หายตอนเขียนเกือบหมด"}},
        "สรุป": "บทความเก็บได้แค่คำกล่าวของอุเอดะ ตัวเลขโอกาสขึ้นดอกเบี้ยและราคาค่าเงินที่ผ่านการคัดแล้วหายตอนเขียน",
        "เหตุผลที่พักงาน": ""}}


def good_v2() -> dict:
    a = good_nu()
    r = a["record"]
    r["แกนข่าว"]["เกิดอะไรขึ้น"] = core("ครบ", "คาซูโอะ อุเอดะ ผู้ว่าการ BOJ กล่าวว่า BOJ จะพิจารณาแนวโน้มปรับขึ้นอัตราดอกเบี้ยในการประชุมนโยบายการเงินทุกครั้ง",
                                        "BOJ จะพิจารณาแนวโน้มการขึ้นอัตราดอกเบี้ยในการประชุมนโยบายการเงินทุกครั้ง", "เล่าสัญญาณขึ้นดอกเบี้ยตรงกับต้นทาง")
    r["แกนข่าว"]["ทำไม"] = core("ครบ", "การรักษาเสถียรภาพของอัตราเงินเฟ้อพื้นฐานให้อยู่ที่ระดับประมาณ 2% มีความสำคัญมากยิ่งขึ้น",
                                "เงินเฟ้อพื้นฐานของโตเกียวเดือน พ.ย. อยู่ที่ 2.8% ใกล้เป้าหมาย 2%", "มีเงินเฟ้อพื้นฐานเป็นเหตุ")
    r["แกนข่าว"]["ใครได้รับผลกระทบ"] = core("บางส่วน", "", "ผู้ที่กู้เงินสกุลเยนจะมีต้นทุนสูงขึ้นหาก BOJ ขึ้นดอกเบี้ยจริง", "บอกผู้กู้และผู้ฝากเยน ไม่บอกผู้ส่งออก")
    r["ข้อมูลใหม่ที่ใช้"] = [{"ข้อมูล": "โอกาสขึ้นดอกเบี้ย 86.4%", "รหัส": "T2", "มาจาก": "ผลเจาะ",
                             "บทความว่า": "ตลาดอนุพันธ์สะท้อนโอกาสขึ้นดอกเบี้ย 25 จุดฐานราว 86.4%", "มีประโยชน์": "มาก", "เหตุผล": "บอกว่าตลาดเชื่อแค่ไหน"},
                            {"ข้อมูล": "เงินเฟ้อพื้นฐานโตเกียว 2.8%", "รหัส": "B1-1", "มาจาก": "ผลกิ่ง",
                             "บทความว่า": "เงินเฟ้อพื้นฐานของโตเกียวเดือน พ.ย. อยู่ที่ 2.8%", "มีประโยชน์": "มาก", "เหตุผล": "อธิบายเหตุผลของ BOJ"}]
    r["เบื้องหลัง"] = {"ผล": "มี", "บทความว่า": "BOJ ปรับขึ้นอัตราดอกเบี้ยนโยบายจาก 1.0% เป็น 1.25% เมื่อเดือน ก.ย.", "เหตุผล": "มีการขึ้นครั้งก่อน"}
    r["ผลกระทบ"] = {"ผล": "บางส่วน", "บทความว่า": "ผู้ถือเงินฝากสกุลเยนอาจได้ผลตอบแทนเพิ่ม", "เหตุผล": "บอกผู้กู้และผู้ฝาก"}
    r["ข้อมูลหาย"] = [{"ขั้น": "ร่างแรก", "ข้อมูล": "ราคาปิด USD/JPY 159.27", "รหัส": "P1", "ไฟล์ก่อนหน้าว่า": "P1 USD/JPY ปิด 159.27",
                       "ผลต่อข่าว": "ผู้อ่านไม่เห็นว่าเยนขยับเท่าไรทั้งวัน"}]
    r["คะแนน"] = {"แกนข่าว": {"คะแนน": 4, "เหตุผล": "ครบเกือบทั้งหมด"}, "ข้อมูลใหม่": {"คะแนน": 4, "เหตุผล": "ใช้ตัวเลขตลาดและเงินเฟ้อ"},
                  "เบื้องหลัง": {"คะแนน": 4, "เหตุผล": "มีการขึ้นครั้งก่อน"}, "ผลกระทบ": {"คะแนน": 3, "เหตุผล": "บอกผู้กู้ผู้ฝาก"},
                  "ไม่หายระหว่างทาง": {"คะแนน": 4, "เหตุผล": "หายแค่ราคาปิด"}}
    r["สรุป"] = "บทความเก็บแกนข่าวและข้อมูลใหม่ได้เกือบครบ เสียแค่ราคาปิดที่นักเขียนเลือกไม่ใช้"
    return a


# ------------------------------------------------------------------------------------------------- เทสต์
class T1_numbers_and_outlets(unittest.TestCase):
    def test_numbers(self):
        n = QC1.numbers("ดอลลาร์ 159.50-159.51 เยน รวม 1,234.50 ล้าน ปี 2569 วันที่ 17 เวลา 10:47 ดู https://x.test/12345 และ ๘๖.๔%")
        self.assertEqual(set(n), {"159.5", "159.51", "1234.5", "86.4"})

    def test_outlets(self):
        leaks = QC1.outlet_leaks("ตามรายงานของบลูมเบิร์ก ราคาขึ้น · ข้อมูลจาก https://www.reuters.com/markets/x")
        self.assertEqual({x["ชื่อ"] for x in leaks if x["ความแรง"] == "แน่"}, {"Bloomberg", "Reuters", "ลิงก์ reuters.com"})
        weak = QC1.outlet_leaks("หุ้น AP ปรับขึ้น")
        self.assertTrue(weak and all(x["ความแรง"] == "ต้องดูเอง" for x in weak))
        self.assertEqual(QC1.outlet_leaks("ธนาคารแห่งประเทศญี่ปุ่นระบุว่าเงินเฟ้อใกล้เป้า"), [])
        # ชื่อที่ห้ามเอ่ยของข่าวนี้ (เว็บไหนก็ได้): ไม่อยู่ในรายชื่อคงที่ แต่ต้องจับได้ทั้งชื่อและลิงก์ · ไม่นับซ้ำกับคำที่ทับกัน
        bans = ["example", "news.example.co.th", "สำนักข่าวตัวอย่างไทย", "ตัวอย่างไทย"]
        text = "สำนักข่าวตัวอย่างไทยรายงานว่า ราคาขึ้น ดู https://news.example.co.th/economy/x"
        self.assertEqual([x for x in QC1.outlet_leaks(text) if x["ความแรง"] == "แน่"], [])  # รายชื่อคงที่อย่างเดียวไม่รู้จักชื่อพวกนี้
        got = {x["ชื่อ"] for x in QC1.outlet_leaks(text, bans) if x["ความแรง"] == "แน่"}
        self.assertIn("ลิงก์ news.example.co.th", got)
        self.assertIn("สำนักข่าวตัวอย่างไทย (ชื่อที่ห้ามเอ่ยของข่าวนี้)", got)
        self.assertNotIn("ตัวอย่างไทย (ชื่อที่ห้ามเอ่ยของข่าวนี้)", got)

    def test_news_id_and_card(self):
        """รหัสข่าวสูตรเดียวกับ 4.1 เฝ้า 1 · ใบข่าวรู้จากเนื้อไฟล์ ไม่ใช่จากชื่อ · ชื่อที่ห้ามเอ่ยของใบข่าวสายทีม"""
        card = (DATA / "ทีม-เว็บอื่น-0412" / "ข้อมูลดิบ" / "เว็บตัวอย่าง-0412.md").read_text(encoding="utf-8")
        link = QC1.card_link(card)
        self.assertEqual(link, "https://news.example.co.th/economy/gold-price-today")
        self.assertEqual(QC1.news_id(link), ID_SITE2)
        self.assertEqual(QC1.news_id("https://www.ryt9.com/s/iq/12860183"), ID183)
        self.assertRegex(ID183, r"^[0-9a-f]{10}$")
        host, bans = QC1.card_banned(link, card)
        self.assertEqual(host, "news.example.co.th")
        self.assertEqual(bans, ["example", "news.example.co.th", "สำนักข่าวตัวอย่างไทย", "ตัวอย่างไทย"])
        self.assertIsNone(QC1.card_link("# ผลเจาะ\n- ลิงก์ต้นทาง: <https://a.test/x>\n"))  # ไม่มีหัวข้อ ## เนื้อข่าว = ไม่ใช่ใบข่าว
        self.assertIsNone(QC1.card_link("## เนื้อข่าว\nข้อความ\n"))  # ไม่มีลิงก์ = ไม่ใช่ใบข่าว
        self.assertTrue(QC1.is_article("0412.md") and QC1.is_article(f"บทความ/{ID183}.md") and QC1.is_article("[48.6]12860183.md"))
        self.assertFalse(QC1.is_article("ryt9-12860183.md") or QC1.is_article("ข้อมูลดิบ/0412.md"))

    def test_word_count(self):
        p = QC1.article_parts("# หัว\n\nก" * 1 + "ข" * 499 + " FORTH 12 บาท\n\n## ที่มา\n- [ลิงก์ยาว](https://a.test)\n")
        self.assertEqual(p["พาดหัว"], "หัว")
        self.assertTrue(100 <= p["จำนวนคำโดยประมาณ"] <= 110, p)


class T2_check_81(unittest.TestCase):
    def test_team_nu_pack_only_on_path(self):
        nid, items, steps, out = run81("Nu-183")
        q, f = qc1_of(out)
        self.assertLess(f.stat().st_size, 64 * 1024)
        self.assertEqual((q["สาย"], q["แพ็ก"]), ("ทีม-Nu", "ทีม"))
        # สายทีม: ไฟล์ใช้เลขของทีม ไม่มี _คัดข่าว → รหัสข่าวคิดจากลิงก์ในใบข่าว (ใบข่าวยังชื่อตามเว็บ หาจากเนื้อไฟล์)
        self.assertEqual((q["ข่าว"], q["รหัสไฟล์"]), (nid, "12860183"))
        self.assertIn("คิดจากลิงก์ในใบข่าว", q["รหัสข่าวมาจาก"])
        self.assertEqual(f.name, f"_QCครบ-{nid}-ทีม-Nu.json")
        self.assertEqual(f.parent.name, nid)
        self.assertIn("สำนักข่าวอินโฟเควสท์", q["ชื่อที่ห้ามเอ่ย"])  # ผู้ส่งในใบข่าว
        st = {s["ขั้น"]: s for s in q["ขั้น"]}
        for k in ("ข่าวต้นทาง", "ใบงาน", "ผลเจาะ", "ผลตรวจตัวเลข", "ผลคัดหลักฐาน"):
            self.assertEqual(st[k]["สถานะ"], "พบ", k)
            self.assertFalse(st[k]["ติดมากับชิ้น"])
        self.assertEqual(Path(st["ข่าวต้นทาง"]["ไฟล์"]).parent.name, "ข้อมูลดิบ")  # ใบข่าวจริง ไม่ใช่ รายละเอียดข่าว ใน ข้อเสนอเดิม/
        self.assertEqual(q["ขั้นที่ขาด"], [])
        self.assertNotIn("ร่างแรก", st)  # ร่างของ Toh ไม่อยู่ในคลังแล้ว = ไม่มีร่างแรก (ไม่พัง)
        d = f.parent
        for it in items:  # ไฟล์ที่ได้รับ ตรงทุกไบต์
            self.assertEqual(hashlib.sha256((d / it["name"]).read_bytes()).hexdigest(), it["sha256"])
        self.assertTrue((d / "ทางเดิน" / Path(st["ข่าวต้นทาง"]["ไฟล์"]).name).exists())
        self.assertFalse((d / "_data-1.json").exists())
        f_ = q["ข้อมูลใหม่"]
        self.assertEqual(f_["ข่าวต้นทาง"]["ตัวเลขในบทความ"], 0)
        self.assertFalse(any(r["ค่า"] in ("12860183", "RYT9") for r in f_["รายการ"]))  # เลขของทีมและชื่อเว็บไม่ใช่ข้อมูลใหม่
        row = next(r for r in f_["รายการ"] if r["ค่า"] == "86.4%" or r["ค่า"] == "86.4")
        self.assertEqual(row["หายที่"], "นักเขียน/นักเกลา")
        self.assertIn("ผลคัดหลักฐาน", row["ผ่าน"])
        self.assertEqual(q["โทเคน"]["ทั้งทางที่เห็น"], 61000 + 30000 + 20000 + 40000 + 41542)
        self.assertEqual(q["โทเคน"]["ตามโรงงาน"][FLOW3], 61000)
        print("\n  Nu-183:", q["สรุปสั้น"])

    def test_team_nuv2_and_da(self):
        _, _, _, out = run81("NuV2-183")
        q, _ = qc1_of(out)
        self.assertEqual(q["สาย"], "ทีม-NuV2")
        print("\n  NuV2-183:", q["สรุปสั้น"])
        _, _, _, out = run81("Da-144")
        q, f = qc1_of(out)
        self.assertEqual(q["สาย"], "ทีม-NuV2")
        st = {s["ขั้น"]: s for s in q["ขั้น"]}
        self.assertEqual(st["แผนข่าว"]["สถานะ"], "พบ")
        self.assertTrue(st["แผนข่าว"]["ติดมากับชิ้น"])
        self.assertFalse((f.parent / "ทางเดิน").exists())  # ทุกขั้นติดมากับชิ้นแล้ว ไม่ต้องดึงเพิ่ม
        self.assertLess(q["ข้อมูลใหม่"]["ข่าวต้นทาง"]["ตัวเลขในบทความ"], q["ข้อมูลใหม่"]["ข่าวต้นทาง"]["ตัวเลขทั้งหมด"])
        self.assertEqual(q["ข่าว"], ID144)
        print("  Da-144:", q["สรุปสั้น"])

    def test_v2_ids(self):
        _, _, _, out = run81("v2-183")
        q, f = qc1_of(out)
        self.assertEqual((q["สาย"], q["แพ็ก"]), ("v2", "v2"))
        self.assertEqual(q["ขั้นที่ขาด"], [])
        # สาย v2: รหัส ลิงก์ ชื่อที่ห้ามเอ่ย อ่านจาก _คัดข่าว (ห้ามคิดเอง) · ใบข่าว = ข่าวต้นทาง-<รหัส>.md
        self.assertEqual((q["ข่าว"], q["รหัสไฟล์"], q["ลิงก์ข่าว"]), (ID183, ID183, "https://www.ryt9.com/s/iq/12860183"))
        self.assertTrue(q["รหัสข่าวมาจาก"].startswith("อ่านจาก _คัดข่าว-"))
        st = {s["ขั้น"]: s for s in q["ขั้น"]}
        self.assertEqual(Path(st["ข่าวต้นทาง"]["ไฟล์"]).name, f"ข่าวต้นทาง-{ID183}.md")
        self.assertEqual(st["คัดข่าว"]["สถานะ"], "พบ")
        ids = {r["รหัส"]: r for r in q["รหัสข้อเท็จจริง"]["รายการ"]}
        self.assertEqual(ids["T2"]["ผล"], "ถึง")
        self.assertEqual(ids["T4"]["ผล"], "ตัดตามผลตรวจ (ถูกแล้ว)")
        self.assertEqual((ids["P1"]["ผล"], ids["P1"]["หายที่"]), ("ไม่ถึง", "นักเขียน (บอกเหตุผลไว้)"))
        self.assertIn("ราคาปิด", ids["P1"]["นักเขียนบอกว่า"])
        self.assertEqual(ids["B1-1"]["ผล"], "ถึง")
        self.assertEqual(ids["R1"]["ผล"], "ถึง")
        self.assertEqual(ids["R2"]["ผล"], "ถึง")
        self.assertEqual(ids["T6"]["ผล"], "ตรวจด้วยโปรแกรมไม่ได้")
        self.assertEqual(q["รหัสข้อเท็จจริง"]["แก่นข่าว"]["ส่วนประกอบที่ถึงบทความ"], ["T2"])  # T1 ไม่มีตัวเลข = ตัดสินไม่ได้
        self.assertFalse(q["ข้อที่ไม่ได้ใช้"]["ส่วนนี้หลุดในบทความ"])
        self.assertEqual(len(q["ข้อที่ไม่ได้ใช้"]["รายการ"]), 2)
        self.assertEqual(q["ลิงก์"]["ไม่มีในแพ็ก"], [])
        self.assertTrue((f.parent / "ทางเดิน" / f"ร่างแรก-{ID183}.md").exists())
        self.assertIn("ร่างแรก", q["ข้อมูลใหม่"]["ขั้นที่ตรวจ"])
        self.assertEqual([x for x in q["ชื่อสำนักข่าวหลุด"] if x["ความแรง"] == "แน่"], [])
        print("\n  v2-183:", q["สรุปสั้น"])

    def test_team_and_v2_same_news_same_id(self):
        """ข่าวเดียวกัน: สายทีม (ใบข่าวชื่อตามเว็บ คิดรหัสเอง) กับสาย v2 (อ่านจาก _คัดข่าว) ได้รหัสเดียวกัน → 8.4 รวมเป็นแท็บเดียวกัน"""
        got = {}
        for name in ("Nu-183", "NuV2-183", "v2-183"):
            _, _, _, out = run81(name)
            q, f = qc1_of(out)
            got[name] = (q["ข่าว"], f.parent.name, f.name.split("-")[1])
        self.assertEqual({v for v in got.values()}, {(ID183, ID183, ID183)}, got)

    def test_paste_path_258(self):
        """ทางก๊อปวาง (📝 วางคำตอบ หลัง ANVIL ข้อ 258) ให้ผลเท่าทาง API · วางก่อนข้อ 258 = พักงานพร้อมเหตุผล"""
        _, _, _, out = run81("v2-183")
        api = qc1_of(out)[0]
        _, _, _, out = run81("v2-183-วาง")
        q, _ = qc1_of(out)
        self.assertEqual((q["ข่าว"], q["สาย"], q["แพ็ก"], q["ขั้นที่ขาด"]), (ID183, "v2", "v2", []))
        self.assertEqual({r["รหัส"]: r["ผล"] for r in q["รหัสข้อเท็จจริง"]["รายการ"]},
                         {r["รหัส"]: r["ผล"] for r in api["รหัสข้อเท็จจริง"]["รายการ"]})
        self.assertEqual(len(q["ข้อที่ไม่ได้ใช้"]["รายการ"]), 2)  # เจอร่างแรกของนักเขียนผ่านขั้น paste
        _, _, _, out = run81("v2-183-วางก่อน258")
        self.assertFalse((out / "ตรวจแล้ว").exists())
        held = list((out / "พักงาน").rglob("พักงาน-QC-*.md"))
        self.assertEqual(len(held), 1)
        self.assertIn("ข้อ 258", held[0].read_text(encoding="utf-8"))

    def test_second_website(self):
        """ข่าวจากเว็บที่สอง (ไม่ใช่เว็บเดิม): สาย v2 และสายทีมได้รหัสเดียวกัน · ชื่อที่ห้ามเอ่ยของเว็บนั้นจับได้"""
        _, _, _, out = run81("เว็บอื่น-v2")
        q, f = qc1_of(out)
        self.assertEqual((q["ข่าว"], q["สาย"], q["แพ็ก"], q["เว็บต้นทาง"]), (ID_SITE2, "v2", "v2", "news.example.co.th"))
        self.assertEqual(q["ขั้นที่ขาด"], [])
        st = {s["ขั้น"]: s for s in q["ขั้น"]}
        self.assertEqual(Path(st["ข่าวต้นทาง"]["ไฟล์"]).name, f"ข่าวต้นทาง-{ID_SITE2}.md")
        leaks = {x["ชื่อ"] for x in q["ชื่อสำนักข่าวหลุด"] if x["ความแรง"] == "แน่"}
        self.assertIn("สำนักข่าวตัวอย่างไทย (ชื่อที่ห้ามเอ่ยของข่าวนี้)", leaks)
        self.assertIn("ลิงก์ news.example.co.th", leaks)
        self.assertEqual(q["ข้อมูลใหม่"]["ข่าวต้นทาง"], {**q["ข้อมูลใหม่"]["ข่าวต้นทาง"], "ตัวเลขทั้งหมด": 3, "ตัวเลขในบทความ": 2})
        ids = {r["รหัส"]: r["ผล"] for r in q["รหัสข้อเท็จจริง"]["รายการ"]}
        self.assertEqual(ids, {"T1": "ถึง", "T2": "ถึง", "R1": "ถึง"})
        print("\n  เว็บอื่น-v2:", q["สรุปสั้น"])
        _, _, _, out = run81("เว็บอื่น-ทีม")
        t, ft = qc1_of(out)
        self.assertEqual((t["ข่าว"], t["รหัสไฟล์"], t["แพ็ก"], t["สาย"]), (ID_SITE2, "0412", "ทีม", "ทีม-NuV2"))
        self.assertEqual(ft.parent.name, f.parent.name)  # โฟลเดอร์ <รหัสข่าว>/ เดียวกัน = 8.4 รวมแท็บได้
        self.assertEqual(Path([s for s in t["ขั้น"] if s["ขั้น"] == "ข่าวต้นทาง"][0]["ไฟล์"]).name, "เว็บตัวอย่าง-0412.md")
        self.assertEqual(t["ชื่อที่ห้ามเอ่ย"], ["example", "news.example.co.th", "สำนักข่าวตัวอย่างไทย", "ตัวอย่างไทย"])
        self.assertEqual([x for x in t["ชื่อสำนักข่าวหลุด"] if x["ความแรง"] == "แน่"], [])
        self.assertEqual(t["ขั้นที่ขาด"], [])
        print("  เว็บอื่น-ทีม:", t["สรุปสั้น"])
        # 8.2 แนบใบข่าวชื่อตามเว็บ และไฟล์ของขั้นด้วยเลขของทีม · ไฟล์ผลใช้รหัสข่าว
        before = rules(job82("เว็บอื่น-ทีม", out), "before")
        self.assertNotIn("error", before)
        names = {Path(p).name for p in before["attach"]}
        self.assertTrue({"เว็บตัวอย่าง-0412.md", "ผลเจาะ-0412.md", "ผลคัดหลักฐาน-0412.md", f"_QCครบ-{ID_SITE2}-ทีม-NuV2.json"} <= names, names)
        self.assertIn(f"ข่าว {ID_SITE2}", before["prompt"])

    def test_no_id_is_held(self):
        """รู้รหัสข่าวไม่ได้ = พักงานพร้อมเหตุผล ไม่เดาจากชื่อไฟล์: ทางถูกตัดจนไม่เห็นใบข่าว · _คัดข่าว รุ่นเก่า (ข่าว = เลขของเว็บ)"""
        for name, want in (("Nu-ทางขาด", "หาใบข่าวต้นทางไม่เจอ"), ("v2-183-คัดข่าวรุ่นเก่า", "ไม่ใช่รหัสข่าว 10 ตัวอักษร")):
            _, _, _, out = run81(name)
            self.assertFalse((out / "ตรวจแล้ว").exists(), name)
            held = list((out / "พักงาน").rglob("พักงาน-QC-*.md"))
            self.assertEqual(len(held), 1, name)
            self.assertIn(want, held[0].read_text(encoding="utf-8"))

    def test_v2_polisher_slip(self):
        _, _, _, out = run81("v2-183-พลาด")
        q, _ = qc1_of(out)
        self.assertTrue(q["ข้อที่ไม่ได้ใช้"]["ส่วนนี้หลุดในบทความ"])
        self.assertEqual(q["ลิงก์"]["ไม่มีในแพ็ก"], ["https://example-news.test/boj-hike"])
        self.assertIn("ผลกิ่ง (นักเจาะกิ่ง) (5.2 สั่งค้นเอกสาร)", q["ขั้นที่ขาด"])
        ids = {r["รหัส"]: r for r in q["รหัสข้อเท็จจริง"]["รายการ"]}
        self.assertEqual(ids["P1"]["ผล"], "ไม่ถึง")  # เลขในส่วนข้อที่ไม่ได้ใช้ ไม่นับว่าถึงบทความ
        print("\n  v2-183-พลาด:", q["สรุปสั้น"])

    def test_e_sample_team_pack_in_v2_lane(self):
        _, _, _, out = run81("E-144")
        q, _ = qc1_of(out)
        self.assertEqual((q["สาย"], q["แพ็ก"]), ("v2-แพ็กทีม", "ทีม"))
        self.assertEqual(len(q["ข้อที่ไม่ได้ใช้"]["รายการ"]), 5)
        self.assertFalse(q["ข้อที่ไม่ได้ใช้"]["ส่วนนี้หลุดในบทความ"])
        print("\n  E-144:", q["สรุปสั้น"], "· ลิงก์ไม่มีในแพ็ก", q["ลิงก์"]["ไม่มีในแพ็ก"])

    def test_review_only_is_held(self):
        _, _, _, out = run81("ใบประเมินอย่างเดียว")
        self.assertFalse((out / "ตรวจแล้ว").exists())
        held = list((out / "พักงาน").rglob("พักงาน-QC-*.md"))
        self.assertEqual(len(held), 1)
        self.assertIn("ไม่มีบทความ", held[0].read_text(encoding="utf-8"))


class T3_judge_82_and_page_83(unittest.TestCase):
    def full(self, name, good):
        nid, items, steps, out81 = run81(name)
        job = job82(name, out81)
        before = rules(job, "before")
        self.assertNotIn("error", before)
        names = [Path(p).name for p in before["attach"]]
        q1 = json.loads(next((out81 / "ตรวจแล้ว").rglob("_QCครบ-*.json")).read_text(encoding="utf-8"))
        card = next(Path(s["ไฟล์"]).name for s in q1["ขั้น"] if s["ขั้น"] == "ข่าวต้นทาง")
        self.assertIn(card, names)  # ใบข่าวต้นทางตามชื่อที่ 8.1 หาได้ (สายทีม = ชื่อตามเว็บ · สาย v2 = ข่าวต้นทาง-<รหัส>.md)
        self.assertIn(f"ใบข่าวต้นทาง (บอกว่าเกิดอะไรขึ้น): ", before["prompt"])
        self.assertIn(f"ผลเจาะ-{q1['รหัสไฟล์']}.md", names)
        self.assertTrue(any(n.startswith("_QCครบ-") for n in names))
        self.assertFalse(any("/ข้อเสนอเดิม/" in p or "/ต้นฉบับ/" in p for p in before["attach"]))
        res = answer(job, good)
        self.assertNotIn("error", res, res.get("error"))
        self.assertEqual(res["port"], "ผลQC")
        got = {f["name"] for f in res["files"]}
        self.assertFalse(any(n.endswith("/_data-1.json") and n.count("/") == 1 for n in got))
        self.assertTrue(any(n.startswith(f"{nid}/_QC-") for n in got))
        # ไฟล์ทุกไฟล์ที่ 8.1 ส่งมา (ไม่นับข้อมูลข้างชิ้น) ส่งต่อครบด้วย from
        src = next((out81 / "ตรวจแล้ว").iterdir())
        for f in src.rglob("*"):
            if f.is_file():
                self.assertIn(f"{nid}/{f.relative_to(src).as_posix()}", got)
        res_dir = OUT / "งาน" / f"8.2-{name}-ผล"
        write_result(job, res, res_dir)
        # 8.3: เส้นทางเดิม + สถานี 8.1 และ 8.2
        files81 = [blob(f.relative_to(src).as_posix(), f.read_bytes()) for f in sorted(src.rglob("*")) if f.is_file()]
        d82 = res_dir / nid
        files82 = [blob(f.relative_to(d82).as_posix(), f.read_bytes()) for f in sorted(d82.rglob("*")) if f.is_file()]
        steps83 = steps + [box("8.1 ตรวจครบ", "b_qc81", FLOW4, files81, items, 0, "ตรวจแล้ว"),
                           box("8.2 กรรมการ QC", "b_qc82", FLOW4, files82, files81, 15000, "ผลQC")]
        root = OUT / "งาน" / f"8.3-{name}"
        in83 = put_inputs(root, "รับ", files82, nid)
        out83 = root / "out"
        page = QC3.main(fetch=fake_server(steps83, files82), in_dir=in83, out_dir=out83)[0]
        html = page.read_text(encoding="utf-8")
        import re
        m = re.search(r'<script id="data" type="application/json">([\s\S]*?)</script>', html)
        data = json.loads(m.group(1))
        L = data["lanes"][0]
        self.assertEqual((data["news"], L["สาย"]), (nid, json.loads((d82 / next(f for f in got if "/_QC-" in f).split("/", 1)[1]).read_text(encoding="utf-8"))["สาย"]))
        self.assertIn(L["article"], data["text"])
        self.assertIsNotNone(data["text"][L["article"]])
        for f in d82.rglob("*"):  # ส่งต่อไฟล์ที่ได้รับครบ
            if f.is_file():
                self.assertTrue((out83 / "หน้า QC" / nid / f.relative_to(d82)).exists(), f)
        keep = OUT / page.name
        shutil.copyfile(page, keep)
        return data, keep

    def test_team_nu_full(self):
        data, page = self.full("Nu-183", good_nu())
        self.assertEqual(data["lanes"][0]["qc2"]["คะแนนรวม"], 3)
        print("\n  หน้า:", page.name)

    def test_v2_full(self):
        data, page = self.full("v2-183", good_v2())
        self.assertEqual(data["lanes"][0]["qc2"]["คะแนนรวม"], 19)
        print("\n  หน้า:", page.name)

    def test_nuv2_full(self):
        a = good_nu()
        r = a["record"]
        r["แกนข่าว"]["เกิดอะไรขึ้น"]["บทความว่า"] = "BOJ จะวิเคราะห์กิจกรรมทางเศรษฐกิจ ราคา และภาวะการเงิน เพื่อตัดสินใจนโยบายในการประชุมแต่ละครั้ง"
        self.full("NuV2-183", a)

    def test_bad_answers_are_sent_back(self):
        _, _, _, out81 = run81("Nu-183")
        job = job82("Nu-183-ผิด", out81)
        rules(job, "before")
        cases = []
        a = good_nu(); a["record"]["แกนข่าว"]["เกิดอะไรขึ้น"]["บทความว่า"] = "BOJ ประกาศขึ้นดอกเบี้ยทันทีเป็น 1.5%"
        cases.append((a, "หาข้อความ"))
        a = good_nu(); a["record"]["คะแนน"]["แกนข่าว"]["คะแนน"] = 5
        cases.append((a, "ได้ไม่เกิน 3"))
        a = good_nu(); a["record"]["ข้อมูลหาย"][0]["ขั้น"] = "แผนข่าว"
        cases.append((a, "ไม่มีไฟล์ของขั้น แผนข่าว"))
        a = good_nu(); a["record"]["ข้อมูลหาย"][0]["ขั้น"] = "ร่างแรก"
        cases.append((a, "ไม่มีไฟล์ของขั้น ร่างแรก"))
        a = good_nu(); a["record"]["ข้อมูลหาย"][0]["รหัส"] = "T9"
        cases.append((a, "ไม่มีในรายชื่อรหัส"))
        a = good_nu(); a["port"] = "พักงาน"; a["record"]["เหตุผลที่พักงาน"] = "บทความเขียนไม่ดี ไม่อยากตรวจต่อเลยครับ"
        cases.append((a, "ต้องตรวจ ไม่พักงาน"))
        a = good_nu(); a["record"]["เบื้องหลัง"] = {"ผล": "ไม่มี", "บทความว่า": "คาซูโอะ อุเอดะ ผู้ว่าการธนาคารกลางญี่ปุ่น (BOJ)", "เหตุผล": "x"}
        cases.append((a, "ให้เลือกอย่างใดอย่างหนึ่ง"))
        a = good_nu(); a["record"]["คะแนน"]["ข้อมูลใหม่"]["เหตุผล"] = "บรรทัดหนึ่ง\nบรรทัดสอง"
        cases.append((a, "บรรทัดเดียว"))
        for a, want in cases:
            res = answer(job, a)
            self.assertIn("error", res, want)
            self.assertTrue(res["retry"])
            self.assertIn(want, res["error"])

    def test_missing_81_stops_before_ai(self):
        _, _, _, out81 = run81("Nu-183")
        job = job82("Nu-183-ไม่ผ่าน81", out81)
        info = json.loads((job / "_form_job.json").read_text(encoding="utf-8"))
        for p in info["inputs"]:
            if "_QCครบ-" in p:
                (job / p).unlink()
        info["inputs"] = [p for p in info["inputs"] if "_QCครบ-" not in p]
        (job / "_form_job.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        res = rules(job, "before")
        self.assertFalse(res["retry"])
        self.assertIn("_QCครบ", res["error"])


class T4_page_in_node(unittest.TestCase):
    """รันสคริปต์ของหน้าใน node ด้วย DOM ปลอม (ไม่ใช้เบราว์เซอร์): หน้ารีพอทเดี่ยว และหน้าอ่านของ 🔗 ที่รวม 3 สายของข่าวเดียวกัน
    (สายทีม 2 สายกับสาย v2 ได้รหัสข่าวเดียวกัน จึงรวมเป็นข่าวเดียว)"""

    def test_pages(self):
        if not shutil.which("node"):
            self.skipTest("เครื่องนี้ไม่มี node")
        pages = sorted(OUT.glob(f"QC-{ID183}-*.html"))
        if len(pages) < 3:
            self.skipTest(f"รัน T3 ก่อน (ต้องมีหน้า QC ของข่าว {ID183} ครบ 3 สาย)")
        reader = NEW / "หน้าอ่าน QC.html"
        r = subprocess.run(["node", str(HERE / "ลองหน้าใน_node.js"), str(reader), *map(str, pages)],
                           capture_output=True, text=True, encoding="utf-8")
        print("\n" + r.stdout[-1500:])
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ผ่านทั้งหมด", r.stdout)


if __name__ == "__main__":
    unittest.main()
