import { ConnectionMode, Position, type InternalNode, type ReactFlowState } from "@xyflow/react";
import { getEdgePosition } from "@xyflow/system";

/** Pipes drawn as right-angled rails instead of curves, so they do not cross boxes or each other
 *  (owner 9 Nov 2026: "ไม่อยากให้เส้นซ้อนกันเป็นใยแมงมุม … เรียงสวยงามแบบเวิร์กโฟลว์").
 *
 *  - A pipe whose way is clear goes straight across, and turns down/up only just before the port it enters.
 *  - A pipe that would run through a box drops just after it leaves, runs along a rail under the boxes,
 *    and rises just before the port it enters.
 *  - Pipes into the same port share one rail and one rise (they merge like a bus). Rails that overlap get
 *    their own height: the shorter rail is closer to the boxes, so rails nest instead of crossing.
 *  - Pipes that go backwards (right to left) stay curves.
 *  A route is a flat list of absolute points: x0, y0, x1, y1, … */
export type Route = number[];

const PAD = 6;          // a pipe this close to a box counts as touching it
const LANE_GAP = 18;    // rails are this far apart
const UNDER = 22;       // the first rail is this far under the boxes
const MIN_RUN = 36;     // shorter than this (or backwards): keep the curve
const TURN = 18;        // the last turn is this far before the port
const STEP = 10;        // each port of a box turns 10 further out, so turns do not overlap

type Rect = { x: number; y: number; r: number; b: number };
type Seg = {
  id: string; bus: string; sx: number; sy: number; tx: number; ty: number;
  dropX: number; riseX: number; avoid: Rect[]; floor: number; lane: boolean;
};

function rectOf(n: InternalNode): Rect {
  const { x, y } = n.internals.positionAbsolute;
  return { x, y, r: x + (n.measured.width ?? 0), b: y + (n.measured.height ?? 0) };
}

/** Rank of this handle among the node's handles on the same side, top to bottom. */
function rank(n: InternalNode, type: "source" | "target", id: string | null | undefined) {
  const all = n.internals.handleBounds?.[type] ?? [];
  const me = all.find((h) => h.id === (id ?? null));
  if (!me) return { r: 0, n: 1 };
  const side = all.filter((h) => Math.abs(h.x - me.x) < 30).sort((a, b) => a.y - b.y);
  return { r: Math.max(0, side.indexOf(me)), n: side.length };
}

/** Does an axis-aligned piece of pipe run through the box? */
function hits(a: Rect, x1: number, y1: number, x2: number, y2: number) {
  const lx = Math.min(x1, x2), hx = Math.max(x1, x2), ly = Math.min(y1, y2), hy = Math.max(y1, y2);
  return hx > a.x - PAD && lx < a.r + PAD && hy > a.y - PAD && ly < a.b + PAD;
}

function pathHits(pts: Route, avoid: Rect[]) {
  for (let i = 0; i + 3 < pts.length; i += 2) {
    if (avoid.some((a) => hits(a, pts[i], pts[i + 1], pts[i + 2], pts[i + 3]))) return true;
  }
  return false;
}

function ancestors(lookup: Map<string, InternalNode>, id: string) {
  const out = new Set<string>();
  let cur = lookup.get(id)?.parentId;
  while (cur && !out.has(cur)) { out.add(cur); cur = lookup.get(cur)?.parentId; }
  return out;
}

export function computeRoutes(s: ReactFlowState): Map<string, Route | null> {
  const lookup = s.nodeLookup as Map<string, InternalNode>;
  const visible = [...lookup.values()].filter((n) => !n.hidden && n.measured.width && n.measured.height);
  const segs: Seg[] = [];
  const out = new Map<string, Route | null>();
  for (const e of s.edges) {
    if (e.hidden) continue;
    const sn = lookup.get(e.source), tn = lookup.get(e.target);
    const pos = sn && tn && getEdgePosition({
      id: e.id, sourceNode: sn, sourceHandle: e.sourceHandle ?? null, targetNode: tn,
      targetHandle: e.targetHandle ?? null, connectionMode: ConnectionMode.Strict,
    });
    if (!sn || !tn || !pos || pos.sourcePosition !== Position.Right || pos.targetPosition !== Position.Left
      || pos.targetX - pos.sourceX < MIN_RUN) { out.set(e.id, null); continue; }
    const { sourceX: sx, sourceY: sy, targetX: tx, targetY: ty } = pos;
    const up = new Set([...ancestors(lookup, e.source), ...ancestors(lookup, e.target)]);
    const skip = new Set([...up, e.source, e.target]);
    const avoid = visible.filter((n) => !skip.has(n.id)).map(rectOf);
    // the rail runs under the boxes it passes, and under the two ends unless one holds the other
    const ends = [sn, tn].filter((n) => !up.has(n.id)).map(rectOf);
    const src = rank(sn, "source", e.sourceHandle), tgt = rank(tn, "target", e.targetHandle);
    let riseX = tx - TURN - (tgt.n - 1 - tgt.r) * STEP;
    if (riseX <= sx + 4) riseX = (sx + tx) / 2;
    let dropX = sx + TURN - 4 + (src.n - 1 - src.r) * STEP;
    if (dropX >= riseX - 4) dropX = (sx + riseX) / 2;
    const direct: Route = Math.abs(sy - ty) < 1 ? [sx, sy, tx, ty] : [sx, sy, riseX, sy, riseX, ty, tx, ty];
    const lane = pathHits(direct, avoid);
    const under = [...avoid, ...ends].filter((a) => a.r > dropX && a.x < riseX && a.b > Math.min(sy, ty));
    const floor = Math.max(sy, ty, ...under.map((a) => a.b)) + UNDER;
    segs.push({ id: e.id, bus: `${e.target}|${e.targetHandle ?? ""}`, sx, sy, tx, ty, dropX, riseX, avoid, floor, lane });
    if (!lane) out.set(e.id, direct);
  }

  // one rail per port that needs one; shorter rails first so they sit closer to the boxes
  type Bus = { from: number; to: number; floor: number; y: number };
  const buses = new Map<string, Bus>();
  for (const g of segs) {
    if (!g.lane) continue;
    const b = buses.get(g.bus);
    if (b) { b.from = Math.min(b.from, g.dropX); b.to = Math.max(b.to, g.riseX); b.floor = Math.max(b.floor, g.floor); }
    else buses.set(g.bus, { from: g.dropX, to: g.riseX, floor: g.floor, y: g.floor });
  }
  const placed: Bus[] = [];
  for (const b of [...buses.values()].sort((p, q) => (p.to - p.from) - (q.to - q.from))) {
    b.y = b.floor;
    for (let guard = 0; guard < 100; guard++) {
      const clash = placed.find((o) => o.from < b.to && b.from < o.to && Math.abs(o.y - b.y) < LANE_GAP);
      if (!clash) break;
      b.y = clash.y + LANE_GAP;
    }
    placed.push(b);
  }
  for (const g of segs) {
    if (!g.lane) continue;
    const y = buses.get(g.bus)!.y;
    out.set(g.id, [g.sx, g.sy, g.dropX, g.sy, g.dropX, y, g.riseX, y, g.riseX, g.ty, g.tx, g.ty]);
  }
  return out;
}

// one plan per change of the flow, shared by every pipe (each pipe asks for its own route)
let memo: { nodes: unknown; edges: unknown; lookup: unknown; size: number; routes: Map<string, Route | null> } | null = null;
export function routeOf(s: ReactFlowState, id: string): Route | null {
  if (!memo || memo.nodes !== s.nodes || memo.edges !== s.edges || memo.lookup !== s.nodeLookup || memo.size !== s.nodeLookup.size) {
    memo = { nodes: s.nodes, edges: s.edges, lookup: s.nodeLookup, size: s.nodeLookup.size, routes: computeRoutes(s) };
  }
  return memo.routes.get(id) ?? null;
}

export const sameRoute = (a: Route | null, b: Route | null) =>
  a === b || (!!a && !!b && a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) < 0.5));

/** SVG path through the points, corners rounded; and where its label goes (middle of the longest piece). */
export function railPath(pts: Route): [string, number, number] {
  let d = `M ${pts[0]} ${pts[1]}`;
  for (let i = 2; i + 3 < pts.length; i += 2) {
    const [px, py, x, y, nx, ny] = [pts[i - 2], pts[i - 1], pts[i], pts[i + 1], pts[i + 2], pts[i + 3]];
    const r = Math.min(8, Math.hypot(x - px, y - py) / 2, Math.hypot(nx - x, ny - y) / 2);
    const ax = x - Math.sign(x - px) * r, ay = y - Math.sign(y - py) * r;
    const bx = x + Math.sign(nx - x) * r, by = y + Math.sign(ny - y) * r;
    d += ` L ${ax} ${ay} Q ${x} ${y} ${bx} ${by}`;
  }
  d += ` L ${pts[pts.length - 2]} ${pts[pts.length - 1]}`;
  let best = 0, lx = pts[0], ly = pts[1];
  for (let i = 0; i + 3 < pts.length; i += 2) {
    const len = Math.abs(pts[i + 2] - pts[i]) + Math.abs(pts[i + 3] - pts[i + 1]);
    if (len > best) { best = len; lx = (pts[i] + pts[i + 2]) / 2; ly = (pts[i + 1] + pts[i + 3]) / 2; }
  }
  return [d, lx, ly];
}
