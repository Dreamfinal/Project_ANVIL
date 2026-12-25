"""ไม้บรรทัดรอบ 2 (ขั้น 3 · 6 ธ.ค. 2569): วัดเฉพาะงานที่เกิดหลังเริ่มรอบนี้ (แล็บเก็บงานรอบ 1 ไว้ด้วย · ข่าวชุดเดียวกัน)
ออก: ผลรอบ2/สรุป.json + ใบที่อ่านได้ (ใบด่านขนาดของข่าวที่จอด · ใบจอดลำต้น · ผลผู้ตรวจ) · พิมพ์ตารางต่อข่าว
รัน: cd work/เฝ้า3_ลำต้น_6ธค && PYTHONIOENCODING=utf-8 ../../server/.venv/Scripts/python.exe วัดผลรอบ2.py
"""
import datetime
import gzip
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
# ใช้ได้หลายรอบ: python วัดผลรอบ2.py [โฟลเดอร์ผล] [เวลาเริ่ม UTC เช่น 2026-12-06T19:20] (ไม่ใส่ = ไม้บรรทัดรอบ 2)
OUT = H / (sys.argv[1] if len(sys.argv) > 1 else "ผลรอบ2")
SINCE = datetime.datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.datetime(2026, 12, 6, 15, 48)  # รอบ 2 เริ่ม 15:48:38 UTC
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
reg = {d["name"]: c[d["db"]] for d in c["anvil"].factory_dbs.find({"name": {"$regex": "^แล็บไม้บรรทัด"}})}
TITLES = {p["data"]["folder"]: p["data"]["values"]["title"] for p in json.load(open(
    H.parent / "เฝ้า123_วางทฤษฎี_5ธค" / "ไม้บรรทัด_รอบ1" / "สคริปต์" / "pieces.json", encoding="utf-8"))}
TITLES.update({"fd3bc9c100": "เงินเฟ้อ พ.ย. 3.13% (ใบงานจากสายใหม่ทั้งสาย)", "7596b36dd5": "โซลาร์ภาคประชาชน (ใบงานจากสายใหม่ทั้งสาย)"})


def blob(sha: str) -> str:
    b = urllib.request.urlopen(f"http://127.0.0.1:8790/api/blobs/{sha}", timeout=60).read()
    return (gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b).decode("utf-8", "replace")


def news_of(items) -> str:
    for it in items or []:
        n = it["name"].split("/")[-1]
        for pre in ("ข่าวต้นทาง-", "ใบงาน-", "_คัดข่าว-", "ruler-", "ใบด่านขนาด-"):
            if n.startswith(pre):
                return n[len(pre):].split(".")[0]
    return "?"


OUT.mkdir(exist_ok=True)
rows = defaultdict(lambda: {"ไปถึง": [], "token": 0, "นาที": 0.0, "ลำต้น": "", "ด่านกลาง": "", "ผู้ตรวจ": None})
for name, db in reg.items():
    short = "เฝ้า 2" if name.endswith("2") else "เฝ้า 3"
    for j in db.jobs.find({"created_at": {"$gte": SINCE}}):
        pid = next(iter(next(iter((j.get("inputs") or {}).values()), [])), None)
        p = db.packets.find_one({"_id": pid}) if pid else None
        k = news_of(p.get("items") if p else [])
        m = j.get("metrics") or {}
        rows[k]["token"] += int(m.get("tokens") or 0)
        rows[k]["นาที"] += float(m.get("seconds") or 0) / 60
        if j["box"].startswith("b_v2w3_dig_") or j["box"] in ("b_v2w3_quote", "b_v2w3_write"):
            rows[k]["ลำต้น"] = (rows[k]["ลำต้น"] + " · " if rows[k]["ลำต้น"] else "") + f"{j['box'][7:]} {j['status']} ครั้ง {j.get('attempt')} {int((j.get('metrics') or {}).get('tokens') or 0)//1000}k"
            note = (j.get("result") or {}).get("note") or j.get("note") or ""
            rows[k]["ด่านกลาง"] = note
    for p in db.packets.find({"sink": True, "created_at": {"$gte": SINCE}, "deleted": {"$ne": True}}):
        k = news_of(p.get("items"))
        rows[k]["ไปถึง"].append(f"{short}:{p['sink_port']}")
        for it in p.get("items") or []:
            n = it["name"].split("/")[-1]
            if n.startswith(("ใบด่านขนาด-", "ยืนยันไม่ได้-", "พักงาน-", "ruler-")) and n.endswith((".md", ".json")):
                txt = blob(it["sha256"])
                (OUT / f"{k}-{n}").write_text(txt, encoding="utf-8")
                if n.startswith("ruler-") and n.endswith(".json"):
                    rows[k]["ผู้ตรวจ"] = json.loads(txt)
print("| ข่าว | ไปจบที่ | ลำต้น | token | นาที | ผู้ตรวจ |")
print("|---|---|---|---|---|---|")
for k, r in sorted(rows.items(), key=lambda x: x[0]):
    j = r["ผู้ตรวจ"] or {}
    judge = f"{j.get('คะแนนรวม')}/10 · {j.get('ส่งให้นักเขียนไหม')} · ผู้อ่าน {(j.get('ผู้อ่านได้อะไร') or {}).get('คะแนน')}/3" if j else ""
    print(f"| {TITLES.get(k, k)[:40]} ({k}) | {', '.join(sorted(set(r['ไปถึง'])))} | {r['ลำต้น']} | {r['token']:,} | {r['นาที']:.0f} | {judge} |")
(OUT / "สรุป.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print("token รวม", f"{sum(r['token'] for r in rows.values()):,}")
