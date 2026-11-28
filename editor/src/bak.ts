/** "BAK" on a box (owner 29 Nov 2026: "ลากกล่อง backup … ตั้งชื่อ … กดงานที่คาอยู่ไปใส่ backup · ฉันรำคาญมาก"): one press
 *  puts a 🗄 กล่อง Backup beside the box, named like it, and copies what sits there into it (App.tsx bakBox). */
import { newGate, nodeSize } from "./model";
import type { AnvilNode, GateNode } from "./types";

/** The box's own name, or "name (2)", "(3)" … when a 🗄 กล่อง Backup of the flow already has it. */
export function bakName(nodes: AnvilNode[], label: string): string {
  const taken = new Set(nodes.filter((n) => n.type === "gate" && n.data.gtype === "backup").map((n) => n.data.label));
  let name = label;
  for (let k = 2; taken.has(name); k++) name = `${label} (${k})`;
  return name;
}

const GAP = 40;

/** A new 🗄 กล่อง Backup at the right of src, in the same group, moved down past whatever is there already. */
export function bakGate(nodes: AnvilNode[], src: AnvilNode): GateNode {
  const made = newGate("backup", { x: 0, y: 0 }, src.parentId);
  const me = nodeSize(made);
  const near = nodes.filter((n) => n.id !== src.id && !n.hidden && (n.parentId ?? null) === (src.parentId ?? null))
    .map((n) => ({ ...n.position, ...nodeSize(n) }));
  const pos = { x: src.position.x + nodeSize(src).w + GAP, y: src.position.y };
  for (let k = 0; k < 60; k++) {
    const hit = near.find((q) => pos.x < q.x + q.w + 20 && pos.x + me.w + 20 > q.x && pos.y < q.y + q.h + 20 && pos.y + me.h + 20 > q.y);
    if (!hit) break;
    pos.y = hit.y + hit.h + GAP;
  }
  return { ...made, position: pos, data: { ...made.data, label: bakName(nodes, src.data.label || src.id) } };
}
