import re, json, hashlib, sys
from pathlib import Path
from collections import Counter
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
W = Path(sys.argv[1])
db = MongoClient('mongodb://127.0.0.1:27027', serverSelectionTimeoutMS=5000)['anvil']
def nid(u): return hashlib.sha256(u.strip().strip("<>").strip().encode()).hexdigest()[:10]
# everything ever mentioned in work/
nums, hexes = set(), set()
rx_num = re.compile(r"ryt9(?:\.com/s/\w+/|-)(\d{6,9})")
rx_hex = re.compile(r"\b[0-9a-f]{10}\b")
for p in W.rglob("*"):
    if p.is_dir():
        if rx_hex.fullmatch(p.name): hexes.add(p.name)
        continue
    if p.suffix.lower() not in (".md", ".json", ".txt", ".py", ".jsonl", ".csv", ".html"): continue
    if p.stat().st_size > 30_000_000: continue
    try: t = p.read_text(encoding="utf-8", errors="ignore")
    except Exception: continue
    nums |= set(rx_num.findall(t)); hexes |= set(rx_hex.findall(t))
print("ids in work:", len(nums), "hex:", len(hexes))
rows = list(db.factory_inbox.find({'flow': 'เฝ้า 2 ตั้งประเด็น', 'inbox': 't_azq13y07b'}))
out = []
for r in rows:
    its = r.get('items') or []
    url = ((r.get('data') or {}).get('values') or {}).get('url', '')
    m = re.search(r"/(\d{6,9})$", url)
    num = m.group(1) if m else None
    blob = all(db['blobs.files'].find_one({'filename': it['sha256']}, {'_id': 1}) for it in its)
    used = (num in nums) or (nid(url) in hexes)
    out.append(dict(day=str(r['at'])[:10], status=r['status'], num=num, nid=nid(url), url=url,
                    title=((r.get('data') or {}).get('values') or {}).get('title', ''), blob=blob, used=used,
                    names=[i['name'] for i in its]))
c = Counter((o['day'], o['status'], o['blob'], o['used']) for o in out)
for k, n in sorted(c.items()): print(n, k)
urls = Counter(o['url'] for o in out); print("dup urls in pool:", sum(1 for u, n in urls.items() if n > 1))
print("non ryt9:", sum(1 for o in out if not o['num']))
Path(sys.argv[2]).write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
