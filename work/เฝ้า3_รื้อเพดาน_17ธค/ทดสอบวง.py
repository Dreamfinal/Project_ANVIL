"""เดินวงต้นไม้ใหม่ด้วยข่าวจริง คำตอบ AI ปลอม (0 token) · python ทดสอบวง.py <โฟลเดอร์ชั่วคราว>
ข่าวที่เคยชนเบรก: ชิ้นที่เข้า 5.3ง ครั้งสุดท้าย → 5.3ง → 5.3ฉ → (5.3 ปลอม) → 5.3ค → วนจนจบ · ตรวจ: ไม่ส่งกิ่งเดิมซ้ำ ไม่ส่งลำต้นซ้ำ หยุดเองเมื่อคิวหมด Note ถูกจด"""
import json, re, shutil, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, g
T = Path(sys.argv[1]) / "วง"; PY = sys.executable; NOTE = ["# ข่าวกิ่งที่ทำแล้ว v2\n\nโปรแกรมเขียนเอง\n"]


def box(name, label, files, answer=None, bid="b_x"):
    d = T / "job"; shutil.rmtree(d, ignore_errors=True)
    for k, v in files.items(): p = d / "in/รับ" / k; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(v)
    (d / "notes").mkdir(); (d / "notes/n.md").write_text(NOTE[0], encoding="utf-8")
    (d / "ports.json").write_text(json.dumps({"notes": {"ข่าวกิ่งที่ทำแล้ว v2": {"file": "notes/n.md", "editable": True}}}, ensure_ascii=False), encoding="utf-8")
    ins = [p.relative_to(d).as_posix() for p in (d / "in").rglob("*") if p.is_file()]
    (d / "_form_job.json").write_text(json.dumps({"box_id": bid, "box_label": label, "inputs": ins, "attempt": 2, "capabilities": {"form_result_folders": True, "form_result_from": True}}, ensure_ascii=False), encoding="utf-8")
    R = H / f"กล่อง/{name}.rules.py"
    def go(s):
        r = subprocess.run([PY, str(R), s, str(d)], capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, (name, s, r.stderr[-1500:])
        return json.loads((d / ("_form_before.json" if s == "before" else "_form_result.json")).read_text(encoding="utf-8"))
    r = go("before"); said = r.get("prompt", "")
    assert "error" not in r, (name, r)
    if "result" in r: r = r["result"]
    else:
        (d / "_form_answer.json").write_text(json.dumps(answer(said), ensure_ascii=False), encoding="utf-8"); r = go("after"); assert "error" not in r, (name, r)
    NOTE[0] = (d / "notes/n.md").read_text(encoding="utf-8"); out = {}
    for f in r["files"]:
        n = f["name"].split("/", 1)[1]; out[n] = (d / f["from"]).read_bytes() if "from" in f else (json.dumps(f["json"], ensure_ascii=False, indent=2) if "json" in f else f["text"]).encode()
    return r["port"], out, said


J = lambda files, stem: json.loads(next(v for k, v in files.items() if k.startswith(stem)))  # noqa: E731
DIRS = 8


def grow_answer(said, kids):
    body = json.loads(said[said.index("{"):said.rindex("}") + 1]); rows = []
    for b in body["กิ่งที่รอด"]:
        f = next((x["รหัส"] for x in body["หลักฐานใหม่"] if x["รหัส"].startswith(b["กิ่ง"] + "-")), b["กิ่ง"] + "-1")
        for i in range(kids): rows.append({"กิ่ง": b["กิ่ง"], "ทิศ": "ฐานเดิมและอดีต", "หลักฐาน": f, "คำถาม": f"คำถามปลอมของ {b['กิ่ง']} เลข {i} {'กขคงจฉชซ'[i] * 12}", "ผู้อ่านได้อะไร": "เข้าใจ", "ใกล้ข่าว": "ตรง", "เอกสารที่มีคำตอบ": "รายงาน", "โอกาสเจอ": "สูง", "ช่องที่ต้องได้": "ตัวเลข", "คำค้น": "q", "คำค้นสำรอง": "q2", "เหตุที่ไม่แตก": ""})
    return {"port": "ยังโต", "record": {"ตัดกิ่ง": [], "อ่านเพิ่ม": [], "แถว": rows}}


def pick_answer(said, keep):
    qs = re.findall(r"^- (Q\d+) ", said, re.M)
    return {"port": "ยังโต", "record": {"แถว": [{"รหัส": q, "ทำข่าวแล้วใน": "ไม่มี", "ตอบแล้วใน": "ไม่มี", "ซ้ำกับ": "ไม่มี", "เรื่องของข่าวนี้ไหม": "ใช่" if i < keep else "ไม่", "ผู้อ่านได้อะไร": "เข้าใจเหตุการณ์ของข่าวดีขึ้น", "มีคำตอบเผยแพร่แล้วไหม": "น่าจะมี"} for i, q in enumerate(qs)]}}


QUOTE = [1]


def fake_dig(files, good):
    """แทน 5.3 + 5.3ข: กิ่งแรกของงานได้ 1 ข้อ ที่เหลือไม่พบ (good=False = ไม่พบทุกกิ่ง)"""
    code = J(files, "_กิ่งที่เลือก-")["ข่าว"]; pick = J(files, "_กิ่งที่เลือก-")["กิ่ง"]; facts, rows = [], []
    for i, b in enumerate(pick):
        ok = good and i == 0
        if ok: facts.append({"รหัส": f"{b['รหัส']}-1", "กิ่ง": b["รหัส"], "หัวข้อ": "x", "ข้อความ": f"ข้อเท็จจริงปลอมของ {b['รหัส']}", "แหล่ง": "S1", "คำยก": f"fake quote {b['รหัส']} long enough " * QUOTE[0], "ตรวจคำยก": "ตรง", "ชนิด": "ข้อเท็จจริง"})
        rows.append({"รหัส": b["รหัส"], "คำถาม": b["คำถาม"], "ผล": "ได้คำตอบ" if ok else "ไม่พบ", "คำตอบสั้น": f"คำตอบปลอม {b['รหัส']}" if ok else "", "ช่องว่าง": "", "คำค้นที่ใช้": ["q"], "ความต้องการแฝง": "", "ข้อเท็จจริง": []})
    return {**files, f"_ข้อเท็จจริงกิ่ง-{code}.json": json.dumps({"ข่าว": code, "หมวด": "", "แหล่ง": {"S1": {"url": "https://x.test", "ผู้ออกเอกสาร": "x", "ชื่อเอกสาร": "x", "ไฟล์ต้นฉบับ": []}}, "ข้อเท็จจริง": facts, "กิ่ง": rows, "ดึงไม่ได้": []}, ensure_ascii=False).encode(), f"ผลกิ่ง-{code}.md": b"x"}


def cut_answer(said):
    gs = re.findall(r"^### กิ่ง (G\d+)", said, re.M); s = json.loads((H / "กล่อง/../เดิม/ตัด.schema.json").read_text(encoding="utf-8"))["properties"]["record"]["properties"]["แถว"]["items"]["properties"]
    return {"port": "ตัดแล้ว", "record": {"แถว": [{**{k: (v.get("enum") or ["x"])[0] for k, v in s.items()}, "กิ่ง": x, "เรื่องของใคร": "ผู้อ่านของข่าวนี้", "เกี่ยวกับเหตุการณ์ของข่าวนี้": "ใช่", "ขาดแบบไหน": next(e for e in s["ขาดแบบไหน"]["enum"] if e != "ไม่ขาดอะไร")} for x in gs]}}


raw = lambda p: {i["name"]: g.open_download_stream_by_name(i["sha256"]).read() for i in p["items"] if not re.fullmatch(r"_data.*", i["name"])}  # noqa: E731


def last_input(code):
    j = max((j for j in DB[3].jobs.find({"box": "b_v2w3_53grow", "status": "DONE"}) if (DB[3].packets.find_one({"_id": sum(j["inputs"].values(), [])[0]}) or {}).get("data", {}).get("folder") == code), key=lambda j: j["created_at"])
    return raw(DB[3].packets.find_one({"_id": sum(j["inputs"].values(), [])[0]}))


def walk(code, premark, kids, keep, digs, limit=60):
    files = last_input(code); bk = J(files, "_ต้นไม้-"); before = [x["รหัส"] for x in bk["แถว"]]
    if premark: bk["ส่งแล้ว"], bk["ชุด"] = before, 1; files[f"_ต้นไม้-{code}.เดิม"] = json.dumps(bk, ensure_ascii=False).encode()
    ships, n = [], 0; port, files, _ = box("แตก", "5.3ง แตกกิ่งในกิ่ง", files, lambda s: grow_answer(s, kids)); assert port == "ยังโต"
    while True:
        port, files, said = box("คัด", "5.3ฉ คัดคำถาม", files, lambda s: pick_answer(s, keep))
        if port == "จบแล้ว": break
        if port == "สุดกิ่ง":
            ships.append(files); continue  # ท่อที่สองวนกลับเข้ากล่องเดิม
        n += 1; assert n <= limit, "ไม่หยุด"; assert len(J(files, "_กิ่งที่เลือก-")["กิ่ง"]) <= 2
        port, files, _ = box("ตัด", "5.3ค ตัดกิ่งอ่อน", fake_dig(files, n <= digs), cut_answer); assert port == "ตัดแล้ว"
        port, files, _ = box("แตก", "5.3ง แตกกิ่งในกิ่ง", files, lambda s: grow_answer(s, kids))
    sent = [[x["รหัส"] for x in J(f, "_ข้อเท็จจริงกิ่ง-")["กิ่ง"]] for f in ships]; flat = sum(sent, [])
    assert len(flat) == len(set(flat)), "ส่งกิ่งซ้ำ"
    if premark: assert not set(flat) & set(before), "ส่งกิ่งเดิมซ้ำ"; assert all(J(f, "_กิ่งที่เลือก-")["ทางวัดราคา"] == "ข้าม" for f in ships)
    print(code, "กู้" if premark else "ใหม่", "· เจาะ", n, "รอบ · ส่ง", len(ships), "ชุด", sent, "· ชุดที่", [J(f, "_ต้นไม้-")["ชุด"] for f in ships], "· Note", NOTE[0].count(f"[{code}"))
    return ships


if __name__ == "__main__":
    for code in ("bfebe724a3", "97d72129b4", "45952b380d"):
        walk(code, True, 2, 99, 6); walk(code, False, 1, 1, 3)
    walk("bfebe724a3", True, 0, 0, 0)   # ไม่เหลือคำถามเลย = จบทันที ไม่ส่งอะไร
    QUOTE[0] = 450  # ข้อละราว 12 KB: ไฟล์เต็มทุก 3–4 กิ่ง ต้องส่งเป็นหลายชุดแล้วโตต่อ
    for pre in (True, False):
        ships = walk("a355ce3a0c", pre, 2, 99, 9); assert len(ships) >= 2
    # แตกข่าวของเฝ้า 4: ชุดแรกมีลำต้น ชุดหลังมีแต่กิ่งใหม่
    for i, f in enumerate(ships, 1):
        d = T / "split"; shutil.rmtree(d, ignore_errors=True)
        for k, v in f.items(): q = d / "in/รับ" / k; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(v)
        (d / "in/รับ/_data-1.json").write_text('{"folder": "a355ce3a0c"}', encoding="utf-8"); (d / "out/ข่าว").mkdir(parents=True)
        (d / "ports.json").write_text(json.dumps({"inputs": {"รับ": "in/รับ"}, "outputs": {"ข่าว": "out/ข่าว"}}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([PY, str(H / "กล่อง/แตกข่าว.py")], cwd=d, capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr
        made = sorted(x.name for x in (d / "out/ข่าว").iterdir()); print("  แตกข่าวชุดที่", i, made); assert ("a355ce3a0c" in made) == (i == 1) and len(made) >= 2
    print("ผ่านทั้งหมด")
