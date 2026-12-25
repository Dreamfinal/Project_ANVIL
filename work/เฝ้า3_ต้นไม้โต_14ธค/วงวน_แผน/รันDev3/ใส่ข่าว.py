"""คัดลอกข่าว 3 มาตรการ ช่วยไทยพลัส (8711708f19 · 8 ธ.ค.) → ช่องรับ v2 ของ เฝ้า 3 Dev · ใส่ --go เมื่อคุณTopสั่ง"""
import json, sys, urllib.error, urllib.parse, urllib.request  # noqa: E401
import pymongo
sys.stdout.reconfigure(encoding="utf-8")
API, DEV, PROD, BOX, CODE = "http://127.0.0.1:8790", "เฝ้า 3 เจาะข้อมูล Dev", "เฝ้า 3 เจาะข้อมูล", "t_v2_in_w3", "8711708f19"
assert DEV.endswith(" Dev")
A = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true").anvil
F = "/api/flows/" + urllib.parse.quote(DEV)


def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=120).read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:800]}")


src = A.factory_inbox.find_one({"flow": "แล็บไม้บรรทัด เฝ้า 3", "inbox": BOX, "data.folder": CODE})  # ของเก่าในแล็บของผม อ่านอย่างเดียว
gate = next(n for n in call("GET", F)["nodes"] if n["id"] == BOX)
assert gate["gate"] == {"type": "receive", "autostart": False}, "ช่องรับนี้เริ่มรันเอง ไม่ใส่"
assert A.factory_dbs.find_one({"name": DEV}).get("off"), "Dev เปิดอยู่ ตรวจก่อน"
assert not A.factory_inbox.count_documents({"flow": DEV, "inbox": BOX, "data.folder": CODE, "status": "waiting"}), "มีรออยู่แล้ว"
print(src["_id"], len(src["items"]), "ไฟล์", src["data"])
if "--go" not in sys.argv:
    sys.exit("ดูอย่างเดียว")
print(call("POST", F + "/inbox/import", {"inbox": BOX, "pieces": [{"items": [{k: i[k] for k in ("name", "sha256", "size")} for i in src["items"]], "data": src["data"]}], "label": "ลองวงวนเจาะกิ่ง รอบ 3 · ไทยพลัส 8 ธ.ค."}))
now = A.factory_inbox.find_one({"_id": src["_id"]})
print("ต้นฉบับเหมือนเดิม", now == src)
w = call("GET", F + "/inbox")["waiting"]
print("รอใน v2:", w.get(BOX), "· รอสายบน:", sum(v for k, v in w.items() if k != BOX), "· ไฟล์ตรง:", [(i["name"], i["sha256"]) for i in A.factory_inbox.find_one({"flow": DEV, "inbox": BOX, "data.folder": CODE, "status": "waiting"})["items"]] == [(i["name"], i["sha256"]) for i in src["items"]])
