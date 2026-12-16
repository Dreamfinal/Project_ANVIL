"""ตัวตรวจบทแปลรุ่น 2 (16 ธ.ค. 2569 เช้า) ใส่คู่กันทั้ง "เฝ้า 5 รูป-แปล" และ "เฝ้า 5 รูป-แปล Dev" (คุณTop: ต้อง mirror ทั้งสอง)
1) w5_desk.py รุ่น 1 → รุ่น 2 ของแต่ละโรงงานเอง (โปรดักชัน 25 กล่อง · Dev 27)
2) ปิด "🔗 ANVIL ใส่ลิงก์ให้" ในกล่องนักแปล 25 กล่อง: รหัส [L1] ของปุ่มนี้ชนกับรหัส ⟦L1⟧ ของใบมอบหมาย ซึ่งกติกาใส่ลิงก์คืนให้เองอยู่แล้ว
python ติดตั้ง_รุ่น2.py [--go]  ·  ย้อนกลับ: --คืน [--go]  ·  รอบที่เปิดอยู่แต่ไม่แตะกล่องแปลไม่เป็นไร (รอบใช้ผังรุ่นของมันเอง)"""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, uuid
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent; API, N = "http://127.0.0.1:8790", "w5_desk.py"
GO, BACK = "--go" in sys.argv, "--คืน" in sys.argv
sha = lambda b: hashlib.sha256(b).hexdigest()  # noqa: E731
SETS = [("เฝ้า 5 รูป-แปล Dev", "w5_desk_แปล.py", 27), ("เฝ้า 5 รูป-แปล", "w5_desk_แปล_โปรดักชัน.py", 25)]


def call(path, body=None, raw=None, method=None):
    data = raw if raw is not None else None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(API + path, data=data, method=method, headers={"Content-Type": "application/octet-stream" if raw is not None else "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r: return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"Server ไม่รับ {path}: {e.code} {e.read().decode('utf-8', 'replace')[:1500]}")


def is_translator(n): return "นักแปล" in str(n.get("label")) and bool((n.get("executor") or {}).get("form"))


plans = []
for name, f, many in SETS:
    F = "/api/flows/" + urllib.parse.quote(name); old, new = (H / "รุ่น1_ตี2" / f).read_bytes(), (H / f).read_bytes()
    if BACK: old, new = new, old
    nodes = call(F)["nodes"]; base, changes = {}, []
    for n in nodes:
        e = n.get("executor") or {}; rules = (e.get("form") or {}).get("rules") or {}
        s = [x for x in e.get("scripts") or [] if x["name"] == N and x["sha256"] == sha(old)]; r = rules.get("name") == N and rules.get("sha256") == sha(old)
        if not s and not r: continue
        x = call(f"{F}/boxes/{n['id']}")
        if x["locked_by"]: sys.exit(f"ไม่ทำ: มีคนเปิดตั้งค่า {x['label']} ใน {name} อยู่")
        files = {}
        if s: files["scripts"] = [{"name": y["name"], "sha256": sha(new) if y["name"] == N else y["sha256"]} for y in x["places"]["scripts"]]
        if r: files["form_rules"] = {"name": N, "sha256": sha(new)}
        base[n["id"]] = x["base"]; changes.append({"do": "set_files", "box": n["id"], "files": files})
    if len(changes) != many: sys.exit(f"ไม่ทำ: {name} ควรเป็น {many} กล่อง ได้ {len(changes)} (ทีมอาจแก้ไปแล้ว)")
    tr = [n for n in nodes if is_translator(n)]; aids = [n["executor"]["agent"]["id"] for n in tr]
    if len(tr) != 25 or len(set(aids)) != 25: sys.exit(f"ไม่ทำ: {name} นักแปลควรมี 25 กล่อง 25 Agent")
    for g in call(F + "/going")["runs"]:
        run = call(f"/api/runs/{g['run_id']}"); rng = (run.get("run") or run).get("range") or {}
        touch = {rng.get("from"), rng.get("to")} & set(base)
        if not rng or touch: sys.exit(f"ไม่ทำ: {name} มีรอบ {g['run_id']} ที่ใช้กล่องแปลอยู่")
    call("/api/tool/blobs/" + sha(new), raw=new, method="PUT")
    req = {"base": base, "changes": changes}; t = call(F + "/changes/try", req)
    print(name, "· ไฟล์", len(changes), "กล่อง · ข้อผิดใหม่", t["new_errors"], "· ปุ่มลิงก์ตอนนี้เปิด", sum(n["executor"].get("links") == "anvil" for n in tr))
    if t["new_errors"]: sys.exit("ไม่ทำ: ผังมีข้อผิดใหม่")
    plans.append((name, F, new, req, t, aids))
if not GO: sys.exit("ดูอย่างเดียว · ใส่ --go เพื่อทำจริง")
for name, F, new, req, t, aids in plans:
    call(F + "/changes", {**req, "request_id": uuid.uuid4().hex, "scope": t["scope"], "rollback": list(req["base"]) if BACK else [],
                          "why": "ตัวตรวจบทแปลกลับรุ่น 1" if BACK else "ตัวตรวจบทแปลรุ่น 2: 00.01 = 12:01 a.m. · ไม่ตีตกปีที่ละไว้ · คำทั่วไปภาษาอังกฤษแปลได้"})
    lib = {a["id"]: a for a in call(F + "/agents/full", {"ids": aids})["agents"]}; revs = {}
    for a in aids:
        d = dict(lib[a]["def"])
        if BACK: d["links"] = "anvil"
        else: d.pop("links", None)
        if d != lib[a]["def"]: got = call(f"{F}/agents/{a}", {"def": d, "base": lib[a]["rev"]}, method="PUT"); revs[a] = (got.get("agent") or got)["rev"]
    qf = F.rsplit("/", 1)[1]; left = []
    for _ in range(20):  # ห้องผังรับ Agent ใหม่ให้กล่องเอง ไม่ทันที
        call(f"/api/live/{qf}/flush", {}, method="POST"); now = call(F)["nodes"]
        left = [n["label"] for n in now if is_translator(n) and ((n["executor"].get("links") == "anvil") != BACK or n["executor"]["form"]["rules"]["sha256"] != sha(new))]
        if not left: break
        time.sleep(1.5)
    print(name, "· อัป Agent", len(revs), "· กล่องที่ยังไม่ได้รุ่นใหม่", left or "ไม่มี", "· ตรวจผัง", call(F + "/check")["counts"])
