import { useEffect, useLayoutEffect, useRef, useState } from "react";

/** more: ⚙ at the end of the row opens these under it (owner 12 Nov 2026: "ควรมีปุ่มฟันเฟือง ให้กดแล้วปรับแต่ง หรือลบทิ้งได้") */
export type MenuMore = { label: React.ReactNode; onClick: () => void; danger?: boolean };
export type MenuItem = { label: React.ReactNode; hint?: string; onClick: () => void; disabled?: boolean; more?: MenuMore[]; moreTitle?: string }
  | "sep" | { title: string };

/** A toolbar drop-down (phase 5: "ไฟล์ ▾" and "▾" next to ▶ รัน). Closes on a click outside or Escape. */
export default function Menu({ button, items, className, right, title }: {
  button: (open: boolean, toggle: () => void) => React.ReactNode; items: MenuItem[]; className?: string; right?: boolean; title?: string;
}) {
  const [open, setOpen] = useState(false);
  const [gear, setGear] = useState<number | null>(null); // the row whose ⚙ is open
  const ref = useRef<HTMLSpanElement>(null);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => { if (!open) setGear(null); }, [open]);
  // every menu keeps itself on screen (owner 20 Nov 2026: "เมนู มันหลุดจออะ"): measured where CSS alone puts it, moved in by what sticks out.
  // Written straight onto the element, never into state: a state that fed back into the measurement re-rendered forever on a scaled screen
  // (sub-pixel drift) and blanked the page.
  useLayoutEffect(() => {
    const el = box.current;
    if (!open || !el) return;
    const fit = () => {
      el.style.transform = "";
      const r = el.getBoundingClientRect(), gap = 8;
      const over = r.right - (window.innerWidth - gap);
      const move = over > 0 ? Math.max(gap - r.left, -over) : r.left < gap ? gap - r.left : 0;
      const scale = el.offsetWidth ? r.width / el.offsetWidth : 1; // screen px per CSS px (a zoomed page)
      if (move) el.style.transform = `translateX(${Math.round(move / scale)}px)`;
    };
    fit();
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, [open, gear, items.length]);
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
        <div ref={box} className={`tb-menu${right ? " right" : ""}`} role="menu">
          {items.map((it, i) => it === "sep" ? <div key={i} className="msep" />
            : "title" in it ? <div key={i} className="mtitle">{it.title}</div>
            : !it.more ? <button key={i} role="menuitem" disabled={it.disabled} onClick={() => { setOpen(false); it.onClick(); }}>
                {it.label}{it.hint && <span className="k">{it.hint}</span>}</button>
            : <div key={i} className="mrow-wrap">
                <div className="mrow">
                  <button role="menuitem" className="mmain" disabled={it.disabled} onClick={() => { setOpen(false); it.onClick(); }}>
                    {it.label}{it.hint && <span className="k">{it.hint}</span>}</button>
                  <button className={`mgear${gear === i ? " on" : ""}`} title={it.moreTitle ?? "ตั้งค่า"} aria-label={it.moreTitle ?? "ตั้งค่า"}
                    onClick={() => setGear((g) => (g === i ? null : i))}>⚙</button>
                </div>
                {gear === i && <div className="mmore">{it.more.map((m, k) => (
                  <button key={k} className={m.danger ? "danger-text" : ""} onClick={() => { setOpen(false); m.onClick(); }}>{m.label}</button>
                ))}</div>}
              </div>)}
        </div>
      )}
    </span>
  );
}
