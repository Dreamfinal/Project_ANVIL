"""ย้ายสาย v2 จากแล็บขึ้นโรงงานจริง (12 ธ.ค. 2569 · แผน work/แผนย้ายขึ้นของจริง_12ธค.md ขั้น 4–5 · คุณTop "ใช้แบบนี้ ไปขั้นต่อ")

ย้ายเฉพาะกรุ๊ปสาย v2 ของเรา ไม่แตะสายบนของทีม:
  เฝ้า 1  กรุ๊ป "4 · คัดข่าว v2"   4.1ก ติดป้าย → 4.1ข News Value รุ่น 2.8 → 4.1ค เทียบซ้ำ → 🗂 ตู้ (เรียงตามคิว) · วาล์ว v2 เปิด · ตู้ส่งออก
                                   + แปะ Note "ข่าว ryt9 ที่ส่งในรายการแล้ว" คืนกล่อง 1.1 ของกรุ๊ป ryt9 v2 (หลุดไปตั้งแต่ 8 ธ.ค.)
  เฝ้า 2  กรุ๊ป "2 · ตั้งประเด็น v3"  2.0ก → 2.0ข → 2.0ค หัวหน้า รุ่น 3 → 2.1 → 2.2 → 2.4 (รุ่นแช่แข็ง)
  เฝ้า 3  กรุ๊ป "3 · ลำต้น v2"       นักค้น 11 หมวด → 3.20 คนยกคำ → 3.21 คนเขียน · 3.13 จอด · ทางออกกรุ๊ปไป 📥 หยุดหลังลำต้น (ช่องออกปิด)
                                   แทนท่อเดิมที่ไปแก่นข่าว v2 (กรุ๊ปแก่นข่าว กิ่ง ตรวจ ไม่แตะ แค่ไม่มีของไหลเข้า)
กล่องที่ย้าย: เอาทั้งกล่องจากแล็บ (คู่มือ แบบฟอร์ม กติกา ทางออก) · Agent ใหม่ในคลังของโรงงานจริง (ไม่ทับ Agent เดิม)
เกตที่เป็นของจริงคงไว้: 🛢 4.0 (ถังจริง) · เกตส่ง · ช่องรับ · กรุ๊ป · ท่อขาเข้าขาออกของกรุ๊ป
Note: ใช้ Note ชื่อเดียวกันของโรงงานจริง · ไม่มีก็สร้างจากเนื้อของแล็บ (ลำดับคิว · ทะเบียนผู้อ่าน)

  python ย้าย.py <เฝ้า1|เฝ้า2|เฝ้า3> [--ที่ "<ชื่อโรงงาน>"] [--go]   ดูอย่างเดียว / ย้ายจริง (สำรองก่อนทุกครั้ง)
  python ย้าย.py <…> ย้อนกลับ <ไฟล์สำรอง> [--ที่ …] [--go]           ใส่ผังที่สำรองไว้คืน (Agent ที่เพิ่มไว้ยังอยู่ในคลัง ไม่ได้ใช้)
--ที่ = โรงงานปลายทางอื่น (ใช้ลองกับสำเนาของจริงก่อนวันย้าย) · ไม่ใส่ = โรงงานจริง
รัน: cd work/ย้ายขึ้นของจริง_12ธค && PYTHONIOENCODING=utf-8 ../../server/.venv/Scripts/python.exe ย้าย.py …
"""
import copy
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
API = "http://127.0.0.1:8790"
q = urllib.parse.quote
LAYOUT = {"x", "y", "w", "h"}

SPEC = {
    "เฝ้า1": {
        "real": "เฝ้า 1 เฝ้าคู่แข่ง", "lab": "แล็บผัง เฝ้า 1", "group": "g_v2w1_cut",
        "take": ["b_v2w1_41", "b_v2w1_41b", "b_v2w1_41c", "t_v2w1_cab", "t_v2w1_cut", "t_v2w1_park", "t_v2w1_dup"],
        "keep": ["t_v2w1_mem", "t_v2_send_w1", "t_v2w1_valve"],  # ของจริง (ถังจริง · ส่งไปเฝ้า 2 จริง)
        "lab_only": ["t_lab1_in"],
        # 4.1ข ใช้รุ่น 2.8 ที่ลองแล้วในแล็บเล็ก (Agent ของ "แล็บ 4.1ข รุ่น 2.8") ไม่ใช่รุ่น 2.7 ของแล็บผัง
        "agent_from": {"b_v2w1_41b": ("แล็บ 4.1ข รุ่น 2.8", "b_v2w1_41b")},
        "gate_set": {"t_v2w1_cab": {"open": True}, "t_v2w1_valve": {"open": True}},
        "note_attach": {"b_p85y4w63d": [("ข่าว ryt9 ที่ส่งในรายการแล้ว", "code_rw")]},
    },
    "เฝ้า2": {
        "real": "เฝ้า 2 ตั้งประเด็น", "lab": "แล็บไม้บรรทัด เฝ้า 2", "group": "g_v2w2_g",
        "take": ["b_v2w2_20a", "b_v2w2_20b", "b_v2w2_20c", "t_v2w2_stop", "t_v2w2_short", "t_v2w2_chiefpark", "b_v2w2_21", "b_v2w2_22"],
        "keep": ["b_v2w2_24", "t_v2w2_park"],
        "lab_only": [],
    },
    "เฝ้า3": {
        "real": "เฝ้า 3 เจาะข้อมูล", "lab": "แล็บไม้บรรทัด เฝ้า 3", "group": "g_v2w3_trunk",
        "take": [f"b_v2w3_dig_{c}" for c in ("central-bank", "economic-data", "economy", "forex", "commodity", "stock-market", "stocks",
                                             "crypto", "investment", "geopolitics", "people")] + ["b_v2w3_quote", "b_v2w3_write", "t_v2w3_unconf"],
        "keep": ["t_v2w3_cat", "t_v2w3_hold3"],
        "lab_only": ["b_v2w3_event", "t_w3_in_write", "t_w3_in_event", "t_w3_stopevent"],
        "rules_prefix": "0b6df2cd24",  # กติกาลำต้นที่ล็อกไว้ (ล็อกกติกา_ขั้น0.md ข้อ ข2)
        "stop_after": {"id": "t_w3_stoptrunk", "label": "หยุดหลังลำต้น v2", "edge": "e_v2w3_040", "from": ("g_v2w3_trunk", "p_v2w3_g3_out")},
    },
}


def call(m, p, b=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (None if b is None else json.dumps(b, ensure_ascii=False).encode())
    req = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:2000]}")


def flow(name):
    d = call("GET", f"/api/flows/{q(name)}")
    return d.get("flow", d)


def subtree(d, root):
    kids = {}
    for n in d["nodes"]:
        kids.setdefault(n.get("parent"), []).append(n["id"])
    out, st = [], [root]
    while st:
        i = st.pop()
        out.append(i)
        st += kids.get(i, [])
    return set(out)


def full_agent(factory, aid):
    return call("POST", f"/api/flows/{q(factory)}/agents/full", {"ids": [aid]})["agents"][0]


def check_busy(name):
    """งานที่ยังไม่จบในโรงงาน · ไม่นับงาน HELD ของรอบที่ถูกหยุดแล้ว (ANVIL คิดสถานะรอบจากงาน · server/anvil/queue.py)"""
    from pymongo import MongoClient  # noqa: PLC0415
    c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true")
    db = c[c["anvil"].factory_dbs.find_one({"name": name})["db"]]
    live = set()
    for j in db.jobs.find({"status": {"$nin": ["DONE", "FAILED", "DEAD", "CANCELLED"]}}, {"run_id": 1, "status": 1}):
        if j["status"] == "HELD" and call("GET", f"/api/runs/{j['run_id']}").get("state") == "stopped":
            continue
        live.add(j["run_id"])
    return sorted(live)


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if "--ที่" in sys.argv:
    i = sys.argv.index("--ที่")
    target_override = sys.argv[i + 1]
    args = [a for a in args if a != target_override]
else:
    target_override = None
GO = "--go" in sys.argv
if not args or args[0] not in SPEC:
    sys.exit(__doc__)
S = SPEC[args[0]]
TARGET = target_override or S["real"]
REAL_NAMES = {s["real"] for s in SPEC.values()} | {"เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ", "เฝ้า 3.1 ต้นไม้"}
print(f"โรงงานปลายทาง: {TARGET}" + (" (โรงงานจริง)" if TARGET in REAL_NAMES else " (สำเนาสำหรับลอง)"))

# ---- ย้อนกลับ ---------------------------------------------------------------------------------------------------
if len(args) > 1 and args[1] == "ย้อนกลับ":
    back = json.loads(Path(args[2]).read_text(encoding="utf-8"))
    if back["factory"] != TARGET:
        sys.exit(f"ไฟล์สำรองเป็นของ {back['factory']} ไม่ใช่ {TARGET}")
    print(f"จะใส่ผังที่สำรองเมื่อ {back['at']} คืน ({len(back['flow']['nodes'])} กล่อง/เกต · {len(back['flow']['edges'])} ท่อ)")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    call("PUT", f"/api/flows/{q(TARGET)}", back["flow"])
    now = flow(TARGET)
    same = json.dumps(now, sort_keys=True, ensure_ascii=False) == json.dumps(back["flow"], sort_keys=True, ensure_ascii=False)
    print("ใส่คืนแล้ว · ผังตรงกับที่สำรองทุกตัว" if same else "ใส่คืนแล้ว แต่ผังที่อ่านกลับมาต่างจากที่สำรอง ต้องดูเอง")
    sys.exit(0 if same else 1)

# ---- เตรียม (อ่านอย่างเดียว) --------------------------------------------------------------------------------------
real, lab = flow(TARGET), flow(S["lab"])
RN, LN = {n["id"]: n for n in real["nodes"]}, {n["id"]: n for n in lab["nodes"]}
G = S["group"]
assert G in RN and G in LN, f"ไม่มีกรุ๊ป {G}"
missing = [i for i in S["take"] + S["keep"] if i not in (LN if i in S["take"] else RN)]
if missing:
    sys.exit(f"หยุด: ไม่พบ {missing}")
lab_scope = subtree(lab, G) - set(S["lab_only"])
real_scope = subtree(real, G)
extra_real = real_scope - {G} - set(S["take"]) - set(S["keep"])
print(f"กรุ๊ป {RN[G].get('label')} · ของจริงมี {len(real_scope)} · แล็บมี {len(lab_scope)} · กล่องของจริงที่จะถูกแทน/ลบ {sorted(extra_real)}")
lab_notes = {n["id"]: n for n in call("GET", f"/api/flows/{q(S['lab'])}/notes")["notes"]}
real_notes = {n["name"]: n for n in call("GET", f"/api/flows/{q(TARGET)}/notes")["notes"]}

# Agent ที่จะลง: def ของแล็บทุกตัวอักษร (4.1ข เอาจากแล็บเล็กรุ่น 2.8)
plan_agents = {}
for i in S["take"]:
    n = LN[i]
    if n.get("kind") != "box":
        continue
    src_factory, src_node = S.get("agent_from", {}).get(i, (S["lab"], i))
    src = flow(src_factory) if src_factory != S["lab"] else lab
    sn = next(x for x in src["nodes"] if x["id"] == src_node)
    ag = full_agent(src_factory, sn["executor"]["agent"]["id"])
    plan_agents[i] = (ag, sn)
    form = (ag["def"].get("form") or {})
    if S.get("rules_prefix") and form.get("rules") and not form["rules"]["sha256"].startswith(S["rules_prefix"]) and i.startswith(("b_v2w3_dig_", "b_v2w3_quote", "b_v2w3_write")):
        sys.exit(f"หยุด: กติกาของ {i} ({form['rules']['sha256'][:10]}) ไม่ตรงรุ่นที่ล็อก {S['rules_prefix']}")
    print(f"  Agent {i}: {ag['name']} · rules {(form.get('rules') or {}).get('sha256', '-')[:10]} · จาก {src_factory}")
busy = check_busy(TARGET)
if busy:
    sys.exit(f"หยุด: มีรอบที่ยังวิ่งอยู่ใน {TARGET}: {busy}")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go)")

# ---- สำรองก่อน (ผัง + คลัง Agent + Note) ----------------------------------------------------------------------------
stamp = time.strftime("%Y%m%d-%H%M%S")
backup = H / "สำรอง" / f"{args[0]}_{TARGET.replace(' ', '_')}_{stamp}.json"
backup.parent.mkdir(exist_ok=True)
lib_now = call("GET", f"/api/flows/{q(TARGET)}/agents")["agents"]
backup.write_text(json.dumps({"factory": TARGET, "at": stamp, "flow": real,
                              "agents": call("POST", f"/api/flows/{q(TARGET)}/agents/full", {"ids": [a["id"] for a in lib_now]})["agents"] if lib_now else [],
                              "notes": list(real_notes.values())}, ensure_ascii=False), encoding="utf-8")
print("สำรองที่", backup)


# ---- Note ------------------------------------------------------------------------------------------------------
def note_id(name, text_if_new):
    if name in real_notes:
        return real_notes[name]["id"]
    r = call("POST", f"/api/flows/{q(TARGET)}/notes", {"name": name, "text": text_if_new})
    nid = r.get("note", r)["id"]
    real_notes[name] = {"id": nid, "name": name}
    print("  สร้าง Note", name, nid)
    return nid


# ---- Agent ในคลังของโรงงานปลายทาง (ไม่ทับ Agent เดิม · def ตรงกับตัวเดิมที่มีแล้ว = ใช้ตัวเดิม) ---------------------------
lib = {a["name"]: a for a in lib_now}
made = {}
for i, (ag, sn) in plan_agents.items():
    name = f"{ag['name']} · ย้าย 12ธค"
    if name in lib:
        cur = full_agent(TARGET, lib[name]["id"])
        if json.dumps(cur["def"], sort_keys=True) != json.dumps(ag["def"], sort_keys=True):
            cur = call("PUT", f"/api/flows/{q(TARGET)}/agents/{cur['id']}", {"def": ag["def"], "base": cur["rev"]})
            cur = cur.get("agent", cur)
    else:
        cur = call("POST", f"/api/flows/{q(TARGET)}/agents", {"name": name, "category": ag.get("category") or "", "total": 1, "def": ag["def"]})
        cur = cur.get("agent", cur)
        lib[name] = cur
    made[i] = cur

# ---- ผังใหม่ ---------------------------------------------------------------------------------------------------
new = copy.deepcopy(real)
new["nodes"] = [n for n in new["nodes"] if n["id"] not in extra_real and n["id"] not in S["take"]]
for i in S["take"]:
    n = copy.deepcopy(LN[i])
    n["parent"] = LN[i].get("parent") if LN[i].get("parent") in real_scope else G
    if i in plan_agents:
        ag, sn = plan_agents[i]
        n["executor"] = {**copy.deepcopy(ag["def"]), "agent": {"id": made[i]["id"], "name": made[i]["name"], "rev": made[i]["rev"]}}
        if sn is not LN[i]:  # 4.1ข: ป้ายและคำอธิบายของรุ่นที่ลองแล้ว ทางออกของผังเดิม
            n["label"], n["detail"] = LN[i]["label"], sn.get("detail", n.get("detail"))
        refs = []
        for ref in n.get("notes") or []:
            ln = lab_notes[ref["id"]]
            refs.append({**ref, "id": note_id(ln["name"], ln["text"])})
        n["notes"] = refs
    g = n.get("gate") or {}
    if g.get("note"):  # 🗂 ตู้อ่าน Note ลำดับคิว
        ln = lab_notes[g["note"]]
        g["note"] = note_id(ln["name"], ln["text"])
    new["nodes"].append(n)
NN = {n["id"]: n for n in new["nodes"]}
NN[G]["detail"] = LN[G].get("detail", NN[G].get("detail"))  # คำอธิบายกรุ๊ปตามรุ่นที่ย้าย (ป้ายและท่อเข้าออกกรุ๊ปของจริงคงเดิม)
for i, patch in S.get("gate_set", {}).items():
    NN[i]["gate"] = {**NN[i]["gate"], **patch}
for i, items in S.get("note_attach", {}).items():
    have = {x["id"] for x in NN[i].get("notes") or []}
    NN[i]["notes"] = (NN[i].get("notes") or []) + [{"id": note_id(nm, ""), "mode": md} for nm, md in items if note_id(nm, "") not in have]
# ท่อ: ท่อของจริงที่อยู่ในกรุ๊ปทั้งสองปลายออก · ใส่ท่อของแล็บที่อยู่ในกรุ๊ปทั้งสองปลาย (ไม่นับของแล็บอย่างเดียว) · ท่อเข้าออกกรุ๊ปของจริงคงไว้
inside_real = subtree(new, G) | extra_real
new["edges"] = [e for e in new["edges"] if not (e["from"]["node"] in inside_real and e["to"]["node"] in inside_real)
                and e["from"]["node"] not in extra_real and e["to"]["node"] not in extra_real]
new["edges"] += [copy.deepcopy(e) for e in lab["edges"] if e["from"]["node"] in lab_scope and e["to"]["node"] in lab_scope]
stop = S.get("stop_after")
if stop:
    if stop["id"] not in NN:
        gx = NN[G]
        new["nodes"].append({"id": stop["id"], "kind": "gate", "parent": None, "label": stop["label"],
                             "detail": "ใบที่ลำต้น v2 ทำเสร็จรอที่นี่ ช่องออกปิด · ยังไม่ส่งต่อแก่นข่าว (แผนย้ายขึ้นของจริง 12 ธ.ค. ข้อ 3)",
                             "x": gx.get("x", 0) + gx.get("w", 600) + 120, "y": gx.get("y", 0), "inputs": [{"id": "in", "name": "เข้า"}],
                             "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "store", "open": False}})
    new["edges"] = [e for e in new["edges"] if e.get("id") != stop["edge"]]
    new["edges"].append({"id": stop["edge"], "from": {"node": stop["from"][0], "port": stop["from"][1]}, "to": {"node": stop["id"], "port": "in"}})
ids = [e["id"] for e in new["edges"]]
assert len(ids) == len(set(ids)), f"รหัสท่อซ้ำ {[x for x in ids if ids.count(x) > 1]}"

chk = call("POST", "/api/compile", new)
errs = [i.get("message", "")[:200] for i in chk.get("issues", []) if i.get("level") == "error"]
print("ตรวจผังก่อนใส่: ok =", chk.get("ok"), errs)
if not chk.get("ok") or errs:
    sys.exit("หยุด: ผังใหม่มีจุดผิด ยังไม่ได้ใส่ (Agent ที่เพิ่มอยู่ในคลังแต่ไม่ได้ใช้)")
sends = [((n.get("gate") or {}).get("factory"), n.get("label")) for n in new["nodes"] if (n.get("gate") or {}).get("type") == "send"]
before_sends = [((n.get("gate") or {}).get("factory"), n.get("label")) for n in real["nodes"] if (n.get("gate") or {}).get("type") == "send"]
if sorted(map(str, sends)) != sorted(map(str, before_sends)):
    sys.exit(f"หยุด: เกตส่งเปลี่ยน {before_sends} → {sends}")
call("PUT", f"/api/flows/{q(TARGET)}", new)
after = flow(TARGET)
print(f"ใส่แล้ว · {len(after['nodes'])} กล่อง/เกต · {len(after['edges'])} ท่อ · เกตส่งเท่าเดิม · สำรองที่ {backup.name}")
