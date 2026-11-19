import type { InternalNode, NodeChange } from "@xyflow/react";
import { placeInGroup } from "./model";
import type { AnvilEdge, AnvilNode, GroupData } from "./types";

// ---------- the port names of a group are a wall (phase 7 item 141) ----------
/** A piece moved inside an open group (dragged, or nudged with the arrow keys) does not stand on the group's
 *  columns of port names nor on the lane beside them: it stops at their edge, or under them, whichever is
 *  nearer to where the mouse put it (model.ts `placeInGroup`). Each piece on its own: several dragged together
 *  that reach the wall at different times may close up a little. */
export function keepOffPorts(changes: NodeChange<AnvilNode>[], lookup: Lookup): NodeChange<AnvilNode>[] {
  let changed = false;
  const out = changes.map((c) => {
    if (c.type !== "position" || !c.position) return c;
    const n = lookup.get(c.id);
    const g = n?.parentId ? lookup.get(n.parentId) : undefined;
    if (!n || !g || g.type !== "group") return c;
    const gd = g.data as GroupData;
    if (gd.collapsed) return c;
    const at = placeInGroup(gd, sizeOf(g).w, c.position, sizeOf(n));
    if (Math.abs(at.x - c.position.x) < 0.01 && Math.abs(at.y - c.position.y) < 0.01) return c;
    changed = true;
    return { ...c, position: at };
  });
  return changed ? out : changes;
}

// ---------- soft snap while dragging ----------
// A dragged box, gate or group is pulled a little so a pipe comes out straight, or its edge or middle lines up
// with a piece next to it. The pull is weak: drag on past it and the piece goes where the mouse is; hold Alt
// to drag with no pull at all (owner 11 Nov 2026: "มีช่วย snap ดูดเบาๆ แต่ไม่ได้บังคับมาก ถ้าสะบัดเม้าท์แรงกว่า
// แรงดูด ก็ยังสามารถวางได้อยู่").

/** how far the pull reaches, in screen pixels (the same at every zoom) */
export const PIPE_PULL = 12;
export const EDGE_PULL = 7;

/** a line drawn while a snap holds, in flow coordinates */
export type Guide = { kind: "pipe" | "line"; x1: number; y1: number; x2: number; y2: number };
/** two lists of lines that draw the same */
export const sameGuides = (a: Guide[], b: Guide[]) => a.length === b.length && a.every((g, i) => {
  const h = b[i];
  return g.kind === h.kind && g.x1 === h.x1 && g.y1 === h.y1 && g.x2 === h.x2 && g.y2 === h.y2;
});

type Box = { x: number; y: number; w: number; h: number };
type Lookup = Map<string, InternalNode<AnvilNode>>;

// sizes and ports are read off the board itself: React Flow drops a node's port positions whenever the node is
// handed to it again without its measured size, which this editor does on every change (seen 11 Nov 2026)
const nodeEl = (id: string) => document.querySelector<HTMLElement>(`.react-flow__node[data-id="${CSS.escape(id)}"]`);

const sizeOf = (n: InternalNode<AnvilNode>) => {
  const w = n.measured?.width ?? n.width, h = n.measured?.height ?? n.height;
  if (w && h) return { w, h };
  const el = nodeEl(n.id);
  return { w: el?.offsetWidth ?? 0, h: el?.offsetHeight ?? 0 };
};

/** the middle of a port, relative to its node */
function handleAt(n: InternalNode<AnvilNode>, handleId: string | null | undefined, zoom: number) {
  const hb = n.internals.handleBounds;
  const all = [...(hb?.source ?? []), ...(hb?.target ?? [])];
  const h = handleId == null ? all[0] : all.find((x) => x.id === handleId);
  if (h) return { x: h.x + h.width / 2, y: h.y + h.height / 2 };
  const el = nodeEl(n.id);
  const sel = `.react-flow__handle[data-nodeid="${CSS.escape(n.id)}"]` + (handleId == null ? "" : `[data-handleid="${CSS.escape(handleId)}"]`);
  const he = el?.ownerDocument.querySelector<HTMLElement>(sel);
  if (!el || !he) return null;
  const nr = el.getBoundingClientRect(), hr = he.getBoundingClientRect();
  return { x: (hr.x + hr.width / 2 - nr.x) / zoom, y: (hr.y + hr.height / 2 - nr.y) / zoom };
}

/**
 * Pull the position changes of a drag toward the nearest straight pipe or lined-up edge.
 * Returns the changes (moved by the pull) and the guide lines to draw. `view` is the part of the board on screen:
 * only pieces in it pull, so nothing far away tugs at the piece in your hand.
 */
export function snapDrag(changes: NodeChange<AnvilNode>[], lookup: Lookup, edges: AnvilEdge[], zoom: number, view: Box) {
  const moves = changes.filter((c): c is Extract<NodeChange<AnvilNode>, { type: "position" }> =>
    c.type === "position" && !!c.position && lookup.has(c.id));
  if (!moves.length) return { changes, guides: [] as Guide[] };

  const parentAbs = (n: InternalNode<AnvilNode>) =>
    n.parentId ? lookup.get(n.parentId)?.internals.positionAbsolute ?? { x: 0, y: 0 } : { x: 0, y: 0 };

  // how far each dragged piece moves this step; what is inside a dragged group moves with it
  const delta = new Map<string, { x: number; y: number }>();
  for (const c of moves) {
    const n = lookup.get(c.id)!;
    const p = parentAbs(n), was = n.internals.positionAbsolute;
    delta.set(c.id, { x: p.x + c.position!.x - was.x, y: p.y + c.position!.y - was.y });
  }
  const movingDelta = (id: string): { x: number; y: number } | null => {
    for (let cur: string | undefined = id; cur; cur = lookup.get(cur)?.parentId) {
      const d = delta.get(cur);
      if (d) return d;
    }
    return null;
  };
  const ancestors = new Set<string>();
  for (const c of moves) for (let p = lookup.get(c.id)?.parentId; p; p = lookup.get(p)?.parentId) ancestors.add(p);

  /** where a piece is after this step, before the pull */
  const boxOf = (n: InternalNode<AnvilNode>): Box => {
    const d = movingDelta(n.id) ?? { x: 0, y: 0 };
    const { w, h } = sizeOf(n);
    return { x: n.internals.positionAbsolute.x + d.x, y: n.internals.positionAbsolute.y + d.y, w, h };
  };
  const inView = (b: Box) => b.x < view.x + view.w && b.x + b.w > view.x && b.y < view.y + view.h && b.y + b.h > view.y;

  const pipeR = PIPE_PULL / zoom, edgeR = EDGE_PULL / zoom;
  // the best pull on each axis: [distance to move, how strong a reason]
  const best: { x: { d: number; score: number } | null; y: { d: number; score: number } | null } = { x: null, y: null };
  const pull = (axis: "x" | "y", d: number, r: number) => {
    const score = Math.abs(d) / r, b = best[axis];
    if (score <= 1 && (!b || score < b.score)) best[axis] = { d, score };
  };
  const tryX = (d: number, r: number) => pull("x", d, r);
  const tryY = (d: number, r: number) => pull("y", d, r);

  // 1) pipes: a pipe between a moving piece and a still one comes out straight when both ports are level
  type Pipe = { mover: InternalNode<AnvilNode>; mh: { x: number; y: number }; still: InternalNode<AnvilNode>; sh: { x: number; y: number }; forward: boolean };
  const pipes: Pipe[] = [];
  for (const e of edges) {
    if (e.hidden) continue;
    const s = lookup.get(e.source), t = lookup.get(e.target);
    if (!s || !t || s.hidden || t.hidden || e.source === e.target) continue;
    const sm = !!movingDelta(s.id), tm = !!movingDelta(t.id);
    if (sm === tm) continue;
    const sh = handleAt(s, e.sourceHandle, zoom), th = handleAt(t, e.targetHandle, zoom);
    if (!sh || !th) continue;
    const sb = boxOf(s), tb = boxOf(t);
    const from = { x: sb.x + sh.x, y: sb.y + sh.y }, to = { x: tb.x + th.x, y: tb.y + th.y };
    if (to.x <= from.x) continue; // a pipe that runs back is drawn as a loop, never straight
    if (sm) pipes.push({ mover: s, mh: from, still: t, sh: to, forward: true });
    else pipes.push({ mover: t, mh: to, still: s, sh: from, forward: false });
  }
  for (const p of pipes) tryY(p.sh.y - p.mh.y, pipeR);
  const pipeHeld = !!best.y; // a straight pipe is what the pull is for: up and down, it wins over a lined-up edge

  // 2) edges and middles of the moving pieces against still pieces on screen
  const movers = moves.map((c) => lookup.get(c.id)!).filter((n) => !n.hidden);
  const stills: Box[] = [];
  for (const n of lookup.values()) {
    if (n.hidden || movingDelta(n.id) || ancestors.has(n.id)) continue;
    const b = boxOf(n);
    if (b.w && b.h && inView(b)) stills.push(b);
  }
  const xs = (b: Box) => [b.x, b.x + b.w / 2, b.x + b.w];
  const ys = (b: Box) => [b.y, b.y + b.h / 2, b.y + b.h];
  for (const m of movers) {
    const mb = boxOf(m);
    for (const o of stills) {
      xs(mb).forEach((v, i) => tryX(xs(o)[i] - v, edgeR));
      if (!pipeHeld) ys(mb).forEach((v, i) => tryY(ys(o)[i] - v, edgeR));
    }
  }

  if (!best.x && !best.y) return { changes, guides: [] as Guide[] };
  const dx = best.x?.d ?? 0, dy = best.y?.d ?? 0;

  const out = changes.map((c) => c.type === "position" && c.position && delta.has(c.id)
    ? { ...c, position: { x: c.position.x + dx, y: c.position.y + dy } } : c);

  // the lines that hold after the pull
  const guides: Guide[] = [];
  const near = (a: number, b: number) => Math.abs(a - b) < 0.5;
  if (best.y) for (const p of pipes) {
    if (!near(p.mh.y + dy, p.sh.y)) continue;
    const a = p.mh.x + dx, b = p.sh.x;
    guides.push({ kind: "pipe", x1: Math.min(a, b), y1: p.sh.y, x2: Math.max(a, b), y2: p.sh.y });
  }
  for (const m of movers) {
    const mb0 = boxOf(m), mb = { ...mb0, x: mb0.x + dx, y: mb0.y + dy };
    for (const o of stills) {
      if (best.x) xs(mb).forEach((v, i) => {
        if (near(v, xs(o)[i])) guides.push({ kind: "line", x1: v, y1: Math.min(mb.y, o.y) - 8, x2: v, y2: Math.max(mb.y + mb.h, o.y + o.h) + 8 });
      });
      if (best.y) ys(mb).forEach((v, i) => {
        if (near(v, ys(o)[i])) guides.push({ kind: "line", x1: Math.min(mb.x, o.x) - 8, y1: v, x2: Math.max(mb.x + mb.w, o.x + o.w) + 8, y2: v });
      });
    }
  }
  return { changes: out, guides };
}
