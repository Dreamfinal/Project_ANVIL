"""เทียบคำตอบเรื่องเดียวกันหลายรอบ: ข้อไหนแกว่ง เรื่องไหนผลเปลี่ยน"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = {r: {x["รหัส"]: x for x in json.loads((H / f"ผลลูน่า_{r}.json").read_text(encoding="utf-8"))} for r in sys.argv[1:]}
keys = [k for k in R[sys.argv[1]] if all(k in v for v in R.values())]
wob, tot = Counter(), Counter()
for k in keys:
    rows = [v[k] for v in R.values()]
    line = []
    for st in ("รอบแรก", "รอบสอง", "ipo"):
        a = [x.get(st) for x in rows]
        if any(a):
            for q in next(x for x in a if x):
                got = [x[q]["เลือก"] if isinstance(x[q], dict) else None for x in a if x]
                if got[0] is None:
                    continue
                tot[q] += len(got) > 1
                wob[q] += len(set(got)) > 1
                line.append(f"{q} {'/'.join(map(str, got))}" + ("*" if len(set(got)) > 1 else ""))
    out = [x["ผล"] for x in rows]
    print(f"{k} {'≠' if len(set(out)) > 1 else '='} {'/'.join(out)} · {rows[0]['หัว'][:40]}\n     " + " · ".join(line))
print("\nเรื่องที่ผลเท่ากันทุกรอบ", sum(len({v[k]['ผล'] for v in R.values()}) == 1 for k in keys), "/", len(keys))
for q in tot:
    print(f"  {q}: แกว่ง {wob[q]}/{tot[q]}")
print("โทเคน", {r: sum(x["tokens"] for x in v.values()) for r, v in R.items()})
