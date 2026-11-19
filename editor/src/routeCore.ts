/** Laying the pipes (route.ts says how the canvas asks for them). Plain data in and out, no canvas: so it runs
 *  in a Worker beside the page (route.worker.ts, phase 7 item 88, owner 16 Nov 2026: "เขียนข่าว PART 1 ตอนเปิดขึ้นมา
 *  ทีแรก มันจะนานมาก"; its 359 pipes held the page for 9 seconds). */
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
 *  pipe (null = not out to the right and into the left of its ports: the pipe is a curve. One with no way found
 *  goes round under its group instead, phase 7 item 171). */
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
const SIDE = 600;     // turning first the other way from its half of the box (see `side` below): more than two
                      // crossings, so a pipe goes round rather than across the box's other pipes
const EXIT = 600;     // crossing another pipe just where this one leaves its box (EXIT_W beside it): on top of CROSS
const UNDER = 20;     // a ↺ fix-work pipe (see `under` below): every unit run above both its ports, so it goes under
const EXIT_W = 60;
const MARGIN = 300;   // room around everything for pipes that go round
const LIMIT = 600000; // grid steps one pipe may look at

type Rect = { x: number; y: number; r: number; b: number; skipBy?: string };
/** fixed: the corners of a pipe laid by hand (it is not routed, the others go round it) */
/** side: which way the pipe should first turn (-1 up, 1 down, 0 either), from where its port is on the box */
/** under: a ↺ fix-work pipe, run under the boxes (it pays UNDER for every unit above `top`, the higher of its two ports) */
type Plan = { id: string; src: string; dst: string; sx: number; sy: number; tx: number; ty: number; bus: number; home: string | null; len: number; side: number;
  under: boolean; top: number;
  /** the band just right of the box it leaves (x, y, r, b) */
  exit: number[] | null; fixed?: number[] };

/** What the pipes are laid from, as plain data (route.ts `snapshot` makes it from the canvas) */
export type LayoutNode = { id: string; type?: string; hidden: boolean; parentId: string | null; x: number; y: number; w: number; h: number;
  /** a group's inner ports, centres as x, y, x, y…: ins (its source handles) and outs (its target handles) */
  innerIn: number[]; innerOut: number[];
  /** the box's outputs (handle ids), top to bottom; none for a group */
  outs?: string[] };
/** pos = where the pipe leaves and enters (null: not out to the right and in from the left: a curve);
 *  home = the group it lives in: the one whose inner port it uses, else its box's · under = a ↺ fix-work pipe
 *  (the yellow dashed one, "วนได้ n รอบ"): always run under the boxes */
export type LayoutEdge = { id: string; hidden: boolean; source: string; target: string; sourceHandle: string; targetHandle: string;
  lane: number[] | null; pos: { sx: number; sy: number; tx: number; ty: number } | null; home: string | null; under?: boolean };
export type Layout = { nodes: LayoutNode[]; edges: LayoutEdge[] };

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

function rectOf(n: LayoutNode): Rect {
  const { x, y } = n;
  return { x, y, r: x + n.w, b: y + n.h };
}

export function ancestors(lookup: Map<string, { parentId?: string | null }>, id: string | null) {
  const out = new Set<string>();
  let cur = id;
  while (cur && !out.has(cur)) { out.add(cur); cur = lookup.get(cur)?.parentId ?? null; }
  return out;
}

/** The columns of port names inside an open group: pipes go round them. */
function nameColumns(n: LayoutNode): Rect[] {
  const out: Rect[] = [];
  const g = rectOf(n);
  for (const [flat, side] of [[n.innerIn, "in"], [n.innerOut, "out"]] as const) {
    if (!flat.length) continue;
    const xs = flat.filter((_, k) => k % 2 === 0), ys = flat.filter((_, k) => k % 2 === 1);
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
  // typed arrays, grown by doubling; the same steps as before, so the same order out (phase 7 item 88)
  private p = new Float64Array(1024); private v = new Int32Array(1024); private n = 0;
  /** the priority of what pop() just gave */
  last = 0;
  get size() { return this.n; }
  push(pri: number, val: number) {
    if (this.n === this.p.length) {
      const p = new Float64Array(this.n * 2); p.set(this.p); this.p = p;
      const v = new Int32Array(this.n * 2); v.set(this.v); this.v = v;
    }
    const p = this.p, v = this.v; let i = this.n++;
    while (i > 0) { const up = (i - 1) >> 1; if (p[up] <= pri) break; p[i] = p[up]; v[i] = v[up]; i = up; }
    p[i] = pri; v[i] = val;
  }
  pop() {
    const p = this.p, v = this.v, top = v[0], n = --this.n, lp = p[n], lv = v[n];
    this.last = p[0];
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

export function layRoutes(L: Layout): Map<string, Route | null> {
  const lookup = new Map(L.nodes.map((n) => [n.id, n]));
  const visible = L.nodes.filter((n) => !n.hidden && n.w && n.h);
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
  for (const e of L.edges) {
    const sk = `S:${e.source}|${e.sourceHandle ?? ""}`, tk = `T:${e.target}|${e.targetHandle ?? ""}`;
    if (!parent.has(sk)) parent.set(sk, sk);
    if (!parent.has(tk)) parent.set(tk, tk);
    join(sk, tk);
  }
  // Which way a pipe first turns, from where its port is on the box (phase 7 item 92, owner 16 Nov 2026: "output
  // แรกหรือถ้ามีหลายอัน output ครึ่งบน ควรวิ่งเส้นบน output ที่อยู่ครึ่งล่างลงมา ควรวิ่งเส้นล่าง มันจะได้ไม่ตัดกัน"):
  // the outputs in the upper half of the box (the only one, or the first, too) go up, those in the lower half go
  // down, the middle one of an odd number either way. Before, the cheapest way decided, and an upper port that
  // went down crossed the lower ports that went up (4.4 and 4.5 of ทดลองมุมข่าว). A pipe to a port the other way
  // that is not behind the box (right of it, or straight below / above) turns that way as before: it nests
  // outside the box's other pipes (`nest` below). It is a price, not a wall: where the right way is blocked or
  // crosses much more, the pipe still goes the other way
  // A ↺ fix-work pipe (phase 7 item 106, owner 17 Nov 2026: "เส้นครึ่งบนจาก output จะวิ่งบนเสมอ และเส้นครึ่งล่างจาก output
  // จะวิ่งล่าง แต่ถ้าเป็นเส้นประเหลือง (งานแก้) มันควรวิ่งลงล่างเสมอนะ"): whatever half its port is in, it turns down and runs
  // under the boxes, never over the top (it pays UNDER for every unit above both its ports). A price too: where under
  // is blocked it still finds a way. One laid by hand stays where it was laid
  function side(e: LayoutEdge, pos: NonNullable<LayoutEdge["pos"]>): number {
    if (e.under) return 1;
    const outs = lookup.get(e.source)?.outs;
    const k = outs ? outs.indexOf(e.sourceHandle) : -1;
    if (k < 0) return 0;
    const n = outs!.length, s = n === 1 ? -1 : 2 * k + 1 < n ? -1 : 2 * k + 1 > n ? 1 : 0;
    const ahead = pos.tx >= pos.sx - 0.5, other = s < 0 ? pos.ty > pos.sy + 0.5 : pos.ty < pos.sy - 0.5;
    return s && ahead && other ? 0 : s;
  }
  const plans: Plan[] = [];
  const busId = new Map<string, number>();
  for (const e of L.edges) {
    if (e.hidden) continue;
    const pos = e.pos;
    if (!pos) { out.set(e.id, null); continue; }
    const key = find(`T:${e.target}|${e.targetHandle ?? ""}`);
    if (!busId.has(key)) busId.set(key, busId.size + 1);
    const { sx, sy, tx, ty } = pos;
    const lane = e.lane;
    const sn = lookup.get(e.source);
    plans.push({ id: e.id, src: e.source, dst: e.target, sx, sy, tx, ty, bus: busId.get(key)!, home: e.home, side: side(e, pos), under: !!e.under, top: Math.min(sy, ty),
      exit: sn && sn.type !== "group" ? [sn.x + sn.w, sn.y, sn.x + sn.w + EXIT_W, sn.y + sn.h] : null,
      len: Math.abs(tx - sx) + Math.abs(ty - sy), ...(lane ? { fixed: lanePoints(sx, sy, tx, ty, lane) } : {}) });
  }
  if (!plans.length) return out;

  // A box laid over another box's port (phase 7 item 171: 10.2.1ก and 10.6 of ทดลองมุมข่าว Part 1 overlap by a pixel,
  // so the outputs of one were inside the other and every pipe out of / into either was a curve): that box gives way
  // to the port's straight bit on the side the port is, so the pipe can still leave and arrive. Only where a port is
  // really inside another box: a box that is merely close is the second try's (search(true) below)
  for (const p of plans) {
    for (const [px, py, nid, a, b] of [[p.sx, p.sy, p.src, p.sx, p.sx + STUB], [p.tx, p.ty, p.dst, p.tx - STUB, p.tx]] as const) {
      const mine = ancestors(lookup, nid);
      for (const o of obs) {
        if (!o.skipBy || mine.has(o.skipBy) || lookup.get(o.skipBy)?.type === "group") continue;
        if (!(px > o.x && px < o.r && py > o.y && py < o.b)) continue;
        if ((o.x + o.r) / 2 > px) o.x = b + PAD + 1; else o.r = a - PAD - 1;
      }
    }
  }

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
  const guess = (p: Plan) => p.side || (p.ty < p.sy - 0.5 ? -1 : p.ty > p.sy + 0.5 ? 1 : 0);
  // where each grid point is (see `where` below) depends only on the group a pipe lives in: worked out once for
  // all the pipes of that group, on both tries (phase 7 item 88: the same answers, much faster)
  const whereAt = new Map<string, Int8Array>();
  const first = layAll(nest(guess));
  const turned = (p: Plan) => { const r = first.routes.get(p.id); return r && r.pts.length > 5 ? Math.sign(r.pts[5] - r.pts[3]) : guess(p); };
  const second = layAll(nest(turned));
  return (second.crossings <= first.crossings ? second : first).routes;

  function layAll(order: Plan[]) {
    segH.fill(0); segV.fill(0); nodeH.fill(0); nodeV.fill(0);
    const routes = new Map(out);
    const roundUnder = new Map<string, number>(); // pipes laid round under (no way found) so far, by the group they live in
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
    let known = whereAt.get(p.home ?? "");
    if (!known) { known = new Int8Array(N).fill(-1); whereAt.set(p.home ?? "", known); }
    const seen = known;
    const where = (i: number, j: number) => {
      const k = i * NY + j;
      const c = seen[k];
      if (c >= 0) return c;
      const x = xs[i], y = ys[j];
      let w = 0;
      if (x < reg.x || x > reg.r || y < reg.y || y > reg.b) w = 2;
      else for (const o of overX[i]) {
        if ((o.skipBy && skip.has(o.skipBy)) || y <= o.y - PAD || y >= o.b + PAD) continue;
        if (x > o.x && x < o.r && y > o.y && y < o.b) { w = 2; break; }
        w = 1;
      }
      seen[k] = w;
      return w;
    };
    const { si, sj, ti, tj } = ends.get(p)!;
    const T = at(ti, tj);
    // its own straight bits: not walked again (no doubling back over them)
    const own = (i: number, j: number) => (j === sj && xs[i] < xs[si] - 0.5 && xs[i] > p.sx - 1)
      || (j === tj && xs[i] > xs[ti] + 0.5 && xs[i] < p.tx + 1);
    // what is left to go, at least: going left costs BACK for every unit (phase 7 item 171: with plain distance, a
    // pipe that runs back across a big factory looked over every point to the right of its target first, and
    // gave up at LIMIT; ทดลองมุมข่าว Part 1, 11 → เริ่มที่นี่)
    const h = (i: number, j: number) => (xs[i] > xs[ti] ? BACK : 1) * Math.abs(xs[i] - xs[ti]) + Math.abs(ys[j] - ys[tj]);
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
      const bus = p.bus;
      while (heap.size && looked++ < LIMIT) {
        const st = heap.pop(), node = st >> 1, d = st & 1, gi = g[st];
        if (goal(node, d)) { found = st; break; }
        const i = (node / NY) | 0, j = node - i * NY;
        // a cheaper way here was found after this was put in, and already looked from: looking again changes
        // nothing (phase 7 item 88: ~1 in 5 of all looks). Only when its priority is really higher: with the
        // same priority it is looked from as before, so ties go the same way
        if (heap.last > gi + h(i, j)) continue;
        const nh = nodeH[node], nv = nodeV[node];
        const turnBlocked = (nh !== 0 && nh !== bus) || (nv !== 0 && nv !== bus); // no turning on another pipe
        for (let k = 0; k < 4; k++) {
          const ni = k === 0 ? i + 1 : k === 1 ? i - 1 : i, nj = k === 2 ? j + 1 : k === 3 ? j - 1 : j;
          if (ni < 0 || ni >= NX || nj < 0 || nj >= NY) continue;
          const nd = k < 2 ? 0 : 1, nb = ni * NY + nj;
          const end = close ? onStub(ni, nj, "t") : nb === T;
          const w = end && !close ? 0 : where(ni, nj);
          if (w === 2 || (!end && ((w === 1 && !close) || own(ni, nj)))) continue;
          const seg = nd === 0 ? segH[(i < ni ? i : ni) * NY + j] : segV[i * NY + (j < nj ? j : nj)];
          if (seg !== 0 && seg !== bus) continue;                             // never along another pipe
          const onto = nd === 0 ? nodeH[nb] : nodeV[nb];
          if (onto !== 0 && onto !== bus) continue;                           // nor onto its end or turn
          const len = nd === 0 ? Math.abs(xs[ni] - xs[i]) : Math.abs(ys[nj] - ys[j]);
          let c = (seg === bus ? len * SHARE : len) * (k === 1 ? BACK : 1);
          if (nd === 0 && j === sj) c += len * EARLY;
          if (w === 1) c += len * NEAR;
          if (nd === 1 && j === sj && p.side && (nj - j) !== p.side) c += SIDE; // leaving its row the other way
          if (p.under) { // above both its ports: over the top of the boxes
            const hi = Math.min(ys[j], ys[nj]);
            if (hi < p.top - 0.5) c += (nd === 0 ? len : Math.min(len, p.top - hi)) * UNDER;
          }
          if (nd !== d) {
            if (turnBlocked) continue;
            c += BEND;
          }
          const across = nd === 0 ? nodeV[nb] : nodeH[nb];
          if (across !== 0 && across !== bus) {
            c += CROSS;
            // right where it leaves its box, over that box's other pipes: what makes a box's pipes a tangle
            const ex = p.exit, x = xs[ni], y = ys[nj];
            if (ex && x >= ex[0] && x <= ex[2] && y >= ex[1] && y <= ex[3]) c += EXIT;
          }
          const ns = nb * 2 + nd, ng = gi + c;
          if (stamp[ns] === round && g[ns] <= ng) continue;
          stamp[ns] = round; g[ns] = ng; from[ns] = st;
          heap.push(ng + h(ni, nj), ns);
        }
      }
      if (found < 0) { spent = looked > LIMIT; return null; }
      const way: number[] = [];
      for (let st = found; st >= 0; st = from[st]) way.push(st >> 1);
      return { cost: g[found], way: way.reverse() };
    };
    // a box put right up against the port its pipe goes to (a group's exit names, owner 10 Nov 2026: "ทำไมสายมัน
    // เป็นแบบนี้อะ จูนก็ไม่ได้ แถมทับกล่องอีก") leaves no way clear by PAD: that pipe was a curve over the boxes,
    // or went all the way round. Then a second try close to the boxes: still right-angled, never through a box,
    // and it can be dragged like any other
    let spent = false; // the first try looked at LIMIT points and gave up: the second, with more ways open, would too
    let best = search(false);
    if (best ? best.cost > 2 * (p.len + 4 * BEND) + 200 : !spent) {
      const near = search(true);
      if (near && (!best || near.cost < best.cost)) best = near;
    }
    if (!best) {
      // no way found (walled in, or LIMIT looked at): still right-angled, round under everything in its group, one
      // below the other, rather than a curve straight across the boxes (phase 7 item 171, owner 19 Nov 2026: "ทำไมมัน
      // พาดเส้นแบบนี้เลยอะ มันไม่จัดเรียงแล้ว มันยอมแพ้เหรอ"). A last resort: not marked on the grid for the others
      const k = roundUnder.get(p.home ?? "") ?? 0;
      roundUnder.set(p.home ?? "", k + 1);
      let low = Math.max(p.sy, p.ty);
      for (const o of obs) if (o.x >= reg.x && o.r <= reg.r && o.y >= reg.y && o.b <= reg.b) low = Math.max(low, o.b);
      const y = Math.max(Math.max(p.sy, p.ty) + STEP, Math.min(low + PAD + STEP * (k + 1), reg.b - 1));
      const x1 = p.sx + STUB, x2 = p.tx - STUB;
      routes.set(p.id, { pts: [p.sx, p.sy, x1, p.sy, x1, y, x2, y, x2, p.ty, p.tx, p.ty], hops: [] });
      continue;
    }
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
