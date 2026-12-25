"""ห้องทดลอง: ถาม 4.1 เดิม (ก่อนแบ่ง) ซ้ำอีกครั้งกับ 15 ข่าวชุดเดียวกับ ลอง.py · ดูว่าคำตอบเดิมแกว่งเองแค่ไหน
(คะแนนรวม และซ้ำ/ไม่ซ้ำ) เพื่อแยกว่าที่ 2 โต๊ะต่างจากเดิม เป็นเพราะแบ่งโต๊ะ หรือเพราะ AI ตอบไม่เหมือนเดิมทุกครั้ง
รัน: PYTHONIOENCODING=utf-8 ../../../../server/.venv/Scripts/python.exe ลองเดิมซ้ำ.py"""
import importlib.util
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path

sys.argv = [sys.argv[0], "4"]
H = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("lab", H / "ลอง.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
OLD = lab.A / "เดิม" / "4.1_ก่อนแบ่ง2โต๊ะ"


def again(case):
    now = datetime.now(lab.TH) - timedelta(minutes=30)
    sent = "# ข่าวที่ส่งต่อแล้ว v2\n\n(ห้องทดลอง)\n\n" + "".join(f"- {now:%Y-%m-%d %H:%M} [{c}] {r}\n" for c, r in case["recent"])
    trend = "# ลำดับเทรนด์\n\n" + "".join(t + "\n" for t in case["topics"])
    name = case["job"].split("_")[-1][:8]
    d = lab.OUT / name / "4.1เดิมซ้ำ"
    ports = ["ผ่าน", "ตกรอบ", "ซ้ำ", "พักงาน"]
    lab.lab_job(d, OLD / "คัดข่าว.rules.py", OLD / "คัดข่าว.schema.json", ports, case["files"],
                {lab.TREND: (trend, False), lab.SENT: (sent, True), lab.RESULT: ("", True)})
    b = lab.rules_run(d, OLD / "คัดข่าว.rules.py", "before")
    a, tok, sec = lab.ask_ai(d, "4.1 บก.คัดข่าว", ports, OLD, OLD / "คัดข่าว.schema.json", b)
    r = lab.rules_run(d, OLD / "คัดข่าว.rules.py", "after")
    return {"dir": name, "port": r.get("port"), "err": r.get("error"), "same": a["record"]["เรื่องเดียวกับ"],
            "new": a["record"]["มีอะไรใหม่"], "total": sum(v["คะแนน"] for v in a["record"]["คะแนน"].values()), "tokens": tok, "sec": round(sec, 1)}


cases = lab.pick()
with ThreadPoolExecutor(4) as ex:
    rows = list(ex.map(again, cases))
(lab.OUT / "ผล_เดิมซ้ำ.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
print("เก็บที่", lab.OUT / "ผล_เดิมซ้ำ.json")
