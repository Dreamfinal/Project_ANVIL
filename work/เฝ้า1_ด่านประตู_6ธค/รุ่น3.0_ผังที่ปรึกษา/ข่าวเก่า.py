"""รวมใบข่าวที่เก็บใน work/ (ไม่ซ้ำ ไม่รวม 119) → ใช้ดูว่าโปรแกรมจัดทางกับข่าวที่ไม่เคยเห็นได้ไหม และนับย้อนหลัง"""
import hashlib
import re
from pathlib import Path

from อ่านข่าว import H, fields, load119

WORK = H.parents[1]


def load_old() -> list[dict]:
    seen = {x["รหัส"] for x in load119()}
    out = []
    for md in WORK.rglob("*.md"):
        if "ต้นทาง" not in md.name and "ข่าว" not in md.name:
            continue
        try:
            t = md.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            continue
        m = re.search(r"^- ลิงก์ต้นทาง:\s*<?(\S+?)>?\s*$", t, re.M)
        if not m or "## เนื้อข่าว" not in t:
            continue
        nid = hashlib.sha256(m.group(1).encode()).hexdigest()[:10]
        if nid in seen:
            continue
        seen.add(nid)
        f = fields(t)
        if f["หัว"] and f["เวลา"]:
            out.append({"เลข": nid, "รหัส": nid, "เว็บ": re.sub(r"^https?://(www\.)?|/.*", "", m.group(1)), **f})
    return sorted(out, key=lambda x: x["เวลา"])
