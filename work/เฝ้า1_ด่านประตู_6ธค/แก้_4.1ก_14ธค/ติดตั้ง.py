"""เฝ้า 1 · 4.1ก อ่านข่าว ติดป้าย: โปรแกรมจัดรูปแบบคำตอบเอง ไม่ตีกลับเรื่องรูปแบบ (คุณTop 14 ธ.ค. 2569 "ใส่หลังรันจบ")
เปลี่ยนไฟล์กติกา ติดป้าย.rules.py ไฟล์เดียว · คำสั่ง AI แบบฟอร์ม ท่อ และกล่องอื่นไม่แตะ
หยุดเองถ้ามีรอบรัน มีคนเปิดตั้งค่ากล่อง หรือไฟล์ในโรงงานไม่ใช่ฉบับ ก่อนแก้ · สำรองก่อน (สำรอง_ก่อนติดตั้ง.json)
ไม่ใส่ --go = ดูอย่างเดียว · ย้อนกลับ: --back --go · --state = บอกแค่ว่ามีรอบรันไหม"""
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
BOX, CID = "b_v2w1_41", "claude-41k-format"
NEW, OLD = (H / "ติดป้าย.rules.py").read_bytes(), (H / "ติดป้าย.rules.ก่อนแก้.py").read_bytes()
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
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def active():
    out = ["รอบที่ Server เริ่มเอง"] if call("GET", f"/api/flows/{QF}/server-run").get("run") else []
    rs = call("GET", f"/api/flows/{QF}/runs?limit=200")
    for x in (rs if isinstance(rs, list) else rs["runs"]):
        st = call("GET", f"/api/runs/{x['run_id']}")
        st = st.get("run", st)
        if st["state"] not in ("stopped", "finished", "cancelled", "failed"):
            out.append(f"{x['run_id']} {st['state']}")
    return out


on = active()
if "--state" in sys.argv:
    print("กำลังรัน: " + " · ".join(on) if on else "ไม่มีรอบรัน")
    sys.exit(0)
if on and GO:
    sys.exit("ไม่แก้: ยังมีรอบรัน " + " · ".join(on))
r0 = doc()
if BOX in json.dumps(r0["locks"]):
    sys.exit(f"มีคนเปิดตั้งค่ากล่องอยู่ {r0['locks']}")
n = next(x for x in r0["doc"]["nodes"] if x["id"] == BOX)
ex0 = n["executor"]
aid = ex0["agent"]["id"]
users = [x["id"] for x in r0["doc"]["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == aid]
ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
src, dst = (NEW, OLD) if BACK else (OLD, NEW)
d = ag["def"]
checks = {"ไฟล์กติกาในกล่องตรงกับที่คาด": ex0["form"]["rules"]["sha256"] == sha(src),
          "ไฟล์กติกาใน Agent ตรงกับที่คาด": ((d.get("form") or {}).get("rules") or {}).get("sha256") == sha(src),
          "กล่องใช้ Agent ฉบับล่าสุด": ex0["agent"]["rev"] == ag["rev"],
          "Agent นี้ใช้กล่องเดียว": users == [BOX]}
print(json.dumps(checks, ensure_ascii=False, indent=1))
if not all(checks.values()):
    sys.exit(f"ไม่แก้: กล่องไม่ตรงกับที่คาดไว้ · ช่องใน Agent: {list(d)} · ใช้ใน {users}")
if not GO:
    sys.exit(f"ดูอย่างเดียว · จะใส่ {sha(dst)[:10]} ({len(dst)} ไบต์) · รอบรันตอนนี้: {on or 'ไม่มี'} (ใส่ --go เพื่อแก้)")
if not BACK:
    (H / "สำรอง_ก่อนติดตั้ง.json").write_text(json.dumps({BOX: {"executor": ex0, "agent": ag}}, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
call("PUT", f"/api/blobs/{sha(dst)}", raw=dst, ctype="application/octet-stream")
form = {**ex0["form"], "rules": {**ex0["form"]["rules"], "sha256": sha(dst), "size": len(dst)}}
a = call("PUT", f"/api/flows/{QF}/agents/{aid}", {"def": {**d, "form": {**d["form"], "rules": form["rules"]}}, "base": ag["rev"]})
a = a.get("agent", a)
ex = {**ex0, "form": form, "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                           "ops": [{"k": "node", "id": BOX, "set": {"executor": ex}}]})
print("ที่ห้องไม่รับ:", s.get("fix"))
print("flush", call("POST", f"/api/live/{QF}/flush", {}))
after = doc()["doc"]
M = next(x for x in after["nodes"] if x["id"] == BOX)
lib = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
good = M["executor"]["form"]["rules"]["sha256"] == sha(dst) == lib["def"]["form"]["rules"]["sha256"] and M["executor"]["agent"]["rev"] == lib["rev"]
strip = lambda e: {k: v for k, v in e.items() if k not in ("form", "agent")}  # noqa: E731
rest = ([x for x in after["nodes"] if x["id"] != BOX] == [x for x in r0["doc"]["nodes"] if x["id"] != BOX]
        and strip(M["executor"]) == strip(ex0) and M["executor"]["form"]["schema"] == ex0["form"]["schema"])
print("4.1ก", "ใส่แล้ว" if good else "ไม่ตรง!", "· ส่วนอื่นของผังเหมือนเดิม" if rest else "· ส่วนอื่นของผังเปลี่ยน ตรวจดู!")
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
