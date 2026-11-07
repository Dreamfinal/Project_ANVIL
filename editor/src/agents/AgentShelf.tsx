import { useMemo, useState } from "react";
import type { LibAgent } from "../api";
import { KIND_ICON, KIND_LABEL, KINDS, NO_CATEGORY, isKind, type AgentLibrary, type Kind } from "./useLibrary";

/** The Agent library on the left shelf: bullets to load into boxes (phase 3 section 10). A plain first
 *  version: the owner designs the real look. */
export default function AgentShelf({ library, flowName, onGrab, onEdit }: {
  library: AgentLibrary; flowName: string;
  onGrab: (e: React.PointerEvent, a: LibAgent) => void;
  onEdit: (id: string) => void;
}) {
  const { lib, remaining, usedIn, update, copy, remove, create } = library;
  const [closed, setClosed] = useState<Set<string>>(new Set());
  const [adding, setAdding] = useState(false);
  const [q, setQ] = useState("");
  const groups = useMemo(() => {
    const m = new Map<string, LibAgent[]>();
    for (const a of lib ?? []) {
      if (q && !a.name.toLowerCase().includes(q.toLowerCase())) continue;
      const c = a.category || NO_CATEGORY;
      if (!m.has(c)) m.set(c, []);
      m.get(c)!.push(a);
    }
    // the flow being edited first, then the others by name
    return [...m].sort(([a], [b]) => (a === flowName ? -1 : b === flowName ? 1 : a.localeCompare(b, "th")));
  }, [lib, q, flowName]);
  const toggle = (c: string) => setClosed((s) => { const n = new Set(s); if (n.has(c)) n.delete(c); else n.add(c); return n; });
  const make = async (kind: Kind) => {
    setAdding(false);
    const a = await create(kind, `${KIND_LABEL[kind]} ใหม่`);
    if (a) onEdit(a.id);
  };

  return (
    <div className="agent-shelf">
      <div className="palette-title shelf-head">
        <span>คลัง Agent</span>
        <button className="link" onClick={() => setAdding(!adding)} title="สร้าง Agent ใหม่ในหมวดของผังนี้">+ สร้าง</button>
      </div>
      {adding && (
        <div className="shelf-new">
          {KINDS.map((k) => <button key={k} onClick={() => make(k)}>{KIND_ICON[k]} {KIND_LABEL[k]}</button>)}
        </div>
      )}
      {(lib?.length ?? 0) > 6 && <input className="shelf-search" placeholder="ค้นหา Agent" value={q} onChange={(e) => setQ(e.target.value)} />}
      {lib === null && <div className="muted small">กำลังโหลดคลัง…</div>}
      {lib && lib.length === 0 && <div className="muted small">ยังไม่มี Agent · กด "+ สร้าง"</div>}
      <div className="muted small palette-tip">ลากไปวางที่กล่องงาน</div>
      {groups.map(([cat, list]) => (
        <div key={cat} className="shelf-cat">
          <div className="shelf-cat-head" onClick={() => toggle(cat)}>
            {closed.has(cat) ? "▸" : "▾"} {cat}{cat === flowName ? " (ผังนี้)" : ""} <span className="muted">{list.length}</span>
          </div>
          {!closed.has(cat) && list.map((a) => {
            const left = remaining(a);
            const kind = isKind(a.def.type) ? a.def.type : "agent";
            const where = Object.entries(usedIn(a.id)).map(([f, n]) => `${f} ${n} กล่อง`).join(", ");
            return (
              <div key={a.id} className={`agent-card${left <= 0 ? " empty" : ""}`}
                title={`${a.name} · ${KIND_LABEL[kind]}\nเหลือ ${left} จาก ${a.total} ตัว${where ? `\nใช้อยู่: ${where}` : ""}\n${left > 0 ? "ลากไปวางที่กล่องงาน" : "ใช้ครบแล้ว เพิ่มจำนวนก่อน"}`}
                onPointerDown={(e) => { if (left > 0 && e.button === 0 && !(e.target as HTMLElement).closest("button")) onGrab(e, a); }}>
                <span className="agent-icon">{KIND_ICON[kind]}</span>
                <span className="agent-name">{a.name}</span>
                <span className={`agent-left${left <= 0 ? " lv-error" : ""}`}>{left}/{a.total}</span>
                <span className="agent-tools">
                  <button className="icon-btn" title="เพิ่มจำนวนตัว" onClick={() => update(a.id, { total: a.total + 1 })}>＋</button>
                  <button className="icon-btn" title="ลดจำนวนตัว" disabled={a.total <= 1 || left <= 0}
                    onClick={() => update(a.id, { total: a.total - 1 })}>－</button>
                  <button className="icon-btn" title="แก้ Agent" onClick={() => onEdit(a.id)}>✎</button>
                  <button className="icon-btn" title="copy agent: ทำสำเนาเป็น Agent ตัวใหม่ แก้แยกได้" onClick={() => copy(a.id)}>⧉</button>
                  <button className="icon-btn" title="ลบ Agent ออกจากคลัง" onClick={() => remove(a.id)}>✕</button>
                </span>
              </div>
            );
          })}
        </div>
      ))}
    </div>
  );
}
