"""ใส่ฉบับ "เขียนสั้นไปเจาะลำต้น" (ใหม่/<v2|Dev>/) ลงโรงงานเฝ้าคู่แข่ง v2 หรือ Dev · 17 ธ.ค. 2569 (ลอกจาก ../ทุกประเทศ_v2_17ธค/ติดตั้ง.py)
  python ติดตั้ง.py v2|Dev              ดูอย่างเดียว
  python ติดตั้ง.py v2|Dev --go         ใส่ (สำรองของเดิมไว้ใน สำรอง_<v2|Dev>.json ก่อน)
  python ติดตั้ง.py v2|Dev --คืน --go   ย้อนกลับจากไฟล์สำรอง
แก้เฉพาะ Agent ของ 2.0ค (เฝ้า 2) และ 5.1/5.2/5.4 (เฝ้า 3 ใช้กติกาไฟล์เดียวกัน) · ท่อ ของที่คาอยู่ Note และกล่องอื่นไม่แตะ
ลำดับ: ใส่ เฝ้า 3 ก่อน เฝ้า 2 (ข่าวที่ติดธงต้องเจอ 5.1 ฉบับใหม่) · คืน เฝ้า 2 ก่อน เฝ้า 3
หยุดเองถ้า: ของในโรงงานไม่ใช่ฉบับที่คาด (เดิม/) · รอบที่วิ่งอยู่ไม่ถูกหยุด ใช้กติกาเดิมจนเปิดรอบใหม่"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"
SIDE = sys.argv[1]; assert SIDE in ("v2", "Dev"); GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
SAVE = H / f"สำรอง_{SIDE}.json"; OLD, NEW = H / "เดิม" / SIDE, H / "ใหม่" / SIDE
FAC = {"เฝ้า 1": "เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2": "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3": "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4": "เฝ้า 4 เขียน"}
q = lambda s: urllib.parse.quote(s, safe="")  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
norm = lambda b: b.replace(b"\r\n", b"\n").strip()  # noqa: E731


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=180).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def files_of(d: Path):
    """โฟลเดอร์กล่อง → {"agents_md": text | None, "schema": (ชื่อ, ไบต์) | None, "rules": … }"""
    md = d / "AGENTS.md"
    out = {"agents_md": md.read_bytes().decode("utf-8-sig").replace("\r\n", "\n") if md.exists() else None}
    for k, pat in (("schema", "*.schema.json"), ("rules", "*.rules.py")):
        p = next(d.glob(pat), None); out[k] = (p.name, p.read_bytes()) if p else None
    return out


def fp_def(df):
    f = df.get("form") or {}
    return (sha(norm(df.get("agents_md", "").encode())), (f.get("schema") or {}).get("sha256"), (f.get("rules") or {}).get("sha256"))


def fp_files(x, df):
    f = df.get("form") or {}
    return (sha(norm(x["agents_md"].encode())) if x["agents_md"] is not None else sha(norm(df.get("agents_md", "").encode())),
            sha(x["schema"][1]) if x["schema"] else (f.get("schema") or {}).get("sha256"),
            sha(x["rules"][1]) if x["rules"] else (f.get("rules") or {}).get("sha256"))


boxes = []
for meta in sorted(NEW.rglob("_กล่อง.json"), key=lambda p: (p.relative_to(NEW).parts[0] != "เฝ้า 3") != BACK):
    rel = meta.parent.relative_to(NEW); fac = f"{FAC[rel.parts[0]]} {SIDE}"; m = json.loads(meta.read_text(encoding="utf-8"))
    boxes.append((fac, m["id"], m["label"], OLD / rel, NEW / rel))
facs = list(dict.fromkeys(b[0] for b in boxes))
going = {f: call("GET", f"/api/flows/{q(f)}/going")["runs"] for f in facs}
print("รอบที่วิ่งอยู่:", {f: len(r) for f, r in going.items()})
if any(going.values()):  # ไม่หยุดรอบของใคร: รอบที่วิ่งอยู่ใช้ผังฉบับของมันต่อ (version_id) · ฉบับเก่ากับใหม่ปนกันไม่พัง (ข่าวติดธงเจอ 5.1 เก่า = แตกกิ่งตามปกติ)
    print("เตือน: รอบที่วิ่งอยู่ยังใช้กติกาเดิมจนกว่าจะเปิดรอบใหม่")
saved = json.loads(SAVE.read_text(encoding="utf-8")) if BACK else None
plan = []
for fac, bid, label, od, nd in boxes:
    doc = call("POST", f"/api/live/{q(fac)}/sync", {"cid": "claude-world", "ops": [], "selected": [], "want": []})["doc"]
    n = next(x for x in doc["nodes"] if x["id"] == bid); aid = n["executor"]["agent"]["id"]
    ag = call("POST", f"/api/flows/{q(fac)}/agents/full", {"ids": [aid]})["agents"][0]
    users = [x["id"] for x in doc["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == aid]
    have = fp_def(ag["def"]); old = fp_files(files_of(od), ag["def"]); new = fp_files(files_of(nd), ag["def"])
    state = "ใหม่แล้ว" if have == new else "เดิม" if have == old else "ไม่ตรงทั้งสอง"
    print(f"{fac} | {label} | Agent {ag['name'][:40]} | ใช้ {len(users)} กล่อง | ตอนนี้ {state}")
    if not BACK and state == "ไม่ตรงทั้งสอง": sys.exit("ไม่แก้: ของในโรงงานไม่ใช่ฉบับที่คาด (มีคนแก้หลังเก็บ เดิม/) · รัน เก็บเดิม.py และ สร้าง.py ใหม่")
    plan.append((fac, bid, label, nd, ag, users, state))
if not GO: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
if not BACK:
    if SAVE.exists(): sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "agents": {f"{fac}|{ag['id']}": ag for fac, _, _, _, ag, _, _ in plan}}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("สำรองแล้ว", SAVE.name)
done = set()
for fac, bid, label, nd, ag, users, state in plan:
    if (fac, ag["id"]) in done: continue
    done.add((fac, ag["id"]))
    if BACK:
        df = saved["agents"][f"{fac}|{ag['id']}"]["def"]
    else:
        if state == "ใหม่แล้ว": continue
        x = files_of(nd); df = json.loads(json.dumps(ag["def"], ensure_ascii=False))
        if x["agents_md"] is not None: df["agents_md"] = x["agents_md"]
        for k in ("schema", "rules"):
            if x[k]:
                name, raw = x[k]; call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); df["form"][k] = {"name": name, "sha256": sha(raw), "size": len(raw)}
    a = call("PUT", f"/api/flows/{q(fac)}/agents/{ag['id']}", {"def": df, "base": ag["rev"]}); a = a.get("agent", a)
    want = fp_def(df); left = users
    for _ in range(30):  # ห้องผังส่ง Agent ใหม่ให้ทุกกล่องที่ใช้เอง ไม่ทันที
        call("POST", f"/api/live/{q(fac)}/flush", {}); doc = call("GET", f"/api/flows/{q(fac)}")
        left = [x["id"] for x in doc["nodes"] if x["id"] in users and fp_def(x["executor"]) != want]
        if not left: break
        time.sleep(1.5)
    print(fac, "|", label, "| Agent", "คืนแล้ว" if BACK else "ใส่แล้ว", "| กล่องที่ยังไม่ได้", left or "ไม่มี")
    if left: sys.exit("หยุด: บางกล่องยังไม่ได้ของใหม่ · ย้อนกลับด้วย --คืน --go")
for f in facs: print(f, "ตรวจผัง", call("GET", f"/api/flows/{q(f)}/check")["counts"])
