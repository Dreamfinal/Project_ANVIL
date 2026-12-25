"""ขั้น 0 ของแผนป้ายข่าว (`../แผน_ป้ายข่าว.md`): ทำชุดสอบจากงานจริงของกล่อง 4.1 / 4.1ก (b_v2w1_41) ในเฝ้า 1

อ่านฐานข้อมูลอย่างเดียว ไม่แตะโรงงาน · คุณTop 5 ธ.ค. 2569 "ทำเลย 48ชมก็ได้"
- งานที่ทำเสร็จใน HOURS ชั่วโมงล่าสุด ที่บันทึกงานมีรายการข่าวที่ผ่านเช็กแล้ว (4.1 เดิม: "ข่าวที่ส่งต่อไปแล้วใน" · 4.1ก: "ข่าวที่ผ่านเช็กซ้ำไปแล้วใน")
- ต่อหนึ่งงาน: รหัสข่าว (sha256 ของลิงก์ 10 ตัว แบบกติกา) · เวลา · รายการที่ AI เห็นตอนนั้น (รหัส → บรรทัด) · คำตอบ (เรื่องเดียวกับ มีอะไรใหม่) · ทางที่ส่ง
- เฉลยของตัวดึง: งานที่ตอบ "เรื่องเดียวกับ X" (ซ้ำ หรือข่าวต่อเนื่อง) = คู่ที่ตัวดึงต้องดึง X มาให้ได้
- ไฟล์ข่าวของทุกรหัสที่เจอ (ทั้งข่าวของงาน และข่าวในรายการที่เป็นงานในช่วงนี้) เก็บที่ ข่าว/<รหัส>/ ไว้ให้ขั้น 2 ติดป้าย
ผล: ชุดสอบ.json
"""
import gzip
import hashlib
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gridfs import GridFSBucket
from pymongo import MongoClient

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
HOURS = 48
BOX = "b_v2w1_41"
HEADS = ("- ข่าวที่ส่งต่อไปแล้วใน", "- ข่าวที่ผ่านเช็กซ้ำไปแล้วใน")
cl = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)
fdb, gb = cl["anvil_f_06852e59"], GridFSBucket(cl["anvil"], "blobs")


def blob(sha: str) -> bytes:
    b = gb.open_download_stream_by_name(sha).read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


def files_of(j: dict) -> dict[str, bytes] | None:
    ids = [i for v in (j.get("inputs") or {}).values() for i in v]
    if len(ids) != 1:
        return None
    p = fdb.packets.find_one({"_id": ids[0]})
    if not p:
        return None
    out = {it["name"]: blob(it["sha256"]) for it in p.get("items") or []}
    if p.get("data") is not None:
        out["_data-1.json"] = json.dumps(p["data"], ensure_ascii=False, indent=2).encode("utf-8")
    return out


def code_of(files: dict[str, bytes]) -> tuple[str, str, str] | None:
    """(รหัส, ลิงก์, หัวข่าว) แบบที่กติกา 4.1 คิด: ช่อง url ที่ติดชิ้นงาน ไม่มีก็บรรทัด "- ลิงก์ต้นทาง:" ในใบข่าว"""
    vals = {}
    if "_data-1.json" in files:
        d = json.loads(files["_data-1.json"])
        vals = d.get("values") or {} if isinstance(d, dict) else {}
    link = str(vals.get("url") or "").strip()
    if not link:
        for name, b in files.items():
            if name.endswith(".md"):
                m = re.search(r"^- ลิงก์ต้นทาง:\s*(\S+)", b.decode("utf-8", "replace"), re.M)
                if m:
                    link = m.group(1).strip("<>")
                    break
    if not re.fullmatch(r"https?://\S+", link):
        return None
    return hashlib.sha256(link.encode("utf-8")).hexdigest()[:10], link, str(vals.get("title") or "")


cases, news = [], {}
since = datetime.now(timezone.utc) - timedelta(hours=HOURS)
skipped = {"ไม่มีบันทึก": 0, "ไม่มีรายการ/คำตอบ": 0, "ไม่มีลิงก์": 0}
for j in fdb.jobs.find({"box": BOX, "status": "DONE", "created_at": {"$gte": since}}).sort("created_at", 1):
    if not j.get("logs"):
        skipped["ไม่มีบันทึก"] += 1
        continue
    log = blob(j["logs"][-1]["sha256"]).decode("utf-8", "replace")
    lines = log.splitlines()
    k = next((i for i, ln in enumerate(lines) if ln.startswith(HEADS)), None)
    ans = [ln for ln in lines if ln.startswith('{"record"')]
    sent = re.search(r"ส่งจริง (\S+)", log)
    if k is None or not ans:
        skipped["ไม่มีรายการ/คำตอบ"] += 1
        continue
    recent = {}
    for ln in lines[k + 1:]:
        m = re.match(r"^  ([0-9a-f]{10}): (.*)$", ln)
        if not m:
            break
        recent[m.group(1)] = m.group(2)
    files = files_of(j)
    c = code_of(files) if files else None
    if not c:
        skipped["ไม่มีลิงก์"] += 1
        continue
    code, link, title = c
    rec = json.loads(ans[-1])["record"]
    news.setdefault(code, files)
    cases.append({"job": j["_id"], "at": j["created_at"].astimezone(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M"),
                  "code": code, "title": title, "link": link, "recent": recent,
                  "same": rec.get("เรื่องเดียวกับ", ""), "new": rec.get("มีอะไรใหม่", ""),
                  "events": rec.get("เหตุการณ์ในข่าว"), "summary": rec.get("เรื่องโดยย่อ"),
                  "port": sent.group(1) if sent else None, "desk": "4.1ก" if lines[k].startswith(HEADS[1]) else "4.1 เดิม"})

for code, files in news.items():
    d = H / "ข่าว" / code
    d.mkdir(parents=True, exist_ok=True)
    for name, b in files.items():
        (d / Path(name).name).write_bytes(b)
pairs = [c for c in cases if c["same"]]
missing = sorted({c["same"] for c in pairs if c["same"] not in news})
(H / "ชุดสอบ.json").write_text(json.dumps({"cases": cases, "pairs": [{"job": c["job"], "code": c["code"], "same": c["same"],
                                                                    "dup": not c["new"], "title": c["title"]} for c in pairs],
                                          "same_without_file": missing}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"งาน {len(cases)} · ข้าม {skipped} · ข่าวมีไฟล์ {len(news)} รหัส")
print(f"คู่ (ตอบเรื่องเดียวกับ) {len(pairs)}: ซ้ำ {sum(1 for c in pairs if not c['new'])} · ต่อเนื่อง {sum(1 for c in pairs if c['new'])}")
print(f"คู่ที่ข่าวเดิมไม่มีไฟล์ในช่วงนี้: {len(missing)}")
for c in pairs:
    print(f"  {c['at']} {c['desk']} {c['code']} → {c['same']} {'ซ้ำ' if not c['new'] else 'ต่อเนื่อง'} · {c['title'][:60]}")
