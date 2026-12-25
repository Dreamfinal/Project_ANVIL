"""ต้นแบบชี้หลักฐาน รอบ 2 · ตัวกรอง (0ก) + วัดหลักฐานรอด (ไม่เรียก AI)

ตัวเลือกของ (ใบ · รายการตัวเลข · บทบาท) = ทุก (บรรทัด, ตัวเลข) ในหน้าของใบนั้นที่ **ตัวอ่านรับ** เมื่อชี้ด้วยบทบาทนั้น
และสินทรัพย์ของรายการ (หาในบรรทัด หัวตาราง หรือชื่อหน้า) และวันที่ตัวอ่านได้อยู่ในช่วง [วันข่าว − 2, วันตัด]
· ตารางที่มีหลายแถวต่อวัน เหลือแถวแรกที่เจอของแต่ละวัน · นับเป็นจำนวนบรรทัด
บทบาทที่นับ = บทบาทในเฉลย (ชุดพัฒนา + ชุดทดสอบ) ของข่าวนั้น + ราคา ณ เวลา (ไม่ใช้ค่าในเฉลย ใช้แค่ชื่อบทบาท)

python นับตัวเลือก2.py [ทดสอบ]     ไม่ใส่ = วัดหลักฐานรอดกับชุดพัฒนาอย่างเดียว · ทดสอบ = ชุดพัฒนา + ชุดทดสอบ (หลังแช่ตัวอ่านแล้วเท่านั้น)
"""
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import ตัวอ่าน as R  # noqa: E402

W = H.parent
ROOT = W / "ชุดคนเขียน"
CUT = date(2026, 12, 8)
LIST = json.loads((W / "ชุดแช่แข็ง_ลำต้น" / "_รายการ.json").read_text(encoding="utf-8"))
CLS = json.loads((H / "0ข_แยกประเภท.json").read_text(encoding="utf-8"))["ท่อน"]
TEST = "ทดสอบ" in sys.argv[1:]
KEYS = json.loads((H / "0ค_เฉลยมือ.json").read_text(encoding="utf-8"))
ALLKEYS = KEYS + json.loads((H / "0ค_เฉลยทดสอบ.json").read_text(encoding="utf-8"))
src = (H / "ลองตัวอ่าน.py").read_text(encoding="utf-8")
ORDER = eval(src.split("ORDER = ", 1)[1].split("\n\n", 1)[0])  # ตัวแปลงบทบาทในเฉลย → บทบาทชุดปิด (ตัวเดียวกับ ลองตัวอ่าน.py)
role_of = lambda t: next((r for w, r in ORDER if w in t), "ค่า")  # noqa: E731
ROLES = defaultdict(lambda: {"ราคา ณ เวลา"})
for k in ALLKEYS:
    if k["ผล"] == "อ่าน":
        ROLES[k["ข่าว"]].add(role_of(k["บทบาท"]))


def news_date(code, rnd):
    t = (ROOT / f"บัญชีรอบ{rnd}" / code / f"ใบงาน-{code}.md").read_text(encoding="utf-8")
    m = re.search(r"วันที่ข่าว:\s*(.+)", t)
    ds = R.dates_in(m.group(1), 2026) if m else []
    return ds[0] if ds else None


def seq_of(pg, i):
    """ลำดับของแถวในตารางประกาศหลายครั้งต่อวัน: เวลา HH:MM ในแถว หรือเลขครั้งที่ในป้ายแถว · ไม่มี = None (ไม่ใช่ตารางประกาศหลายครั้ง)"""
    cs = pg.cells(i)
    t = [c for c in cs[1:] if re.fullmatch(r"\d{1,2}[:.]\d{2}(?:\s*น\.)?", c)]
    if t:
        return float(t[0].replace(":", ".").split()[0])
    m = re.fullmatch(r".*\((\d+)\)\s*", cs[0]) or re.fullmatch(r"\s*(\d+)\s*", cs[0])
    return float(m.group(1)) if m else None


def cands(pg, rel, words, role, lo, hi):
    out, groups = set(), {}
    R.ROLE["ค่า"] = [""]
    for i, line in enumerate(pg.lines, 1):
        if i <= 8 and line.startswith(("Source:", "Document:", "Published:", "URL:", "Retrieved:", "Note:", "แหล่ง:")):
            continue
        fixed = R.LABEL_GLUE.sub(r"\1 \2", R.TIME_GLUE.sub(r"\1 \2", line))
        for m in R.NUM.finditer(fixed):
            v = m.group()
            if R.num(v) < 1 and "." not in v:
                continue
            r = R.read({"หน้า": rel, "บรรทัด": i, "ค่า": v, "บทบาท": role, "สินทรัพย์": words, "วัน": None}, ROOT, pg)
            if not r["รับ"]:
                continue
            d = date.fromisoformat(r["วัน"])
            if not lo <= d <= hi:
                continue
            sq = seq_of(pg, i) if pg.table_of(i) is not None else None
            if sq is not None:  # ตารางประกาศหลายครั้งต่อวัน: เก็บแถวล่าสุด (เวลาหรือครั้งที่มากสุด) ของแต่ละวัน
                key = (pg.top, d)
                if key not in groups or sq > groups[key][0]:
                    groups[key] = (sq, i)
            else:
                out.add(i)
            break
    return out | {i for _, i in groups.values()}


counts, cand = [], {}
for x in LIST:
    nd = news_date(x["ข่าว"], x["รอบ"])
    lo = (nd - timedelta(days=2)) if nd else date(2026, 11, 1)
    pages = {f.name: R.Page(f) for f in sorted((ROOT / f"บัญชีรอบ{x['รอบ']}" / x["ข่าว"] / "ต้นฉบับ").glob("*.md"))}
    items = [it for c in CLS if c["ข่าว"] == x["ข่าว"] for it in c["ตัวเลข"]]
    seen_items = {}
    for it in items:
        seen_items.setdefault(tuple(it["คำหา"]), it)
    for words, it in seen_items.items():
        for role in sorted(ROLES[x["ข่าว"]]):
            n = 0
            for name, pg in pages.items():
                rel = f"บัญชีรอบ{x['รอบ']}/{x['ข่าว']}/ต้นฉบับ/{name}"
                c = cands(pg, rel, list(words), role, lo, CUT)
                cand.setdefault((x["รอบ"], x["ข่าว"], name, role), set()).update(c)
                n += len(c)
            counts.append((x["รอบ"], x["ข่าว"], it["ค่า"], role, n))
ns = [c[-1] for c in counts]
print(f"(ใบ · รายการ · บทบาท) = {len(ns)} · ≤15 ตัวเลือก {sum(n <= 15 for n in ns) / len(ns):.0%} (เส้น ≥ 80%) · เกิน 50: {sum(n > 50 for n in ns)} (เส้น 0)")
print(f"การกระจาย: 0={sum(n == 0 for n in ns)} · 1–5={sum(1 <= n <= 5 for n in ns)} · 6–15={sum(6 <= n <= 15 for n in ns)} · "
      f"16–50={sum(16 <= n <= 50 for n in ns)} · >50={sum(n > 50 for n in ns)}")
for c in sorted(counts, key=lambda c: -c[-1])[:8]:
    print("  มากสุด:", c)
use = ALLKEYS if TEST else KEYS
need = [k for k in use if k["ผล"] == "อ่าน"]
keep = [k for k in need if k["บรรทัด"] in cand.get((k["รอบ"], k["ข่าว"], k["หน้า"], role_of(k["บทบาท"])), set())]
print(f"หลักฐานรอด ({'ชุดพัฒนา + ชุดทดสอบ' if TEST else 'ชุดพัฒนา'}): {len(keep)}/{len(need)} = {len(keep) / len(need):.1%} (เส้น ≥ 95% · นับทุกค่า 'อ่าน' ตามที่ล็อก)")


def in_window(k):
    m = re.match(r"(20\d\d-\d\d-\d\d)", k["เมื่อ"] or "")
    nd = news_date(k["ข่าว"], k["รอบ"])
    return not m or not nd or (nd - timedelta(days=2)) <= date.fromisoformat(m.group(1)) <= CUT


nw = [k for k in need if in_window(k)]
print(f"  (ดูประกอบ ไม่ใช่เส้น: นับเฉพาะค่าที่วันอยู่ในช่วงคำถาม {sum(k in keep for k in nw)}/{len(nw)} = {sum(k in keep for k in nw) / len(nw):.1%})")
for k in need:
    if k not in keep:
        print("  หาย:", k["รอบ"], k["ข่าว"][:4], k["หน้า"][:34], k["บรรทัด"], k["ค่า"], k["บทบาท"], "→", role_of(k["บทบาท"]))
(H / ("0ก_รอบ2_ผล" + ("_ทดสอบ" if TEST else "") + ".json")).write_text(
    json.dumps([dict(รอบ=a, ข่าว=b, ค่า=c, บทบาท=d, ตัวเลือก=e) for a, b, c, d, e in counts], ensure_ascii=False, indent=0), encoding="utf-8")
