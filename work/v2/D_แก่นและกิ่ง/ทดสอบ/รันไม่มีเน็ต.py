"""รันกติกาหรือสคริปต์ของกล่องแบบไม่มีเน็ตจริง (ชุด D · ใช้ในเทสต์เท่านั้น ไม่ได้อยู่ในกล่อง)
python รันไม่มีเน็ต.py <เว็บปลอม.json> <สคริปต์.py> [argv ...]
  · urllib.request.urlopen ถูกแทนด้วยตัวตอบปลอม: หน้าใน "pages" ตอบตามที่เขียนไว้ · Yahoo Finance ใน "yahoo" สร้างตารางราคาปลอม
    · ที่อยู่อื่นทั้งหมด = เน็ตล่ม (URLError) · "offline": true = ทุกที่อยู่เน็ตล่ม
  · socket ต่อออกไม่ได้เลย (กันหลุดไปเรียก Yahoo / FRED / เว็บจริง)
  · subprocess (curl ของตัวดึงหน้า) ถูกปิด"""
import datetime
import io
import json
import runpy
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

conf = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")) if sys.argv[1] != "-" else {}
script = Path(sys.argv[2]).resolve()
CALLS = []


def no_socket(*a, **k):
    raise OSError("เทสต์ห้ามต่อเน็ตจริง")


socket.socket.connect = no_socket
socket.create_connection = no_socket
subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 1, b"", b"")


class Res(io.BytesIO):
    def __init__(self, body: bytes, kind: str):
        super().__init__(body)
        self.headers = {"Content-Type": kind}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def yahoo(url: str):
    parts = urllib.parse.urlsplit(url)
    sym = urllib.parse.unquote(parts.path.rsplit("/", 1)[-1])
    spec = (conf.get("yahoo") or {}).get(sym)
    if spec is None:
        raise urllib.error.HTTPError(url, 404, "ไม่มีรหัสนี้ในเทสต์", {}, None)
    q = urllib.parse.parse_qs(parts.query)
    p1, p2 = int(q["period1"][0]), int(q["period2"][0])
    zone = ZoneInfo(spec["tz"])
    day = datetime.datetime.fromtimestamp(p1, zone).date()
    end = datetime.datetime.fromtimestamp(p2, zone).date()
    jump = {d: v for d, v in (spec.get("jump") or {}).items()}
    ts, close = [], []
    level = spec["base"]
    k = 0
    while day <= end:
        if day.weekday() < 5:
            k += 1
            level = level * (1 + (0.002 if k % 2 else -0.0015)) * (1 + jump.get(day.isoformat(), 0))
            t = datetime.datetime.combine(day, datetime.time(10, 0), zone)
            ts.append(int(t.timestamp()))
            close.append(round(level, 2))
        day += datetime.timedelta(days=1)
    body = {"chart": {"result": [{"meta": {"symbol": sym, "instrumentType": spec["type"], "currency": spec["currency"],
                                           "exchangeTimezoneName": spec["tz"], "dataGranularity": "1d",
                                           "longName": spec.get("name", sym), "fullExchangeName": spec.get("exchange", "Test")},
                                  "timestamp": ts, "indicators": {"quote": [{"close": close, "volume": [1000] * len(ts)}],
                                                                  "adjclose": [{"adjclose": close}]}}], "error": None}}
    return Res(json.dumps(body).encode(), "application/json")


def fake_urlopen(req, timeout=None, **k):
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    CALLS.append(url)
    if conf.get("offline"):
        raise urllib.error.URLError("เน็ตล่ม (เทสต์)")
    if "query1.finance.yahoo.com/v8/finance/chart/" in url:
        return yahoo(url)
    page = (conf.get("pages") or {}).get(url)
    if page is None:
        raise urllib.error.URLError("ไม่มีหน้านี้ในเทสต์ (เน็ตล่ม)")
    if page.get("status", 200) != 200:
        raise urllib.error.HTTPError(url, page["status"], "เทสต์", {}, None)
    return Res(page["body"].encode("utf-8"), page.get("type", "text/html; charset=utf-8"))


urllib.request.urlopen = fake_urlopen
sys.argv = [str(script), *sys.argv[3:]]
sys.path.insert(0, str(script.parent))
try:
    runpy.run_path(str(script), run_name="__main__")
finally:
    if conf.get("log_calls"):
        Path(conf["log_calls"]).write_text(json.dumps(CALLS, ensure_ascii=False), encoding="utf-8")
