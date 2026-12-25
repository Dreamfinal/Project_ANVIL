"""เฝ้า 1 · กรุ๊ป ryt9 แบบที่คุณTop อธิบาย: ซ้าย = อัปเดตรายชื่อ (1.1) · ขวา = เกตจองคิวแจกงานทีละชิ้น → 1.3 → 1.4 (4 ธ.ค. 2569)

คุณTop 4 ธ.ค. (ดูผังหลัง ซ้อนกรุ๊ป.py): "กล่องแรกซ้ายสุด นำข่าวออกมาหมดทั้งหน้า แล้วส่งไปจองคิวเฉย … มันไม่ตรงกับที่ฉันอธิบาย"
→ เลือกทาง "แก้ ANVIL": เกตจองคิวเก็บรายชื่อไว้ แล้วเริ่มรันที่เกตได้ (ANVIL ข้อ 262 · 📋 keep) → "ทำเลย"

หลังปรับ (ใช้ได้เมื่อ Server เป็นรุ่นที่มีข้อ 262 แล้ว: เช็กเอง):
  กรุ๊ปใหญ่ "1 · เฝ้าคู่แข่ง v2 ryt9"
    ├ 1ก อัปเดตรายชื่อ ryt9: 1.1 ดูหน้ารวมข่าว → ช่องออก "1.1 · รายการข่าว" · พักงาน → 1.5
    └ 1ข ทำใบข่าว ryt9: ช่องเข้า "รายชื่อข่าว" → 1.2 จองคิว (📋 เก็บรายชื่อ · แจกครั้งละ 1) → 1.3 เช็กซ้ำ → 1.4 → ช่องออกเดิม
                          หมดคิว / ซ้ำ / พักงานของ 1.4 → 1.6
  ใช้: รัน 1ก = อัปเดตรายชื่อในเกต 1.2 (ไม่แจก) · กด ▶ แจกงาน ที่ 1.2 = หลาย session หยิบคนละข่าวจนรายชื่อหมด

python แจกจากรายชื่อ.py (ดูอย่างเดียว) · --go · --คืน (กลับเป็นผังหลัง ซ้อนกรุ๊ป.py ตาม สำรอง_ก่อนแจก.json)
"""
import copy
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
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-ask-ryt9"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนแจก.json"

G_OUT, G_LIST, G_MAKE = "g_337ha563d", "g_ryt9_list", "g_ryt9_make"
B11, G12, G13, B14, S15, S16 = "b_p85y4w63d", "t_z4q3r263d", "t_vo5weh63d", "b_xu84tk63d", "t_94utiq63d", "t_ryt9_make_park"
TP_LIST_OUT, TP_MAKE_IN = "tp_ryt9_list_out", "tp_ryt9_make_in2"
OLD_CLAIM = {"type": "claim", "bucket": "v2 · ข่าว ryt9 ที่จองแล้ว", "list": "ข่าว", "key": "url", "take": 50, "within_days": 30}
NEW_CLAIM = {**OLD_CLAIM, "take": 1, "keep": True}
OLD_EDGES = {  # ผังหลัง ซ้อนกรุ๊ป.py (เทียบ from/to ทุกเส้น)
    "e_uqn9lk63d": ((B11, "p_3txdga63d"), (G12, "in")),
    "e_7k2rjg63d": ((G12, "none"), (S15, "in")),
    "e_10m3w363d": ((G13, "dup"), (S15, "in")),
    "e_ryt9_13_out": ((G13, "new"), (G_LIST, TP_LIST_OUT)),
    "e_ryt9_in_14b": ((G_MAKE, TP_MAKE_IN), (B14, "p_stdieo63d")),
}
NEW_EDGES = {
    "e_ryt9_11_out": ((B11, "p_3txdga63d"), (G_LIST, TP_LIST_OUT)),
    "e_ryt9_in_12": ((G_MAKE, TP_MAKE_IN), (G12, "in")),
    "e_ryt9_12_none": ((G12, "none"), (S16, "in")),
    "e_ryt9_13_dup": ((G13, "dup"), (S16, "in")),
    "e_ryt9_13_14": ((G13, "new"), (B14, "p_stdieo63d")),
}
edge = lambda a, b: {"from": {"node": a[0], "port": a[1]}, "to": {"node": b[0], "port": b[1]}}  # noqa: E731


def node_sets() -> dict[str, dict]:
    return {
        G_LIST: {"w": 540, "outputs": [{"id": TP_LIST_OUT, "name": "1.1 ดูหน้ารวมข่าว ryt9 · รายการข่าว"}],
                 "detail": "ดูหน้ารวมข่าวครั้งเดียว ได้รายชื่อข่าววันนี้และเมื่อวานทั้งหมด ส่งไปเป็นรายชื่อของเกต 1.2 (แทนรายชื่อเดิม ยังไม่แจกงาน) "
                           "· รันกรุ๊ปนี้ 1 ครั้ง = อัปเดตรายชื่อ 1 ครั้ง (Output 1)"},
        G_MAKE: {"x": 620, "w": 1300, "inputs": [{"id": TP_MAKE_IN, "name": "รายชื่อข่าว"}],
                 "detail": "กด ▶ แจกงาน ที่เกต 1.2: แต่ละงานได้ข่าวที่ยังว่าง 1 ข่าวจากรายชื่อ → เช็กหัวข้อซ้ำ → อ่านข่าวฉบับเต็ม "
                           "· ตั้งกี่ session ก็ได้ ไม่หยิบซ้ำกัน · รายชื่อหมด รอบหยุดเอง"},
        G12: {"parent": G_MAKE, "x": 60, "y": 108, "gate": NEW_CLAIM},
        G13: {"parent": G_MAKE, "x": 330, "y": 262},
        B14: {"x": 640, "y": 135},
        S16: {"x": 640, "y": 440},
        S15: {"x": 300, "y": 456},
    }


def apply(doc: dict) -> dict:
    d = copy.deepcopy(doc)
    nodes = {n["id"]: n for n in d["nodes"]}
    for nid, s in node_sets().items():
        nodes[nid].update(copy.deepcopy(s))
    d["edges"] = [e for e in d["edges"] if e["id"] not in OLD_EDGES] + [{"id": k, **edge(*v)} for k, v in NEW_EDGES.items()]
    return d


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def running() -> str | None:
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            return f"รอบ {x['run_id']} ยัง {st['state']}"
    return None


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s


TOUCH = set(node_sets())

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    if busy := running():
        sys.exit(f"ไม่คืน: {busy}")
    r0 = room()
    now = {n["id"]: n for n in r0["doc"]["nodes"]}
    ops = [{"k": "node", "id": nid, "set": {k: v for k, v in old.items() if k != "id"},
            "unset": [k for k in (now.get(nid) or {}) if k not in old and k != "id"]} for nid, old in bak["nodes"].items()]
    ops += [{"k": "edge", "id": k, "v": None} for k in NEW_EDGES]
    ops += [{"k": "edge", "id": k, "v": {x: y for x, y in e.items() if x != "id"}} for k, e in bak["edges"].items()]
    send(r0, ops)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว (รายชื่อที่เกตเก็บไว้ยังอยู่ในฐานข้อมูล ไม่มีผลเมื่อเกตไม่ได้ติ๊กเก็บรายชื่อ)")

print("== เช็ก ==")
from anvil.compile import compile_flow  # noqa: E402
from anvil.queue import group_range, keep_gate  # noqa: E402  (มีเฉพาะโค้ดรุ่นข้อ 262)
busy = running()
r0 = room()
d = r0["doc"]
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
locks = [lk for lk in r0["locks"] if lk.get("key") in TOUCH]
after = apply(d)
cmp = lambda doc: compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})  # noqa: E731
key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
ca = cmp(after)
fresh = [i for i in ca["issues"] if key(i) not in {key(j) for j in cmp(d)["issues"]}]
lab = {**{k: v["label"] for k, v in ca["boxes"].items()}, **{k: v["label"] for k, v in ca["gates"].items()}}
r_list, r_make = group_range(ca, [B11]), group_range(ca, [B14])
# Server ที่รันอยู่ต้องรู้จัก keep: ลองถามให้ตรวจผังใหม่ (compile ของ Server) ว่าไม่มี GATE_CONFIG ที่ 1.2
srv = call("POST", "/api/compile", {"schema": "anvil-flow/1", "name": F, "nodes": after["nodes"], "edges": after["edges"]})
srv_bad = [i for i in srv.get("issues", []) if i.get("level") == "error"]
# Server รุ่นที่มีข้อ 262 ปฏิเสธ keep ที่ไม่ใช่ true/false (รุ่นเก่าไม่รู้จัก keep เลย จะไม่บอกอะไร)
probe = {"schema": "anvil-flow/1", "name": "probe", "edges": [], "nodes": [
    {"id": "q", "kind": "gate", "parent": None, "label": "q", "x": 0, "y": 0, "inputs": [{"id": "in", "name": "in"}],
     "outputs": [{"id": "got", "name": "got"}, {"id": "none", "name": "none"}],
     "gate": {"type": "claim", "bucket": "b", "list": "x", "keep": "yes"}}]}
new_server = any("keep" in (i.get("message") or "") for i in call("POST", "/api/compile", probe).get("issues", []))
checks = {
    "ไม่มีรอบรันค้าง": busy is None,
    "ไม่มีคนเปิดตั้งค่าของที่จะแก้": not locks,
    "1.2 ตั้งค่าตามเดิม (หยิบ 50 ไม่เก็บรายชื่อ)": (N.get(G12) or {}).get("gate") == OLD_CLAIM,
    "ท่อเดิมตรงตามผังหลัง ซ้อนกรุ๊ป.py": all(E.get(k) and {x: E[k][x] for x in ("from", "to")} == edge(*v) for k, v in OLD_EDGES.items()),
    "รหัสท่อใหม่ยังไม่มี": not (set(NEW_EDGES) & set(E)),
    "ผังใหม่ (ลองบนสำเนา) ไม่มี error ใหม่": not [i for i in fresh if i["level"] == "error"],
    "Server ที่รันอยู่เป็นรุ่นข้อ 262 (รู้จัก 📋 keep)": new_server,
    "Server ตรวจผังใหม่ไม่มี error": not srv_bad,
    "1.2 เป็นเกตเก็บรายชื่อ": keep_gate(ca, G12),
    "รัน 1ก = 1.1 กับ 1.5 (ไปถึงเกต 1.2 เพื่อส่งรายชื่อ)": set(r_list[0]) >= {B11, S15, G12} and B14 not in r_list[0],
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
print("    Server ตรวจ:", [(i.get("code"), i.get("message", "")[:120]) for i in srv_bad] or "ไม่มี error")
print("    รัน 1ก:", [lab.get(x, x) for x in r_list[0]])
print("    รัน 1ข (กล่อง):", [lab.get(x, x) for x in r_make[0]], "· เริ่มที่เกต 1.2 Server ใส่ 1.2 1.3 1.6 เพิ่มให้เอง")
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))
if not GO:
    stop = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(stop)}" if stop else ""))
if not all(checks.values()):
    sys.exit("ไม่ปรับ: เช็กไม่ผ่านข้างบน")

BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "nodes": {k: N[k] for k in node_sets()},
                           "edges": {k: E[k] for k in OLD_EDGES}, "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
ops = [{"k": "node", "id": G_MAKE, "set": copy.deepcopy(node_sets()[G_MAKE])}, {"k": "node", "id": G_LIST, "set": copy.deepcopy(node_sets()[G_LIST])}]
ops += [{"k": "node", "id": k, "set": copy.deepcopy(v)} for k, v in node_sets().items() if k not in (G_MAKE, G_LIST)]
ops += [{"k": "edge", "id": k, "v": None} for k in OLD_EDGES]
ops += [{"k": "edge", "id": k, "v": edge(*v)} for k, v in NEW_EDGES.items()]
s = send(r0, ops)
g = room()["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
want = apply(d)
WN, WE = {n["id"]: n for n in want["nodes"]}, {e["id"]: e for e in want["edges"]}
miss = [x for x in TOUCH if GN.get(x) != WN.get(x)] + [x for x in set(NEW_EDGES) | set(OLD_EDGES) if GE.get(x) != WE.get(x)]
aft = call("GET", f"/api/flows/{QF}/check")
old_i = {(i.get("level"), i.get("code"), i.get("message")) for i in before.get("issues", [])}
new_i = [i for i in aft.get("issues", []) if (i.get("level"), i.get("code"), i.get("message")) not in old_i]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี", "· ตรวจผัง", aft.get("counts"), "· ข้อใหม่:", new_i or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in new_i):
    sys.exit("หยุด: ปรับไม่ครบหรือมี error ใหม่ · ดูแล้วรัน แจกจากรายชื่อ.py --คืน")
print("เสร็จ · ต่อไป: รันกรุ๊ป 1ก ครั้งเดียว (เกต 1.2 ได้รายชื่อ) แล้วกด ▶ แจกงาน ที่ 1.2")
