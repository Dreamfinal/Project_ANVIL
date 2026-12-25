"""นับผลทดลองเสียงในหัวหัวหน้า: ความนิ่ง 3 รอบ และการแยกข่าว 5 ข่าวที่ใบงานตก (ไม่มีตัวเลขเงิน) ออกจากข่าวที่ใบงานดี
อ่าน <โฟลเดอร์>/ทั้งหมด.json (ลองเสียง.py) + เฉลยชุด41 · เขียน <โฟลเดอร์>/สรุป.md
รัน: PYTHONIOENCODING=utf-8 python นับเสียง.py ผล2   (รุ่น 1 = นับเสียง_รุ่น1.py · ผล/สรุป.md มีบทอ่านผลเขียนมือต่อท้าย อย่ารันทับ)
"""
import sys
import json
from collections import Counter, defaultdict
from pathlib import Path

H = Path(__file__).resolve().parent
SET = H.parent / "แล็บ" / "ชุด41"
D = H / sys.argv[1]
assert D.name != "ผล", "ผล/สรุป.md มีบทอ่านผลเขียนมือ อย่ารันทับ"
res = json.loads((D / "ทั้งหมด.json").read_text(encoding="utf-8"))
key = json.loads((SET / "เฉลย.json").read_text(encoding="utf-8"))["เฉลย"]
title = {p["data"]["folder"]: p["data"]["values"]["title"] for p in json.loads((SET / "pieces.json").read_text(encoding="utf-8"))}
by = defaultdict(list)
for r in sorted(res, key=lambda r: r["รอบ"]):
    by[r["ข่าว"]].append(r)

ASPECTS = {"นักสืบ": lambda a: a["นักสืบ"]["อยู่ที่"], "เป็นเงินของ": lambda a: a["นักสืบ"].get("เป็นเงินของ", "-"), "คนดูนาฬิกา": lambda a: a["คนดูนาฬิกา"]["รอ"],
           "นักเขียน": lambda a: "".join("1" if v["ตอบได้"] else "0" for v in a["นักเขียน"].values()),
           "คำสั่ง": None}
stable = Counter()
for c, rs in by.items():
    for k, f in ASPECTS.items():
        vals = {r["คำสั่ง"] if f is None else f(r["ตอบ"]) for r in rs}
        stable[k] += len(vals) == 1
n = len(by)
group = lambda c: "ยาก (ใบงานตก)" if c in {"275ff1e9f2", "6a51464666", "c5e6c47ca7", "b84d2c7dbf", "6064b568e5"} \
    else ("ดี" if key[c] else "ข่าวทิ้งที่หลุดด่าน")  # noqa: E731
out = [f"# ผลทดลองเสียงในหัวหัวหน้า ({D.name})", "",
       f"- {n} ข่าว × 3 รอบ · Luna high · token รวม {sum(r['token'] for r in res):,} · เฉลี่ย {sum(r['token'] for r in res) // len(res):,} ต่องาน",
       f"- ตอบใหม่เพราะคำยกผิด: {sum(r['ครั้ง'] > 1 for r in res)}/{len(res)} งาน · ยังผิดหลังครบ 3 ครั้ง: {sum(bool(r['คำยกผิด']) for r in res)}",
       "", "## ความนิ่ง (ข่าวที่ตอบเหมือนกันทั้ง 3 รอบ)", "",
       *[f"- {k}: {stable[k]}/{n}" for k in ASPECTS], "",
       "## คำสั่งของหัวหน้า แยกตามกลุ่มข่าว (นับทุกรอบ)", ""]
grp = defaultdict(Counter)
for r in res:
    grp[group(r["ข่าว"])][r["คำสั่ง"]] += 1
for g, cnt in grp.items():
    out.append(f"- {g}: {dict(cnt)}")
out += ["", "## รายข่าว", "", "| ข่าว | กลุ่ม | นักสืบ (เงินของ · อยู่ที่) | นาฬิกา | นักเขียน | คำสั่ง 3 รอบ |", "|---|---|---|---|---|---|"]
for c, rs in sorted(by.items(), key=lambda t: group(t[0])):
    w = " / ".join(sorted({r["ตอบ"]["นักสืบ"].get("เป็นเงินของ", "-")[:8] + " · " + r["ตอบ"]["นักสืบ"]["อยู่ที่"][:14] for r in rs}))
    t = " / ".join(sorted({r["ตอบ"]["คนดูนาฬิกา"]["รอ"][:12] for r in rs}))
    wr = " / ".join(sorted({ASPECTS["นักเขียน"](r["ตอบ"]) for r in rs}))
    out.append(f"| {c} {title[c][:30]} | {group(c)} | {w} | {t} | {wr} | {' · '.join(r['คำสั่ง'] for r in rs)} |")
(D / "สรุป.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))
