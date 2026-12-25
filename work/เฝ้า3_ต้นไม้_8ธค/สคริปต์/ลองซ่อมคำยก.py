"""ลองย้อนหลัง (อ่านอย่างเดียว ไม่เรียก AI ไม่แตะแล็บ): ข้อเท็จจริงที่คนยกคำ (3.20) ตอบมาแล้วโปรแกรมตัดทิ้ง
ถ้าโปรแกรม "ซ่อมคำยก" แทนการตัด จะกู้ได้กี่ข้อ · ใช้คำตอบดิบของ 3.20 จาก log ของงานจริง 45 งาน (วัดรอบแก้ 1)
กับหน้าเว็บที่ดึงมาจริงใน ../ชุดคนเขียน/ (ชุดเดียวกับที่ AI เห็น)

python ลองซ่อมคำยก.py บัญชีรอบ1 บัญชีรอบ2 บัญชีรอบ3   → พิมพ์ตาราง (เก็บผลไว้ที่ ../ผล/ลองซ่อมคำยก.out.txt)

กติกาซ่อมที่ลอง (แผนแก้ลำต้น 3 · ทุกแบบ คำยกที่เก็บคือข้อความจริงจากหน้าเว็บ ไม่ใช่ข้อความของ AI):
  ก. คำยกตรงกับหน้าเว็บทุกตัว แต่ยาว 401–800 ตัวอักษร                         → เก็บ (เดิมตัด)
  ข. คำยกไม่ตรง แต่ (1) ต่างกันแค่เครื่องหมาย หรือ (2) AI ข้ามคำสั้น ๆ กลางท่อน (เจอในหน้าเว็บ ≥ 85% ตามลำดับ
     ตัวเลขครบ ส่วนที่ข้ามไม่มีคำปฏิเสธ) หรือ (3) มีท่อนสั้นเกินที่ไม่มีตัวเลข      → เปลี่ยนเป็นท่อนจริงจากหน้าเว็บ (เดิมตัด)
  ค. นอกนั้น = AI เรียบเรียงเองหรือไม่มีในหน้าเว็บ                               → ตัดเหมือนเดิม
"""
import difflib
import gzip
import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
R = H.parent / "ผล"
SET = H.parent / "ชุดคนเขียน"
RULES = H.parent.parent / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย" / "ลำต้นย่อย.rules.py"
# ตัวเทียบคำยกตัวจริงของกติกา (flat · quote_parts · quote_gap) ตัดมาจากไฟล์กติกา จะได้ไม่เพี้ยนจากของจริง
src = RULES.read_text(encoding="utf-8")
ns: dict = {"re": re}  # ส่วนที่ตัดมามี import ของตัวเอง (unicodedata difflib Counter)
exec(src[src.index("import unicodedata"):src.index("# ชื่อสำนักข่าวที่ห้ามไปถึงนักเขียน")], ns)
flat, quote_parts, quote_gap, QUOTE_MAX = ns["flat"], ns["quote_parts"], ns["quote_gap"], ns["QUOTE_MAX"]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
db = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def blob(sha):
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    assert hashlib.sha256(b).hexdigest() == sha
    return b


def page_text(p: Path) -> str:
    t = p.read_text(encoding="utf-8-sig", errors="replace")
    head, sep, rest = t.partition("\n\n")
    return rest if sep and re.match(r"^(Source|Document|URL):", head) else t


# ---- กติกาซ่อมคำยก: ตัวจริงจากไฟล์กติกา (ย้ายเข้าไฟล์กติกาแล้ว · แผนแก้ลำต้น 3 ส่วน 3ก) -----------------------------
LONG_MAX = ns["QUOTE_LONG_MAX"]
mend = ns["mend_quote"]


rows, by_news = [], defaultdict(lambda: {"เดิม": False, "ซ่อมแล้ว": False, "กู้": []})
tally, tally_event = Counter(), Counter()
for rnd in sys.argv[1:]:
    rid = (R / f"รอบ{rnd}" / "run.txt").read_text(encoding="utf-8").split()[0]
    for j in db.jobs.find({"run_id": rid, "box": "b_v2w3_quote", "status": "DONE"}):
        log = blob(j["logs"][-1]["sha256"]).decode("utf-8", "replace")
        m = re.search(r"ข่าว ([0-9a-f]{10}) → ", log)
        i = log.rfind('{"port":"ยกคำแล้ว"')
        if not m or i < 0:
            print(f"ข้าม {j['_id']} ({rnd}): หาคำตอบดิบใน log ไม่เจอ")
            continue
        code = m.group(1)
        ans, _ = json.JSONDecoder().raw_decode(log[i:])
        d = SET / rnd / code
        reg = json.loads((d / f"_แหล่งลำต้น-{code}.json").read_text(encoding="utf-8"))
        cutdoc = json.loads((d / f"_ข้อเท็จจริงคัด-{code}.json").read_text(encoding="utf-8"))
        shown = set(cutdoc.get("แหล่งที่แนบให้อ่าน") or [])
        raw = {k: [page_text(d / p) for p in x["ไฟล์ต้นฉบับ"]] for k, x in reg["แหล่ง"].items() if k in shown}
        key = (rnd, code)
        by_news[key]["เดิม"] = cutdoc["ด่านกลาง"]["ทาง ข"] == "ผ่าน"
        by_news[key]["ซ่อมแล้ว"] = by_news[key]["เดิม"]
        for x in ans["record"]["ข้อเท็จจริง"]:
            k, q, topic = str(x.get("แหล่ง")), str(x.get("คำยก") or ""), x.get("หัวข้อ")
            fixed = ""
            if k not in raw:
                kind = "อ้างแหล่งที่ไม่ได้แนบ"
            elif not quote_gap(q, raw[k]):
                kind = "ตรง" if len(q) <= QUOTE_MAX else "ก. ตรงแต่ยาว 401–800 เก็บ" if len(q) <= LONG_MAX else "ตรงแต่ยาวเกิน 800 ตัด"
            else:
                fixed, how = mend(q, raw[k])
                if fixed and quote_gap(fixed, raw[k]):
                    fixed, how = "", "ซ่อมแล้วยังไม่ตรง (ไม่ควรเกิด)"
                if fixed and len(fixed) > LONG_MAX:
                    fixed, how = "", "ซ่อมแล้วยาวเกิน 800"
                kind = f"ข. ซ่อมได้: {how}" if fixed else f"ค. ตัดเหมือนเดิม: {how}"
                rows.append((rnd, code, x.get("รหัส"), topic, k, kind, q, fixed))
            tally[kind] += 1
            if topic == "เกิดอะไรขึ้น":
                tally_event[kind] += 1
                if kind[:2] in ("ก.", "ข."):
                    by_news[key]["กู้"].append(f"{x.get('รหัส')} {kind[:2]}")
                    by_news[key]["ซ่อมแล้ว"] = True

print(f"งานคนยกคำ {len(by_news)} งาน · ข้อเท็จจริงที่ AI ตอบ {sum(tally.values())} ข้อ\n")
print("| ผลตรวจคำยก | ทุกหัวข้อ | เฉพาะข้อ เกิดอะไรขึ้น |\n|---|---|---|")
for k in sorted(tally):
    print(f"| {k} | {tally[k]} | {tally_event.get(k, 0)} |")
was = sum(v["เดิม"] for v in by_news.values())
now = sum(v["ซ่อมแล้ว"] for v in by_news.values())
print(f"\nงานที่มีข้อ เกิดอะไรขึ้น ผ่านถึงมือคนเขียน: เดิม {was}/{len(by_news)} → ถ้าซ่อม {now}/{len(by_news)}")
for (rnd, code), v in sorted(by_news.items()):
    if v["กู้"]:
        print(f"  {rnd} {code}: เดิม {'มี' if v['เดิม'] else 'ไม่มี'}ข้อเกิดอะไรขึ้น · กู้ได้ {', '.join(v['กู้'])}")
print("\nข้อที่คำยกไม่ตรงทุกข้อ (คำยกของ AI → คำยกหลังซ่อม):")
for r in rows:
    print(f"- {r[0]} {r[1]} {r[2]} [{r[3]}] {r[4]} · {r[5]}\n    AI  : {' '.join(r[6].split())[:330]}" + (f"\n    ซ่อม: {r[7][:420]}" if r[7] else ""))
