"""โรงงานอัพขึ้นเว็บ · ยิงขึ้นเว็บ: one checked piece (the .md and its .webp pictures) to the website's import API of its
lane, and the server's answer written down as it came.

How the site signs in (the web owner, 26 Nov and 15 Dec 2026):
- POST /api/admin/login with JSON {"username", "password", "remember": true} → 200 and the cookie wcb_admin; every
  import then carries "Cookie: wcb_admin=<token>" · the cookie lives 7 days, or until the password is changed
- login takes at most 10 tries in 5 minutes per IP, right or wrong password: the 11th gets 429. The import API has no
  such limit. Signing in for each piece got 7 pieces refused on 14 Dec 2026, so now:
  SIGN IN ONCE, KEEP THE COOKIE in LOGIN_FILE (beside the password file, on this machine only) and use it for every
  piece of every lane, until an import says 401: then sign in again once and send that piece once more.
- each piece is its own process, so LOGIN_FILE also keeps what stops the next one from knocking again:
    tries       when this machine signed in (written before the try) · never more than LOGIN_MAX in LOGIN_WINDOW
    wait_until  the site said 429: nobody signs in before this
    stopped     the site refused the password, or a cookie it had just given: every piece is held, without asking the
                site, until the password file is saved again or LOGIN_FILE is deleted · never guess the password
  Read and written only under the lock (six lanes may post at the same time).
- no Origin / Sec-Fetch-Site header (the site turns back cross-site requests); urllib sends neither
- the import form: field md = the .md, field images = each picture (.webp, at most 200 KB); the same slug again
  updates the story, so a piece may be sent again · a story that passes goes on the website at once

What each answer of the import means here:
  2xx → "ขึ้นเว็บแล้ว" · 401 → sign in again, send once more · 5xx or no answer → wait a minute, at most RETRIES more
  times · anything else (422 = the file is wrong) → "ยิงไม่ผ่าน" at once, never the same file again

- the lane is the box's way-in port ("รับไฟล์ · ข่าว"), as in web_check.py
- user factory01 · the password is read from KEY_FILE on the machine that runs the box (owner: "password ให้นายเปิดไฟล์
  ของนายที่ต้องใส่พาสเวิสมา ฉันจะใส่เอง"); a machine without the file holds the piece with that reason, it never guesses
- the password and the cookie never go into the piece's files or the log
- "ขึ้นเว็บแล้ว" gets the files + ผลจากเว็บ.json · "ยิงไม่ผ่าน" the same + เหตุที่ยิงไม่ผ่าน.txt: one Thai line saying why and
  what to do (owner 26 Nov 2026: "มันไม่บอกเหตุผลอะ ว่าทำไมถึงยิงไม่เข้า" when the reason sat only inside the JSON)
"""
import contextlib
import http.client
import json
import os
import shutil
import time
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
LOGIN_FILE = KEY_FILE.with_name("web-news-login.json")
COOKIE = "wcb_admin"
MAX_PICTURE = 200 * 1024
TIMEOUT = 60
LOGIN_MAX = 3  # of the 10 the site takes: people in the same house sign in from the same IP too
LOGIN_WINDOW = 310  # s: the site's 5 minutes, and a little
RETRY_WAIT = 60  # s: after a 5xx or no answer
RETRIES = 3
PIECE_SECONDS = 20 * 60  # a piece waits no longer than this in all (the box is stopped at 30 minutes)
PAUSE = 1  # s between pieces
HEADERS = {"Accept": "application/json", "User-Agent": "ANVIL-web-upload/3"}


class Held(Exception):
    """the piece cannot be sent: the reason goes into ผลจากเว็บ.json as the answer"""


def send(req):
    """(status, body text, response headers) for 2xx and HTTP errors alike · no answer at all = (None, why, {})"""
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(20000).decode("utf-8", "replace"), r.headers
    except urllib.error.HTTPError as e:
        return e.code, e.read(20000).decode("utf-8", "replace"), e.headers
    except (OSError, http.client.HTTPException) as e:  # URLError and a timeout are OSErrors · an answer cut short is not
        return None, f"ต่อเว็บไม่ได้: {e}", None


def no_answer(status):
    """the site is down or out of reach: worth asking again in a minute"""
    return status is None or status >= 500


class Site:
    """the website for one piece: the cookie every piece shares, and the sending"""

    def __init__(self, record):
        self.record = record
        self.deadline = time.time() + PIECE_SECONDS
        self.login_429 = 0
        self.login_down = 0

    def wait(self, seconds, why):
        if time.time() + seconds > self.deadline:
            raise Held(f"{why} · รอนานเกินไปแล้ว ยังไม่ได้ยิงชิ้นนี้ · ยิงใหม่ภายหลัง")
        time.sleep(max(0.0, seconds))

    # ---- what the pieces share (LOGIN_FILE), only under the lock

    @contextlib.contextmanager
    def lock(self):
        import msvcrt  # here, not at the top: a Mac or Linux machine gets as far as saying it has no password file (token)
        with open(LOGIN_FILE.with_suffix(".lock"), "a+b") as f:
            while True:
                f.seek(0)
                try:
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)  # Windows lets go of it when the process dies
                    break
                except OSError:
                    self.wait(0.2, "อีกช่องหนึ่งกำลังเข้าสู่ระบบอยู่")
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)

    def password(self):
        """(the password, the mark of the file it came from: saved again = another mark)"""
        if not KEY_FILE.is_file():
            raise Held(f"เครื่องนี้ไม่มีไฟล์รหัสผ่าน ({KEY_FILE}) · ให้กล่องนี้รันที่เครื่องของคุณTop")
        try:
            p = json.loads(KEY_FILE.read_text(encoding="utf-8-sig")).get("password")
        except (ValueError, AttributeError):
            raise Held(f"ไฟล์รหัสผ่านเปิดอ่านไม่ได้ ({KEY_FILE}) · พิมพ์รหัสในไฟล์ใหม่") from None
        if not isinstance(p, str) or not p.strip():
            raise Held("ไฟล์รหัสผ่านไม่มีช่อง password")
        return p.strip(), KEY_FILE.stat().st_mtime_ns

    def load(self, mark):
        now = time.time()
        shared = {}
        if LOGIN_FILE.is_file():
            try:
                shared = json.loads(LOGIN_FILE.read_text(encoding="utf-8"))
                tries, wait_until = [float(t) for t in shared["tries"]], float(shared["wait_until"])
            except (ValueError, KeyError, TypeError):
                raise Held(f"ไฟล์จำการเข้าสู่ระบบเสีย ({LOGIN_FILE}) · ลบไฟล์นี้แล้วยิงใหม่") from None
            shared["tries"] = [t for t in tries if now - LOGIN_WINDOW < t <= now]
            shared["wait_until"] = min(wait_until, now + LOGIN_WINDOW)  # never longer, also when the clock was moved
        if shared.get("key") != mark:  # the password file was saved again: its cookie and its stop are the old one's
            shared = {"key": mark, "cookie": None, "stopped": None,
                      "tries": shared.get("tries", []), "wait_until": shared.get("wait_until", 0)}
        return shared

    def save(self, shared):
        new = LOGIN_FILE.with_suffix(".new")
        new.write_text(json.dumps(shared, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(new, LOGIN_FILE)

    def stop(self, why):
        """no piece asks the site again until a person has looked"""
        with self.lock():
            shared = self.load(self.password()[1])
            shared.update(cookie=None, stopped=why)
            self.save(shared)

    # ---- signing in

    def token(self, refused=None):
        """the cookie all pieces use; signs in only when there is none, or the one there is = refused (an import
        answered it 401; another piece may have signed in since: then its cookie is taken)"""
        self.password()  # before the lock: a machine without the file has no folder for the lock either, and says so
        while True:
            with self.lock():
                password, mark = self.password()
                shared = self.load(mark)
                if shared["stopped"]:
                    raise Held(f"หยุดยิงทุกชิ้นไว้: {shared['stopped']} · แจ้งคุณ B ทีมเว็บ · แก้แล้วให้บันทึกไฟล์รหัสผ่านใหม่ "
                               f"หรือลบไฟล์ {LOGIN_FILE} แล้วยิงใหม่")
                if shared["cookie"] and shared["cookie"] != refused:
                    return shared["cookie"]
                rest = max(shared["wait_until"], shared["tries"][-LOGIN_MAX] + LOGIN_WINDOW
                           if len(shared["tries"]) >= LOGIN_MAX else 0) - time.time()
                if rest <= 0:
                    shared["cookie"] = None
                    shared["tries"].append(time.time())
                    self.save(shared)  # before the try: it counts even if this process dies in the middle
                    status, token = self.login(password)
                    if status is not None and 200 <= status < 300 and token:
                        shared["cookie"] = token
                        self.save(shared)
                        return token
                    if status == 401:
                        shared["stopped"] = "เว็บบอกว่าชื่อผู้ใช้หรือรหัสผ่านของ factory01 ไม่ถูกต้อง"
                        self.save(shared)
                        continue  # says it, as every piece after this one will
                    if status == 429:
                        shared["wait_until"] = time.time() + LOGIN_WINDOW
                        self.save(shared)
                        self.login_429 += 1
                        if self.login_429 > 1:
                            raise Held("เว็บบอกว่าเข้าสู่ระบบถี่เกินไป (429) ทั้งที่รอ 5 นาทีแล้ว · รอแล้วยิงใหม่ภายหลัง")
                        continue
                    if not no_answer(status):
                        raise Held(f"เข้าสู่ระบบไม่สำเร็จ (HTTP {status}{'' if token else ' · ไม่ได้ cookie ' + COOKIE}) · ถามทีมเว็บ")
                    self.login_down += 1
                    if self.login_down >= LOGIN_MAX:
                        raise Held("เข้าสู่ระบบไม่ได้เพราะเว็บมีปัญหาหรือต่อเว็บไม่ได้ ลองครบแล้ว · ยิงใหม่ภายหลัง ถ้ายังไม่ได้ให้แจ้งคุณ B ทีมเว็บ")
                    rest = RETRY_WAIT
            self.wait(rest, "ยังเข้าสู่ระบบไม่ได้ ต้องเว้นช่วงตามที่เว็บกำหนด")  # the lock is free while it waits

    def login(self, password):
        """(status, the cookie or None) · the answer's words are kept only when it was refused"""
        body = json.dumps({"username": USER, "password": password, "remember": True}).encode("utf-8")
        status, text, headers = send(urllib.request.Request(
            LOGIN, data=body, method="POST", headers={**HEADERS, "Content-Type": "application/json; charset=utf-8"}))
        token = None
        for line in (headers.get_all("Set-Cookie") if headers else None) or []:
            jar = SimpleCookie()
            jar.load(line)
            if COOKIE in jar:
                token = jar[COOKIE].value or None
        ok = status is not None and 200 <= status < 300
        self.record["logins"].append({"status": status, **({} if ok else {"answer": text[:600]})})
        return status, token

    # ---- sending

    def post(self, url, body, kind):
        """(status, answer) of the import, after what may be asked again was asked again"""
        token, signed_again, down = self.token(), False, 0
        while True:
            status, text, _ = send(urllib.request.Request(
                url, data=body, method="POST", headers={**HEADERS, "Content-Type": kind, "Cookie": f"{COOKIE}={token}"}))
            self.record["sends"].append(status)
            if status == 401 and not signed_again:
                token, signed_again = self.token(refused=token), True
            elif status == 401:
                self.stop("เข้าสู่ระบบใหม่แล้วเว็บยังตอบ 401 ตอนส่งงาน")
                return status, text
            elif no_answer(status) and down < RETRIES and time.time() + RETRY_WAIT < self.deadline:
                down += 1
                time.sleep(RETRY_WAIT)
            else:
                return status, text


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


WHAT_TO_DO = {401: "บัญชี factory01 มีปัญหา หยุดยิงทุกชิ้นไว้แล้ว · แจ้งคุณ B ทีมเว็บ · แก้แล้วให้บันทึกไฟล์รหัสผ่านใหม่ "
                   f"หรือลบไฟล์ {LOGIN_FILE} แล้วยิงใหม่",
              403: "บัญชี factory01 ไม่มีสิทธิ์ที่ช่องนี้ · ถามทีมเว็บ",
              413: "ไฟล์ใหญ่เกินที่เว็บรับ · ลดขนาดรูปหรือไฟล์แล้วยิงใหม่",
              422: "ไฟล์ข่าวผิดตามที่เว็บบอก · แก้ไฟล์ที่โรงงานต้นทางแล้วส่งมาใหม่ · อย่ายิงไฟล์เดิมซ้ำ",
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
    todo = WHAT_TO_DO.get(status) or ("เว็บมีปัญหาฝั่งเว็บ ลองซ้ำครบแล้ว · ยิงใหม่ภายหลัง ถ้ายังไม่ได้ให้แจ้งคุณ B ทีมเว็บ" if status >= 500 else "ถามทีมเว็บ")
    return f"เว็บไม่รับ (HTTP {status}): {said[:600] or 'เว็บไม่ได้บอกเหตุ'}\nทำอย่างไรต่อ: {todo}"


def run(root):
    ports = json.loads((root / "ports.json").read_text(encoding="utf-8-sig"))
    (port, folder), = ports["inputs"].items()
    lane = port.split("·")[-1].strip()
    src = root / folder
    files = [p for p in src.rglob("*") if p.is_file() and not p.name.startswith("_")]
    md = [p for p in files if p.suffix.lower() == ".md"]
    pictures = [p for p in files if p.suffix.lower() == ".webp"]
    # logins = each sign-in this piece had to make (none: it used the cookie there was) · sends = each import's status
    record = {"lane": lane, "url": URLS.get(lane), "user": USER, "at": datetime.now(timezone.utc).isoformat(),
              "files": [p.name for p in files], "logins": [], "sends": []}
    try:
        if lane not in URLS:
            raise Held(f"ไม่รู้จักช่อง {lane}")
        if len(md) != 1:
            raise Held(f"ต้องมีไฟล์ .md หนึ่งไฟล์ (ได้ {len(md)})")
        big = [f"{p.name} {p.stat().st_size // 1024} KB" for p in pictures if p.stat().st_size > MAX_PICTURE]
        if big:
            raise Held(f"รูปใหญ่เกิน 200 KB ที่เว็บรับ: {', '.join(big)}")
        body, kind = form([("md", md[0])] + [("images", p) for p in pictures])
        status, text = Site(record).post(URLS[lane], body, kind)
        record.update(status=status, answer=text)
    except Held as e:
        record.update(status=None, answer=str(e))
    except OSError as e:
        record.update(status=None, answer=f"เปิดไฟล์ในเครื่องไม่ได้: {e}")
    ok = record["status"] is not None and 200 <= record["status"] < 300
    out = root / ports["outputs"]["ขึ้นเว็บแล้ว" if ok else "ยิงไม่ผ่าน"] / "ชิ้นงาน"  # one folder = one piece
    out.mkdir(parents=True, exist_ok=True)
    for p in files:
        shutil.copy2(p, out / p.name)
    if not ok:
        record["why"] = why_not(record)
        (out / "เหตุที่ยิงไม่ผ่าน.txt").write_text(record["why"] + "\n", encoding="utf-8")
    (out / "ผลจากเว็บ.json").write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{'POSTED' if ok else 'NOT POSTED'} {record['status']} · sends {record['sends']} · logins {[x['status'] for x in record['logins']]}")
    if record["sends"]:
        time.sleep(PAUSE)


if __name__ == "__main__":
    run(Path.cwd())
