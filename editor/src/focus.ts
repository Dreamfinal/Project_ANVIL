import { parseHandle } from "./model";
import type { AnvilEdge, AnvilNode } from "./types";

/** 🔦 What a pick on the canvas lights (phase 7 item 246, owner 1 Dec 2026, looking at Nu's 11 writers: "เส้นมันแน่น
 *  จนไล่ไม่รู้เรื่องเลย" · "ฉันชอบไอเดียเส้น+กล่องสว่าง มันจะทำให้ไล่ง่ายขึ้นเยอะ"): the pipes of the picked boxes, gates and
 *  groups, and what stands at their other ends; the rest of the board fades (App: edge-dim / node-dim).
 *  A pipe into an open group's port goes on along the pipes out of that port (and one out of a port back along the
 *  pipes into it), so a box inside a group lights its way out too · only the way the work goes, not the other pipes
 *  that share the port. A folded group is a piece of its own: lit, not gone through. null = nothing picked.
 *  An open group picked is only a frame being picked (to move it, rename it, run it): it lights nothing, so a group click
 *  alone fades nothing (owner 1 Dec 2026, a click on the frame of "เฝ้าคู่แข่ง v2 ryt9" faded every box but 1.4,
 *  the one wired to the group's port: "เวลาคลิกกรุ๊ป มันจะจาง ทั้งๆที่ฉันไม่ได้คลิกกล่อง"). */
export function litAround(picked: string[], nodes: AnvilNode[], edges: AnvilEdge[]): { edges: Set<string>; nodes: Set<string> } | null {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const open = (id: string) => { const n = byId.get(id); return n?.type === "group" && !n.data.collapsed; };
  const pieces = picked.filter((id) => !open(id));
  if (!pieces.length) return null;
  const lit = { edges: new Set<string>(), nodes: new Set<string>(pieces) };
  // edges at a group's port, by which side of the port they are on: "into" = the work comes into the port
  const atPort = new Map<string, { into: AnvilEdge[]; outof: AnvilEdge[] }>();
  const slot = (g: string, p: string) => {
    const k = `${g}|${p}`;
    let s = atPort.get(k);
    if (!s) atPort.set(k, (s = { into: [], outof: [] }));
    return s;
  };
  for (const e of edges) {
    const s = byId.get(e.source), t = byId.get(e.target);
    const sh = s?.type === "group" ? parseHandle(e.sourceHandle) : null, th = t?.type === "group" ? parseHandle(e.targetHandle) : null;
    if (sh) slot(e.source, sh.port).outof.push(e);
    if (th) slot(e.target, th.port).into.push(e);
  }
  const todo: { e: AnvilEdge; dir: "down" | "up" | "both" }[] = [];
  for (const e of edges) if (lit.nodes.has(e.source) || lit.nodes.has(e.target)) todo.push({ e, dir: "both" });
  while (todo.length) {
    const { e, dir } = todo.pop()!;
    if (lit.edges.has(e.id)) continue;
    lit.edges.add(e.id);
    // downstream end: the work goes on out of the port it came into
    if (dir !== "up") {
      if (open(e.target) && !lit.nodes.has(e.target)) {
        const p = parseHandle(e.targetHandle);
        if (p) for (const x of slot(e.target, p.port).outof) todo.push({ e: x, dir: "down" });
      } else lit.nodes.add(e.target);
    }
    // upstream end: where the work came from, back through the port it left
    if (dir !== "down") {
      if (open(e.source) && !lit.nodes.has(e.source)) {
        const p = parseHandle(e.sourceHandle);
        if (p) for (const x of slot(e.source, p.port).into) todo.push({ e: x, dir: "up" });
      } else lit.nodes.add(e.source);
    }
  }
  return lit;
}
