"""4.2 ตรวจกราฟตามรายชื่อ: read the prices 4.1 locked (instrument, day, time, kind) and send the file back to whoever
asked, the ladder (2.2) or the wide station (5.3), on ONE way out (สรุปมุมจากหลักฐาน). A price not out yet or not
fetched stays in the file (chart_review.rows[].state, by_state) where the asker reads it.

26 Nov 2026 (owner: "ทำไมต้องแยกขนาดนี้ ถ้าไม่ได้เอาไปทำอะไรต่อ พังก็พังอันเดียวเดี่ยวๆ"): the copies to รอเวลา /
ดึงข้อมูลขัดข้อง (4.3 / 4.4, never read), the five-story test (4.5 / 4.6) and the pre-ladder ways (wild,
ส่งบรรณารักษ์) are gone · a file with no market question from an asker is refused before any price is fetched"""
import hashlib
import json
import re
from angle_common import take,send
from concurrent.futures import ThreadPoolExecutor
from exact_prices import DataIssue, instant, measure

def verify(u,cutoff):
    try:
        return measure(u,cutoff)
    except DataIssue as err:
        return dict(u,state=err.code,gap=str(err))
    except (OSError,EOFError,KeyError,IndexError,TypeError,ValueError) as err:
        return dict(u,state="fetch_failed",gap=f"{type(err).__name__} · {err}")

def compatible(a,b):
    # Dollar returns and yields use different units. Different clocks also cannot be subtracted.
    return (a["window"]["kind"]==b["window"]["kind"] and a["unit"]==b["unit"]
            and all(instant(a[k]["at"])==instant(b[k]["at"]) for k in ("before","after")))

def normal(m,by,base=60):
    """How big the gap between target and control usually is over a window of the same length, from the 60 windows
    that end before this one (round 2 of the ladder test, 20 Nov 2026): typical = their standard deviation, z = this
    gap / typical. |z| >= 2 is marked unusual. Only days before the window are used for the usual size."""
    a,b=by[m["target"]],by[m["control"]]
    if m["unit"]!="percentage points" or not a.get("history") or not b.get("history"):return
    ha,hb=dict(a["history"]),dict(b["history"]);days=sorted(set(ha)&set(hb))
    start,end=a["before"]["day"],a["after"]["day"]
    if start not in days or end not in days:return
    i,j=days.index(start),days.index(end);k=j-i
    if k<1 or i-k<base//2:return
    gaps=[100*(ha[days[x+k]]/ha[days[x]]-hb[days[x+k]]/hb[days[x]]) for x in range(max(0,i-k-base+1),i-k+1)]
    if len(gaps)<base//2:return
    mean=sum(gaps)/len(gaps);typical=(sum((g-mean)**2 for g in gaps)/(len(gaps)-1))**0.5
    if typical<=0:return
    z=m["difference"]/typical
    m.update(trading_days=k,typical=round(typical,4),z=round(z,2),unusual=abs(z)>=2,baseline_windows=len(gaps))
    # the evidence z stands on, kept with the file (owner 22 Nov 2026 goal 5; Codex letter 27 answer, items 1 and 3):
    # every window's gap at the precision used, the closes of both sides on every day used, and what was compared, so
    # the writing factory can compute typical and z again after the hand-off. It rides in the packet (12.3 and 12.4
    # carry that one file) under market_evidence, which no prompt of the ladder shows; the comparison gives its key
    lo=max(0,i-k-base+1)
    used=days[lo:j+1]
    ev=dict(version="z-evidence/1",target=m["target"],control=m["control"],unit=m["unit"],difference=m["difference"],
            window=dict(start=start,end=end,trading_days=k),
            rule="typical = ส่วนเบี่ยงเบนมาตรฐานของส่วนต่าง (จุดเปอร์เซ็นต์) ในช่วงยาวเท่ากันที่จบก่อนช่วงนี้ · z = difference / typical",
            closes={m["target"]:{d:ha[d] for d in used},m["control"]:{d:hb[d] for d in used}},
            windows=[dict(start=days[x],end=days[x+k],gap=g) for x,g in zip(range(lo,i-k+1),gaps)],
            count=len(gaps),typical=typical,z=z)
    ev["sha256"]=hashlib.sha256(json.dumps(ev,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    key="MZ:"+m["target"]+"/"+m["control"]+"/"+start+"/"+end
    m.update(evidence=key)
    return key,ev

def main():
    p,_=take();t=p["evidence_team"]
    if not t.get("follow_lead",{}).get("market_question"):
        raise ValueError("แฟ้มนี้ไม่มีคำถามเรื่องราคาจากบันไดคิดหรือสถานีกว้าง (follow_lead.market_question) · 4.2 ส่งผลกลับให้คนถามได้ทางเดียว จึงไม่ตรวจ")
    a=t["chart_plan"]
    errors=list(t.get("plan_issues",[]))
    cutoff=t.get("chart_as_of") or p.get("run",{}).get("as_of")
    signed={k:v for k,v in a.items() if k not in ("lock_sha256","locked_at")}
    digest=hashlib.sha256(json.dumps(signed,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    if a.get("window_rule")!="exact-window/1" or a.get("lock_sha256")!=digest:
        errors.append("ต้องกลับกล่อง 2 เพื่อล็อกวัน เวลา และชนิดราคาใหม่")
    try:
        stop=instant(cutoff or "")
    except (ValueError,TypeError):
        errors.append("แฟ้มไม่มีเวลาตัดพร้อมเขตเวลา")
    rows=[]
    if a["measure"] and not errors:
        # round 6 of the ladder test (owner 20 Nov 2026 "เริ่มตามแผน", with Codex): a gap of one instrument in the lock
        # (lock_gaps, after 02's one retry) leaves out that one only; a gap of the whole lock (plan_issues) still stops all
        def one(u):
            return dict(u,state="not_locked",gap=" · ".join(u["lock_gaps"])) if u.get("lock_gaps") else verify(u,stop)
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows=list(pool.map(one,a["universe"]))
    valid=[r for r in rows if r["state"]=="matched"]
    queue={}
    for r in rows:queue.setdefault(r["state"],[]).append(r["symbol"])
    matches=[dict(target=r["symbol"],control=c["symbol"],difference=round(r["delta"]-c["delta"],4),unit="bp" if r["delta_unit"]=="bp" else "percentage points")
             for r in valid if r["role"]=="target" for c in valid if c["role"]=="control" and compatible(r,c)]
    evidence={}
    for m in matches:
        got=normal(m,{r["symbol"]:r for r in valid})
        if got:evidence[got[0]]=got[1]
    if evidence:p.setdefault("market_evidence",{}).update(evidence)
    for r in rows:r.pop("history",None)
    # each target says whether it was compared: a price read with no control to set it against tells nothing of its
    # own (round 5's Hammond, CAD, had only SPY, USD), and the file is "compared" only when every target was
    paired={m["target"] for m in matches}
    for r in rows:
        if r["role"]=="target" and r["state"]=="matched":
            r["compared"]=r["symbol"] in paired
            if not r["compared"]:
                r["not_compared"]=("ไม่มีตัวเทียบที่ชนิดราคา สกุลเงิน และวันเวลาตรงกัน" if not any(
                    u["role"]=="control" and u["window"]["kind"]==r["window"]["kind"] and str(u["window"]["unit"]).strip()==r["unit"]
                    and all(instant(u["window"][k])==instant(r[x]["at"]) for k,x in (("before_at","before"),("after_at","after")))
                    for u in a["universe"]) else "ตัวเทียบที่ใช้คู่กันได้ดึงราคาไม่ได้")
    targets=[r for r in rows if r["role"]=="target"]
    if errors:status="relock"
    elif not a["measure"]:status="pass"
    elif len(valid)==len(rows) and targets and all(r.get("compared") for r in targets):status="compared"
    elif valid:status="partial"
    elif len(queue)==1:status=next(iter(queue))
    else:status="mixed"
    t["chart_review"]=dict(locked=a.get("lock_sha256"),as_of=cutoff,status=status,issues=errors,rows=rows,by_state=queue,comparisons=matches,
        scope="เทียบเฉพาะค่าตามวัน เวลา ชนิดข้อมูลและหน่วยในใบล็อก ข้อมูลย้อนหลังที่อ่านวันนี้อาจมีการแก้ไข การเคลื่อนไหวไม่ได้ยืนยันสาเหตุ · typical = ส่วนต่างที่ปกติเกิดในช่วงยาวเท่ากัน (60 ช่วงก่อนหน้า) · z = ส่วนต่างครั้งนี้หารด้วย typical · unusual = |z| ตั้งแต่ 2 · ราคาที่มีปันผลหรือแตกหุ้นในช่วงใช้ราคาปรับแล้ว (adjusted)")
    for r in valid:
        i=max((int(k[1:]) for k in p["sources"] if re.fullmatch(r"D\d+",k)),default=0)+1
        key="D"+str(i);r["source_id"]=key
        b,c=r["before"],r["after"];kind=r["window"]["kind"]
        # a daily value is the close of its trading day (round 6: 02 locks 23:59:59 of the day, the deadline it is read by)
        when=(lambda x:"ปิด "+x["day"]) if kind in ("daily_close","daily_yield") else (lambda x:x["at"])
        p["sources"][key]=dict(role="supporting",title=f'{r["name"]} ({r["symbol"]})',issuer="FRED" if r["feed"]=="fred_yield" else "Yahoo Finance",
            url=r["url"],sha256=r["sha256"],captured_at=r["observed_at"],published_at=None,location=f'{kind} · {when(b)} / {when(c)}',
            excerpt=f'{r["symbol"]} · {kind} · {r["unit"]} · {when(b)} {b["close"]} → {when(c)} {c["close"]} ({r["delta"]} {r["delta_unit"]})')
    t["pitches"].append(dict(desk="market",pursue=False,source=a["source"],question=a["question"],investor=a["reason"],decision=a["expected"],
        falsifier=a["falsifier"],query="",chart_status=status))
    send("สรุปมุมจากหลักฐาน",p)
if __name__=="__main__":main()
