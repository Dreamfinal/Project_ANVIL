import { useEffect, useState } from "react";
import { importsApi, type ImportRecord } from "./state";

const when = (iso: string) => new Date(iso).toLocaleString("th-TH", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });

/** "ประวัติการนำเข้า…" (phase 6): every time work from the team overwrote this flow, and the way back */
export default function HistoryDialog({ project, onUndo, onClose }: {
  project: string; onUndo: (r: ImportRecord) => Promise<void>; onClose: () => void;
}) {
  const [list, setList] = useState<ImportRecord[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  useEffect(() => { importsApi.list(project).then(setList, (e) => setErr((e as Error).message)); }, [project]);
  const undo = async (r: ImportRecord) => {
    if (!window.confirm(`กลับไปเป็นผังก่อน${r.kind === "undo" ? "ย้อนกลับ" : `นำเข้างานของ ${r.by}`} (${when(r.at)})?\nANVIL สำรองผังตอนนี้ไว้ก่อน ย้อนกลับได้อีก`)) return;
    setBusy(r.id); setErr("");
    try { await onUndo(r); onClose(); } catch (e) { setErr((e as Error).message); }
    setBusy(null);
  };
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal share-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>ประวัติการนำเข้า · {project}</h3>
        {err && <div className="form-error">{err}</div>}
        {!list && !err && <div className="muted small">กำลังโหลด…</div>}
        {list && list.length === 0 && <div className="muted small">ยังไม่เคยนำเข้างานจากทีมในผังนี้</div>}
        {list?.map((r) => (
          <div key={r.id} className="share-card">
            <div className="row-btns" style={{ marginTop: 0, alignItems: "center" }}>
              <b>{r.kind === "undo" ? "↶ ย้อนกลับ" : `📥 งานของ ${r.by || "ทีม"}`}</b>
              <span className="muted small">{when(r.at)}</span>
              <span className="grow" />
              <button disabled={!!busy} onClick={() => undo(r)} title="ใช้ผังที่สำรองไว้ก่อนครั้งนี้">
                {busy === r.id ? "กำลังย้อน…" : "↶ กลับไปเป็นก่อนครั้งนี้"}</button>
            </div>
            {r.note && <div className="small pre">💬 {r.note}</div>}
            {r.changes.length > 0 && <ul className="small share-ul">{r.changes.slice(0, 12).map((c, i) => <li key={i}>{c}</li>)}
              {r.changes.length > 12 && <li className="muted">และอีก {r.changes.length - 12} อย่าง</li>}</ul>}
          </div>
        ))}
        <div className="row-btns end"><button onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}
