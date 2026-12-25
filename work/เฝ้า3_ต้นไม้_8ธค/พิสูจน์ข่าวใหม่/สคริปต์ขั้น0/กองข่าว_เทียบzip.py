import re, json, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
S = Path(sys.argv[1]); Z = Path(sys.argv[2])
pool = json.loads((S / "pool.json").read_text(encoding="utf-8"))
rx_num = re.compile(r"ryt9(?:\.com/s/\w+/|-)(\d{6,9})"); rx_hex = re.compile(r"\b[0-9a-f]{10}\b")
nums, hexes = set(), set()
with zipfile.ZipFile(Z) as z:
    for i in z.infolist():
        n = i.filename
        for part in n.split("/"):
            if rx_hex.fullmatch(part): hexes.add(part)
        if not n.lower().endswith((".md", ".json", ".txt", ".py", ".jsonl", ".csv", ".html")) or i.file_size > 30_000_000: continue
        t = z.read(i).decode("utf-8", "ignore")
        nums |= set(rx_num.findall(t)); hexes |= set(rx_hex.findall(t))
print("zip ids", len(nums), len(hexes))
db = MongoClient('mongodb://127.0.0.1:27027', serverSelectionTimeoutMS=5000)['anvil']
gl = {}
for r in db.factory_inbox.find({'flow': 'เฝ้า 2 ตั้งประเด็น', 'inbox': 't_azq13y07b'}, {'from': 1, 'data': 1}):
    gl[((r.get('data') or {}).get('values') or {}).get('url', '')] = ((r.get('from') or {}).get('flow'), (r.get('from') or {}).get('label'), (r.get('from') or {}).get('run'))
for o in pool:
    o['used_zip'] = (o['num'] in nums) or (o['nid'] in hexes)
    o['src'] = gl.get(o['url'])
c = Counter((o['day'], o['used'], o['used_zip']) for o in pool)
for k, n in sorted(c.items()): print(n, k)
print(Counter((o['day'], o['src'][1] if o['src'] else None) for o in pool).most_common(20))
runs = Counter((o['day'], o['src'][2] if o['src'] else None) for o in pool); print(len(runs))
# unique unused
seen = {}; 
for o in sorted(pool, key=lambda o: o['day']):
    if o['used'] or o['used_zip'] or not o['num']: continue
    seen.setdefault(o['url'], o)
print("unique unused ryt9:", len(seen), Counter(o['day'] for o in seen.values()))
print("non-ryt9 sample:", [o['names'] for o in pool if not o['num']][:3])
(S / "pool2.json").write_text(json.dumps(pool, ensure_ascii=False), encoding="utf-8")
