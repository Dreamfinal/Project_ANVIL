"""นับความนิ่งของคำตอบ Luna กับ Terra จาก ผล_Terra/ทั้งหมด.json → ผล_Terra/สรุป.md
นิ่ง = 3 รอบได้ผลเหมือนกัน (บัตร/ผ่าน-จอด/กลุ่มที่ผ่าน) · สถานะ = ชุดค่า "สถานะ" ที่ตอบในแต่ละรอบ
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
D = H / (sys.argv[1] if len(sys.argv) > 1 else "ผล_Terra")
rows = json.loads((D / "ทั้งหมด.json").read_text(encoding="utf-8"))
SHORT = {"เกิดแล้ว": "เกิด", "ประกาศแล้วหรือมีวันกำหนดชัด": "ประกาศ", "แผน ข้อเสนอ หรือคาดการณ์ที่ยังไม่มีวันกำหนด": "แผน/คาด",
         "กรอบคาดการณ์ที่ไม่บอกทิศ": "กรอบคาด"}


def st(x: dict) -> str:
    if "สถานะ" in x:
        return SHORT.get(x["สถานะ"], x["สถานะ"])
    return "เกิด" if x.get("เกิดแล้ว") else "ตัดสินใจ" if x.get("ตัดสินใจทำแล้ว") else "คาด"
TITLE = {"fd3bc9c100": "เงินเฟ้อ พ.ย. 3.13%", "6a51464666": "ธปท. 10 โครงการแก้หนี้ปี 70", "ffa8bbce3e": "คงกรอบเงินเฟ้อปี 70",
         "7596b36dd5": "โซลาร์ภาคประชาชน", "b1be206363": "หุ้นเกาหลีพุ่ง 2.6%"}
md = ["# Luna กับ Terra: ถามซ้ำ 3 รอบ คำตอบนิ่งไหม", ""]
score = Counter()
for box in ("4.1ข", "2.0ข"):
    md += [f"## กล่อง {box}", "", "| ข่าว | รุ่น | รอบ 1 | รอบ 2 | รอบ 3 | นิ่ง |", "|---|---|---|---|---|---|"]
    for fid, t in TITLE.items():
        for who in ("Luna", "Terra"):
            rs = sorted((r for r in rows if r["box"] == box and r["fid"] == fid and r["who"] == who), key=lambda r: r["rep"])
            if not rs:
                continue
            cells, keys = [], []
            for r in rs:
                if box == "4.1ข":
                    c = Counter(st(m) for m in r.get("ขยับ", []))
                    keys.append(r["ผล"])
                else:
                    c = Counter(st(g) for g in r.get("กลุ่ม", []))
                    keys.append((r["ผล"], tuple(r.get("ผ่าน", []))))
                pas = f" {','.join(r['ผ่าน'])}" if r.get("ผ่าน") else ""
                cells.append(f"**{r['ผล']}**{pas} · " + " ".join(f"{k}{v}" for k, v in c.items()))
            same = len(set(keys)) == 1
            score[(box, who, same)] += 1
            md.append(f"| {t} | {who} | " + " | ".join(cells) + f" | {'✅' if same else '❌'} |")
    md.append("")
md += ["## สรุป", ""]
for box in ("4.1ข", "2.0ข"):
    for who in ("Luna", "Terra"):
        n = score[(box, who, True)] + score[(box, who, False)]
        md.append(f"- {box} {who}: นิ่ง {score[(box, who, True)]}/{n} ข่าว")
for who in ("Luna", "Terra"):
    tk = [r.get("tokens", 0) for r in rows if r["who"] == who and r.get("tokens")]
    md.append(f"- token {who}: รวม {sum(tk):,} · เฉลี่ยต่อครั้ง {sum(tk) // max(len(tk), 1):,} · ตอบใหม่ {sum(r.get('ตอบใหม่', 0) for r in rows if r['who'] == who)}")
(D / "สรุป.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
