"""ทำใบข่าวรวมทุกเว็บ: ดูจากลิงก์ว่าเป็นข่าวของเว็บไหน แล้วสั่งสคริปต์ทำใบข่าวของเว็บนั้น (ไฟล์ "ทำใบข่าว <เว็บ>.py" ชุดเดียวกับ
กรุ๊ปรายเว็บ ไม่ได้แก้เนื้อใน ใบข่าวจึงเหมือนเดิมทุกตัวอักษร) · ไม่ใช้ AI · ลิงก์ของเว็บที่ไม่รู้จัก = พักงาน
เว็บไหนหน้าเปลี่ยนแบบ ซ่อมที่ไฟล์ของเว็บนั้นไฟล์เดียว เว็บอื่นไม่กระทบ

ไฟล์นี้สร้างจาก work/เฝ้า1_กรุ๊ปรวมทุกเว็บ_15ธค/แม่แบบ/"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

HOSTS = {'ryt9.com': 'ryt9', 'bbc.co.uk': 'BBC', 'bbc.com': 'BBC', 'channelnewsasia.com': 'CNA', 'cnbc.com': 'CNBC', 'thedailyupside.com': 'Daily Upside', 'theguardian.com': 'Guardian', 'kitco.com': 'Kitco', 'straitstimes.com': 'Straits Times', 'finance.yahoo.com': 'Yahoo Finance', 'coindesk.com': 'CoinDesk', 'fxstreet.com': 'FXStreet', 'investinglive.com': 'investingLive', 'financemagnates.com': 'Finance Magnates', 'mining.com': 'Mining.com', 'oilprice.com': 'OilPrice.com', 'rigzone.com': 'Rigzone', 'gold.org': 'Gold.org', 'business-standard.com': 'Business Standard', 'livemint.com': 'LiveMint', 'morningstar.com': 'Morningstar', 'kiplinger.com': 'Kiplinger', 'nationthailand.com': 'The Nation TH', 'thansettakij.com': 'ฐานเศรษฐกิจ', 'bangkokbiznews.com': 'กรุงเทพธุรกิจ', 'dw.com': 'DW', 'euronews.com': 'Euronews', 'foxbusiness.com': 'Fox Business', 'aljazeera.com': 'Al Jazeera', 'cointelegraph.com': 'Cointelegraph', 'decrypt.co': 'Decrypt', 'bitcoinmagazine.com': 'Bitcoin Magazine', 'theblock.co': 'The Block', 'cryptoslate.com': 'CryptoSlate', 'cryptonews.com': 'CryptoNews', 'siamblockchain.com': 'Siam Blockchain'}
TOOLS = Path(__file__).resolve().parent
IN, OUT = Path(os.environ.get("ANVIL_IN", "in")).resolve() / "ข่าว", Path(os.environ.get("ANVIL_OUT", "out")).resolve()

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


def main():
    pieces = sorted(IN.rglob("_data*.json"))
    if not pieces:
        raise SystemExit("ไม่มีข่าวเข้า (ไม่พบ _data*.json ใน in/ข่าว)")
    for k, f in enumerate(pieces):
        d = json.loads(f.read_text(encoding="utf-8-sig"))
        v = d.get("values") if isinstance(d.get("values"), dict) else d
        url = str(v.get("url") or "").strip()
        site = HOSTS.get(re.sub(r"^www\.", "", urlsplit(url).netloc.lower()))
        if site is None:
            (OUT / "พักงาน").mkdir(parents=True, exist_ok=True)
            (OUT / "พักงาน" / f"ไม่รู้จักเว็บ-{k + 1}.md").write_text(
                f"# พักงาน — ทำใบข่าวรวมทุกเว็บ\n\n- หัวข้อข่าว: {v.get('title') or 'ไม่พบข้อมูล'}\n- ลิงก์ต้นทาง: <{url or 'ไม่มี'}>\n"
                f"- เหตุผล: ลิงก์ไม่ใช่ของเว็บในกล่องนี้ ({', '.join(sorted(set(HOSTS.values())))})\n", encoding="utf-8")
            print(f"ไม่รู้จักเว็บ: {url[:120]} → พักงาน")
            continue
        with tempfile.TemporaryDirectory(prefix="anvil-card-", ignore_cleanup_errors=True) as t:  # this piece alone
            (Path(t) / "ข่าว").mkdir()
            shutil.copyfile(f, Path(t) / "ข่าว" / f.name)
            r = subprocess.run([sys.executable, "-X", "utf8", str(TOOLS / f"ทำใบข่าว {site}.py")], env={**os.environ, "ANVIL_IN": t, "ANVIL_OUT": str(OUT)},
                               capture_output=True)
        print((r.stdout + r.stderr).decode("utf-8", "replace").strip())
        if r.returncode:
            raise SystemExit(f"สคริปต์ทำใบข่าวของ {site} พัง (รหัส {r.returncode}) · {url}")


if __name__ == "__main__":
    main()
