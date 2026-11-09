import { useSyncExternalStore } from "react";
import { api } from "../api";

/** How many controls the Main group has (phase 7 10B), for the "🎛 N ปุ่ม" badge on every Agent box.
 *  Asked once when the editor opens, and set again when the panel screen saves Main (owner's wet test,
 *  9 Nov 2026: the badge read "0 ปุ่ม" while the box had a Main control). */
let count = 0;
let asked = false;
const subs = new Set<() => void>();

export function setMainCount(n: number) {
  if (n === count) return;
  count = n;
  subs.forEach((f) => f());
}

function subscribe(f: () => void) {
  subs.add(f);
  if (!asked) {
    asked = true;
    api.panelMain().then((m) => setMainCount(m.count || 0)).catch(() => { asked = false; });
  }
  return () => { subs.delete(f); };
}

export function useMainCount() {
  return useSyncExternalStore(subscribe, () => count);
}
