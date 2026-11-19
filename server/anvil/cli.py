"""ANVIL command line (run on the Server machine).

    python server/anvil_cli.py publish "ตัวอย่าง"
    python server/anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์=@C:\\path\\brief.txt" --input "หาข่าว:โจทย์=ข่าวทองคำ"
    python server/anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์" --count 100      # 100 test packets {"n": i}
    python server/anvil_cli.py status run_xxx --watch
    python server/anvil_cli.py results run_xxx
    python server/anvil_cli.py backup                       # back up now (data/backups)
    python server/anvil_cli.py backups                      # list backups
    python server/anvil_cli.py restore anvil-auto-....zip   # Server off, MongoDB on
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .worker import Client


def _parse_input(c: Client, spec: str, count: int) -> list[dict]:
    target, _, value = spec.partition("=")
    box, _, port = target.rpartition(":")
    if not box:
        raise SystemExit(f"--input ต้องเป็น กล่อง:พอร์ต=ค่า  (ได้ {spec!r})")
    if value.startswith("@"):
        item = c.put_file(Path(value[1:]))
        return [{"box": box, "port": port, "items": [item], "data": None}]
    if value:
        return [{"box": box, "port": port, "items": [], "data": {"text": value}}]
    return [{"box": box, "port": port, "items": [], "data": {"n": i}, "blank": True} for i in range(count)]  # test packets, blank on purpose


def _server_up(c: Client) -> bool:
    try:
        Client(c.server, timeout=3).json("GET", "/api/health")
        return True
    except Exception:
        return False


def _backup_cmd(a, c: Client) -> None:
    """backup: through the Server if it runs, else straight from the database · backups: list ·
    restore: only with the Server off (it replaces the whole database)."""
    from . import backup
    from .api import DATA_DIR, FLOW_DIR
    if a.cmd == "backups":
        for b in backup.list_backups(DATA_DIR):
            print(f"{b['name']}  {b['size'] // 1024:>8} KB  รอบรัน {b['runs']}  ผัง {b['flows']}  ไฟล์ {b['blobs']}")
        return
    if a.cmd == "backup":
        if _server_up(c):
            b = c.json("POST", "/api/backups")
        else:
            from .db import connect
            b = backup.make_backup(connect(), DATA_DIR, FLOW_DIR, kind="manual")
        print(f"สำรองแล้ว: {b['path']} ({b['size'] // 1024} KB)")
        return
    z = Path(a.zip)
    if not z.exists() and (backup.backup_dir(DATA_DIR) / a.zip).exists():
        z = backup.backup_dir(DATA_DIR) / a.zip
    if _server_up(c):
        raise SystemExit("ปิด Server ก่อน (ปิดหน้าต่างที่รัน run_api.py) แล้วสั่งกู้คืนอีกครั้ง · MongoDB ต้องเปิดอยู่")
    man = backup.check(z)
    print(f"ไฟล์สำรอง {z.name} ทำเมื่อ {man.get('created_at')} · รอบรัน {(man.get('collections') or {}).get('runs')} · "
          f"ผัง {man.get('flows')} · ไฟล์ {man.get('blobs')}")
    if not a.yes:
        ans = input("ข้อมูลตอนนี้ทั้งหมดจะถูกแทนด้วยไฟล์นี้ (สำรองของตอนนี้ไว้ให้ก่อน) พิมพ์ yes เพื่อกู้คืน: ")
        if ans.strip().lower() != "yes":
            raise SystemExit("ไม่ได้กู้คืน")
    from .db import connect
    r = backup.restore(connect(), z, DATA_DIR, FLOW_DIR)
    print(f"กู้คืนแล้ว · ของเดิมก่อนกู้คืนสำรองไว้ที่ {r['before']}" + (f" · ผังเดิมอยู่ที่ {r['old_flows']}" if r["old_flows"] else ""))


def _google_login(client: dict) -> dict:
    """The owner signs in to Google in their own browser (OAuth for installed apps, loopback + PKCE) and allows
    Sheets access; returns {client_id, client_secret, refresh_token}. client = Google's OAuth client JSON."""
    import base64
    import hashlib
    import http.server
    import secrets as pysecrets
    import urllib.parse
    import urllib.request
    import webbrowser
    c = client.get("installed") or client.get("web") or client
    cid, csec = c.get("client_id"), c.get("client_secret")
    if not cid or not csec:
        raise SystemExit("ไฟล์นี้ไม่ใช่ OAuth client ของ Google (ต้องมี client_id และ client_secret)")
    verifier = pysecrets.token_urlsafe(48)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state = pysecrets.token_urlsafe(16)
    got: dict = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(self.path).query))
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("<h3>ANVIL: ล็อกอินเสร็จแล้ว ปิดหน้านี้ได้</h3>".encode("utf-8"))

        def log_message(self, *a):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    redirect = f"http://127.0.0.1:{srv.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": cid, "redirect_uri": redirect, "response_type": "code", "access_type": "offline",
        "prompt": "consent", "scope": "https://www.googleapis.com/auth/spreadsheets", "state": state,
        "code_challenge": challenge, "code_challenge_method": "S256"})
    print("เปิดเบราว์เซอร์ให้ล็อกอิน Google แล้วกดอนุญาตสิทธิ์ Google Sheets (ถ้าไม่เปิดเอง คัดลอกลิงก์นี้ไปเปิด):\n" + url)
    webbrowser.open(url)
    srv.timeout = 300
    while not got.get("code") and not got.get("error"):
        srv.handle_request()
    srv.server_close()
    if not got.get("code"):
        raise SystemExit(f"ล็อกอินไม่สำเร็จ: {got.get('error')}")
    body = urllib.parse.urlencode({"code": got["code"], "client_id": cid, "client_secret": csec,
                                   "redirect_uri": redirect, "grant_type": "authorization_code",
                                   "code_verifier": verifier}).encode()
    with urllib.request.urlopen(urllib.request.Request("https://oauth2.googleapis.com/token", data=body), timeout=30) as r:
        tok = json.loads(r.read())
    if not tok.get("refresh_token"):
        raise SystemExit("Google ไม่ได้ให้ refresh token มา ลองใหม่อีกครั้ง")
    return {"client_id": cid, "client_secret": csec, "refresh_token": tok["refresh_token"]}


def _google_cmd(a) -> None:
    """google-import: keep a Google login (authorized_user JSON with Sheets access) protected in
    data/server-secrets.json, for writing the Server's address into the Sheet (phase 5 C6).
    sheet-check: read ANVIL's columns of the Sheet with that login and say what the row says."""
    from . import discovery as d
    from .api import DATA_DIR, SECRETS_FILE
    from .gateway import SHEETS_SCOPE, Sheet
    from .secretbox import store_get, store_put
    if a.cmd == "google-login":
        login = _google_login(json.loads(Path(a.client_file).read_text(encoding="utf-8-sig")))
        Sheet(login).rows()
        store_put(DATA_DIR / SECRETS_FILE, "google_user", json.dumps(login))
        print("ล็อกอิน Google แล้ว เก็บแบบเข้ารหัสใน data/server-secrets.json อ่าน Sheet ได้")
        return
    if a.cmd == "google-import":
        info = json.loads(Path(a.file).read_text(encoding="utf-8-sig"))
        if info.get("type") != "authorized_user" or SHEETS_SCOPE not in (info.get("scopes") or [SHEETS_SCOPE]):
            raise SystemExit("ไฟล์นี้ไม่ใช่บัญชี Google แบบ authorized_user ที่มีสิทธิ์ Sheets")
        login = {k: info[k] for k in ("client_id", "client_secret", "refresh_token") if k in info}
        Sheet(login).rows()  # proves the login works and can read the Sheet before keeping it
        store_put(DATA_DIR / SECRETS_FILE, "google_user", json.dumps(login))
        print("เก็บบัญชี Google แล้ว (เข้ารหัสใน data/server-secrets.json) อ่าน Sheet ได้")
        return
    raw = store_get(DATA_DIR / SECRETS_FILE, "google_user")
    if not raw:
        raise SystemExit("ยังไม่ได้ตั้งบัญชี Google (anvil_cli.py google-import <ไฟล์>)")
    rows = Sheet(json.loads(raw)).rows()
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    if len(rows) >= 2:
        try:
            print("ตรวจแถว:", d.check_row(dict(zip(d.COLUMNS, rows[1]))))
        except d.DiscoveryError as e:
            print("ตรวจแถว:", e.code, e.message)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(prog="anvil")
    ap.add_argument("--server", default="http://127.0.0.1:8790")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("publish"); p.add_argument("flow")
    r = sub.add_parser("run"); r.add_argument("flow"); r.add_argument("--input", action="append", default=[])
    r.add_argument("--count", type=int, default=1); r.add_argument("--lease", type=int); r.add_argument("--attempts", type=int)
    s = sub.add_parser("status"); s.add_argument("run_id"); s.add_argument("--watch", action="store_true")
    o = sub.add_parser("results"); o.add_argument("run_id")
    gi = sub.add_parser("google-import"); gi.add_argument("file")
    gl = sub.add_parser("google-login"); gl.add_argument("client_file")
    sub.add_parser("sheet-check")
    sub.add_parser("backup")
    sub.add_parser("backups")
    rs = sub.add_parser("restore"); rs.add_argument("zip"); rs.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    c = Client(a.server)

    if a.cmd in ("backup", "backups", "restore"):
        _backup_cmd(a, c)
    elif a.cmd in ("google-import", "google-login", "sheet-check"):
        _google_cmd(a)
    elif a.cmd == "publish":
        print(json.dumps(c.json("POST", f"/api/flows/{a.flow}/publish"), ensure_ascii=False, indent=2))
    elif a.cmd == "run":
        inputs = [x for spec in a.input for x in _parse_input(c, spec, a.count)]
        v = c.json("POST", f"/api/flows/{a.flow}/publish")
        body = {"version_id": v["version_id"], "inputs": inputs}
        if a.lease:
            body["lease_seconds"] = a.lease
        if a.attempts:
            body["max_attempts"] = a.attempts
        res = c.json("POST", "/api/runs", body)
        print(f"เริ่มรอบ {res['run_id']} ใส่ของ {res['inputs']} ซอง (ผังเวอร์ชัน {v['version_id']})")
    elif a.cmd == "status":
        while True:
            st = c.json("GET", f"/api/runs/{a.run_id}")
            j = st["jobs"]
            print(f"{st['state']:9} รอ {j.get('READY', 0):4}  กำลังทำ {j.get('CLAIMED', 0):3}  เสร็จ {j.get('DONE', 0):5}  "
                  f"พัง {j.get('FAILED', 0) + j.get('DEAD', 0):3}  ผลลัพธ์ {st['results']}  ทิ้งเพราะวนเกิน {st['dropped']}")
            if not a.watch or st["state"] == "finished":
                break
            time.sleep(1)
    elif a.cmd == "results":
        print(json.dumps(c.json("GET", f"/api/runs/{a.run_id}/results"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
