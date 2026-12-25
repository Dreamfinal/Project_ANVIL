"""4.1ข News Value รุ่น 2.9 ขึ้นเฝ้า 1 ของจริง (12 ธ.ค. 2569 · คุณTop "อัปเดตได้เลย")

แก้แค่กล่อง b_v2w1_41b: Agent ในคลังของโรงงาน (คู่มือ + แบบฟอร์ม + กติกา จาก ../ใหม่/4.1ข News Value/) และสำเนา executor บนกล่อง
ไม่แตะกล่องอื่น ท่อ Note หรือของที่คาอยู่ · ก่อนเขียน: เช็กไม่มีรอบรันของเฝ้า 1 ทำงานอยู่ · สำรองผัง + Agent เดิมลง สำรอง/
ใช้:  python ขึ้นของจริง.py            ดูอย่างเดียว
      python ขึ้นของจริง.py --go       เขียนจริง
      python ขึ้นของจริง.py ย้อนกลับ <ไฟล์สำรอง> --go   คืน Agent กับกล่องเป็นแบบในไฟล์สำรอง
"""
import copy
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

API = "http://127.0.0.1:8790"
FACTORY = "เฝ้า 1 เฝ้าคู่แข่ง"
BOX = "b_v2w1_41b"
NAME = "4.1ข News Value รุ่น 2.9 · ชี้ท่อน 12ธค"
DETAIL = ("รุ่น 2.9 (12 ธ.ค.): AI ชี้เลขท่อน โปรแกรมคัดข้อความเอง · วงเงินเฉพาะ 2 ชนิด · ทองรายวันรายงานตามจริง "
          "· รุ่น 2.8 สำรองใน work/เฝ้า1_ด่านประตู_6ธค/ใหม่/รุ่น2.8_ก่อนชี้ท่อน/")
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "ใหม่" / "4.1ข News Value"
SCHEMA, RULES = "ด่านประตู.schema.json", "ด่านประตู.rules.py"
BACK = HERE / "สำรอง"
q = lambda s: urllib.parse.quote(s, safe="")  # noqa: E731
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
GO = "--go" in sys.argv


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด: {m} {p} → {e.code} {e.read().decode('utf-8', 'replace')[:400]}")
    return json.loads(body) if body else {}


def flow():
    d = call("GET", f"/api/flows/{q(FACTORY)}")
    return d.get("flow", d)


def busy() -> list[str]:
    """รอบรันของเฝ้า 1 ที่ยังทำงาน (ไม่นับรอบที่จบ หยุด หรือยกเลิกแล้ว)"""
    runs = call("GET", f"/api/flows/{q(FACTORY)}/runs")
    runs = runs if isinstance(runs, list) else runs.get("runs", [])
    live = []
    for r in runs[:30]:
        if r.get("cancelled"):
            continue
        st = call("GET", f"/api/runs/{r['run_id']}").get("state")
        if st not in ("finished", "stopped", "cancelled", "failed"):
            live.append(f"{r['run_id']} ({st})")
    return live


def node(d):
    [n] = [n for n in d["nodes"] if n["id"] == BOX]
    return n


def check(d):
    chk = call("POST", "/api/compile", d)
    errs = [i.get("message", "")[:160] for i in chk.get("issues", []) if i.get("level") == "error"]
    return chk.get("ok"), errs


live = busy()
if live:
    sys.exit(f"หยุด: เฝ้า 1 มีรอบรันทำงานอยู่ {live} · รอให้จบก่อน")
d = flow()
n = node(d)
aid = n["executor"]["agent"]["id"]
cur = call("POST", f"/api/flows/{q(FACTORY)}/agents/full", {"ids": [aid]})["agents"][0]

if len(sys.argv) > 1 and sys.argv[1] == "ย้อนกลับ":
    back = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    print(f"จะคืน Agent {aid} กับกล่อง {BOX} เป็นแบบที่สำรองเมื่อ {back['at']} ({back['agent']['name']})")
    if not GO:
        sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อคืนจริง")
    ag = call("PUT", f"/api/flows/{q(FACTORY)}/agents/{aid}", {"name": back["agent"]["name"], "def": back["agent"]["def"], "base": cur["rev"]})
    ag = ag.get("agent", ag)
    d = flow()
    node(d).update({"detail": back["node"].get("detail", ""),
                    "executor": {**copy.deepcopy(back["agent"]["def"]), "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}})
    call("PUT", f"/api/flows/{q(FACTORY)}", d)
    print("คืนแล้ว · ตรวจผัง", check(flow()))
    sys.exit(0)

blobs = {f: (SRC / f).read_bytes() for f in (SCHEMA, RULES)}
md = (SRC / "AGENTS.md").read_text(encoding="utf-8")
old_def = cur["def"]
new_def = {**copy.deepcopy(old_def), "agents_md": md,
           "form": {**old_def.get("form", {}), **{k: {"name": f, "sha256": sha(b), "size": len(b)} for k, f, b in
                                                    (("schema", SCHEMA, blobs[SCHEMA]), ("rules", RULES, blobs[RULES]))}}}
changed = sorted(k for k in set(old_def) | set(new_def) if old_def.get(k) != new_def.get(k))
print(f"กล่อง {BOX} {n.get('label')} · Agent {aid} \"{cur['name']}\" rev {cur['rev'][:10]}")
print(f"  เดิม: rules {old_def['form']['rules']['sha256'][:10]} · schema {old_def['form']['schema']['sha256'][:10]} · คู่มือ {sha(old_def['agents_md'].encode())[:10]}")
print(f"  ใหม่: rules {sha(blobs[RULES])[:10]} · schema {sha(blobs[SCHEMA])[:10]} · คู่มือ {sha(md.encode())[:10]} · ช่องที่เปลี่ยน {changed}")
if not GO:
    sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อเขียนจริง")

BACK.mkdir(exist_ok=True)
stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
backup = BACK / f"ก่อนรุ่น2.9_{stamp}.json"
backup.write_text(json.dumps({"factory": FACTORY, "at": stamp, "node": n, "agent": cur, "flow": d}, ensure_ascii=False), encoding="utf-8")
print("สำรองที่", backup)
for b in blobs.values():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
ag = call("PUT", f"/api/flows/{q(FACTORY)}/agents/{aid}", {"name": NAME, "def": new_def, "base": cur["rev"]})
ag = ag.get("agent", ag)
d = flow()
node(d).update({"detail": DETAIL, "executor": {**copy.deepcopy(new_def), "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}})
call("PUT", f"/api/flows/{q(FACTORY)}", d)
after = flow()
na = node(after)
ok, errs = check(after)
same_rest = json.dumps([x for x in after["nodes"] if x["id"] != BOX], sort_keys=True, ensure_ascii=False) == \
    json.dumps([x for x in d["nodes"] if x["id"] != BOX], sort_keys=True, ensure_ascii=False) and after["edges"] == d["edges"]
print(f"เสร็จ · Agent \"{ag['name']}\" rev {ag['rev'][:10]} · กล่อง rules {na['executor']['form']['rules']['sha256'][:10]}"
      f" · ตรวจผัง ok={ok} {errs} · กล่องอื่นและท่อไม่เปลี่ยน={same_rest}")
print(f"ย้อนกลับ: python ขึ้นของจริง.py ย้อนกลับ \"{backup}\" --go")
