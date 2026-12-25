"""จำลองเครื่องรับงานของ ANVIL แบบย่อ ให้เทสต์ของชุด D (ไม่เรียก AI · ไม่ต่อเน็ต)
กล่องแบบฟอร์ม: วางชิ้นงานใน in/<ช่อง>/ + _data-1.json {"folder"} + _form_job.json → รันกติกา before → (คำตอบปลอม) → after
→ อ่าน _form_result.json แล้วทำชิ้นงานถัดไปจาก files (name / text / json / from) แบบเดียวกับ worker._run_form
กล่องโปรแกรม: ports.json + สคริปต์ของกล่องในโฟลเดอร์งาน รันด้วยโฟลเดอร์งานเป็นที่ตั้ง (แบบ angle_common.take ของต้นไม้)"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW = HERE.parent / "ใหม่"
RUN = HERE / "รันไม่มีเน็ต.py"
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True,
        "form_result_from": True, "form_web_pages": True, "form_ways": True}
TMP = Path(tempfile.mkdtemp(prefix="ชุดD-"))
_n = [0]


def load(folder: Path) -> dict:
    """{พาธในชิ้นงาน: bytes}"""
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in sorted(folder.rglob("*")) if f.is_file()}


def job_dir(name: str) -> Path:
    _n[0] += 1
    d = TMP / f"{_n[0]:03d}-{name}"
    d.mkdir(parents=True)
    return d


def run(script: Path, args: list, cwd: Path, web: dict | None = None) -> subprocess.CompletedProcess:
    conf = cwd / "_เว็บปลอม.json"
    conf.write_text(json.dumps(web or {}, ensure_ascii=False), encoding="utf-8")
    return subprocess.run([sys.executable, "-X", "utf8", str(RUN), str(conf), str(script), *args], cwd=cwd,
                          capture_output=True, timeout=180, env={"PYTHONIOENCODING": "utf-8", "SYSTEMROOT": "C:\\Windows",
                                                                 "PATH": "", "TEMP": str(TMP), "TMP": str(TMP)})


class FormJob:
    """งานหนึ่งงานของกล่องแบบฟอร์ม"""

    def __init__(self, box: str, label: str, rules: str, piece: dict, code: str, attempt: int = 1, port: str = "รับ"):
        self.dir = job_dir(label.split()[0])
        self.rules = NEW / box / rules
        self.code = code
        base = self.dir / "in" / port
        for rel, data in piece.items():
            f = base / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(data)
        (base / "_data-1.json").write_text(json.dumps({"folder": code}), encoding="utf-8")
        inputs = [f.relative_to(self.dir).as_posix() for f in sorted(base.rglob("*")) if f.is_file()]
        (self.dir / "_form_job.json").write_text(json.dumps({
            "box_id": "b_test_" + label.split()[0], "box_label": label, "ports_out": [], "inputs": inputs,
            "attempt": attempt, "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
        tools = self.dir / "เครื่องมือ"
        tools.mkdir()
        shutil.copyfile(self.rules, tools / rules)
        self.tool = tools / rules
        self.log = []

    def stage(self, name: str, web: dict | None = None) -> dict:
        out = self.dir / ("_form_before.json" if name == "before" else "_form_result.json")
        out.unlink(missing_ok=True)
        r = run(self.tool, [name, str(self.dir)], self.dir, web)
        self.log.append(r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace"))
        if r.returncode != 0:
            raise AssertionError(f"กติกา {name} จบด้วยรหัส {r.returncode}: {self.log[-1][-3000:]}")
        return json.loads(out.read_text(encoding="utf-8"))

    def before(self) -> dict:
        return self.stage("before")

    def after(self, port: str, record: dict, web_pages: list | None = None, web: dict | None = None) -> dict:
        (self.dir / "_form_answer.json").write_text(json.dumps({"port": port, "record": record}, ensure_ascii=False), encoding="utf-8")
        if web_pages is not None:
            (self.dir / "_form_web.json").write_text(json.dumps({"pages": web_pages}, ensure_ascii=False), encoding="utf-8")
        return self.stage("after", web)

    def piece(self, result: dict) -> dict:
        """ชิ้นงานที่ส่งออก (โฟลเดอร์ <รหัสข่าว>/ เดียว) แบบที่ worker เขียนลงช่องส่ง"""
        assert "files" in result, result
        out = {}
        for item in result["files"]:
            top, _, rel = item["name"].partition("/")
            assert top == self.code and rel, f"ชื่อไฟล์ต้องอยู่ใต้ {self.code}/: {item['name']}"
            assert rel not in out, f"ชื่อไฟล์ซ้ำ {rel}"
            if "from" in item:
                out[rel] = (self.dir / item["from"]).read_bytes()
            elif "json" in item:
                out[rel] = (json.dumps(item["json"], ensure_ascii=False, indent=2) + "\n").encode("utf-8")
            else:
                out[rel] = item["text"].encode("utf-8")
        return out


def schema_errors(value, schema, where="") -> list:
    """ตัวตรวจ schema แบบย่อ (ชนิด enum required additionalProperties) ให้คำตอบปลอมตรงแบบฟอร์มจริง"""
    t = schema.get("type")
    types = t if isinstance(t, list) else [t]
    ok = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "null": type(None)}
    if t and not any(isinstance(value, ok[x]) and not (x == "integer" and isinstance(value, bool)) for x in types):
        return [f"{where}: ต้องเป็น {t} ได้ {type(value).__name__}"]
    out = []
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{where}: {value!r} ไม่อยู่ใน enum")
    if isinstance(value, dict):
        for k in schema.get("required", []):
            if k not in value:
                out.append(f"{where}.{k}: ขาด")
        for k, v in value.items():
            if k in schema.get("properties", {}):
                out += schema_errors(v, schema["properties"][k], f"{where}.{k}")
            elif schema.get("additionalProperties") is False:
                out.append(f"{where}.{k}: ไม่รู้จักช่องนี้")
    if isinstance(value, list) and "items" in schema:
        for i, v in enumerate(value):
            out += schema_errors(v, schema["items"], f"{where}[{i}]")
    return out


def python_box(box: str, main: str, piece: dict, code: str, outs: list, web: dict | None = None):
    """(รหัสจบ, {ช่องส่ง: ชิ้นงาน}, ข้อความที่พิมพ์)"""
    d = job_dir(box.split()[0])
    base = d / "in" / "รับ"
    for rel, data in piece.items():
        f = base / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(data)
    (base / "_data-1.json").write_text(json.dumps({"folder": code}), encoding="utf-8")
    for o in outs:
        (d / "out" / o).mkdir(parents=True)
    (d / "ports.json").write_text(json.dumps({"inputs": {"รับ": "in/รับ"}, "outputs": {o: f"out/{o}" for o in outs}},
                                             ensure_ascii=False), encoding="utf-8")
    tools = d / "เครื่องมือ"
    shutil.copytree(NEW / box, tools)
    r = run(tools / main, [], d, web)
    said = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    got = {}
    for o in outs:
        tops = list((d / "out" / o).iterdir())
        if tops:
            assert len(tops) == 1 and tops[0].name == code, f"ช่อง {o} ต้องมีโฟลเดอร์ {code}/ เดียว ได้ {tops}"
            got[o] = load(tops[0])
    return r.returncode, got, said
