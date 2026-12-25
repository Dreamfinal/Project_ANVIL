"""Round 2 (item 224, with _form_web.json). Synthetic check of the link guard in the 11 นักเจาะ boxes (เฝ้า 3 · 1.1–1.11, internet on): the run history was wiped
29 Nov, so no real job is left to replay. Each case runs the rules before (เดิม/) and after (ใหม่/)."""
import json, shutil, subprocess, sys, urllib.parse
from pathlib import Path
H = Path(__file__).resolve().parent; T = H / "ทดสอบ_นักเจาะ_รุ่น2"; shutil.rmtree(T, ignore_errors=True)
RULES = "นักเจาะ.rules.py"; LABEL = "1.3 นักเจาะ · economy"
RYT = "https://www.ryt9.com/s/iq/12860099"
PCD = ("https://epo01.pcd.go.th/th/view/?file=rTMjMT1jql5ZZJ00Mmu0AzxkrQOjA20jqmMZAJ05Mmq0ZJxkrQSjAJ0lqmMZZz0jMmW0YJx2rQyjBT03qmEZYJ1yM2k0"
       "nJyzrP9jMJ1fq2yZMz0iM3I0nJx5rQEjZJ0iq2EZLJ1iM2k0pTy1rP8WewEb3Q&n=%E0%B8%A3%E0%B8%B2%E0%B8%A2%E0%B8%87%E0%B8%B2%E0%B8%99"
       "%E0%B8%84%E0%B8%B8%E0%B8%93%E0%B8%A0%E0%B8%B2%E0%B8%9E%E0%B8%99%E0%B9%89%E0%B8%B3&t=GTMgq2qxqS9cMUug")
BENT = PCD.replace("%E0%B8%84%E0%B8%B8", "%E0%B8%คุ", 1)
WEB = "https://www.bot.or.th/th/news-and-media/news/news-20261128.html"           # a page the AI opened, not in the files
WEB_TH = ("https://www.mof.go.th/th/view/attachment/file/%E0%B8%A3%E0%B8%B2%E0%B8%A2%E0%B8%87%E0%B8%B2%E0%B8%99"
          "%E0%B9%80%E0%B8%A8%E0%B8%A3%E0%B8%A9%E0%B8%90%E0%B8%81%E0%B8%B4%E0%B8%88.pdf")  # long Thai-coded, well formed
WEB_TH_BENT = WEB_TH.replace("%E0%B9%80%E0%B8%A8", "%E0%B9%เศ", 1)
RAW = (f"# RYT9 — กรมควบคุมมลพิษรายงานผลน้ำแม่น้ำกก\n\n- หัวข้อข่าว: กรมควบคุมมลพิษรายงานผลน้ำแม่น้ำกก\n- หมวดหมู่: เศรษฐกิจ\n"
       f"- ลิงก์ต้นทาง: <{RYT}>\n- เวลา: 28 พ.ย. 2569 10:26 น. (เวลาตามหน้าข่าว ไม่ระบุเขตเวลา)\n- ผู้ส่ง: สำนักข่าวอินโฟเควสท์\n- แท็ก: ไม่พบข้อมูล\n\n"
       f"## เนื้อข่าว\n\nกรมควบคุมมลพิษรายงานผลตรวจรอบที่ 24 ดูรายงานได้ที่ {PCD} ค่าสารหนูบางจุดเกินเกณฑ์\n")
SHEET = (f"# ใบงานตั้งประเด็น — 12860099\n\n- รหัสข่าว: 12860099\n- category: economy\n- subcat: thailand-economy\n"
         f"- วันที่ข่าว: 28 พ.ย. 2569 10:26 น.\n- แหล่งหลัก: RYT9 / สำนักข่าวอินโฟเควสท์, {RYT}\n- tags: กรมควบคุมมลพิษ\n\n"
         f"## ผู้อ่านหลัก\n\nผู้ประกอบการประปาในเชียงราย\n\n## คำถามหลัก\n\nจุดไหนเกินเกณฑ์และเกินเท่าไร?\n")
INS = {"in/economy/ryt9-12860099.md": RAW.encode(), "in/economy/ใบงาน-12860099.md": SHEET.encode(),
       "in/economy/_data-1.json": b'{"folder": "12860099"}'}
FILL = "ค่าสารหนูในแม่น้ำกกรายจุดตามรายงานรอบที่ 24 ของกรมควบคุมมลพิษ แยกจุดที่เกินเกณฑ์และไม่เกิน พร้อมวันที่เก็บตัวอย่าง " * 4
BODY = (f"## คำตอบสั้น\n\n{FILL}\n\n## รายละเอียด\n\n{FILL}\n\n## ทะเบียนแหล่ง\n\n- RYT9 ({RYT}) ทุติยภูมิ\n- แหล่งที่เจาะ: @@\n\n"
        f"## จุดขัดแย้งและช่องว่าง\n\nยังไม่มีค่ารายจุดครบทุกสถานี\n")
BASE = {"port": "ผลเจาะ", "record": {"subcat": "thailand-economy", "ผลเจาะ": BODY, "เหตุผลที่พักงาน": ""}}
PARKED = {"port": "พักงาน", "record": {"subcat": "", "ผลเจาะ": "", "เหตุผลที่พักงาน": "เปิดรายงานต้นตอไม่ได้ ลองแล้วที่ @@ ต้องรอเอกสาร"}}


WEBLIST = None  # the pages the search tool gave (None = a worker before item 224: no file)


def run(ans, tag, ver):
    d = T / tag / ver; d.mkdir(parents=True)
    for rel, data in INS.items():
        p = d / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
    caps = {"form_result_folders": True, "form_result_from": True, "form_web_search": True}
    (d / "_form_job.json").write_text(json.dumps({"box_label": LABEL, "inputs": list(INS), "capabilities": caps}, ensure_ascii=False), encoding="utf-8")
    (d / "_form_answer.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
    if WEBLIST is not None:
        (d / "_form_web.json").write_text(json.dumps({"pages": [{"url": u, "seen": "ผลค้นหา"} for u in WEBLIST]}, ensure_ascii=False), encoding="utf-8")
    for st in ("before", "after"):
        p = subprocess.run([sys.executable, "-I", "-X", "utf8", str(H / ver / RULES), st, str(d)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode or p.stderr.strip(): print(tag, ver, st, "EXIT", p.returncode, p.stderr[-500:])
    return json.loads((d / "_form_result.json").read_text(encoding="utf-8"))


put = lambda base, s: json.loads(json.dumps(base, ensure_ascii=False).replace("@@", s))
texts = lambda res: {f["name"]: f.get("text", f.get("from")) for f in res.get("files", [])}
ok_all = True


def case(tag, link, expect=None, base=BASE):
    global ok_all
    ans = put(base, link); old, new = run(ans, tag, "เดิม"), run(ans, tag, "ใหม่")
    if expect is None:
        ok = old == new and "error" not in new; say = "ผ่านเหมือนกฎเดิมทุกไบต์"
    elif expect == "retry":
        ok = "error" in new and new.get("retry") is True; say = "ตีกลับ: " + new.get("error", "")[:160]  # round 1 may retry too
    else:
        want = run(put(base, expect), tag + "_ควรได้", "เดิม")
        ok = texts(new) == texts(want) and "error" not in new; say = "ซ่อมเป็นลิงก์ที่ถูก"
    ok_all &= ok
    print(("ผ่าน " if ok else "ไม่ผ่าน ") + tag, "·", say)


print("-- เครื่องรุ่นเก่า (ไม่มีรายชื่อหน้า): เหมือนรุ่น 1")
case("ลิงก์ข่าว ryt9", RYT)
case("ลิงก์จากเนื้อข่าว", PCD)
case("ลิงก์หน้าเว็บที่เปิดเอง", WEB)
case("ลิงก์ยาวรหัสไทย หน้าตาปกติ", WEB_TH)
case("ลิงก์ในไฟล์ แต่พิมพ์เพี้ยน", BENT, expect=PCD)
case("ลิงก์ในไฟล์ แต่ตัดหาง", PCD[:-30], expect=PCD)
case("ลิงก์ในไฟล์ มีทับท้าย", RYT + "/", expect=RYT)
case("ลิงก์เว็บเพี้ยน ไม่มีในไฟล์", WEB_TH_BENT, expect="retry")
case("พักงาน ลิงก์ปกติ", WEB, base=PARKED)
case("พักงาน ลิงก์เพี้ยน", WEB_TH_BENT, expect="retry", base=PARKED)
print("-- เครื่องรุ่นใหม่ (มีรายชื่อหน้า)")
WEBLIST = [WEB, WEB_TH, "https://www.nesdc.go.th/wp-content/uploads/2026/11/Q3-2569-report.pdf"]
DEC = urllib.parse.unquote(WEB_TH)
case("ลิงก์ที่อยู่ในรายชื่อหน้า", WEB)
case("ลิงก์ยาวรหัสไทยที่อยู่ในรายชื่อ", WEB_TH)
case("ลิงก์ในรายชื่อ เขียนเป็นภาษาไทย", DEC, expect=WEB_TH)
case("ลิงก์ในรายชื่อ ตัวอักษรหาย", WEB_TH.replace("%E0%B9%80%E0%B8%A8", "%E0%B8%A8", 1), expect=WEB_TH)
case("ลิงก์ในรายชื่อ คำหาย (แบบ to+)", WEB.replace("news-and-media/", "news-media/").replace("news-media/", "news-and-media/").replace("/news/", "/"), expect=WEB)
case("ลิงก์ในรายชื่อ ตัดหาง", WEB_TH[:-20], expect=WEB_TH)
case("ต่างที่ตัวเลข (Q2 แทน Q3) ไม่ซ่อม", "https://www.nesdc.go.th/wp-content/uploads/2026/11/Q2-2569-report.pdf", expect="retry")
case("ลิงก์ที่ไม่อยู่ในรายชื่อ", "https://www.bot.or.th/th/made-up-page.html", expect="retry")
case("ลิงก์ในไฟล์ยังผ่าน", PCD)
case("ลิงก์ในไฟล์ ตัวอักษรหาย", PCD.replace("%E0%B8%84%E0%B8%B8", "%E0%B8%84", 1), expect=PCD)
case("พักงาน ลิงก์ไม่อยู่ในรายชื่อ", "https://www.bot.or.th/th/made-up-page.html", expect="retry", base=PARKED)
print("รวม:", "ผ่านทุกข้อ" if ok_all else "มีข้อไม่ผ่าน")
