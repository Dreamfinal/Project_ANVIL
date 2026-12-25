"""จัดตำแหน่งสายล่างของเฝ้า 2 (คุณTop 14 ธ.ค. 2569: "ช่วยจัดระเบียบมันหน่อยสิ รกมาก")
แก้แค่ x y และขนาดกรุ๊ปของสายล่าง (รวมสติกเกอร์สองใบที่ทับท่อ) · ท่อ ชื่อ การตั้งค่า และของทีม ไม่แตะ · วางแบบเดียวกับ v2/ติดตั้ง/จัดระเบียบ.py (ทางหลักแถวบน ที่พักอยู่ล่าง)
  python จัดผัง.py              ดูอย่างเดียว
  python จัดผัง.py --lab        ใส่สำเนาลง Server ทดสอบ 8801 (ตัวก่อน + ตัวหลัง)
  python จัดผัง.py --go         ใส่ของจริง (สำรองตำแหน่งเดิมก่อน)
  python จัดผัง.py --back --go  คืนตำแหน่งเดิม"""
import copy, json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; F = "เฝ้า 2 ตั้งประเด็น"; SAVE = H / "ตำแหน่งเดิม.json"; CID = "claude-tidy"
REAL, LAB = "http://127.0.0.1:8790", "http://127.0.0.1:8801"
X0, STEP, TOP = 240, 370, 180                 # กล่องแรก · ระยะกล่องต่อกล่อง · แถวทางหลัก (ในกรุ๊ป)
LOW, PARK = 450, 640                          # แถวที่รอ/จอด · แถวพักงาน
col = lambda i: X0 + STEP * i
MID = (231 - 165) // 2                        # เกตแคบกว่ากล่อง: วางกึ่งกลางใต้กล่อง
NEW = {
    "t_v2_in_w2": {"x": -1451, "y": 1950},
    "g_v2w2_g": {"x": -1034, "y": 1874, "w": col(5) + 231 + 240, "h": 820},
    "b_v2w2_20a": {"x": col(0), "y": TOP}, "b_v2w2_20b": {"x": col(1), "y": TOP}, "b_v2w2_20c": {"x": col(2), "y": TOP},
    "b_v2w2_21": {"x": col(3), "y": TOP}, "b_v2w2_22": {"x": col(4), "y": TOP}, "b_v2w2_24": {"x": col(5), "y": TOP},
    "t_v2w2_stop": {"x": col(1) + MID, "y": LOW}, "t_v2w2_short": {"x": col(2) + MID, "y": LOW}, "t_v2w2_chiefpark": {"x": col(3) + MID, "y": LOW},
    "t_v2w2_park": {"x": col(5) + MID, "y": PARK},
}
NEW["t_v2_send_w2"] = {"x": -1034 + NEW["g_v2w2_g"]["w"] + 260, "y": 1950}
NEW["s_s2n4r0xya"] = {"x": -1451, "y": 1870}; NEW["s_fm30wparc"] = {"x": -985, "y": 2500}  # สติกเกอร์ "แก้อยู่!" สองใบ: พ้นท่อและพ้นกล่อง

def call(api, m, p, b=None):
    r = urllib.request.Request(api + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")
q = urllib.parse.quote(F)
sync = lambda ops=(), r=None: call(REAL, "POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
KEYS = ("x", "y", "w", "h")
bare = lambda n: {k: v for k, v in n.items() if k not in KEYS}

def main():
    r = sync(); doc = r["doc"]; cur = {n["id"]: n for n in doc["nodes"]}
    if set(NEW) - set(cur): sys.exit(f"ไม่จัด: ไม่พบ {set(NEW) - set(cur)}")
    extra = [n["label"] for n in doc["nodes"] if n.get("parent") == "g_v2w2_g" and n["id"] not in NEW]
    if extra: sys.exit(f"ไม่จัด: มีของในกรุ๊ปที่ยังไม่มีที่วาง {extra}")
    sets = json.loads(SAVE.read_text(encoding="utf-8")) if "--back" in sys.argv else NEW
    if "--lab" in sys.argv:
        for name, pos in (("ก่อน", {}), ("หลัง", NEW)):
            d = {"schema": "anvil-flow/1", "name": name, **{k: copy.deepcopy(doc[k]) for k in ("nodes", "edges")}}
            for n in d["nodes"]:
                n.update(pos.get(n["id"], {}))
                if (n.get("executor") or {}).get("agent"): n["executor"] = {"type": "passthrough"}
            d["nodes"] = [n for n in d["nodes"] if n["id"] in NEW]; keep = {n["id"] for n in d["nodes"]}  # แล็บดูเฉพาะสายล่าง
            d["edges"] = [e for e in d["edges"] if {e["from"]["node"], e["to"]["node"]} <= keep]
            call(LAB, "PUT", "/api/flows/" + urllib.parse.quote(name) , d); print("ใส่แล็บแล้ว:", name)
        return
    for i, s in sets.items(): print(cur[i]["label"], {k: cur[i].get(k) for k in s}, "→", s)
    if "--go" not in sys.argv: sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
    if [k for k in r["locks"] if any(i in json.dumps(k) for i in sets)]: sys.exit("ไม่จัด: มีคนเปิดกล่องของสายล่างอยู่")
    if "--back" not in sys.argv:
        if SAVE.exists(): sys.exit("มีไฟล์สำรองอยู่แล้ว ไม่เขียนทับ")
        SAVE.write_text(json.dumps({i: {k: cur[i][k] for k in s} for i, s in NEW.items()}, ensure_ascii=False, indent=1), encoding="utf-8")
    s = sync([{"k": "node", "id": i, "set": v} for i, v in sets.items()], r)
    call(REAL, "POST", f"/api/live/{q}/flush", {}); a = sync()["doc"]; an = {n["id"]: n for n in a["nodes"]}
    print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
    print("ตำแหน่งตรง:", all(an[i].get(k) == v for i, x in sets.items() for k, v in x.items()),
          "· ท่อเหมือนเดิม:", a["edges"] == doc["edges"], "· การตั้งค่าทุกกล่องเหมือนเดิม:", [bare(n) for n in a["nodes"]] == [bare(n) for n in doc["nodes"]],
          "· ของอื่นไม่ขยับ:", all(an[i] == n for i, n in cur.items() if i not in sets))
    print("ตรวจผัง", call(REAL, "GET", f"/api/flows/{q}/check")["counts"])
main()
