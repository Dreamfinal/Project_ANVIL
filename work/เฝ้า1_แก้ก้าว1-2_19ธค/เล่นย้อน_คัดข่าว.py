"""2.4 และ 2.3 เก่าเทียบใหม่ทุกข่าว (0 token) · ใช้หลายตัวประมวลผลพร้อมกัน"""
import collections, json, sys
from concurrent.futures import ProcessPoolExecutor
from โกดัง import *
P4, P3 = ["คิวก", "คิวข", "คิวรอ", "ทิ้ง", "พักงาน"], ["ติดป้ายแล้ว", "พักงาน"]; NOTE_T, NOTE_R = "ลำดับเทรนด์", "ผลคัดข่าว v2"


def one(a):
    code, at, rec, tag, body, trend = a; now = when(at); out = {"ข่าว": code}
    vals = json.dumps({"values": {"url": rec["ลิงก์ข่าว"], "title": rec["title"]}}, ensure_ascii=False)
    tagfile = {f"_ป้ายข่าว-{code}.json": json.dumps(tag, ensure_ascii=False)}
    for ed in ("เดิม", "ใหม่"):
        j = Job("2.4", ed, P4, {"news.md": body, "_data-1.json": vals, **(tagfile if ed == "เดิม" else {})}, {NOTE_T: trend, NOTE_R: "# x\n"}, now)
        b = j.run("before")
        if "result" in b: r = b["result"]; out[ed + "_ai"] = False
        elif "error" in b: out[ed] = "พัก: " + b["error"]; j.close(); continue
        else:
            out[ed + "_ai"] = True; out[ed + "_prompt"] = b["prompt"]; ans, miss = nv_answer(rec, pieces_of(b["prompt"])); out[ed + "_miss"] = miss; r = j.answer(ans)
        if "error" in r: out[ed] = "ผิด: " + r["error"]; j.close(); continue
        F = j.folder(r); out[ed] = r["port"]; out[ed + "_rec"] = json.loads(F[f"_คัดข่าว-{code}.json"]); out[ed + "_คิว"] = r["values"].get("คิว"); j.close()
        if ed == "ใหม่" and r["port"] in ("คิวก", "คิวข", "คิวรอ"):
            k = Job("2.3", "ใหม่", P3, F, {}, now); b = k.run("before")
            if "error" in b: out["2.3"] = b["error"]; k.close(); continue
            s = k.answer(tag_answer(tag)); out["2.3"] = s.get("error", "ok")
            if "error" not in s:
                G = k.folder(s); nt = json.loads(G[f"_ป้ายข่าว-{code}.json"]); out["ป้ายตรงเดิม"] = all(nt[x] == tag[x] for x in ("ป้าย", "เรื่องโดยย่อ", "เหตุการณ์ในข่าว", "ข่าว", "title")); out["มีคิว"] = bool(s["values"].get("คิว"))
                out["ใบ"] = f"- เรื่องโดยย่อ: {tag['เรื่องโดยย่อ']}" in G[f"ใบคะแนนข่าว-{code}.md"] and "รอโต๊ะติดป้าย" not in G[f"ใบคะแนนข่าว-{code}.md"]
            k.close()
    out["prompt_same"] = out.get("เดิม_prompt") == out.get("ใหม่_prompt"); out.pop("เดิม_prompt", 0); out.pop("ใหม่_prompt", 0)
    return out


def trends():
    L = [json.loads(l) for l in open(sys.argv[1] + "/da093f01_note_hist.jsonl", encoding="utf8")] + [json.loads(l) for l in open(sys.argv[1] + "/da093f01_notes.jsonl", encoding="utf8")]
    f = lambda d: REAL.fromtimestamp(int(d["$date"]["$numberLong"]) / 1000, TH) if isinstance(d["$date"], dict) else REAL.fromisoformat(d["$date"].replace("Z", "+00:00"))
    return sorted((f(h["at"]), h["text"]) for h in L if (h.get("note") or h["_id"]) == "nt_84632fb3e1004554" and h.get("at"))


if __name__ == "__main__":
    z, V, D, card = load(); tr = trends(); A = []
    for c, t in V.items():
        n = [x for x in tr if x[0] <= when(t["เวลา"])]; A.append((c, t["เวลา"], json.loads(z.read(f"2.4ตัดสิน/{c}-_คัดข.json")), json.loads(z.read(f"2.3ป้าย/{c}-_ป้าย.json") if f"2.3ป้าย/{c}-_ป้าย.json" in z.namelist() else z.read(next(x for x in z.namelist() if x.startswith(f"2.3ป้าย/{c}")))), z.read(card[c]), (n or tr)[-1 if n else 0][1]))
    with ProcessPoolExecutor(10) as ex: R = list(ex.map(one, A, chunksize=20))
    json.dump(R, open(H / "ผลเล่นย้อน_คัดข่าว.json", "w", encoding="utf8"), ensure_ascii=False); C = collections.Counter
    print("ข่าว", len(R), "| เก่าเล่นย้อนได้ผลเท่าของจริง", sum(r.get("เดิม") == V[r["ข่าว"]]["ทางออก"] for r in R), "| ท่อนหาไม่เจอ เก่า/ใหม่", sum(bool(r.get("เดิม_miss")) for r in R), sum(bool(r.get("ใหม่_miss")) for r in R))
    print("เก่า", C(str(r.get("เดิม"))[:40] for r in R)); print("ใหม่", C(str(r.get("ใหม่"))[:40] for r in R)); print("เปลี่ยนทาง", C((str(r.get("เดิม"))[:30], str(r.get("ใหม่"))[:30]) for r in R if r.get("เดิม") != r.get("ใหม่")))
    print("คำสั่งถึง AI ต่าง", sum(not r["prompt_same"] for r in R), C(V[r["ข่าว"]]["เว็บ"] for r in R if not r["prompt_same"]))
    print("2.3", C(str(r.get("2.3"))[:60] for r in R if "2.3" in r), "ป้ายตรงเดิม", sum(r.get("ป้ายตรงเดิม", 0) for r in R), "มีคิว", sum(r.get("มีคิว", 0) for r in R), "ใบเติมเรื่องย่อ", sum(r.get("ใบ", 0) for r in R))
    keys = C()
    for r in R:
        a, b = r.get("เดิม_rec"), r.get("ใหม่_rec")
        if a and b:
            for k in set(a) | set(b):
                if a.get(k) != b.get(k): keys[k] += 1
    print("ช่องในใบคัดข่าวที่ต่าง", keys)
