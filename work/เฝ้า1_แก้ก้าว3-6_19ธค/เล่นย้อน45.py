"""News Value ฉบับก้าว 2 เทียบก้าว 4–5 ทุกข่าว (0 token) · นับข่าวที่เปลี่ยนทาง แยกตามเหตุ"""
import collections, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค")); import โกดัง as K; from โกดัง import *  # noqa: E402,F403
H = Path(__file__).resolve().parent
P4 = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "ซ้ำ"]


def one(a):
    code, at, rec, body, trend = a; out = {"ข่าว": code}
    for ed, root in (("เก่า", H.parent / "เฝ้า1_แก้ก้าว1-2_19ธค"), ("ใหม่", H)):
        K.H = root; j = Job("2.4", "ใหม่" if ed == "เก่า" else "ใหม่45", P4, {"news.md": body, "_data-1.json": json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}}, ensure_ascii=False)}, {"ลำดับเทรนด์": trend}, when(at))
        b = j.run("before"); r = b.get("result")
        if not r:
            if "error" in b: out[ed] = "พัก " + b["error"][:80]; j.close(); continue
            out[ed + "_p"] = b["prompt"]; r = j.answer(nv_answer(rec, pieces_of(b["prompt"]))[0])
        if "error" in r: out[ed] = "ผิด " + r["error"][:60]
        else: out[ed] = r["port"]; R = json.loads(j.folder(r)[f"_คัดข่าว-{code}.json"]); out[ed + "_why"] = R["เหตุผลบัตรคิว"]; out[ed + "_sub"] = R.get("หัวข่าวราคาพูดถึง"); out[ed + "_src"] = R["มีที่มา"].get("โปรแกรมหาเจอ", False); out[ed + "_srctext"] = R["มีที่มา"]["ยกคำ"][:120]
        j.close()
    out["same_prompt"] = out.pop("เก่า_p", None) == out.pop("ใหม่_p", None); return out


if __name__ == "__main__":
    z, V, D, card = load(); BK = sys.argv[1]; cut = sys.argv[2] if len(sys.argv) > 2 else "2026-12-17 22:20"
    f = lambda d: REAL.fromtimestamp(int(d["$date"]["$numberLong"]) / 1000, TH) if isinstance(d["$date"], dict) else REAL.fromisoformat(d["$date"].replace("Z", "+00:00"))  # noqa: E731
    L = [json.loads(l) for n in ("note_hist", "notes") for l in open(f"{BK}/da093f01_{n}.jsonl", encoding="utf8")]; tr = sorted((f(h["at"]), h["text"]) for h in L if (h.get("note") or h["_id"]) == "nt_84632fb3e1004554" and h.get("at"))
    A = [(c, t["เวลา"], json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")), z.read(card[c]), ([x for x in tr if x[0] <= when(t["เวลา"])] or tr[:1])[-1][1]) for c, t in V.items() if t["เวลา"] >= cut]
    with ProcessPoolExecutor(12) as ex: R = list(ex.map(one, A, chunksize=10))
    C = collections.Counter; OK = ("คิวก", "คิวข"); print("ข่าว", len(R), "เก่า", C(r["เก่า"] for r in R), "ใหม่", C(r["ใหม่"] for r in R), "คำสั่งเหมือนเดิม", sum(r["same_prompt"] for r in R))
    for nm, X in (("เคยผ่าน → ตก", [r for r in R if r["เก่า"] in OK and r["ใหม่"] not in OK]), ("เคยตก → ผ่าน", [r for r in R if r["เก่า"] not in OK and r["ใหม่"] in OK])):
        print("==", nm, len(X))
        for r in sorted(X, key=lambda r: r.get("ใหม่_why", "")): print("  ", V[r["ข่าว"]]["หัวข่าว"][:88], "|", (r.get("ใหม่_why") or r["ใหม่"])[:130] if nm.endswith("ตก") else f"{r['ใหม่']} · ที่มา {r['ใหม่_srctext']}" if r.get("ใหม่_src") else r["ใหม่_why"][:60])
