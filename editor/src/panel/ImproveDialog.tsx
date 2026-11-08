import { useEffect, useMemo, useRef, useState } from "react";
import { api, type PanelHealth } from "../api";
import StartWorker, { ensureLocalWorker } from "../StartWorker";
import type { Control, Executor, PanelDoc } from "../types";
import { exampleChoices } from "./model";
import ModelPick, { useModelPick } from "./ModelPick";

type Result = Awaited<ReturnType<typeof api.panelImproveResult>>;
type Tab = "name" | "help" | "ex" | "group" | "merge" | "del";

const STATUS: Record<string, string> = { DONE: "✓ เสร็จ", CLAIMED: "AI กำลังทำ…", READY: "รอคิว", FAILED: "✗ ไม่สำเร็จ", DEAD: "✗ ไม่สำเร็จ", CANCELLED: "ยกเลิก" };

function HealthTable({ before, after }: { before: PanelHealth; after?: PanelHealth }) {
  const row = (what: string, ok: (h: PanelHealth) => number, sample?: keyof PanelHealth["samples"]) => {
    const good = (h: PanelHealth) => ok(h) === h.count;
    return (
      <tr>
        <td>{what}</td>
        <td className={good(before) ? "lv-ok" : "lv-error"}>{ok(before).toLocaleString()} / {before.count.toLocaleString()}</td>
        {after ? <td className={good(after) ? "lv-ok" : "lv-error"}>{ok(after).toLocaleString()} / {after.count.toLocaleString()}</td>
          : <td className="muted small">{sample && (before.samples[sample] ?? []).map((s) => `"${s.name}": ${s.why}`).join(" · ")}</td>}
      </tr>
    );
  };
  const notAlike = (h: PanelHealth) => h.count - (h.alike ?? 0);
  return (
    <table className="improve-table">
      <thead><tr><th>ตรวจเรื่อง</th><th>{after ? "ก่อน" : "ตอนนี้"}</th><th>{after ? "หลัง" : "ตัวอย่างที่เจอ"}</th></tr></thead>
      <tbody>
        {row("ชื่อปุ่มบอกเรื่องตรงๆ", (h) => h.names_ok, "names")}
        {row("คำอธิบายสั้นประโยคเดียว ไม่ไล่ทีละตัวเลือก (สวิตช์: เปิด = … · ปิด = …)", (h) => h.help_ok, "help")}
        {row("มีตัวอย่างผลงานทุกค่า", (h) => h.examples_ok, "examples")}
        {row("ไม่มีปุ่มชื่อคล้ายกันหลายปุ่ม (ควรรวมเป็นปุ่มเดียว)", notAlike, "alike")}
        <tr>
          <td>จำนวนหมวด (ไม่เกิน {before.max_groups})</td>
          <td className={before.groups <= before.max_groups ? "lv-ok" : "lv-error"}>{before.groups}</td>
          {after ? <td className={after.groups <= after.max_groups ? "lv-ok" : "lv-error"}>{after.groups}</td> : <td />}
        </tr>
        {(before.problems > 0 || (after?.problems ?? 0) > 0) && (
          <tr><td>ปุ่มที่ใช้ไม่ได้</td><td className="lv-error">{before.problems}</td>{after ? <td>{after.problems}</td> : <td />}</tr>
        )}
      </tbody>
    </table>
  );
}

function Score({ h, label }: { h: PanelHealth; label: string }) {
  return <div><div className="muted small">{label}</div><div className={`improve-score ${h.score >= 100 ? "lv-ok" : h.score >= 70 ? "lv-warning" : "lv-error"}`}>{h.score}%</div></div>;
}

/** "ปรับปรุงแผง" (owner's design, 8 Nov 2026): make the panel there is read better, the way the news factory's
 *  box 1 panel was fixed by hand. Free health check first; the AI result is offered only when it is better on
 *  every measure and no control says anything new to the Agent; nothing changes before "ใช้ผลนี้กับแผง". */
export default function ImproveDialog({ label, executor, requires, doc, onApply, onClose }: {
  label: string; executor: Executor; requires: string[]; doc: PanelDoc;
  onApply: (controls: Control[], removed: string[]) => void; onClose: () => void;
}) {
  const KEY = `anvil.improve.${label}`;
  const remember = (id: string | null) => { try { if (id) localStorage.setItem(KEY, id); else localStorage.removeItem(KEY); } catch { /* ignore */ } };
  const [runId, setRunId] = useState<string | null>(() => { try { return localStorage.getItem(KEY); } catch { return null; } });
  const [health, setHealth] = useState<PanelHealth | null>(null);
  const [res, setRes] = useState<Result | null>(null);
  const [err, setErr] = useState("");
  const [fine, setFine] = useState(false);
  const [tab, setTab] = useState<Tab>("name");
  const [keep, setKeep] = useState<Set<string>>(new Set()); // removals the person unticked
  const pick = useModelPick(executor);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  useEffect(() => { if (!runId) api.panelHealth(doc).then((h) => alive.current && setHealth(h)).catch((e) => setErr((e as Error).message)); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const watch = (id: string) => {
    const tick = async () => {
      if (!alive.current) return;
      try {
        const x = await api.panelImproveResult(id);
        if (!alive.current) return;
        if (x.state === "cancelled") { remember(null); setRunId(null); setRes(null); return; }
        setRes(x);
        if (x.state === "finished" || x.state === "failed") return;
      } catch (e) {
        if ((e as Error).message.includes("404") || (e as Error).message.includes("ไม่พบ")) { remember(null); setRunId(null); return; }
      }
      window.setTimeout(tick, 2000);
    };
    tick();
  };
  useEffect(() => { if (runId) watch(runId); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const start = async (force = false) => {
    setErr("");
    try {
      await ensureLocalWorker(); // the Codex of this PC does it
      pick.remember();
      const r = await api.panelImprove({ label, executor, requires }, doc, pick.model, pick.effort, force);
      if (r.state === "fine") { setFine(true); setHealth(r.health); return; }
      setRunId(r.run_id!);
      remember(r.run_id!);
      watch(r.run_id!);
    } catch (e) { setErr((e as Error).message); }
  };
  const cancel = () => {
    if (runId && res?.state !== "finished") api.cancelRun(runId).catch(() => {});
    remember(null);
    onClose();
  };
  const finished = res?.state === "finished" || res?.state === "failed";
  // closing while it runs only hides the window: the work goes on and opening the button again shows it
  const hide = () => { if (!runId || finished) remember(null); onClose(); };

  // what changed, control by control
  const diff = useMemo(() => {
    if (!res?.panel) return null;
    const old = new Map(doc.controls.map((c) => [c.id, c]));
    const name: [Control, Control][] = [], help: [Control, Control][] = [], group: [Control, Control][] = [];
    const ex: [Control, { label: string; example: string }[]][] = [];
    for (const c of res.panel.controls) {
      const o = old.get(c.id);
      if (!o) continue;
      if (o.name !== c.name) name.push([o, c]);
      if ((o.help ?? "") !== (c.help ?? "")) help.push([o, c]);
      if ((o.group ?? "") !== (c.group ?? "")) group.push([o, c]);
      const had = new Set(exampleChoices(o).map((x) => x.key));
      const added = exampleChoices(c).filter((x) => !had.has(x.key));
      if (added.length) ex.push([c, added]);
    }
    // the AI names the control a removed one repeats by its id: show the owner its name instead
    const ids = [...old.keys()].filter((id) => id.length > 2).sort((a, b) => b.length - a.length);
    const readable = (why: string) => ids.reduce((s, id) => (s.includes(id) ? s.split(id).join(`"${old.get(id)!.name}"`) : s), why);
    const removed = (res.review?.removed ?? []).map((r) => ({ ...r, why: readable(r.why) }));
    return { name, help, group, ex, merge: removed.filter((r) => r.why.includes("ซ้ำ")), del: removed.filter((r) => !r.why.includes("ซ้ำ")) };
  }, [res, doc]);

  const apply = () => {
    if (!res?.panel || !diff) return;
    const back = doc.controls.filter((c) => keep.has(c.id)); // removals the person did not want
    const removed = [...diff.merge, ...diff.del].map((r) => r.id).filter((id) => !keep.has(id));
    remember(null);
    onApply([...res.panel.controls, ...back], removed);
  };
  const polishJobs = res?.polish_jobs ?? [];
  const reviewJob = res?.review_jobs?.[0];
  const waiting = (reviewJob?.status === "READY") || polishJobs.some((j) => j.status === "READY");
  const estimate = health ? 1 + Math.max(1, Math.ceil((health.count - Math.min(health.examples_ok, health.help_ok)) / 50)) : 0;

  const removalList = (list: { id: string; name: string; why: string }[]) => (
    <>
      <div className="small muted">ติ๊ก = เอาออก (ตามที่ AI แนะนำ) · เอาติ๊กออก = เก็บปุ่มเดิมไว้</div>
      {list.map((r) => (
        <label key={r.id} className="check improve-chg">
          <input type="checkbox" checked={!keep.has(r.id)} onChange={(e) => setKeep((s) => { const n = new Set(s); if (e.target.checked) n.delete(r.id); else n.add(r.id); return n; })} />
          <span><b>{r.name}</b><br /><span className="muted small">{r.why}</span></span>
        </label>
      ))}
    </>
  );

  return (
    <div className="modal-back" onClick={hide}>
      <div className="modal wide analyze improve" onClick={(e) => e.stopPropagation()}>
        <h3>✨ ปรับปรุงแผง · {label}</h3>

        {!runId && (
          <>
            {!health && !err && <div className="small muted">กำลังตรวจแผง…</div>}
            {health && (
              <>
                <div className="small">ระบบตรวจแผงให้ก่อน (ฟรี ไม่ใช้ AI) ว่าตรงไหนอ่านไม่รู้เรื่อง</div>
                <div className="improve-head"><Score h={health} label="คะแนนอ่านรู้เรื่อง" />
                  <div className="small">{health.count.toLocaleString()} ปุ่ม · {health.groups} หมวด<br />
                    <span className="muted">100% = ทุกปุ่มชื่อชัด คำอธิบายบอกผล มีตัวอย่างทุกค่า หมวดไม่เกิน {health.max_groups}</span></div></div>
                <HealthTable before={health} />
                {health.score >= 100 || fine ? (
                  <div className="worker-note ok">แผงนี้ดีแล้ว ไม่ต้องปรับ (ไม่ใช้โควตา) · ถ้ายังอยากให้ AI หาปุ่มซ้ำหรือปุ่มที่ไม่ควรมี กด "ให้ AI ตรวจทานอีกรอบอยู่ดี"</div>
                ) : (
                  <div className="improve-rules"><b>สัญญาของปุ่มนี้</b>
                    <div>✓ ผลต้อง<b>ดีขึ้นทุกข้อ</b> ข้อไหนแย่ลง ระบบไม่รับ · รายการที่ผิดรูปแบบ ระบบให้ AI ทำใหม่เอง (สูงสุด 3 ครั้ง)</div>
                    <div>✓ ข้อความที่ส่งให้ Agent ของปุ่มที่เก็บไว้<b>ไม่เปลี่ยน</b> — แก้แค่ชื่อ หมวด คำอธิบาย และเติมตัวอย่างที่ยังขาด (ตัวอย่างที่มีอยู่แล้วไม่ถูกแทน)</div>
                    <div>✓ ค่าที่คุณตั้งไว้ไม่หาย · ดูทุกการเปลี่ยนก่อนกดใช้ · ใช้แล้วกด "↺ ย้อนกลับแผงเดิม" ได้</div>
                  </div>
                )}
                <ModelPick pick={pick} note="ใช้ทั้งตอนตรวจทานและตอนเติมคำอธิบาย/ตัวอย่าง" />
                {health.score < 100 && !fine && (
                  <div className="muted small">ใช้โควตา AI ประมาณ <b>{estimate} งาน</b>: ตรวจทานทั้งแผง 1 งาน + เติมคำอธิบายและตัวอย่างราว {estimate - 1} งาน (แบ่งตามหมวด ราว 50 ปุ่มต่องาน)</div>
                )}
              </>
            )}
            {err && <div className="form-error">{err}</div>}
            <div className="row-btns end">
              <button onClick={onClose}>ยกเลิก</button>
              {health && (health.score >= 100 || fine)
                ? <button disabled={!pick.models} onClick={() => start(true)}>ให้ AI ตรวจทานอีกรอบอยู่ดี</button>
                : <button className="primary" disabled={!pick.models || !health} onClick={() => start()}>เริ่มปรับปรุง</button>}
            </div>
          </>
        )}

        {runId && !finished && (
          <>
            <div className="small improve-prog">
              <div>{!res || res.state === "reviewing" ? `${reviewJob ? STATUS[reviewJob.status] ?? reviewJob.status : "กำลังส่งงาน…"} · ` : "✓ "}
                ตรวจทานทั้งแผง{res?.review ? `: เก็บ ${res.review.kept} จาก ${res.review.before} ปุ่ม · ${res.review.groups} หมวด` : ""}
                {(reviewJob?.wrong ?? 0) > 0 && <span className="muted"> · รายการผิด {reviewJob!.wrong} ครั้ง (ทำใหม่ให้แล้ว)</span>}
                {reviewJob?.status === "CLAIMED" && <span className="muted"> · AI กำลังอ่านทุกปุ่ม…</span>}</div>
              {res?.state === "polishing" && polishJobs.length === 0 && <div>กำลังส่งงานเติมคำอธิบายและตัวอย่าง…</div>}
              {polishJobs.map((j) => (
                <div key={j.chunk ?? 0} className={j.status === "FAILED" || j.status === "DEAD" ? "lv-error" : ""}>
                  {STATUS[j.status] ?? j.status} · เติมคำอธิบายและตัวอย่าง ชุดที่ {j.chunk}
                  {j.wrong > 0 && <span className="muted"> · ครั้งแรกไม่ผ่าน {j.wrong} ครั้ง (ทำใหม่ให้แล้ว)</span>}
                  {j.error && <span> · {j.error}</span>}
                </div>
              ))}
            </div>
            {waiting && <div className="worker-note warn">มีงานที่ยังรอคิว <StartWorker /></div>}
            <div className="muted small">ปิดหน้าต่างได้ งานยังทำต่อ · กด "✨ ปรับปรุงแผง" อีกครั้งจะเห็นความคืบหน้าเดิม</div>
            <div className="row-btns end"><button onClick={cancel}>ยกเลิกงาน</button><button onClick={hide}>ซ่อนไว้ (ทำต่อ)</button></div>
          </>
        )}

        {runId && res?.state === "failed" && (
          <>
            <div className="form-error">ปรับปรุงไม่สำเร็จ: {res.error} · แผงเดิมไม่ถูกแตะ</div>
            <div className="row-btns end"><button onClick={() => { remember(null); onClose(); }}>ปิด</button></div>
          </>
        )}

        {runId && res?.state === "finished" && res.health_after && diff && (
          <>
            <div className="improve-head">
              <Score h={res.health_before} label="ก่อน" /><div className="improve-arrow">→</div><Score h={res.health_after} label="หลัง" />
              <div className="small">{res.health_before.count} → <b>{res.health_after.count} ปุ่ม</b> · {res.health_before.groups} → <b>{res.health_after.groups} หมวด</b><br />
                {res.better
                  ? <span className="muted">ระบบตรวจแล้ว: ดีขึ้นทุกข้อ · ข้อความถึง Agent ไม่เปลี่ยน · ค่าที่ตั้งไว้อยู่ครบ</span>
                  : <span className="lv-error">ผลนี้ไม่ได้ดีขึ้นทุกข้อ ระบบไม่ให้ใช้</span>}</div>
            </div>
            {!res.better && <div className="worker-note warn">{(res.why_not ?? []).slice(0, 8).map((w) => <div key={w}>• {w}</div>)}</div>}
            <HealthTable before={res.health_before} after={res.health_after} />
            {polishJobs.some((j) => j.status === "DEAD" || j.status === "FAILED") && (
              <div className="worker-note warn">บางชุดเติมไม่สำเร็จ ปุ่มในชุดนั้นยังขาดคำอธิบายหรือตัวอย่าง (กดปรับปรุงอีกรอบทีหลังได้ จะเติมเฉพาะที่ยังขาด)</div>
            )}
            <div className="tabs improve-tabs">
              {([["name", `เปลี่ยนชื่อ ${diff.name.length}`], ["help", `คำอธิบายใหม่ ${diff.help.length}`], ["ex", `เพิ่มตัวอย่าง ${diff.ex.length}`],
                ["group", `ย้ายหมวด ${diff.group.length}`], ["merge", `รวมปุ่มซ้ำ ${diff.merge.length}`], ["del", `เอาออก ${diff.del.length}`]] as [Tab, string][])
                .map(([k, t]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{t}</button>)}
            </div>
            <div className="improve-list">
              {tab === "name" && diff.name.map(([o, c]) => <div key={c.id} className="improve-chg"><span className="was">{o.name}</span> → <span className="now">{c.name}</span></div>)}
              {tab === "help" && diff.help.map(([o, c]) => (
                <div key={c.id} className="improve-chg"><b>{c.name}</b>
                  <div className="was">{o.help || "(ไม่มีคำอธิบาย)"}</div><div className="now">{c.help}</div></div>
              ))}
              {tab === "ex" && diff.ex.map(([c, added]) => (
                <div key={c.id} className="improve-chg"><b>{c.name}</b>
                  {added.map((x) => <div key={x.label} className="improve-ex"><span className="muted small">{x.label}:</span> <pre>{x.example}</pre></div>)}</div>
              ))}
              {tab === "group" && diff.group.map(([o, c]) => <div key={c.id} className="improve-chg"><b>{c.name}</b>: <span className="was">{o.group || "ทั่วไป"}</span> → <span className="now">{c.group}</span></div>)}
              {tab === "merge" && removalList(diff.merge)}
              {tab === "del" && removalList(diff.del)}
              {((tab === "name" && !diff.name.length) || (tab === "help" && !diff.help.length) || (tab === "ex" && !diff.ex.length)
                || (tab === "group" && !diff.group.length) || (tab === "merge" && !diff.merge.length) || (tab === "del" && !diff.del.length))
                && <div className="muted small">ไม่มี</div>}
            </div>
            <div className="row-btns end">
              <button onClick={() => { remember(null); onClose(); }}>ไม่ใช้ผลนี้</button>
              {res.better && <button className="primary" onClick={apply}>ใช้ผลนี้กับแผง</button>}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
