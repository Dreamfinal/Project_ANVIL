"""แผนแก้ลำต้น 4 ขั้น 3: เทียบคำตอบของด่านยืนยันเหตุการณ์ (รอบ ด่านรอบ1-3) กับคำตัดสินข้อ "ยืนยันเหตุการณ์" ของกรรมการ 2 คน
ชุด 42 ใบ = สภาพหลังแก้ 3ก (ชิ้นที่ 3ก เปลี่ยน ใช้ใบของ กรรมการ_ซ่อม · ที่เหลือใช้ใบของ กรรมการ_เขียน) · กรรมการเห็นต่าง = ผมตัดสิน (พิมพ์ให้เห็น)
เกณฑ์ (แผน 4 ข้อ 6): จับใบที่ยืนยันไม่ได้ ≥ 6 จาก 7 · เข้าใจผิดใบที่ยืนยันได้ ≤ 4 จาก 35
python นับด่าน.py ด่านรอบ1 ด่านรอบ2 ด่านรอบ3 > ../ผล/นับด่าน.out.txt"""
import gzip
import hashlib
import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = H.parent
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]
J = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
GB = "b_v2w3_event"


def blob(s):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{s}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == s
    return b


def judged():
    """{(รอบ 1-3, ข่าว): (ยืนยันเหตุการณ์ True/False, ที่มา)}"""
    out = {}
    fixed = {n: {p["data"]["folder"] for p in J(R / "ชุดคนเขียน" / f"ซ่อมบัญชีรอบ{n}.json")} for n in (1, 2, 3)}
    for g, pref in (("กรรมการ_เขียน", "เขียนรอบ"), ("กรรมการ_ซ่อม", "ซ่อมเขียนรอบ")):
        res = J(R / g / "ผล.json")
        a, b = ({x["รหัส"]: x for x in J(R / g / f"กรรมการ-{k}.json")} for k in (1, 2))
        for L, v in res.items():
            n = int(v["รอบ"][-1])
            use_fixed = v["ข่าว"] in fixed[n]
            if (g == "กรรมการ_ซ่อม") != use_fixed:
                continue
            ya, yb = a[L]["ยืนยันเหตุการณ์"] == "ใช่", b[L]["ยืนยันเหตุการณ์"] == "ใช่"
            out[(n, v["ข่าว"])] = (ya and yb, f"{g}/{L}" + ("" if ya == yb else " (กรรมการเห็นต่าง: ถือว่ายืนยันไม่ได้)"))
    return out


truth = judged()
assert len(truth) == 42, len(truth)
rows, tally, tok = [], Counter(), 0
for name in sys.argv[1:]:
    n = int(name[-1])
    rid = (R / "ผล" / f"รอบ{name}" / "run.txt").read_text(encoding="utf-8").split()[0]
    got = {}
    for p in db.packets.find({"run_id": rid, "origin.box": GB}):
        it = next(i for i in p["items"] if i["name"].endswith(".json") and "_ด่านเหตุการณ์-" in i["name"])
        got[p["data"]["folder"]] = json.loads(blob(it["sha256"]))
    jobs = list(db.jobs.find({"run_id": rid, "box": GB}))
    tok += sum(int((j.get("metrics") or {}).get("tokens") or 0) for j in jobs)
    dead = [j for j in jobs if j["status"] != "DONE"]
    for (k, code), (ok, src) in sorted(truth.items()):
        if k != n:
            continue
        g = got.get(code)
        said = g["ผล"] if g else "ไม่มีผล"
        flag = ok is False and said == "ยังไม่มีข้อยืนยัน"
        false_alarm = ok is True and said == "ยังไม่มีข้อยืนยัน"
        tally["ตก"] += ok is False
        tally["ดี"] += ok is True
        tally["จับได้"] += flag
        tally["เข้าใจผิด"] += false_alarm
        tally["ไม่มีผล"] += g is None
        mark = "จับได้" if flag else "หลุด" if ok is False else "เข้าใจผิด" if false_alarm else "ตรง"
        rows.append(f"| {n} | {code} | {'ยืนยันได้' if ok else 'ยืนยันไม่ได้'} ({src}) | {said} {', '.join(g.get('ข้อที่ยืนยัน') or []) if g else ''} "
                    f"| {mark} | {(g or {}).get('ขาดอะไร', '')[:160]} |")
    if dead:
        rows.append(f"| {n} | งานไม่จบ {len(dead)} | {[(j['status'], j.get('error', '')[:80]) for j in dead]} | | | |")
print("| รอบ | ข่าว | กรรมการ | ด่านตอบ | ผล | ด่านบอกว่าขาด |\n|---|---|---|---|---|---|")
print("\n".join(rows))
print(f"\nใบที่กรรมการว่ายืนยันไม่ได้ {tally['ตก']} ใบ: ด่านจับได้ {tally['จับได้']} (เกณฑ์ ≥ 6 จาก 7)")
print(f"ใบที่กรรมการว่ายืนยันได้ {tally['ดี']} ใบ: ด่านเข้าใจผิด {tally['เข้าใจผิด']} (เกณฑ์ ≤ 4 จาก 35)")
print(f"ไม่มีผล {tally['ไม่มีผล']} · token ของด่านรวม {tok:,} · เฉลี่ย {tok // max(1, len(rows)):,} ต่อชิ้น")
