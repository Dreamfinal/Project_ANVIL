"""เฝ้า 1 เฝ้าคู่แข่ง Dev · ลบ Note ที่ไม่มีกล่องหรือเกตผูก และ Agent ที่ไม่ได้อยู่ในกล่องไหน (คุณTop 19 ธ.ค. 2569)
สำเนาข้อความ Note และค่าของ Agent อยู่ใน ของที่ลบ.json · ไม่ใส่ --go = ดูอย่างเดียว"""
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
SAVE = Path(__file__).resolve().parent / "ของที่ลบ.json"; q = urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง Dev", safe="")
def call(m, p, b=None):
    r = urllib.request.Request(f"http://127.0.0.1:8790{p}", method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=60).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:800]}")
r = call("POST", f"/api/live/{q}/sync", {"cid": "claude-clean", "ops": [], "selected": [], "want": []}); room = json.dumps(r["doc"])
call("POST", f"/api/live/{q}/flush", {}); flow = call("GET", f"/api/flows/{q}"); both = room + json.dumps(flow)
who = [p.get("name") for p in r.get("people") or [] if not str(p.get("cid")).startswith("claude")]
notes = call("GET", f"/api/flows/{q}/notes")["notes"]; A = call("GET", f"/api/flows/{q}/agents"); A = A.get("agents", A)
N0 = [n for n in notes if n["id"] not in both]; A0 = [a for a in A if a["id"] not in both]
print("Note", len(notes), "ไม่ใช้", len(N0), "· Agent", len(A), "ไม่ใช้", len(A0), "· คนในห้อง", who or "ไม่มี", "· รอบที่วิ่ง", len(call("GET", f"/api/flows/{q}/going")["runs"]))
if len(N0) != 13 or len(A0) != 23: sys.exit("หยุด: จำนวนไม่ตรงกับที่ตรวจไว้ (13 / 23)")
if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว")
if who: sys.exit("ไม่ทำ: มีคนเปิดหน้านี้อยู่")
full = call("POST", f"/api/flows/{q}/agents/full", {"ids": [a["id"] for a in A0]})["agents"]
if len(full) != 23 or any("text" not in n for n in N0) or SAVE.exists(): sys.exit("หยุด: เก็บสำเนาไม่ครบ หรือมีไฟล์สำเนาแล้ว")
SAVE.write_text(json.dumps({"notes": N0, "agents": full}, ensure_ascii=False, indent=1), encoding="utf-8")
for n in N0: call("DELETE", f"/api/flows/{q}/notes/{n['id']}")
print("ลบ Agent", {k: (v if len(str(v)) < 80 else "…") for k, v in call("POST", f"/api/flows/{q}/agents/delete", {"ids": [a["id"] for a in A0]}).items()})
gid = "ag_c8e4bdac483658c8"; g = call("POST", f"/api/flows/{q}/agents/full", {"ids": [gid]})["agents"][0]
call("PUT", f"/api/flows/{q}/agents/{gid}", {"name": "ดึงเทรนด์ Google", "base": g["rev"]})  # ตัวต้นฉบับไม่อยู่แล้ว ไม่ต้องมีคำขยาย
after = call("GET", f"/api/flows/{q}"); B = call("GET", f"/api/flows/{q}/agents"); B = B.get("agents", B); left = call("GET", f"/api/flows/{q}/notes")["notes"]
strip = lambda f: [{**n, "executor": {k: v for k, v in (n.get("executor") or {}).items() if k != "agent"}} for n in f["nodes"]]
print("Note ที่เหลือ", [n["name"] for n in left], "\nAgent ที่เหลือ", [a["name"] for a in B])
print("Note ที่ใช้ไม่เปลี่ยน:", {n["id"]: n["text"] for n in left} == {n["id"]: n["text"] for n in notes if n not in N0}, "· ผังเหมือนเดิม:", strip(after) == strip(flow) and after["edges"] == flow["edges"])
print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])
