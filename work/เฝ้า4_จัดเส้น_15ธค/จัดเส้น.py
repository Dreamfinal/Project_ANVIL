"""จัดเส้นท่อของเฝ้า 4 (คุณTop 15 ธ.ค. 2569: "เส้นมันเพี้ยนๆ อ้อมๆโลก แถมทับกันก็เยอะ") + ล้างเส้นลากเองที่ค้างของเฝ้า 3
แก้แค่ x y ขนาดกรุ๊ป และลบ "เส้นที่ลากจัดเอง" (lane) ของบางท่อ ให้จอวางเส้นเอง · ท่อยังต่อที่เดิม การตั้งค่ากล่องไม่แตะ

ทำไมอ้อม: ท่อที่ลากจัดเองจำระยะนับจากจุดเริ่มของท่อ พอกรุ๊ปถูกขยับ เส้นจึงพาไปไกล (Nu V2 → นักเกลา ChatGPT ขึ้นไป 2,460 จุด ผ่านกรุ๊ปพี่อรรถ)
ทำไมทับ: ใน "ทีมนักเขียน 11 คน" ช่องพักงานอยู่บน ท่อพักงานของ 11 คนจึงวิ่งสวนท่อร่าง (ตัดกัน 115 จุด) · ย้ายไปล่าง เหลือ 6
แผนตำแหน่งคิดจากขนาดจริงบนจอ (GET /api/flows/<ชื่อ>/routes) แล้ววางเส้นด้วยโค้ดเดียวกับจอ (editor/src/routeCore.ts) เทียบก่อน/หลัง

  python จัดเส้น.py 4             ดูอย่างเดียว          python จัดเส้น.py 4 --go          ใส่ของจริง (สำรองก่อน)
  python จัดเส้น.py 3 --go        ล้างเส้นลากเอง 2 ท่อของสาย v2 เฝ้า 3 (⑂ มีกิ่งค้นเอกสารไหม)
  python จัดเส้น.py 4 --back --go คืนของเดิม"""
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"; CID = "claude-tidy"
K = sys.argv[1]
F = {"4": "เฝ้า 4 เขียน", "3": "เฝ้า 3 เจาะข้อมูล"}[K]
if K == "4":
    plan = json.loads((H / "แผน_เฝ้า4.json").read_text(encoding="utf-8")); POS, CLEAR = plan["pos"], plan["clear"]
else:
    POS, CLEAR = {}, ["e_v2w3_055", "e_v2w3_057"]
SAVE = H / f"ของเดิม_เฝ้า{K}.json"

def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
q = urllib.parse.quote(F)
sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
KEYS = ("x", "y", "w", "h")
bare = lambda n: {k: v for k, v in n.items() if k not in KEYS}
wire = lambda e: (e["from"], e["to"], e.get("maxHops"))

def main():
    back = "--back" in sys.argv
    r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}; ce = {e["id"]: e for e in doc["edges"]}
    print("คนในห้อง:", [p["name"] for p in r.get("people", []) if p["cid"] != CID] or "ไม่มี", "· ล็อก:", r.get("locks") or "ไม่มี")
    if back:
        old = json.loads(SAVE.read_text(encoding="utf-8")); pos, edges = old["pos"], old["edges"]
    else:
        miss = (set(POS) - set(cur)) | (set(CLEAR) - set(ce))
        if miss: sys.exit(f"ไม่จัด: ไม่พบ {miss}")
        pos, edges = POS, {i: {k: v for k, v in ce[i].items() if k != "lane"} for i in CLEAR if "lane" in ce[i]}
        for i, s in pos.items(): print(cur[i].get("label"), {k: cur[i].get(k) for k in s}, "→", s)
        for i in edges: print("ล้างเส้นลากเอง:", cur[ce[i]["from"]["node"]].get("label"), "→", cur[ce[i]["to"]["node"]].get("label"), ce[i]["lane"])
    if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
    if r.get("locks"): sys.exit("ไม่จัด: มีคนล็อกกล่องอยู่")
    if not back:
        if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
        SAVE.write_text(json.dumps({"pos": {i: {k: cur[i][k] for k in s if k in cur[i]} for i, s in pos.items()},
                                    "edges": {i: ce[i] for i in edges}}, ensure_ascii=False, indent=1), encoding="utf-8")
    ops = [{"k": "node", "id": i, "set": v} for i, v in pos.items()] + [{"k": "edge", "id": i, "v": v} for i, v in edges.items()]
    s = sync(ops, r)
    call("POST", f"/api/live/{q}/flush", {}); a = sync()["doc"]; an = {n["id"]: n for n in a["nodes"]}; ae = {e["id"]: e for e in a["edges"]}
    print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("ตำแหน่งตรง:", all(an[i].get(k) == v for i, x in pos.items() for k, v in x.items()),
          "· เส้นที่ล้าง/คืนตรง:", all(ae[i] == {**v, "id": i} for i, v in edges.items()),
          "· ท่อยังต่อที่เดิมครบ:", set(ae) == set(ce) and all(wire(ae[i]) == wire(ce[i]) for i in ce),
          "· ท่ออื่นไม่เปลี่ยน:", all(ae[i] == ce[i] for i in ce if i not in edges),
          "· การตั้งค่าทุกกล่องเหมือนเดิม:", [bare(n) for n in a["nodes"]] == [bare(n) for n in doc["nodes"]],
          "· ของอื่นไม่ขยับ:", all(an[i] == n for i, n in cur.items() if i not in pos))
    print("ตรวจผัง", call("GET", f"/api/flows/{q}/check")["counts"])

main()
