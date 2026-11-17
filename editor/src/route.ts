import { ConnectionMode, Position, type InternalNode, type ReactFlowState } from "@xyflow/react";
import { getEdgePosition } from "@xyflow/system";
import { ancestors, lanePoints, layRoutes, type Layout, type LayoutNode, type Route } from "./routeCore";

/** How the canvas gets its pipes; laying them is routeCore.ts. */
export { lanePoints, type Route };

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

// ---------------------------------------------------------------- the canvas → plain data

/** What the pipes are laid from, read off the canvas (where the handles are is only known here). */
export function snapshot(s: ReactFlowState): Layout {
  const lookup = s.nodeLookup as Map<string, InternalNode>;
  const nodes: LayoutNode[] = [];
  for (const n of lookup.values()) {
    const at = n.internals.positionAbsolute, hb = n.internals.handleBounds;
    const inner = (list: NonNullable<typeof hb>["source"] | undefined) => {
      const out: number[] = [];
      for (const h of list ?? []) if (h.id?.endsWith(":inner")) out.push(at.x + h.x + h.width / 2, at.y + h.y + h.height / 2);
      return out;
    };
    const group = n.type === "group";
    // the box's own outputs, top to bottom (which half a pipe leaves from, phase 7 item 92)
    const outs = group ? [] : (hb?.source ?? []).filter((h) => !h.id?.endsWith(":inner")).map((h) => ({ id: h.id ?? "", y: at.y + h.y + h.height / 2 }))
      .sort((a, b) => a.y - b.y).map((h) => h.id);
    nodes.push({ id: n.id, type: n.type, hidden: !!n.hidden, parentId: n.parentId ?? null, x: at.x, y: at.y,
      w: n.measured.width ?? 0, h: n.measured.height ?? 0, innerIn: group ? inner(hb?.source) : [], innerOut: group ? inner(hb?.target) : [], outs });
  }
  // where the pipe lives: inside the group whose inner port it uses, else beside its box
  const home = (n: InternalNode, h: string | null | undefined) => (h?.endsWith(":inner") ? n.id : n.parentId ?? null);
  const edges = s.edges.map((e) => {
    const sn = lookup.get(e.source), tn = lookup.get(e.target);
    const pos = !e.hidden && sn && tn ? getEdgePosition({
      id: e.id, sourceNode: sn, sourceHandle: e.sourceHandle ?? null, targetNode: tn,
      targetHandle: e.targetHandle ?? null, connectionMode: ConnectionMode.Strict,
    }) : null;
    const ok = !!(sn && tn && pos && pos.sourcePosition === Position.Right && pos.targetPosition === Position.Left);
    return { id: e.id, hidden: !!e.hidden, source: e.source, target: e.target, sourceHandle: e.sourceHandle ?? "", targetHandle: e.targetHandle ?? "",
      lane: (e.data as { lane?: number[] } | undefined)?.lane ?? null,
      // the yellow dashed ↺ fix-work pipe runs under the boxes (phase 7 item 106)
      under: (e.data as { maxHops?: number | null } | undefined)?.maxHops != null,
      pos: ok ? { sx: pos!.sourceX, sy: pos!.sourceY, tx: pos!.targetX, ty: pos!.targetY } : null,
      home: ok ? home(sn!, e.sourceHandle) ?? home(tn!, e.targetHandle) : null };
  });
  return { nodes, edges };
}

/** every pipe laid at once, here (tests, and when this browser cannot start a Worker) */
export const computeRoutes = (s: ReactFlowState) => layRoutes(snapshot(s));

// ---------------------------------------------------------------- laid beside the page, kept in this browser

// Phase 7 item 88 (owner 16 Nov 2026: "เขียนข่าว PART 1 ตอนเปิดขึ้นมาทีแรก มันจะนานมาก"): laying the 359 pipes of a
// big factory held the page for 9 seconds, on opening and after every move. Now they are laid in a Worker: the
// canvas shows at once (pipes not laid yet are curves, as while dragging) and they turn right-angled when ready.
// What was laid is kept in this browser, by where everything is: opened again as it was, no laying at all.

/** bump when the way pipes are laid changes: routes kept in this browser from before are then not used */
const LAYING = 2; // 2: the upper outputs go up, the lower ones down (phase 7 item 92)
const KEPT = "anvil.routes.v1";
const KEEP = 6;                // the last 6 layouts
const KEEP_CHARS = 1_500_000;  // and no more than this much of the browser's storage
type Kept = { k: string; n: number; r: [string, Route | null][] };

/** a short fingerprint of a (long) layout key */
function hash(str: string): string {
  let h1 = 0xdeadbeef, h2 = 0x41c6ce57;
  for (let i = 0; i < str.length; i++) {
    const c = str.charCodeAt(i);
    h1 = Math.imul(h1 ^ c, 2654435761);
    h2 = Math.imul(h2 ^ c, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return `${LAYING}:${(h2 >>> 0).toString(36)}${(h1 >>> 0).toString(36)}`;
}
let kept: Kept[] | null = null;
function keptList(): Kept[] {
  if (!kept) {
    try { const v = JSON.parse(localStorage.getItem(KEPT) || "[]"); kept = Array.isArray(v) ? v : []; } catch { kept = []; }
  }
  return kept!;
}
function keptRoutes(key: string): Map<string, Route | null> | null {
  const h = hash(key);
  const k = keptList().find((x) => x.k === h && x.n === key.length);
  return k ? new Map(k.r) : null;
}
function keepRoutes(key: string, routes: Map<string, Route | null>) {
  const h = hash(key);
  let all = [{ k: h, n: key.length, r: [...routes] }, ...keptList().filter((x) => x.k !== h)].slice(0, KEEP);
  try {
    let text = JSON.stringify(all);
    while (text.length > KEEP_CHARS && all.length > 1) { all = all.slice(0, -1); text = JSON.stringify(all); }
    localStorage.setItem(KEPT, text);
  } catch { /* full or private: laid again next time */ }
  kept = all;
}

/** the newest pipes laid, and which layout they are for */
let ready: { key: string; routes: Map<string, Route | null> } | null = null;
let job: { key: string; w: Worker | null } | null = null;
let ver = 0;
const listeners = new Set<() => void>();
/** the pipes use this to be drawn again when a layout is ready */
export const routesReady = {
  subscribe: (f: () => void) => { listeners.add(f); return () => { listeners.delete(f); }; },
  version: () => ver,
};
function done(key: string, routes: Map<string, Route | null>) {
  ready = { key, routes };
  keepRoutes(key, routes);
  ver++;
  for (const f of listeners) f();
}
function lay(key: string, input: Layout) {
  if (job?.key === key) return;
  job?.w?.terminate(); // an older layout still being laid: not wanted any more
  let w: Worker | null = null;
  try { w = new Worker(new URL("./route.worker.ts", import.meta.url), { type: "module" }); } catch { w = null; }
  const mine = { key, w };
  job = mine;
  const here = () => { if (job !== mine) return; job = null; done(key, layRoutes(input)); }; // no Worker: on the page, as before
  if (!w) { window.setTimeout(here, 0); return; }
  w.onmessage = (e: MessageEvent<[string, Route | null][]>) => {
    w!.terminate();
    if (job !== mine) return;
    job = null;
    done(key, new Map(e.data));
  };
  w.onerror = (e) => { e.preventDefault(); w!.terminate(); here(); };
  w.postMessage(input);
}
const near = (a: number, b: number) => Math.abs(a - b) < 0.5;
/** while a layout is being laid: the pipes laid before whose ends did not move; the others are curves */
function meanwhile(prev: Map<string, Route | null> | undefined, L: Layout) {
  const out = new Map<string, Route | null>();
  if (!prev) return out;
  for (const e of L.edges) {
    const r = prev.get(e.id), p = e.pos;
    if (!r || !p) continue;
    const n = r.pts.length;
    if (near(r.pts[0], p.sx) && near(r.pts[1], p.sy) && near(r.pts[n - 2], p.tx) && near(r.pts[n - 1], p.ty)) out.set(e.id, r);
  }
  return out;
}

// one plan per change of the flow, shared by every pipe (each pipe asks for its own route). While a box is
// being dragged the plan is not redone (too slow for every frame): the pipes of what moves are curves until
// it is let go, the others stay where they were
// The plan is redone only when where things are changes (not when a box is selected or its data edited):
// the key is every node's place, size and ports, and every pipe's ends.
// Each node's and pipe's part of the key is kept with it (phase 7 item 98): React Flow keeps the same object for
// what did not change, so after a click on one box only that box's part is written again, not every part.
const nodePart = new WeakMap<object, string>();
const edgePart = new WeakMap<object, string>();
function layoutKey(s: ReactFlowState) {
  let k = "";
  for (const n of s.nodeLookup.values()) {
    let part = nodePart.get(n);
    if (part === undefined) {
      const p = n.internals.positionAbsolute, hb = n.internals.handleBounds;
      part = `${n.id}:${n.hidden ? 1 : 0}:${Math.round(p.x)},${Math.round(p.y)},${Math.round(n.measured.width ?? 0)},${Math.round(n.measured.height ?? 0)}`;
      for (const h of [...(hb?.source ?? []), ...(hb?.target ?? [])]) part += `|${h.id}@${Math.round(h.x)},${Math.round(h.y)}`;
      part += ";";
      // an internal node is changed in place when it is measured: kept only once it has its ports
      if (hb) nodePart.set(n, part);
    }
    k += part;
  }
  for (const e of s.edges) {
    let part = edgePart.get(e);
    if (part === undefined) {
      const lane = (e.data as { lane?: number[] } | undefined)?.lane;
      const under = (e.data as { maxHops?: number | null } | undefined)?.maxHops != null;
      part = `${e.id}:${e.source}.${e.sourceHandle}>${e.target}.${e.targetHandle}:${e.hidden ? 1 : 0}:${lane ? lane.join(",") : ""}:${under ? "u" : ""};`;
      edgePart.set(e, part);
    }
    k += part;
  }
  return k;
}
let memo: { nodes: unknown; edges: unknown; lookup: unknown; ver: number; key: string; routes: Map<string, Route | null> } | null = null;
export function routeOf(s: ReactFlowState, id: string): Route | null {
  if (!memo || memo.nodes !== s.nodes || memo.edges !== s.edges || memo.lookup !== s.nodeLookup || memo.ver !== ver) {
    const moving = s.nodes.filter((n) => n.dragging).map((n) => n.id);
    const key = moving.length ? "" : layoutKey(s);
    let routes: Map<string, Route | null>;
    if (moving.length) {
      const lookup = s.nodeLookup as Map<string, InternalNode>;
      const hit = (nid: string) => moving.some((m) => ancestors(lookup, nid).has(m));
      routes = new Map(memo?.routes ?? []);
      for (const e of s.edges) if (hit(e.source) || hit(e.target)) routes.set(e.id, null);
    } else if (ready?.key === key) routes = ready.routes;
    else if (memo && memo.key === key) routes = memo.routes;
    else {
      const k = keptRoutes(key);
      if (k) { ready = { key, routes: k }; routes = k; }
      else { const input = snapshot(s); lay(key, input); routes = meanwhile(memo?.routes, input); }
    }
    memo = { nodes: s.nodes, edges: s.edges, lookup: s.nodeLookup, ver, key, routes };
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
