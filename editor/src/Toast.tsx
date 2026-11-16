import { useSyncExternalStore } from "react";

/** The message at the bottom of the board ("บันทึกแล้ว", "เริ่มรันแล้ว" …) keeps its own state (phase 7 item 97):
 *  a message coming up and going away 3.5 s later no longer draws the whole page again, only this line. */
let shown: string | null = null;
const subs = new Set<() => void>();
const tell = () => { for (const f of [...subs]) f(); };

export function sayToast(msg: string) {
  shown = msg;
  tell();
  window.setTimeout(() => { if (shown === msg) { shown = null; tell(); } }, 3500);
}

export default function Toast() {
  const t = useSyncExternalStore((f) => { subs.add(f); return () => { subs.delete(f); }; }, () => shown);
  return t ? <div className="toast">{t}</div> : null;
}
