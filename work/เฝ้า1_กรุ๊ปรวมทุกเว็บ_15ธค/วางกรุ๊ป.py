"""เฝ้า 1 · วางกรุ๊ป "10 · เฝ้าคู่แข่ง รวมทุกเว็บ" (คุณTop 15 ธ.ค. 2569 "เริ่มเลย") ก๊อปโครงจากกรุ๊ป ryt9 ตอนนี้ ไม่แตะของเดิมสักชิ้น
python วางกรุ๊ป.py = ดูอย่างเดียว (ลองบนสำเนาผัง) · --go = สำรอง แล้ววางจริง · --อัปเดต = ใส่สคริปต์ชุดใหม่ลงกล่อง 10.1 / 10.4
--คืน = ลบกรุ๊ป Agent Note ที่สร้าง (ความจำในถัง: ก๊อปถัง.py --คืน)
หยุดเองถ้า: มีรอบรัน · มีคนเปิดตั้งค่าของกล่องที่เกี่ยว · รหัสซ้ำ · ผังใหม่มี error หรือ warning ใหม่"""
import copy
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
sys.path.insert(0, str(H))
from ก๊อปถัง import NEW  # noqa: E402
from สร้างไฟล์ import CARD, LIST, NOTE_PICK, NUM, build  # noqa: E402

API, F, CID = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง", "claude-all-sites"
QF, REC = urllib.parse.quote(F), H / "สร้างแล้ว.json"
SRC, AT, NAME = ("g_337ha563d", "g_ryt9_list", "g_ryt9_make"), (-3894, 2874), "รวมทุกเว็บ"
G12, G13 = "t_z4q3r263d", "t_vo5weh63d"
SENT = "ข่าวรวมทุกเว็บที่ส่งในรายการแล้ว"
MAIN = {LIST: ("รายชื่อ", "ดูรายชื่อรวม.py", "10.1 ดูรายชื่อข่าว รวมทุกเว็บ"), CARD: ("ใบข่าว", "ทำใบข่าวรวม.py", "10.4 ทำใบข่าว รวมทุกเว็บ")}
DETAIL = {
    SRC[0]: (f"{len(NUM)} เว็บในกรุ๊ปเดียว: {', '.join(NUM)} · เลือกเว็บและจำนวนข่าวที่ Note \"เว็บที่เปิด\" · ซ้าย 10ก อัปเดตรายชื่อ (ดูทุกเว็บ รวมเป็นรายการเดียวเรียงสลับเว็บ) · "
             "ขวา 10ข ทำใบข่าว (หยิบข่าวในคิวมาอ่านฉบับเต็ม กี่ session ก็ได้) · รันทั้งกรุ๊ปใหญ่ = ทำทั้งสองฝั่งต่อกัน · "
             "อย่ารันพร้อมกรุ๊ปรายเว็บ (1 และ 11–19) เพราะจำข่าวคนละชุด อาจหยิบข่าวเดียวกัน กรุ๊ปรายเว็บมีไว้ลองหรือซ่อมทีละเว็บ"),
    LIST: "จดรายชื่อข่าวของทุกเว็บที่เปิดใน Note \"เว็บที่เปิด\" เฉพาะวันนี้และเมื่อวาน พร้อมลิงก์ ไม่เข้าไปอ่าน · เว็บไหนเปิดไม่ได้จดไว้แล้วใช้เว็บอื่นต่อ · python ไม่ใช้ AI",
    CARD: "เปิดหน้าข่าวที่ได้คิวหน้าเดียว คัดเนื้อข่าวตามต้นฉบับ ด้วยสคริปต์ของเว็บนั้น (ชุดเดียวกับกรุ๊ปรายเว็บ) · เว็บกันหรือข่าวสมาชิก = พักงาน · python ไม่ใช้ AI"}


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def room():
    return call("POST", f"/api/live/{QF}/sync", {"cid": CID, "ops": [], "selected": [], "want": []})


def send(r0, ops):
    s = call("POST", f"/api/live/{QF}/sync", {"cid": CID, "epoch": r0["epoch"], "since": r0["rev"], "selected": [], "want": [], "ops": ops})
    print("ที่ห้องไม่รับ:", s.get("fix") or "ไม่มี", "· flush", call("POST", f"/api/live/{QF}/flush", {}))
    return s.get("fix")


def running():
    rs = call("GET", f"/api/flows/{QF}/going")["runs"]
    return rs or call("GET", f"/api/flows/{QF}/server-run").get("run")


def new_id(i):
    """b_p85y4w63d → b_all_p85y4w63d"""
    return f"{i.split('_')[0]}_all_{i.split('_', 1)[1]}"


def ex_of(box, files):
    kind, main, _ = MAIN[box]
    return {"type": "python", "scripts": [{"name": f, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b)} for f, b in files[kind].items()], "main": main, "packages": []}


def plan(doc, files, agents, notes):
    inside = [n for n in doc["nodes"] if n["id"] in SRC or n.get("parent") in SRC]
    ids = {n["id"]: new_id(n["id"]) for n in inside}
    ids.update({p["id"]: new_id(p["id"]) for n in inside for p in (n.get("inputs") or []) + (n.get("outputs") or []) if p["id"].startswith(("p_", "tp_"))})

    def say(s):
        s = s.replace("เฝ้าคู่แข่ง v2 ryt9", f"เฝ้าคู่แข่ง {NAME}").replace("ดูหน้ารวมข่าว ryt9", f"ดูรายชื่อข่าว {NAME}").replace("ryt9", NAME)
        for a in ("1ก", "1ข", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1 ·"):
            s = s.replace(a, "10" + a[1:])
        return s

    nodes = []
    for n in inside:
        m, k = copy.deepcopy(n), n["id"]
        m["id"], m["parent"], m["label"] = ids[k], ids.get(n.get("parent")), say(n["label"])
        if n.get("detail"):
            m["detail"] = DETAIL.get(k) or say(n["detail"])
        for p in (m.get("inputs") or []) + (m.get("outputs") or []):
            p["id"], p["name"] = ids.get(p["id"], p["id"]), say(p["name"])
        if n.get("on_fail"):
            m["on_fail"] = ids[n["on_fail"]]
        if k == SRC[0]:
            m["x"], m["y"] = AT
        if k in MAIN:
            m["executor"] = {**ex_of(k, files), "agent": agents[k]}
        if k == LIST:
            m["notes"] = [{"id": notes["pick"], "mode": "code"}, {"id": notes["sent"], "mode": "code_rw"}]
        if k == G12:
            m["gate"]["bucket"] = NEW["ข่าว"]
        if k == G13:
            m["gate"]["bucket"] = NEW["หัวข้อ"]
        nodes.append(m)
    edges = []
    for e in doc["edges"]:
        if e["from"]["node"] in ids:  # ท่อข้างใน และท่อที่ออกจากกรุ๊ปใหญ่ไปที่เดียวกับ ryt9
            end = lambda x: {"node": ids.get(x["node"], x["node"]), "port": ids.get(x["port"], x["port"])}  # noqa: E731
            edges.append({**{k: v for k, v in copy.deepcopy(e).items() if k in ("from", "to")}, "id": new_id(e["id"]), "from": end(e["from"]), "to": end(e["to"])})
    return nodes, edges


def issues(d):
    return {(i["level"], i["code"], i["message"]) for i in call("POST", "/api/compile", d).get("issues", [])}


body = lambda x: {k: v for k, v in x.items() if k != "id"}  # noqa: E731


def put(files):
    for fs in files.values():
        for b in fs.values():
            call("PUT", f"/api/blobs/{hashlib.sha256(b).hexdigest()}", raw=b)


def main():
    busy, r0 = running(), room()
    if busy:
        sys.exit(f"ไม่ทำ: มีรอบรันอยู่ {busy}")
    doc = r0["doc"]
    by = {n["id"]: n for n in doc["nodes"]}
    if "--คืน" in sys.argv:
        rec = json.loads(REC.read_text(encoding="utf-8"))
        have = set(by) | {e["id"] for e in doc["edges"]}
        mine = [k for k in rec["nodes"] if k in have]
        extra = [n["label"] for n in doc["nodes"] if n.get("parent") in mine and n["id"] not in mine]
        if extra:
            sys.exit(f"ไม่คืน: มีของที่คนอื่นวางเพิ่มในกรุ๊ป {extra}")
        tied = [e["id"] for e in doc["edges"] if e["from"]["node"] in mine or e["to"]["node"] in mine]
        send(r0, [{"k": "edge", "id": k, "v": None} for k in tied]
             + [{"k": "node", "id": k, "del": True} for k in sorted(mine, key=lambda k: (k.startswith("g_"), by[k].get("parent") is None))])
        print("ลบ Agent:", call("POST", f"/api/flows/{QF}/agents/delete", {"ids": [a["id"] for a in rec["agents"].values()]}))
        for n in rec["notes"].values():
            call("DELETE", f"/api/flows/{QF}/notes/{n}")
        REC.rename(H / f"สร้างแล้ว_คืนแล้ว_{datetime.now():%Y%m%d-%H%M}.json")
        return print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
    files = build()
    if "--อัปเดต" in sys.argv:
        ops = []
        for k in MAIN:
            now = by[new_id(k)]["executor"]
            want = {**now, **{f: ex_of(k, files)[f] for f in ("scripts", "main")}}
            changed = [s["name"] for s in want["scripts"] if s not in now["scripts"]]
            print(MAIN[k][2], "ไฟล์ที่เปลี่ยน:", changed or "ไม่มี")
            if changed:
                ops.append({"k": "node", "id": new_id(k), "set": {"executor": want}})
        if "--go" not in sys.argv or not ops:
            return print("ดูอย่างเดียว" if ops else "ไม่มีอะไรเปลี่ยน")
        put(files)
        send(r0, ops)
        return print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])

    some = call("GET", f"/api/flows/{QF}/notes")["notes"]
    fake = {k: {"id": f"ag_{'0' * 14}{i:02d}", "name": "ลอง", "rev": "0" * 64} for i, k in enumerate(MAIN)}
    nodes, edges = plan(doc, files, fake, {"pick": some[0]["id"], "sent": some[1]["id"]})
    ids, old = [x["id"] for x in nodes + edges], set(by) | {e["id"] for e in doc["edges"]}
    base = {k: v for k, v in call("GET", f"/api/flows/{QF}").items() if k not in ("nodes", "edges")}
    put(files)  # ตัวตรวจผังดูว่าไฟล์มีจริง · ไฟล์ที่ไม่มีใครใช้ถูกกวาดเอง
    fresh = issues({**base, "nodes": doc["nodes"] + nodes, "edges": doc["edges"] + edges}) - issues({**base, "nodes": doc["nodes"], "edges": doc["edges"]})
    big = nodes[[n["parent"] for n in nodes].index(None)]
    over = [n["label"] for n in doc["nodes"] if n.get("parent") is None and n["x"] < big["x"] + big["w"] and big["x"] < n["x"] + n.get("w", 260)
            and n["y"] < big["y"] + big["h"] and big["y"] < n["y"] + n.get("h", 120)]
    checks = {"ไม่มีรอบรัน": True, "ไม่มีคนเปิดตั้งค่าของกรุ๊ปที่ก๊อป": not [k for k in r0["locks"] if k.get("key") in {n["id"] for n in doc["nodes"] if n["id"] in SRC or n.get("parent") in SRC}],
              "รหัสใหม่ไม่ซ้ำ": len(ids) == len(set(ids)) and not set(ids) & old, "ที่วางว่าง": not over,
              "ยังไม่มี Note ชื่อเดียวกัน": not {n["name"] for n in some} & {"เว็บที่เปิด", SENT},
              "ผังใหม่ไม่มี error หรือ warning ใหม่": not [i for i in fresh if i[0] != "info"]}
    for k, v in checks.items():
        print("  ✓" if v else "  ✗", k)
    print("ข้อใหม่:", sorted(fresh) or "ไม่มี", "· ทับ:", over or "ไม่มี")
    for n in nodes:
        print("  ", n["kind"], n["id"], "|", n["label"], "|", [p["name"] for p in (n.get("inputs") or [])], "→", [p["name"] for p in n["outputs"]], n.get("gate", {}).get("bucket", ""))
    print("ขาออกไป:", [by[e["to"]["node"]]["label"] for e in edges if e["to"]["node"] in by])
    if "--go" not in sys.argv:
        return print("ดูอย่างเดียว · ใส่ --go เพื่อวาง")
    if not all(checks.values()):
        sys.exit("ไม่วาง: เช็กไม่ผ่านข้างบน")
    (H / f"สำรอง_ผังก่อนวาง_{datetime.now():%Y%m%d-%H%M}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    rec = {"nodes": [n["id"] for n in nodes], "edges": [e["id"] for e in edges], "agents": {}, "notes": {}}
    save = lambda: REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")  # noqa: E731
    for key, name, text in (("pick", "เว็บที่เปิด", NOTE_PICK), ("sent", SENT, f"# {SENT}\n\nกล่อง 10.1 เขียนเอง · ล้างให้ว่าง = รอบหน้าส่งรายการเต็มอีกครั้ง\n")):
        n = call("POST", f"/api/flows/{QF}/notes", {"name": name, "text": text})
        rec["notes"][key] = (n.get("note") or n)["id"]
        save()
    for k, (_, _, label) in MAIN.items():
        a = call("POST", f"/api/flows/{QF}/agents", {"name": label, "category": f"10 · เฝ้าคู่แข่ง {NAME}", "def": ex_of(k, files)})
        a = a.get("agent", a)
        rec["agents"][k] = {"id": a["id"], "name": a["name"], "rev": a["rev"]}
        save()
    r0 = room()
    doc = r0["doc"]
    nodes, edges = plan(doc, files, rec["agents"], rec["notes"])
    order = sorted(nodes, key=lambda n: (n["kind"] != "group", n.get("parent") is not None))
    bad = send(r0, [{"k": "node", "id": n["id"], "set": body(n), "new": True} for n in order] + [{"k": "edge", "id": e["id"], "v": body(e)} for e in edges])
    now = call("GET", f"/api/flows/{QF}")
    N, E = {n["id"]: n for n in now["nodes"]}, {e["id"]: e for e in now["edges"]}
    print("ไม่ตรงที่ตั้งใจ:", [x["id"] for x in nodes if N.get(x["id"]) != x] + [x["id"] for x in edges if E.get(x["id"]) != x] or "ไม่มี",
          "· ของเดิมไม่เปลี่ยน:", all(N.get(n["id"]) == n for n in doc["nodes"]) and all(E.get(e["id"]) == e for e in doc["edges"]), "· ห้องไม่รับ:", bad or "ไม่มี")
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])


if __name__ == "__main__":
    main()
