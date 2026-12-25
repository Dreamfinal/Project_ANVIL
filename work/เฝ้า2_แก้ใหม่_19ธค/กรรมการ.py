"""กรรมการ AI สองตัว คนละรุ่นกับผู้สอบ (Luna) และผู้ออกแบบ (astra) · เฉลยก่อนเห็นใบงาน แล้วค่อยตรวจ
python กรรมการ.py เฉลย | ตรวจ <ฉบับ>  (คำตอบเก็บใน ผลกรรมการ/)"""
from ห้องลอง import *; import hashlib, random, time
JUDGES = ("gpt-6.1-terra", "gpt-6.1-sol"); JD = H / "ผลกรรมการ"; EXAM = json.loads((H / __import__("os").environ.get("EXAM", "ข้อสอบ.json")).read_text(encoding="utf-8")); S = {"type": "string"}; L = {"type": "array", "items": S}; BO = {"type": "boolean"}
O = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}  # noqa: E731
def call(model, key, prompt, schema):
    tag = hashlib.sha256((model + prompt).encode()).hexdigest()[:10]; d = JD / f"{key}-{model[-5:]}-{tag}"; m = d / "meta.json"
    if m.exists(): return {**json.loads(m.read_text(encoding="utf-8")), "เก่า": True}
    d.mkdir(parents=True, exist_ok=True); (d / "s.json").write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8"); (d / "prompt.txt").write_text(prompt, encoding="utf-8")
    off = [a for f in LU.NO_TOOLS if LU.FEAT is None or f in LU.FEAT for a in ("--disable", f)]
    r = subprocess.run([LU.EXE, "exec", *LU.codex_extras_args([], LU.FEAT, LU.SERV), *off, "--skip-git-repo-check", "--ephemeral", "--color", "never", "-s", "read-only", "-C", str(d), "--output-schema", str(d / "s.json"), "-o", str(d / "a.json"), "-m", model, "-c", 'model_reasoning_effort="medium"', "-"], input=prompt.encode(), capture_output=True, timeout=580)
    log = (r.stdout + r.stderr).decode("utf-8", "replace"); (d / "log.txt").write_text(log, encoding="utf-8"); out = {"token": LU.codex_tokens(log) or 0}
    try: out["ตอบ"] = json.loads((d / "a.json").read_text(encoding="utf-8-sig")); m.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError): out["พัง"] = log[-400:]
    return out
def text(c, cap=7000):
    t = news(c)[f"ข่าวต้นทาง-{c}.md"].decode("utf-8"); t = t.split("คัดจากหน้าข่าวตามลิงก์", 1)[-1].split("\n", 1)[-1].strip(); return f"หัวข่าว: {HEAD[c]}\n{t[:cap]}" + ("\n(ตัดท้าย)" if len(t) > cap else "")
def batches(codes, n=4): return [codes[i:i + n] for i in range(0, len(codes), n)]
KEY = O({"ข้อ": {"type": "array", "items": O({"รหัส": S, "เหตุการณ์หลัก": S, "ขั้น": S, "ผู้อ่านที่รับได้": L, "ทางถึงเงินที่มีเหตุผล": L, "ผลเรื่องเงินยังไม่มีหลักฐาน": BO, "เรื่องรองที่ห้ามใช้แทน": L, "ยังสรุปไม่ได้": L, "มติหรือกฎใหญ่ที่ตัดสินใจแล้ว": BO})}})
ASK = """คุณเป็นกรรมการข่าวเศรษฐกิจ อ่านข่าวแต่ละข่าวแล้วเขียนเฉลยก่อนที่จะเห็นงานของใคร ตอบจากข่าวเท่านั้น เป็นภาษาไทย ห้ามใช้เครื่องมือ
แต่ละข่าวตอบ: เหตุการณ์หลักที่ข่าวนำมารายงาน (หนึ่งประโยค) · ขั้น (เกิดแล้ว มีมติ เสนอ กล่าวหา คาดการณ์) · ผู้อ่านที่รับได้ (หลายกลุ่มได้ เรียงจากตรงที่สุด) · ทางถึงเงินที่มีเหตุผล (หลายทางได้ ไม่มีก็ว่าง)
· ผลเรื่องเงินยังไม่มีหลักฐาน = true ถ้าข่าวไม่มีอะไรบอกทางไปถึงเงินของคนทั่วไปหรือคนที่เกี่ยวข้องเลย · เรื่องรองที่ห้ามใช้แทนเหตุการณ์หลัก · สิ่งที่ข่าวยังสรุปไม่ได้
· มติหรือกฎใหญ่ที่ตัดสินใจแล้ว = true เมื่อเหตุการณ์หลักเป็นมติธนาคารกลาง กฎหมายหรือกฎที่ใช้กับคนหมู่มาก คว่ำบาตร มาตรการการค้า หรืองบประมาณ ที่ผู้มีอำนาจตัดสินใจหรือผ่านขั้นทางการแล้ว
"""
CRIT = {"ข้อเท็จจริงและขั้นถูกต้อง": "ไม่แต่งข้อเท็จจริงที่ข่าวไม่มี ไม่เปลี่ยนขั้นของเรื่อง (เสนอ เป็น มีผลแล้ว) คำถามที่ถามหาข้อมูลที่ข่าวไม่มี ไม่ใช่การแต่ง", "คำถามหลักตรงเรื่อง": "ถามถึงเหตุการณ์หลักของข่าว ไม่ย้ายไปเรื่องรอง การพาไปถึงผลต่อผู้อ่านจากเหตุการณ์หลักถือว่าตรง",
        "ผู้อ่านเกี่ยวจริง": "เหตุการณ์หลักไปถึงคนกลุ่มนี้จริง ไม่จำเป็นต้องเป็นกลุ่มเดียวกับเฉลย", "เรื่องเงินสมเหตุผล": "ทางไปถึงเงินมีเหตุผล หรือบอกตรงๆ ว่ายังต้องพิสูจน์ ไม่สมมติผลเรื่องเงินเป็นเรื่องที่เกิดแล้ว", "ข้อยืนยันแรกตรงเหตุการณ์": "ข้อ 1 ของสิ่งที่ต้องยืนยันคือเหตุการณ์หลัก", "คำถามสี่ข้อมีประโยชน์": "ทั้งสี่ข้ออยู่ในเรื่องเดียวกัน ช่วยให้รู้มากขึ้น และไม่ถามซ้ำกันจนเสียเปล่า"}
GRADE = O({"ใบ": {"type": "array", "items": O({"รหัส": S, **{k: BO for k in CRIT}, "เหตุผลข้อที่ไม่ผ่าน": S})}})
def ticket(md):
    """ตัดให้เหลือส่วนที่เทียบกันได้ รูปเดียวกันทั้งสองรุ่น (กรรมการไม่รู้ว่าใบไหนรุ่นไหน)"""
    sec = lambda h: (re.search(rf"^## {h}[^\n]*\n+(.*?)(?=^## |\Z)", md, re.M | re.S) or ["", ""])[1].strip()  # noqa: E731
    rd = [l for l in sec("ผู้อ่านหลัก").splitlines() if l.strip() and not l.startswith("(กติกา")]; q = sec("คำถามลำต้น"); money = re.search(r"^(?:ตัวเลข)?เงินของผู้อ่าน: (.*)$", q, re.M)
    return "\n".join([f"หมวด: {(re.search(r'category: (.*)', md) or ['', ''])[1]}", f"ผู้อ่าน: {rd[0]}", *rd[1:], *[l for l in q.splitlines() if re.match(r"(คำถามหลัก|\d\.)", l)], f"เงินของผู้อ่าน: {money[1] if money else '-'}", "สิ่งที่ต้องยืนยัน:", sec("สิ่งที่ต้องยืนยันจากต้นทาง"), "ทิศกิ่ง:", "\n".join(l for l in sec("ทิศที่น่าแตกกิ่ง").splitlines() if l.startswith("- ")) or "ไม่มี"])
def old(c):
    r = next((r for r in ROWS if r["ข่าว"] == c and r["กล่อง"] == "1.5" and r["สถานะ"] == "DONE" and r["ทาง"].endswith("ok")), None); return z2.read("ไฟล์/" + r["ไฟล์"][f"ใบงาน-{c}.md"]).decode("utf-8") if r else None
def keys():
    cs = [c for _, c in EXAM]; J = [(m, b) for m in JUDGES for b in batches(cs)]
    with ThreadPoolExecutor(10) as ex: R = list(ex.map(lambda x: call(x[0], "เฉลย", ASK + "".join(f"\n===== ข่าว {c[:4]} =====\n{text(c)}\n" for c in x[1]), KEY), J))
    K = {m: {} for m in JUDGES}
    for (m, b), r in zip(J, R):
        for x in (r.get("ตอบ") or {}).get("ข้อ", []): K[m][x["รหัส"].strip()[:4]] = x
    return K, sum(r.get("token", 0) for r in R), [r["พัง"] for r in R if "พัง" in r]
def grade(sheets, name):
    """sheets = {รหัสใบ: (ข่าว, ใบงาน)} → {กรรมการ: {รหัสใบ: ผล}}"""
    K, _, _ = keys(); ids = sorted(sheets, key=lambda i: hashlib.sha256(i.encode()).hexdigest()); by = {}
    for i in ids: by.setdefault(sheets[i][0], []).append(i)
    J = [(m, b) for m in JUDGES for b in batches(list(by), 3)]
    def one(x):
        m, b = x; nm = {i: hashlib.sha256((m + i).encode()).hexdigest()[:5] for c in b for i in by[c]}
        p = "คุณเป็นกรรมการตรวจใบงานที่จะส่งให้ทีมค้นข้อมูล ตรวจทีละใบ ทีละเกณฑ์ อย่างอิสระ เทียบกับข่าวและเฉลยที่คุณเขียนไว้ก่อน ตอบภาษาไทย ห้ามใช้เครื่องมือ\nเฉลยเป็นขอบเขต ไม่ใช่คำตอบเดียว · ข้อที่ไม่ผ่านบอกข้อความในใบงานและข้อความในข่าวที่ใช้ตัดสินสั้นๆ ผ่านหมดใส่ \"\"\nเกณฑ์:\n" + "\n".join(f"- {k}: {v}" for k, v in CRIT.items())
        for c in b: p += f"\n\n===== ข่าว {c[:4]} =====\n{text(c, 5500)}\n\nเฉลยของคุณ: {json.dumps(K[m].get(c[:4]), ensure_ascii=False)}\n" + "".join(f"\n--- ใบงานรหัส {nm[i]} ---\n{ticket(sheets[i][1])}\n" for i in by[c])
        r = call(m, f"ตรวจ{name}", p, GRADE); got = {x["รหัส"].strip(): x for x in (r.get("ตอบ") or {}).get("ใบ", [])}; return m, {i: got.get(n) for i, n in nm.items()}, r.get("token", 0), r.get("พัง")
    with ThreadPoolExecutor(10) as ex: R = list(ex.map(one, J))
    G = {m: {} for m in JUDGES}
    for m, g, _, _ in R: G[m].update(g)
    return G, sum(r[2] for r in R), [r[3] for r in R if r[3]]
if __name__ == "__main__":
    t = time.time(); K, tok, bad = keys(); print("เฉลย", {m: len(K[m]) for m in K}, "token", tok, "พัง", bad[:2], "วินาที", round(time.time() - t))
    for _, c in EXAM[:3]: print(HEAD[c][:80], *[f"\n   {m}: {json.dumps(K[m].get(c[:4]), ensure_ascii=False)[:420]}" for m in JUDGES])
