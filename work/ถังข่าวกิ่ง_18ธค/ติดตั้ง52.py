"""ใส่ 5.2 ฉบับเช็กข่าวที่เคยทำ (ใหม่52/<v2|Dev>/) ลงเฝ้า 3 v2 หรือ Dev · ลอกจาก ../เจาะลำต้น_v2_17ธค/ติดตั้ง.py
  python ติดตั้ง52.py v2|Dev              ดูอย่างเดียว
  python ติดตั้ง52.py v2|Dev --go         สำรอง Agent + Note ที่ติดเดิมไว้ใน สำรอง52_<v2|Dev>.json แล้วใส่
  python ติดตั้ง52.py v2|Dev --คืน --go   ย้อนกลับจากไฟล์สำรอง
แก้: Agent ของ 5.1 และ 5.2 (กิ่ง.rules.py ไฟล์เดียวกัน · schema และ AGENTS ของ 5.2) · ติด Note "ข่าวกิ่งที่ทำแล้ว v2" ที่ 5.2 แบบโปรแกรมอ่าน
ใส่ Note ก่อน Agent (กติกาใหม่หยุดงานถ้าไม่มี Note) · คืน Agent ก่อนถอด Note · ไม่หยุดรอบของใคร"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; API = "http://127.0.0.1:8790"
SIDE = sys.argv[1] if len(sys.argv) > 1 else ""
if SIDE not in ("v2", "Dev"):
    sys.exit("บอกโรงงาน: v2 หรือ Dev")
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
F = f"เฝ้า 3 เจาะข้อมูล {SIDE}"; QF = urllib.parse.quote(F, safe="")
SAVE, OLD, NEW = H / f"สำรอง52_{SIDE}.json", H / "เดิม52" / SIDE, H / "ใหม่52" / SIDE
BOX52, NOTE = "b_v2w3_52", "ข่าวกิ่งที่ทำแล้ว v2"
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
norm = lambda b: b.replace(b"\r\n", b"\n").strip()  # noqa: E731


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=180).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด {m} {p} {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def files_of(d):
    md = d / "AGENTS.md"
    out = {"agents_md": md.read_bytes().decode("utf-8-sig").replace("\r\n", "\n") if md.exists() else None}
    for k, pat in (("schema", "*.schema.json"), ("rules", "*.rules.py")):
        p = next(d.glob(pat), None); out[k] = (p.name, p.read_bytes().replace(b"\r\n", b"\n")) if p else None
    return out


def fp_def(df):
    f = df.get("form") or {}
    return (sha(norm(df.get("agents_md", "").encode())), (f.get("schema") or {}).get("sha256"), (f.get("rules") or {}).get("sha256"))


def fp_files(x, df):
    f = df.get("form") or {}
    return (sha(norm(x["agents_md"].encode())) if x["agents_md"] is not None else sha(norm(df.get("agents_md", "").encode())),
            sha(x["schema"][1]) if x["schema"] else (f.get("schema") or {}).get("sha256"),
            sha(x["rules"][1]) if x["rules"] else (f.get("rules") or {}).get("sha256"))


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": "claude-52", "ops": [], "selected": [], "want": []})


def set_notes(notes):
    r0 = room()
    s = call("POST", f"/api/live/{QF}/sync", {"cid": "claude-52", "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [],
                                               "ops": [{"k": "node", "id": BOX52, "set": {"notes": notes}}]})
    call("POST", f"/api/live/{QF}/flush", {})
    return s.get("fix")


def main():
    doc = room()["doc"]
    by = {n["id"]: n for n in doc["nodes"]}
    print(F, "· รอบที่วิ่งอยู่", len(call("GET", f"/api/flows/{QF}/going")["runs"]), "(ไม่หยุด)")
    note = next(n for n in call("GET", f"/api/flows/{QF}/notes")["notes"] if n["name"] == NOTE)
    now_notes = by[BOX52].get("notes") or []
    want_notes = [*[x for x in now_notes if x["id"] != note["id"]], {"id": note["id"], "mode": "code"}]
    saved = json.loads(SAVE.read_text(encoding="utf-8")) if BACK else None
    plan = []
    for meta in sorted(NEW.glob("*/_กล่อง.json")):
        m = json.loads(meta.read_text(encoding="utf-8")); bid = m["id"]
        aid = by[bid]["executor"]["agent"]["id"]
        ag = call("POST", f"/api/flows/{QF}/agents/full", {"ids": [aid]})["agents"][0]
        users = [x["id"] for x in doc["nodes"] if ((x.get("executor") or {}).get("agent") or {}).get("id") == aid]
        have, old, new = fp_def(ag["def"]), fp_files(files_of(OLD / meta.parent.name), ag["def"]), fp_files(files_of(meta.parent), ag["def"])
        state = "ใหม่แล้ว" if have == new else "เดิม" if have == old else "ไม่ตรงทั้งสอง"
        print(f"{m['label']} | Agent {ag['name'][:40]} | ใช้ {len(users)} กล่อง | ตอนนี้ {state}")
        if not BACK and state == "ไม่ตรงทั้งสอง":
            sys.exit("ไม่แก้: ของในโรงงานไม่ใช่ฉบับที่คาด (มีคนแก้หลังเก็บ เดิม52/) · ดูก่อน")
        plan.append((m, meta.parent, ag, users, state))
    print("Note ที่ 5.2 ตอนนี้:", now_notes, "→", saved["notes"] if BACK else want_notes)
    if not GO:
        return print("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
    if not BACK:
        if SAVE.exists():
            sys.exit(f"มี {SAVE.name} แล้ว ไม่เขียนทับ")
        SAVE.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "agents": {ag["id"]: ag for _, _, ag, _, _ in plan},
                                    "notes": now_notes}, ensure_ascii=False, indent=1), encoding="utf-8")
        print("สำรองแล้ว", SAVE.name, "· ติด Note:", set_notes(want_notes) or "รับ")
    for m, d, ag, users, state in plan:
        if BACK:
            df = saved["agents"][ag["id"]]["def"]
        else:
            if state == "ใหม่แล้ว":
                continue
            x = files_of(d); df = json.loads(json.dumps(ag["def"], ensure_ascii=False))
            if x["agents_md"] is not None:
                df["agents_md"] = x["agents_md"]
            for k in ("schema", "rules"):
                if x[k]:
                    name, raw = x[k]; call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); df["form"][k] = {"name": name, "sha256": sha(raw), "size": len(raw)}
        call("PUT", f"/api/flows/{QF}/agents/{ag['id']}", {"def": df, "base": ag["rev"]})
        left, want = users, fp_def(df)
        for _ in range(30):
            call("POST", f"/api/live/{QF}/flush", {}); nodes = {n["id"]: n for n in call("GET", f"/api/flows/{QF}")["nodes"]}
            left = [u for u in users if fp_def(nodes[u]["executor"]) != want]
            if not left:
                break
            time.sleep(1.5)
        print(m["label"], "| Agent", "คืนแล้ว" if BACK else "ใส่แล้ว", "| กล่องที่ยังไม่ได้", left or "ไม่มี")
        if left:
            sys.exit("หยุด: บางกล่องยังไม่ได้ของใหม่")
    if BACK:
        print("คืน Note:", set_notes(saved["notes"]) or "รับ")
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])


if __name__ == "__main__":
    main()
