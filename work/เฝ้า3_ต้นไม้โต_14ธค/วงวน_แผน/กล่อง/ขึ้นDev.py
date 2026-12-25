"""วงวนเจาะกิ่งขึ้น เฝ้า 3 เจาะข้อมูล Dev · แตะเฉพาะกรุ๊ป "5 · กิ่ง v2" · ไม่เปิดโรงงาน ไม่กดรัน
  5.3 (ฉบับซ่อมรายข้อ) → 5.3ข ซ่อมรายข้อ → 5.3ค ตัดกิ่งอ่อน → 5.3ง แตกกิ่งในกิ่ง → ยังโต วนกลับ 5.3 · สุดกิ่ง → ⑂ มีกิ่งวัดราคาไหม
  งานล้มในวง → 5.3จ ปิดต้นไม้ → ไปต่อด้วยของที่มี · ยังไม่มีอะไรเลย = 5.7 พักงาน
  python ขึ้นDev.py               ดูอย่างเดียว + ตรวจผัง
  python ขึ้นDev.py --go          สำรองแล้วอัป
  python ขึ้นDev.py --คืน --go    คืนแบบก่อนมีวง"""
import copy, hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request  # noqa: E401
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
L4, API, CID, BAK = H.parents[1] / "แล็บ4_กล่องซ่อม/ใหม่", "http://127.0.0.1:8790", "claude-loop-dev", H / "สำรองDev.json"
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
form = lambda name, d, k: {"schema": {"name": f"{name}.schema.json", "sha256": sha(x := (d / f"{k}.schema.json").read_bytes()), "size": len(x)},  # noqa: E731
                           "rules": {"name": f"{name}.rules.py", "sha256": sha(y := (d / f"{k}.rules.py").read_bytes()), "size": len(y)}}
FILES = [L4 / "53.rules.py", *[d / f"{k}.{x}" for d, k in ((L4, "53ข"), (H / "ใหม่", "ตัด"), (H / "ใหม่", "แตก"), (H / "ใหม่", "ปิด")) for x in ("schema.json", "rules.py")]]
assert all(b"\xe0\xb8\x87\xe0\xb8\xb2\xe0\xb8\x99\xe0\xb8\x94\xe0\xb8\xb4\xe0\xb8\x9a" not in f.read_bytes() for f in FILES), "ห้ามเอาฉบับแล็บ (งานดิบ) ขึ้นโรงงาน"
r = sync()
doc = copy.deepcopy(r["doc"])
cur, edges = {n["id"]: n for n in doc["nodes"]}, {e["id"]: e for e in doc["edges"]}
ex = cur[B53]["executor"]
aid = ex["agent"]["id"]
lib = {a["id"]: a for a in call("POST", f"/api/flows/{Q}/agents/full", {"ids": [aid]})["agents"]}
port = lambda i, n: {"id": i, "name": n}  # noqa: E731
NEW = [  # (รหัสกล่อง, ชื่อ Agent, โฟลเดอร์, ไฟล์, ชื่อกล่อง, x, y, ช่องส่ง, คำอธิบาย)
    ("b_v2w3_53k", "v2 · 5.3ข ซ่อมรายข้อ", L4, "53ข", "5.3ข ซ่อมรายข้อ", 1427, 1080, [("out", "ผลกิ่ง")],
     "ไม่ค้นเว็บ · ซ่อมเฉพาะข้อที่ 5.3 พบของแล้วแต่คำยกไม่ตรง มีชื่อสื่อ หรือคำยกสั้นกว่าข้อความ · ไม่มีข้อให้ซ่อม = ส่งผ่าน ไม่ใช้ AI"),
    ("b_v2w3_53cut", "v2 · 5.3ค ตัดกิ่งอ่อน", H / "ใหม่", "ตัด", "5.3ค ตัดกิ่งอ่อน", 1828, 1080, [("out", "ตัดแล้ว")],
     "ไม่ค้นเว็บ · AI บอกทีละกิ่งว่าตัดทิ้งแล้วผู้อ่านขาดอะไรไหม โปรแกรมตัด: คนละผู้อ่าน · คนละเรื่อง · ไม่ขาดอะไร · มีแต่ข้อที่บอกว่าเอกสารไม่ได้ระบุ · ของทุกรอบเก็บใน _ต้นไม้-<id>.เดิม"),
    ("b_v2w3_53grow", "v2 · 5.3ง แตกกิ่งในกิ่ง", H / "ใหม่", "แตก", "5.3ง แตกกิ่งในกิ่ง", 2229, 1080, [("more", "ยังโต"), ("out", "สุดกิ่ง")],
     "ไม่ค้นเว็บ · ดูเฉพาะกิ่งที่รอด แตกคำถามต่อ: เติมกิ่งเดิมให้หนา หรือกิ่งใหม่ที่เป็นข่าวของตัวเอง · ยังโต = วนกลับ 5.3 รอบละไม่เกิน 2 กิ่ง · สุดกิ่ง = ไม่มีคำถามใหม่ หรือเจาะเพิ่มครบ 3 รอบ"),
    ("b_v2w3_53end", "v2 · 5.3จ ปิดต้นไม้", H / "ใหม่", "ปิด", "5.3จ ปิดต้นไม้", 2630, 1080, [("out", "ไปต่อ")],
     "ไม่ใช้ AI · งานในวงล้มหรือวนเกินเพดาน = เอาของรอบก่อนหน้าไปเขียนข่าวต่อ ไม่ทิ้งทั้งข่าว · เจาะรอบแรกล้มและยังไม่มีอะไรเลย = พักงานเหมือนเดิม"),
]
boxes, defs = {}, {}
for i, an, d, k, label, x, y, outs, detail in NEW:
    s = i.removeprefix("b_")
    e = {a: v for a, v in lib[aid]["def"].items() if a not in ("links", "agents_md", "form", "internet")}
    defs[i] = (an, {**e, "agents_md": (d / f"{k}.AGENTS.md").read_text(encoding="utf-8"), "internet": False, "form": form(label.split(" ", 1)[1], d, k)})
    boxes[i] = {"kind": "box", "parent": G, "label": label, "detail": detail, "x": x, "y": y, "inputs": [{"id": f"p_{s}_in", "name": "รับ", "required": True}],
                "outputs": [*[port(f"p_{s}_{a}", n) for a, n in outs], port(f"p_{s}_park", "พักงาน")], "trigger": "each", "concurrency": None, "requires": [],
                "on_fail": f"p_{s}_park", "executor": {a: ex[a] for a in ("type", "provider", "model", "effort") if a in ex}}
pipe = lambda a, ap, b, bp, **m: {"from": {"node": f"b_v2w3_{a}" if a[0] == "5" else a, "port": f"p_v2w3_{a}_{ap}" if a[0] == "5" else ap}, "to": {"node": f"b_v2w3_{b}" if b[0] == "5" else b, "port": f"p_v2w3_{b}_{bp}" if b[0] == "5" else bp}, **m}  # noqa: E731
PIPES = {"e_v2w3_058": pipe("53", "out", "53k", "in"), "e_v2w3_047": pipe("53", "park", "53end", "in"),  # สองเส้นเดิมของ 5.3 เปลี่ยนปลายทาง
         "e_v2w3_201": pipe("53k", "out", "53cut", "in"), "e_v2w3_202": pipe("53cut", "out", "53grow", "in"), "e_v2w3_203": pipe("53grow", "more", "53", "in", maxHops=ROUNDS),
         "e_v2w3_204": pipe("53grow", "out", "t_v2w3_priceway", "in"), "e_v2w3_205": pipe("53k", "park", "53end", "in"), "e_v2w3_206": pipe("53cut", "park", "53end", "in"),
         "e_v2w3_207": pipe("53grow", "park", "53end", "in"), "e_v2w3_208": pipe("53end", "out", "t_v2w3_priceway", "in"), "e_v2w3_209": pipe("53end", "park", "t_v2w3_hold5", "in")}
SIZE = {"h": max(cur[G]["h"], 1080 + 300)}
D53 = {**lib[aid]["def"], "form": {**ex["form"], "rules": form("นักเจาะกิ่ง", L4, "53")["rules"]}} if (L4 / "53.schema.json").exists() else None
if D53 is None:
    D53 = {**lib[aid]["def"], "form": {**ex["form"], "rules": {"name": ex["form"]["rules"]["name"], "sha256": sha(x := (L4 / "53.rules.py").read_bytes()), "size": len(x)}}}
DET53 = cur[B53]["detail"].split(" · รอบวน")[0] + " · รอบวน: เจาะเฉพาะกิ่งที่ 5.3ง ส่งมา"
print("คนในห้อง:", [p["name"] for p in r.get("people", []) if p["cid"] != CID] or "ไม่มี", "· ล็อก:", [k for k in r.get("locks") or [] if k.get("key") in (B53, G)] or "ไม่มี")
if [k for k in r.get("locks") or [] if k.get("key") in (B53, G)]:
    sys.exit("มีคนกำลังแก้ ไม่ทำ")


if shared := [n["label"] for n in doc["nodes"] if n["id"] != B53 and ((n.get("executor") or {}).get("agent") or {}).get("id") == aid]:
    sys.exit(f"ไม่ทำ: กล่องอื่นใช้ Agent เดียวกับ 5.3: {shared}")


def after_doc():
    d = copy.deepcopy(doc)
    for n in d["nodes"]:
        if n["id"] == B53:
            n["executor"], n["detail"] = {**n["executor"], "form": D53["form"]}, DET53
        if n["id"] == G:
            n.update(SIZE)
    d["nodes"] += [{"id": i, **b, "executor": {**b["executor"], **defs[i][1]}} for i, b in boxes.items()]
    d["edges"] = [e for e in d["edges"] if e["id"] not in PIPES] + [{"id": i, **p} for i, p in PIPES.items()]
    return d


key = lambda x: (x.get("level"), x.get("code"), x.get("message"))  # noqa: E731
news = lambda a, b: [x for x in b.get("issues", []) if key(x) not in {key(y) for y in a.get("issues", [])}]  # noqa: E731
if not BACK:
    assert ex["form"]["rules"]["sha256"].startswith(OLD53), "5.3 ใน Dev ไม่ใช่ฉบับที่ทำแผนไว้ (มีคนแก้ หรืออัปไปแล้ว)"
    assert not set(boxes) & set(cur) and not {i for i in PIPES if i > "e_v2w3_200"} & set(edges), "มีวงอยู่แล้ว"
    assert edges["e_v2w3_058"]["from"]["node"] == edges["e_v2w3_047"]["from"]["node"] == B53
    for f in FILES:
        call("PUT", f"/api/blobs/{sha(f.read_bytes())}", raw=f.read_bytes()) if GO else None
    flow = call("GET", f"/api/flows/{Q}")
    full = lambda d: {**{k: flow[k] for k in ("schema", "name")}, "nodes": d["nodes"], "edges": d["edges"]}  # noqa: E731
    c0, c1 = call("POST", "/api/compile", full(doc)), call("POST", "/api/compile", full(after_doc()))
    print("กล่อง", len(cur), "→", len(cur) + len(boxes), "· ท่อ", len(edges), "→", len({**edges, **PIPES}), "· กรุ๊ป 5 สูง", cur[G]["h"], "→", SIZE["h"])
    print("ตรวจผัง ok", c0.get("ok"), "→", c1.get("ok"), "· ข้อใหม่:", [(x["level"], x["message"][:200]) for x in news(c0, c1)] or "ไม่มี")
if not GO:
    sys.exit("ดูอย่างเดียว (ใส่ --go เพื่อทำ)")
before, prod0 = call("GET", f"/api/flows/{Q}/check"), prod()
if BACK:
    old = json.loads(BAK.read_text(encoding="utf-8"))
    was = {n["id"]: n for n in old["ผัง"]["nodes"]}
    d53, ops = old["agent53"]["def"], [{"k": "edge", "id": i, "v": None} for i in PIPES if i > "e_v2w3_200"]
    ops += [{"k": "edge", "id": i, "v": {k: v for k, v in next(e for e in old["ผัง"]["edges"] if e["id"] == i).items() if k != "id"}} for i in ("e_v2w3_058", "e_v2w3_047")]
    ops += [{"k": "node", "id": i, "del": True} for i in boxes] + [{"k": "node", "id": B53, "set": {"detail": was[B53]["detail"]}}, {"k": "node", "id": G, "set": {"h": was[G]["h"]}}]
else:
    assert not BAK.exists(), "มีสำรองแล้ว ไม่เขียนทับ"
    BAK.write_text(json.dumps({"ผัง": doc, "agent53": lib[aid]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("สำรองแล้ว", BAK.name, f"{BAK.stat().st_size:,} ไบต์")
    have, d53, ops = {a["name"]: a for a in call("GET", f"/api/flows/{Q}/agents")["agents"]}, D53, [{"k": "node", "id": G, "set": SIZE}]
    for i, (an, d) in defs.items():
        if an in have:
            c = call("POST", f"/api/flows/{Q}/agents/full", {"ids": [have[an]["id"]]})["agents"][0]
            a = call("PUT", f"/api/flows/{Q}/agents/{c['id']}", {"def": d, "base": c["rev"]})
        else:
            a = call("POST", f"/api/flows/{Q}/agents", {"name": an, "category": lib[aid].get("category") or "", "total": 1, "def": d})
        a = a.get("agent", a)
        boxes[i]["executor"] |= {**d, "agent": {"id": a["id"], "name": a["name"], "rev": a["rev"]}}
        ops.append({"k": "node", "id": i, "new": True, "set": boxes[i]})
    ops += [{"k": "edge", "id": i, "v": p} for i, p in PIPES.items()] + [{"k": "node", "id": B53, "set": {"detail": DET53}}]
a = call("PUT", f"/api/flows/{Q}/agents/{aid}", {"def": d53, "base": lib[aid]["rev"]})
rev = a.get("agent", a)["rev"]
for _ in range(20):  # ห้องผังรับ Agent ใหม่จากคลังเอง ไม่ทันที
    call("POST", f"/api/live/{Q}/flush", {})
    r = sync()
    if next(n for n in r["doc"]["nodes"] if n["id"] == B53)["executor"]["agent"]["rev"] == rev:
        break
    time.sleep(1.5)
else:
    sys.exit("หยุด: 5.3 ยังไม่ได้ Agent ใหม่ · คืนด้วย --คืน --go")
s = sync(ops, r)
print("ห้องไม่รับ:", s.get("fix") or "ไม่มี")
call("POST", f"/api/live/{Q}/flush", {})
now = call("GET", f"/api/flows/{Q}")
an, ae, after = {n["id"]: n for n in now["nodes"]}, {e["id"]: e for e in now["edges"]}, call("GET", f"/api/flows/{Q}/check")
keep = lambda m: {k: v for k, v in m.items() if k not in boxes and k not in (B53, G) and k not in PIPES}  # noqa: E731
bare = lambda e: {k: e[k] for k in ("from", "to", "maxHops") if e.get(k) is not None}  # noqa: E731
ok = {"กติกา 5.3 ตรง": an[B53]["executor"]["form"] == d53["form"], "กล่องอื่นไม่เปลี่ยน": keep(an) == keep(cur), "ท่ออื่นไม่เปลี่ยน": keep(ae) == keep(edges),
      "กล่องใหม่": not set(boxes) & set(an) if BACK else all(an[i]["executor"].get("form") == defs[i][1]["form"] and an[i]["executor"].get("agents_md") == defs[i][1]["agents_md"] and an[i]["on_fail"] == b["on_fail"] for i, b in boxes.items()),
      "ท่อของวง": set(ae) == {e["id"] for e in old["ผัง"]["edges"]} if BACK else all(bare(ae[i]) == bare(p) for i, p in PIPES.items()),
      "ตัวใช้งานจริง (เฝ้า 3 เจาะข้อมูล) ไม่เปลี่ยน": prod() == prod0}
print("\n".join(f"{'ผ่าน' if v else 'ไม่ผ่าน'} · {k}" for k, v in ok.items()))
bad = [x for x in news(before, after) if x.get("level") != "info"]
print("ตรวจผัง", before.get("counts"), "→", after.get("counts"), "· ข้อใหม่:", [x["message"][:200] for x in news(before, after)] or "ไม่มี")
print("เสร็จ" if all(ok.values()) and not bad else "ต้องดู · คืนด้วย --คืน --go")
