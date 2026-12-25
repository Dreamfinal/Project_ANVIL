"""ลองวงวนเจาะกิ่งกับข่าวจริง 1 ข่าว เฉพาะกล่องสาย v2 ของ เฝ้า 3 Dev · python รันDev.py รัน | เฝ้า (จบแล้วปิดโรงงาน) · คาด 1,000,000 หยุดที่ 1,300,000 token · หยิบเฉพาะข่าว TSMC ด้วย pick · รันเมื่อคุณTopสั่ง"""
import json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
import pymongo
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API, DEV, ME, CODE, STOP = "http://127.0.0.1:8790", "เฝ้า 3 เจาะข้อมูล Dev", "w_dfda652ba408494a9e69", "d9dd47172e", 1_300_000
assert DEV.endswith(" Dev")
Q = urllib.parse.quote(DEV)
M = pymongo.MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
D = M[M.anvil.factory_dbs.find_one({"name": DEV})["db"]]
tok = lambda j: int((j.get("metrics") or {}).get("tokens") or 0) + int((j.get("wasted") or {}).get("tokens") or 0)  # noqa: E731


def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.loads(urllib.request.urlopen(r, timeout=180).read() or b"{}")
    except urllib.error.HTTPError as e:
        raise SystemExit(f"หยุด {p} {e.code} {e.read().decode('utf-8', 'replace')[:800]}")


power = lambda on: print("เปิด" if on else "ปิด", call("POST", f"/api/projects/{Q}/power", {"on": on}), flush=True)  # noqa: E731
wait = lambda: call("GET", f"/api/flows/{Q}/inbox")["waiting"]  # noqa: E731
if sys.argv[1] == "รัน":
    flow = call("GET", f"/api/flows/{Q}")
    boxes = [n["id"] for n in flow["nodes"] if n["kind"] == "box" and n["id"].startswith("b_v2w3_")]
    assert len(boxes) == 28 and wait().get("t_v2_in_w3") and not D.jobs.count_documents({"status": {"$nin": ["DONE", "FAILED", "DEAD", "CANCELLED"]}})
    PK = [x["_id"] for x in M.anvil.factory_inbox.find({"flow": DEV, "inbox": "t_v2_in_w3", "status": "waiting", "data.folder": CODE})]
    assert len(PK) == 1, PK
    up = {k: v for k, v in wait().items() if k != "t_v2_in_w3"}
    power(True)
    try:
        r = call("POST", "/api/runs", {"flow": DEV, "range": {"boxes": boxes, "label": "สาย v2 · แตกกิ่งในกิ่ง · TSMC"}, "take": "first", "pick": PK, "ai": {"provider": "codex", "model": "gpt-6-luna", "effort": "high"},
                                       "workers": [ME], "max_attempts": 2, "limits": {"at_once": 3, "feed": {"n": 1}, "stop": {"tokens": STOP}, "how": "finish"}})
    except SystemExit:
        power(False)
        raise
    (H / "run.txt").write_text(r["run_id"], encoding="utf-8")
    time.sleep(6)
    js = list(D.jobs.find({"run_id": r["run_id"]}))
    print("▶", r["run_id"], "งาน", [(j["box"], j["status"]) for j in js], "· v2 ที่ยังรอ", wait().get("t_v2_in_w3", 0), "· สายบนถูกหยิบ", sum(max(0, v - wait().get(k, 0)) for k, v in up.items()))
else:
    rid, seen, calm, js = (H / "run.txt").read_text(encoding="utf-8"), {}, 0, []
    names = {n["id"]: n["label"] for n in call("GET", f"/api/flows/{Q}")["nodes"]}
    while True:
        js = list(D.jobs.find({"run_id": rid}).sort("created_at", 1))
        for j in js:
            k = (j["status"], j["attempt"], tok(j))
            if seen.get(j["_id"]) != k:
                seen[j["_id"]] = k
                print(time.strftime("%H:%M:%S"), names.get(j["box"], j["box"]), *k, "รวม", f"{sum(map(tok, js)):,}", str(j.get("error") or "")[:250], flush=True)
        calm = calm + 1 if js and all(j["status"] in ("DONE", "FAILED", "DEAD", "CANCELLED") for j in js) else 0
        run = D.runs.find_one({"_id": rid}) or {}
        if calm >= 5 or (run.get("held") and not any(j["status"] == "CLAIMED" for j in js)):
            break
        time.sleep(6)
    print("จบ · token", f"{sum(map(tok, js)):,}", "· หยุดเพราะ", run.get("stop"), flush=True)
    other = D.jobs.distinct("run_id", {"run_id": {"$ne": rid}, "status": {"$nin": ["DONE", "FAILED", "DEAD", "CANCELLED"]}})
    print("รอบอื่นใน Dev:", other or "ไม่มี", flush=True)
    if not other:
        power(False)
