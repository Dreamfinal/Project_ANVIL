"""แผนแก้ลำต้น 3 ข้อ 6: เครื่องมือวัดประจำรอบ (อ่านฐานข้อมูลอย่างเดียว ไม่เรียก AI ไม่แตะแล็บ)

python ไล่ใบตก.py ตาราง <ชื่อรอบ> …              ตารางของที่โปรแกรมตัดและซ่อม (3.20) + หน้าเรื่องหลัก (นักค้น) ต่อรอบ
python ไล่ใบตก.py ไล่ <โฟลเดอร์กรรมการ> [<ชื่อรอบ> …]   ไล่ทุกใบที่ตัดสินว่าใช้ไม่ได้ ย้อนถึงกล่อง
  ใบที่ตก: หน้าเรื่องหลักดึงได้ไหม (นักค้นกี่ครั้ง) · ข้อ เกิดอะไรขึ้น ที่คนยกคำตอบมา / ที่โปรแกรมตัด / ที่ซ่อม / ที่ถึงคนเขียน
  แล้วเดาต้นเหตุตามลำดับ: หน้าเรื่องหลักหาย → ข้อเรื่องหลักถูกตัด → ไม่มีข้อเรื่องหลักเลย → ถึงคนเขียนแล้ว (ดูที่คนเขียนหรือกรรมการ)
  "เดา" เพราะโปรแกรมบอกได้แค่ว่าของหายตรงไหน ไม่ได้อ่านเนื้อ · ผมยังต้องอ่านใบที่ตกเองทุกใบ
ใช้ run.txt ของ ../ผล/รอบ<ชื่อ>/ (รหัสรอบ + ป้ายนำเข้า · แบบเดียวกับ นับลำต้น.py) · ผลพิมพ์ออกจอ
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
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]
EVENT = "เกิดอะไรขึ้น"


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def item(p, prefix):
    it = next((i for i in p["items"] if i["name"].split("/")[-1].startswith(prefix)), None)
    return json.loads(blob(it["sha256"])) if it else None


def news(p) -> str:
    return str(((p or {}).get("data") or {}).get("folder") or "").split("/")[0]


def round_files(rnd: str) -> dict:
    """{รหัสข่าว: {"แหล่ง": _แหล่งลำต้น ของผลค้นตัวสุดท้าย, "คัด": _ข้อเท็จจริงคัด ของ 3.20 ตัวสุดท้าย, "ค้น": ครั้งของนักค้น}}"""
    rid, _, label = (R / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").strip().partition(" ")
    tr = {x["trace"] for x in db.packets.find({"run_id": rid, "origin.box": {"$in": ["t_v2_in_w3", "t_w3_in_write"]},
                                               "origin.from.label": label}, {"trace": 1})}
    out = defaultdict(dict)
    for p in db.packets.find({"run_id": rid, "trace": {"$in": list(tr)}}).sort([("created_at", 1), ("_id", 1)]):
        box, port = p["origin"].get("box", ""), p["origin"].get("port", "")
        k = news(p)
        if box.startswith("b_v2w3_dig_") and port.endswith("_out"):
            out[k]["แหล่ง"] = item(p, "_แหล่งลำต้น-")
        elif box.startswith("b_v2w3_dig_") and port.endswith("_unconf"):
            out[k]["แหล่ง"] = item(p, "_แหล่งลำต้น-") or {"จอด": "นักค้น ยืนยันไม่ได้"}
        elif box == "b_v2w3_quote" and port == "p_v2w3_quote_out":
            out[k]["คัด"] = item(p, "_ข้อเท็จจริงคัด-")
        elif box == "b_v2w3_quote" and port.endswith("_unconf"):
            out[k]["คัด"] = {"จอด": "คนยกคำ ยืนยันไม่ได้", "ข้อเท็จจริง": [], "ตัดทิ้ง": [], "ซ่อมคำยก": []}
    if label.startswith("ชุดคนเขียน "):  # รอบวัดคนเขียนอย่างเดียว (วัดคนเขียน.py): แฟ้มนักค้นและคนยกคำอยู่ในชุดแช่แข็ง
        frozen = H.parent / "ชุดคนเขียน" / label.split()[1]
        for d in frozen.iterdir():
            J = lambda pre: next((json.loads(f.read_text(encoding="utf-8")) for f in d.glob(f"{pre}*.json")), None)  # noqa: E731
            out[d.name] = {"แหล่ง": J("_แหล่งลำต้น-"), "คัด": J("_ข้อเท็จจริงคัด-"), "ค้น": (J("_แหล่งลำต้น-") or {}).get("ครั้งที่", 1)}
        return out
    for j in db.jobs.find({"run_id": rid, "box": {"$regex": "^b_v2w3_dig_"}}):
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        pk = db.packets.find_one({"_id": pid}, {"data": 1, "trace": 1}) if pid else None
        if pk and pk.get("trace") in tr:
            out[news(pk)]["ค้น"] = max(out[news(pk)].get("ค้น", 0), int(j.get("attempt") or 1))
    return out


def main_of(reg) -> str:
    m = (reg or {}).get("หน้าเรื่องหลัก")
    if reg is None:
        return "ไม่มีแฟ้มนักค้น"
    if m is None:
        return "ไม่จด (กติการุ่นก่อนแก้ 3)"
    return f"{m.get('แหล่ง') or '-'} {m.get('ดึง')}" + (f" ({str(m.get('เหตุ'))[:80]})" if m.get("เหตุ") else "")


def table(rounds):
    for rnd in rounds:
        files = round_files(rnd)
        why, fixes, mains = Counter(), Counter(), Counter()
        n_fact = n_cut = 0
        for k, f in files.items():
            cut = f.get("คัด") or {}
            n_fact += len(cut.get("ข้อเท็จจริง") or [])
            for x in cut.get("ตัดทิ้ง") or []:
                n_cut += 1
                w = str(x.get("เหตุ"))
                w = w.split(":")[0] if w.startswith("คำยกไม่พบ") else w[:60]
                why[w] += 1
            for x in cut.get("ซ่อมคำยก") or []:
                fixes[x.get("แบบ")] += 1
            main = (f.get("แหล่ง") or {}).get("หน้าเรื่องหลัก") or {}
            mains[main.get("ดึง") or "ไม่จด"] += 1
            if f.get("ค้น", 1) > 1:
                mains[f"นักค้นตอบ {f['ค้น']} ครั้ง"] += 1
        print(f"\n## รอบ {rnd} · {len(files)} ข่าว · ข้อเท็จจริงถึงคนเขียน {n_fact} · โปรแกรมตัด {n_cut} · ซ่อม {sum(fixes.values())}")
        print("| ที่โปรแกรมตัด (3.20) | ข้อ |\n|---|---|")
        for w, n in why.most_common():
            print(f"| {w} | {n} |")
        print("| ที่โปรแกรมซ่อม (3.20) | ข้อ |\n|---|---|")
        for w, n in fixes.most_common():
            print(f"| {w} | {n} |")
        print(f"- หน้าเรื่องหลัก (นักค้น): {dict(mains)}")


def trace(folder, rounds):
    G = H.parent / folder
    res = json.loads((G / "ผล.json").read_text(encoding="utf-8"))
    bad = sorted(((v["รอบ"], v["ข่าว"], k) for k, v in res.items() if not v["ใช้ได้"] and (not rounds or v["รอบ"] in rounds)))
    cache = {}
    print(f"ใบที่ใช้ไม่ได้ {len(bad)} ใบ ({folder})\n")
    print("| ใบ | รอบ | ข่าว | หน้าเรื่องหลัก | นักค้น | ข้อจากแหล่งเกิดอะไรขึ้น: ตัด · ข้อเกิดอะไรขึ้นถึงคนเขียน (ซ่อม) | เดาต้นเหตุ |\n|---|---|---|---|---|---|---|")
    for rnd, k, rid in bad:
        if rnd not in cache:
            cache[rnd] = round_files(rnd)
        f = cache[rnd].get(k, {})
        reg, cut = f.get("แหล่ง"), f.get("คัด") or {}
        ev_srcs = {s for s, x in ((reg or {}).get("แหล่ง") or {}).items() if EVENT in (x.get("ใช้ตอบหัวข้อ") or [])}
        kept = [x for x in cut.get("ข้อเท็จจริง") or [] if x.get("หัวข้อ") == EVENT]
        cut_ev = [x for x in cut.get("ตัดทิ้ง") or [] if x.get("แหล่ง") in ev_srcs]
        fixed = [x for x in cut.get("ซ่อมคำยก") or [] if any(y["รหัส"] == x["รหัส"] for y in kept)]
        m = ((reg or {}).get("หน้าเรื่องหลัก") or {}).get("ดึง")
        guess = ("หน้าเรื่องหลักดึงไม่ได้ (นักค้นหาแทนไม่ได้)" if m == "ไม่ได้" else
                 "ไม่มีแฟ้ม (จอดก่อนถึงคนเขียน)" if not cut else
                 "ข้อเรื่องหลักถูกโปรแกรมตัด" if not kept and cut_ev else
                 "ไม่มีข้อเกิดอะไรขึ้นถึงคนเขียน (นักค้นหรือคนยกคำ)" if not kept else
                 "ถึงคนเขียนแล้ว: ดูคนเขียนหรือเอกสารข้างเคียง")
        print(f"| {rid} | {rnd} | {k} | {main_of(reg)} | {f.get('ค้น', '-')} ครั้ง | "
              f"ตัด {len(cut_ev)} · ถึง {len(kept)} (ซ่อม {len(fixed)}) | {guess} |")


args = [a for a in sys.argv[1:]]
if len(args) >= 2 and args[0] == "ตาราง":
    table(args[1:])
elif len(args) >= 2 and args[0] == "ไล่":
    trace(args[1], args[2:])
else:
    sys.exit(__doc__)
