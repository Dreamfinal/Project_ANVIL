import type { Flow, FlowEdge, FlowNode } from "./types";

const box = (id: string, label: string, parent: string | null, x: number, y: number,
  ins: [string, string][] = [["in", "รับ"]], outs: [string, string][] = [["out", "ส่ง"]]): FlowNode => ({
  id, kind: "box", parent, label, x, y,
  inputs: ins.map(([pid, name]) => ({ id: pid, name, required: true })),
  outputs: outs.map(([pid, name]) => ({ id: pid, name })),
  executor: { type: "passthrough" }, trigger: "each", concurrency: null, requires: [],
});
const group = (id: string, label: string, x: number, y: number, w: number, h: number,
  ins: [string, string][], outs: [string, string][]): FlowNode => ({
  id, kind: "group", parent: null, label, x, y, w, h, collapsed: false,
  inputs: ins.map(([pid, name]) => ({ id: pid, name })), outputs: outs.map(([pid, name]) => ({ id: pid, name })),
});
let n = 0;
const e = (a: string, ap: string, b: string, bp: string, maxHops?: number): FlowEdge =>
  ({ id: `e${++n}`, from: { node: a, port: ap }, to: { node: b, port: bp }, ...(maxHops ? { maxHops } : {}) });

/** A small flow that shows every kind of connection: group → group, group → box, fan-out and a loop back. */
export function demoFlow(): Flow {
  n = 0;
  return {
    schema: "anvil-flow/1",
    name: "ตัวอย่าง",
    nodes: [
      box("src", "หาข่าว", null, 0, 140, [["in", "โจทย์"]], [["out", "ข่าวดิบ"]]),
      group("A", "กรุ๊ป A · ตั้งประเด็น", 300, 60, 560, 240, [["in", "ข่าวดิบ"]], [["out", "ประเด็น"]]),
      box("a1", "คัดข่าว", "A", 60, 96, [["in", "ข่าว"]], [["out", "ข่าวที่คัด"]]),
      box("a2", "ตั้งประเด็น", "A", 310, 96, [["in", "ข่าวที่คัด"]], [["out", "ประเด็น"]]),
      group("B", "กรุ๊ป B · เขียนและตรวจ", 960, 30, 600, 280, [["in", "ประเด็น"]], [["out", "บทความผ่าน"]]),
      box("b1", "นักเขียน", "B", 60, 96, [["in", "ประเด็น"], ["fix", "ข้อแก้"]], [["out", "ร่าง"]]),
      box("b2", "กรรมการ", "B", 330, 96, [["in", "ร่าง"]], [["pass", "ผ่าน"], ["fail", "ไม่ผ่าน"]]),
      box("tr", "แปล", null, 1680, 40, [["in", "บทความ"]], [["out", "ฉบับแปล"]]),
      box("img", "ทำรูป", null, 1680, 230, [["in", "บทความ"]], [["out", "รูป"]]),
      { id: "wait", kind: "gate", parent: null, label: "รอแปล + รูป", x: 1950, y: 130,
        gate: { type: "and", mode: "pair" },
        inputs: [{ id: "text", name: "ฉบับแปล" }, { id: "pic", name: "รูป" }], outputs: [{ id: "out", name: "ออก" }] },
      box("asm", "ประกอบ", null, 2180, 130, [["in", "ชิ้นส่วน"]], [["out", "แพ็กพร้อมส่ง"]]),
    ],
    edges: [
      e("src", "out", "A", "in"),
      e("A", "in", "a1", "in"), e("a1", "out", "a2", "in"), e("a2", "out", "A", "out"),
      e("A", "out", "B", "in"),
      e("B", "in", "b1", "in"), e("b1", "out", "b2", "in"), e("b2", "fail", "b1", "fix", 3), e("b2", "pass", "B", "out"),
      e("B", "out", "tr", "in"), e("B", "out", "img", "in"),
      e("tr", "out", "wait", "text"), e("img", "out", "wait", "pic"), e("wait", "out", "asm", "in"),
    ],
  };
}
