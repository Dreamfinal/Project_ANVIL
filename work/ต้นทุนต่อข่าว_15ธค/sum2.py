import json, sys, statistics as st
from collections import defaultdict
from pymongo import MongoClient
c = MongoClient("mongodb://localhost:27027", directConnection=True)
cen = c["anvil"]
name2db = {f["name"]: c[f["db"]] for f in cen.factory_dbs.find({"deleted_at": {"$exists": False}})}
db2name = {v.name: k for k, v in name2db.items()}
data = json.load(open(sys.argv[1], encoding="utf-8"))
labels = {}
def label(dbn, box):
    if dbn not in labels:
        m = {}
        for v in c[dbn].flow_versions.find({}, {"flow.nodes": 1}).sort("created_at", 1):
            for n in (v.get("flow") or {}).get("nodes") or []:
                m[n.get("id")] = n.get("label") or n.get("id")
        labels[dbn] = m
    return labels[dbn].get(box, box)
news = defaultdict(lambda: {"jobs": set(), "folders": [], "at": None})
for r in data:
    if not any(x[0].startswith("เฝ้า 1") for x in r["roots"]): continue  # full chains only
    key = tuple(sorted(x[1] for x in r["roots"]))
    n = news[key]; n["jobs"] |= {tuple(j) for j in r["jobs"]}; n["folders"].append(r["folder"])
    n["at"] = max(n["at"] or r["at"], r["at"])
FAC = ["เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล"]
def cost(j):
    m = j.get("metrics") or {}; w = j.get("wasted") or {}
    return (m.get("tokens") or 0) + (w.get("tokens") or 0), (m.get("seconds") or 0) + (w.get("seconds") or 0)
rows = []; boxtot = defaultdict(list); notok = defaultdict(int)
for key, n in news.items():
    per = {f: {"tok": 0, "sec": 0.0, "tok_trace": 0, "sec_trace": 0.0, "jobs": 0, "jobs_trace": 0, "start": None, "end": None} for f in FAC}
    pairs = defaultdict(set)
    for (dbn, jid) in n["jobs"]:
        j = c[dbn].jobs.find_one({"_id": jid})
        f = db2name[dbn]; t, s = cost(j); p = per[f]
        p["tok"] += t; p["sec"] += s; p["jobs"] += 1
        pairs[dbn].add((j["run_id"], j["trace"]))
        boxtot[(f, label(dbn, j["box"]))].append(t)
        ex = j.get("progress") or {}
        if (j.get("metrics") or {}).get("tokens") is None and ex.get("model"): notok[(f, label(dbn, j["box"]))] += 1
        if (j.get("metrics") or {}).get("tokens") is None and "hand" in j["box"]: notok[(f, label(dbn, j["box"]))] += 1
    for dbn, ps in pairs.items():
        f = db2name[dbn]; p = per[f]
        for run, tr in ps:
            for j in c[dbn].jobs.find({"run_id": run, "trace": tr}):
                t, s = cost(j); p["tok_trace"] += t; p["sec_trace"] += s; p["jobs_trace"] += 1
                a = j.get("created_at"); b = j.get("finished_at") or j.get("updated_at")
                if a: p["start"] = min(p["start"] or a, a)
                if b: p["end"] = max(p["end"] or b, b)
    rows.append({"news": sorted(set(x.split("--", 1)[1] for x in n["folders"]))[0], "langs": sorted({x.split("--")[0] for x in n["folders"]}),
                 "out": n["at"], "per": per})
def fmt(x): return f"{x:,.0f}"
print("news count", len(rows))
for r in rows:
    tt = sum(p["tok_trace"] for p in r["per"].values()); tl = sum(p["tok"] for p in r["per"].values())
    ms = sum(p["sec_trace"] for p in r["per"].values())
    el = sum(((p["end"] - p["start"]).total_seconds() if p["start"] else 0) for p in r["per"].values())
    r["tot"] = {"tok_line": tl, "tok_trace": tt, "machine_sec": ms, "elapsed_sec": el}
    print(r["news"][:55].ljust(55), r["langs"], "tok(line)", fmt(tl), "tok(trace)", fmt(tt), "machine min", round(ms/60,1), "elapsed-in-factories min", round(el/60,1))
    print("     ", " | ".join(f"{f.split()[1]}: {fmt(p['tok_trace'])} tok {p['sec_trace']/60:.1f}m el {((p['end']-p['start']).total_seconds()/60 if p['start'] else 0):.0f}m" for f, p in r["per"].items()))
print()
for k in ["tok_line", "tok_trace", "machine_sec", "elapsed_sec"]:
    v = [r["tot"][k] for r in rows]; print(k, "min", fmt(min(v)), "max", fmt(max(v)), "avg", fmt(st.mean(v)), "median", fmt(st.median(v)))
for f in FAC:
    v = [r["per"][f]["tok_trace"] for r in rows]; s = [r["per"][f]["sec_trace"] / 60 for r in rows]
    e = [((r["per"][f]["end"] - r["per"][f]["start"]).total_seconds() / 60) for r in rows if r["per"][f]["start"]]
    print(f, "tok min", fmt(min(v)), "max", fmt(max(v)), "avg", fmt(st.mean(v)), "| machine min", round(min(s), 1), "max", round(max(s), 1), "| elapsed min", round(min(e)), "max", round(max(e)))
print("\nheaviest boxes (avg tokens per news on the line):")
for (f, b), v in sorted(boxtot.items(), key=lambda kv: -st.mean(kv[1]))[:12]: print("  ", f.split()[1], b, fmt(st.mean(v)), "n", len(v))
print("no token count:", dict(notok))
json.dump(rows, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, default=str, indent=1)
