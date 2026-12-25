"""คุณTop ถาม (6 ธ.ค. 2569): ถ้าใช้ Terra แทน Luna คำตอบ "สถานะ" ในข่าวที่มีทั้งตัวเลขเกิดแล้วกับตัวเลขคาด จะนิ่งขึ้นไหม

ข่าว 5 ข่าวที่มีทั้งสองแบบ (ชุด 2/3 ของแล็บเฝ้า 1) · ถามซ้ำรุ่นละ 3 รอบ ด้วยคำถามเดิมทุกตัวอักษร
- กล่อง 4.1ข News Value: ใบข่าว + Note ลำดับเทรนด์ตัวเดียวกับตอนแล็บเฝ้า 1 → ดูบัตรกับ "สถานะ" ของแต่ละการขยับ
- กล่อง 2.0ข ด่านขนาด: ขาเข้าล็อกไว้ (คำตอบ 4.1ข และ 2.0ก ที่เก็บไว้จากแล็บขั้น 2) → ดูว่าผ่าน/จอด และ "สถานะ" ทีละกลุ่ม
  (ข่าวคงกรอบเงินเฟ้อ 2.0ก จอดไปแล้ว จึงทดสอบแค่ 4.1ข)
Luna = gpt-6-luna high · Terra = gpt-6.1-terra high · ตอบผิดให้ตอบใหม่ ≤ 3 ครั้ง เหมือนกล่อง
ออก: แล็บ/ผล_Terra/<รุ่น>-<รอบ>/<รหัส>/ · ผล_Terra/ทั้งหมด.json
รัน: cd work/เฝ้า2_ด่านขนาด_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองTerra.py [แยกสถานะ]
  แยกสถานะ = กล่องรุ่นที่แยกคำถามสถานะเป็น 2 ข้อ (เกิดแล้ว · ตัดสินใจทำแล้ว) กับ Luna อย่างเดียว → ผล_แยกสถานะ/
  (ขาเข้าที่ล็อกไว้ของด่านขนาด ใช้กติกา 4.1ข รุ่นก่อนแยก เพราะคำตอบเก่าตอบช่อง สถานะ แบบเดิม)
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent
SPLIT = "แยกสถานะ" in sys.argv[1:]  # อ่านก่อน import (ลองเฝ้า2 เขียนทับ argv)
sys.path.insert(0, str(H))
import ลองเฝ้า2 as w2  # noqa: E402  (ตั้ง argv ให้ลองด่าน และโหลดกล่อง 2.0ก/2.0ข ตัวใหม่)
from ลอง import LUNA, TERRA, ask  # noqa: E402

nvlab, Job, piece, BOX = w2.nvlab, w2.Job, w2.piece, w2.BOX
OUT = H / ("ผล_แยกสถานะ" if SPLIT else "ผล_Terra")
OLD_RULES = nvlab.BOX.parent / "รุ่น2.1_ก่อนแยกสถานะ" / "ด่านประตู.rules.py"
NEWS = {"fd3bc9c100": "ชุด3", "6a51464666": "ชุด3", "ffa8bbce3e": "ชุด3", "7596b36dd5": "ชุด2", "b1be206363": "ชุด3"}
MODELS = {"Luna": LUNA} if SPLIT else {"Luna": LUNA, "Terra": TERRA}
KEEP = ("สถานะ", "เกิดแล้ว", "ตัดสินใจทำแล้ว")
REPS = 3


def form(rules, ports, files, notes, manual, schema, d: Path, model: str, tag: str):
    j = Job(rules, ports, files, notes)
    before = j.run("before")
    assert "error" not in before, before
    news = (j.dir / before["attach"][0]).read_text(encoding="utf-8")
    base = manual + "\n\n" + before["prompt"] + "\n\n----- ไฟล์ข่าว -----\n" + news + "\n----- จบไฟล์ -----\n"
    prompt, tries = base, []
    for n in range(1, 4):
        ans, tok, sec = ask(d, f"{tag}-{n}", prompt, schema, model)
        res = j.run("after", ans)
        tries.append({"tokens": tok, "sec": sec, "error": res.get("error")})
        if "error" not in res:
            break
        prompt = base + f"\n\nคำตอบรอบก่อนผิด: {res['error']}\nตอบใหม่ทั้งแบบฟอร์มให้ถูก\n"
    return j, res, ans, tries


def locked_inputs(fid: str):
    """ขาเข้าที่ล็อกไว้: ชิ้นงานหลัง 4.1ข (คำตอบเก่า) และหลัง 2.0ก (คำตอบเก่า) · ไม่เรียก AI"""
    s = NEWS[fid]
    text = (nvlab.H / s / "ข่าว" / fid / "ข่าวต้นทาง.md").read_text(encoding="utf-8")
    trend = (nvlab.H / s / "ผล" / "_ลำดับเทรนด์ตอนรัน.md").read_text(encoding="utf-8")
    files, _ = nvlab.piece(text)
    return text, trend, files


def run_nv(fid: str, who: str, rep: int) -> dict:
    _, trend, files = locked_inputs(fid)
    d = OUT / f"{who}-{rep}" / fid
    j, res, ans, tries = form(nvlab.RULES, nvlab.PORTS, files, {"ลำดับเทรนด์": (trend, False)}, nvlab.MANUAL, nvlab.SCHEMA,
                              d, MODELS[who], "ด่าน")
    j.close()
    moves = [{k: m.get(k) for k in ("ตัวขับ", "ชนิด", *KEEP, "ใหม่", "ตรงหัวข่าว", "ถึงใคร", "เปอร์เซ็นต์") if k in m} | {"ยกคำ": m["ยกคำ"][:90]}
             for m in ans["record"]["การขยับ"]]
    return {"box": "4.1ข", "fid": fid, "who": who, "rep": rep, "ผล": res.get("port", "พักงาน"), "ขยับ": moves,
            "tokens": sum(t["tokens"] or 0 for t in tries), "ตอบใหม่": len(tries) - 1}


def run_gate(fid: str, who: str, rep: int) -> dict:
    _, trend, files = locked_inputs(fid)
    s = NEWS[fid]
    nv_dir = nvlab.H / s / "ผล" / fid
    j41 = Job(OLD_RULES if SPLIT else nvlab.RULES, nvlab.PORTS, files, {"ลำดับเทรนด์": (trend, False)})
    j41.run("before")
    k = max(int(p.stem.split("-")[1].split(".")[0]) for p in nv_dir.glob("ด่าน-*.answer.json"))
    r41 = j41.run("after", json.loads((nv_dir / f"ด่าน-{k}.answer.json").read_text(encoding="utf-8-sig")))
    p41 = piece(j41, r41)
    _, rules_a, _, _, ports_a = BOX["a"]
    ja = Job(rules_a, ports_a, p41, {"ทะเบียนผู้อ่าน": (w2.REG, False)})
    ja.run("before")
    old = w2.OUT / fid
    ka = max(int(p.stem.split("-")[1].split(".")[0]) for p in old.glob("a-*.answer.json"))
    ra = ja.run("after", json.loads((old / f"a-{ka}.answer.json").read_text(encoding="utf-8-sig")))
    assert ra.get("port") == "กลุ่มผู้อ่าน", (fid, ra)
    pa = piece(ja, ra)
    groups = {g["รหัส"]: g["กลุ่มคน"] for g in json.loads(next(v for n, v in pa.items() if n.startswith("_กลุ่มผู้อ่าน-")))["กลุ่ม"]}
    _, rules_b, schema_b, manual_b, ports_b = BOX["b"]
    d = OUT / f"{who}-{rep}" / fid
    jb, rb, ans, tries = form(rules_b, ports_b, pa, {}, manual_b, schema_b, d, MODELS[who], "ขนาด")
    passed = []
    if rb.get("port") == "ผ่าน":
        pb = piece(jb, rb)
        rd = json.loads(next(v for n, v in pb.items() if n.startswith("_ผู้อ่าน-")))
        passed = [g["รหัส"] for g in rd["ทางเงิน"]]
    for x in (j41, ja, jb):
        x.close()
    rows = [{k: g.get(k) for k in ("รหัส", "ชนิด", *KEEP, "ใหม่", "ช่วงเวลา", "เปอร์เซ็นต์") if k in g} | {"กลุ่มคน": groups.get(g["รหัส"], "?"), "ยกคำ": g["ยกคำ"][:90]}
            for g in ans["record"]["กลุ่ม"]]
    return {"box": "2.0ข", "fid": fid, "who": who, "rep": rep, "ผล": rb.get("port", "พักงาน"), "ผ่าน": passed, "กลุ่ม": rows,
            "tokens": sum(t["tokens"] or 0 for t in tries), "ตอบใหม่": len(tries) - 1}


def job(t):
    kind, fid, who, rep = t
    try:
        r = (run_nv if kind == "nv" else run_gate)(fid, who, rep)
    except Exception as e:  # noqa: BLE001  แล็บ: จดไว้แล้วไปต่อ
        r = {"box": kind, "fid": fid, "who": who, "rep": rep, "ผล": f"ล้ม: {e!r}"[:300]}
    print("เสร็จ", r["box"], fid, who, rep, r["ผล"], r.get("ผ่าน", ""), flush=True)
    return r


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    todo = [("nv", f, w, n) for f in NEWS for w in MODELS for n in range(1, REPS + 1)]
    todo += [("gate", f, w, n) for f in NEWS if f != "ffa8bbce3e" for w in MODELS for n in range(1, REPS + 1)]
    with ThreadPoolExecutor(10) as ex:
        rows = list(ex.map(job, todo))
    (OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for who in MODELS:
        print(who, "token", sum(r.get("tokens", 0) for r in rows if r["who"] == who))
