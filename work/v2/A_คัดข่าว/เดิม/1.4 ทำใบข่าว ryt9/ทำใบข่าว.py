"""ทำใบข่าว ryt9: ข่าวหนึ่งข่าวที่ได้คิว (ลิงก์ หัวข้อ หมวด เวลา ที่ติดมากับชิ้นงาน) → เปิดหน้าข่าวนั้นหน้าเดียว ครั้งเดียว
แล้วคัดเนื้อข่าวตามต้นฉบับทุกย่อหน้าต่อท้ายไฟล์ข่าว 4 ช่องแบบกรุ๊ปเฝ้าคู่แข่งเดิม · ไม่ใช้ AI

ทำไมต้องคัดเนื้อข่าวมาให้: เครื่องมือเว็บของ Codex ในเฝ้า 2 (บก.กลุ่มผู้อ่าน) เปิดหน้าข่าว ryt9 ที่เพิ่งออกไม่ได้
("เข้าถึง URL ไม่ได้") ทั้งที่เว็บเปิดให้ทุกคน (robots.txt อนุญาตทั้งหมด) · เฝ้า 2 ยังลองเปิดลิงก์เองก่อน
แล้วใช้หัวข้อ "เนื้อข่าว" ในไฟล์นี้เมื่อเปิดไม่ได้"""
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

IN = Path(os.environ.get("ANVIL_IN", "in")) / "ข่าว"
OUT = Path(os.environ.get("ANVIL_OUT", "out"))
news, park = OUT / "ข่าว", OUT / "พักงาน"
news.mkdir(parents=True, exist_ok=True)
park.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml", "Accept-Language": "th,en;q=0.8"}


def clean(s):
    return " ".join(str(s or "").split()) or "ไม่พบข้อมูล"


def text(s):
    """HTML → plain text in one line: tags out (a linked word stays in its sentence), entities decoded."""
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").split())


def read(url):
    """The article page: (title, category, time, sender, paragraphs, tags) or a reason it could not be read."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=30) as r:
            page = r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return f"เว็บตอบรหัส HTTP {e.code}"
    except Exception as e:  # noqa: BLE001 - network down, timeout …: say what happened, no retry
        return f"เปิดหน้าข่าวไม่ได้ ({type(e).__name__}: {e})"
    h1 = re.search(r'<h1[^>]*class="title"[^>]*>(.*?)</h1>', page, re.S)
    dt = re.search(r'<p class="date-time">(.*?)</p>', page, re.S)
    body = re.search(r'<div class="content"><!-- body text -->(.*?)<hr\s*/?>', page, re.S)
    if not body:
        return f"เปิดหน้าได้ ({len(page)} ตัวอักษร) แต่หาเนื้อข่าวในหน้าไม่เจอ หน้าเว็บอาจเปลี่ยนแบบ"
    paras = []
    for m in re.finditer(r"<p\b[^>]*>(.*?)</p>|<figcaption\b[^>]*>(.*?)</figcaption>", body.group(1), re.S):
        t = text(m.group(1) if m.group(1) is not None else m.group(2))
        if t:
            paras.append(t if m.group(1) is not None else f"(คำบรรยายภาพ: {t})")
    if not paras:
        return "เปิดหน้าได้ แต่ไม่มีย่อหน้าเนื้อข่าว"
    cat = when = sender = ""
    if dt:
        a = re.search(r"<strong>(.*?)</strong>", dt.group(1), re.S)
        cat = text(a.group(1)) if a else ""
        rest = text(re.sub(r"<strong>.*?</strong>", "", dt.group(1), flags=re.S))
        when, _, sender = (x.strip() for x in rest.partition("—"))
    tags = [text(t) for t in re.findall(r'<a class="tag is-light[^"]*"[^>]*>(.*?)</a>', page[body.end():], re.S)]
    return text(h1.group(1)) if h1 else "", cat, when, sender, paras, tags


for f in sorted(IN.rglob("_data*.json")):
    d = json.loads(f.read_text(encoding="utf-8-sig"))
    v = d.get("values") if isinstance(d.get("values"), dict) else d
    url = str(v.get("url") or "").strip()
    m = re.fullmatch(r"https://www\.ryt9\.com/s/iq/(\d+)", url)
    if not m:
        (park / f"ryt9-ลิงก์ใช้ไม่ได้-{f.stem}.md").write_text(
            f"# พักงาน — ทำใบข่าว ryt9\n\n- เหตุผล: ลิงก์ข่าวไม่ใช่แบบ https://www.ryt9.com/s/iq/<เลขข่าว>\n- ลิงก์ที่ได้: {url or 'ไม่มี'}\n",
            encoding="utf-8")
        continue
    got = read(url)
    if isinstance(got, str):
        (park / f"ryt9-{m.group(1)}-อ่านไม่ได้.md").write_text(
            f"# พักงาน — ทำใบข่าว ryt9\n\n- หัวข้อข่าว: {clean(v.get('title'))}\n- ลิงก์ต้นทาง: <{url}>\n- เหตุผล: {got}\n",
            encoding="utf-8")
        continue
    title, cat, when, sender, paras, tags = got
    title = clean(title or v.get("title"))
    name = f"ryt9-{m.group(1)}.md"
    (news / name).write_text(
        f"# RYT9 — {title}\n\n"
        f"- หัวข้อข่าว: {title}\n"
        f"- หมวดหมู่: {clean(cat or v.get('หมวด'))}\n"
        f"- ลิงก์ต้นทาง: <{url}>\n"
        f"- เวลา: {clean(when or v.get('เวลา'))} (เวลาตามหน้าข่าว ไม่ระบุเขตเวลา)\n"
        f"- ผู้ส่ง: {clean(sender)}\n"
        f"- แท็ก: {', '.join(tags) or 'ไม่พบข้อมูล'}\n\n"
        f"## เนื้อข่าว\n\n"
        f"คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม ทุกย่อหน้าตามลำดับเดิม ไม่ย่อ ไม่เรียบเรียงใหม่\n\n"
        + "\n\n".join(paras) + "\n",
        encoding="utf-8")
    (news / f"{name}.values.json").write_text(json.dumps({"url": url, "title": title}, ensure_ascii=False), encoding="utf-8")
