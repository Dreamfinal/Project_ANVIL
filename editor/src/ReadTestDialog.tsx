import { useEffect, useRef, useState } from "react";
import { AiSelects, aiBody, RUN_AI_PICK, useAiPick } from "./AiPick";
import { api, type ReadTestView } from "./api";
import { estPct } from "./CrewView";
import { agentsMdInfo } from "./model";
import StartWorker, { ensureLocalWorker } from "./StartWorker";
import { TEAM } from "./team/mode";
import { wakeMachine } from "./team/member";
import type { Executor } from "./types";

type Props = { box: { label: string; executor: Executor; requires: string[] }; onClose: () => void };

const PICK = "anvil.readtest.ai"; // the AI last picked for a read test (none yet: the run dialog's)
const QUIET_WARN = 180; // seconds without a new step before the window says it may be stuck
const clock = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const mins = (s: number) => (s < 60 ? `${Math.round(s)} วินาที` : `${Math.round(s / 60)} นาที`);

/** Read check, layer 4: the agent reads AGENTS.md and summarises every heading in one line and how it
 * would work, without doing the real job, so a person can compare it with the file before using the box.
 * Owner 12 Nov 2026: the AI is picked first ("ฉันเลือกโมเดลไม่ได้เหรอ"), the wait says how long and whether it is
 * stuck ("ไม่รู้เลยว่าต้องรอไปอีกนานแค่ไหน และมันค้างหรือเปล่า"), and members can use it on their own machine. */
export default function ReadTestDialog({ box, onClose }: Props) {
  const pick = useAiPick(PICK, true, RUN_AI_PICK);
  const [runId, setRunId] = useState<string | null>(null);
  const [view, setView] = useState<ReadTestView | null>(null);
  const [seenAt, setSeenAt] = useState(0); // when the view came, for a clock that moves between polls
  const [, setNow] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [aiUsed, setAiUsed] = useState("");
  const heads = agentsMdInfo(box.executor.agents_md ?? "").headings;
  const finished = view?.state === "finished" || view?.state === "cancelled";
  const alive = useRef(true);
  const timer = useRef(0);
  useEffect(() => { alive.current = true; return () => { alive.current = false; window.clearTimeout(timer.current); }; }, []);
  useEffect(() => {
    if (!runId || finished) return;
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, [runId, finished]);

  const watch = (id: string) => {
    const tick = async () => {
      if (!alive.current) return;
      try {
        const v = await api.readTestView(id);
        if (!alive.current) return;
        setView(v);
        setSeenAt(Date.now());
        if (v.state === "finished" || v.state === "cancelled") return;
      } catch { /* server blip: try again */ }
      timer.current = window.setTimeout(tick, 2000);
    };
    tick();
  };

  const start = async () => {
    setError(null);
    setView(null);
    try {
      if (TEAM) wakeMachine(); // the member's receiving machine opens by itself (if it is off)
      else await ensureLocalWorker(); // this PC's AI tool reads it, no trip to the machines tab
      setAiUsed(pick.label());
      const { run_id } = await api.readTest(box, aiBody(pick.ai));
      if (!alive.current) return;
      setRunId(run_id);
      watch(run_id);
    } catch (e) {
      setError((e as Error).message);
    }
  };
  const cancel = () => { if (runId && !finished) api.readTestCancel(runId).catch(() => {}); };
  const close = () => { cancel(); onClose(); };
  /** stuck or failed: throw this one away and test again with the same AI */
  const again = () => { cancel(); window.clearTimeout(timer.current); setRunId(null); setView(null); void start(); };
  const back = () => { setRunId(null); setView(null); setError(null); };

  const s = view?.session;
  const extra = seenAt ? (Date.now() - seenAt) / 1000 : 0;
  const secs = s ? s.s + extra : 0;
  const avg = view?.avg ?? undefined;
  const pct = s ? estPct(secs, avg, s.p?.steps ?? 0) : 0;
  const quiet = s?.p?.quiet != null ? s.p.quiet + (s.p.age ?? 0) + extra : null;
  const stuck = quiet != null && quiet >= QUIET_WARN;
  const provider = pick.ai.provider === "claude" ? "Claude" : "Codex";

  return (
    <div className="modal-back" onClick={() => { if (!runId || finished) close(); }}>
      <div className="modal wide read-test" onClick={(e) => e.stopPropagation()}>
        <h3>ทดสอบอ่าน · {box.label}</h3>
        {/* plain words (owner 11 Nov 2026: "คำอธิบายปุ่มนี้ควรเขียนให้เข้าใจง่าย") */}
        <div className="small read-test-how">
          <b>ใช้เช็กว่า Agent เข้าใจคำสั่งที่คุณเขียนถูกไหม ก่อนให้ทำงานจริง</b>
          <ol>
            <li>AI ที่คุณเลือกอ่าน AGENTS.md ของกล่องนี้ (ฉบับที่ใช้จริง รวมค่าจากแผงควบคุมแล้ว)</li>
            <li>สรุปทุกหัวข้อ หัวข้อละ 1 บรรทัด แล้วบอกว่าจะทำงานอย่างไร</li>
            <li>คุณอ่านเทียบสองฝั่งด้านล่าง ถ้าหัวข้อไหนหายหรือเข้าใจผิด ให้แก้ AGENTS.md ตรงนั้น</li>
          </ol>
          <div className="muted">ไม่ได้ทำงานจริง ไม่มีของไหลในผัง · ใช้โควตา AI 1 ครั้งต่อการกด
            {TEAM && <> · <b>ทำบนเครื่องรับงานของคุณ ใช้โควตา {provider} ของคุณ</b></>}</div>
        </div>

        {!runId && (
          <div className="rt-pick">
            <div className="field-head"><span>AI ที่ใช้ทดสอบ</span></div>
            <AiSelects pick={pick} claudeLocked={!TEAM} />
            <div className="hint">เลือกให้ตรงกับ AI ที่จะใช้ตอนกด ▶ รัน ผลทดสอบจะได้ตรงกับงานจริง · รุ่นต่างกันอาจเข้าใจคำสั่งต่างกัน</div>
            {error && <div className="form-error">ทดสอบอ่านไม่สำเร็จ: {error}</div>}
            <div className="row-btns end">
              <button onClick={close}>ยกเลิก</button>
              <button className="primary" disabled={!pick.models} onClick={start}>เริ่มทดสอบ</button>
            </div>
          </div>
        )}

        {runId && !finished && (
          <div className={`rt-progress ${stuck ? "stuck" : ""}`}>
            <div className="rt-ai muted small">🤖 {aiUsed}{view && view.tries > 1 ? ` · ครั้งที่ ${view.tries} จาก ${view.max_tries} (ครั้งก่อนไม่สำเร็จ ระบบลองใหม่ให้)` : ""}</div>
            {!view && <div>กำลังส่งงาน…</div>}
            {view?.status === "READY" && (
              <div className={view.waiting?.startsWith("รอเครื่องหยิบงาน") ? "" : "lv-warning"}>
                ⏳ {view.waiting ?? "รอเครื่องหยิบงาน"} {!TEAM && <StartWorker note={false} />}
              </div>
            )}
            {s && (
              <>
                <div className="rt-line">
                  <span>🖥 {s.name}{s.p?.model || s.p?.effort ? ` · ${s.p?.model ?? "ค่าประจำ"}${s.p?.effort ? ` · ${s.p.effort}` : ""}` : ""}</span>
                  <span>⏱ <b>{clock(secs)}</b>{avg ? <span className="muted"> · ปกติใช้ราว {clock(avg)}</span> : <span className="muted"> · ยังไม่มีเวลาเฉลี่ย ใช้ค่าประมาณ</span>}</span>
                </div>
                <div className="rt-bar" title={avg ? "ประมาณจากเวลาเฉลี่ยของการทดสอบอ่านครั้งก่อนๆ · ถึง 100% เมื่อเสร็จจริง" : "ยังไม่เคยมีการทดสอบอ่านที่จบ ใช้ค่าประมาณ · ถึง 100% เมื่อเสร็จจริง"}>
                  <span className="f" style={{ width: `${pct}%` }} /><span className="n">~{pct}%</span>
                </div>
                <div className="small">
                  {s.p ? <>{s.p.steps ? `ขั้นที่ ${s.p.steps} · ` : ""}ล่าสุด: {s.p.last ?? "เริ่มงาน"}
                    {quiet != null && !stuck && <span className="muted"> · {mins(quiet)}ที่แล้ว</span>}</>
                    : <span className="muted">เครื่องรุ่นเก่ายังไม่ส่งรายละเอียด (ติดตั้งเครื่องรับงานใหม่แล้วจะเห็นขั้นตอน)</span>}
                </div>
                {avg && secs > avg * 1.5 && !stuck && <div className="muted small">นานกว่าปกติ แต่ AI ยังทำงานอยู่ (มีขั้นใหม่เรื่อยๆ)</div>}
                {stuck && (
                  <div className="worker-note warn">
                    เงียบมา {mins(quiet!)}แล้ว ไม่มีขั้นใหม่ อาจค้าง ·
                    <button className="small" onClick={again}>ลองใหม่</button> <button className="small" onClick={close}>ยกเลิก</button>
                  </div>
                )}
              </>
            )}
            <div className="row-btns end"><button onClick={close} title="ยกเลิกการทดสอบนี้">ยกเลิก</button></div>
          </div>
        )}

        {finished && view?.error && <div className="form-error">ทดสอบอ่านไม่สำเร็จ: {view.error}</div>}
        {finished && (view?.rolls.length ?? 0) > 0 && (
          <div className="muted small">ทดสอบด้วย AGENTS.md ที่ใช้จริง (จากแผงควบคุม) · ผลทอยปุ่มสุ่มครั้งนี้: {view!.rolls.join(" · ")}</div>
        )}
        {finished && <div className="muted small">🤖 {aiUsed}</div>}

        <div className="read-test-cols">
          <div>
            <div className="field-head"><span>หัวข้อที่คุณเขียน ({heads.length})</span></div>
            {heads.length ? <ol className="small">{heads.map((h, i) => <li key={i}>{h}</li>)}</ol>
              : <div className="muted small">ไฟล์นี้ไม่มีหัวข้อ (บรรทัดที่ขึ้นต้นด้วย #)</div>}
          </div>
          <div>
            <div className="field-head"><span>สิ่งที่ Agent เข้าใจ</span></div>
            {view?.summary != null ? <pre className="read-test-summary">{view.summary}</pre>
              : <div className="muted small">{finished ? "—" : runId ? "รอผล… (ดูความคืบหน้าด้านบน)" : "กด เริ่มทดสอบ แล้วผลจะขึ้นตรงนี้"}</div>}
          </div>
        </div>
        {finished && (
          <div className="row-btns end">
            <button onClick={back}>ทดสอบใหม่</button>
            <button className="primary" onClick={onClose}>ปิด</button>
          </div>
        )}
      </div>
    </div>
  );
}
