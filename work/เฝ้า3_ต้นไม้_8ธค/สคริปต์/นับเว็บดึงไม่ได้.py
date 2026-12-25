"""นับจากผลลำต้น 3 รอบ (อ่านฐานข้อมูลอย่างเดียว): เว็บไหนตัวดึงหน้าเข้าได้ เว็บไหนเข้าไม่ได้ เพราะอะไร
ใช้ตอบว่า "บัญชีเว็บดึงไม่ได้ที่เรียนรู้เอง" จะช่วยได้แค่ไหน (แผนแก้ลำต้น 1 ฉบับ 2)

python นับเว็บดึงไม่ได้.py <ชื่อรอบ> [<ชื่อรอบ> …]   → พิมพ์ตาราง + เขียน ../ผล/เว็บดึงไม่ได้.json
"""
import gzip
import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = H.parent / "ผล"
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def host(u):
    return urlsplit(u).netloc.lower().removeprefix("www.")


def kind(w):
    m = re.search(r"\b(40\d|429|50\d)\b", w)
    if m:
        return m.group(1)
    if re.search(r"ไม่ได้ดึง|timed? ?out|หมดเวลา", w, re.I):
        return "ช้าเกิน"
    if re.search(r"JavaScript|ว่าง|สั้น|ไม่มีเนื้อ", w):
        return "หน้าว่าง/JS"
    return w[:50]


ok, bad, why = Counter(), Counter(), defaultdict(Counter)
seen_bad = defaultdict(set)  # เว็บ → {(รอบ, ข่าว)}
rows = []
listcut, notlisted, newly = Counter(), Counter(), Counter()
for n, rnd in enumerate(sys.argv[1:], 1):
    rid = (R / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
    regs = {}
    for p in db.packets.find({"run_id": rid, "origin.box": {"$regex": "^b_v2w3_dig_"}}).sort([("created_at", 1), ("_id", 1)]):
        for it in p.get("items") or []:
            if re.fullmatch(r"_แหล่งลำต้น-[0-9a-f]+\.json", it["name"]):
                regs[it["name"]] = it["sha256"]  # ชิ้นหลังชนะ (ครั้งที่ 2 ทับครั้งแรก)
    for name, sha in regs.items():
        d = json.loads(blob(sha))
        o = [host(x["url"]) for x in (d.get("แหล่ง") or {}).values()]
        b = [(host(x["url"]), str(x.get("เหตุ") or "")) for x in (d.get("ดึงไม่ได้") or {}).values()]
        for x in o:
            ok[x] += 1
        for x, w in b:
            bad[x] += 1
            why[x][kind(w)] += 1
            seen_bad[x].add((n, d.get("ข่าว")))
        rows.append((n, d.get("ข่าว"), len(o), len(b)))
        bk = d.get("บัญชีเว็บ") or {}  # กติกาตั้งแต่แผนแก้ลำต้น 1 ฉบับ 2
        listcut[n] += len(bk.get("ตัดเพราะอยู่ในบัญชี") or [])
        notlisted[n] += len(b)
        newly[n] += len(bk.get("เข้าบัญชีใหม่") or [])
print(f"งาน {len(rows)} · หน้าที่ดึงได้ {sum(ok.values())} · ดึงไม่ได้ {sum(bad.values())} ({sum(bad.values()) * 100 // max(1, sum(ok.values()) + sum(bad.values()))}%)")
print("\n| เว็บ | ไม่ได้ | ได้ | เหตุ | กี่งาน |\n|---|---|---|---|---|")
for x, k in bad.most_common():
    print(f"| {x} | {k} | {ok.get(x, 0)} | {' · '.join(f'{a} {b}' for a, b in why[x].most_common())} | {len(seen_bad[x])} |")
never = [x for x in bad if not ok.get(x)]
mixed = [x for x in bad if ok.get(x)]
print(f"\nไม่เคยดึงได้เลย: {len(never)} เว็บ {sum(bad[x] for x in never)} หน้า · ได้บ้างไม่ได้บ้าง: {len(mixed)} เว็บ {sum(bad[x] for x in mixed)} หน้า")
print("ได้บ้างไม่ได้บ้าง:", ", ".join(f"{x} (ไม่ได้ {bad[x]} ได้ {ok[x]})" for x in mixed))
known, line = set(), []
for n in range(1, len(sys.argv)):
    cur = [(x, j) for x in bad for j in seen_bad[x] if j[0] == n]
    hit = [1 for x, _ in cur if x in known]
    line.append(f"รอบ {n}: ล้ม {len(cur)} · เว็บเคยล้มในรอบก่อน {len(hit)}")
    known |= {x for x, _ in cur}
print("\nถ้ามีบัญชีที่จดเอง (งาน×เว็บ):", " | ".join(line))
print("บัญชีเว็บ (กติกาใหม่):", " | ".join(f"รอบ {n}: ตัดเพราะอยู่ในบัญชี {listcut[n]} · ล้มเพราะเว็บยังไม่อยู่ในบัญชี {notlisted[n]} · เข้าบัญชีใหม่ {newly[n]}" for n in range(1, len(sys.argv))))
(R / "เว็บดึงไม่ได้.json").write_text(json.dumps({x: {"ไม่ได้": bad[x], "ได้": ok.get(x, 0), "เหตุ": dict(why[x])} for x in bad}, ensure_ascii=False, indent=1), encoding="utf-8")
