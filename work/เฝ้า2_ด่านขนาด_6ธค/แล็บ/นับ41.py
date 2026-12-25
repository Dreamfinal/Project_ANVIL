"""นับผลรอบของแล็บไม้บรรทัด เฝ้า 2 กับชุด 41 (แผน_วัดและแช่แข็งเฝ้า2.md ข้อ 3 ตัววัด ก + รายงานประกอบ) · อ่านฐานข้อมูลอย่างเดียว

แต่ละข่าวไปจบที่ไหน (ชิ้นที่ออกจากกล่อง เรียงตามเวลา ชิ้นหลังชนะ):
  2.4 ผ่าน → "ใบงาน" (ส่งไปแล็บเฝ้า 3) · 2.0ก/2.0ข จอด → "จอด" · พักงานกล่องไหนก็ได้ หรืองานตาย → "พัก" · ยังไม่มีทางออก → "ยังไม่จบ"
  8 ธ.ค. 2.0ค หัวหน้าประเมิน: หัวหน้าพัก → "จอด" · เขียนสั้น → "เขียนสั้น" (ไม่ใช่ใบงาน · ตัววัด ก นับเหมือนไม่ได้ใบงาน)
  + สรุปหัวหน้า (แผนลงผังหัวหน้า.md): ข่าวยาก 5 ข่าวไม่ถูกส่งไปเจาะ · ข่าวดีถูกหัวหน้าพักผิด
ตัววัด ก (ด่านถูก): เฉลยน่าทำ → ใบงาน · เฉลยไม่ทำ → จอดหรือพัก
ของดีสะสมจาก 25: ข่าวที่เฉลยชุด 147 ว่าน่าทำ (ทั้งชุด 25 ข่าว) ที่ได้ใบงาน
เก็บ: ชุด41/รอบ<ชื่อ>/ผล.json · ใบงานเป็นไฟล์ใน ชุด41/รอบ<ชื่อ>/ใบงาน/<รหัสข่าว>/

python นับ41.py <ชื่อรอบ> [<ชื่อรอบ> …]
"""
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
S = H / "ชุด41"
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 2"})["db"]]
KEY = J(S / "เฉลย.json")["เฉลย"]
GOOD_ALL = 25  # ข่าวน่าทำทั้งชุด 147 (เฉลยเดียวกับ นับ147.py)
TITLE = {p["data"]["folder"]: p["data"]["values"]["title"] for p in J(S / "pieces.json")}
URL = {p["data"]["values"]["url"]: p["data"]["folder"] for p in J(S / "pieces.json")}
BOXES = {"b_v2w2_20a": "2.0ก", "b_v2w2_20b": "2.0ข", "b_v2w2_21": "2.1", "b_v2w2_22": "2.2", "b_v2w2_24": "2.4", "b_v2w2_20c": "2.0ค"}
EXIT = {"p_20a_stop": "จอด", "p_20b_stop": "จอด", "p_20a_park": "พัก", "p_20b_park": "พัก", "p_v2w2_21park": "พัก",
        "p_v2w2_22park": "พัก", "p_v2w2_24park": "พัก", "p_v2w2_24ok": "ใบงาน",
        "p_20c_stop": "จอด", "p_20c_short": "เขียนสั้น", "p_20c_park": "พัก"}
WHERE = {"p_20a_stop": "2.0ก จอด", "p_20b_stop": "2.0ข จอด", "p_20a_park": "2.0ก พัก", "p_20b_park": "2.0ข พัก",
         "p_v2w2_21park": "2.1 พัก", "p_v2w2_22park": "2.2 พัก", "p_v2w2_24park": "2.4 พัก", "p_v2w2_24ok": "ใบงาน",
         "p_20c_stop": "2.0ค หัวหน้าพัก", "p_20c_short": "2.0ค เขียนสั้น", "p_20c_park": "2.0ค พัก"}
# ข่าว 5 ข่าวที่ใบงานตกทุกรอบในรอบแก้ 2 (ไม่มีตัวเลขเงินของใครเลย · หัวหน้า/ลองเสียง.py HARD)
HARD = {"275ff1e9f2", "6a51464666", "c5e6c47ca7", "b84d2c7dbf", "6064b568e5"}


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def news_of(p):
    d = (p or {}).get("data") or {}
    f = str(d.get("folder") or "").split("/")[0]
    if f in KEY:
        return f
    return URL.get((d.get("values") or {}).get("url"), "?")


def round_result(rid, label=None):
    """label = ป้ายตอนนำเข้า ("ชุด41 รอบ N"): 3 รอบตั้งต้นไปอยู่ในรอบรันเดียวกัน (ช่องรับที่มีรอบรันค้างอยู่รับของที่นำเข้าทีหลังทันที)
    แยกด้วย trace ของชิ้นที่ออกจากช่องรับ (ป้ายติดมาที่ origin.from.label) · trace ไหลตามชิ้นไปทุกกล่อง"""
    tr = None
    if label:
        tr = {x["trace"] for x in db.packets.find({"run_id": rid, "origin.box": "t_v2_in_w2", "origin.from.label": label}, {"trace": 1})}
    mine = (lambda pk: tr is None or (pk or {}).get("trace") in tr)  # noqa: E731
    res, where, tok, back, packets = {}, {}, Counter(), Counter(), {}
    for p in db.packets.find({"run_id": rid, "origin.box": {"$in": list(BOXES)}}).sort([("created_at", 1), ("_id", 1)]):
        if not mine(p):
            continue
        k, port = news_of(p), p["origin"].get("port")
        if port in EXIT:
            res[k], where[k] = EXIT[port], WHERE[port]
            packets[k] = p
        if port == "p_v2w2_24back":
            back[k] += 1
    jobs, asked = [], set()
    for j in db.jobs.find({"run_id": rid}):
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        pk = db.packets.find_one({"_id": pid}, {"data": 1, "trace": 1}) if pid else None
        if not mine(pk):
            continue
        jobs.append(j)
        k = news_of(pk)
        if j["box"] == "b_v2w2_20a":
            asked.add(k)
        tok[k] += int((j.get("metrics") or {}).get("tokens") or 0)
        if j["status"] in ("DEAD", "FAILED") and k not in res:
            res[k], where[k] = "พัก", f"{BOXES.get(j['box'], j['box'])} งานตาย"
    return res, where, tok, back, packets, jobs, sorted(asked | set(res))

rounds = sys.argv[1:]
for rnd in rounds:
    out = S / f"รอบ{rnd}"
    rid, _, label = (out / "run.txt").read_text(encoding="utf-8").strip().partition(" ")
    res, where, tok, back, packets, jobs, asked = round_result(rid, label or None)
    for k in asked:
        res.setdefault(k, "ยังไม่จบ")
        where.setdefault(k, "ยังไม่จบ")
    for k, p in packets.items():  # สำรองใบงานเป็นไฟล์
        if res[k] == "ใบงาน":
            d = out / "ใบงาน" / k
            d.mkdir(parents=True, exist_ok=True)
            for it in p["items"]:
                (d / it["name"].split("/")[-1]).write_bytes(blob(it["sha256"]))
    ok = [k for k in asked if (res[k] == "ใบงาน") == KEY[k] and res[k] != "ยังไม่จบ"]
    good = [k for k in asked if KEY[k]]
    times = [j[t] for j in jobs for t in ("created_at", "finished_at") if j.get(t)]
    mins = round((max(times) - min(times)).total_seconds() / 60, 1) if times else 0
    (out / "ผล.json").write_text(json.dumps({"run": rid, "ผล": res, "ที่": where, "token": dict(tok), "ส่งกลับจาก2.4": dict(back)},
                                            ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n## รอบ {rnd} ({rid}) · {len(asked)} ข่าว · งาน {len(jobs)} {dict(Counter(j['status'] for j in jobs))} · {mins} นาที · token {sum(tok.values()):,}")
    print(f"- ไปจบที่: {dict(Counter(where.values()))}")
    print(f"- **ตัววัด ก ด่านถูก {len(ok)}/{len(asked)} = {100 * len(ok) / max(1, len(asked)):.0f}%**"
          f" · ของดีได้ใบงาน {sum(res[k] == 'ใบงาน' for k in good)}/{len(good)}"
          f" · ข่าวไม่ทำที่ยังได้ใบงาน {sum(res[k] == 'ใบงาน' for k in asked if not KEY[k])}/{len(asked) - len(good)}")
    print(f"- ของดีสะสมจาก {GOOD_ALL} (เฝ้า 1 → เฝ้า 2): {sum(res[k] == 'ใบงาน' for k in good)}/{GOOD_ALL} (ชุดนี้มีของดีที่ผ่านเฝ้า 1 มา {len(good)})")
    if any(where[k].startswith("2.0ค") for k in asked):
        print(f"- หัวหน้า: ข่าวยากไม่ถูกส่งไปเจาะ {sum(res[k] != 'ใบงาน' for k in HARD if k in asked)}/{sum(k in asked for k in HARD)}"
              f" · ข่าวดี (ไม่นับข่าวยาก) ถูกหัวหน้าพัก {sum(where[k] == '2.0ค หัวหน้าพัก' for k in good if k not in HARD)}"
              f" ({', '.join(k for k in good if k not in HARD and where[k] == '2.0ค หัวหน้าพัก') or '-'})"
              f" · เขียนสั้น {sum(where[k] == '2.0ค เขียนสั้น' for k in asked)}"
              f" ({', '.join(k for k in asked if where[k] == '2.0ค เขียนสั้น') or '-'})")
    if back:
        print(f"- 2.4 ส่งกลับ 2.2: {sum(back.values())} ครั้ง ({len(back)} ข่าว)")
    print("\n| รหัส | หัวข่าว | เฉลย | ไปจบ | ถูก |")
    print("|---|---|---|---|---|")
    for k in sorted(asked, key=lambda x: (x in ok, not KEY[x], x)):
        print(f"| {k} | {TITLE[k][:60]} | {'น่าทำ' if KEY[k] else 'ไม่ทำ'} | {where[k]} | {'✓' if k in ok else '✗'} |")
