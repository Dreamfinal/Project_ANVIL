import { useEffect, useState } from "react";
import { AttachPanel } from "../Inspector";
import type { Executor } from "../types";
import { NO_CATEGORY, type AgentLibrary } from "./useLibrary";

/** Edit an Agent of the factory's library: its name, group, units, and all its work settings. Every box that holds
 *  it changes with it (all units are the same Agent). The pane beside the library's list (phase 7 item 203, owner 28
 *  Nov 2026 "ใช้แบบ Claude"): the next Agent is one press away (↑ ↓, or its row), nothing to save or close. */
export default function AgentEditor({ id, library, lock, lockedBy, onClose, onPrev, onNext }: {
  id: string; library: AgentLibrary; lock: string | null;
  /** editing together (phase 7 item 6): someone else is working on this Agent; the pane shows why, read only */
  lockedBy?: React.ReactNode; onClose: () => void;
  /** the Agent before / after this one in the list as it is shown (null: none) */
  onPrev: (() => void) | null; onNext: (() => void) | null;
}) {
  // the list has no settings (phase 7 item 178): this Agent's are asked for when the pane opens
  const [lost, setLost] = useState(false);
  const [saved, setSaved] = useState(false);
  const { loadFull } = library;
  useEffect(() => {
    let alive = true;
    setLost(false); setSaved(false);
    loadFull([id]).then((m) => { if (alive) setLost(!m.has(id)); });
    return () => { alive = false; };
  }, [id, loadFull]);
  const a = library.lib?.find((x) => x.id === id);
  const whole = library.full.get(id);
  const head = (
    <div className="pe-head">
      <b>แก้ Agent</b>
      <span className="grow" />
      <button className="icon-btn" title="ตัวก่อนหน้า (↑)" disabled={!onPrev} onClick={() => onPrev?.()}>↑</button>
      <button className="icon-btn" title="ตัวถัดไป (↓)" disabled={!onNext} onClick={() => onNext?.()}>↓</button>
      <button className="icon-btn" title="ปิดช่องแก้ (Esc)" onClick={onClose}>✕</button>
    </div>
  );
  if (!a) return <div className="agent-pane">{head}<div className="pe-body muted">Agent นี้ไม่อยู่ในคลังของโรงงานนี้แล้ว (มีคนลบ หรือเปลี่ยนโรงงาน)</div></div>;
  if (!whole) {
    return (
      <div className="agent-pane">{head}
        <div className="pe-body muted">{lost ? `อ่านค่าของ "${a.name}" จากคลังไม่ได้ (ต่อ Server ไม่ได้ หรือ Agent ถูกลบไปแล้ว) ปิดแล้วเปิดใหม่อีกครั้ง` : `กำลังโหลด "${a.name}"…`}</div>
      </div>
    );
  }
  const boxes = library.boxesOf.get(a.id) ?? [];
  const left = library.remaining(a);
  const categories = [...new Set((library.lib ?? []).map((x) => x.category).filter(Boolean))];
  const change = (patch: Parameters<AgentLibrary["update"]>[1]) => { library.update(id, patch); setSaved(true); };
  const setDef = (patch: Partial<Executor>) => {
    const cur = library.full.get(id)?.def ?? whole.def;
    change({ def: { ...cur, ...patch } });
  };
  return (
    <div className="agent-pane" onKeyDown={(e) => e.stopPropagation()}>
      {head}
      <div className="pe-body">
        {lockedBy}
        <fieldset className="live-fs" disabled={!!lockedBy}>
          <div className="two-col">
            <label>ชื่อ<input value={a.name} onChange={(e) => change({ name: e.target.value })} /></label>
            <label>หมวด<input list="agent-cats" value={a.category} placeholder={NO_CATEGORY}
              onChange={(e) => change({ category: e.target.value })} /></label>
            <label>จำนวนตัว<input type="number" min={Math.max(1, a.total - left)} value={a.total}
              onChange={(e) => { const n = parseInt(e.target.value, 10); if (n >= Math.max(1, a.total - left)) change({ total: n }); }} /></label>
            <div className="small muted">{boxes.length ? `ใช้ ${boxes.length} จาก ${a.total} ตัว · ${boxes.map((b) => b.label).join(", ")}` : `ว่าง ${a.total} ตัว`}
              {a.from && <> · คัดลอกมาจาก {a.from}</>}</div>
          </div>
          <datalist id="agent-cats">{categories.map((c) => <option key={c} value={c} />)}</datalist>
          <AttachPanel ex={whole.def} setEx={setDef} kindsOnly
            box={{ label: a.name, requires: [], lock,
              setPanel: (panel) => { const { panel: _p, ...rest } = library.full.get(id)?.def ?? whole.def; change({ def: panel ? { ...rest, panel } : rest }); } }} />
        </fieldset>
      </div>
      <div className="pe-foot small">
        <span className={saved ? "saved" : "muted"}>{saved ? "✓ บันทึกแล้ว · ทุกคนในโรงงานนี้เห็นแล้ว"
          : boxes.length ? `แก้แล้วกล่อง ${boxes.map((b) => b.label).join(", ")} เปลี่ยนตามทันที` : "พิมพ์แล้วบันทึกเอง · ทุกคนในโรงงานนี้เห็นทันที"}</span>
        <span className="grow" />
        <span className="muted"><kbd>↑</kbd><kbd>↓</kbd> เปลี่ยนตัว</span>
      </div>
    </div>
  );
}
