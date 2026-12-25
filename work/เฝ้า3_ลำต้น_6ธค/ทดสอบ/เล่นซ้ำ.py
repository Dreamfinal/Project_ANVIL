"""เล่นคำตอบจริงของนักเจาะในแล็บไม้บรรทัดซ้ำ ผ่านกติกาเดิมกับกติกาซ่อมเอง (ไม่เรียก AI ใหม่ · แผนข้อ 24.1 ชั้น 1)

ทุกครั้งที่นักเจาะตอบ (ทั้งงานที่ผ่านและที่พัง) → สร้างโฟลเดอร์งานแบบ worker → after ของกติกาเดิม กับ after ของกติกาใหม่ → เทียบผล
หมายเหตุ: ไม่มี _form_web.json (รายการหน้าที่เครื่องมือค้นเจอ) ในบันทึก ทั้งสองกติกาจึงตรวจลิงก์แบบ worker รุ่นก่อน ข้อ 224 เท่ากัน
ขั้น 3 (6 ธ.ค. 2569): สำเนาของ work/เฝ้า123_วางทฤษฎี_5ธค/นักเจาะซ่อมเอง/เล่นซ้ำ.py · กติกาใหม่ = ใหม่/นักเจาะ/ (ซ่อมเอง + ด่านกลาง)
รัน: cd work/เฝ้า3_ลำต้น_6ธค/ทดสอบ && PYTHONIOENCODING=utf-8 ../../../server/.venv/Scripts/python.exe เล่นซ้ำ.py
"""
import gzip
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
OUT = H / "ผลเล่นซ้ำ"
RULES = {"เดิม": H.parent / "ของจริง" / "นักเจาะ.rules.py", "ใหม่": H.parent / "ใหม่" / "นักเจาะ" / "นักเจาะ.rules.py"}
PORTS = ("ผลเจาะ", "พักงาน", "ยืนยันไม่ได้")
CAPS = {"form_input_images": True, "form_web_search": True, "form_result_folders": True,
        "form_result_from": True, "form_web_pages": True, "form_ways": True}
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
DB = c[c["anvil"].factory_dbs.find_one({"name": "แล็บไม้บรรทัด เฝ้า 3"})["db"]]


def blob(h: str) -> bytes:
    b = urllib.request.urlopen("http://127.0.0.1:8790/api/blobs/" + h, timeout=60).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def cases() -> list[dict]:
    out = []
    for j in DB.jobs.find({"box": {"$regex": "^b_v2w3_dig_"}}).sort("created_at", 1):
        [pid] = j["inputs"]["p_" + j["box"][2:] + "_in"]
        p = DB.packets.find_one({"_id": pid})
        news = next((it["name"].split("/")[-1][len("ข่าวต้นทาง-"):-3] for it in p["items"] if it["name"].split("/")[-1].startswith("ข่าวต้นทาง-")), "?")
        for n, lg in enumerate(j.get("logs") or [], 1):
            log = blob(lg["sha256"]).decode("utf-8", "replace")
            ans = [ln for ln in log.splitlines() if ln.startswith('{"port"')]
            if not ans:
                continue
            err = next((ln.split("after: ", 1)[1] for ln in log.splitlines() if "กติกาของกล่อง after:" in ln), "")
            out.append({"job": j["_id"], "box": j["box"], "label": "3." + j["box"].split("_")[-1], "news": news, "attempt": n,
                        "status": j["status"], "answer": ans[-1], "old_error": err, "items": p["items"]})
    return out


def label_of(box: str) -> str:
    cat = box.split("dig_", 1)[1]
    return f"นักเจาะ · {cat}"


def run(case: dict, which: str) -> dict:
    d = OUT / case["news"] / f"{case['job'][-6:]}-ครั้ง{case['attempt']}-{which}"
    shutil.rmtree(d, ignore_errors=True)
    for it in case["items"]:
        f = d / "in" / "ใบงาน" / it["name"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(blob(it["sha256"]))
    (d / "ports.json").write_text(json.dumps({"notes": {}, "inputs": {"ใบงาน": "in/ใบงาน"},
                                              "outputs": {p: f"out/{p}" for p in PORTS}}, ensure_ascii=False), encoding="utf-8")
    inputs = [f.relative_to(d).as_posix() for f in sorted((d / "in").rglob("*")) if f.is_file()]
    (d / "_form_job.json").write_text(json.dumps({"box_id": case["box"], "box_label": label_of(case["box"]), "ports_out": list(PORTS),
                                                  "inputs": inputs, "ways": {}, "agents_md_sha256": "-", "attempt": case["attempt"],
                                                  "capabilities": CAPS}, ensure_ascii=False), encoding="utf-8")
    # บันทึกเก็บคำตอบก่อน ANVIL เปลี่ยนรหัสลิงก์ [turnNviewM] เป็นลิงก์จริง (ข้อ 268) และไม่ได้เก็บตารางแปลง
    # จึงใส่ลิงก์ปลอมที่ไม่มีจริงแทน: เล่นซ้ำวัดได้แค่ "ด่านตรวจคำตอบ" (ด่านที่ทำ 3 ข่าวตาย) ขั้นดึงหน้าจะดึงไม่ได้ทุกหน้า
    ans = re.sub(r"\[(turn\d+[a-z]+\d+)\]", r"https://replay.invalid/\1", case["answer"])
    (d / "_form_answer.json").write_text(ans, encoding="utf-8")
    (d / "เครื่องมือ").mkdir()
    shutil.copyfile(RULES[which], d / "เครื่องมือ" / "นักเจาะ.rules.py")
    r = subprocess.run([sys.executable, "-X", "utf8", "เครื่องมือ/นักเจาะ.rules.py", "after", str(d)], cwd=d, capture_output=True, timeout=180)
    (d / "_พิมพ์.txt").write_bytes(r.stdout + r.stderr)
    try:
        res = json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"ผล": "กติกาพัง", "ข้อความ": (r.stdout + r.stderr).decode("utf-8", "replace")[-600:]}
    printed = (r.stdout or b"").decode("utf-8", "replace")
    fix = next((ln for ln in printed.splitlines() if ln.startswith("โปรแกรมซ่อมเอง")), "")
    if "error" in res:
        if "สคริปต์ดึงหน้า" in res["error"] or "ดึงหน้าของแหล่ง" in res["error"]:
            return {"ผล": "ผ่านด่านคำตอบ", "ข้อความ": "(ไปถึงขั้นดึงหน้า ซึ่งเล่นซ้ำวัดไม่ได้)", "ซ่อม": fix[:600]}
        return {"ผล": "ตีกลับ" if res.get("retry") else "หยุด", "ข้อความ": res["error"][:400]}
    if res.get("port") == "พักงาน" and "ดึงไม่ได้" in json.dumps(res, ensure_ascii=False):
        return {"ผล": "ผ่านด่านคำตอบ", "ข้อความ": "(ไปถึงขั้นดึงหน้า ซึ่งเล่นซ้ำวัดไม่ได้)", "ซ่อม": fix[:600]}
    printed = (r.stdout or b"").decode("utf-8", "replace")
    fix = next((ln for ln in printed.splitlines() if ln.startswith("โปรแกรมซ่อมเอง")), "")
    facts = next((f for f in res["files"] if "_ข้อเท็จจริงลำต้น-" in f["name"]), None)
    nf = len(json.loads(facts["text"])["ข้อเท็จจริง"]) if facts else 0
    return {"ผล": res["port"], "ข้อเท็จจริง": nf, "ซ่อม": fix[:600]}


def one(case: dict) -> dict:
    return {**case, "เดิม": run(case, "เดิม"), "ใหม่": run(case, "ใหม่")}


if __name__ == "__main__":
    cs = cases()
    print(len(cs), "คำตอบ")
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(one, cs))
    lines = ["# เล่นซ้ำนักเจาะ: กติกาเดิม vs กติกาซ่อมเอง (คำตอบจริงของแล็บไม้บรรทัด ไม่เรียก AI ใหม่)", "",
             "| ข่าว | กล่อง | ครั้งที่ | งานจริงจบที่ | กติกาเดิม | กติกาใหม่ | ข้อเท็จจริงที่เหลือ | สิ่งที่ซ่อม |", "|---|---|---|---|---|---|---|---|"]
    for x in res:
        o, n = x["เดิม"], x["ใหม่"]
        lines.append(f"| {x['news']} | {x['label']} | {x['attempt']} | {x['status']} | {o['ผล']}{(': ' + o.get('ข้อความ', '')[:120]) if o['ผล'] != 'ผลเจาะ' else ''} | "
                     f"{n['ผล']}{(': ' + n.get('ข้อความ', '')[:160]) if n['ผล'] != 'ผลเจาะ' else ''} | {n.get('ข้อเท็จจริง', '-')} | "
                     f"{n.get('ซ่อม', '').replace('|', '/')[:300]} |")
    (OUT / "สรุป.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
