"""แปะสติ๊กเกอร์ "ผ่าน!" ที่กรุ๊ปรายเว็บ 11–19 มุมเดียวกับและขนาดเดียวกับของกรุ๊ป ryt9 (คุณTop 14 ธ.ค. 2569) · --go = แปะจริง · ย้ายของ ryt9 แล้วรันซ้ำได้"""
import copy, json, sys, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
REC = Path(__file__).resolve().parent / "สร้างแล้ว.json"
Q, CID = urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง"), "claude-site-pass"


def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(r, timeout=120).read() or b"{}")


r0 = call("POST", f"/api/live/{Q}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})
N = {n["id"]: n for n in r0["doc"]["nodes"]}
g = N["g_337ha563d"]
inside = [n for n in N.values() if n["kind"] == "sticker" and g["x"] - 200 <= n["x"] <= g["x"] + g["w"] + 200 and g["y"] - 200 <= n["y"] <= g["y"] + g["h"] and not n["id"].startswith("s_")  # ของคน
          or n["kind"] == "sticker" and n["sticker"]["mark"] == "pass" and not n["id"].startswith("s_pass_")]
for n in inside:
    print("ของ ryt9:", n["id"], n["label"], n["sticker"], "ห่างมุมซ้ายบนของกรุ๊ป", n["x"] - g["x"], n["y"] - g["y"], "กรุ๊ปกว้าง/สูง", g["w"], g["h"])
if len(inside) != 1:
    sys.exit("หาสติ๊กเกอร์ผ่านของ ryt9 ไม่ได้ตัวเดียว")
src, ops, rec = inside[0], [], json.loads(REC.read_text(encoding="utf-8"))
for k, t in sorted(N.items()):
    if k.startswith("g_s") and k.endswith("_337ha563d"):
        s = copy.deepcopy(src)
        s.update(id="s_pass_" + k.split("_")[1], x=t["x"] + src["x"] - g["x"], y=t["y"] + src["y"] - g["y"])
        print(t["label"], (t["x"], t["y"], t["w"], t["h"]), "→", s["x"], s["y"])
        ops.append({"k": "node", "id": s["id"], "set": {a: b for a, b in s.items() if a != "id"}, **({} if s["id"] in N else {"new": True})})
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว")
s = call("POST", f"/api/live/{Q}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
print("ไม่รับ:", s.get("fix") or "ไม่มี", call("POST", f"/api/live/{Q}/flush", {}))
rec["nodes"] += [o["id"] for o in ops if o["id"] not in rec["nodes"]]
REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}
print("ครบ:", all(all(now[o["id"]].get(a) == b for a, b in o["set"].items()) for o in ops), len(ops), "· ของเดิมไม่เปลี่ยน:", all(now.get(k) == v for k, v in N.items() if k not in {o["id"] for o in ops}), call("GET", f"/api/flows/{Q}/check")["counts"])
