import json, sys, hashlib, urllib.request, urllib.parse
from pathlib import Path
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8")
H = Path(sys.argv[1])
d = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/flows/" + urllib.parse.quote("แล็บไม้บรรทัด เฝ้า 3")))
flow = d.get("flow", d)
back = H / "สำรอง" / "ลำต้นย่อย_ก่อนแก้6"
bs = {hashlib.sha256(p.read_bytes()).hexdigest(): p.name for p in back.iterdir() if p.is_file()}
rules = Counter(); other = Counter(); miss = []
for n in flow.get("nodes", []):
    f = ((n.get("executor") or {}).get("form") or {})
    for k, v in f.items():
        if isinstance(v, dict) and "sha256" in v:
            if k == "rules": rules[v["sha256"][:10]] += 1
            nm = bs.get(v["sha256"])
            if nm: other[nm] += 1
            else: miss.append((n.get("label"), k, v.get("name"), v["sha256"][:10]))
print("rules:", dict(rules))
print("ตรงกับสำรองก่อนแก้6:", sum(other.values()))
print("ไม่ตรง:", len(miss))
for m in miss[:40]: print("  ", m)
