"""ตัดบรรทัดแหล่งอ้างอิงที่ลิงก์ไปสำนักข่าว ออกจากงานที่รอในช่องรับของโรงงานซ่อม (คุณTop สั่ง 15 ธ.ค. 2569 เฉพาะงานชุดนี้
ทีมกำลังแก้ที่ต้นทางในโรงงาน Dev) · แก้ตรงในฐานข้อมูลเฉพาะชิ้นที่ยัง waiting ของโรงงานนี้ · ไม่แตะโรงงานอื่น
    ไม่ใส่อะไร = ดูอย่างเดียว · --go = สำรองแล้วเขียน · --คืน = เอาไฟล์เดิมกลับ (เฉพาะชิ้นที่ยังรออยู่)"""
import collections, json, re, sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "server"))
from anvil import blobs  # noqa: E402 - เก็บไฟล์ผ่านทางของระบบ (กฎ L5)
NEW, SAVES = "เฝ้า 5 ประกอบซ่อม", sorted(H.glob("ก่อนตัดชื่อสำนักข่าว_*.json"))
NEWS = """straitstimes.com ryt9.com channelnewsasia.com theguardian.com cnbc.com finance.yahoo.com yna.co.kr interfax.ru kommersant.ru sbs.co.kr
thedailyupside.com investing.com bbc.co.uk punchbowl.news marketscreener.com kiplinger.com newsis.com indianexpress.com thecitizen.co.tz tf1info.fr
washingtonexaminer.com suspilne.media nationthailand.com apnews.com pna.gov.ph baochinhphu.vn
business-standard.com devdiscourse.com euronews.com internazionale.it aa.com.tr ajupress.com detik.com rthk.hk bnonews.com""".split()
HEAD = re.compile(r"^## *(แหล่งอ้างอิง|แหล่งที่มา|Sources?|References?|참고 자료|출처|Источники|المصادر|المراجع|स्रोत|संदर्भ|حوالہ جات|Kaynaklar|Mga sanggunian)\s*$", re.I)
# ชื่อโฟลเดอร์ของกล่องประกอบใส่ slug สองครั้ง ยาวเกิน 63 ตัวแล้วเกินขีดจำกัดของ Windows (260) กล่องพัง · ย่อเฉพาะข่าวที่ยังไม่เคยขึ้นเว็บ
SLUGS = {"south-korea-supreme-court-upholds-lee-sang-min-nine-year-sentence-0133": "south-korea-supreme-court-upholds-nine-year-sentence-0133",
         "russia-claims-black-sea-vessel-strikes-ukraine-rail-disruptions-0326": "russia-claims-black-sea-strikes-rail-disruptions-0326",
         "tepco-considers-majority-stake-sale-in-nuclear-excluded-businesses-0120": "tepco-considers-majority-stake-sale-in-businesses-0120",
         "australia-cyberattacks-hit-origin-energy-monash-ivf-woolworths-sales": "australia-cyberattacks-origin-energy-monash-ivf-woolworths",
         "woolworths-cyberattack-disrupts-supplies-australia-new-zealand-0107": "woolworths-cyberattack-disrupts-supplies-australia-nz-0107"}
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")["anvil"]
b = gridfs.GridFSBucket(db, bucket_name="blobs")
MD = re.compile(r"\.[A-Z]{2,3}\.md$")


LABEL = re.compile(r"Reuters|รอยเตอร์|로이터|Рейтер|रॉयटर्स|رويترز|Associated Press|\bAFP\b|Bloomberg News")  # ข่าวของสำนักข่าวที่เว็บอื่นเอามาลง


def is_news(line):
    return bool("](http" in line and LABEL.search(line.split("](http")[0])) or any(h == d or h.endswith("." + d) for u in re.findall(r"https?://[^\s)]+", line) for h in [urlparse(u).netloc.lower()] for d in NEWS)


def cut(text):
    """(ข้อความใหม่, บรรทัดที่ตัด) · หมวดที่ไม่เหลือแหล่งเลย ตัดหัวข้อหมวดด้วย · บรรทัดอื่นอยู่ครบทุกตัวอักษร"""
    ls = text.splitlines(keepends=True)
    heads = [i for i, x in enumerate(ls) if HEAD.match(x.rstrip("\r\n"))]
    if not heads:  # หัวข้อชื่ออื่นในภาษาอื่น (Fontes, Referências): หมวดสุดท้ายที่ทุกบรรทัดเป็นลิงก์ คือแหล่งอ้างอิง
        last = [i for i, x in enumerate(ls) if x.startswith("## ")][-1:]
        rest = [x for x in ls[last[0] + 1:] if x.strip()] if last else []
        if not rest or not all("](http" in x for x in rest): return text, []
        heads = last
    a = heads[-1]; z = next((i for i in range(a + 1, len(ls)) if ls[i].startswith("## ")), len(ls))
    gone = [i for i in range(a + 1, z) if is_news(ls[i])]
    if gone and not any(ls[i].strip() for i in range(a + 1, z) if i not in gone):
        drop = set(range(a, z))
    else:
        drop = set(gone)
    return "".join(x for i, x in enumerate(ls) if i not in drop), [ls[i].strip() for i in gone]


find = {"flow": NEW, "status": "waiting"}
if "--คืน" in sys.argv:
    n = sum(db.factory_inbox.update_one({"_id": k, **find}, {"$set": {"items": v}}).modified_count for f in SAVES for k, v in json.loads(f.read_text(encoding="utf-8")).items())
    sys.exit(f"คืนแล้ว {n} ชิ้น")
plan, c, where = [], collections.Counter(), collections.Counter()
for d in db.factory_inbox.find(find):
    k = next(i for i, x in enumerate(d["items"]) if MD.search(x["name"]))
    old = b.open_download_stream_by_name(d["items"][k]["sha256"]).read().decode("utf-8")
    new, gone = cut(old); c["รออยู่"] += 1
    slug = re.search(r"(?m)^slug: *(\S+)", new)[1]
    if slug in SLUGS: new = new.replace(f"slug: {slug}", f"slug: {SLUGS[slug]}", 1); c["ย่อชื่อไฟล์"] += 1; slug = SLUGS[slug]
    if len(slug) > 63:  # ใบสั่งแปลที่ 1.1 ทำก่อนแก้ 16 ธ.ค. ตีสอง: ย่อแบบเดียวกับ 1.1 รุ่นใหม่ (ตัดท้ายทั้งคำ + 4 ตัวท้ายของรหัสข่าว)
        tail = "-" + re.search(r"(?m)^id: *(\S+)", new)[1][-4:]
        short = slug[:56].rsplit("-", 1)[0] + tail
        new = new.replace(f"slug: {slug}", f"slug: {short}", 1); c["ย่อชื่อไฟล์"] += 1; print("ย่อ", slug, "→", short)
    if any(is_news(x) for x in new.splitlines()): sys.exit(f"ยังเหลือลิงก์สำนักข่าวนอกหมวดแหล่งอ้างอิง: {d['items'][k]['name']}")
    if new == old: continue
    c["ชิ้นที่ตัด"] += bool(gone); c["บรรทัดที่ตัด"] += len(gone); c["ไม่เหลือแหล่งอ้างอิง ตัดหัวข้อด้วย"] += bool(gone) and new.count("\n## ") < old.count("\n## ")
    for x in gone: where[urlparse(re.search(r"https?://[^\s)]+", x)[0]).netloc] += 1
    raw = new.encode("utf-8")
    plan.append((d, k, raw))
print(dict(c)); print(dict(where))
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
if not plan: sys.exit("ไม่มีอะไรต้องแก้")
(H / f"ก่อนตัดชื่อสำนักข่าว_{datetime.now():%d%H%M%S}.json").write_text(json.dumps({d["_id"]: d["items"] for d, _, _ in plan}, ensure_ascii=False), encoding="utf-8")
n = 0
for d, k, raw in plan:
    kept = blobs.put(db, raw)
    items = [dict(x) for x in d["items"]]; items[k] |= kept
    n += db.factory_inbox.update_one({"_id": d["_id"], **find, "items": d["items"]}, {"$set": {"items": items}}).modified_count
print("เขียนแล้ว", n, "จาก", len(plan))
