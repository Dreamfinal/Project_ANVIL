"""โรงงานอัพขึ้นเว็บ · ยิงขึ้นเว็บ: one checked piece (the .md and its .webp pictures) to the website's import API of its
lane, and the server's answer written down as it came.

How the site signs in (the web team's answer, 26 Nov 2026, after the first try got 401 with HTTP Basic):
- POST /api/admin/login with JSON {"username", "password", "remember": true} → 200 {"ok": true, ...} and the cookie
  wcb_admin; every import then carries "Cookie: wcb_admin=<token>"
- a login refused (401 "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง") or held (429) stops the piece at once: never try again
  (more than 10 wrong in 5 minutes holds the account) · the web team says to tell คุณB
- no Origin / Sec-Fetch-Site header (the site turns back cross-site requests); urllib sends neither
- the import form: field md = the .md, field images = each picture (.webp, at most 200 KB); the same slug again
  updates the story · a story that passes goes on the website at once

- the lane is the box's way-in port ("รับไฟล์ · ข่าว"), as in web_check.py
- user factory01 · the password is read from the file below on the machine that runs the box (owner: "password
  ให้นายเปิดไฟล์ของนายที่ต้องใส่พาสเวิสมา ฉันจะใส่เอง"); the password and the cookie are never written anywhere ·
  a machine without the file holds the piece with that reason, it never guesses
- the box signs in fresh for each piece (a cookie lives 7 days, but one per piece leaves nothing to keep safe)
- 2xx → "ขึ้นเว็บแล้ว" (the files + ผลจากเว็บ.json) · anything else → "ยิงไม่ผ่าน" (the same + the answer, and
  เหตุที่ยิงไม่ผ่าน.txt: one Thai line saying why and what to do, like 1.3's เหตุที่พัก.txt · owner 26 Nov 2026:
  "มันไม่บอกเหตุผลอะ ว่าทำไมถึงยิงไม่เข้า" when the reason sat only inside the JSON)
"""
import json
import shutil
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from http.cookies import SimpleCookie
from pathlib import Path

SITE = "https://worldclassbroker.com"
LOGIN = SITE + "/api/admin/login"
URLS = {
    "ข่าว": SITE + "/api/news/import",
    "รีวิวโบรกเกอร์ฟอเรค": SITE + "/api/import/apply",
    "รีวิวโบรกเกอร์หุ้น": SITE + "/api/import/apply",
    "รีวิวโบรกเกอร์คริปโต": SITE + "/api/import/apply",
    "บทความวิเคราะห์": SITE + "/api/analysis/import",
    "บทความทั่วไป": SITE + "/api/articles/import",
}
USER = "factory01"
KEY_FILE = Path(r"C:\Users\win11\Desktop\ANVIL\data\web-news-key.json")
COOKIE = "wcb_admin"
MAX_PICTURE = 200 * 1024
TIMEOUT = 60
HEADERS = {"Accept": "application/json", "User-Agent": "ANVIL-web-upload/2"}


class Held(Exception):
    """the piece cannot be sent: the reason goes into ผลจากเว็บ.json as the answer"""


def password():
    if not KEY_FILE.is_file():
        raise Held(f"เครื่องนี้ไม่มีไฟล์รหัสผ่าน ({KEY_FILE}) · ให้กล่องนี้รันที่เครื่องของคุณTop")
    p = json.loads(KEY_FILE.read_text(encoding="utf-8-sig")).get("password")
    if not isinstance(p, str) or not p.strip():
        raise Held("ไฟล์รหัสผ่านไม่มีช่อง password")
    return p.strip()


def send(req):
    """(status, body text, response headers) for 2xx and HTTP errors alike"""
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(20000).decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(20000).decode("utf-8", "replace"), e.headers


def login(record):
    """the wcb_admin token · the login's status and body go into the record (they hold no secret)"""
    body = json.dumps({"username": USER, "password": password(), "remember": True}).encode("utf-8")
    status, text, headers = send(urllib.request.Request(
        LOGIN, data=body, method="POST", headers={**HEADERS, "Content-Type": "application/json"}))
    record["login"] = {"status": status, "answer": text}
    token = None
    for line in headers.get_all("Set-Cookie") or []:
        jar = SimpleCookie()
        jar.load(line)
        if COOKIE in jar:
            token = jar[COOKIE].value
    if status == 401:
        raise Held("เข้าสู่ระบบไม่ผ่าน (ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง) · หยุด ไม่ลองซ้ำ · แจ้งคุณB ทีมเว็บ")
    if status == 429:
        raise Held("เว็บพักการเข้าสู่ระบบชั่วคราว (429) · หยุด ไม่ลองซ้ำ · รอแล้วค่อยยิงใหม่")
    if not 200 <= status < 300 or not token:
        raise Held(f"เข้าสู่ระบบไม่สำเร็จ (HTTP {status}{'' if token else ' · ไม่ได้ cookie ' + COOKIE})")
    return token


def form(files):
    """multipart/form-data: md = the .md, images = each picture"""
    edge = "anvil" + uuid.uuid4().hex
    parts = []
    for field, p in files:
        kind = "text/markdown; charset=utf-8" if p.suffix.lower() == ".md" else "image/webp"
        parts += [f"--{edge}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{p.name}\"\r\n"
                  f"Content-Type: {kind}\r\n\r\n".encode("utf-8"), p.read_bytes(), b"\r\n"]
    parts.append(f"--{edge}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={edge}"


WHAT_TO_DO = {401: "เข้าสู่ระบบไม่ติด หรือ cookie หมดอายุ · ยิงชิ้นนี้ใหม่ได้เลย (กล่องจะเข้าสู่ระบบใหม่เอง)",
              403: "บัญชี factory01 ไม่มีสิทธิ์ที่ช่องนี้ · ถามทีมเว็บ",
              413: "ไฟล์ใหญ่เกินที่เว็บรับ · ลดขนาดรูปหรือไฟล์แล้วยิงใหม่",
              422: "ไฟล์ข่าวผิดตามที่เว็บบอก · แก้ไฟล์ที่โรงงานต้นทางแล้วส่งมาใหม่",
              429: "ยิงถี่เกินไป เว็บพักไว้ชั่วคราว · รอสักพักแล้วยิงใหม่"}


def why_not(record):
    """one Thai line: why the piece did not go on the website, and what to do"""
    status, answer = record.get("status"), record.get("answer") or ""
    if status is None:
        return f"ยิงไม่ผ่าน: {answer}"
    said = answer.strip()
    try:
        j = json.loads(answer)
        errs = [e for e in (j.get("errors") or []) if isinstance(e, str)] if isinstance(j, dict) else []
        said = " · ".join(errs) or (j.get("error") if isinstance(j, dict) and isinstance(j.get("error"), str) else said)
    except ValueError:
        pass
    todo = WHAT_TO_DO.get(status) or ("เว็บมีปัญหาฝั่งเว็บ · ลองยิงใหม่ภายหลัง ถ้ายังไม่ได้ให้แจ้งทีมเว็บ" if status >= 500 else "ถามทีมเว็บ")
    return f"เว็บไม่รับ (HTTP {status}): {said[:600] or 'เว็บไม่ได้บอกเหตุ'}\nทำอย่างไรต่อ: {todo}"


def run(root):
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    (port, folder), = ports["inputs"].items()
    lane = port.split("·")[-1].strip()
    src = root / folder
    files = [p for p in src.rglob("*") if p.is_file() and not p.name.startswith("_")]
    md = [p for p in files if p.suffix.lower() == ".md"]
    pictures = [p for p in files if p.suffix.lower() == ".webp"]
    record = {"lane": lane, "url": URLS.get(lane), "user": USER, "at": datetime.now(timezone.utc).isoformat(),
              "files": [p.name for p in files]}
    ok = False
    try:
        if lane not in URLS:
            raise Held(f"ไม่รู้จักช่อง {lane}")
        if len(md) != 1:
            raise Held(f"ต้องมีไฟล์ .md หนึ่งไฟล์ (ได้ {len(md)})")
        big = [f"{p.name} {p.stat().st_size // 1024} KB" for p in pictures if p.stat().st_size > MAX_PICTURE]
        if big:
            raise Held(f"รูปใหญ่เกิน 200 KB ที่เว็บรับ: {', '.join(big)}")
        token = login(record)
        body, kind = form([("md", md[0])] + [("images", p) for p in pictures])
        status, text, _ = send(urllib.request.Request(
            URLS[lane], data=body, method="POST",
            headers={**HEADERS, "Content-Type": kind, "Cookie": f"{COOKIE}={token}"}))
        record.update(status=status, answer=text)
        ok = 200 <= status < 300
    except Held as e:
        record.update(status=None, answer=str(e))
    except (urllib.error.URLError, OSError) as e:
        record.update(status=None, answer=f"ต่อเว็บไม่ได้: {e}")
    out = root / ports["outputs"]["ขึ้นเว็บแล้ว" if ok else "ยิงไม่ผ่าน"] / "ชิ้นงาน"  # one folder = one piece
    out.mkdir(parents=True, exist_ok=True)
    for p in files:
        shutil.copy2(p, out / p.name)
    if not ok:
        record["why"] = why_not(record)
        (out / "เหตุที่ยิงไม่ผ่าน.txt").write_text(record["why"] + "\n", encoding="utf-8")
    (out / "ผลจากเว็บ.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    print("POSTED" if ok else f"NOT POSTED {record['status']}")


if __name__ == "__main__":
    run(Path.cwd())
