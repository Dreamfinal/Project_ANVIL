import { ConnectionMode, Position, type InternalNode, type ReactFlowState } from "@xyflow/react";
import { getEdgePosition } from "@xyflow/system";
import { api, type Laid } from "./api";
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

/** 🏷 Stickers are on a layer of their own above the flow (owner 28 Nov 2026: "สติ๊กเกอร์ควรอยู่อีก layer ไม่เกี่ยวกับผัง
 *  … ท่อไม่พยายามหลบสติ๊กเกอร์"): left out of everything the pipes are laid from and matched by, so placing, moving or
 *  resizing one never lays the pipes again */
const onFlowLayer = (n: { type?: string }) => n.type !== "sticker";

/** What the pipes are laid from, read off the canvas (where the handles are is only known here). */
export function snapshot(s: ReactFlowState): Layout {
  const lookup = s.nodeLookup as Map<string, InternalNode>;
  const nodes: LayoutNode[] = [];
  for (const n of lookup.values()) {
    if (!onFlowLayer(n)) continue; // pipes pass under a sticker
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

// ---------------------------------------------------------------- laid beside the page, kept with the flow

// Phase 7 item 88 (owner 16 Nov 2026: "เขียนข่าว PART 1 ตอนเปิดขึ้นมาทีแรก มันจะนานมาก"): laying the 359 pipes of a
// big factory held the page for 9 seconds, on opening and after every move. Now they are laid in a Worker: the
// canvas shows at once (pipes not laid yet are faint curves) and they turn right-angled when ready.
// Phase 7 item 165 (owner 19 Nov 2026: "เวลาโหลดผังขึ้นมา ... เส้นโยงท่อ จะยังไม่ถูกจัด มันจะโยงแบบโค้งๆ มั่วซั่วไปหมด"):
// what was laid is kept with the flow, in its project folder (เส้นท่อ.json, so every browser and the team web
// have it) and in this browser (one slot per flow). A flow opened again draws its pipes at once, without laying.
// Kept pipes are matched by where everything is give or take a pixel, not exactly: the ports are measured on the
// page at its zoom, so the same flow measured again is off by a fraction of a pixel (an exact match missed every time).

/** bump when the way pipes are laid changes: pipes kept from before are then not used */
const LAYING = 3; // 2: the upper outputs go up, the lower ones down (phase 7 item 92) · 3: fewer give up, the rest
                  // go round under (phase 7 item 171)
const SLOTS = "anvil.routes.v2";
const SLOT_FLOWS = 20;          // the last 20 flows opened in this browser
const SLOT_CHARS = 1_500_000;   // and no more than this much of the browser's storage
const NEAR = 1;                 // a box or port this close to where it was is where it was
try { localStorage.removeItem("anvil.routes.v1"); } catch { /* the old kind (by exact layout): only took room */ }

/** what a layout is compared by: each box's place, size and ports, each pipe's ends and looks */
type Shape = { nodes: Laid["nodes"]; pipes: { id: string; s: string }[] };
const r1 = (v: number) => Math.round(v * 10) / 10;
function shapeOf(s: ReactFlowState): Shape {
  const nodes: Laid["nodes"] = [];
  for (const n of s.nodeLookup.values()) {
    if (!onFlowLayer(n)) continue;
    const at = n.internals.positionAbsolute, hb = n.internals.handleBounds;
    const hs = [...(hb?.source ?? []), ...(hb?.target ?? [])];
    // a hidden box (in a closed group) is not laid around: where it is does not count
    nodes.push({ id: n.id, s: `${n.hidden ? 1 : 0}|${n.parentId ?? ""}|${(hb?.source ?? []).map((h) => h.id).join(",")}|${(hb?.target ?? []).map((h) => h.id).join(",")}`,
      n: n.hidden ? [] : [at.x, at.y, n.measured.width ?? 0, n.measured.height ?? 0, ...hs.flatMap((h) => [h.x, h.y])].map(r1) });
  }
  return { nodes, pipes: s.edges.map((e) => ({ id: e.id, s: edgeSig(e) })) };
}
/** the same layout as the one kept, give or take a pixel */
function sameShape(kept: Laid, now: Shape): boolean {
  if (kept.laying !== LAYING || kept.nodes.length !== now.nodes.length || kept.pipes.length !== now.pipes.length) return false;
  const nodes = new Map(kept.nodes.map((n) => [n.id, n]));
  for (const n of now.nodes) {
    const k = nodes.get(n.id);
    if (!k || k.s !== n.s || k.n.length !== n.n.length || k.n.some((v, i) => Math.abs(v - n.n[i]) > NEAR)) return false;
  }
  const pipes = new Map(kept.pipes.map((p) => [p.id, p.s]));
  return now.pipes.every((p) => pipes.get(p.id) === p.s);
}
const routesOfLaid = (l: Laid) => new Map<string, Route | null>(l.pipes.map((p) => [p.id, p.pts ? { pts: p.pts, hops: p.hops } : null]));
function laidOf(shape: Shape, routes: Map<string, Route | null>): Laid {
  return { laying: LAYING, nodes: shape.nodes, pipes: shape.pipes.map((p) => {
    const r = routes.get(p.id);
    return { id: p.id, s: p.s, pts: r ? r.pts.map(r1) : null, hops: r ? r.hops.map(r1) : [] };
  }) };
}

// ---- this browser's slots, one per flow
type Slot = { f: string; laid: Laid };
let slots: Slot[] | null = null;
function slotList(): Slot[] {
  if (!slots) {
    try { const v = JSON.parse(localStorage.getItem(SLOTS) || "[]"); slots = Array.isArray(v) ? v : []; } catch { slots = []; }
  }
  return slots!;
}
const slotOf = (name: string) => slotList().find((x) => x.f === name)?.laid ?? null;
function keepInBrowser(name: string, laid: Laid) {
  let all = [{ f: name, laid }, ...slotList().filter((x) => x.f !== name)].slice(0, SLOT_FLOWS);
  try {
    let text = JSON.stringify(all);
    while (text.length > SLOT_CHARS && all.length > 1) { all = all.slice(0, -1); text = JSON.stringify(all); }
    if (text.length <= SLOT_CHARS) localStorage.setItem(SLOTS, text);
  } catch { /* full or private: the folder still has them */ }
  slots = all;
}

// ---- the flow on the canvas (App.tsx says which), and what was kept for it
let flow: string | null = null;     // the project's name; null: not a project (kept in memory only)
let board = 0;                      // which flow put on the canvas these are (App.tsx counts them)
let writable = false;               // may keep them in the folder (a view-only member may not)
let kept: Laid | null = null;       // what was laid for this flow before (the folder's, else this browser's)
let fromFolder: Laid | null = null; // the folder's, as it came: what it has already is not sent again
let folderAnswered = false;         // nothing is sent before the folder says what it has
let folderWait = false;             // opened with nothing kept in this browser: waiting for the folder's pipes
const FOLDER_WAIT = 1500;           // ms; a slow Server (the team web, far away) does not hold the laying up longer
let lastLaid: { key: string; laid: Laid } | null = null;
let sendWhenLaid = false;           // opened (or saved) while the pipes were still being laid
function redraw() { memo = null; ver++; for (const f of listeners) f(); }
/** A flow was opened (App.tsx, on every load): what was kept for it is drawn at once when its boxes are measured.
 *  Laid on the page instead, the pipes go to the folder once laid.
 *  name: the project whose boxes ARE on the canvas now, never one still being opened. shown: which flow put on the
 *  canvas it is (a project renamed keeps its canvas). Phase 8 item 284 (18 Dec 2026): the name used to come while the
 *  factory open before was still on the canvas, so every factory's folder kept the pipes of the one opened before it. */
export function openRoutes(name: string | null, mayKeep: boolean, shown: number) {
  writable = mayKeep;
  // a layout still being laid for the flow that left the canvas is no one's any more: done() would keep it as this one's
  if (shown !== board && name !== flow) stopLaying();
  board = shown;
  if (name === flow && name) return; // the same flow again (its project found, a sync): what is known stays
  flow = name;
  kept = name ? slotOf(name) : null;
  fromFolder = null; folderAnswered = false; lastLaid = null; sendWhenLaid = !!name;
  // a short wait for the folder's pipes before laying them here: none is laid only to be thrown away
  folderWait = !!name && !kept;
  redraw();
  if (!name) return;
  const answered = (laid: Laid | null) => {
    if (flow !== name || folderAnswered) return;
    folderAnswered = true;
    fromFolder = laid && Array.isArray(laid.nodes) && Array.isArray(laid.pipes) ? laid : null;
    const waited = folderWait;
    folderWait = false;
    if (lastLaid) { if (sendWhenLaid) send(lastLaid.laid); return; } // drawn already: the folder gets them if it lacks them
    if (fromFolder) kept = fromFolder;
    if (fromFolder || waited) redraw();
  };
  api.routes(name).then(({ laid }) => answered(laid), () => answered(null)); // no Server / not a project: laid on the page
  window.setTimeout(() => { if (flow === name && folderWait) { folderWait = false; redraw(); } }, FOLDER_WAIT);
}
/** may keep them in the folder (changes with a team member's rights) */
export function routesWritable(mayKeep: boolean) { writable = mayKeep; }
/** The flow was saved: the pipes as laid now go to the folder too (once laid, if they are still being laid). */
export function routesSaved() {
  if (lastLaid && memo?.key === lastLaid.key) send(lastLaid.laid);
  else sendWhenLaid = true;
}
function send(laid: Laid) {
  if (!folderAnswered) { sendWhenLaid = true; return; }
  sendWhenLaid = false;
  if (!flow || !writable || (fromFolder && sameShape(fromFolder, laid))) return; // the same layout lays the same pipes
  const name = flow;
  api.saveRoutes(name, laid).then(() => { if (flow === name) fromFolder = laid; }, () => { /* kept in this browser still */ });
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
/** layouts laid this session, by key: going back (↶) to one draws it at once */
const recent = new Map<string, Map<string, Route | null>>();
function remember(key: string, routes: Map<string, Route | null>) {
  recent.delete(key); recent.set(key, routes);
  while (recent.size > 6) recent.delete(recent.keys().next().value!);
}
function use(key: string, routes: Map<string, Route | null>, laid: Laid) {
  ready = { key, routes };
  remember(key, routes);
  lastLaid = { key, laid };
  if (flow && slotOf(flow) !== laid) keepInBrowser(flow, laid);
  if (sendWhenLaid) send(laid);
}
function done(key: string, shape: Shape, routes: Map<string, Route | null>) {
  use(key, routes, laidOf(shape, routes));
  ver++;
  for (const f of listeners) f();
}
function lay(key: string, input: Layout, shape: Shape) {
  if (job?.key === key) return;
  stopLaying(); // an older layout still being laid: not wanted any more
  let w: Worker | null = null;
  try { w = new Worker(new URL("./route.worker.ts", import.meta.url), { type: "module" }); } catch { w = null; }
  const mine = { key, w };
  job = mine;
  const here = () => { if (job !== mine) return; job = null; done(key, shape, layRoutes(input)); }; // no Worker: on the page, as before
  if (!w) { window.setTimeout(here, 0); return; }
  w.onmessage = (e: MessageEvent<[string, Route | null][]>) => {
    w!.terminate();
    if (job !== mine) return;
    job = null;
    done(key, shape, new Map(e.data));
  };
  w.onerror = (e) => { e.preventDefault(); w!.terminate(); here(); };
  w.postMessage(input);
}
function stopLaying() { job?.w?.terminate(); job = null; }
const near = (a: number, b: number) => Math.abs(a - b) < 0.5;
/** while a layout is being laid: the pipes laid before whose ends did not move (from the first that has one);
 *  the others are faint curves */
function meanwhile(L: Layout, ...from: (Map<string, Route | null> | null | undefined)[]) {
  const out = new Map<string, Route | null>();
  for (const e of L.edges) {
    const p = e.pos;
    if (!p) continue;
    for (const prev of from) {
      const r = prev?.get(e.id);
      if (!r) continue;
      const n = r.pts.length;
      if (near(r.pts[0], p.sx) && near(r.pts[1], p.sy) && near(r.pts[n - 2], p.tx) && near(r.pts[n - 1], p.ty)) { out.set(e.id, r); break; }
    }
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
/** what a pipe is laid from besides where its boxes are: its ends, whether it shows, laid by hand, ↺ under */
function edgeSig(e: ReactFlowState["edges"][number]) {
  const lane = (e.data as { lane?: number[] } | undefined)?.lane;
  const under = (e.data as { maxHops?: number | null } | undefined)?.maxHops != null;
  return `${e.source}.${e.sourceHandle}>${e.target}.${e.targetHandle}:${e.hidden ? 1 : 0}:${lane ? lane.join(",") : ""}:${under ? "u" : ""}`;
}
function layoutKey(s: ReactFlowState) {
  let k = "";
  for (const n of s.nodeLookup.values()) {
    if (!onFlowLayer(n)) continue;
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
      part = `${e.id}:${edgeSig(e)};`;
      edgePart.set(e, part);
    }
    k += part;
  }
  return k;
}
/** every box that shows has been measured. Until then the pipes are not laid: what they go round is not known
 *  yet (laying the half-measured flow, only to throw it away, kept the page busy while opening) */
function measured(s: ReactFlowState) {
  for (const n of s.nodeLookup.values()) if (onFlowLayer(n) && !n.hidden && !n.internals.handleBounds) return false;
  return true;
}
let memo: { nodes: unknown; edges: unknown; lookup: unknown; ver: number; key: string; routes: Map<string, Route | null>; waiting: boolean } | null = null;
export function routeOf(s: ReactFlowState, id: string): Route | null {
  if (!memo || memo.nodes !== s.nodes || memo.edges !== s.edges || memo.lookup !== s.nodeLookup || memo.ver !== ver) {
    const moving = s.nodes.filter((n) => n.dragging).map((n) => n.id);
    const key = moving.length ? "" : layoutKey(s);
    let routes: Map<string, Route | null>, waiting = false;
    if (moving.length) {
      const lookup = s.nodeLookup as Map<string, InternalNode>;
      const hit = (nid: string) => moving.some((m) => ancestors(lookup, nid).has(m));
      routes = new Map(memo?.routes ?? []);
      for (const e of s.edges) if (hit(e.source) || hit(e.target)) routes.set(e.id, null);
    } else if (ready?.key === key) routes = ready.routes;
    else if (memo && memo.key === key) { routes = memo.routes; waiting = memo.waiting; }
    else if (recent.has(key)) { routes = recent.get(key)!; ready = { key, routes }; stopLaying(); }
    else if (folderWait) { routes = meanwhile(snapshot(s), memo?.routes); waiting = true; }
    else {
      const input = snapshot(s);
      const shape = measured(s) ? shapeOf(s) : null;
      if (shape && kept && sameShape(kept, shape)) {
        // opened as it was laid before: drawn at once, nothing laid
        stopLaying();
        routes = routesOfLaid(kept);
        use(key, routes, kept);
      } else {
        if (shape) lay(key, input, shape);
        routes = meanwhile(input, memo?.routes, kept && routesOfLaid(kept));
        waiting = true;
      }
    }
    // laid before the flow was known as a project (drawn from this browser's draft first): kept for it now
    if (key && !waiting && flow && lastLaid?.key !== key && measured(s)) use(key, routes, laidOf(shapeOf(s), routes));
    memo = { nodes: s.nodes, edges: s.edges, lookup: s.nodeLookup, ver, key, routes, waiting };
  }
  return memo.routes.get(id) ?? null;
}
/** the pipe has not been laid yet (drawn faint until it is): not the same as laid with no right-angled way */
export function routePending(s: ReactFlowState, id: string): boolean {
  routeOf(s, id);
  return !!memo?.waiting && !memo.routes.has(id);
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
