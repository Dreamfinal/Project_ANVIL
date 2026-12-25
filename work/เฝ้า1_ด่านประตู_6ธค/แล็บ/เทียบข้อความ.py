"""ด่านก่อนรัน (แผน_ย้ายเช็กซ้ำหลังด่าน.md ขั้น 3): ข้อความที่ 4.1ข รุ่น 2.7 ยื่นให้ AI ตรงกับรอบ v2.6 ไหม · ไม่เรียก AI · 7 ธ.ค. 2569

ทุกข่าวของรอบ v26-3: เอาชิ้นจริงที่ 4.1ก ส่งออก (จากฐานข้อมูลแล็บ) → รันกติกา 4.1ข รุ่น 2.7 ขั้น before แบบเครื่องรับงาน →
เทียบกับข้อความใน log ของงาน 4.1ข จริงในรอบ v26-3 (ข้ามบรรทัดเวลา 2 บรรทัด) · เทียบคู่มือ (sha) และไฟล์ที่แนบ (sha)
รัน: cd server && PYTHONPATH=. PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe "../work/เฝ้า1_ด่านประตู_6ธค/แล็บ/เทียบข้อความ.py"
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pymongo import MongoClient

from anvil import blobs

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[1] / "v2" / "A_คัดข่าว" / "ทดสอบ"))
from ทดสอบ_2โต๊ะ import Job, as_folder_piece  # noqa: E402

BOX = H.parent / "ใหม่" / "4.1ข News Value"
RULES = BOX / "ด่านประตู.rules.py"
MD_SHA = hashlib.sha256((BOX / "AGENTS.md").read_bytes()).hexdigest()
PORTS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน"]
RID = (H / "ชุด147" / "รอบv26-3" / "run.txt").read_text(encoding="utf-8").strip()
c = MongoClient("mongodb://127.0.0.1:27027")
central, db = c["anvil"], c["anvil_f_c71d17f4"]
HEAD = "ข้อมูลจากกติกาของกล่อง (ใช้ประกอบคู่มือ):"


def logged(log: str) -> list:
    start = log.index(HEAD, log.index("\nuser\n"))
    out = []
    for ln in log[start:].splitlines():
        if out and not ln.startswith("- "):
            break
        out.append(ln)
    return out


rows, stat = [], Counter()
jobs = {}
for j in db.jobs.find({"run_id": RID, "box": "b_v2w1_41b"}, {"logs": 1, "inputs": 1}):
    pid = next(iter(next(iter(j["inputs"].values()))))
    jobs[db.packets.find_one({"_id": pid}, {"data.folder": 1})["data"]["folder"]] = j
for p in db.packets.find({"run_id": RID, "origin.box": "b_v2w1_41", "origin.port": "p_v2w1_41_tag"}):
    nid = p["data"]["folder"]
    made = {it["name"].split("/")[-1]: blobs.read(central, it["sha256"]) for it in p["items"]}
    files = as_folder_piece(made, p["data"])
    jb = Job(RULES, PORTS, files, {"ลำดับเทรนด์": ("# ลำดับเทรนด์\n", False)})
    try:
        b = jb.run("before")
        new = b["prompt"].splitlines()
        attach_sha = hashlib.sha256((jb.dir / b["attach"][0]).read_bytes()).hexdigest()
    finally:
        jb.close()
    if nid not in jobs:
        stat["v2.6 ไม่ถึง 4.1ข (ถูกตัดซ้ำ)"] += 1
        continue
    log = blobs.read(central, jobs[nid]["logs"][0]["sha256"]).decode("utf-8", "replace")
    old = logged(log)
    # ไฟล์ที่แนบ = ใบข่าวที่ 4.1ก ส่งออก ตรงทุกไบต์ (log ไม่พิมพ์ sha ไฟล์แนบ จึงดูว่าหัวใบข่าวอยู่ใน log ของรอบ v2.6)
    body_ok = attach_sha == hashlib.sha256(next(v for k, v in made.items() if k.endswith(".md"))).hexdigest() and all(
        ln.strip() in log for ln in next(v for k, v in made.items() if k.endswith(".md")).decode("utf-8").splitlines()[:3] if ln.strip())
    same_text = (len(new) == len(old) and new[0] == old[0] and new[3:] == old[3:])
    kind = ("ตรง" if same_text else
            "ต่าง: ข่าวต่อเนื่องในรุ่น 2.6" if old[-1].startswith("- ผลเช็กเรื่องซ้ำจากโต๊ะ 4.1ค: ข่าวต่อเนื่อง") else "ต่าง: อื่น")
    stat[kind] += 1
    stat["ใบข่าวที่แนบตรงกับรุ่น 2.6" if body_ok else "ใบข่าวที่แนบต่างจากรุ่น 2.6"] += 1
    if kind != "ตรง":
        rows.append(f"- {nid} {kind}\n  เดิม: {old[3:]}\n  ใหม่: {new[3:]}")
# คู่มือ: sha ใน log คือคู่มือที่ ANVIL ต่อกติกากลางท้ายแล้ว (worker._agents_md) จึงเทียบตัวคู่มือในผังแล็บกับไฟล์แทน
flow = json.load(__import__("urllib.request").request.urlopen(
    "http://127.0.0.1:8790/api/flows/" + __import__("urllib.parse").parse.quote("แล็บผัง เฝ้า 1")))
md = next(n for n in flow["nodes"] if n["id"] == "b_v2w1_41b")["executor"]["agents_md"]
backup = (H.parent / "ใหม่" / "รุ่น2.6_ก่อนย้าย" / "4.1ข News Value" / "AGENTS.md").read_text(encoding="utf-8")
print("คู่มือ 4.1ข: ในผังแล็บ = ไฟล์รุ่น 2.6 ที่สำรองไว้ =", md == backup == (BOX / "AGENTS.md").read_text(encoding="utf-8"))
print(f"รอบ {RID} · ข่าวที่ 4.1ก ส่งออก {sum(1 for _ in db.packets.find({'run_id': RID, 'origin.box': 'b_v2w1_41', 'origin.port': 'p_v2w1_41_tag'}, {'_id': 1}))}")
for k, v in sorted(stat.items()):
    print(f"  {k}: {v}")
print("\n".join(rows))
