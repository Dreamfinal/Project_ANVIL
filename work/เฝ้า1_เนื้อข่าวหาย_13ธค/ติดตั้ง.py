"""เฝ้า 1 · 1.4 ทำใบข่าว ryt9: เก็บเนื้อข่าวครบ ทั้งตาราง รายการข้อ และหัวข้อย่อย (คุณTop 13 ธ.ค. 2569 "แก้ไขเรื่องนี้หน่อย")
ใส่ ใหม่/ทำใบข่าว.py แทน เดิม/ · แก้กล่องเดียว ไม่แตะกล่องอื่น ไม่แตะใบข่าวที่ทำไปแล้ว
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่อง 1.4 หรือสคริปต์ในโรงงานไม่ใช่ฉบับใน เดิม/ · สำรองก่อน (สำรอง_ก่อนติดตั้ง.json)
ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: --back --go (ใส่ เดิม/ คืน)"""
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF = urllib.parse.quote(F)
H = Path(__file__).resolve().parent
GO, BACK = "--go" in sys.argv, "--back" in sys.argv
B14 = "b_xu84tk63d"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": "claude-ryt9body", "ops": [], "selected": [], "want": []})


if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=200")
for x in (rs if isinstance(rs, list) else rs["runs"]):
    st = call("GET", f"/api/runs/{x['run_id']}")
    st = st.get("run", st)
    if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยัง {st['state']} · รอให้จบก่อน")
r0 = doc()
if B14 in json.dumps(r0["locks"]):
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
n14 = next(n for n in r0["doc"]["nodes"] if n["id"] == B14)
aid = n14["executor"]["agent"]["id"]
ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
FROM, TO = ("ใหม่", "เดิม") if BACK else ("เดิม", "ใหม่")
src, dst = (H / FROM / "ทำใบข่าว.py").read_bytes(), (H / TO / "ทำใบข่าว.py").read_bytes()
checks = {f"1.4 สคริปต์เหมือน {FROM}/": ag["def"]["scripts"][0]["sha256"] == sha(src) == n14["executor"]["scripts"][0]["sha256"],
          "1.4 มีสคริปต์ไฟล์เดียว": len(ag["def"]["scripts"]) == 1,
          "1.4 ใช้ Agent ฉบับล่าสุด": n14["executor"]["agent"]["rev"] == ag["rev"]}
print(checks)
if not all(checks.values()):
    sys.exit("ไม่แก้: กล่องถูกแก้ไปจากที่คาดไว้")
if not GO:
    sys.exit(f"ดูอย่างเดียว · จะใส่ {TO}/ทำใบข่าว.py ({sha(dst)[:10]}) (ใส่ --go เพื่อแก้)")
if not BACK:
    (H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({"1.4": {"executor": n14["executor"], "agent": ag}}, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
call("PUT", f"/api/blobs/{sha(dst)}", raw=dst, ctype="application/octet-stream")
ref = {**ag["def"]["scripts"][0], "sha256": sha(dst), "size": len(dst)}
a = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": {**ag["def"], "scripts": [ref]}, "base": ag["rev"]})
a = a.get("agent", a)
ex = {**n14["executor"], "scripts": [ref], "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-ryt9body", "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                           "ops": [{"k": "node", "id": B14, "set": {"executor": ex}}]})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
M = next(n for n in doc()["doc"]["nodes"] if n["id"] == B14)
lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
print("1.4", "ใส่แล้ว" if M["executor"]["scripts"][0]["sha256"] == sha(dst) == lib["def"]["scripts"][0]["sha256"]
      and M["executor"]["agent"]["rev"] == lib["rev"] else "ไม่ตรง!")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
