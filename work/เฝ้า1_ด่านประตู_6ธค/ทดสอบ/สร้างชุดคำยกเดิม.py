"""รวมคำยกที่ 4.1ข เคยยอมรับ (ทุก _คัดข่าว-*.json ใน work/ ที่มีใบข่าวอยู่โฟลเดอร์เดียวกัน) → คำยกเดิม.json
ใช้เทสต์ว่าตัวแบ่งท่อนของรุ่น 2.9 ครอบคลุมหลักฐานเดิมทุกคำ (12 ธ.ค. 2569)"""
import hashlib
import json
import re
from pathlib import Path

WORK = Path(__file__).resolve().parents[2]
# ใบข่าวทุกใบใน work/ ตามรหัสข่าว (sha256 ของลิงก์ 10 ตัว · สัญญาไฟล์ v2) · ใบแรกที่เจอ
NEWS = {}
for md in WORK.rglob("*.md"):
    if "_คลัง" in str(md) or md.name.startswith(("ใบคะแนนข่าว", "_")):
        continue
    try:
        t = md.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        continue
    m = re.search(r"^- ลิงก์ต้นทาง:\s*<?(\S+?)>?\s*$", t, re.M)
    if m and "## เนื้อข่าว" in t:
        NEWS.setdefault(hashlib.sha256(m.group(1).encode("utf-8")).hexdigest()[:10], md)
out = {}
for f in WORK.rglob("_คัดข่าว-*.json"):
    if "_คลัง" in str(f):
        continue
    try:
        r = json.loads(f.read_text(encoding="utf-8-sig"))
    except ValueError:
        continue
    code = r.get("ข่าว") or f.stem.split("-")[-1]
    if code not in NEWS:
        continue
    mds = [NEWS[code]]
    qs = []
    nv = r.get("News Value") or {}
    for k, v in nv.items():
        if isinstance(v, dict) and v.get("มี") and isinstance(v.get("ยกคำ"), str):
            qs.append(v["ยกคำ"])
    imp = nv.get("ผลกระทบ") or {}
    for m in imp.get("การขยับ") or []:
        if isinstance(m, dict) and m.get("ยกคำ"):
            qs.append(m["ยกคำ"])
    for v in (imp.get("ชนิดที่เก็บ") or {}).values():
        if isinstance(v, dict) and v.get("ยกคำ"):
            qs.append(v["ยกคำ"])
    src = r.get("มีที่มา") or {}
    if src.get("ยกคำ"):
        qs.append(src["ยกคำ"])
    pol = r.get("นโยบาย") or {}
    for q in (pol.get("ยกคำ"), (pol.get("เรื่องหลัก") or {}).get("ยกคำ"), (pol.get("วงเงิน") or {}).get("ยกคำ")):
        if q:
            qs.append(q)
    e = out.setdefault(code, {"news": mds[0].relative_to(WORK).as_posix(), "quotes": []})
    for q in qs:
        q = " ".join(str(q).split())
        if q and q not in e["quotes"]:
            e["quotes"].append(q)
(Path(__file__).parent / "คำยกเดิม.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(out), "ข่าว ·", sum(len(v["quotes"]) for v in out.values()), "คำยก")
