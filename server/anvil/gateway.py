"""The way in from other houses (phase 5 C1 + C6), the WCB way: a Cloudflare quick tunnel gives this Server an
https address (https://<random>.trycloudflare.com, no router setup, encrypted on the way), and the address is
written, signed, into the Google Sheet WCB used (ANVIL's own columns S:Y) so Workers elsewhere find it.

- Opened and closed from the Server card (machines tab); stays open across Server restarts until closed.
- Every minute: check the public address still reaches this Server, sign a fresh row (good for 5 minutes) and
  write it. Closing (or the tunnel dying) writes a signed "paused" row; a row nobody refreshes expires by itself.
- The signing key and the Google login live in data/server-secrets.json (DPAPI). The public half of the
  signing key is in anvil/discovery_keys.json, shipped with the code: that is how Workers trust the row.
- Requests through the tunnel carry Cloudflare's forwarding headers, so they never count as "this machine"
  (api.is_local): admin calls need the admin token, new machines wait for approval.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from . import discovery as d
from . import ed25519
from .secretbox import store_get, store_put

ROOT = Path(__file__).resolve().parents[2]
URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
PUBLISH_EVERY = float(os.environ.get("ANVIL_PUBLISH_SECONDS", "60"))
TOKEN_URI = "https://oauth2.googleapis.com/token"
SHEETS_SCOPE = "https://www.googleapis.com/auth/spreadsheets"


def cloudflared_path() -> Path:
    return Path(os.environ.get("ANVIL_CLOUDFLARED", ROOT / ".runtime" / "cloudflared" / "cloudflared.exe"))


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ signing key

def signing_key(secrets_file: Path) -> tuple[str, bytes]:
    """(key_id, 32-byte secret). Made on first use; its public half is added to discovery_keys.json."""
    sk = store_get(secrets_file, "discovery_key")
    if sk:
        doc = json.loads(sk)
        return doc["key_id"], d.unb64(doc["secret"])
    secret = os.urandom(32)
    pub = d.b64(ed25519.public_key(secret))
    key_id = f"anvil-{pub[:8]}"
    store_put(secrets_file, "discovery_key", json.dumps({"key_id": key_id, "secret": d.b64(secret)}))
    keys = d.trusted_keys()
    keys[key_id] = pub
    d.KEYS_FILE.write_text(json.dumps(keys, indent=2) + "\n", encoding="utf-8")
    return key_id, secret


# ------------------------------------------------------------------ Google Sheet (Sheets API, plain urllib)

class Sheet:
    """Writes ANVIL's two rows (header + address) in S1:Y2, with the owner's Google login (authorized_user
    JSON: client_id, client_secret, refresh_token). Never touches WCB's columns A:Q."""

    def __init__(self, login: dict[str, str]):
        for k in ("client_id", "client_secret", "refresh_token"):
            if not isinstance(login.get(k), str) or not login[k]:
                raise ValueError(f"บัญชี Google ไม่ครบ ({k})")
        if login.get("token_uri", TOKEN_URI) != TOKEN_URI:
            raise ValueError("token_uri ของบัญชี Google ไม่ถูกต้อง")
        self.login = login
        self.token: str | None = None
        self.token_until = 0.0
        tab = "'" + d.SHEET_TAB.replace("'", "''") + "'"
        self.url = (f"https://sheets.googleapis.com/v4/spreadsheets/{d.SHEET_ID}/values/"
                    + urllib.parse.quote(f"{tab}!{d.SHEET_RANGE}", safe=""))

    def _access(self) -> str:
        if self.token and time.time() < self.token_until - 60:
            return self.token
        body = urllib.parse.urlencode({"grant_type": "refresh_token", "client_id": self.login["client_id"],
                                       "client_secret": self.login["client_secret"],
                                       "refresh_token": self.login["refresh_token"]}).encode()
        try:
            with d.NO_REDIRECT.open(urllib.request.Request(TOKEN_URI, data=body, method="POST"), timeout=20) as r:
                j = json.loads(r.read())
        except urllib.error.HTTPError as e:
            code = ""
            try:
                code = json.loads(e.read()).get("error", "")
            except Exception:
                pass
            if code == "invalid_grant":
                raise RuntimeError("บัญชี Google หมดอายุ ต้องล็อกอินใหม่ (anvil_cli.py google-login)") from None
            raise RuntimeError(f"ขอสิทธิ์ Google ไม่ได้ ({e.code} {code})") from None
        self.token, self.token_until = j["access_token"], time.time() + int(j.get("expires_in", 3600))
        return self.token

    def _call(self, method: str, body: Any = None) -> dict[str, Any]:
        url = self.url + ("?valueInputOption=RAW" if method == "PUT" else "?valueRenderOption=UNFORMATTED_VALUE")
        req = urllib.request.Request(url, method=method, headers={"Authorization": f"Bearer {self._access()}",
                                                                  "Content-Type": "application/json"},
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with d.NO_REDIRECT.open(req, timeout=20) as r:
                return json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"เขียน Google Sheet ไม่ได้ ({e.code})") from None

    def rows(self) -> list[list[str]]:
        rows = self._call("GET").get("values", [])
        return [list(map(str, r)) + [""] * (len(d.COLUMNS) - len(r)) for r in rows]

    def publish(self, row: dict[str, str]) -> None:
        current = self.rows()
        if current and any(current[0]) and current[0] != list(d.COLUMNS):
            raise RuntimeError(f"คอลัมน์ {d.SHEET_RANGE} ใน Sheet มีข้อมูลอื่นอยู่ ไม่เขียนทับ")
        want = [list(d.COLUMNS), [row[c] for c in d.COLUMNS]]
        self._call("PUT", {"range": f"'{d.SHEET_TAB}'!{d.SHEET_RANGE}", "majorDimension": "ROWS", "values": want})
        if self.rows()[:2] != want:
            raise RuntimeError("เขียน Sheet แล้วอ่านกลับไม่ตรง")


# ------------------------------------------------------------------ the tunnel

class Gateway:
    def __init__(self, data_dir: Path, port: int, server_id: Callable[[], str], secrets_file: Path):
        self.data_dir, self.port, self.server_id, self.secrets_file = data_dir, port, server_id, secrets_file
        self.state_file = data_dir / "gateway.json"
        self.lock = threading.Lock()
        self.stop_ev = threading.Event()
        self.thread: threading.Thread | None = None
        self.proc: subprocess.Popen | None = None
        self.s: dict[str, Any] = {"open": False, "status": "off", "url": None, "since": None, "error": None,
                                  "sheet": {"ok": None, "at": None, "error": None}}

    # -- public
    def view(self) -> dict[str, Any]:
        with self.lock:
            v = json.loads(json.dumps(self.s))
        v["google"] = self.google_login() is not None
        v["cloudflared"] = cloudflared_path().exists()
        return v

    def wanted(self) -> bool:
        try:
            return bool(json.loads(self.state_file.read_text(encoding="utf-8")).get("open"))
        except Exception:
            return False

    def open(self) -> dict[str, Any]:
        if not cloudflared_path().exists():
            raise RuntimeError(f"ไม่พบ cloudflared ที่ {cloudflared_path()}")
        self._remember(True)
        with self.lock:
            if self.thread and self.thread.is_alive():
                return self.s
            self.stop_ev.clear()
            self.s.update(open=True, status="starting", url=None, error=None, since=now_iso())
            self.thread = threading.Thread(target=self._run, daemon=True, name="anvil-gateway")
            self.thread.start()
        return self.view()

    def close(self, remember: bool = True) -> dict[str, Any]:
        if remember:
            self._remember(False)
        self.stop_ev.set()
        t = self.thread
        if t:
            t.join(timeout=40)
        with self.lock:
            self.s.update(open=False, status="off", url=None)
        return self.view()

    def google_login(self) -> dict[str, str] | None:
        raw = store_get(self.secrets_file, "google_user")
        return json.loads(raw) if raw else None

    # -- inside
    def _remember(self, open_: bool) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps({"open": open_}), encoding="utf-8")

    def _set(self, **kw) -> None:
        with self.lock:
            self.s.update(kw)

    def _sheet(self, status: str, url: str) -> None:
        login = self.google_login()
        if not login:
            self._set(sheet={"ok": False, "at": now_iso(), "error": "ยังไม่ได้ตั้งบัญชี Google (ต้องพิมพ์ที่อยู่ให้ Worker เอง)"})
            return
        try:
            key_id, secret = signing_key(self.secrets_file)
            row = d.sign_row(secret, key_id, url, self.server_id(), status)
            if not hasattr(self, "_sheet_client") or self._sheet_login != login:
                self._sheet_client, self._sheet_login = Sheet(login), login
            self._sheet_client.publish(row)
            self._set(sheet={"ok": True, "at": now_iso(), "error": None, "status": status,
                             "expires_at": row["anvil_expires_at"]})
        except Exception as e:
            self._set(sheet={"ok": False, "at": now_iso(), "error": str(e)})
            print(f"[anvil] sheet: {e}", flush=True)

    def _start_tunnel(self) -> str:
        log_path = self.data_dir / "tunnel.log"
        log = open(log_path, "w", encoding="utf-8")
        self.proc = subprocess.Popen([str(cloudflared_path()), "tunnel", "--url", f"http://127.0.0.1:{self.port}",
                                      "--no-autoupdate"], stdout=log, stderr=log,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        deadline = time.time() + 90
        while time.time() < deadline and not self.stop_ev.is_set():
            if self.proc.poll() is not None:
                raise RuntimeError("cloudflared ปิดไปก่อนได้ที่อยู่ (ดู data/tunnel.log)")
            m = URL_RE.search(log_path.read_text(encoding="utf-8", errors="replace"))
            if m:
                return m.group(0)
            time.sleep(0.3)
        raise RuntimeError("ไม่ได้ที่อยู่จาก Cloudflare ภายใน 90 วินาที")

    def _reachable(self, url: str) -> bool:
        try:
            d.server_health(url, self.server_id())
            return True
        except d.DiscoveryError:
            return False

    def _stop_tunnel(self) -> None:
        p = self.proc
        if p and p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=15)
            except subprocess.TimeoutExpired:
                p.kill()
        self.proc = None

    def _run(self) -> None:
        while not self.stop_ev.is_set():
            url = None
            try:
                self._set(status="starting", url=None, error=None)
                url = self._start_tunnel()
                self._set(url=url)
                # a fresh trycloudflare name takes a little while to resolve everywhere
                deadline = time.time() + 90
                while not self._reachable(url):
                    if self.stop_ev.wait(2) or time.time() > deadline:
                        raise RuntimeError("ที่อยู่ใหม่ยังเข้าถึง Server ไม่ได้ภายใน 90 วินาที")
                self._set(status="ready", since=now_iso())
                misses = 0
                while not self.stop_ev.is_set() and self.proc and self.proc.poll() is None:
                    if self._reachable(url):
                        misses = 0
                        self._sheet("ready", url)
                    else:
                        misses += 1
                        self._set(status="unreachable")
                        if misses >= 3:
                            break  # open a new tunnel
                    if self.stop_ev.wait(PUBLISH_EVERY if misses == 0 else 10):
                        break
                    if misses == 0:
                        self._set(status="ready")
            except Exception as e:
                self._set(status="error", error=str(e))
                print(f"[anvil] gateway: {e}", flush=True)
            finally:
                if url:
                    self._sheet("paused", url)
                self._stop_tunnel()
            if self.stop_ev.wait(5):
                break
        self._set(status="off", url=None)
