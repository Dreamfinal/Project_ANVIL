"""แล็บขั้น 2 กับ Luna จริง (6 ธ.ค. 2569): 2.0ก คิดผู้อ่าน → 2.0ข ด่านขนาด บนข่าวที่กล่อง News Value ตัวใหม่ส่งต่อ

ข่าว: ชุด 2 และชุด 3 ของแล็บเฝ้า 1 ที่ได้บัตร คิวก คิวข คิวรอ (16 ข่าว · ห้องทดลองผู้อ่านไม่เคยใช้)
ขาเข้าทำแบบโรงงาน: กติกา 4.1ข ตัวจริงกับคำตอบ Luna ที่เก็บไว้จากแล็บเฝ้า 1 (ไม่เรียก AI ซ้ำ) → ชิ้นงาน → กติกา 2.0ก / 2.0ข ตัวจริง
Luna high ได้ AGENTS.md + prompt ของกติกา + ใบข่าว · ตอบผิดให้ตอบใหม่ ≤ 3 ครั้ง เหมือนกล่อง
ออก: ผล/<รหัส>/ (คำถาม คำตอบ ผล.json) · ผล/ทั้งหมด.json · กรรมการ/ใบกรรมการ.md (ให้กรรมการภายนอกตัดสินทุกกลุ่ม)
รัน: cd work/เฝ้า2_ด่านขนาด_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe ลองเฝ้า2.py
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

H = Path(__file__).resolve().parent
WORK = H.parents[1]
LAB1 = WORK / "เฝ้า1_ด่านประตู_6ธค" / "แล็บ"
NEW = H.parent / "ใหม่"
sys.argv = [sys.argv[0], "ชุด2"]  # ลองด่าน อ่านชุดจาก argv ตอน import (ใช้แค่ฟังก์ชัน piece)
sys.path.insert(0, str(LAB1))
sys.path.insert(0, str(WORK / "เฝ้า123_วางทฤษฎี_5ธค" / "ห้องทดลอง_ผู้อ่าน"))
sys.path.insert(0, str(WORK / "v2" / "A_คัดข่าว" / "ทดสอบ"))
sys.path.insert(0, str(H.parent / "ทดสอบ"))
import ลองด่าน as nvlab  # noqa: E402
from ลอง import LUNA, ask  # noqa: E402
from ทดสอบ_2โต๊ะ import Job  # noqa: E402
from ทดสอบ_เฝ้า2 import piece  # noqa: E402  ชิ้นงานแบบเครื่องรับงานจริง

OUT = H / "ผล"
REG = (WORK / "เฝ้า123_วางทฤษฎี_5ธค" / "ทะเบียนผู้อ่าน_ร่าง1.md").read_text(encoding="utf-8")
BOX = {k: (NEW / d, next((NEW / d).glob("*.rules.py")), json.loads(next((NEW / d).glob("*.schema.json")).read_text(encoding="utf-8")),
           (NEW / d / "AGENTS.md").read_text(encoding="utf-8"), ports)
       for k, d, ports in (("a", "2.0ก คิดผู้อ่าน", ["กลุ่มผู้อ่าน", "จอด", "พักงาน"]), ("b", "2.0ข ด่านขนาด", ["ผ่าน", "จอด", "พักงาน"]))}


def news_list() -> list[tuple[str, Path, Path]]:
    out = []
    for s in ("ชุด2", "ชุด3"):
        for r in json.loads((LAB1 / s / "ผล" / "ทั้งหมด.json").read_text(encoding="utf-8")):
            if r["card"] in ("คิวก", "คิวข", "คิวรอ"):
                out.append((r["fid"], LAB1 / s / "ข่าว" / r["fid"] / "ข่าวต้นทาง.md", LAB1 / s / "ผล" / r["fid"]))
    return out


def run_form(k: str, files: dict, d: Path, notes: dict) -> tuple[Job, dict, list]:
    _, rules, schema, manual, ports = BOX[k]
    j = Job(rules, ports, files, notes)
    before = j.run("before")
    assert "error" not in before, before
    news = (j.dir / before["attach"][0]).read_text(encoding="utf-8")
    base = manual + "\n\n" + before["prompt"] + "\n\n----- ไฟล์ข่าว -----\n" + news + "\n----- จบไฟล์ -----\n"
    prompt, tries = base, []
    for n in range(1, 4):
        ans, tok, sec = ask(d, f"{k}-{n}", prompt, schema, LUNA)
        res = j.run("after", ans)
        tries.append({"tokens": tok, "sec": sec, "error": res.get("error")})
        if "error" not in res:
            break
        prompt = base + f"\n\nคำตอบรอบก่อนผิด: {res['error']}\nตอบใหม่ทั้งแบบฟอร์มให้ถูก\n"
    return j, res, tries


def one(fid: str, news_f: Path, nv_dir: Path) -> dict:
    d = OUT / fid
    d.mkdir(parents=True, exist_ok=True)
    text = news_f.read_text(encoding="utf-8")
    files, _ = nvlab.piece(text)
    j41 = Job(nvlab.RULES, nvlab.PORTS, files, {"ลำดับเทรนด์": ((nv_dir.parent / "_ลำดับเทรนด์ตอนรัน.md").read_text(encoding="utf-8"), False)})
    jobs = [j41]
    try:
        j41.run("before")
        k = max(int(p.stem.split("-")[1].split(".")[0]) for p in nv_dir.glob("ด่าน-*.answer.json"))  # คำตอบรอบสุดท้ายที่ผ่าน
        r41 = j41.run("after", json.loads((nv_dir / f"ด่าน-{k}.answer.json").read_text(encoding="utf-8-sig")))
        assert "error" not in r41, r41
        assert r41["port"] in ("คิวก", "คิวข", "คิวรอ"), (fid, r41["port"])  # บัตรต้องเหมือนตอนแล็บเฝ้า 1
        p41 = piece(j41, r41)
        ja, ra, ta = run_form("a", p41, d, {"ทะเบียนผู้อ่าน": (REG, False)})
        jobs.append(ja)
        out = {"fid": fid, "title": json.loads(files["_data-1.json"])["values"]["title"], "บัตร 4.1ข": r41["port"], "tries": {"a": ta}}
        if "error" in ra:
            out["ผล"] = "พักงานที่ 2.0ก"
            return out
        pa = piece(ja, ra)
        groups = json.loads(next(v for n, v in pa.items() if n.startswith("_กลุ่มผู้อ่าน-")))["กลุ่ม"]
        out["กลุ่ม"] = groups
        if ra["port"] == "จอด":
            out["ผล"] = "จอดที่ 2.0ก"
        else:
            jb, rb, tb = run_form("b", pa, d, {})
            jobs.append(jb)
            out["tries"]["b"] = tb
            if "error" in rb:
                out["ผล"] = "พักงานที่ 2.0ข"
            else:
                pb = piece(jb, rb)
                out["ผล"] = rb["port"]
                rd = next((json.loads(v) for n, v in pb.items() if n.startswith("_ผู้อ่าน-")), None)
                out["ผ่าน"] = [g["รหัส"] for g in rd["ทางเงิน"]] if rd else []
                out["ผู้อ่านหลัก"] = rd["ผู้อ่านเป้าหมาย"] if rd else ""
                (d / "ใบด่านขนาด.md").write_bytes(next(v for n, v in pb.items() if n.startswith("ใบด่านขนาด-")))
        (d / "ผล.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("เสร็จ", fid, out["ผล"], len(out.get("กลุ่ม", [])), "กลุ่ม", out["title"][:40], flush=True)
        return out
    finally:
        for j in jobs:
            j.close()


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    todo = news_list()
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(lambda x: one(*x), todo))
    (OUT / "ทั้งหมด.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# ใบกรรมการ ขั้น 2: กลุ่มผู้อ่านของข่าว 16 ข่าว", "",
          "ตัดสินทุกกลุ่ม: ตรง · ไกล · ขยะ (เกณฑ์ในคำสั่งงาน) · ข่าวเต็มอยู่ที่ไฟล์ที่บอกใต้หัวข่าว", ""]
    for r in rows:
        src = next(str(n) for f, n, _ in todo if f == r["fid"])
        md += [f"## {r['fid']} · {r['title'][:90]}", f"ข่าวเต็ม: {src}"]
        live = [g for g in r.get("กลุ่ม", []) if g["โปรแกรม"] == "ผ่าน"]
        md += [f"- {r['fid']}:{g['รหัส']} · {g['กลุ่มคน']} · เส้น {g['เส้น']} · ทิศ {g['ทิศ']} · ทาง: {g['ทาง']}" for g in live] \
            or ["- (ไม่มีกลุ่ม: คนคิดบอกว่าไม่มีใครเงินขยับ)"]
        md.append("")
    (H / "กรรมการ").mkdir(exist_ok=True)
    (H / "กรรมการ" / "ใบกรรมการ.md").write_text("\n".join(md), encoding="utf-8")
    from collections import Counter
    print(Counter(r["ผล"] for r in rows))
    tok = sum(t["tokens"] or 0 for r in rows for ts in r["tries"].values() for t in ts)
    print("token", tok, "· ตอบใหม่", sum(len(ts) - 1 for r in rows for ts in r["tries"].values()))
