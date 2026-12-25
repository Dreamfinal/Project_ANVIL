"""อ่าน ข่าว119.md เป็นรายการข่าว (เลขนับจาก 1) · ย่อหน้า = บรรทัดที่ไม่ว่างของเนื้อข่าว"""
import re
from datetime import datetime
from pathlib import Path

H = Path(__file__).resolve().parent
F119 = H.parent / "รุ่น2.9" / "รอบจริง12ธค" / "ที่ปรึกษาเลือกข่าว" / "ข่าว119.md"
HEAD = re.compile(r"^## ข่าวที่ (\d+) · รหัส ([0-9a-f]{10})\s*$", re.M)


def fields(md: str) -> dict:
    """ใบข่าวหนึ่งใบ (รูปเดียวกับ ข่าวต้นทาง-<รหัส>.md) → หัวข่าว หมวด เวลา แท็ก ย่อหน้า"""
    def f(k):
        m = re.search(rf"^- {re.escape(k)}:[ \t]*(.*)$", md, re.M)
        return m.group(1).strip() if m else ""
    body = md.split("## เนื้อข่าว", 1)[1] if "## เนื้อข่าว" in md else ""
    paras = [ln.strip() for ln in body.splitlines() if ln.strip() and ln.strip() != "---" and not ln.startswith("คัดจากหน้าข่าวตามลิงก์")]
    t = re.sub(r"\s*\(.*$", "", f("เวลา"))
    try:
        at = datetime.strptime(t, "%A %B %d, %Y %H:%M")
    except ValueError:
        at = None
    return {"หัว": f("หัวข้อข่าว"), "หมวด": f("หมวดหมู่"), "เวลา": at, "แท็ก": f("แท็ก"), "ย่อหน้า": paras}


def load119() -> list[dict]:
    t = F119.read_text(encoding="utf-8")
    ms = list(HEAD.finditer(t))
    return [{"เลข": int(m.group(1)), "รหัส": m.group(2), **fields(t[m.end():(ms[i + 1].start() if i + 1 < len(ms) else len(t))])} for i, m in enumerate(ms)]
