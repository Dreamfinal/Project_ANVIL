import { useEffect, useMemo, useState } from "react";
import { projectsApi, type EditEntry, type EditPoint } from "../api";

const stamp = (iso: string) => {
  const d = new Date(iso);
  const time = d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" });
  return d.toDateString() === new Date().toDateString() ? `วันนี้ ${time}` : `${d.toLocaleDateString("th-TH", { day: "numeric", month: "short" })} ${time}`;
};
const clock = (iso: string) => new Date(iso).toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" });

type Row = { k: "point"; at: string; p: EditPoint } | { k: "group"; at: string; first: string; who: string; items: EditEntry[] };
const SAME_SPELL = 10 * 60 * 1000;

/** newest first: what one person did in one stretch is one row, points in between split the stretches */
function rowsOf(entries: EditEntry[], points: EditPoint[]): Row[] {
  const all = [...entries.map((e) => ({ at: e.at, e, p: null as EditPoint | null })), ...points.map((p) => ({ at: p.at, e: null as EditEntry | null, p }))]
    .sort((a, b) => b.at.localeCompare(a.at));
  const rows: Row[] = [];
  for (const x of all) {
    if (x.p) { rows.push({ k: "point", at: x.at, p: x.p }); continue; }
    const last = rows[rows.length - 1];
    if (last?.k === "group" && last.who === x.e!.who && Date.parse(last.first) - Date.parse(x.at) < SAME_SPELL) {
      last.items.push(x.e!); last.first = x.at;
    } else rows.push({ k: "group", at: x.at, first: x.at, who: x.e!.who, items: [x.e!] });
  }
  return rows;
}

/** "ประวัติการแก้…" (phase 7 item 7): who changed what and when; the owner can take the flow back to a point.
 *  The flow as it is now is always kept first, so going back can be undone from this same list. */
export default function EditHistory({ project, canRestore, shared, beforeRestore, onRestored, onClose, say }: {
  project: string; canRestore: boolean; /** being edited together right now */ shared: boolean;
  /** what is on the board goes in first, so it is part of what "now" means */
  beforeRestore: () => Promise<unknown>;
  onRestored: (live: boolean) => void; onClose: () => void; say: (m: string) => void;
}) {
  const [data, setData] = useState<{ entries: EditEntry[]; points: EditPoint[] } | null>(null);
  const [err, setErr] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [asking, setAsking] = useState<{ p: EditPoint; changes: string[]; n: number } | null>(null);
  const [busy, setBusy] = useState(false);
  const load = () => projectsApi.edits(project).then(setData, (e) => setErr((e as Error).message));
  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [project]);
  const rows = useMemo(() => (data ? rowsOf(data.entries, data.points) : []), [data]);

  const ask = async (p: EditPoint) => {
    setBusy(true); setErr("");
    try {
      await beforeRestore();
      const r = await projectsApi.restore(project, p.id, true);
      if (!r.n) say("ผังตอนนี้เหมือนจุดนี้อยู่แล้ว ไม่มีอะไรต้องย้อน");
      else setAsking({ p, changes: r.changes, n: r.n });
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const go = async () => {
    if (!asking) return;
    setBusy(true); setErr("");
    try {
      const r = await projectsApi.restore(project, asking.p.id, false);
      say(`ย้อนผังไป ${stamp(asking.p.at)} แล้ว · เปลี่ยน ${r.n} อย่าง · ผังก่อนย้อนสำรองไว้แล้ว`);
      setAsking(null);
      onRestored(!!r.live);
      await load();
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal share-dialog edit-history" onClick={(e) => e.stopPropagation()}>
        <h3>ประวัติการแก้ · {project}</h3>
        {err && <div className="form-error">{err}</div>}
        {!data && !err && <div className="muted small">กำลังโหลด…</div>}
        {data && rows.length === 0 && <div className="muted small">ยังไม่มีประวัติ · เริ่มเก็บตั้งแต่การบันทึกครั้งต่อไป</div>}
        {asking && (
          <div className="share-card eh-ask">
            <b>ย้อนผังไป {stamp(asking.p.at)}?</b>
            <div className="small">จะเปลี่ยน {asking.n} อย่าง · ผังตอนนี้จะถูกสำรองไว้ก่อน กลับมาได้จากรายการนี้{shared ? " · ทุกคนที่เปิดผังนี้อยู่จะเห็นด้วย" : ""}</div>
            <ul className="small share-ul">{asking.changes.slice(0, 15).map((c, i) => <li key={i}>{c}</li>)}
              {asking.n > 15 && <li className="muted">และอีก {asking.n - 15} อย่าง</li>}</ul>
            <div className="row-btns end">
              <button onClick={() => setAsking(null)} disabled={busy}>ยกเลิก</button>
              <button className="primary" onClick={go} disabled={busy}>{busy ? "กำลังย้อน…" : "ย้อนผังไปตอนนี้"}</button>
            </div>
          </div>
        )}
        <div className="eh-list">
          {rows.map((r) => r.k === "point" ? (
            <div key={r.p.id} className="eh-point">
              <span>📌 <b>{stamp(r.at)}</b> <span className="muted small">{r.p.why_text}{r.p.by ? ` · ${r.p.by}` : ""} · {r.p.boxes} กล่อง · ท่อ {r.p.edges} เส้น</span></span>
              <span className="grow" />
              {canRestore && <button className="small" disabled={busy} onClick={() => ask(r.p)}>ย้อนผังไปตอนนี้</button>}
            </div>
          ) : (
            <div key={`${r.at}:${r.who}`} className="eh-group">
              <div className="eh-head" role="button" tabIndex={0} onClick={() => setOpen(open === r.at ? null : r.at)}
                onKeyDown={(e) => { if (e.key === "Enter") setOpen(open === r.at ? null : r.at); }}>
                <b>{r.who}</b>
                <span className="muted small">{clock(r.first) === clock(r.at) ? stamp(r.at) : `${stamp(r.first)}–${clock(r.at)}`}</span>
                <span className="small">{r.items.length === 1 ? r.items[0].text : `แก้ ${r.items.length} อย่าง`}</span>
                {r.items.length > 1 && <span className="muted small">{open === r.at ? "▾" : "▸"}</span>}
              </div>
              {open === r.at && r.items.length > 1 && <ul className="small share-ul">{r.items.map((e) => <li key={e.id}>{e.text}{e.n > 1 ? <span className="muted"> ({e.n} ครั้ง)</span> : null} <span className="muted">{clock(e.at)}</span></li>)}</ul>}
            </div>
          ))}
        </div>
        <div className="row-btns end"><button onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}
