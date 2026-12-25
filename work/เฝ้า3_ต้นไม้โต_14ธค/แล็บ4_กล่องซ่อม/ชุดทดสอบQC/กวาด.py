"""0 token · รวมข้อที่ผ่านด่านโปรแกรมทุกข้อ (ไม่ซ้ำ) จากแล็บ 3 และแล็บ 4 ไว้ให้อ่านเทียบหน้า → _ดิบ.json"""
import json, re, sys  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
T = H.parent.parent
jobs = []
for d in sorted((T / "แล็บ3_ซ่อม/เดินซ้ำ/ซ่อม").iterdir()):
    o = d / "ผล.json"
    if o.exists():
        r = json.loads(o.read_text(encoding="utf-8"))
        if "_ข้อเท็จจริงกิ่ง" in r:
            jobs.append((d.name, r["_ข้อเท็จจริงกิ่ง"], d / "out" / r["_ข้อเท็จจริงกิ่ง"]["ข่าว"] / "ต้นฉบับ"))
for d in sorted((T / "แล็บ4_กล่องซ่อม/ผลรัน").iterdir()):
    for b in ("b_v2w3_53-out", "b_lab_53k-out"):
        f = next((d / b).glob("_ข้อเท็จจริงกิ่ง-*.json"), None)
        if f:
            jobs.append((f"แล็บ4_{d.name}_{b[-6:-4]}", json.loads(f.read_text(encoding="utf-8")), d / b / "ต้นฉบับ"))
seen, out = set(), []
for name, doc, pages in jobs:
    for f in doc["ข้อเท็จจริง"]:
        if f.get("ตรวจคำยก") != "ตรง" or (doc["ข่าว"], f["ข้อความ"]) in seen:
            continue
        seen.add((doc["ข่าว"], f["ข้อความ"]))
        src = doc["แหล่ง"].get(f.get("แหล่ง")) or {}
        url = src.get("url", "")
        files = [x for x in sorted(pages.glob("*.md")) if url and f"URL: {url}" in x.read_text(encoding="utf-8", errors="replace")[:3000]] if pages.exists() else []
        out.append({"งาน": name, "ข่าว": doc["ข่าว"], "รหัส": f["รหัส"], "ข้อความ": f["ข้อความ"], "คำยก": f["คำยก"], "url": url, "หน้า": [str(x.relative_to(T)) for x in files], "ชื่อแหล่ง": src.get("ชื่อ") or src.get("แหล่ง") or ""})
(H / "_ดิบ.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(out), "ข้อ ·", len({o["ข่าว"] for o in out}), "ข่าว · ไม่มีหน้า", sum(not o["หน้า"] for o in out))
for i, o in enumerate(out):
    print(f"\n[{i}] {o['งาน']} {o['ข่าว']} {o['รหัส']} · {Path(o['หน้า'][0]).name if o['หน้า'] else '-'} · {o['url'][:90]}\n ข: {o['ข้อความ']}\n ย: {o['คำยก'][:500]}")
