"""นับผลชุด 147 ของแล็บผัง เฝ้า 1 เทียบกรรมการภายนอก 2 ตัว (7 ธ.ค. 2569)

แต่ละข่าวไปจบที่ไหนในรอบนั้น อ่านจากงานของกล่องในฐานข้อมูลแล็บ (อ่านอย่างเดียว):
  4.1ก พัง/พักงาน → "พัก" · 4.1ค ส่งทางซ้ำ → "ซ้ำ" · 4.1ข ส่งทาง คิวก/คิวข/คิวรอ/ทิ้ง/พักงาน
เฉลย = ข่าวที่กรรมการ A กับ B เห็นตรงกันว่า ทำ (ทำก่อน/ทำได้) หรือ ไม่ทำ · ข่าวที่เห็นต่าง ผมตัดสินเองใน กรรมการ/ผมตัดสิน.json (ถ้ามี)
นับ 2 แบบ: ส่งต่อ = คิวก+คิวข+คิวรอ (ทุกคิวเข้าตู้) · ส่งต่อแบบเข้ม = คิวก+คิวข
ข่าวที่ถูกตัดเป็น "ซ้ำ" นับถูกถ้าข่าวพี่น้องเรื่องเดียวกันถูกส่งต่อ (ดูรายชื่อในตาราง ซ้ำ ท้ายรายงาน)

รัน: cd work/เฝ้า1_ด่านประตู_6ธค/แล็บ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe นับ147.py <รอบ> [<รอบ> …]
"""
import gzip
import json
import sys
import urllib.request
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
S = H / "ชุด147"
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บผัง เฝ้า 1"})["db"]]
PIECES = {p["รหัส"]: p for p in J(S / "pieces.json")}
TITLE = {k: p["data"]["values"]["title"] for k, p in PIECES.items()}


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf-8", "replace")


# ทางออกของ 3 กล่อง (รหัสทางในผังแล็บ) → ผล · ทางที่ไม่อยู่ในนี้ = ยังเดินต่อในสาย
EXIT = {"p_v2w1_41_park": "พัก", "p_v2w1_41c_dup": "ซ้ำ", "p_v2w1_41c_park": "พัก",
        "p_nv_a": "คิวก", "p_nv_b": "คิวข", "p_nv_w": "คิวรอ", "p_nv_cut": "ทิ้ง", "p_nv_park": "พัก"}
BOXES = ("b_v2w1_41", "b_v2w1_41c", "b_v2w1_41b")


def news_of_packet(p):
    f = (p.get("data") or {}).get("folder")
    if f in PIECES:
        return f
    url = ((p.get("data") or {}).get("values") or {}).get("url")
    return next((k for k, x in PIECES.items() if x["data"]["values"]["url"] == url), "?")


def round_result(rid):
    """ข่าวไปจบที่ไหน: อ่านชิ้นที่ 3 กล่องทำออกมา (origin.port) · งานที่ตาย = พัก · ยังไม่มีชิ้นออก = ยังไม่จบ
    เรียงชิ้นตามเวลาที่ทำ: ชิ้นหลังชนะ (รุ่น 2.7 ขึ้นไป 4.1ค อยู่หลัง 4.1ข · ข่าวที่ได้คิวแล้วแต่ 4.1ค ตัดซ้ำหรือพักงาน = ซ้ำ/พัก)"""
    res, tok = {}, Counter()
    for p in db.packets.find({"run_id": rid, "origin.box": {"$in": list(BOXES)}}, {"data": 1, "origin": 1, "created_at": 1}) \
            .sort([("created_at", 1), ("_id", 1)]):
        k, port = news_of_packet(p), p["origin"].get("port")
        if port in EXIT:
            res[k] = EXIT[port]
    jobs = list(db.jobs.find({"run_id": rid, "box": {"$in": list(BOXES)}}))
    for j in jobs:
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        p = db.packets.find_one({"_id": pid}, {"data": 1}) if pid else None
        k = news_of_packet(p or {})
        tok[k] += int((j.get("metrics") or {}).get("tokens") or 0)
        if j["status"] in ("DEAD", "FAILED"):
            res.setdefault(k, "พัก")
    for k in PIECES:
        res.setdefault(k, "ยังไม่จบ")
    return res, tok, jobs


def key():
    a = {x["รหัส"]: x["ผล"] for i in (1, 2, 3) for x in J(S / "กรรมการ" / f"A-{i}.json")}
    b = {x["รหัส"]: x["ผล"] for i in (1, 2, 3) for x in J(S / "กรรมการ" / f"B-{i}.json")}
    assert set(a) == set(b) == set(PIECES), f"กรรมการไม่ครบ A {len(a)} B {len(b)}"
    mine = {x["รหัส"]: x["ผล"] for x in J(S / "กรรมการ" / "ผมตัดสิน.json")} if (S / "กรรมการ" / "ผมตัดสิน.json").exists() else {}
    ans = {}
    for k in PIECES:
        if (a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ"):
            ans[k] = a[k] != "ไม่ทำ"
        elif k in mine:
            ans[k] = mine[k] != "ไม่ทำ"
    pol = S / "กรรมการ" / "นโยบายคุณTop.json"  # คุณTop ตัดสินชนิดข่าว (7 ธ.ค.) ชนะเฉลยกรรมการ
    if pol.exists():
        for x in J(pol)["ข่าว"]:
            ans[x["รหัส"]] = x["ผล"] != "ไม่ทำ"
    return a, b, ans


rounds = sys.argv[1:]
a, b, ans = key()
agree = sum((a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ") for k in PIECES)
print(f"กรรมการเห็นตรงกัน {agree}/{len(PIECES)} · มีเฉลย {len(ans)} ข่าว (น่าทำ {sum(ans.values())} · ไม่ทำ {len(ans) - sum(ans.values())})")
SEND, STRICT = {"คิวก", "คิวข", "คิวรอ"}, {"คิวก", "คิวข"}
table = {}
for rnd in rounds:
    rid = (S / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").strip()
    res, tok, jobs = round_result(rid)
    table[rnd] = res
    (S / f"รอบ{rnd}" / "ผล.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n## รอบ {rnd} ({rid}) · ไปจบที่: {dict(Counter(res.values()))} · token {sum(tok.values()):,}")
    # ข่าวที่ถูกตัดเป็นซ้ำ: ถือว่าส่งต่อ ถ้าเรื่องเดียวกันมีข่าวอื่นถูกส่งต่อ (ดูด้วยตา · ตารางท้าย) · ที่นี่นับเป็น "ไม่ส่ง"
    for name, sent in (("ส่งต่อ (ก+ข+รอ)", SEND), ("ส่งต่อแบบเข้ม (ก+ข)", STRICT)):
        for label, ids in (("ทั้งหมด", list(ans)), ("เฉพาะข่าวใหม่ 63", [k for k in ans if not PIECES[k]["ใช้แล้ว"]])):
            done = [k for k in ids if res[k] not in ("ยังไม่จบ",)]
            right = sum((res[k] in sent) == ans[k] for k in done)
            good = [k for k in done if ans[k]]
            kept = [k for k in done if res[k] in sent]
            print(f"- {name} · {label}: ถูก {right}/{len(done)} ({100 * right / max(1, len(done)):.0f}%) · "
                  f"ส่ง {len(kept)} (ไม่น่าทำ {sum(not ans[k] for k in kept)}) · ของดีเก็บได้ {sum(res[k] in sent for k in good)}/{len(good)}")
if len(rounds) > 1:
    same = sum(len({table[r][k] for r in rounds}) == 1 for k in PIECES)
    print(f"\nผลเหมือนกันทุกรอบ {same}/{len(PIECES)} ข่าว")
last = table[rounds[-1]] if rounds else {}
print("\n| รหัส | หัวข่าว | ใหม่ | A | B | เฉลย | " + " | ".join(f"รอบ {r}" for r in rounds) + " | ถูก |")
print("|---|---|---|---|---|---|" + "---|" * len(rounds) + "---|")
for k in sorted(PIECES, key=lambda k: (ans.get(k) is None, not ans.get(k, False), k)):
    t = ans.get(k)
    ok = "" if t is None or last.get(k) == "ยังไม่จบ" else ("✓" if (last.get(k) in SEND) == t else "✗")
    print(f"| {k} | {TITLE[k][:50]} | {'' if PIECES[k]['ใช้แล้ว'] else 'ใหม่'} | {a[k]} | {b[k]} | "
          f"{'—' if t is None else ('ทำ' if t else 'ไม่ทำ')} | " + " | ".join(table[r][k] for r in rounds) + f" | {ok} |")
