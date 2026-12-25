"""ตารางคำตอบรายข้อ 3 รอบ ของเรื่องที่ต้องดู + ข้อความท่อนที่ชี้ (ให้ที่ปรึกษาวินิจฉัย)"""
import json, sys
from pathlib import Path
from อ่านข่าว import load119
import โปรแกรม as P
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
N = {x["เลข"]: x for x in load119()}
R = {r: {x["รหัส"]: x for x in json.loads((H / f"ผลลูน่า_{r}.json").read_text(encoding="utf-8"))} for r in (sys.argv[1].split(","))}
for k in sys.argv[2:]:
    num, _, par = k.partition(".")
    n = N[int(num)]
    pcs = {p["n"]: p for p in P.pieces(n["หัว"], n["ย่อหน้า"], int(par) if par else None)}
    used = set()
    print(f"\n### {int(num)}{'.' + par if par else ''} {n['หัว'] if not par else n['ย่อหน้า'][int(par)-1][:90]}\n")
    for r, v in R.items():
        x = v.get(k)
        if not x: continue
        c = []
        for st in ("รอบแรก", "รอบสอง", "ipo"):
            for q, a in (x.get(st) or {}).items():
                if isinstance(a, dict): c.append(f"{q} {a['เลือก']}[{a['ท่อน']}]"); used.add(a["ท่อน"])
                else: c.append(f"{q} [{a}]"); used.add(a)
        note = (x.get("โปรแกรม") or {}).get("หมายเหตุ")
        print(f"- รอบ {r} → **{x['ผล']}** ({x['เหตุ']}{' · ' + '; '.join(note) if note else ''}) · " + " · ".join(c))
    for u in sorted(used - {0}):
        if u in pcs: print(f"  - ท่อน [{u}] ย่อหน้า {pcs[u]['ย่อหน้า']}: {pcs[u]['ข้อความ'][:230]}")
