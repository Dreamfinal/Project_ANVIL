"""9 ครั้งที่ 1.1 บก.แปล พังเรื่องหมวด: after ด้วย w5_desk.py เดิมกับใหม่ (นอกโรงงาน)"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; W = Path(r"C:/Users/win11/AppData/Local/Temp/anvil-work")
for d in sorted(x for j in ("571a55df175d4c0a866c", "6dfba5e25a2e4f9caa25", "3ef371d72c0a45d9b244") for x in W.glob(f"*/job_e9d4b416_{j}-*")):
    out = []
    for rules in (H / "เดิม/dfda9f36_w5_desk.py", H / "ใหม่/w5_desk.py"):
        t = Path(tempfile.mkdtemp(prefix="t11_"))
        for p in d.iterdir():
            if p.name in ("out", "_form_result.json", "log.txt"): continue
            (shutil.copytree if p.is_dir() else shutil.copy2)(p, t / p.name)
        import os; os.chmod(t / "เครื่องมือ" / "w5_desk.py", 0o666); shutil.copy2(rules, t / "เครื่องมือ" / "w5_desk.py"); (t / "out").mkdir(exist_ok=True)
        pr = subprocess.run([sys.executable, str(t / "เครื่องมือ" / "w5_desk.py"), "after", str(t)], capture_output=True, text=True, encoding="utf-8")
        r = json.loads((t / "_form_result.json").read_text(encoding="utf-8")) if (t / "_form_result.json").exists() else {"error": "ไม่มีผล " + pr.stderr[-300:]}
        cat = next((f.get("text", "") for f in r.get("files", []) if "category" in f.get("text", "")), "")
        line = next((ln for ln in cat.splitlines() if ln.startswith(("category", "subcat"))), "")
        out.append(("พัง: " + r["error"][:90]) if r.get("error") else f"ผ่าน {r.get('port')} {line[:60]}")
        shutil.rmtree(t, ignore_errors=True)
    print(d.name[-24:], "| เดิม", out[0], "| ใหม่", out[1])
