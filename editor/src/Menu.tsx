import { useEffect, useRef, useState } from "react";

export type MenuItem = { label: React.ReactNode; hint?: string; onClick: () => void; disabled?: boolean } | "sep" | { title: string };

/** A toolbar drop-down (phase 5: "ไฟล์ ▾" and "▾" next to ▶ รัน). Closes on a click outside or Escape. */
export default function Menu({ button, items, className, right, title }: {
  button: (open: boolean, toggle: () => void) => React.ReactNode; items: MenuItem[]; className?: string; right?: boolean; title?: string;
}) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    if (!open) return;
    const down = (e: PointerEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    window.addEventListener("pointerdown", down);
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("pointerdown", down); window.removeEventListener("keydown", key); };
  }, [open]);
  return (
    <span ref={ref} className={`menu-wrap${className ? ` ${className}` : ""}`} title={title}>
      {button(open, () => setOpen((o) => !o))}
      {open && (
        <div className={`tb-menu${right ? " right" : ""}`} role="menu">
          {items.map((it, i) => it === "sep" ? <div key={i} className="msep" />
            : "title" in it ? <div key={i} className="mtitle">{it.title}</div>
            : <button key={i} role="menuitem" disabled={it.disabled} onClick={() => { setOpen(false); it.onClick(); }}>
                {it.label}{it.hint && <span className="k">{it.hint}</span>}</button>)}
        </div>
      )}
    </span>
  );
}
