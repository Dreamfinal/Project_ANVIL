"""ขั้น ก (แผนวัดเฝ้า3.md · คุณTop 8 ธ.ค. "ตกลง เริ่มได้" ข้อ 1): ใส่ 📥 "หยุดหลังลำต้น" ในแล็บไม้บรรทัด เฝ้า 3

- ท่อเดิม e_v2w3_040: ทางออกกรุ๊ปลำต้น (p_v2w3_g3_out) → กรุ๊ปแก่นข่าว · เปลี่ยนปลายเป็น 📥 t_w3_stoptrunk (ช่องออกปิด)
  ลำต้นทำจบแล้วผลเจาะไปรอในที่หยุด ไม่ไหลเข้าแก่นข่าว กิ่ง ตรวจ (ประหยัด token ราว 5 เท่า)
- แล็บเท่านั้น · ไม่มีทางส่งไปโรงงานจริง · ตรวจผังด้วย compile_flow ก่อนเขียน
- ก่อนเขียนสำรองผังที่ ../สำรอง/ผังแล็บเฝ้า3_ก่อนที่หยุด.json · --คืน = ใส่ผังนั้นกลับ (ถ้าผังเปลี่ยนไปแล้วหลังสำรอง สคริปต์จะไม่คืนทับ)

python ที่หยุดหลังลำต้น.py (ดูอย่างเดียว) · --go · --คืน --go
"""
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
EDGE, STOP = "e_v2w3_040", "t_w3_stoptrunk"
BAK = H.parent / "สำรอง" / "ผังแล็บเฝ้า3_ก่อนที่หยุด.json"
GO = "--go" in sys.argv
q = urllib.parse.quote


def call(m, p, b=None):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p}")
    data = json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def check(doc: dict) -> None:
    sends = [(n.get("gate") or {}).get("factory") for n in doc["nodes"] if (n.get("gate") or {}).get("type") == "send"]
    assert not [s for s in sends if s in REAL], sends
    sys.path.insert(0, str(H.parents[2] / "server"))
    from anvil.compile import compile_flow  # noqa: E402
    res = compile_flow(doc)
    out = [(i.get("level"), i.get("code"), i.get("message")) for i in res.get("issues") or []]
    print(f"ตรวจผัง: compile_flow ok={res.get('ok')} · ข้อสังเกต {out or 'ไม่มี'}")
    assert res.get("ok"), out


d = call("GET", f"/api/flows/{q(LAB)}")
N = {n["id"]: n for n in d["nodes"]}
if "--คืน" in sys.argv:
    snap = json.loads(BAK.read_text(encoding="utf-8"))
    now = {n["id"] for n in d["nodes"]} - {STOP}
    assert now == {n["id"] for n in snap["nodes"]}, "ผังเปลี่ยนไปจากตอนสำรอง (นอกจากที่หยุด) · ไม่คืนทับ ตรวจเองก่อน"
    check(snap)
    call("PUT", f"/api/flows/{q(LAB)}", snap)
    print("คืนผังแล้ว (เอาที่หยุดหลังลำต้นออก)")
    sys.exit(0)
if STOP in N:
    sys.exit("มีที่หยุดหลังลำต้นอยู่แล้ว")
e = next(x for x in d["edges"] if x["id"] == EDGE)
assert e["from"] == {"node": "g_v2w3_trunk", "port": "p_v2w3_g3_out"} and e["to"]["node"] == "g_v2w3_core", e
new = json.loads(json.dumps(d))
trunk, core = N["g_v2w3_trunk"], N["g_v2w3_core"]
new["nodes"].append({"id": STOP, "kind": "gate", "label": "หยุดหลังลำต้น (แล็บวัดลำต้น)",
                     "detail": "ขั้น ก ของแผนวัดเฝ้า3.md: ผลเจาะจากลำต้นรอตรงนี้ ไม่ไหลเข้าแก่นข่าว · ช่องออกปิด · ถอดด้วย ที่หยุดหลังลำต้น.py --คืน --go",
                     "x": (trunk["x"] + trunk.get("w", 0) + core["x"]) // 2 - 90, "y": core["y"] - 260,
                     "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
                     "gate": {"type": "store", "color": "#3d3b36", "open": False}})
for x in new["edges"]:
    if x["id"] == EDGE:
        x["to"] = {"node": STOP, "port": "in"}
print(f"เปลี่ยนท่อ {EDGE}: ทางออกลำต้น → {STOP} (เดิม → แก่นข่าว) · กรุ๊ปแก่นข่าวไม่มีท่อเข้าระหว่างวัด")
check(new)
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")
BAK.parent.mkdir(exist_ok=True)
BAK.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
call("PUT", f"/api/flows/{q(LAB)}", new)
d2 = call("GET", f"/api/flows/{q(LAB)}")
assert any(x["id"] == EDGE and x["to"]["node"] == STOP for x in d2["edges"]), "ผังหลังเขียนไม่ตรง"
print("ใส่ที่หยุดแล้ว · สำรอง", BAK.name)
