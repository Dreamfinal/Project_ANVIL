"""Finding the Server from another house (phase 5 C5 / C6), the WCB way.

The Server's address changes every time its Cloudflare tunnel opens (https://<random>.trycloudflare.com), so
the Server writes the current address into a Google Sheet (the one WCB used; ANVIL's own columns S:Y, never
WCB's A:Q) together with an Ed25519 signature. Anyone can edit the Sheet, so a Worker only follows a row whose
signature checks out against a public key it already has (discovery_keys.json, shipped with the code), whose
status is "ready" and which has not expired. Then it asks that address's /api/health, without any key, whether
it really is this ANVIL Server (same server_id as signed in the row, and as when the Worker joined), and only
then sends its key. Requests that carry a key never follow redirects.

Plain Python only: a Worker installs no packages.
"""

from __future__ import annotations

import base64
import csv
import io
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import ed25519

SHEET_ID = "1Klzqnv1QvON2j3l2O2ysrR0cFQXSFdA2wHST7Fxl9vk"
SHEET_TAB = "ชีต1"
CSV_URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid=0"
SHEET_RANGE = "S1:Y2"
COLUMNS = ("anvil_url", "anvil_status", "anvil_checked_at", "anvil_expires_at", "anvil_key_id", "anvil_server_id",
           "anvil_signature")
DOMAIN = b"anvil-discovery/1\0"
KEYS_FILE = Path(__file__).with_name("discovery_keys.json")
MAX_BYTES = 262144
VALIDITY = 300      # a row is good for 5 minutes; the Server signs a fresh one every minute
# the fixed address (owner 16 Nov 2026: "ใช้ของทีม dev เสมอ แต่ถ้าของ dev ล่มระบบ google sheet จะเป็นระบบสำรอง ดังนั้น
# อย่าให้ client อ่านระบบสำรอง ถ้าระบบหลักมันไม่ล่ม"): asked first; the Sheet is read only when it does not answer.
# Paused 16 Nov 2026 (Cloudflare error 1010: its Browser Integrity Check turned the default "Python-urllib" away) and
# on again 18 Nov 2026, once the dev team set a configuration rule skipping that check for this host's /api/*
# (owner: "ทำ รวมป้ายชื่อ"). "" = the Sheet alone.
PRIMARY_URL = "https://anvil-api.suptewa.com"
# what ANVIL's programs say they are on every request (not Python's default, which Cloudflare reads as a bot);
# owner 18 Nov 2026, so the fixed address keeps working even if that rule goes away
USER_AGENT = "ANVIL-worker/1"
PRIMARY_TIMEOUT = 8
CLOCK_SKEW = 120


class DiscoveryError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def trusted_keys() -> dict[str, str]:
    return json.loads(KEYS_FILE.read_text(encoding="utf-8")) if KEYS_FILE.exists() else {}


def canonical(row: dict[str, str]) -> bytes:
    return DOMAIN + json.dumps({c: row[c] for c in COLUMNS[:-1]}, sort_keys=True, separators=(",", ":"),
                               ensure_ascii=True).encode("utf-8")


def _stamp(t: datetime) -> str:
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sign_row(secret: bytes, key_id: str, origin: str, server_id: str, status: str, now: datetime | None = None,
             validity: int = VALIDITY) -> dict[str, str]:
    if status not in ("ready", "paused"):
        raise ValueError("status")
    public_origin(origin)
    now = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    row = {"anvil_url": origin.rstrip("/"), "anvil_status": status, "anvil_checked_at": _stamp(now),
           "anvil_expires_at": _stamp(now + timedelta(seconds=validity)), "anvil_key_id": key_id,
           "anvil_server_id": server_id}
    row["anvil_signature"] = b64(ed25519.sign(secret, canonical(row)))
    return row


# ------------------------------------------------------------------ addresses

def public_origin(value: str) -> str:
    """An https origin on the public internet (no path, no user, port 443)."""
    try:
        if not isinstance(value, str) or any(ord(ch) <= 32 or ord(ch) >= 127 for ch in value) or "\\" in value:
            raise ValueError
        u = urllib.parse.urlsplit(value)
        if (u.scheme != "https" or not u.hostname or u.username is not None or u.password is not None
                or u.query or u.fragment or u.path not in ("", "/") or u.port not in (None, 443)):
            raise ValueError
    except ValueError:
        raise DiscoveryError("UNSAFE_URL", f"ที่อยู่ {value!r} ไม่ใช่ https ที่ใช้ได้") from None
    host = u.hostname
    try:
        ip = ipaddress.ip_address(host)
        if not ip.is_global:
            raise DiscoveryError("UNSAFE_URL", "ที่อยู่ใน Sheet ชี้เข้าเครือข่ายภายใน")
    except ValueError:
        labels = host.split(".")
        if (len(labels) < 2 or labels[-1] in {"localhost", "local", "internal", "lan", "home", "test", "invalid"}
                or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels)):
            raise DiscoveryError("UNSAFE_URL", f"ที่อยู่ {host} ใช้ไม่ได้") from None
    return value.rstrip("/")


def plain_http_ok(url: str) -> bool:
    """http (not https) is only for this machine or the same home network (no one in between)."""
    u = urllib.parse.urlsplit(url)
    if u.scheme != "http" or not u.hostname:
        return False
    if u.hostname == "localhost":
        return True
    try:
        ip = ipaddress.ip_address(u.hostname)
    except ValueError:
        return False
    home = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16",
                                              "fc00::/7", "fe80::/10")]
    return ip.is_loopback or any(ip in n for n in home if n.version == ip.version)


def check_url(url: str) -> str:
    """C5: a Worker talks to https addresses only; plain http only inside this machine / home network."""
    u = urllib.parse.urlsplit(url)
    if u.scheme == "https" and u.hostname and not u.username and not u.password:
        return url.rstrip("/")
    if plain_http_ok(url):
        return url.rstrip("/")
    raise DiscoveryError("UNSAFE_URL", f"Worker ต่อได้เฉพาะ https (http ได้แค่เครื่องเดียวกันหรือวงแลนในบ้าน) ได้ {url!r}")


# ------------------------------------------------------------------ fetching without surprises

class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Requests to the Server never follow a redirect: the key would go wherever it points."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, f"ไม่ตาม redirect ไป {newurl}", headers, fp)


class _SheetRedirect(urllib.request.HTTPRedirectHandler):
    """Google's CSV export redirects to *.googleusercontent.com; only that, at most 3 times (no key involved)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = urllib.parse.urlsplit(urllib.parse.urljoin(req.full_url, newurl))
        n = getattr(req, "_hops", 0)
        if new.scheme != "https" or not (new.hostname or "").endswith(".googleusercontent.com") or n >= 3:
            raise DiscoveryError("REDIRECT_REFUSED", "Sheet พาไปที่อื่นที่ไม่ใช่ Google")
        r = urllib.request.Request(new.geturl(), headers={"Cache-Control": "no-cache"})
        r._hops = n + 1
        return r


def opener(redirects: urllib.request.HTTPRedirectHandler) -> urllib.request.OpenerDirector:
    """Every request of a Worker goes out through one of these: no proxy, the given redirect rule, and ANVIL's own
    name (USER_AGENT) in place of Python's default."""
    o = urllib.request.build_opener(urllib.request.ProxyHandler({}), redirects)
    o.addheaders = [("User-Agent", USER_AGENT)]
    return o


NO_REDIRECT = opener(_NoRedirect())


def _get(url: str, sheet: bool = False, timeout: float = 15) -> bytes:
    req = urllib.request.Request(url, headers={"Cache-Control": "no-cache, no-store", "Pragma": "no-cache",
                                               "Accept": "application/json, text/csv"})
    try:
        with opener(_SheetRedirect() if sheet else _NoRedirect()).open(req, timeout=timeout) as r:
            data = r.read(MAX_BYTES + 1)
    except DiscoveryError:
        raise
    except urllib.error.HTTPError as e:
        raise DiscoveryError("UNAVAILABLE", f"{url} ตอบ {e.code}") from None
    except (urllib.error.URLError, OSError) as e:
        raise DiscoveryError("UNAVAILABLE", f"ต่อ {urllib.parse.urlsplit(url).hostname} ไม่ได้ ({e})") from None
    if len(data) > MAX_BYTES:
        raise DiscoveryError("TOO_LARGE", "คำตอบใหญ่ผิดปกติ")
    return data


def server_health(url: str, expected_id: str | None = None, timeout: float = 15) -> dict[str, Any]:
    """Ask the Server who it is, before sending any key: must be ANVIL, and the expected one."""
    url = check_url(url)
    try:
        h = json.loads(_get(url + "/api/health", timeout=timeout))
    except DiscoveryError:
        raise
    except ValueError:
        raise DiscoveryError("NOT_ANVIL", f"{url} ไม่ใช่ Server ของ ANVIL") from None
    if not isinstance(h, dict) or h.get("service") != "anvil" or not h.get("server_id"):
        raise DiscoveryError("NOT_ANVIL", f"{url} ไม่ใช่ Server ของ ANVIL")
    if expected_id and h["server_id"] != expected_id:
        raise DiscoveryError("OTHER_SERVER", f"{url} เป็น Server ANVIL เครื่องอื่น ไม่ใช่เครื่องที่เข้าร่วมไว้")
    return h


# ------------------------------------------------------------------ reading the Sheet (Worker)

def read_row(csv_url: str = CSV_URL) -> dict[str, str]:
    u = urllib.parse.urlsplit(csv_url)
    if u.scheme != "https" or u.hostname != "docs.google.com" or not u.path.startswith("/spreadsheets/d/"):
        raise DiscoveryError("BAD_SOURCE", "ที่อ่านที่อยู่ต้องเป็น Google Sheet")
    sep = "&" if u.query else "?"
    text = _get(f"{csv_url}{sep}_anvil={uuid.uuid4().hex}", sheet=True).decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or any(rows[0].count(c) != 1 for c in COLUMNS):
        raise DiscoveryError("NO_ROW", "ใน Sheet ยังไม่มีที่อยู่ของ ANVIL (Server ยังไม่เคยเปิดทางเข้า)")
    idx = [rows[0].index(c) for c in COLUMNS]
    found = [dict(zip(COLUMNS, [r[i] if i < len(r) else "" for i in idx])) for r in rows[1:]]
    found = [r for r in found if any(r.values())]
    if len(found) != 1 or not all(found[0].values()):
        raise DiscoveryError("NO_ROW", "แถวที่อยู่ของ ANVIL ใน Sheet ไม่ครบ")
    return found[0]


def check_row(row: dict[str, str], trusted: dict[str, str] | None = None, now: datetime | None = None) -> dict[str, str]:
    trusted = trusted_keys() if trusted is None else trusted
    key = trusted.get(row.get("anvil_key_id", ""))
    if not key:
        raise DiscoveryError("UNTRUSTED_KEY", "แถวใน Sheet ลงนามด้วยกุญแจที่ Worker ไม่รู้จัก")
    try:
        ok = ed25519.verify(unb64(key), canonical(row), unb64(row["anvil_signature"]))
    except Exception:
        ok = False
    if not ok:
        raise DiscoveryError("BAD_SIGNATURE", "ลายเซ็นในแถว Sheet ไม่ถูกต้อง (มีคนแก้ Sheet?) ไม่ตาม")
    if row["anvil_status"] != "ready":
        raise DiscoveryError("PAUSED", "Server ปิดทางเข้าจากบ้านอื่นอยู่")
    now = now or datetime.now(timezone.utc)
    try:
        expires = datetime.fromisoformat(row["anvil_expires_at"].replace("Z", "+00:00"))
        checked = datetime.fromisoformat(row["anvil_checked_at"].replace("Z", "+00:00"))
    except ValueError:
        raise DiscoveryError("BAD_TIME", "เวลาในแถว Sheet อ่านไม่ได้") from None
    if expires < now - timedelta(seconds=CLOCK_SKEW) or checked > now + timedelta(seconds=CLOCK_SKEW):
        raise DiscoveryError("EXPIRED", "ที่อยู่ใน Sheet หมดอายุแล้ว (Server ปิดอยู่หรือหลุดเน็ต)")
    return {"origin": public_origin(row["anvil_url"]), "server_id": row["anvil_server_id"]}


def resolve(csv_url: str = CSV_URL, expected_id: str | None = None) -> dict[str, Any]:
    """The Server's current address from the Sheet, checked end to end. Never falls back to an old address."""
    found = check_row(read_row(csv_url))
    if expected_id and found["server_id"] != expected_id:
        raise DiscoveryError("OTHER_SERVER", "Sheet ประกาศ Server ANVIL เครื่องอื่น ไม่ใช่เครื่องที่เข้าร่วมไว้")
    server_health(found["origin"], found["server_id"])
    return found


def locate(expected_id: str | None = None, csv_url: str = CSV_URL, primary: str | None = None) -> dict[str, Any]:
    """Where the Server is now: the fixed address first (PRIMARY_URL), checked the same way (/api/health says it is
    this ANVIL); only when it does not answer as this Server, the signed Sheet (resolve). Never both when the fixed
    one works. "via" says which."""
    primary = PRIMARY_URL if primary is None else primary
    if primary:
        try:
            h = server_health(primary, expected_id, timeout=PRIMARY_TIMEOUT)
            return {"origin": check_url(primary).rstrip("/"), "server_id": h["server_id"], "via": "primary"}
        except DiscoveryError:
            pass
    return {**resolve(csv_url, expected_id), "via": "sheet"}
