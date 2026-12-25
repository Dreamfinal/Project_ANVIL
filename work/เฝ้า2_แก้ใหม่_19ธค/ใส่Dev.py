"""ใส่เฝ้า 2 แบบใหม่ (AI 2 รอบ) ลง "เฝ้า 2 ตั้งประเด็น Dev" เท่านั้น · ไม่มีธง = ดูก่อน · --go = ใส่ · --คืน --go = ย้อนกลับทั้งหมดจาก สำรอง_Dev.json
กล่อง 1.1 กับ 1.5 เดิมได้กติกา คู่มือ แบบฟอร์มใหม่ · ถอด 1.2 1.3 1.4 1.7 และที่พัก 1.8 1.9 1.10 กับเกตส่งเฝ้า 4 (ไม่มีข่าวเข้าแล้ว) · ไม่สั่งรัน"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; FAC = "เฝ้า 2 ตั้งประเด็น Dev"; assert FAC.endswith("Dev"); Q = urllib.parse.quote(FAC, safe=""); SAVE = H / "สำรอง_Dev.json"; GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
G, IN, A1, A2, QC, PARK, SEND = "g_v2w2_g", "t_v2_in_w2", "b_v2w2_20a", "b_v2w2_22", "b_v2w2_24", "t_v2w2_park", "t_jtbums8ca"; ED = H / "จบ"; BOX = {A1: "1.1", A2: "1.2"}
GONE = ["b_v2w2_20b", "b_v2w2_20c", "b_v2w2_21", "b_v2w2_20d", "t_v2w2_stop", "t_v2w2_short", "t_v2w2_chiefpark", "t_v2w2_send_short"]; sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        t = urllib.request.urlopen(r, timeout=90).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: sys.exit(f"หยุด {m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:1200]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": "claude-w2new", "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
agent = lambda i: call("POST", f"/api/flows/{Q}/agents/full", {"ids": [i]})["agents"][0]  # noqa: E731
used = lambda df: {"กติกา": df["form"]["rules"]["sha256"], "แบบฟอร์ม": df["form"]["schema"]["sha256"], "คู่มือ": sha(df["agents_md"].replace("\r\n", "\n").strip().encode())}  # noqa: E731
bare = lambda e: {k: v for k, v in e.items() if k != "id" and v is not None}  # noqa: E731
def files(b):
    d = ED / BOX[b]; return {"rules": next(d.glob("*.rules.py")), "schema": next(d.glob("*.schema.json")), "md": (d / "AGENTS.md").read_text(encoding="utf-8")}
want = {b: {"กติกา": sha(files(b)["rules"].read_bytes()), "แบบฟอร์ม": sha(files(b)["schema"].read_bytes()), "คู่มือ": sha(files(b)["md"].strip().encode())} for b in BOX}
going = call("GET", f"/api/flows/{Q}/going")["runs"]; r = sync(); doc = r["doc"]; was = {n["id"]: n for n in doc["nodes"]}; aid = {b: was[b]["executor"]["agent"]["id"] for b in BOX}; have = {b: agent(i) for b, i in aid.items()}
state = {b: "ใหม่" if used(have[b]["def"]) == want[b] else "อย่างอื่น" for b in BOX}; print({was[b]["label"]: s for b, s in state.items()}, "| รอบวิ่ง", len(going), "| กล่องที่จะถอด", [was[i]["label"] for i in GONE if i in was])
port = lambda b, n: next(p for p in was[b]["outputs"] if p["name"] == n)  # noqa: E731
JOIN = {"e_w2_new": {"from": {"node": A1, "port": "p_20a_ok"}, "to": {"node": A2, "port": "p_v2w2_22in"}}}
cut = [e["id"] for e in doc["edges"] if {e["from"]["node"], e["to"]["node"]} & set(GONE) or e["from"]["port"] == "p_v2w2_gshort"]
SET = {A1: {"label": "1.1 ผู้อ่านและทางเงิน", "x": 240, "y": 180, "notes": [], "outputs": [p for p in was[A1]["outputs"] if p["name"] != "จอด"], "detail": "AI รอบแรก (19 ธ.ค.): โปรแกรมล็อกเรื่องหลักจากที่เฝ้า 1 สรุปไว้ก่อน AI แตะ · AI เลือกผู้อ่านหลักหนึ่งกลุ่มที่เรื่องหลักไปถึง และบอกระดับเงิน: M1 ข่าวบอกเงินแล้ว · M2 มีทางไปถึงเงิน ยังต้องตรวจ · M3 ยังต้องพิสูจน์ · ไม่ทิ้งและไม่พักข่าว (ด่านมีที่เดียวคือเฝ้า 1)"},
       A2: {"label": "1.2 บก.ตั้งประเด็น", "x": 640, "y": 180, "detail": "AI รอบที่สอง (19 ธ.ค.): เขียนคำถามหลัก คำถามสี่ข้อ ทิศกิ่ง และเลือกหมวดเจาะ ห้ามเปลี่ยนเรื่องหลักหรือผู้อ่าน · โปรแกรมตรวจว่าคำถามยังอยู่ที่เรื่องหลัก เขียนข้อยืนยันข้อแรกเอง แล้วบอกเฝ้า 3 ว่าแตกกิ่งหรือเจาะแค่ลำต้น (A มติหรือกติกาใหญ่ · B เห็นทางเงินและมีเรื่องให้ขยาย 2 ด้าน · C แค่ลำต้น) · ทุกข่าวได้เจาะ"},
       QC: {"label": "1.3 QC ภาษา", "x": 1040, "y": 180, "detail": "สคริปต์ ไม่ใช้ AI: ตรวจใบงานของ 1.2 ว่ามีตัวอักษรภาษาอื่นที่ไม่ใช่ไทยหรืออังกฤษไหม (ไม่นับในลิงก์ และคำที่มีในข่าวต้นทาง) · ไม่เจอ → ผ่าน ไปเฝ้า 3 ไฟล์ตรงทุกไบต์ · เจอ → ส่งกลับ 1.2 พร้อมบอกคำ (ไม่เกิน 2 ครั้ง) · ครั้งที่ 3 ยังเจอ → 1.4 พักงาน"},
       PARK: {"label": "1.4 พักงาน", "x": 660, "y": 520, "detail": "งานพังของกล่อง 1.1–1.3 พร้อมเหตุผล (ไฟล์ขาเข้าเสียหรือ AI ตอบไม่ได้ครบ 3 ครั้ง) · ข่าวไม่มาที่นี่เพราะคุณค่าข่าว"},
       G: {"w": 1440, "h": 720, "outputs": [p for p in was[G]["outputs"] if p["id"] != "p_v2w2_gshort"], "detail": "รับข่าวที่เฝ้า 1 คัดแล้ว → 1.1 เลือกผู้อ่านและทางเงิน → 1.2 เขียนใบงาน → 1.3 ตรวจภาษา → ส่งเฝ้า 3 ทุกข่าว"}, SEND: {"x": was[G]["x"] + 1440 + 200, "y": was[SEND]["y"]}}
if not GO: sys.exit("ดูอย่างเดียว ยังไม่ได้เปลี่ยนอะไร (--go เพื่อใส่)")
if going: sys.exit("หยุด: มีรอบวิ่งอยู่")


def put(defs):
    for b, df in defs.items(): call("PUT", f"/api/flows/{Q}/agents/{aid[b]}", {"def": df, "base": agent(aid[b])["rev"]})
    for _ in range(30):
        call("POST", f"/api/live/{Q}/flush", {}); now = {n["id"]: n for n in call("GET", f"/api/flows/{Q}")["nodes"]}; left = [b for b, df in defs.items() if used(now[b]["executor"]) != used(df)]
        if not left: return
        time.sleep(1)
    sys.exit(f"หยุด: กล่องยังไม่ได้ของใหม่ {left} · ย้อนกลับด้วย --คืน --go")


if BACK:
    s = json.loads(SAVE.read_text(encoding="utf-8")); on = {n["id"]: n for n in s["doc"]["nodes"]}; oe = {e["id"]: e for e in s["doc"]["edges"]}; put({b: a["def"] for b, a in s["agents"].items()})
    sync([{"k": "node", "id": i, "new": True, "set": {k: v for k, v in on[i].items() if k != "id"}} for i in GONE if i not in was] + [{"k": "node", "id": i, "set": {k: on[i].get(k, [] if k == "notes" else None) for k in v}} for i, v in SET.items()], sync())
    now = sync(); e_now = {e["id"] for e in now["doc"]["edges"]}
    sync([{"k": "edge", "id": i, "v": None} for i in JOIN if i in e_now] + [{"k": "edge", "id": i, "v": bare(e)} for i, e in oe.items() if i not in e_now], now)
else:
    if SAVE.exists(): sys.exit(f"มี {SAVE.name} อยู่แล้ว ไม่เขียนทับ")
    SAVE.write_text(json.dumps({"at": time.strftime("%F %T"), "doc": doc, "agents": have}, ensure_ascii=False), encoding="utf-8"); defs = {}
    for b in BOX:
        f, df = files(b), json.loads(json.dumps(have[b]["def"])); df["agents_md"] = f["md"]
        for k in ("rules", "schema"): raw = f[k].read_bytes(); call("PUT", f"/api/blobs/{sha(raw)}", raw=raw); df["form"][k] = {"name": f[k].name, "sha256": sha(raw), "size": len(raw)}
        defs[b] = df
    put(defs); sync([{"k": "edge", "id": i, "v": None} for i in cut], sync()); sync([{"k": "node", "id": i, "del": True} for i in GONE if i in was], sync())
    sync([{"k": "node", "id": i, "set": v} for i, v in SET.items()], sync()); sync([{"k": "edge", "id": i, "v": v} for i, v in JOIN.items()], sync())
call("POST", f"/api/live/{Q}/flush", {}); now = call("GET", f"/api/flows/{Q}"); n2 = {n["id"]: n for n in now["nodes"]}; e2 = {e["id"]: bare(e) for e in now["edges"]}; s = json.loads(SAVE.read_text(encoding="utf-8")); on = {n["id"]: n for n in s["doc"]["nodes"]}; oe = {e["id"]: bare(e) for e in s["doc"]["edges"]}
if BACK: print("กล่องกลับครบ", set(n2) == set(on), "| ท่อกลับครบ", e2 == oe, "| ต่างจากเดิม", [i for i in on if {k: v for k, v in n2[i].items() if k != "executor"} != {k: v for k, v in on[i].items() if k != "executor"}], "| กติกาเดิม", all(used(n2[b]["executor"]) == used(s["agents"][b]["def"]) for b in BOX))
else: print("ถอดครบ", not set(GONE) & set(n2), "| ท่อตรงแผน", e2 == {**{i: v for i, v in oe.items() if i not in cut}, **JOIN}, "| กล่องอื่นไม่เปลี่ยน", all(n2[i] == n for i, n in on.items() if i not in (*GONE, *SET)), "| กติกาใหม่", all(used(n2[b]["executor"]) == want[b] for b in BOX))
print("ตรวจผัง", call("GET", f"/api/flows/{Q}/check")["counts"], "|", "ย้อนกลับแล้ว" if BACK else "ใส่แล้ว")
