"""เพิ่ม 25 เว็บในเฝ้า 1 (คุณTop 18 ธ.ค. 2569 "ทำตามแผนทั้งหมด") · สร้างไฟล์ของกล่อง ไม่แตะโรงงาน
ที่มา: ข้อเสนอของทีม (Rex ตามคำสั่งคุณBig) ใน ข้อเสนอ/ · สคริปต์รายเว็บ 50 ไฟล์ใช้ตามข้อเสนอทุกไบต์
  - ตรวจแล้ว 18 ธ.ค.: นอกช่วง "ของเว็บนี้" เหมือนแม่แบบ BBC ของกรุ๊ป 11 ทุกบรรทัด
ผล:
  - กล่อง/รายชื่อ/ กล่อง/ใบข่าว/ = ไฟล์ของกล่อง 10.1 / 10.4 (กรุ๊ป 10 รวมทุกเว็บ) ครบ 35 เว็บ
    - สคริปต์ 10 เว็บเดิมเอาจาก เดิม/ = กล่อง 10.1 / 10.4 ก่อนใส่ (เก็บจาก v2 18 ธ.ค. · ตรงกับ Dev ก่อนใส่ทุกไบต์ ตามสำรอง_Dev.json)
    - ตัวรวม (ดูรายชื่อรวม.py / ทำใบข่าวรวม.py) สร้างจากแม่แบบของกรุ๊ป 10 (../เฝ้า1_กรุ๊ปรวมทุกเว็บ_15ธค/แม่แบบ/) เติมชื่อเว็บและโดเมน
  - SITES = {ชื่อเว็บ: {"num", "list": ไบต์, "card": ไบต์, "hosts"}} ของ 25 เว็บใหม่ (num = เลขกรุ๊ปในข้อเสนอ · คุณTop ให้ใส่กรุ๊ป 10 อย่างเดียว ไม่แยกกรุ๊ป)
python สร้างไฟล์.py"""
import hashlib
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
SIDES = {"Dev": "เฝ้า 1 เฝ้าคู่แข่ง Dev", "v2": "เฝ้า 1 เฝ้าคู่แข่ง v2"}
TEMPLATE = H.parent / "เฝ้า1_กรุ๊ปรวมทุกเว็บ_15ธค" / "แม่แบบ"
PROPOSAL = H / "ข้อเสนอ" / "build-per-group"
LIST_BOX, CARD_BOX = "b_all_p85y4w63d", "b_all_xu84tk63d"  # 10.1 / 10.4 (รหัสเดียวกันทั้ง Dev และ v2)
OFF = {"Morningstar"}  # เริ่มเป็น "ปิด" ใน Note เว็บที่เปิด: โดนหน้าตรวจบอทเมื่อเปิดถี่ (ข้อเสนอ หัวข้อ 7 ข้อ 1)


def get(p):
    with urllib.request.urlopen(API + p, timeout=60) as r:
        return r.read()


def live(side):
    """สคริปต์ของกล่อง 10.1 / 10.4 ที่ใช้อยู่ตอนนี้ → {"รายชื่อ": {ชื่อไฟล์: ไบต์}, "ใบข่าว": {…}}"""
    by = {n["id"]: n for n in json.loads(get(f"/api/flows/{urllib.parse.quote(SIDES[side])}"))["nodes"]}
    out = {}
    for kind, box in (("รายชื่อ", LIST_BOX), ("ใบข่าว", CARD_BOX)):
        out[kind] = {}
        for s in by[box]["executor"]["scripts"]:
            b = get(f"/api/blobs/{s['sha256']}")
            assert hashlib.sha256(b).hexdigest() == s["sha256"]
            out[kind][s["name"]] = b
    return out


def proposal():
    """25 เว็บจากข้อเสนอ เรียงตามเลขกรุ๊ป · ชื่อเว็บในไฟล์ต้องตรงกับชื่อโฟลเดอร์"""
    sites = {}
    for g in sorted(PROPOSAL.iterdir(), key=lambda p: int(re.match(r"กรุ๊ป (\d+)", p.name).group(1))):
        num, name = re.fullmatch(r"กรุ๊ป (\d+) · เฝ้าคู่แข่ง (.+)", g.name).groups()
        lst = (g / f"{num}.1 ดูรายชื่อข่าว {name}" / "scripts" / f"ดูรายชื่อ {name}.py").read_bytes().replace(b"\r\n", b"\n")  # ข้อเสนอเป็น CRLF · ของในโรงงานเป็น LF
        card = (g / f"{num}.4 ทำใบข่าว {name}" / "scripts" / f"ทำใบข่าว {name}.py").read_bytes().replace(b"\r\n", b"\n")
        for b in (lst, card):
            t = b.decode("utf-8").replace("\r\n", "\n")
            assert re.search(r'^SLUG, NAME = "[a-z0-9]+", "' + re.escape(name) + '"$', t, re.M), (name, "NAME ไม่ตรงชื่อโฟลเดอร์")
            compile(t, name, "exec")
        hosts = json.loads(re.search(r"^HOSTS = (\[.*\])\r?$", card.decode("utf-8"), re.M).group(1))
        sites[name] = {"num": int(num), "list": lst, "card": card, "hosts": hosts}
    assert [s["num"] for s in sites.values()] == list(range(20, 45)), "ต้องเป็นกรุ๊ป 20–44 ครบ"
    return sites


# แก้จากข้อเสนอ (ของเฉพาะจุด · ลองกับเว็บจริง 18 ธ.ค.): หน้าในหมวด Latest-Energy-News ของ OilPrice ใส่เนื้อข่าวใน id="news-content"
# ไม่ใช่ "article-content" (ข่าวในฟีดราว 6 ใน 15 ข่าว ลงพักงานเพราะได้เนื้อ 0 บรรทัด) · ให้รับทั้งสองชื่อ
PATCH = {"OilPrice.com": ('ROOT = lambda tag, a: a.get("id") == "article-content"',
                          'ROOT = lambda tag, a: a.get("id") in ("article-content", "news-content")')}
SITES = proposal()
for _name, (_old, _new) in PATCH.items():
    _t = SITES[_name]["card"].decode("utf-8")
    assert _t.count(_old) == 1, (_name, "ข้อเสนอเปลี่ยนไปแล้ว ดูจุดแก้ใหม่")
    SITES[_name]["card"] = _t.replace(_old, _new).encode("utf-8")


def build():
    """ไฟล์ของกล่อง 10.1 / 10.4 ครบ 35 เว็บ → กล่อง/ · คืน {"รายชื่อ": {…}, "ใบข่าว": {…}}"""
    now = {k: {p.name: p.read_bytes() for p in (H / "เดิม" / k).glob("*.py")} for k in ("รายชื่อ", "ใบข่าว")}
    old_sites = eval(re.search(r"^SITES = (\[.*\])$", now["รายชื่อ"]["ดูรายชื่อรวม.py"].decode("utf-8"), re.M).group(1))
    old_hosts = eval(re.search(r"^HOSTS = (\{.*\})$", now["ใบข่าว"]["ทำใบข่าวรวม.py"].decode("utf-8"), re.M).group(1))
    assert not set(SITES) & set(old_sites), "ชื่อเว็บซ้ำกับเว็บเดิม"
    hosts = dict(old_hosts)
    for name, s in SITES.items():
        for h in s["hosts"]:
            assert h not in hosts, f"โดเมน {h} มีอยู่แล้ว ({hosts[h]})"
            hosts[h] = name
    out = {"รายชื่อ": {}, "ใบข่าว": {}}
    for kind, f, key, val in (("รายชื่อ", "ดูรายชื่อรวม.py", "SITES", old_sites + list(SITES)), ("ใบข่าว", "ทำใบข่าวรวม.py", "HOSTS", hosts)):
        t = (TEMPLATE / f).read_text(encoding="utf-8").replace(f"#{{{key}}}#", f"{key} = {val!r}")
        compile(t, f, "exec")
        out[kind][f] = t.encode("utf-8")
        out[kind].update({k: v for k, v in now[kind].items() if k != f})  # 10 เว็บเดิม ทุกไบต์
    for name, s in SITES.items():
        out["รายชื่อ"][f"ดูรายชื่อ {name}.py"] = s["list"]
        out["ใบข่าว"][f"ทำใบข่าว {name}.py"] = s["card"]
    for kind, files in out.items():
        d = H / "กล่อง" / kind
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.py"):
            old.unlink()
        for name, b in files.items():
            (d / name).write_bytes(b)
    return out


def note_lines():
    """บรรทัดที่เติมท้าย Note "เว็บที่เปิด" """
    return "".join(f"{n}: {'ปิด' if n in OFF else 'ทั้งหมด'}\n" for n in SITES)


if __name__ == "__main__":
    for k, v in build().items():
        print(k, len(v), "ไฟล์")
    print(note_lines())
