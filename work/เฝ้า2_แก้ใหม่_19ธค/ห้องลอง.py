"""รันสองกล่องใหม่กับข่าวจริงนอกโรงงาน: กติกาจริง (โปรเซสแยก) + Luna จริง (คำตอบเก็บใน ผลลูน่า/ ถามซ้ำข้อความเดิมไม่เสีย token)"""
import importlib.util, json, pickle, re, shutil, subprocess, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; W = H.parent; EV = W / "เฝ้า2_ตรวจทีละกล่อง_19ธค" / "หลักฐาน" / "ผลจริง_เฝ้า2v2_16-18ธค.zip"
_s = importlib.util.spec_from_file_location("ลูน่า", W / "เฝ้า1_แก้ก้าว3-6_19ธค" / "ลูน่า.py"); LU = importlib.util.module_from_spec(_s); _s.loader.exec_module(LU); LU.OUT = H / "ผลลูน่า"
z2 = zipfile.ZipFile(EV); z1 = zipfile.ZipFile(W / "เฝ้า1_ตรวจทีละกล่อง_19ธค" / "หลักฐาน" / "ผลจริง_v2_16-18ธค.zip")
ROWS = [json.loads(l) for l in z2.read("ตาราง.jsonl").decode("utf8").splitlines()]
TAGS = {n.split("/")[1][:10]: n for n in z1.namelist() if n.startswith("2.3ป้าย/")}
IN = {r["ข่าว"]: r for r in ROWS if r["กล่อง"] == "1.1"}; HEAD = {c: r["หัวข่าว"] for c, r in IN.items()}
CAP = {"form_result_folders": True, "form_result_from": True, "form_before_result": True, "form_web_pages": True, "form_ways": True, "form_web_search": True, "form_input_images": True}
BOX = {"1.1": ("1.1 ผู้อ่านและทางเงิน", "ผู้อ่านและทางเงิน", ["กลุ่มผู้อ่าน"], "ข่าวคัดแล้ว"), "1.2": ("1.2 บก.ตั้งประเด็น", "บก.ตั้งประเด็น", ["ใบงาน"], "ข้อเสนอ")}


def news(c):
    """ชิ้นงานที่เฝ้า 1 ส่งเข้าเฝ้า 2 (ไฟล์จริง)"""
    f = {n: z2.read("ไฟล์/" + s) for n, s in IN[c]["ไฟล์"].items() if n.startswith(("_คัดข่าว-", "ข่าวต้นทาง-"))}
    return {**f, f"_ป้ายข่าว-{c}.json": z1.read(TAGS[c])}


def run(rules, files, stage, answer=None, attempt=1, port="ขาเข้า", extra=(), label=""):
    """รันกติกาหนึ่งขั้น → (ผล, ไฟล์ของชิ้นที่ส่งออก)"""
    d = Path(tempfile.mkdtemp(prefix="anvil-f2-"))
    try:
        for n, t in files.items(): p = d / "in" / port / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t if isinstance(t, bytes) else t.encode("utf-8"))
        (d / "_form_job.json").write_text(json.dumps({"inputs": [f"in/{port}/{n}" for n in files], "box_label": label, "ports_out": [], "ways": {}, "attempt": attempt, "capabilities": CAP}, ensure_ascii=False), encoding="utf-8")
        (d / "ports.json").write_text(json.dumps({"notes": {}}), encoding="utf-8")
        if answer is not None: (d / "_form_answer.json").write_text(json.dumps(answer, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(rules), stage, str(d), *extra], capture_output=True, text=True, encoding="utf-8", cwd=d)
        p = d / ("_form_before.json" if stage == "before" else "_form_result.json")
        if not p.exists(): return {"error": "กติกาล้ม: " + r.stderr[-700:], "retry": False}, {}
        x = json.loads(p.read_text(encoding="utf-8")); out = {}
        for f in (x.get("result") or x).get("files") or []:
            n = f["name"].split("/", 1)[1]; out[n] = (d / f["from"]).read_bytes() if "from" in f else (f["text"] if "text" in f else json.dumps(f["json"], ensure_ascii=False, indent=1)).encode("utf-8")
        return x, out
    finally: shutil.rmtree(d, ignore_errors=True)


def rules_of(box, ed="ใหม่"): return next((H / ed / box).glob("*.rules.py"))


def step(box, c, files, ed="ใหม่", again=0):
    """ทำหนึ่งกล่องจนจบแบบเครื่องรับงาน (ไม่เกิน 3 ครั้ง) → {port, note, record, files, token, ครั้ง, ผิด}"""
    label, name, ports, port = BOX[box]; md = (H / ed / box / "AGENTS.md").read_text(encoding="utf-8"); sch = json.loads((H / ed / box / f"{name}.schema.json").read_text(encoding="utf-8"))
    b, _ = run(rules_of(box, ed), files, "before", port=port)
    if "prompt" not in b: return {"พัง": b.get("error"), "token": 0}
    said, tok, bad = b["prompt"], 0, []
    for k in (1, 2, 3):
        a = LU.ask(f"{box}-{c}", LU.build(label, ports, md, said), sch, again); tok += a.get("tokens") or 0
        if "ตอบ" not in a: bad.append(a.get("พัง")); continue
        x, out = run(rules_of(box, ed), files, "after", a["ตอบ"], k, port)
        if "error" not in x: return {"port": x["port"], "note": x.get("note"), "record": a["ตอบ"]["record"], "files": out, "token": tok, "ครั้ง": k, "ผิด": bad}
        bad.append(x["error"]); said = b["prompt"] + f"\nครั้งก่อนของงานนี้ คำตอบไม่ผ่านการตรวจ: {x['error'][:2000]}\nตอบใหม่ให้ครบตามที่บอก\n"
    return {"พัง": bad, "token": tok}


def story(c, ed="ใหม่", again=0):
    f = news(c); a = step("1.1", c, f, ed, again)
    if "พัง" in a: return {"ข่าว": c, "a": a, "token": a["token"]}
    b = step("1.2", c, a["files"], ed, again); return {"ข่าว": c, "a": a, "b": b, "token": a["token"] + b["token"]}


def many(codes, ed="ใหม่", again=0, n=16):
    with ThreadPoolExecutor(n) as ex: return list(ex.map(lambda c: story(c, ed, again), codes))


def show(x):
    c = x["ข่าว"]; print(f"\n■ {c[:4]} {HEAD[c][:130]}")
    if "พัง" in x["a"] or "พัง" in x.get("b", {}): print("   พัง", x["a"].get("พัง"), x.get("b", {}).get("พัง")); return
    r, s = x["a"]["record"], x["b"]["record"]; print(f"   {x['a']['note'][:200]} · {r['เกี่ยวข้องโดย']} · {r['ทางเงิน']} · {r['ตัววัดเงิน']}\n   Q: {s['คำถามหลัก']}\n   {x['b']['note'][:260]}" + (f"\n   ถามซ้ำ: {x['a']['ผิด']} {x['b']['ผิด']}" if x["a"]["ผิด"] or x["b"]["ผิด"] else ""))
