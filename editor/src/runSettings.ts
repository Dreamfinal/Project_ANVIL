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

/** what a saved run setting means for the server; group = the boxes of the group picked, worked out when it runs (a box
 *  put into the group later runs too); s.boxes = the boxes ticked in "หลายกล่อง" (phase 7 item 131), only those */
export function toSettings(s: SavedRun, workers?: string[], group?: { boxes: string[]; label: string }): RunSettings {
  return {
    series: { conc: s.conc, rounds: s.rounds, forever: s.forever, how: s.how,
      targets: { ...(s.stOut ? { results: s.nOut } : {}), ...(s.stTok ? { tokens: s.nTok } : {}), ...(s.stTime ? { minutes: s.nTime } : {}) } },
    ...(group ? { range: { boxes: group.boxes, label: group.label } } : s.boxes?.length ? { range: { boxes: s.boxes } }
      : s.from && s.to ? { range: { from: s.from, to: s.to } } : {}),
    ...(workers ? { workers } : {}),
  };
}
