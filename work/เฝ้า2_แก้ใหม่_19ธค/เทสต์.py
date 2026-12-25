"""เทสต์โปรแกรมของสองกล่องใหม่ (0 token) · ชิ้นที่ได้ต้องผ่านกล่องจริงของ QC ภาษา และขั้นเตรียมของเฝ้า 3 Dev ทุกกล่องที่อ่านใบงาน"""
import os; from ห้องลอง import *
F3 = Path(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/win11/AppData/Local/Temp/claude/s/673676184554/scratchpad/f3now"); F2 = F3.parent / "f2"; N = [0, 0]
def ok(name, good, why=""): N[0] += bool(good); N[1] += 1; print("ผ่าน " if good else "ไม่ผ่าน", name, "" if good else str(why)[:400])
pickc = lambda w: next(c for c, h in HEAD.items() if h and w in h)  # noqa: E731
A1 = {"record": {"ผู้อ่านหลัก": "ผู้กู้ในญี่ปุ่นที่มีสินเชื่อดอกเบี้ยลอยตัว", "เกี่ยวข้องโดย": "มีสัญญา", "ระดับเงิน": "M2", "ทางเงิน": "หนี้", "ทำไมต้องรู้": "ดอกเบี้ยนโยบายที่ขึ้นอาจทำให้ดอกเบี้ยเงินกู้ขึ้นตาม ต้องตรวจสัญญา", "ตัววัดเงิน": "ดอกเบี้ยเงินกู้ที่จ่าย", "ใครบอก": "ประกาศของธนาคารกลางญี่ปุ่น", "หลักฐานตั้งต้น": [1]}, "port": "กลุ่มผู้อ่าน"}
H1 = lambda d, n: {"ด้าน": d, "ประเด็น": f"เรื่อง{d}ของดอกเบี้ย", "ประโยชน์": "วางแผนผ่อนได้", "ท่อน": n}  # noqa: E731
A2 = {"record": {"คำถามหลัก": "ธนาคารกลางญี่ปุ่นขึ้นดอกเบี้ยนโยบายแล้ว ผู้กู้ดอกเบี้ยลอยตัวจะจ่ายเพิ่มด้วยเงื่อนไขอะไร?", "เกิดอะไรขึ้น": "ธนาคารกลางญี่ปุ่นขึ้นดอกเบี้ยจากเท่าไรเป็นเท่าไร?", "ทำไม": "ธนาคารกลางญี่ปุ่นให้เหตุผลอะไรในการขึ้นครั้งนี้?", "ใครได้ใครเสีย": "ผู้กู้กับผู้ฝากเงินได้รับผลต่างกันอย่างไร?", "ต่อไปต้องจับตาอะไร": "การประชุมครั้งถัดไปจะพิจารณาอะไร?",
                 "ยืนยันเพิ่มเติม": ["ดอกเบี้ยเงินกู้ของธนาคารใหญ่ จากประกาศของธนาคาร"], "ทิศกิ่ง": [H1("กลไก", 1), H1("ขนาด", 2)], "หมวดเจาะ": "central-bank", "subcat": "boj"}, "port": "ใบงาน"}
def mod(a, *kv): return {**a, "record": {**a["record"], **dict(zip(kv[::2], kv[1::2]))}}  # ไม่ใช้ชื่อช่องเป็นตัวแปร: ไพทอนเปลี่ยนสระอำในชื่อตัวแปร
B = pickc("BOJ raises interest rates to 31-year high"); f = news(B); b, _ = run(rules_of("1.1"), f, "before"); ok("1.1 เตรียมคำสั่งได้ ไม่แนบไฟล์", b.get("attach") == [] and "เรื่องหลัก (กำหนดแล้ว" in b.get("prompt", ""), b)
ok("คำสั่งไม่มีชื่อสำนักข่าวหรือลิงก์", "http" not in b["prompt"] and not any(re.search(rf"(?<![A-Za-z0-9]){re.escape(w)}(?![A-Za-z0-9])", b["prompt"], re.I) for w in json.loads(f[f"_คัดข่าว-{B}.json"])["ชื่อที่ห้ามเอ่ย"] if len(w) > 4), b["prompt"][:300])
x, o1 = run(rules_of("1.1"), f, "after", A1); ok("1.1 ส่งต่อทุกไฟล์ตรงทุกไบต์ + _ผู้อ่าน", x.get("port") == "กลุ่มผู้อ่าน" and all(o1.get("ข้อมูลดิบ/" + n) == t for n, t in f.items()) and len(o1) == len(f) + 1, x)
R = lambda o: json.loads(o[f"ข้อมูลดิบ/_ผู้อ่าน-{B}.json"])  # noqa: E731
x, o = run(rules_of("1.1"), f, "after", mod(A1, "ระดับเงิน", "M1", "ตัววัดเงิน", "")); ok("M1 ไม่มีตัววัด → M2 เอง", R(o)["ระดับเงิน"] == "M2", x)
x, o = run(rules_of("1.1"), f, "after", mod(A1, "ทางเงิน", "ยังต้องพิสูจน์")); ok("ยังต้องพิสูจน์ → M3 ตัววัดว่าง", R(o)["ระดับเงิน"] == "M3" and R(o)["ตัววัดเงิน"] == "", x)
x, _ = run(rules_of("1.1"), f, "after", mod(A1, "ผู้อ่านหลัก", "คนในประเทศที่เกิดเรื่อง")); ok("ผู้อ่านกว้างลอยๆ → ถามใหม่", x.get("retry") is True, x)
x, o = run(rules_of("1.1"), f, "after", mod(A1, "ผู้อ่านหลัก", "คนในประเทศที่เกิดเรื่อง"), 3); ok("ครั้งที่ 3 ยังกว้าง → ส่งต่อ ไม่พักข่าว", x.get("port") == "กลุ่มผู้อ่าน", x)
D = pickc("dictation tool"); fd = news(D); x, _ = run(rules_of("1.1"), fd, "after", mod(A1, "ผู้อ่านหลัก", "ผู้ถือหุ้นเทคโนโลยี", "เกี่ยวข้องโดย", "ถือครอง", "ตัววัดเงิน", "ราคาหุ้น Nvidia")); ok("ข่าวเปิดฟีเจอร์ เลือกราคาหุ้น → ถามใหม่", x.get("retry") is True and "ราคาหุ้น" in x["error"], x)
S = pickc("Stellantis shares down 9%"); x, _ = run(rules_of("1.1"), news(S), "after", mod(A1, "ผู้อ่านหลัก", "ผู้ถือหุ้น Stellantis", "เกี่ยวข้องโดย", "ถือครอง", "ตัววัดเงิน", "ราคาหุ้น Stellantis")); ok("ข่าวหุ้นตก เลือกราคาหุ้นได้", "error" not in x, x)
x, _ = run(rules_of("1.1"), f, "after", mod(A1, "ใครบอก", "")); ok("ไม่บอกที่มา → ถามใหม่", x.get("retry") is True, x)
for k, g in (("ไม่มีป้ายข่าว", {n: t for n, t in f.items() if "_ป้ายข่าว" not in n}), ("ไม่มีไฟล์ข่าว", {n: t for n, t in f.items() if "ข่าวต้นทาง" not in n}), ("สองข่าวในชิ้นเดียว", {**f, **fd}), ("ผ่านกล่องนี้แล้ว", {n.split("/")[1]: t for n, t in o1.items()})):
    x, _ = run(rules_of("1.1"), g, "before"); ok(f"ขาเข้าผิด: {k} → หยุดก่อนเรียก AI", x.get("retry") is False, x)
b, _ = run(rules_of("1.2"), o1, "before"); ok("1.2 เตรียมคำสั่งได้", "ผู้อ่านหลัก (กำหนดแล้ว" in b.get("prompt", "") and b["attach"] == [], b)
x, o2 = run(rules_of("1.2"), o1, "after", A2); sh = o2.get(f"ใบงาน-{B}.md", b"").decode(); ok("1.2 ออกใบงาน บอกที่มาของเรื่องหลัก", x.get("port") == "ใบงาน" and "มาจาก: ประกาศของธนาคารกลางญี่ปุ่น" in sh and "แต่ยังไม่เริ่ม" not in sh, x); print(sh)
ok("ธนาคารกลางขึ้นดอกเบี้ย = แตกกิ่งทาง A", json.loads(o2[f"ข้อมูลดิบ/_หัวหน้า-{B}.json"])["กติกา"] == "A", o2[f"ข้อมูลดิบ/_หัวหน้า-{B}.json"].decode())
x, o = run(rules_of("1.2"), o1, "after", mod(A2, "ทิศกิ่ง", [], "ยืนยันเพิ่มเติม", [])); ok("ไม่มีทิศกิ่งก็ส่งได้ และไม่มีขีดนำหน้าในหัวข้อทิศกิ่ง", x.get("port") and "\n- " not in o[f"ใบงาน-{B}.md"].decode().split("## ทิศที่น่าแตกกิ่ง")[1].split("## ")[0], x)
x, _ = run(rules_of("1.2"), o1, "after", mod(A2, "คำถามหลัก", "ราคาหุ้นของผู้อ่านเปลี่ยนไปเท่าไร และใครประเมินไว้?")); ok("คำถามหลุดไปราคาหุ้น → ถามใหม่", x.get("retry") is True, x)
x, _ = run(rules_of("1.2"), o1, "after", mod(A2, "คำถามหลัก", "ราคาหุ้นของผู้อ่านเปลี่ยนไปเท่าไร และใครประเมินไว้?"), 2); ok("ครั้งที่ 2 ยังหลุด → ส่งต่อพร้อมป้ายระวัง", x.get("port") and "ระวัง" in x["note"], x)
x, o = run(rules_of("1.2"), o1, "after", mod(A2, "หมวดเจาะ", "economy")); ok("หมวดย่อยถูก หมวดผิด → โปรแกรมแก้", json.loads(o[f"_หมวดเจาะ-{B}.json"]) == {"หมวดเจาะ": "central-bank"}, x)
x, o = run(rules_of("1.2"), o1, "after", mod(A2, "ทำไม", "ธนาคารกลางญี่ปุ่นขึ้นดอกเบี้ยเมื่อ 18 ธ.ค. 2026 เพราะอะไร ดู https://a.com/x")); t = o[f"ใบงาน-{B}.md"].decode(); ok("ปี ค.ศ. → พ.ศ. และตัดลิงก์เอง", "18 ธ.ค. 2569 เพราะอะไร ดู?" in t, t[:900])
x, _ = run(rules_of("1.2"), o1, "after", mod(A2, "ทำไม", "מספר ของธนาคารกลางญี่ปุ่นคืออะไร?")); ok("ตัวอักษรฮีบรู → ถามใหม่", x.get("retry") is True, x)
x, o = run(rules_of("1.2"), o1, "after", mod(A2, "ทำไม", "מספר ของธนาคารกลางญี่ปุ่นคืออะไร?"), 3); ok("ครั้งที่ 3 → ตัดคำนั้นทิ้งแล้วส่ง", x.get("port") and "מספר" not in o[f"ใบงาน-{B}.md"].decode(), x)
x, _ = run(rules_of("1.2"), o2 | {}, "before"); ok("ใบงานที่ออกแล้วเข้าซ้ำ → หยุด", x.get("retry") is False, x)
# ---- QC ภาษา (กล่องจริงใน Dev)
def qc(files):
    d = Path(tempfile.mkdtemp(prefix="anvil-qc-")); [((d / "in/ใบงาน" / n).parent.mkdir(parents=True, exist_ok=True), (d / "in/ใบงาน" / n).write_bytes(t)) for n, t in files.items()]
    r = subprocess.run([sys.executable, "-X", "utf8", str(F2 / "1.6/QCภาษา.py")], env={**os.environ, "ANVIL_IN": str(d / "in"), "ANVIL_OUT": str(d / "out")}, capture_output=True, text=True, encoding="utf-8")
    o = {p.relative_to(d / "out").as_posix().split("/", 2)[2]: p.read_bytes() for p in (d / "out").rglob("*") if p.is_file()}; port = next((d / "out").iterdir()).name if (d / "out").exists() else r.stderr; shutil.rmtree(d, ignore_errors=True); return port, o
port, oq = qc(o2); ok("QC ภาษา: ผ่าน ไฟล์ตรงทุกไบต์", port == "ผ่าน" and oq == o2, port)
bad = {**o2, f"ใบงาน-{B}.md": o2[f"ใบงาน-{B}.md"] + "\nמספר\n".encode()}; port, ob = qc(bad); b, _ = run(rules_of("1.2"), ob, "before"); ok("QC ส่งกลับ → 1.2 รับและบอก AI ว่าคำไหน", port == "ส่งกลับแก้" and "מספר" in b.get("prompt", ""), (port, b))
x, o = run(rules_of("1.2"), ob, "after", A2); ok("แก้แล้วส่งใหม่ ไม่มีใบเก่าติดไป", x.get("port") == "ใบงาน" and not any("ใบงานที่ต้องแก้" in n for n in o) and qc(o)[0] == "ผ่าน", x)
# ---- เฝ้า 3 Dev
d = Path(tempfile.mkdtemp(prefix="anvil-f3-")); [((d / "in" / n).parent.mkdir(parents=True, exist_ok=True), (d / "in" / n).write_bytes(t)) for n, t in o2.items()]; (d / "out").mkdir(); (d / "ports.json").write_text(json.dumps({"inputs": {"a": str(d / "in")}, "outputs": {"ข่าว": str(d / "out")}}, ensure_ascii=False), encoding="utf-8")
r = subprocess.run([sys.executable, "-X", "utf8", str(next(F3.glob("1.1_*")) / "ติดป้ายหัวข้อข่าว.py")], cwd=d, capture_output=True, text=True, encoding="utf-8"); g = next((d / "out").rglob("_หัวข้อข่าว-*.json"), None); ok("เฝ้า 3 1.1 ติดป้าย: หัวข้อ = คำถามหลักล้วน", g and json.loads(g.read_text(encoding="utf-8")).get("หัวข้อข่าว") == A2["record"]["คำถามหลัก"], r.stderr or (g and g.read_text(encoding="utf-8"))); shutil.rmtree(d, ignore_errors=True)
x, _ = run(next(next(F3.glob("2.2_*")).glob("*.rules.py")), o2, "before", label="2.2 นักค้น · central-bank"); ok("เฝ้า 3 2.2 นักค้น: รับใบงาน v3", "prompt" in x or "attach" in x, x); print("   แนบให้นักค้น", len(x.get("attach") or []), [Path(p).name for p in x.get("attach") or []])
for k in ("3.1", "4.1"):
    x, _ = run(next(next(F3.glob(k + "_*")).glob("*.rules.py")), o2, "before", label={"3.1": "3.1 นักข่าวบอกแก่นข่าว", "4.1": "4.1 แตกกิ่ง"}[k]); print(f"   เฝ้า 3 {k} (ยังไม่มีผลเจาะ จึงควรหยุดที่ผลเจาะ ไม่ใช่ใบงาน):", str(x.get("error") or list(x))[:220])
print(f"\nผ่าน {N[0]} จาก {N[1]}")
