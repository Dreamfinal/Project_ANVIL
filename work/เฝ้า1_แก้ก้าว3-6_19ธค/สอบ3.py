"""สอบโต๊ะเทียบซ้ำ · เฉลยล็อก 19 ธ.ค. 2569 ก่อนเห็นคำตอบ"""
import json, sys; from concurrent.futures import ThreadPoolExecutor
import ชุดสอบ3 as S; from ชุดสอบ3 import *; from ลูน่า import ask, build
# รอบ 1 (19 ธ.ค.): เฉลยเดิมผิด 2 ข้อ d99a dfa2 (ข่าวเก่าเล่าเรื่องนั้นไว้แล้ว ตรวจจากใบป้าย) ย้ายมาเป็นซ้ำ · b7ed ก้ำกึ่งจริง ตัดออก
SETS = {"ชุด1": ("92a5 7651 5f1a 5957 391c dc9c ebb4 15d1 d3d7 23e6 cb40 0cfc 353e 7bb2 ea70 8aa8 829e 11a9 2b28 79ac c42a 68e8 dfa2".split(), "9374 49c7 6363 0089 a9e8 21b3 0ff9 9b60 53e1 4ed8 660b 114b f6da d99a".split()),
        "ชุด2": ("baa0 7696 6171 84a8 ae33 cfa0 5540 5fa5 9948 fce0 b01a a560".split(), "1bf4 f6ea 5da1 17d0 4b15 fd92 b18c 0831 dd89 1265 45f1".split())}
DUP, PASS = SETS[sys.argv[3] if len(sys.argv) > 3 else "ชุด1"]
if __name__ == "__main__":
    ED = sys.argv[1] if len(sys.argv) > 1 else "ใหม่3"; B = H / ED / "2.5"; md, schema = (B / "AGENTS.md").read_text(encoding="utf-8"), json.loads((B / "เทียบซ้ำ.schema.json").read_text(encoding="utf-8")); again = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    jobs = []
    for p in DUP + PASS: c = full(p); j = job(c, ED); jobs.append((p, c, j, j.run("before")))  # กติการันทีละตัว (เวลาปลอมใช้ร่วมกันทั้งโปรเซส)
    def go(x):
        p, c, j, b = x
        return (p, {"จบเอง": True}) if "result" in b else (p, {"พัง": b["error"]}) if "error" in b else (p, ask(f"3-{p}", build("2.5 เทียบเรื่องซ้ำ", ["ไม่ซ้ำ", "ซ้ำ"], md, b["prompt"]), schema, again))
    with ThreadPoolExecutor(12) as ex: A = dict(ex.map(go, jobs))
    tok = 0; good = {"ซ้ำ": 0, "ผ่าน": 0}; rows = []
    for p, c, j, b in jobs:
        a = A[p]; tok += 0 if a.get("เก่า") else a.get("tokens", 0); want = "ซ้ำ" if p in DUP else "ไม่ซ้ำ"
        r = b.get("result") or (j.answer(a["ตอบ"]) if "ตอบ" in a else {"port": "พัง " + a.get("พัง", "")[:80]}); got = r.get("port") or "ผิด " + r.get("error", "")[:90]; ok = got == want; good["ซ้ำ" if want == "ซ้ำ" else "ผ่าน"] += ok
        f = (a.get("ตอบ") or {}).get("record", {}); rows.append((p, want, got, f)); print("✓" if ok else "✗", p, want, "→", got, "|", V[c]["หัวข่าว"][:70], "|", " · ".join(str(x) for x in f.values()) if f else "โปรแกรมจบเอง", "|", a.get("tokens"))
    print("จับซ้ำ", good["ซ้ำ"], "/", len(DUP), "· ปล่อยข่าวใหม่", good["ผ่าน"], "/", len(PASS), "· token ใหม่", tok, "· เฉลี่ย", sum(a.get("tokens", 0) for a in A.values()) // max(1, sum("tokens" in a for a in A.values())))
