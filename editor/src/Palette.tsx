import { useEffect, useRef, useState } from "react";
import { GateSymbol } from "./GateNode";
import { DATA_GATES, FACTORY_GATES, GATE_INFO, PASTE_GATES, STICKERS, isNote, stickerOfKind } from "./model";
import { NOTE_SMALL, StickerFace } from "./StickerNode";

type Props = {
  /** dropped on the canvas at this screen point */
  onDrop: (kind: string, clientX: number, clientY: number) => void;
  /** clicked without dragging: add at the usual place */
  onClick: (kind: string) => void;
  /** is this screen point over the canvas? */
  overCanvas: (clientX: number, clientY: number) => boolean;
  /** narrow mode: icons only */
  collapsed: boolean;
  onToggle: () => void;
  /** phase 7 10F: the left side has two tabs, "โปรเจกต์ | ชิ้นส่วน" (the Agent library moved to the bottom) */
  tab: SideTab;
  onTab: (t: SideTab) => void;
  /** the project list, shown on the "โปรเจกต์" tab */
  projects: React.ReactNode;
  /** 📝 the factory's Notes (phase 7 item 17), the last section of the "ชิ้นส่วน" tab */
  notes: React.ReactNode;
};

/** Gates kept out of the "เกต" section (timeout: hidden for now; not: listed under "เร็วๆ นี้"). */
const HIDDEN_GATES = new Set(["timeout", "not"]);

/** Planned parts: shown greyed out. They can be placed on the canvas to try the idea, but a flow
 * that connects one cannot run yet (the settings panel says why in red). */
const COMING_SOON = [
  { kind: "not", name: "NOT", hint: "ยังทำไม่เสร็จ: ยังหากรณีใช้งานจริงไม่ได้ จึงยังไม่ทำ · วางบนผังเล่นได้ แต่ผังที่ต่อท่อเข้า NOT ยังรันไม่ได้" },
];

const PARTS = [
  { kind: "box", name: "กล่องงาน", hint: "ทำงานทันทีที่มีของเข้า (ส่งผ่าน / สคริปต์ / AI)" },
  { kind: "group", name: "กรุ๊ป", hint: "กรอบรวมกล่อง มีพอร์ตเข้าออกของตัวเอง" },
];

function BoxIcon() {
  return <svg width="28" height="22" viewBox="0 0 28 22" aria-hidden="true"><rect x="2" y="3" width="24" height="16" rx="3" fill="none" stroke="currentColor" strokeWidth="1.8" /><path d="M2 8 H26" stroke="currentColor" strokeWidth="1.2" /></svg>;
}
function GroupIcon() {
  return <svg width="28" height="22" viewBox="0 0 28 22" aria-hidden="true"><rect x="2" y="2" width="24" height="18" rx="4" fill="none" stroke="currentColor" strokeWidth="1.6" strokeDasharray="3 2" /><rect x="7" y="8" width="8" height="7" rx="1.5" fill="none" stroke="currentColor" strokeWidth="1.4" /></svg>;
}

/** The parts shelf on the left: drag a part onto the canvas (or into a group), or click to add it. */
export type SideTab = "projects" | "parts";

export default function Palette({ onDrop, onClick, overCanvas, collapsed, onToggle, tab, onTab, projects, notes }: Props) {
  type Drag = { kind: string; label: string; x: number; y: number; moved: boolean; over: boolean };
  const [drag, setDragState] = useState<Drag | null>(null);
  const dragRef = useRef<Drag | null>(null);
  const setDrag = (d: Drag | null) => { dragRef.current = d; setDragState(d); };
  const start = useRef<{ x: number; y: number } | null>(null);
  // 🏷 the sticker shelf (owner 27 Nov 2026: "พอกดที่หมวด จะมีแผงสติ๊กเกอร์งอกขึ้นมาให้ ลากสติ๊กเกอร์ไปวาง ลากจนพอใจก็กด
  // กากบาททิ้งปิดแผงไป"): it opens beside this strip, so the stickers take no room from the boxes and gates
  const asideRef = useRef<HTMLElement>(null);
  const [shelf, setShelf] = useState<{ left: number; top: number } | null>(null);
  const toggleShelf = (e: React.MouseEvent) => {
    if (shelf) { setShelf(null); return; }
    const a = asideRef.current?.getBoundingClientRect(), row = e.currentTarget.getBoundingClientRect();
    setShelf({ left: (a?.right ?? row.right) + 8, top: Math.max(8, Math.min(row.top - 40, window.innerHeight - 360)) });
  };

  useEffect(() => {
    if (!drag) return;
    const move = (e: PointerEvent) => {
      const d = dragRef.current, s = start.current;
      if (!d) return;
      const moved = d.moved || (!!s && Math.hypot(e.clientX - s.x, e.clientY - s.y) > 5);
      setDrag({ ...d, x: e.clientX, y: e.clientY, moved, over: overCanvas(e.clientX, e.clientY) });
    };
    const up = (e: PointerEvent) => {
      const d = dragRef.current;
      setDrag(null);
      if (!d) return;
      if (!d.moved) onClick(d.kind);
      else if (overCanvas(e.clientX, e.clientY)) onDrop(d.kind, e.clientX, e.clientY);
    };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") setDrag(null); };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up, { once: true });
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); window.removeEventListener("keydown", key); };
  }, [drag?.kind, onDrop, onClick, overCanvas]); // eslint-disable-line react-hooks/exhaustive-deps

  const grab = (kind: string, label: string) => (e: React.PointerEvent) => {
    if (e.button !== 0) return;
    e.preventDefault();
    start.current = { x: e.clientX, y: e.clientY };
    setDrag({ kind, label, x: e.clientX, y: e.clientY, moved: false, over: false });
  };

  const item = (kind: string, name: string, hint: string, icon: JSX.Element, gate = false, soon = false) => (
    <div key={kind} className={`part${gate ? " part-gate" : ""}${soon ? " part-soon" : ""}`}
      title={`${name}${soon ? " · เร็วๆ นี้" : ""}\n${hint}\nลากไปวางบนผัง หรือคลิกเพื่อเพิ่ม`}
      onPointerDown={grab(kind, name)} role="button" tabIndex={0} aria-label={name}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") onClick(kind); }}>
      <span className="part-icon">{icon}</span>{!collapsed && <span className="part-name">{name}</span>}
      {soon && !collapsed && <span className="soon-tag">soon</span>}
    </div>
  );

  return (
    <aside ref={asideRef} className={`palette${collapsed ? " collapsed" : ""}`}>
      <div className="panel-head">
        {!collapsed && (
          <span className="side-tabs" role="tablist">
            <button role="tab" aria-selected={tab === "projects"} className={tab === "projects" ? "on" : ""} onClick={() => onTab("projects")}>โปรเจกต์</button>
            <button role="tab" aria-selected={tab === "parts"} className={tab === "parts" ? "on" : ""} onClick={() => onTab("parts")}>ชิ้นส่วน</button>
          </span>
        )}
        <button className="icon-btn panel-toggle" onClick={onToggle}
          title={collapsed ? "ขยายแถบซ้าย" : "หุบแถบซ้าย"} aria-label={collapsed ? "ขยายแถบซ้าย" : "หุบแถบซ้าย"}>
          {collapsed ? "»" : "«"}
        </button>
      </div>
      {!collapsed && tab === "projects" ? projects : <>
      {!collapsed && <div className="muted small palette-tip">ลากไปวางบนผัง หรือลากลงในกรุ๊ป</div>}
      {item(PARTS[0].kind, PARTS[0].name, PARTS[0].hint, <BoxIcon />)}
      {item(PARTS[1].kind, PARTS[1].name, PARTS[1].hint, <GroupIcon />)}
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">เกต</div>}
      {Object.entries(GATE_INFO).filter(([k]) => !HIDDEN_GATES.has(k) && !FACTORY_GATES.has(k) && !DATA_GATES.has(k) && !PASTE_GATES.has(k))
        .map(([k, info]) => item(k, info.name, info.hint, <GateSymbol kind={k} size={26} />, true))}
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">ข้อมูล</div>}
      {[...DATA_GATES].map((k) => item(k, GATE_INFO[k].name, GATE_INFO[k].hint, <GateSymbol kind={k} size={26} />, true))}
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">📝 แปะข้อความ</div>}
      {[...PASTE_GATES].map((k) => item(k, GATE_INFO[k].name, GATE_INFO[k].hint, <GateSymbol kind={k} size={26} />, true))}
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">โรงงานอื่น</div>}
      {[...FACTORY_GATES].map((k) => item(k, GATE_INFO[k].name, GATE_INFO[k].hint, <GateSymbol kind={k} size={26} />, true))}
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">สติ๊กเกอร์</div>}
      <div className={`part${shelf ? " part-on" : ""}`} role="button" tabIndex={0} aria-expanded={!!shelf} aria-label="แผงสติ๊กเกอร์"
        title={"สติ๊กเกอร์ ✓ ✕ ตัวเลข Good / Normal / Bad\nแปะไว้ดูเองในผัง ไม่มีผลกับงาน\nกดเพื่อเปิดแผง แล้วลากสติ๊กเกอร์ไปวาง"}
        onClick={toggleShelf} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); (e.currentTarget as HTMLElement).click(); } }}>
        <span className="part-icon"><StickerFace mark="check" mini /></span>{!collapsed && <span className="part-name">แผงสติ๊กเกอร์ {shelf ? "‹" : "›"}</span>}
      </div>
      {collapsed ? <div className="palette-sep" /> : <div className="palette-title">เร็วๆ นี้</div>}
      {COMING_SOON.map((c) => item(c.kind, c.name, c.hint, <GateSymbol kind={c.kind} size={26} />, true, true))}
      {/* 📝 the Notes come right after "เร็วๆ นี้" in the same list (owner 10 Nov 2026: "ไม่ควรแยกออกมา มันจะเยอะไป") */}
      {!collapsed && <><div className="palette-title">📝 Note</div>{notes}</>}
      </>}
      {shelf && (
        <div className="sticker-shelf" style={{ left: shelf.left, top: shelf.top }} role="dialog" aria-label="แผงสติ๊กเกอร์">
          <div className="sticker-shelf-head">
            <b>สติ๊กเกอร์</b>
            <button className="icon-btn" onClick={() => setShelf(null)} title="ปิดแผง" aria-label="ปิดแผงสติ๊กเกอร์">✕</button>
          </div>
          <div className="muted small">ลากไปวางบนผัง หรือคลิกเพื่อเพิ่ม · ไม่มีผลกับงาน</div>
          {/* five rows: ✓ ✕ · the numbers · Good Normal Bad · ผ่าน! กาก! แก้อยู่! · the 📝 post-it */}
          {[STICKERS.slice(0, 2), STICKERS.slice(2, 12), STICKERS.slice(12, 15), STICKERS.slice(15, 18), STICKERS.slice(18)].map((row, i) => (
          <div key={i} className="sticker-grid">
            {row.map((st) => (
              <div key={st.mark} className="sticker-slot" role="button" tabIndex={0} aria-label={`สติ๊กเกอร์ ${st.name}`}
                title={`${st.name}\nลากไปวางบนผัง หรือคลิกเพื่อเพิ่ม`} onPointerDown={grab(`sticker:${st.mark}`, st.name)}
                onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") onClick(`sticker:${st.mark}`); }}>
                <StickerFace mark={st.mark} size={isNote(st.mark) ? NOTE_SMALL : undefined} text={isNote(st.mark) ? st.name : undefined} />
              </div>
            ))}
          </div>
          ))}
        </div>
      )}
      {drag?.moved && (() => {
        const mark = stickerOfKind(drag.kind);
        // a sticker is dragged as itself
        return mark ? (
          <div className={`drag-ghost sticker-ghost${drag.over ? " ok" : ""}`} style={{ left: drag.x + 12, top: drag.y + 8 }}>
            <StickerFace mark={mark} size={isNote(mark) ? NOTE_SMALL : undefined} />{drag.over ? "" : <span> ปล่อยบนผัง</span>}
          </div>
        ) : (
          <div className={`drag-ghost${drag.over ? " ok" : ""}`} style={{ left: drag.x + 12, top: drag.y + 8 }}>
            {drag.label}{drag.over ? "" : " · ปล่อยบนผัง"}
          </div>
        );
      })()}
    </aside>
  );
}
