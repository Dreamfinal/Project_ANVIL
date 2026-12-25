"""สุ่มข้อสอบ 40 เหตุการณ์ 5 กลุ่ม กลุ่มละ 8 จากข่าวที่เฝ้า 1 ใหม่ยังเก็บ · ไม่ซ้ำเหตุการณ์กัน และไม่ซ้ำกับ 20 ใบที่ใช้แต่งคู่มือ → ข้อสอบ.json"""
from ห้องลอง import *; from ลองเก่า import CODES; import random
new = json.load(open(sys.argv[1], encoding="utf8"))["new"]; random.seed(2569)
tag = {c: json.loads(z1.read(TAGS[c])) for c in {*new, *CODES}}
def sig(c):
    t = tag[c]["ป้าย"]; return {w.lower() for w in (*t["ใคร"], *t["คำหลัก"])} | {w.lower() for w in re.findall(r"[A-Z][A-Za-z]{3,}", HEAD[c])}
def grams(c): s = re.sub(r"\s", "", tag[c]["เรื่องโดยย่อ"]); return {s[i:i + 5] for i in range(len(s) - 4)}
SG, GR = {c: sig(c) for c in tag}, {c: grams(c) for c in tag}
def same(a, b): return len(GR[a] & GR[b]) / min(len(GR[a]), len(GR[b])) > .28 or len(SG[a] & SG[b]) / min(len(SG[a]), len(SG[b])) > .5
def kind(c):
    p = json.loads(news(c)[f"_คัดข่าว-{c}.json"]); im = p["News Value"]["ผลกระทบ"]; k = {x for x, v in im["ชนิดที่เก็บ"].items() if v["มี"] and v["เป็นเรื่องหลักของข่าว"]}; m = {x["ชนิด"] for x in im["การขยับ"] if not x["ไม่นับเพราะ"]}
    if len(tag[c]["เหตุการณ์ในข่าว"]) >= 5: return "มีเรื่องรองชวนหลุด"
    if any("ราคาตลาด" in x for x in k) or any("ตัวเลขเศรษฐกิจ" in x for x in m): return "ราคาหรือตัวเลข"
    if any(x.startswith("การเมือง") for x in k): return "การเมืองหรือภัย"
    if any(x.startswith("ราคา ภาษี") for x in m): return "มติหรือกติกา"
    return "บริษัท"
# ผมอ่านรายชื่อรอบแรกแล้วตัดออกเพราะเป็นเหตุการณ์เดียวกับใบที่ใช้แต่งคู่มือ หรือซ้ำกันเอง (ก่อนออกเฉลยและก่อนเห็นผล)
SKIP = ("693a", "1b65", "dc9c", "ea70", "cb40", "b7ed")
FORCE = [("มติหรือกติกา", next(c for c in new if c.startswith("b817")))]  # ธนาคารกลางฟิลิปปินส์: ตัวกรองเหตุการณ์ซ้ำตัดข่าวธนาคารกลางหมด ใส่ไว้ใบหนึ่ง
pool = {}
for c in random.sample(sorted(new), len(new)):
    if c in CODES or c.startswith(SKIP) or any(same(c, k) for k in CODES): continue
    pool.setdefault(kind(c), []).append(c)
print({k: len(v) for k, v in pool.items()}); pick = list(FORCE)
for k, v in pool.items():
    n = sum(a == k for a, _ in pick)
    for c in v:
        if n < 8 and not any(same(c, d) for _, d in pick): pick.append((k, c)); n += 1
(H / "ข้อสอบ.json").write_text(json.dumps(pick, ensure_ascii=False), encoding="utf-8")
for k, c in pick: print(k[:12], c[:4], "|", HEAD[c][:120])
print(len(pick), "มีใบงานเดิม", sum(1 for _, c in pick if any(r["ข่าว"] == c and r["กล่อง"] == "1.5" and r["สถานะ"] == "DONE" and r["ทาง"].endswith("ok") for r in ROWS)))
