"""เฝ้า 1 · กรุ๊ป "4 · คัดข่าว v2": แผนป้ายข่าว (5 ธ.ค. 2569 · คุณTop "ทำเลย 48ชมก็ได้" → ผลแล็บ → "เขียนสคริปต์ติดตั้ง")

แผน: work/v2/A_คัดข่าว/แผน_ป้ายข่าว.md · ผลแล็บ: work/v2/A_คัดข่าว/ห้องทดลอง_ป้ายข่าว/สรุป.md
ก่อน:  4.0 ─▶ 4.1ก เช็กเรื่องซ้ำ (b_v2w1_41 · ทีละ 1 · อ่านรายการทั้งหมด) ─ไม่ซ้ำ▶ 4.1ข ─▶ 4.2 / 4.3 / 4.4 · ซ้ำ▶ 4.5
หลัง:  4.0 ─▶ 4.1ก อ่านข่าว ติดป้าย (b_v2w1_41 · รุมได้) ─ติดป้ายแล้ว▶ 4.1ค เทียบเรื่องซ้ำ (b_v2w1_41c ใหม่ · ทีละ 1 ·
       ดึงเฉพาะข่าวที่ป้ายตรง ≤50 บรรทัด · 48 ชม.) ─ไม่ซ้ำ▶ 4.1ข ─▶ 4.2 / 4.3 / 4.4 · ซ้ำ▶ 4.5 · พักงาน▶ 4.4
- กล่องเดิม b_v2w1_41 เป็นโต๊ะติดป้าย เพราะข่าวดิบที่รออยู่หน้า 4.1 (~144 ชิ้น) จดปลายทางไว้ที่รหัสกล่องนี้ · ท่อเข้าทุกเส้นไม่แตะ
  (4.0 ใหม่ · ⊘ · 4.4 ที่ปล่อยกลับ · 4.5 ย้อน 1 รอบ)
- ชิ้นที่ 4.1ก เดิมทำเสร็จแล้วแต่ยังรออยู่หน้า 4.1ข แบบไม่จดปลายทาง (ไหลตามท่อจากทาง "ไม่ซ้ำ" ของกล่องนี้) ต้องเป็น 0 ก่อน
  เพราะทางนั้นจะไม่มีแล้ว · ถ้ามี สคริปต์หยุด ให้รัน 4.1ข ให้หมดก่อน
- Agent ใหม่ 2 ตัว: "4.1ก อ่านข่าว ติดป้าย v2" "4.1ค เทียบเรื่องซ้ำ v2" · Agent "4.1ข บก.คัดข่าว · ให้คะแนน v2" อัปกติกา (หัวตาราง 4.1ค · 48 ชม.)
  · Agent "4.1ก เช็กเรื่องซ้ำ v2" อยู่ในคลังต่อ (ใช้ตอนคืน)
- Note ผลคัดข่าว v2 หัวกระดาษใหม่ (4.1ค · 48 ชม.) แถวเดิมอยู่ครบ · Note ข่าวที่ส่งต่อแล้ว v2 ไม่แก้ (บรรทัดเก่าไม่มีป้าย ตัวดึงส่งไปทั้งหมดจนหมดอายุ)
- กล่องทางขวาของ 4.1ก (4.1ข 4.2 4.3 4.4 4.5 ส่งไปเฝ้า 2) ขยับขวา DX · กรุ๊ปกว้างขึ้น DX

python ติดตั้ง.py (ดูอย่างเดียว) · --go · --คืน --go (กลับเป็นผังก่อนติดตั้งตาม สำรอง.json · Agent ใหม่อยู่ในคลังต่อ ไม่มีกล่องใช้)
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
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
sys.path.insert(0, str(ROOT / "server"))
A_DIR = ROOT / "work" / "v2" / "A_คัดข่าว" / "ใหม่"
TAGB, CMPB, NEXTB, OLDB = A_DIR / "4.1ก อ่านข่าว ติดป้าย", A_DIR / "4.1ค เทียบเรื่องซ้ำ", A_DIR / "4.1 บก.คัดข่าว", A_DIR / "4.1ก เช็กเรื่องซ้ำ"
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-v2-41-tags"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง.json"
MONGO = "mongodb://127.0.0.1:27027/?directConnection=true"

G4 = "g_v2w1_cut"
BOX, CMP, NEXT = "b_v2w1_41", "b_v2w1_41c", "b_v2w1_41b"
CAB, CUT, PARK, DUP, SEND = "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2w1_dup", "t_v2_send_w1"
P_NEW, P_DUP, P_PARK, P_TAG = "p_v2w1_41_new", "p_v2w1_41_dup", "p_v2w1_41_park", "p_v2w1_41_tag"
C_IN, C_NEW, C_DUP, C_PARK = "p_v2w1_41c_in", "p_v2w1_41c_new", "p_v2w1_41c_dup", "p_v2w1_41c_park"
N_IN = "p_v2w1_41b_in"
SENT_NOTE, RESULT_NOTE = "nt_c48679e149ef49e2", "nt_f30ba7685bb54b32"
OLD_AGENT, NEXT_AGENT = "ag_544b141aa0716aa1", "ag_8373732579eb51b0"  # 4.1ก เช็กเรื่องซ้ำ v2 · 4.1ข บก.คัดข่าว · ให้คะแนน v2
NAME_T, NAME_C = "4.1ก อ่านข่าว ติดป้าย v2", "4.1ค เทียบเรื่องซ้ำ v2"
GONE_FROM = {(BOX, P_NEW), (BOX, P_DUP)}  # ท่อออกเดิมของ 4.1ก ที่ย้ายไปออกจาก 4.1ค
NEW_EDGES = {
    "e_v2w1_41_41c": ((BOX, P_TAG), (CMP, C_IN), {}),
    "e_v2w1_41c_41b": ((CMP, C_NEW), (NEXT, N_IN), {}),
    "e_v2w1_41c_dup": ((CMP, C_DUP), (DUP, "in"), {"color": "#2e9d5b"}),
    "e_v2w1_41c_park": ((CMP, C_PARK), (PARK, "in"), {}),
}
DX = 420
RIGHT = (NEXT, CAB, CUT, PARK, DUP, SEND)
RESULT_ANCHOR = "แต่ละบรรทัด: เวลา ผล คะแนนรวม | หัวข่าว | คะแนนรายข้อ (เต็มข้อละ 5) | รหัสข่าว · ข่าวล่าสุดอยู่บนสุด"
RESULT_HEAD = ["# ผลคัดข่าว v2", "", "กล่อง 4.1ค (ข่าวซ้ำ) และ 4.1ข (ผ่าน/ตก) เขียนเองทุกข่าว · เก็บ 48 ชั่วโมง · แก้ในแผ่นนี้ไม่มีผลกับการคัด", "",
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


def running(doc) -> str | None:
    """รอบที่ยังวิ่งและแตะกรุ๊ป 4 (แบบเดียวกับ แบ่ง2โต๊ะ_4.1/แบ่ง.py)"""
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
        if not rng or {parent.get(i) for i in ends} & {G4} or (rng.get("group") and rng["group"] == g4_label):
            return f"รอบ {x['run_id']} ยัง {st['state']} และแตะกรุ๊ป 4"
        print(f"    (รอบ {x['run_id']} ยัง {st['state']} ที่กล่องอื่น · ไม่แตะกรุ๊ป 4)")
    return None


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s


def box_files(box: Path, schema: str, rules: str) -> tuple[str, dict[str, bytes]]:
    return (box / "AGENTS.md").read_text(encoding="utf-8"), {n: (box / n).read_bytes() for n in (schema, rules)}


def agent_def(md: str, blobs: dict[str, bytes], schema: str, rules: str) -> dict:
    ref = {n: {"name": n, "sha256": sha(b), "size": len(b)} for n, b in blobs.items()}
    return {"type": "agent", "provider": "codex", "agents_md": md, "extras": [], "answer": "form", "internet": False,
            "form": {"schema": ref[schema], "rules": ref[rules]}}


def edge(a, b, extra):
    return {"from": {"node": a[0], "port": a[1]}, "to": {"node": b[0], "port": b[1]}, **extra}


def node_sets(d: dict, ex_t: dict | None, ex_c: dict | None) -> tuple[dict[str, dict], dict]:
    """(ค่าที่ตั้งของกล่องที่แก้, กล่องใหม่ 4.1ค) · ex = executor (None ตอนลองบนสำเนา: ใช้ของเดิม)"""
    N = {n["id"]: n for n in d["nodes"]}
    box = N[BOX]
    sets = {BOX: {
        "label": "4.1ก อ่านข่าว ติดป้าย",
        "detail": "AI อ่านข่าว (เว็บไหนก็ได้) จดเหตุการณ์ในข่าวและป้าย (ใคร เรื่องอะไร ตัวเลขหลัก คำหลัก วันที่) ให้ 4.1ค ใช้ดึงข่าวเก่าที่อาจซ้ำ · "
                  "ไม่อ่านรายการข่าวที่ผ่านแล้ว จึงรุมทำพร้อมกันได้ · AI คิดอย่างเดียว ไม่ออกเน็ต",
        "outputs": [{"id": P_TAG, "name": "ติดป้ายแล้ว"}, {"id": P_PARK, "name": "พักงาน"}],
        **({"executor": ex_t} if ex_t else {}),
    }}
    for i in RIGHT:
        sets[i] = {"x": N[i]["x"] + DX}
    sets[G4] = {"w": N[G4]["w"] + DX}
    new = {"id": CMP, "kind": "box", "parent": G4, "label": "4.1ค เทียบเรื่องซ้ำ",
           "detail": "โปรแกรมดึงข่าวใน Note ข่าวที่ส่งต่อแล้ว v2 (48 ชม.) ที่ป้ายหรือคำตรงกับข่าวนี้ (ไม่เกิน 50) ให้ AI เทียบว่าเรื่องเดียวกันไหม · "
                     "ไม่ซ้ำ (หรือเรื่องเดิมที่มีอะไรใหม่) = จดลง Note ทันทีพร้อมป้าย แล้วส่งไป 4.1ข · ซ้ำ → 4.5 · ทำทีละงาน "
                     "(ข่าวถัดไปจึงเห็นข่าวก่อนหน้า) · AI คิดอย่างเดียว ไม่ออกเน็ต",
           "x": N[NEXT]["x"], "y": box["y"],
           "inputs": [{"id": C_IN, "name": "ข่าว", "required": True}],
           "outputs": [{"id": C_NEW, "name": "ไม่ซ้ำ"}, {"id": C_DUP, "name": "ซ้ำ"}, {"id": C_PARK, "name": "พักงาน"}],
           "trigger": "each", "requires": [], "on_fail": C_PARK, "concurrency": 1,
           "notes": [{"id": SENT_NOTE, "mode": "code_rw"}, {"id": RESULT_NOTE, "mode": "code_rw"}],
           "executor": ex_c if ex_c else copy.deepcopy(box["executor"])}
    return sets, new


UNSET_BOX = ("concurrency", "notes")  # 4.1ก ติดป้าย: ไม่จำกัดงานพร้อมกัน · ไม่ติด Note


def apply(d: dict, sets: dict, new: dict) -> dict:
    d = copy.deepcopy(d)
    N = {n["id"]: n for n in d["nodes"]}
    for i, s in sets.items():
        N[i].update(copy.deepcopy(s))
    for k in UNSET_BOX:
        N[BOX].pop(k, None)
    d["nodes"].append(copy.deepcopy(new))
    d["edges"] = [e for e in d["edges"] if (e["from"]["node"], e["from"]["port"]) not in GONE_FROM]
    d["edges"] += [{"id": k, **edge(*v)} for k, v in NEW_EDGES.items()]
    return d


def result_text(text: str) -> str:
    rows = [ln for ln in text.replace("\r\n", "\n").splitlines() if ln.startswith("- ")]
    return "\n".join([*RESULT_HEAD, *rows]) + "\n"


def waiting_from_old_new_port() -> int:
    """ชิ้นที่ 4.1ก เดิมทำเสร็จแล้วรออยู่แบบไม่จดปลายทาง (ไหลตามท่อจากทาง ไม่ซ้ำ / ซ้ำ ของกล่องนี้) · อ่านฐานข้อมูลอย่างเดียว"""
    from pymongo import MongoClient
    c = MongoClient(MONGO, serverSelectionTimeoutMS=5000)
    reg = c["anvil"]["factory_dbs"].find_one({"name": F})
    db = c[reg["db"]]
    return db.packets.count_documents({"sink": True, "sink_port": {"$in": [f"{BOX}:{P_NEW}", f"{BOX}:{P_DUP}"]},
                                       "dropped": {"$ne": True}, "deleted": {"$ne": True}, "passed": {"$ne": True},
                                       "taken": {"$nin": [NEXT, DUP]}})


def wait_agents(revs: dict[str, str]) -> list[str]:
    for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเองแต่ไม่ทันที
        call("POST", f"/api/live/{QF}/flush", {})
        g = {n["id"]: n for n in room()["doc"]["nodes"]}
        miss = [i for i, rv in revs.items() if ((g.get(i, {}).get("executor") or {}).get("agent") or {}).get("rev") != rv]
        if not miss:
            return []
        time.sleep(1.5)
    return miss


# ---- คืน -----------------------------------------------------------------------------------------------------
if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    r0 = room()
    if busy := running(r0["doc"]):
        sys.exit(f"ไม่คืน: {busy}")
    if not GO:
        sys.exit("ดูอย่างเดียว: จะคืนกล่อง ท่อ Agent 4.1ข และหัวตารางผล เป็นแบบก่อนติดตั้ง (ใส่ --คืน --go)")
    now = {n["id"]: n for n in r0["doc"]["nodes"]}
    ops = [{"k": "node", "id": i, "set": {k: v for k, v in old.items() if k != "id"},
            "unset": [k for k in (now.get(i) or {}) if k not in old and k != "id"]} for i, old in bak["nodes"].items()]
    ops += [{"k": "node", "id": CMP, "del": True}]
    ops += [{"k": "edge", "id": k, "v": None} for k in NEW_EDGES]
    ops += [{"k": "edge", "id": k, "v": {x: y for x, y in e.items() if x != "id"}} for k, e in bak["edges"].items()]
    send(r0, ops)
    cur = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [NEXT_AGENT]})["agents"][0]
    got = call("PUT", f"/api/flows/{QF}/agents/{NEXT_AGENT}", {"def": bak["next_def"], "base": cur["rev"]})
    print("Agent 4.1ข คืนแล้ว · กล่องได้รุ่นนั้น:", "ใช่" if not wait_agents({NEXT: got.get("agent", got)["rev"]}) else "ยังไม่ได้")
    call("PUT", f"/api/flows/{QF}/notes/{RESULT_NOTE}", {"text": bak["result_note"]})
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว · Note ข่าวที่ส่งต่อแล้ว v2 ไม่คืน (บรรทัดที่มีป้าย 4.1ก เดิมอ่านได้: ป้ายต่อท้ายข้อความ) · Agent ใหม่ 2 ตัวอยู่ในคลัง")

# ---- เช็ก ----------------------------------------------------------------------------------------------------
print("== เช็ก ==")
from anvil.compile import compile_flow  # noqa: E402
r0 = room()
d = r0["doc"]
busy = running(d)
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
sets, new = node_sets(d, None, None)
TOUCH = set(sets) | {CMP}
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in TOUCH]
gone = {k: e for k, e in E.items() if (e["from"]["node"], e["from"]["port"]) in GONE_FROM}
library = call("GET", f"/api/flows/{QF}/agents")["agents"]
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": [OLD_AGENT, NEXT_AGENT]})["agents"]}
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
md_t, b_t = box_files(TAGB, "ติดป้าย.schema.json", "ติดป้าย.rules.py")
md_c, b_c = box_files(CMPB, "เทียบซ้ำ.schema.json", "เทียบซ้ำ.rules.py")
md_n, b_n = box_files(NEXTB, "คัดข่าว.schema.json", "คัดข่าว.rules.py")
old_rules = (OLDB / "เช็กซ้ำ.rules.py").read_bytes()
src_t, src_c = (TAGB / "ติดป้าย.rules.py").read_text(encoding="utf-8"), (CMPB / "เทียบซ้ำ.rules.py").read_text(encoding="utf-8")
cut = lambda s: s[s.index("# ==== ป้ายกลาง"):s.index("# ==== จบป้ายกลาง ====")]  # noqa: E731
left = waiting_from_old_new_port()
box_ex = N[BOX].get("executor") or {}
checks = {
    "ไม่มีรอบรันค้างที่แตะกรุ๊ป 4": busy is None,
    "ไม่มีคนเปิดของในกรุ๊ป 4 ที่จะแก้": not locks,
    "4.1ก ยังเป็นโต๊ะเช็กเรื่องซ้ำ (Agent 4.1ก เช็กเรื่องซ้ำ v2 · กติกาตรงไฟล์ใน ใหม่/4.1ก เช็กเรื่องซ้ำ)":
        (box_ex.get("agent") or {}).get("id") == OLD_AGENT and box_ex.get("form", {}).get("rules", {}).get("sha256") == sha(old_rules),
    "4.1ก ทางออกยังเป็น ไม่ซ้ำ ซ้ำ พักงาน": [p["id"] for p in N[BOX]["outputs"]] == [P_NEW, P_DUP, P_PARK],
    "ท่อออกเดิมที่ย้าย: ไม่ซ้ำ→4.1ข และ ซ้ำ→4.5 (2 เส้น)":
        sorted((e["from"]["port"], e["to"]["node"]) for e in gone.values()) == sorted([(P_NEW, NEXT), (P_DUP, DUP)]),
    f"ไม่มีชิ้นที่ 4.1ก เดิมทำเสร็จรออยู่แบบไหลตามท่อ (ตอนนี้ {left})": left == 0,
    "รหัสใหม่ยังไม่มีในผัง": not ({CMP, *NEW_EDGES} & (set(N) | set(E))),
    f"คลังยังไม่มี Agent ชื่อ {NAME_T} / {NAME_C}": all(a["name"] not in (NAME_T, NAME_C) for a in library),
    "Agent 4.1ข อยู่ในคลัง และกล่อง 4.1ข ใช้รุ่นเดียวกับคลัง":
        NEXT_AGENT in lib and ((N[NEXT].get("executor") or {}).get("agent") or {}).get("rev") == lib[NEXT_AGENT]["rev"],
    "Note ข่าวที่ส่งต่อแล้ว v2 / ผลคัดข่าว v2 อยู่ครบ": {SENT_NOTE, RESULT_NOTE} <= set(notes),
    "ป้ายกลางของ 4.1ก กับ 4.1ค ตรงกันทุกตัวอักษร": cut(src_t) == cut(src_c),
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
print("  ของที่รอหน้า 4.1ก ตอนนี้:", (stock.get(BOX) or {}).get("ready", 0), "ชิ้น (ข่าวดิบ: จะไปติดป้ายก่อน) · หน้า 4.1ข:",
      (stock.get(NEXT) or {}).get("ready", 0), "ชิ้น")

print("\n== แผน ==")
for line in [
    "อัปไฟล์: " + ", ".join(f"{n} ({sha(b)[:10]}…)" for n, b in {**b_t, **b_c, **b_n}.items()),
    f"สร้าง Agent \"{NAME_T}\" (คู่มือ {len(md_t):,} ตัวอักษร) และ \"{NAME_C}\" (คู่มือ {len(md_c):,} ตัวอักษร) หมวดเดียวกับ Agent 4.1ก เดิม",
    f"อัป Agent \"{lib.get(NEXT_AGENT, {}).get('name')}\": คัดข่าว.rules.py (หัวตาราง 4.1ค · เก็บ 48 ชม.)",
    "กล่อง 4.1ก (b_v2w1_41) → \"4.1ก อ่านข่าว ติดป้าย\": Agent ใหม่ · ทางออก ติดป้ายแล้ว / พักงาน · ไม่จำกัดงานพร้อมกัน · เอา Note ออก",
    f"กล่องใหม่ \"4.1ค เทียบเรื่องซ้ำ\" ({CMP}) ที่ตำแหน่ง 4.1ข เดิม · ทีละงาน · Note ข่าวที่ส่งต่อแล้ว v2 + ผลคัดข่าว v2",
    "ท่อ: 4.1ก ติดป้ายแล้ว → 4.1ค · 4.1ค ไม่ซ้ำ → 4.1ข · ซ้ำ → 4.5 · พักงาน → 4.4 · ลบ 4.1ก ไม่ซ้ำ→4.1ข และ ซ้ำ→4.5 · ท่อเข้าเดิมไม่แตะ",
    f"ขยับ 4.1ข 4.2 4.3 4.4 4.5 และส่งไปเฝ้า 2 ไปขวา {DX} · กรุ๊ปกว้าง {g['w']} → {g['w'] + DX}",
    "Note ผลคัดข่าว v2: หัวกระดาษใหม่ (4.1ค · 48 ชม.) · แถวเดิมอยู่ครบ",
]:
    print("· " + line)
bad = [k for k, v in checks.items() if not v]
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(bad)}" if bad else ""))
if bad:
    sys.exit("ไม่ทำ: " + " · ".join(bad))

# ---- ทำจริง --------------------------------------------------------------------------------------------------
result_now = call("GET", f"/api/flows/{QF}/notes")["notes"]
result_now = next(n for n in result_now if n["id"] == RESULT_NOTE)
BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "nodes": {i: N[i] for i in sets}, "edges": gone,
                           "next_def": lib[NEXT_AGENT]["def"], "next_rev": lib[NEXT_AGENT]["rev"],
                           "result_note": result_now["text"], "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
for n, b in {**b_t, **b_c, **b_n}.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
    print("อัปไฟล์", n)
made = {}
cat = lib[OLD_AGENT].get("category") or ""
for name, md, blobs, sch, rul in ((NAME_T, md_t, b_t, "ติดป้าย.schema.json", "ติดป้าย.rules.py"),
                                  (NAME_C, md_c, b_c, "เทียบซ้ำ.schema.json", "เทียบซ้ำ.rules.py")):
    a = call("POST", f"/api/flows/{QF}/agents", {"name": name, "category": cat, "total": 1, "def": agent_def(md, blobs, sch, rul)})
    a = a.get("agent", a)
    made[name] = a
    print("Agent ใหม่", a["id"], a["name"], a["rev"])
(H / "ทำแล้ว.json").write_text(json.dumps({n: {"id": a["id"], "rev": a["rev"]} for n, a in made.items()}, ensure_ascii=False, indent=1),
                               encoding="utf-8")
nd = copy.deepcopy(lib[NEXT_AGENT]["def"])
ref = nd["form"]["rules"]
nd["form"]["rules"] = {**ref, "sha256": sha(b_n["คัดข่าว.rules.py"]), "size": len(b_n["คัดข่าว.rules.py"])}
nd["agents_md"] = md_n
got = call("PUT", f"/api/flows/{QF}/agents/{NEXT_AGENT}", {"def": nd, "base": lib[NEXT_AGENT]["rev"]})
next_rev = got.get("agent", got)["rev"]
print("Agent 4.1ข อัปแล้ว", next_rev[:10])
ex = {n: {**a["def"], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}} for n, a in made.items()}
r1 = room()
sets, new = node_sets(r1["doc"], ex[NAME_T], ex[NAME_C])
gone_now = [e["id"] for e in r1["doc"]["edges"] if (e["from"]["node"], e["from"]["port"]) in GONE_FROM]
ops = [{"k": "node", "id": i, "set": s, **({"unset": list(UNSET_BOX)} if i == BOX else {})} for i, s in sets.items()]
ops += [{"k": "node", "id": CMP, "new": True, "set": {k: v for k, v in new.items() if k != "id"}}]
ops += [{"k": "edge", "id": k, "v": None} for k in gone_now]
ops += [{"k": "edge", "id": k, "v": edge(*v)} for k, v in NEW_EDGES.items()]
s = send(r1, ops)
call("PUT", f"/api/flows/{QF}/notes/{RESULT_NOTE}", {"text": result_text(result_now["text"])})
print("Note ผลคัดข่าว v2: หัวกระดาษใหม่ แถวเดิมครบ")
miss_agent = wait_agents({NEXT: next_rev})
g2 = room()["doc"]
GN, GE = {n["id"]: n for n in g2["nodes"]}, {e["id"]: e for e in g2["edges"]}
miss = [f"{i}.{k}" for i, st in sets.items() for k, v in st.items() if GN.get(i, {}).get(k) != v]
miss += [f"{BOX}.{k} ยังอยู่" for k in UNSET_BOX if k in GN.get(BOX, {})]
miss += [f"{CMP}.{k}" for k, v in new.items() if GN.get(CMP, {}).get(k) != v]
miss += [k for k, v in NEW_EDGES.items() if (GE.get(k) or {}).get("from") != edge(*v)["from"] or GE[k].get("to") != edge(*v)["to"]]
miss += [f"ท่อเดิม {k} ยังอยู่" for k in gone_now if k in GE]
miss += [f"กล่อง {i} ยังไม่ได้ Agent รุ่นใหม่" for i in miss_agent]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
after_c = call("GET", f"/api/flows/{QF}/check")
was = {key(i) for i in before.get("issues", [])}
fresh = [i for i in after_c.get("issues", []) if key(i) not in was]
print("ตรวจผัง", after_c.get("counts"), "· ข้อใหม่:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · ดูแล้วรัน ติดตั้ง.py --คืน --go")
print("เสร็จ · ต่อไป: คุณTop กด ▶ ที่ 4.1ก (รุมได้หลาย session) แล้ว 4.1ค (ทีละ 1) กับ 4.1ข (รุมได้) รับต่อ · หรือรันทั้งกรุ๊ป 4")
