"""ขั้น ก (แผนวัดเฝ้า3.md): นับผลลำต้นของแต่ละรอบ (อ่านฐานข้อมูลอย่างเดียว)

แต่ละข่าวไปจบที่ไหน (ชิ้นที่ออกจากกล่องลำต้น เรียงตามเวลา ชิ้นหลังชนะ):
  3.21 ผลเจาะ → "ถึงปลายลำต้น" · ยืนยันไม่ได้ (นักค้น/3.20) → "จอด ยืนยันไม่ได้" · พักงาน หรืองานตาย → "พัก" · ⑂ ไม่ตรงทาง → "พัก"
ตัววัด: ข่าวดี (เฉลยเฝ้า 2 น่าทำ) ที่จอดหรือพัก ≤ 1 ต่อรอบ · token และเวลาต่อข่าว ต่อขั้น
เก็บ: ../ผล/รอบ<ชื่อ>/ผล.json · ผลเจาะเป็นไฟล์ใน ../ผล/รอบ<ชื่อ>/ลำต้น/<รหัส>/ (ใช้ทำใบกรรมการและเป็นชุดตั้งต้นของแก่นข่าว)

python นับลำต้น.py <ชื่อรอบ> [<ชื่อรอบ> …]
"""
import gzip
import hashlib
import json
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = H.parent / "ผล"
LIST = {r["ข่าว"]: r for r in json.loads((H.parent / "ชุดตั้งต้น" / "_รายการ.json").read_text(encoding="utf-8"))}
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def step(box: str) -> str:
    return "นักค้น" if box.startswith("b_v2w3_dig_") else {"b_v2w3_quote": "คนยกคำ", "b_v2w3_write": "คนเขียน", "b_v2w3_event": "ด่าน"}.get(box, box)


def where(box: str, port: str) -> str | None:
    if box == "b_v2w3_write" and port == "p_v2w3_write_out":
        return "ถึงปลายลำต้น"
    if port.endswith("_unconf"):
        return f"จอด ยืนยันไม่ได้ ({step(box)})"
    if port.endswith("_park") or (box == "t_v2w3_cat" and port == "other"):
        return f"พัก ({step(box)})"
    return None


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def news(pk) -> str:
    return str(((pk or {}).get("data") or {}).get("folder") or "").split("/")[0]


for rnd in sys.argv[1:]:
    out = R / f"รอบ{rnd}"
    rid, _, label = (out / "run.txt").read_text(encoding="utf-8").strip().partition(" ")
    tr = {x["trace"] for x in db.packets.find({"run_id": rid, "origin.box": {"$in": ["t_v2_in_w3", "t_w3_in_write", "t_w3_in_event", "t_w3_in_quote"]}, "origin.from.label": label}, {"trace": 1})}
    mine = lambda pk: (pk or {}).get("trace") in tr  # noqa: E731
    end, last = {}, {}
    for p in db.packets.find({"run_id": rid}).sort([("created_at", 1), ("_id", 1)]):
        if not mine(p):
            continue
        w = where(p["origin"].get("box", ""), p["origin"].get("port", ""))
        if w:
            end[news(p)], last[news(p)] = w, p
    tok, sec, tries, dead = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter), {}
    for j in db.jobs.find({"run_id": rid}):
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        pk = db.packets.find_one({"_id": pid}, {"data": 1, "trace": 1}) if pid else None
        if not mine(pk):
            continue
        k, s = news(pk), step(j["box"])
        tok[k][s] += int((j.get("metrics") or {}).get("tokens") or 0)
        tries[k][s] += int(j.get("attempt") or 1)
        if j.get("created_at") and j.get("finished_at"):
            sec[k][s] += (j["finished_at"] - j["created_at"]).total_seconds()
        if j["status"] in ("DEAD", "FAILED") and k not in end:
            end[k] = f"พัก ({s} งานตาย)"
        if j["status"] not in ("DONE", "DEAD", "FAILED", "CANCELLED"):
            end.setdefault(k, "ยังไม่จบ")
    for k, p in last.items():  # เก็บผลเจาะเป็นไฟล์
        if end[k] == "ถึงปลายลำต้น":
            d = out / "ลำต้น" / k
            d.mkdir(parents=True, exist_ok=True)
            for it in p["items"]:
                f = d / it["name"]
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(blob(it["sha256"]))
    for k in LIST:
        end.setdefault(k, "ไม่พบ")
    good = [k for k in LIST if LIST[k]["เฉลยเฝ้า2"] == "น่าทำ"]
    lost = [k for k in good if end[k] != "ถึงปลายลำต้น"]
    total = sum(sum(v.values()) for v in tok.values())
    (out / "ผล.json").write_text(json.dumps({"run": rid, "ที่": end, "token": {k: dict(v) for k, v in tok.items()},
                                            "ครั้ง": {k: dict(v) for k, v in tries.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n## รอบ {rnd} ({rid}) · token ลำต้น {total:,} · เฉลี่ย {total // max(1, len(tok)):,} ต่อข่าว")
    print(f"- ไปจบที่: {dict(Counter(end.values()))}")
    print(f"- **ข่าวดีที่ลำต้นจอดหรือพัก: {len(lost)}/{len(good)}** {lost or ''} (เกณฑ์ ≤ 1)")
    print("\n| รหัส | หมวด | เฉลยเฝ้า2 | ไปจบ | token นักค้น/ยกคำ/เขียน | ครั้ง |\n|---|---|---|---|---|---|")
    for k in sorted(LIST, key=lambda x: (end[x] == "ถึงปลายลำต้น", x)):
        t = tok[k]
        print(f"| {k} | {LIST[k]['หมวด']} | {LIST[k]['เฉลยเฝ้า2']} | {end[k]} | "
              f"{t['นักค้น'] // 1000}k/{t['คนยกคำ'] // 1000}k/{t['คนเขียน'] // 1000}k" + (f" ด่าน {t['ด่าน'] // 1000}k" if t['ด่าน'] else "") + f" | {dict(tries[k])} |")
