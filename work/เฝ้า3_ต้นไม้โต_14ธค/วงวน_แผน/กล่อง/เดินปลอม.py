"""0 token · เดินวงทั้งเส้นด้วยโค้ดจริงของทุกกล่อง (5.3 ดึงหน้าเว็บจริง) คำตอบ AI เป็นของปลอม
เส้น: 5.3 → 5.3ข → ตัดกิ่งอ่อน → แตกกิ่งในกิ่ง → (ยังโต วนกลับ 5.3 | สุดกิ่ง → 5.6 → 6.1 → 6.2) · งานล้ม → ปิดต้นไม้"""
import json, re, shutil, subprocess, sys, types  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
L4, DEV = H.parents[1] / "แล็บ4_กล่องซ่อม", H.parent / "ของDev"
W = H / "งานปลอม"
RULE = {"53": L4 / "ใหม่/53.rules.py", "53ข": L4 / "ใหม่/53ข.rules.py", "61": L4 / "กล่องQC/ใหม่/61.rules.py", "62": L4 / "กล่องQC/ใหม่/62.rules.py", **{k: H / f"ใหม่/{k}.rules.py" for k in ("ตัด", "แตก", "ปิด")}}
assert "งานดิบ" not in RULE["53"].read_text(encoding="utf-8")
CAPS = {k: True for k in ("form_input_images", "form_web_search", "form_result_folders", "form_result_from", "form_web_pages", "form_ways", "form_before_result")}


def box(k, files, name, fake, web=None, attempt=1):
    """หนึ่งงานของกล่อง k · fake(prompt, files) = คำตอบของ AI · คืน (port, files, ถาม AI ไหม, error)"""
    job = W / name
    shutil.rmtree(job, ignore_errors=True)
    for n, t in files.items():
        (job / "in/รับ" / n).parent.mkdir(parents=True, exist_ok=True)
        (job / "in/รับ" / n).write_bytes(t)
    (job / "_form_job.json").write_text(json.dumps({"ports_out": [], "ways": {}, "attempt": attempt, "capabilities": CAPS,
        "inputs": sorted(p.relative_to(job).as_posix() for p in (job / "in").rglob("*") if p.is_file())}, ensure_ascii=False), encoding="utf-8")

    def go(stage):
        r = subprocess.run([sys.executable, "-X", "utf8", str(RULE[k]), stage, str(job)], cwd=job, capture_output=True, timeout=300)
        assert not r.returncode, f"{name} {stage}: {r.stderr.decode('utf-8', 'replace')[-1800:]}"
        print("     ", k, stage, "·", r.stdout.decode("utf-8", "replace").strip().replace("\n", " | ")[:330])
        return json.loads((job / ("_form_before.json" if stage == "before" else "_form_result.json")).read_text(encoding="utf-8"))
    b = go("before")
    if "error" in b:
        return "พัง", files, False, b["error"]
    res = b.get("result")
    if not res:
        (job / "_form_answer.json").write_text(json.dumps(fake(b["prompt"], files), ensure_ascii=False), encoding="utf-8")
        if web:
            (job / "_form_web.json").write_bytes(web)
        res = go("after")
        if "error" in res:
            return "พัง", files, True, res["error"]
    out = {}
    for x in res["files"]:
        n = x["name"].split("/", 1)[1]
        assert n not in out, f"ชื่อซ้ำ {n}"
        out[n] = x["text"].encode() if "text" in x else json.dumps(x["json"], ensure_ascii=False).encode() if "json" in x else (job / x["from"]).read_bytes()
    return res["port"], out, "result" not in b, ""


J = lambda files, head: json.loads(next(t for n, t in files.items() if n.startswith(head)))  # noqa: E731
P = lambda a, r: {"ท่อน": a, "บรรทัด": [], "คำในหน้า": "", "ผล": r, "เหตุผล": "ปลอม"}  # noqa: E731


def fake61(prompt, files):
    facts = {f["รหัส"]: f for h in ("_ข้อเท็จจริงลำต้น", "_ข้อเท็จจริงกิ่ง") for f in J(files, h)["ข้อเท็จจริง"]}
    return {"port": "ตรวจแล้ว", "record": {"ข้อ": [{"รหัส": k, "ส่วน": [P(facts[k]["ข้อความ"], "หน้าบอก")]} for k in re.findall(r"^- รหัส (\S+) · หน้า", prompt, re.M)]}}


def run56(files, name):
    job = W / name
    shutil.rmtree(job, ignore_errors=True)
    for n, t in files.items():
        (job / "in" / n).parent.mkdir(parents=True, exist_ok=True)
        (job / "in" / n).write_bytes(t)
    for s in ("ชิ้นงาน_โปรแกรม", "รวมผลกิ่ง"):
        shutil.copy(DEV / f"b_v2w3_56.{s}.py", job / f"{s}.py")
    (job / "ports.json").write_text(json.dumps({"inputs": {"รับ": str(job / "in")}, "outputs": {"รวมผลกิ่ง": str(job / "out")}}, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run([sys.executable, "-X", "utf8", "รวมผลกิ่ง.py"], cwd=job, capture_output=True)
    print("      5.6 ·", (r.stdout + r.stderr).decode("utf-8", "replace").strip()[-400:].replace("\n", " | "))
    assert not r.returncode
    root = next((job / "out").iterdir())
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def grow_rows(files, plan, bad=()):
    """plan = [ป้าย] · เติมกิ่งเดิม = ตอบช่องที่ขาดของกิ่งที่ยังไม่ครบ · กิ่งใหม่ = แถว · คำถามสุ่มไม่ซ้ำ"""
    import uuid
    ask = lambda: f"{uuid.uuid4().hex} {uuid.uuid4().hex}"  # noqa: E731
    book = J(files, "_ต้นไม้-")
    base = [f for f in book["ข้อเท็จจริง"] if f.get("รอบ") == book["รอบ"] and f["ตรวจคำยก"] == "ตรง"]
    none = {k: "" for k in ("คำถาม", "ผู้อ่านได้อะไร", "เอกสารที่มีคำตอบ", "คำค้น", "คำค้นสำรอง", "ช่องที่ต้องได้")}
    rows = [{"กิ่ง": k, "ทิศ": "ฐานเดิมและอดีต", "หลักฐาน": "", **none, "ใกล้ข่าว": "อ้อม", "โอกาสเจอ": "ต่ำ", "เหตุที่ไม่แตก": "ปลอม"} for k in dict.fromkeys(f["กิ่ง"] for f in base)]
    for i, _ in enumerate(plan):
        f = base[i % len(base)]
        rows.append({"กิ่ง": f["กิ่ง"], "ทิศ": "ฐานเดิมและอดีต", "หลักฐาน": f["รหัส"], **none, "คำถาม": ask(), "ผู้อ่านได้อะไร": "ปลอม", "เอกสารที่มีคำตอบ": "ประกาศของหน่วยงาน", "ใกล้ข่าว": "ตรง", "โอกาสเจอ": "สูง", "คำค้น": "ปลอม", "เหตุที่ไม่แตก": ""})
    return {"port": "ยังโต", "record": {"ตัดกิ่ง": [{"กิ่ง": k, "ซ้ำกับ": "ไม่ซ้ำ", "เรื่องของใคร": "ผู้อ่านของข่าวนี้", "เกี่ยวกับเหตุการณ์ของข่าวนี้": "ใช่", "ถ้าตัดทิ้ง": "ปลอม", "ขาดแบบไหน": "ไม่ขาดอะไร" if i in bad else "ขาดคำตอบหลัก"}
                                                  for i, k in enumerate(dict.fromkeys(f["กิ่ง"] for f in base))], "อ่านเพิ่ม": [], "แถว": rows}}


def cut_rows(prompt, bad):
    gs = list(dict.fromkeys(re.findall(r"^### กิ่ง (G\d+)", prompt, re.M)))
    return {"port": "ตัดแล้ว", "record": {"แถว": [{"กิ่ง": g, "ซ้ำกับ": "ไม่ซ้ำ", "เรื่องของใคร": "ผู้อ่านของข่าวนี้", "เกี่ยวกับเหตุการณ์ของข่าวนี้": "ใช่", "ถ้าตัดทิ้ง": "ปลอม",
                                              "ขาดแบบไหน": "ไม่ขาดอะไร" if i in bad else "ขาดคำตอบหลัก"} for i, g in enumerate(gs)]}}


def walk(nid, name, grow, cuts, die=None):
    """grow[r] = ป้ายที่แตกหลังรอบ r · cuts[r] = ลำดับกิ่งที่ตัดรอบ r · die = (รอบ, กล่อง) ที่ล้ม"""
    raw = L4 / f"งานดิบ/{nid}-1"
    files = {p.relative_to(raw / "in/รับ").as_posix(): p.read_bytes() for p in (raw / "in/รับ").rglob("*") if p.is_file()}
    ans, web = json.loads((raw / "_form_answer.json").read_text(encoding="utf-8")), (raw / "_form_web.json").read_bytes()
    first53 = None
    print(f"\n=== {name} · {nid}")

    def fake53(prompt, fs):
        want = [b["รหัส"] for b in J(fs, "_กิ่งที่เลือก-")["กิ่ง"] if b["ทาง"] == "ค้นเอกสาร"]
        a = json.loads(json.dumps(ans))
        olds = [b["รหัส"] for b in a["record"]["กิ่ง"]]
        a["record"]["กิ่ง"] = [{**json.loads(json.dumps(a["record"]["กิ่ง"][i % len(olds)])), "รหัส": k} for i, k in enumerate(want)]
        pages = a["record"]["ต้นฉบับ"]
        a["record"]["ต้นฉบับ"] = pages
        return a
    r = 0
    while True:
        r += 1
        assert r < 8, "วนไม่จบ"
        port = "ยังโต"
        for k, fk in (("53", fake53), ("53ข", lambda p, f: {"port": "ผลกิ่ง", "record": {"แถว": []}}), ("ตัด", None), ("แตก", lambda p, f: grow_rows(f, grow.get(r, []), cuts.get(r, ())))):
            if die == (r, k):
                port, err = "พัง", "ทดสอบให้ล้ม"
            else:
                port, files, _, err = box(k, files, f"{name}-{r}-{k}", fk, web if k == "53" else None)
            if k == "53ข" and r == 1:
                first53 = files
            if port == "พัง":
                print("      ✗ ล้มที่", k, "รอบ", r, err[:300])
                port, files, _, err = box("ปิด", files, f"{name}-{r}-ปิด", None)
                break
        if port != "ยังโต":
            break
    print("   ออกทาง", port)
    return port, files, first53


def finish(files, name, nid):
    out = run56(files, f"{name}-56")
    port, out, _, err = box("61", out, f"{name}-61", fake61)
    assert port == "ตรวจแล้ว", err
    sys.path.insert(0, str(L4 / "กล่องQC"))
    return out


def check(files, first=None):
    """กันของหายและชนกัน: รหัสไม่ซ้ำ · แหล่งและไฟล์หน้ามีจริง · คำยกอยู่ในหน้าที่ชี้ · กิ่งกับใบเลือกตรงกัน"""
    doc, pick, book = J(files, "_ข้อเท็จจริงกิ่ง-"), J(files, "_กิ่งที่เลือก-"), J(files, "_ต้นไม้-")
    flat = lambda s: re.sub(r"[\s|*]+", "", s)  # noqa: E731
    ids = [f["รหัส"] for f in doc["ข้อเท็จจริง"]]
    assert len(ids) == len(set(ids)), "รหัสซ้ำ"
    for f in doc["ข้อเท็จจริง"]:
        pages = doc["แหล่ง"][f["แหล่ง"]]["ไฟล์ต้นฉบับ"]
        assert all(p in files for p in pages), ("ไฟล์หน้าหาย", f["รหัส"], pages)
        if f["ตรวจคำยก"] == "ตรง" and "…" not in f["คำยก"] and "..." not in f["คำยก"]:
            if not any(flat(f["คำยก"]) in flat(files[p].decode("utf-8-sig", "replace")) for p in pages):
                print("      ? คำยกไม่ตรงหน้าแบบตรงตัว", f["รหัส"], f["คำยก"][:80])
    dig = {b["รหัส"] for b in pick["กิ่ง"] if b["ทาง"] == "ค้นเอกสาร"}
    assert dig == {x["รหัส"] for x in doc["กิ่ง"]}, (dig, [x["รหัส"] for x in doc["กิ่ง"]])
    size = {n.split("-")[0]: len(t) for n, t in files.items() if n.startswith(("_ข้อเท็จจริงกิ่ง", "_ต้นไม้"))}
    if first:
        a, b = J(first, "_ข้อเท็จจริงกิ่ง-"), doc
        strip = lambda d: {f["รหัส"]: {k: v for k, v in f.items() if k != "แหล่ง"} for f in d["ข้อเท็จจริง"]}  # noqa: E731
        assert strip(a) == strip(b), "ข้อเท็จจริงรอบแรกเปลี่ยน"
        assert [{k: x[k] for k in x if k != "ข้อเท็จจริง"} for x in a["กิ่ง"]] == [{k: x[k] for k in x if k != "ข้อเท็จจริง"} for x in b["กิ่ง"]], "แถวกิ่งรอบแรกเปลี่ยน"
        print("      ช่องบนสุดที่ต่าง:", set(a) ^ set(b))
    print("   ✓", {x["รหัส"]: len(x["ข้อเท็จจริง"]) for x in doc["กิ่ง"]}, "· ไบต์", size)
    print("      " + "\n      ".join(book["บันทึก"]))


if __name__ == "__main__":
    A, B = "471a880b57", "fd3bc9c100"
    C, Q = "เติมกิ่งเดิม", "กิ่งใหม่"
    for nid, name, grow, cuts, die, same in (
        (A, "หยุดทันที", {}, {}, None, True),
        (A, "หนึ่งรอบ", {1: [C, Q]}, {}, None, False),
        (B, "โตจนเบรก", {1: [Q, Q, C], 2: [Q, C], 3: [Q, Q], 4: [Q]}, {2: [0]}, None, False),
        (B, "ตัดหมด", {}, {1: [0, 1]}, None, False),
        (A, "ล้มรอบแรก", {}, {}, (1, "53"), False),
        (A, "ล้มซ่อมรอบแรก", {}, {}, (1, "53ข"), False),
        (A, "ล้มรอบสอง", {1: [Q, Q]}, {}, (2, "53"), False),
        (A, "ล้มตัดรอบสอง", {1: [Q, Q]}, {}, (2, "ตัด"), False),
        (A, "ล้มแตกรอบสอง", {1: [Q, Q]}, {}, (2, "แตก"), False),
        (A, "ล้มแตกรอบแรก", {}, {}, (1, "แตก"), False),
    ):
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        port, files, first = walk(nid, name, grow, cuts, die)
        if port == "พักงาน":
            continue
        if any(n.startswith("_ต้นไม้-") for n in files):
            check(files, first if same and not any("[สำรอง]" in x for x in J(files, "_ต้นไม้-")["บันทึก"]) else None)
        out = finish(files, name, nid)
        print("      ส่งต่อได้ถึงหลัง 6.1 ·", len(out), "ไฟล์")
