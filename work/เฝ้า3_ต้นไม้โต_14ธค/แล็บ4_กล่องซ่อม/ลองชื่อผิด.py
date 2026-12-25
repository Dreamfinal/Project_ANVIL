"""0 token: ตัวจับชื่อผิดกับข้อคำยกตรงทุกข้อที่เจาะได้จริง"""
import json, re  # noqa: E401
from pathlib import Path
H = Path(__file__).resolve().parent
one_line = lambda s: " ".join(str(s or "").split())  # noqa: E731
exec((H / "ส่วนชื่อผิด.py.part").read_text(encoding="utf-8"))
n, seen = 0, set()
for p in H.parents[1].rglob("_ข้อเท็จจริงกิ่ง-*.json"):
    if any(x in str(p) for x in ("งานปลอม", "ข้อเสนอเดิม", "แนบจาก")):
        continue
    try:
        d = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError:
        continue
    for f in d.get("ข้อเท็จจริง", []):
        if f.get("ตรวจคำยก") != "ตรง" or not f.get("คำยก") or (f["ข้อความ"], f["คำยก"]) in seen:
            continue
        pages = [(p.parent / x) for x in (d["แหล่ง"].get(f["แหล่ง"]) or {}).get("ไฟล์ต้นฉบับ", []) if (p.parent / x).exists()]
        if not pages:
            continue
        seen.add((f["ข้อความ"], f["คำยก"]))
        n += 1
        if bad := stray_name(f["ข้อความ"], f["คำยก"], [x.read_text(encoding="utf-8-sig", errors="replace").split("\n\n", 1)[-1] for x in pages]):
            full = "\n".join(x.read_text(encoding="utf-8-sig", errors="replace").split("\n\n", 1)[-1] for x in pages)
            from collections import Counter
            top = Counter(re.findall(r"\b[A-Z][A-Za-z]{4,}\b", full)).most_common(400)
            print("จับ", bad, "นับ", full.casefold().count(bad.casefold()), "ยาว", len(full), "เด่น", [x for x in top if x[0].casefold() not in {"company", "table", "shares", "financial", "these", "their", "other", "stock", "common", "january", "december", "september", "october", "november", "september", "united", "states", "class", "total", "revenue"}][:5], "|", "|", f["ข้อความ"][:120], "|", d["แหล่ง"][f["แหล่ง"]]["url"][:90])
print("ข้อที่ดู", n)
