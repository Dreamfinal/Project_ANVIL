"""Synthetic check of the link guard in เฝ้า 2 v2 (1.1 บก.กลุ่มผู้อ่าน, 1.2 บก.ตั้งประเด็น): the run history was wiped
29 Nov, so no real job is left to replay. Each case runs the rules before (เดิม/) and after (ใหม่/)."""
import json, shutil, subprocess, sys
from pathlib import Path
H = Path(__file__).resolve().parent; T = H / "ทดสอบ"; shutil.rmtree(T, ignore_errors=True)
RYT = "https://www.ryt9.com/s/iq/12860099"
PCD = ("https://epo01.pcd.go.th/th/view/?file=rTMjMT1jql5ZZJ00Mmu0AzxkrQOjA20jqmMZAJ05Mmq0ZJxkrQSjAJ0lqmMZZz0jMmW0YJx2rQyjBT03qmEZYJ1yM2k0"
       "nJyzrP9jMJ1fq2yZMz0iM3I0nJx5rQEjZJ0iq2EZLJ1iM2k0pTy1rP8WewEb3Q&n=%E0%B8%A3%E0%B8%B2%E0%B8%A2%E0%B8%87%E0%B8%B2%E0%B8%99"
       "%E0%B8%84%E0%B8%B8%E0%B8%93%E0%B8%A0%E0%B8%B2%E0%B8%9E%E0%B8%99%E0%B9%89%E0%B8%B3&t=GTMgq2qxqS9cMUug")
BENT = PCD.replace("%E0%B8%84%E0%B8%B8", "%E0%B8%คุ", 1)
RAW = (f"# RYT9 — กรมควบคุมมลพิษรายงานผลน้ำแม่น้ำกก\n\n- หัวข้อข่าว: กรมควบคุมมลพิษรายงานผลน้ำแม่น้ำกก\n- หมวดหมู่: เศรษฐกิจ\n"
       f"- ลิงก์ต้นทาง: <{RYT}>\n- เวลา: 28 พ.ย. 2569 10:26 น. (เวลาตามหน้าข่าว ไม่ระบุเขตเวลา)\n- ผู้ส่ง: สำนักข่าวอินโฟเควสท์\n- แท็ก: ไม่พบข้อมูล\n\n"
       f"## เนื้อข่าว\n\nกรมควบคุมมลพิษรายงานผลตรวจรอบที่ 24 ดูรายงานได้ที่ {PCD} ค่าสารหนูบางจุดเกินเกณฑ์\n")
def run(rules, ins, ans, tag, ver):
    d = T / tag / ver; d.mkdir(parents=True)
    names = []
    for rel, data in ins.items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); names.append(rel)
    (d / "_form_job.json").write_text(json.dumps({"box_label": tag, "inputs": names, "capabilities": {"form_result_folders": True, "form_result_from": True}}, ensure_ascii=False), encoding="utf-8")
    (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
    for st in ("before", "after"):
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(H / ver / rules), st, str(d)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode or p.stderr.strip(): print(tag, ver, st, "EXIT", p.returncode, p.stderr[-500:])
    return d, json.loads((d / "_form_result.json").read_text(encoding="utf-8"))
def texts(res): return {f["name"]: f.get("text", f.get("from")) for f in res.get("files", [])}
def case(rules, ins, base, tag, put=None, expect=None):
    ans = json.loads(json.dumps(base, ensure_ascii=False).replace("@@", put)) if put else base
    _, old = run(rules, ins, ans, tag, "เดิม"); _, new = run(rules, ins, ans, tag, "ใหม่")
    if expect is None:
        ok = old == new; say = "เหมือนกฎเดิมทุกไบต์"
    elif expect == "retry":
        ok = "error" in new and new.get("retry") is True and "error" not in old; say = "ตีกลับ: " + new.get("error", "")[:150]
    else:  # the answer with the right link, under the old rules
        _, want = run(rules, ins, json.loads(json.dumps(base, ensure_ascii=False).replace("@@", expect)), tag + "_ควรได้", "เดิม")
        ok = texts(new) == texts(want) and "error" not in new; say = "ซ่อมเป็นลิงก์ที่ถูก"
    print(("ผ่าน " if ok else "ไม่ผ่าน ") + tag, "·", say)
    return new
# --- 1.1
ins11 = {"in/ข้อเสนอข่าว/ryt9-12860099.md": RAW.encode("utf-8"), "in/ข้อเสนอข่าว/_data-1.json": b'{"folder": "12860099"}'}
a11 = {"port": "ข้อเสนอพร้อมคำถามผู้อ่าน", "record": {
    "สถานะการอ่าน": "อ่านจากเนื้อข่าวที่เฝ้า 1 คัดจากลิงก์ต้นทาง", "สิ่งที่เกิดขึ้น": "กรมควบคุมมลพิษรายงานผลตรวจน้ำแม่น้ำกกรอบที่ 24 พบสารหนูเกินบางจุด @@",
    "ผู้อ่านหลัก": "ผู้ประกอบการประปาในเชียงราย", "สถานการณ์และเหตุผลที่เลือก": "ผู้ประกอบการต้องตัดสินใจเรื่องน้ำดิบก่อนผลรอบถัดไป",
    "คำถามหลัก": "จุดไหนเกินเกณฑ์และเกินเท่าไร?", "คำตอบที่ต้นทางให้แล้ว": "ข่าวบอกว่าบางจุดเกินเกณฑ์ แต่ไม่บอกค่าทุกจุด",
    "สิ่งที่ควรตรวจต่อ": ["ค่าสารหนูรายจุดในรายงานรอบที่ 24"], "ข้อสังเกตเทรดเดอร์": "", "ข้อมูลในไฟล์ที่ต่างจากเนื้อข่าว": "", "ข้อจำกัด": "ยังไม่ได้เปิดรายงานฉบับเต็ม"}}
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ไม่มีลิงก์", "")
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ลิงก์ข่าว", RYT)
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ลิงก์ในเนื้อข่าว", PCD)
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ลิงก์เพี้ยน", BENT, expect=PCD)
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ลิงก์ตัดหาง", PCD[:-30], expect=PCD)
case("บก.กลุ่มผู้อ่าน.rules.py", ins11, a11, "1.1_ลิงก์แต่งเอง", "https://www.pcd.go.th/water-report-2569/", expect="retry")
# --- 1.2: its inputs = what 1.1 sends (no link case)
d, res = run("บก.กลุ่มผู้อ่าน.rules.py", ins11, json.loads(json.dumps(a11, ensure_ascii=False).replace("@@", "")), "สร้างขาเข้า1.2", "ใหม่")
ins12 = {}
for f in res["files"]:
    rel = f["name"].split("/", 1)[1]
    ins12[f"in/ข้อเสนอพร้อมคำถามผู้อ่าน/{rel}"] = (d / f["from"]).read_bytes() if "from" in f else f["text"].encode("utf-8")
a12 = {"port": "economy", "record": {"subcat": "thailand-economy", "tags": ["กรมควบคุมมลพิษ"], "วันที่ข่าว": "28 พฤศจิกายน 2569 เวลา 10:26",
    "หลักฐานที่ใช้ตั้งประเด็น": "เนื้อข่าว RYT9 @@", "ผู้อ่านหลัก": "ผู้ประกอบการประปาในเชียงราย", "คำถามหลัก": "จุดไหนเกินเกณฑ์และเกินเท่าไร?",
    "เหตุผลที่เปลี่ยนผู้อ่านหรือคำถาม": "", "ข้อมูลตั้งต้นจากข้อเสนอ": "ข่าวบอกว่าบางจุดเกินเกณฑ์ แต่ไม่บอกค่าทุกจุด",
    "สิ่งที่นักเจาะต้องตรวจ": ["ค่าสารหนูรายจุดในรายงานรอบที่ 24"], "เกณฑ์ตอบคำถาม": ["ได้ค่ารายจุดจากรายงานของกรมควบคุมมลพิษ"],
    "ข้อจำกัดและสถานะ": "ยังไม่ได้เปิดรายงานฉบับเต็ม", "เหตุผลที่พักงาน": ""}}
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ไม่มีลิงก์", "")
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ลิงก์ข่าว", RYT)
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ลิงก์ในเนื้อข่าว", PCD)
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ลิงก์เพี้ยน", BENT, expect=PCD)
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ลิงก์ตัดหาง", PCD[:-30], expect=PCD)
case("บก.ตั้งประเด็น.rules.py", ins12, a12, "1.2_ลิงก์แต่งเอง", "https://www.bot.or.th/made-up/", expect="retry")
