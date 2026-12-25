"""เฝ้า 1 · กรุ๊ป ryt9 = 1 กรุ๊ปใหญ่ มี 2 กรุ๊ปย่อย (4 ธ.ค. 2569 · ต่อจาก แยก.py)

คุณTop 4 ธ.ค. (ดูผังหลัง แยก.py): "นายเข้าใจผิดนิดนึง คือ ryt9 มันคือเว็บ 1 เว็บ ดังนั้นมันควรเป็น 1กรุ๊ป
แล้วมีสองกรุ๊ปย่อย กรุ๊ปนึงคือทางซ้าย อีกกรุ๊ปคือทางขวา"

หลังซ้อน:
  g_337ha563d "1 · เฝ้าคู่แข่ง v2 ryt9" (กรุ๊ปใหญ่ ช่องออกเดิม tp_5sp6te398 → สายทีม + สาย v2 ไม่แตะ)
    ├ g_ryt9_list "1ก · อัปเดตรายชื่อ ryt9" (ซ้าย) 1.1 1.2 1.3 1.5
    └ g_ryt9_make "1ข · ทำใบข่าว ryt9" (ขวา · ใหม่) 1.4 1.6
  ท่อ: 1ก ช่องออก → 1ข ช่องเข้า → 1.4 → 1ข ช่องออก → ช่องออกกรุ๊ปใหญ่เดิม · 1.4 พักงาน → 1.6 (เดิม)
  รันกรุ๊ปใหญ่ = แบบเดิม (1.1 ถึง 1.4) · รันกรุ๊ปย่อย = แยกกันได้

ใช้: python ซ้อนกรุ๊ป.py (ดูอย่างเดียว) · --go (ซ้อนจริง) · --คืน (กลับเป็นผังหลัง แยก.py ตาม สำรอง_ก่อนซ้อน.json)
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
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-nest-ryt9"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนซ้อน.json"

G_OUT, G_LIST, G_MAKE = "g_337ha563d", "g_ryt9_list", "g_ryt9_make"
B11, G12, G13, B14, S15, S16 = "b_p85y4w63d", "t_z4q3r263d", "t_vo5weh63d", "b_xu84tk63d", "t_94utiq63d", "t_ryt9_make_park"
TP_LIST_OUT, TP_OLD_IN, TP_OUT = "tp_ryt9_list_out", "tp_ryt9_make_in", "tp_5sp6te398"
TP_MAKE_IN, TP_MAKE_OUT = "tp_ryt9_make_in2", "tp_ryt9_make_out"
OLD_EDGES = {  # ผังหลัง แยก.py
    "e_ryt9_list_make": {"from": {"node": G_LIST, "port": TP_LIST_OUT}, "to": {"node": G_OUT, "port": TP_OLD_IN}},
    "e_ryt9_in_14": {"from": {"node": G_OUT, "port": TP_OLD_IN}, "to": {"node": B14, "port": "p_stdieo63d"}},
    "e_7ccbyy398": {"from": {"node": B14, "port": "p_lg9css63d"}, "to": {"node": G_OUT, "port": TP_OUT}},
}
NEW_EDGES = {
    "e_ryt9_list_make2": {"from": {"node": G_LIST, "port": TP_LIST_OUT}, "to": {"node": G_MAKE, "port": TP_MAKE_IN}},
    "e_ryt9_in_14b": {"from": {"node": G_MAKE, "port": TP_MAKE_IN}, "to": {"node": B14, "port": "p_stdieo63d"}},
    "e_ryt9_14_out": {"from": {"node": B14, "port": "p_lg9css63d"}, "to": {"node": G_MAKE, "port": TP_MAKE_OUT}},
    "e_ryt9_make_out": {"from": {"node": G_MAKE, "port": TP_MAKE_OUT}, "to": {"node": G_OUT, "port": TP_OUT}},
}
OUT_PORTS = [{"id": TP_OUT, "name": "1.4 ทำใบข่าว ryt9 · ข่าว"}]


def node_sets() -> dict[str, dict]:
    return {
        G_OUT: {"label": "1 · เฝ้าคู่แข่ง v2 ryt9",
                "detail": "เว็บ ryt9 · ซ้าย 1ก อัปเดตรายชื่อ (ดูหน้ารวมข่าว จองข่าวใหม่เข้าคิว) · ขวา 1ข ทำใบข่าว (หยิบข่าวในคิวมาอ่านฉบับเต็ม "
                          "กี่ session ก็ได้) · รันทั้งกรุ๊ปใหญ่ = ทำทั้งสองฝั่งต่อกันแบบเดิม",
                "x": -704, "y": 3125, "w": 1740, "h": 780, "inputs": [], "outputs": OUT_PORTS},
        G_LIST: {"parent": G_OUT, "x": 40, "y": 100},
        B14: {"parent": G_MAKE, "x": 60, "y": 110},
        S16: {"parent": G_MAKE, "x": 60, "y": 430},
    }


def new_nodes() -> dict[str, dict]:
    return {G_MAKE: {"kind": "group", "parent": G_OUT, "label": "1ข · ทำใบข่าว ryt9",
                     "detail": "หยิบข่าวที่จองไว้ในคิว (ของที่คารอหน้า 1.4) มาเปิดอ่านฉบับเต็ม · กด ▶ ทำต่อของที่คา ตั้งกี่ session ก็ได้ "
                               "ชิ้นหนึ่งถูกหยิบครั้งเดียว · ข่าวไปทั้งสายทีมและสาย v2",
                     "x": 1040, "y": 100, "w": 660, "h": 640, "collapsed": False,
                     "inputs": [{"id": TP_MAKE_IN, "name": "ข่าวที่จองแล้ว"}],
                     "outputs": [{"id": TP_MAKE_OUT, "name": "1.4 ทำใบข่าว ryt9 · ข่าว"}]}}


def apply(doc: dict) -> dict:
    d = copy.deepcopy(doc)
    d["nodes"] = [n for n in d["nodes"]] + [{"id": k, **copy.deepcopy(v)} for k, v in new_nodes().items()]
    nodes = {n["id"]: n for n in d["nodes"]}
    for nid, s in node_sets().items():
        nodes[nid].update(copy.deepcopy(s))
    d["edges"] = [e for e in d["edges"] if e["id"] not in OLD_EDGES] + [{"id": k, **copy.deepcopy(v)} for k, v in NEW_EDGES.items()]
    return d


sys.path.insert(0, str(ROOT / "server"))


def compiled_of(doc: dict) -> dict:
    from anvil.compile import compile_flow
    return compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})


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


def send(r0: dict, ops: list[dict]) -> dict:
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s


TOUCH = set(node_sets()) | set(new_nodes())

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    if busy := running():
        sys.exit(f"ไม่คืน: {busy}")
    r0 = room()
    if locks := [lk for lk in r0["locks"] if lk.get("key") in TOUCH]:
        sys.exit(f"ไม่คืน: มีคนเปิดตั้งค่าอยู่ {locks}")
    now = {n["id"]: n for n in r0["doc"]["nodes"]}
    ops = [{"k": "node", "id": nid, "set": {k: v for k, v in old.items() if k != "id"},
            "unset": [k for k in (now.get(nid) or {}) if k not in old and k != "id"]} for nid, old in bak["nodes"].items()]
    ops += [{"k": "edge", "id": eid, "v": None} for eid in NEW_EDGES]
    ops += [{"k": "edge", "id": eid, "v": {k: v for k, v in e.items() if k != "id"}} for eid, e in bak["edges"].items()]
    ops += [{"k": "node", "id": G_MAKE, "del": True}]
    send(r0, ops)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว")

print("== เช็ก ==")
busy = running()
r0 = room()
d = r0["doc"]
N, E = {n["id"]: n for n in d["nodes"]}, {e["id"]: e for e in d["edges"]}
locks = [lk for lk in r0["locks"] if lk.get("key") in TOUCH]
after = apply(d)
ca = compiled_of(after)
key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
fresh = [i for i in ca["issues"] if key(i) not in {key(j) for j in compiled_of(d)["issues"]}]
from anvil.queue import group_range  # noqa: E402
lab = {**{k: v["label"] for k, v in ca["boxes"].items()}, **{k: v["label"] for k, v in ca["gates"].items()}}
rg = {name: group_range(ca, boxes) for name, boxes in (("1 กรุ๊ปใหญ่", [B11, B14]), ("1ก", [B11]), ("1ข", [B14]))}
was = {"1 กรุ๊ปใหญ่": None, "1ก": group_range(compiled_of(d), [B11]), "1ข": group_range(compiled_of(d), [B14])}
checks = {
    "ไม่มีรอบรันค้าง": busy is None,
    "ไม่มีคนเปิดตั้งค่าของที่จะแก้": not locks,
    "ผังตอนนี้เป็นผังหลัง แยก.py": all({k: (E.get(eid) or {}).get(k) for k in ("from", "to")} == v for eid, v in OLD_EDGES.items())
    and (N.get(G_LIST) or {}).get("parent") is None and (N.get(B14) or {}).get("parent") == G_OUT
    and (N.get(S16) or {}).get("parent") == G_OUT and (N.get(G_OUT) or {}).get("outputs") == OUT_PORTS,
    "รหัสใหม่ยังไม่มีในผัง": not ((set(new_nodes()) | set(NEW_EDGES)) & (set(N) | set(E))),
    "ผังใหม่ (ลองบนสำเนา) ไม่มี error ใหม่": not [i for i in fresh if i["level"] == "error"],
    "ช่วงรันของ 1ก และ 1ข เหมือนตอนเป็นกรุ๊ปแยก": rg["1ก"] == was["1ก"] and rg["1ข"] == was["1ข"],
    "รันกรุ๊ปใหญ่ = 1.1 ถึง 1.4 ทั้งหมด": {B11, G12, G13, B14, S15, S16} <= set(rg["1 กรุ๊ปใหญ่"][0]) and rg["1 กรุ๊ปใหญ่"][1] == [B11],
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
for k, (allowed, entries) in rg.items():
    print(f"    {k}: เริ่ม {[lab[x] for x in entries]} · ช่วง {[lab.get(x, x) for x in allowed]}")
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))
if not GO:
    stop = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อซ้อน)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(stop)}" if stop else ""))
if not all(checks.values()):
    sys.exit("ไม่ซ้อน: เช็กไม่ผ่านข้างบน")

BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"], "nodes": {k: N[k] for k in node_sets()},
                           "edges": {k: E[k] for k in OLD_EDGES}, "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
ops = [{"k": "node", "id": G_OUT, "set": copy.deepcopy(node_sets()[G_OUT])}]  # กรุ๊ปใหญ่ขยายก่อน แล้วค่อยใส่ลูก
ops += [{"k": "node", "id": k, "set": copy.deepcopy(v), "new": True} for k, v in new_nodes().items()]
ops += [{"k": "node", "id": k, "set": copy.deepcopy(v)} for k, v in node_sets().items() if k != G_OUT]
ops += [{"k": "edge", "id": k, "v": None} for k in OLD_EDGES]
ops += [{"k": "edge", "id": k, "v": copy.deepcopy(v)} for k, v in NEW_EDGES.items()]
s = send(r0, ops)
g = room()["doc"]
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
want = apply(d)
WN, WE = {n["id"]: n for n in want["nodes"]}, {e["id"]: e for e in want["edges"]}
miss = [x for x in TOUCH if GN.get(x) != WN.get(x)] + [x for x in set(NEW_EDGES) | set(OLD_EDGES) if GE.get(x) != WE.get(x)]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
aft = call("GET", f"/api/flows/{QF}/check")
old_i = {(i.get("level"), i.get("code"), i.get("message")) for i in before.get("issues", [])}
new_i = [i for i in aft.get("issues", []) if (i.get("level"), i.get("code"), i.get("message")) not in old_i]
print("ตรวจผัง", aft.get("counts"), "· ข้อใหม่:", new_i or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in new_i):
    sys.exit("หยุด: ซ้อนไม่ครบหรือมี error ใหม่ · ดูแล้วรัน ซ้อนกรุ๊ป.py --คืน")
print("เสร็จ")
