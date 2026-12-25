"""รันกติกากล่องวงใหม่นอกโรงงาน (โปรเซสแยก เหมือนเครื่องรับงาน) · ไม่แตะฐานข้อมูลหรือ Server · ต้นไม้จริงของ v2 จาก ชิ้นก่อนเข้า4.8_v2.zip"""
import json, re, shutil, subprocess, sys, tempfile, threading, zipfile
from pathlib import Path
H = Path(__file__).resolve().parent; W = H.parents[1]; NEW = H / "ใหม่"; DEV = W / "เฝ้า3_ตรวจทีละกล่อง_19ธค/หลักฐาน/กล่องของDev_19ธค"; N = "ข่าวกิ่งที่ทำแล้ว v2"
Z = zipfile.ZipFile(H.parent / "ชิ้นก่อนเข้า4.8_v2.zip"); _L = threading.Lock(); USE = json.loads(Z.read("ชิ้น.json")); CODES = sorted({k.split("/")[0] for k in USE})
CAP = {"form_result_folders": True, "form_result_from": True, "form_before_result": True}
BOX = {"4.6": "ตัดกิ่งอ่อน", "4.7": "แตกกิ่งในกิ่ง", "4.8": "คัดคำถาม", "4.9": "ปิดต้นไม้"}
J = lambda files, stem: json.loads(next(v for k, v in files.items() if k.startswith(stem)))  # noqa: E731
dump = lambda x: json.dumps(x, ensure_ascii=False, indent=1).encode()  # noqa: E731


def piece(code, when="แรก"):
    with _L: return {n: Z.read("b/" + s) for n, s in USE[f"{code}/{when}"].items()}


def start(code):
    """ชิ้นตอนออกจาก 4.5 รอบแรก (ก่อนเข้า 4.6): ถอยสมุดรอบแรกกลับเป็นผลเจาะ"""
    f = piece(code); b = J(f, "_ต้นไม้-"); assert b["รอบ"] == 1; cut = {x["กิ่ง"]: x for x in b.get("ตัดแล้ว") or []}
    facts = [{k: v for k, v in x.items() if k != "รอบ"} for x in b["ข้อเท็จจริง"] if x.get("รอบ") == 1 and not x.get("คัดลอกจาก")] + [{k: v for k, v in x.items() if k != "รอบ"} for c in cut.values() for x in c["ข้อเท็จจริง"]]
    rows = b["แถว"] + [{"รหัส": k, "คำถาม": c["คำถาม"], "ความต้องการแฝง": "", "ผล": "ได้บางส่วน", "สถานะหลักฐาน": "ตรวจผ่าน", "คำตอบสั้น": "", "ข้อเท็จจริง": [x["รหัส"] for x in c["ข้อเท็จจริง"]], "คำค้นที่ใช้": [], "ช่องว่าง": ""} for k, c in cut.items()]
    pick = b["เลือก"]
    for x in pick["กิ่ง"]:
        if x["รหัส"] in cut: x.update({"ทาง": "ค้นเอกสาร", "เหตุผล": "รอบแรก", "ใบค้น": {"หาอะไร": x["คำถาม"], "คำค้น": "-", "คำค้นสำรอง": "", "ตอบแล้วเมื่อ": "", "ต้นทางแบบไหน": "", "คนอ่านจะทำอะไรต่างไป": ""}})
    return {**{k: v for k, v in f.items() if not k.startswith(("_ต้นไม้-", "ผลกิ่ง-"))}, f"_กิ่งที่เลือก-{code}.json": dump(pick), f"ผลกิ่ง-{code}.md": b"x",
            f"_ข้อเท็จจริงกิ่ง-{code}.json": dump({"ข่าว": code, "หมวด": "", "แหล่ง": b["แหล่ง"], "ข้อเท็จจริง": facts, "กิ่ง": rows, "ดึงไม่ได้": b["ดึงไม่ได้"]})}


def rules(no, ed=None): return ed if ed and ed.suffix == ".py" else next((ed or NEW).glob(f"{no}*/*.rules.py"))


_SRC = {}


def run_here(path, args, what, cwd=None):
    """รันกติกาในโปรเซสนี้เลย (ไม่เปิด python ใหม่ทุกก้าว เร็วกว่าราว 5 เท่า) · ตัวแปรของกติกาแยกทุกครั้ง · ใช้ทีละงานต่อโปรเซส"""
    import contextlib, io, os, traceback
    src = _SRC.setdefault(str(path), None) or compile(Path(path).read_text(encoding="utf-8"), str(path), "exec"); _SRC[str(path)] = src
    old, buf, here, mods = sys.argv, io.StringIO(), os.getcwd(), list(sys.path); sys.argv = [str(path), *args]; sys.path.insert(0, str(Path(path).parent)); code_ = 0
    try:
        if cwd: os.chdir(cwd)
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): exec(src, {"__name__": "__main__", "__file__": str(path)})
    except SystemExit as e: code_ = e.code or 0
    except BaseException: buf.write(traceback.format_exc()[-1500:]); code_ = 1
    finally: sys.argv = old; sys.path[:] = mods; os.chdir(here)
    assert code_ == 0, f"{what}: {buf.getvalue()[-1500:]}"
    return buf.getvalue()


def job(no, code, files, stage, answer=None, notes=None, attempt=1, ed=None):
    """→ (ผลดิบ, ไฟล์ชิ้นที่ส่งออก, ที่พิมพ์)"""
    d = Path(tempfile.mkdtemp(prefix="anvil-w-"))
    try:
        for n, t in files.items(): p = d / "in/รับ" / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t)
        have = {}
        for i, (k, t) in enumerate((notes or {}).items()): (d / f"n{i}.md").write_text(t, encoding="utf-8"); have[k] = {"file": f"n{i}.md", "editable": True}
        (d / "ports.json").write_text(json.dumps({"notes": have}, ensure_ascii=False), encoding="utf-8")
        (d / "_form_job.json").write_text(json.dumps({"inputs": [x.relative_to(d).as_posix() for x in (d / "in").rglob("*") if x.is_file()], "box_id": "b", "box_label": f"{no} {BOX.get(no, '')}", "attempt": attempt, "capabilities": CAP}, ensure_ascii=False), encoding="utf-8")
        if answer is not None: (d / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        said = run_here(rules(no, ed), [stage, str(d)], f"{no} {stage} {code}")
        x = json.loads((d / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8")); out = {}
        for f in (x.get("result") or x).get("files") or []: out[f["name"].split("/", 1)[1]] = (d / f["from"]).read_bytes() if "from" in f else (f["text"].encode() if "text" in f else dump(f["json"]))
        for i, k in enumerate(notes or {}): notes[k] = (d / f"n{i}.md").read_text(encoding="utf-8")
        return x, out, said
    finally: shutil.rmtree(d, ignore_errors=True)


def step(no, code, files, ask, notes=None):
    """กล่องหนึ่งจนจบ: before → (ถาม) → after → (ทางออก, ไฟล์)"""
    x, out, _ = job(no, code, files, "before", notes=notes); assert "error" not in x, (no, code, x)
    if "result" in x: return x["result"]["port"], out
    x, out, _ = job(no, code, files, "after", ask(no, x["prompt"]), notes); assert "error" not in x, (no, code, x["error"])
    return x["port"], out
