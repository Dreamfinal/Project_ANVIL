"""เทสต์ของชุด B (เฝ้า 2 · กรุ๊ป 2 · ตั้งประเด็น v3) แบบไม่เรียก AI: คำตอบปลอม → กติกา → ไฟล์ที่ได้ ตรงสัญญาไฟล์ไหม

รัน:  cd work/v2/B_ตั้งประเด็น/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe test.py
- ทำตัวเครื่องรับงานจำลองเท่าที่กล่องแบบฟอร์มใช้ (server/anvil/worker.py `_run_form`): วางไฟล์ขาเข้าใน in/<ช่อง>/,
  เขียน _form_job.json, รันกติกา before → ตรวจคำตอบกับ schema (worker.schema_errors ของจริง) → รันกติกา after →
  เขียนไฟล์ตาม _form_result.json ลง out/<ช่อง>/ (text เขียนแบบ write_text เหมือนเครื่องจริง · from คัดลอกทุกไบต์ · json indent 2)
- ขาเข้าของ 2.1 = ชิ้นงานที่กติกา 4.1 ตัวจริงของชุด A ทำ (ข่าวจาก4.1/ · ทำใหม่ด้วย จาก4_1.py) รูปแบบสัญญาไฟล์ 4 ธ.ค. บ่าย:
  รหัสข่าว 10 ตัว 0-9a-f · ข่าวต้นทาง-<รหัส>.md · _คัดข่าว มี ลิงก์ข่าว เว็บต้นทาง ชื่อที่ห้ามเอ่ย · ข่าวมาจากเว็บไหนก็ได้
  (ข่าวจริง 4 ข่าว + ข่าวปลอมจากเว็บที่สอง เว็บอื่น-01)
- ชิ้นงานที่ออกจาก 2.1 ถูกส่งเข้า 2.2 แบบที่เครื่องจริงทำ: ไฟล์ในโฟลเดอร์ <รหัสข่าว>/ + บันทึกโฟลเดอร์ _data-1.json {"folder": ...}
- ⑂ แยกหมวด จำลองจาก server/anvil/gates.py switch_values / switch_way (อ่านช่องบนสุดของไฟล์ .json เล็กทุกไฟล์ของชิ้น)
ผลแต่ละรอบอยู่ใน ผล/ (ลบแล้วสร้างใหม่ทุกครั้ง)
"""
import hashlib
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

H = Path(__file__).resolve().parent
SET = H.parent
ROOT = SET.parents[2]  # ANVIL/
sys.path.insert(0, str(ROOT / "server"))
from anvil.worker import schema_errors  # noqa: E402  (อ่านอย่างเดียว ไม่แก้)
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # ไม่ทิ้ง __pycache__ ไว้ในโฟลเดอร์ทดสอบ
import จาก4_1  # noqa: E402  ชิ้นงานขาเข้าที่กติกา 4.1 ตัวจริง (ชุด A) ทำ

NEW = SET / "ใหม่"
B21, B22 = NEW / "2.1 บก.กลุ่มผู้อ่าน", NEW / "2.2 บก.ตั้งประเด็น"
R21, R22 = B21 / "บก.กลุ่มผู้อ่าน.rules.py", B22 / "บก.ตั้งประเด็น.rules.py"
S21 = json.loads((B21 / "บก.กลุ่มผู้อ่าน.schema.json").read_text(encoding="utf-8"))
S22 = json.loads((B22 / "บก.ตั้งประเด็น.schema.json").read_text(encoding="utf-8"))
PORTS21 = ["ข้อเสนอพร้อมคำถามผู้อ่าน", "พักงาน"]
PORTS22 = ["ใบงาน", "พักงาน"]
CATS = ["central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks", "crypto", "investment",
        "geopolitics", "people"]
HEADS = ["หมวด", "ผู้อ่านหลัก", "คำถามลำต้น", "สิ่งที่ต้องยืนยันจากต้นทาง", "ทิศที่น่าแตกกิ่ง", "ข้อมูลตั้งต้นจากข่าว",
         "ข้อจำกัดและสถานะ", "ไฟล์ที่ส่งต่อ"]
FAKE = json.loads((H / "คำตอบปลอม.json").read_text(encoding="utf-8"))
REAL = H / "ข่าวจริง"
OUTD = H / "ผล"
shutil.rmtree(OUTD, ignore_errors=True)
FULL_CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
             "form_web_pages": True, "form_ways": True}
passed, failed = 0, []


def check(ok: bool, what: str, detail: str = "") -> None:
    global passed
    if ok:
        passed += 1
        print(f"  ผ่าน  {what}")
    else:
        failed.append(f"{what} {detail}")
        print(f"  ไม่ผ่าน {what} {detail}")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def run_box(rules: Path, schema: dict, ports: list, port_in: str, ins: dict, answer, tag: str, caps=None):
    """ins = {path inside the piece: bytes}. Returns dict: stage, error, retry, port, piece {name: bytes}, job dir."""
    d = OUTD / tag
    d.mkdir(parents=True)
    names = []
    for rel, data in ins.items():
        p = d / "in" / port_in / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        names.append(f"in/{port_in}/{rel}")
    (d / "_form_job.json").write_text(json.dumps({"box_id": "b_test", "box_label": tag, "ports_out": ports, "inputs": names,
                                                  "ways": {}, "attempt": 1, "capabilities": FULL_CAPS if caps is None else caps},
                                                 ensure_ascii=False, indent=2), encoding="utf-8")

    def rules_run(stage: str) -> dict:
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(rules), stage, str(d)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=str(d))
        if p.returncode or p.stderr.strip():
            return {"error": f"กติกาพัง exit {p.returncode}: {p.stderr[-800:]}", "crash": True}
        return json.loads((d / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8"))

    before = rules_run("before")
    if "error" in before:
        return {"stage": "before", **before, "dir": d}
    # what the worker checks before the after rules
    bad = schema_errors(answer, schema)
    if bad:
        return {"stage": "schema", "error": " · ".join(bad), "retry": True, "dir": d, "before": before}
    if answer.get("port") not in ports:
        return {"stage": "schema", "error": f"port {answer.get('port')!r}", "retry": True, "dir": d}
    (d / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False, indent=2), encoding="utf-8")
    res = rules_run("after")
    if "error" in res:
        return {"stage": "after", **res, "dir": d, "before": before}
    assert res["port"] in ports, res["port"]
    out = d / "out" / res["port"]
    for item in res["files"]:
        t = out.joinpath(*item["name"].split("/"))
        t.parent.mkdir(parents=True, exist_ok=True)
        if "json" in item:
            t.write_text(json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif "text" in item:
            t.write_text(item["text"], encoding="utf-8")  # as the worker: Windows line ends
        else:
            src = (d / item["from"]).resolve()
            assert src.is_relative_to((d / "in").resolve()), item
            shutil.copyfile(src, t)
    tops = {i["name"].split("/")[0] for i in res["files"]}
    assert len(tops) == 1, tops
    top = out / tops.pop()
    piece = {f.relative_to(top).as_posix(): f.read_bytes() for f in sorted(top.rglob("*")) if f.is_file()}
    return {"stage": "done", "port": res["port"], "piece": piece, "folder": top.name, "dir": d, "before": before}


def next_inputs(piece: dict, folder: str) -> dict:
    """a folder piece arriving at the next box: its files + the worker's note of the piece's data"""
    ins = dict(piece)
    side = "_data-1.json" if "_data-1.json" not in ins else "_data-1b.json"
    ins[side] = json.dumps({"folder": folder}, ensure_ascii=False, indent=2).encode("utf-8")
    return ins


def switch_values(piece: dict, field: str) -> list:
    """gates.switch_values for a piece with no values sent with it: the field at the top of each small .json"""
    found = []
    for name, data in piece.items():
        if not name.lower().endswith(".json") or name.lower().endswith(".values.json") or len(data) > 256 * 1024:
            continue
        try:
            doc = json.loads(data.decode("utf-8-sig"))
        except ValueError:
            continue
        if isinstance(doc, dict) and field in doc:
            found.append(doc[field])
    return found


STORED = {label: จาก4_1.load(label) for label in จาก4_1.CARDS}  # ชื่อเรียก → (รหัสข่าว, ไฟล์ในชิ้น, values) จาก ข่าวจาก4.1/
NID = {label: v[0] for label, v in STORED.items()}
KEEP = object()


def pick_doc(label: str) -> dict:
    nid, piece, _ = STORED[label]
    return json.loads(piece[f"_คัดข่าว-{nid}.json"].decode("utf-8"))


def pick_file(label: str, reader=KEEP, news=KEEP, drop=(), **set_) -> bytes:
    """_คัดข่าว ของ 4.1 ตัวจริง (ข่าวจาก4.1/) แก้บางช่องเพื่อเทสต์ขาเข้าผิด · เขียนแบบเครื่องรับงาน (indent 2)"""
    doc = pick_doc(label)
    if reader is not KEEP:
        doc["ผู้อ่านเป้าหมาย"] = reader
    if news is not KEEP:
        doc["ข่าว"] = news
    doc.update(set_)
    for k in drop:
        doc.pop(k, None)
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def from_watch1(label: str, **kw) -> dict:
    """ชิ้นงานจากเฝ้า 1 กรุ๊ป 4 คัดข่าว v2 (โฟลเดอร์ <รหัสข่าว>/ + ค่าติดชิ้นงาน url, title) ที่มาถึงช่องรับของ 2.1
    เครื่องรับงานเขียนข้อมูลของชิ้น {"folder", "values"} เป็น _data-1b.json เพราะชิ้นมี _data-1.json ของ 1.4 อยู่แล้ว"""
    nid, piece, values = STORED[label]
    ins = dict(piece)
    if kw:
        ins[f"_คัดข่าว-{nid}.json"] = pick_file(label, **kw)
    ins["_data-1b.json"] = json.dumps({"folder": nid, "values": values}, ensure_ascii=False, indent=2).encode("utf-8")
    return ins


LINK_RE = re.compile(r"https?://[^\s)\]>\"'|<]+")


def outlet_hits(text: str, label: str) -> list:
    """ชื่อที่ห้ามเอ่ยของข่าวนี้ (จาก _คัดข่าว) ที่โผล่ในข้อความ ไม่นับในลิงก์"""
    t = LINK_RE.sub(" ", text).lower()
    return [w for w in pick_doc(label)["ชื่อที่ห้ามเอ่ย"] if w.lower() in t]


def contract_sheet(text: str, code: str) -> list:
    """what in ใบงาน-<id>.md does not fit the contract's v3 headings (empty = fits)"""
    bad = []
    heads = re.findall(r"^(#{1,6}) (.*?)\s*$", text, re.M)
    if not heads or heads[0] != ("#", f"ใบงานตั้งประเด็น v3 — {code}"):
        bad.append(f"หัวเรื่องแรก {heads[:1]}")
    h2 = [t for lv, t in heads if lv == "##"]
    if h2 != HEADS:
        bad.append(f"หัวข้อ ## ไม่ตรงสัญญา: {h2}")
    if any(lv not in ("#", "##") for lv, _ in heads):
        bad.append("มีหัวข้อชั้นอื่น")
    sec = text.split("## ทิศที่น่าแตกกิ่ง", 1)[-1].split("\n## ", 1)[0]
    n = len(re.findall(r"^- ", sec, re.M))
    if not 2 <= n <= 5:
        bad.append(f"ทิศที่น่าแตกกิ่ง {n} ข้อ")
    stem = text.split("## คำถามลำต้น", 1)[-1].split("\n## ", 1)[0]
    for k in ("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย", "ต่อไปต้องจับตาอะไร"):
        if not re.search(rf"^\d\. {k}: .+\?\s*$", stem, re.M):
            bad.append(f"คำถามลำต้นขาดข้อ {k}")
    return bad


def ask(fake: dict, **changes) -> dict:
    """a copy of a fake answer with record fields changed (a dict value for คำถามลำต้น / คำถามสี่ข้อ merges)"""
    a = json.loads(json.dumps(fake, ensure_ascii=False))
    # Python writes a keyword's name in NFKC: "คำถามหลัก=" arrives with ำ split in two (U+0E4D U+0E32), so map it back
    names = {unicodedata.normalize("NFKC", k): k for k in a["record"]}
    for k, v in changes.items():
        k = names.get(k, k)
        if k == "port":
            a["port"] = v
        elif v is DROP:
            a["record"].pop(k, None)
        elif isinstance(v, dict) and isinstance(a["record"].get(k), dict):
            a["record"][k].update(v)
        else:
            a["record"][k] = v
    return a


DROP = object()

# ============================================================== 1. ทางปกติ 4 ข่าวจริง: เฝ้า 1 → 2.1 → 2.2 → ⑂ แยกหมวด
print("1. ทางปกติ: ข่าวจริง 4 ข่าว + ข่าวจากเว็บที่สอง (คำตอบปลอม) ผ่าน 2.1 และ 2.2")
made = {}


def through(label: str, ins: dict, fk: dict, tag: str):
    """2.1 → 2.2 → ⑂ ของข่าวหนึ่งข่าว พร้อมเช็กตามสัญญา · คืน (ชิ้นจาก 2.1, โฟลเดอร์, ชิ้นจาก 2.2) หรือ None"""
    code = NID[label]
    a = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", ins, fk["2.1"], f"{tag}_2.1")
    check(a["stage"] == "done" and a["port"] == PORTS21[0] and a["folder"] == code,
          f"2.1 ส่งทาง ข้อเสนอพร้อมคำถามผู้อ่าน ในโฟลเดอร์ {code} (รหัสจาก _คัดข่าว)", a.get("error", ""))
    if a["stage"] != "done":
        return None
    pc = a["piece"]
    prompt = a["before"].get("prompt", "")
    check("ผู้อ่านหลักของข่าวนี้" in prompt and "นักลงทุนไทย" in prompt,
          "2.1 บอก AI ว่าผู้อ่านหลักคือ ผู้อ่านเป้าหมาย จาก _คัดข่าว")
    check(f"ข่าวต้นทาง-{code}.md" in prompt and all(w in prompt for w in pick_doc(label)["ชื่อที่ห้ามเอ่ย"]),
          "2.1 บอก AI ชื่อไฟล์ข่าว และชื่อที่ห้ามเอ่ยทุกชื่อจาก _คัดข่าว")
    want = {f"ข้อมูลดิบ/{k}": v for k, v in ins.items()}
    check(all(sha(pc.get(k, b"")) == sha(v) for k, v in want.items()),
          "2.1 คัดลอกไฟล์ขาเข้าทุกไฟล์ (ข่าวต้นทาง _คัดข่าว ใบคะแนนข่าว _data ทั้งสองไฟล์) ลง ข้อมูลดิบ/ ตรงทุกไบต์",
          str(sorted(set(want) - set(pc))))
    sheet = pc[f"ใบงานผู้อ่าน-{code}.md"].decode("utf-8")
    check("## ผู้อ่านหลัก\r\n\r\nนักลงทุนไทย\r\n" in sheet, "ใบงานผู้อ่าน: ผู้อ่านหลัก = นักลงทุนไทย (จาก _คัดข่าว ไม่ใช่ AI)")
    check(all(f"{i}. {k}: " in sheet for i, k in enumerate(("เกิดอะไรขึ้น", "ทำไม", "ใครได้ใครเสีย", "ต่อไปต้องจับตาอะไร"), 1)),
          "ใบงานผู้อ่าน: มีคำถามสี่ข้อ")
    check(f"ข่าวต้นทาง: [ลิงก์]({pick_doc(label)['ลิงก์ข่าว']})" in sheet, "ใบงานผู้อ่าน: ลิงก์ข่าวมาจาก _คัดข่าว ช่อง ลิงก์ข่าว")
    detail = pc[f"รายละเอียดข่าว-{code}.md"].decode("utf-8")
    head = detail.split("## เนื้อข่าว")[0]
    raw = ins[f"ข่าวต้นทาง-{code}.md"].decode("utf-8-sig")
    check(raw.replace("\r\n", "\n").split("## เนื้อข่าว", 1)[1].strip("\n") in detail.replace("\r\n", "\n"),
          "รายละเอียดข่าว: เนื้อข่าวตรงต้นฉบับทุกตัวอักษร")
    hits = outlet_hits(sheet, label) + outlet_hits(head, label)
    check(not hits and "สำนักข่าว:" not in head and "- ผู้ส่ง:" not in head,
          "ใบงานผู้อ่าน + หัวรายละเอียดข่าว: ไม่มีชื่อสำนักข่าว ชื่อเว็บ หรือผู้ส่ง (นอกลิงก์)", str(hits))
    check(head.startswith(f"# {pick_doc(label)['title']}\r\n"), "รายละเอียดข่าว: หัวเรื่อง = หัวข่าว ไม่มีชื่อเว็บนำหน้า", head[:80])
    # → 2.2
    ins2 = next_inputs(pc, a["folder"])
    b = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins2, fk["2.2"], f"{tag}_2.2")
    check(b["stage"] == "done" and b["port"] == "ใบงาน", "2.2 ส่งทาง ใบงาน ทางเดียว", b.get("error", ""))
    if b["stage"] != "done":
        return None
    p2 = b["piece"]
    cat = fk["2.2"]["record"]["หมวดเจาะ"]
    text = p2[f"ใบงาน-{code}.md"].decode("utf-8").replace("\r\n", "\n")
    bad = contract_sheet(text, code)
    check(not bad, "ใบงาน: หัวข้อ v3 ตรงสัญญาทุกตัวอักษรและลำดับ", "; ".join(bad))
    cj = p2.get(f"_หมวดเจาะ-{code}.json")
    check(cj is not None and json.loads(cj) == {"หมวดเจาะ": cat} and len(cj) < 64 * 1024,
          f"_หมวดเจาะ-{code}.json = {{\"หมวดเจาะ\": \"{cat}\"}} เล็กกว่า 64 KB")
    vals = switch_values(p2, "หมวดเจาะ")
    check(vals == [cat], f"⑂ แยกหมวดเห็นค่าเดียว {cat} (ไฟล์ .json อื่นในชิ้นไม่มีช่องนี้)", str(vals))
    check(all(sha(p2.get(f"ข้อเสนอเดิม/{k}", b"")) == sha(v) for k, v in ins2.items() if k != "_data-1.json"),
          "2.2 คัดลอกทุกไฟล์ของ 2.1 ลง ข้อเสนอเดิม/ ตรงทุกไบต์")
    check(all(sha(p2.get(k, b"")) == sha(v) for k, v in pc.items() if k.startswith("ข้อมูลดิบ/")),
          "2.2 คงไฟล์ ข้อมูลดิบ/ ไว้ที่เดิมตรงทุกไบต์ (รวม ข่าวต้นทาง และ _คัดข่าว)")
    check("นักลงทุนไทย" in text.split("## ผู้อ่านหลัก")[1].split("##")[0], "ใบงาน: ผู้อ่านหลักมาจาก _คัดข่าว")
    check(f"- ข่าวต้นทาง: {pick_doc(label)['ลิงก์ข่าว']}\n" in text, "ใบงาน: ลิงก์ข่าวมาจาก _คัดข่าว ช่อง ลิงก์ข่าว")
    check(f"[ข้อมูลดิบ/ข่าวต้นทาง-{code}.md](ข้อมูลดิบ/ข่าวต้นทาง-{code}.md)" in text, "ใบงาน: ไฟล์ที่ส่งต่อลิงก์ไป ข่าวต้นทาง")
    check(f"[_หมวดเจาะ-{code}.json](_หมวดเจาะ-{code}.json)" in text, "ใบงาน: ไฟล์ที่ส่งต่อลิงก์ไป _หมวดเจาะ")
    hits = outlet_hits(text, label)
    check(not hits, "ใบงาน: ไม่มีชื่อสำนักข่าว ชื่อเว็บ หรือผู้ส่ง (นอกลิงก์)", str(hits))
    return pc, a["folder"], p2


for label, fk in [(k, v) for k, v in FAKE.items() if not k.startswith("_")]:
    print(f" ข่าว {label} (รหัส {NID[label]})")
    got = through(label, from_watch1(label), fk, label)
    if got:
        made[label] = (got[0], got[1], fk)
check(set(made) == set(จาก4_1.CARDS), f"ครบ {len(made)} ข่าว รวมข่าวจากเว็บที่สอง", str(sorted(made)))

# ============================================================== 1ข. ข่าวจากเว็บที่สอง ทั้งสาย ด้วยกติกา 4.1 ที่รันตอนนี้
print("1ข. ข่าวจากเว็บที่สอง: ใบข่าวของทีม → 4.1 ตัวจริง (รันตอนนี้) → 2.1 → 2.2 → ⑂")
try:
    nid_now, piece_now, values_now = จาก4_1.make("เว็บอื่น-01")
except Exception as e:  # noqa: BLE001  กติกาของชุด A พัง/เปลี่ยน: บอกเป็นข้อที่ไม่ผ่าน
    nid_now, piece_now, values_now = None, {}, {}
    check(False, "กติกา 4.1 ของชุด A รับใบข่าวเว็บที่สองได้", str(e)[:300])
if piece_now:
    stored_nid, stored_piece, _ = STORED["เว็บอื่น-01"]
    card_bytes = (จาก4_1.CARDS["เว็บอื่น-01"] / "ข่าวทอง-0412.md").read_bytes()
    check(nid_now == stored_nid == hashlib.sha256(b"https://news.example.co.th/economy/gold-price-today").hexdigest()[:10]
          and piece_now.get(f"ข่าวต้นทาง-{nid_now}.md") == card_bytes and "ข่าวทอง-0412.md" not in piece_now,
          f"4.1 คิดรหัส {nid_now} จากลิงก์ และส่งใบข่าวเป็น ข่าวต้นทาง-<รหัส>.md ตรงทุกไบต์ (ชื่อเดิมไม่ไปต่อ)")
    live = json.loads(piece_now[f"_คัดข่าว-{nid_now}.json"])
    check(live.get("เว็บต้นทาง") == "news.example.co.th" and "สำนักข่าวตัวอย่างไทย" in live.get("ชื่อที่ห้ามเอ่ย", []),
          "_คัดข่าว ของเว็บที่สอง: เว็บต้นทาง และผู้ส่งอยู่ใน ชื่อที่ห้ามเอ่ย", json.dumps(live, ensure_ascii=False)[:300])
    ins = dict(piece_now)
    ins["_data-1b.json"] = json.dumps({"folder": nid_now, "values": values_now}, ensure_ascii=False, indent=2).encode("utf-8")
    STORED["เว็บอื่น-01สด"] = (nid_now, piece_now, values_now)
    NID["เว็บอื่น-01สด"] = nid_now
    through("เว็บอื่น-01สด", ins, FAKE["เว็บอื่น-01"], "สด_เว็บอื่น-01")
    # ของที่เก็บไว้ใน ข่าวจาก4.1/ ยังตรงกับที่กติกา 4.1 ทำตอนนี้ไหม (ส่วนที่สัญญาไฟล์กำหนด) · ไม่ตรง = รัน จาก4_1.py ใหม่
    KEYS = ("ข่าว", "ลิงก์ข่าว", "เว็บต้นทาง", "ไฟล์เดิม", "ชื่อที่ห้ามเอ่ย", "ผู้อ่านเป้าหมาย", "title")
    drift = []
    for label in จาก4_1.CARDS:
        n1, p1, v1 = จาก4_1.make(label)
        n0, p0, v0 = STORED[label]
        k1, k0 = json.loads(p1[f"_คัดข่าว-{n1}.json"]), json.loads(p0[f"_คัดข่าว-{n0}.json"])
        if n1 != n0 or set(p1) != set(p0) or p1[f"ข่าวต้นทาง-{n1}.md"] != p0[f"ข่าวต้นทาง-{n0}.md"] or v1 != v0 \
                or any(k1.get(k) != k0.get(k) for k in KEYS):
            drift.append(label)
    check(not drift, "ข้อมูลทดสอบใน ข่าวจาก4.1/ ตรงกับที่กติกา 4.1 ของชุด A ทำตอนนี้ (รหัส ชื่อไฟล์ ใบข่าว ช่องตามสัญญา)",
          f"ไม่ตรง: {drift} · รัน จาก4_1.py ใหม่")

x = from_watch1("12860150")
x["_data-1b.json"] = json.dumps({"folder": NID["12860150"]}, ensure_ascii=False).encode("utf-8")
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", x, FAKE["12860150"]["2.1"], "2.1_data1b_บันทึกโฟลเดอร์ล้วน")
check(r["stage"] == "done" and "ข้อมูลดิบ/_data-1b.json" not in r["piece"],
      "2.1: _data-1b.json ที่มีแค่ folder (บันทึกโฟลเดอร์ของ ANVIL) ไม่ถูกส่งต่อ", r.get("error", ""))

# ============================================================== 2. ไฟล์ _data-*.json ของใบข่าวจริงทั้งหมด ไม่มีช่อง หมวดเจาะ
print("2. ไฟล์ .json เล็กของข่าวจริงในโฟลเดอร์ทดลองของผู้ช่วย ไม่มีช่อง หมวดเจาะ")
scratch = Path(r"C:\Users\win11\AppData\Local\Temp\claude\s\970096789097\scratchpad\dig_audit")
jsons = [p for p in scratch.rglob("*.json") if "_data" in p.name] if scratch.exists() else []
jsons += list(REAL.rglob("*.json")) + list((H / "ข่าวจาก4.1").rglob("*.json"))
hit = [str(p) for p in jsons if "หมวดเจาะ" in p.read_text(encoding="utf-8-sig", errors="replace")]
check(len(jsons) >= 4 and not hit, f"ตรวจ {len(jsons)} ไฟล์ _data-*.json ไม่มีคำว่า หมวดเจาะ เลย", str(hit[:3]))

lab0 = next(iter(made))  # ชื่อเรียกของข่าวที่ใช้ทดสอบกรณีผิด · code0 = รหัสข่าวจาก _คัดข่าว
code0 = NID[lab0]
pc0, folder0, fk0 = made[lab0]
ins20 = next_inputs(pc0, folder0)
a21, a22 = fk0["2.1"], fk0["2.2"]


def bad_case(rules, schema, ports, port_in, ins, answer, tag, want_stage, want_retry, words):
    r = run_box(rules, schema, ports, port_in, ins, answer, tag)
    ok = r["stage"] == want_stage and r.get("retry") is want_retry and all(w in r.get("error", "") for w in words) \
        and not r.get("crash")
    check(ok, f"{tag}: ตีกลับที่ {want_stage} ({'ให้ตอบใหม่' if want_retry else 'ไม่ทำซ้ำ'})",
          f"ได้ {r['stage']} retry={r.get('retry')} · {r.get('error', '')[:300]}")
    if ok:
        print(f"         เหตุผล: {r['error'][:200]}")
    return r


# ============================================================== 3. ขาเข้าของ 2.1
print("3. ขาเข้าของ 2.1 ผิด (หยุดก่อนเรียก AI)")
x = from_watch1(lab0)
x.pop(f"_คัดข่าว-{code0}.json")
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_ไม่มีคัดข่าว", "before", False, ["_คัดข่าว"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, reader="  "), a21, "2.1_ผู้อ่านเป้าหมายว่าง", "before", False,
         ["ผู้อ่านเป้าหมาย"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, news="0123456789"), a21, "2.1_คัดข่าวคนละข่าว", "before", False,
         ["ช่อง ข่าว"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, news=lab0), a21, "2.1_คัดข่าวรุ่นเก่า_เลขข่าวของเว็บเดียว", "before",
         False, ["รหัสข่าว 10 ตัว", "4.1 รุ่นใหม่"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, news=code0.upper()), a21, "2.1_รหัสข่าวตัวใหญ่", "before", False,
         ["รหัสข่าว 10 ตัว"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, drop=("ลิงก์ข่าว",)), a21, "2.1_คัดข่าวไม่มีลิงก์ข่าว", "before", False,
         ["ลิงก์ข่าว"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, drop=("ชื่อที่ห้ามเอ่ย",)), a21, "2.1_คัดข่าวไม่มีชื่อที่ห้ามเอ่ย", "before",
         False, ["ชื่อที่ห้ามเอ่ย"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, ชื่อที่ห้ามเอ่ย="ชื่อเว็บ"), a21, "2.1_ชื่อที่ห้ามเอ่ยไม่ใช่รายการ", "before",
         False, ["ชื่อที่ห้ามเอ่ย"])
x = from_watch1(lab0)
x["_คัดข่าว-0123456789.json"] = pick_file(lab0, news="0123456789")
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_คัดข่าวสองไฟล์", "before", False, ["1 ไฟล์"])
x = from_watch1(lab0)
x[f"ใบข่าวเดิม-{lab0}.md"] = x.pop(f"ข่าวต้นทาง-{code0}.md")
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_ไม่มีข่าวต้นทาง_มีแต่ใบข่าวชื่อเดิม", "before", False, [f"ข่าวต้นทาง-{code0}.md"])
x = from_watch1(lab0)
x["ข่าวต้นทาง-0123456789.md"] = x[f"ข่าวต้นทาง-{code0}.md"]
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_ข่าวต้นทางสองข่าว", "before", False, ["ใบข่าวอีกไฟล์", "ข่าวต้นทาง-0123456789.md"])
x = from_watch1(lab0)
x["ข่าวเก่า/หน้าข่าว.md"] = x[f"ข่าวต้นทาง-{code0}.md"]  # ใบข่าวอีกใบในชื่ออื่น (หาจากเนื้อไฟล์ ไม่ใช่จากชื่อเว็บ)
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_ใบข่าวอีกใบชื่ออื่น", "before", False, ["ใบข่าวอีกไฟล์", "หน้าข่าว.md"])
x = from_watch1(lab0)
x[f"_หมวดเจาะ-{code0}.json"] = b'{"\xe0\xb8\xab\xe0\xb8\xa1\xe0\xb8\xa7\xe0\xb8\x94\xe0\xb9\x80\xe0\xb8\x88\xe0\xb8\xb2\xe0\xb8\xb0": "forex"}'
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_มีไฟล์หมวดเจาะมาแล้ว", "before", False, ["หมวดเจาะ"])
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), a21, "2.1_เครื่องรุ่นเก่า", caps={})
check(r["stage"] == "before" and r.get("retry") is False and "รุ่นก่อน" in r.get("error", ""), "2.1_เครื่องรุ่นเก่า: หยุดพร้อมบอกให้อัปเดต")
x = from_watch1(lab0)
x["ข้อมูลเพิ่ม/บันทึก-ทีม.txt"] = "ไฟล์อื่นที่เฝ้า 1 แนบมา".encode("utf-8")
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", x, a21, "2.1_ไฟล์เสริมในโฟลเดอร์ย่อย")
check(r["stage"] == "done" and sha(r["piece"].get("ข้อมูลดิบ/ข้อมูลเพิ่ม/บันทึก-ทีม.txt", b"")) == sha(x["ข้อมูลเพิ่ม/บันทึก-ทีม.txt"]),
      "2.1_ไฟล์เสริมในโฟลเดอร์ย่อย: รับได้ และคงโฟลเดอร์เดิมไว้ใน ข้อมูลดิบ/")
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0, reader="ผู้จัดการกองทุนในสิงคโปร์"), a21, "2.1_ผู้อ่านอื่น")
check(r["stage"] == "done" and "## ผู้อ่านหลัก\r\n\r\nผู้จัดการกองทุนในสิงคโปร์\r\n" in r["piece"][f"ใบงานผู้อ่าน-{code0}.md"].decode("utf-8"),
      "2.1_ผู้อ่านอื่น: ผู้อ่านเป้าหมายค่าอื่นไปถึงใบงานผู้อ่านตรงตัว (ไม่มีคำว่าไทยตายตัว)")

# ============================================================== 4. คำตอบของ 2.1 ผิด (ให้ตอบใหม่)
print("4. คำตอบของ 2.1 ผิด")
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, คำถามหลัก="ถ้าฉันถือหุ้นชิปอยู่ ฉันควรขายไหม?"), "2.1_คำถามบริการส่วนตัว",
         "after", True, ["ฉัน/ผม"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, คำถามสี่ข้อ={"ทำไม": "เพราะความต้องการชิปลดลง"}),
         "2.1_คำถามไม่มีเครื่องหมายคำถาม", "after", True, ["คำถามสี่ข้อ.ทำไม"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, คำถามสี่ข้อ={"ต่อไปต้องจับตาอะไร": ""}), "2.1_ขาดคำถามข้อสี่",
         "after", True, ["คำถามสี่ข้อ.ต่อไปต้องจับตาอะไร"])
r = bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, ใครได้ใครเสีย=DROP), "2.1_ขาดช่อง ใครได้ใครเสีย",
             "schema", True, ["ใครได้ใครเสีย"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, สิ่งที่ควรตรวจต่อ=[]), "2.1_ไม่มีสิ่งที่ควรตรวจต่อ", "after",
         True, ["สิ่งที่ควรตรวจต่อ"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0),
         ask(a21, ข้อจำกัด="ดูรายงานได้ที่ https://kostat.go.kr/made-up-report-2026"), "2.1_ลิงก์แต่งเอง", "after", True, ["ลิงก์"])
link0 = pick_doc(lab0)["ลิงก์ข่าว"]  # ลิงก์ข่าวอ่านจาก _คัดข่าว ไม่เขียนรูปลิงก์ของเว็บไหนไว้ในเทสต์
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0),
            ask(a21, ข้อจำกัด=f"ข่าวต้นทาง {link0}/ เท่านั้น"), "2.1_ลิงก์ข่าวมีทับท้าย")
check(r["stage"] == "done" and f"{link0} เท่านั้น" in r["piece"][f"ใบงานผู้อ่าน-{code0}.md"].decode("utf-8"),
      "2.1_ลิงก์ข่าวมีทับท้าย: ซ่อมเป็นลิงก์ในไฟล์ตรงตัว (ด่านลิงก์รุ่น 4)")
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0),
            ask(a21, คำถามหลัก="ตัวเลขที่ออกมาต่ำกว่าฉันทามติของตลาดแค่ไหน และใครได้ใครเสีย?"), "2.1_คำว่าฉันทามติ")
check(r["stage"] == "done", "2.1_คำว่าฉันทามติ: ไม่ถูกตีกลับเป็นคำถามส่วนตัว", r.get("error", ""))
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab0), ask(a21, คำตอบที่ต้นทางให้แล้ว="สำนักข่าวอินโฟเควสท์รายงานตัวเลขนี้แล้ว"),
         "2.1_เอ่ยชื่อสำนักข่าว", "after", True, ["ห้ามเอ่ยชื่อสำนักข่าว", "คำตอบที่ต้นทางให้แล้ว", "อินโฟเควสท์"])
lab2 = "เว็บอื่น-01"
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab2),
         ask(FAKE[lab2]["2.1"], คำถามสี่ข้อ={"ทำไม": "สำนักข่าวตัวอย่างไทยบอกว่าทองขึ้นเพราะอะไร?"}), "2.1_เว็บที่สอง_เอ่ยผู้ส่ง", "after", True,
         ["ห้ามเอ่ยชื่อสำนักข่าว", "คำถามสี่ข้อ.ทำไม", "สำนักข่าวตัวอย่างไทย"])
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab2), ask(FAKE[lab2]["2.1"], ข้อจำกัด="ข่าวจาก Example ไม่มีราคาทองโลก"),
         "2.1_เว็บที่สอง_เอ่ยชื่อเว็บ", "after", True, ["ห้ามเอ่ยชื่อสำนักข่าว", "example"])
link2 = pick_doc(lab2)["ลิงก์ข่าว"]
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", from_watch1(lab2),
            ask(FAKE[lab2]["2.1"], ข้อจำกัด=f"ดูข่าวต้นทาง {link2} · ตัวอย่าง examples ในตำราไม่ใช่ชื่อเว็บ"), "2.1_เว็บที่สอง_ลิงก์และคำที่คล้าย")
check(r["stage"] == "done" and link2 in r["piece"][f"ใบงานผู้อ่าน-{NID[lab2]}.md"].decode("utf-8"),
      "2.1_เว็บที่สอง: ชื่อเว็บในลิงก์ข่าวใช้ได้ และคำอังกฤษที่แค่ขึ้นต้นเหมือนชื่อเว็บ (examples) ไม่ถูกตีกลับ", r.get("error", ""))
# ผู้ส่งชื่อ "สำนักข่าวไทย": 4.1 ใส่ทั้งชื่อเต็มและ "ไทย" (ตัดคำนำหน้า) ลง ชื่อที่ห้ามเอ่ย · คำสั้นอย่าง "ไทย" ต้องไม่ทำให้ทุกคำตอบพัง
short_name = from_watch1(lab0, ชื่อที่ห้ามเอ่ย=pick_doc(lab0)["ชื่อที่ห้ามเอ่ย"] + ["สำนักข่าวไทย", "ไทย"])
r = run_box(R21, S21, PORTS21, "ข้อเสนอข่าว", short_name, ask(a21, ทำไมผู้อ่านหลักต้องรู้="นักลงทุนไทยถือหุ้นชิปในเอเชีย ตัวเลขนี้จึงบอกทิศของกำไรบริษัทชิป"),
            "2.1_ชื่อที่ห้ามเอ่ยสั้น_ไทย")
check(r["stage"] == "done", "2.1: คำสั้นใน ชื่อที่ห้ามเอ่ย (ไทย) ไม่ตีกลับคำว่า นักลงทุนไทย", r.get("error", ""))
bad_case(R21, S21, PORTS21, "ข้อเสนอข่าว", short_name, ask(a21, ข้อจำกัด="สำนักข่าวไทยรายงานตัวเลขนี้ก่อน"), "2.1_ชื่อเต็ม_สำนักข่าวไทย",
         "after", True, ["สำนักข่าวไทย"])

# ============================================================== 5. คำตอบของ 2.2 ผิด
print("5. คำตอบของ 2.2 ผิด")
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, หมวดเจาะ="macro"), "2.2_หมวดผิด_schema", "schema", True, ["หมวดเจาะ"])
# the worker's schema check would stop it first; the rules refuse it too (a machine whose AI tool skipped the enum)
r = run_box(R22, {"type": "object"}, PORTS22, "ข้อเสนอ", ins20, ask(a22, หมวดเจาะ="Forex "), "2.2_หมวดผิด_กติกา")
check(r["stage"] == "after" and r.get("retry") is True and "ไม่อยู่ในทะเบียน" in r.get("error", ""),
      "2.2_หมวดผิด_กติกา: กติกาตีกลับเองแม้ schema ไม่กัน (ห้ามเดาว่า \"Forex \" = forex)", r.get("error", "")[:200])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, subcat="gold"), "2.2_หัวข้อย่อยไม่ตรงหมวด", "after", True, ["subcat"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, หมวดเจาะ=""), "2.2_ส่งใบงานไม่มีหมวด", "after", True, ["หมวดเจาะ"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, คำถามลำต้น=DROP), "2.2_ขาดหัวข้อคำถามลำต้น", "schema", True, ["คำถามลำต้น"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, คำถามลำต้น={"ทำไม": ""}), "2.2_คำถามลำต้นว่างหนึ่งข้อ", "after", True,
         ["คำถามลำต้น.ทำไม"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, สิ่งที่ต้องยืนยันจากต้นทาง=[]), "2.2_ไม่มีสิ่งที่ต้องยืนยัน", "after", True,
         ["สิ่งที่ต้องยืนยันจากต้นทาง"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ทิศที่น่าแตกกิ่ง=["ราคาชิปหน่วยความจำ: ผู้อ่านอยากรู้ว่าตลาดตีความอย่างไร"]),
         "2.2_ทิศแตกกิ่งข้อเดียว", "after", True, ["2–5"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ทิศที่น่าแตกกิ่ง=[f"ทิศที่ {i}: ผู้อ่านอยากรู้เรื่องนี้ด้วย" for i in range(6)]),
         "2.2_ทิศแตกกิ่งหกข้อ", "after", True, ["2–5"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20,
         ask(a22, ทิศที่น่าแตกกิ่ง=["ค้นราคาหุ้นผู้ผลิตชิปหน่วยความจำวันนี้", "ราคาชิปหน่วยความจำ: ผู้อ่านอยากรู้ว่าตลาดตีความอย่างไร"]),
         "2.2_ทิศแตกกิ่งเป็นคำสั่งค้น", "after", True, ["คำสั่งค้น"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, คำถามลำต้น={"ใครได้ใครเสีย": "สัญญาที่ฉันใช้อยู่จะเปลี่ยนอย่างไร?"}),
         "2.2_คำถามบริการส่วนตัว", "after", True, ["ฉัน/ผม"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, เหตุผลที่พักงาน="ยังไม่มีเอกสารฉบับจริง"), "2.2_ส่งใบงานแต่มีเหตุผลพัก",
         "after", True, ["เหตุผลที่พักงาน"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, port="พักงาน", เหตุผลที่พักงาน="ข้อมูลน้อย"), "2.2_พักงานเหตุผลสั้น", "after",
         True, ["เหตุผลที่พักงาน"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, port="central-bank"), "2.2_port เก่า 11 ทาง", "schema", True, ["port"])
link_bad = link0[:-1]  # the news link with its last letter left out: another page
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ข้อจำกัดและสถานะ=f"ข่าวต้นทาง {link_bad}"), "2.2_ลิงก์ตัดหาง")
check(r["stage"] == "done" and f"ข่าวต้นทาง {link0}\r" in r["piece"][f"ใบงาน-{code0}.md"].decode("utf-8")
      and link_bad + "\r" not in r["piece"][f"ใบงาน-{code0}.md"].decode("utf-8"),
      "2.2_ลิงก์ตัดหาง: ซ่อมเป็นลิงก์ข่าวเต็มจากไฟล์ (ด่านลิงก์รุ่น 4)", r.get("error", "")[:200])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ทิศที่น่าแตกกิ่ง=["มุมของอินโฟเควสท์: ผู้อ่านอยากรู้ว่าสื่อรายงานต่างกันอย่างไร",
                                                      "ตัวเลขย้อนหลัง: ผู้อ่านอยากรู้ว่าครั้งนี้แรงกว่าเดิมแค่ไหน"]),
         "2.2_เอ่ยชื่อสำนักข่าว", "after", True, ["ห้ามเอ่ยชื่อสำนักข่าว", "ทิศที่น่าแตกกิ่ง"])
x = dict(ins20)  # ข่าวจากเว็บที่ชื่อเว็บบังเอิญตรงกับหัวข้อย่อย (เช่น bot) : ช่องจากทะเบียนไม่ตรวจ ช่องข้อความยังตรวจ
x[f"ข้อมูลดิบ/_คัดข่าว-{code0}.json"] = pick_file(lab0, ชื่อที่ห้ามเอ่ย=pick_doc(lab0)["ชื่อที่ห้ามเอ่ย"] + ["bot"])
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", x, ask(a22, หมวดเจาะ="central-bank", subcat="bot"), "2.2_subcat_ตรงชื่อเว็บ")
check(r["stage"] == "done" and switch_values(r["piece"], "หมวดเจาะ") == ["central-bank"],
      "2.2: ช่อง หมวดเจาะ / subcat ไม่ถูกตรวจชื่อที่ห้ามเอ่ย (เป็นค่าจากทะเบียน)", r.get("error", ""))
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, ask(a22, หมวดเจาะ="central-bank", subcat="bot", ข้อจำกัดและสถานะ="BOT ยังไม่ประกาศ"),
         "2.2_ชื่อเว็บในช่องข้อความ", "after", True, ["ห้ามเอ่ยชื่อสำนักข่าว", "ข้อจำกัดและสถานะ"])

# ============================================================== 6. ไฟล์หมวดเจาะสองไฟล์ / ช่องหมวดเจาะซ่อนในไฟล์อื่น
print("6. ช่อง หมวดเจาะ ต้องมีไฟล์เดียวในชิ้น")
x = dict(ins20)
x[f"_หมวดเจาะ-{code0}.json"] = json.dumps({"หมวดเจาะ": "forex"}, ensure_ascii=False).encode("utf-8")
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_มีไฟล์หมวดเจาะเก่าในขาเข้า", "before", False, ["หมวดเจาะ"])
x = dict(ins20)
k = next(n for n in x if n.startswith("ข้อมูลดิบ/_data-1"))
x[k] = json.dumps({"values": {"url": "x", "หมวดเจาะ": "crypto"}}, ensure_ascii=False).encode("utf-8")
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_ช่องหมวดเจาะซ่อนใน_data", "before", False, ["หมวดเจาะ"])
x = dict(ins20)
x[f"ข้อมูลดิบ/_คัดข่าว-{code0}.json"] = pick_file(lab0).rstrip()[:-1] + b', "\xe0\xb8\xab\xe0\xb8\xa1\xe0\xb8\xa7\xe0\xb8\x94\xe0\xb9\x80\xe0\xb8\x88\xe0\xb8\xb2\xe0\xb8\xb0": "stocks"}'
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_ช่องหมวดเจาะซ่อนใน_คัดข่าว", "before", False, ["หมวดเจาะ"])
# what ⑂ would do with two category files that disagree (why the rules refuse): the gate sends it to "other"
two = dict(run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, a22, "2.2_สองไฟล์_จำลองประตู")["piece"])
two["ข้อเสนอเดิม/_หมวดเจาะ-เก่า.json"] = json.dumps({"หมวดเจาะ": "forex"}).encode("utf-8")
check(len(set(map(str, switch_values(two, "หมวดเจาะ")))) == 2,
      "ถ้ามีสองไฟล์ที่ค่าไม่ตรงกัน ⑂ จะเห็นสองค่าและส่งไปทาง other (เหตุที่กติกาต้องกันไว้)")

# ============================================================== 7. พักงานที่ถูกต้อง + ขาเข้าของ 2.2 ผิด
print("7. พักงาน และขาเข้าของ 2.2")
park = ask(a22, port="พักงาน", หมวดเจาะ="", subcat="",
           เหตุผลที่พักงาน="ไฟล์ข่าวมีเพียงพาดหัว ไม่มีเนื้อข่าว จึงระบุเหตุการณ์และตั้งคำถามเฉพาะไม่ได้โดยไม่เดา")
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, park, "2.2_พักงาน")
check(r["stage"] == "done" and r["port"] == "พักงาน" and f"พักงาน-{code0}.md" in r["piece"]
      and not switch_values(r["piece"], "หมวดเจาะ") and f"ใบงาน-{code0}.md" not in r["piece"],
      "2.2_พักงาน: ออกทาง พักงาน มี พักงาน-<id>.md ไม่มี _หมวดเจาะ", r.get("error", ""))
x = {k: v for k, v in ins20.items() if not k.endswith(f"_คัดข่าว-{code0}.json")}
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_ไม่มีคัดข่าว", "before", False, ["_คัดข่าว"])
x = {k: v for k, v in ins20.items() if not k.endswith(f"ข่าวต้นทาง-{code0}.md")}
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_ไม่มีไฟล์ข่าว", "before", False, [f"ข่าวต้นทาง-{code0}.md"])
x = dict(ins20)
x["ข้อมูลดิบ/ข่าวต้นทาง-0123456789.md"] = x[f"ข้อมูลดิบ/ข่าวต้นทาง-{code0}.md"]
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_ข่าวต้นทางสองข่าว", "before", False, ["ใบข่าวอีกไฟล์"])
x = {k: v for k, v in ins20.items() if k != f"ข้อมูลดิบ/_คัดข่าว-{code0}.json"}
x[f"ข้อมูลดิบ/_คัดข่าว-{lab0}.json"] = pick_file(lab0, news=lab0)
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_คัดข่าวรุ่นเก่า_เลขข่าวของเว็บเดียว", "before", False, ["รหัสข่าว 10 ตัว"])
x = dict(ins20)
x[f"ข้อมูลดิบ/_คัดข่าว-{code0}.json"] = pick_file(lab0, drop=("ชื่อที่ห้ามเอ่ย",))
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "2.2_คัดข่าวไม่มีชื่อที่ห้ามเอ่ย", "before", False, ["ชื่อที่ห้ามเอ่ย"])
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, a22, "2.2_ประตูเห็นรหัสและชื่อที่ห้ามเอ่ย")
check(r["stage"] == "done" and f"ข้อมูลดิบ/ข่าวต้นทาง-{code0}.md" in r["before"]["prompt"]
      and all(w in r["before"]["prompt"] for w in pick_doc(lab0)["ชื่อที่ห้ามเอ่ย"]),
      "2.2 บอก AI ชื่อไฟล์ข่าว และชื่อที่ห้ามเอ่ยทุกชื่อ", r.get("error", ""))
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, a22, "2.2_เครื่องรุ่นเก่า", caps={"form_result_folders": True})
check(r["stage"] == "before" and r.get("retry") is False and "รุ่นก่อน" in r.get("error", ""), "2.2_เครื่องรุ่นเก่า: หยุดพร้อมบอกให้อัปเดต")

# ============================================================== 8. ของจริงใน เดิม/ ตรงกับที่ดึงมา
print("8. เดิม/ ตรงกับของจริงที่ดึงมา 4 ธ.ค. ทุกไบต์")
src = ROOT / "work" / "v2" / "_ของจริง_20261204" / "เฝ้า 2 ตั้งประเด็น"
old = SET / "เดิม"
pairs = [(f, old / f.relative_to(src)) for f in src.rglob("*") if f.is_file()]
check(pairs and all(o.exists() and sha(o.read_bytes()) == sha(f.read_bytes()) for f, o in pairs), f"เดิม/ ตรง {len(pairs)} ไฟล์")

# ============================================================== 9. คู่มือ แบบฟอร์ม กติกา ตรงกัน
print("9. คู่มือกับแบบฟอร์มตรงกัน")
for box, schema in ((B21, S21), (B22, S22)):
    md = (box / "AGENTS.md").read_text(encoding="utf-8")
    rec = schema["properties"]["record"]["properties"]
    miss = [k for k in rec if f'"{k}"' not in md]
    check(not miss, f"{box.name}: AGENTS.md อธิบายทุกช่องของแบบฟอร์ม", str(miss))
    check(not re.search(r"คนไทย|นักลงทุนไทย", md), f"{box.name}: AGENTS.md ไม่เขียนสัญชาติผู้อ่านตายตัว")
    outlets = re.findall(r"(?i)CoinDesk|Reuters|Bloomberg|อินโฟเควสท์|infoquest|เกียวโด|ryt9", md)
    check(not outlets, f"{box.name}: AGENTS.md ไม่เอ่ยชื่อสำนักข่าว", str(outlets))
    check("ข่าวต้นทาง-<รหัสข่าว>.md" in md and "ชื่อที่ห้ามเอ่ยในคำตอบ" in md and "เลขข่าว" not in md,
          f"{box.name}: AGENTS.md บอกชื่อไฟล์ข่าวกลาง และชื่อที่ห้ามเอ่ย ตามกติกา (ไม่มีคำว่า เลขข่าว)")

# ============================================================== 10. ไม่มีอะไรผูกกับเว็บข่าวเว็บเดียว (สัญญาไฟล์ กติกากลางข้อ 1)
print("10. กติกา คู่มือ แบบฟอร์ม ไม่ผูกกับเว็บข่าวเว็บไหน")
for f in sorted(NEW.rglob("*")):
    if not f.is_file() or f.suffix not in (".py", ".md", ".json"):
        continue
    src = f.read_text(encoding="utf-8")
    lines = [ln for ln in src.splitlines() if re.search(r"(?i)ryt9|infoquest|อินโฟเควสท์", ln)]
    allowed = [ln for ln in lines if ln.startswith("OUTLET_WORDS = (")]  # รายการคงที่ของชื่อที่ห้ามเอ่ย (สัญญาไฟล์ยกเว้นไว้)
    check(lines == allowed and len(allowed) <= 1, f"{f.parent.name}/{f.name}: ชื่อเว็บข่าวมีแค่ในรายการชื่อที่ห้ามเอ่ย",
          str([ln[:100] for ln in lines if ln not in allowed]))
    # ข้อความตรงตัว: รูปลิงก์ของเว็บเดิม · แกะเลขจากชื่อไฟล์ ((\d+) หรือ \d+\.md / \d+\.json) · คิดรหัสข่าวจากลิงก์เอง
    bad = [p for p in ("/s/iq/", r"(\d+)", r"\d+\.md", r"-\d+\.json", "hexdigest()[:10]", "เลขข่าว>") if p in src]
    check(not bad, f"{f.parent.name}/{f.name}: ไม่แกะเลขข่าวจากชื่อไฟล์หรือลิงก์ ไม่คิดรหัสข่าวเอง", str(bad))

# ============================================================== 11. ภาษาอื่นหลุด: 2.2 ให้ตอบใหม่ · 2.4 QC ภาษา ส่งกลับแก้ (5 ธ.ค. 2569)
print("11. ตัวอักษรภาษาอื่น (ใบงาน 8b943917b3 มีคำฮีบรู \"מספר\"): 2.2 ตีกลับ · 2.4 QC ภาษา ส่งกลับ 2.2 ไม่เกิน 2 ครั้ง")
QCDIR = NEW / "2.4 QC ภาษา"
QCPY = QCDIR / "QCภาษา.py"
HEB = "מספר"


def run_qc(piece: dict, folder: str, tag: str) -> dict:
    """เหมือนเครื่องรับงานรันกล่องสคริปต์: in/ใบงาน/<ไฟล์ของชิ้น> + _data-1.json {"folder"} → out/<พอร์ต>/<โฟลเดอร์>/"""
    d = OUTD / tag
    for rel, data in next_inputs(piece, folder).items():
        p = d / "in" / "ใบงาน" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    (d / "out").mkdir(parents=True)
    env = {"ANVIL_IN": str(d / "in"), "ANVIL_OUT": str(d / "out"), "PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows"}
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(QCPY)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=str(d), env=env)
    ports = [x for x in (d / "out").iterdir() if x.is_dir()]
    got = {"code": p.returncode, "say": p.stdout.strip(), "err": p.stderr.strip()[-600:], "ports": [x.name for x in ports]}
    if len(ports) == 1:
        tops = [x for x in ports[0].iterdir()]
        got["folders"] = [x.name for x in tops]
        if len(tops) == 1 and tops[0].is_dir():
            got["piece"] = {f.relative_to(tops[0]).as_posix(): f.read_bytes() for f in sorted(tops[0].rglob("*")) if f.is_file()}
            got["folder"] = tops[0].name
    return got


def with_sheet(piece: dict, code: str, old: str, new: str) -> dict:
    x = dict(piece)
    t = x[f"ใบงาน-{code}.md"].decode("utf-8")
    assert old in t, old
    x[f"ใบงาน-{code}.md"] = t.replace(old, new, 1).encode("utf-8")
    return x


# 11ก. ทุกใบงานปกติจากข้อ 1 ผ่าน QC โดยไม่เปลี่ยนอะไร
for label, (pc, folder, fk) in made.items():
    p2 = run_box(R22, S22, PORTS22, "ข้อเสนอ", next_inputs(pc, folder), fk["2.2"], f"11_{label}_2.2")["piece"]
    q = run_qc(p2, NID[label], f"11_{label}_qc")
    check(q["ports"] == ["ผ่าน"] and q.get("piece") == p2 and q["code"] == 0 and not q["err"],
          f"11ก {label}: ใบงานปกติ → 2.4 ทาง ผ่าน ไฟล์ครบตรงทุกไบต์ ไม่เพิ่มไม่ลด", f"{q['ports']} {q['say'][:200]} {q['err']}")

# 11ข. 2.2 ตีกลับคำตอบที่มีคำฮีบรู (ตรงกับที่เกิดจริง) และตัวจีนที่ไม่มีในข่าว · ลิงก์ที่มีตัวอักษรอื่นไม่นับ
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ข้อจำกัดและสถานะ=f"ไม่มี {HEB}ชิปหรือมูลค่าการส่งออก จึงยังสรุปไม่ได้"),
         "11_2.2_ฮีบรู", "after", True, ["ภาษาอื่น", "ข้อจำกัดและสถานะ", HEB, "ฮีบรู"])
bad_case(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, tags=["東証", "ญี่ปุ่น"]), "11_2.2_จีนไม่มีในข่าว", "after", True,
         ["tags", "東証", "จีน"])
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, ask(a22, ข้อจำกัดและสถานะ=f"ยังต้องตรวจ {link0} เพิ่ม"), "11_2.2_ลิงก์ปกติ")
check(r["stage"] == "done", "11ข 2.2: คำตอบปกติ (ไทย อังกฤษ ลิงก์ ตัวเลข ·–“”%) ไม่ถูกตีกลับ", r.get("error", "")[:200])

# 11ค. QC เจอคำฮีบรู → ส่งกลับแก้ ครั้งที่ 1: ชิ้นหน้าตาเหมือนที่ 2.1 ส่ง + ใบงานที่ต้องแก้ + _QCภาษา
pc, folder, fk = made[lab0]
p2 = run_box(R22, S22, PORTS22, "ข้อเสนอ", ins20, a22, "11_base_2.2")["piece"]
heading = "## ข้อจำกัดและสถานะ\r\n\r\n"
bad1 = with_sheet(p2, code0, heading, heading + f"ไม่มี {HEB}ชิป ")
q = run_qc(bad1, code0, "11_qc_ส่งกลับ1")
back = q.get("piece") or {}
note = json.loads(back.get(f"_QCภาษา-{code0}.json", b"{}").decode("utf-8"))
check(q["ports"] == ["ส่งกลับแก้"] and note.get("ส่งกลับ") == 1 and note.get("ข่าว") == code0
      and [(x["หัวข้อ"], x["คำ"], x["ภาษา"]) for x in note.get("เจอ", [])] == [("ข้อจำกัดและสถานะ", HEB, "ฮีบรู")],
      "11ค 2.4: เจอคำฮีบรู → ทาง ส่งกลับแก้ ครั้งที่ 1 บอกหัวข้อ คำ ภาษา", f"{q['ports']} {note} {q['err']}")
want = {k: v for k, v in pc.items()}
check(all(sha(back.get(k, b"")) == sha(v) for k, v in want.items())
      and set(back) == set(want) | {f"ใบงานที่ต้องแก้-{code0}.md", f"_QCภาษา-{code0}.json"}
      and back[f"ใบงานที่ต้องแก้-{code0}.md"] == bad1[f"ใบงาน-{code0}.md"] and not switch_values(back, "หมวดเจาะ"),
      "11ค 2.4: ชิ้นที่ส่งกลับ = ไฟล์ของ 2.1 ตรงทุกไบต์ + ใบงานที่ต้องแก้ + _QCภาษา (ไม่มีไฟล์หมวดเจาะ)",
      str(sorted(set(back) ^ (set(want) | {f"ใบงานที่ต้องแก้-{code0}.md", f"_QCภาษา-{code0}.json"}))))

# 11ง. 2.2 รับงานที่ส่งกลับ: บอก AI คำที่เจอ แนบใบงานเดิม · ตอบใหม่ถูก → ใบงานไม่มีคำฮีบรู ไม่ส่ง ใบงานที่ต้องแก้ ต่อ
r = run_box(R22, S22, PORTS22, "ข้อเสนอ", next_inputs(back, code0), a22, "11_2.2_รับงานส่งกลับ")
prompt = (r.get("before") or {}).get("prompt", "")
p2b = r.get("piece") or {}
check(r["stage"] == "done" and "ส่งกลับมาแก้ (ครั้งที่ 1)" in prompt and HEB in prompt and "ข้อจำกัดและสถานะ" in prompt
      and f"ใบงานที่ต้องแก้-{code0}.md" in prompt and f"in/ข้อเสนอ/ใบงานที่ต้องแก้-{code0}.md" in (r.get("before") or {}).get("attach", []),
      "11ง 2.2: งานที่ส่งกลับ บอก AI ว่าเจอคำไหน หัวข้อไหน และแนบใบงานฉบับก่อน", r.get("error", "")[:300])
check(f"ข้อเสนอเดิม/ใบงานที่ต้องแก้-{code0}.md" not in p2b and f"ใบงานที่ต้องแก้-{code0}.md" not in p2b
      and p2b.get(f"ข้อเสนอเดิม/_QCภาษา-{code0}.json") == back[f"_QCภาษา-{code0}.json"]
      and switch_values(p2b, "หมวดเจาะ") == [a22["record"]["หมวดเจาะ"]] and HEB.encode() not in p2b.get(f"ใบงาน-{code0}.md", HEB.encode()),
      "11ง 2.2: ใบงานใหม่ไม่มีคำฮีบรู · ใบงานที่ต้องแก้ ไม่ไปต่อ · _QCภาษา ไปต่อใน ข้อเสนอเดิม/ · ⑂ เห็นหมวดเดียว",
      str(sorted(k for k in p2b if "QC" in k or "ต้องแก้" in k)))
check(all(sha(p2b.get(k, b"")) == sha(v) for k, v in pc.items() if k.startswith("ข้อมูลดิบ/")),
      "11ง 2.2: ข้อมูลดิบ/ ของงานที่ส่งกลับยังตรงต้นฉบับทุกไบต์")
q = run_qc(p2b, code0, "11_qc_รอบสองผ่าน")
check(q["ports"] == ["ผ่าน"] and q.get("piece") == p2b, "11ง 2.4: ใบงานที่แก้แล้วผ่าน QC ไปเฝ้า 3", q["say"][:200])

# 11จ. ยังเจออีก: ครั้งที่ 2 ส่งกลับ · ครั้งที่ 3 พักงาน
q2 = run_qc(with_sheet(p2b, code0, heading, heading + f"{HEB} "), code0, "11_qc_ส่งกลับ2")
n2 = json.loads((q2.get("piece") or {}).get(f"_QCภาษา-{code0}.json", b"{}").decode("utf-8"))
check(q2["ports"] == ["ส่งกลับแก้"] and n2.get("ส่งกลับ") == 2
      and not any(k.startswith("ข้อเสนอเดิม/") and ("QC" in k or "ต้องแก้" in k) for k in q2.get("piece", {})),
      "11จ 2.4: ส่งกลับครั้งที่ 2 (นับจาก _QCภาษา ใน ข้อเสนอเดิม/) ไม่มีบันทึกรอบก่อนติดไปซ้ำ", f"{q2['ports']} {n2}")
r3 = run_box(R22, S22, PORTS22, "ข้อเสนอ", next_inputs(q2["piece"], code0), a22, "11_2.2_รับงานส่งกลับ2")
q3 = run_qc(with_sheet(r3["piece"], code0, heading, heading + f"{HEB} "), code0, "11_qc_พักงาน")
check(r3["stage"] == "done" and q3["ports"] == ["พักงาน"] and f"พักงาน-QCภาษา-{code0}.md" in q3.get("piece", {})
      and "ส่งกลับ 2.2 แก้ไปแล้ว 2 ครั้ง" in q3["say"],
      "11จ 2.4: ครั้งที่ 3 ยังเจอ → พักงาน พร้อมเหตุผล (ไม่วนไม่จบ)", q3["say"][:200])

# 11ฉ. คำที่มีในข่าวต้นทางใช้ได้ · ในลิงก์ไม่นับ · ชิ้นที่ไม่ใช่ใบงานของ 2.2 → พักงาน
news_rel = f"ข้อมูลดิบ/ข่าวต้นทาง-{code0}.md"
x = dict(p2)
x[news_rel] = x[news_rel] + "\n東証 ตลาดหุ้นโตเกียว\n".encode("utf-8")
q = run_qc(with_sheet(x, code0, heading, heading + "東証 ยังไม่ประกาศ https://example.jp/東証/ข่าว "), code0, "11_qc_คำในข่าว")
check(q["ports"] == ["ผ่าน"], "11ฉ 2.4: คำภาษาอื่นที่มีในข่าวต้นทาง และตัวอักษรในลิงก์ ไม่นับ", q["say"][:200])
q = run_qc({k: v for k, v in p2.items() if not k.startswith(f"ใบงาน-")}, code0, "11_qc_ไม่ใช่ใบงาน")
check(q["ports"] == ["พักงาน"] and "ไม่มี ใบงาน-" in q["say"], "11ฉ 2.4: ชิ้นที่ไม่มีใบงาน → พักงาน พร้อมเหตุผล", q["say"][:200])
x = dict(back)
x.pop(f"_QCภาษา-{code0}.json")
bad_case(R22, S22, PORTS22, "ข้อเสนอ", x, a22, "11_2.2_ส่งกลับไม่มีบันทึก", "before", False, ["_QCภาษา", "ไม่มีบันทึก QC"])

# 11ช. odd_words ของสองไฟล์ตรงกันทุกบรรทัด (แก้ที่หนึ่งต้องแก้อีกที่)
block = lambda src: src[src.index("ODD_LINK = "):src.index("    return found\n") + len("    return found\n")]  # noqa: E731
check(block(R22.read_text(encoding="utf-8")) == block(QCPY.read_text(encoding="utf-8")),
      "11ช กติกา 2.2 กับ 2.4 ใช้วิธีหาตัวอักษรภาษาอื่นชุดเดียวกันทุกบรรทัด")

print(f"\nสรุป: ผ่าน {passed} · ไม่ผ่าน {len(failed)}")
for f in failed:
    print("  -", f[:400])
sys.exit(1 if failed else 0)
