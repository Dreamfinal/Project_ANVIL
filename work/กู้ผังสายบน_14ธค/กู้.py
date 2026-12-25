"""เอากล่องและท่อสายบนที่ถูกลบ 14 ธ.ค. 2569 14:13–14:22 กลับมา (คุณTop: "เผลอลบผังสายบน เฝ้า1 ของบิ๊กไป รวมถึง เฝ้า2 บางส่วน")
เติมเฉพาะชิ้นที่หาย จาก เฝ้าN_ก่อนลบ.json (จุดเก็บของระบบ 14:11 / 14:12) · ไม่ย้อนทั้งผัง งานที่คนอื่นแก้หลังจากนั้นอยู่ครบ
  python กู้.py        ดูอย่างเดียว
  python กู้.py --go   ใส่"""
import json, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"; CID = "claude-rescue"
def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")
for k, f in ((2, "เฝ้า 2 ตั้งประเด็น"), (1, "เฝ้า 1 เฝ้าคู่แข่ง")):   # เฝ้า 2 ก่อน: ช่องรับต้องมีก่อนเกตส่งของเฝ้า 1
    q = urllib.parse.quote(f); old = json.loads((H / f"เฝ้า{k}_ก่อนลบ.json").read_text(encoding="utf-8"))
    sync = lambda ops=(), r=None: call("POST", f"/api/live/{q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})
    r = sync(); now = {n["id"]: n for n in r["doc"]["nodes"]}; ne = {e["id"]: e for e in r["doc"]["edges"]}; o = {n["id"]: n for n in old["nodes"]}
    depth = lambda n: 0 if not n.get("parent") else 1 + depth(o[n["parent"]])
    add = sorted((n for n in old["nodes"] if n["id"] not in now), key=depth); ids = set(now) | {n["id"] for n in add}
    pipes = [e for e in old["edges"] if e["id"] not in ne and e["from"]["node"] in ids and e["to"]["node"] in ids]
    print(f, "· เติมกล่อง/เกต/กรุ๊ป", len(add), "· ท่อ", len(pipes))
    if "--go" not in sys.argv: continue
    s = sync([{"k": "node", "id": n["id"], "new": True, "set": {a: v for a, v in n.items() if a != "id"}} for n in add]
             + [{"k": "edge", "id": e["id"], "v": e} for e in pipes], r)
    call("POST", f"/api/live/{q}/flush", {}); a = sync()["doc"]; an = {n["id"]: n for n in a["nodes"]}; ae = {e["id"]: e for e in a["edges"]}
    print("  ห้องไม่รับ:", [(x.get("id"), x.get("why")) for x in s.get("fix") or []] or "ไม่มี")
    print("  ขาด:", [i for i in o if i not in an] + [e["id"] for e in old["edges"] if e["id"] not in ae] or "ไม่มี",
          "· ไม่ตรงฉบับก่อนลบ:", [(n["label"], [x for x in set(n) | set(an[n["id"]]) if n.get(x) != an[n["id"]].get(x)]) for n in add if an.get(n["id"]) != n] or "ไม่มี",
          "· ของที่มีอยู่แล้วเปลี่ยน:", [i for i in now if an.get(i) != now[i]] + [i for i in ne if ae.get(i) != ne[i]] or "ไม่มี")
    c = call("GET", f"/api/flows/{q}/check"); print("  ตรวจผัง", c["counts"], [i["message"][:140] for i in c["issues"]][:6])
