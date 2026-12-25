"""เฝ้า 2 ตั้งประเด็น · ติดตั้งกรุ๊ป "2 · ตั้งประเด็น v3" ของสาย v2 (เตรียม 4 ธ.ค. 2569 · กติกาเตรียมติดตั้ง.md)

หลัง:  รับ · ข่าวคัดแล้ว v2 (t_v2_in_w2 · ไม่เริ่มเอง)
         → [กรุ๊ป 2 · ตั้งประเด็น v3: 2.1 บก.กลุ่มผู้อ่าน → 2.2 บก.ตั้งประเด็น ─ใบงาน→ ออก]
         → ส่งไป เฝ้า 3 · ใบงาน v2 (t_v2_send_w2 → เฝ้า 3 ช่อง t_v2_in_w3)
       งานพังของ 2.1 · พักงาน/งานพังของ 2.2 → 2.3 พักงาน (กล่องเก็บของ ช่องออกปิด)
ไม่แตะของทีมเลย: ไม่ลบ ไม่แก้ ไม่ต่อท่อกับกล่อง/เกตของทีม (สายนี้เริ่มจากเกตรับของตัวเอง)

ของที่ใส่ = โหนดและท่อใน เพิ่ม.json ตามที่เขียนใน ผังหลัง.json ทุกช่อง (ทำโดย ทำผังหลัง.py) · ไฟล์กล่องจาก work/v2/B_ตั้งประเด็น/ใหม่/
หยุดเองถ้า: ไฟล์ใน ใหม่/ ไม่ตรงผังหลัง · มีรอบรันค้าง · รหัสที่จะสร้างมีอยู่แล้ว · ที่วางกรุ๊ปมีของทีมอยู่แล้ว
            · มีคนเปิดกล่องที่จะแตะ · ชื่อ Agent ซ้ำในคลัง · ผังลองประกอบแล้วมี error ใหม่ · ตรวจผังหลังติดตั้งเจอ error ใหม่
ไม่ใส่ --go = ดูอย่างเดียว (มีแค่ GET กับ sync ที่ ops ว่าง) · --go = สำรอง → อัปไฟล์ → สร้าง Agent → ใส่ผังในห้อง → flush
            → ตรวจผัง → ตั้งวาล์ว · ย้อนกลับ: ย้อนกลับ.py
รัน: PYTHONIOENCODING=utf-8 server/.venv/Scripts/python.exe "work/v2/ติดตั้ง/เฝ้า2/ติดตั้ง.py" [--go]
"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
API, F = "http://127.0.0.1:8790", "เฝ้า 2 ตั้งประเด็น"
QF = urllib.parse.quote(F)
W1, W3 = "เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 3 เจาะข้อมูล"
H = Path(__file__).resolve().parent
V2 = H.parents[1]
ROOT = V2.parents[1]
NEW = V2 / "B_ตั้งประเด็น" / "ใหม่"
SNAP = V2 / "_ของจริง_20261204_ก่อนติดตั้ง" / F / "ผัง.json"
GO = "--go" in sys.argv
CID = "claude-v2-w2" if GO else "claude-v2-read-B"
CATEGORY = "2 · ตั้งประเด็น v3"  # กลุ่มของ Agent ในคลัง = ชื่อกรุ๊ป
PARK, RECV, SEND = "t_v2w2_park", "t_v2_in_w2", "t_v2_send_w2"
SEND_W1, INBOX_W3 = "t_v2_send_w1", "t_v2_in_w3"
STEP = [0]


def say(text: str) -> None:
    STEP[0] += 1
    print(f"\n[{STEP[0]}] {text}")


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def saved(flow: str) -> dict:
    d = call("GET", f"/api/flows/{urllib.parse.quote(flow)}")
    return d.get("doc", d)


def frame(n: dict) -> tuple[int, int, int, int]:
    k = n.get("kind")
    w, h = (int(n.get("w") or 400), int(n.get("h") or 260)) if k == "group" else (165, 82) if k == "gate" else (231, 124)
    return int(n.get("x") or 0), int(n.get("y") or 0), w, h


def overlap(a, b) -> bool:
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def local_compile(nodes: list, edges: list) -> list:
    """compile_flow ของ Server (อ่านไฟล์ในเครื่อง ไม่เรียก Server) → [(ระดับ, รหัส, โหนด, ข้อความ)] ที่ไม่ใช่ info"""
    sys.path.insert(0, str(ROOT / "server"))
    from anvil.compile import compile_flow
    r = compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": nodes, "edges": edges})
    return sorted({(i["level"], i["code"], i.get("node") or "", i["message"][:200]) for i in r["issues"] if i["level"] != "info"})


def check_issues() -> tuple[set, dict]:
    """ตรวจผังของ Server (GET /check · อ่านอย่างเดียว) → ({(ระดับ, รหัส, กล่อง/ท่อ, ข้อความ)}, จำนวนแต่ละระดับ)"""
    c = call("GET", f"/api/flows/{QF}/check")
    return {(i.get("level"), i.get("code"), i.get("box") or i.get("pipe") or "", (i.get("message") or "")[:200])
            for i in c.get("issues", []) if i.get("level") in ("error", "warning")}, c.get("counts")


add = json.loads((H / "เพิ่ม.json").read_text(encoding="utf-8"))
after = json.loads((H / "ผังหลัง.json").read_text(encoding="utf-8"))
NEW_N = [n for n in after["nodes"] if n["id"] in add["nodes"]]
NEW_E = [e for e in after["edges"] if e["id"] in add["edges"]]
assert [n["id"] for n in NEW_N] == add["nodes"] and len(NEW_E) == len(add["edges"]), "ผังหลัง.json กับ เพิ่ม.json ไม่ตรงกัน"
OURS = set(add["nodes"])
BOXES = [n for n in NEW_N if n.get("kind") == "box"]
NAMES = {n["id"]: n["executor"]["agent"]["name"] for n in BOXES}

# ---------------------------------------------------------------- 1) ไฟล์ในเครื่อง
say("ไฟล์กล่องใน work/v2/B_ตั้งประเด็น/ใหม่/ ตรงกับ ผังหลัง.json")
BLOBS, bad = {}, []
for n in BOXES:
    ex = n["executor"]
    folder = NEW / n["label"]
    if (folder / "AGENTS.md").read_bytes().decode("utf-8") != ex["agents_md"]:
        bad.append(f"{n['label']}: AGENTS.md")
    for k in ("schema", "rules"):
        r = ex["form"][k]
        b = (folder / r["name"]).read_bytes()
        if hashlib.sha256(b).hexdigest() != r["sha256"] or len(b) != r["size"]:
            bad.append(f"{n['label']}: {r['name']}")
        BLOBS[r["sha256"]] = (r["name"], b)
    print(f"  {n['label']}: AGENTS.md {len(ex['agents_md']):,} ตัวอักษร · {ex['form']['schema']['name']} · {ex['form']['rules']['name']}")
if bad:
    sys.exit(f"ไม่ติดตั้ง: ไฟล์ใน ใหม่/ ถูกแก้หลังทำผังหลัง {bad} · รัน ทำผังหลัง.py ใหม่ แล้วตรวจอีกรอบ")
cross = [e["id"] for e in NEW_E if not {e["from"]["node"], e["to"]["node"]} <= OURS]
if cross:
    sys.exit(f"ไม่ติดตั้ง: ท่อใหม่ต่อกับของทีม {cross} (แผนนี้ต้องไม่แตะของทีม)")
print("  ท่อใหม่ทั้ง", len(NEW_E), "เส้น ต่อเฉพาะของใหม่ · แตะของทีม:", add["แตะของทีม"] or "ไม่มี")

# ---------------------------------------------------------------- 2) ไม่มีรอบค้าง
say("ไม่มีรอบรันค้างในเฝ้า 2")
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("ไม่ติดตั้ง: มีรอบที่ Server เริ่มเองกำลังรัน · รอให้จบก่อน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
live_runs = []
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st.get("state") not in ("stopped", "finished", "cancelled", "failed"):
        live_runs.append(f"{x['run_id']} ({st.get('state')})")
if live_runs:
    sys.exit(f"ไม่ติดตั้ง: รอบยังไม่จบ {live_runs}")
print("  ไม่มีรอบค้าง (ดู", len(rs if isinstance(rs, list) else rs["runs"]), "รอบล่าสุด)")

# ---------------------------------------------------------------- 3) ผังตอนนี้
say("ผังตอนนี้ (ห้องสด) เทียบกับ _ของจริง_20261204_ก่อนติดตั้ง")
r0 = doc()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
Ed = {e["id"]: e for e in d["edges"]}
snap = json.loads(SNAP.read_text(encoding="utf-8"))
SN = {n["id"]: n for n in snap["nodes"]}
SE = {e["id"]: e for e in snap["edges"]}
print(f"  ห้อง rev {r0['rev']} · โหนด {len(N)} (ตอนดึง {len(SN)}) · ท่อ {len(Ed)} (ตอนดึง {len(SE)})")
moved = sorted({*N} ^ {*SN} | {k for k in N.keys() & SN.keys() if N[k] != SN[k]})
emoved = sorted({*Ed} ^ {*SE} | {k for k in Ed.keys() & SE.keys() if Ed[k] != SE[k]})
print("  ต่างจากตอนดึง (ข้อมูลเฉยๆ ไม่ได้แตะ):", (moved + emoved) or "ไม่มี")
exists = [i for i in [*add["nodes"], *add["edges"]] if i in N or i in Ed]
if exists:
    sys.exit(f"ไม่ติดตั้ง: รหัสที่จะสร้างมีอยู่แล้ว {exists} (ติดตั้งไปแล้ว? ดู ย้อนกลับ.py)")
top = [n for n in d["nodes"] if not n.get("parent")]
hit = [(n["label"], t.get("label") or t["id"]) for n in NEW_N if not n.get("parent") for t in top if overlap(frame(n), frame(t))]
if hit:
    sys.exit(f"ไม่ติดตั้ง: ที่วางของใหม่มีของอยู่แล้ว {hit} · รัน ทำผังหลัง.py กับผังล่าสุด")
print("  รหัสใหม่ยังไม่มีในผัง · ที่วาง (ใต้ของทีม y ตั้งแต่", min(n["y"] for n in NEW_N if not n.get("parent")), ") ว่าง")
locks = r0.get("locks") or []
mine = [lk for lk in locks if lk.get("key") in OURS]
print("  คนที่เปิดตั้งค่ากล่องอยู่:", [f"{lk.get('name')} → {lk.get('key')}" for lk in locks] or "ไม่มี")
if mine:
    sys.exit(f"ไม่ติดตั้ง: มีคนเปิดกล่องที่จะแตะ {mine}")

# ---------------------------------------------------------------- 4) คลัง Agent
say("คลัง Agent ของเฝ้า 2: ชื่อใหม่ไม่ซ้ำ")
lib = call("GET", f"/api/flows/{QF}/agents")
names = {a["name"]: a["id"] for a in lib["agents"]}
print("  มีอยู่", len(names), "ตัว:", ", ".join(sorted(names)))
dup = [x for x in NAMES.values() if x in names]
if dup:
    sys.exit(f"ไม่ติดตั้ง: ชื่อ Agent ซ้ำในคลัง {dup}")
print("  จะสร้าง:", " · ".join(NAMES.values()), f"(กลุ่ม {CATEGORY})")

# ---------------------------------------------------------------- 5) ปลายข้ามเฝ้า (ดูอย่างเดียว ไม่หยุด)
say("ทางข้ามเฝ้า")
w3 = {n["id"]: n for n in saved(W3)["nodes"]}
ib = w3.get(INBOX_W3)
ok3 = bool(ib and (ib.get("gate") or {}).get("type") == "receive")
print(f"  เฝ้า 3 มีช่องรับ {INBOX_W3}:", f"มี ({ib.get('label')})" if ok3 else
      "ยังไม่มี → ตรวจผังจะเตือน INBOX_MISSING (ไม่ใช่ error) จนกว่าจะติดตั้งเฝ้า 3 · ลำดับที่ตกลงคือ 4 → 3 → 2 → 1")
w1 = {n["id"]: n for n in saved(W1)["nodes"]}
s1 = w1.get(SEND_W1)
print(f"  เฝ้า 1 มีเกตส่ง {SEND_W1}:", f"มี → {(s1.get('gate') or {}).get('inbox')}" if s1 else "ยังไม่มี (ติดตั้งเฝ้า 1 ทีหลัง · ระหว่างนี้เกตรับนี้ว่าง)")

# ---------------------------------------------------------------- 6) ลองประกอบผัง (ในเครื่อง)
say("ลองประกอบผัง = ผังตอนนี้ + ของใหม่ ด้วย compile_flow ของ Server (ในเครื่อง)")
before_c = local_compile(d["nodes"], d["edges"])
after_c = local_compile(d["nodes"] + NEW_N, d["edges"] + NEW_E)
new_c = [i for i in after_c if i not in before_c]
print("  ก่อน:", len(before_c), "ข้อ · หลัง:", len(after_c), "ข้อ · ใหม่:", new_c or "ไม่มี")
if any(i[0] == "error" for i in new_c):
    sys.exit("ไม่ติดตั้ง: ผังหลังมี error ใหม่")
base_issues, base_counts = check_issues()
print("  ตรวจผังของ Server ตอนนี้ (ก่อนติดตั้ง):", base_counts)

say("แผน")
plan = [f"สำรองทั้งผังและรายชื่อคลัง Agent → {H.name}/สำรอง_ก่อนติดตั้ง.json",
        f"อัปไฟล์แบบฟอร์มและกติกา {len(BLOBS)} ไฟล์ (PUT /api/blobs/<sha256>)",
        f"สร้าง Agent 2 ตัวในคลังเฝ้า 2: {' · '.join(NAMES.values())} → จดรหัสใน สร้างแล้ว.json",
        f"วางในห้อง: เกต {RECV} · กรุ๊ป {add['nodes'][1]} (2.1 · 2.2 · 2.3) · เกต {SEND} · ท่อ {len(NEW_E)} เส้น",
        "flush แล้วอ่านผังกลับมาเทียบทุกช่อง · ตรวจผัง (GET /check) ต้องไม่มี error ใหม่",
        f"ตั้งช่องออกของ 2.3 พักงาน ({PARK}) = ปิด · เกตรับไม่เริ่มเอง (autostart false อยู่ในเกตแล้ว)"]
print("\n".join("  · " + p for p in plan))
if not GO:
    sys.exit("\nดูอย่างเดียว ไม่ได้แก้อะไร (ใส่ --go เพื่อติดตั้ง)")

# ================================================================= --go
say("สำรอง")
(H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "doc": d, "agents": lib},
                                                    ensure_ascii=False, indent=1), encoding="utf-8")
print("  สำรอง_ก่อนติดตั้ง.json (ไม่แตะ Agent เดิม จึงเก็บแค่รายชื่อคลัง)")

say("อัปไฟล์")
for s, (name, b) in BLOBS.items():
    print("  ", name, call("PUT", f"/api/blobs/{s}", raw=b, ctype="application/octet-stream"))

say("สร้าง Agent")
made = {}
for n in BOXES:
    df = {k: v for k, v in n["executor"].items() if k != "agent"}
    a = call("POST", f"/api/flows/{QF}/agents", {"name": NAMES[n["id"]], "category": CATEGORY, "total": 1, "def": df})
    a = a.get("agent", a)
    if json.dumps(a["def"], sort_keys=True, ensure_ascii=False) != json.dumps(df, sort_keys=True, ensure_ascii=False):
        print("  คำเตือน: คลังเก็บ def ไม่ตรงที่ส่ง", n["label"])
    made[n["id"]] = a
    (H / "สร้างแล้ว.json").write_text(json.dumps({"agents": [{"box": k, "id": v["id"], "name": v["name"]} for k, v in made.items()]},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    print("  ", a["id"], a["name"], a["rev"][:12])

say("ใส่ผังในห้อง (คนที่เปิดอยู่เห็นทันที)")
want_nodes = []
for n in NEW_N:
    n = json.loads(json.dumps(n))
    if n["id"] in made:
        a = made[n["id"]]
        n["executor"] = {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
    want_nodes.append(n)
ops = [{"k": "node", "id": n["id"], "set": {k: v for k, v in n.items() if k != "id"}, "new": True} for n in want_nodes]
ops += [{"k": "edge", "id": e["id"], "v": {"from": e["from"], "to": e["to"]}} for e in NEW_E]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
fix = s.get("fix") or []
print("  ที่ห้องไม่รับ:", fix or "ไม่มี")
print("  flush", call("POST", f"/api/live/{QF}/flush", {}))

say("อ่านผังกลับมาเทียบ")
g = doc()["doc"]
GN = {n["id"]: n for n in g["nodes"]}
GE = {e["id"]: e for e in g["edges"]}
miss = [n["label"] for n in want_nodes if GN.get(n["id"]) != n]
miss += [f"ท่อ {e['id']}" for e in NEW_E if (GE.get(e["id"]) or {}).get("from") != e["from"] or (GE.get(e["id"]) or {}).get("to") != e["to"]]
gone = [k for k in N if k not in GN] + [k for k in Ed if k not in GE]
print("  ของใหม่ที่ไม่ตรง:", miss or "ไม่มี", "· ของเดิมที่หายไป:", gone or "ไม่มี")

say("ตรวจผังของ Server")
now_issues, now_counts = check_issues()
new_i = sorted(now_issues - base_issues)
print("  ก่อน", base_counts, "→ หลัง", now_counts)
print("  ข้อใหม่:", new_i or "ไม่มี")
if fix or miss or gone or any(i[0] == "error" for i in new_i):
    sys.exit("หยุด: ผลไม่ตรงที่คาด · ยังไม่ตั้งวาล์ว · ดูข้างบน แล้วตัดสินว่าจะแก้ต่อหรือรัน ย้อนกลับ.py --go")

say("ตั้งวาล์ว")
for v in add["วาล์ว"]:
    print("  ", v["ป้าย"], call("POST", "/api/valves", {"flow": F, "gate": v["รหัส"], "open": v["เปิด"]}))
print("\nติดตั้งเสร็จ · เกตรับ", RECV, "ไม่เริ่มเอง: ข่าวที่มาถึงรอคนกด ▶")
