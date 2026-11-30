import type { BoxLimit, RunSettings, SavedRun } from "./api";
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
/** a box's row saved before item 207 may still have its "Input" (take) */
type OldCaps = Record<string, BoxLimit & { take?: number }>;

/** saved new pieces: what a run setting saved before item 207 put in (src missing = new pieces, as ▾ ran them then) */
const savedNew = (src: SavedRun["src"]) => src === undefined || src === "new" || src === "both";

/** a saved run setting as it is now. One saved before item 190 says "n at once × m rounds", which is n jobs at once
 *  and n × m pieces (or sets) in all; "วนไปเรื่อยๆ" = no limit on what goes in. One saved before item 207 counted new
 *  pieces in sets ("Input n ชุด"): no limit = "ส่งซ้ำ", a number = "ส่งครั้งเดียว", the smaller way (หลักที่ 2; the run
 *  window says so, oldSets), and a box's "Input" is dropped (a row left with nothing goes too). */
export function savedNow(x: SavedRun | (Omit<SavedRun, "atOnce" | "feedOn" | "feedN" | "repeat"> & OldSaved)): SavedRun {
  let r: SavedRun;
  if ("atOnce" in x && typeof x.atOnce === "number") r = x as SavedRun;
  else {
    const o = x as OldSaved & SavedRun;
    const conc = Math.max(1, o.conc ?? 1), rounds = Math.max(1, o.rounds ?? 1);
    const { conc: _c, rounds: _r, forever: _f, ...rest } = o as SavedRun & OldSaved;
    r = { ...rest, atOnce: conc, feedOn: !o.forever, feedN: conc * rounds };
  }
  if (typeof r.repeat !== "boolean") {
    const nw = savedNew(r.src);
    r = { ...r, repeat: nw && !r.feedOn, ...(nw ? { feedOn: true, feedN: 1 } : {}) };
  }
  if (r.caps) {
    const caps = Object.fromEntries(Object.entries(r.caps as OldCaps)
      .map(([b, { take: _t, ...row }]) => [b, row] as const).filter(([, row]) => row.at_once || row.good));
    r = { ...r, caps };
  }
  return r;
}

/** a run setting saved before item 207 that put in more than one set of new pieces: how many (it now puts them in
 *  once, and the run window says so) */
export function oldSets(x: SavedRun): number | null {
  const o = x as Partial<SavedRun> & OldSaved;
  if (typeof o.repeat === "boolean" || !savedNew(o.src)) return null;
  const n = typeof o.feedN === "number" ? (o.feedOn === false ? null : o.feedN)
    : o.forever ? null : Math.max(1, o.conc ?? 1) * Math.max(1, o.rounds ?? 1);
  return n != null && n > 1 ? n : null;
}

/** "จำนวนและเป้าหยุด" for the server (bodies.RunLimits): the rows of the boxes only for a run of one factory, and only
 *  of the boxes in it (boxes = the ids that run). hasNew = the run puts new pieces in: then feed counts their sets,
 *  once or "ส่งซ้ำ" (all); else the waiting pieces it takes (phase 7 item 207) */
export function toLimits(s: SavedRun, hasNew: boolean, boxes?: string[]): RunSettings["limits"] {
  const caps = Object.fromEntries(Object.entries(s.caps ?? {})
    .filter(([b, c]) => (!boxes || boxes.includes(b)) && (c.at_once || c.good)));
  const feed = hasNew ? (s.repeat ? { all: true as const } : { n: 1 }) : s.feedOn ? { n: s.feedN } : { all: true as const };
  return { at_once: s.atOnce, feed, how: s.how,
    ...(boxes && Object.keys(caps).length ? { boxes: caps } : {}),
    stop: { ...(s.stOut ? { results: s.nOut } : {}), ...(s.stTok ? { tokens: s.nTok } : {}), ...(s.stTime ? { minutes: s.nTime } : {}),
      ...(s.stFail ? { failed: s.nFail ?? 1 } : {}),
      ...(s.stStore && s.storeGate ? { store: { gate: s.storeGate, n: s.nStore ?? 1 } } : {}) },
    ...(s.loop ? { loop: true as const, ...(s.gapOn ? { gap: { min: s.gapMin ?? 7, max: s.gapMax ?? 15 } } : {}) } : {}),
    ...(s.paceOn ? { pace: { min: s.paceMin ?? 7, max: s.paceMax ?? 15 } } : {}) };
}

/** what a saved run setting means for the server; hasNew = new pieces go in (toLimits) · group = the boxes of the group
 *  picked, worked out when it runs (a box put into the group later runs too); s.boxes = the boxes ticked in "หลายกล่อง"
 *  (phase 7 item 131), only those · boxes = the boxes of the run, when its limits may have rows of boxes (a run of one
 *  factory) */
export function toSettings(s: SavedRun, hasNew: boolean, workers?: string[], group?: { boxes: string[]; label: string }, boxes?: string[]): RunSettings {
  return {
    limits: toLimits(savedNow(s), hasNew, boxes),
    ...(group ? { range: { boxes: group.boxes, label: group.label } } : s.boxes?.length ? { range: { boxes: s.boxes } }
      : s.from && s.to ? { range: { from: s.from, to: s.to } } : {}),
    ...(workers ? { workers } : {}),
  };
}
