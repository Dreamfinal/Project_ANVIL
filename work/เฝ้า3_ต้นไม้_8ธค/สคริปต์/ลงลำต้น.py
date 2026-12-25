"""ลงไฟล์ของลำต้นย่อยทั้งชุดในแล็บเฝ้า 3 จากโฟลเดอร์ที่บอก (แผนแก้ลำต้น 2 เป็นต้นไป · แทน ลงบัญชีเว็บ.py ที่ลงแค่กติกาและคู่มือนักค้น)
13 กล่องของลำต้น: กติกา ลำต้นย่อย.rules.py ทุกกล่อง · นักค้น 11 กล่อง: คู่มือหมวด + นักค้น.schema.json
· 3.20: คนยกคำ.AGENTS.md + คนยกคำ.schema.json · 3.21: คนเขียนลำต้น.AGENTS.md + คนเขียนลำต้น.schema.json
· 3.22 (แผนแก้ลำต้น 4 · ถ้ามีในแล็บ): ด่านยืนยันเหตุการณ์.AGENTS.md + ด่านยืนยันเหตุการณ์.schema.json
ไม่แตะผัง ท่อ กล่องอื่น หรือโรงงานจริง · กติกาในแล็บต้องเป็นรุ่นที่รู้จัก (ในโฟลเดอร์สำรอง) ไม่อย่างนั้นไม่ทับ

python ลงลำต้น.py                     ดูอย่างเดียว (ลงจาก เฝ้า3_ลำต้น_6ธค/ใหม่/ลำต้นย่อย/)
python ลงลำต้น.py --go                ลงจริง
python ลงลำต้น.py --จาก=<โฟลเดอร์> --go  ลงจากโฟลเดอร์อื่น เช่น ../สำรอง/ลำต้นย่อย_ก่อนแก้2 (ย้อนกลับ)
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
NEW = H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย"
arg = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--จาก=")), None)
SRC = (H / arg).resolve() if arg else NEW
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"}
RULES = "ลำต้นย่อย.rules.py"
QB, WB, GB = "b_v2w3_quote", "b_v2w3_write", "b_v2w3_event"
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
assert LAB not in REAL


def call(m, p, b=None, raw=None, ctype="application/json"):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p}")
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


blobs = {n: (SRC / n).read_bytes() for n in (RULES, "นักค้น.schema.json", "คนยกคำ.schema.json", "คนเขียนลำต้น.schema.json",
                                             "ด่านยืนยันเหตุการณ์.schema.json") if (SRC / n).exists()}
ref = lambda n: {"name": n, "sha256": sha(blobs[n]), "size": len(blobs[n])}  # noqa: E731
manuals = {p.stem: p.read_text(encoding="utf-8") for p in (SRC / "คู่มือนักค้น").glob("*.md")}
MD = {QB: (SRC / "คนยกคำ.AGENTS.md").read_text(encoding="utf-8"), WB: (SRC / "คนเขียนลำต้น.AGENTS.md").read_text(encoding="utf-8")}
SCH = {QB: "คนยกคำ.schema.json", WB: "คนเขียนลำต้น.schema.json"}
if (SRC / "ด่านยืนยันเหตุการณ์.AGENTS.md").exists():
    MD[GB], SCH[GB] = (SRC / "ด่านยืนยันเหตุการณ์.AGENTS.md").read_text(encoding="utf-8"), "ด่านยืนยันเหตุการณ์.schema.json"
assert len(manuals) == 11
known = {sha((p / RULES).read_bytes()) for p in [NEW, *(H.parent / "สำรอง").iterdir()] if (p / RULES).exists()}


def want(n: dict) -> dict:
    """executor ที่ควรเป็น (ไม่รวม agent)"""
    ex = copy.deepcopy(n["executor"])
    ex.pop("agent", None)
    ex["form"]["rules"] = ref(RULES)
    if n["id"].startswith("b_v2w3_dig_"):
        ex["agents_md"] = manuals[n["id"].split("dig_", 1)[1]]
        ex["form"]["schema"] = ref("นักค้น.schema.json")
    else:
        ex["agents_md"] = MD[n["id"]]
        ex["form"]["schema"] = ref(SCH[n["id"]])
    return ex


d = call("GET", f"/api/flows/{q(LAB)}")
boxes = [n for n in d["nodes"] if n["id"].startswith("b_v2w3_dig_") or n["id"] in (QB, WB, GB)]
assert len(boxes) in (13, 14), len(boxes)
assert all(n["id"] in MD or n["id"].startswith("b_v2w3_dig_") for n in boxes), "แล็บมีกล่องด่าน แต่โฟลเดอร์ที่ลงไม่มีคู่มือด่าน"
todo = []
for n in boxes:
    have = {k: v for k, v in n["executor"].items() if k != "agent"}
    if have == want(n):
        print(f"  {n['label']:30} ตรงแล้ว")
        continue
    assert n["executor"]["form"]["rules"]["sha256"] in known, f"{n['label']}: กติกาในแล็บไม่ใช่รุ่นที่รู้จัก ไม่ทับ"
    diff = [k for k in ("agents_md", "form") if have.get(k) != want(n).get(k)]
    todo.append(n)
    print(f"  {n['label']:30} เปลี่ยน {', '.join(diff)} · กติกา {n['executor']['form']['rules']['sha256'][:10]} → {sha(blobs[RULES])[:10]}")
print(f"\nจาก {SRC}")
if not todo:
    sys.exit("ไม่มีอะไรต้องลง")
if not GO:
    sys.exit(f"ดูอย่างเดียว ไม่ได้เขียนอะไร ({len(todo)} กล่องจะเปลี่ยน · ใส่ --go เพื่อลงจริง)")
for n_, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
by_agent = {}
for n in todo:
    by_agent.setdefault(n["executor"]["agent"]["id"], []).append(n)
lib = {a["id"]: a for a in call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": sorted(by_agent)})["agents"]}
newex = {}
for aid, ns in by_agent.items():
    wants = [json.dumps(want(n), sort_keys=True) for n in ns]
    assert len(set(wants)) == 1, f"Agent {aid} ใช้ร่วมหลายกล่องที่ต้องการต่างกัน"
    nd = {**lib[aid]["def"], **json.loads(wants[0])}
    got = call("PUT", f"/api/flows/{q(LAB)}/agents/{aid}", {"def": nd, "base": lib[aid]["rev"]})
    ag = got.get("agent", got)
    newex[aid] = {**nd, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
    print("Agent ขึ้นรุ่น:", ag["name"], ag["rev"][:10])
d = call("GET", f"/api/flows/{q(LAB)}")  # อ่านใหม่ก่อนเขียน
for n in d["nodes"]:
    if (n["id"].startswith("b_v2w3_dig_") or n["id"] in (QB, WB, GB)) and n["executor"]["agent"]["id"] in newex:
        n["executor"] = newex[n["executor"]["agent"]["id"]]
call("PUT", f"/api/flows/{q(LAB)}", d)
d = call("GET", f"/api/flows/{q(LAB)}")
wrong = [n["label"] for n in d["nodes"] if (n["id"].startswith("b_v2w3_dig_") or n["id"] in (QB, WB, GB))
         and {k: v for k, v in n["executor"].items() if k != "agent"} != want(n)]
assert not wrong, wrong
print(f"ลงแล้ว {len(boxes)} กล่อง · กติกา {sha(blobs[RULES])[:10]} · จาก {SRC.name}")
