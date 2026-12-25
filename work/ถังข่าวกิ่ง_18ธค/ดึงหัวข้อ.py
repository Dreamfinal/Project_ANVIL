"""ดึงหัวข้อของทุกข่าวที่กล่องแตกข่าว (เฝ้า 4) ส่งไปเขียน · อ่านฐานข้อมูลอย่างเดียว
python ดึงหัวข้อ.py v2|Dev → หัวข้อจริง_<v2|Dev>.json
กิ่ง: ข้อมูลดิบ/เรื่อง-<id>.md หัวข้อ "คำถามของเรื่องนี้" · ลำต้น: ใบงาน-<id>.md หัวข้อ "คำถามลำต้น" บรรทัด "คำถามหลัก:" """
import json, re, sys
from pathlib import Path
import gridfs
from pymongo import MongoClient
sys.stdout.reconfigure(encoding="utf-8")
SIDE = sys.argv[1]; KEY = {"v2": "8371ccf2", "Dev": "260dadf5"}[SIDE]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true"); g = gridfs.GridFSBucket(c.anvil, bucket_name="blobs")
d = c[f"anvil_f_{KEY}"]


def sec(t, h):
    m = re.search(r"^## " + re.escape(h) + r"\s*\n+(.+?)(?:\n\n|\n## |\Z)", t, re.S | re.M)
    return " ".join(m.group(1).split()) if m else ""


def topic_of(sc, rd):
    if "-" in sc:
        return "กิ่ง", sec(rd(f"ข้อมูลดิบ/เรื่อง-{sc}.md"), "คำถามของเรื่องนี้")
    t = sec(rd(f"ใบงาน-{sc}.md"), "คำถามลำต้น")
    return "ลำต้น", re.sub(r"^คำถามหลัก:\s*", "", t)


if __name__ == "__main__":
    rows = []
    for p in d.packets.find({"origin.box": "b_ja9wjj6e9"}, {"items": 1, "data": 1, "created_at": 1}).sort("created_at", 1):
        sc = (p.get("data") or {}).get("folder")
        names = {i["name"]: i["sha256"] for i in p["items"]}
        rd = lambda n: g.open_download_stream_by_name(names[n]).read().decode("utf-8", "replace") if n in names else ""  # noqa: E731
        kind, topic = topic_of(sc, rd)
        rows.append({"at": p["created_at"].isoformat(), "id": sc, "ชนิด": kind, "หัวข้อ": topic})
    Path(f"หัวข้อจริง_{SIDE}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(rows), "ข่าว · ไม่มีหัวข้อ", sum(not r["หัวข้อ"] for r in rows), [r for r in rows if not r["หัวข้อ"]][:3])
