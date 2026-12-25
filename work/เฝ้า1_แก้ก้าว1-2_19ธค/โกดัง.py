"""รันกติกาจริงของกล่องในเครื่อง (ไม่เรียก AI) ด้วยคำตอบเดิมของ AI จากชุดหลักฐาน · เวลาในงานตั้งเป็นเวลาจริงของข่าวนั้น"""
import contextlib, datetime as _dt, io, json, re, shutil, sys, tempfile, zipfile
from pathlib import Path
H = Path(__file__).resolve().parent; EV = H.parent / "เฝ้า1_ตรวจทีละกล่อง_19ธค" / "หลักฐาน" / "ผลจริง_v2_16-18ธค.zip"
TH = _dt.timezone(_dt.timedelta(hours=7)); REAL = _dt.datetime; CODE = {}


def rules(box, edition):
    p = next((H / edition / box).glob("*.rules.py"))
    return CODE.setdefault(p, compile(p.read_text(encoding="utf-8"), str(p), "exec"))


class Job:
    """โฟลเดอร์งานแบบที่เครื่องรับงานทำ: in/ข่าว/<ไฟล์> · _note/ · ports.json · _form_job.json"""
    def __init__(self, box, edition, ports, files, notes, now):
        self.code, self.now = rules(box, edition), now; self.dir = Path(tempfile.mkdtemp(prefix="anvil-replay-")); (self.dir / "in/ข่าว").mkdir(parents=True); (self.dir / "_note").mkdir()
        for n, t in files.items(): (self.dir / "in/ข่าว" / n).write_bytes(t if isinstance(t, bytes) else t.encode("utf-8"))
        self.notes = {n: self.dir / "_note" / f"{i}.md" for i, n in enumerate(notes)}
        for n, p in self.notes.items(): p.write_text(notes[n], encoding="utf-8")
        (self.dir / "ports.json").write_text(json.dumps({"notes": {n: {"file": f"_note/{p.name}", "editable": True} for n, p in self.notes.items()}}, ensure_ascii=False), encoding="utf-8")
        (self.dir / "_form_job.json").write_text(json.dumps({"inputs": [f"in/ข่าว/{n}" for n in files], "ports_out": ports, "capabilities": {"form_result_folders": True, "form_result_from": True, "form_before_result": True}}, ensure_ascii=False), encoding="utf-8")

    def run(self, stage):
        now = self.now
        class F(REAL):
            @classmethod
            def now(cls, tz=None): return REAL.now(tz).replace(year=now.year, month=now.month, day=now.day, hour=now.hour, minute=now.minute, second=0, microsecond=0)
        argv, _dt.datetime, sys.argv = sys.argv, F, ["rules", stage, str(self.dir)]
        try:
            with contextlib.redirect_stdout(io.StringIO()) as self.said: exec(self.code, {"__name__": "__main__"})
        except SystemExit: pass
        finally: _dt.datetime, sys.argv = REAL, argv
        p = self.dir / ("_form_before.json" if stage == "before" else "_form_result.json")
        return json.loads(p.read_text(encoding="utf-8"))

    def answer(self, a): (self.dir / "_form_answer.json").write_text(json.dumps(a, ensure_ascii=False), encoding="utf-8"); return self.run("after")

    def folder(self, res):
        """ชิ้นที่ส่งออก → ไฟล์ของกล่องถัดไป (รวม _data-1b.json ที่เครื่องรับงานเขียนจากค่าติดชิ้นงาน)"""
        out = {}
        for f in res["files"]:
            n = f["name"].split("/", 1)[1]
            out[n] = (self.dir / f["from"]).read_bytes() if "from" in f else f["text"] if "text" in f else json.dumps(f["json"], ensure_ascii=False, indent=2)
        out["_data-1b.json"] = json.dumps({"folder": res["files"][0]["name"].split("/")[0], "values": res["values"]}, ensure_ascii=False)
        return out

    def close(self): shutil.rmtree(self.dir, ignore_errors=True)


def pieces_of(prompt):
    """ข้อความของท่อน → เลข จากคำสั่งที่ยื่นให้ AI (เลขขยับได้ถ้าคำต้องห้ามเปลี่ยน จึงหาจากข้อความ)"""
    out = {}
    for m in re.finditer(r"^\[(\d+)(?: · มีจำนวนเงิน)?\] (?:\(หัวข่าว\) )?(.*)$", prompt, re.M): out.setdefault(" ".join(m.group(2).split()), int(m.group(1)))
    return out


def nv_answer(rec, at):
    """ใบคัดข่าวเดิม → คำตอบของ AI (ท่อนที่หาไม่เจอ = None ให้ผู้เรียกข้ามข่าวนั้น)"""
    miss = []
    def n(q):
        q = " ".join((q or "").split())
        if not q: return 0
        if q not in at: miss.append(q); return 0
        return at[q]
    nv, po = rec["News Value"], rec["นโยบาย"]; fixed = po.get("โปรแกรมตัดสินเอง", "").startswith("แก้ชนิด"); main = po["เรื่องหลัก"]
    ptype = "ราคาตลาดรายวัน" if fixed else po["ชนิด"]
    none_u = {"เกิดอะไร": "ไม่มี", "ผู้ใช้คือใคร": "ไม่มีผู้ใช้ทั่วไป", "ยกคำ": ""}; none_n = {"เกิดอะไร": "ไม่มี", "เป็นเรื่องหลักของข่าว": False, "ยกคำ": ""}
    u, k = po.get("เหตุกับผู้ใช้") or none_u, po.get("เหตุใหญ่") or none_n
    r = {"การขยับ": [{**{a: b for a, b in m.items() if a not in ("สถานะ", "ขนาด %", "ไม่นับเพราะ", "ยกคำ")}, "ท่อน": n(m["ยกคำ"])} for m in nv["ผลกระทบ"]["การขยับ"]],
         **{a: n(nv[a]["ยกคำ"]) for a in ("โดดเด่น", "ขัดแย้ง", "ผิดจากที่มีคนคาดไว้", "ความสนใจของคน")}, "มีที่มา": n(rec["มีที่มา"]["ยกคำ"]),
         "เรื่องหลัก": {"ท่อน": n(main["ยกคำ"]) or 1, "ขั้น": main["ขั้น"]}, "ชนิดตามนโยบาย": ptype, "ท่อนชนิด": 0 if fixed else n(po["ยกคำ"]), "ท่อนวงเงิน": n(po["วงเงิน"]["ยกคำ"]),
         "สินทรัพย์หลักคือทองคำ": po["ทองคำ"], "เหตุกับผู้ใช้": {"เกิดอะไร": u["เกิดอะไร"], "ผู้ใช้คือใคร": u["ผู้ใช้คือใคร"], "ท่อน": n(u.get("ยกคำ"))},
         "เหตุใหญ่": {"เกิดอะไร": k["เกิดอะไร"], "เป็นเรื่องหลักของข่าว": k["เป็นเรื่องหลักของข่าว"], "ท่อน": n(k.get("ยกคำ"))}}
    return {"record": r, "port": "คิวรอ"}, miss


def tag_answer(t):
    p = t["ป้าย"]
    return {"record": {"เรื่องโดยย่อ": t["เรื่องโดยย่อ"], "เหตุการณ์ในข่าว": t["เหตุการณ์ในข่าว"], "ป้าย": {"ใคร": t["ป้ายที่ AI เขียน"]["ใคร"], "เรื่องอะไร": p["เรื่องอะไร"],
            "ตัวเลขหลัก": t["ป้ายที่ AI เขียน"]["ตัวเลขหลัก"], "คำหลัก": p["คำหลัก"], "วันที่เหตุการณ์": p["วันที่เหตุการณ์"]}}, "port": "ติดป้ายแล้ว"}


def load():
    z = zipfile.ZipFile(EV); T = [json.loads(l) for l in z.read("ตาราง.jsonl").decode("utf8").splitlines()]
    V = {t["ข่าว"]: t for t in T if t["กล่อง"] == "2.4ตัดสิน"}; D = {t["ข่าว"]: t for t in T if t["กล่อง"] == "2.5เทียบซ้ำ"}
    card = {re.search(r"([0-9a-f]{10})", n).group(1): n for n in z.namelist() if n.startswith("ใบข่าว/")}
    return z, V, D, card


when = lambda s: REAL.strptime(s[:16], "%Y-%m-%d %H:%M").replace(tzinfo=TH)  # noqa: E731
