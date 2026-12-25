"""0 token: คำตอบดิบจริงของ 5.1 5.2 ทุกครั้ง ผ่านกติกาเดิมกับกติกาที่ซ่อมเอง"""
import json, shutil, subprocess, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
CAPS = {k: True for k in ("form_input_images", "form_web_search", "form_result_folders", "form_result_from", "form_web_pages", "form_ways", "form_before_result")}
R = {"เดิม": H.parent / "ของDev/b_v2w3_51.rules.py", "ใหม่": H.parent / "กล่อง/ใหม่/51.rules.py"}
for d in sorted((H / "งาน").iterdir()):
    box, out = d.name[:2], {}
    for name, rule in R.items():
        j = H / "เดิน" / f"{d.name}-{name}"
        shutil.rmtree(j, ignore_errors=True)
        src = d / "in"
        inner = [p for p in src.iterdir()]
        for p in src.rglob("*"):
            if p.is_file():
                q = j / "in/รับ" / p.relative_to(src)
                q.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(p, q)
        shutil.copy(d / "ans.json", j / "_form_answer.json")
        (j / "_form_job.json").write_text(json.dumps({"box_label": "5.1 แตกกิ่ง" if box == "51" else "5.2 ตัดแต่งกิ่ง", "ports_out": [], "ways": {}, "attempt": 1, "capabilities": CAPS,
            "inputs": sorted(p.relative_to(j).as_posix() for p in (j / "in").rglob("*") if p.is_file())}, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run([sys.executable, "-X", "utf8", str(rule), "after", str(j)], cwd=j, capture_output=True)
        assert not r.returncode, r.stderr.decode("utf-8", "replace")[-900:]
        x = json.loads((j / "_form_result.json").read_text(encoding="utf-8"))
        doc = next((f["json"] for f in x.get("files", []) if "json" in f), None)
        out[name] = (x.get("error", ""), doc, r.stdout.decode("utf-8", "replace").strip())
    o, n = out["เดิม"], out["ใหม่"]
    same = "" if o[0] or n[0] else ("ผลเหมือนเดิม" if o[1] == n[1] else "ผลต่าง!")
    ways = lambda doc: [(b["รหัส"], b.get("ทาง")) for b in doc["กิ่ง"]] if doc and box == "52" else ""  # noqa: E731
    print(d.name, "| เดิม", "ตีกลับ" if o[0] else "ผ่าน", "→ ใหม่", "ตีกลับ: " + n[0][:170] if n[0] else "ผ่าน", same, "|", n[2][:330], ways(n[1]) if o[0] else "")
