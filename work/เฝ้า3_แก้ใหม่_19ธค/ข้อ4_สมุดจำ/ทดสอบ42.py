"""4.2 เห็นข่าวที่จดไว้แผ่น 2 ไหม (0 token): เอาคำถามกิ่งจริงของข่าวหนึ่งไปจดเป็นข่าวอื่นในแผ่น 2 · ตัวเดิมต้องไม่เห็น ตัวใหม่ต้องเห็นเหมือนจดในแผ่นเดียว"""
import json, shutil, subprocess, sys, tempfile, zipfile, datetime
from pathlib import Path
H = Path(__file__).resolve().parent; Z = zipfile.ZipFile(H.parent / "ชิ้นก่อนเข้า4.8_v2.zip"); USE = json.loads(Z.read("ชิ้น.json")); N = "ข่าวกิ่งที่ทำแล้ว v2"
now = f"{datetime.datetime.now():%Y-%m-%d %H:%M}"


def see(rules, c, sheets):
    d = Path(tempfile.mkdtemp(prefix="anvil-n42-"))
    try:
        for n, s in USE[c + "/แรก"].items():
            if n.startswith(("_ต้นไม้-", "_กิ่งที่เลือก-", "ตัดแต่งกิ่ง-")): continue
            p = d / "in/รับ" / c / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(Z.read("b/" + s))
        for i, t in enumerate(sheets): (d / f"n{i}.md").write_text(t, encoding="utf-8")
        (d / "ports.json").write_text(json.dumps({"notes": {N if i == 0 else f"{N} · {i + 1}": {"file": f"n{i}.md", "editable": False} for i in range(len(sheets))}}, ensure_ascii=False), encoding="utf-8")
        ins = [x.relative_to(d).as_posix() for x in (d / "in").rglob("*") if x.is_file()]
        (d / "_form_job.json").write_text(json.dumps({"inputs": ins, "box_id": "b", "box_label": "4.2 ตัดแต่งกิ่ง", "attempt": 1, "capabilities": {"form_result_folders": True, "form_result_from": True, "form_before_result": True}}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(rules), "before", str(d)], capture_output=True, text=True, encoding="utf-8"); assert r.returncode == 0, r.stderr[-900:]
        x = json.loads((d / "_form_before.json").read_text(encoding="utf-8")); return x.get("prompt") or str(x)
    finally: shutil.rmtree(d, ignore_errors=True)


ok = 0
for c in sorted({k.split("/")[0] for k in USE})[:6]:
    q = json.loads(Z.read("b/" + next(s for n, s in USE[c + "/แรก"].items() if n.startswith("_กิ่งทั้งหมด-"))))["กิ่ง"][0]["คำถาม"]; ln = f"- {now} [aaaaaaaaaa-B1] {q} :: ตอบแล้ว\n"
    old, new, same = see(H / "เดิม/กิ่ง.rules.py", c, ["# 1\n", ln]), see(H / "ใหม่/กิ่ง.rules.py", c, ["# 1\n", ln]), see(H / "เดิม/กิ่ง.rules.py", c, ["# 1\n" + ln])
    if "W1" not in same: print(c, "ข่าวนี้ไม่ถาม AI", same[:120]); continue
    none = see(H / "เดิม/กิ่ง.rules.py", c, ["# 1\n"])
    assert new == same and old == none and none != same; ok += 1
    assert see(H / "เดิม/กิ่ง.rules.py", c, ["# 1\n" + ln]) == see(H / "ใหม่/กิ่ง.rules.py", c, ["# 1\n" + ln])
print("4.2 อ่านแผ่น 2 ได้เท่ากับจดแผ่นเดียว:", ok, "ข่าว · ตัวเดิมไม่เห็นทั้งหมด"); assert ok
