"""แผนแก้ลำต้น 4: กล่อง 3.22 ด่านยืนยันเหตุการณ์ในแล็บไม้บรรทัด เฝ้า 3 (แล็บเท่านั้น · ไม่แตะโรงงานจริง · ตรวจผังด้วย compile_flow ก่อนเขียน)

python ด่านในแล็บ.py วาง [--go]   ขั้น 2: สร้าง Agent "v2 · 3.22 ด่านยืนยันเหตุการณ์" + กล่องด่าน + 📥 รับ · ยกคำแล้ว (แล็บวัดด่าน)
                                  + 📥 หยุดหลังด่าน (ช่องออกปิด) · ทางออก ไปเขียน และ ค้นเพิ่ม ไปที่หยุด · พักงาน → 3.12 · สายหลักไม่เปลี่ยน
python ด่านในแล็บ.py ต่อ [--go]    ขั้น 4: 3.20 ยกคำแล้ว → ด่าน · ด่าน ไปเขียน → 3.21 · ด่าน ค้นเพิ่ม → ⑂ แยกหมวด (ท่อย้อน) · ถอดที่หยุดหลังด่าน
python ด่านในแล็บ.py ถอด [--go]    แผน 5 ขั้น 1 ไม่ผ่าน: เอาด่านออกจากสายหลัก (3.20 → 3.21 ตรง) ด่านส่งเข้าที่หยุดหลังด่าน · ไม่ลบกล่อง
python ด่านในแล็บ.py รัน <ชื่อ> <ไฟล์ชุด.json> [--go]   นำเข้าชิ้น (รายการ [{ชุด, ข่าว}]) ที่ช่องรับหน้าด่าน แล้ว ▶ Luna high
  ผลรอบ → ../ผล/รอบ<ชื่อ>/run.txt
ย้อนกลับทั้งผัง: ใส่ ../สำรอง/ผังแล็บเฝ้า3_ก่อนแก้4.json คืน (PUT) · กติกา: ลงลำต้น.py --จาก=../สำรอง/ลำต้นย่อย_ก่อนแก้4 --go
"""
import copy
import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
NEW = H.parents[1] / "เฝ้า3_ลำต้น_6ธค" / "ใหม่" / "ลำต้นย่อย"
SET = H.parent / "ชุดคนเขียน"
API = "http://127.0.0.1:8790"
LAB = "แล็บไม้บรรทัด เฝ้า 3"
REAL = {"เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล", "โรงงานอัพขึ้นเว็บ"}
TRUNK, QB, WB, CAT, HOLD = "g_v2w3_trunk", "b_v2w3_quote", "b_v2w3_write", "t_v2w3_cat", "t_v2w3_hold3"
GB, IN_G, STOP_G = "b_v2w3_event", "t_w3_in_event", "t_w3_stopevent"
STOP, STOP_EDGE = "t_w3_stoptrunk", "e_v2w3_040"
AGENT_NAME = "v2 · 3.22 ด่านยืนยันเหตุการณ์"
LUNA = {"provider": "codex", "model": "gpt-6-luna", "effort": "high"}
GO = "--go" in sys.argv
q = urllib.parse.quote
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None, ctype="application/json"):
    if m != "GET" and not GO:
        raise SystemExit(f"ดูอย่างเดียว: ไม่ส่ง {m} {p} (ใส่ --go)")
    data = raw if raw is not None else (json.dumps(b, ensure_ascii=False).encode("utf-8") if b is not None else None)
    req = urllib.request.Request(API + p, data=data, method=m, headers={"Content-Type": ctype})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"{m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def check_flow(doc):
    sends = {(n.get("gate") or {}).get("factory") for n in doc["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    assert not sends & REAL, sends
    sys.path.insert(0, str(H.parents[2] / "server"))
    from anvil.compile import compile_flow
    res = compile_flow(doc)
    out = [(i.get("level"), i.get("code"), i.get("message")) for i in res.get("issues") or []]
    print(f"ตรวจผัง: compile_flow ok={res.get('ok')} · ข้อสังเกต {out or 'ไม่มี'}")
    assert res.get("ok"), out


def edge(eid, a, ap, b, bp):
    return {"id": eid, "from": {"node": a, "port": ap}, "to": {"node": b, "port": bp}}


def place():
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    if GB in N:
        sys.exit("มีกล่องด่านในแล็บแล้ว")
    rules = N[QB]["executor"]["form"]["rules"]
    blob_s = (NEW / "ด่านยืนยันเหตุการณ์.schema.json").read_bytes()
    md = (NEW / "ด่านยืนยันเหตุการณ์.AGENTS.md").read_text(encoding="utf-8")
    assert sha((NEW / "ลำต้นย่อย.rules.py").read_bytes()) == rules["sha256"], "กติกาในแล็บยังไม่ใช่รุ่นในเครื่อง: ลงลำต้น.py --go ก่อน"
    ex = copy.deepcopy(N[QB]["executor"])
    ex.pop("agent")
    ex["agents_md"] = md
    ex["form"]["schema"] = {"name": "ด่านยืนยันเหตุการณ์.schema.json", "sha256": sha(blob_s), "size": len(blob_s)}
    qb, wb = N[QB], N[WB]
    box = {"id": GB, "kind": "box", "parent": TRUNK, "label": "3.22 ด่านยืนยันเหตุการณ์",
           "detail": "แผนแก้ลำต้น 4 (กล่องเดียวทุกหมวด · ไม่ออกเน็ต): AI ตอบคำถามปิดข้อเดียว ข้อเท็จจริงข้อไหนยืนยันเหตุการณ์หลักของข่าว "
                     "(หัวข่าว + ข้อ 1 ของ สิ่งที่ต้องยืนยันจากต้นทาง) · โปรแกรมตัดสินทาง: มี → 3.21 · ไม่มี ครั้งแรก → ค้นเพิ่ม (นักค้นหมวดเดิม 1 รอบ) "
                     "· ไม่มี หลังค้นเพิ่ม → 3.21 พร้อมบันทึก",
           "x": qb["x"] + 330, "y": (qb["y"] + wb["y"]) // 2,
           "inputs": [{"id": "p_v2w3_event_in", "name": "ยกคำแล้ว", "required": True}],
           "outputs": [{"id": "p_v2w3_event_out", "name": "ไปเขียน"}, {"id": "p_v2w3_event_more", "name": "ค้นเพิ่ม"},
                       {"id": "p_v2w3_event_park", "name": "พักงาน"}],
           "trigger": "each", "concurrency": None, "requires": [], "on_fail": "p_v2w3_event_park", "executor": ex}
    new = json.loads(json.dumps(d))
    new["nodes"] += [
        box,
        {"id": IN_G, "kind": "gate", "parent": TRUNK, "label": "รับ · ยกคำแล้ว (แล็บวัดด่าน)",
         "detail": "แผนแก้ลำต้น 4: ป้อนชิ้นที่ 3.20 ส่งออกจริงเข้าด่านตรง ๆ · ถอดเมื่อจบงาน", "x": box["x"], "y": box["y"] - 200,
         "inputs": [], "outputs": [{"id": "out", "name": "ออก"}], "gate": {"type": "receive", "autostart": False}},
        {"id": STOP_G, "kind": "gate", "parent": TRUNK, "label": "หยุดหลังด่าน (แล็บวัดด่าน)",
         "detail": "แผนแก้ลำต้น 4 ขั้น 3: ผลของด่านรอตรงนี้ ไม่ไหลต่อ · ช่องออกปิด · ถอดด้วย ด่านในแล็บ.py ต่อ --go",
         "x": box["x"], "y": box["y"] + 200, "inputs": [{"id": "in", "name": "เข้า"}], "outputs": [{"id": "out", "name": "ออก"}],
         "gate": {"type": "store", "color": "#3d3b36", "open": False}}]
    new["edges"] += [edge("e_w3_in_event", IN_G, "out", GB, "p_v2w3_event_in"),
                     edge("e_w3_event_out", GB, "p_v2w3_event_out", STOP_G, "in"),
                     edge("e_w3_event_more", GB, "p_v2w3_event_more", STOP_G, "in"),
                     edge("e_w3_event_park", GB, "p_v2w3_event_park", HOLD, "in")]
    check_flow(new)
    print("วางกล่องด่าน + ช่องรับหน้าด่าน + ที่หยุดหลังด่าน · สายหลัก 3.20 → 3.21 ไม่เปลี่ยน")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    call("PUT", f"/api/blobs/{sha(blob_s)}", raw=blob_s, ctype="application/octet-stream")
    got = call("POST", f"/api/flows/{q(LAB)}/agents", {"name": AGENT_NAME, "category": "v2 · 3 ลำต้น", "total": 1, "def": ex})
    ag = got.get("agent", got)
    box["executor"] = {**ex, "agent": {"id": ag["id"], "name": ag["name"], "rev": ag["rev"]}}
    d2 = call("GET", f"/api/flows/{q(LAB)}")
    assert {n["id"] for n in d2["nodes"]} == {n["id"] for n in d["nodes"]}, "ผังเปลี่ยนระหว่างทำ"
    d2["nodes"] += [box] + [n for n in new["nodes"] if n["id"] in (IN_G, STOP_G)]
    d2["edges"] += [e for e in new["edges"] if e["id"].startswith("e_w3_") and e["id"] not in {x["id"] for x in d2["edges"]}]
    check_flow(d2)
    call("PUT", f"/api/flows/{q(LAB)}", d2)
    print("ลงแล้ว · Agent", ag["name"], ag["id"])


def wire():
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    assert GB in N, "ยังไม่ได้วางกล่องด่าน"
    qw = [e for e in d["edges"] if e["from"] == {"node": QB, "port": "p_v2w3_quote_out"}]
    assert len(qw) == 1 and qw[0]["to"] == {"node": WB, "port": "p_v2w3_write_in"}, qw
    cat_in = [e for e in d["edges"] if e["to"]["node"] == CAT]
    assert len(cat_in) == 1, cat_in
    new = json.loads(json.dumps(d))
    for e in new["edges"]:
        if e["id"] == qw[0]["id"]:
            e["to"] = {"node": GB, "port": "p_v2w3_event_in"}
        elif e["id"] == "e_w3_event_out":
            e["to"] = {"node": WB, "port": "p_v2w3_write_in"}
        elif e["id"] == "e_w3_event_more":
            e["to"] = {"node": CAT, "port": cat_in[0]["to"]["port"]}
    # แผน 5: เก็บที่หยุดหลังด่านไว้ (ไม่มีท่อเข้าแล้ว) ชิ้นวัดด่าน 56 ชิ้นยังอยู่ ไม่ลบของ
    assert not [e for e in new["edges"] if STOP_G in (e["from"]["node"], e["to"]["node"])]
    check_flow(new)
    print("ต่อท่อ: 3.20 → ด่าน → 3.21 · ด่าน ค้นเพิ่ม → ⑂ แยกหมวด · ที่หยุดหลังด่านอยู่ต่อแต่ไม่มีท่อเข้า")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    call("PUT", f"/api/flows/{q(LAB)}", new)
    print("ลงแล้ว")


def unwire():
    """แผนแก้ 5 ขั้น 1 ไม่ผ่าน: เอาด่านออกจากสายหลัก 3.20 → 3.21 ตรงเหมือนก่อนแก้ 4 · ด่านกลับไปส่งเข้าที่หยุดหลังด่าน
    ไม่ลบกล่องและที่หยุด (ที่หยุดหลังด่านมีชิ้นวัดด่าน 56 ชิ้น · หยุดหลังลำต้นมีชิ้นของรอบค้นเพิ่ม) · กติกาไม่เปลี่ยน"""
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    assert GB in N and STOP_G in N, "ไม่มีกล่องด่านหรือที่หยุดหลังด่าน"
    qg = [e for e in d["edges"] if e["from"] == {"node": QB, "port": "p_v2w3_quote_out"}]
    assert len(qg) == 1 and qg[0]["to"] == {"node": GB, "port": "p_v2w3_event_in"}, qg
    new = json.loads(json.dumps(d))
    for e in new["edges"]:
        if e["id"] == qg[0]["id"]:
            e["to"] = {"node": WB, "port": "p_v2w3_write_in"}
        elif e["id"] in ("e_w3_event_out", "e_w3_event_more"):
            e["to"] = {"node": STOP_G, "port": "in"}
    assert not [e for e in new["edges"] if e["from"]["node"] == GB and e["to"]["node"] in (WB, CAT)]
    check_flow(new)
    print("ถอดจากสายหลัก: 3.20 → 3.21 ตรง · ด่าน ไปเขียน/ค้นเพิ่ม → หยุดหลังด่าน (ช่องออกปิด) · ไม่มีท่อย้อน")
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    call("PUT", f"/api/flows/{q(LAB)}", new)
    print("ลงแล้ว")


def run(name, listfile):
    out = H.parent / "ผล" / f"รอบ{name}"
    if (out / "run.txt").exists():
        sys.exit(f"รอบ {name} รันไปแล้ว ใช้ชื่อใหม่")
    want = json.loads(Path(listfile).read_text(encoding="utf-8"))
    pieces, blobs = [], {}
    for w in want:
        p = next(x for x in json.loads((SET / f"{w['ชุด']}.json").read_text(encoding="utf-8")) if x["data"]["folder"] == w["ข่าว"])
        d = SET / w["ชุด"] / w["ข่าว"]
        for it in p["items"]:
            b = (d / it["name"]).read_bytes()
            assert sha(b) == it["sha256"], it["name"]
            blobs[it["sha256"]] = b
        pieces.append({"items": p["items"], "data": p["data"]})
    d = call("GET", f"/api/flows/{q(LAB)}")
    N = {n["id"]: n for n in d["nodes"]}
    sends = {(n.get("gate") or {}).get("factory") for n in d["nodes"] if (n.get("gate") or {}).get("type") == "send"}
    if sends & REAL:
        sys.exit(f"หยุด: แล็บมีทางส่งไปโรงงานจริง {sends}")
    if IN_G not in N or N[IN_G]["gate"].get("autostart"):
        sys.exit("หยุด: ไม่มีช่องรับหน้าด่าน หรือเปิดเริ่มเองอยู่")
    if not any(e["id"] == STOP_EDGE and e["to"]["node"] == STOP for e in d["edges"]) or N[STOP]["gate"].get("open") is not False:
        sys.exit("หยุด: ทางออกลำต้นไม่ได้ไปที่ 📥 หยุดหลังลำต้น (ช่องออกปิด)")
    if STOP_G in N and N[STOP_G]["gate"].get("open") is not False:
        sys.exit("หยุด: ที่หยุดหลังด่านเปิดช่องออกอยู่")
    waiting = call("GET", f"/api/flows/{q(LAB)}/inbox")["waiting"]
    if waiting:
        sys.exit(f"หยุด: ช่องรับของแล็บมีของรออยู่ {waiting}")
    runs = call("GET", f"/api/runs?flow={q(LAB)}")
    live = [r for r in (runs if isinstance(runs, list) else runs.get("runs") or []) if r.get("status") in ("running", "queued", "RUNNING", "QUEUED")]
    if live:
        sys.exit(f"หยุด: แล็บมีรอบที่ยังไม่จบ {[r.get('id') or r.get('run_id') for r in live]} (นำเข้าตอนนี้จะไหลเข้ารอบนั้น)")
    print(f"รอบ {name}: {len(pieces)} ชิ้น · ท่อจากด่าน: " + ("ไปที่หยุดหลังด่าน" if STOP_G in N else "ไหลต่อ (ค้นเพิ่ม/คนเขียน)"))
    if not GO:
        sys.exit("ดูอย่างเดียว (ใส่ --go)")
    for s_, b in blobs.items():
        call("PUT", f"/api/blobs/{s_}", raw=b, ctype="application/octet-stream")
    label = f"ด่าน {name}"
    print("นำเข้า", call("POST", f"/api/flows/{q(LAB)}/inbox/import", {"inbox": IN_G, "pieces": pieces, "label": label}))
    r = call("POST", "/api/runs", {"flow": LAB, "inbox": True, "ai": LUNA})
    rid = r.get("run_id") or r.get("id")
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.txt").write_text(f"{rid} {label}\n", encoding="utf-8")
    print("▶", LAB, rid)


args = [a for a in sys.argv[1:] if not a.startswith("--")]
if args[:1] == ["วาง"]:
    place()
elif args[:1] == ["ต่อ"]:
    wire()
elif args[:1] == ["ถอด"]:
    unwire()
elif args[:1] == ["รัน"] and len(args) == 3:
    run(args[1], args[2])
else:
    sys.exit(__doc__)
