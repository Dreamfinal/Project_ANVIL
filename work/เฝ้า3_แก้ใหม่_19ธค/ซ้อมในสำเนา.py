"""ซ้อมใส่และย้อนกลับจริงในโรงงานสำเนาชั่วคราว แล้วลบสำเนา (ลงถังขยะ) · เฝ้า 3 Dev ถูกอ่านอย่างเดียว และเทียบก่อนหลังว่าไม่เปลี่ยน · ไม่สั่งรัน"""
import json, subprocess, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8"); H = Path(__file__).resolve().parent; SRC, LAB = "เฝ้า 3 เจาะข้อมูล Dev", "ซ้อมใส่วงกิ่ง Dev"; Q = lambda n: urllib.parse.quote(n, safe="")  # noqa: E731


def call(m, p, b=None):
    r = urllib.request.Request("http://127.0.0.1:8790" + p, method=m, data=None if b is None else json.dumps(b, ensure_ascii=False).encode(), headers={"Content-Type": "application/json"})
    try: t = urllib.request.urlopen(r, timeout=120).read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e: raise SystemExit(f"{m} {urllib.parse.unquote(p)} {e.code} {e.read().decode('utf-8', 'replace')[:800]}")


flat = lambda n: {"nodes": sorted((x for x in call("GET", f"/api/flows/{Q(n)}")["nodes"]), key=lambda x: x["id"]), "edges": sorted(call("GET", f"/api/flows/{Q(n)}")["edges"], key=lambda x: x["id"])}  # noqa: E731
before = flat(SRC); assert LAB not in {p["name"] for p in call("GET", "/api/projects")["projects"]}
call("POST", "/api/projects", {"name": LAB, "copy_from": SRC})
try:
    call("POST", f"/api/projects/{Q(LAB)}/team", {"open": True})  # ช่องแก้ผังสดรับเฉพาะผังที่เปิดให้ทีม · หายไปพร้อมสำเนา
    ids = {n["id"]: call("POST", f"/api/flows/{Q(LAB)}/notes", {"name": n["name"], "text": "ซ้อม"}) for n in call("GET", f"/api/flows/{Q(SRC)}/notes")["notes"] if n["name"].startswith("ข่าวกิ่งที่ทำแล้ว v2")}
    r = call("POST", f"/api/live/{Q(LAB)}/sync", {"cid": "claude-lab", "ops": [], "selected": [], "want": []}); ops = []
    for n in r["doc"]["nodes"]:
        if n.get("notes"): ops.append({"k": "node", "id": n["id"], "set": {"notes": [{**x, "id": ids[x["id"]].get("note", ids[x["id"]])["id"]} for x in n["notes"]]}})
    call("POST", f"/api/live/{Q(LAB)}/sync", {"cid": "claude-lab", "ops": ops, "selected": [], "want": [], "epoch": r["epoch"], "since": r["rev"]}); call("POST", f"/api/live/{Q(LAB)}/flush", {}); start = flat(LAB)
    def run(*a):
        r = subprocess.run([sys.executable, "-X", "utf8", str(H / "ใส่Dev_ข้อ1-3.py"), f"--ที่={LAB}", *a], capture_output=True, text=True, encoding="utf-8"); print(">>", *a, "\n" + r.stdout[-1800:] + r.stderr[-1500:]); assert r.returncode == 0, "ตัวใส่ล้ม"
    run("--go"); new = flat(LAB); agents = len(call("GET", f"/api/flows/{Q(LAB)}/agents")["agents"])
    (H / "ผังหลังใส่_ซ้อม.json").write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")
    run("--คืน", "--go"); back = flat(LAB); strip = lambda f: json.dumps(f, sort_keys=True, ensure_ascii=False)  # noqa: E731
    import re; norev = lambda f: re.sub(r'"rev": "[0-9a-f]+"', "", strip(f))  # noqa: E731
    print("ย้อนแล้วเหมือนก่อนใส่ทุกตัว (ไม่นับเลขรุ่นในคลัง)", norev(back) == norev(start), "| Agent", agents, "→", len(call("GET", f"/api/flows/{Q(LAB)}/agents")["agents"]))
    if norev(back) != norev(start):
        a, b = {x["id"]: x for x in start["nodes"] + start["edges"]}, {x["id"]: x for x in back["nodes"] + back["edges"]}; print("ต่าง", [(i, [k for k in {*a.get(i, {}), *b.get(i, {})} if a.get(i, {}).get(k) != b.get(i, {}).get(k)]) for i in {*a, *b} if a.get(i) != b.get(i)][:12])
finally:
    print("ลบสำเนา", {k: v for k, v in call("POST", f"/api/projects/{Q(LAB)}/delete", {"dry": True}).items() if k in ("name", "folder", "runs", "in_the_way")}); call("POST", f"/api/projects/{Q(LAB)}/delete", {"dry": False}); (H / "สำรอง_ซ้อม.json").unlink(missing_ok=True)
    print("สำเนาหายจากรายชื่อ", LAB not in {p["name"] for p in call("GET", "/api/projects")["projects"]}, "| เฝ้า 3 Dev ไม่เปลี่ยน", flat(SRC) == before)
