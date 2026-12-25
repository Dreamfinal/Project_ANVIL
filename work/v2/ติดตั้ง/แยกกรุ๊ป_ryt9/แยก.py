"""เฝ้า 1 · แยกกรุ๊ป ryt9 เป็น "อัปเดตรายชื่อ" กับ "ทำใบข่าว" (4 ธ.ค. 2569)

คุณTop 4 ธ.ค.: "ถ้าสั่งรันทั้งกรุ๊ป มันจะผ่านกล่องแรกที่ลิสรายชื่อทุกครั้งเลย … มันควรแยกกรุ๊ปออกมาไหม ตัวอัพเดทรายชื่อ
และก็ควรเริ่มรันจากเกตจองได้ ฉันจะได้ส่ง 10 session ไปลุยหยิบงานในคิวไปทำ" → แผนใน work/v2/H_เว็บที่2/README.md ข้อ 4ข → "แยกเลย"

หลังแยก:
  กรุ๊ปใหม่ "1ก · อัปเดตรายชื่อ ryt9" = 1.1 → 1.2 จองคิว (หยิบ 50 จาก 1) → 1.3 เช็กซ้ำ → ช่องออกกรุ๊ป · พักงานทุกทาง → 1.5
  กรุ๊ปเดิม g_337ha563d เปลี่ยนชื่อเป็น "1ข · ทำใบข่าว ryt9" = ช่องเข้ากรุ๊ป → 1.4 → ช่องออกเดิม (ท่อไปสายทีมและสาย v2 ไม่แตะ)
                                                                              พักงาน → 1.6 พักงาน · ทำใบข่าว ryt9 (ใหม่)
  รันกรุ๊ป 1ก ครั้งเดียว = ข่าวใหม่ทุกข่าว (ไม่เกิน 50) ไปรอหน้า 1.4 เป็น 📦 ของที่คาอยู่ (คิว)
  รันกรุ๊ป 1ข ด้วย ▶ ทำต่อของที่คา กี่ session ก็ได้ · ชิ้นที่รอถูกหยิบได้ครั้งเดียว (stock.take → deliver)

ใช้:
  python แยก.py          ดูอย่างเดียว: เช็กกับ Server + ลองผังใหม่บนสำเนา (compile + ช่วงรันของทั้งสองกรุ๊ป) แล้วพิมพ์แผน
  python แยก.py --go     แยกจริง: สำรอง → แก้ผังในห้อง → flush → ตรวจผัง
  python แยก.py --คืน    คืนผังส่วนนี้ตาม สำรอง_ก่อนแยก.json (ลบของใหม่ · คืนกล่อง/ท่อเดิม)
หยุดเองถ้า: มีรอบรันค้าง · มีคนเปิดตั้งค่าของที่จะแก้ · ของเดิมต่างจากที่ออกแบบไว้ · รหัสใหม่มีอยู่แล้ว · ผังใหม่มี error ใหม่
· ช่วงรันของกรุ๊ปใหม่ไม่เป็นอย่างที่ตั้งใจ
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
CID = "claude-split-ryt9"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนแยก.json"

G_MAKE = "g_337ha563d"                 # กรุ๊ปเดิม → 1ข ทำใบข่าว (เก็บรหัสเดิม ท่อออกไปสายทีม/สาย v2 จึงไม่แตะ)
G_LIST = "g_ryt9_list"                 # ใหม่ → 1ก อัปเดตรายชื่อ
B11, G12, G13, B14, S15 = "b_p85y4w63d", "t_z4q3r263d", "t_vo5weh63d", "b_xu84tk63d", "t_94utiq63d"
S16 = "t_ryt9_make_park"               # ใหม่ · พักงานของ 1.4
TP_LIST_OUT, TP_MAKE_IN = "tp_ryt9_list_out", "tp_ryt9_make_in"
E_OLD_13_14, E_OLD_14_PARK = "e_79d97o63d", "e_c9qbjs63d"
NEW_EDGES = {
    "e_ryt9_13_out": {"from": {"node": G13, "port": "new"}, "to": {"node": G_LIST, "port": TP_LIST_OUT}},
    "e_ryt9_list_make": {"from": {"node": G_LIST, "port": TP_LIST_OUT}, "to": {"node": G_MAKE, "port": TP_MAKE_IN}},
    "e_ryt9_in_14": {"from": {"node": G_MAKE, "port": TP_MAKE_IN}, "to": {"node": B14, "port": "p_stdieo63d"}},
    "e_ryt9_14_park": {"from": {"node": B14, "port": "p_wbulxt63d"}, "to": {"node": S16, "port": "in"}},
}
TAKE = 50  # สูงสุดที่หน้าจอให้ตั้ง (ClaimGate.tsx MAX_TAKE) · ข่าวใหม่ต่อชั่วโมงมีไม่ถึงนี้

# ของเดิมที่ต้องเป็นแบบนี้ก่อนแยก (ดึงจากผังจริง 4 ธ.ค. 13:40)
EXPECT_PARENT = {n: G_MAKE for n in (B11, G12, G13, B14, S15)}
EXPECT_EDGES = {
    E_OLD_13_14: {"from": {"node": G13, "port": "new"}, "to": {"node": B14, "port": "p_stdieo63d"}},
    E_OLD_14_PARK: {"from": {"node": B14, "port": "p_wbulxt63d"}, "to": {"node": S15, "port": "in"}},
}
EXPECT_CLAIM = {"type": "claim", "bucket": "v2 · ข่าว ryt9 ที่จองแล้ว", "list": "ข่าว", "key": "url", "take": 1, "within_days": 30}
MAKE_OUT = [{"id": "tp_5sp6te398", "name": "1.4 ทำใบข่าว ryt9 · ข่าว"}]


def node_sets() -> dict[str, dict]:
    """ค่าที่จะตั้งให้โหนดเดิม (เฉพาะช่องที่เปลี่ยน)"""
    return {
        G_MAKE: {"label": "1ข · ทำใบข่าว ryt9",
                 "detail": "หยิบข่าวที่จองไว้ในคิว (ของที่คารอหน้า 1.4) มาเปิดอ่านฉบับเต็ม · กด ▶ ทำต่อของที่คา ตั้งกี่ session ก็ได้ "
                           "ชิ้นหนึ่งถูกหยิบครั้งเดียว · ข่าวไปทั้งสายทีมและสาย v2",
                 "x": 296, "y": 3125, "w": 660, "h": 640,
                 "inputs": [{"id": TP_MAKE_IN, "name": "ข่าวที่จองแล้ว"}], "outputs": MAKE_OUT},
        B11: {"parent": G_LIST, "x": 40, "y": 90,
              "detail": "เปิดหน้ารวมข่าวและหน้าหมวด (ต่างประเทศ เศรษฐกิจ หุ้น) ย้อนถึงเมื่อวาน จดรายการข่าวพร้อมลิงก์ "
                        "ไม่เข้าไปอ่าน · python ไม่ใช้ AI"},
        G12: {"parent": G_LIST, "x": 330, "y": 108, "gate": {**EXPECT_CLAIM, "take": TAKE}},
        G13: {"parent": G_LIST, "x": 600, "y": 110},
        S15: {"parent": G_LIST, "x": 330, "y": 420, "label": "1.5 พักงาน · อัปเดตรายชื่อ ryt9"},
        B14: {"x": 60, "y": 110},
    }


def new_nodes() -> dict[str, dict]:
    return {
        G_LIST: {"kind": "group", "parent": None, "label": "1ก · อัปเดตรายชื่อ ryt9",
                 "detail": "ดูหน้ารวมข่าวครั้งเดียว → จองข่าวใหม่ทุกข่าว (ไม่เกิน 50) → เช็กหัวข้อซ้ำ → ข่าวไปรอหน้า 1.4 เป็นคิว "
                           "· รันกรุ๊ปนี้ 1 ครั้งต่อการอัปเดตรายชื่อ ไม่ต้องตั้ง Output",
                 "x": -704, "y": 3125, "w": 960, "h": 640, "collapsed": False,
                 "inputs": [], "outputs": [{"id": TP_LIST_OUT, "name": "1.3 เช็กซ้ำ · หัวข้อ ryt9 · ใหม่"}]},
        S16: {"kind": "gate", "parent": G_MAKE, "label": "1.6 พักงาน · ทำใบข่าว ryt9", "x": 60, "y": 430,
              "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
              "gate": {"type": "store", "color": "#3d3b36"}},
    }


def apply(doc: dict) -> dict:
    """ผังหลังแยก (ทำบนสำเนา)"""
    d = copy.deepcopy(doc)
    nodes = {n["id"]: n for n in d["nodes"]}
    for nid, s in node_sets().items():
        nodes[nid].update(copy.deepcopy(s))
    d["nodes"] += [{"id": k, **copy.deepcopy(v)} for k, v in new_nodes().items()]
    d["edges"] = [e for e in d["edges"] if e["id"] not in EXPECT_EDGES]
    d["edges"] += [{"id": k, **copy.deepcopy(v)} for k, v in NEW_EDGES.items()]
    return d


# ---- เช็กบนเครื่องนี้ ---------------------------------------------------------------------------------------------
sys.path.insert(0, str(ROOT / "server"))


def compiled_of(doc: dict) -> dict:
    from anvil.compile import compile_flow
    return compile_flow({"schema": "anvil-flow/1", "name": F, "nodes": doc["nodes"], "edges": doc["edges"]})


def ranges(c: dict) -> dict:
    from anvil.queue import group_range
    from anvil.stock import _gates_before
    a_allowed, a_entries = group_range(c, [B11])
    b_allowed, b_entries = group_range(c, [B14])
    return {"1ก ช่วงรัน": sorted(a_allowed), "1ก กล่องแรก": a_entries,
            "1ข ช่วงรัน": sorted(b_allowed), "1ข กล่องแรก": b_entries,
            "เกตก่อน 1.4 (ทำต่อของที่คา)": sorted(_gates_before(c, B14))}


def range_ok(r: dict) -> list[str]:
    bad = []
    if set(r["1ก ช่วงรัน"]) != {B11, G12, G13, S15}:
        bad.append(f"ช่วงรัน 1ก = {r['1ก ช่วงรัน']} (ต้องเป็น 1.1 1.2 1.3 1.5)")
    if r["1ก กล่องแรก"] != [B11] or r["1ข กล่องแรก"] != [B14]:
        bad.append("กล่องแรกของกรุ๊ปไม่ตรง")
    if B14 in r["1ก ช่วงรัน"] or B11 in r["1ข ช่วงรัน"] or G12 in r["1ข ช่วงรัน"]:
        bad.append("ช่วงรันสองกรุ๊ปปนกัน")
    if S16 not in r["1ข ช่วงรัน"]:
        bad.append("1.6 พักงาน ไม่อยู่ในช่วงรัน 1ข")
    return bad


# ---- Server ------------------------------------------------------------------------------------------------------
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
    busy = running()
    if busy:
        sys.exit(f"ไม่คืน: {busy}")
    r0 = room()
    locks = [lk for lk in r0["locks"] if lk.get("key") in TOUCH]
    if locks:
        sys.exit(f"ไม่คืน: มีคนเปิดตั้งค่าอยู่ {locks}")
    now = {n["id"]: n for n in r0["doc"]["nodes"]}
    ops = []
    for nid, old in bak["nodes"].items():
        cur = now.get(nid) or {}
        ops.append({"k": "node", "id": nid, "set": {k: v for k, v in old.items() if k != "id"},
                    "unset": [k for k in cur if k not in old and k != "id"]})
    ops += [{"k": "edge", "id": eid, "v": None} for eid in NEW_EDGES]
    ops += [{"k": "edge", "id": eid, "v": {k: v for k, v in e.items() if k != "id"}} for eid, e in bak["edges"].items()]
    ops += [{"k": "node", "id": nid, "del": True} for nid in (S16, G_LIST)]  # ลูกของ G_LIST กลับไป G_MAKE ก่อนแล้ว (op บน)
    send(r0, ops)
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check").get("counts"))
    sys.exit("คืนแล้ว (ชิ้นที่เคยเข้า 1.6 ยังอยู่ในฐานข้อมูล แต่ไม่มีกล่องให้เห็น)")

print("== เช็ก ==")
busy = running()
r0 = room()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
E = {e["id"]: e for e in d["edges"]}
locks = [lk for lk in r0["locks"] if lk.get("key") in TOUCH]
after = apply(d)
c_before, c_after = compiled_of(d), compiled_of(after)
key = lambda i: (i["level"], i["code"], i["message"])  # noqa: E731
fresh = [i for i in c_after["issues"] if key(i) not in {key(j) for j in c_before["issues"]}]
rg = ranges(c_after)
bad_range = range_ok(rg)
checks = {
    "ไม่มีรอบรันค้าง": busy is None,
    "ไม่มีคนเปิดตั้งค่าของที่จะแก้": not locks,
    "กล่อง 1.1–1.5 อยู่ในกรุ๊ป 1 ตามเดิม": all((N.get(k) or {}).get("parent") == v for k, v in EXPECT_PARENT.items()),
    "ท่อ 1.3→1.4 และ 1.4→1.5 ตามเดิม": all({k: (E.get(eid) or {}).get(k) for k in ("from", "to")} == v for eid, v in EXPECT_EDGES.items()),
    "เกตจองคิวตั้งค่าตามเดิม (หยิบ 1)": (N.get(G12) or {}).get("gate") == EXPECT_CLAIM,
    "ช่องออกกรุ๊ป 1 ตามเดิม": (N.get(G_MAKE) or {}).get("outputs") == MAKE_OUT and not (N.get(G_MAKE) or {}).get("inputs"),
    "รหัสใหม่ยังไม่มีในผัง": not ((set(new_nodes()) | set(NEW_EDGES) | {TP_LIST_OUT, TP_MAKE_IN}) & (set(N) | set(E))),
    "ผังใหม่ (ลองบนสำเนา) ไม่มี error ใหม่": not [i for i in fresh if i["level"] == "error"],
    "ช่วงรันของสองกรุ๊ปเป็นอย่างที่ตั้งใจ": not bad_range,
}
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
if busy:
    print("   ", busy)
if locks:
    print("    คนเปิด:", locks)
print("    ข้อใหม่ในผังที่ลอง:", [(i["level"], i["code"], i["message"][:140]) for i in fresh] or "ไม่มี")
lab = {**{k: v["label"] for k, v in c_after["boxes"].items()}, **{k: v["label"] for k, v in c_after["gates"].items()}}
for k, v in rg.items():
    print(f"    {k}:", [lab.get(x, x) for x in v])
for b in bad_range:
    print("    ✗", b)
before = call("GET", f"/api/flows/{QF}/check")
print("  ตรวจผังของ Server ตอนนี้:", before.get("counts"))

print("\n== แผน ==")
for line in [
    "สร้างกรุ๊ป \"1ก · อัปเดตรายชื่อ ryt9\" (x -704 y 3125 · ที่เดิมของกรุ๊ป 1) ย้าย 1.1 1.2 1.3 1.5 เข้าไป",
    f"1.2 จองคิว: หยิบครั้งละ 1 → {TAKE} (ข่าวใหม่ทุกข่าวเข้าคิวในรอบเดียว)",
    "1.5 พักงาน เปลี่ยนชื่อเป็น \"1.5 พักงาน · อัปเดตรายชื่อ ryt9\" · ของที่เก็บอยู่ไม่หาย",
    "กรุ๊ปเดิมเปลี่ยนชื่อเป็น \"1ข · ทำใบข่าว ryt9\" (x 296) เหลือ 1.4 + ใหม่ \"1.6 พักงาน · ทำใบข่าว ryt9\"",
    "ท่อ: 1.3 ใหม่ → ช่องออก 1ก → ช่องเข้า 1ข \"ข่าวที่จองแล้ว\" → 1.4 · 1.4 พักงาน → 1.6 (ลบท่อเดิม 2 เส้น)",
    "ช่องออก 1ข และท่อไปสายทีม (3.2 ติดป้ายเทรนด์) กับสาย v2 (กรุ๊ป 4) ไม่แตะ",
    "แก้คำอธิบายกล่อง 1.1 ที่ยังเขียนว่าเปิดหน้าเดียว",
]:
    print("· " + line)
if not GO:
    stop = [k for k, v in checks.items() if not v]
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อแยก)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(stop)}" if stop else ""))
if not all(checks.values()):
    sys.exit("ไม่แยก: เช็กไม่ผ่านข้างบน")

BAK.write_text(json.dumps({"epoch": r0["epoch"], "rev": r0["rev"],
                           "nodes": {k: N[k] for k in node_sets()}, "edges": {k: E[k] for k in EXPECT_EDGES},
                           "check": before}, ensure_ascii=False, indent=1), encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
ops = [{"k": "node", "id": k, "set": copy.deepcopy(v), "new": True} for k, v in new_nodes().items() if k == G_LIST]
ops += [{"k": "node", "id": k, "set": copy.deepcopy(v)} for k, v in node_sets().items()]
ops += [{"k": "node", "id": k, "set": copy.deepcopy(v), "new": True} for k, v in new_nodes().items() if k != G_LIST]
ops += [{"k": "edge", "id": k, "v": None} for k in EXPECT_EDGES]
ops += [{"k": "edge", "id": k, "v": copy.deepcopy(v)} for k, v in NEW_EDGES.items()]
s = send(r0, ops)

g = room()["doc"]
want = apply(d)
GN, GE = {n["id"]: n for n in g["nodes"]}, {e["id"]: e for e in g["edges"]}
WN, WE = {n["id"]: n for n in want["nodes"]}, {e["id"]: e for e in want["edges"]}
miss = [nid for nid in TOUCH if GN.get(nid) != WN.get(nid)]
miss += [eid for eid in set(NEW_EDGES) | set(EXPECT_EDGES) if GE.get(eid) != WE.get(eid)]
print("ไม่ตรงที่ตั้งใจ:", miss or "ไม่มี")
aft = call("GET", f"/api/flows/{QF}/check")
was = {(i.get("level"), i.get("code"), i.get("message")) for i in before.get("issues", [])}
new_i = [i for i in aft.get("issues", []) if (i.get("level"), i.get("code"), i.get("message")) not in was]
print("ตรวจผัง", aft.get("counts"), "· ข้อใหม่:", new_i or "ไม่มี")
if miss or s.get("fix") or any(i.get("level") == "error" for i in new_i):
    sys.exit("หยุด: แยกไม่ครบหรือมี error ใหม่ · ดูแล้วรัน แยก.py --คืน")
print("เสร็จ")
