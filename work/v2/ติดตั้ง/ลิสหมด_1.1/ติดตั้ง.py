"""เฝ้า 1 · 1.1 ดูหน้ารวมข่าว ryt9: ไม่มีข่าวใหม่ = ลงพักงาน 1.5 (5 ธ.ค. 2569)

คุณTop: "พอมันครบหมดแล้ว … พอกดรันครั้งถัดไป งานมันกลับไม่ยอมลงถังพัง (เพื่อให้ฉันรู้ว่าลิสมันหมดแล้วนะ) อันนี้มันบัค นายแก้หน่อย"
ต้นเหตุ: 1.1 ส่งรายการเต็มทุกครั้ง ไม่รู้ว่าข่าวไหนเคยส่งแล้ว (เกต 1.2 เป็นตัวนับ "ว่าง x / n") งานจึงเสร็จปกติเสมอ ไม่เคยลงพักงาน
แก้ (เป็นผู้ใช้ ANVIL ไม่แก้โค้ด ANVIL): สคริปต์ใหม่ `ใหม่/ดูหน้ารวมข่าว.py` + Note "ข่าว ryt9 ที่ส่งในรายการแล้ว" แปะที่กล่องแบบ code_rw
- Note ใหม่ตั้งต้นด้วยรายชื่อที่เกต 1.2 เก็บอยู่ตอนนี้ (อ่านจากฐานข้อมูลของโรงงาน อ่านอย่างเดียว) รอบแรกหลังติดตั้งจึงรู้แล้วว่าข่าวไหนเคยส่ง
- แก้ที่ Agent ในคลัง ("1.1 ดูหน้ารวมข่าว ryt9") แล้วห้องผังให้กล่องรับรุ่นใหม่เอง · แปะ Note ที่กล่องในผัง

python ติดตั้ง.py (ดูอย่างเดียว) · --go · --คืน (Agent กลับเป็น def เดิมใน สำรอง.json · ถอด Note ออกจากกล่อง · Note ยังอยู่ ลบเองได้)
หยุดเองถ้า: มีรอบที่แตะกรุ๊ป 1ก / กล่อง 1.1 · มีคนเปิดกล่อง 1.1 · สคริปต์บนกล่องไม่ใช่รุ่นก่อนแก้ · มี Note ชื่อนี้อยู่แล้ว · มี error ใหม่
"""
import ast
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
API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
CID = "claude-ryt9-11-empty-park"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง.json"
BOX, GROUP, GATE = "b_p85y4w63d", "g_ryt9_list", "t_z4q3r263d"
SCRIPT = "ดูหน้ารวมข่าว.py"
OLD_SHA = "d8d301af66cd9c87d8c127ae2be40d310508a654d876276a0804463e4acfc22d"
NEW = (H / "ใหม่" / SCRIPT).read_bytes()
NOTE = "ข่าว ryt9 ที่ส่งในรายการแล้ว"
MONGO = "mongodb://127.0.0.1:27027/?directConnection=true"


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
    """รอบที่ยังวิ่งและแตะ 1.1: รอบทั้งโรงงาน หรือช่วงที่เริ่ม/จบที่ 1.1 หรือในกรุ๊ป 1ก หรือรอบกรุ๊ป 1ก / กรุ๊ปใหญ่ที่มี 1ก
    · Server บอกช่วงเป็น from / to / boxes (จำนวน) / group (ชื่อกรุ๊ป)"""
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    nodes = {n["id"]: n for n in doc["nodes"]}

    def ups(i):  # the groups a node sits in, inner first
        out = []
        while i and nodes.get(i, {}).get("parent"):
            i = nodes[i]["parent"]
            out.append(i)
        return out
    mine = {GROUP, *ups(GROUP)}
    labels = {nodes[g].get("label") for g in mine if g in nodes}
    for x in call("GET", f"/api/flows/{QF}/runs?limit=50")["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] in ("stopped", "finished", "cancelled", "failed"):
            continue
        rng = st.get("range") or {}
        ends = {i for i in (rng.get("from"), rng.get("to")) if i}
        if not rng or BOX in ends or any(GROUP in ups(i) for i in ends) or (rng.get("group") and rng["group"] in labels):
            return f"รอบ {x['run_id']} ยัง {st['state']} และแตะ 1.1"
        print(f"    (รอบ {x['run_id']} ยัง {st['state']} ที่กล่องอื่น · ไม่แตะ 1.1)")
    return None


def seed_text() -> tuple[str, int]:
    """the Note to start with: every link of the list gate 1.2 keeps now (read only from the factory's database)"""
    from pymongo import MongoClient
    c = MongoClient(MONGO, serverSelectionTimeoutMS=5000)
    reg = c["anvil"]["factory_dbs"].find_one({"name": F})
    doc = c[reg["db"]]["claim_lists"].find_one({"_id": GATE}) if reg else None
    items = (doc or {}).get("items") or []
    head = next(ast.literal_eval(n.value) for n in ast.parse(NEW.decode("utf-8")).body  # the script's own head line, same text
                if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "SENT_HEAD")
    lines = sorted({(i.get("วันที่") or "ไม่พบข้อมูล", i["url"]) for i in items if isinstance(i, dict) and i.get("url")}, reverse=True)
    return head + "\n" + "".join(f"{d} {u}\n" for d, u in lines), len(lines)


r0 = room()
d = r0["doc"]
N = {n["id"]: n for n in d["nodes"]}
box = N[BOX]
aid = ((box.get("executor") or {}).get("agent") or {}).get("id")
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"]}
agent = lib[aid]
notes = {n["name"]: n for n in call("GET", f"/api/flows/{QF}/notes")["notes"]}
busy = running(d)
locks = [lk for lk in r0.get("locks", []) if lk.get("key") in (BOX, GROUP)]
before = call("GET", f"/api/flows/{QF}/check")
key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731


def wait_rev(rev):
    for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเองแต่ไม่ทันที
        call("POST", f"/api/live/{QF}/flush", {})
        g = {n["id"]: n for n in room()["doc"]["nodes"]}
        if ((g[BOX].get("executor") or {}).get("agent") or {}).get("rev") == rev:
            return g
        time.sleep(1.5)
    return None


if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    if busy or locks:
        sys.exit(f"ไม่คืน: {busy or locks}")
    if not GO:
        sys.exit("ดูอย่างเดียว: จะคืน Agent เป็น def เดิม และถอด Note ออกจากกล่อง (ใส่ --คืน --go)")
    got = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": bak["def"], "base": agent["rev"]})
    rev = got.get("agent", got)["rev"]
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                               "ops": [{"k": "node", "id": BOX, "set": {"notes": bak["notes"]}}]})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("กล่องได้ Agent เดิม:", "ใช่" if wait_rev(rev) else "ยังไม่ได้")
    sys.exit("คืนแล้ว · Note ยังอยู่ (ลบเองได้)")

ex = agent["def"]
scripts = ex.get("scripts") or []
cur = next((s for s in scripts if s.get("name") == SCRIPT), None)
seed, n_seed = seed_text()
checks = {
    "ไม่มีรอบที่แตะ 1.1": busy is None,
    "ไม่มีคนเปิดกล่อง 1.1 / กรุ๊ป 1ก": not locks,
    f"Agent {agent.get('name')} ใช้ {SCRIPT} รุ่นก่อนแก้": bool(cur) and cur.get("sha256") == OLD_SHA,
    "กล่องใช้ Agent รุ่นเดียวกับคลัง": ((box.get("executor") or {}).get("agent") or {}).get("rev") == agent["rev"],
    f"ยังไม่มี Note ชื่อ {NOTE}": NOTE not in notes,
    "ทางออกพักงานของ 1.1 ต่อเข้า 1.5": any(e["from"]["node"] == BOX and e["to"]["node"] == "t_94utiq63d" for e in d["edges"]),
    f"รายชื่อที่เกต 1.2 เก็บไว้ ({n_seed} ข่าว)": n_seed > 0,
}
print("== เช็ก ==")
for k, v in checks.items():
    print(("  ✓ " if v else "  ✗ ") + k)
print("  ตรวจผังตอนนี้:", before.get("counts"))
print("\n== แผน ==")
print(f"· อัปไฟล์ {SCRIPT} ({sha(NEW)[:10]}… {len(NEW):,} ไบต์)")
print(f"· Agent \"{agent.get('name')}\": {SCRIPT} รุ่นใหม่ (ไม่มีข่าวใหม่ = พักงาน)")
print(f"· สร้าง Note \"{NOTE}\" ตั้งต้น {n_seed} ลิงก์จากรายชื่อที่เกต 1.2 เก็บไว้ · แปะที่กล่อง 1.1 แบบ code_rw")
bad = [k for k, v in checks.items() if not v]
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (f" · ตอนนี้ --go จะหยุดเพราะ: {' · '.join(bad)}" if bad else ""))
if bad:
    sys.exit("ไม่ทำ: " + " · ".join(bad))

BAK.write_text(json.dumps({"def": agent["def"], "rev": agent["rev"], "notes": box.get("notes") or []}, ensure_ascii=False, indent=1),
               encoding="utf-8")
print("สำรองแล้ว:", BAK.name)
call("PUT", f"/api/blobs/{sha(NEW)}", raw=NEW, ctype="application/octet-stream")
print("อัปไฟล์", SCRIPT)
nt = call("POST", f"/api/flows/{QF}/notes", {"name": NOTE, "text": seed})
nt = nt.get("note", nt)
print("สร้าง Note", nt["id"], nt.get("name"))
nd = json.loads(json.dumps(ex))
nd["scripts"] = [{**s, "sha256": sha(NEW), "size": len(NEW)} if s.get("name") == SCRIPT else s for s in scripts]
got = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": nd, "base": agent["rev"]})
rev = got.get("agent", got)["rev"]
print("Agent", agent.get("name"), rev[:10])
r1 = room()
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r1["epoch"], "since": r1["rev"], "selected": [], "want": [],
                                           "ops": [{"k": "node", "id": BOX, "set": {"notes": [*(box.get("notes") or []),
                                                                                               {"id": nt["id"], "mode": "code_rw"}]}}]})
print("แปะ Note · ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี")
g = wait_rev(rev)
ok_box = bool(g) and any(x.get("id") == nt["id"] and x.get("mode") == "code_rw" for x in g[BOX].get("notes") or []) and \
    any(x.get("sha256") == sha(NEW) for x in (g[BOX].get("executor") or {}).get("scripts") or [])
after = call("GET", f"/api/flows/{QF}/check")
fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
print("กล่อง 1.1 ได้สคริปต์ใหม่ + Note:", "ใช่" if ok_box else "ไม่ครบ")
print("ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
if not ok_box or any(x.get("level") == "error" for x in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · คืนได้ด้วย: python ติดตั้ง.py --คืน --go")
print("เสร็จ · กด ▶ ที่ 1.1 ตอนไม่มีข่าวใหม่ = งานลง 1.5 พักงาน (ใบ ryt9-ไม่มีข่าวใหม่.md)")
