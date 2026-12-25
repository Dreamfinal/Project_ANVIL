"""กล่อง QC ขึ้น เฝ้า 3 เจาะข้อมูล Dev (คุณTop 15 ธ.ค. 2569: "อัปขึ้น Dev") · แก้แค่ 2 กล่อง b_v2w3_61 b_v2w3_62 · ไม่แตะท่อ ช่อง ตำแหน่ง · ไม่เปิดโรงงาน ไม่กดรัน
  python ขึ้นDev.py               ดูอย่างเดียว
  python ขึ้นDev.py --go          สำรองแล้วอัป
  python ขึ้นDev.py --คืน --go    คืนฉบับก่อนอัปครั้งล่าสุด (สำรอง_รอบ2.json = QC รุ่นแรก 15 ธ.ค.)
  python ขึ้นDev.py --คืน --เดิมสุด --go   คืน 6.1 6.2 ก่อนมี QC (สำรอง.json)
รอบ 2 (16 ธ.ค. 2569 "อัปทับใน Dev"): ฉบับหลังแก้ 5 จุด ทับฉบับ 15 ธ.ค."""
import copy, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
NEW, API, CID, BAK = H.parent / "ใหม่", "http://127.0.0.1:8790", "claude-qc-dev", H / ("สำรอง.json" if "--เดิมสุด" in sys.argv else "สำรอง_รอบ2.json")
F, PROD = "เฝ้า 3 เจาะข้อมูล Dev", "เฝ้า 3 เจาะข้อมูล"
assert F.endswith(" Dev"), "อัปได้เฉพาะโรงงาน Dev"
GO, BACK, Q = "--go" in sys.argv, "--คืน" in sys.argv, urllib.parse.quote(F)
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
FIELDS = ("label", "detail", "requires", "ai_lock")
TERRA = {"provider": "codex", "model": "gpt-6.1-terra", "effort": "high"}
BOX = {
    "b_v2w3_61": {"f": "61", "file": "ผู้ตรวจความหมาย", "agent": "v2 · 6.1 ผู้ตรวจความหมาย", "set": {
        "label": "6.1 ผู้ตรวจความหมาย", "requires": [], "ai_lock": TERRA,
        "detail": "ไม่เปิดเว็บ · AI แยกประโยคของทุกข้อ T B เป็นส่วนแล้วชี้บรรทัดในหน้าต้นทาง โปรแกรมตัดสิน: ใช้ได้ · ตัดท่อนท้ายที่หน้าไม่ได้บอก · ระงับ · ข้อที่ระงับล้างออกจากทุกไฟล์ก่อนถึงคนเขียน "
                  "(ฉบับก่อนล้างอยู่ใน ก่อนตรวจ/*.เดิม) · ส่ง ผลตรวจตัวเลข-<id>.md + _ผลตรวจตัวเลข-<id>.json"}},
    "b_v2w3_62": {"f": "62", "file": "บก.คัดหลักฐาน", "agent": "v2 · 6.2 บก.คัดหลักฐาน", "set": {
        "detail": "ไม่เปิดเว็บ · จัดทุกรหัสลงกอง ผ่าน · ข่าวต้นทางรายงาน (R) · ใช้โดยมีเงื่อนไข · จากกิ่ง · ประโยคของข้อ T B P ใช้ตามที่ 6.1 ตรวจแล้วทุกตัวอักษร · เรื่องที่ระงับบอกแค่หัวข้อ "
                  "· ส่ง ผลคัดหลักฐาน-<id>.md + _หลักฐาน-<id>.json + _ข้อเท็จจริงข่าวต้นทาง-<id>.json"}},
}


def call(m, p, b=None, raw=None):
    data = raw if raw is not None else None if b is None else json.dumps(b, ensure_ascii=False).encode()
    r = urllib.request.Request(API + p, method=m, data=data, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=180) as x:
            t = x.read()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"หยุด {m} {p} -> {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


sync = lambda ops=(), r=None: call("POST", f"/api/live/{Q}/sync", {"cid": CID, "ops": list(ops), "selected": [], "want": [], **({"epoch": r["epoch"], "since": r["rev"]} if r else {})})  # noqa: E731
prod = lambda: sha(json.dumps(call("GET", f"/api/flows/{urllib.parse.quote(PROD)}")["nodes"], ensure_ascii=False, sort_keys=True).encode())  # noqa: E731
r = sync()
doc = copy.deepcopy(r["doc"])
cur = {n["id"]: n for n in doc["nodes"]}
aid = {i: cur[i]["executor"]["agent"]["id"] for i in BOX}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{Q}/agents/full", {"ids": list(aid.values())})["agents"]}
shared = [n["label"] for n in doc["nodes"] if n["id"] not in BOX and ((n.get("executor") or {}).get("agent") or {}).get("id") in aid.values()]
locks = [k for k in r.get("locks") or [] if k.get("key") in BOX]
print("คนในห้อง:", [p["name"] for p in r.get("people", []) if p["cid"] != CID] or "ไม่มี", "· ล็อกสองกล่องนี้:", locks or "ไม่มี", "· กล่องอื่นที่ใช้ Agent เดียวกัน:", shared or "ไม่มี")
if shared or locks:
    sys.exit("ไม่ทำ")
if BACK:
    old = json.loads(BAK.read_text(encoding="utf-8"))
    want = {i: {"def": old["agents"][i]["def"], "name": old["agents"][i]["name"], "set": {k: old["nodes"][i][k] for k in FIELDS if k in old["nodes"][i]},
                "unset": [k for k in FIELDS if k not in old["nodes"][i]]} for i in BOX}
else:
    want = {}
    for i, b in BOX.items():
        e, was = cur[i]["executor"], H.parent / "ใหม่_ก่อนแก้5จุด"  # ฉบับที่อัปเมื่อ 15 ธ.ค.
        assert e["agents_md"].strip() == (was / f"{b['f']}.AGENTS.md").read_text(encoding="utf-8").strip() and all(e["form"][k]["sha256"] == sha((was / f"{b['f']}.{n}").read_bytes()) for k, n in (("schema", "schema.json"), ("rules", "rules.py"))), f"{i} ใน Dev ไม่ใช่ฉบับ 15 ธ.ค. แล้ว (มีคนแก้ หรืออัปไปแล้ว)"
        raw = {k: (NEW / f"{b['f']}.{n}").read_bytes() for k, n in (("schema", "schema.json"), ("rules", "rules.py"))}
        d = {k: v for k, v in lib[aid[i]]["def"].items() if k != "links"}
        d |= {"agents_md": (NEW / f"{b['f']}.AGENTS.md").read_text(encoding="utf-8"), "internet": False,
              "form": {k: {"name": f"{b['file']}.{'schema.json' if k == 'schema' else 'rules.py'}", "sha256": sha(x), "size": len(x)} for k, x in raw.items()}}
        want[i] = {"def": d, "name": b["agent"], "set": b["set"], "unset": [], "raw": raw}
for i, w in want.items():
    print(f"\n{cur[i]['label']} → {w['set'].get('label', cur[i]['label'])}")
    for k in sorted(set(w["def"]) | set(lib[aid[i]]["def"])):
        a, z = lib[aid[i]]["def"].get(k), w["def"].get(k)
        if a != z:
            print("  Agent", k, ":", (len(a) if k == "agents_md" else a), "→", (len(z) if k == "agents_md" else z))
    for k in FIELDS:
        a, z = cur[i].get(k), w["set"].get(k, None if k in w["unset"] else cur[i].get(k))
        if a != z:
            print("  กล่อง", k, ":", str(a)[:90], "→", str(z)[:90])
if not GO:
    sys.exit("\nดูอย่างเดียว (ใส่ --go เพื่อทำ)")
before, prod0 = call("GET", f"/api/flows/{Q}/check"), prod()
if not BACK:
    assert not BAK.exists(), "มีสำรองแล้ว ไม่เขียนทับ"
    BAK.write_text(json.dumps({"nodes": {i: cur[i] for i in BOX}, "agents": {i: lib[aid[i]] for i in BOX}, "ผังทั้งหมด": doc}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nสำรองแล้ว", BAK.name, f"{BAK.stat().st_size:,} ไบต์")
rev = {}
for i, w in want.items():
    for k, x in (w.get("raw") or {}).items():
        call("PUT", f"/api/blobs/{w['def']['form'][k]['sha256']}", raw=x)
    a = call("PUT", f"/api/flows/{Q}/agents/{aid[i]}", {"def": w["def"], "name": w["name"], "base": lib[aid[i]]["rev"]})
    rev[i] = a.get("agent", a)["rev"]
for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังเอง ไม่ทันที
    call("POST", f"/api/live/{Q}/flush", {})
    r = sync()
    g = {n["id"]: n for n in r["doc"]["nodes"]}
    if all(g[i]["executor"]["agent"]["rev"] == rev[i] for i in BOX):
        break
    time.sleep(1.5)
else:
    sys.exit("หยุด: กล่องยังไม่ได้ Agent ใหม่ · คืนด้วย --คืน --go")
s = sync([{"k": "node", "id": i, "set": w["set"], "unset": w["unset"]} for i, w in want.items()], r)
print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
call("POST", f"/api/live/{Q}/flush", {})
now = call("GET", f"/api/flows/{Q}")
an, after = {n["id"]: n for n in now["nodes"]}, call("GET", f"/api/flows/{Q}/check")
ok = {
    "ค่ากล่องตรง": all(all(an[i].get(k) == v for k, v in w["set"].items()) and not any(an[i].get(k) for k in w["unset"]) for i, w in want.items()),
    "กติกา คู่มือ อินเทอร์เน็ตตรง": all(all(an[i]["executor"].get(k) == w["def"].get(k) for k in ("agents_md", "form", "internet", "links")) for i, w in want.items()),
    "ช่อง ท่อ ตำแหน่งของสองกล่องเดิม": all(an[i][k] == cur[i][k] for i in BOX for k in ("inputs", "outputs", "x", "y", "parent", "on_fail", "trigger")),
    "กล่องอื่นไม่เปลี่ยน": {k: v for k, v in an.items() if k not in BOX} == {k: v for k, v in cur.items() if k not in BOX},
    "ท่อไม่เปลี่ยน": sorted(now["edges"], key=lambda e: e["id"]) == sorted(doc["edges"], key=lambda e: e["id"]),
    "ตัวใช้งานจริง (เฝ้า 3 เจาะข้อมูล) ไม่เปลี่ยน": prod() == prod0,
}
key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
fresh = [x for x in after.get("issues", []) if key(x) not in {key(y) for y in before.get("issues", [])}]
print("\n".join(f"{'ผ่าน' if v else 'ไม่ผ่าน'} · {k}" for k, v in ok.items()))
print("ตรวจผัง", before.get("counts"), "→", after.get("counts"), "· ข้อใหม่:", fresh or "ไม่มี")
print("เสร็จ" if all(ok.values()) and not fresh else "ต้องดู · คืนด้วย --คืน --go")
