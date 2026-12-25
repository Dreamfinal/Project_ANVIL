"""ขั้น 3 (คุณTop 6 ธ.ค. 2569 "เริ่ม 123 ตามที่แนะนำ"): ลงกติกาใหม่ในโรงงานแล็บ "แล็บไม้บรรทัด เฝ้า 3"

- นักเจาะ 11 หมวด: กติกาซ่อมเอง + ด่านกลาง (ใหม่/นักเจาะ/) · เพิ่มทางออก "ยืนยันไม่ได้" ต่อเข้า 📥 3.13 จอด · ยืนยันไม่ได้ (ช่องออกปิด)
- แก่นข่าว (4.1–4.3) · กิ่ง (5.1 5.2 5.4) · นักเจาะกิ่ง (5.3): อ่านผู้อ่านจาก _ผู้อ่าน-<รหัส>.json (ใหม่/<ชื่อ>/)
- เปลี่ยนแค่ไฟล์กติกา (rules) ของ Agent ในคลังของแล็บ · คู่มือ แบบฟอร์ม ตัวอย่าง โมเดล เหมือนเดิมทุกอย่าง
- ไม่แตะโรงงานจริง · ตรวจว่าแล็บไม่มีทางส่งไปโรงงานจริง · รันซ้ำได้ (ทางออกและที่จอดที่มีแล้วไม่สร้างซ้ำ)

python สร้างแล็บเฝ้า3.py (ดูอย่างเดียว) · --go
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
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
NEW_RULES = {n: H / "ใหม่" / Path(n).stem.removesuffix(".rules") / n
             for n in ("นักเจาะ.rules.py", "แก่นข่าว.rules.py", "กิ่ง.rules.py", "นักเจาะกิ่ง.rules.py")}
OLD = H / "ของจริง"  # สำเนากติกาที่อยู่ในแล็บก่อนขั้น 3 (ดาวน์โหลดจากแล็บ 6 ธ.ค.)
TRUNK, STORE = "g_v2w3_trunk", "t_v2w3_unconf"
PORT_NAME = "ยืนยันไม่ได้"
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


blobs = {n: p.read_bytes() for n, p in NEW_RULES.items()}
d = call("GET", f"/api/flows/{q(LAB)}")
N = {n["id"]: n for n in d["nodes"]}
boxes = [n for n in d["nodes"] if ((n.get("executor") or {}).get("form") or {}).get("rules", {}).get("name") in NEW_RULES]
for n in boxes:
    r = n["executor"]["form"]["rules"]
    base = sha((OLD / r["name"]).read_bytes())
    state = "ใหม่แล้ว" if r["sha256"] == sha(blobs[r["name"]]) else ("ของเดิม" if r["sha256"] == base else "ไม่รู้จัก")
    print(f"{n['label'][:34]:34} {r['name']:22} {r['sha256'][:8]} → {sha(blobs[r['name']])[:8]} · ตอนนี้: {state}")
    assert state != "ไม่รู้จัก", f"{n['label']}: กติกาในแล็บไม่ใช่ของเดิมที่เก็บไว้ ({r['sha256'][:10]}) ไม่ทับ"
diggers = [n for n in boxes if n["executor"]["form"]["rules"]["name"] == "นักเจาะ.rules.py"]
assert len(diggers) == 11, len(diggers)
print(f"นักเจาะ {len(diggers)} กล่อง · กล่องอื่น {len(boxes) - len(diggers)} กล่อง · ที่จอด {STORE}: {'มีแล้ว' if STORE in N else 'จะสร้าง'}")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")

# ---- Agent ในคลังของแล็บ: เปลี่ยนแค่ form.rules -------------------------------------------------------------------------
for n, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
done: dict = {}
for n in boxes:
    aid = n["executor"]["agent"]["id"]
    rname = n["executor"]["form"]["rules"]["name"]
    if aid not in done:
        cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [aid]})["agents"][0]
        new_def = copy.deepcopy(cur["def"])
        assert new_def["form"]["rules"]["name"] == rname, (n["label"], new_def["form"]["rules"])
        new_def["form"]["rules"] = {"name": rname, "sha256": sha(blobs[rname]), "size": len(blobs[rname])}
        if new_def == cur["def"]:
            done[aid] = (cur, new_def)
        else:
            ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{aid}", {"def": new_def, "base": cur["rev"]})
            done[aid] = (ag.get("agent", ag), new_def)
    ag, new_def = done[aid]
    n["executor"] = {**new_def, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
print("Agent ที่ขึ้นรุ่น:", {a["name"]: a["rev"][:10] for a, _ in done.values()})

# ---- ด่านกลาง: ทางออก ยืนยันไม่ได้ → 📥 3.13 ------------------------------------------------------------------------------
hold = N["t_v2w3_hold3"]
if STORE not in N:
    d["nodes"].append({"id": STORE, "kind": "gate", "parent": TRUNK, "label": "3.13 จอด · ยืนยันไม่ได้",
                       "detail": "ด่านกลาง (ขั้น 3 · 6 ธ.ค.): ข่าวที่นักเจาะค้นแล้วไม่มีข้อเท็จจริงข้อไหนที่คำยกตรงกับหน้าเว็บที่ดึงได้ "
                                 "ไม่ไปแก่นข่าวกับกิ่ง (ไม่เสีย token ต่อ) · มีใบจอดบอกเหตุผลและต้นฉบับที่ดึงมา · ช่องออกปิด ปล่อยต่อเองได้",
                       "x": hold["x"] + 220, "y": hold["y"], "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
                       "gate": {"type": "store", "color": "#3d3b36", "open": False}})
for n in diggers:
    pid = f"p_{n['id'][2:]}_unconf"
    if not any(o["name"] == PORT_NAME for o in n["outputs"]):
        n["outputs"].append({"id": pid, "name": PORT_NAME})
    pid = next(o["id"] for o in n["outputs"] if o["name"] == PORT_NAME)
    eid = f"e_{n['id'][2:]}_unconf"
    d["edges"] = [e for e in d["edges"] if e.get("id") != eid]
    d["edges"].append({"id": eid, "from": {"node": n["id"], "port": pid}, "to": {"node": STORE, "port": "in"}})
    n["detail"] = n["detail"].split(" · ขั้น 3:")[0] + (" · ขั้น 3: โปรแกรมซ่อมเอง (ตัดข้อที่ตรวจไม่ได้แทนการตีกลับ) · ด่านกลาง: "
                                                     "ไม่มีข้อเท็จจริงที่คำยกตรงกับหน้าที่ดึงได้ = ทาง ยืนยันไม่ได้ → 3.13")
call("PUT", f"/api/flows/{q(LAB)}", d)

# ---- ตรวจหลังลง -----------------------------------------------------------------------------------------------------
d = call("GET", f"/api/flows/{q(LAB)}")
sends = [((n.get("gate") or {}).get("factory"), n["label"]) for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"]
assert not [s for s in sends if s[0] in REAL], sends
wrong = [n["label"] for n in d["nodes"] if ((n.get("executor") or {}).get("form") or {}).get("rules", {}).get("name") in NEW_RULES
         and n["executor"]["form"]["rules"]["sha256"] != sha(blobs[n["executor"]["form"]["rules"]["name"]])]
assert not wrong, wrong
sys.path.insert(0, str(H.parents[1] / "server"))
from anvil.compile import compile_flow  # noqa: E402  (แล็บไม่ได้เปิดให้ทีม /check จึง 404 · ตรวจผังในเครื่องแทน)
r = compile_flow(d)
iss = getattr(r, "issues", None) or (r.get("issues") if isinstance(r, dict) else r)
print(f"{LAB}: {len(d['nodes'])} กล่อง/เกต · {len(d['edges'])} ท่อ · ส่งไป: {sends} · กติกาตรงทุกกล่อง")
print("ตรวจผัง", [(i.get("level"), i.get("msg") or i.get("message")) for i in iss if isinstance(i, dict)] if isinstance(iss, list) else iss)
