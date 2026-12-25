# -*- coding: utf-8 -*-
"""วัดผลฟูลรัน เฝ้า 1 → 5 → WCB (อ่านฐานข้อมูลอย่างเดียว ไม่แก้อะไร)

ใช้ (จากโฟลเดอร์ server):
  .venv/Scripts/python.exe ../work/วัดฟูลรัน_15ธค/วัด.py --start "2026-12-15 14:00"            # สรุปตั้งแต่เวลาเริ่มถึงตอนนี้
  .venv/Scripts/python.exe ../work/วัดฟูลรัน_15ธค/วัด.py --start "..." --end "..."              # ช่วงที่กำหนด
  .venv/Scripts/python.exe ../work/วัดฟูลรัน_15ธค/วัด.py --start "..." --watch 30               # เก็บภาพรวมทุก 30 นาที
เวลาที่ใส่และที่แสดงเป็นเวลาไทยทั้งหมด (ในฐานข้อมูลเป็น UTC)
ผล: รายงาน_<เวลา>.md + ภาพรวม.csv (โหมด --watch) ในโฟลเดอร์เดียวกับสคริปต์
"""
import argparse, csv, re, statistics as st, sys, time
import datetime as dt
from collections import Counter, defaultdict
from pathlib import Path
from pymongo import MongoClient

TH = dt.timedelta(hours=7)
HERE = Path(__file__).resolve().parent
FAC = [f"{n} v2" for n in ("เฝ้า 1 เฝ้าคู่แข่ง", "เฝ้า 2 ตั้งประเด็น", "เฝ้า 3 เจาะข้อมูล", "เฝ้า 4 เขียน", "เฝ้า 5 รูป-แปล")]  # สาย v2 (17 ธ.ค.)
WCB = "โรงงานอัพขึ้นเว็บ WCB"
SHORT = {f: f.split()[0] + " " + f.split()[1] for f in FAC}
QUOTA = re.compile(r"usage limit|rate limit|\b429\b|quota|too many requests|limit reached|ยังไม่ได้ล็อกอิน|หมดอายุ", re.I)
LIVE = ("READY", "CLAIMED", "HELD")

c = MongoClient("mongodb://localhost:27027", directConnection=True)
cen = c["anvil"]
name2db = {f["name"]: c[f["db"]] for f in cen.factory_dbs.find({"deleted_at": {"$exists": False}})}
db2name = {v.name: k for k, v in name2db.items()}
wnames = {w["_id"]: w.get("name") for w in cen.workers.find({}, {"name": 1})}
_labels: dict[str, dict] = {}


def label(d, box):
    if d.name not in _labels:
        m = {}
        for v in d.flow_versions.find({}, {"flow.nodes": 1}).sort("created_at", 1):
            for n in (v.get("flow") or {}).get("nodes") or []:
                m[n.get("id")] = n.get("label") or n.get("id")
        _labels[d.name] = m
    return _labels[d.name].get(box, box)


def th(t):
    return (t + TH).strftime("%d/%m %H:%M") if t else "-"


def cost(j):
    m = j.get("metrics") or {}
    w = j.get("wasted") or {}
    return ((m.get("tokens") or 0) + (w.get("tokens") or 0), (m.get("seconds") or 0) + (w.get("seconds") or 0))


def errtext(j):
    s = [str(h.get("error") if isinstance(h, dict) else h) for h in (j.get("history") or [])]
    if j.get("error"):
        s.append(str(j["error"]))
    return s


# ---------- ภาพรวมของแต่ละโรงงานในช่วงเวลา ----------
def factory_totals(a, b):
    out = {}
    for f in FAC + [WCB]:
        d = name2db[f]
        r = {"jobs": 0, "tok": 0, "sec": 0.0, "failed": 0, "retry": 0, "live": 0, "box": defaultdict(lambda: [0, 0, 0.0]),
             "worker_tok": Counter(), "quota": Counter()}
        for j in d.jobs.find({"created_at": {"$gte": a, "$lt": b}}):
            t, s = cost(j)
            r["jobs"] += 1; r["tok"] += t; r["sec"] += s
            x = r["box"][label(d, j["box"])]; x[0] += 1; x[1] += t; x[2] += s
            r["worker_tok"][wnames.get((j.get("lease") or {}).get("worker"), "?")] += t
            if j.get("status") == "FAILED": r["failed"] += 1
            if (j.get("attempt") or 1) > 1 or j.get("wasted"): r["retry"] += 1
            if j.get("status") in LIVE: r["live"] += 1
            for e in errtext(j):
                if QUOTA.search(e): r["quota"][e[:120]] += 1
        r["live_now"] = d.jobs.count_documents({"status": {"$in": list(LIVE)}})
        sent = Counter()
        for p in d.packets.find({"sent_to": {"$exists": True}, "created_at": {"$gte": a, "$lt": b}}, {"sent_to.flow": 1}):
            sent[p["sent_to"]["flow"]] += 1
        r["sent"] = dict(sent)
        inbox = Counter(x.get("status") for x in cen.factory_inbox.find({"flow": f, "at": {"$gte": a, "$lt": b}}, {"status": 1}))
        r["inbox"] = dict(inbox)
        r["inbox_waiting_now"] = cen.factory_inbox.count_documents({"flow": f, "status": "waiting"})
        out[f] = r
    return out


def peak_parallel(a, b):
    ev = []
    for f in FAC + [WCB]:
        for j in name2db[f].jobs.find({"finished_at": {"$gte": a, "$lt": b}, "metrics.seconds": {"$gt": 0}},
                                       {"finished_at": 1, "metrics.seconds": 1}):
            e = j["finished_at"]
            ev += [(e - dt.timedelta(seconds=j["metrics"]["seconds"]), 1), (e, -1)]
    cur = peak = 0
    for _, x in sorted(ev):
        cur += x; peak = max(peak, cur)
    return peak


# ---------- ย้อนเส้นทางของแต่ละบทความที่ถึง WCB ----------
def walk(d, pid, jobs, roots, seen):
    if (d.name, pid) in seen:
        return
    seen.add((d.name, pid))
    p = d.packets.find_one({"_id": pid}, {"origin": 1, "created_at": 1})
    if p is None:
        roots.append((db2name[d.name], pid, None, "หาย")); return
    o = p.get("origin") or {}
    if o.get("job"):
        j = d.jobs.find_one({"_id": o["job"]})
        if j is None:
            roots.append((db2name[d.name], pid, p.get("created_at"), "งานหาย")); return
        jobs[(d.name, j["_id"])] = j
        for lst in (j.get("inputs") or {}).values():
            for q in lst:
                walk(d, q, jobs, roots, seen)
    elif o.get("from"):
        od = name2db.get(o["from"]["flow"])
        if od is not None:
            walk(od, o["from"]["packet"], jobs, roots, seen)
    elif o.get("packet"):  # ช่องวางคำตอบ ChatGPT: ชี้กลับไปที่ชิ้นที่ส่งให้คนวาง
        walk(d, o["packet"], jobs, roots, seen)
    else:
        roots.append((db2name[d.name], pid, p.get("created_at"), "ต้นทาง"))


def per_news(a, b):
    W = name2db[WCB]
    groups = defaultdict(lambda: {"jobs": {}, "folders": set(), "arrive": None, "roots": []})
    for p in W.packets.find({"origin.from.flow": FAC[-1], "created_at": {"$gte": a, "$lt": b}}).sort("created_at", 1):
        jobs, roots = {}, []
        walk(name2db[FAC[-1]], p["origin"]["from"]["packet"], jobs, roots, set())
        key = tuple(sorted(r[1] for r in roots))
        g = groups[key]
        g["jobs"].update(jobs); g["roots"] = roots
        folder = (p.get("data") or {}).get("folder") or p["_id"]
        g["folders"].add(folder)
        g["arrive"] = max(g["arrive"] or p["created_at"], p["created_at"])
    rows = []
    for key, g in groups.items():
        per = {f: {"tok": 0, "sec": 0.0, "start": None, "end": None} for f in FAC}
        traces = defaultdict(set)
        for (dbn, _), j in g["jobs"].items():
            traces[dbn].add(j["trace"])
        # ทุกงานของข่าวนี้ = งานที่มี trace เดียวกันในโรงงานนั้น (รวมรอบที่กด ▶ แยก รวมงานที่ถูกตีกลับ/ทำใหม่)
        alljobs = {}
        for dbn, trs in traces.items():
            for j in c[dbn].jobs.find({"trace": {"$in": list(trs)}}):
                alljobs[(dbn, j["_id"])] = j
        for (dbn, _), j in alljobs.items():
            f = db2name[dbn]
            if f not in per:
                continue
            t, s = cost(j)
            p = per[f]; p["tok"] += t; p["sec"] += s
            x, y = j.get("created_at"), j.get("finished_at") or j.get("updated_at")
            if x: p["start"] = min(p["start"] or x, x)
            if y: p["end"] = max(p["end"] or y, y)
        # รอคนวาง ChatGPT
        paste_wait = []
        for dbn in traces:
            d = c[dbn]
            for q in d.packets.find({"trace": {"$in": list(traces[dbn])}, "origin.pasted_by": {"$exists": True}}, {"origin": 1, "created_at": 1}):
                src = d.packets.find_one({"_id": (q.get("origin") or {}).get("packet")}, {"created_at": 1})
                if src:
                    paste_wait.append((q["created_at"] - src["created_at"]).total_seconds())
        first = min((p["start"] for p in per.values() if p["start"]), default=None)
        root_from = sorted({r[0] for r in g["roots"]})
        rows.append({"folders": sorted(g["folders"]), "root_from": root_from, "first": first, "arrive": g["arrive"], "per": per,
                     "tok": sum(p["tok"] for p in per.values()), "sec": sum(p["sec"] for p in per.values()),
                     "paste_wait": paste_wait})
    return rows


def mm(v, f=lambda x: f"{x:,.0f}"):
    if not v:
        return "-"
    return f"{f(min(v))} / {f(max(v))} / {f(st.mean(v))} / {f(st.median(v))}"


def report(a, b):
    tot = factory_totals(a, b)
    rows = per_news(a, b)
    full = [r for r in rows if FAC[0] in r["root_from"]]
    L = [f"# วัดฟูลรัน {th(a)} – {th(b)} (เวลาไทย)", "", "อ่านฐานข้อมูลอย่างเดียว · token = ที่ ANVIL จด (ไม่รวม input ที่ cache)", ""]
    arts = sum(len(r["folders"]) for r in rows)
    sheets = sum(v[0] for k, v in tot[FAC[0]]["box"].items() if "ทำใบข่าว" in k)
    L += ["## สรุป", "",
          f"- ข่าวต้นทางที่ถึง WCB: **{len(rows)}** ข่าว ({len(full)} ข่าวเริ่มจากเฝ้า 1 ในเส้นทางเต็ม) · ไฟล์บทความทุกภาษา {arts} ชิ้น",
          f"- token ทั้งช่วง เฝ้า 1–5: **{sum(tot[f]['tok'] for f in FAC):,}** · เวลางานรวม {sum(tot[f]['sec'] for f in FAC)/3600:,.1f} ชม.",
          f"- งานพร้อมกันสูงสุด: {peak_parallel(a, b)}",
          f"- ใบข่าวที่เฝ้า 1 ทำ: {sheets:,} · ส่งต่อเฝ้า 2: {sum(tot[FAC[0]]['sent'].values()):,}",
          ]
    if rows:
        L.append(f"- token ทั้งช่วง ÷ ข่าวที่ถึง WCB = **{sum(tot[f]['tok'] for f in FAC)/len(rows):,.0f}** ต่อข่าว (รวมข่าวที่ตก/ค้างกลางทาง)")
    q = sum((tot[f]["quota"] for f in FAC), Counter())
    L.append(f"- error โควตา/ล็อกอิน: {sum(q.values())} ครั้ง" + (" · " + "; ".join(f"{n}× {e}" for e, n in q.most_common(3)) if q else ""))
    L += ["", "## แต่ละโรงงาน", "", "| โรงงาน | งาน | token | ชม.งาน | ล้ม/ทำซ้ำ | รับเข้า (ช่วงนี้) | รอในช่องรับตอนนี้ | งานค้างตอนนี้ | ส่งออก |", "|---|---:|---:|---:|---:|---|---:|---:|---|"]
    for f in FAC + [WCB]:
        r = tot[f]
        L.append(f"| {SHORT.get(f, 'WCB')} | {r['jobs']:,} | {r['tok']:,} | {r['sec']/3600:.1f} | {r['failed']}/{r['retry']} | {r['inbox'] or '-'} | {r['inbox_waiting_now']} | {r['live_now']} | {r['sent'] or '-'} |")
    L += ["", "## ต่อข่าว (เฉพาะที่ถึง WCB) · น้อยสุด / มากสุด / เฉลี่ย / ค่ากลาง", ""]
    if rows:
        tok = [r["tok"] for r in rows]; sec = [r["sec"] / 60 for r in rows]
        # เฉพาะข่าวที่เริ่มในช่วงนี้ (ข่าวที่เก็บไว้ก่อนเริ่มจะรวมเวลารอข้ามวัน)
        wall = [(r["arrive"] - r["first"]).total_seconds() / 60 for r in full if r["first"] and r["first"] >= a]
        pw = [x / 60 for r in rows for x in r["paste_wait"]]
        L += [f"- token: {mm(tok)}", f"- เวลางานของ AI (นาที): {mm(sec, lambda x: f'{x:.1f}')}",
              f"- เวลาจริงจากงานแรกในเฝ้า 1 ถึง WCB (นาที, เฉพาะ {len(wall)} ข่าวที่เริ่มในช่วงนี้): {mm(wall, lambda x: f'{x:.0f}')}",
              f"- รอคนวาง ChatGPT (นาที ต่อครั้ง): {mm(pw, lambda x: f'{x:.0f}')} · {len(pw)} ครั้ง", ""]
        L += ["| โรงงาน | token น้อย/มาก/เฉลี่ย | นาทีงาน น้อย/มาก | นาทีอยู่ในโรงงาน น้อย/มาก |", "|---|---|---|---|"]
        for f in FAC:
            t = [r["per"][f]["tok"] for r in rows]; s = [r["per"][f]["sec"] / 60 for r in rows]
            e = [(r["per"][f]["end"] - r["per"][f]["start"]).total_seconds() / 60 for r in rows if r["per"][f]["start"]]
            L.append(f"| {SHORT[f]} | {mm(t).rsplit(' / ', 1)[0]} | {mm(s, lambda x: f'{x:.1f}').rsplit(' / ', 2)[0]} | {mm(e, lambda x: f'{x:.0f}').rsplit(' / ', 2)[0]} |")
        L += ["", "| ข่าว | ภาษา | token | นาทีงาน | เริ่ม | ถึง WCB |", "|---|---|---:|---:|---|---|"]
        for r in sorted(rows, key=lambda r: r["arrive"]):
            name = r["folders"][0].split("--", 1)[-1][:60]
            langs = ",".join(sorted({x.split("--")[0] for x in r["folders"]}))
            L.append(f"| {name} | {langs} | {r['tok']:,} | {r['sec']/60:.1f} | {th(r['first'])} | {th(r['arrive'])} |")
    L += ["", "## กล่องที่ใช้ token มากสุด (ทั้งช่วง)", ""]
    allbox = [(SHORT.get(f, "WCB"), k, v) for f in FAC for k, v in tot[f]["box"].items()]
    for fs, k, v in sorted(allbox, key=lambda x: -x[2][1])[:15]:
        L.append(f"- {fs} · {k}: {v[1]:,} token · {v[0]} งาน · เฉลี่ย {v[1]//max(v[0],1):,}")
    L += ["", "## token ต่อเครื่อง (ทั้งช่วง)", ""]
    for w, t in sum((tot[f]["worker_tok"] for f in FAC), Counter()).most_common():
        L.append(f"- {w}: {t:,}")
    return "\n".join(L) + "\n", tot, rows


def snapshot_row(a, now, tot, rows):
    return [th(now), len(rows), sum(tot[f]["tok"] for f in FAC)] + [tot[f]["tok"] for f in FAC] + \
           [tot[f]["inbox_waiting_now"] for f in FAC] + [tot[f]["live_now"] for f in FAC] + \
           [sum(sum(tot[f]["quota"].values()) for f in FAC)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True, help='เวลาไทย เช่น "2026-12-15 14:00"')
    ap.add_argument("--end", help="เวลาไทย (ไม่ใส่ = ตอนนี้)")
    ap.add_argument("--watch", type=int, help="เก็บภาพรวมทุก N นาที ลง ภาพรวม.csv จนกว่าจะหยุด")
    x = ap.parse_args()
    a = dt.datetime.strptime(x.start, "%Y-%m-%d %H:%M") - TH
    while True:
        b = dt.datetime.strptime(x.end, "%Y-%m-%d %H:%M") - TH if x.end else dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)
        text, tot, rows = report(a, b)
        out = HERE / f"รายงาน_{(b + TH):%m%d_%H%M}.md"
        out.write_text(text, encoding="utf-8")
        if not x.watch:
            print(text); print("เขียน", out); return
        f = HERE / "ภาพรวม.csv"
        new = not f.exists()
        with f.open("a", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["เวลา", "ข่าวถึงWCB", "tokenรวม"] + [f"token {SHORT[f]}" for f in FAC] + [f"รอช่องรับ {SHORT[f]}" for f in FAC]
                           + [f"งานค้าง {SHORT[f]}" for f in FAC] + ["errorโควตา"])
            w.writerow(snapshot_row(a, b, tot, rows))
        print(th(b), "ถึง WCB", len(rows), "ข่าว · token", f"{sum(tot[f]['tok'] for f in FAC):,}", flush=True)
        time.sleep(x.watch * 60)


if __name__ == "__main__":
    main()
