"""สร้างไฟล์ของกล่อง 10.1 และ 10.4 → กล่อง/รายชื่อ/ กับ กล่อง/ใบข่าว/ : สคริปต์รายเว็บเอามาจากกรุ๊ปรายเว็บที่ใช้จริงในเฝ้า 1 ตอนนี้
(เปลี่ยนแค่ชื่อไฟล์ของ ryt9 ให้เข้าชุด เนื้อในเหมือนเดิมทุกไบต์) + ตัวรวมจาก แม่แบบ/ · ซ่อมเว็บไหนในกรุ๊ปรายเว็บแล้ว รันไฟล์นี้กับ วางกรุ๊ป.py --อัปเดต"""
import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

H = Path(__file__).resolve().parent
API, QF = "http://127.0.0.1:8790", urllib.parse.quote("เฝ้า 1 เฝ้าคู่แข่ง")
sys.path.insert(0, str(H.parent / "เฝ้า1_กรุ๊ปรายเว็บ_14ธค"))
LIST, CARD = "b_p85y4w63d", "b_xu84tk63d"
NUM = {"ryt9": None, "BBC": 11, "CNA": 12, "CNBC": 13, "Daily Upside": 14, "Guardian": 15, "Kitco": 16, "Straits Times": 17, "Yahoo Finance": 18, "CoinDesk": 19}
HOSTS = {"ryt9.com": "ryt9", "bbc.co.uk": "BBC", "bbc.com": "BBC", "channelnewsasia.com": "CNA", "cnbc.com": "CNBC", "thedailyupside.com": "Daily Upside",
         "theguardian.com": "Guardian", "kitco.com": "Kitco", "straitstimes.com": "Straits Times", "finance.yahoo.com": "Yahoo Finance", "coindesk.com": "CoinDesk"}


def get(p):
    with urllib.request.urlopen(API + p, timeout=60) as r:
        return r.read()


def build():
    """{กล่อง: {ชื่อไฟล์: bytes}}"""
    by = {n["id"]: n for n in json.loads(get(f"/api/flows/{QF}"))["nodes"]}
    out = {"รายชื่อ": {}, "ใบข่าว": {}}
    for site, num in NUM.items():
        for kind, base, word in (("รายชื่อ", LIST, "ดูรายชื่อ"), ("ใบข่าว", CARD, "ทำใบข่าว")):
            ex = by[base if num is None else f"b_s{num}_{base[2:]}"]["executor"]
            ref = next(s for s in ex["scripts"] if s["name"] == ex["main"])
            b = get(f"/api/blobs/{ref['sha256']}")
            assert hashlib.sha256(b).hexdigest() == ref["sha256"] and len(ex["scripts"]) == 1
            out[kind][f"{word} {site}.py"] = b
    for site, host in ((s, h) for h, s in HOSTS.items() if s != "ryt9"):  # โดเมนต้องตรงกับที่สคริปต์รายเว็บรับ
        assert f"'{host}'".encode() in out["ใบข่าว"][f"ทำใบข่าว {site}.py"], (site, host)
    for kind, f, key, val in (("รายชื่อ", "ดูรายชื่อรวม.py", "SITES", list(NUM)), ("ใบข่าว", "ทำใบข่าวรวม.py", "HOSTS", HOSTS)):
        t = (H / "แม่แบบ" / f).read_text(encoding="utf-8").replace(f"#{{{key}}}#", f"{key} = {val!r}")
        compile(t, f, "exec")
        out[kind] = {f: t.encode("utf-8"), **out[kind]}
    for kind, files in out.items():
        d = H / "กล่อง" / kind
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.py"):
            old.unlink()
        for name, b in files.items():
            (d / name).write_bytes(b)
    return out


NOTE_PICK = """# เว็บที่เปิด

> กรุ๊ป 10 · เฝ้าคู่แข่ง รวมทุกเว็บ อ่าน Note นี้ทุกครั้งที่กดอัปเดตรายชื่อ (กล่อง 10.1) · แก้แล้วต้องกดอัปเดตรายชื่อใหม่ถึงมีผล
> หลังเครื่องหมาย : ใส่ได้ 3 แบบ
> · ทั้งหมด = ทุกข่าวของวันนี้และเมื่อวาน
> · ตัวเลข เช่น 10 = เอาเฉพาะ 10 ข่าวใหม่สุดของวันนี้และเมื่อวาน
> · ปิด = ไม่ดูเว็บนี้ (ลบบรรทัดทิ้ง = ปิดเหมือนกัน)
> เขียนคำอธิบายเพิ่มได้ ให้ขึ้นต้นบรรทัดด้วย > · ชื่อเว็บหรือค่าที่พิมพ์ผิด กล่องจะหยุดและบอกว่าบรรทัดไหน ไม่เดาเอง

""" + "".join(f"{s}: ทั้งหมด\n" for s in NUM)

if __name__ == "__main__":
    for k, v in build().items():
        print(k, len(v), "ไฟล์", list(v))
