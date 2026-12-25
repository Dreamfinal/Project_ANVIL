"""ลองกฎ 3.1 ของ astra แบบ 0 โทเคน: ตัดสินคำตอบเดิมของรุ่น 3 ใหม่ + สแกน 234 ข่าว"""
import sys, json, re, glob, collections
from pathlib import Path
from datetime import datetime
H = Path(__file__).resolve().parent; R = H.parents[1]
sys.path.insert(0, str(H)); import ชุดถาม as Q, โปรแกรม as P
sys.path.append(str(R)); from ข่าวเนื้อครบ import load_full
news = {str(x["เลข"]): x for x in load_full()}
want = {"002":"เจาะ","020":"ตก","032":"สั้น","036":"ตก","045":"ตก","076":"สั้น","090":"เจาะ","094":"สั้น","098.15":"สั้น","098.16":"ก้ำกึ่ง"}
ok = 0
for x in json.loads((R/"ผลลูน่า_ร3ก.json").read_text(encoding="utf-8")):
    num, _, sub = x["รหัส"].partition("."); n = news[str(int(num))]
    s = Q.Story(n, P.pieces(n["หัว"], n["ย่อหน้า"], int(sub) if sub else None))
    j = Q.judge1(s, x["รอบแรก"]); r = j if j["ผล"] == "ตก" else Q.judge2(s, j, x["รอบสอง"]) if x.get("รอบสอง") else {"ผล":"ไม่มีรอบสอง","เหตุ":""}
    g = r["ผล"] == want[x["รหัส"]]; ok += g
    print("ถูก" if g else "ผิด", x["รหัส"], x["ผล"], "→", r["ผล"], "ควร", want[x["รหัส"]], "|", r["เหตุ"], j["หมายเหตุ"])
print("รวม", ok, "/ 10")
c = collections.Counter(); ex = collections.defaultdict(list)
for f in glob.glob(sys.argv[1] + "/**/*.md", recursive=True):
    b = Path(f).read_text(encoding="utf-8").split("## เนื้อข่าว", 1)[1]
    L = "ไทย" if len(re.findall("[ก-๙]", b)) > len(re.findall("[A-Za-z]", b)) else "อังกฤษ"; c[L, "ข่าว"] += 1
    ps = [p.strip() for p in b.splitlines() if p.strip() and not p.startswith("คัดจากหน้า")]
    T = {**{f"C{i}": g for i, g in Q.CHECK.items()}, **{f"H{i}": g for i, g in Q.HURT.items()}, "GAP1": lambda t: Q.hit(Q.GAP1, t), "DATE": Q.DATE.search, "ครอบครัวคู่": Q._pair_in_text}
    for k, g in T.items():
        h = [p for p in ps if g(p)]
        if h: c[L, k] += 1; ex[L, k].append((Path(f).stem, h[0][:260]))
for L in ("ไทย", "อังกฤษ"): print(L, {k: v for (a, k), v in c.items() if a == L})
import random; random.seed(1)
for k in ("C1", "C3", "C5", "C8", "H1", "H2", "H3", "GAP1", "ครอบครัวคู่"):
    v = ex["อังกฤษ", k]; print("\n##", k, len(v))
    for y in random.sample(v, min(5, len(v))): print("-", *y)
