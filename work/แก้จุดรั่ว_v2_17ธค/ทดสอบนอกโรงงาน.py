"""ทดสอบนอกโรงงาน (อ่านฐานข้อมูลอย่างเดียว) · python ทดสอบนอกโรงงาน.py <โฟลเดอร์ชั่วคราว>
1) ทุกชุดที่เคยเข้าเฝ้า 4 v2: แตกข่าว เดิม เทียบ ใหม่ · ชุดที่ไม่เกินต้องเหมือนกันทุกไบต์ · ชุดที่เกินต้องไม่เกินเพดานแล้ว
2) ทุกข่าวใน 2.0ค รอเขียนสั้น: กล่องใหม่ → แตกข่าว → กติกา บก วางโครง (before) ด้วยคำตอบสมมติ"""
import hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, g, uniq
H, T = Path(__file__).resolve().parent, Path(sys.argv[1]); PY = sys.executable
raw = lambda s: g.open_download_stream_by_name(s).read()  # noqa: E731
TYPES = {".md", ".txt", ".json"}


def put(base, items):
    for i in items:
        p = base / i["name"]; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw(i["sha256"]))


def split(script, src, home, folder):
    shutil.rmtree(home, ignore_errors=True); shutil.copytree(src, home / "in/รับ")
    (home / "in/รับ/_data-1.json").write_text(json.dumps({"folder": folder}), encoding="utf-8")
    (home / "out/ข่าว").mkdir(parents=True); (home / "ports.json").write_text(json.dumps({"inputs": {"รับ": "in/รับ"}, "outputs": {"ข่าว": "out/ข่าว"}}), encoding="utf-8")
    r = subprocess.run([PY, str(script)], cwd=home, capture_output=True, text=True, encoding="utf-8")
    if r.returncode: print("ล้ม", folder, r.stderr[-400:])
    return {d.name: {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()} for d in (home / "out/ข่าว").iterdir()}


size = lambda f: sum(len(b) for b in {b for n, b in f.items() if Path(n).suffix.lower() in TYPES}) // 1024  # noqa: E731
same = over = 0
seen = set()
for p in DB[4].packets.find({"origin.box": "t_v2_in_w4"}).sort("created_at", 1):
    if p["trace"] in seen: continue
    seen.add(p["trace"]); src = T / "src"; shutil.rmtree(src, ignore_errors=True); put(src, p["items"])
    a = split(H / "เดิม/แตกข่าว.py", src, T / "a", p["data"]["folder"]); b = split(H / "แตกข่าว.py", src, T / "b", p["data"]["folder"])
    assert set(a) == set(b), (set(a), set(b))
    log = next((json.loads(v) for n, v in ((n, v) for s in b.values() for n, v in s.items()) if n.startswith("_แตกข่าว-")), {}).get("ย่อเอกสาร", {})
    for s in a:
        ch = [n for n in a[s] if a[s][n] != b[s].get(n) and not n.startswith("_แตกข่าว-")]
        if size(a[s]) <= 560:
            assert not ch, (s, ch); same += 1
        else:
            over += 1; print(f"{s}: {size(a[s])} → {size(b[s])} KB", [(x["ไฟล์"][-40:], x["เดิม KB"], x["เหลือ KB"], x["คำยกที่อ้างเล่มนี้"], x["เจอ"]) for x in log.get(s, [])])
            if size(b[s]) > 560: print("   !! ยังเกิน")
print("ชุดที่เหมือนเดิมทุกไบต์", same, "· ชุดที่ย่อ", over)

REG = {"central-bank": "fed"}; n = 0
for p in uniq(DB[2], "b_v2w2_20c", "p_20c_short"):
    h = T / "s"; shutil.rmtree(h, ignore_errors=True); put(h / "in/รับ", [i for i in p["items"]]); code = p["data"]["folder"]
    (h / "in/รับ/_data-1b.json").write_text(json.dumps(p["data"], ensure_ascii=False), encoding="utf-8")
    ins = [x.relative_to(h).as_posix() for x in (h / "in").rglob("*") if x.is_file()]
    (h / "_form_job.json").write_text(json.dumps({"box_id": "b_x", "box_label": "2.0ง ทำชุดเขียนสั้น", "inputs": ins, "capabilities": {"form_result_folders": True, "form_result_from": True}}, ensure_ascii=False), encoding="utf-8")
    R = H / "ชุดเขียนสั้น/ทำชุดเขียนสั้น.rules.py"
    subprocess.run([PY, str(R), "before", str(h)], check=True, capture_output=True); bf = json.loads((h / "_form_before.json").read_text(encoding="utf-8")); assert "error" not in bf, (code, bf)
    (h / "_form_answer.json").write_text(json.dumps({"port": "ชุดเขียนสั้น", "record": {"หมวด": "stocks", "subcat": "tech-stocks", "คำถามหลัก": "บริษัทประกาศเรื่องนี้เพราะอะไร และผู้อ่านต้องรู้อะไร?", "tags": ["AI"]}}, ensure_ascii=False), encoding="utf-8")
    subprocess.run([PY, str(R), "after", str(h)], check=True, capture_output=True); r = json.loads((h / "_form_result.json").read_text(encoding="utf-8")); assert "error" not in r, (code, r)
    out = T / "s2"; shutil.rmtree(out, ignore_errors=True)
    for f in r["files"]:
        q = out / f["name"]; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes((h / f["from"]).read_bytes() if "from" in f else f["text"].encode())
    s = split(H / "แตกข่าว.py", out / code, T / "c", code); assert list(s) == [code], list(s)
    w = T / "w"; shutil.rmtree(w, ignore_errors=True)
    for k, v in s[code].items(): q = w / "in/รับ" / k; q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(v)
    ins = [x.relative_to(w).as_posix() for x in (w / "in").rglob("*") if x.is_file()]
    (w / "_form_job.json").write_text(json.dumps({"box_id": "b_9fa9rffrk", "box_label": "บก วางโครง", "inputs": ins}, ensure_ascii=False), encoding="utf-8")
    subprocess.run([PY, str(T / "f4/w4_desk.py"), "before", str(w)], check=True, capture_output=True); bf = json.loads((w / "_form_before.json").read_text(encoding="utf-8"))
    assert "error" not in bf and "ข่าวหลักของงานนี้คือ" in bf["prompt"], (code, bf); n += 1
print("ข่าวเขียนสั้นผ่านถึง บก วางโครง", n)
