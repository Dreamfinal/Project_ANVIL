import type { RunStatus } from "./api";
import { descendants, parseHandle } from "./model";
import type { AnvilEdge, AnvilNode, GateType } from "./types";

/** gates a piece goes straight through: what counts is whether the place after them has it in hand */
const PASS = new Set<GateType>(["or", "and", "xor", "filter", "switch", "valve", "not"]);
/** gates that hold a piece a while and then send it on by themselves: something held there is on its way */
const HOLD = new Set<GateType>(["buffer", "delay", "timeout"]);

/** The pipes whose work is still in hand at their far end, in a run that goes (phase 7 item 170, owner 19 Nov 2026:
 *  "พองานมันไม่ไหล มันกำลังทำอยู่ ท่อมันก็นิ่งๆ ทีมฉันมองแล้วนึกว่ามันค้าง"). Such a pipe is green with round beads
 *  drifting along it (FlowEdge); once nothing it brought is left it goes back to the plain grey.
 *  A pipe counts when it carried something this run and the place it leads to has work in hand:
 *  - a box: a job being worked on (CLAIMED: a machine still holds its lease, the Server takes it back after
 *    LEASE_SECONDS of silence), or jobs waiting (READY) that a machine online can take (not in `waiting_for`)
 *  - a group seen from outside: any box inside it, like a box · a group's way out (inner end): the pipes after it
 *  - a gate that passes pieces straight on: the pipes after it · one that holds them a while: something held there
 *  - 📥 a store, 🗄 a backup, memory, send / receive, clock: never (what is kept there waits on purpose)
 *  So a run that ended, or a machine that went silent with nobody else to take its work, leaves the board still.
 *  It does not tell apart which of two pipes into one box brought the job in hand: both run. */
export function beltPipes(run: RunStatus | null, nodes: AnvilNode[], edges: AnvilEdge[]): Set<string> {
  const on = new Set<string>();
  if (!run || !(run.state === "running" || run.state === "stopping")) return on;
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const stuck = new Set((run.waiting_for ?? []).map((w) => w.box));
  const boxBusy = (id: string) => {
    const c = run.boxes[id];
    return !!c && ((c.CLAIMED ?? 0) > 0 || ((c.READY ?? 0) > 0 && !stuck.has(id)));
  };
  const from = new Map<string, AnvilEdge[]>();
  for (const e of edges) { const l = from.get(e.source); if (l) l.push(e); else from.set(e.source, [e]); }
  const groupBusy = new Map<string, boolean>();
  const inGroup = (id: string) => {
    let b = groupBusy.get(id);
    if (b === undefined) {
      b = [...descendants(id, nodes)].some((d) => byId.get(d)?.type === "box" && boxBusy(d));
      groupBusy.set(id, b);
    }
    return b;
  };
  const ahead = new Map<string, boolean>();
  // does the far end of this pipe have work in hand? (seen: pipes already on the way, so a loop of gates ends)
  const busyEnd = (e: AnvilEdge, seen: Set<string>): boolean => {
    const known = ahead.get(e.id);
    if (known !== undefined) return known;
    if (seen.has(e.id)) return false;
    seen.add(e.id);
    const t = byId.get(e.target);
    let b = false;
    if (t?.type === "box") b = boxBusy(t.id);
    else if (t?.type === "group") {
      const th = parseHandle(e.targetHandle);
      if (th?.inner) b = (from.get(t.id) ?? []).some((x) => x.sourceHandle === `gout:${th.port}` && busyEnd(x, seen));
      else b = inGroup(t.id);
    } else if (t?.type === "gate") {
      const g = t.data.gtype;
      if (HOLD.has(g)) b = (run.gates[t.id]?.held ?? 0) > 0;
      else if (PASS.has(g)) b = (from.get(t.id) ?? []).some((x) => busyEnd(x, seen));
    }
    ahead.set(e.id, b);
    return b;
  };
  for (const e of edges) if ((run.edges[e.id] ?? 0) > 0 && busyEnd(e, new Set())) on.add(e.id);
  return on;
}
