"""ขั้น 3.5 (7 ธ.ค. 2569 · แบบขั้น3.5_ย่อยนักเจาะ.md): ย่อยนักเจาะลำต้นในโรงงานแล็บ "แล็บไม้บรรทัด เฝ้า 3" เป็น 3 ขั้น

- นักเจาะ 11 หมวด → ก. "3.x นักค้น · <หมวด>": กติกา ใหม่/ลำต้นย่อย/ลำต้นย่อย.rules.py · แบบฟอร์ม นักค้น.schema.json
  · คู่มือ ใหม่/ลำต้นย่อย/คู่มือนักค้น/<หมวด>.md · ตัวอย่าง ใหม่/ลำต้นย่อย/ตัวอย่างนักค้น/ · ทางออก ผลเจาะ เปลี่ยนชื่อเป็น ผลค้น
  (โมเดล ค้นเว็บ 🔗 ลิงก์ ทางออก ยืนยันไม่ได้ → 📥 3.13 และ พักงาน → 3.12 เหมือนเดิม)
- กล่องใหม่ในกรุ๊ปลำต้น: ข. "3.20 คนยกคำ" · ค. "3.21 คนเขียนลำต้น" (ไม่ออกเน็ต · Luna high เท่านักเจาะ · Agent ใหม่ในคลังของแล็บ)
  ท่อ: นักค้น 11 กล่อง (ผลค้น) → 3.20 → (ยกคำแล้ว) → 3.21 → (ผลเจาะ) ทางออกของกรุ๊ป → แก่นข่าว (กรุ๊ป 4 ไม่ต้องแก้)
  3.20 ยืนยันไม่ได้ → 📥 3.13 · พักงานของ 3.20 3.21 → 3.12
- ไม่แตะโรงงานจริง · ตรวจว่าแล็บไม่มีทางส่งไปโรงงานจริง · ตรวจผังด้วย anvil.compile.compile_flow · รันซ้ำได้ (ที่ทำแล้วไม่ทำซ้ำ)
- ก่อนลงจริงเก็บผังเดิมไว้ที่ ใหม่/ลำต้นย่อย/สำรอง_ผังก่อนขั้น35.json (ย้อนกลับ = PUT ไฟล์นี้กลับ + คืน Agent ของนักเจาะ)

python สร้างแล็บเฝ้า3_ขั้น35.py (ดูอย่างเดียว ไม่เขียนอะไรเลย) · --go (ลงจริง · ต้องให้คุณTop ตกลงก่อน)
"""
import copy
import hashlib
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
NEW = H / "ใหม่" / "ลำต้นย่อย"
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
OLD_RULES = H / "ใหม่" / "นักเจาะ" / "นักเจาะ.rules.py"  # กติกาของนักเจาะในแล็บตอนนี้ (ขั้น 3)
RULES = "ลำต้นย่อย.rules.py"
TRUNK, GROUP_OUT, HOLD, STORE = "g_v2w3_trunk", "p_v2w3_g3_out", "t_v2w3_hold3", "t_v2w3_unconf"
QB, WB = "b_v2w3_quote", "b_v2w3_write"  # กล่องใหม่ 3.20 · 3.21
BAK = NEW / "สำรอง_ผังก่อนขั้น35.json"
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p}")
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


# ---- ไฟล์ที่จะลง ----------------------------------------------------------------------------------------------------
blobs = {RULES: (NEW / RULES).read_bytes()}
for m in ("นักค้น", "คนยกคำ", "คนเขียนลำต้น"):
    blobs[f"{m}.schema.json"] = (NEW / f"{m}.schema.json").read_bytes()
examples = {p.name: p.read_bytes() for p in sorted((NEW / "ตัวอย่างนักค้น").glob("*.md"))}
blobs.update(examples)
ref = lambda n: {"name": n, "sha256": sha(blobs[n]), "size": len(blobs[n])}  # noqa: E731
manuals = {p.stem: p.read_text(encoding="utf-8") for p in (NEW / "คู่มือนักค้น").glob("*.md")}
MD_Q = (NEW / "คนยกคำ.AGENTS.md").read_text(encoding="utf-8")
MD_W = (NEW / "คนเขียนลำต้น.AGENTS.md").read_text(encoding="utf-8")
assert len(manuals) == 11 and len(examples) == 2, (sorted(manuals), sorted(examples))

d = call("GET", f"/api/flows/{q(LAB)}")
before_doc = copy.deepcopy(d)
N = {n["id"]: n for n in d["nodes"]}
diggers = [n for n in d["nodes"] if n["id"].startswith("b_v2w3_dig_")]
assert len(diggers) == 11, len(diggers)
old_sha, new_sha = sha(OLD_RULES.read_bytes()), sha(blobs[RULES])
print(f"แล็บ: {LAB} · {len(d['nodes'])} กล่อง/เกต · {len(d['edges'])} ท่อ")
print(f"กติกาใหม่ {RULES} {new_sha[:10]} · กติกานักเจาะ (ขั้น 3) {old_sha[:10]}")
print("\n== ก. นักเจาะ 11 กล่อง → นักค้น")
for n in diggers:
    r = n["executor"]["form"]["rules"]
    cat = n["id"].split("dig_", 1)[1]
    state = "ใหม่แล้ว" if r["sha256"] == new_sha else ("ของเดิม" if r["sha256"] == old_sha else "ไม่รู้จัก")
    assert state != "ไม่รู้จัก", f"{n['label']}: กติกาในแล็บไม่ใช่ของเดิมที่รู้จัก ({r['name']} {r['sha256'][:10]}) ไม่ทับ"
    assert cat in manuals, cat
    new_label = n["label"].replace("นักเจาะ", "นักค้น")
    print(f"  {n['label'][:30]:30} → {new_label:28} · ตอนนี้: {state} · คู่มือ {len(n['executor']['agents_md']):,} → "
          f"{len(manuals[cat]):,} ตัวอักษร · แบบฟอร์ม {n['executor']['form']['schema']['name']} → นักค้น.schema.json · "
          f"ทางออก ผลเจาะ → ผลค้น · Agent {n['executor']['agent']['id']}")
done = all(n["executor"]["form"]["rules"]["sha256"] == new_sha for n in diggers) and QB in N and WB in N
print(f"\n== ข ค. กล่องใหม่: {QB} 3.20 คนยกคำ ({'มีแล้ว' if QB in N else 'จะสร้าง'}) · {WB} 3.21 คนเขียนลำต้น "
      f"({'มีแล้ว' if WB in N else 'จะสร้าง'}) · Luna high · ไม่ออกเน็ต · Agent ใหม่ 2 ตัวในคลังของแล็บ")
print(f"   คู่มือ 3.20 {len(MD_Q):,} ตัวอักษร · 3.21 {len(MD_W):,} ตัวอักษร · ไฟล์ที่จะอัป {len(blobs)} ไฟล์: {', '.join(blobs)}")


# ---- ผังใหม่ (ทำบนสำเนาในเครื่องก่อนทุกครั้ง: ดูอย่างเดียวก็ตรวจผังได้) -----------------------------------------------------
def plan(doc: dict, ex: dict) -> tuple[dict, list]:
    """ผังหลังขั้น 3.5 · ex = executor ของแต่ละกล่อง {node id: executor} · คืน (ผัง, รายการที่เปลี่ยน)"""
    doc = copy.deepcopy(doc)
    nodes = {n["id"]: n for n in doc["nodes"]}
    say = []
    for n in [x for x in doc["nodes"] if x["id"].startswith("b_v2w3_dig_")]:
        cat = n["id"].split("dig_", 1)[1]
        out_port = next(o for o in n["outputs"] if o["id"] == f"p_{n['id'][2:]}_out")
        out_port["name"] = "ผลค้น"
        n["label"] = n["label"].replace("นักเจาะ", "นักค้น")
        n["detail"] = (f"นักค้นลำต้นหมวด {cat} (ขั้น 3.5 ก) · ค้นเว็บอิสระ เดินบันได 5 ขั้น · ตอบแค่แหล่ง ≤ 8 (+ subcat สมุดคิด) "
                       "โปรแกรมตัดแหล่งที่ใช้ไม่ได้ ดึงทุกหน้ามาเก็บใน ต้นฉบับ/ หน้าที่ดึงไม่ได้ตัดทิ้ง (ขั้นต่อไปไม่เห็น) · ส่ง _แหล่งลำต้น-<id>.json "
                       "→ 3.20 คนยกคำ · ดึงได้ 0 หน้า: ครั้งแรกค้นใหม่ ครั้งต่อไป = ยืนยันไม่ได้ → 3.13")
        n["executor"] = ex[n["id"]]
        for e in doc["edges"]:
            if e["from"] == {"node": n["id"], "port": out_port["id"]}:
                e["to"] = {"node": QB, "port": "p_v2w3_quote_in"}
        say.append(f"{n['id']}: ป้าย นักค้น · ทางออก ผลค้น → 3.20 · กติกา/แบบฟอร์ม/คู่มือ/ตัวอย่างใหม่")
    ys = [nodes[n]["y"] for n in nodes if n.startswith("b_v2w3_dig_")]
    mid = (min(ys) + max(ys)) // 2
    new_boxes = {
        QB: {"label": "3.20 คนยกคำ", "x": 1035, "y": mid - 260, "ex": ex[QB],
             "detail": "ขั้น 3.5 ข (กล่องเดียวทุกหมวด · ไม่ออกเน็ต): อ่านหน้าที่นักค้นดึงมา (แนบเป็นไฟล์) แล้วจดข้อเท็จจริง T พร้อมคำยก · "
                       "โปรแกรมหาคำยกในหน้าที่ AI เห็นจริง ไม่พบ/ชื่อสำนักข่าว/ยาวเกิน = ตัดข้อนั้น ไม่ตีกลับ · "
                       "ด่านกลาง: เหลือ 0 ข้อ = ยืนยันไม่ได้ → 3.13 · ส่ง _ข้อเท็จจริงคัด-<id>.json → 3.21",
             "inputs": [{"id": "p_v2w3_quote_in", "name": "ผลค้น", "required": True}],
             "outputs": [{"id": "p_v2w3_quote_out", "name": "ยกคำแล้ว"}, {"id": "p_v2w3_quote_unconf", "name": "ยืนยันไม่ได้"},
                         {"id": "p_v2w3_quote_park", "name": "พักงาน"}], "on_fail": "p_v2w3_quote_park"},
        WB: {"label": "3.21 คนเขียนลำต้น", "x": 1035, "y": mid + 40, "ex": ex[WB],
             "detail": "ขั้น 3.5 ค (กล่องเดียวทุกหมวด · ไม่ออกเน็ต): เห็นแค่ใบงาน ข่าวต้นทาง และข้อเท็จจริงที่ตรวจแล้ว · เขียนคำตอบสั้น + 5 ส่วน "
                       "อ้าง [T..] · โปรแกรมตัดข้ออ้างที่พิงรหัสที่ไม่มีและชื่อสำนักข่าวเอง ไม่ตีกลับ · ส่ง ผลเจาะ-<id>.md + "
                       "_ข้อเท็จจริงลำต้น-<id>.json ตามสัญญาไฟล์เดิมของนักเจาะ → แก่นข่าว",
             "inputs": [{"id": "p_v2w3_write_in", "name": "ยกคำแล้ว", "required": True}],
             "outputs": [{"id": "p_v2w3_write_out", "name": "ผลเจาะ"}, {"id": "p_v2w3_write_park", "name": "พักงาน"}],
             "on_fail": "p_v2w3_write_park"},
    }
    for bid, b in new_boxes.items():
        node = {"id": bid, "kind": "box", "parent": TRUNK, "label": b["label"], "detail": b["detail"], "x": b["x"], "y": b["y"],
                "inputs": b["inputs"], "outputs": b["outputs"], "trigger": "each", "concurrency": None, "requires": [],
                "on_fail": b["on_fail"], "executor": b["ex"]}
        if bid in nodes:
            nodes[bid].update({k: v for k, v in node.items() if k not in ("x", "y")})
            say.append(f"{bid}: มีแล้ว อัปเดตค่าที่ตั้ง")
        else:
            doc["nodes"].append(node)
            say.append(f"{bid}: กล่องใหม่ {b['label']} ที่ ({b['x']}, {b['y']})")
    edges = {"e_v2w3_quote_out": ((QB, "p_v2w3_quote_out"), (WB, "p_v2w3_write_in")),
             "e_v2w3_quote_unconf": ((QB, "p_v2w3_quote_unconf"), (STORE, "in")),
             "e_v2w3_quote_park": ((QB, "p_v2w3_quote_park"), (HOLD, "in")),
             "e_v2w3_write_out": ((WB, "p_v2w3_write_out"), (TRUNK, GROUP_OUT)),
             "e_v2w3_write_park": ((WB, "p_v2w3_write_park"), (HOLD, "in"))}
    doc["edges"] = [e for e in doc["edges"] if e.get("id") not in edges]
    for eid, (a, b) in edges.items():
        doc["edges"].append({"id": eid, "from": {"node": a[0], "port": a[1]}, "to": {"node": b[0], "port": b[1]}})
        say.append(f"ท่อ {eid}: {a[0]}.{a[1]} → {b[0]}.{b[1]}")
    return doc, say


def agent_def(md: str, schema: str, internet: bool, model: str, effort: str) -> dict:
    return {"type": "agent", "provider": "codex", "model": model, "effort": effort, "agents_md": md, "internet": internet,
            "answer": "form", "form": {"schema": ref(schema), "rules": ref(RULES)}}


def digger_def(cur: dict, cat: str) -> dict:
    nd = copy.deepcopy(cur)
    nd["agents_md"] = manuals[cat]
    nd["form"] = {"schema": ref("นักค้น.schema.json"), "rules": ref(RULES)}
    nd["examples"] = [ref(n) for n in examples]
    nd.pop("agent", None)
    return nd


def check(doc: dict) -> list:
    """ตรวจผัง: ไม่มีทางส่งไปโรงงานจริง · ท่อชี้กล่องและช่องที่มีจริง · compile_flow ของ Server"""
    sends = [((n.get("gate") or {}).get("factory"), n["label"]) for n in doc["nodes"] if (n.get("gate") or {}).get("type") == "send"]
    assert not [s for s in sends if s[0] in REAL], sends
    ports = {(n["id"], p["id"]) for n in doc["nodes"] for p in [*(n.get("inputs") or []), *(n.get("outputs") or [])]}
    bad = [e["id"] for e in doc["edges"] if (e["from"]["node"], e["from"]["port"]) not in ports
           or (e["to"]["node"], e["to"]["port"]) not in ports]
    assert not bad, f"ท่อที่ชี้ช่องที่ไม่มี: {bad}"
    sys.path.insert(0, str(H.parents[1] / "server"))
    from anvil.compile import compile_flow  # noqa: E402  (แล็บไม่ได้เปิดให้ทีม /check จึง 404 · ตรวจผังในเครื่องแทน)
    res = compile_flow(doc)  # {"ok": bool, "issues": [{level, code, message, node, edge}], ...}
    out = [(i.get("level"), i.get("code"), i.get("message"), i.get("node")) for i in res.get("issues") or []]
    print(f"ตรวจผัง: ส่งไป {sends} · ท่อ {len(doc['edges'])} เส้นชี้ช่องที่มีจริงทุกเส้น · compile_flow ok={res.get('ok')} · "
          f"กล่องที่รันได้ {len(res.get('boxes') or {})} · ข้อสังเกต {out or 'ไม่มี'}")
    assert res.get("ok"), out
    return out


# ดูอย่างเดียว: ผังใหม่บนสำเนา (Agent ของกล่องใหม่ยังไม่มีรหัส ใช้รหัสชั่วคราว) แล้วตรวจผังเหมือนตอนลงจริง
cur_ex = {n["id"]: n["executor"] for n in diggers}
model = (diggers[0]["executor"].get("model"), diggers[0]["executor"].get("effort"))
draft_ex = {n["id"]: {**digger_def(cur_ex[n["id"]], n["id"].split("dig_", 1)[1]), "agent": cur_ex[n["id"]]["agent"]} for n in diggers}
draft_ex[QB] = {**agent_def(MD_Q, "คนยกคำ.schema.json", False, *model), "agent": {"id": "ag_(ใหม่)", "name": "v2 · 3.20 คนยกคำ", "rev": "-"}}
draft_ex[WB] = {**agent_def(MD_W, "คนเขียนลำต้น.schema.json", False, *model),
                "agent": {"id": "ag_(ใหม่)", "name": "v2 · 3.21 คนเขียนลำต้น", "rev": "-"}}
draft, say = plan(d, draft_ex)
print("\n== สิ่งที่จะเปลี่ยนในผัง")
for x in say:
    print("  " + x)
retarget = [e["id"] for e in d["edges"] if e["from"]["node"].startswith("b_v2w3_dig_") and e["from"]["port"].endswith("_out")]
print(f"  ท่อเดิมที่เปลี่ยนปลาย (นักค้น → 3.20 แทนทางออกกรุ๊ป): {len(retarget)} เส้น ({', '.join(retarget[:3])} …)")
print(f"\nผังหลังเปลี่ยน: {len(draft['nodes'])} กล่อง/เกต · {len(draft['edges'])} ท่อ")
check(draft)
if not GO:
    sys.exit("\nดูอย่างเดียว ไม่ได้เขียนอะไร (ใส่ --go เพื่อลงจริง · ต้องให้คุณTop ตกลงก่อน)" + (" · ลงไว้แล้ว" if done else ""))

# ---- ลงจริง ---------------------------------------------------------------------------------------------------------
if not BAK.exists():
    BAK.write_text(json.dumps(before_doc, ensure_ascii=False, indent=1), encoding="utf-8")
    print("สำรองผังเดิมแล้ว:", BAK.name)
for n, b in blobs.items():
    call("PUT", f"/api/blobs/{sha(b)}", raw=b, ctype="application/octet-stream")
lib = {a["id"]: a for a in call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": sorted({e["agent"]["id"] for e in cur_ex.values()})})["agents"]}
real_ex = {}
for n in diggers:
    aid, cat = cur_ex[n["id"]]["agent"]["id"], n["id"].split("dig_", 1)[1]
    cur = lib[aid]
    nd = digger_def(cur["def"], cat)
    name = cur["name"].replace("นักเจาะ", "นักค้น")
    got = call("PUT", f"/api/flows/{q(LAB)}/agents/{aid}", {"name": name, "def": nd, "base": cur["rev"]})
    ag = got.get("agent", got)
    real_ex[n["id"]] = {**nd, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
    print("Agent ขึ้นรุ่น:", ag["name"], ag["rev"][:10])
have = {a["name"]: a for a in call("GET", f"/api/flows/{q(LAB)}/agents").get("agents", [])}
cat_name = lib[cur_ex[diggers[0]["id"]]["agent"]["id"]].get("category") or ""
for bid, name, md, sch in ((QB, "v2 · 3.20 คนยกคำ", MD_Q, "คนยกคำ.schema.json"), (WB, "v2 · 3.21 คนเขียนลำต้น", MD_W, "คนเขียนลำต้น.schema.json")):
    nd = agent_def(md, sch, False, *model)
    if name in have:
        cur = call("POST", f"/api/flows/{q(LAB)}/agents/full", {"ids": [have[name]["id"]]})["agents"][0]
        ag = call("PUT", f"/api/flows/{q(LAB)}/agents/{cur['id']}", {"def": nd, "base": cur["rev"]})
    else:
        ag = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": name, "category": cat_name, "total": 1, "def": nd})
    ag = ag.get("agent", ag)
    real_ex[bid] = {**nd, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
    print("Agent:", ag["name"], ag["id"], ag["rev"][:10])
d = call("GET", f"/api/flows/{q(LAB)}")  # อ่านใหม่ก่อนเขียน (ระหว่างนี้ผังอาจเปลี่ยน)
final, _ = plan(d, real_ex)
call("PUT", f"/api/flows/{q(LAB)}", final)

# ---- ตรวจหลังลง -----------------------------------------------------------------------------------------------------
d = call("GET", f"/api/flows/{q(LAB)}")
wrong = [n["label"] for n in d["nodes"] if n["id"].startswith("b_v2w3_dig_") or n["id"] in (QB, WB)
         if n["executor"]["form"]["rules"]["sha256"] != new_sha]
assert not wrong, wrong
check(d)
print("ลงขั้น 3.5 แล้ว · ย้อนกลับ: PUT", BAK.name, "กลับ แล้วคืน Agent ของนักเจาะ 11 ตัวจากประวัติ (🛡 past.py เก็บ def เดิมไว้)")
