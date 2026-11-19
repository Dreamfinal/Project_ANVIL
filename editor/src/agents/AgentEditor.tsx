import { useEffect, useState } from "react";
import { AttachPanel } from "../Inspector";
import type { Executor } from "../types";
import { NO_CATEGORY, type AgentLibrary } from "./useLibrary";

/** Edit an Agent of the library: its name, group, units, and all its work settings. Every box that holds
 *  it changes with it (all units are the same Agent). */
export default function AgentEditor({ id, library, lock, lockedBy, onClose }: {
  id: string; library: AgentLibrary; lock: string | null;
  /** editing together (phase 7 item 6): someone else is working on this Agent; the page shows why, read only */
  lockedBy?: React.ReactNode; onClose: () => void;
}) {
  // the list has no settings (phase 7 item 178): this Agent's are asked for when the page opens
  const [lost, setLost] = useState(false);
  const { loadFull } = library;
  useEffect(() => {
    let alive = true;
    setLost(false);
    loadFull([id]).then((m) => { if (alive) setLost(!m.has(id)); });
    return () => { alive = false; };
  }, [id, loadFull]);
  const a = library.lib?.find((x) => x.id === id);
  const whole = library.full.get(id);
  if (!a) return null;
  if (!whole) {
    return (
      <div className="modal-back" onClick={onClose}>
        <div className="modal agent-editor" onClick={(e) => e.stopPropagation()}>
          <h3>แก้ Agent</h3>
          <div className="muted">{lost ? `อ่านค่าของ "${a.name}" จากคลังไม่ได้ (ต่อ Server ไม่ได้ หรือ Agent ถูกลบไปแล้ว) ปิดแล้วเปิดใหม่อีกครั้ง` : `กำลังโหลด "${a.name}"…`}</div>
          <div className="row-btns end"><button className="primary" onClick={onClose}>ปิด</button></div>
        </div>
      </div>
    );
  }
  const left = library.remaining(a);
  const used = Object.entries(library.usedIn(a.id));
  const categories = [...new Set((library.lib ?? []).map((x) => x.category).filter(Boolean))];
  const setDef = (patch: Partial<Executor>) => {
    const cur = library.full.get(id)?.def ?? whole.def;
    library.update(id, { def: { ...cur, ...patch } });
  };
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal agent-editor" onClick={(e) => e.stopPropagation()}>
        <h3>แก้ Agent</h3>
        {lockedBy}
        <fieldset className="live-fs" disabled={!!lockedBy}>
        <div className="two-col">
          <label>ชื่อ<input value={a.name} onChange={(e) => library.update(id, { name: e.target.value })} /></label>
          <label>หมวด<input list="agent-cats" value={a.category} placeholder={NO_CATEGORY}
            onChange={(e) => library.update(id, { category: e.target.value })} /></label>
          <label>จำนวนตัว<input type="number" min={Math.max(1, a.total - left)} value={a.total}
            onChange={(e) => { const n = parseInt(e.target.value, 10); if (n >= Math.max(1, a.total - left)) library.update(id, { total: n }); }} /></label>
          <div className="small muted">เหลือ {left} จาก {a.total} ตัว
            {used.length > 0 && <> · ใช้อยู่: {used.map(([f, n]) => `${f} ${n} กล่อง`).join(", ")}</>}</div>
        </div>
        <datalist id="agent-cats">{categories.map((c) => <option key={c} value={c} />)}</datalist>
        <div className="muted small">แก้ที่นี่ = แก้ Agent ตัวนี้ ทุกกล่องที่ใช้เปลี่ยนตาม (ผังอื่นได้ค่าใหม่ตอนเผยแพร่) · อยากได้ตัวที่ต่างออกไป กด ⧉ copy agent ในคลัง</div>
        <AttachPanel ex={whole.def} setEx={setDef} kindsOnly
          box={{ label: a.name, requires: [], lock,
            setPanel: (panel) => { const { panel: _p, ...rest } = library.full.get(id)?.def ?? whole.def; library.update(id, { def: panel ? { ...rest, panel } : rest }); } }} />
        </fieldset>
        <div className="row-btns end"><button className="primary" onClick={onClose}>เสร็จ</button></div>
      </div>
    </div>
  );
}
