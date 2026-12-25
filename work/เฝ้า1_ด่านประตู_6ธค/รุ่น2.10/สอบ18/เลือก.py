"""ผู้สมัครข้อสอบ 4.1ข รุ่น 2.10 → ผู้สมัคร.json {รหัส: {กลุ่ม, หัว, url, ใบ}} · สุ่มด้วย SHA256("ANVIL-D-01"+รหัส)"""
import sys, json, re, hashlib
from pathlib import Path
H = Path(__file__).resolve().parent; W1 = H.parents[1]; WORK = W1.parent; S = Path(sys.argv[1])
sys.path.insert(0, str(W1 / "รุ่น3.0_ผังที่ปรึกษา"))
from อ่านข่าว import F119, HEAD
key = lambda c: hashlib.sha256(("ANVIL-D-01" + c).encode()).hexdigest()
T = F119.read_text(encoding="utf-8"); ms = list(HEAD.finditer(T)); md = {m.group(2): T[m.end():(ms[i+1].start() if i+1 < len(ms) else len(T))].strip() + "\n" for i, m in enumerate(ms)}
link = lambda t: re.search(r"^- ลิงก์ต้นทาง:\s*<?(\S+?)>?\s*$", t, re.M).group(1)
for p in WORK.rglob("*.md"):
    if "ข่าว" in p.name:
        try: t = p.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError): continue
        if "## เนื้อข่าว" in t and re.search(r"^- ลิงก์ต้นทาง:\s*<?https?", t, re.M) and t.count("- ลิงก์ต้นทาง:") == 1:
            md.setdefault(hashlib.sha256(link(t).encode()).hexdigest()[:10], t)
for r in json.loads((S / "รอบ14b/rows.json").read_text(encoding="utf-8")): md.setdefault(hashlib.sha256(r["url"].encode()).hexdigest()[:10], r["body"])
for x in json.loads((W1 / "รุ่น3.0_ผังที่ปรึกษา/สอบ12/ผู้สมัคร.json").read_text(encoding="utf-8")): md[x["รหัส"]] = x["ใบ"]
import gzip, urllib.request
def blob(s): b = urllib.request.urlopen("http://127.0.0.1:8790/api/blobs/" + s).read(); return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
for r in json.loads((S / "รอบ14/rows.json").read_text(encoding="utf-8")):
    if "Sgcarmart" in (r["title"] or ""): md[hashlib.sha256(r["url"].encode()).hexdigest()[:10]] = blob(next(s for n, s in r["items"].items() if n.endswith(".md") and not n.startswith("_"))).decode()
md = {c: t for c, t in md.items() if re.search(r"^- หัวข้อข่าว:\s*\S", t, re.M)}
title = lambda c: re.search(r"^- หัวข้อข่าว:\s*(.*)$", md[c], re.M).group(1).strip()
find = lambda s: next(c for c in md if s in title(c))
def recs(x):
    if isinstance(x, dict):
        if "บัตรคิว" in x and "News Value" in x: yield x; return
        for v in x.values(): yield from recs(v)
    elif isinstance(x, list):
        for v in x: yield from recs(v)
R = {r["ข่าว"]: r for f in (W1 / "รุ่น2.9/รอบจริง12ธค/ผล119ข่าว.json", S / "รอบ14/ตัดสิน91.json") for r in recs(json.loads(f.read_text(encoding="utf-8")))}
kept = lambda t: sorted((c for c, r in R.items() if r["นโยบาย"]["ชนิด"] == t and r["บัตรคิว"] in ("คิวก", "คิวข") and c in md), key=key)
opens = [find("ข้อมูลพาสปอร์ตผู้โดยสาร 1.7 ล้านราย"), find("แพตช์ฉุกเฉินอุดช่องโหว่ร้ายแรงบน IIS"), "038c0e8079", "4783d61692", find("สนามบินทั่วประเทศประสบปัญหาระบบการบินขัดข้อง")]
near = sorted([find("Woolworths เชนซูเปอร์มาร์เก็ต"), find("Woolworths warns"), find("DoorDash เผย"), find('"เนสท์เล่" ถูกแฮก'), find("Foxconn เผย"), find("Suntory Holdings"), find("ระบบประกันการว่างงานใน 17 รัฐ"),
               find("แคนาดาเผยกระทรวงต่างประเทศ"), find("SPM leak"), find("Sgcarmart")], key=key)
print("เงินรัฐ", [title(c)[:60] for c in kept("เงินรัฐในโครงการ")]); print("เทค", [title(c)[:60] for c in kept("บริษัทเทคระดับโลก")]); print("ลงทุน", [title(c)[:60] for c in kept("บริษัทจดทะเบียนไทยลงทุนหรือขยายกิจการ")]); print("ไม่ตรง", [title(c)[:60] for c in kept("ไม่ตรงชนิดไหน")])
drops = sorted((c for c, r in R.items() if r["บัตรคิว"] == "ทิ้ง" and r["นโยบาย"]["ชนิด"] in ("ไม่ตรงชนิดไหน", "คาดการณ์") and c in md), key=key)
print("ทิ้ง", [(c, title(c)[:70]) for c in drops[:6]]); print("คล้าย", [title(c)[:60] for c in near])
json.dump({"md": md and {c: md[c] for c in {*opens, *near, *drops[:6], *R} if c in md}, "opens": opens, "near": near, "drops": drops[:6]}, open(S / "pool210.json", "w", encoding="utf-8"), ensure_ascii=False)
