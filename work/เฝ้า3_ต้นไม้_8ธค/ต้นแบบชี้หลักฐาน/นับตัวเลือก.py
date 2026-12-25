"""ขั้น 0ก: หลังโปรแกรมกรอง เหลือแถว/ประโยคให้ผู้ชี้เลือกกี่ตัว ต่อรายการตัวเลข ต่อใบ (ไม่เรียก AI)

ตัวกรอง (ทั่วไป ไม่มีชื่อเว็บหรือค่าที่คาด):
  1. บรรทัดที่มีตัวเลข (แถวตารางที่ไม่ใช่หัว หรือบรรทัดข้อความ) · ตัดบรรทัดหัวหน้า (Source/URL/Note …)
  2. มีคำหาของรายการ (จาก 0ข · ในงานจริงมาจากคำถามปิดข้อแรก) ในบรรทัด · แถวตารางนับคำในหัวตาราง/ชื่อตารางด้วย
  3. วันของบรรทัด (ป้ายแถว > บรรทัด > วันที่ของหน้า) อยู่ในช่วง [วันข่าว − 2 วัน, วันตัด] · หาวันไม่ได้ = ไม่ตัด (นับเป็นตัวเลือก)
  4. ตารางที่มีหลายแถวต่อวัน (ประกาศหลายครั้ง) เหลือแถวล่าสุดของแต่ละวัน
  (รอบ 2 หลังครั้งแรกไม่ผ่าน · ครั้งแรกเก็บที่ 0ก_ผล_ครั้งแรก.json)
  5. ตัดบรรทัดตัวชี้วัดทางเทคนิค (RSI MACD ATR ค่าเฉลี่ย แนวรับ/แนวต้าน ปริมาณ)
  6. ขนาดตัวเลข: ถ้าใบงานมีตัวเลขของสินทรัพย์นี้ (บรรทัดใบงานที่มีคำหา) ให้เหลือบรรทัดที่มีตัวเลขในช่วง 0.75–1.33 เท่าของตัวเลขนั้น
เส้นผ่าน (ล็อกในแผน): รายการที่เหลือ ≤ 15 ตัวเลือก อย่างน้อย 80% · ไม่มีรายการเกิน 50

python นับตัวเลือก.py
"""
import json
import re
import sys
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
import ตัวอ่าน as R  # noqa: E402

W = H.parent
CUT = date(2026, 12, 8)
LIST = json.loads((W / "ชุดแช่แข็ง_ลำต้น" / "_รายการ.json").read_text(encoding="utf-8"))
CLS = json.loads((H / "0ข_แยกประเภท.json").read_text(encoding="utf-8"))["ท่อน"]
META = ("Source:", "Document:", "Published:", "URL:", "Retrieved:", "Note:", "แหล่ง:")


def news_date(code: str, rnd: int):
    t = (W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}" / code / f"ใบงาน-{code}.md").read_text(encoding="utf-8")
    m = re.search(r"วันที่ข่าว:\s*(.+)", t)
    ds = R.dates_in(m.group(1), 2026) if m else []
    return ds[0] if ds else None


TECH = ["rsi", "macd", "atr", "histogram", "moving average", "20-period", "sma", "ema", "pivot", "support", "resistance",
        "แนวรับ", "แนวต้าน", "volume", "ปริมาณซื้อขาย"]


def anchors(code: str, rnd: int, words: list) -> list:
    t = (W / "ชุดคนเขียน" / f"บัญชีรอบ{rnd}" / code / f"ใบงาน-{code}.md").read_text(encoding="utf-8")
    vals = []
    for ln in t.splitlines():
        if any(w.lower() in ln.lower() for w in words):
            vals += [R.num(m) for m in re.findall(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d{2,}", ln) if R.num(m) >= 10]
    return [v for v in vals if not 1900 <= v <= 2100 and not 2500 <= v <= 2600]  # ตัดเลขปี


def candidates(page: R.Page, words: list, lo: date, hi: date, anc: list = ()) -> list:
    out, per_day = [], {}
    words = [w.lower() for w in words]
    for i, line in enumerate(page.lines, 1):
        if i <= 8 and line.startswith(META):
            continue
        if not R.NUM.search(line) or not re.search(r"\d", line):
            continue
        heads = page.table_of(i)
        if heads is not None:
            cs = page.cells(i)
            if any(cs == h for h in heads) or all(re.fullmatch(r":?-{2,}:?", c) for c in cs if c):
                continue
            ctx = (line + " " + " ".join(" ".join(h) for h in heads) + " " +
                   " ".join(page.lines[j - 1] for j in range(max(1, page.top - 3), page.top))).lower()
            label = cs[0]
        else:
            ctx, label = line.lower(), ""
        if not any(w in ctx for w in words):
            continue
        if any(t in line.lower() for t in TECH):
            continue
        if anc:
            vals = [R.num(m.group()) for m in R.NUM.finditer(R.TIME_GLUE.sub(r" ", line))]
            if not any(a * 0.75 <= v <= a * 1.33 for v in vals for a in anc):
                continue
        d, _src = R.when_of(page, i, label, line, page.top if heads is not None else 0)
        if d is not None and not (lo <= d <= hi):
            continue
        if heads is not None and d is not None:
            key = (page.top, d)
            if key in per_day:  # แถวล่าสุดของวัน = แถวแรกที่เจอ (ตารางเรียงใหม่ไปเก่า) หรือแถวท้าย (เก่าไปใหม่) · เก็บไว้ตัวเดียว
                continue
            per_day[key] = i
        out.append(i)
    return out


rows = []
for x in LIST:
    nd = news_date(x["ข่าว"], x["รอบ"])
    lo = (nd - timedelta(days=2)) if nd else date(2026, 11, 1)
    pages = [R.Page(f) for f in sorted((W / "ชุดคนเขียน" / f"บัญชีรอบ{x['รอบ']}" / x["ข่าว"] / "ต้นฉบับ").glob("*.md"))]
    for part in [c for c in CLS if c["ข่าว"] == x["ข่าว"]]:
        for item in part["ตัวเลข"]:
            anc = anchors(x["ข่าว"], x["รอบ"], item["คำหา"])
            n = sum(len(candidates(p, item["คำหา"], lo, CUT, anc)) for p in pages)
            rows.append((x["รอบ"], x["ข่าว"], part["ที่"], item["ค่า"], n))
ns = [r[-1] for r in rows]
ok15 = sum(n <= 15 for n in ns) / len(ns)
print(f"รายการตัวเลข × ใบ = {len(ns)} · ≤15 ตัวเลือก {ok15:.0%} (เส้น ≥ 80%) · เกิน 50: {sum(n > 50 for n in ns)} (เส้น 0)")
print(f"การกระจาย: 0={sum(n == 0 for n in ns)} · 1–5={sum(1 <= n <= 5 for n in ns)} · 6–15={sum(6 <= n <= 15 for n in ns)} · "
      f"16–50={sum(16 <= n <= 50 for n in ns)} · >50={sum(n > 50 for n in ns)}")
worst = sorted(rows, key=lambda r: -r[-1])[:12]
for r in worst:
    print(f"  ร{r[0]} {r[1][:4]} {r[2]} {r[3]}: {r[4]}")
(H / "0ก_ผล.json").write_text(json.dumps([dict(รอบ=a, ข่าว=b, ที่=c, ค่า=d, ตัวเลือก=e) for a, b, c, d, e in rows],
                                        ensure_ascii=False, indent=0), encoding="utf-8")
