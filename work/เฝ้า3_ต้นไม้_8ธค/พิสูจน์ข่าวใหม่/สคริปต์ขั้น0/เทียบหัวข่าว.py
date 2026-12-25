"""ตัดซ้ำชั้น 2 (ล็อกกติกา ข้อ ก3): ทุกใบงานใหม่ ดึงหัวข่าวที่เคยเห็นที่คล้ายที่สุด K อัน (ไม่มีเกณฑ์ขั้นต่ำ) ให้ผมตัดสินทีละคู่
ความคล้าย = Jaccard ของชิ้นตัวอักษร 3 ตัว (ตัดช่องว่าง เครื่องหมาย และตัวเลขออกก่อน) ใช้แค่เรียงลำดับ ไม่ใช้ตัดสิน
(10 ธ.ค. ลองกับกองข่าวที่เก็บไว้: คล้าย 1.00 ส่วนใหญ่เป็นข่าวประจำวันคนละวัน · คู่เรื่องเดียวกันจริงบางคู่คล้ายแค่ราว 0.2 จึงตั้งเกณฑ์ตัวเลขไม่ได้)
python เทียบหัวข่าว.py <หัวข่าวที่เคยเห็น.json> <ข่าวใหม่.json: [{url,title}]> <K=5> [ไฟล์ออก]"""
import json, re, sys
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
def grams(t):
    s = re.sub(r"[\s\d\W_]+", "", t.lower())
    return {s[i:i + 3] for i in range(max(len(s) - 2, 1))}
def sim(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0
if __name__ == "__main__":
    seen = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    new = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")); K = int(sys.argv[3])
    S = [(u, v["หัวข่าว"], grams(v["หัวข่าว"])) for u, v in seen.items()]
    out = []
    for n in new:
        g = grams(n["title"])
        hits = sorted(((sim(g, sg), u, t) for u, t, sg in S if u != n["url"]), reverse=True)
        out.append({"url": n["url"], "title": n["title"], "คู่": [{"คล้าย": round(s, 3), "url": u, "หัวข่าว": t, "ผมตัดสิน": None, "เหตุผล": None} for s, u, t in hits[:K]]})
    print(f"ข่าวใหม่ {len(new)} · คู่ให้ตัดสิน {sum(len(o['คู่']) for o in out)}")
    if len(sys.argv) > 4: Path(sys.argv[4]).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
