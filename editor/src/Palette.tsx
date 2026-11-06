import { useEffect, useRef, useState } from "react";
import { GateSymbol } from "./GateNode";
import { GATE_INFO } from "./model";

type Props = {
  /** dropped on the canvas at this screen point */
  onDrop: (kind: string, clientX: number, clientY: number) => void;
  /** clicked without dragging: add at the usual place */
  onClick: (kind: string) => void;
  /** is this screen point over the canvas? */
  overCanvas: (clientX: number, clientY: number) => boolean;
};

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
export default function Palette({ onDrop, onClick, overCanvas }: Props) {
  type Drag = { kind: string; label: string; x: number; y: number; moved: boolean; over: boolean };
  const [drag, setDragState] = useState<Drag | null>(null);
  const dragRef = useRef<Drag | null>(null);
  const setDrag = (d: Drag | null) => { dragRef.current = d; setDragState(d); };
  const start = useRef<{ x: number; y: number } | null>(null);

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

  const item = (kind: string, name: string, hint: string, icon: JSX.Element, gate = false) => (
    <div key={kind} className={`part${gate ? " part-gate" : ""}`} title={`${hint}\nลากไปวางบนผัง หรือคลิกเพื่อเพิ่ม`}
      onPointerDown={grab(kind, name)} role="button" tabIndex={0}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") onClick(kind); }}>
      <span className="part-icon">{icon}</span><span className="part-name">{name}</span>
    </div>
  );

  return (
    <aside className="palette">
      <div className="palette-title">ชิ้นส่วน</div>
      <div className="muted small palette-tip">ลากไปวางบนผัง หรือลากลงในกรุ๊ป</div>
      {item(PARTS[0].kind, PARTS[0].name, PARTS[0].hint, <BoxIcon />)}
      {item(PARTS[1].kind, PARTS[1].name, PARTS[1].hint, <GroupIcon />)}
      <div className="palette-title">เกต</div>
      {Object.entries(GATE_INFO).map(([k, info]) => item(k, info.name, info.hint, <GateSymbol kind={k} size={26} />, true))}
      {drag?.moved && (
        <div className={`drag-ghost${drag.over ? " ok" : ""}`} style={{ left: drag.x + 12, top: drag.y + 8 }}>
          {drag.label}{drag.over ? "" : " · ปล่อยบนผัง"}
        </div>
      )}
    </aside>
  );
}
