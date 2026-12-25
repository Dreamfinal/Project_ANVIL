"""เฝ้า 1 · แปะสติ๊กเกอร์ Good/Bad หน้าชื่อ 18 เว็บ และสร้างกรุ๊ปแบบ ryt9 ให้ทุกเว็บที่ดึงได้ (คุณTop 13 ธ.ค. 2569 "ถูกแล้ว เริ่มเลย")

ก๊อปกรุ๊ป 1 · ryt9 (กรุ๊ปใหญ่ + 1ก + 1ข ทุกกล่อง ทุกเกต ท่อข้างใน) จากผังตอนนี้ แล้วเปลี่ยนเฉพาะชื่อ สคริปต์ Agent Note และถังจำเป็นของเว็บนั้น
ยังไม่ต่อท่อไปกล่องถัดไป: ใบข่าวไปรอที่ 📥 "ใบข่าว <เว็บ> · รอต่อท่อ" ข้างกรุ๊ป (ปล่อยปลายท่อว่าง ANVIL เตือนว่าของจะหาย) · ไม่แตะกรุ๊ป ryt9 กล่อง Agent 18 ตัว และกรุ๊ป 7 เว็บของคุณBig
  python สร้างกรุ๊ป.py          ดูอย่างเดียว: เช็ก + ลองผังใหม่บนสำเนา
  python สร้างกรุ๊ป.py --go     สำรอง → สร้าง Note + Agent → ใส่ผัง → ตรวจ
  python สร้างกรุ๊ป.py --คืน    ลบของที่สคริปต์นี้สร้างทั้งหมด (กรุ๊ป สติ๊กเกอร์ Agent Note · ประวัติในถังจำไม่ลบ)
หยุดเองถ้า: มีรอบรัน · มีคนเปิดตั้งค่าของ ryt9 · รหัสใหม่มีอยู่แล้ว · ผังใหม่มี error หรือ warning ใหม่"""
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
from สร้างไฟล์ import build  # noqa: E402

API, F = "http://127.0.0.1:8790", "เฝ้า 1 เฝ้าคู่แข่ง"
QF, CID = urllib.parse.quote(F), "claude-site-groups"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
REC = H / "สร้างแล้ว.json"
SRC = ("g_337ha563d", "g_ryt9_list", "g_ryt9_make")
B11, B14, G12, G13 = "b_p85y4w63d", "b_xu84tk63d", "t_z4q3r263d", "t_vo5weh63d"
DONE = json.loads(REC.read_text(encoding="utf-8")) if REC.is_file() else {"sites": {}, "nodes": [], "edges": []}
ALL = build()
NUM = {s: 11 + i for i, s in enumerate([s for s in ALL if s != "coindesk"] + ["coindesk"])}  # 11–18 รอบแรก · CoinDesk มาทีหลัง = 19
SITES = {s: ALL[s] for s in sorted(ALL, key=NUM.get) if s not in DONE["sites"]}  # รันซ้ำ = สร้างเฉพาะเว็บที่ยังไม่มีกรุ๊ป
COLS, X0, DX, Y0, DY = 3, -6474, 2580, 3850, 970  # ใต้กรุ๊ป ryt9 · แถวละ 3 กรุ๊ป
G2 = "g_0mno6mt3h"
VERDICT = {  # กล่องในกรุ๊ป 2 → ผลลองจริง 13–14 ธ.ค. 2569
    "2.1 เฝ้า · AP": "bad", "2.2 เฝ้า · BBC": "good", "2.3 เฝ้า · Bloomberg": "bad", "2.4 เฝ้า · CNA": "good", "2.5 เฝ้า · CNBC": "good",
    "2.6 เฝ้า · CoinDesk": "good", "2.7 เฝ้า · Daily Upside": "good", "2.8 เฝ้า · Doomberg": "bad", "2.9 เฝ้า · FTM": "bad",
    "2.10 เฝ้า · Financial Times": "bad", "2.11 เฝ้า · Guardian": "good", "2.12 เฝ้า · Investing.com": "bad", "2.13 เฝ้า · Kitco": "good",
    "2.14 เฝ้า · MarketScreener": "bad", "2.15 เฝ้า · Nikkei Asia": "bad", "2.16 เฝ้า · Straits Times": "good", "2.17 เฝ้า · WSJ": "bad",
    "2.18 เฝ้า · Yahoo Finance": "good"}
STICK = 56  # สูง (px) · กว้าง = สูง x 84/34


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    req = urllib.request.Request(API + p, method=m, data=data,
                                 headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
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
    if call("GET", f"/api/flows/{QF}/server-run").get("run"):
        return "มีรอบที่ Server เริ่มเองกำลังรัน"
    rs = call("GET", f"/api/flows/{QF}/runs?limit=30")
    for x in rs if isinstance(rs, list) else rs["runs"]:
        st = call("GET", f"/api/runs/{x['run_id']}")["state"]
        if st not in ("stopped", "finished", "cancelled", "failed"):
            return f"รอบ {x['run_id']} ยัง {st}"
    return None


def scripts(slug, name):
    out = {}
    for box, f in ((B11, f"ดูรายชื่อ {name}.py"), (B14, f"ทำใบข่าว {name}.py")):
        b = (H / "กล่อง" / slug / f).read_bytes()
        out[box] = (f, b, {"type": "python", "scripts": [{"name": f, "sha256": hashlib.sha256(b).hexdigest(), "size": len(b)}], "main": f, "packages": []})
    return out


def copy_group(doc, slug, name, num, at, agents, note_id):
    """the ryt9 groups of `doc` with new ids, names and settings for one site: (nodes, edges)"""
    inside = [n for n in doc["nodes"] if n["id"] in SRC or n.get("parent") in SRC]
    ids = {n["id"]: f"{n['id'].split('_')[0]}_s{num}_{n['id'].split('_', 1)[1]}" for n in inside}
    for n in inside:
        for p in (n.get("inputs") or []) + (n.get("outputs") or []):
            if p["id"].startswith(("p_", "tp_")):  # เกตใช้ชื่อช่องตายตัว (in, out, got …)
                ids[p["id"]] = f"{p['id'].split('_')[0]}_s{num}_{p['id'].split('_', 1)[1]}"

    def say(s):
        s = s.replace("เฝ้าคู่แข่ง v2 ryt9", f"เฝ้าคู่แข่ง {name}").replace("ดูหน้ารวมข่าว ryt9", f"ดูรายชื่อข่าว {name}").replace("เว็บ ryt9", f"เว็บ {name}").replace("ryt9", name)
        for a in ("1ก", "1ข", "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1 ·"):
            s = s.replace(a, str(num) + a[1:])
        return s

    nodes = []
    for n in inside:
        m = copy.deepcopy(n)
        m["id"], m["parent"] = ids[n["id"]], ids.get(n.get("parent"))
        m["label"] = say(n["label"])
        if n.get("detail"):
            m["detail"] = say(n["detail"])
        for p in (m.get("inputs") or []) + (m.get("outputs") or []):
            p["id"], p["name"] = ids.get(p["id"], p["id"]), say(p["name"])
        if n.get("on_fail"):
            m["on_fail"] = ids[n["on_fail"]]
        if n["id"] == SRC[0]:
            m["x"], m["y"] = at
        if n["id"] in (B11, B14):
            m["executor"] = {**scripts(slug, name)[n["id"]][2], "agent": agents[n["id"]]}
        if n["id"] == B11:
            m["notes"] = [{"id": note_id, "mode": "code_rw"}]
            m["detail"] = f"จดรายชื่อข่าว {name} ของวันนี้และเมื่อวานพร้อมลิงก์ ไม่เข้าไปอ่าน · python ไม่ใช้ AI"
        if n["id"] == B14:
            m["detail"] = "เปิดหน้าข่าวที่ได้คิวหน้าเดียว คัดเนื้อข่าวตามต้นฉบับทุกย่อหน้า รายการข้อ และตาราง · เว็บกันหรือข่าวสมาชิก = พักงาน · python ไม่ใช้ AI"
        if n["id"] == G12:
            m["gate"]["bucket"] = f"v2 · ข่าว {name} ที่จองแล้ว"
        if n["id"] == G13:
            m["gate"]["bucket"] = f"v2 · หัวข้อข่าว {name}"
        nodes.append(m)
    edges = []
    for e in doc["edges"]:
        if e["from"]["node"] in ids and e["to"]["node"] in ids:
            end = lambda x: {"node": ids[x["node"]], "port": ids.get(x["port"], x["port"])}  # noqa: E731
            edges.append({**copy.deepcopy(e), "id": f"e_s{num}_{e['id'].split('_', 1)[1]}", "from": end(e["from"]), "to": end(e["to"])})
    return nodes, edges


def stickers(doc):
    g, out = next(n for n in doc["nodes"] if n["id"] == G2), []
    w = round(STICK * 84 / 34)
    boxes = {n["label"]: n for n in doc["nodes"] if n.get("parent") == G2 and n["kind"] == "box"}
    if set(boxes) != set(VERDICT):
        sys.exit(f"ชื่อกล่องในกรุ๊ป 2 ไม่ตรงที่คาด: {set(boxes) ^ set(VERDICT)}")
    for lab, v in VERDICT.items():
        n = boxes[lab]
        out.append({"id": f"s_site_{n['id'].split('_', 1)[1]}", "parent": None, "label": v.capitalize(), "x": g["x"] + n["x"] - w - 14, "y": g["y"] + n["y"] + 4,
                    "inputs": [], "outputs": [], "kind": "sticker", "sticker": {"mark": v, "size": STICK}})
    return out


def marks(doc):
    """สติ๊กเกอร์ที่แปะไว้แล้วแต่ผลเปลี่ยน: [(id, ค่าใหม่)]"""
    now = {n["id"]: n for n in doc["nodes"]}
    return [(s["id"], {"label": s["label"], "sticker": {**now[s["id"]]["sticker"], "mark": s["sticker"]["mark"]}})
            for s in stickers(doc) if s["id"] in now and now[s["id"]]["sticker"]["mark"] != s["sticker"]["mark"]]


def plan(doc, made):
    nodes, edges = stickers(doc), []
    nodes = [n for n in nodes if n["id"] not in DONE["nodes"]]  # สติ๊กเกอร์ที่แปะไว้แล้ว: เปลี่ยนแบบใน marks() ไม่แปะซ้ำ
    for slug, x in SITES.items():
        i = NUM[slug] - 11
        at = (X0 + DX * (i % COLS), Y0 + DY * (i // COLS))
        ns, es = copy_group(doc, slug, x["name"], NUM[slug], at, made[slug]["agents"], made[slug]["note"])
        num, big = NUM[slug], ns[[n["parent"] for n in ns].index(None)]
        keep = {"id": f"t_s{num}_ready", "kind": "gate", "parent": None, "label": f"ใบข่าว {x['name']} · รอต่อท่อ", "x": at[0] + big["w"] + 40, "y": at[1] + 300,
                "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "color": "#3d3b36"}}
        nodes += [*ns, keep]
        edges += [*es, {"id": f"e_s{num}_ready", "from": {"node": big["id"], "port": big["outputs"][0]["id"]}, "to": {"node": keep["id"], "port": "in"}}]
    return nodes, edges


if BACK:
    made = json.loads(REC.read_text(encoding="utf-8"))
    if running():
        sys.exit("ไม่คืน: " + running())
    r0 = room()
    have_n, have_e = {n["id"] for n in r0["doc"]["nodes"]}, {e["id"] for e in r0["doc"]["edges"]}
    top = lambda k: k.startswith("g_") and k.endswith(SRC[0][2:])  # noqa: E731 - children first, the big group last
    ops = [{"k": "edge", "id": k, "v": None} for k in made["edges"] if k in have_e]
    ops += [{"k": "node", "id": k, "del": True} for k in sorted(made["nodes"], key=lambda k: (k.startswith("g_"), top(k))) if k in have_n]
    send(r0, ops)
    ag = [a["id"] for s in made["sites"].values() for a in s["agents"].values()]
    print("ลบ Agent:", call("POST", f"/api/flows/{QF}/agents/delete", {"ids": ag}))
    for s in made["sites"].values():
        call("DELETE", f"/api/flows/{QF}/notes/{s['note']}")
    print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
    REC.rename(H / "สร้างแล้ว_คืนแล้ว.json")
    sys.exit(0)

busy, r0 = running(), room()
doc = r0["doc"]
src_ids = {n["id"] for n in doc["nodes"] if n["id"] in SRC or n.get("parent") in SRC}
fake = {s: {"agents": {b: {"id": f"ag_{'0' * 14}{i:02d}", "name": "ลอง", "rev": "0" * 64} for b in (B11, B14)}, "note": next(n["id"] for n in call("GET", f"/api/flows/{QF}/notes")["notes"])}
        for i, s in enumerate(SITES)}
nodes, edges = plan(doc, fake)
new_ids = [n["id"] for n in nodes] + [e["id"] for e in edges]
old_ids = {n["id"] for n in doc["nodes"]} | {e["id"] for e in doc["edges"]}
notes_now = {n["name"] for n in call("GET", f"/api/flows/{QF}/notes")["notes"]}


def issues(d):
    c = call("POST", "/api/compile", d)
    return {(i["level"], i["code"], i["message"]) for i in c.get("issues", [])}


base = {k: v for k, v in call("GET", f"/api/flows/{QF}").items() if k not in ("nodes", "edges")}
was = issues({**base, "nodes": doc["nodes"], "edges": doc["edges"]})
fresh = issues({**base, "nodes": doc["nodes"] + nodes, "edges": doc["edges"] + edges}) - was
checks = {"ไม่มีรอบรันค้าง": busy is None,
          "ไม่มีคนเปิดตั้งค่าของ ryt9": not [k for k in r0["locks"] if k.get("key") in src_ids],
          "รหัสใหม่ไม่ซ้ำกัน และยังไม่มีในผัง": len(new_ids) == len(set(new_ids)) and not set(new_ids) & old_ids,
          "ยังไม่มี Note ชื่อเดียวกัน": not notes_now & {x["note"] for x in SITES.values()},
          "ผังใหม่ไม่มี error หรือ warning ใหม่": not [i for i in fresh if i[0] != "info"]}
for k, v in checks.items():
    print("  ✓" if v else "  ✗", k)
print("ข้อใหม่:", sorted({(i[0], i[1], i[2][:120]) for i in fresh})[:12] or "ไม่มี")
print("จะเปลี่ยนสติ๊กเกอร์:", [(next(n["label"] for n in doc["nodes"] if n["id"] == "b_" + k[7:]), v["label"]) for k, v in marks(doc)])
print(f"จะเพิ่ม: สติ๊กเกอร์ {sum(n['kind'] == 'sticker' for n in nodes)} (รวม Good {sum(v == 'good' for v in VERDICT.values())} · Bad {sum(v == 'bad' for v in VERDICT.values())}) · กรุ๊ปเว็บ {len(SITES)}"
      f" · โหนด {len(nodes)} · ท่อ {len(edges)}")
for n in nodes:
    if n["kind"] == "group" and n["parent"] is None:
        print("  ", n["label"], (n["x"], n["y"]), "·", [m["label"] for m in nodes if m.get("parent") and m["parent"].split("_")[1] == n["id"].split("_")[1]])
if not GO:
    sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อสร้าง")
if not all(checks.values()):
    sys.exit("ไม่สร้าง: เช็กไม่ผ่านข้างบน")
(H / f"สำรอง_ผังก่อนสร้าง_{datetime.now():%Y%m%d-%H%M}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
made = DONE["sites"]
rec = {"sites": made, "nodes": DONE["nodes"] + new_ids[:len(nodes)], "edges": DONE["edges"] + new_ids[len(nodes):]}
for slug, x in SITES.items():
    num, ags = NUM[slug], {}
    head = f"# {x['note']}\n\nกล่อง {num}.1 เขียนเอง · ล้างให้ว่าง = รอบหน้าส่งรายการเต็มอีกครั้ง\n"
    note = call("POST", f"/api/flows/{QF}/notes", {"name": x["note"], "text": head})
    made[slug] = {"agents": ags, "note": (note.get("note") or note)["id"]}
    for box, label in ((B11, f"{num}.1 ดูรายชื่อข่าว {x['name']}"), (B14, f"{num}.4 ทำใบข่าว {x['name']}")):
        f, b, d = scripts(slug, x["name"])[box]
        call("PUT", f"/api/blobs/{d['scripts'][0]['sha256']}", raw=b)
        a = call("POST", f"/api/flows/{QF}/agents", {"name": label, "category": f"{num} · เฝ้าคู่แข่ง {x['name']}", "def": d})
        a = a.get("agent", a)
        ags[box] = {"id": a["id"], "name": a["name"], "rev": a["rev"]}
    REC.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
r0 = room()
nodes, edges = plan(r0["doc"], made)
body = lambda x: {k: v for k, v in x.items() if k != "id"}  # noqa: E731
order = sorted(nodes, key=lambda n: (n["kind"] != "group", n.get("parent") is not None))  # กรุ๊ปใหญ่ กรุ๊ปย่อย แล้วของข้างใน
bad = send(r0, [{"k": "node", "id": n["id"], "set": body(n), "new": True} for n in order] + [{"k": "node", "id": k, "set": v} for k, v in marks(r0["doc"])] + [{"k": "edge", "id": e["id"], "v": body(e)} for e in edges])
now = call("GET", f"/api/flows/{QF}")
N, E = {n["id"]: n for n in now["nodes"]}, {e["id"]: e for e in now["edges"]}
miss = [n["id"] for n in nodes if N.get(n["id"]) != n] + [e["id"] for e in edges if E.get(e["id"]) != e]
turned = dict(marks(doc))
miss += [k for k, v in turned.items() if any(N[k].get(f) != w for f, w in v.items())]
same = all(N.get(n["id"]) == n for n in doc["nodes"] if n["id"] not in turned) and all(E.get(e["id"]) == e for e in doc["edges"])
print("ไม่ตรงที่ตั้งใจ:", miss[:10] or "ไม่มี", "· ของเดิมไม่เปลี่ยน:", same)
print("ตรวจผัง", call("GET", f"/api/flows/{QF}/check")["counts"])
if bad or miss:
    sys.exit("สร้างไม่ครบ · ดูแล้วรัน สร้างกรุ๊ป.py --คืน")
print("เสร็จ" if same else "เสร็จ แต่ของเดิมบางอย่างเปลี่ยนระหว่างนั้น · ดูว่าใครแก้")
