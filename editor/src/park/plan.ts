/** A factory's flow (px on the board) → the floor of the 3D hall (metres). Pure: no three.js here.
 *  Boxes stand as they stand on the board and the belts run where its pipes run; only the empty floor between them is
 *  narrower (squeezed). */
import { api, type Laid, type ScenePlan } from "../api";
import { BOX_HEAD, BOX_W, GATE_HEAD, GATE_W, GROUP_HEAD, PORT_HEAD, ROW, fromFlow, nodeSize, parseHandle, portRows } from "../model";
import type { Layout, LayoutNode, Route } from "../routeCore";
import type { AnvilEdge, AnvilNode, Flow } from "../types";

export const M = 1 / 32; // metres per px of the board: a box (231 px) is a 7 m station
export type Spot = { id: string; kind: "box" | "gate" | "group"; node: AnvilNode; label: string; detail: string; x: number; z: number; w: number; d: number;
  work?: ScenePlan["nodes"][number]["work"]; gate?: ScenePlan["nodes"][number]["gate"]; depth: number };
export type Path = { id: string; pts: [number, number][] };
export type Floor = { name: string; spots: Spot[]; paths: Path[]; nodes: AnvilNode[]; edges: AnvilEdge[]; w: number; d: number };

/** px of the board: no stretch of empty floor is wider than this in the hall (1.3 m, 2.6 m where a belt runs down its middle) */
const EMPTY = 42;

type Placed = { n: AnvilNode; x: number; y: number; w: number; h: number; depth: number };

/** where a port is, near enough (the board measures it on the screen; there is no screen here) */
function portAt(p: Placed, handle: string | null | undefined): [number, number] | null {
  const h = parseHandle(handle);
  if (!h) return null;
  const { inputs, outputs } = p.n.data;
  const isIn = h.kind === "in" || h.kind === "gin";
  const i = (isIn ? inputs : outputs).findIndex((x) => x.id === h.port);
  if (i < 0) return null;
  if (p.n.type === "group") {
    const y = p.y + GROUP_HEAD + PORT_HEAD + i * ROW + ROW / 2;
    return [isIn ? p.x + (h.inner ? 140 : 0) : p.x + p.w - (h.inner ? 140 : 0), y];
  }
  const rows = portRows(inputs, outputs, p.n.type === "box" ? BOX_W : GATE_W);
  const top = p.n.type === "box" ? BOX_HEAD + PORT_HEAD : GATE_HEAD;
  return [isIn ? p.x : p.x + p.w, p.y + top + (isIn ? rows.inRow(i) : rows.outRow(i)) * ROW + ROW / 2];
}

/** the pipes laid by the board's own router, beside the page (route.worker.ts) */
function lay(placed: Map<string, Placed>, edges: AnvilEdge[]): Promise<Map<string, Route | null>> {
  const nodes: LayoutNode[] = [...placed.values()].map((p) => {
    const inner = (kind: "gin" | "gout", ports: { id: string }[]) => (p.n.type === "group" ? ports.flatMap((x) => portAt(p, `${kind}:${x.id}:inner`) ?? []) : []);
    return { id: p.n.id, type: p.n.type, hidden: false, parentId: p.n.parentId ?? null, x: p.x, y: p.y, w: p.w, h: p.h,
      innerIn: inner("gin", p.n.data.inputs), innerOut: inner("gout", p.n.data.outputs),
      outs: p.n.type === "group" ? [] : p.n.data.outputs.map((x) => `out:${x.id}`) };
  });
  const layout: Layout = { nodes, edges: edges.map((e) => {
    const s = placed.get(e.source), t = placed.get(e.target);
    const a = s && portAt(s, e.sourceHandle), b = t && portAt(t, e.targetHandle);
    const home = (p: Placed, h: string | null | undefined) => (h?.endsWith(":inner") ? p.n.id : p.n.parentId ?? null);
    return { id: e.id, hidden: false, source: e.source, target: e.target, sourceHandle: e.sourceHandle ?? "", targetHandle: e.targetHandle ?? "",
      lane: null, pos: a && b ? { sx: a[0], sy: a[1], tx: b[0], ty: b[1] } : null,
      home: s && t ? home(s, e.sourceHandle) ?? home(t, e.targetHandle) : null };
  }) };
  return new Promise((done) => {
    const w = new Worker(new URL("../route.worker.ts", import.meta.url), { type: "module" });
    const end = (m: Map<string, Route | null>) => { w.terminate(); done(m); };
    w.onmessage = (e: MessageEvent<[string, Route | null][]>) => end(new Map(e.data));
    w.onerror = () => end(new Map()); // no Worker here: straight belts (below)
    w.postMessage(layout);
  });
}

/** the pipes kept with the flow, when they are this flow's and it has not been moved since */
function keptPipes(laid: Laid | null, placed: Map<string, Placed>, edges: AnvilEdge[]): Map<string, number[]> | null {
  if (!laid) return null;
  const moved = laid.nodes.some((k) => { const p = placed.get(k.id); return !p || (k.n.length > 1 && (Math.abs(k.n[0] - p.x) > 1 || Math.abs(k.n[1] - p.y) > 1)); });
  const pipes = new Map(laid.pipes.flatMap((p) => (p.pts ? [[p.id, p.pts] as const] : [])));
  return moved || edges.some((e) => !pipes.has(e.id)) ? null : pipes;
}

/** out of the port, across half way, into the port */
function straight(a: [number, number], b: [number, number]): number[] {
  const mid = b[0] > a[0] + 28 ? (a[0] + b[0]) / 2 : a[0] + 14;
  return b[0] > a[0] + 28 ? [...a, mid, a[1], mid, b[1], ...b]
    : [...a, mid, a[1], mid, (a[1] + b[1]) / 2, b[0] - 14, (a[1] + b[1]) / 2, b[0] - 14, b[1], ...b];
}

/** corners only, no point twice: what a belt is built from */
function tidy(flat: number[], toX: (px: number) => number, toZ: (px: number) => number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i + 1 < flat.length; i += 2) {
    const p: [number, number] = [toX(flat[i]), toZ(flat[i + 1])];
    const a = out[out.length - 1], b = out[out.length - 2];
    if (a && Math.hypot(p[0] - a[0], p[1] - a[1]) < 0.06) continue;
    if (a && b && Math.abs((a[0] - b[0]) * (p[1] - a[1]) - (a[1] - b[1]) * (p[0] - a[0])) < 1e-3
      && (a[0] - b[0]) * (p[0] - a[0]) + (a[1] - b[1]) * (p[1] - a[1]) > 0) out.pop();
    out.push(p);
  }
  return out;
}

/** One way of the board (x or y) with the empty stretches cut short (15 Dec 2026, the owner: "สเกลโรงงานมันใหญ่เกิน
 *  เดินเหนื่อย … อยากมองดีเทลได้ละเอียดแบบเดิม แต่เดินใกล้ขึ้น"). `solid` = what keeps its size, `lines` = everything else that has a
 *  place (frames of groups, corners of belts). Order is kept and a gap under EMPTY is not touched, so nothing that was
 *  apart comes to lie on another, and a straight belt stays straight. */
function squeezed(solid: [number, number][], lines: number[]): (v: number) => number {
  const at = [...new Set([...solid.flat(), ...lines])].sort((a, b) => a - b);
  const kept = [...solid].sort((a, b) => a[0] - b[0]), to = [0];
  let k = 0, reach = -Infinity;
  for (let i = 1; i < at.length; i++) {
    while (k < kept.length && kept[k][0] <= at[i - 1]) reach = Math.max(reach, kept[k++][1]);
    const gap = at[i] - at[i - 1];
    to.push(to[i - 1] + (reach >= at[i] ? gap : Math.min(gap, EMPTY)));
  }
  const map = new Map(at.map((v, i) => [v, to[i]]));
  return (v) => map.get(v)!; // only ever asked for a place it was made from
}

export async function floorOf(name: string): Promise<Floor> {
  const [plan, kept] = await Promise.all([api.scene(name), api.routes(name).then((r) => r.laid, () => null)]);
  const flow: Flow = { schema: "anvil-flow/1", name, edges: plan.edges,
    nodes: plan.nodes.map(({ work, ...n }) => ({ ...n, parent: n.parent ?? null, ...(work ? { executor: { type: work.type } } : {}) })) };
  const { nodes, edges } = fromFlow(flow);
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const placed = new Map<string, Placed>();
  const place = (n: AnvilNode): Placed => {
    const had = placed.get(n.id);
    if (had) return had;
    const up = n.parentId ? byId.get(n.parentId) : undefined;
    const at = up ? place(up) : null;
    const p: Placed = { n, x: (at?.x ?? 0) + n.position.x, y: (at?.y ?? 0) + n.position.y, ...nodeSize(n), depth: at ? at.depth + 1 : 0 };
    placed.set(n.id, p);
    return p;
  };
  nodes.forEach(place);
  const all = [...placed.values()];
  if (!all.length) return { name, spots: [], paths: [], nodes, edges, w: 40, d: 30 };
  const pipes = keptPipes(kept, placed, edges) ?? new Map([...(await lay(placed, edges))].flatMap(([id, r]) => (r ? [[id, r.pts] as const] : [])));
  const about = new Map(plan.nodes.map((n) => [n.id, n]));
  const belts = edges.map((e) => {
    const s = placed.get(e.source), t = placed.get(e.target);
    const a = s && portAt(s, e.sourceHandle), b = t && portAt(t, e.targetHandle);
    const flat = pipes.get(e.id) ?? (a && b ? straight(a, b) : []);
    // on the board a group's column of port names lies between its frame and where its inner pipes begin: here the belt
    // goes on to the frame, so the one outside and the one inside meet and nothing vanishes in the doorway
    const door = (p: Placed | undefined, h: string | null | undefined, y: number) => {
      const at = p?.n.type === "group" ? parseHandle(h) : null;
      return p && at?.inner && flat.length ? [at.kind === "gin" ? p.x : p.x + p.w, y] : [];
    };
    return { e, flat: [...door(s, e.sourceHandle, flat[1]), ...flat, ...door(t, e.targetHandle, flat[flat.length - 1])] };
  });
  // the pipes are laid on the board's own measures; the floor is squeezed after, all of it by the same rule
  const stands = all.filter((p) => p.n.type !== "group"), frames = all.filter((p) => p.n.type === "group");
  const squeezeX = squeezed(stands.map((p) => [p.x, p.x + p.w]), [...frames.flatMap((p) => [p.x, p.x + p.w]), ...belts.flatMap((b) => b.flat.filter((_, i) => i % 2 === 0))]);
  const squeezeZ = squeezed(stands.map((p) => [p.y, p.y + p.h]), [...frames.flatMap((p) => [p.y, p.y + p.h]), ...belts.flatMap((b) => b.flat.filter((_, i) => i % 2 === 1))]);
  const x0 = squeezeX(Math.min(...all.map((p) => p.x))), x1 = squeezeX(Math.max(...all.map((p) => p.x + p.w)));
  const z0 = squeezeZ(Math.min(...all.map((p) => p.y))), z1 = squeezeZ(Math.max(...all.map((p) => p.y + p.h)));
  const toX = (px: number) => (squeezeX(px) - (x0 + x1) / 2) * M, toZ = (px: number) => (squeezeZ(px) - (z0 + z1) / 2) * M;
  return {
    name, nodes, edges, w: (x1 - x0) * M, d: (z1 - z0) * M,
    spots: all.map((p) => { const [l, r, t, b] = [toX(p.x), toX(p.x + p.w), toZ(p.y), toZ(p.y + p.h)]; return { id: p.n.id, kind: p.n.type as Spot["kind"], node: p.n, label: p.n.data.label, detail: p.n.data.detail ?? "", depth: p.depth,
      x: (l + r) / 2, z: (t + b) / 2, w: r - l, d: b - t, work: about.get(p.n.id)?.work, gate: about.get(p.n.id)?.gate }; }),
    paths: belts.flatMap(({ e, flat }): Path[] => { const pts = tidy(flat, toX, toZ); return pts.length < 2 ? [] : [{ id: e.id, pts }]; }),
  };
}
