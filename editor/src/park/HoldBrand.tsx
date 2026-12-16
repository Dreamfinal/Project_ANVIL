import { useEffect, useRef, useState, type ReactNode } from "react";
import { enterPark } from "./mode";

const HOLD_MS = 3000;
const SHOW_AFTER_MS = 500; // a plain click shows nothing: it is a secret

/** The ANVIL logo, held down for 3 seconds = into the 3D estate (mode.ts). `before` sends what is still on its way to
 *  the Server; when that fails the page stays, so nothing is lost. */
export default function HoldBrand({ before, onError, children }: { before: () => Promise<void>; onError: (e: unknown) => void; children: ReactNode }) {
  const [held, setHeld] = useState(false);
  const timers = useRef<number[]>([]);
  const stop = () => { timers.current.forEach((t) => window.clearTimeout(t)); timers.current = []; setHeld(false); };
  useEffect(() => () => timers.current.forEach((t) => window.clearTimeout(t)), []);
  const start = () => {
    stop();
    timers.current = [window.setTimeout(() => setHeld(true), SHOW_AFTER_MS),
      window.setTimeout(() => { before().then(enterPark, (e) => { stop(); onError(e); }); }, HOLD_MS)];
  };
  return (
    <div className={`brand${held ? " held" : ""}`} tabIndex={0} aria-label="ANVIL — Agent Network Visual Integration Layer"
      onPointerDown={(e) => { if (e.button === 0) start(); }} onPointerUp={stop} onPointerLeave={stop} onPointerCancel={stop}
      onContextMenu={(e) => { if (held) e.preventDefault(); }}>
      {children}
    </div>
  );
}
