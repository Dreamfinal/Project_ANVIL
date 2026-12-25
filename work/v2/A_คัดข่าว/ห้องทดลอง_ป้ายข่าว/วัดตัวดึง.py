"""ขั้น 2 ของแผนป้ายข่าว: วัดตัวดึง (โปรแกรมล้วน ไม่เรียก AI) กับชุดสอบ
ตัวดึงคือโค้ดในส่วน "ป้ายกลาง" ของ 4.1ก ติดป้าย.rules.py ตัวจริง (อ่านส่วนนั้นมารัน ไม่ได้ลอกมาเขียนใหม่)
1. ต่องานจริงหนึ่งงาน: รายการที่ AI เห็นตอนนั้น (ชุดสอบ.json) + ป้ายของทุกข่าว (ป้าย/<รหัส>.json) → ตัวดึงเลือกบรรทัด
   เฉลย: งานที่ AI ตอบ "เรื่องเดียวกับ X" → X ต้องอยู่ในบรรทัดที่ดึง (ผ่านเมื่อครบทุกคู่)
2. ขนาด: ดึงกี่บรรทัดจากกี่บรรทัด · ส่งทั้งหมดเพราะผิดสังเกตกี่ครั้ง
3. รายการยาวขึ้น: ทุกข่าวเทียบกับข่าวอื่นทั้งหมดในชุด (108 บรรทัด) ดูว่าดึงกี่บรรทัด
ผล: พิมพ์ออกจอ + ผล_ตัวดึง.json
"""
import json
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
RULES = H.parent / "ใหม่" / "4.1ก อ่านข่าว ติดป้าย" / "ติดป้าย.rules.py"
src = RULES.read_text(encoding="utf-8")
a, b = src.index("# ==== ป้ายกลาง"), src.index("# ==== จบป้ายกลาง ====")
ns: dict = {}
exec(compile("import re, unicodedata\n" + src[a:b], "ป้ายกลาง", "exec"), ns)
pick = ns["pick"]

data = json.loads((H / "ชุดสอบ.json").read_text(encoding="utf-8"))
tags = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (H / "ป้าย").glob("*.json") if not p.stem.startswith("_")}


def text_of(code: str, fallback: str = "") -> str:
    t = tags.get(code)
    return f"{t['title']} :: {t['เรื่องโดยย่อ']} :: {' ; '.join(t['เหตุการณ์ในข่าว'])}" if t else fallback


rows, miss, untagged = [], [], set()
for c in data["cases"]:
    mine = tags.get(c["code"])
    if not mine:
        untagged.add(c["code"])
        continue
    lines = []
    for i, (code, line) in enumerate(c["recent"].items()):
        if code not in tags:
            untagged.add(code)
        lines.append((code, i, tags[code]["ป้าย"] if code in tags else None, text_of(code, line)))
    got, why, full = pick(mine["ป้าย"], text_of(c["code"]), lines)
    row = {"job": c["job"], "code": c["code"], "title": c["title"], "of": len(lines), "picked": len(got), "full": full,
           "same": c["same"], "caught": (c["same"] in got) if c["same"] else None, "why_same": why.get(c["same"]) if c["same"] else None}
    rows.append(row)
    if c["same"] and not row["caught"]:
        miss.append(row)

pairs = [r for r in rows if r["same"]]
print(f"งานที่วัดได้ {len(rows)} จาก {len(data['cases'])} · ข่าวที่ยังไม่มีป้าย {len(untagged)}")
print(f"คู่เฉลย {len(pairs)} · ดึงคู่ถูก {sum(1 for r in pairs if r['caught'])} · พลาด {len(miss)}")
for r in pairs:
    print(f"  {'✓' if r['caught'] else '✗'} {r['code']} → {r['same']} · {r['why_same']} · {r['title'][:50]}")
sizes = [r["picked"] for r in rows if not r["full"]]
ofs = [r["of"] for r in rows]
print(f"ดึง: เฉลี่ย {statistics.mean(sizes):.1f} สูงสุด {max(sizes)} บรรทัด · รายการเต็มเฉลี่ย {statistics.mean(ofs):.1f} สูงสุด {max(ofs)} · "
      f"ส่งทั้งหมดเพราะผิดสังเกต {sum(1 for r in rows if r['full'])} ครั้ง")

# รายการยาวขึ้น: ทุกข่าวเทียบกับข่าวอื่นทั้งหมดในชุด
codes = sorted(tags, key=lambda k: tags[k]["เวลาอ่าน"])
big = []
for k in codes:
    lines = [(o, i, tags[o]["ป้าย"], text_of(o)) for i, o in enumerate(codes) if o != k]
    got, _, full = pick(tags[k]["ป้าย"], text_of(k), lines)
    big.append((len(got), full))
print(f"รายการยาว {len(codes) - 1} บรรทัด: ดึงเฉลี่ย {statistics.mean(x for x, _ in big):.1f} สูงสุด {max(x for x, _ in big)} · "
      f"ส่งทั้งหมด {sum(1 for _, f in big if f)} ครั้ง")
(H / "ผล_ตัวดึง.json").write_text(json.dumps({"rows": rows, "miss": miss, "big": big}, ensure_ascii=False, indent=1), encoding="utf-8")
