"""อัปเฉพาะตัวซ่อมรูปแบบคำตอบของ 5.1 5.2 ขึ้น เฝ้า 3 Dev (คุณTop 16 ธ.ค. "อัปเฉพาะตัวซ่อม") · python อัปซ่อม51_52.py | --go | --คืน --go"""
import copy, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
L4, API, CID, BAK = H.parents[1] / "แล็บ4_กล่องซ่อม/ใหม่", "http://127.0.0.1:8790", "claude-loop-dev", H / "สำรองDev_ซ่อม51_52.json"
F, PROD = "เฝ้า 3 เจาะข้อมูล Dev", "เฝ้า 3 เจาะข้อมูล"
assert F.endswith(" Dev"), "อัปได้เฉพาะโรงงาน Dev"
GO, BACK, Q = "--go" in sys.argv, "--คืน" in sys.argv, urllib.parse.quote(F)
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
G, B53 = "g_v2w3_branch", "b_v2w3_53"
OLD53 = "b5d17af60a6b"  # กติกา 5.3 ที่อยู่ใน Dev ตอนทำแผน (ฉบับ 14 ธ.ค.) · ไม่ตรง = มีคนแก้ ต้องดูก่อน
ROUNDS = 5  # เพดานท่อวน กันวงไม่จบ · ตัวหยุดจริงอยู่ในกล่อง (เจาะเพิ่มไม่เกิน 3 รอบ)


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
BOX = {"b_v2w3_53cut": "ตัด", "b_v2w3_53grow": "แตก", "b_v2w3_53end": "ปิด"}
N4, NEW = L4, H / "ใหม่"
O5 = H / "ใหม่_ขึ้นDevรอบ5"
SRC = {**{f"b_v2w3_{n}": (NEW / "51.rules.py", None, None) for n in ("51", "52")}}
WAS = {**{f"b_v2w3_{n}": H.parent / f"ของDev/b_v2w3_{n}.rules.py" for n in ("51", "52")}}
FACE = {}
BOX = {i: "" for i in SRC}
r = sync()
doc = copy.deepcopy(r["doc"])
cur = {n["id"]: n for n in doc["nodes"]}
aid = {i: cur[i]["executor"]["agent"]["id"] for i in BOX}
lib = {a["id"]: a for a in call("POST", f"/api/flows/{Q}/agents/full", {"ids": list(aid.values())})["agents"]}
if shared := [n["label"] for n in doc["nodes"] if n["id"] not in BOX and ((n.get("executor") or {}).get("agent") or {}).get("id") in aid.values()]:
    sys.exit(f"ไม่ทำ: กล่องอื่นใช้ Agent เดียวกัน {shared}")
locks = [k for k in r.get("locks") or [] if k.get("key") in BOX]
print("คนในห้อง:", [p["name"] for p in r.get("people", []) if p["cid"] != CID] or "ไม่มี", "· ล็อก:", locks or "ไม่มี")
if locks:
    sys.exit("มีคนกำลังแก้ ไม่ทำ")
want, files = {}, []
for i, k in BOX.items():
    d, e = lib[aid[i]]["def"], cur[i]["executor"]
    if BACK:
        want[i] = json.loads(BAK.read_text(encoding="utf-8"))["agents"][i]["def"]
        continue
    assert e["form"]["rules"]["sha256"] == sha(WAS[i].read_bytes()), f"{i} ใน Dev ไม่ใช่ฉบับที่ผมอัปไว้ (มีคนแก้ หรืออัปไปแล้ว)"
    rules, schema, guide = SRC[i]
    assert "งานดิบ" not in rules.read_text(encoding="utf-8"), "ห้ามเอาฉบับแล็บขึ้นโรงงาน"
    f2 = dict(d["form"])
    for a, path in (("rules", rules), ("schema", schema)):
        if path:
            raw = path.read_bytes()
            files.append(raw)
            f2[a] = {**f2[a], "sha256": sha(raw), "size": len(raw)}
    want[i] = {**d, **({"agents_md": guide.read_text(encoding="utf-8")} if guide else {}), "form": f2}
    print(cur[i]["label"], "→", [a for a in ("agents_md", "form") if want[i][a] != d[a]])
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
before, prod0 = call("GET", f"/api/flows/{Q}/check"), prod()
if not BACK:
    assert not BAK.exists(), "มีสำรองแล้ว ไม่เขียนทับ"
    BAK.write_text(json.dumps({"agents": {i: lib[aid[i]] for i in BOX}, "ผัง": doc}, ensure_ascii=False, indent=1), encoding="utf-8")
for x in files:
    call("PUT", f"/api/blobs/{sha(x)}", raw=x)
rev = {}
for i in BOX:
    a = call("PUT", f"/api/flows/{Q}/agents/{aid[i]}", {"def": want[i], "base": lib[aid[i]]["rev"]})
    rev[i] = a.get("agent", a)["rev"]
for _ in range(20):
    call("POST", f"/api/live/{Q}/flush", {})
    g = {n["id"]: n for n in sync()["doc"]["nodes"]}
    if all(g[i]["executor"]["agent"]["rev"] == rev[i] for i in BOX):
        break
    time.sleep(1.5)
else:
    sys.exit("หยุด: กล่องยังไม่ได้ Agent ใหม่ · คืนด้วย --คืน --go")
old_face = {i: {k: cur[i][k] for k in ("label", "detail")} for i in FACE} if not BACK else {i: {k: n[k] for k in ("label", "detail")} for n in json.loads(BAK.read_text(encoding="utf-8"))["ผัง"]["nodes"] if (i := n["id"]) in FACE}
face = old_face if BACK else FACE
print("ห้องไม่รับ:", sync([{"k": "node", "id": i, "set": v} for i, v in face.items()], sync()).get("fix") or "ไม่มี")
call("POST", f"/api/live/{Q}/flush", {})
now = call("GET", f"/api/flows/{Q}")
an, after = {n["id"]: n for n in now["nodes"]}, call("GET", f"/api/flows/{Q}/check")
by = lambda es: sorted(es, key=lambda e: e["id"])  # noqa: E731
ok = {"2 กล่องได้ฉบับใหม่": all(an[i]["executor"]["form"] == want[i]["form"] and an[i]["executor"]["agents_md"] == want[i]["agents_md"] for i in BOX),
      "กล่องอื่นไม่เปลี่ยน": {k: v for k, v in an.items() if k not in BOX} == {k: v for k, v in cur.items() if k not in BOX}, "ชื่อกล่องตรง": all(an[i][k] == v for i, f in face.items() for k, v in f.items()), "ท่อไม่เปลี่ยน": by(now["edges"]) == by(doc["edges"]), "ตัวใช้งานจริงไม่เปลี่ยน": prod() == prod0,
      "ตรวจผังเหมือนเดิม": before.get("counts") == after.get("counts")}
print("\n".join(f"{'ผ่าน' if v else 'ไม่ผ่าน'} · {k}" for k, v in ok.items()))
print("เสร็จ" if all(ok.values()) else "ต้องดู · คืนด้วย --คืน --go")
