"""สอบ News Value แบบฟอร์มสั้น · เฉลยล็อก 19 ธ.ค. 2569 จากหัวข่าวกับประโยคแรก ตามนโยบายคุณTop ก่อนเห็นคำตอบ"""
import collections, json, re, sys, unicodedata; from concurrent.futures import ThreadPoolExecutor; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); import โกดัง as K; from โกดัง import *; from สุ่ม6 import S as RAND; from ลูน่า import ask, build  # noqa
H = K.H = Path(__file__).resolve().parent; z, V, D, card = load(); OK = ("คิวก", "คิวข"); PORTS = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน", "ซ้ำ"]
KEEP = "53e10 1918b 3bd95 2b283 d63a5 b8aac 68f90 660bb 79aca b4c1f 95f27 9a93e 11a9e".split(); GRAY = "56fa3 15bf7 da84f 41f26 444b0 f2189 b2e86 fb8a5 7ae0e e7957 c42a7 6739c 2da1f cfd4b".split()
norm = lambda s: "".join(ch for ch in unicodedata.normalize("NFKC", s).casefold() if unicodedata.category(ch)[0] in "LN")  # noqa: E731
G = collections.defaultdict(list)
for c, t in V.items():
    if t["เว็บ"] != "ryt9.com" and not re.search(r"Blizzard|Woolworths|car ban", t["หัวข่าว"]): G[norm(t["หัวข่าว"])].append(c)
G = [v for v in G.values() if len(v) > 1]; TW = [v for v in G if any(V[c]["ทางออก"] in OK for c in v)] + [v for v in G if not any(V[c]["ทางออก"] in OK for c in v)][:8]
ED = sys.argv[1] if len(sys.argv) > 1 else "ใหม่6"; B = H / ED / "2.4"; md, schema = (B / "AGENTS.md").read_text(encoding="utf-8"), json.loads((B / "ด่านประตู.schema.json").read_text(encoding="utf-8"))


def job(c, attempt=1):
    rec = json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")); j = Job("2.4", ED, PORTS, {"news.md": z.read(card[c]), "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}}, ensure_ascii=False)}, {"ลำดับเทรนด์": "# x\n"}, when(V[c]["เวลา"]))
    f = j.dir / "_form_job.json"; d = json.loads(f.read_text(encoding="utf8")); d["attempt"] = attempt; f.write_text(json.dumps(d), encoding="utf8"); return j


def run_all(codes, tag="6"):
    res, tok, again = {}, 0, []
    def asks(L):  # L = [(code, prompt, attempt)]
        with ThreadPoolExecutor(12) as ex: return dict(zip([x[0] for x in L], ex.map(lambda x: ask(f"{tag}-{x[0][:5]}", x[1], schema), L)))
    J = {c: job(c) for c in codes}; Bf = {c: j.run("before") for c, j in J.items()}; mk = lambda c, extra="": build("2.3 News Value · บก.ตัดสิน", PORTS, md, Bf[c]["prompt"] + extra)  # noqa: E731
    A = asks([(c, mk(c), 1) for c in codes if "prompt" in Bf[c]])
    for c in codes:
        if c not in A: res[c] = {"port": Bf[c]["result"]["port"], "note": "โปรแกรม " + Bf[c]["result"].get("note", "")[:80], "a": {}}; continue
        a = A[c]; tok += 0 if a.get("เก่า") else a.get("tokens", 0); r = J[c].answer(a["ตอบ"]) if "ตอบ" in a else {"error": a["พัง"]}
        if r.get("retry"): again.append((c, r["error"]))
        else: res[c] = {"port": r.get("port", "พัง"), "note": r.get("note", r.get("error", ""))[:150], "a": a.get("ตอบ", {}).get("record", {})}
    A2 = asks([(c, mk(c, f"\n\nรอบก่อนหน้าไม่ผ่านเพราะ: {e}"), 2) for c, e in again])
    for c, e in again:
        a = A2[c]; tok += 0 if a.get("เก่า") else a.get("tokens", 0); j = job(c, 2); j.run("before"); r = j.answer(a["ตอบ"]) if "ตอบ" in a else {"error": a["พัง"]}; res[c] = {"port": r.get("port", "พัง"), "note": "[ถามซ้ำ] " + r.get("note", r.get("error", ""))[:150], "a": a.get("ตอบ", {}).get("record", {})}
    return res, tok, len(again)


if __name__ == "__main__":
    codes = list(dict.fromkeys([*RAND, *(c for v in TW for c in v)])); R, tok, ag = run_all(codes); P = lambda c: R[c]["port"] in OK  # noqa: E731
    keep = [c for c in RAND if c[:5] in KEEP]; drop = [c for c in RAND if c[:5] not in KEEP and c[:5] not in GRAY]
    print("ควรเก็บ: ใหม่", sum(map(P, keep)), "เดิม", sum(V[c]["ทางออก"] in OK for c in keep), "/", len(keep), "| ควรทิ้ง ทิ้งถูก: ใหม่", sum(not P(c) for c in drop), "เดิม", sum(V[c]["ทางออก"] not in OK for c in drop), "/", len(drop))
    sp = lambda v, f: 0 < sum(f(c) for c in v) < len(v)  # noqa: E731
    print("คู่แฝด", len(TW), "ขัดกัน: ใหม่", sum(sp(v, P) for v in TW), "เดิม", sum(sp(v, lambda c: V[c]["ทางออก"] in OK) for v in TW), "| ถามซ้ำ", ag, "| token ใหม่", tok)
    show = lambda c: print("  ", c[:5], R[c]["port"], "(เดิม", V[c]["ทางออก"] + ")", V[c]["หัวข่าว"][:75], "|", " · ".join(str(R[c]["a"].get(k, ""))[:26] for k in ("ชนิดเหตุหลัก", "ขั้น", "ผู้ได้รับผล")), "|", R[c]["note"][:110])  # noqa: E731
    print("== ควรเก็บแต่ตก"); [show(c) for c in keep if not P(c)]; print("== ควรทิ้งแต่ผ่าน"); [show(c) for c in drop if P(c)]; print("== ก้ำกึ่ง"); [show(c) for c in RAND if c[:5] in GRAY]; print("== คู่แฝดที่ขัดกัน"); [show(c) for v in TW if sp(v, P) for c in v]
    print("== คู่แฝดเปลี่ยนจากเดิม"); [show(v[0]) for v in TW if not sp(v, P) and P(v[0]) != all(V[c]["ทางออก"] in OK for c in v)]
