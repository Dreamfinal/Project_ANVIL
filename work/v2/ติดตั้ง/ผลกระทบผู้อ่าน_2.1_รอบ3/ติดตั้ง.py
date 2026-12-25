"""เฝ้า 2 · รอบ 3 คู่มือ 2.1 และ 2.2: ทุกส่วนของใบงานต้องบอกว่าผู้อ่านหลักอ่านแล้วได้อะไร (5 ธ.ค. 2569 บ่าย · คุณTop ตรวจรอบ 14:12: "ตัวเลขนั่นส่งผลกับคนอ่านอย่างไรอะ … ถ้ามันไม่ได้ประโยชน์อะไร … เขาจะไม่อ่านเลย") · ตัวเลขประกอบที่ผู้อ่านไม่ได้อะไร (เช่น 17.7 ล้านล้านถึงปี 2593) ห้ามเป็นคำถาม สิ่งที่ต้องตรวจ หรือทิศแตกกิ่ง · เดิม/ = ฉบับรอบ 2 ที่ใช้อยู่ · กติกาและแบบฟอร์มไม่เปลี่ยน
(ของเดิมของสคริปต์รอบ 2:) เฝ้า 2 · รอบ 2 คู่มือ 2.1 และ 2.2: ข่าวปฏิเสธข่าวลือตั้งคำถามจากเรื่องที่ถูกลือ (ถ้าเกิดจริง แค่ไหน) + คำถามหลักบอกกลไกและขนาดที่หาได้ (5 ธ.ค. 2569 บ่าย · คุณTop "ปรับอีก ไปให้สุด") · เดิม/ = ฉบับรอบ 1 ที่ใช้อยู่ · กติกาและแบบฟอร์มไม่เปลี่ยน
(ของเดิมของสคริปต์รอบ 1:) คู่มือ 2.1 และ 2.2: คำถามหลักต้องถามว่าข่าวกระทบผู้อ่านหลักอย่างไร + ปีเป็น พ.ศ. (5 ธ.ค. 2569)

คุณTop ตรวจ 2.1 รอบ 13:11 (ข่าว OPEC ปฏิเสธข่าวสมาชิกถอนตัว): คำถามหลักถามแค่ว่าคำปฏิเสธมีหลักฐานแค่ไหน + ดึงตัวเลข 17.7 ล้านล้าน
มาเป็นแก่น และเขียน "4 ธ.ค. 2026" คู่กับ "ปี 2593" · "นี่เป็นหัวใจเลยนะ" · "เริ่มเลย"
- 2.1, 2.2 คู่มือ: คำถามหลัก = เรื่องหลักกระทบผู้อ่านหลักอย่างไร ผ่านทางไหน · ข่าวคำพูด/คำปฏิเสธ · ตัวเลขประกอบ · ตัวอย่างข่าวคำปฏิเสธ · ปี พ.ศ.
- 2.1, 2.2 กติกา: บล็อกตรวจปี ค.ศ. (ตอบใหม่) เหมือนกันทุกตัวอักษร · แบบฟอร์มไม่เปลี่ยน · 2.4 QC ภาษาไม่เปลี่ยน

ใช้: python ติดตั้ง.py (ดูอย่างเดียว) · python ติดตั้ง.py --go
ทำ: เช็กว่า B_ตั้งประเด็น/ใหม่ กับกล่องในโรงงานยังเป็นฉบับ เดิม/ ทุกไบต์ → สำรอง Agent 2.1, 2.2 (สำรอง_Agent.json)
    → คัดลอก ใหม่/ ทับ B_ตั้งประเด็น/ใหม่ → ../ชื่อกลาง_ข่าวซ้ำ/อัปเดตกล่อง.py เฝ้า2 (สคริปต์นั้นเช็กรอบค้างและคนเปิดกล่องเอง)
ย้อนกลับ: python ย้อนกลับ.py [--go]  (อย่าใช้ อัปเดตกล่อง.py --คืน เพราะจะกลับไปฉบับ 4 ธ.ค. ก่อนมี 2.4 QC ภาษา)
"""
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
V2 = H.parents[1]
LIVE_DIR = V2 / "B_ตั้งประเด็น" / "ใหม่"
UPDATER = V2 / "ติดตั้ง" / "ชื่อกลาง_ข่าวซ้ำ" / "อัปเดตกล่อง.py"
API, F = "http://127.0.0.1:8790", "เฝ้า 2 ตั้งประเด็น"
QF = urllib.parse.quote(F)
BOXES = {"b_v2w2_21": "2.1 บก.กลุ่มผู้อ่าน", "b_v2w2_22": "2.2 บก.ตั้งประเด็น"}
BAK = H / "สำรอง_Agent.json"
GO = "--go" in sys.argv


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def get(p: str):
    with urllib.request.urlopen(API + p, timeout=60) as r:
        return json.loads(r.read())


def same_dir(a: Path, b: Path) -> list[str]:
    """ไฟล์ที่ต่างกันระหว่างสองโฟลเดอร์ของกล่อง (ชื่อไฟล์)"""
    names = {p.name for p in a.iterdir() if p.is_file()} | {p.name for p in b.iterdir() if p.is_file()}
    return sorted(n for n in names if not (a / n).is_file() or not (b / n).is_file()
                  or sha((a / n).read_bytes()) != sha((b / n).read_bytes()))


def live_matches(folder: Path, box: str) -> list[str]:
    """ไฟล์ของกล่องในโรงงานที่ไม่ตรงกับโฟลเดอร์"""
    x = get(f"/api/flows/{QF}/boxes/{box}")
    bad = [] if sha(x["agents_md"].encode()) == sha((folder / "AGENTS.md").read_text(encoding="utf-8").encode()) else ["AGENTS.md"]
    for f in x["files"]:
        name = f["what"].split(" ", 1)[1]
        if not (folder / name).is_file() or sha((folder / name).read_bytes()) != f["sha256"]:
            bad.append(name)
    return bad


def run(target: str, go: bool) -> None:
    """target = เดิม | ใหม่: คัดลอกโฟลเดอร์นั้นทับ B_ตั้งประเด็น/ใหม่ แล้วอัปกล่องในโรงงาน"""
    src = H / target
    stop = []
    for label in BOXES.values():
        d = same_dir(src / label, LIVE_DIR / label)
        print(f"{label}: {target}/ ต่างจาก B_ตั้งประเด็น/ใหม่ {d or 'ไม่มี'}")
    for box, label in BOXES.items():
        now_old, now_new = live_matches(H / "เดิม" / label, box), live_matches(H / "ใหม่" / label, box)
        state = "เดิม" if not now_old else "ใหม่" if not now_new else "ไม่ตรงทั้งสองฉบับ"
        print(f"{label} ในโรงงานตอนนี้: {state}")
        if state == "ไม่ตรงทั้งสองฉบับ":
            stop.append(f"{label} ในโรงงานถูกแก้ไปจากทั้งสองฉบับ ({', '.join(now_old)}) · ดูก่อน")
        if state == target:
            stop.append(f"{label} เป็นฉบับ {target} อยู่แล้ว")
    if stop:
        sys.exit("ไม่ทำ: " + " · ".join(stop))
    if not go:
        sys.exit(f"\nดูอย่างเดียว · ใส่ --go เพื่อเปลี่ยนเป็นฉบับ {target}")
    if not BAK.exists():
        lib = {a["id"]: a for a in get(f"/api/flows/{QF}/agents")["agents"]}
        ids = [get(f"/api/flows/{QF}/boxes/{b}")["agent"]["id"] for b in BOXES]
        req = urllib.request.Request(API + f"/api/flows/{QF}/agents/full", method="POST",
                                     data=json.dumps({"ids": ids}).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            full = json.loads(r.read())["agents"]
        BAK.write_text(json.dumps({"agents": full, "names": {a: lib.get(a, {}).get("name") for a in ids}},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        print("สำรอง Agent แล้ว:", BAK.name)
    for label in BOXES.values():
        for f in (x for x in (src / label).iterdir() if x.is_file()):
            shutil.copyfile(f, LIVE_DIR / label / f.name)
    print(f"คัดลอก {target}/ ทับ B_ตั้งประเด็น/ใหม่ แล้ว")
    p = subprocess.run([sys.executable, str(UPDATER), "เฝ้า2", "--go"], check=False)
    if p.returncode:
        sys.exit("อัปเดตกล่อง.py หยุด (ดูข้อความข้างบน) · B_ตั้งประเด็น/ใหม่ ถูกคัดลอกแล้ว ถ้าจะเลิก: python ย้อนกลับ.py --go")
    for box, label in BOXES.items():
        print(f"{label} ในโรงงานหลังอัป:", "ตรงฉบับ " + target if not live_matches(src / label, box) else "ยังไม่ตรง!")


if __name__ == "__main__":
    run("ใหม่", GO)
