"""เฝ้า 4 · ติดตั้งสาย v2: กรุ๊ป 6 นักเขียน GPT v2 · 7 นักเกลา GPT v2 (ชุด E) · 8 QC (ชุด F) + ช่อง "ส่ง QC" ในกรุ๊ป ChatGPT ของทีม
คุณTop 4 ธ.ค. 2569: "เริ่มได้เลยทั้งหมดนั่นอะ ฉันจะได้ตรวจว่านายต่อถูกไหม" (งานนี้ = เตรียม · Claude หลักตรวจแล้วติดตั้งเอง)
ช่อง "ส่ง QC" ในกรุ๊ปทีม: คุณTop อนุญาต 4 ธ.ค. ("เพิ่มได้") · เพิ่มอย่างเดียว ไม่แก้/ลบท่อเดิม

ของที่จะใส่ทั้งหมดอยู่ใน ผังหลัง.json + เพิ่ม.json (ทำโดย ทำผังหลัง.py) · รายการภาษาคนอยู่ใน รายการเปลี่ยน.md

หยุดเองถ้า: มีรอบรันค้าง · ผังจริงต่างจาก _ของจริง_20261204_ก่อนติดตั้ง ตรงที่จะแตะ · มีคนเปิดตั้งค่ากล่องที่จะแตะ
· รหัส/ชื่อ Agent ที่จะสร้างมีอยู่แล้ว · ไฟล์ในเครื่องไม่ตรง sha · ที่ที่จะวางมีของทีมอยู่แล้ว · ตรวจผังเจอ error/warning ใหม่
ไม่ใส่ --go = ดูอย่างเดียว (ใช้แค่ GET กับ sync อ่านอย่างเดียว ops: [] · ตรวจผังหลังด้วย compile_flow ในเครื่อง)
--go: สำรอง (สำรอง_ก่อนติดตั้ง.json) → อัปไฟล์ → สร้าง Agent 3 ตัว (จดใน ที่ติดตั้ง.json) → ops ในห้อง → flush → ตรวจว่าห้องเก็บครบ
      → ตรวจผัง (GET check) → ตั้งวาล์ว 16 ตัวตามที่วาด
ย้อนกลับ: ย้อนกลับ.py
"""
import copy
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
API, F = "http://127.0.0.1:8790", "เฝ้า 4 เขียน"
QF = urllib.parse.quote(F)
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
SNAP = H.parent.parent / "_ของจริง_20261204_ก่อนติดตั้ง" / "เฝ้า 4 เขียน" / "ผัง.json"
GO = "--go" in sys.argv
CID_READ, CID = "claude-v2-read-w4", "claude-v2-install-w4"
BACKUP, DONE = H / "สำรอง_ก่อนติดตั้ง.json", H / "ที่ติดตั้ง.json"
sys.path.insert(0, str(ROOT / "server"))
from anvil.compile import compile_flow  # noqa: E402

AFTER = json.loads((H / "ผังหลัง.json").read_text(encoding="utf-8"))
ADD = json.loads((H / "เพิ่ม.json").read_text(encoding="utf-8"))
SNAPF = json.loads(SNAP.read_text(encoding="utf-8"))
AN = {n["id"]: n for n in AFTER["nodes"]}
AE = {e["id"]: e for e in AFTER["edges"]}
SN = {n["id"]: n for n in SNAPF["nodes"]}
SE = {e["id"]: e for e in SNAPF["edges"]}
NEW_N, NEW_E = list(ADD["nodes"]), list(ADD["edges"])
TEAM_GROUPS = {t["รหัส"]: t for t in ADD["แตะของทีม"] if t["ชนิด"] == "พอร์ตออกของกรุ๊ปทีม"}
AGENT_TODO = "(สร้างตอนติดตั้ง)"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")
    except urllib.error.URLError as e:
        sys.exit(f"ต่อ Server ไม่ได้ ({API}): {e}")


def doc(cid=CID_READ):
    return call("POST", f"/api/live/{QF}/sync", {"cid": cid, "ops": [], "selected": [], "want": []})


def step(t):
    print(f"\n== {t}")


BLOCK: list[str] = []


def stop(msg):
    """--go: หยุดทันที · ดูอย่างเดียว: จดไว้ แล้วเช็กข้ออื่นต่อ (ให้เห็นครบทุกข้อในรอบเดียว)"""
    if GO:
        sys.exit("หยุด: " + msg)
    BLOCK.append(msg)
    print("  ✗ (ตอนติดตั้งจริงจะหยุดตรงนี้)", msg)


def compile_issues(nodes, edges):
    r = compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": nodes, "edges": edges})
    return {(i["level"], i["code"], i["message"]) for i in r["issues"] if i["level"] != "info"}


def shape(n):  # ส่วนที่ท่อใหม่พึ่ง: ชนิด กรุ๊ปแม่ พอร์ต ชนิดเกต
    return {k: n.get(k) for k in ("kind", "parent", "inputs", "outputs")} | {"gate": (n.get("gate") or {}).get("type")}


def frame(n):
    if n["kind"] == "group":
        return (n["x"], n["y"], n.get("w") or 400, n.get("h") or 260)
    return (n["x"], n["y"], 165, 110) if n["kind"] == "gate" else (n["x"], n["y"], 231, 120)


def hit(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


# ---------------------------------------------------------------- 1) ไม่มีรอบค้าง
step("1) รอบรันของเฝ้า 4")
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    stop("มีรอบที่ Server เริ่มเองกำลังรัน · รอให้จบก่อน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=50")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        # เฉพาะจุด (Claude หลัก 4 ธ.ค.): รอบของเบน10 สองรอบ (3 ธ.ค.) ค้างรอเครื่อง chat-api ที่ 🔌 ChatGPT API ของทีมมาวันเต็ม
        # รอบเดินด้วยผังรุ่นของตัวเอง (version_id) ของที่เพิ่มรอบนี้ไม่ไปถึงรอบนั้น · ยอมเฉพาะรอบที่บอกชื่อใน --ยอมรอบ=
        # และต้องไม่มีงานที่เครื่องกำลังทำ (มีแต่ READY) · ไม่หยุดหรือแตะรอบของทีม
        ok = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--ยอมรอบ=")]
        allowed = {r for a in ok for r in a.split(",") if r}
        if x["run_id"] in allowed and set((st.get("jobs") or {})) <= {"READY"}:
            print(f"รอบ {x['run_id']} ยัง {st['state']} แต่ยอมตาม --ยอมรอบ (มีแต่งานรอเครื่อง {st.get('jobs')} · เดินด้วยผังรุ่นเดิม)")
            continue
        stop(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
if not BLOCK:
    print("ไม่มีรอบค้าง")

# ---------------------------------------------------------------- 2) ผังจริงตอนนี้ ตรงกับที่เตรียมไว้ตรงที่จะแตะ
step("2) ผังจริงตอนนี้ เทียบกับ _ของจริง_20261204_ก่อนติดตั้ง")
r0 = doc()
LN = {n["id"]: n for n in r0["doc"]["nodes"]}
LE = {e["id"]: e for e in r0["doc"]["edges"]}
bad: list[str] = []
# ของทีมที่ท่อใหม่ต่อด้วย (ปลายท่อทุกเส้นที่ไม่ใช่ของใหม่) ต้องยังมีและรูปเดิม
anchors = sorted({e[k]["node"] for e in (AE[i] for i in NEW_E) for k in ("from", "to")} - set(NEW_N))
for a in anchors:
    if a not in LN:
        bad.append(f"ไม่พบ {SN[a]['label']} ({a})")
    elif shape(LN[a]) != shape(SN[a]):
        bad.append(f"{LN[a].get('label')} ({a}) ถูกแก้พอร์ต/กรุ๊ป/ชนิด หลังวันที่ดึงผัง")
# ท่อเดิมของสองกรุ๊ป ChatGPT ต้องครบและเหมือนเดิม (เราเพิ่มอย่างเดียว)
inside = {i for i, n in SN.items() if n.get("parent") in TEAM_GROUPS} | set(TEAM_GROUPS)
old_team = {i for i, e in SE.items() if {e["from"]["node"], e["to"]["node"]} & inside}
now_team = {i for i, e in LE.items() if {e["from"]["node"], e["to"]["node"]} & inside and i not in NEW_E}
for i in sorted(old_team | now_team):
    if i not in LE:
        bad.append(f"ท่อ {i} ของกรุ๊ป ChatGPT ทีม หายไป")
    elif i not in SE:
        bad.append(f"ท่อ {i} ของกรุ๊ป ChatGPT ทีม เพิ่มมาใหม่หลังวันที่ดึงผัง")
    elif (LE[i]["from"], LE[i]["to"]) != (SE[i]["from"], SE[i]["to"]):
        bad.append(f"ท่อ {i} ของกรุ๊ป ChatGPT ทีม ต่อไม่เหมือนเดิม")
for g, t in TEAM_GROUPS.items():
    if g in LN and LN[g].get("outputs") != t["ก่อน"]["outputs"]:
        bad.append(f"พอร์ตออกของ {t['ป้าย']} ไม่ใช่แบบที่คาดไว้")
# ที่ที่จะวางยังว่าง
tops_live = [n for n in LN.values() if not n.get("parent") and n["id"] not in NEW_N and n.get("kind") != "sticker"]
for n in (AN[i] for i in NEW_N if not AN[i].get("parent")):
    for o in tops_live:
        if "x" in o and hit(frame(n), frame(o)):
            bad.append(f"ที่วาง {n['label']} ทับ {o.get('label')} ({o['id']})")
print("ของทีมที่ต่อด้วย:", ", ".join(f"{SN[a]['label']}" for a in anchors))
print("ท่อเดิมของกรุ๊ป ChatGPT ทีม:", len(old_team), "เส้น")
if bad:
    print("\n".join("  ✗ " + b for b in bad))
    stop("ผังถูกแก้ไปจากที่เตรียมไว้ · ดึงผังใหม่แล้วรัน ทำผังหลัง.py ใหม่ก่อน")
else:
    print("ตรงที่จะแตะ: ตรงกับที่เตรียมไว้")

# ---------------------------------------------------------------- 3) รหัสใหม่ยังไม่มี · ไม่มีคนเปิดกล่องที่จะแตะ
step("3) รหัสใหม่ · คนที่เปิดผังอยู่")
exist = [i for i in NEW_N if i in LN] + [i for i in NEW_E if i in LE]
new_ports = {p["id"] for g, t in TEAM_GROUPS.items() for p in t["หลัง"]["outputs"]} - {p["id"] for t in TEAM_GROUPS.values()
                                                                                       for p in t["ก่อน"]["outputs"]}
exist += [p for p in new_ports for g in TEAM_GROUPS if any(x["id"] == p for x in LN[g].get("outputs") or [])]
if exist:
    stop(f"รหัสที่จะสร้างมีอยู่แล้ว {exist} (ติดตั้งไปแล้ว? ดู ที่ติดตั้ง.json)")
touch = set(NEW_N) | set(TEAM_GROUPS)
busy = [lk for lk in r0["locks"] if lk.get("key") in touch]
if busy:
    stop(f"มีคนเปิดตั้งค่ากล่องที่จะแตะ {busy}")
others = [p["name"] for p in r0.get("people", []) if p["cid"] not in (CID_READ, CID)]
print("รหัสใหม่", len(NEW_N), "ชิ้น", len(NEW_E), "ท่อ: ยังไม่มีในผัง · ไม่มีใครเปิดตั้งค่ากล่องที่จะแตะ")
print("คนที่เปิดผังเฝ้า 4 อยู่:", ", ".join(others) or "ไม่มี", "(เห็นของใหม่ทันที ไม่ต้องออก)")
valves_now = call("GET", f"/api/valves?flow={QF}")
stale = [g for g in valves_now if g in NEW_N]
if stale:
    print("หมายเหตุ: มีสวิตช์วาล์วค้างของรหัสเดียวกัน", stale, "(ขั้นสุดท้ายตั้งใหม่ทุกตัว)")

# ---------------------------------------------------------------- 4) Agent ในคลัง · ไฟล์ในเครื่อง
step("4) Agent ใหม่ · ไฟล์ที่ต้องอัปโหลด")
lib = call("GET", f"/api/flows/{QF}/agents")["agents"]
names = {a["name"] for a in lib}
clash = [a["ชื่อ"] for a in ADD["Agent"] if a["ชื่อ"] in names]
if clash:
    stop(f"ชื่อ Agent ซ้ำของในคลัง {clash}")
blobs = {}
for f in ADD["ไฟล์ที่ต้องอัปโหลด"]:
    data = (ROOT / f["ไฟล์"]).read_bytes()
    if sha(data) != f["sha256"]:
        stop(f"ไฟล์ {f['ไฟล์']} ถูกแก้หลังทำผังหลัง (sha ไม่ตรง) · รัน ทำผังหลัง.py ใหม่")
    blobs[f["sha256"]] = data
refs = set()
for i in NEW_N:
    n = AN[i]
    ex = n.get("executor") or {}
    refs |= {s["sha256"] for s in ex.get("scripts") or []}
    refs |= {x["sha256"] for x in ((ex.get("form") or {}).get(k) for k in ("schema", "rules")) if x}
    refs |= {x["sha256"] for x in (n.get("gate") or {}).get("examples") or []}
if refs - set(blobs):
    stop(f"ผังหลังอ้างไฟล์ที่ไม่มีในรายการอัปโหลด {sorted(refs - set(blobs))}")
print("Agent ใหม่:", ", ".join(a["ชื่อ"] for a in ADD["Agent"]), "(ชื่อไม่ซ้ำ ในคลังมี", len(lib), "ตัว)")
print("ไฟล์:", len(blobs), "ไฟล์ ตรง sha ·", ", ".join(Path(f["ไฟล์"]).name for f in ADD["ไฟล์ที่ต้องอัปโหลด"]))

# ---------------------------------------------------------------- 5) ตรวจผังหลังในเครื่อง (ผังจริงตอนนี้ + ของใหม่)
step("5) ตรวจผังหลังด้วย compile_flow (ในเครื่อง)")


def merged(live_nodes, live_edges, agent_refs=None):
    nodes = []
    for n in live_nodes:
        n = copy.deepcopy(n)
        if n["id"] in TEAM_GROUPS:
            n["outputs"] = copy.deepcopy(TEAM_GROUPS[n["id"]]["หลัง"]["outputs"])
        nodes.append(n)
    for i in NEW_N:
        n = copy.deepcopy(AN[i])
        if agent_refs and i in agent_refs:
            n["executor"] = agent_refs[i]
        nodes.append(n)
    return nodes, list(live_edges) + [AE[i] for i in NEW_E]


base_issues = compile_issues(r0["doc"]["nodes"], r0["doc"]["edges"])
mn, me = merged(r0["doc"]["nodes"], r0["doc"]["edges"])
new_issues = compile_issues(mn, me) - base_issues
print("ผังตอนนี้: error/warning", len(base_issues), "ข้อ · ผังหลัง: ใหม่", len(new_issues), "ข้อ")
for i in sorted(new_issues):
    print("  ✗", i)
if new_issues:
    stop("ผังหลังมี error/warning ใหม่")
chk0 = call("GET", f"/api/flows/{QF}/check")
print("ตรวจผังของ Server ตอนนี้:", chk0.get("counts"))

# ---------------------------------------------------------------- แผน
step("แผน")
grp = [AN[i] for i in NEW_N if AN[i]["kind"] == "group"]
plan = [
    f"สำรองทั้งผัง (rev {r0['rev']}) + รายชื่อคลัง Agent + สวิตช์วาล์ว → {BACKUP.name}",
    f"อัปโหลดไฟล์ {len(blobs)} ไฟล์ (ตัวอย่างของโจทย์ v2 · สคริปต์และแบบฟอร์มของ QC)",
    f"สร้าง Agent {len(ADD['Agent'])} ตัวในคลังเฝ้า 4: " + ", ".join(a["ชื่อ"] for a in ADD["Agent"]),
    "วางกรุ๊ปใหม่: " + " · ".join(f"{g['label']} ที่ ({g['x']}, {g['y']}) ขนาด {g['w']}×{g['h']}" for g in grp),
    f"วางของใหม่ทั้งหมด {len(NEW_N)} ชิ้น (กล่อง {sum(AN[i]['kind'] == 'box' for i in NEW_N)} · เกต/วาล์ว/กล่องเก็บ "
    f"{sum(AN[i]['kind'] == 'gate' for i in NEW_N)}) · ท่อใหม่ {len(NEW_E)} เส้น",
    "แตะของทีม: " + " · ".join(f"{t['ป้าย']} เพิ่มพอร์ตออก 'ส่ง QC'" for t in TEAM_GROUPS.values())
    + f" · ท่อใหม่ในสองกรุ๊ปนี้ {sum(t['ชนิด'] == 'ท่อใหม่ในกรุ๊ปทีม' for t in ADD['แตะของทีม'])} เส้น (ท่อเดิมไม่แตะ)",
    "flush · ตรวจว่าห้องเก็บครบ · ตรวจผัง (Server)",
    "ตั้งวาล์ว: " + " · ".join(f"{v['ป้าย']} {'เปิด' if v['เปิด'] else 'ปิด'}" for v in ADD["วาล์ว"]),
]
print("\n".join("· " + p for p in plan))
if not GO:
    print("\nข้อที่จะทำให้หยุด:", ("\n  - " + "\n  - ".join(BLOCK)) if BLOCK else "ไม่มี (พร้อมติดตั้ง)")
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อติดตั้ง)")

# ================================================================ ติดตั้งจริง
step("สำรอง")
BACKUP.write_text(json.dumps({"rev": r0["rev"], "epoch": r0["epoch"], "doc": r0["doc"], "agents": lib, "valves": valves_now,
                              "at": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False, indent=1), encoding="utf-8")
print("เขียน", BACKUP.name)

step("อัปโหลดไฟล์")
for k, data in blobs.items():
    print(k[:12], call("PUT", f"/api/blobs/{k}", raw=data, ctype="application/octet-stream").get("stored"))

step("สร้าง Agent")
made, refs_by_box = [], {}
for a in ADD["Agent"]:
    ex = {k: v for k, v in AN[a["กล่อง"]]["executor"].items() if k != "agent"}
    r = call("POST", f"/api/flows/{QF}/agents", {"name": a["ชื่อ"], "category": a["หมวด"], "total": 1, "def": ex})
    r = r.get("agent", r)
    made.append({"กล่อง": a["กล่อง"], "id": r["id"], "name": r["name"], "rev": r["rev"]})
    refs_by_box[a["กล่อง"]] = {**r["def"], "agent": {"id": r["id"], "name": r["name"], "rev": r["rev"]}}
    DONE.write_text(json.dumps({"agents": made, "at": time.strftime("%Y-%m-%d %H:%M:%S")}, ensure_ascii=False, indent=1),
                    encoding="utf-8")  # จดทันที: ย้อนกลับ.py ลบ Agent ที่สร้างได้แม้ขั้นหลังพัง
    print("Agent", r["id"], r["name"])

step("แก้ผังในห้อง (คนที่เปิดอยู่เห็นทันที)")
order = sorted(NEW_N, key=lambda i: (AN[i]["kind"] != "group", AN[i].get("parent") is not None))
ops = []
for i in order:
    n = {k: v for k, v in AN[i].items() if k != "id"}
    if i in refs_by_box:
        n["executor"] = refs_by_box[i]
    if (n.get("executor") or {}).get("agent", {}).get("id") == AGENT_TODO:
        sys.exit(f"หยุดก่อนแก้ผัง: {n['label']} ยังไม่มี Agent")
    ops.append({"k": "node", "id": i, "set": n, "new": True})
for g, t in TEAM_GROUPS.items():
    ops.append({"k": "node", "id": g, "set": {"outputs": t["หลัง"]["outputs"]}})
ops += [{"k": "edge", "id": i, "v": {k: v for k, v in AE[i].items() if k != "id"}} for i in NEW_E]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ops", len(ops), "· ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
print("flush", call("POST", f"/api/live/{QF}/flush", {}))

step("ตรวจว่าห้องเก็บครบ")
g = doc(CID)["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
want_n, want_e = merged(r0["doc"]["nodes"], r0["doc"]["edges"], refs_by_box)
miss = []
for n in want_n:
    if n["id"] in NEW_N or n["id"] in TEAM_GROUPS:
        got = GN.get(n["id"])
        if got is None or any(got.get(k) != v for k, v in n.items() if k != "executor") \
                or ((n.get("executor") or {}).get("agent") or {}).get("id") != ((got.get("executor") or {}).get("agent") or {}).get("id"):
            miss.append(n.get("label") or n["id"])
miss += [f"ท่อ {e['id']}" for e in want_e if e["id"] in NEW_E and (GE.get(e["id"], {}).get("from"), GE.get(e["id"], {}).get("to")) != (e["from"], e["to"])]
miss += [f"ท่อเดิม {i} หาย" for i in LE if i not in GE]
print("ไม่ตรง:", miss or "ไม่มี")

step("ตรวจผัง (Server)")
chk = call("GET", f"/api/flows/{QF}/check")
before = {(i.get("level"), i.get("code"), i.get("message")) for i in chk0.get("issues", [])}
fresh = [i for i in chk.get("issues", []) if i.get("level") in ("error", "warning") and (i.get("level"), i.get("code"), i.get("message")) not in before]
print("ตรวจผัง", chk.get("counts"), "· ใหม่:", json.dumps(fresh, ensure_ascii=False)[:3000] if fresh else "ไม่มี")
if miss or fresh:
    sys.exit("หยุดก่อนตั้งวาล์ว: ดูข้างบน · ย้อนได้ด้วย ย้อนกลับ.py --go (ของใหม่ไม่มีงานเข้าเอง: เกตรับไม่เริ่มเอง วาล์วทีมปิด)")

step("ตั้งวาล์วตามที่วาด")
for v in ADD["วาล์ว"]:
    r = call("POST", "/api/valves", {"flow": F, "gate": v["รหัส"], "open": v["เปิด"]})
    print(("เปิด" if r["open"] else "ปิด"), v["ป้าย"])
DONE.write_text(json.dumps({"agents": made, "rev_before": r0["rev"], "at": time.strftime("%Y-%m-%d %H:%M:%S"), "เสร็จ": True},
                           ensure_ascii=False, indent=1), encoding="utf-8")
print("\nเสร็จ · ขั้นที่คุณTop ทำเอง: ดู รายการเปลี่ยน.md หัวข้อ 'คุณTop ทำเองหลังติดตั้ง'")
