"""ป้อนผลดึงจริงของลำต้น 3 รอบ (45 งาน) ทีละงานตามเวลา เข้าส่วนบัญชีเว็บของกติกาตัวจริง (ตัดจากไฟล์ ไม่ลอก)
ดูว่าบัญชีที่ได้ตรงกับตาราง ผล/นับเว็บดึงไม่ได้.out.txt ไหม และแต่ละรอบจะตัดก่อนดึงได้กี่ครั้ง · อ่านฐานข้อมูลอย่างเดียว
ไม่แตะไฟล์บัญชีจริง (เขียนลงไฟล์ชั่วคราว) · เริ่มจากว่าง (ไม่ใช้บัญชีตั้งต้น) เพื่อดูว่าเรียนเองได้แค่ไหน

python ลองบัญชีย้อนหลัง.py ลำต้นรอบ1 ลำต้นรอบ2 ลำต้นรอบ3
"""
import datetime
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
RULES = H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย" / "ลำต้นย่อย.rules.py"
src = RULES.read_text(encoding="utf-8")
part = src[src.index("# ---- บัญชีเว็บดึงไม่ได้"):src.index('\nif stage == "before" and MODE == SEARCH:')]
os.environ["ANVIL_BLOCKED_SITES"] = str(Path(tempfile.mkdtemp()) / "ลอง.json")
ns = {"re": re, "json": json, "Path": Path, "datetime": datetime,
      "host": lambda u: u.split("/")[2].lower() if u.count("/") >= 2 else ""}
exec(compile(part, "บัญชีเว็บ", "exec"), ns)
ns["SEED"].clear()  # เริ่มจากว่าง
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


jobs = []  # (เวลา, รอบ, ข่าว, [(url, เหตุ หรือ None)])
for n, rnd in enumerate(sys.argv[1:], 1):
    rid = (H.parent / "ผล" / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
    for p in db.packets.find({"run_id": rid, "origin.box": {"$regex": "^b_v2w3_dig_"}}):
        for it in p.get("items") or []:
            if re.fullmatch(r"_แหล่งลำต้น-[0-9a-f]+\.json", it["name"]):
                d = json.loads(blob(it["sha256"]))
                got = [(x["url"], None) for x in (d.get("แหล่ง") or {}).values()]
                got += [(x["url"], str(x.get("เหตุ") or "")) for x in (d.get("ดึงไม่ได้") or {}).values()]
                jobs.append((p["created_at"], n, d.get("ข่าว"), got))
jobs.sort(key=lambda j: j[0])
cut, fail, saved = Counter(), Counter(), Counter()
for when, n, code, got in jobs:
    now = when.replace(tzinfo=datetime.timezone.utc).astimezone(ns["ICT"])
    on = ns["block_listed"](ns["block_read"](), now)
    seen = {}
    for url, err in got:
        k = ns["site_of"](url)
        if k in on:  # กติกาใหม่จะตัดแหล่งนี้ก่อนดึง
            cut[n] += 1
            saved[n] += err is not None
            continue
        if err is not None:
            fail[n] += 1
            if not err.startswith(ns["SOFT"]):
                continue
        if k not in seen or (seen[k][0] is not None and (err is None or (ns["HARD"].search(err) and not ns["HARD"].search(seen[k][0])))):
            seen[k] = (err, url)
    if seen:
        ns["block_write"](seen, now)
book = ns["block_read"]()
on = ns["block_listed"](book, datetime.datetime.now(ns["ICT"]))
print(f"งาน {len(jobs)} · บัญชีหลังป้อนครบ: {len(on)} เว็บ: {', '.join(sorted(on))}")
print("ไม่เข้าบัญชี (ล้ม/ได้):", ", ".join(f"{k} ({e.get('ล้มรวม', 0)}/{e.get('ได้รวม', 0)})" for k, e in sorted(book.items())
                                       if k not in on and e.get("ล้มรวม")))
for n in range(1, len(sys.argv)):
    print(f"รอบ {n}: ตัดก่อนดึงเพราะอยู่ในบัญชี {cut[n]} แหล่ง (ในนั้นเดิมดึงไม่ได้จริง {saved[n]} · เดิมดึงได้ {cut[n] - saved[n]}) "
          f"· ยังล้มเพราะเว็บยังไม่อยู่ในบัญชี {fail[n]}")
