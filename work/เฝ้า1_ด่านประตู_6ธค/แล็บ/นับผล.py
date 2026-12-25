"""นับผลด่านคัดข่าวเทียบกรรมการภายนอก 2 ตัว (ใช้เฉพาะข่าวที่กรรมการเห็นตรงกันว่า ทำ หรือ ไม่ทำ)

รัน: cd work/เฝ้า1_ด่านประตู_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe นับผล.py ชุด1|ชุด2|ชุด3
ชุด1 = ข่าวชุดแรก (รุ่น 1 อยู่ที่ ผล/ · รุ่น 2 อยู่ที่ ผล_รุ่น2/) · ชุด2 = ข่าวชุดใหม่ (รุ่น 2 อยู่ที่ ชุด2/ผล/)
"""
import json
import sys
from collections import Counter
from pathlib import Path

H = Path(__file__).resolve().parent
SET = sys.argv[1]
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))
if SET == "ชุด1":
    judge_dir, old = H / "กรรมการ", J(H / "ผล" / "_กล่องเดิม.json")
    boxes = {"กล่องใหม่ รุ่น 1": H / "ผล" / "ทั้งหมด.json", "กล่องใหม่ รุ่น 2": H / "ผล_รุ่น2" / "ทั้งหมด.json"}
else:
    judge_dir, old = H / SET / "กรรมการ", J(H / SET / "_กล่องเดิม.json")
    boxes = {"กล่องใหม่ รุ่น 2" if SET == "ชุด2" else "กล่องใหม่ รุ่น 2.1": H / SET / "ผล" / "ทั้งหมด.json"}
a = {x["รหัส"]: x["ผล"] for x in J(judge_dir / "กรรมการ-1.json")}
b = {x["รหัส"]: x["ผล"] for x in J(judge_dir / "กรรมการ-2.json")}
assert set(a) == set(b) == set(old), "กรรมการหรือกล่องเดิมไม่ครบทุกข่าว"
agree = [k for k in a if (a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ")]
good = {k for k in agree if a[k] != "ไม่ทำ"}
print(f"กรรมการเห็นตรงกัน {len(agree)}/{len(a)} · น่าทำ {len(good)} · ไม่ทำ {len(agree) - len(good)}")
print("| ด่าน | ส่งต่อ | ในที่ส่ง น่าทำจริง | ในที่ส่ง ไม่น่าทำ | ของดีที่ส่งได้ | ตัดสินถูก |")
print("|---|---|---|---|---|---|")


def score(name: str, keep) -> None:
    kept = [k for k in agree if keep(k)]
    right = sum(keep(k) == (k in good) for k in agree)
    print(f"| {name} | {len(kept)} | {sum(k in good for k in kept)} | {sum(k not in good for k in kept)} | "
          f"{sum(keep(k) for k in good)}/{len(good)} | {right}/{len(agree)} ({100 * right / len(agree):.0f}%) |")


score("กล่องเดิม (ให้คะแนน)", lambda k: bool(old[k]["ผ่าน"]))
rows = {}
for name, p in boxes.items():
    if not p.exists():
        print(f"| {name} | ยังไม่มีผล | | | | |")
        continue
    rows[name] = {r["fid"]: r for r in J(p)}
    score(name, lambda k, r=rows[name]: r[k]["card"] in ("คิวก", "คิวข", "คิวรอ"))
score("ส่งหมด", lambda k: True)
for name, r in rows.items():
    print(f"\n{name}: บัตร {dict(Counter(x['card'] for x in r.values()))} · token {sum(t['tokens'] or 0 for x in r.values() for t in x['tries']):,}"
          f" · ตอบใหม่ {sum(len(x['tries']) - 1 for x in r.values())}")
    print("  ข่าวน่าทำที่ทิ้ง / ข่าวไม่น่าทำที่ส่งต่อ:")
    for k in agree:
        c = r[k]["card"]
        if (k in good) != (c in ("คิวก", "คิวข", "คิวรอ")):
            print(f"  - {k} {'ดี' if k in good else 'ไม่ทำ'} → {c} · เดิม{'ผ่าน' if old[k]['ผ่าน'] else 'ตก'} · {r[k]['title'][:50]} · {r[k]['why'][:140]}")
