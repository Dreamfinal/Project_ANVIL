/** Which belts of the 3D hall run, and how far a finished piece goes by itself. Pure: no three.js here.
 *
 *  Not the board's rule (belt.ts). There a pipe into a group is lit while ANY box inside works, and one into a 📥 store
 *  never is. Walking along a belt, that read as a fault: eleven belts ran up to a group's doorway and ten of them lay
 *  dead right behind it (15 Dec 2026, the owner: "ถ้าสายพานมันเริ่มเข้ากรู๊ป มันจะไม่มีของไหล … มันไหลแค่นอกกรุ๊ป").
 *  In the hall a way runs whole or not at all:
 *  - toward(): back from every station at work, through doorways and gates of any kind, to the stations its work comes
 *    from. It does not tell which of two ways into one station brought the job in hand: both run
 *  - onward() / gone(): the way a piece that did leave a station takes, up to where it stops (a station, a store …) */
import type { SceneLive } from "../api";
import { parseHandle } from "../model";
import type { AnvilEdge, AnvilNode, GateType } from "../types";

/** gates a piece is through at once, by the one way out they have */
const THROUGH = new Set<GateType>(["or", "xor", "valve"]);
const listed = (edges: AnvilEdge[], key: "source" | "target") => {
  const m = new Map<string, AnvilEdge[]>();
  for (const e of edges) { const l = m.get(e[key]); if (l) l.push(e); else m.set(e[key], [e]); }
  return m;
};
/** a group's port is a doorway: the pipes on its two sides belong together */
const sameDoor = (a: string | null | undefined, b: string | null | undefined) => {
  const p = parseHandle(a), q = parseHandle(b);
  return !!p && !!q && p.kind === q.kind && p.port === q.port;
};

export class Ways {
  private byId: Map<string, AnvilNode>;
  private from: Map<string, AnvilEdge[]>; private into: Map<string, AnvilEdge[]>; private edge: Map<string, AnvilEdge>;
  constructor(nodes: AnvilNode[], edges: AnvilEdge[], private shut: (valve: string) => boolean) {
    this.byId = new Map(nodes.map((n) => [n.id, n]));
    this.from = listed(edges, "source"); this.into = listed(edges, "target"); this.edge = new Map(edges.map((e) => [e.id, e]));
  }
  private isShut(n: AnvilNode) { return n.type === "gate" && n.data.gtype === "valve" && this.shut(n.id); }

  /** the pipes that lead to a station with a job in hand. A job that only waits does not count: it may have no machine
   *  to take it, and its belts would look at work */
  toward(boxes: SceneLive["boxes"]): Set<string> {
    const on = new Set<string>(), todo = Object.entries(boxes).flatMap(([id, b]) => (b.doing > 0 ? this.into.get(id) ?? [] : []));
    for (let e = todo.pop(); e; e = todo.pop()) {
      const n = this.byId.get(e.source);
      if (!n || on.has(e.id) || this.isShut(n)) continue; // nothing comes by a shut valve
      on.add(e.id);
      if (n.type === "box") continue;
      const here = e, before = this.into.get(n.id) ?? [];
      todo.push(...(n.type === "group" ? before.filter((x) => sameDoor(x.targetHandle, here.sourceHandle)) : before));
    }
    return on;
  }

  /** the pipes a piece takes next, by itself, after this one */
  onward(id: string): string[] {
    const e = this.edge.get(id), n = e && this.byId.get(e.target);
    if (!e || !n) return [];
    const after = this.from.get(n.id) ?? [];
    if (n.type === "group") return after.filter((x) => sameDoor(x.sourceHandle, e.targetHandle)).map((x) => x.id);
    if (n.type === "gate" && THROUGH.has(n.data.gtype) && n.data.outputs.length === 1 && !this.isShut(n)) return after.map((x) => x.id);
    return [];
  }

  /** the pipes at a station's own ports */
  out(box: string, ports: string[]): string[] {
    return (this.from.get(box) ?? []).filter((e) => ports.includes(parseHandle(e.sourceHandle)?.port ?? "")).map((e) => e.id);
  }

  /** all the pipes a piece that left by these ports goes along */
  gone(box: string, ports: string[]): Set<string> {
    const on = new Set<string>(), todo = this.out(box, ports);
    for (let id = todo.pop(); id; id = todo.pop()) if (!on.has(id)) { on.add(id); todo.push(...this.onward(id)); }
    return on;
  }
}
