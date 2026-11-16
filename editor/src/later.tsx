import { Suspense, lazy, type ComponentProps, type ComponentType } from "react";

/** A window that is not on the screen when the page opens (the run window, the Agent editor, the machines tab …)
 *  comes in its own file, fetched the first time it is needed (phase 7 item 97, owner 16 Nov 2026: "ทำให้แอพของเรา
 *  ลื่นขึ้น เร็วขึ้น"): the page has less to fetch and read before it shows the board, most of all on the team web.
 *  Used like the window itself; nothing shows for the moment it takes to come. warm() fetches them all once the
 *  page has nothing else to do, so the first click on one does not wait either. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function later<T extends ComponentType<any>>(load: () => Promise<{ default: T }>) {
  const Lazy = lazy(load);
  const Shown = (p: ComponentProps<T>) => <Suspense fallback={null}><Lazy {...p} /></Suspense>;
  loads.push(load);
  return Shown;
}

const loads: (() => Promise<unknown>)[] = [];
let warmed = false;
export function warm() {
  if (warmed) return;
  warmed = true;
  const go = () => { for (const l of loads) l().catch(() => { /* fetched again when opened */ }); };
  const idle = (window as unknown as { requestIdleCallback?: (f: () => void, o?: { timeout: number }) => void }).requestIdleCallback;
  if (idle) idle(go, { timeout: 4000 }); else window.setTimeout(go, 2000);
}
