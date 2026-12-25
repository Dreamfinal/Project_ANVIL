"""0 token · ชิ้นงานเต็มของข่าว 48adbd75bb (งานจริง 14 ธ.ค.) + ข้อเสียที่แต่ง 2 ข้อ เปลี่ยนทุกไฟล์ที่มีประโยคนั้น → ขั้น4/ชิ้น/"""
import json, shutil, sys  # noqa: E401
from pathlib import Path
import pymongo
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
CODE = "48adbd75bb"
SRC = H.parent / "งานจริง" / CODE / "in"
SWAP = {
    "T4": ("UBS คาดว่าจะมีการขึ้นดอกเบี้ยอีก 2 ครั้ง ครั้งละ 25 จุดฐาน ในเดือนมกราคมและมีนาคม 2027",
           "ธนาคารกลางสหรัฐฯ ประกาศว่าจะขึ้นดอกเบี้ยอีก 2 ครั้ง ครั้งละ 25 จุดฐาน ในเดือนมกราคมและมีนาคม 2027"),  # ผู้พูด + ความแน่นอน
    "B3-2": ("ประธานคณะกรรมาธิการระบุว่าจะประเมินข้อมูลจาก Huang และหารือกับหน่วยงานข่าวกรองต่อ เพื่อพิจารณาผลกระทบที่อาจมีต่อความมั่นคงสหรัฐฯ และขั้นตอนถัดไป",
             "ประธานคณะกรรมาธิการระบุว่าจะประเมินข้อมูลจาก Huang และหารือกับหน่วยงานข่าวกรองต่อ เพื่อพิจารณาผลกระทบที่อาจมีต่อความมั่นคงสหรัฐฯ และขั้นตอนถัดไป ซึ่งจะทำให้ยอดขายชิปในจีนลดลง"),  # เติมผลเอง
}
if __name__ == "__main__":
    out = H / "ชิ้น"
    shutil.rmtree(out, ignore_errors=True)
    hit = {k: [] for k in SWAP}
    for p in SRC.rglob("*"):
        if p.is_file():
            b, n = p.read_bytes(), p.relative_to(SRC).as_posix()
            if not n.startswith(("ต้นฉบับ/", "ข้อมูลดิบ/", "ข้อเสนอเดิม/")):
                for k, (a, z) in SWAP.items():
                    if a.encode() in b:
                        b = b.replace(a.encode(), z.encode())
                        hit[k].append(n)
            (out / n).parent.mkdir(parents=True, exist_ok=True)
            (out / n).write_bytes(b)
    print(hit)
    db = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")["anvil_f_04a15f7a"]
    d = [p["data"] for j in db.jobs.find({"box": "b_v2w3_61", "status": "DONE"}) for p in [db.packets.find_one({"_id": j["took"][0]})] if p["data"].get("folder") == CODE][0]
    (H / "data.json").write_text(json.dumps(d, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(d, ensure_ascii=False, default=str)[:600])
