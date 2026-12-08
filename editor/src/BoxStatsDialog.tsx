/** ⏱ 🪙 ★ of one box, run by run (phase 7 item 77, owner 14 Nov 2026: "เวลาเฉลี่ย / token ตรงแถบล่างนั่นอะ ควรกดเข้าไปดู
 *  ได้ว่าแต่ละรอบใช้เท่าไหร่ และสามารถกดล้างได้"): opened from the numbers on the box's bottom line. Each run is a row
 *  (open it for its jobs one by one); a run or all of them can be cleared, and what was cleared brought back.
 *  Clearing takes only the numbers away: the pieces and the runs stay. Server: queue.box_rounds / clear_box_stats */
import { Fragment, useCallback, useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api, type BoxRound } from "./api";
import { scoreText, secText, tokText } from "./model";

const when = (iso: string | null) => {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};
const dash = <span className="muted">–</span>;
const STATUS: Record<string, string> = { FAILED: "พัง", DEAD: "พัง", CANCELLED: "ยกเลิก", READY: "รอ", CLAIMED: "กำลังทำ", HELD: "พักไว้" };

export default function BoxStatsDialog({ flow, box, label, qc, canClear, onClose, onChanged }: {
  flow: string; box: string; label: string; qc: boolean; canClear: boolean; onClose: () => void; onChanged: () => void;
}) {
  const [runs, setRuns] = useState<BoxRound[] | null>(null);
  const [cleared, setCleared] = useState(0);
  const [removed, setRemoved] = useState(0);
  const [err, setErr] = useState("");
  const [open, setOpen] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const load = useCallback(() => {
    api.boxRounds(flow, box).then((r) => { setRuns(r.runs); setCleared(r.cleared); setRemoved(r.removed ?? 0); setErr(""); })
      .catch((e) => setErr((e as Error).message));
  }, [flow, box]);
  useEffect(load, [load]);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [onClose]);

  /** clear one run, every run ({all: true}), bring back what was cleared, or delete it for good */
  const act = async (what: { run_id: string } | { all: true } | "restore" | "purge") => {
    setBusy(true);
    try {
      if (what === "restore") await api.restoreBoxStats(flow, box);
      else if (what === "purge") {
        const r = await api.purgeBoxStats(flow, box);
        if (r.left) setErr(`ลบถาวรไป ${r.deleted} งาน · เหลือ ${r.left} งานที่อยู่ในรอบที่ยังวิ่ง ลบได้หลังรอบนั้นจบ`);
      } else await api.clearBoxStats(flow, box, what);
      load(); onChanged();
    }
    catch (e) { setErr((e as Error).message); }
    finally { setBusy(false); }
  };
  const clearRun = (r: BoxRound) => {
    if (window.confirm(`ล้างตัวเลขของรอบที่ ${r.n ?? "?"} (${r.jobs} งาน) ออกจากค่าเฉลี่ยของกล่องนี้?\nชิ้นงานยังอยู่ครบ ล้างแค่เวลา / token / คะแนน`)) act({ run_id: r.run_id });
  };
  const clearAll = () => {
    if (window.confirm(`ล้างตัวเลขทุกรอบของกล่อง "${label}"?\nแถบล่างของกล่องจะเริ่มนับใหม่จากรอบถัดไป · ชิ้นงานยังอยู่ครบ · เอาคืนได้ทีหลัง`)) act({ all: true });
  };
  const purge = () => {
    if (window.confirm(`ลบถาวร ${cleared} งานที่ล้างไปแล้วของกล่อง "${label}"?\nลบออกจากฐานข้อมูลเลย เอาคืนไม่ได้อีก · ชิ้นงานยังอยู่ครบ แต่จะไม่รู้แล้วว่ามาจากงานไหน`)) act("purge");
  };

  const score = (r: { score: number | null; given: number | null }) => (qc ? r.given : r.score);
  const all = runs ?? [];
  const sumJobs = all.reduce((a, r) => a + r.jobs, 0);
  const sumTok = all.reduce((a, r) => a + (r.tokens_sum ?? 0), 0);
  const sumSec = all.reduce((a, r) => a + (r.seconds_sum ?? 0), 0);

  return createPortal(
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide box-stats" onClick={(e) => e.stopPropagation()}>
        <button className="icon-btn mem-close" onClick={onClose} aria-label="ปิด">✕</button>
        <h3>⏱ 🪙 ★ แต่ละรอบ · {label}</h3>
        <div className="muted small">ตัวเลขต่องานของกล่องนี้ในแต่ละรอบรัน (ใหม่สุดอยู่บน) · กดที่แถวเพื่อดูทีละงาน
          {qc ? " · ★ = คะแนนที่กล่อง QC นี้ให้" : " · ★ = คะแนนที่กล่อง QC ถัดไปให้งานของกล่องนี้"}</div>
        {err && <div className="error small">{err}</div>}
        {removed > 0 && (
          <div className="box-stats-note small">🗑 ไม่นับเวลา / token ของ {removed} งานแล้ว เพราะชิ้นงานของงานพวกนั้นถูกลบออกจากกล่อง
            (ลบของที่คา) · ตัวเลขนี้ถูกเอาออกไปตั้งแต่ตอนลบ จึงไม่มีให้ล้างอีก{all.some((r) => score(r) != null) ? " · คะแนนที่ QC ให้ไว้ยังนับอยู่ ล้างได้" : ""}</div>
        )}
        {runs == null && !err ? <div className="muted">กำลังโหลด…</div> : all.length === 0 ? (
          <div className="box-stats-empty muted">ยังไม่มีตัวเลขให้ดู{cleared ? " (ล้างไปแล้ว)" : ""}</div>
        ) : (
          <table className="box-stats-table">
            <thead>
              <tr><th>รอบ</th><th>งาน</th><th>⏱ เฉลี่ย</th><th>🪙 เฉลี่ย</th><th>🪙 รวม</th><th>★</th>{canClear && <th />}</tr>
            </thead>
            <tbody>
              {all.map((r) => {
                const sc = score(r);
                const isOpen = open === r.run_id;
                return (
                  <Fragment key={r.run_id}>
                    <tr className={`box-stats-run${isOpen ? " open" : ""}`} onClick={() => setOpen(isOpen ? null : r.run_id)}
                      title={isOpen ? "กดเพื่อหุบ" : "กดเพื่อดูทีละงาน"}>
                      <td><span className="caret">{isOpen ? "▾" : "▸"}</span> <b>รอบที่ {r.n ?? "?"}</b> <span className="muted">{when(r.at)}</span></td>
                      <td>{r.jobs}</td>
                      <td>{r.seconds != null ? secText(r.seconds) : dash}</td>
                      <td>{r.tokens != null ? tokText(r.tokens) : dash}</td>
                      <td>{r.tokens_sum != null ? tokText(r.tokens_sum) : dash}</td>
                      <td>{sc != null ? scoreText(sc) : dash}</td>
                      {canClear && (
                        <td onClick={(e) => e.stopPropagation()}>
                          <button className="small" disabled={busy} onClick={() => clearRun(r)} title="ล้างตัวเลขของรอบนี้">ล้าง</button>
                        </td>
                      )}
                    </tr>
                    {r.wasted && r.wasted.tries > 0 && (
                      <tr className="box-stats-sub lost" title="เวลาเครื่อง = เวลาของทุกครั้งที่ไม่ผ่านบวกกัน งานที่ทำพร้อมกันนับแยกกัน จึงยาวกว่าเวลาที่รอจริง · token คือที่ใช้ไปจริงกับครั้งที่ไม่ผ่าน (ไม่รวมในตัวเลขด้านบน)"><td colSpan={canClear ? 7 : 6}>
                        ✗ ทำไม่ผ่านแล้วลองใหม่ {r.wasted.tries} ครั้ง · เวลาเครื่องรวมทุกครั้ง {secText(r.wasted.seconds)}{r.wasted.tokens > 0 ? ` · ใช้ไป ${tokText(r.wasted.tokens)} token` : ""}
                      </td></tr>
                    )}
                    {isOpen && r.list.map((j, i) => {
                      const s2 = score(j);
                      return (
                        <tr key={j.id} className="box-stats-job">
                          <td>งานที่ {r.list.length - i + r.more} <span className="muted">{when(j.at)}</span>
                            {j.status !== "DONE" && <span className="muted"> · {STATUS[j.status] ?? j.status}</span>}</td>
                          <td />
                          <td>{j.seconds != null ? secText(j.seconds) : dash}</td>
                          <td>{j.tokens ? tokText(j.tokens) : dash}</td>
                          <td />
                          <td>{s2 != null ? scoreText(s2) : dash}</td>
                          {canClear && <td />}
                        </tr>
                      );
                    })}
                    {isOpen && r.more > 0 && (
                      <tr className="box-stats-job"><td colSpan={canClear ? 7 : 6} className="muted">…และงานเก่ากว่านี้อีก {r.more} งาน</td></tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
            {all.length > 1 && (
              <tfoot>
                <tr><td>ทุกรอบ ({all.length})</td><td>{sumJobs}</td><td>{sumJobs ? secText(sumSec / sumJobs) : dash}</td>
                  <td />
                  <td>{sumTok ? tokText(sumTok) : dash}</td><td />{canClear && <td />}</tr>
              </tfoot>
            )}
          </table>
        )}
        <div className="box-stats-foot">
          <span className="muted small">ล้างแค่ตัวเลข · ชิ้นงานและรอบรันยังอยู่ครบ · งานที่ยังทำอยู่ไม่ถูกล้าง</span>
          <span className="grow" />
          {canClear && cleared > 0 && (
            <button disabled={busy} onClick={() => act("restore")} title="เอาตัวเลขที่ล้างไปกลับมานับอีก">↺ เอาที่ล้างคืน ({cleared} งาน)</button>
          )}
          {canClear && cleared > 0 && (
            <button className="danger" disabled={busy} onClick={purge} title="ลบงานที่ล้างไปแล้วออกจากฐานข้อมูล เอาคืนไม่ได้">🗑 ลบถาวร</button>
          )}
          {canClear && all.length > 0 && <button className="danger" disabled={busy} onClick={clearAll}>🧹 ล้างทุกรอบ</button>}
        </div>
      </div>
    </div>,
    document.body,
  );
}
