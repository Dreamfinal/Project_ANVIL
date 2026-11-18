import { useEffect, useRef, useState } from "react";
import { alike } from "./context";

/** Asking the Server again and again (phase 7 item 97, owner 16 Nov 2026: "ทำให้แอพของเราลื่นขึ้น เร็วขึ้น"): every
 *  `ms` while the page is on the screen, nothing while it is in another tab or the window is folded away, and once
 *  at once when it comes back. Gives back what stops it. The first ask stays with the caller (most ask at once). */
export function every(tick: () => void, ms: number): () => void {
  const t = window.setInterval(() => { if (!document.hidden) tick(); }, ms);
  const back = () => { if (!document.hidden) tick(); };
  document.addEventListener("visibilitychange", back);
  return () => { window.clearInterval(t); document.removeEventListener("visibilitychange", back); };
}

/** for a setState: the answer only goes in when it differs from what is there, so the same answer every few
 *  seconds does not draw the page again */
export const ifNew = <T,>(next: T) => (was: T): T => (alike(was, next) ? was : next);

/** `key`, passed on at most once every `ms` (the newest always arrives, at the latest `ms` after it came): for what
 *  moves with every look at a run (its DONE count changes every second on a busy run) but only needs asking about
 *  again now and then (phase 7 item 147: the flow's stats and the work at the boxes were asked for each time) */
export function useCalmKey(key: string, ms: number): string {
  const [calm, setCalm] = useState(key);
  const last = useRef(0);
  useEffect(() => {
    if (key === calm) return;
    const wait = last.current + ms - Date.now();
    if (wait <= 0) { last.current = Date.now(); setCalm(key); return; }
    const t = window.setTimeout(() => { last.current = Date.now(); setCalm(key); }, wait);
    return () => window.clearTimeout(t);
  }, [key, calm, ms]);
  return calm;
}
