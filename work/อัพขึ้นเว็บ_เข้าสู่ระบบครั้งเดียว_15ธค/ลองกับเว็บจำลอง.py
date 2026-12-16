"""ลอง web_post.py กับเว็บจำลองในเครื่องนี้ (ไม่แตะเว็บจริง ไม่ใช้รหัสผ่านจริง) · python ลองกับเว็บจำลอง.py
เว็บจำลองนับการเข้าสู่ระบบแบบเว็บจริง: ครั้งที่ 11 ใน 5 นาที = 429 ไม่ว่ารหัสถูกหรือผิด
ทุกชิ้นรันเป็นโปรเซสแยกเหมือนกล่องจริง · เวลารอย่อให้สั้นลง"""
import json, shutil, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
H = Path(__file__).resolve().parent
SCRIPT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else H / "web_post.py"
LANES = ["ข่าว", "รีวิวโบรกเกอร์ฟอเรค", "รีวิวโบรกเกอร์หุ้น", "รีวิวโบรกเกอร์คริปโต", "บทความวิเคราะห์", "บทความทั่วไป"]


class W:
    def reset(self):
        self.logins, self.imports, self.good, self.n = [], [], set(), 0
        self.password, self.plan, self.login_plan, self.window, self.always401 = "ทดสอบ-1", [], [], 300, False


w = W(); w.reset(); L = threading.Lock()


class Web(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def say(self, code, body, cookie=None):
        b = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        if cookie: self.send_header("Set-Cookie", f"wcb_admin={cookie}; Path=/; HttpOnly; Max-Age=604800")
        self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if self.path == "/api/admin/login":
            time.sleep(0.15)
            with L:
                now = time.time(); w.logins.append(now)
                if w.login_plan: return self.say(w.login_plan.pop(0), {"error": "ตามบท"})
                if sum(t > now - w.window for t in w.logins) > 10: return self.say(429, {"error": "พยายามเข้าสู่ระบบบ่อยเกินไป"})
                if json.loads(body)["password"] != w.password: return self.say(401, {"error": "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง"})
                w.n += 1; tok = f"TOKEN{w.n}"; w.good.add(tok)
            return self.say(200, {"ok": True}, tok)
        with L:
            code = 200
            if w.always401 or self.headers.get("Cookie", "").removeprefix("wcb_admin=") not in w.good: code = 401
            elif w.plan: code = w.plan.pop(0)
            assert b'name="md"' in body and b'name="images"' in body
            w.imports.append(code)
        self.say(code, {"ok": True, "id": 1} if code == 200 else {"error": f"ตามบท {code}"})


srv = ThreadingHTTPServer(("127.0.0.1", 0), Web); threading.Thread(target=srv.serve_forever, daemon=True).start()
T = Path(tempfile.mkdtemp()); KEY = T / "key.json"; LOGIN = T / "login.json"
BOOT = """
import sys, pathlib, importlib.util
s = importlib.util.spec_from_file_location("web_post", sys.argv[1]); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
m.LOGIN = sys.argv[2] + "/api/admin/login"; m.URLS = {k: v.replace(m.SITE, sys.argv[2]) for k, v in m.URLS.items()}
m.KEY_FILE, m.LOGIN_FILE = pathlib.Path(sys.argv[3]), pathlib.Path(sys.argv[4])
m.RETRY_WAIT, m.PAUSE, m.LOGIN_WINDOW = 0.3, 0, float(sys.argv[5])
assert "worldclassbroker" not in m.LOGIN + "".join(m.URLS.values())
m.run(pathlib.Path.cwd())
"""
# ช่วงที่สคริปต์รอยาวกว่าช่วงที่เว็บนับ (ของจริง 310 กับ 300 วิ) เพราะเว็บจับเวลาตอนคำขอมาถึง สคริปต์จับตอนส่งออก
SPARE = 0.3
made = 0


def start(lane="ข่าว", window=310):
    global made
    made += 1; d = T / f"job{made}"; (d / "in/x/ชิ้น").mkdir(parents=True)
    (d / "in/x/ชิ้น/a.md").write_text("---\ntitle: ลอง\n---\nลอง", encoding="utf-8"); (d / "in/x/ชิ้น/a.webp").write_bytes(b"RIFF")
    (d / "ports.json").write_text(json.dumps({"inputs": {f"รับไฟล์ · {lane}": "in/x"}, "outputs": {"ขึ้นเว็บแล้ว": "out/ok", "ยิงไม่ผ่าน": "out/bad"}}), encoding="utf-8")
    return d, subprocess.Popen([sys.executable, "-X", "utf8", "-c", BOOT, str(SCRIPT), f"http://127.0.0.1:{srv.server_port}", str(KEY), str(LOGIN), str(window)],
                               cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")


def end(x):
    d, p = x; log = p.communicate(timeout=90)[0]
    assert p.returncode == 0, log
    f = list(d.rglob("ผลจากเว็บ.json")); assert len(f) == 1, log
    r = json.loads(f[0].read_text(encoding="utf-8")); r["ok"] = f[0].parts[-3] == "ok"
    everything = log + "".join(q.read_text(encoding="utf-8", errors="replace") for q in (d / "out").rglob("*") if q.is_file())
    assert "TOKEN" not in everything and "ทดสอบ-" not in everything, "รหัสหรือ cookie หลุดลงไฟล์งาน"
    assert r["ok"] or (f[0].parent / "เหตุที่ยิงไม่ผ่าน.txt").is_file()
    return r


one = lambda **k: end(start(**k))  # noqa: E731


def fresh(pw="ทดสอบ-1"):
    w.reset(); LOGIN.unlink(missing_ok=True); KEY.write_text(json.dumps({"password": pw}), encoding="utf-8")


fails = 0


def check(name, ok, seen):
    global fails
    fails += not ok; print("ผ่าน  " if ok else "ไม่ผ่าน", name, "·", seen)


count = lambda rs: f"ขึ้นเว็บ {sum(r['ok'] for r in rs)}/{len(rs)} · เข้าสู่ระบบ {len(w.logins)} ครั้ง"  # noqa: E731
fresh(); rs = [one() for _ in range(20)]
check("20 ชิ้นติดกัน", all(r["ok"] for r in rs) and len(w.logins) == 1, count(rs))
if len(sys.argv) > 1: sys.exit()  # โค้ดเดิม: ดูข้อแรกข้อเดียวพอ
fresh(); rs = [end(x) for x in [start(lane=l) for l in LANES]]
check("6 ช่องยิงพร้อมกัน", all(r["ok"] for r in rs) and len(w.logins) == 1, count(rs))
w.good.clear(); rs = [end(x) for x in [start(lane=l) for l in LANES]]
check("cookie หมดอายุกลางทาง 6 ช่องพร้อมกัน", all(r["ok"] for r in rs) and len(w.logins) == 2, count(rs))
fresh("ผิด"); w.password = "ทดสอบ-1"; rs = [one() for _ in range(15)]
check("รหัสผิด 15 ชิ้น: ถามเว็บครั้งเดียวแล้วหยุด", not any(r["ok"] for r in rs) and len(w.logins) == 1 and "คุณ B" in rs[-1]["why"], count(rs)); print("        ", rs[-1]["why"])
time.sleep(0.05); KEY.write_text(json.dumps({"password": "ทดสอบ-1"}), encoding="utf-8"); r = one()
check("บันทึกรหัสใหม่แล้วยิงต่อได้เอง", r["ok"] and len(w.logins) == 2, count([r]))
fresh(); w.always401 = True; rs = [one() for _ in range(15)]
check("401 ซ้ำหลังเข้าใหม่: หยุดทุกชิ้น", not any(r["ok"] for r in rs) and len(w.logins) == 2 and len(w.imports) == 2, count(rs) + f" · ส่งงาน {w.imports}"); print("        ", rs[0]["why"].replace("\n", " | "))
fresh(); w.login_plan = [429]; t = time.time(); r = one(window=3)
check("429 ตอนเข้าสู่ระบบ: รอครบแล้วเข้าใหม่", r["ok"] and len(w.logins) == 2 and w.logins[1] - w.logins[0] >= 3 - SPARE, count([r]) + f" · รอ {time.time() - t:.1f} วิ (ย่อจาก 310)")
fresh(); w.login_plan = [429, 429]; r = one(window=2)
check("429 สองครั้ง: พักชิ้นนี้", not r["ok"] and len(w.logins) == 2, count([r])); print("        ", r["why"])
fresh(); w.plan = [503, 502]; r = one()
check("เว็บล่ม 2 ครั้งแล้วกลับมา", r["ok"] and r["sends"] == [503, 502, 200], r["sends"])
w.plan = [500] * 9; r = one()
check("เว็บล่มยาว: ลองซ้ำ 3 ครั้งแล้วพัก", not r["ok"] and r["sends"] == [500] * 4, r["sends"]); print("        ", r["why"].replace("\n", " | "))
w.plan = [422]; r = one()
check("ไฟล์ข่าวผิด 422: ไม่ส่งซ้ำ", not r["ok"] and r["sends"] == [422], r["sends"])
fresh(); w.login_plan = [500] * 9; rs = [one(window=2) for _ in range(2)]
check("หน้าเข้าสู่ระบบล่ม: ไม่เกิน 3 ครั้งต่อช่วง", not any(r["ok"] for r in rs) and all(w.logins[i + 3] - w.logins[i] >= 2 - SPARE for i in range(len(w.logins) - 3)), count(rs))
fresh(); rs = []
for _ in range(5): w.good.clear(); rs.append(one(window=3))
check("cookie ตายทุกชิ้น: ไม่เกิน 3 ครั้งต่อช่วง", all(r["ok"] for r in rs) and all(w.logins[i + 3] - w.logins[i] >= 3 - SPARE for i in range(len(w.logins) - 3)), count(rs) + f" · ห่างกัน {[round(w.logins[i + 3] - w.logins[i], 3) for i in range(len(w.logins) - 3)]} (ต้อง ≥ 2.7)")
fresh(); LOGIN.write_text("{พัง", encoding="utf-8"); r = one()
check("ไฟล์จำเสีย: พักพร้อมเหตุ", not r["ok"] and not w.logins, r["why"][:60])
fresh(); KEY.unlink(); r = one()
check("เครื่องที่ไม่มีไฟล์รหัส: พักพร้อมเหตุ", not r["ok"] and not w.logins, r["why"][:60])
KEY = T / "ไม่มีโฟลเดอร์นี้" / "key.json"; LOGIN = KEY.with_name("login.json"); r = one()
check("เครื่องอื่นที่ไม่มีแม้แต่โฟลเดอร์: พักพร้อมเหตุ", not r["ok"] and not w.logins and "ไม่มีไฟล์รหัสผ่าน" in r["why"], r["why"][:60])
BOOT = "import sys; sys.modules['msvcrt'] = None\n" + BOOT; r = one()
check("เครื่อง Mac: พักพร้อมเหตุ", not r["ok"] and "ไม่มีไฟล์รหัสผ่าน" in r["why"], r["why"][:60])
shutil.rmtree(T, ignore_errors=True); print("ไม่ผ่าน", fails, "ข้อ"); sys.exit(bool(fails))
