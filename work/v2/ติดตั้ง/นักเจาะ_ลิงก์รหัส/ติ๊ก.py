"""เฝ้า 3 · ติ๊ก "🔗 ไม่ให้ AI พิมพ์ลิงก์ (ANVIL ใส่ลิงก์ให้)" ที่นักเจาะ v2 ทั้ง 11 หมวด + 5.3 นักเจาะกิ่ง (5 ธ.ค. 2569 · ANVIL ข้อ 268)
ทำนักเจาะ 11 หมวดไปก่อน ~07:57 · 5.3 เพิ่มทีหลัง คุณTop "ติ๊ก 5.3 เลย" (กล่องแบบฟอร์มที่ออกเน็ตอีกกล่องที่พิมพ์ลิงก์)

คุณTop: "ไอตรงตัวช่วย ai อะ เราน่าจะมีติ๊กได้นะ ติ๊ก ไม่ให้ ai จด url / anvil จะทำให้" → "เริ่มตามแผน" (ขั้น 3: นักเจาะก่อน)
ห้องทดลอง work/v2/ห้องทดลอง_ลิงก์รหัส_5ธค/: อ้างรหัสถูก 9/9 ไม่พิมพ์ลิงก์เอง ด่านลิงก์ผ่านทั้ง 2 รอบ
แก้แค่ executor.links = "anvil" ที่ Agent ในคลังของโรงงาน (PUT agents/<id> พร้อม base = rev เดิม) · ไม่แตะคู่มือ กติกา ท่อ
ผลข้างเคียง: งานนักเจาะไปได้เฉพาะเครื่องที่เสนอป้าย link-ids (ANVIL รุ่น 5 ธ.ค. บ่าย) · เครื่องทีมที่ยังไม่อัปเดตไม่หยิบงานนี้

ใช้: python ติ๊ก.py (ดูอย่างเดียว) · --go · ย้อนกลับ: python ติ๊ก.py --คืน [--go] (เอา links ออกจาก def ที่สำรองไว้)
"""
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, F = "http://127.0.0.1:8790", "เฝ้า 3 เจาะข้อมูล"
QF = urllib.parse.quote(F)
CID = "claude-v2-w3-links"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
BAK = H / "สำรอง_ก่อนติ๊ก.json"
LABEL = re.compile(r"^3\.(\d+) นักเจาะ · (.+)$")
EXTRA = {"5.3 นักเจาะกิ่ง"}  # กล่องแบบฟอร์มที่ออกเน็ตอีกกล่อง (ป้ายตรงทุกตัวอักษร)
WANT = 12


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


r0 = room()
nodes = {n["id"]: n for n in r0["doc"]["nodes"]}
digs = {i: n for i, n in nodes.items() if n.get("kind") == "box" and (LABEL.match(n.get("label") or "") or n.get("label") in EXTRA)}
aids = {i: ((n.get("executor") or {}).get("agent") or {}).get("id") for i, n in digs.items()}
busy = running()
locks = [f"{lk.get('name')} → {lk.get('key')}" for lk in r0.get("locks") or [] if lk.get("key") in digs]
print(f"กล่อง {len(digs)} กล่อง · รอบค้าง: {busy or 'ไม่มี'} · คนเปิดกล่อง: {locks or 'ไม่มี'}")
if len(digs) != WANT or not all(aids.values()):
    sys.exit(f"ไม่ทำ: ต้องเจอ {WANT} กล่อง (นักเจาะ 11 หมวด + {', '.join(EXTRA)}) ที่มี Agent (เจอ {len(digs)} · ไม่มี Agent: "
             f"{[digs[i]['label'] for i, a in aids.items() if not a]})")
lib = {a["id"]: a for a in call("POST", f"/api/flows/{QF}/agents/full", {"ids": sorted(set(aids.values()))})["agents"]}
bad = [digs[i]["label"] for i, a in aids.items() if lib[a]["def"].get("answer") != "form"]
if bad:
    sys.exit(f"ไม่ทำ: กล่องที่ไม่ใช่ AI คิดอย่างเดียว {bad} (ติ๊กนี้ใช้ได้เฉพาะโหมดแบบฟอร์ม)")

if BACK:
    bak = json.loads(BAK.read_text(encoding="utf-8"))
    plan = [(i, a) for i, a in aids.items() if lib[a]["def"].get("links") != bak["defs"][a].get("links")]
else:
    plan = [(i, a) for i, a in aids.items() if lib[a]["def"].get("links") != "anvil"]
for i, a in sorted(plan, key=lambda x: digs[x[0]]["label"]):
    print(f"· {digs[i]['label']} ({a} rev {lib[a]['rev'][:10]}): links {lib[a]['def'].get('links')!r} → "
          f"{json.loads(BAK.read_text(encoding='utf-8'))['defs'][a].get('links') if BACK else 'anvil'!r}")
if not plan:
    sys.exit("ไม่มีอะไรต้องทำ")
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำจริง)" + (" · ตอนนี้ --go จะหยุด: มีรอบค้างหรือมีคนเปิดกล่อง" if busy or locks else ""))
if busy or locks:
    sys.exit("ไม่ทำ: มีรอบค้างหรือมีคนเปิดกล่อง")
before = call("GET", f"/api/flows/{QF}/check")
if not BACK:  # สำรองไม่ทับของเดิม: Agent ที่สำรองไว้แล้วเก็บ def ก่อนติ๊กครั้งแรก · กล่องที่เพิ่มทีหลัง (5.3) เติมเข้าไป
    old = json.loads(BAK.read_text(encoding="utf-8")) if BAK.exists() else {"defs": {}, "revs": {}}
    new = [a for a in aids.values() if a not in old["defs"]]
    if new:
        BAK.write_text(json.dumps({"defs": {**old["defs"], **{a: lib[a]["def"] for a in new}},
                                   "revs": {**old["revs"], **{a: lib[a]["rev"] for a in new}}}, ensure_ascii=False, indent=1),
                       encoding="utf-8")
        print("สำรองแล้ว:", BAK.name, f"(เพิ่ม {len(new)} Agent)")
revs = {}
for i, a in plan:
    d = dict(lib[a]["def"])
    if BACK:
        d.pop("links", None)
        old = json.loads(BAK.read_text(encoding="utf-8"))["defs"][a].get("links")
        if old is not None:
            d["links"] = old
    else:
        d["links"] = "anvil"
    got = call("PUT", f"/api/flows/{QF}/agents/{a}", {"def": d, "base": lib[a]["rev"]})
    revs[i] = (got.get("agent", got))["rev"]
    print("Agent", digs[i]["label"], revs[i][:10])
for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังให้กล่องเอง ไม่ทันที
    call("POST", f"/api/live/{QF}/flush", {})
    g = {n["id"]: n for n in room()["doc"]["nodes"]}
    miss = [g[i]["label"] for i, rv in revs.items() if ((g[i].get("executor") or {}).get("agent") or {}).get("rev") != rv]
    if not miss:
        break
    time.sleep(1.5)
print("กล่องที่ยังไม่ได้ Agent รุ่นใหม่:", miss or "ไม่มี")
after = call("GET", f"/api/flows/{QF}/check")
key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
print("ตรวจผัง", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
if miss or any(x.get("level") == "error" for x in fresh):
    sys.exit("หยุด: ไม่ครบหรือมี error ใหม่ · คืนได้ด้วย python ติ๊ก.py --คืน --go")
print("เสร็จ")
