import { useEffect, useState } from "react";
import { api } from "./api";
import { every, ifNew } from "./poll";

/** Before an AI helper job the owner asked for on the screen ("ให้ AI วิเคราะห์", "ทดสอบอ่าน"): turn on the
 *  worker of this machine if it is off, so the Codex of this PC picks the job up without a trip to the
 *  machines tab. Never throws: if it cannot start, the job just waits and the dialog offers the button. */
export async function ensureLocalWorker(): Promise<void> {
  try {
    const w = await api.workers();
    if (!w.local.running) await api.localWorker("start");
  } catch { /* the dialog shows the button instead */ }
}

/** Where a job waits for a machine (analyse dialog, read test, run bar): what the worker of this machine is
 *  doing, and a button to turn it on when it is off. Checked again every few seconds. */
export default function StartWorker({ note = true }: { note?: boolean }) {
  const [st, setSt] = useState<{ running: boolean; busy: number; slots: number } | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => {
    let alive = true;
    const load = () => api.workers().then((w) => {
      if (!alive) return;
      const row = w.workers.find((x) => x.name === w.local.name);
      setSt(ifNew<typeof st>({ running: w.local.running, busy: row?.busy ?? 0, slots: w.local.slots || row?.slots || 0 }));
    }, () => {});
    load();
    const stop = every(load, 4000);
    return () => { alive = false; stop(); };
  }, []);
  if (!st) return null;
  if (st.running) {
    if (!note) return null;
    return <span className="muted small start-worker">
      {st.slots && st.busy >= st.slots
        ? "เครื่องนี้กำลังทำงานอื่นอยู่ งานนี้จะเริ่มทันทีที่งานก่อนหน้าเสร็จ"
        : "Worker เครื่องนี้เปิดอยู่ กำลังจะหยิบงานนี้"}
    </span>;
  }
  const start = async () => {
    setBusy(true);
    setErr("");
    try {
      await api.localWorker("start");
      setSt({ running: true, busy: 0, slots: 2 });
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  return (
    <span className="start-worker">
      <button className="primary" disabled={busy} onClick={start}>{busy ? "กำลังเปิด…" : "เปิด Worker เครื่องนี้"}</button>
      {err && <span className="form-error">{err}</span>}
    </span>
  );
}
