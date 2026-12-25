"""ใส่ 4.1ข รุ่น 2.10 ลงเฝ้า 1 และ 2.0ก 2.0ข ลงเฝ้า 2 ของจริงพร้อมกัน (14 ธ.ค. 2569 · คุณTop "ใส่เลย แล้วปิดงานนี้")
แก้เฉพาะคู่มือ แบบฟอร์ม กติกา ของ 3 กล่อง · ท่อ Note ของที่คาอยู่ และกล่องอื่นไม่แตะ · เฝ้า 2 ก่อน (ตัวใหม่รับของแบบเดิมได้) แล้วเฝ้า 1
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่อง หรือของในโรงงานไม่ใช่ฉบับที่คาด · สำรองก่อนที่ สำรอง_ก่อนติดตั้ง.json
  python ติดตั้ง.py            ดูอย่างเดียว
  python ติดตั้ง.py --go       ใส่
  python ติดตั้ง.py --back --go  ย้อนกลับทั้งสามกล่อง (เฝ้า 1 ก่อน)"""
import copy, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"; H = Path(__file__).resolve().parent; GO, BACK = "--go" in sys.argv, "--back" in sys.argv; CID = "claude-210"
SAVE = H / "สำรอง_ก่อนติดตั้ง.json"; W2 = H.parents[1] / "เฝ้า2_ด่านขนาด_6ธค" / "ใหม่"
sha = lambda b: hashlib.sha256(b).hexdigest(); norm = lambda p: p.read_text(encoding="utf-8").replace("\r\n", "\n")
T = [  # โรงงาน · กล่อง · โฟลเดอร์ใหม่ · โฟลเดอร์ฉบับที่คาดว่าอยู่ตอนนี้ · ชื่อ Agent · คำอธิบายกล่อง (None = ไม่เปลี่ยน)
    ("เฝ้า 2 ตั้งประเด็น", "b_v2w2_20a", H / "เฝ้า2/2.0ก คิดผู้อ่าน", W2 / "2.0ก คิดผู้อ่าน", "2.0ก คิดผู้อ่าน · รับชนิดใหม่ 14ธค", None),
    ("เฝ้า 2 ตั้งประเด็น", "b_v2w2_20b", H / "เฝ้า2/2.0ข ด่านขนาด", W2 / "2.0ข ด่านขนาด", "2.0ข ด่านขนาด · เกิน 2% 14ธค", None),
    ("เฝ้า 1 เฝ้าคู่แข่ง", "b_v2w1_41b", H / "เฝ้า1/4.1ข News Value", H.parent / "ใหม่/4.1ข News Value", "4.1ข News Value รุ่น 2.10 · บริการล่ม + 2% 14ธค",
     "รุ่น 2.10 (14 ธ.ค.): เพิ่มข่าวบริการล่มหรือข้อมูลผู้ใช้รั่ว · ราคาตลาดผ่านเมื่อเกิน 2% ในวันเดียว · หัวข่าวตลาดไทยโปรแกรมตัดสินเองไม่เรียก AI · ต้องใช้คู่กับ 2.0ก รุ่น 14 ธ.ค. ในเฝ้า 2 · ย้อนกลับ work/เฝ้า1_ด่านประตู_6ธค/รุ่น2.10/ติดตั้ง.py"),
]
def call(m, p, b=None, raw=None):
    r = urllib.request.Request(API + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")
q = urllib.parse.quote
doc = lambda f: call("POST", f"/api/live/{q(f)}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
agent = lambda f, i: call("POST", f"/api/flows/{q(f)}/agents/full", {"ids": [i]})["agents"][0]
node = lambda d, b: next(x for x in d["nodes"] if x["id"] == b)
def active(f):
    out = ["รอบที่ Server เริ่มเอง"] if call("GET", f"/api/flows/{q(f)}/server-run").get("run") else []
    rs = call("GET", f"/api/flows/{q(f)}/runs?limit=200")
    for x in rs if isinstance(rs, list) else rs["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}"); st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"): out.append(f"{x['run_id']} {st['state']}")
    return out
def pack(d):
    """โฟลเดอร์กล่อง → (คู่มือ, {schema, rules: (ชื่อ, ไบต์)})"""
    return norm(d / "AGENTS.md"), {k: (p.name, p.read_bytes()) for k, g in (("schema", "*.schema.json"), ("rules", "*.rules.py")) for p in [next(d.glob(g))]}
fp = lambda df: (sha(df["agents_md"].replace("\r\n", "\n").strip().encode())[:10], df["form"]["schema"]["sha256"][:10], df["form"]["rules"]["sha256"][:10])
want = lambda pk: (sha(pk[0].strip().encode())[:10], sha(pk[1]["schema"][1])[:10], sha(pk[1]["rules"][1])[:10])
facs = list(dict.fromkeys(t[0] for t in T))
for f in facs:
    on = active(f); print(f, "รอบรัน:", on or "ไม่มี")
    if on and GO: sys.exit("ไม่แก้: ยังมีรอบรัน")
todo = []
for f, b, new, old, name, detail in T:
    r = doc(f); n = node(r["doc"], b); e = n["executor"]; ag = agent(f, e["agent"]["id"])
    exp = want(pack(new if BACK else old)); users = [x["id"] for x in r["doc"]["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == ag["id"]]
    ck = {"กล่องตรงที่คาด": fp(e) == exp, "Agent ตรงที่คาด": fp(ag["def"]) == exp, "ฉบับล่าสุด": e["agent"]["rev"] == ag["rev"], "ใช้กล่องเดียว": users == [b], "ไม่มีคนเปิดตั้งค่า": b not in json.dumps(r["locks"])}
    print(b, n["label"], ck, fp(e), "→", "ของสำรอง" if BACK else want(pack(new)))
    if not all(ck.values()): sys.exit("ไม่แก้: ไม่ตรงกับที่คาด")
    todo.append((f, b, new, name, detail, n, ag))
if not GO: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
if BACK: saved = json.loads(SAVE.read_text(encoding="utf-8")); todo.reverse()
else:
    if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), **{b: {"node": n, "agent": ag} for _, b, _, _, _, n, ag in todo}}, ensure_ascii=False, indent=1), encoding="utf-8"); print("สำรองแล้ว", SAVE.name)
for f, b, new, name, detail, n, ag in todo:
    if BACK: df, name, detail = saved[b]["agent"]["def"], saved[b]["agent"]["name"], saved[b]["node"].get("detail")
    else:
        md, fl = pack(new); df = copy.deepcopy(ag["def"]); df["agents_md"] = md
        for k, (fn, raw) in fl.items(): call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); df["form"][k] = {"name": fn, "sha256": sha(raw), "size": len(raw)}
    before = doc(f)
    a = call("PUT", f"/api/flows/{q(f)}/agents/{ag['id']}", {"name": name, "def": df, "base": ag["rev"]}); a = a.get("agent", a)
    ex = {**{k: v for k, v in n["executor"].items() if k != "agent"}, "agents_md": df["agents_md"], "form": df["form"], "agent": {k: a[k] for k in ("id", "name", "rev")}}
    s = call("POST", f"/api/live/{q(f)}/sync", {"cid": CID, "epoch": before["epoch"], "since": before["rev"], "selected": [], "want": [], "ops": [{"k": "node", "id": b, "set": {"executor": ex, **({"detail": detail} if detail is not None else {})}}]})
    call("POST", f"/api/live/{q(f)}/flush", {}); after = doc(f)["doc"]; m = node(after, b); lib = agent(f, ag["id"])
    ok = fp(m["executor"]) == fp(df) == fp(lib["def"]) and m["executor"]["agent"]["rev"] == lib["rev"]
    strip = lambda x: {k: v for k, v in x.items() if k not in ("executor", "detail")}
    rest = [x for x in after["nodes"] if x["id"] != b] == [x for x in before["doc"]["nodes"] if x["id"] != b] and after["edges"] == before["doc"]["edges"] and strip(m) == strip(n)
    print(f, b, "ใส่แล้ว" if ok else "ไม่ตรง!", "· ส่วนอื่นเหมือนเดิม" if rest else "· ส่วนอื่นเปลี่ยน ตรวจดู!", "· ที่ไม่รับ", s.get("fix"))
    if not ok: sys.exit("หยุด · ย้อนกลับด้วย --back --go หรือดูไฟล์สำรอง")
for f in facs: print(f, "ตรวจผัง", call("GET", f"/api/flows/{q(f)}/check")["counts"])
