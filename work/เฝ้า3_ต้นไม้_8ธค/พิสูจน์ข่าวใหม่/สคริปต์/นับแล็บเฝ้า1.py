"""พิสูจน์ข่าวใหม่: นับผลแล็บเฝ้า 1 (รุ่น 2.7) ของชุดหนึ่ง เทียบเฉลยที่แช่ไว้ก่อนรัน (10 ธ.ค. 2569)

ลอกการนับจาก work/เฝ้า1_ด่านประตู_6ธค/แล็บ/นับ147.py · ต่างกัน 2 อย่าง (ล็อกไว้ใน ล็อกกติกา_ขั้น0.md ข้อ ง ก่อนรัน):
  1. เฉลย = กรรมการ A กับ B (4 ไฟล์ต่อตัว) เห็นตรงกันว่า ทำ (ทำก่อน/ทำได้) หรือ ไม่ทำ
     → ข้อที่เห็นต่างใช้ กรรมการ/ผมตัดสิน.json → นโยบายคุณTop (ชนิดข่าว 6 แบบ 7 ธ.ค.) ชนะทุกข้อ
  2. ข่าวเรื่องเดียวกันในชุด (กรรมการ/กลุ่มเรื่องเดียวกัน.json · ผมจับคู่ก่อนรัน) นับเป็นข่าวเดียว:
     เฉลย "ทำ" → ถูกเมื่อส่งต่ออย่างน้อย 1 ข่าวในกลุ่ม · เฉลย "ไม่ทำ" → ถูกเมื่อไม่ส่งเลย
     รายงานคู่กับการนับแบบโปรแกรมล้วน (รายข่าว · "ซ้ำ" = ไม่ส่ง) ทุกครั้ง
ส่งต่อ = คิวก + คิวข + คิวรอ (ทุกคิวเข้าตู้) · แบบเข้ม = คิวก + คิวข

  python นับแล็บเฝ้า1.py ชุด1 เฉลย    ตรวจกรรมการครบ แล้วเซฟ กรรมการ/เฉลย.json (แช่ก่อนรัน)
  python นับแล็บเฝ้า1.py ชุด1          นับผลรอบใน เฝ้า1/run.txt เทียบ เฉลย.json ที่แช่แล้ว
"""
import json
import sys
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
J = (lambda p: json.loads(p.read_text(encoding="utf-8")))  # noqa: E731
VERDICTS = {"ทำก่อน", "ทำได้", "ไม่ทำ"}
EXIT = {"p_v2w1_41_park": "พัก", "p_v2w1_41c_dup": "ซ้ำ", "p_v2w1_41c_park": "พัก",
        "p_nv_a": "คิวก", "p_nv_b": "คิวข", "p_nv_w": "คิวรอ", "p_nv_cut": "ทิ้ง", "p_nv_park": "พัก"}
BOXES = ("b_v2w1_41", "b_v2w1_41c", "b_v2w1_41b")
SEND, STRICT = {"คิวก", "คิวข", "คิวรอ"}, {"คิวก", "คิวข"}

batch = sys.argv[1] if len(sys.argv) > 1 else sys.exit(__doc__)
S = H.parent / batch
K = S / "กรรมการ"
PIECES = {p["รหัส"]: p for p in J(S / "pieces.json") if not p.get("ตัดเพราะ")}
TITLE = {k: p["data"]["values"]["title"] for k, p in PIECES.items()}


def judge(name):
    out = {}
    for f in sorted(K.glob(f"{name}-*.json")):
        for x in J(f):
            assert x["รหัส"] not in out, f"{f.name}: รหัส {x['รหัส']} ซ้ำ"
            assert x["ผล"] in VERDICTS, f"{f.name}: {x['รหัส']} ผล {x['ผล']!r}"
            out[x["รหัส"]] = x["ผล"]
    assert set(out) == set(PIECES), f"กรรมการ {name} ไม่ครบ: ขาด {sorted(set(PIECES) - set(out))} เกิน {sorted(set(out) - set(PIECES))}"
    return out


def make_key():
    a, b = judge("A"), judge("B")
    mine_rows = J(K / "ผมตัดสิน.json") if (K / "ผมตัดสิน.json").exists() else []
    for x in mine_rows:  # ผมตัดสินได้แค่ 2 กรณี: กรรมการเห็นต่าง หรือทำให้กลุ่มเรื่องเดียวกันมีเฉลยเดียว
        assert x["ผล"] in VERDICTS
        assert (a[x["รหัส"]] != "ไม่ทำ") != (b[x["รหัส"]] != "ไม่ทำ") or x.get("เพราะ") == "กลุ่ม", f"{x['รหัส']}: กรรมการตรงกัน ผมตัดสินทับไม่ได้"
    mine = {x["รหัส"]: x["ผล"] for x in mine_rows}
    pol = {x["รหัส"]: x["ผล"] for x in J(K / "นโยบายคุณTop.json")["ข่าว"]} if (K / "นโยบายคุณTop.json").exists() else {}
    key, why = {}, {}
    for k in PIECES:
        if k in pol:
            key[k], why[k] = pol[k] != "ไม่ทำ", "นโยบาย"
        elif k in mine:  # ข้อที่กรรมการเห็นต่าง หรือข่าวในกลุ่มเรื่องเดียวกันที่เฉลยไม่ตรงกัน (ผมตัดสิน.json บอก "เพราะ")
            key[k], why[k] = mine[k] != "ไม่ทำ", "ผมตัดสิน"
        elif (a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ"):
            key[k], why[k] = a[k] != "ไม่ทำ", "กรรมการตรงกัน"
    left = [k for k in PIECES if k not in key]
    assert not left, f"กรรมการเห็นต่างแต่ยังไม่ได้ตัดสิน {len(left)} ข่าว: {left}"
    groups = J(K / "กลุ่มเรื่องเดียวกัน.json")["กลุ่ม"] if (K / "กลุ่มเรื่องเดียวกัน.json").exists() else []
    for g in groups:
        assert all(k in PIECES for k in g["รหัส"]), f"กลุ่ม {g} มีรหัสนอกชุด"
        assert len({key[k] for k in g["รหัส"]}) == 1, f"กลุ่ม {g['รหัส']} เฉลยไม่ตรงกันในกลุ่ม ต้องตัดสินให้ตรงกันก่อนแช่"
    agree = sum((a[k] != "ไม่ทำ") == (b[k] != "ไม่ทำ") for k in PIECES)
    return a, b, key, why, groups, agree


def news_of_packet(p, by_url):
    f = (p.get("data") or {}).get("folder")
    if f in PIECES:
        return f
    return by_url.get((((p.get("data") or {}).get("values") or {}).get("url")), "?")


def round_result(db, rid):
    by_url = {x["data"]["values"]["url"]: k for k, x in PIECES.items()}
    res, tok = {}, Counter()
    for p in db.packets.find({"run_id": rid, "origin.box": {"$in": list(BOXES)}}, {"data": 1, "origin": 1, "created_at": 1}) \
            .sort([("created_at", 1), ("_id", 1)]):
        port = p["origin"].get("port")
        if port in EXIT:
            res[news_of_packet(p, by_url)] = EXIT[port]
    jobs = list(db.jobs.find({"run_id": rid}))
    for j in jobs:
        tok["ทั้งรอบ"] += int((j.get("metrics") or {}).get("tokens") or 0)
        if j.get("box") not in BOXES:
            continue
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        p = db.packets.find_one({"_id": pid}, {"data": 1}) if pid else None
        k = news_of_packet(p or {}, by_url)
        if j["status"] in ("DEAD", "FAILED"):
            res.setdefault(k, "พัก")
    for k in PIECES:
        res.setdefault(k, "ยังไม่จบ")
    return res, tok, jobs


a, b, key, why, groups, agree = make_key()
mode = sys.argv[2] if len(sys.argv) > 2 else ""
if mode == "เฉลย":
    out = K / "เฉลย.json"
    if out.exists():
        sys.exit(f"เฉลยแช่ไว้แล้วที่ {out} · ห้ามทำใหม่")
    out.write_text(json.dumps({"ข่าว": {k: key[k] for k in sorted(key)}, "มาจาก": {k: why[k] for k in sorted(why)},
                               "กลุ่มเรื่องเดียวกัน": [g["รหัส"] for g in groups]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"กรรมการเห็นตรงกัน {agree}/{len(PIECES)} · มาจาก {dict(Counter(why.values()))}")
    print(f"เฉลย {len(key)} ข่าว: น่าทำ {sum(key.values())} · ไม่ทำ {len(key) - sum(key.values())} · กลุ่มเรื่องเดียวกัน {len(groups)}")
    print("เซฟ", out)
    sys.exit()

frozen = J(K / "เฉลย.json")
assert frozen["ข่าว"] == {k: key[k] for k in sorted(key)}, "ไฟล์กรรมการเปลี่ยนหลังแช่เฉลย"
rid = (S / "เฝ้า1" / "run.txt").read_text(encoding="utf-8").strip()
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บผัง เฝ้า 1"})["db"]]
res, tok, jobs = round_result(db, rid)
(S / "เฝ้า1" / "ผล.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
t0 = min(j["created_at"] for j in jobs)
t1 = max(j.get("finished_at") or j.get("updated_at") or j["created_at"] for j in jobs)
print(f"รอบ {rid} · ไปจบที่: {dict(Counter(res.values()))} · token ทั้งรอบ {tok['ทั้งรอบ']:,} · "
      f"งาน {len(jobs)} ({dict(Counter(j['status'] for j in jobs))}) · ราว {(t1 - t0).total_seconds() / 60:.1f} นาที")
print(f"กรรมการเห็นตรงกัน {agree}/{len(PIECES)} · เฉลยน่าทำ {sum(key.values())} · ไม่ทำ {len(key) - sum(key.values())}")

# หน่วยนับ: ข่าวเดี่ยว 1 หน่วย · กลุ่มเรื่องเดียวกัน 1 หน่วย
in_group = {k for g in groups for k in g["รหัส"]}
units = [[k] for k in PIECES if k not in in_group] + [g["รหัส"] for g in groups]
for name, sent in (("ส่งต่อ (ก+ข+รอ)", SEND), ("แบบเข้ม (ก+ข)", STRICT)):
    done = [u for u in units if all(res[k] != "ยังไม่จบ" for k in u)]
    right = sum(any(res[k] in sent for k in u) == key[u[0]] for u in done)
    good = [u for u in done if key[u[0]]]
    kept = sum(any(res[k] in sent for k in u) for u in good)
    wrong_send = sum(any(res[k] in sent for k in u) for u in done if not key[u[0]])
    print(f"- {name} · นับกลุ่มเป็นข่าวเดียว: ถูก {right}/{len(done)} ({100 * right / max(1, len(done)):.0f}%) · "
          f"ของดีเก็บได้ {kept}/{len(good)} ({100 * kept / max(1, len(good)):.0f}%) · ส่งพลาด {wrong_send}")
    for g in groups:  # ตัวเลขข้างเคียง (ประกาศไว้ในไฟล์กลุ่มก่อนรัน): นับกลุ่มนี้เป็น "ทำ" · ไม่ใช้ตัดสินผ่าน
        if g.get("ตัวเลขข้างเคียง") and not key[g["รหัส"][0]]:
            alt = {**key, **{k: True for k in g["รหัส"]}}
            r2 = sum(any(res[k] in sent for k in u) == alt[u[0]] for u in done)
            g2 = [u for u in done if alt[u[0]]]
            k2 = sum(any(res[k] in sent for k in u) for u in g2)
            print(f"  ข้างเคียง (นับ {g['รหัส'][0]}… เป็น ทำ): ถูก {r2}/{len(done)} ({100 * r2 / max(1, len(done)):.0f}%) · "
                  f"ของดีเก็บได้ {k2}/{len(g2)} ({100 * k2 / max(1, len(g2)):.0f}%)")
    ids = [k for k in PIECES if res[k] != "ยังไม่จบ"]
    right = sum((res[k] in sent) == key[k] for k in ids)
    good = [k for k in ids if key[k]]
    print(f"  {name} · โปรแกรมล้วนรายข่าว: ถูก {right}/{len(ids)} ({100 * right / max(1, len(ids)):.0f}%) · "
          f"ของดีเก็บได้ {sum(res[k] in sent for k in good)}/{len(good)}")
print("\n| รหัส | หัวข่าว | A | B | เฉลย | มาจาก | ผล | ถูก |")
print("|---|---|---|---|---|---|---|---|")
for k in sorted(PIECES, key=lambda k: (not key[k], k)):
    ok = "" if res[k] == "ยังไม่จบ" else ("✓" if (res[k] in SEND) == key[k] else "✗")
    print(f"| {k} | {TITLE[k][:50]} | {a[k]} | {b[k]} | {'ทำ' if key[k] else 'ไม่ทำ'} | {why[k]} | {res[k]} | {ok} |")
