import type { LiveJobs, RunStatus } from "./api";
import { sumCounts } from "./context";

/** Which runs this browser shows, kept between visits, and the runs of a flow drawn together on its board
 *  (moved out of App.tsx, phase 7 item 97). */
const RUN_KEY = "anvil.run.v1";
export function readRunId(): string | null {
  try { return localStorage.getItem(RUN_KEY); } catch { return null; }
}
export function writeRunId(id: string | null) {
  try { if (id) localStorage.setItem(RUN_KEY, id); else localStorage.removeItem(RUN_KEY); } catch { /* ignore */ }
}
/** the run each flow was showing when another flow was opened, so its bar comes back with it */
const RUNS_BY_FLOW = "anvil.run.byFlow";
export function runsByFlow(): Record<string, string> {
  try { return JSON.parse(localStorage.getItem(RUNS_BY_FLOW) || "{}") ?? {}; } catch { return {}; }
}
export const runOf = (flow: string): string | null => runsByFlow()[flow] ?? null;
export function keepRunOf(flow: string, id: string | null) {
  const m = runsByFlow();
  if (id) m[flow] = id; else delete m[flow];
  try { localStorage.setItem(RUNS_BY_FLOW, JSON.stringify(m)); } catch { /* ignore */ }
}
/** a run's bar was closed: no flow brings it back. Every flow kept with it is let go, not only the run's own: "ชิ้นงาน
 *  อยู่ที่ไหน" keeps a run with the factory a piece was sent to (owner 27 Nov 2026: "กดปิดแล้วมันเปิดกลับมา") */
export function forgetRun(id: string) {
  const m = runsByFlow();
  for (const [flow, rid] of Object.entries(m)) if (rid === id) delete m[flow];
  try { localStorage.setItem(RUNS_BY_FLOW, JSON.stringify(m)); } catch { /* ignore */ }
}
/** "ทำงานไปเรื่อยๆ" (phase 7 item 234): a round's next round has started as a run of its own: every flow kept with the
 *  old round now keeps the new one. Else ปิด forgot only the round on the bar, and the old round kept with the flow
 *  brought the bar back, which went on to the newest round again (owner 30 Nov 2026: "แทบข้างล่างก้ยังเด้งขึ้นมา
 *  เรื่อยๆ ไม่ยอมหุบไป") */
export function followRun(old: string, next: string) {
  const m = runsByFlow();
  let changed = false;
  for (const [flow, rid] of Object.entries(m)) if (rid === old) { m[flow] = next; changed = true; }
  if (changed) try { localStorage.setItem(RUNS_BY_FLOW, JSON.stringify(m)); } catch { /* ignore */ }
}
/** runs whose bar was closed with ✕: a run the Server started by itself does not bring its bar back after that */
const CLOSED_RUNS = "anvil.run.closed";
export function closedRuns(): string[] {
  try { const j = JSON.parse(localStorage.getItem(CLOSED_RUNS) || "[]"); return Array.isArray(j) ? j : []; } catch { return []; }
}
export function markClosed(id: string) {
  try { localStorage.setItem(CLOSED_RUNS, JSON.stringify([id, ...closedRuns().filter((x) => x !== id)].slice(0, 30))); } catch { /* ignore */ }
}

/** owner 12 Nov 2026 ("ฉันอยากกดรันอีก 10 session กล่องอื่นๆ … ปุ่มรันควรงอกออกมาเพิ่มได้ ถ้ารันอันแรกอยู่" · "ปุ่มหยุด
 *  ก็ต้องแยกกัน เป็นชุดๆ"): more runs of a flow go at once. The run bar shows one of them (runId); the others that
 *  still go are kept here per flow, are drawn on the canvas with it, and each has its own stop in the toolbar. */
const ALSO_RUNS = "anvil.run.also";
export function alsoRunsOf(flow: string): string[] {
  try { const m = JSON.parse(localStorage.getItem(ALSO_RUNS) || "{}") ?? {}; return Array.isArray(m[flow]) ? m[flow] : []; } catch { return []; }
}
export function keepAlsoRuns(flow: string, ids: string[]) {
  try {
    const m = JSON.parse(localStorage.getItem(ALSO_RUNS) || "{}") ?? {};
    if (ids.length) m[flow] = ids; else delete m[flow];
    localStorage.setItem(ALSO_RUNS, JSON.stringify(m));
  } catch { /* ignore */ }
}
export const goingState = (st: RunStatus["state"] | undefined) => st === "running" || st === "waiting" || st === "stopping";
/** what the canvas draws: the run on the bar with the other runs of the flow that still go, added up · no run on
 *  the bar (closed with ปิด after it finished): the others still go on the canvas (phase 7 item 231, owner 30 Nov
 *  2026: two runs, the latest finished, "อันเก่าจะไม่มีอะไรโชวให้เห็นเลย จะเห็นแค่ปุ่มหยุดสีแดง") */
export function mergeRuns(main: RunStatus | null, more: RunStatus[]): RunStatus | null {
  if (!main) return more.length ? mergeRuns(more[0], more.slice(1)) : null;
  if (!more.length) return main;
  const boxes: RunStatus["boxes"] = { ...main.boxes };
  const edges: RunStatus["edges"] = { ...main.edges };
  const gates: RunStatus["gates"] = { ...main.gates };
  // a box no machine online can take from: only when that is so in every run with work waiting there (belt.ts: its
  // pipes lie still; one run's work that can be taken keeps them going)
  const all = [main, ...more];
  const waiting_for = all.flatMap((r) => r.waiting_for ?? []).filter((w, i, l) => l.findIndex((x) => x.box === w.box) === i
    && all.every((r) => !(r.boxes[w.box]?.READY) || (r.waiting_for ?? []).some((x) => x.box === w.box)));
  const jobs: RunStatus["jobs"] = sumCounts([main.jobs, ...more.map((r) => r.jobs)]);
  const live: LiveJobs = { claimed: { ...(main.live?.claimed ?? {}) }, recent: [...(main.live?.recent ?? [])], workers: { ...(main.live?.workers ?? {}) } };
  for (const r of more) {
    for (const [b, c] of Object.entries(r.boxes)) {
      const was = boxes[b];
      boxes[b] = was ? { ...sumCounts([was, c]), label: was.label } : c;
    }
    for (const [e, n] of Object.entries(r.edges)) edges[e] = (edges[e] ?? 0) + n;
    for (const [g, x] of Object.entries(r.gates ?? {})) {
      const was = gates[g];
      gates[g] = was ? { ...was, held: was.held + x.held, light: was.light === "green" || x.light === "green" ? "green" : was.light } : x;
    }
    for (const [b, js] of Object.entries(r.live?.claimed ?? {})) live.claimed[b] = [...(live.claimed[b] ?? []), ...js];
    live.recent.push(...(r.live?.recent ?? []));
    Object.assign(live.workers, r.live?.workers ?? {});
  }
  return { ...main, waiting_for, jobs, boxes, edges, gates, live, state: goingState(main.state) ? main.state : "running" };
}

