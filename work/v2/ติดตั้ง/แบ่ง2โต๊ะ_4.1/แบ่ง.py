"""เฝ้า 1 · กรุ๊ป "4 · คัดข่าว v2": แบ่ง 4.1 บก.คัดข่าว เป็น 2 โต๊ะ (4 ธ.ค. 2569)

คุณTop: "ทำไม 4.1 บก.คัดข่าวถึงรันได้ทีละ 1 session เหรอ รุมทำ 10 session ไม่ได้เหรอ" → แผน work/v2/A_คัดข่าว/แผน_แบ่ง2โต๊ะ.md
→ "โอเค ทำเลย"

ก่อน:  4.0 ─ใหม่→ 4.1 บก.คัดข่าว (≤1) ─ผ่าน→ 4.2 · ตกรอบ→ 4.3 · ซ้ำ→ 4.5 · พักงาน→ 4.4      (4.5 ─เพดาน 1 รอบ→ 4.1)
หลัง:  4.0 ─ใหม่→ 4.1ก เช็กเรื่องซ้ำ (≤1 · กล่องเดิม b_v2w1_41) ─ไม่ซ้ำ→ 4.1ข ให้คะแนน (ไม่จำกัด · กล่องใหม่) ─ผ่าน→ 4.2 · ตกรอบ→ 4.3
                                          └ซ้ำ→ 4.5 · พักงาน→ 4.4                     └พักงาน→ 4.4
- กล่องเดิมเป็นโต๊ะเช็กซ้ำ เพราะของที่รออยู่หน้า 4.1 (ข่าวที่ยังไม่ได้เช็กซ้ำ) ต้องผ่านโต๊ะนี้ก่อน · ท่อเข้าเดิมทุกเส้นไม่แตะ
- Agent ใหม่ 2 ตัวในคลังของเฝ้า 1: "4.1ก เช็กเรื่องซ้ำ v2" และ "4.1ข บก.คัดข่าว · ให้คะแนน v2" · Agent เดิม "4.1 บก.คัดข่าว v2"
  ไม่แก้ (คืนได้ตรงตัว)
- Note "ผลคัดข่าว v2" เปลี่ยนหัวกระดาษเป็นแบบคงที่ (ไม่มีบรรทัดสรุปนับ) เก็บแถวเดิมทุกแถว: 4.1ข หลายงานเขียนพร้อมกันได้ไม่ชน
- กล่องที่อยู่ขวาของ 4.1 (4.2 4.3 4.4 4.5 ส่งไปเฝ้า 2) ขยับขวา DX · กรุ๊ปกว้างขึ้น DX

python แบ่ง.py (ดูอย่างเดียว) · --go · --คืน (กลับเป็นผังก่อนแบ่งตาม สำรอง_ก่อนแบ่ง.json · Agent ใหม่ 2 ตัวอยู่ในคลังต่อ ไม่ได้ใช้)
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดของในกรุ๊ป 4 · 4.1 ไม่ใช่รุ่นที่ติดตั้งไว้ · รหัสใหม่มีอยู่แล้ว · ที่ขยายกรุ๊ปทับของอื่น · มี error ใหม่
"""
import copy
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT / "server"))
A_DIR = ROOT / "work" / "v2" / "A_คัดข่าว" / "ใหม่"
DESK1, DESK2 = A_DIR / "4.1ก เช็กเรื่องซ้ำ", A_DIR / "4.1 บก.คัดข่าว"
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-split-41"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนแบ่ง.json"

G4 = "g_v2w1_cut"
BOX, NEW = "b_v2w1_41", "b_v2w1_41b"
CAB, CUT, PARK, DUP, SEND = "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2w1_dup", "t_v2_send_w1"
P_IN, P_PASS, P_CUT, P_DUP, P_PARK = "p_v2w1_41_in", "p_v2w1_41_pass", "p_v2w1_41_cut", "p_v2w1_41_dup", "p_v2w1_41_park"
P_NEW = "p_v2w1_41_new"
N_IN, N_PASS, N_CUT, N_PARK = "p_v2w1_41b_in", "p_v2w1_41b_pass", "p_v2w1_41b_cut", "p_v2w1_41b_park"
NEW_EDGES = {
    "e_v2w1_41_41b": ((BOX, P_NEW), (NEW, N_IN)),
    "e_v2w1_41b_cab": ((NEW, N_PASS), (CAB, "in")),
    "e_v2w1_41b_cut": ((NEW, N_CUT), (CUT, "in")),
    "e_v2w1_41b_park": ((NEW, N_PARK), (PARK, "in")),
}
GONE_FROM = {(BOX, P_PASS), (BOX, P_CUT)}  # ท่อออกเดิมของ 4.1 ที่ย้ายไปออกจาก 4.1ข (ลบ · รหัสอ่านจากผังตอนนั้น)
TREND_NOTE, SENT_NOTE, RESULT_NOTE = "nt_d43335ecc3254f3a", "nt_c48679e149ef49e2", "nt_f30ba7685bb54b32"
OLD_AGENT = "ag_fc82e8ae707d94f3"
OLD_RULES = "22c0bf7d0898621bdbdc93762dc77ee2d3c50cecad2049ba0c9f2dc37dc63033"  # คัดข่าว.rules.py ที่ 4.1 ใช้อยู่ (ก่อนแบ่ง)
NAME1, NAME2 = "4.1ก เช็กเรื่องซ้ำ v2", "4.1ข บก.คัดข่าว · ให้คะแนน v2"
DX = 420  # ระยะที่ขยับของทางขวาของ 4.1 และที่กรุ๊ปกว้างขึ้น
RIGHT = (CAB, CUT, PARK, DUP, SEND)
RESULT_ANCHOR = "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด"
RESULT_HEAD = ["# ผลคัดข่าว v2", "", "กล่อง 4.1ก (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ 48 ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
               RESULT_ANCHOR]


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


G4_IDS = {G4, BOX, NEW, CAB, CUT, PARK, DUP, SEND, "t_v2w1_mem", "t_v2w1_valve"}


def running(doc) -> str | None:
    """รอบที่ยังวิ่งและแตะกรุ๊ป 4 ได้: รอบทั้งโรงงาน (ไม่มีช่วง) หรือช่วงที่เริ่ม/จบในกรุ๊ป 4 หรือรอบกรุ๊ป 4
    · Server บอกช่วงเป็น from / to / boxes (จำนวนกล่อง ไม่ใช่รายการ) / group (ชื่อกรุ๊ป) → ดูว่ากล่อง from/to อยู่ในกรุ๊ปไหน
    · รอบของทีมที่เฝ้ากล่องอื่นในเฝ้า 1 ไม่นับ (รอบใช้ผังฉบับตอนเริ่ม การแก้กรุ๊ป 4 ไม่กระทบ)"""
    parent = {n["id"]: n.get("parent") for n in doc["nodes"]}
    g4_label = next((n.get("label") for n in doc["nodes"] if n["id"] == G4), None)
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] in ("stopped", "finished", "cancelled", "failed"):
            continue
        rng = st.get("range") or {}
        ends = {i for i in (rng.get("from"), rng.get("to")) if i}
        if not rng or ends & G4_IDS or {parent.get(i) for i in ends} & {G4} or (rng.get("group") and rng["group"] == g4_label):
            return f"รอบ {x['run_id']} ยัง {st['state']} และแตะกรุ๊ป 4"
        print(f"    (รอบ {x['run_id']} ของ {(st.get('by') or {}).get('name', '?')} ยัง {st['state']} ที่กล่องอื่น · ไม่แตะกรุ๊ป 4)")
    return None


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s


def files_of(box: Path, schema: str, rules: str) -> tuple[str, dict[str, bytes]]:
    return (box / "AGENTS.md").read_text(encoding="utf-8"), {n: (box / n).read_bytes() for n in (schema, rules)}


def agent_def(md: str, blobs: dict[str, bytes], schema: str, rules: str) -> dict:
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
    return {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
            "form": {"schema": ref[schema], "rules": ref[rules]}}


def edge(a, b):
    return {"from": {"node": a[0], "port": a[1]}, "to": {"node": b[0], "port": b[1]}}


def node_sets(d: dict, ex1: dict | None, ex2: dict | None) -> tuple[dict[str, dict], dict]:
    """(ค่าที่ตั้งของกล่องที่แก้ทุกกล่อง, กล่องใหม่ 4.1ข) · ex = executor (None ตอนลองบนสำเนา: คงของเดิม)"""
    N = {n["id"]: n for n in d["nodes"]}
    box = N[BOX]
    sets = {BOX: {
        "label": "4.1ก เช็กเรื่องซ้ำ",
        "detail": "AI อ่านข่าว (เว็บไหนก็ได้) แล้วดูว่าเป็นเรื่องเดียวกับข่าวที่ผ่านโต๊ะนี้ใน 48 ชั่วโมงไหม · ไม่ซ้ำ (หรือเรื่องเดิมที่มีอะไรใหม่) "
                  "= จดลง Note ข่าวที่ส่งต่อแล้ว v2 ทันที แล้วส่งไป 4.1ข ให้คะแนน · ซ้ำ → 4.5 · ทำทีละงาน (ข่าวถัดไปจึงเห็นข่าวก่อนหน้า) · "
                  "AI คิดอย่างเดียว ไม่ออกเน็ต",
        "outputs": [{"id": P_NEW, "name": "ไม่ซ้ำ"}, {"id": P_DUP, "name": "ซ้ำ"}, {"id": P_PARK, "name": "พักงาน"}],
        "concurrency": 1,
        "notes": [{"id": SENT_NOTE, "mode": "code_rw"}, {"id": RESULT_NOTE, "mode": "code_rw"}],
        **({"executor": ex1} if ex1 else {}),
    }}
    for i in RIGHT:
        sets[i] = {"x": N[i]["x"] + DX}
    sets[G4] = {"w": N[G4]["w"] + DX}
    new = {"id": NEW, "kind": "box", "parent": G4, "label": "4.1ข บก.คัดข่าว · ให้คะแนน",
           "detail": "AI อ่านข่าวที่ผ่าน 4.1ก แล้ว ให้คะแนนคุณค่าข่าว 8 ข้อ · กติการวมคะแนนแล้วตัดสิน ผ่าน/ตกรอบ · "
                     "ไม่อ่านรายการข่าวที่ส่งแล้ว จึงทำพร้อมกันได้หลายงาน (รุมกี่ session ก็ได้) · AI คิดอย่างเดียว ไม่ออกเน็ต",
           "x": N[CAB]["x"], "y": box["y"],
           "inputs": [{"id": N_IN, "name": "ข่าว", "required": True}],
           "outputs": [{"id": N_PASS, "name": "ผ่าน"}, {"id": N_CUT, "name": "ตกรอบ"}, {"id": N_PARK, "name": "พักงาน"}],
           "trigger": "each", "requires": [], "on_fail": N_PARK,
           "notes": [{"id": TREND_NOTE, "mode": "code"}, {"id": RESULT_NOTE, "mode": "code_rw"}],
           "executor": ex2 if ex2 else copy.deepcopy(box["executor"])}
    return sets, new


def apply(d: dict, sets: dict, new: dict) -> dict:
    d = copy.deepcopy(d)
    N = {n["id"]: n for n in d["nodes"]}
    for i, s in sets.items():
        N[i].update(copy.deepcopy(s))
    d["nodes"].append(copy.deepcopy(new))
    d["edges"] = [e for e in d["edges"] if (e["from"]["node"], e["from"]["port"]) not in GONE_FROM]
    d["edges"] += [{"id": k, **edge(*v)} for k, v in NEW_EDGES.items()]
    return d


def result_text(text: str) -> str:
    """หัวกระดาษคงที่ + แถวเดิมทุกแถว (ลำดับเดิม)"""
    rows = [ln for ln in text.replace("\r\n", "\n").splitlines() if ln.startswith("- ")]
    return "\n".join([*RESULT_HEAD, *rows]) + "\n"


# ---- คืน -----------------------------------------------------------------------------------------------------
if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    r0 = room()
    if busy := running(r0["doc"]):
        sys.exit(f"ไม่คืน: {busy}")
    now = {n["id"]: n for n in r0["doc"]["nodes"]}
    ops = [{"k": "node", "id": i, "set": {k: v for k, v in old.items() if k != "id"},
            "unset": [k for k in (now.get(i) or {}) if k not in old and k != "id"]} for i, old in bak["nodes"].items()]
    ops += [{"k": "node", "id": NEW, "del": True}]
    ops += [{"k": "edge", "id": k, "v": None} for k in NEW_EDGES]
    ops += [{"k": "edge", "id": k, "v": {x: y for x, y in e.items() if x != "id"}} for k, e in bak["edges"].items()]
    send(r0, ops)
    call("PUT", f"/api/flows/{QF}/notes/{RESULT_NOTE}", {"text": bak["result_note"]})
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว · Note ข่าวที่ส่งต่อแล้ว v2 ไม่คืน (บรรทัดที่ 4.1ก จดไว้ 4.1 เดิมอ่านได้แบบเดียวกัน) · Agent ใหม่ 2 ตัวอยู่ในคลัง ไม่มีกล่องใช้")

# ---- เช็ก ----------------------------------------------------------------------------------------------------
print("== เช็ก ==")
from anvil.compile import compile_flow  # noqa: E402
r0 = room()
d = r0["doc"]
busy = running(d)
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
sets, new = node_sets(d, None, None)
TOUCH = set(sets) | {NEW}
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in TOUCH]
gone = {k: e for k, e in E.items() if (e["from"]["node"], e["from"]["port"]) in GONE_FROM}
library = call("GET", f"/api/flows/{QF}/agents")["agents"]
old_agent = next((a for a in library if a["id"] == OLD_AGENT), None)
notes = {n["id"]: n for n in call("GET", f"/api/flows/{QF}/notes")["notes"]}
after = apply(d, sets, new)
cmp = lambda doc: compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})  # noqa: E731
key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
was_issues = {key(i) for i in cmp(d)["issues"]}
fresh = [i for i in cmp(after)["issues"] if key(i) not in was_issues]
g = N[G4]
gx, gy, gw, gh = g["x"], g["y"], g["w"] + DX, g["h"]
overlap = [n.get("label") or n["id"] for n in d["nodes"] if not n.get("parent") and n["id"] != G4 and "w" in n and "h" in n
           and n["x"] < gx + gw and n["x"] + n["w"] > gx + g["w"] and n["y"] < gy + gh and n["y"] + n["h"] > gy]
md1, b1 = files_of(DESK1, "เช็กซ้ำ.schema.json", "เช็กซ้ำ.rules.py")
md2, b2 = files_of(DESK2, "คัดข่าว.schema.json", "คัดข่าว.rules.py")
checks = {
    "ไม่มีรอบรันค้างในเฝ้า 1": busy is None,
    "ไม่มีคนเปิดของในกรุ๊ป 4 ที่จะแก้": not locks,
    "4.1 ยังใช้กติกาก่อนแบ่ง (คัดข่าว.rules.py ที่ติดตั้งไว้)": (N[BOX].get("executor") or {}).get("form", {}).get("rules", {}).get("sha256") == OLD_RULES,
    "4.1 ทางออกยังเป็น ผ่าน ตกรอบ ซ้ำ พักงาน": [p["id"] for p in N[BOX]["outputs"]] == [P_PASS, P_CUT, P_DUP, P_PARK],
    "ท่อออกเดิมที่ย้าย: ผ่าน→4.2 และ ตกรอบ→4.3 (2 เส้น)": sorted((e["from"]["port"], e["to"]["node"]) for e in gone.values()) == sorted([(P_PASS, CAB), (P_CUT, CUT)]),
    "รหัสใหม่ยังไม่มีในผัง": not ({NEW, *NEW_EDGES} & (set(N) | set(E))),
    f"คลังยังไม่มี Agent ชื่อ {NAME1} / {NAME2}": all(a["name"] not in (NAME1, NAME2) for a in library),
    "Agent เดิม 4.1 บก.คัดข่าว v2 อยู่ในคลัง": old_agent is not None,
    "Note ลำดับเทรนด์ / ข่าวที่ส่งต่อแล้ว v2 / ผลคัดข่าว v2 อยู่ครบ": {TREND_NOTE, SENT_NOTE, RESULT_NOTE} <= set(notes),
    f"ขยายกรุ๊ปไปขวา {DX} ไม่ทับของอื่น": not overlap,
    "ผังใหม่ (ลองบนสำเนา) ไม่มี error ใหม่": not [i for i in fresh if i["level"] == "error"],
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
if locks or overlap:
    print("    คนเปิด:", locks, "· ทับ:", overlap)
print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))
stock = call("GET", f"/api/flows/{QF}/stock")["boxes"]
print("  ของที่รอหน้า 4.1 ตอนนี้:", (stock.get(BOX) or {}).get("ready", 0), "ชิ้น (จะผ่าน 4.1ก ก่อน)")

print("\n== แผน ==")
for line in [
    f"อัปไฟล์ 4 ไฟล์: " + ", ".join(f"{n} ({sha(b)[:10]}…)" for n, b in {**b1, **b2}.items()),
    f"สร้าง Agent \"{NAME1}\" (คู่มือ {len(md1):,} ตัวอักษร) และ \"{NAME2}\" (คู่มือ {len(md2):,} ตัวอักษร) หมวดเดียวกับ Agent เดิม",
    "กล่อง 4.1 เดิม → \"4.1ก เช็กเรื่องซ้ำ\": Agent ใหม่ · ทางออก ไม่ซ้ำ / ซ้ำ / พักงาน · ทีละงานเหมือนเดิม · Note ข่าวที่ส่งต่อแล้ว v2 + ผลคัดข่าว v2",
    f"กล่องใหม่ \"4.1ข บก.คัดข่าว · ให้คะแนน\" ({NEW}) ที่ตำแหน่ง 4.2 เดิม · ไม่จำกัดงานพร้อมกัน · Note ลำดับเทรนด์ + ผลคัดข่าว v2",
    "ท่อ: 4.1ก ไม่ซ้ำ → 4.1ข · 4.1ข ผ่าน → 4.2 · ตกรอบ → 4.3 · พักงาน → 4.4 · ลบ 4.1 ผ่าน→4.2 และ ตกรอบ→4.3 · ท่อเข้าเดิมไม่แตะ",
    f"ขยับ 4.2 4.3 4.4 4.5 และส่งไปเฝ้า 2 ไปขวา {DX} · กรุ๊ปกว้าง {g['w']} → {g['w'] + DX}",
    "Note ผลคัดข่าว v2: หัวกระดาษแบบคงที่ (ไม่มีบรรทัดสรุปนับ) · แถวเดิมอยู่ครบ",
]:
    print("· " + line)
if not GO:
    bad = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(bad)}" if bad else ""))
if not all(checks.values()):
    sys.exit("ไม่ทำ: เช็กไม่ผ่านข้างบน")

# ---- ทำจริง --------------------------------------------------------------------------------------------------
result_now = notes[RESULT_NOTE]
result_now = call("GET", f"/api/flows/{QF}/notes/{RESULT_NOTE}") if "text" not in result_now else result_now
result_now = result_now.get("note", result_now)
BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "nodes": {i: N[i] for i in sets}, "edges": gone,
                           "result_note": result_now["text"], "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
for n, b in {**b1, **b2}.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    print("อัปไฟล์", n)
made = {}
for name, md, blobs, sch, rul in ((NAME1, md1, b1, "เช็กซ้ำ.schema.json", "เช็กซ้ำ.rules.py"),
                                  (NAME2, md2, b2, "คัดข่าว.schema.json", "คัดข่าว.rules.py")):
    a = call("POST", f"/api/flows/{QF}/agents", {"name": name, "category": old_agent.get("category") or "", "total": 1,
                                                 "def": agent_def(md, blobs, sch, rul)})
    a = a.get("agent", a)
    made[name] = a
    print("Agent ใหม่", a["id"], a["name"], a["rev"])
(H / "ทำแล้ว.json").write_text(json.dumps({n: {"id": a["id"], "rev": a["rev"]} for n, a in made.items()}, ensure_ascii=False, indent=1),
                               encoding="utf-8")
ex = {n: {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}} for n, a in made.items()}
r1 = room()
sets, new = node_sets(r1["doc"], ex[NAME1], ex[NAME2])
gone_now = [e["id"] for e in r1["doc"]["edges"] if (e["from"]["node"], e["from"]["port"]) in GONE_FROM]
ops = [{"k": "node", "id": i, "set": s} for i, s in sets.items()]
ops += [{"k": "node", "id": NEW, "new": True, "set": {k: v for k, v in new.items() if k != "id"}}]
ops += [{"k": "edge", "id": k, "v": None} for k in gone_now]
ops += [{"k": "edge", "id": k, "v": edge(*v)} for k, v in NEW_EDGES.items()]
s = send(r1, ops)
call("PUT", f"/api/flows/{QF}/notes/{RESULT_NOTE}", {"text": result_text(result_now["text"])})
print("Note ผลคัดข่าว v2: หัวกระดาษใหม่ แถวเดิมครบ")
g2 = room()["doc"]
GN, GE = {n["id"]: n for n in g2["nodes"]}, {e["id"]: e for e in g2["edges"]}
miss = [f"{i}.{k}" for i, st in sets.items() for k, v in st.items() if GN.get(i, {}).get(k) != v]
miss += [f"{NEW}.{k}" for k, v in new.items() if GN.get(NEW, {}).get(k) != v]
miss += [k for k, v in NEW_EDGES.items() if (GE.get(k) or {}).get("from") != edge(*v)["from"] or GE[k].get("to") != edge(*v)["to"]]
miss += [f"ท่อเดิม {k} ยังอยู่" for k in gone_now if k in GE]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
after_c = call("GET", f"/api/flows/{QF}/check")
was = {key(i) for i in before.get("issues", [])}
fresh = [i for i in after_c.get("issues", []) if key(i) not in was]
print("ตรวจผัง", after_c.get("counts"), "· ข้อใหม่:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · ดูแล้วรัน แบ่ง.py --คืน")
print("เสร็จ · ต่อไป: คุณTop กด ▶ ที่ 4.1ก (ข่าวที่รออยู่หน้า 4.1 เดิม) แล้ว 4.1ข รับต่อเอง · รุม 4.1ข ได้หลายงาน")
