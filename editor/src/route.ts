import { ConnectionMode, Position, type InternalNode, type ReactFlowState } from "@xyflow/react";
import { getEdgePosition } from "@xyflow/system";
import { GROUP_HEAD, PORT_HEAD, ROW } from "./model";

/** Pipes laid like water pipes (owner 9 Nov 2026): right-angled, never crossing each other, never running on
 *  top of each other, never through a box or over a port's name, so every pipe can be followed from where it
 *  starts to where it goes ("เหมือนงานวางท่อน้ำ ท่อน้ำมันทับกันไม่ได้ มันต้องไล่เห็นเลยว่า จากไหน ไหลไปไหน").
 *
 *  How: the canvas becomes a grid of lines STEP apart (plus a line through every port and along every box
 *  side). Pipes are laid one at a time, shortest first, each by the cheapest way over the grid (A*):
 *  length + a price for every turn. A piece of grid a pipe already uses is solid for the others: they may not
 *  run along it or turn on it, and crossing it costs so much that it only happens when there is no way round.
 *  Pipes into the same port may share their last stretch, so they join like a manifold.
 *  A pipe leaves its port to the right and enters the next one from the left, STUB long and straight.
 *  Where a pipe has to cross another one after all, it gets a bridge there: a small hop over the other pipe
 *  (owner 9 Nov 2026: "สะพานข้ามท่อ" like the pipe bridges of Oxygen Not Included), so it is plain that the two
 *  do not join.
 *  A route: pts = a flat list of absolute points x0, y0, x1, y1, …; hops = the points where it bridges another
 *  pipe (null = no way found: the pipe is a curve). */
export type Route = { pts: number[]; hops: number[] };

const PAD = 8;        // pipes keep this far from boxes and names
const STEP = 10;      // the grid: pipes side by side are this far apart
const STUB = 14;      // straight out of / into a port
const BEND = 30;      // a turn costs as much as 30 of length, so pipes turn little
const CROSS = 250;    // crossing another pipe (with a bridge): only when going round is longer than this
const BACK = 1.5;     // going right to left costs this much more: pipes do not wander behind the boxes
const EARLY = 0.02;   // a little for every unit run along the row it leaves on: pipes turn soon after leaving,
                      // which leaves the room near the ports for the pipes laid after
const SHARE = 0.25;   // along a pipe into the same port: cheap, so they join
const NEAR = 3;       // second try only: every unit run closer than PAD to a box or a name costs this much more
const MARGIN = 300;   // room around everything for pipes that go round
const LIMIT = 600000; // grid steps one pipe may look at

type Rect = { x: number; y: number; r: number; b: number; skipBy?: string };
/** fixed: the corners of a pipe laid by hand (it is not routed, the others go round it) */
type Plan = { id: string; sx: number; sy: number; tx: number; ty: number; bus: number; home: string | null; len: number; fixed?: number[] };

// ---------- pipes laid by hand (owner 10 Nov 2026: "แบบลากขึ้นลากลงได้") ----------

/** The points of a pipe laid by hand: out of its port level, then each lane value in turn moves the pipe to
 *  that x (an upright piece) or that y (a level piece), and last level into its target port. */
export function lanePoints(sx: number, sy: number, tx: number, ty: number, lane: number[]): number[] {
  const pts = [sx, sy];
  let x = sx, y = sy;
  if (!lane.length) {
    if (Math.abs(sy - ty) < 0.5) return [sx, sy, tx, ty];
    x = (sx + tx) / 2; return [sx, sy, x, sy, x, ty, tx, ty];
  }
  lane.forEach((v, i) => { if (i % 2 === 0) x = sx + v; else y = sy + v; pts.push(x, y); });
  pts.push(x, ty, tx, ty);
  return dedupe(pts);
}

/** drop points on a straight line and pieces of no length */
function dedupe(pts: number[]): number[] {
  const out = [pts[0], pts[1]];
  for (let k = 2; k < pts.length; k += 2) {
    const [x, y] = [pts[k], pts[k + 1]];
    const [px, py] = [out[out.length - 2], out[out.length - 1]];
    if (Math.abs(x - px) < 0.5 && Math.abs(y - py) < 0.5) continue;
    if (out.length >= 4 && k + 2 < pts.length) {
      const [qx, qy] = [out[out.length - 4], out[out.length - 3]];
      if ((Math.abs(qx - px) < 0.5 && Math.abs(px - x) < 0.5) || (Math.abs(qy - py) < 0.5 && Math.abs(py - y) < 0.5)) { out[out.length - 2] = x; out[out.length - 1] = y; continue; }
    }
    out.push(x, y);
  }
  return out;
}

/** The lane of a right-angled route (to start laying it by hand from where the auto layout put it), or null
 *  when the route is not level out of and into its ports. */
export function laneOf(pts: number[]): number[] | null {
  const n = pts.length / 2;
  if (n < 2) return null;
  const sx = pts[0], sy = pts[1];
  const corners: [number, number][] = [];
  for (let k = 1; k < n - 1; k++) corners.push([pts[2 * k], pts[2 * k + 1]]);
  if (!corners.length) return [];
  if (corners.length % 2 || Math.abs(corners[0][1] - sy) > 0.5) return null;
  const lane: number[] = [];
  for (let i = 0; i < corners.length - 1; i++) lane.push(i % 2 === 0 ? corners[i][0] - sx : corners[i + 1][1] - sy);
  return lane;
}

function rectOf(n: InternalNode): Rect {
  const { x, y } = n.internals.positionAbsolute;
  return { x, y, r: x + (n.measured.width ?? 0), b: y + (n.measured.height ?? 0) };
}

function ancestors(lookup: Map<string, InternalNode>, id: string | null) {
  const out = new Set<string>();
  let cur = id;
  while (cur && !out.has(cur)) { out.add(cur); cur = lookup.get(cur)?.parentId ?? null; }
  return out;
}

/** The columns of port names inside an open group: pipes go round them. */
function nameColumns(n: InternalNode): Rect[] {
  const at = n.internals.positionAbsolute, hb = n.internals.handleBounds;
  const out: Rect[] = [];
  const g = rectOf(n);
  for (const [list, side] of [[hb?.source ?? [], "in"], [hb?.target ?? [], "out"]] as const) {
    const inner = list.filter((h) => h.id?.endsWith(":inner"));
    if (!inner.length) continue;
    const cx = (h: (typeof inner)[number]) => at.x + h.x + h.width / 2;
    const cy = (h: (typeof inner)[number]) => at.y + h.y + h.height / 2;
    const ys = inner.map(cy), xs = inner.map(cx);
    const y = Math.min(...ys) - ROW / 2 - PORT_HEAD, b = Math.max(...ys) + ROW / 2;
    out.push(side === "in" ? { x: g.x, y, r: Math.max(...xs), b } : { x: Math.min(...xs), y, r: g.r, b });
  }
  return out;
}

/** Grid lines: exact ones (ports, box sides) and filler STEP apart; lines closer than 5 merge. */
function lines(exact: number[], soft: number[], lo: number, hi: number) {
  const all = [...exact.map((v) => [v, 2] as const), ...soft.map((v) => [v, 1] as const), [lo, 0] as const, [hi, 0] as const]
    .sort((a, b) => a[0] - b[0]);
  const kept: [number, number][] = [];
  for (const [v, p] of all) {
    const last = kept[kept.length - 1];
    if (last && v - last[0] < 0.5) continue;                       // the same line
    if (last && v - last[0] < 5 && !(p === 2 && last[1] === 2)) {   // too close: the more exact one stays
      if (p > last[1]) kept[kept.length - 1] = [v, p];
      continue;
    }
    kept.push([v, p]);
  }
  const out: number[] = [];
  for (let i = 0; i < kept.length; i++) {
    out.push(kept[i][0]);
    const next = kept[i + 1];
    if (!next) break;
    const gap = next[0] - kept[i][0];
    const k = Math.round(gap / STEP);
    for (let j = 1; j < k; j++) out.push(kept[i][0] + (gap * j) / k);
  }
  return out;
}

function nearest(arr: number[], v: number) {
  let lo = 0, hi = arr.length - 1;
  while (lo < hi) { const m = (lo + hi) >> 1; if (arr[m] < v) lo = m + 1; else hi = m; }
  return lo > 0 && Math.abs(arr[lo - 1] - v) <= Math.abs(arr[lo] - v) ? lo - 1 : lo;
}

/** A small binary heap of (priority, value). */
class Heap {
  private p: number[] = []; private v: number[] = [];
  get size() { return this.v.length; }
  push(pri: number, val: number) {
    const p = this.p, v = this.v; let i = v.length; p.push(pri); v.push(val);
    while (i > 0) { const up = (i - 1) >> 1; if (p[up] <= pri) break; p[i] = p[up]; v[i] = v[up]; i = up; }
    p[i] = pri; v[i] = val;
  }
  pop() {
    const p = this.p, v = this.v, top = v[0], lp = p.pop()!, lv = v.pop()!, n = v.length;
    if (n) {
      let i = 0;
      for (;;) {
        let c = 2 * i + 1; if (c >= n) break;
        if (c + 1 < n && p[c + 1] < p[c]) c++;
        if (p[c] >= lp) break;
        p[i] = p[c]; v[i] = v[c]; i = c;
      }
      p[i] = lp; v[i] = lv;
    }
    return top;
  }
}

export function computeRoutes(s: ReactFlowState): Map<string, Route | null> {
  const lookup = s.nodeLookup as Map<string, InternalNode>;
  const visible = [...lookup.values()].filter((n) => !n.hidden && n.measured.width && n.measured.height);
  const out = new Map<string, Route | null>();
  if (!visible.length) return out;

  // what pipes go round: every box, gate and group (a pipe inside a group skips that group), and the name columns
  const obs: Rect[] = [];
  for (const n of visible) {
    obs.push({ ...rectOf(n), skipBy: n.id });
    if (n.type === "group") obs.push(...nameColumns(n));
  }

  // pipes that share a port make one network (they may join like a manifold): out of the same port, or into
  // the same port. Each network is one "bus" number
  const parent = new Map<string, string>();
  const find = (k: string): string => { let r = k; while (parent.get(r) && parent.get(r) !== r) r = parent.get(r)!; parent.set(k, r); return r; };
  const join = (a: string, b: string) => { parent.set(find(a), find(b)); };
  for (const e of s.edges) {
    const sk = `S:${e.source}|${e.sourceHandle ?? ""}`, tk = `T:${e.target}|${e.targetHandle ?? ""}`;
    if (!parent.has(sk)) parent.set(sk, sk);
    if (!parent.has(tk)) parent.set(tk, tk);
    join(sk, tk);
  }
  const plans: Plan[] = [];
  const busId = new Map<string, number>();
  for (const e of s.edges) {
    if (e.hidden) continue;
    const sn = lookup.get(e.source), tn = lookup.get(e.target);
    const pos = sn && tn && getEdgePosition({
      id: e.id, sourceNode: sn, sourceHandle: e.sourceHandle ?? null, targetNode: tn,
      targetHandle: e.targetHandle ?? null, connectionMode: ConnectionMode.Strict,
    });
    if (!sn || !tn || !pos || pos.sourcePosition !== Position.Right || pos.targetPosition !== Position.Left) { out.set(e.id, null); continue; }
    // where the pipe lives: inside the group whose inner port it uses, else beside its box
    const home = (n: InternalNode, h: string | null | undefined) => (h?.endsWith(":inner") ? n.id : n.parentId ?? null);
    const key = find(`T:${e.target}|${e.targetHandle ?? ""}`);
    if (!busId.has(key)) busId.set(key, busId.size + 1);
    const { sourceX: sx, sourceY: sy, targetX: tx, targetY: ty } = pos;
    const lane = (e.data as { lane?: number[] } | undefined)?.lane;
    plans.push({ id: e.id, sx, sy, tx, ty, bus: busId.get(key)!, home: home(sn, e.sourceHandle) ?? home(tn, e.targetHandle),
      len: Math.abs(tx - sx) + Math.abs(ty - sy), ...(lane ? { fixed: lanePoints(sx, sy, tx, ty, lane) } : {}) });
  }
  if (!plans.length) return out;

  // the grid
  const minX = Math.min(...visible.map((n) => rectOf(n).x)) - MARGIN, maxX = Math.max(...visible.map((n) => rectOf(n).r)) + MARGIN;
  const minY = Math.min(...visible.map((n) => rectOf(n).y)) - MARGIN, maxY = Math.max(...visible.map((n) => rectOf(n).b)) + MARGIN;
  // the corners of pipes laid by hand are grid lines too, so they can be marked as taken exactly
  const fixedXs = plans.flatMap((p) => (p.fixed ?? []).filter((_, k) => k % 2 === 0));
  const fixedYs = plans.flatMap((p) => (p.fixed ?? []).filter((_, k) => k % 2 === 1));
  // (and a line just beside every port: the second try may turn there when a box leaves no room for the stub)
  const xs = lines([...plans.flatMap((p) => [p.sx + STUB, p.tx - STUB, p.sx + 3, p.tx - 3]), ...fixedXs], obs.flatMap((o) => [o.x - PAD, o.r + PAD]),
    Math.min(minX, ...fixedXs), Math.max(maxX, ...fixedXs));
  const ys = lines([...plans.flatMap((p) => [p.sy, p.ty]), ...fixedYs], obs.flatMap((o) => [o.y - PAD, o.b + PAD]),
    Math.min(minY, ...fixedYs), Math.max(maxY, ...fixedYs));
  const NX = xs.length, NY = ys.length, N = NX * NY;
  const at = (i: number, j: number) => i * NY + j;
  // the obstacles over each grid column, to test points fast
  const overX: Rect[][] = xs.map((x) => obs.filter((o) => x > o.x - PAD && x < o.r + PAD));

  // the pieces of grid in use: owner = bus number (0 free, -1 several)
  const segH = new Int32Array(N), segV = new Int32Array(N), nodeH = new Int32Array(N), nodeV = new Int32Array(N);
  const mark = (arr: Int32Array, k: number, bus: number) => { arr[k] = arr[k] === 0 || arr[k] === bus ? bus : -1; };
  const other = (o: number, bus: number) => o !== 0 && o !== bus;

  const g = new Float64Array(2 * N), from = new Int32Array(2 * N), stamp = new Uint32Array(2 * N);
  let round = 0;
  const ends = new Map<Plan, { si: number; sj: number; ti: number; tj: number }>();
  for (const p of plans) ends.set(p, { si: nearest(xs, p.sx + STUB), sj: nearest(ys, p.sy), ti: nearest(xs, p.tx - STUB), tj: nearest(ys, p.ty) });

  // shortest first (they hug the boxes, the long ones go round them). The pipes of one box keep their places
  // in that order but swap among themselves so they nest: those that first turn up, the upper port first;
  // those that first turn down, the lower port first. Which way a pipe turns first is only known once it is
  // laid, so: lay all with a guess (up = target above), see which way each turned, lay again in that order,
  // and keep whichever has fewer crossings
  plans.sort((a, b) => a.len - b.len);
  const nest = (turn: (p: Plan) => number) => {
    const order = [...plans];
    const bySource = new Map<string, number[]>();
    order.forEach((p, i) => { const k = `${Math.round(p.sx)}`; bySource.set(k, [...(bySource.get(k) ?? []), i]); });
    const rank = (p: Plan) => { const t = turn(p); return t < 0 ? p.sy : t > 0 ? 1e6 - p.sy : -1e6; };
    for (const slots of bySource.values()) {
      if (slots.length < 2) continue;
      const mine = slots.map((i) => order[i]).sort((a, b) => rank(a) - rank(b));
      slots.forEach((slot, k) => { order[slot] = mine[k]; });
    }
    return order;
  };
  const guess = (p: Plan) => (p.ty < p.sy - 0.5 ? -1 : p.ty > p.sy + 0.5 ? 1 : 0);
  const first = layAll(nest(guess));
  const turned = (p: Plan) => { const r = first.routes.get(p.id); return r && r.pts.length > 5 ? Math.sign(r.pts[5] - r.pts[3]) : guess(p); };
  const second = layAll(nest(turned));
  return (second.crossings <= first.crossings ? second : first).routes;

  function layAll(order: Plan[]) {
    segH.fill(0); segV.fill(0); nodeH.fill(0); nodeV.fill(0);
    const routes = new Map(out);
    let crossings = 0;
    // the straight bit out of / into every port is kept free for its own pipe before any pipe is laid
    const reserve = (x0: number, x1: number, j: number, bus: number) => {
      const a = nearest(xs, Math.min(x0, x1)), b = nearest(xs, Math.max(x0, x1));
      for (let x = a; x < b; x++) { mark(segH, at(x, j), bus); mark(nodeH, at(x, j), bus); mark(nodeH, at(x + 1, j), bus); }
    };
    for (const p of order) { const e = ends.get(p)!; reserve(p.sx, xs[e.si], e.sj, p.bus); reserve(xs[e.ti], p.tx, e.tj, p.bus); }
    // pipes laid by hand are where they are: taken first, the others go round them (or bridge over them)
    for (const p of order) {
      if (!p.fixed) continue;
      const f = p.fixed;
      for (let k = 0; k + 3 < f.length; k += 2) {
        const ai = nearest(xs, f[k]), aj = nearest(ys, f[k + 1]), bi = nearest(xs, f[k + 2]), bj = nearest(ys, f[k + 3]);
        if (aj === bj) { for (let x = Math.min(ai, bi); x < Math.max(ai, bi); x++) { mark(segH, at(x, aj), p.bus); mark(nodeH, at(x, aj), p.bus); mark(nodeH, at(x + 1, aj), p.bus); } }
        else if (ai === bi) { for (let y = Math.min(aj, bj); y < Math.max(aj, bj); y++) { mark(segV, at(ai, y), p.bus); mark(nodeV, at(ai, y), p.bus); mark(nodeV, at(ai, y + 1), p.bus); } }
      }
      routes.set(p.id, { pts: f, hops: [] });
    }
    for (const p of order) {
    if (p.fixed) continue;
    const skip = ancestors(lookup, p.home);
    const box = p.home ? lookup.get(p.home) : null;
    const reg = box ? (() => { const r = rectOf(box); return { x: r.x + 2, y: r.y + GROUP_HEAD + 2, r: r.r - 2, b: r.b - 2 }; })()
      : { x: minX, y: minY, r: maxX, b: maxY };
    // 0 = free · 1 = within PAD of a box or a name · 2 = in a box / name, or out of the group the pipe lives in
    const where = (i: number, j: number) => {
      const x = xs[i], y = ys[j];
      if (x < reg.x || x > reg.r || y < reg.y || y > reg.b) return 2;
      let w = 0;
      for (const o of overX[i]) {
        if ((o.skipBy && skip.has(o.skipBy)) || y <= o.y - PAD || y >= o.b + PAD) continue;
        if (x > o.x && x < o.r && y > o.y && y < o.b) return 2;
        w = 1;
      }
      return w;
    };
    const { si, sj, ti, tj } = ends.get(p)!;
    const T = at(ti, tj);
    // its own straight bits: not walked again (no doubling back over them)
    const own = (i: number, j: number) => (j === sj && xs[i] < xs[si] - 0.5 && xs[i] > p.sx - 1)
      || (j === tj && xs[i] > xs[ti] + 0.5 && xs[i] < p.tx + 1);
    const h = (i: number, j: number) => Math.abs(xs[i] - xs[ti]) + Math.abs(ys[j] - ys[tj]);
    /** close = the second try: it may run close to boxes and names (never through one), paying for it, and it
     *  may leave / reach its port's straight bit anywhere along it, from above or below (the stub gets shorter) */
    const onStub = (i: number, j: number, which: "s" | "t") => which === "s"
      ? j === sj && xs[i] > p.sx + 0.5 && xs[i] <= xs[si] + 0.5
      : j === tj && xs[i] >= xs[ti] - 0.5 && xs[i] < p.tx - 0.5;
    const search = (close: boolean): { cost: number; way: number[] } | null => {
      round++;
      const heap = new Heap();
      const begin = (i: number, cost: number) => {
        const st = at(i, sj) * 2;
        g[st] = cost; from[st] = -1; stamp[st] = round;
        heap.push(cost + h(i, sj), st);
      };
      if (!close) begin(si, 0);
      else for (let i = 0; i < NX; i++) if (onStub(i, sj, "s") && where(i, sj) !== 2) begin(i, (xs[si] - xs[i]) * 2); // the full stub if it can
      const goal = (node: number, d: number) => {
        if (!close) return node === T && d === 0; // into the port level, never from straight above or below
        const i = (node / NY) | 0, j = node - i * NY;
        return onStub(i, j, "t") && where(i, j) !== 2;
      };
      let found = -1, looked = 0;
      while (heap.size && looked++ < LIMIT) {
        const st = heap.pop(), node = st >> 1, d = st & 1, gi = g[st];
        if (goal(node, d)) { found = st; break; }
        const i = (node / NY) | 0, j = node - i * NY;
        for (let k = 0; k < 4; k++) {
          const ni = k === 0 ? i + 1 : k === 1 ? i - 1 : i, nj = k === 2 ? j + 1 : k === 3 ? j - 1 : j;
          if (ni < 0 || ni >= NX || nj < 0 || nj >= NY) continue;
          const nd = k < 2 ? 0 : 1, nb = at(ni, nj);
          const end = close ? onStub(ni, nj, "t") : nb === T;
          const w = end && !close ? 0 : where(ni, nj);
          if (w === 2 || (!end && ((w === 1 && !close) || own(ni, nj)))) continue;
          const seg = nd === 0 ? segH[at(Math.min(i, ni), j)] : segV[at(i, Math.min(j, nj))];
          if (other(seg, p.bus)) continue;                                    // never along another pipe
          if (other(nd === 0 ? nodeH[nb] : nodeV[nb], p.bus)) continue;       // nor onto its end or turn
          const len = nd === 0 ? Math.abs(xs[ni] - xs[i]) : Math.abs(ys[nj] - ys[j]);
          let c = (seg === p.bus ? len * SHARE : len) * (k === 1 ? BACK : 1);
          if (nd === 0 && j === sj) c += len * EARLY;
          if (w === 1) c += len * NEAR;
          if (nd !== d) {
            if (other(nodeH[node], p.bus) || other(nodeV[node], p.bus)) continue; // no turning on another pipe
            c += BEND;
          }
          if (other(nd === 0 ? nodeV[nb] : nodeH[nb], p.bus)) c += CROSS;
          const ns = nb * 2 + nd, ng = gi + c;
          if (stamp[ns] === round && g[ns] <= ng) continue;
          stamp[ns] = round; g[ns] = ng; from[ns] = st;
          heap.push(ng + h(ni, nj), ns);
        }
      }
      if (found < 0) return null;
      const way: number[] = [];
      for (let st = found; st >= 0; st = from[st]) way.push(st >> 1);
      return { cost: g[found], way: way.reverse() };
    };
    // a box put right up against the port its pipe goes to (a group's exit names, owner 10 Nov 2026: "ทำไมสายมัน
    // เป็นแบบนี้อะ จูนก็ไม่ได้ แถมทับกล่องอีก") leaves no way clear by PAD: that pipe was a curve over the boxes,
    // or went all the way round. Then a second try close to the boxes: still right-angled, never through a box,
    // and it can be dragged like any other
    let best = search(false);
    if (!best || best.cost > 2 * (p.len + 4 * BEND) + 200) {
      const near = search(true);
      if (near && (!best || near.cost < best.cost)) best = near;
    }
    if (!best) { routes.set(p.id, null); continue; }
    const way = best.way;
    // where it crosses a pipe laid before it: a bridge (looked up before this pipe is laid itself)
    const hops: number[] = [];
    for (let k = 1; k < way.length; k++) {
      const a = way[k - 1], b = way[k], horiz = ((a / NY) | 0) !== ((b / NY) | 0);
      if (other(horiz ? nodeV[b] : nodeH[b], p.bus)) { const i = (b / NY) | 0; hops.push(xs[i], ys[b - i * NY]); }
    }
    const lay = (a: number, b: number) => {
      const ai = (a / NY) | 0, aj = a - ai * NY, bi = (b / NY) | 0, bj = b - bi * NY;
      if (aj === bj) { for (let x = Math.min(ai, bi); x < Math.max(ai, bi); x++) { mark(segH, at(x, aj), p.bus); mark(nodeH, at(x, aj), p.bus); mark(nodeH, at(x + 1, aj), p.bus); } }
      else { for (let y = Math.min(aj, bj); y < Math.max(aj, bj); y++) { mark(segV, at(ai, y), p.bus); mark(nodeV, at(ai, y), p.bus); mark(nodeV, at(ai, y + 1), p.bus); } }
    };
    for (let k = 0; k + 1 < way.length; k++) lay(way[k], way[k + 1]);

    const pts: number[] = [p.sx, p.sy];
    for (let k = 0; k < way.length; k++) {
      const n = way[k], i = (n / NY) | 0, j = n - i * NY;
      const prev = way[k - 1], next = way[k + 1];
      const turn = prev !== undefined && next !== undefined && ((prev / NY) | 0) !== ((next / NY) | 0) && prev % NY !== next % NY;
      if (turn || k === 0 || k === way.length - 1) pts.push(xs[i], ys[j]);
    }
    pts.push(p.tx, p.ty);
    // drop points that sit on a straight line (the ends of the stubs)
    const clean: number[] = [pts[0], pts[1]];
    for (let k = 2; k + 2 < pts.length; k += 2) {
      const [ax, ay] = [clean[clean.length - 2], clean[clean.length - 1]], [bx, by] = [pts[k], pts[k + 1]], [cx, cy] = [pts[k + 2], pts[k + 3]];
      if ((Math.abs(ax - bx) < 0.5 && Math.abs(bx - cx) < 0.5) || (Math.abs(ay - by) < 0.5 && Math.abs(by - cy) < 0.5)) continue;
      clean.push(bx, by);
    }
    clean.push(pts[pts.length - 2], pts[pts.length - 1]);
    routes.set(p.id, { pts: clean, hops });
    crossings += hops.length / 2;
    }
    return { routes, crossings };
  }
}

// one plan per change of the flow, shared by every pipe (each pipe asks for its own route). While a box is
// being dragged the plan is not redone (too slow for every frame): the pipes of what moves are curves until
// it is let go, the others stay where they were
// The plan is redone only when where things are changes (not when a box is selected or its data edited):
// the key is every node's place, size and ports, and every pipe's ends.
function layoutKey(s: ReactFlowState) {
  let k = "";
  for (const n of s.nodeLookup.values()) {
    const p = n.internals.positionAbsolute, hb = n.internals.handleBounds;
    k += `${n.id}:${n.hidden ? 1 : 0}:${Math.round(p.x)},${Math.round(p.y)},${Math.round(n.measured.width ?? 0)},${Math.round(n.measured.height ?? 0)}`;
    for (const h of [...(hb?.source ?? []), ...(hb?.target ?? [])]) k += `|${h.id}@${Math.round(h.x)},${Math.round(h.y)}`;
    k += ";";
  }
  for (const e of s.edges) {
    const lane = (e.data as { lane?: number[] } | undefined)?.lane;
    k += `${e.id}:${e.source}.${e.sourceHandle}>${e.target}.${e.targetHandle}:${e.hidden ? 1 : 0}:${lane ? lane.join(",") : ""};`;
  }
  return k;
}
let memo: { nodes: unknown; edges: unknown; lookup: unknown; key: string; routes: Map<string, Route | null> } | null = null;
export function routeOf(s: ReactFlowState, id: string): Route | null {
  if (!memo || memo.nodes !== s.nodes || memo.edges !== s.edges || memo.lookup !== s.nodeLookup) {
    const moving = s.nodes.filter((n) => n.dragging).map((n) => n.id);
    const key = moving.length ? "" : layoutKey(s);
    let routes: Map<string, Route | null>;
    if (moving.length && memo) {
      const lookup = s.nodeLookup as Map<string, InternalNode>;
      const hit = (nid: string) => moving.some((m) => ancestors(lookup, nid).has(m));
      routes = new Map(memo.routes);
      for (const e of s.edges) if (hit(e.source) || hit(e.target)) routes.set(e.id, null);
    } else routes = memo && memo.key === key ? memo.routes : computeRoutes(s);
    memo = { nodes: s.nodes, edges: s.edges, lookup: s.nodeLookup, key, routes };
  }
  return memo.routes.get(id) ?? null;
}

const close = (a: number[], b: number[]) => a.length === b.length && a.every((v, i) => Math.abs(v - b[i]) < 0.5);
export const sameRoute = (a: Route | null, b: Route | null) =>
  a === b || (!!a && !!b && close(a.pts, b.pts) && close(a.hops, b.hops));

const HOP = 5; // half the width of a bridge

/** A straight piece from a to b with a bridge over every crossing on it (bulging up, or right on an upright piece). */
function straight(ax: number, ay: number, bx: number, by: number, hops: number[]) {
  const horiz = Math.abs(ay - by) < 0.5;
  const dir = Math.sign(horiz ? bx - ax : by - ay) || 1;
  const on: number[] = [];
  for (let k = 0; k + 1 < hops.length; k += 2) {
    const [hx, hy] = [hops[k], hops[k + 1]];
    const along = horiz ? hx : hy, from = horiz ? ax : ay, to = horiz ? bx : by;
    if ((horiz ? Math.abs(hy - ay) : Math.abs(hx - ax)) < 0.5 && (along - from) * dir >= HOP && (to - along) * dir >= HOP) on.push(along);
  }
  on.sort((p, q) => (p - q) * dir);
  let d = "";
  for (const v of on) {
    const sweep = dir > 0 ? 1 : 0;
    d += horiz ? ` L ${v - dir * HOP} ${ay} A ${HOP} ${HOP} 0 0 ${sweep} ${v + dir * HOP} ${ay}`
      : ` L ${ax} ${v - dir * HOP} A ${HOP} ${HOP} 0 0 ${sweep} ${ax} ${v + dir * HOP}`;
  }
  return d + ` L ${bx} ${by}`;
}

/** SVG path through the points, corners rounded, bridges at the hops; and where its label goes (middle of the
 *  longest piece). */
export function railPath(pts: number[], hops: number[] = []): [string, number, number] {
  // a difference under half a unit is no direction (the ends are snapped to the exact port positions)
  const sgn = (v: number) => (Math.abs(v) < 0.5 ? 0 : Math.sign(v));
  let d = `M ${pts[0]} ${pts[1]}`;
  let cx = pts[0], cy = pts[1];
  for (let i = 2; i + 1 < pts.length; i += 2) {
    const [px, py, x, y] = [pts[i - 2], pts[i - 1], pts[i], pts[i + 1]];
    if (i + 3 < pts.length) {
      const [nx, ny] = [pts[i + 2], pts[i + 3]];
      let r = Math.min(6, Math.hypot(x - px, y - py) / 2, Math.hypot(nx - x, ny - y) / 2);
      // a bridge close to the corner: a tighter corner, so the bridge still fits beside it
      for (let k = 0; k + 1 < hops.length; k += 2) {
        const dist = Math.hypot(hops[k] - x, hops[k + 1] - y);
        const onIn = sgn(hops[k] - x) * sgn(px - x) > 0 || sgn(hops[k + 1] - y) * sgn(py - y) > 0;
        const onOut = sgn(hops[k] - x) * sgn(nx - x) > 0 || sgn(hops[k + 1] - y) * sgn(ny - y) > 0;
        if ((onIn || onOut) && dist < r + HOP + 1) r = Math.max(0, dist - HOP - 1);
      }
      const ax = x - sgn(x - px) * r, ay = y - sgn(y - py) * r;
      const bx = x + sgn(nx - x) * r, by = y + sgn(ny - y) * r;
      d += straight(cx, cy, ax, ay, hops) + ` Q ${x} ${y} ${bx} ${by}`;
      cx = bx; cy = by;
    } else d += straight(cx, cy, x, y, hops);
  }
  let best = 0, lx = pts[0], ly = pts[1];
  for (let i = 0; i + 3 < pts.length; i += 2) {
    const len = Math.abs(pts[i + 2] - pts[i]) + Math.abs(pts[i + 3] - pts[i + 1]);
    if (len > best) { best = len; lx = (pts[i] + pts[i + 2]) / 2; ly = (pts[i + 1] + pts[i + 3]) / 2; }
  }
  return [d, lx, ly];
}
