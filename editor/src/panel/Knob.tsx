import { useRef } from "react";

/** A light knob: a circle whose mark is turned with CSS (no chart library). Drag up / down, scroll the
 *  wheel, or use the arrow keys. value goes from min to max in steps of step. */
export default function Knob({ value, min, max, step = 1, disabled, onChange, title }: {
  value: number; min: number; max: number; step?: number; disabled?: boolean; title?: string;
  onChange: (v: number) => void;
}) {
  const drag = useRef<{ y: number; v: number } | null>(null);
  const span = Math.max(max - min, 1e-9);
  const clamp = (v: number) => {
    const n = Math.round((Math.min(max, Math.max(min, v)) - min) / step) * step + min;
    return Number(n.toFixed(6));
  };
  // about 150 px of dragging covers the whole range, at least 6 px per step
  const perPx = Math.max(step / 6, span / 150);
  const angle = -135 + 270 * ((value - min) / span);
  return (
    <div className={`knob${disabled ? " off" : ""}`} tabIndex={disabled ? -1 : 0} title={title} role="slider"
      aria-valuemin={min} aria-valuemax={max} aria-valuenow={value}
      onPointerDown={(e) => {
        if (disabled) return;
        (e.target as HTMLElement).setPointerCapture(e.pointerId);
        drag.current = { y: e.clientY, v: value };
      }}
      onPointerMove={(e) => {
        if (!drag.current) return;
        const v = clamp(drag.current.v + (drag.current.y - e.clientY) * perPx);
        if (v !== value) onChange(v);
      }}
      onPointerUp={() => { drag.current = null; }}
      onWheel={(e) => { if (!disabled) { const v = clamp(value + (e.deltaY < 0 ? step : -step)); if (v !== value) onChange(v); } }}
      onKeyDown={(e) => {
        if (disabled) return;
        const d = e.key === "ArrowUp" || e.key === "ArrowRight" ? step : e.key === "ArrowDown" || e.key === "ArrowLeft" ? -step : 0;
        if (d) { e.preventDefault(); const v = clamp(value + d); if (v !== value) onChange(v); }
      }}>
      <div className="knob-mark" style={{ transform: `rotate(${angle}deg)` }} />
    </div>
  );
}
