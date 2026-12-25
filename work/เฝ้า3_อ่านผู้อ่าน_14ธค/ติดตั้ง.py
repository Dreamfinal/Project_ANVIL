"""ใส่กติกา "อ่านผู้อ่านจาก _ผู้อ่าน-<รหัส>.json" ลง 7 กล่องของเฝ้า 3 จริง (14 ธ.ค. 2569 · คุณTop "ใส่เลย")
เหตุ: 4.1 พัง 10 งาน (run_04a15f7a_b2f7e257…) "ขาด ผู้อ่านเป้าหมาย (_คัดข่าว)" · ไฟล์จาก ../เฝ้า3_ลำต้น_6ธค/ใหม่/
เปลี่ยนแค่ไฟล์กติกา (rules) · คู่มือ แบบฟอร์ม โมเดล ท่อ และกล่องอื่นไม่แตะ · หยุดเองถ้าของจริงไม่ใช่ฉบับที่คาดหรือมีคนเปิดกล่องอยู่
  python ติดตั้ง.py              ดูอย่างเดียว
  python ติดตั้ง.py --go         ใส่ (สำรองก่อน)
  python ติดตั้ง.py --back --go  ย้อนกลับ"""
import copy, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
API = "http://127.0.0.1:8790"; H = Path(__file__).resolve().parent; W = H.parent / "เฝ้า3_ลำต้น_6ธค"; SAVE = H / "สำรอง_ก่อนติดตั้ง.json"
F = "เฝ้า 3 เจาะข้อมูล"; q = urllib.parse.quote(F); GO, BACK, CID = "--go" in sys.argv, "--back" in sys.argv, "claude-reader"
T = {"b_v2w3_41": "แก่นข่าว", "b_v2w3_42": "แก่นข่าว", "b_v2w3_43": "แก่นข่าว", "b_v2w3_51": "กิ่ง", "b_v2w3_52": "กิ่ง", "b_v2w3_53": "นักเจาะกิ่ง", "b_v2w3_54": "กิ่ง"}
sha = lambda b: hashlib.sha256(b).hexdigest()
def call(m, p, b=None, raw=None):
    r = urllib.request.Request(API + p, method=m, data=raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
agent = lambda i: call("POST", f"/api/flows/{q}/agents/full", {"ids": [i]})["agents"][0]
node = lambda d, b: next(x for x in d["nodes"] if x["id"] == b)
src = lambda w, k: (W / "ใหม่" / k / f"{k}.rules.py" if w == "ใหม่" else W / "ของจริง" / f"{k}.rules.py").read_bytes()
A, B = ("ใหม่", "ของจริง") if BACK else ("ของจริง", "ใหม่")
r = sync(); todo = []
for b, k in T.items():
    n = node(r["doc"], b); ex = n["executor"]; ag = agent(ex["agent"]["id"]); want = sha(src(A, k))
    users = [x["id"] for x in r["doc"]["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == ag["id"]]
    ck = {"กล่องตรงที่คาด": ex["form"]["rules"]["sha256"] == want, "Agent ตรงที่คาด": ag["def"]["form"]["rules"]["sha256"] == want, "ฉบับล่าสุด": ex["agent"]["rev"] == ag["rev"],
          "ใช้กล่องเดียว": users == [b], "ไม่มีคนเปิดตั้งค่า": b not in json.dumps(r["locks"])}
    print(n["label"], ck, want[:10], "→", sha(src(B, k))[:10]); todo.append((b, k, n, ag, all(ck.values())))
if not all(t[4] for t in todo): sys.exit("ไม่แก้: ไม่ตรงกับที่คาด")
if not GO: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
if not BACK:
    if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), **{b: {"node": n, "agent": ag} for b, _, n, ag, _ in todo}}, ensure_ascii=False, indent=1), encoding="utf-8")
for b, k, n, ag, _ in todo:
    raw = src(B, k); df = copy.deepcopy(ag["def"]); call("PUT", f"/api/blobs/{sha(raw)}", raw=raw)
    df["form"]["rules"] = {**df["form"]["rules"], "sha256": sha(raw), "size": len(raw)}
    a = call("PUT", f"/api/flows/{q}/agents/{ag['id']}", {"name": ag["name"], "def": df, "base": ag["rev"]}); a = a.get("agent", a)
    before = sync(); cur = node(before["doc"], b); ex = {**copy.deepcopy(cur["executor"]), "form": df["form"], "agent": {x: a[x] for x in ("id", "name", "rev")}}
    s = sync([{"k": "node", "id": b, "set": {"executor": ex}}], before); call("POST", f"/api/live/{q}/flush", {}); after = sync()["doc"]; m = node(after, b); lib = agent(ag["id"])
    same = lambda e: {x: v for x, v in e.items() if x not in ("form", "agent", "agents_md_ref")}
    ok = m["executor"]["form"]["rules"]["sha256"] == lib["def"]["form"]["rules"]["sha256"] == sha(raw) and m["executor"]["agent"]["rev"] == lib["rev"]
    rest = same(m["executor"]) == same(n["executor"]) and m["executor"]["form"]["schema"] == n["executor"]["form"]["schema"] and lib["def"].get("agents_md") == ag["def"].get("agents_md") \
        and {x: v for x, v in m.items() if x != "executor"} == {x: v for x, v in cur.items() if x != "executor"}
    print(n["label"], "ใส่แล้ว" if ok else "ไม่ตรง!", "· ส่วนอื่นเหมือนเดิม" if rest else "· ส่วนอื่นเปลี่ยน ตรวจดู!", "· ที่ไม่รับ", s.get("fix") or "ไม่มี")
    if not ok: sys.exit("หยุด · ย้อนกลับด้วยไฟล์สำรอง")
print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])
