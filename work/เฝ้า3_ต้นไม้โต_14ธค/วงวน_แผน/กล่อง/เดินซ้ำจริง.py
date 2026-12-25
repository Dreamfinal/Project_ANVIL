"""0 token · เดินวงซ้ำด้วยคำตอบจริงของ AI จากรอบใน Dev (อ่านจาก log) กับโค้ดกล่องล่าสุด · python เดินซ้ำจริง.py <โฟลเดอร์รัน> <รหัสข่าว>"""
import gzip, json, sys  # noqa: E401
from pathlib import Path
import gridfs, pymongo  # noqa: E401
import เดินปลอม as W
H = Path(__file__).resolve().parent
R, C = H.parent / sys.argv[1], sys.argv[2]
M = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
D, B = M[M.anvil.factory_dbs.find_one({"name": "เฝ้า 3 เจาะข้อมูล Dev"})["db"]], gridfs.GridFSBucket(M.anvil, bucket_name="blobs")
rid = (R / "run.txt").read_text(encoding="utf-8")
real = {}
for j in D.jobs.find({"run_id": rid}).sort("created_at", 1):
    if not j.get("logs") or not j["box"].startswith("b_v2w3_53"):
        continue
    raw = B.open_download_stream_by_name(j["logs"][-1]["sha256"]).read()
    t = (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8", "replace")
    a = [x for x in t.splitlines() if x.startswith('{"port"')]
    real.setdefault(j["box"].removeprefix("b_v2w3_"), []).append(json.loads(a[-1]) if a else None)
for r_, a in enumerate(real["53"], 1):  # ANVIL เก็บลิงก์เป็นรหัส [turn…] ใน log: จับคู่กับลิงก์จริงผ่านผลของกล่องด้วยคำยก
    doc = json.loads((R / f"ผล/53-{r_}-out/_ข้อเท็จจริงกิ่ง-{C}.json").read_text(encoding="utf-8"))
    flat = lambda s: "".join(str(s).split())  # noqa: E731
    by = {flat(f["คำยก"]): doc["แหล่ง"][f["แหล่ง"]]["url"] for f in doc["ข้อเท็จจริง"]} | {flat(h["คำยก"]): h["url"] for h in doc.get("พบแต่ตรวจไม่ได้", [])}
    ids = {f["url"]: by[flat(f["คำยก"])] for b in a["record"]["กิ่ง"] for f in b["ข้อเท็จจริง"] if flat(f["คำยก"]) in by}
    txt = json.dumps(a, ensure_ascii=False)
    for k, u in ids.items():
        txt = txt.replace(json.dumps(k), json.dumps(u))
    real["53"][r_ - 1] = json.loads(txt)
print({k: [bool(x) for x in v] for k, v in real.items()})
src = R / "ผล/52-1-out"
start = {p.relative_to(src).as_posix().removeprefix(C + "/"): p.read_bytes() for p in src.rglob("*") if p.is_file()}
urls = lambda x: [x] if isinstance(x, str) and x.startswith("http") else [u for v in (x.values() if isinstance(x, dict) else x if isinstance(x, list) else []) for u in urls(v)]  # noqa: E731
web_of = lambda a: json.dumps({"pages": [{"url": u} for u in dict.fromkeys(urls(a))]}).encode()  # noqa: E731  รายการหน้าไม่ได้เก็บใน log จึงถือว่าเครื่องมือเปิดทุกลิงก์ในคำตอบ
OLD53 = W.L4 / "ใหม่/ขึ้นDevรอบ1/53.rules.py"
for name, rule53 in (("ฉบับแก้", W.RULE["53"]), ("5.3เก่า+5.3ขใหม่", OLD53)):
    print(f"\n===== {name}")
    W.RULE["53"], files, port, r = rule53, start, "ยังโต", 0
    while port == "ยังโต":
        for k, b in (("53", "53"), ("53ข", "53k"), ("ตัด", "53cut"), ("แตก", "53grow")):
            def say(_p, _f, b=b, r=r, name=name):
                got = real[b][r] if r < len(real[b]) and (b in ("53", "53k") or name != "ฉบับแก้") else None
                print("        ใช้คำตอบจริง", b, r + 1, "" if got else "· ไม่มี ใช้ของปลอม")
                return got or (W.cut_rows(_p, []) if b == "53cut" else W.grow_rows(_f, []) if b == "53grow" else {"port": "ผลกิ่ง", "record": {"แถว": []}})
            port, files, _, err = W.box(k, files, f"ซ้ำ-{name[:4]}-{r}-{k}", say, web_of(real["53"][r]) if k == "53" and r < len(real["53"]) else None)
            assert port != "พัง", err
        r += 1
    W.check(files)
    d = W.J(files, "_ข้อเท็จจริงกิ่ง-")
    for f in d["ข้อเท็จจริง"]:
        print("  ", f["รหัส"], f["ตรวจคำยก"], f["ข้อความ"])
    out = W.finish(files, f"ซ้ำ-{name[:4]}", C)
    qc = json.loads(next(t for n, t in out.items() if n.startswith("ก่อนตรวจ/_QC-")))
    print("  6.1:", {k: q["ตัดสิน"] for k, q in qc.items()})
    W.RULE["53"] = rule53
