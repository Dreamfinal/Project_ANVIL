"""สุ่มกิ่งที่เจาะจริงใน v2 200 กิ่ง (ทั้งที่เคยส่งเขียนและที่เคยตัด ไม่ซ้ำ 60 กิ่งเดิม) ให้กรรมการ AI สองตัวคนละรุ่นกับผู้สอบจัดแบบปิดตา → เฉลย.json"""
from ห้องวง import *; import hashlib, importlib.util, random, time; from collections import Counter; from concurrent.futures import ThreadPoolExecutor
_s = importlib.util.spec_from_file_location("ลูน่า", W / "เฝ้า1_แก้ก้าว3-6_19ธค/ลูน่า.py"); LU = importlib.util.module_from_spec(_s); _s.loader.exec_module(LU); LU.OUT = H / "ผลลูน่า"; JD = H / "ผลกรรมการ"; JUDGES = ("gpt-6.1-terra", "gpt-6.1-sol")
_z = zipfile.ZipFile(H / "ข้อมูลสอบ/ต้นไม้159.zip"); TREES = json.loads(_z.read("trees.json")); DUG = {(d["id"], d["b"]): d for d in json.loads(_z.read("dug.json"))}; OLD60 = {(d["id"], d["b"]) for d in json.loads(_z.read("judge60.json"))}
S = {"type": "string"}; O = lambda p: {"type": "object", "additionalProperties": False, "required": list(p), "properties": p}; E = lambda *a: {"type": "string", "enum": list(a)}  # noqa: E731
one = lambda s: " ".join(str(s or "").split())  # noqa: E731


def facts_of(c, b, only=True):
    t = TREES[c]; return [f for f in t["ข้อเท็จจริง"] + [f for x in t.get("ตัดแล้ว") or [] for f in x["ข้อเท็จจริง"]] if f["กิ่ง"] == b and f.get("ตรวจคำยก") == "ตรง" and not f.get("คัดลอกจาก") and (f.get("รอบ", 1) > 0 or not only)]


def mother(c, b):
    t = TREES[c]; x = next((x for x in t["เลือก"]["กิ่ง"] if x["รหัส"] == b), None) or next((x for x in t.get("ตัดแล้ว") or [] if x["กิ่ง"] == b), {}); return x.get("แม่") or ""


def ask_model(model, key, prompt, schema, effort="medium"):
    tag = hashlib.sha256((model + prompt + json.dumps(schema, ensure_ascii=False)).encode()).hexdigest()[:10]; d = JD / f"{key}-{model[-5:]}-{tag}"; m = d / "meta.json"
    if m.exists(): return {**json.loads(m.read_text(encoding="utf-8")), "เก่า": True}
    d.mkdir(parents=True, exist_ok=True); (d / "s.json").write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8"); (d / "prompt.txt").write_text(prompt, encoding="utf-8")
    off = [a for f in LU.NO_TOOLS if LU.FEAT is None or f in LU.FEAT for a in ("--disable", f)]
    r = subprocess.run([LU.EXE, "exec", *LU.codex_extras_args([], LU.FEAT, LU.SERV), *off, "--skip-git-repo-check", "--ephemeral", "--color", "never", "-s", "read-only", "-C", str(d), "--output-schema", str(d / "s.json"), "-o", str(d / "a.json"), "-m", model, "-c", f'model_reasoning_effort="{effort}"', "-"], input=prompt.encode(), capture_output=True, timeout=580)
    log = (r.stdout + r.stderr).decode("utf-8", "replace"); (d / "log.txt").write_text(log, encoding="utf-8"); out = {"token": LU.codex_tokens(log) or 0}
    try: out["ตอบ"] = json.loads((d / "a.json").read_text(encoding="utf-8-sig")); m.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError): out["พัง"] = log[-400:]
    return out


def card_of(c):
    f = piece(c); k = J(f, "_แก่นข่าว-"); n = next(v for x, v in f.items() if x.startswith("ข้อมูลดิบ/ข่าวต้นทาง-")).decode("utf-8"); return one(re.search(r"^# (.+)$", n, re.M)[1]), one(k.get("แก่น")), one(J(f, "ข้อมูลดิบ/_ผู้อ่าน-").get("ผู้อ่านเป้าหมาย"))


WAY = """คุณเป็นบรรณาธิการข่าวเศรษฐกิจของเว็บที่คนทั่วโลกอ่าน ทีมขุดข้อมูลต่อจากข่าวหลักมาเป็นกิ่งๆ ช่วยตัดสินทีละกิ่งจาก **ข้อมูลที่ได้มาจริง** ว่าควรทำอย่างไร ตอบภาษาไทย ห้ามใช้เครื่องมือ
- ข่าวใหม่ : ลงเป็นข่าวแยกหนึ่งหน้าได้เอง คนที่ไม่เคยอ่านข่าวหลักหรือกิ่งแม่ก็มีเหตุให้เปิดอ่าน และอ่านแค่แก่นข่าวหลักหนึ่งประโยคกับข้อมูลของกิ่งนี้แล้วรู้เรื่อง
- เติม : ไม่ควรเป็นข่าวแยก แต่ใส่ในข่าวหลักหรือกิ่งแม่แล้วผู้อ่านเข้าใจดีขึ้นจริง (เกิดอะไร ทำไม เทียบกับอะไร ใครได้ใครเสีย ต่อไปอย่างไร)
- ตัด : ทั้งสองอย่างไม่ได้ เช่น วิธีเปิดเอกสาร นิยามย่อย ซ้ำข่าวหลัก หรือข้อมูลที่รู้แล้วไม่เปลี่ยนความเข้าใจ
ไม่มีสัดส่วนที่ต้องได้ ตัดสินแต่ละกิ่งอย่างอิสระ · ข้อมูลข้อเดียวก็เป็นข่าวได้ หลายข้อก็ไม่เป็นข่าวได้
"""
KEY = O({"กิ่ง": {"type": "array", "items": O({"รหัส": S, "ทาง": E("ข่าวใหม่", "เติม", "ตัด"), "คนอ่านเป็นกลุ่มเดียวกับข่าวหลักไหม": E("ใช่", "คนอีกกลุ่ม"), "เหตุผล": S})}})


def block(c, b, q):
    h, core, who = card_of(c); m = mother(c, b); mq = DUG.get((c, m.split("-")[0]), {}).get("q", ""); return f"\n===== กิ่ง {q} =====\nข่าวหลัก: {h}\nแก่นข่าวหลัก: {core}\nผู้อ่านของข่าวหลัก: {who}\n" + (f"กิ่งแม่: {mq}\n" if mq else "") + f"คำถามของกิ่งนี้: {one(DUG[c, b]['q'])}\nข้อมูลที่ได้จริง:\n" + "\n".join(f"- {one(f['ข้อความ'])}" for f in facts_of(c, b)) + "\n"


def label(items, n=10):
    jobs = [(m, items[i:i + n]) for m in JUDGES for i in range(0, len(items), n)]
    def go(x):
        m, part = x; r = ask_model(m, "เฉลย", WAY + "".join(block(c, b, f"K{i}") for i, (c, b) in enumerate(part, 1)) + f"\nตอบครบ {len(part)} กิ่ง", KEY); got = {a["รหัส"].strip(): a for a in (r.get("ตอบ") or {}).get("กิ่ง", [])}
        return m, {(c, b): got.get(f"K{i}") for i, (c, b) in enumerate(part, 1)}, r.get("token", 0), r.get("พัง"), r.get("เก่า")
    with ThreadPoolExecutor(12) as ex: R = list(ex.map(go, jobs))
    G = {m: {} for m in JUDGES}
    for m, g, *_ in R: G[m].update(g)
    return G, sum(r[2] for r in R if not r[4]), [r[3] for r in R if r[3]]


if __name__ == "__main__":
    t = time.time(); pool = sorted(k for k, d in DUG.items() if d["fine"] and k not in OLD60 and f"{k[0]}/แรก" in USE and f"{k[0]}/ท้าย" in USE and facts_of(*k)); R = random.Random(19); R.shuffle(pool); take, per = [], Counter()
    for k in pool:
        if per[k[0]] < 3 and len(take) < int(sys.argv[1]): take.append(k); per[k[0]] += 1
    G, tok, bad = label(take); A, B = (G[m] for m in JUDGES); w = lambda g, k: (g.get(k) or {}).get("ทาง")  # noqa: E731
    print("กิ่ง", len(take), "จาก", len(per), "ต้น · ชั้น", Counter(min(4, DUG[k]["depth"]) for k in take), "· เคยส่ง", sum(DUG[k]["sent"] for k in take), "· token", tok, "· พัง", bad[:2], "· วินาที", round(time.time() - t))
    print("ตรงกันสามทาง", sum(w(A, k) == w(B, k) for k in take), "· ข่าวหรือไม่ตรงกัน", sum((w(A, k) == "ข่าวใหม่") == (w(B, k) == "ข่าวใหม่") for k in take)); print(Counter((w(A, k), w(B, k)) for k in take))
    (H / "ข้อมูลสอบ/เฉลย.json").write_text(json.dumps([{"id": c, "b": b, "terra": A.get((c, b)), "sol": B.get((c, b)), "ชั้น": DUG[c, b]["depth"], "เคยส่ง": DUG[c, b]["sent"]} for c, b in take], ensure_ascii=False, indent=0), encoding="utf-8")
