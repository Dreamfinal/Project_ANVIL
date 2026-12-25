"""119 ข่าวแบบเนื้อครบ ผ่านส่วนโปรแกรม (0 โทเคน) → ผลโปรแกรม119_เนื้อครบ.json · กันพังย้อนหลัง ไม่ใช่การวัดผล (เส้นข้างล่างเขียนหลังเห็นผลรอบแรก)"""
import json, sys
from ข่าวเนื้อครบ import load_full
from อ่านข่าว import H
import โปรแกรม as P, ชุดถาม as Q
sys.stdout.reconfigure(encoding="utf-8")
book, out = P.Book(), {}
news = {n["เลข"]: n for n in load_full()}
for n in sorted(news.values(), key=lambda x: (x["เวลา"], -x["เลข"])):
    out[n["เลข"]] = {"หัว": n["หัว"], "เวลา": f"{n['เวลา']:%Y-%m-%d %H:%M}", "เรื่อง": P.stage0(n, book)}
(H / "ผลโปรแกรม119_เนื้อครบ.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
got = lambda r: sorted(k for k, v in out.items() if v["เรื่อง"][0]["ผล"] == r)  # noqa: E731
T = [("เจาะ", got("เจาะ"), [8, 38, 46, 86, 118]), ("สั้นที่เรื่องหลัก", got("สั้น"), []), ("ดึงใหม่", got("ดึงใหม่"), []),
     ("ไม่แตกข่าวกรุงไทย", len(out[36]["เรื่อง"]), 1), ("98 แตก 15 16", [s["ย่อหน้า"] for s in out[98]["เรื่อง"] if s["ทาง"] == "เรื่องย่อย"], [15, 16]),
     ("อ่านไม่ออก", book.notes, [])]
s = Q.Story(news[50], P.pieces(news[50]["หัว"], news[50]["ย่อหน้า"]))
row = next(k for k, p in s.p.items() if p["ข้อความ"].startswith("ฐานเงิน"))
T.append(("แถวตารางได้หัวตาราง", "27 พ.ย." in s.near(row) and "ฐานเงิน" in s.near(row), True))
T.append(("ย่อหน้าธรรมดาไม่ติดหัวตาราง", s.table(2), []))
bad = [(n, g, w) for n, g, w in T if g != w]
for n, g, w in T: print("✓" if g == w else "✗", n, g)
print("ผิด", len(bad), "· ต้องถาม AI", sum(x["ผล"] == "ถาม AI" for v in out.values() for x in v["เรื่อง"]), "เรื่อง")
