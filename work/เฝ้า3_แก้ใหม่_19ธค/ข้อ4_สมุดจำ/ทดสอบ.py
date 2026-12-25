"""ส่งต้นไม้จริง 24 ต้นไปเขียนต่อกัน โดยเริ่มจากสมุดจริงของ v2 ที่เต็ม 200,000 ตัวอักษร (0 token) · ตัวเดิม / ตัวใหม่แผ่นเดียว / ตัวใหม่สามแผ่น
ANVIL ตัด Note ที่เกิน 200,000 ตัวอักษรเหมือน server/anvil/notes.py · งานที่ส่งออกต้องเหมือนเดิมทุกไฟล์ (ยกเว้นเมื่อมีคำเตือนสมุดเต็ม)"""
import json, re, shutil, subprocess, sys, tempfile, zipfile, datetime
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pymongo
H = Path(__file__).resolve().parent; Z = zipfile.ZipFile(H.parent / "ชิ้นก่อนเข้า4.8_v2.zip"); USE = json.loads(Z.read("ชิ้น.json")); CODES = sorted({k.split("/")[0] for k in USE})[:24]
FILES = {c: {n: Z.read("b/" + s) for n, s in USE[c + "/ท้าย"].items()} for c in CODES}
FULL = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")["anvil_f_e9daadbf"].notes.find_one({"name": "ข่าวกิ่งที่ทำแล้ว v2"})["text"]
N = "ข่าวกิ่งที่ทำแล้ว v2"; LINE = re.compile(r"^- \d{4}-\d\d-\d\d \d\d:\d\d \[([^\]]+)\]", re.M)


def ship(rules, c, notes):
    d = Path(tempfile.mkdtemp(prefix="anvil-n4-"))
    try:
        for n, b in FILES[c].items(): p = d / "in/รับ" / c / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b)
        p = d / "in/รับ" / c / f"_ต้นไม้-{c}.เดิม"; bk = json.loads(p.read_text(encoding="utf-8")); bk["คิว"] = []; p.write_text(json.dumps(bk, ensure_ascii=False), encoding="utf-8")
        have = {}
        for i, (k, t) in enumerate(notes.items()): (d / f"n{i}.md").write_text(t, encoding="utf-8"); have[k] = {"file": f"n{i}.md", "editable": True}
        (d / "ports.json").write_text(json.dumps({"notes": have}, ensure_ascii=False), encoding="utf-8")
        ins = [x.relative_to(d).as_posix() for x in (d / "in").rglob("*") if x.is_file()]
        (d / "_form_job.json").write_text(json.dumps({"inputs": ins, "box_id": "b", "box_label": "4.8 คัดคำถาม", "attempt": 1, "capabilities": {"form_result_folders": True, "form_result_from": True, "form_before_result": True}}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(rules), "before", str(d)], capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-900:]
        x = json.loads((d / "_form_before.json").read_text(encoding="utf-8")); assert "result" in x, x
        out = {f["name"]: (d / f["from"]).read_bytes() if "from" in f else json.dumps(f.get("json", f.get("text")), ensure_ascii=False).encode() for f in x["result"]["files"]}
        for i, k in enumerate(notes): notes[k] = (d / f"n{i}.md").read_text(encoding="utf-8")[:200_000]
        return x["result"]["port"], out, r.stdout
    finally: shutil.rmtree(d, ignore_errors=True)


def run(name, rules, sheets):
    notes = {N if i == 0 else f"{N} · {i + 1}": FULL if i == 0 else f"# แผ่น {i + 1}\n" for i in range(sheets)}; made = {}; want = set(); warn = 0
    for c in CODES:
        port, out, said = ship(rules, c, notes); made[c] = (port, out); warn += "สมุดข่าวที่ทำแล้วเต็ม" in said
        sent = json.loads(json.loads(out[f"{c}/_ต้นไม้-{c}.เดิม"])) if port == "สุดกิ่ง" else None
        if sent: want |= {f"{c}-{k}" for k in re.findall(r"B\d+", next(x for x in reversed(sent["บันทึก"]) if "ส่งชุดที่" in x).split("ไปเขียน:")[1].split("·")[0])}
    keep = {k for t in notes.values() for k in LINE.findall(t)}
    print(f"{name}: ส่ง {sum(p == 'สุดกิ่ง' for p, _ in made.values())}/{len(CODES)} ต้น · กิ่งที่ต้องจำ {len(want)} จำได้ {len(want & keep)} · เรื่องเก่าที่ยังอยู่ {len(set(LINE.findall(FULL)) & keep)}/{len(set(LINE.findall(FULL)))} · ยาว {[len(t) for t in notes.values()]} · เตือน {warn}")
    print("   ", [x for t in notes.values() for x in t.splitlines() if x.startswith("สถานะความจำ")])
    assert name == "ตัวเดิม" or all(len(t) <= 180_000 for t in notes.values())
    return made, want, keep, warn


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as ex: a, b, c = ex.map(lambda x: run(*x), [("ตัวเดิม", H / "เดิม/คัดคำถาม.rules.py", 1), ("ตัวใหม่ 1 แผ่น", H / "ใหม่/คัดคำถาม.rules.py", 1), ("ตัวใหม่ 3 แผ่น", H / "ใหม่/คัดคำถาม.rules.py", 3)])
    assert b[1] <= b[2] and c[1] <= c[2], "ตัวใหม่ยังลืม"; assert c[3] == 0 and set(LINE.findall(FULL)) <= c[2], "เรื่องเก่าหายทั้งที่ยังมีที่"
    diff = [k for k in CODES if a[0][k][0] != c[0][k][0] or set(a[0][k][1]) != set(c[0][k][1]) or any(a[0][k][1][n] != c[0][k][1][n] for n in a[0][k][1])]
    print("งานที่ส่งต่อเหมือนตัวเดิมทุกไฟล์:", len(CODES) - len(diff), "/", len(CODES), diff)
