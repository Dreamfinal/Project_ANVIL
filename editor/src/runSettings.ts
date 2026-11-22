import type { RunSettings, SavedRun } from "./api";
import type { AnvilNode } from "./types";

/** the pieces put into a start box from the run window (kept apart from RunDialog.tsx, which comes in its own file
 *  only when the window opens: phase 7 item 97) */
export type PortInput = { box: string; port: string; lines: string; files: File[]; count: number };

/** "รันเฉพาะกรุ๊ป" (phase 7 item 101): every box inside a group, groups inside it too */
export function groupBoxes(nodes: AnvilNode[], gid: string): string[] {
  return nodes.filter((n) => n.parentId === gid).flatMap((n) => (n.type === "group" ? groupBoxes(nodes, n.id) : n.type === "box" ? [n.id] : []));
}

/** the boxes of a group no other box of the group sends to (through gates only): where new pieces go in. The Server
 *  works them out the same way (queue.group_range) and refuses new pieces anywhere else. */
export function groupEntries(boxes: string[], nodes: AnvilNode[], edges: { source: string; target: string }[]): string[] {
  const inside = new Set(boxes);
  const gates = new Set(nodes.filter((n) => n.type === "gate").map((n) => n.id));
  const back = new Map<string, string[]>();
  for (const e of edges) back.set(e.target, [...(back.get(e.target) ?? []), e.source]);
  const fed = (b: string) => {
    const seen = new Set<string>(), todo = [b];
    while (todo.length) for (const a of back.get(todo.pop()!) ?? []) {
      if (inside.has(a) && a !== b) return true;
      if (gates.has(a) && !seen.has(a)) { seen.add(a); todo.push(a); }
    }
    return false;
  };
  return boxes.filter((b) => !fed(b));
}

/** a run setting saved before "จำนวนและเป้าหยุด" was renewed (phase 7 item 190): "พร้อมกัน n ชุด × m รอบ" */
type OldSaved = { conc?: number; rounds?: number; forever?: boolean };

/** a saved run setting as it is now: one saved before item 190 says "n at once × m rounds", which is n jobs at once
 *  and n × m pieces (or sets) in all; "วนไปเรื่อยๆ" = no limit on what goes in */
export function savedNow(x: SavedRun | (Omit<SavedRun, "atOnce" | "feedOn" | "feedN"> & OldSaved)): SavedRun {
  if ("atOnce" in x && typeof x.atOnce === "number") return x as SavedRun;
  const o = x as OldSaved & SavedRun;
  const conc = Math.max(1, o.conc ?? 1), rounds = Math.max(1, o.rounds ?? 1);
  const { conc: _c, rounds: _r, forever: _f, ...rest } = o as SavedRun & OldSaved;
  return { ...rest, atOnce: conc, feedOn: !o.forever, feedN: conc * rounds };
}

/** "จำนวนและเป้าหยุด" for the server (bodies.RunLimits): the rows of the boxes only for a run of one factory, and only
 *  of the boxes in it (boxes = the ids that run) */
export function toLimits(s: SavedRun, boxes?: string[]): RunSettings["limits"] {
  const caps = Object.fromEntries(Object.entries(s.caps ?? {})
    .filter(([b, c]) => (!boxes || boxes.includes(b)) && (c.at_once || c.take || c.good)));
  return { at_once: s.atOnce, feed: s.feedOn ? { n: s.feedN } : { all: true }, how: s.how,
    ...(boxes && Object.keys(caps).length ? { boxes: caps } : {}),
    stop: { ...(s.stOut ? { results: s.nOut } : {}), ...(s.stTok ? { tokens: s.nTok } : {}), ...(s.stTime ? { minutes: s.nTime } : {}) } };
}

/** what a saved run setting means for the server; group = the boxes of the group picked, worked out when it runs (a box
 *  put into the group later runs too); s.boxes = the boxes ticked in "หลายกล่อง" (phase 7 item 131), only those ·
 *  boxes = the boxes of the run, when its limits may have rows of boxes (a run of one factory) */
export function toSettings(s: SavedRun, workers?: string[], group?: { boxes: string[]; label: string }, boxes?: string[]): RunSettings {
  return {
    limits: toLimits(savedNow(s), boxes),
    ...(group ? { range: { boxes: group.boxes, label: group.label } } : s.boxes?.length ? { range: { boxes: s.boxes } }
      : s.from && s.to ? { range: { from: s.from, to: s.to } } : {}),
    ...(workers ? { workers } : {}),
  };
}
