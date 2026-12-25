"""รันส่วนโปรแกรมกับข่าวเก่าที่ไม่เคยใช้ (0 โทเคน) → ผลโปรแกรมข่าวเก่า.json"""
import json, sys
from collections import Counter
from ข่าวเก่า import load_old
from อ่านข่าว import H
import โปรแกรม as P
sys.stdout.reconfigure(encoding="utf-8")
book, out = P.Book(), {}
for n in load_old():
    out[n["เลข"]] = {"หัว": n["หัว"], "เวลา": f"{n['เวลา']:%Y-%m-%d %H:%M}", "เว็บ": n["เว็บ"], "เรื่อง": P.stage0(n, book)}
(H / "ผลโปรแกรมข่าวเก่า.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
c = Counter(); d = Counter()
for v in out.values():
    for s in v["เรื่อง"]:
        c[(s["ทาง"], s["ผล"])] += 1
        if s["ผล"] == "ถาม AI": d[v["เวลา"][:10]] += 1
print(len(out), "ข่าว"); [print(k, n) for k, n in c.most_common()]; print("ถาม AI ต่อวัน", sorted(d.items()))
