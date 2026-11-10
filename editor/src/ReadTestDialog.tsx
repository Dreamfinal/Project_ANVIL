import { useEffect, useState } from "react";
import { api, type RunStatus } from "./api";
import { agentsMdInfo } from "./model";
import StartWorker, { ensureLocalWorker } from "./StartWorker";
import type { Executor } from "./types";

type Props = { box: { label: string; executor: Executor; requires: string[] }; onClose: () => void };

/** Read check, layer 4: the agent reads AGENTS.md and summarises every heading in one line and how it
 * would work, without doing the real job, so a person can compare it with the file before using the box. */
export default function ReadTestDialog({ box, onClose }: Props) {
  const [runId, setRunId] = useState<string | null>(null);
  const [st, setSt] = useState<RunStatus | null>(null);
  const [summary, setSummary] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [noMachine, setNoMachine] = useState(false);
  const [rolls, setRolls] = useState<string[]>([]);
  const provider = box.executor.provider ?? "codex";
  const heads = agentsMdInfo(box.executor.agents_md ?? "").headings;
  const finished = summary !== null || error !== null;

  useEffect(() => {
    let alive = true;
    let timer = 0;
    (async () => {
      try {
        if (provider === "codex") await ensureLocalWorker(); // the Codex of this PC reads it, no trip to the machines tab
        const w = await api.workers();
        if (alive) setNoMachine(!w.workers.some((x) => x.online && x.tags.includes(provider)));
        const { run_id } = await api.readTest(box);
        if (!alive) return;
        setRunId(run_id);
        const tick = async () => {
          try {
            const s = await api.runStatus(run_id);
            if (!alive) return;
            setSt(s);
            if (s.state === "finished" || s.state === "cancelled") {
              const res = await api.runResults(run_id);
              // a box with a control panel: what its random controls rolled for this test (phase 4)
              api.runRolls(run_id).then((r) => {
                if (alive) setRolls(r.flatMap((b) => b.controls.map((c) => `${c.name} = ${Object.keys(c.counts)[0] ?? "—"}`)));
              }).catch(() => {});
              const item = res[0]?.items[0];
              if (item) setSummary(await api.text(item.sha256));
              else setError(s.errors?.[0]?.error ?? "Agent ไม่ได้เขียนสรุปออกมา");
              return;
            }
            const w2 = await api.workers();
            if (alive) setNoMachine(!w2.workers.some((x) => x.online && x.tags.includes(provider)));
          } catch { /* server blip: try again */ }
          if (alive) timer = window.setTimeout(tick, 2000);
        };
        tick();
      } catch (e) {
        if (alive) setError((e as Error).message);
      }
    })();
    return () => { alive = false; window.clearTimeout(timer); };
    // the dialog tests the AGENTS.md as it was when the button was pressed
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const close = () => {
    if (runId && !finished) api.cancelRun(runId).catch(() => {});
    onClose();
  };
  const busy = (st?.jobs.CLAIMED ?? 0) > 0;

  return (
    <div className="modal-back" onClick={close}>
      <div className="modal wide read-test" onClick={(e) => e.stopPropagation()}>
        <h3>ทดสอบอ่าน · {box.label}</h3>
        {/* plain words (owner 11 Nov 2026: "คำอธิบายปุ่มนี้ควรเขียนให้เข้าใจง่าย") */}
        <div className="small read-test-how">
          <b>ใช้เช็กว่า Agent เข้าใจคำสั่งที่คุณเขียนถูกไหม ก่อนให้ทำงานจริง</b>
          <ol>
            <li>{provider} อ่าน AGENTS.md ของกล่องนี้ (ฉบับที่ใช้จริง รวมค่าจากแผงควบคุมแล้ว)</li>
            <li>สรุปทุกหัวข้อ หัวข้อละ 1 บรรทัด แล้วบอกว่าจะทำงานอย่างไร</li>
            <li>คุณอ่านเทียบสองฝั่งด้านล่าง ถ้าหัวข้อไหนหายหรือเข้าใจผิด ให้แก้ AGENTS.md ตรงนั้น</li>
          </ol>
          <div className="muted">ไม่ได้ทำงานจริง ไม่มีของไหลในผัง · ใช้โควตา AI 1 ครั้งต่อการกด</div>
        </div>
        {!finished && (
          <div className={`worker-note ${noMachine ? "warn" : "ok"}`}>
            {noMachine
              ? <>ยังไม่มีเครื่องที่มี {provider} ออนไลน์ งานรอในคิวจนกว่าจะมีเครื่องมาหยิบ <StartWorker /></>
              : busy ? <>Agent กำลังอ่าน… (มักใช้เวลาไม่ถึง 1–2 นาที)</> : <>กำลังส่งงานให้ Agent…</>}
          </div>
        )}
        {error && <div className="form-error">ทดสอบอ่านไม่สำเร็จ: {error}</div>}
        {rolls.length > 0 && (
          <div className="muted small">ทดสอบด้วย AGENTS.md ที่ใช้จริง (จากแผงควบคุม) · ผลทอยปุ่มสุ่มครั้งนี้: {rolls.join(" · ")}</div>
        )}
        <div className="read-test-cols">
          <div>
            <div className="field-head"><span>หัวข้อที่คุณเขียน ({heads.length})</span></div>
            {heads.length ? <ol className="small">{heads.map((h, i) => <li key={i}>{h}</li>)}</ol>
              : <div className="muted small">ไฟล์นี้ไม่มีหัวข้อ (บรรทัดที่ขึ้นต้นด้วย #)</div>}
          </div>
          <div>
            <div className="field-head"><span>สิ่งที่ Agent เข้าใจ</span></div>
            {summary !== null ? <pre className="read-test-summary">{summary}</pre>
              : <div className="muted small">{error ? "—" : "รอผล…"}</div>}
          </div>
        </div>
        <div className="row-btns end">
          <button onClick={close}>{finished ? "ปิด" : "ยกเลิก"}</button>
        </div>
      </div>
    </div>
  );
}
