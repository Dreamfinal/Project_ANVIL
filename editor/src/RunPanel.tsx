import { useState } from "react";
import { api, type ReadCheck, type ResultItem, type RunStatus } from "./api";

type Props = { run: RunStatus; portLabel: (key: string) => string; onCancel: () => void; onClose: () => void };

const STATE: Record<RunStatus["state"], string> = {
  running: "กำลังรัน", waiting: "รอที่เกต", finished: "เสร็จแล้ว", cancelled: "ยกเลิกแล้ว",
};

export default function RunPanel({ run, portLabel, onCancel, onClose }: Props) {
  const [results, setResults] = useState<ResultItem[] | null>(null);
  const [checks, setChecks] = useState<ReadCheck[]>([]);
  const errors = run.errors ?? [];
  const open = async () => {
    const [r, c] = await Promise.all([api.runResults(run.run_id), api.readChecks(run.run_id).catch(() => [])]);
    setChecks(c); setResults(r);
  };
  const j = run.jobs;
  const total = Object.values(j).reduce((a, n) => a + (n ?? 0), 0);
  const done = j.DONE ?? 0;
  const bad = (j.FAILED ?? 0) + (j.DEAD ?? 0);
  const pct = total ? Math.round(((done + bad + (j.CANCELLED ?? 0)) / total) * 100) : 0;

  return (
    <div className={`run-panel ${run.state}`}>
      <div className="run-line">
        <b>{STATE[run.state]}</b>
        <span className="muted small">{run.run_id} · ใส่ของ {run.inputs} ซอง</span>
        <div className="bar"><div style={{ width: `${pct}%` }} /></div>
        <span>งานเสร็จ {done}/{total}</span>
        {(j.READY ?? 0) > 0 && <span className="muted">รอ {j.READY}</span>}
        {(j.CLAIMED ?? 0) > 0 && <span className="busy-text">กำลังทำ {j.CLAIMED}</span>}
        {bad > 0 && <span className="lv-error">พัง {bad}</span>}
        {run.dropped > 0 && <span className="lv-warning" title="ซองที่วนเกินเพดานรอบ">ทิ้งเพราะวนเกิน {run.dropped}</span>}
        {run.waiting_joins > 0 && <span className="muted" title="กล่องที่ตั้งให้รอครบยังรอของอีกฝั่ง">รอรวม {run.waiting_joins}</span>}
        <span>ผลลัพธ์ <b>{run.results}</b></span>
        <span className="grow" />
        <button onClick={open} disabled={run.results === 0 && errors.length === 0 &&
          !Object.values(run.boxes).some((b) => b.READ_FAILS)}>ดูผลลัพธ์</button>
        {run.state === "waiting" && <span className="muted small" title="ไม่มีงานให้ทำตอนนี้ แต่มีเกตถือของรออยู่ (Buffer ยังไม่ครบ วาล์วปิด AND รออีกขา หรือกำลังจับเวลา)">ดูไฟแดงบนผัง</span>}
        {(run.state === "running" || run.state === "waiting") && <button className="danger" onClick={onCancel}>ยกเลิกรอบ</button>}
        <button onClick={onClose} title="ซ่อนตัวเลขสดบนผัง">ปิด</button>
      </div>

      {results && (
        <div className="modal-back" onClick={() => setResults(null)}>
          <div className="modal wide" onClick={(e) => e.stopPropagation()}>
            <h3>ผลลัพธ์ ({results.length})</h3>
            <div className="results">
              {checks.length > 0 && (
                <div className="result read-checks">
                  <b className="small">ใบยืนยันการอ่าน AGENTS.md</b>
                  {checks.map((c) => (
                    <div key={c.box} className="small">
                      <span className={c.wrong ? "lv-warning" : "lv-ok"}>{c.wrong ? "⚠" : "✓"}</span> {c.label}: อ่านครบ {c.passed} งาน
                      {c.wrong > 0 && <> · ไม่ตรง {c.wrong} ครั้ง (ทำใหม่ให้แล้ว)</>}
                      {c.last_wrong && <div className="muted">ล่าสุด: {c.last_wrong}</div>}
                    </div>
                  ))}
                </div>
              )}
              {errors.map((e, i) => (
                <div key={i} className="result run-error small">
                  <b className="lv-error">พัง</b> {e.label}
                  <pre>{e.error}</pre>
                </div>
              ))}
              {results.map((r) => (
                <div key={r.packet} className="result">
                  <div className="muted small">ออกที่ {portLabel(r.port)} · เรื่อง {r.trace.slice(-6)}</div>
                  {r.data != null && <pre>{JSON.stringify(r.data, null, 1)}</pre>}
                  {r.items.map((it) => (
                    <a key={it.sha256} href={`/api/blobs/${it.sha256}`} download={it.name}>{it.name} ({Math.ceil(it.size / 1024)} KB)</a>
                  ))}
                </div>
              ))}
            </div>
            <div className="row-btns end"><button onClick={() => setResults(null)}>ปิด</button></div>
          </div>
        </div>
      )}
    </div>
  );
}
