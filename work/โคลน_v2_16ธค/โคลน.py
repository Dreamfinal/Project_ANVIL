"""โคลนกลุ่ม "โรงงานเฝ้าคู่แข่ง (Dev)" เป็น "โรงงานเฝ้าคู่แข่ง v2" (คุณTop 16 ธ.ค. 2569)
ใช้: โคลน.py          ดูอย่างเดียว
     โคลน.py --go     ทำจริง (หยุดถ้ามีโรงงาน v2 อยู่แล้ว)
พาไป: ผัง Agent แบบการรัน (ปุ่มทำสำเนาของระบบ) · Note · วาล์ว · เส้นท่อ · ความจำในถังจำ (ลงถังใหม่ของ v2)
ไม่พาไป: งานที่ค้าง ประวัติรอบ ของในช่องรับ · Dev ไม่ถูกเขียนอะไรเลย"""
import copy, json, re, secrets, sys, urllib.error, urllib.parse, urllib.request
from pymongo import MongoClient
GO = "--go" in sys.argv
BASE = ["เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"]
PAIR = {f"{b} Dev": f"{b} v2" for b in BASE}
GROUP, AFTER = "โรงงานเฝ้าคู่แข่ง v2", "โรงงานเฝ้าคู่แข่ง (Dev)"
Q = urllib.parse.quote
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True).anvil

def call(path, body=None, method=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + path, None if body is None else json.dumps(body).encode(),
                               {"Content-Type": "application/json"}, method=method or ("GET" if body is None else "POST"))
    try:
        return json.load(urllib.request.urlopen(r, timeout=300))
    except urllib.error.HTTPError as e:
        sys.exit(f"{method or ''} {urllib.parse.unquote(path)} → {e.code} {e.read().decode()[:600]}")

def bucket(n): return "โรงงาน v2 · " + n.removeprefix("DEV · ")

def label(s):
    s = re.sub(r"^DEV · ", "v2 · ", s)
    return re.sub(r"(เฝ้า [1-5]|ปลายทาง) Dev\b", r"\1 v2", s)

def change(flow, notes):
    """ชื่อโรงงานปลายทาง · ถังจำ · เลข Note · ป้าย: ไม่แตะอย่างอื่น"""
    f = copy.deepcopy(flow); seen = {"send": [], "bucket": set(), "note": set(), "label": 0}
    for n in f["nodes"]:
        if isinstance(n.get("label"), str) and label(n["label"]) != n["label"]:
            n["label"] = label(n["label"]); seen["label"] += 1
        g = n.get("gate") or {}
        if g.get("type") == "send":
            g["factory"] = PAIR.get(g["factory"], g["factory"]); seen["send"].append(g["factory"])
        if g.get("bucket"):
            seen["bucket"].add(g["bucket"]); g["bucket"] = bucket(g["bucket"])
        if str(g.get("note") or "").startswith("nt_"):
            seen["note"].add(g["note"]); g["note"] = notes[g["note"]]
        for x in n.get("notes") or []:
            seen["note"].add(x["id"]); x["id"] = notes[x["id"]]
    left = set(re.findall(r"nt_[0-9a-f]{16}", json.dumps(f))) & set(notes)
    assert not left, ("มีเลข Note ที่ยังไม่ได้เปลี่ยน", left)
    return f, seen, left

def main():
    have = {p["name"] for p in call("/api/projects")["projects"]}
    assert set(PAIR) <= have, set(PAIR) - have
    assert not set(PAIR.values()) & have, "มีโรงงาน v2 อยู่แล้ว"
    buckets = set()
    for old in PAIR:
        flow = call(f"/api/flows/{Q(old)}")
        notes = call(f"/api/flows/{Q(old)}/notes")["notes"]
        _, seen, left = change(flow, {n["id"]: "ลอง_" + n["id"][3:] for n in notes}); buckets |= seen["bucket"]
        print(old, "· กล่อง/เกต", len(flow["nodes"]), "ท่อ", len(flow["edges"]), "· Note", len(notes), "ใช้", len(seen["note"]), "· ป้าย", seen["label"], "· ส่งไป", sorted(set(seen["send"])))
    print("ถังจำ", len(buckets))
    if not GO: return
    for old, new in PAIR.items():
        print("สร้าง", call("/api/projects", {"name": new, "copy_from": old}))
    for old, new in PAIR.items():
        ids = {}
        for n in call(f"/api/flows/{Q(old)}/notes")["notes"]:
            text = n.get("text")
            assert text is not None, n.keys()
            r = call(f"/api/flows/{Q(new)}/notes", {"name": n["name"], "text": text}); ids[n["id"]] = (r.get("note") or r)["id"]
        flow, seen, _ = change(call(f"/api/flows/{Q(new)}"), ids)
        print(new, call(f"/api/flows/{Q(new)}", flow, "PUT"))
        for v in db.gate_controls.find({"_id": {"$regex": "^" + re.escape(old) + ":"}}):
            call("/api/valves", {"flow": new, "gate": v["_id"].split(":", 1)[1], "open": v["open"]})
        laid = call(f"/api/flows/{Q(old)}/routes")["laid"]
        if laid: call(f"/api/flows/{Q(new)}/routes", laid, "PUT")
    for b in sorted(buckets):  # ความจำชุดเดียวกับ Dev ตอนโคลน แต่คนละถัง
        to = bucket(b)
        assert not db.memory_entries.find_one({"bucket": to}), to
        d = db.memory_buckets.find_one({"_id": b})
        if not d: continue
        ids = {}
        es = list(db.memory_entries.find({"bucket": b}))
        for e in es:
            ids[e["_id"]] = nid = "me_" + secrets.token_hex(10); e["_id"] = nid; e["bucket"] = to
        ks = [{**k, "_id": to + k["_id"][len(b):], "bucket": to, "entry": ids[k["entry"]]} for k in db.memory_keys.find({"bucket": b}) if k["entry"] in ids]
        db.memory_buckets.replace_one({"_id": to}, {**d, "_id": to}, upsert=True)
        if es: db.memory_entries.insert_many(es)
        if ks: db.memory_keys.insert_many(ks)
        print("ถัง", to, len(es), len(ks))
    groups = [{"name": g["name"], "projects": g["projects"]} for g in call("/api/projects/overview")["groups"]]
    at = next(i for i, g in enumerate(groups) if g["name"] == AFTER)
    groups.insert(at + 1, {"name": GROUP, "projects": list(PAIR.values())})
    call("/api/projects/groups", {"groups": groups}); print("กลุ่ม", GROUP)

main()
