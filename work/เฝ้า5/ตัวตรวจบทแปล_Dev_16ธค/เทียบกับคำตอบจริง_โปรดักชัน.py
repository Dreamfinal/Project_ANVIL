"""ตัวตรวจเดิม (ของทีมใน Dev) เทียบตัวใหม่ กับทุกคำตอบจริงที่นักแปลในโปรดักชันเคยตอบ ทั้งที่ผ่านและตก (อ่านอย่างเดียว)
ไม่เรียก AI · ตัดเรื่องรูปออก (picture_of) เพราะโปรดักชันไม่ได้ส่งรูปมากับงานแปล"""
import collections, importlib.util, json, os, re, sys
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent


def load(p, n):
    sp = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    m.picture_of = lambda job, sid: []; m.assignment = lambda s: ("", s); return m


old, new = load(H / (os.environ.get("W5_OLD") or "เดิม/prod_fb62bb2f.py"), "old"), load(H / "w5_desk_แปล_โปรดักชัน.py", "new")
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
db = next(m[n] for n in m.list_database_names() if n.startswith("anvil_f_") and (m[n].about.find_one() or {}).get("name") == "เฝ้า 5 รูป-แปล")
rd = lambda i: b.open_download_stream_by_name(i["sha256"]).read()  # noqa: E731
names = {n["id"]: n["label"] for n in json.loads((H / "เดิม/ผัง Dev ก่อนแก้.json").read_text(encoding="utf-8"))["nodes"] if "นักแปล" in str(n.get("label")) and "ไทย" not in n["label"]}


def run(mod, s, a):
    try: return True, mod.translate_after(s, json.loads(json.dumps(a)))["files"][0]["text"]
    except (mod.Refuse, mod.Stop) as e: return False, str(e)


c, why, changed, jobs = collections.Counter(), collections.Counter(), [], collections.defaultdict(lambda: [False, False])
left, freed, broke = [], [], []
for j in db.jobs.find({"box": {"$in": list(names)}, "logs": {"$exists": True}}):
    try:
        pk = db.packets.find_one({"_id": j["took"][0]}); s = json.loads(rd(next(i for i in pk["items"] if i["name"].endswith("_ชิ้นแปล.json"))))
    except (gridfs.errors.NoFile, StopIteration, TypeError): c["งานเก่าไฟล์หาย"] += 1; continue
    for lg in j["logs"]:
        try: t = rd(lg).decode("utf-8", "replace")
        except gridfs.errors.NoFile: c["log หาย"] += 1; continue
        raw = next((x for x in reversed(t.splitlines()) if x.startswith('{"port"')), None)
        try: a = json.loads(raw or "")
        except ValueError: c["ไม่มีคำตอบ"] += 1; continue
        if a.get("port") != "บทแปล": c["AI พักงาน"] += 1; continue
        (o, x), (n, y) = run(old, s, a), run(new, s, a); c["คำตอบ"] += 1; c["เดิมผ่าน"] += o; c["ใหม่ผ่าน"] += n
        jobs[j["_id"]][0] |= o; jobs[j["_id"]][1] |= n
        tag = (names[j["box"]], s["รหัสข่าว"])
        if o and not n: broke.append((tag, y))
        if n and not o: freed.append((tag, x, y, a, s))
        if o and n and x != y: changed.append((tag, x, y))
        if not n:
            for z in y.split(" · "): why[re.sub(r"«.*?»|[\d.,]+|ชิ้น \S+: ?|[A-Z][\w, ]+", "", z).strip()[:60]] += 1
            left.append((tag, y))
print(dict(c)); print("ผ่านเดิมแต่ตัวใหม่ตีตก", len(broke)); [print("  ", *x) for x in broke[:10]]
print("ผ่านทั้งคู่แต่ข้อความต่าง", len(changed))
for t, x, y in changed[:6]:
    d = [(p, q) for p, q in zip(x.split("\n"), y.split("\n")) if p != q][:1]; print("  ", t, d[0][0][:200], "\n      →", d[0][1][:200] if d else "")
print("งาน", len(jobs), "ได้ผลอย่างน้อยหนึ่งรอบ · เดิม", sum(v[0] for v in jobs.values()), "ใหม่", sum(v[1] for v in jobs.values()))
print("ที่ยังตก:"); [print("  ", v, k) for k, v in why.most_common(15)]
(H / "ผลเทียบ_ปล่อยเพิ่ม.json").write_text(json.dumps([{"งาน": t, "เดิมตกเพราะ": x} for t, x, *_ in freed], ensure_ascii=False, indent=1), encoding="utf-8")
if "--ดู" in sys.argv:
    for t, x, y, a, s in freed[:: max(1, len(freed) // 30)]: print("\n", t, x[:400])
if "--ตัวเลข" in sys.argv:  # ชิ้นที่ตัวเดิมว่าตัวเลขหรือชื่อผิด แต่ตัวใหม่ปล่อย: ต้นฉบับคู่กับคำแปล ให้คนอ่าน
    seen = set()
    for t, x, y, a, s in freed:
        src = {"T": s["พาดหัว"], **{u["id"]: u["text"] for u in s["ชิ้น"] if u["id"]}}; ans = {str(v["รหัส"]).strip("⟦⟧ "): v["ข้อความ"] for v in a["record"]["แปล"]}
        for z in x.split(" · "):
            k = re.match(r"ชิ้น (\S+): (.*(?:ตัวเลข|ชื่อเฉพาะ).*)", z)
            if k and (t[1], k[1], k[2]) not in seen: seen.add((t[1], k[1], k[2])); print(f"\n[{t[0][:22]} {t[1]} {k[1]}] {k[2].split(' (คง')[0]}\n  ไทย {src[k[1]][:330]}\n  แปล {ans[k[1]][:420]}")
    print(len(seen))
if "--ตก" in sys.argv:
    for t, y in left: print(t, y[:260])
