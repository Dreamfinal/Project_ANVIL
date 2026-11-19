/** "เว็บทีมหน้านี้เป็นรุ่นเก่า" (phase 7 item 162, owner 19 Nov 2026: "ทำไมทีม ทั้งบิ๊ก ทั้งเบน กดแล้วมันไม่ไปอะ" · Ben saw
 *  "เครื่องหัวหน้าไม่เปิด"). Their pages were open since before the fix of item 156 was uploaded: an old page sends Part2
 *  at 15 MB, past what the owner's way in takes, and nothing told them to load the page again.
 *  Each build has an id (vite.config.ts writeBuildId), in this page and in /version.json next to it. A page asks
 *  version.json when it opens, every few minutes and when it comes back to the front: another id = a newer upload. */
import { useEffect, useState } from "react";

const BUILD = __BUILD_ID__;
const EVERY_MS = 5 * 60 * 1000;

let old = false;
const seen = new Set<(old: boolean) => void>();

/** what the last ask found: this page is older than the web uploaded now */
export const pageIsOld = () => old;

/** ask now: true = a newer team web is up. The dev server, or no answer: false (no reason to say it is old) */
export async function checkFresh(): Promise<boolean> {
  if (BUILD === "dev") return false;
  try {
    const r = await fetch(`${import.meta.env.BASE_URL}version.json`, { cache: "no-store", signal: AbortSignal.timeout(8000) });
    if (!r.ok) return old;
    const j = (await r.json()) as { build?: unknown };
    if (typeof j?.build === "string" && j.build && j.build !== BUILD && !old) {
      old = true;
      seen.forEach((f) => f(true));
    }
  } catch { /* offline a moment: ask again later */ }
  return old;
}

/** the page's "old?" for a banner: asked when it opens, every 5 minutes and when the tab comes back to the front */
export function useOldPage(): boolean {
  const [isOld, setOld] = useState(old);
  useEffect(() => {
    seen.add(setOld);
    void checkFresh();
    const t = window.setInterval(() => void checkFresh(), EVERY_MS);
    const back = () => { if (document.visibilityState === "visible") void checkFresh(); };
    document.addEventListener("visibilitychange", back);
    return () => { seen.delete(setOld); window.clearInterval(t); document.removeEventListener("visibilitychange", back); };
  }, []);
  return isOld;
}
