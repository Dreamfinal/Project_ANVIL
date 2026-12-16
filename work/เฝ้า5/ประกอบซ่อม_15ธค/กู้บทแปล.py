"""กู้บทแปลที่ตกกติกาของกล่องแปล จากคำตอบที่ AI ตอบไว้แล้ว (อยู่ใน log ของงานที่พัง) ไม่เรียก AI ใหม่ · อ่านอย่างเดียวจากเฝ้า 5
ข่าวหนึ่งมีคำตอบหลายรอบ: เลือกทีละชิ้นจากรอบที่ผ่านกติกา (กติกาตัวจริงใน w5_desk.py) · ขีดยาว → ขีดสั้น เหมือนที่กล่องไทยทำ
ที่เหลือแก้ด้วยมือใน แก้มือ.json = {"<รหัสข่าว>.<ฉบับ>": {"ชิ้น": {"B4": "…"}, "impact": […], "ยอม": {"B4": "เหตุผลที่กติกาเตือนผิด"}}}
ผล: กู้บทแปล/<เลขเรื่อง>/<รหัสข่าว>.<ฉบับ>.md (ให้ ประกอบซ่อม.py อ่าน) · พิมพ์ชิ้นที่ยังไม่ผ่านพร้อมต้นฉบับ"""
import collections, importlib.util, json, re, sys
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
_sp = importlib.util.spec_from_file_location("w5", H.parent / "ตัวตรวจบทแปล_Dev_16ธค" / "w5_desk_แปล_โปรดักชัน.py")  # กติกาตัวที่ใช้อยู่จริง 16 ธ.ค.
w5 = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(w5)
m = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); b = gridfs.GridFSBucket(m["anvil"], bucket_name="blobs")
db = next(m[n] for n in m.list_database_names() if n.startswith("anvil_f_") and m[n].jobs.find_one({"box": "b_74ltn289e"})
          and (m[n].about.find_one() or {}).get("name") == "เฝ้า 5 รูป-แปล")
rd = lambda i: b.open_download_stream_by_name(i["sha256"]).read()  # noqa: E731
HAND = H / "แก้มือ.json"; hand = json.loads(HAND.read_text(encoding="utf-8")) if HAND.exists() else {}
OUT = H / "กู้บทแปล"
dash = w5.tidy  # noqa: E731


def answers(job):
    for lg in job.get("logs") or []:
        for line in reversed(rd(lg).decode("utf-8", "replace").splitlines()):
            if line.startswith('{"port"'):
                try: a = json.loads(line)
                except ValueError: continue
                if a.get("port") == "บทแปล": yield a["record"]
                break


def piece_bad(k, t, w, script, allowed):
    bad = []
    if w5.codes_of(t) != w5.codes_of(w["text"]): bad.append(f"รหัสลิงก์ไม่ตรง ต้องเป็น {w5.codes_of(w['text'])} ได้ {w5.codes_of(t)}")
    if re.search(r"https?://", t): bad.append("พิมพ์ลิงก์เอง")
    bad += w5.number_problems(w["text"], t, allowed)
    if script == "latin" and (miss := [n for n in w5.names_of(w["text"]) if not w5.has_name(n, t)]): bad.append("ชื่อหาย " + ", ".join(miss))
    if w.get("kind") == "ตาราง" and [x.count("|") for x in t.split("\n")] != [x.count("|") for x in w["text"].split("\n")]: bad.append("ตารางไม่เท่าต้นฉบับ")
    return bad


c = collections.Counter()
seen = {}
for p in db.packets.find({"sink": True, "sink_port": "t_au3lwd89e:out", "deleted": {"$ne": True}, "moved_to": {"$exists": False}}):
    if p["items"][0]["name"].startswith("บทแปลยังไม่ครบ"): seen[p["trace"]] = 1
seen |= {x: 1 for x in sys.argv if x.startswith("tr_")}  # ใบแจ้งถูกลบแล้ว: บอกเลขเรื่องเอง
for t in seen:
    jobs = collections.defaultdict(list)
    for j in db.jobs.find({"trace": t, "status": "FAILED", "failed_to": {"$exists": True}}).sort("created_at", 1): jobs[j["box"]].append(j)
    for box, js in jobs.items():
        if db.jobs.find_one({"trace": t, "box": box, "status": "DONE"}): continue
        pkt = db.packets.find_one({"_id": js[0]["took"][0]})
        s = json.loads(rd(next(i for i in pkt["items"] if i["name"].endswith("_ชิ้นแปล.json"))))
        port, ed, lang, country, script = w5.BY_PORT[s["พอร์ต"]]
        name = f"{s['รหัสข่าว']}.{ed.upper()}"; fix = hand.get(name, {})
        want = {"T": {"text": s["พาดหัว"], "kind": "พาดหัว"}, **{u["id"]: u for u in s["ชิ้น"] if u["id"]}}
        allowed = w5.all_keys([w["text"] for w in want.values()] + [json.dumps(s["หัวเว็บไทย"], ensure_ascii=False)])
        tries = [a for j in js for a in answers(j)]
        got, left = {}, []
        for k, w in want.items():
            cand = [dash(fix["ชิ้น"][k])] if k in fix.get("ชิ้น", {}) else [dash(str(x.get("ข้อความ") or "").strip()) for a in tries for x in a.get("แปล") or [] if str(x.get("รหัส") or "").strip().strip("⟦⟧") == k]
            cand = [w5.west_years(x, w["text"]) for x in cand if x]
            good = [x for x in cand if not piece_bad(k, x, w, script, allowed)]
            if good: got[k] = good[-1]
            elif cand and k in fix.get("ยอม", {}): got[k] = cand[-1]
            else: left.append((k, w["text"], list(dict.fromkeys(cand)), piece_bad(k, cand[-1], w, script, allowed) if cand else ["ไม่มีคำตอบ"]))
        webs = []
        for a in tries:
            v = {k: ([w5.tidy_phrase(x) for x in y] if isinstance(y, list) else dash(str(y))) for k, y in (a.get("หัวเว็บ") or {}).items()}
            if fix.get("impact"): v["impact"] = fix["impact"]
            v |= fix.get("หัวเว็บ", {})
            bad = w5.web_problems(v, script)
            if not bad: bad = [f"{k}: {x}" for k in ("excerpt", "verdict") if k not in fix.get("ยอม", {}) for x in w5.number_problems(s["หัวเว็บไทย"][k], v[k], allowed)]
            webs.append((len(bad), v, bad))
        web = min(webs, key=lambda x: x[0]) if webs else (9, {}, ["ไม่มีคำตอบ"])
        c["ฉบับ"] += 1
        if left or web[0]:
            c["ยังต้องแก้มือ"] += 1; print(f"\n=== {name} ({len(tries)} คำตอบ) {t}")
            for k, src, cand, bad in left: print(f"  [{k}] {bad}\n     ไทย: {src}" + "".join(f"\n     แปล: {x}" for x in cand[-3:]))
            if web[0]: print("  [หัวเว็บ]", web[2], "\n     ไทย:", s["หัวเว็บไทย"]["impact"], "".join(f"\n     แปล: {x[1].get('impact')}" for x in webs[-3:]))
            continue
        c["ครบ"] += 1
        whole = "\n".join(got.values()); odd = w5.script_problem(whole, script); assert not odd, (name, odd)
        text = w5.build_translation(s, {k: w5.put_links(v, s["ลิงก์"]) for k, v in got.items()}, {k: (v.strip() if isinstance(v, str) else [x.strip() for x in v]) for k, v in web[1].items()})
        if lang == "en": text = re.sub(r"\b(\d{1,2})\.(\d{2})(?=(?:[–-]\d{1,2}[.:]\d{2})? (?:Thailand|Thai|Bangkok) time)", r"\1:\2", text)  # กติกาบังคับจุด แต่อังกฤษใช้ 20:30
        if "--go" in sys.argv: (OUT / t).mkdir(parents=True, exist_ok=True); (OUT / t / f"{name}.md").write_text(text, encoding="utf-8")
print("\n", dict(c))
