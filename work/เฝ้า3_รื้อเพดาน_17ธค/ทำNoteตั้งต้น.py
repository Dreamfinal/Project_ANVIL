"""Note "ข่าวกิ่งที่ทำแล้ว v2" ตั้งต้น: ลำต้นและกิ่งที่เฝ้า 4 v2 รับไปแล้ว + พาดหัวไทยที่ขึ้นเว็บแล้วของข่าวอื่น (อ่านฐานข้อมูลอย่างเดียว) → Noteตั้งต้น.md"""
import datetime as dt, json, re, sys
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "ไล่หาข่าวหาย_v2_17ธค"))
from lib import DB, files, uniq
one = lambda s: " ".join(str(s or "").split()); TH = dt.timedelta(hours=7)  # noqa: E731,E702
L, seen, codes = [], set(), set()
for p in DB[4].packets.find({"origin.box": "t_v2_in_w4"}).sort("created_at", 1):
    c = (p.get("data") or {}).get("folder") or ""
    if c in seen or "-" in c: continue
    seen.add(c); t = f"{p['created_at'] + TH:%Y-%m-%d %H:%M}"; f = {k: v for k, v in files(p, r"_ต้นไม้-.*เดิม$|^_แก่นข่าว-|^ผลคัดหลักฐาน-").items() if not k.startswith("ก่อนตรวจ")}
    get = lambda s: next((v for k, v in f.items() if s in k), None)  # noqa: E731
    core = one(json.loads(get("แก่นข่าว") or "{}").get("แก่น")) or one((re.search(r"^- แก่น: (.+)$", get("ผลคัด") or "", re.M) or [0, ""])[1])
    if core: L.append(f"- {t} [{c}] {core[:300]}"); codes.add(c)
    for x in json.loads(get("ต้นไม้") or "{}").get("แถว") or []:
        if x.get("คำตอบสั้น"): L.append(f"- {t} [{c}-{x['รหัส']}] {one(x['คำถาม'])} :: {one(x['คำตอบสั้น'])[:200]}")
for i, p in enumerate(uniq(DB[6], "post_news", "out")):
    a = json.loads(json.loads(list(files(p, "ผลจากเว็บ").values())[0])["answer"])
    if a["language"] == "th": L.append(f"- {p['created_at'] + TH:%Y-%m-%d %H:%M} [เว็บ{a['id']}] {one(a['title'])}")
text = "# ข่าวกิ่งที่ทำแล้ว v2\n\nกล่อง 5.3ฉ คัดคำถาม เขียนเองทุกครั้งที่ส่งกิ่งไปเขียนข่าว ใช้กันไม่ให้เจาะเรื่องที่เว็บทำไปแล้ว · เก็บ 7 วัน · ห้ามแก้บรรทัดที่ขึ้นต้นด้วย -\n\n" + "\n".join(dict.fromkeys(L)) + "\n"
(H / "Noteตั้งต้น.md").write_text(text, encoding="utf-8"); print("บรรทัด", len(set(L)), "ตัวอักษร", len(text), "ข่าว", len(codes))
