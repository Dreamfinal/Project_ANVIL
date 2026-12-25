"""กล่อง 8.3 ทำหน้าผลตรวจ QC (เฝ้า 4 · กรุ๊ป 8 · QC): ไม่ใช้ AI ไม่ใช้ token

รับชิ้นจาก 8.2 กรรมการ QC (ไฟล์ของข่าวทุกไฟล์ + _QCครบ ของ 8.1 + _QC ของ 8.2) แล้วทำหน้าอ่าน QC-<รหัสข่าว>-<สาย>.html
ข่าวละสายละไฟล์ เปิดอ่านนอกเครื่องได้ (ฝังไฟล์ข้อความทุกไฟล์บนเส้นทางไว้ในหน้า แบบกล่อง 5.2 ทำรีพอท)
· กล่องต้องมี "piece-path" ในเครื่องที่กล่องต้องการ (ANVIL เฟส 7 ข้อ 222) เพื่อขอ 🧭 เส้นทางของชิ้น
· หน้าตาอยู่ใน qc_page.py (กล่องรับแค่ไฟล์ .py) ทำจาก template.html โดย ทำหน้า.py · อย่าแก้ qc_page.py ด้วยมือ
· 🔗 ลิงก์อ่านของกล่อง 8.4 ใช้ "หน้าอ่าน QC.html" (ไฟล์เดียวกันแต่ไม่มีข้อมูล) รวมไฟล์ของข่าวเดียวกันเป็นแท็บต่อสาย

ส่งต่อ: ไฟล์ที่ได้รับทุกไฟล์ตรงทุกไบต์ + QC-<รหัสข่าว>-<สาย>.html ในโฟลเดอร์ <รหัสข่าว>/
รหัสข่าว = 10 ตัวอักษร 0-9a-f ที่ 8.1 ใส่ไว้ใน _QCครบ (สัญญาไฟล์ข้อ 1 · ข่าวเดียวกันทุกสายได้รหัสเดียวกัน หน้าอ่าน 🔗 จึงรวมแท็บได้)
"""

import hashlib
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT_PORT = "หน้า QC"
TEXT_MAX = 400_000
UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
STEP_KEYS = ("kind", "flow", "label", "box", "round", "status", "out_port", "finished_at", "metrics", "inbox", "from_flow",
             "send_gate", "found", "hidden", "gate", "why")


def ask(tail: str = "") -> bytes:
    url, token = os.environ.get("ANVIL_PATH_URL"), os.environ.get("ANVIL_JOB_TOKEN")
    if not url or not token:
        sys.exit("กล่องนี้ยังไม่ได้เปิดใช้ดูเส้นทาง: ใส่ piece-path ในเครื่องที่กล่องต้องการ (และเครื่องรับงานต้องเป็นรุ่นที่มีข้อ 222)")
    req = urllib.request.Request(url + tail, headers={"X-Anvil-Job-Token": token})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่ให้ข้อมูลเส้นทาง ({e.code}): {e.read(500).decode('utf-8', 'replace')}")


def lean(s: dict) -> dict:
    """สถานีหนึ่งสถานีแบบที่หน้าใช้: ไฟล์ที่สถานีนี้เพิ่ม (ไม่ซ้ำกับที่ได้รับมา) ไม่เอา log"""
    got = {it.get("sha256") for it in s.get("got_items") or []}
    out = {k: s[k] for k in STEP_KEYS if k in s}
    out["items"] = [it for it in s.get("items") or [] if it.get("sha256") not in got][:80]
    if s.get("file_items"):
        out["file_items"] = s["file_items"][:80]
    return out


def folder_note(f: Path, rel: tuple) -> bool:
    """ข้อมูลข้างชิ้นที่เครื่องรับงานทำเอง (_data-N.json ชั้นบนสุด หรือที่ติดลึกลงไปแต่มีแค่ {"folder"}) ไม่ใช่ไฟล์ของข่าว
    · แบบเดียวกับกติกานักเจาะและ w4_desk.py"""
    if not re.fullmatch(r"_data(-\d+b?)?\.json", f.name):
        return False
    if len(rel) == 1:
        return True
    try:
        d = json.loads(f.read_text(encoding="utf-8-sig"))
    except ValueError:
        return False
    return isinstance(d, dict) and set(d) == {"folder"}


def main(fetch=ask, in_dir: Path | None = None, out_dir: Path | None = None, made: datetime | None = None) -> list[Path]:
    in_dir = in_dir or Path(os.environ["ANVIL_IN"])
    out_dir = (out_dir or Path(os.environ["ANVIL_OUT"])) / OUT_PORT
    files = [f for f in sorted(in_dir.rglob("*")) if f.is_file()]
    q1s = [f for f in files if re.fullmatch(r"_QCครบ-[0-9a-f]{10}-.+\.json", f.name)]
    q2s = [f for f in files if re.fullmatch(r"_QC-[0-9a-f]{10}-.+\.json", f.name)]
    if len(q1s) != 1 or len(q2s) != 1:
        sys.exit(f"ต้องมี _QCครบ (จาก 8.1) และ _QC (จาก 8.2) อย่างละหนึ่งไฟล์ (เจอ {len(q1s)} และ {len(q2s)}) · ชิ้นนี้ไม่ได้ผ่าน 8.1 และ 8.2")
    q1 = json.loads(q1s[0].read_text(encoding="utf-8"))
    q2 = json.loads(q2s[0].read_text(encoding="utf-8"))
    nid, lane = q1["ข่าว"], q1["สาย"]
    if q2.get("ข่าว") != nid or q2.get("สาย") != lane:
        sys.exit(f"_QCครบ ({nid} {lane}) กับ _QC ({q2.get('ข่าว')} {q2.get('สาย')}) เป็นคนละข่าวหรือคนละสาย")
    got = json.loads(fetch())
    pieces = [p for p in got.get("pieces") or [] if not p.get("missing")]
    if not pieces:
        sys.exit("ไม่มีชิ้นงานที่อ่านเส้นทางได้ (ชิ้นที่ได้รับถูกลบไปแล้ว)")
    steps = pieces[0].get("steps") or []
    # ไฟล์ข้อความทุกไฟล์บนทาง + ไฟล์ที่ได้รับ (อ่านจากเครื่องก่อน ไม่ต้องขอ Server)
    local = {hashlib.sha256(f.read_bytes()).hexdigest(): f for f in files}
    shas = {}
    for s in steps:
        for it in (s.get("items") or []) + (s.get("got_items") or []) + (s.get("file_items") or []):
            if re.search(r"\.(md|json|txt)$", it.get("name") or "") and (it.get("size") or 0) <= TEXT_MAX and it.get("sha256"):
                shas[it["sha256"]] = True
    for sha, f in local.items():
        if f.suffix in (".md", ".json", ".txt") and f.stat().st_size <= TEXT_MAX:
            shas[sha] = True
    text = {}
    for sha in shas:
        if sha in local:
            text[sha] = local[sha].read_bytes().decode("utf-8", "replace")
            continue
        try:
            text[sha] = fetch(f"/files/{sha}").decode("utf-8", "replace")
        except SystemExit:
            text[sha] = None  # ไม่อยู่ในคลังแล้ว: หน้าบอกตอนเปิดไฟล์นั้น
    made = made or datetime.now(timezone.utc)
    stamp = (made + timedelta(hours=7)).strftime("%Y-%m-%dT%H:%M")
    L = {"สาย": lane, "ชื่อสาย": q1.get("ชื่อสาย"), "แพ็ก": q1.get("แพ็ก"), "พาดหัว": q1.get("พาดหัว"), "made": stamp,
         "qc1": q1, "qc2": q2, "article": q1["บทความ"]["sha256"], "steps": [lean(s) for s in steps]}
    data = {"news": nid, "flow": got.get("flow") or "", "made": stamp, "lanes": [L], "text": text}
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from qc_page import HTML as template
    score = q2.get("คะแนนรวม")
    title = f"QC {nid} · {q1.get('ชื่อสาย') or lane} · " + (f"{score}/25" if score is not None else "พักงาน")
    page = template.replace("__TITLE__", title.replace("&", "&amp;").replace("<", "&lt;")).replace(
        "__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    d = out_dir / nid
    for f in files:  # ไฟล์ที่ได้รับทุกไฟล์ ตรงทุกไบต์ ชื่อเดิม (ใต้โฟลเดอร์ของช่องรับ)
        rel = f.relative_to(in_dir).parts[1:] or (f.name,)
        if folder_note(f, rel):
            continue
        dest = d.joinpath(*rel)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dest)
    out = d / UNSAFE.sub("-", f"QC-{nid}-{lane}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print("ทำหน้า QC:", out.name, f"({len(page) / 1024:.0f} KB · ไฟล์ฝัง {sum(1 for v in text.values() if v is not None)})")
    return [out]


if __name__ == "__main__":
    main()
