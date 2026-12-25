"""เฝ้า 1 · ต่อปลายท่อของกรุ๊ปรายเว็บ 11–19 ให้เหมือน ryt9 (คุณTop 14 ธ.ค. 2569 "นายลืมต่อ output แบบเดียวกับ ryt9 อะ")
ทุกที่ที่กรุ๊ป ryt9 ส่งออกไป กรุ๊ปรายเว็บส่งไปด้วย (ตอนนี้: 4 · คัดข่าว v2 และ Google Trends) · เอากล่อง "รอต่อท่อ" ที่ว่างออก
python ต่อท่อ.py = ดูอย่างเดียว · --go = ทำจริง · --คืน = กลับไปใช้กล่อง "รอต่อท่อ"
หยุดเองถ้ามีรอบรัน หรือมีใบข่าวอยู่ในกล่อง "รอต่อท่อ" (ต้องย้ายก่อน ไม่งั้นมองไม่เห็น)"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, QF, CID = "http://127.0.0.1:8790", urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง"), "claude-site-pipes"
REC, OLD = H / "สร้างแล้ว.json", H / "สำรอง_ก่อนต่อท่อ.json"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
RYT9, OUT = "g_337ha563d", "tp_5sp6te398"


def call(m, p, b=None):
    data = None if b is None else json.dumps(b, ensure_ascii=False).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/json"}), timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def issues(d):
    return {(i["level"], i["code"], i["message"]) for i in call("POST", "/api/compile", d).get("issues", [])}


body = lambda x: {k: v for k, v in x.items() if k != "id"}  # noqa: E731
rec = json.loads(REC.read_text(encoding="utf-8"))
if call("GET", f"/api/flows/{QF}/server-run").get("run"):
    sys.exit("มีรอบที่ Server เริ่มเองกำลังรัน")
rs = call("GET", f"/api/flows/{QF}/runs?limit=30")
for x in rs if isinstance(rs, list) else rs["runs"]:
    if call("GET", f"/api/runs/{x['run_id']}")["state"] not in ("stopped", "finished", "cancelled", "failed"):
        sys.exit(f"รอบ {x['run_id']} ยังทำงานอยู่ · รอให้จบก่อน")
r0 = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
flow = call("GET", f"/api/flows/{QF}")
N, E = {n["id"]: n for n in r0["doc"]["nodes"]}, {e["id"]: e for e in r0["doc"]["edges"]}
nums = sorted(int(k.split("_")[1][1:]) for k in rec["nodes"] if k.startswith("g_s") and k.endswith(RYT9[2:]))
goes = [e["to"] for e in E.values() if e["from"] == {"node": RYT9, "port": OUT}]
new = [{"id": f"e_s{n}_out{i}", "from": {"node": f"g_s{n}_{RYT9[2:]}", "port": f"tp_s{n}_{OUT[3:]}"}, "to": to} for n in nums for i, to in enumerate(goes, 1)]
if BACK:
    old = json.loads(OLD.read_text(encoding="utf-8"))
    add_n, add_e, del_n, del_e = old["nodes"], old["edges"], [], [e["id"] for e in new if e["id"] in E]
else:
    add_n, add_e = [], [e for e in new if e["id"] not in E]
    del_n, del_e = [k for n in nums if (k := f"t_s{n}_ready") in N], [k for n in nums if (k := f"e_s{n}_ready") in E]
    full = {k: v for k, v in call("GET", f"/api/flows/{QF}/stock")["boxes"].items() if k in del_n and (v.get("here") or v.get("held"))}
    if full:
        sys.exit(f"มีใบข่าวอยู่ในกล่องรอต่อท่อ ไม่ลบ: {full}")
after = {**flow, "nodes": [n for k, n in N.items() if k not in del_n] + add_n, "edges": [e for k, e in E.items() if k not in del_e] + add_e}
fresh = issues(after) - issues({**flow, "nodes": list(N.values()), "edges": list(E.values())})
print("กรุ๊ป:", nums, "\nryt9 ส่งไป:", [(N[t["node"]]["label"], t["port"]) for t in goes])
print(f"ต่อท่อเพิ่ม {len(add_e)} · ตัดท่อ {len(del_e)} · เอากล่องออก {len(del_n)} · ใส่กล่องคืน {len(add_n)}\nข้อใหม่ในผังที่ลอง:", sorted(fresh) or "ไม่มี")
if not GO and not BACK:
    sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อต่อจริง")
if [i for i in fresh if i[0] != "info"]:
    sys.exit("ไม่ทำ: ผังใหม่มี error หรือ warning")
if not BACK:
    OLD.write_text(json.dumps({"nodes": [N[k] for k in del_n], "edges": [E[k] for k in del_e]}, ensure_ascii=False, indent=1), encoding="utf-8")
ops = [{"k": "edge", "id": k, "v": None} for k in del_e] + [{"k": "node", "id": k, "del": True} for k in del_n]
ops += [{"k": "node", "id": n["id"], "set": body(n), "new": True} for n in add_n] + [{"k": "edge", "id": e["id"], "v": body(e)} for e in add_e]
s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· flush", call("POST", f"/api/live/{QF}/flush", {}))
rec["nodes"] = [k for k in rec["nodes"] if k not in del_n] + [n["id"] for n in add_n]  # ให้ สร้างกรุ๊ป.py --คืน ลบครบ
rec["edges"] = [k for k in rec["edges"] if k not in del_e] + [e["id"] for e in add_e]
REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
now = call("GET", f"/api/flows/{QF}")
NN, NE = {n["id"]: n for n in now["nodes"]}, {e["id"]: e for e in now["edges"]}
print("ตรงที่ตั้งใจ:", NN == {n["id"]: n for n in after["nodes"]} and NE == {e["id"]: e for e in after["edges"]}, "· ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
