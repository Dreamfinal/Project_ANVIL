"""เครื่องรับงานจำลองของเทสต์ทั้งสาย (ชุด G) · ไม่เรียก AI ไม่ต่อ Server ไม่ออกเน็ตจริง

ทำตาม server/anvil/worker.py ทีละขั้น (อ่านโค้ดจริง 4 ธ.ค. 2569):
- วางชิ้นงาน: ไฟล์ของชิ้นลง in/<ช่องเข้า>/<ชื่อในชิ้น> + ข้อมูลของชิ้น (data) เป็น _data-1.json (ถ้าชิ้นมีไฟล์ชื่อนี้เอง = _data-1b.json)
  (worker._prepare บรรทัด ~1983–2015) · ports.json · Note เป็น _note/<ชื่อ>.md (editable = กติกาเขียนกลับได้)
- กล่องแบบฟอร์ม (worker._run_form): กติกา + แบบฟอร์มลง เครื่องมือ/ · _form_job.json · กติกา before → คำตอบปลอมต้องผ่าน
  worker.schema_errors ตัวจริง และ port ต้องเป็นช่องออก → กติกา after → เขียนไฟล์ตาม files (json / text / from) ลง out/<ช่องออก>/
  · values = ไฟล์ <โฟลเดอร์>.values.json ข้างชิ้น → data ของชิ้นถัดไป {"folder", "values"} (worker._collect)
- กล่องโปรแกรม: สคริปต์ทุกไฟล์ของกล่องลง เครื่องมือ/ รันในโฟลเดอร์งาน
- ⑂ แยกทาง: ตาม gates.switch_values / switch_way (ค่าที่ส่งมากับชิ้นก่อน ไม่มีก็อ่านช่องบนสุดของ .json เล็กทุกไฟล์)
ตัวรัน: กติกาชุด C ใช้ ทดสอบ/ดึงปลอม.py ของชุด C (หน้าเว็บจริงที่เก็บไว้) · ที่เหลือใช้ ทดสอบ/รันไม่มีเน็ต.py ของชุด D
"""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

G = Path(__file__).resolve().parent
V2 = G.parent
ROOT = V2.parents[1]
PY = sys.executable
sys.path.insert(0, str(ROOT / "server"))
from anvil.worker import schema_errors  # noqa: E402  ตัวตรวจ schema ตัวจริงของเครื่องรับงาน

C_RUN = V2 / "C_ลำต้นและตรวจ" / "ทดสอบ" / "ดึงปลอม.py"
D_RUN = V2 / "D_แก่นและกิ่ง" / "ทดสอบ" / "รันไม่มีเน็ต.py"
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True, "form_result_from": True,
        "form_web_pages": True, "form_ways": True}
SWITCH_JSON_MAX = 64 * 1024

checks: list[tuple[bool, str]] = []


def check(ok, what: str, detail: str = "") -> bool:
    checks.append((bool(ok), what + (f" · {detail}" if detail and not ok else "")))
    print(("  ผ่าน    " if ok else "  ไม่ผ่าน ") + what + (f" · {detail}" if detail and not ok else ""))
    return bool(ok)


class Piece:
    """ชิ้นงานหนึ่งชิ้น: ไฟล์ {ชื่อในชิ้น: ไบต์} + data แบบที่ Server เก็บ ({"folder", "values"} หรือ {"values"})"""

    def __init__(self, files: dict, data: dict | None, label: str = ""):
        self.files, self.data, self.label = dict(files), data, label

    @classmethod
    def from_dir(cls, d: Path, data: dict | None, label: str = "") -> "Piece":
        return cls({f.relative_to(d).as_posix(): f.read_bytes() for f in sorted(d.rglob("*")) if f.is_file()}, data, label)

    def items(self) -> list[dict]:
        return [{"name": n, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b)} for n, b in sorted(self.files.items())]

    def text(self, name: str) -> str:
        return self.files[name].decode("utf-8-sig")


def _place(job: Path, port_in: str, piece: Piece) -> list[Path]:
    base = job / "in" / port_in
    base.mkdir(parents=True, exist_ok=True)
    for name, data in piece.files.items():
        f = base.joinpath(*name.split("/"))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    if piece.data is not None:
        side = base / "_data-1.json"
        if side.exists():
            side = side.with_name("_data-1b.json")
        side.write_text(json.dumps(piece.data, ensure_ascii=False, indent=2), encoding="utf-8")
    return [f for f in sorted(base.rglob("*")) if f.is_file()]


def _ports_json(job: Path, port_in: str, ports_out: list, notes: dict | None, editable=()) -> None:
    """notes = {ชื่อ: ข้อความ} · editable = ชื่อ Note ที่ติดแบบให้โปรแกรมอ่านและเขียน (กติกาเขียนกลับได้ · worker ส่งกลับ Server)"""
    for p in ports_out:
        (job / "out" / p).mkdir(parents=True, exist_ok=True)
    note_map = {}
    for name, text in (notes or {}).items():
        f = job / "_note" / f"{name}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(text.encode("utf-8"))
        note_map[name] = {"file": f"_note/{name}.md", "editable": name in editable}
    (job / "ports.json").write_text(json.dumps({**({"notes": note_map} if note_map else {}), "inputs": {port_in: f"in/{port_in}"},
                                                "outputs": {p: f"out/{p}" for p in ports_out}}, ensure_ascii=False, indent=2),
                                    encoding="utf-8")


def _run(runner: str, script: Path, args: list, job: Path, web: dict | None) -> subprocess.CompletedProcess:
    if runner == "C":
        cmd = [PY, "-I", "-X", "utf8", str(C_RUN), str(script), *args]
        env = None
    else:
        conf = job / "_เว็บปลอม.json"
        conf.write_text(json.dumps(web or {"offline": True}, ensure_ascii=False), encoding="utf-8")
        cmd = [PY, "-X", "utf8", str(D_RUN), str(conf), str(script), *args]
        env = {"PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows", "PATH": "", "TEMP": str(job), "TMP": str(job)}
    return subprocess.run(cmd, cwd=job, capture_output=True, timeout=300, env=env)


def _write_outputs(job: Path, res: dict, inputs: list[Path]) -> Path:
    """= worker._run_form ช่วงเขียนไฟล์: ตรวจชื่อ · from ต้องเป็นไฟล์รับเข้า · values ข้างชิ้น"""
    d = job / "out" / res["port"]
    names, tops = [], set()
    ins = {f.resolve() for f in inputs}
    for item in res["files"]:
        name = item["name"]
        parts = name.split("/")
        assert parts and all(parts) and name not in names and not name.endswith(".values.json"), f"ชื่อไฟล์ใช้ไม่ได้ {name}"
        kinds = [k for k in ("json", "text", "from") if k in item]
        assert len(kinds) == 1, f"{name}: {kinds}"
        t = d.joinpath(*parts)
        t.parent.mkdir(parents=True, exist_ok=True)
        if kinds == ["json"]:
            t.write_text(json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        elif kinds == ["text"]:
            t.write_text(item["text"], encoding="utf-8")
        else:
            src = (job / item["from"]).resolve()
            assert src in ins, f"from ของ {name} ไม่ใช่ไฟล์รับเข้า: {item['from']}"
            shutil.copyfile(src, t)
        names.append(name)
        tops.add(parts[0])
    if isinstance(res.get("values"), dict) and res["values"]:
        (d / f"{names[0].split('/')[0]}.values.json").write_text(json.dumps(res["values"], ensure_ascii=False), encoding="utf-8")
    return d


def _collect(port_dir: Path, label: str) -> list[Piece]:
    """= worker._collect: หนึ่งโฟลเดอร์บนสุด = หนึ่งชิ้น · values จากไฟล์ข้าง"""
    out = []
    if not port_dir.exists():
        return out
    vals = {e.name[:-len(".values.json")]: json.loads(e.read_text(encoding="utf-8-sig"))
            for e in port_dir.iterdir() if e.is_file() and e.name.endswith(".values.json")}
    for e in sorted(port_dir.iterdir()):
        if e.name.endswith(".values.json"):
            continue
        v = vals.get(e.name, vals.get(e.stem))
        if e.is_dir():
            data = {"folder": e.name, **({"values": v} if v is not None else {})}
            out.append(Piece.from_dir(e, data, label))
        else:
            out.append(Piece({e.name: e.read_bytes()}, {"values": v} if v is not None else None, label))
    return out


class Result:
    def __init__(self, job, port=None, pieces=None, before=None, result=None, error=None, said=""):
        self.job, self.port, self.pieces, self.before, self.result, self.error, self.said = job, port, pieces or {}, before, result, error, said

    def one(self, port=None) -> Piece:
        got = self.pieces.get(port or self.port) or []
        assert len(got) == 1, f"ช่อง {port or self.port} ต้องมีชิ้นเดียว ได้ {len(got)} · {self.error or ''}"
        return got[0]


def form_box(job: Path, box_dir: Path, label: str, piece: Piece, port_in: str, ports_out: list, answer, runner="D",
             web=None, web_pages=None, notes=None, ways=None, editable_notes=()) -> Result:
    """กล่อง AI คิดอย่างเดียวหนึ่งงาน · answer = dict หรือ callable(before, job) -> dict
    Note ที่แก้ได้ (editable_notes) อ่านกลับได้จาก <job>/_note/<ชื่อ>.md หลังจบงาน (แบบที่ worker ส่งกลับ Server)"""
    shutil.rmtree(job, ignore_errors=True)
    job.mkdir(parents=True)
    files = _place(job, port_in, piece)
    _ports_json(job, port_in, ports_out, notes, editable_notes)
    tools = job / "เครื่องมือ"
    tools.mkdir()
    rules = next(box_dir.glob("*.rules.py"))
    schema_f = next(box_dir.glob("*.schema.json"))
    for f in (rules, schema_f):
        shutil.copyfile(f, tools / f.name)
    schema = json.loads(schema_f.read_text(encoding="utf-8-sig"))
    (job / "_form_job.json").write_text(json.dumps({
        "box_id": "b_" + label.split()[0], "box_label": label, "ports_out": ports_out,
        "inputs": [f.relative_to(job).as_posix() for f in files], "ways": ways or {}, "agents_md_sha256": "-",
        "attempt": 1, "capabilities": CAPS}, ensure_ascii=False, indent=2), encoding="utf-8")

    def stage(name: str) -> dict:
        out = job / ("_form_before.json" if name == "before" else "_form_result.json")
        out.unlink(missing_ok=True)
        r = _run(runner, Path("เครื่องมือ") / rules.name, [name, str(job)], job, web)
        said = (r.stdout + r.stderr).decode("utf-8", "replace")
        (job / f"_พิมพ์_{name}.txt").write_text(said, encoding="utf-8")
        if r.returncode != 0:
            return {"error": f"กติกา {name} จบด้วยรหัส {r.returncode}: {said[-1500:]}", "crash": True}
        return json.loads(out.read_text(encoding="utf-8-sig"))

    before = stage("before")
    if before.get("error"):
        return Result(job, before=before, error="before: " + str(before["error"]))
    ans = answer(before, job) if callable(answer) else answer
    bad = schema_errors(ans, schema)
    if bad:
        return Result(job, before=before, error="schema: " + " · ".join(bad[:8]))
    if ans.get("port") not in ports_out:
        return Result(job, before=before, error=f"port {ans.get('port')!r} ไม่ใช่ช่องออก")
    (job / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False, indent=2), encoding="utf-8")
    if web_pages is not None:
        (job / "_form_web.json").write_text(json.dumps({"pages": web_pages}, ensure_ascii=False), encoding="utf-8")
    res = stage("after")
    if res.get("error"):
        return Result(job, before=before, result=res, error="after: " + str(res["error"]))
    assert res.get("port") in ports_out, res.get("port")
    _write_outputs(job, res, files)
    pieces = {p: _collect(job / "out" / p, label) for p in ports_out}
    return Result(job, res["port"], pieces, before, res)


def python_box(job: Path, box_dir: Path, main: str, label: str, piece: Piece, port_in: str, ports_out: list, web=None,
               runner="D") -> Result:
    shutil.rmtree(job, ignore_errors=True)
    job.mkdir(parents=True)
    _place(job, port_in, piece)
    _ports_json(job, port_in, ports_out, None)
    tools = job / "เครื่องมือ"
    tools.mkdir()
    for f in box_dir.iterdir():
        if f.is_file() and f.suffix == ".py":
            shutil.copyfile(f, tools / f.name)
    r = _run(runner, Path("เครื่องมือ") / main, [], job, web)
    said = (r.stdout + r.stderr).decode("utf-8", "replace")
    (job / "_พิมพ์.txt").write_text(said, encoding="utf-8")
    pieces = {p: _collect(job / "out" / p, label) for p in ports_out}
    got = [p for p in ports_out if pieces[p]]
    err = None if r.returncode == 0 else f"จบด้วยรหัส {r.returncode}: {said[-1500:]}"
    return Result(job, got[0] if len(got) == 1 else None, pieces, error=err, said=said)


def switch_way(piece: Piece, field: str, ways: list) -> str:
    """= gates.switch_values + switch_way"""
    data = piece.data or {}
    sent = data.get("values") if isinstance(data.get("values"), dict) else data
    if isinstance(sent, dict) and field in sent:
        found = [sent[field]]
    else:
        found = []
        for name, b in piece.files.items():
            if not name.lower().endswith(".json") or name.lower().endswith(".values.json") or len(b) > SWITCH_JSON_MAX:
                continue
            try:
                doc = json.loads(b.decode("utf-8-sig"))
            except ValueError:
                continue
            if isinstance(doc, dict) and field in doc:
                found.append(doc[field])
    names = {str(v).strip() if v is not None else None for v in found}
    if len(names) != 1 or None in names:
        return "other"
    want = names.pop()
    return want if want in ways else "other"


# ------------------------------------------------------------------ ตรวจกติกากลางของสัญญาไฟล์ระหว่างขั้น
def contract(stage: str, sid: str, before: Piece, after: Piece, allow_missing=()) -> None:
    lost = [n for n, b in before.files.items() if n not in allow_missing and after.files.get(n) != b]
    check(not lost, f"{stage}: ส่งต่อไฟล์ที่ได้รับครบ ตรงทุกไบต์ ({len(before.files)} ไฟล์)", f"หาย/ถูกแก้ {lost[:6]}")
    check((after.data or {}).get("folder") == sid, f"{stage}: ชิ้นเป็นโฟลเดอร์ {sid}/", str(after.data))
    new = [n for n in after.files if n not in before.files]
    bad_json = [n for n in new if n.rsplit("/", 1)[-1].startswith("_") and n.endswith(".json")
                and (not n.endswith(f"-{sid}.json") or len(after.files[n]) >= 64 * 1024)
                and not n.rsplit("/", 1)[-1].startswith("_data-")]
    check(not bad_json, f"{stage}: ไฟล์โปรแกรมอ่านใหม่ชื่อ _x-{sid}.json เล็กกว่า 64 KB", str(bad_json))
    side = [n for n in after.files if n.rsplit("/", 1)[-1].startswith("_data-")]
    if side:
        print(f"    (ข้อมูลข้างชิ้นที่ติดไปเป็นไฟล์: {side})")
