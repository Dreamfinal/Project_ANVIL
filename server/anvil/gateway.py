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
import signal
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


# cloudflared answers about itself on the first free one of these (its own default): /quicktunnel says its address
METRICS_PORTS = range(20241, 20246)


def tunnels_here() -> list[tuple[int, str]]:
    """The quick tunnels already running on this machine: [(the port it answers on, its https address)]."""
    found = []
    for port in METRICS_PORTS:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/quicktunnel", timeout=3) as r:
                url = "https://" + str(json.loads(r.read(10_000)).get("hostname"))
        except (OSError, ValueError, AttributeError):
            continue
        if URL_RE.fullmatch(url):
            found.append((port, url))
    return found


def cloudflared_on(port: int) -> int | None:
    """The process listening on this port of this machine, only when it is a cloudflared (never another program)."""
    quiet = {"capture_output": True, "text": True, "errors": "replace", "timeout": 20,
             "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0)}
    try:
        lines = subprocess.run(["netstat", "-ano", "-p", "TCP"], **quiet).stdout.splitlines()
        pid = next((int(c[4]) for c in (x.split() for x in lines)
                    if len(c) == 5 and c[1] == f"127.0.0.1:{port}" and c[2] == "0.0.0.0:0"), None)
        if pid is None:
            return None
        name = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], **quiet).stdout
        return pid if name.lower().startswith('"cloudflared') else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


class OldTunnel:
    """A cloudflared an earlier Server of this machine started, used as the one this Server starts (Popen's calls)."""

    def __init__(self, pid: int):
        self.pid = pid

    def poll(self) -> int | None:
        from .worker import process_alive
        return None if process_alive(self.pid) else 0

    def terminate(self) -> None:
        try:
            os.kill(self.pid, signal.SIGTERM)
        except OSError:
            pass  # gone already

    kill = terminate

    def wait(self, timeout: float = 15) -> int:
        end = time.time() + timeout
        while self.poll() is None:
            if time.time() > end:
                raise subprocess.TimeoutExpired("cloudflared", timeout)
            time.sleep(0.2)
        return 0


class TooMany(RuntimeError):
    """Cloudflare refused a new address because too many were asked for (status 429)."""


def pause_after(fails: int, too_many: bool = False) -> int:
    """Seconds to wait before asking Cloudflare for a new address, after `fails` tries in a row gave none: 5, 10,
    20 ... at most 10 minutes, and never under 2 minutes once Cloudflare said "too many" (phase 8 item 279: asking
    every 5 seconds, 180 times, kept the refusal going and the team had no link)."""
    wait = min(600, 5 * 2 ** min(max(fails, 1) - 1, 7))
    return max(wait, 120) if too_many else wait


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
        self.proc: subprocess.Popen | OldTunnel | None = None
        self.keep = False  # the Server stops, the way in stays wanted: the tunnel is left for the next Server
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
            self.keep = False
            self.s.update(open=True, status="starting", url=None, error=None, since=now_iso())
            self.thread = threading.Thread(target=self._run, daemon=True, name="anvil-gateway")
            self.thread.start()
        return self.view()

    def close(self, remember: bool = True) -> dict[str, Any]:
        if remember:
            self._remember(False)
        self.keep = not remember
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

    def _adopt(self) -> str | None:
        """The address of a tunnel an earlier Server left running here, when it still reaches this very Server: used
        again, so opening the Server anew asks Cloudflare for nothing and the team's link stays (item 279)."""
        for port, url in tunnels_here():
            if self._reachable(url) and (pid := cloudflared_on(port)) is not None:
                self.proc = OldTunnel(pid)
                print(f"[anvil] gateway: ใช้ลิงก์เดิมที่ยังเปิดอยู่ {url}", flush=True)
                return url
        return None

    def _start_tunnel(self) -> str:
        log_path = self.data_dir / "tunnel.log"
        log = open(log_path, "w", encoding="utf-8")
        self.proc = subprocess.Popen([str(cloudflared_path()), "tunnel", "--url", f"http://127.0.0.1:{self.port}",
                                      "--no-autoupdate"], stdout=log, stderr=log,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        deadline = time.time() + 90
        while time.time() < deadline and not self.stop_ev.is_set():
            if self.proc.poll() is not None:
                if "status 429" in log_path.read_text(encoding="utf-8", errors="replace"):
                    raise TooMany("Cloudflare ยังไม่ให้ที่อยู่ใหม่ เพราะขอถี่เกินไป")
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

    def _home_answers(self) -> bool:
        """This Server answers on this machine. When it does not (busy), a new address would not help."""
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/api/health", timeout=5) as r:
                return r.status == 200
        except OSError:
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
        fails = 0  # tries in a row that gave no working address
        while not self.stop_ev.is_set():
            url, pause = None, 5
            try:
                self._set(status="starting", url=None, error=None)
                url = self._adopt() or self._start_tunnel()
                self._set(url=url)
                # a fresh trycloudflare name takes a little while to resolve everywhere
                deadline = time.time() + 90
                while not self._reachable(url):
                    if not self._home_answers():
                        deadline = time.time() + 90  # this Server is too busy to answer: not the address's fault
                    if self.stop_ev.wait(2) or time.time() > deadline:
                        raise RuntimeError("ที่อยู่ใหม่ยังเข้าถึง Server ไม่ได้ภายใน 90 วินาที")
                self._set(status="ready", since=now_iso())
                misses = fails = 0
                while not self.stop_ev.is_set() and self.proc and self.proc.poll() is None:
                    if self._reachable(url):
                        misses = 0
                        self._sheet("ready", url)
                    else:
                        misses += 1
                        self._set(status="unreachable")
                        if misses >= 3 and self._home_answers():
                            break  # open a new tunnel
                    if self.stop_ev.wait(PUBLISH_EVERY if misses == 0 else 10):
                        break
                    if misses == 0:
                        self._set(status="ready")
            except Exception as e:
                fails += 1
                pause = pause_after(fails, isinstance(e, TooMany))
                said = f"{e} · ลองใหม่ในอีก {pause} วินาที"
                self._set(status="error", error=said)
                print(f"[anvil] gateway: {said}", flush=True)
            finally:
                if url:
                    self._sheet("paused", url)
                if not (self.keep and self.stop_ev.is_set()):
                    self._stop_tunnel()
            if self.stop_ev.wait(pause):
                break
        self._set(status="off", url=None)
