import type { JobProgress, LiveJobs, WorkerInfo } from "./api";

/** Every machine gets its own colour (phase 5 D): its sessions in a box, and the dots it sends along the pipes.
 *  Machines keep their colour by the order they joined; one not in the list gets one from its id. */
const PALETTE = ["#168a7a", "#c2417a", "#3557c4", "#7a8a12", "#a0522d", "#0f7fa8", "#b8860b", "#5c6b73", "#8e3b8e", "#2e8b57"];

export function colorMap(workers: WorkerInfo[] | undefined): Record<string, string> {
  const out: Record<string, string> = {};
  [...(workers ?? [])].sort((a, b) => (a.created_at ?? "").localeCompare(b.created_at ?? ""))
    .forEach((w, i) => { out[w.worker_id] = PALETTE[i % PALETTE.length]; });
  return out;
}

export function colorOf(map: Record<string, string>, id: string): string {
  if (map[id]) return map[id];
  let h = 0;
  for (const ch of id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  return PALETTE[h % PALETTE.length];
}

/** one box (or group) at the moment: which machines, how many sessions each, the sessions themselves,
 *  and jobs that finished a moment ago (shown as ✓) */
export type Crew = { machines: { id: string; n: number }[]; sessions: { w: string; s: number; p?: JobProgress }[]; done: { id: string; w: string }[] };

export function crewOf(live: LiveJobs | undefined, boxIds: string[]): Crew {
  const per = new Map<string, number>();
  const sessions: Crew["sessions"] = [];
  const done: Crew["done"] = [];
  if (!live) return { machines: [], sessions, done };
  const set = new Set(boxIds);
  for (const b of boxIds) for (const j of live.claimed[b] ?? []) { sessions.push(j); per.set(j.w, (per.get(j.w) ?? 0) + 1); }
  for (const r of live.recent) if (set.has(r.box) && r.ago < 1.2) done.push({ id: r.id, w: r.w });
  return { machines: [...per.entries()].map(([id, n]) => ({ id, n })), sessions, done };
}
