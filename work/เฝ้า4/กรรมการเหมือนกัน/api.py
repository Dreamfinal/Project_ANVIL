"""ตัวช่วยเรียก Server (ไฟล์เฉพาะงานนี้)"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "http://127.0.0.1:8790"
F = "เฝ้า 4 เขียน"
QF = urllib.parse.quote(F)


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def doc():
    return call("POST", f"/api/live/{QF}/sync", {"cid": "claude-judge1", "ops": [], "selected": [], "want": []})


def agent(aid):
    return call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
