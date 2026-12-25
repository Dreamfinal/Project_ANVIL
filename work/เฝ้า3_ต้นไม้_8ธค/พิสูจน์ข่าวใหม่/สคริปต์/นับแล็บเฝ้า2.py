"""พิสูจน์ข่าวใหม่: นับผลแล็บเฝ้า 2 (หัวหน้ารุ่น 3) ของชุดหนึ่ง + ทำใบกรรมการตรวจใบงาน + นับกรรมการ (10 ธ.ค. 2569)

ลอกจาก work/เฝ้า2_ด่านขนาด_6ธค/แล็บ/นับ41.py และ ทำใบกรรมการ41.py · ต่างกัน:
  - เฉลยระดับข่าว = <ชุด>/กรรมการ/เฉลย.json ที่แช่ไว้ก่อนรันเฝ้า 1 (ไม่ตัดสินใหม่)
  - ใบกรรมการมี "ทุกใบงาน" ที่ส่งไปเจาะ ไม่ใช่แค่ข่าวที่เฉลยว่าน่าทำ (ล็อกกติกา ก4: ลำต้นรันทุกใบ · ตัวหาร = ใบที่ใช้ได้)
  - กรรมการปิดตา 2 ตัว คำถามปิด 3 ข้อเดิมทุกตัวอักษร · ใช้ได้ = ใช่ครบ 3 ข้อ · เห็นต่าง → <ชุด>/เฝ้า2/กรรมการ/ผมตัดสิน.json

  python นับแล็บเฝ้า2.py ชุด1 นับ          ข่าวไปจบที่ไหน + สำรองใบงานเป็นไฟล์ <ชุด>/เฝ้า2/ใบงาน/<รหัส>/
  python นับแล็บเฝ้า2.py ชุด1 ทำใบ         ใบกรรมการ <ชุด>/เฝ้า2/กรรมการ/ใบกรรมการ.md (สลับลำดับ รหัส J01…) + _ลับ/รหัส.json
  python นับแล็บเฝ้า2.py ชุด1 นับกรรมการ   อ่าน กรรมการ-1.json กรรมการ-2.json (+ ผมตัดสิน.json) → ผล.json
"""
import gzip
import hashlib
import json
import random
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
BOXES = {"b_v2w2_20a": "2.0ก", "b_v2w2_20b": "2.0ข", "b_v2w2_21": "2.1", "b_v2w2_22": "2.2", "b_v2w2_24": "2.4", "b_v2w2_20c": "2.0ค"}
EXIT = {"p_20a_stop": "จอด", "p_20b_stop": "จอด", "p_20a_park": "พัก", "p_20b_park": "พัก", "p_v2w2_21park": "พัก",
        "p_v2w2_22park": "พัก", "p_v2w2_24park": "พัก", "p_v2w2_24ok": "ใบงาน",
        "p_20c_stop": "จอด", "p_20c_short": "เขียนสั้น", "p_20c_park": "พัก"}
WHERE = {"p_20a_stop": "2.0ก จอด", "p_20b_stop": "2.0ข จอด", "p_20a_park": "2.0ก พัก", "p_20b_park": "2.0ข พัก",
         "p_v2w2_21park": "2.1 พัก", "p_v2w2_22park": "2.2 พัก", "p_v2w2_24park": "2.4 พัก", "p_v2w2_24ok": "ใบงาน",
         "p_20c_stop": "2.0ค หัวหน้าพัก", "p_20c_short": "2.0ค เขียนสั้น", "p_20c_park": "2.0ค พัก"}
CATS = ("central-bank · economic-data · economy · forex · commodity · stock-market · stocks · crypto · investment · "
        "geopolitics · people")
QS = ("ผู้อ่านจริง", "คำถามตรงเงิน", "หมวดถูก")

if len(sys.argv) < 3:
    sys.exit(__doc__)
batch, mode = sys.argv[1], sys.argv[2]
S = H.parent / batch
W2 = S / "เฝ้า2"
G = W2 / "กรรมการ"
KEY = J(S / "กรรมการ" / "เฉลย.json")["ข่าว"]
PIECES = J(W2 / "pieces.json")
TITLE = {p["data"]["folder"]: p["data"]["values"]["title"] for p in PIECES}
URL = {p["data"]["values"]["url"]: p["data"]["folder"] for p in PIECES}


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def news_of(p):
    d = (p or {}).get("data") or {}
    f = str(d.get("folder") or "").split("/")[0]
    if f in TITLE:
        return f
    return URL.get((d.get("values") or {}).get("url"), "?")


def count_run():
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 2"})["db"]]
    rid = (W2 / "run.txt").read_text(encoding="utf-8").strip()
    res, where, tok, back, packets = {}, {}, Counter(), Counter(), {}
    for p in db.packets.find({"run_id": rid, "origin.box": {"$in": list(BOXES)}}).sort([("created_at", 1), ("_id", 1)]):
        k, port = news_of(p), p["origin"].get("port")
        if port in EXIT:
            res[k], where[k] = EXIT[port], WHERE[port]
            packets[k] = p
        if port == "p_v2w2_24back":
            back[k] += 1
    jobs = list(db.jobs.find({"run_id": rid}))
    for j in jobs:
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        k = news_of(db.packets.find_one({"_id": pid}, {"data": 1}) if pid else None)
        tok[k] += int((j.get("metrics") or {}).get("tokens") or 0)
        if j["status"] in ("DEAD", "FAILED") and k not in res:
            res[k], where[k] = "พัก", f"{BOXES.get(j['box'], j['box'])} งานตาย"
    for k in TITLE:
        res.setdefault(k, "ยังไม่จบ")
        where.setdefault(k, "ยังไม่จบ")
    for k, p in packets.items():
        if res[k] == "ใบงาน":
            d = W2 / "ใบงาน" / k
            d.mkdir(parents=True, exist_ok=True)
            for it in p["items"]:
                (d / it["name"].split("/")[-1]).write_bytes(blob(it["sha256"]))
    times = [j[t] for j in jobs for t in ("created_at", "finished_at") if j.get(t)]
    mins = round((max(times) - min(times)).total_seconds() / 60, 1) if times else 0
    (W2 / "ผล.json").write_text(json.dumps({"run": rid, "ผล": res, "ที่": where, "token": dict(tok), "ส่งกลับจาก2.4": dict(back)},
                                           ensure_ascii=False, indent=1), encoding="utf-8")
    good = [k for k in TITLE if KEY[k]]
    ok = [k for k in TITLE if res[k] != "ยังไม่จบ" and (res[k] == "ใบงาน") == KEY[k]]
    print(f"รอบ {rid} · {len(TITLE)} ข่าว · งาน {len(jobs)} {dict(Counter(j['status'] for j in jobs))} · {mins} นาที · token {sum(tok.values()):,}")
    print(f"- ไปจบที่: {dict(Counter(where.values()))}")
    print(f"- ใบงาน {sum(r == 'ใบงาน' for r in res.values())} ใบ · ข่าวน่าทำได้ใบงาน {sum(res[k] == 'ใบงาน' for k in good)}/{len(good)}"
          f" · ข่าวไม่ทำที่ยังได้ใบงาน {sum(res[k] == 'ใบงาน' for k in TITLE if not KEY[k])}/{len(TITLE) - len(good)}"
          f" · ด่านถูก {len(ok)}/{len(TITLE)}")
    print(f"- ข่าวน่าทำถูกหัวหน้าพัก {sum(where[k] == '2.0ค หัวหน้าพัก' for k in good)} · เขียนสั้น {sum(where[k] == '2.0ค เขียนสั้น' for k in TITLE)}")
    if back:
        print(f"- 2.4 ส่งกลับ 2.2: {sum(back.values())} ครั้ง ({len(back)} ข่าว)")
    print("\n| รหัส | หัวข่าว | เฉลยข่าว | ไปจบ |")
    print("|---|---|---|---|")
    for k in sorted(TITLE, key=lambda x: (not KEY[x], res[x] != "ใบงาน", x)):
        print(f"| {k} | {TITLE[k][:60]} | {'น่าทำ' if KEY[k] else 'ไม่ทำ'} | {where[k]} |")


def section(text, head):
    m = re.search(rf"^## {re.escape(head)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else ""


def card(path):
    t = path.read_text(encoding="utf-8")
    cat = re.search(r"^- category: *(.+)$", t, re.M)
    reader = section(t, "ผู้อ่านหลัก")
    who = next((ln.strip() for ln in reader.splitlines() if ln.strip() and not ln.startswith("(")), "")
    why = re.search(r"^ทำไมผู้อ่านหลักต้องรู้: *(.+)$", reader, re.M)
    main = re.search(r"^คำถามหลัก: *(.+)$", t, re.M)
    if not (cat and who and why and main):
        sys.exit(f"อ่านใบงานไม่ได้ครบ: {path}")
    return {"หมวด": cat.group(1).strip(), "ผู้อ่านหลัก": who, "ทำไม": why.group(1).strip(), "คำถามหลัก": main.group(1).strip()}


def make_cards():
    if (G / "ใบกรรมการ.md").exists():
        sys.exit("ทำใบกรรมการไปแล้ว · ห้ามทำใหม่ (ลำดับจะเปลี่ยน)")
    rows = [{"ข่าว": d.name, **card(d / f"ใบงาน-{d.name}.md")} for d in sorted((W2 / "ใบงาน").iterdir())]
    random.Random(20261210).shuffle(rows)
    secret, out = {}, ["# ใบกรรมการ: ใบงานของเฝ้า 2", "",
                       f"ทุกใบตอบ 3 คำถามปิด (เกณฑ์ในคำสั่งงาน) · หมวดที่เลือกได้ 11 หมวด: {CATS}",
                       "ข่าวเต็มอยู่ที่ไฟล์ที่บอกใต้หัวข่าว · ให้ตัดสินแต่ละใบแยกกัน ไม่ต้องเทียบกัน", ""]
    for i, r in enumerate(rows, 1):
        rid = f"J{i:02d}"
        secret[rid] = {"ข่าว": r["ข่าว"]}
        out += [f"## {rid} · {TITLE[r['ข่าว']]}", f"ข่าวเต็ม: {W2 / 'ชิ้น' / r['ข่าว'] / ('ข่าวต้นทาง-' + r['ข่าว'] + '.md')}",
                f"- หมวด: {r['หมวด']}", f"- ผู้อ่านหลัก: {r['ผู้อ่านหลัก']}", f"- ทำไมผู้อ่านหลักต้องรู้: {r['ทำไม']}",
                f"- คำถามหลัก: {r['คำถามหลัก']}", ""]
    (G / "_ลับ").mkdir(parents=True, exist_ok=True)
    (G / "ใบกรรมการ.md").write_text("\n".join(out), encoding="utf-8")
    (G / "_ลับ" / "รหัส.json").write_text(json.dumps(secret, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ใบกรรมการ {len(rows)} ใบ → {G / 'ใบกรรมการ.md'}")


def count_judges():
    secret = J(G / "_ลับ" / "รหัส.json")
    a, b = ({x["รหัส"]: x for x in J(G / f"กรรมการ-{n}.json")} for n in (1, 2))
    if set(a) != set(secret) or set(b) != set(secret):
        sys.exit(f"กรรมการตอบไม่ครบ: 1 ได้ {len(a)} · 2 ได้ {len(b)} · ต้อง {len(secret)}")
    for x in (*a.values(), *b.values()):
        assert all(x[q] in ("ใช่", "ไม่ใช่") for q in QS), f"คำตอบผิดรูป {x}"
    mine = {x["รหัส"]: x for x in J(G / "ผมตัดสิน.json")} if (G / "ผมตัดสิน.json").exists() else {}
    use = (lambda x: all(x[q] == "ใช่" for q in QS))  # noqa: E731
    verdict, need = {}, []
    for k in secret:
        if use(a[k]) == use(b[k]):
            verdict[k] = use(a[k])
        elif k in mine:
            verdict[k] = mine[k]["ผล"] == "ใช้ได้"
        else:
            need.append(k)
    agree = sum(use(a[k]) == use(b[k]) for k in secret)
    print(f"กรรมการเห็นตรงกัน {agree}/{len(secret)}")
    if need:
        print("ต้องตัดสินเอง (ใส่ใน ผมตัดสิน.json [{รหัส, ผล: ใช้ได้/ใช้ไม่ได้, เหตุผล}]):")
        for k in need:
            print(f"- {k} {secret[k]['ข่าว']} {TITLE[secret[k]['ข่าว']][:50]}\n    1: {a[k]}\n    2: {b[k]}")
        return
    ok = [k for k in secret if verdict[k]]
    print(f"ใบงานใช้ได้ {len(ok)}/{len(secret)} = {100 * len(ok) / max(1, len(secret)):.0f}%")
    for k in secret:
        n = secret[k]["ข่าว"]
        print(f"- {k} {n} {'ใช้ได้' if verdict[k] else 'ใช้ไม่ได้'} · เฉลยข่าว {'น่าทำ' if KEY[n] else 'ไม่ทำ'} · {TITLE[n][:50]}")
    (G / "ผล.json").write_text(json.dumps({k: {**secret[k], "ใช้ได้": v} for k, v in verdict.items()}, ensure_ascii=False, indent=1),
                                encoding="utf-8")


{"นับ": count_run, "ทำใบ": make_cards, "นับกรรมการ": count_judges}.get(mode, lambda: sys.exit(__doc__))()
