"""ด่านลิงก์รุ่น 4: เล่นคำตอบจริงของ 2.1 นักตรวจตัวเลข ทั้ง 6 ครั้ง (12860076 · 12859681 ข่าวละ 3 ครั้ง 30 พ.ย. 2569) กับกติกา เดิม/ และ ใหม่/
เครื่องรับงานลบโฟลเดอร์งานไปแล้ว จึงสร้างโฟลเดอร์ใหม่จากของที่เหลือในฐานข้อมูล (อ่านอย่างเดียว ไม่แตะโรงงาน ไม่เรียก AI):
  · ไฟล์ขาเข้า = ชิ้นที่งานรับจริง (ไฟล์ในคลัง)
  · _form_answer.json = คำตอบดิบของ AI ในบันทึกของแต่ละครั้ง
  · _form_web.json = หน้าที่บันทึกบอกว่าเครื่องมือเปิด + ลิงก์อื่นในคำตอบที่กติกาเดิมไม่ได้ติ (บันทึกไม่มีผลค้นหาครบ 36 ที่อยู่
    แต่กติกาเดิมติแค่ลิงก์เดียวทุกครั้ง แปลว่าลิงก์อื่นมีในรายชื่อจริง) · ไม่ใส่ลิงก์ที่ผิด "rifts%C2%A0emerge"
ต้องได้: เดิมตีกลับเหมือนรอบจริง · ใหม่ผ่าน · ผลงานมีลิงก์ "rifts%2Bemerge" ตามต้นฉบับ และไม่เหลือ "rifts%C2%A0emerge"
ใช้: python เล่นงานจริงสองข่าว.py"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

H = Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[2] / "server"))
import pymongo  # noqa: E402
from anvil import blobs  # noqa: E402

c = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", serverSelectionTimeoutMS=5000)
db, cen = c["anvil_f_04a15f7a"], c["anvil"]
JOBS = {"job_04a15f7a_bd11c1277a5449e6a884": "12860076", "job_04a15f7a_bfabfa27b805494cbd02": "12859681"}
LINK = re.compile(r"https?://[^\s)\]>\"'|<]+")
BAD, GOOD = "rifts%C2%A0emerge", "as%C2%A0rifts%2Bemerge"
RULES = "นักตรวจตัวเลข.rules.py"


def run(ver: str, d: Path) -> dict:
    (d / "_form_result.json").unlink(missing_ok=True)
    p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(H / ver / RULES), "after", str(d)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode or p.stderr.strip():
        print("   ", ver, "EXIT", p.returncode, p.stderr[-600:])
    return json.loads((d / "_form_result.json").read_text(encoding="utf-8"))


def texts(res: dict, d: Path) -> str:
    """everything the result would send: its own texts (from files are copies of the inputs)"""
    return json.dumps(res, ensure_ascii=False)


ok_all = True
KEEP = H / "โฟลเดอร์ที่สร้างใหม่"
shutil.rmtree(KEEP, ignore_errors=True)
with tempfile.TemporaryDirectory() as t:
    for jid, code in JOBS.items():
        j = db.jobs.find_one({"_id": jid})
        pk = db.packets.find_one({"_id": j["inputs"]["p_u6trpse89"][0]})
        for log in j["logs"]:
            d = Path(t) / f"{code}-{log['attempt']}"
            ins = []
            for it in pk["items"]:
                rel = f"in/ผลเจาะ/{it['name']}"
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                (d / rel).write_bytes(blobs.read(cen, it["sha256"]))
                ins.append(rel)
            caps = {"form_result_folders": True, "form_result_from": True, "form_web_search": True}
            (d / "_form_job.json").write_text(json.dumps({"box_label": "2.1 นักตรวจตัวเลข", "inputs": ins, "capabilities": caps},
                                                         ensure_ascii=False), encoding="utf-8")
            lines = blobs.read(cen, log["sha256"]).decode("utf-8").split("\n")
            answer = next(x for x in lines if x.startswith('{"port"'))
            (d / "_form_answer.json").write_text(answer, encoding="utf-8")
            opened = [u for x in lines if x.startswith("web search: เปิด ") for u in x.split()[3:] if u.startswith("http")]
            others = [u.rstrip(".,;:") for u in LINK.findall(answer) if BAD not in u]
            pages = [{"url": u, "seen": "เปิดอ่าน"} for u in dict.fromkeys(opened)] + \
                    [{"url": u, "seen": "ผลค้นหา"} for u in dict.fromkeys(others) if u not in opened]
            (d / "_form_web.json").write_text(json.dumps({"pages": pages}, ensure_ascii=False), encoding="utf-8")
            real = next(h["error"] for h in j["history"] if h.get("event") == "failed") if j.get("history") else ""
            shutil.copytree(d, KEEP / d.name)
            old, new = run("เดิม", d), run("ใหม่", d)
            out = texts(new, d)
            ok = ("error" in old and BAD in old["error"]) and "error" not in new and GOOD in out and BAD not in out
            ok_all &= ok
            print(f"{'ผ่าน' if ok else 'ไม่ผ่าน'}  ข่าว {code} ครั้งที่ {log['attempt']} · ในคำตอบ AI: ถูก {answer.count(GOOD)} ผิด {answer.count(BAD)}"
                  f" · เดิม: {'ตีกลับ' if 'error' in old else 'ผ่าน'} · ใหม่: {new.get('error', 'ผ่าน')[:300]}"
                  f" · ผลงานใหม่มีลิงก์ถูก {out.count(GOOD)} ผิด {out.count(BAD)}")
            if "error" in new:
                print("    ", new["error"][:900])
print("ทั้งหมดผ่าน" if ok_all else "มีข้อไม่ผ่าน")
sys.exit(0 if ok_all else 1)
