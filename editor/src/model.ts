import type { Connection } from "@xyflow/react";
import type {
  AnvilEdge, AnvilNode, BoxData, BoxNode, Executor, Flow, FlowEdge, FlowNode, GateData, GateNode, GroupData, GroupNode, MemoryKey,
  StickerMark, StickerNode,
} from "./types";

// ---------- sizes ----------
export const BOX_W = 231; // 210 + 10% (owner 11 Nov 2026: "ลองยืด แนวนอน ให้มากขึ้นอีกซัก 10% ดู")
export const BOX_HEAD = 46;
export const ROW = 24;
/** a group's head: tall, its name big (owner 10 Nov 2026: "ชื่อกรุ๊ปอะ มันควรใหญ่ๆเด่นๆนะ แบบอ่านกวาดละรู้เลยว่าเกี่ยวกับอะไร") */
export const GROUP_HEAD = 56;
export const GROUP_PAD = 30;
export const COLLAPSED_W = 230;
/** the fixed heading row over the ports of boxes and groups: "ขาเข้า (input)" · "ขาออก (output)" (owner 9 Nov 2026) */
export const PORT_HEAD = 20;
export const IN_HEAD = "ขาเข้า (input)";
export const OUT_HEAD = "ขาออก (output)";

/** the row of 📝 Notes stuck on a box (phase 7 item 17), between its head and its ports: a fixed height, so
 *  the port handles keep their places */
export const NOTE_ROW = 26;
export function boxHeight(d: BoxData) {
  return BOX_HEAD + (d.notes?.length ? NOTE_ROW : 0) + PORT_HEAD + portRows(d.inputs, d.outputs, BOX_W).rows * ROW + 10;
}
export function groupPortsHeight(d: GroupData) {
  return GROUP_HEAD + PORT_HEAD + Math.max(d.inputs.length, d.outputs.length, 1) * ROW + 12;
}
export const GATE_W = 165; // 150 + 10%, with the boxes
export const GATE_HEAD = 52;
export function gateHeight(d: GateData) {
  return GATE_HEAD + portRows(d.inputs, d.outputs, GATE_W).rows * ROW + 6;
}

// ---------- port rows ----------
// Input i and output i share a row while both names fit whole. When one pair does not, the node stacks them:
// every input on a row of its own, then every output, so each name gets the node's whole width
// (owner 11 Nov 2026: "พอคำมันยาวแล้วมันล้นเงี้ย ทำยังไงให้มันยังอ่านได้").
type PortLike = { name: string; format?: string; required?: boolean };
let measureCtx: CanvasRenderingContext2D | null | undefined;
let measureFamily = "";
/** Width in px of `s` at `px` in the canvas font; a rough guess where there is no canvas (tests). */
export function textWidth(s: string, px = 12): number {
  if (measureCtx === undefined) {
    measureCtx = typeof document !== "undefined" ? document.createElement("canvas").getContext("2d") : null;
  }
  if (!measureCtx) return s.length * px * 0.6;
  if (!measureFamily && document.body) measureFamily = getComputedStyle(document.body).fontFamily || "sans-serif";
  measureCtx.font = `${px}px ${measureFamily || "sans-serif"}`;
  return measureCtx.measureText(s).width;
}
/** a port label as drawn: its name, "(ไม่บังคับ)", and the file-type chip (10px text + 4px padding each side + 4px gap) */
export function portLabelWidth(p: PortLike, extra = ""): number {
  let w = textWidth(extra + p.name) + (p.required === false ? textWidth(" (ไม่บังคับ)") : 0);
  if (p.format) w += textWidth(`.${p.format}`, 10) + 12;
  return w;
}
export type PortRows = { stacked: boolean; rows: number; inRow: (i: number) => number; outRow: (i: number) => number;
  /** the label has its row to itself, so it may use the whole width */
  inWide: (i: number) => boolean; outWide: (i: number) => boolean };
/** Rows of a node `width` px wide, its labels 12px in from each edge with at least 10px between a pair. */
export function portRows(inputs: PortLike[], outputs: PortLike[], width: number, outExtra = ""): PortRows {
  const room = width - 24 - 10;
  const n = Math.max(inputs.length, outputs.length);
  let fits = true;
  for (let i = 0; i < n && fits; i++) {
    const a = inputs[i] ? portLabelWidth(inputs[i]) : 0;
    const b = outputs[i] ? portLabelWidth(outputs[i], outExtra) : 0;
    if (a && b && a + b > room) fits = false;
  }
  if (fits) return { stacked: false, rows: Math.max(n, 1), inRow: (i) => i, outRow: (i) => i,
    inWide: (i) => !outputs[i], outWide: (i) => !inputs[i] };
  return { stacked: true, rows: inputs.length + outputs.length, inRow: (i) => i, outRow: (i) => inputs.length + i,
    inWide: () => true, outWide: () => true };
}

// ---------- gates ----------
/** Timer weekdays, 0 = Monday … 6 = Sunday (same numbers as the flow file and the server). */
export const DAY_NAMES = ["จ", "อ", "พ", "พฤ", "ศ", "ส", "อา"];

/** "ทุกวัน", "จ–ศ", "ส–อา" or a list such as "จ พ ศ". */
export function daysText(days?: number[]): string {
  const set = [...new Set(days ?? [])].filter((x) => x >= 0 && x <= 6).sort((a, b) => a - b);
  if (!set.length || set.length === 7) return "ทุกวัน";
  const run = set.every((x, i) => i === 0 || x === set[i - 1] + 1);
  if (run && set.length >= 3) return `${DAY_NAMES[set[0]]}–${DAY_NAMES[set[set.length - 1]]}`;
  if (set.length === 2 && set[0] === 5 && set[1] === 6) return "ส–อา";
  return set.map((x) => DAY_NAMES[x]).join(" ");
}

export const GATE_INFO: Record<string, { name: string; hint: string }> = {
  or: { name: "OR หรือ", hint: "มีของเข้าขาไหนก็ได้ ส่งต่อทันทีทีละชิ้น" },
  and: { name: "AND และ", hint: "รอให้ทุกขามีของของข่าวเดียวกัน ขาละ 1 ชิ้น แล้วส่งต่อรวมกัน" },
  and_all: { name: "AND ครบทุกชิ้น", hint: "รอจนต้นทางทุกขาทำเสร็จหมด แล้วส่งทุกชิ้นของข่าวเดียวกันรวมกัน ไม่ต้องรู้ว่ากี่ชิ้น (เช่น คำแปลกี่ภาษาก็ได้)" },
  xor: { name: "XOR มาก่อนได้ทำก่อน", hint: "ชิ้นที่มาถึงก่อนได้ไปต่อ ชิ้นที่มาทีหลังของข่าวเดียวกันถูกทิ้ง" },
  timeout: { name: "จับเวลา", hint: "ถ้า 'มาแล้ว' ไม่มาในเวลาที่ตั้ง ส่งออกขาเกินเวลา (ซ่อนจากแถบชิ้นส่วนชั่วคราว)" },
  buffer: { name: "Buffer สะสมให้ครบ แล้วทำ", hint: "สะสมให้ครบ N ชิ้นแล้วส่งต่อรวมกัน หรือส่งทันทีเมื่อมีของเข้าขาสั่งปล่อย" },
  filter: { name: "IF ถ้า…", hint: "ตรวจค่าที่แนบมากับชิ้นงาน ถ้าจริงไปขา 'จริง' ถ้าไม่จริงไปขา 'ไม่จริง' · เช็กอายุข่าวได้ (อายุไม่เกิน / เก่ากว่า N วัน)" },
  // phase 7 item 242 (owner 1 Dec 2026: "ถ้ามัน output เดียว แล้วไปแยกที่ if เอา ว่า บกเลือกใคร")
  switch: { name: "แยกทาง ตามป้าย", hint: "ดูป้ายที่ติดมากับชิ้นงาน (ชื่อช่องในไฟล์ .json) แล้วส่งไปทางที่ชื่อตรงกับค่าในป้าย ทางละกล่องก็ได้ · ไม่มีป้าย ป้ายไม่ตรงทางไหน หรือป้ายสองใบขัดกัน ไปขา 'ไม่ตรงทางไหน' ไม่เดา · ทำที่ Server ไม่ใช้ AI · แยกแค่จริง/ไม่จริง ใช้ IF" },
  // owner 11 Nov 2026 (asked whether two open valves on one output send to both): "นายควรเขียนใส่คำอธิบายการใช้วาว ด้วย"
  valve: { name: "Valve วาล์ว", hint: "เปิด/ปิดท่อด้วยมือ · ปิด = ของไม่ไหลเส้นนี้เลย (เหมือนถอดสายชั่วคราว) ไม่มีของกองที่วาล์ว ท่อจางลง · ขาออกเดียวต่อหลายท่อ ของถูกถ่ายสำเนาไปทุกท่อ ใช้วาล์วปิดทางที่ไม่อยากส่ง · อยากเก็บของไว้ใช้ทีหลัง ใช้กล่องเก็บของ" },
  clock: { name: "Timer นาฬิกา", hint: "ส่งสัญญาณตามเวลา (ตามเวลา HH:MM หรือทุก N นาที เลือกวันในสัปดาห์ได้) ใช้เริ่มผังหรือสั่งปล่อย Buffer" },
  delay: { name: "Delay หน่วงเวลา", hint: "ของเข้ามาแล้วถือไว้ตามเวลาที่ตั้ง (นับถอยหลัง) ครบเวลาค่อยส่งต่อ" },
  not: { name: "NOT", hint: "ยังทำไม่เสร็จ: ยังหากรณีใช้งานจริงไม่ได้" },
  send: { name: "ส่งไปโรงงานอื่น", hint: "ต่อท่อเข้า แล้วเลือกโรงงานปลายทางกับช่องรับของโรงงานนั้น ของที่ไหลมาถึงไปรอในช่องรับของโรงงานนั้น (ถ้าโรงงานนั้นรันอยู่ เข้าทำต่อทันที)" },
  receive: { name: "รับจากโรงงานอื่น", hint: "ช่องรับของโรงงานนี้ โรงงานอื่นส่งของมาที่นี่ได้ หรือนำเข้าไฟล์ / โฟลเดอร์จากเครื่องเองก็ได้ ต่อท่อออกไปกล่องแรก · ตั้งให้เริ่มรันเองเมื่อมีของเข้าได้" },
  memory: { name: "ถังจำ (เช็กซ้ำ)", hint: "จำของที่เคยผ่านมาแล้ว ของที่เคยเห็น (ลิงก์ตรงกัน หัวข้อคล้ายกัน ฯลฯ) ออกขา 'ซ้ำ' ของที่ไม่เคยเห็นออกขา 'ใหม่' แล้วจดลงถัง · ถังใช้ร่วมกันข้ามโรงงานได้ · ทำที่ Server ไม่ใช้ AI · กด 📖 วิธีใช้ ในแถบตั้งค่า · อยากแจกของจากรายการให้หลายงานไม่ชนกัน ใช้ จองคิว" },
  // phase 7 item 191 (owner 25 Nov 2026: "อันนึงมันใช้เชคซ้ำ อีกอันมันใช้จองคิว … มันคนละคอนเซปกันนะ แยกกล่องจะดีกว่า")
  claim: { name: "จองคิว", hint: "ของที่เข้ามามีรายการให้เลือก หยิบตัวแรกๆ ที่ยังไม่มีใครหยิบ (จดลงถัง) ออกขา 'ได้คิว' ตัวละชิ้น · หยิบหมดแล้วออกขา 'หมดคิว' · หลาย session หยิบจากรายการเดียวกันพร้อมกันก็ไม่ได้ตัวซ้ำ · ทำที่ Server ไม่ใช้ AI · อยากเช็กของทีละชิ้นว่าเคยเห็นไหม ใช้ ถังจำ · กด 📖 วิธีใช้ ในแถบตั้งค่า" },
  // phase 7 item 49 (owner 11 Nov 2026: "พอไหลมา ก็เก็บไว้ที่กล่องนี้ เป็น database ชนิดนึง" · "ถ้าฉันอยากใช้ของในกล่องนั้นอะ
  // … มันควรไหลออกไปได้นะ")
  store: { name: "กล่องเก็บของ", hint: "ของที่ไหลมาถึงเก็บไว้ที่นี่ ข้ามรอบ ไม่หาย กด 📦 เพื่อดู อ่านไฟล์ หรือลบ · ช่องออกมีสวิตช์ในตัว เริ่มต้นปิด (ยังไม่เอาไปใช้) ไม่ต้องต่อวาล์ว · เปิดช่องออกแล้วกด ▶ ปล่อยออก ของจึงไหลไปตามท่อ · ใช้เป็นปลายทางของผลงาน หรือที่พักของเสียก็ได้ · อยากแบ็กอัปงาน ใช้กล่อง Backup" },
  // phase 7 item 256 (owner 3 Dec 2026: "ตั้งชื่อมันว่า "ตู้เอกสาร"" · "คอนเซปคือ "ทำก่อน"" · "ส่งเมื่อเฝ้า 2 ว่าง"): a store of the other kind
  cabinet: { name: "ตู้เอกสาร", hint: "ของที่ไหลมาถึงรอในตู้ แล้วตู้ส่งเองทีละชิ้นตามลำดับใน Note (เช่น 1 ทอง 2 ฟุตบอล: ทองหมดก่อนแล้วค่อยฟุตบอล ที่ไม่ตรงเรื่องไหนไปท้ายสุด) · ส่งเมื่อโรงงานปลายทางมีของที่ยังไม่ได้เริ่มทำน้อยกว่าที่ตั้งไว้ จึงไม่กองที่ปลายทาง · ต่อขาออกเข้าเกต 'ส่งไปโรงงานอื่น' · แก้ Note เมื่อไหร่ คิวเปลี่ยนทันที · อยู่ในตู้เกินกี่วันทิ้งเอง · ปิดช่องออก = หยุดส่ง · ทำที่ Server ไม่ใช้ AI" },
  // phase 7 item 163 (owner 19 Nov 2026: "ฉันอยากเพิ่มกล่อง Backup มาต่างหาก … โดยไม่ต้องต่อท่อ" · "เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ")
  // phase 7 item 250 (owner 2 Dec 2026: "เราก็เพิ่มอีกเกตนึง เกตที่เอาไว้แปะ prompt จากมนุษย์"): one gate, two kinds
  paste_prompt: { name: "โจทย์ทีม", hint: "แปะ prompt ของทีมไว้ที่นี่ชุดเดียว แล้วต่อท่อเข้ากล่อง 🔌 ส่ง API หรือ 📋 รวมโจทย์ · ทุกข่าวที่เข้ากล่องนั้นได้โจทย์นี้ไปด้วย (โจทย์ทีม + ไฟล์ของข่าว) · แก้โจทย์แล้ว รอบถัดไปใช้ฉบับใหม่ · ไม่มีของไหลตามท่อนี้ ไม่ต้องรอ" },
  paste_answer: { name: "วางคำตอบ", hint: "ข่าวที่มาถึงรอที่นี่ให้คนทำ: กด ⬇ ดาวน์โหลด zip ไปวางใน ChatGPT แล้วเอาคำตอบมาวางที่เกตนี้ คำตอบไหลออกไปต่อเป็นข่าวเดิม · ต่อหลังกล่อง 📋 รวมโจทย์ · รอบรันรอจนกว่าจะวางครบ" },
  backup: { name: "กล่อง Backup", hint: "ที่เก็บสำเนางาน ไม่ต้องต่อท่อ · กด 📦 ที่กล่องที่มีงานคา แล้วเลือก 🗄 แบ็กอัป ไปกล่องนี้ (ของเดิมยังอยู่) · กด ↩ คืนที่เดิม งานกลับไปอยู่ที่ที่มันมาเสมอ รอกล่องถัดไปเหมือนตอนแบ็กอัป · ตอนรัน ไม่มีงานไหลเข้าออกกล่องนี้" },
};
/** gates listed under "โรงงานอื่น" in the parts shelf, not under "เกต" */
export const FACTORY_GATES = new Set(["send", "receive"]);
/** gates listed under "ข้อมูล" (phase 7 items 43, 49) */
export const DATA_GATES = new Set(["store", "cabinet", "backup", "memory", "claim"]);
/** gates listed under "แปะข้อความ" (phase 7 item 250): the team's prompt, and where a person pastes an AI's answer */
export const PASTE_GATES = new Set(["paste_prompt", "paste_answer"]);

/** 🛢 one key of a memory gate in words: "url ตรงกัน" · "title คล้าย 85%" · "บรรทัดแรก ตรงกัน" */
export function memoryKeyText(k: MemoryKey) {
  const what = k.from === "first_line" ? "บรรทัดแรก" : k.from === "file" ? "ทั้งไฟล์" : (k.field?.trim() || "?");
  return k.match === "similar" ? `${what} คล้าย ${k.percent ?? 85}%` : `${what} ตรงกัน`;
}

/** ⑂ แยกทาง: the way out that takes what no way is named after (its id is "other", as the server's GATE_PORTS) */
export const SWITCH_OTHER = "ไม่ตรงทางไหน";

export function gateKey(d: GateData) {
  if (d.gtype === "paste") return d.config.mode === "prompt" ? "paste_prompt" : "paste_answer";
  if (d.gtype === "store" && d.config.mode === "cabinet") return "cabinet";
  return d.gtype === "and" && d.config.mode === "all" ? "and_all" : d.gtype;
}

/** AND: one way out per way in (owner 10 Nov 2026: "ข้อความ+รูป … AND มันควรกำหนดขาออกได้"): leg "in1" leaves by
 *  "o_in1" with the same name, so text and picture reach their own ports of the next box (still as one job) */
export function andOutputs(inputs: { id: string; name: string }[]) {
  return inputs.map((p) => ({ id: `o_${p.id}`, name: p.name }));
}
/** an AND gate drawn before 10 Nov 2026: one "ออก" carrying every leg */
export const andOneOut = (d: GateData) => d.gtype === "and" && d.outputs.length === 1 && d.outputs[0].id === "out";

export function newGate(kind: string, position: { x: number; y: number }, parentId?: string): GateNode {
  const two = () => [{ id: "in1", name: "1" }, { id: "in2", name: "2" }];
  const spec: Record<string, Pick<GateData, "gtype" | "config" | "inputs" | "outputs">> = {
    or: { gtype: "or", config: {}, inputs: two(), outputs: [{ id: "out", name: "ออก" }] },
    and: { gtype: "and", config: { mode: "pair" }, inputs: two(), outputs: andOutputs(two()) },
    and_all: { gtype: "and", config: { mode: "all" }, inputs: two(), outputs: andOutputs(two()) },
    xor: { gtype: "xor", config: {}, inputs: two(), outputs: [{ id: "out", name: "ออก" }] },
    timeout: { gtype: "timeout", config: { seconds: 1800 },
      inputs: [{ id: "start", name: "เริ่มนับ" }, { id: "arrived", name: "มาแล้ว" }], outputs: [{ id: "late", name: "เกินเวลา" }] },
    buffer: { gtype: "buffer", config: { size: 10, scope: "run" },
      inputs: [{ id: "in", name: "เข้า" }, { id: "release", name: "สั่งปล่อย" }], outputs: [{ id: "out", name: "ออก" }] },
    filter: { gtype: "filter", config: { field: "คะแนน", op: ">=", value: 7 },
      inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "pass", name: "จริง" }, { id: "fail", name: "ไม่จริง" }] },
    switch: { gtype: "switch", config: { field: "โต๊ะ" }, inputs: [{ id: "in", name: "เข้า" }],
      outputs: [{ id: uid("w"), name: "ทาง 1" }, { id: uid("w"), name: "ทาง 2" }, { id: "other", name: SWITCH_OTHER }] },
    valve: { gtype: "valve", config: { open: true }, inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ออก" }] },
    clock: { gtype: "clock", config: { daily: "06:00" }, inputs: [], outputs: [{ id: "tick", name: "ถึงเวลา" }] },
    delay: { gtype: "delay", config: { seconds: 300 }, inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ออก" }] },
    not: { gtype: "not", config: {}, inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ออก" }] },
    send: { gtype: "send", config: {}, inputs: [{ id: "in", name: "เข้า" }], outputs: [] },
    receive: { gtype: "receive", config: { autostart: false }, inputs: [], outputs: [{ id: "out", name: "ออก" }] },
    memory: { gtype: "memory", config: { bucket: "", keys: [{ from: "value", field: "url", match: "exact" }], within_days: 30, record: true, near: 3 },
      inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "new", name: "ใหม่" }, { id: "dup", name: "ซ้ำ" }] },
    claim: { gtype: "claim", config: { bucket: "", list: "", key: "", take: 1, within_days: 1 },
      inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "got", name: "ได้คิว" }, { id: "none", name: "หมดคิว" }] },
    store: { gtype: "store", config: {}, inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ปล่อยออก" }] },
    // 🗂 every setting said (the Server guesses none): the Note is picked in the side panel; the way out starts closed
    cabinet: { gtype: "store", config: { mode: "cabinet", note: "", field: "title", room: 10, keep_days: 7 },
      inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ส่งออก" }] },
    backup: { gtype: "backup", config: {}, inputs: [], outputs: [] },
    paste_prompt: { gtype: "paste", config: { mode: "prompt", text: "" }, inputs: [], outputs: [{ id: "out", name: "โจทย์" }] },
    paste_answer: { gtype: "paste", config: { mode: "answer" }, inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "คำตอบ" }] },
  };
  const s = spec[kind] ?? spec.or;
  return {
    id: uid("t"), type: "gate", position, ...(parentId ? { parentId, extent: "parent" as const } : {}),
    data: { label: GATE_INFO[kind]?.name ?? kind, ...s },
  };
}

// ---------- ids ----------
export function uid(prefix: string) {
  return `${prefix}_${Math.random().toString(36).slice(2, 8)}${Date.now().toString(36).slice(-3)}`;
}

// ---------- handles ----------
// box:    in:<port> (target)                 out:<port> (source)
// group:  gin:<port> outer target, gin:<port>:inner source
//         gout:<port>:inner target, gout:<port> outer source
export type HandleInfo = { kind: "in" | "out" | "gin" | "gout"; port: string; inner: boolean };

export function parseHandle(h: string | null | undefined): HandleInfo | null {
  if (!h) return null;
  const parts = h.split(":");
  if (parts.length < 2) return null;
  const kind = parts[0] as HandleInfo["kind"];
  if (!["in", "out", "gin", "gout"].includes(kind)) return null;
  return { kind, port: parts[1], inner: parts[2] === "inner" };
}

export function sourceHandleFor(n: AnvilNode, port: string) {
  if (n.type !== "group") return `out:${port}`;
  const isIn = n.data.inputs.some((p) => p.id === port);
  return isIn ? `gin:${port}:inner` : `gout:${port}`;
}
export function targetHandleFor(n: AnvilNode, port: string) {
  if (n.type !== "group") return `in:${port}`;
  const isIn = n.data.inputs.some((p) => p.id === port);
  return isIn ? `gin:${port}` : `gout:${port}:inner`;
}

/** The container (group id, or null for the top level) in which a pipe end is drawn. */
function scopeOf(n: AnvilNode, h: HandleInfo): string | null {
  if (n.type !== "group") return n.parentId ?? null;
  return h.inner ? n.id : n.parentId ?? null;
}

export function connectionProblem(c: Connection | AnvilEdge, nodes: AnvilNode[], edges: AnvilEdge[]): string | null {
  const s = nodes.find((n) => n.id === c.source);
  const t = nodes.find((n) => n.id === c.target);
  const sh = parseHandle(c.sourceHandle);
  const th = parseHandle(c.targetHandle);
  if (!s || !t || !sh || !th) return "ต่อไม่ได้";
  const okSource = sh.kind === "out" || (sh.kind === "gin" && sh.inner) || (sh.kind === "gout" && !sh.inner);
  const okTarget = th.kind === "in" || (th.kind === "gin" && !th.inner) || (th.kind === "gout" && th.inner);
  if (!okSource || !okTarget) return "ต้องลากจากพอร์ตส่งไปพอร์ตรับ";
  if (scopeOf(s, sh) !== scopeOf(t, th)) return "ท่อทะลุขอบกรุ๊ปไม่ได้ ให้ต่อผ่านพอร์ตขอบของกรุ๊ป";
  if (s.id === t.id && s.type === "group" && sh.port === th.port) return "ต่อพอร์ตเดียวกันเข้าหาตัวเองไม่ได้";
  const dup = edges.some((e) => e.source === c.source && e.target === c.target &&
    e.sourceHandle === c.sourceHandle && e.targetHandle === c.targetHandle);
  if (dup) return "มีท่อนี้อยู่แล้ว";
  return null;
}

// ---------- ordering / hierarchy ----------
export function depthOf(id: string, byId: Map<string, AnvilNode>): number {
  let d = 0;
  let cur = byId.get(id)?.parentId;
  while (cur) {
    d++;
    cur = byId.get(cur)?.parentId;
    if (d > 1000) break;
  }
  return d;
}

/** React Flow needs parents before children. */
export function sortByDepth(nodes: AnvilNode[]): AnvilNode[] {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  return [...nodes].sort((a, b) => depthOf(a.id, byId) - depthOf(b.id, byId));
}

export function descendants(id: string, nodes: AnvilNode[]): Set<string> {
  const out = new Set<string>();
  let frontier = [id];
  while (frontier.length) {
    const next: string[] = [];
    for (const n of nodes) if (n.parentId && frontier.includes(n.parentId) && !out.has(n.id)) {
      out.add(n.id);
      next.push(n.id);
    }
    frontier = next;
  }
  return out;
}

export function nodeSize(n: AnvilNode): { w: number; h: number } {
  if (n.type === "sticker") {
    const s = stickerSize(n.data.mark, stickerHeight(n), stickerWidth(n));
    return { w: n.measured?.width ?? s.w, h: n.measured?.height ?? s.h };
  }
  if (n.type === "box") return { w: n.measured?.width ?? BOX_W, h: n.measured?.height ?? boxHeight(n.data) };
  if (n.type === "gate") return { w: n.measured?.width ?? GATE_W, h: n.measured?.height ?? gateHeight(n.data) };
  return { w: (n.width ?? n.measured?.width ?? 400) as number, h: (n.height ?? n.measured?.height ?? 260) as number };
}

/** Hide everything inside collapsed groups. */
export function applyVisibility(nodes: AnvilNode[]): AnvilNode[] {
  const hidden = new Set<string>();
  for (const n of nodes) if (n.type === "group" && n.data.collapsed) descendants(n.id, nodes).forEach((d) => hidden.add(d));
  return nodes.map((n) => (!!n.hidden === hidden.has(n.id) ? n : { ...n, hidden: hidden.has(n.id) }));
}

// ---------- 🏷 stickers ----------
/** the stickers on the "สติ๊กเกอร์" shelf, in order (owner 27 Nov 2026): name · what it shows · its own colour.
 *  The server keeps the same list of marks (compile.STICKER_MARKS) */
export const STICKERS: { mark: StickerMark; name: string; text: string; color: string }[] = [
  { mark: "check", name: "ติ๊กถูก", text: "✓", color: "#2e9d5b" },
  { mark: "cross", name: "กากบาท", text: "✕", color: "#c23b30" },
  ...(["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"] as const).map((d) => ({ mark: d, name: `เลข ${d}`, text: d, color: "#2f6fdb" })),
  { mark: "good", name: "Good", text: "Good", color: "#2e9d5b" },
  { mark: "normal", name: "Normal", text: "Normal", color: "#c79a12" },
  { mark: "bad", name: "Bad", text: "Bad", color: "#c23b30" },
  // Thai word stickers (owner 1 Dec 2026: "ผ่าน! << สีเชียว กาก! << สีแดง แก้อยู่! << สีเหลือง")
  { mark: "pass", name: "ผ่าน!", text: "ผ่าน!", color: "#2e9d5b" },
  { mark: "fail", name: "กาก!", text: "กาก!", color: "#c23b30" },
  { mark: "fixing", name: "แก้อยู่!", text: "แก้อยู่!", color: "#f5c518" },
  // 📝 a post-it to write on (owner 29 Nov 2026: "สติ๊กเกอร์แบบ โพสอิท แปะแล้ว พิมพ์ข้อความเข้าไปในโพสอิทได้")
  { mark: "note", name: "โพสอิท", text: "", color: "#ffe58a" },
];
const STICKER_BY_MARK = new Map(STICKERS.map((s) => [s.mark, s]));
export const stickerInfo = (mark: StickerMark) => STICKER_BY_MARK.get(mark) ?? STICKERS[0];
export const isStickerMark = (v: unknown): v is StickerMark => typeof v === "string" && STICKER_BY_MARK.has(v as StickerMark);
/** a round badge for ✓ ✕ and the numbers, a wider one for the words (styles.css .sticker), at its usual height or
 *  the one it was resized to (owner 28 Nov 2026: "มันต้องขยาย หดได้"); it keeps its shape, so one number says its size.
 *  A 📝 post-it is a sheet: its width and height change apart, and it is bigger, to write on */
export const STICKER_MIN = 20, STICKER_MAX = 400; // px tall; the server checks the same (compile.STICKER_SIZE)
export const NOTE_MIN = 60, NOTE_MAX = 800;       // px wide and tall, a post-it (compile.NOTE_SIZE)
export const NOTE_TEXT_MAX = 2000;                // letters on a post-it (compile.NOTE_TEXT_MAX)
export const isNote = (mark: StickerMark) => mark === "note";
export const stickerLimits = (mark: StickerMark) => (isNote(mark) ? { min: NOTE_MIN, max: NOTE_MAX } : { min: STICKER_MIN, max: STICKER_MAX });
export const stickerSize = (mark: StickerMark, size?: number, width?: number) => {
  if (isNote(mark)) return { w: width ?? 180, h: size ?? 130 };
  const word = stickerInfo(mark).text.length > 1;
  const h = size ?? (word ? 34 : 40);
  return { w: Math.round(word ? (h * 84) / 34 : h), h };
};
/** the height / width a sticker on the canvas was resized to (missing: its usual one) */
export const stickerHeight = (n: StickerNode) => (typeof n.height === "number" ? Math.round(n.height) : undefined);
export const stickerWidth = (n: StickerNode) => (typeof n.width === "number" ? Math.round(n.width) : undefined);
/** a palette kind "sticker:<mark>" → the mark (null: not a sticker) */
export const stickerOfKind = (kind: string): StickerMark | null => {
  const m = kind.startsWith("sticker:") ? kind.slice(8) : "";
  return isStickerMark(m) ? m : null;
};

/** A sticker is on a layer of its own above the flow (owner 28 Nov 2026: "สติ๊กเกอร์ควรอยู่อีก layer ไม่เกี่ยวกับผัง"):
 *  never in a group (a group grew to hold one, and the pipes round the group moved), never laid around by the pipes */
export function newSticker(mark: StickerMark, position: { x: number; y: number }): StickerNode {
  return { id: uid("s"), type: "sticker", position, data: { label: stickerInfo(mark).name, inputs: [], outputs: [], mark } };
}

/** 📋 Ctrl+C / Ctrl+V of what is picked on the board (phase 7 item 227; owner 30 Nov 2026 for the team: "ctrl+c / ctrl+v
 *  ทั้งกรุ๊ปได้ … ท่อมันต้องต่อด้วย" → "เริ่มตามที่แนะนำ"). One clipboard for every kind: boxes, gates, groups with all that
 *  is in them, stickers and post-its (item 201 round 4, owner 29 Nov 2026: "สติ๊กเกอร์ รวมถึง โพสอิท สามารถ ctrl+c ctrl+v
 *  ได้ ... ข้อความก้ต้องถูกก๊อบไปด้วย": they paste as before).
 *  - what is copied is the pieces as the flow keeps them (toFlow), read back through fromFlow, so a paste is checked
 *    like a file that opens; a box's settings come with it: AGENTS.md is in the box, its scripts, examples, panel,
 *    form and check are files named by sha256 in the Server's one store (blobs.py: a name anywhere keeps the file)
 *  - the pipes go when both ends are copied. A pipe to anything not copied stays behind, the group keeps the port:
 *    a pipe from the box feeding the old group would feed the copy the same work (twice the jobs and tokens)
 *  - a factory keeps its own Notes and Agents: the Notes a box has are carried as name and text, and `factory` says
 *    where it came from, so a paste into another factory makes them there (App: pasteBoard)
 *  - nothing of a run comes: what sits at a box, its history, stats, a Backup's copies are kept by node id, the
 *    paste has new ids */
export const BOARD_CLIP = "application/x-anvil-board";
export type ClipNote = { id: string; name: string; text: string };
export type BoardClip = { schema: "anvil-clip/1"; factory: string; flow: Flow; notes: ClipNote[] };
export type ClipCount = { groups: number; boxes: number; gates: number; stickers: number; pipes: number };
const countOf = (nodes: { type?: string; kind?: string }[], pipes: number): ClipCount => {
  const k = (t: string) => nodes.filter((n) => (n.type ?? n.kind) === t).length;
  return { groups: k("group"), boxes: k("box"), gates: k("gate"), stickers: k("sticker"), pipes };
};
/** "กรุ๊ป 1 · กล่อง 8 · เกต 3 · ท่อ 12" (what is there only) */
export function clipCountText(c: ClipCount): string {
  return ([["กรุ๊ป", c.groups], ["กล่อง", c.boxes], ["เกต", c.gates], ["สติ๊กเกอร์", c.stickers], ["ท่อ", c.pipes]] as const)
    .filter(([, n]) => n > 0).map(([w, n]) => `${w} ${n.toLocaleString()}`).join(" · ");
}
/** where a node stands on the canvas (its place is counted from its group's corner) */
function onCanvas(n: AnvilNode, byId: Map<string, AnvilNode>): { x: number; y: number } {
  const at = { ...n.position };
  for (let p = n.parentId, k = 0; p && k < 1000; p = byId.get(p)?.parentId, k++) {
    const g = byId.get(p);
    if (!g) break;
    at.x += g.position.x; at.y += g.position.y;
  }
  return at;
}
/** the picked pieces (a group: with everything in it) for the clipboard. A piece whose group is not copied comes out
 *  of it, where it stands on the canvas. notes = this factory's Notes as the page has them (null: not read yet) */
export function copyBoard(nodes: AnvilNode[], edges: AnvilEdge[], ids: string[], factory: string, notes: ClipNote[] | null):
  { clip: string; text: string; count: ClipCount; pipesLeft: number } | null {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const picked = new Set(ids.filter((id) => byId.has(id) && !byId.get(id)!.hidden));
  for (const id of [...picked]) if (byId.get(id)!.type === "group") for (const d of descendants(id, nodes)) picked.add(d);
  if (!picked.size) return null;
  const these = nodes.filter((n) => picked.has(n.id)).map((n) => (n.parentId && !picked.has(n.parentId)
    ? { ...n, parentId: undefined, extent: undefined, position: onCanvas(n, byId) } as AnvilNode : n));
  const flow = toFlow(factory, these, edges);
  const touching = edges.filter((e) => picked.has(e.source) !== picked.has(e.target)).length;
  const used = new Set(these.flatMap((n) => (n.type === "box" ? (n.data.notes ?? []).map((r) => r.id) : [])));
  const clip: BoardClip = { schema: "anvil-clip/1", factory, flow,
    notes: (notes ?? []).filter((x) => used.has(x.id)).map(({ id, name, text }) => ({ id, name, text })) };
  // as plain text: the post-its' words (pasting outside ANVIL), else the names of what was copied
  const words = these.flatMap((n) => (n.type === "sticker" && n.data.text?.trim() ? [n.data.text] : []));
  const text = words.length ? words.join("\n\n") : these.filter((n) => !n.parentId).map((n) => n.data.label).join("\n");
  return { clip: JSON.stringify(clip), text, count: countOf(these, flow.edges.length), pipesLeft: touching };
}
/** a clipboard's pieces as new ones (new ids, pipes joined to the new ids), the top left of them all at `at`; a group
 *  pasted whole is named "… สำเนา". null = not something this board pastes */
export function pasteBoard(raw: string, at: { x: number; y: number }):
  { nodes: AnvilNode[]; edges: AnvilEdge[]; factory: string; notes: ClipNote[]; count: ClipCount } | null {
  let parsed: unknown;
  try { parsed = JSON.parse(raw); } catch { return null; }
  const c = parsed as Partial<BoardClip> | null;
  const f = c?.flow as Partial<Flow> | undefined;
  if (!c || c.schema !== "anvil-clip/1" || typeof c.factory !== "string" || !f || f.schema !== "anvil-flow/1"
    || !Array.isArray(f.nodes) || !Array.isArray(f.edges)) return null;
  const okNode = (x: FlowNode) => !!x && typeof x === "object" && typeof x.id === "string" && Number.isFinite(x.x) && Number.isFinite(x.y)
    && ["box", "gate", "group", "sticker"].includes(x.kind) && (x.kind !== "sticker" || isStickerMark(x.sticker?.mark));
  const kept = f.nodes.filter(okNode);
  const has = new Set(kept.map((x) => x.id));
  const read = fromFlow({ schema: "anvil-flow/1", name: c.factory, nodes: kept.map((x) => (x.parent && !has.has(x.parent) ? { ...x, parent: null } : x)),
    edges: f.edges.filter((e) => e && has.has(e.from?.node) && has.has(e.to?.node)) });
  if (!read.nodes.length) return null;
  const PREFIX = { box: "b", gate: "t", group: "g", sticker: "s" } as const;
  const id = new Map(read.nodes.map((n) => [n.id, uid(PREFIX[n.type])]));
  const top = read.nodes.filter((n) => !n.parentId);
  const box = top.reduce((b, n) => {
    const s = nodeSize(n);
    return { l: Math.min(b.l, n.position.x), t: Math.min(b.t, n.position.y), r: Math.max(b.r, n.position.x + s.w), b: Math.max(b.b, n.position.y + s.h) };
  }, { l: Infinity, t: Infinity, r: -Infinity, b: -Infinity });
  // the top left corner where the mouse is (a group can be taller than the screen: centred on the mouse, most of it
  // went above and over what was there)
  const dx = at.x - box.l, dy = at.y - box.t;
  const nodes = read.nodes.map((n) => {
    const out = { ...n, id: id.get(n.id)!, ...(n.parentId ? { parentId: id.get(n.parentId)! } : {}) } as AnvilNode;
    if (n.parentId) return out;
    out.position = { x: Math.round(n.position.x + dx), y: Math.round(n.position.y + dy) };
    out.selected = true;
    if (out.type === "group") out.data = { ...out.data, label: `${out.data.label} สำเนา` };
    return out;
  });
  const edges: AnvilEdge[] = [];
  for (const e of read.edges) {
    const pipe: AnvilEdge = { ...e, id: uid("e"), source: id.get(e.source)!, target: id.get(e.target)!, selected: false };
    if (connectionProblem(pipe, nodes, edges) === null) edges.push(pipe); // a pipe across a group's edge cannot be drawn
  }
  const notes = Array.isArray(c.notes) ? c.notes.filter((x): x is ClipNote => !!x && typeof x.id === "string"
    && typeof x.name === "string" && typeof x.text === "string") : [];
  return { nodes: applyVisibility(sortByDepth(nodes)), edges, factory: c.factory, notes, count: countOf(nodes, edges.length) };
}

// ---------- factories ----------
export function newBox(position: { x: number; y: number }, parentId?: string): BoxNode {
  return {
    id: uid("b"), type: "box", position, ...(parentId ? { parentId, extent: "parent" as const } : {}),
    data: {
      label: "กล่องใหม่",
      inputs: [{ id: uid("p"), name: "รับ", required: true }],
      outputs: [{ id: uid("p"), name: "ส่ง" }],
      executor: { type: "none" }, trigger: "each", concurrency: null, requires: [],
    },
  };
}

export function newGroup(position: { x: number; y: number }, parentId?: string, size = { w: 420, h: 260 }): GroupNode {
  return {
    id: uid("g"), type: "group", position, width: size.w, height: size.h,
    ...(parentId ? { parentId, extent: "parent" as const } : {}),
    data: { label: "กรุ๊ปใหม่", inputs: [{ id: uid("p"), name: "เข้า" }], outputs: [{ id: uid("p"), name: "ออก" }], collapsed: false },
  };
}

// ---------- where boxes stand in an open group (phase 7 item 141) ----------
// Owner 18 Nov 2026: "พอกล่องมันอยู่ใกล้ input output หรือชื่อใน input output มันยาวเกินไป มันก็เริ่มจัดเส้นมั่วๆ".
// A box on a group's column of port names covers the inner ends of those ports: the pipes find no way in
// (route.ts never runs through a box or over a name) and are drawn as curves across everything. So nothing stands
// on the columns, nor on the lane beside them where their pipes run: above the bottom of the columns (`band`) a
// piece stands only between the two lanes, below it anywhere. One rule, used by จับกรุ๊ป, putting into a group,
// adding or dropping into a group, ▦ จัดเรียง, dragging by hand (snap.ts), and a group whose ports grew.

/** a column of a group's port names is at most this wide (text and file-type chip): a longer name ends in "…",
 *  the whole name shows on the mouse */
export const GPORT_MAX = 180;
const GPORT_EDGE = 22;  // the columns stand this far in from the frame (styles.css .gport-col.in / .out)
const GPORT_GAP = 14;   // between a name and its inner port (styles.css .gport-row padding)
const ZONE_EDGE = 20;   // pieces keep this far from the sides of the frame
/** the highest a piece stands in a group: under the head */
export const ZONE_TOP = GROUP_HEAD + 12;
/** the lane beside a column, for its pipes: room for each to turn on its own line (route.ts STEP 10), plus the
 *  straight bits out of the port and into the box (route.ts STUB 14) */
const lane = (ports: number) => (ports ? Math.min(110, 30 + 10 * ports) : 0);

/** how wide GroupNode draws an open group's column of port names, its gap to the inner ports included (0: no ports) */
export function gportColWidth(list: { name: string; format?: string }[], head: string): number {
  if (!list.length) return 0;
  const arrow = textWidth("▸") + 4;
  const text = Math.max(...list.map((p) => textWidth(p.name) + (p.format ? textWidth(`.${p.format}`, 10) + 12 : 0)));
  // the bold heading "ขาเข้า (input)" stands in the column too
  return Math.ceil(Math.max(arrow + Math.min(GPORT_MAX, text + 2), textWidth(head, 11) * 1.1)) + GPORT_GAP;
}

/** the room an open group keeps beside what stands in it, above `band`: from the frame's left to the first place
 *  a piece may start, and from the last place a piece may end to the frame's right */
export function groupSides(d: GroupData): { left: number; right: number; band: number } {
  const inW = gportColWidth(d.inputs, IN_HEAD), outW = gportColWidth(d.outputs, OUT_HEAD);
  return {
    left: inW ? GPORT_EDGE + inW + lane(d.inputs.length) : ZONE_EDGE,
    right: outW ? GPORT_EDGE + outW + lane(d.outputs.length) : ZONE_EDGE,
    band: groupPortsHeight(d) + 10,
  };
}

/** Where a piece `s` big, put at `p` (in the group's own coordinates) in an open group `w` wide, stands: moved the
 *  shortest way off the port columns and their lanes (right of the inputs', left of the outputs', or under both),
 *  never onto the head or the frame's sides. */
export function placeInGroup(d: GroupData, w: number, p: { x: number; y: number }, s: { w: number; h: number }): { x: number; y: number } {
  const z = groupSides(d);
  const x = Math.max(ZONE_EDGE, p.x), y = Math.max(ZONE_TOP, p.y);
  if (y >= z.band) return { x, y };
  const from = z.left, to = w - z.right;
  if (x >= from && x + s.w <= to) return { x, y };
  const under = { x, y: z.band };
  if (s.w > to - from) return under;
  const mx = Math.min(Math.max(x, from), to - s.w);
  return Math.abs(mx - x) <= z.band - y ? { x: mx, y } : under;
}

/** A group set to a new size; when it got wider, what stands to its right at its level moves along by as much,
 *  so the group does not land on the next one. */
function resizeGroup(nodes: AnvilNode[], gid: string, size: { w: number; h: number }): AnvilNode[] {
  const g = nodes.find((n) => n.id === gid);
  if (!g) return nodes;
  const old = nodeSize(g);
  // whole pixels: a fraction would come back measured and count as a second step for Ctrl+Z
  const w = Math.ceil(size.w), h = Math.ceil(size.h);
  const dw = w - old.w, edgeX = g.position.x + old.w - 1, level = g.parentId ?? null;
  return nodes.map((n) => {
    if (n.id === gid) return { ...n, width: w, height: h } as AnvilNode;
    if (dw > 0 && (n.parentId ?? null) === level && n.position.x >= edgeX)
      return { ...n, position: { x: n.position.x + dw, y: n.position.y } } as AnvilNode;
    return n;
  });
}

/** An open group whose inside stands on its port columns (a port was added or renamed, or an old flow): the whole
 *  inside moves right (and down, off the head) as one, as it was laid out only clear of the names, and the frame
 *  grows to fit. Never smaller. The same array back when nothing had to move. */
export function fitGroupInside(nodes: AnvilNode[], gid: string): AnvilNode[] {
  const g = nodes.find((n) => n.id === gid);
  if (!g || g.type !== "group" || g.data.collapsed) return nodes;
  const kids = nodes.filter((n) => n.parentId === gid);
  const z = groupSides(g.data);
  const size = nodeSize(g);
  let dx = 0, dy = 0;
  for (const n of kids) {
    dy = Math.max(dy, ZONE_TOP - n.position.y);
    if (n.position.y < z.band) dx = Math.max(dx, z.left - n.position.x);
  }
  dx = Math.ceil(dx); dy = Math.ceil(dy);
  let w = size.w, h = Math.max(size.h, groupPortsHeight(g.data) + 40);
  for (const n of kids) {
    const s = nodeSize(n), x = n.position.x + dx, y = n.position.y + dy;
    w = Math.max(w, x + s.w + (y < z.band ? z.right : ZONE_EDGE));
    h = Math.max(h, y + s.h + GROUP_PAD);
  }
  if (!dx && !dy && w <= size.w && h <= size.h) return nodes;
  const moved = dx || dy ? nodes.map((n) => (n.parentId === gid
    ? { ...n, position: { x: n.position.x + dx, y: n.position.y + dy } } as AnvilNode : n)) : nodes;
  return resizeGroup(moved, gid, { w, h });
}

// ---------- group / ungroup ----------
function portName(n: AnvilNode | undefined, port: string) {
  if (!n) return port;
  const p = [...n.data.inputs, ...n.data.outputs].find((q) => q.id === port);
  return p?.name ?? port;
}

export function groupSelection(nodes: AnvilNode[], edges: AnvilEdge[], ids: string[]):
  { nodes: AnvilNode[]; edges: AnvilEdge[]; groupId: string } | { error: string } {
  // a picked sticker stays where it is, out of the group (stickers are never in one, newSticker)
  const sel = nodes.filter((n) => ids.includes(n.id) && n.type !== "sticker");
  if (sel.length === 0) return { error: "เลือกกล่องอย่างน้อยหนึ่งกล่องก่อน" };
  const parent = sel[0].parentId ?? null;
  if (sel.some((n) => (n.parentId ?? null) !== parent)) return { error: "กล่องที่เลือกต้องอยู่ชั้นเดียวกัน" };
  const selSet = new Set(sel.map((n) => n.id));
  const byId = new Map(nodes.map((n) => [n.id, n]));

  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const n of sel) {
    const { w, h } = nodeSize(n);
    minX = Math.min(minX, n.position.x); minY = Math.min(minY, n.position.y);
    maxX = Math.max(maxX, n.position.x + w); maxY = Math.max(maxY, n.position.y + h);
  }
  const group = newGroup({ x: 0, y: 0 }, parent ?? undefined);
  group.data = { ...group.data, label: "กรุ๊ปใหม่", inputs: [], outputs: [] };

  // edges that cross the new border get routed through new boundary ports
  const inMap = new Map<string, string>();   // outside source endpoint -> group input port
  const outMap = new Map<string, string>();  // inside source endpoint -> group output port
  const nextEdges: AnvilEdge[] = [];
  for (const e of edges) {
    const sIn = selSet.has(e.source), tIn = selSet.has(e.target);
    if (sIn === tIn) { nextEdges.push(e); continue; }
    const srcKey = `${e.source}|${e.sourceHandle}`;
    if (!sIn && tIn) {
      let pid = inMap.get(srcKey);
      if (!pid) {
        pid = uid("p");
        inMap.set(srcKey, pid);
        group.data.inputs.push({ id: pid, name: portName(byId.get(e.source), parseHandle(e.sourceHandle)?.port ?? "") });
        nextEdges.push({ id: uid("e"), source: e.source, sourceHandle: e.sourceHandle, target: group.id, targetHandle: `gin:${pid}`, data: e.data });
      }
      nextEdges.push({ id: uid("e"), source: group.id, sourceHandle: `gin:${pid}:inner`, target: e.target, targetHandle: e.targetHandle });
    } else {
      let pid = outMap.get(srcKey);
      if (!pid) {
        pid = uid("p");
        outMap.set(srcKey, pid);
        group.data.outputs.push({ id: pid, name: portName(byId.get(e.source), parseHandle(e.sourceHandle)?.port ?? "") });
        nextEdges.push({ id: uid("e"), source: e.source, sourceHandle: e.sourceHandle, target: group.id, targetHandle: `gout:${pid}:inner` });
      }
      nextEdges.push({ id: uid("e"), source: group.id, sourceHandle: `gout:${pid}`, target: e.target, targetHandle: e.targetHandle, data: e.data });
    }
  }
  if (group.data.inputs.length === 0) group.data.inputs.push({ id: uid("p"), name: "เข้า" });
  if (group.data.outputs.length === 0) group.data.outputs.push({ id: uid("p"), name: "ออก" });
  // the boxes keep their places among themselves, between the columns of port names and their lanes (item 141).
  // The frame starts where the picked boxes started, less a little, so it does not cover what feeds them from the
  // left; it grows to the right, and what stood to the right of the boxes moves along (all by the same step, so
  // they keep their places among themselves), just far enough to stand clear of the frame
  const z = groupSides(group.data);
  const LEFT = GROUP_PAD + 40, CLEAR = 40;
  const gx = minX - LEFT, gy = minY - ZONE_TOP;
  const w = z.left + (maxX - minX) + z.right, h = Math.max(ZONE_TOP + (maxY - minY) + GROUP_PAD, groupPortsHeight(group.data) + 40);
  group.position = { x: gx, y: gy };
  group.width = Math.ceil(w);
  group.height = Math.ceil(h);
  const after = (n: AnvilNode) => !selSet.has(n.id) && (n.parentId ?? null) === parent && n.position.x >= maxX;
  const nearest = Math.min(Infinity, ...nodes.filter(after).map((n) => n.position.x));
  const dw = Math.max(0, Math.ceil(gx + group.width + CLEAR - nearest));

  const shift = z.left - LEFT;
  const nextNodes = nodes.map((n) => {
    if (selSet.has(n.id)) return { ...n, parentId: group.id, extent: "parent" as const, selected: false,
      position: { x: n.position.x - gx + shift, y: n.position.y - gy } };
    if (dw > 0 && after(n)) return { ...n, position: { x: n.position.x + dw, y: n.position.y } };
    return n;
  });
  return { nodes: sortByDepth([...nextNodes, { ...group, selected: true }]), edges: nextEdges, groupId: group.id };
}

/** "▦ จัดเรียง" (owner 10 Nov 2026: "ตอนที่กด ctrl+คลิก เลือกกล่อง มันน่าจะมีปุ่มจัดระเบียบอัตโนมัตินะ แทนที่ฉันจะต้อง
 *  จัดด้วยมือ"): the picked boxes / gates / groups (one level), or everything inside the one picked group, laid out
 *  left to right in the order the work flows: a column per step, a box beside the one it takes from (so the pipe
 *  runs straight), the rest stacked under it. The group that holds them grows to fit (an arranged group fits its
 *  inside exactly, room left for the names of its ports). */
export function arrangeNodes(nodes: AnvilNode[], edges: AnvilEdge[], ids: string[]):
  { nodes: AnvilNode[]; moved: number } | { error: string } {
  const GAP_X = 90, GAP_Y = 50;
  const picked = nodes.filter((n) => ids.includes(n.id) && !n.hidden && n.type !== "sticker"); // a sticker stays put
  let inside: AnvilNode | null = null; // the group whose inside is arranged
  let set = picked;
  if (picked.length === 1 && picked[0].type === "group") {
    inside = picked[0];
    if (inside.data.collapsed) return { error: "ขยายกรุ๊ปก่อนจัดเรียง" };
    set = nodes.filter((n) => n.parentId === inside!.id);
    if (set.length < 2) return { error: "ในกรุ๊ปนี้มีไม่ถึง 2 ชิ้น ไม่มีอะไรให้จัด" };
  } else {
    if (picked.length < 2) return { error: "เลือกอย่างน้อย 2 ชิ้น (Ctrl + คลิก) หรือเลือกกรุ๊ปเดียวเพื่อจัดข้างใน" };
    const parent = picked[0].parentId ?? null;
    if (picked.some((n) => (n.parentId ?? null) !== parent)) return { error: "ชิ้นที่เลือกต้องอยู่ชั้นเดียวกัน (ในกรุ๊ปเดียวกัน)" };
  }
  const ids2 = new Set(set.map((n) => n.id));
  const pos = new Map(set.map((n) => [n.id, n.position]));
  // pipes between them (not the inner ends of a group's own ports)
  const links = edges.filter((e) => ids2.has(e.source) && ids2.has(e.target) && e.source !== e.target);
  const outs = new Map<string, string[]>(), ins = new Map<string, string[]>();
  for (const e of links) {
    outs.set(e.source, [...(outs.get(e.source) ?? []), e.target]);
    ins.set(e.target, [...(ins.get(e.target) ?? []), e.source]);
  }
  // the order the work flows: depth-first from the leftmost, a pipe back to one still open is a loop and not followed
  const byPlace = [...set].sort((a, b) => a.position.x - b.position.x || a.position.y - b.position.y);
  const state = new Map<string, 1 | 2>(), order: string[] = [], back = new Set<string>();
  const visit = (id: string) => {
    state.set(id, 1);
    for (const t of outs.get(id) ?? []) {
      if (state.get(t) === 1) back.add(`${id}>${t}`);
      else if (!state.has(t)) visit(t);
    }
    state.set(id, 2); order.push(id);
  };
  for (const n of byPlace) if (!(ins.get(n.id) ?? []).length && !state.has(n.id)) visit(n.id);
  for (const n of byPlace) if (!state.has(n.id)) visit(n.id);
  order.reverse();
  // a column per step: one after the furthest box it takes from
  const col = new Map<string, number>();
  for (const id of order) {
    const from = (ins.get(id) ?? []).filter((s) => !back.has(`${s}>${id}`));
    col.set(id, from.length ? Math.max(...from.map((s) => (col.get(s) ?? 0) + 1)) : 0);
  }
  const cols: string[][] = [];
  for (const id of order) (cols[col.get(id)!] ??= []).push(id);
  // where it starts: the top left of what was picked, or inside the group under its port names
  const size = new Map(set.map((n) => [n.id, nodeSize(n)]));
  // inside a group: from the first place a piece may stand beside the port columns (item 141)
  const x0 = inside ? groupSides(inside.data).left : Math.min(...set.map((n) => n.position.x));
  const y0 = inside ? ZONE_TOP : Math.min(...set.map((n) => n.position.y));
  const place = new Map<string, { x: number; y: number }>();
  let x = x0;
  cols.forEach((list, c) => {
    // beside the box it takes from (the highest one), in the order of those boxes
    const want = (id: string) => {
      const from = (ins.get(id) ?? []).map((s) => place.get(s)).filter(Boolean) as { y: number }[];
      return from.length ? Math.min(...from.map((p) => p.y)) : c === 0 ? (pos.get(id)?.y ?? 0) : y0;
    };
    const sorted = [...list].sort((a, b) => want(a) - want(b) || (pos.get(a)?.y ?? 0) - (pos.get(b)?.y ?? 0));
    let bottom = -Infinity;
    for (const id of sorted) {
      const y = Math.max(c === 0 ? -Infinity : want(id), bottom === -Infinity ? y0 : bottom + GAP_Y);
      place.set(id, { x: Math.round(x), y: Math.round(y) });
      bottom = y + size.get(id)!.h;
    }
    x += Math.max(...list.map((id) => size.get(id)!.w)) + GAP_X;
  });
  const right = Math.max(...set.map((n) => place.get(n.id)!.x + size.get(n.id)!.w));
  const lowest = Math.max(...set.map((n) => place.get(n.id)!.y + size.get(n.id)!.h));
  // the group that holds them: fits an arranged inside exactly, grows for picked ones
  const holder = inside ?? (set[0].parentId ? nodes.find((n) => n.id === set[0].parentId) ?? null : null);
  const fit = holder?.type === "group" ? {
    w: right + groupSides(holder.data).right, h: lowest + GROUP_PAD,
  } : null;
  const out = nodes.map((n) => {
    const p = place.get(n.id);
    return p ? { ...n, position: p } as AnvilNode : n;
  });
  if (!fit || holder?.type !== "group") return { nodes: out, moved: set.length };
  const s = nodeSize(holder);
  const grow = { w: Math.max(240, inside ? fit.w : Math.max(s.w, fit.w)),
    h: Math.max(groupPortsHeight(holder.data) + 40, inside ? fit.h : Math.max(s.h, fit.h)) };
  // picked pieces put where they were picked may stand on the port columns: then the whole inside moves off them
  const sized = resizeGroup(out, holder.id, grow);
  return { nodes: inside ? sized : fitGroupInside(sized, holder.id), moved: set.length };
}

/** The group (open, at the same level) a node dropped here lands in: its middle is inside the group's frame.
 *  The smallest one wins (a group inside another group). */
export function groupUnder(nodes: AnvilNode[], node: AnvilNode): string | null {
  if (node.type === "sticker") return null; // never in a group (newSticker)
  const { w, h } = nodeSize(node);
  const cx = node.position.x + w / 2, cy = node.position.y + h / 2;
  const mine = node.type === "group" ? descendants(node.id, nodes) : new Set<string>();
  let best: { id: string; area: number } | null = null;
  for (const g of nodes) {
    if (g.type !== "group" || g.id === node.id || mine.has(g.id) || g.data.collapsed || g.hidden) continue;
    if ((g.parentId ?? null) !== (node.parentId ?? null)) continue;
    const s = nodeSize(g);
    if (cx < g.position.x || cy < g.position.y + GROUP_HEAD || cx > g.position.x + s.w || cy > g.position.y + s.h) continue;
    if (!best || s.w * s.h < best.area) best = { id: g.id, area: s.w * s.h };
  }
  return best?.id ?? null;
}

/** What sits on an open group's frame without being in it (same level, middle inside the frame). */
export function lyingOn(nodes: AnvilNode[], gid: string): string[] {
  return nodes.filter((n) => n.id !== gid && !n.hidden && (n.parentId ?? null) === (nodes.find((g) => g.id === gid)?.parentId ?? null)
    && groupUnder(nodes, n) === gid).map((n) => n.id);
}

/** Put boxes, gates or groups (at the group's own level) into an existing group (owner 10 Nov 2026: "ลากเอากล่องไปใส่
 *  แต่พอลากกรุ๊ปออก กล่องไม่ตามด้วย … ถ้ากดหุบกรุ๊ป กล่องไม่หุบตาม"): they become its children, so they move and
 *  collapse with it. Pipes that now cross the frame go through new ports of the group (like จับกรุ๊ป); a pipe
 *  between such a node and the group's own port is joined straight through. The frame grows to fit. */
export function moveIntoGroup(nodes: AnvilNode[], edges: AnvilEdge[], ids: string[], gid: string):
  { nodes: AnvilNode[]; edges: AnvilEdge[]; moved: number } | { error: string } {
  const g = nodes.find((n) => n.id === gid);
  if (!g || g.type !== "group") return { error: "ไม่พบกรุ๊ป" };
  if (g.data.collapsed) return { error: "ขยายกรุ๊ปก่อน" };
  const level = g.parentId ?? null;
  const ancestors = new Set<string>();
  for (let p = g.parentId; p; p = nodes.find((n) => n.id === p)?.parentId) ancestors.add(p);
  const movers = nodes.filter((n) => ids.includes(n.id) && n.id !== gid && !ancestors.has(n.id) && (n.parentId ?? null) === level
    && n.type !== "sticker"); // never in a group (newSticker)
  if (!movers.length) return { error: "ไม่มีอะไรจะย้ายเข้ากรุ๊ปนี้" };
  const M = new Set(movers.map((n) => n.id));
  const inside = descendants(gid, nodes);
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const data = { ...g.data, inputs: [...g.data.inputs], outputs: [...g.data.outputs] };
  const inMap = new Map<string, string>(), outMap = new Map<string, string>();
  const next: AnvilEdge[] = [];
  const innerFrom = (port: string) => edges.filter((x) => x.source === gid && x.sourceHandle === `gin:${port}:inner`);
  const innerTo = (port: string) => edges.filter((x) => x.target === gid && x.targetHandle === `gout:${port}:inner`);
  const lostIn = new Set<string>(), lostOut = new Set<string>(); // ports whose outside end went inside
  for (const e of edges) {
    const sM = M.has(e.source), tM = M.has(e.target);
    if (sM === tM) { next.push(e); continue; }
    const other = sM ? e.target : e.source;
    if (inside.has(other)) { next.push(e); continue; }
    if (other === gid) {
      // it used the group's own outer port: now inside, it goes straight to where that port led
      if (sM) {
        const h = parseHandle(e.targetHandle);
        if (h) lostIn.add(h.port);
        for (const x of h ? innerFrom(h.port) : []) next.push({ id: uid("e"), source: e.source, sourceHandle: e.sourceHandle, target: x.target, targetHandle: x.targetHandle, data: e.data });
      } else {
        const h = parseHandle(e.sourceHandle);
        if (h) lostOut.add(h.port);
        for (const x of h ? innerTo(h.port) : []) next.push({ id: uid("e"), source: x.source, sourceHandle: x.sourceHandle, target: e.target, targetHandle: e.targetHandle, data: e.data });
      }
      continue;
    }
    const key = `${e.source}|${e.sourceHandle}`;
    if (tM) { // from outside in
      let pid = inMap.get(key);
      if (!pid) {
        pid = uid("p"); inMap.set(key, pid);
        data.inputs.push({ id: pid, name: portName(byId.get(e.source), parseHandle(e.sourceHandle)?.port ?? "") });
        next.push({ id: uid("e"), source: e.source, sourceHandle: e.sourceHandle, target: gid, targetHandle: `gin:${pid}`, data: e.data });
      }
      next.push({ id: uid("e"), source: gid, sourceHandle: `gin:${pid}:inner`, target: e.target, targetHandle: e.targetHandle });
    } else { // from inside out
      let pid = outMap.get(key);
      if (!pid) {
        pid = uid("p"); outMap.set(key, pid);
        data.outputs.push({ id: pid, name: portName(byId.get(e.source), parseHandle(e.sourceHandle)?.port ?? "") });
        next.push({ id: uid("e"), source: e.source, sourceHandle: e.sourceHandle, target: gid, targetHandle: `gout:${pid}:inner` });
      }
      next.push({ id: uid("e"), source: gid, sourceHandle: `gout:${pid}`, target: e.target, targetHandle: e.targetHandle, data: e.data });
    }
  }
  // a port with nothing outside any more (what used it came inside) goes, with its inner pipes
  let kept = next;
  for (const p of lostIn) if (!kept.some((x) => x.target === gid && x.targetHandle === `gin:${p}`)) {
    data.inputs = data.inputs.filter((q) => q.id !== p);
    kept = kept.filter((x) => !(x.source === gid && x.sourceHandle === `gin:${p}:inner`));
  }
  for (const p of lostOut) if (!kept.some((x) => x.source === gid && x.sourceHandle === `gout:${p}`)) {
    data.outputs = data.outputs.filter((q) => q.id !== p);
    kept = kept.filter((x) => !(x.target === gid && x.targetHandle === `gout:${p}:inner`));
  }
  if (data.inputs.length === 0) data.inputs.push({ id: uid("p"), name: "เข้า" });
  if (data.outputs.length === 0) data.outputs.push({ id: uid("p"), name: "ออก" });
  // places inside the frame: where they were dropped, moved off the port columns (item 141); the ports just added
  // may have made the columns wider, so the whole inside then moves off them too, and the frame grows to fit
  const size = nodeSize(g);
  const placed = new Map<string, { x: number; y: number }>();
  for (const n of movers)
    placed.set(n.id, placeInGroup(data, size.w, { x: n.position.x - g.position.x, y: n.position.y - g.position.y }, nodeSize(n)));
  const out = nodes.map((n) => {
    if (n.id === gid) return { ...n, data } as AnvilNode;
    const p = placed.get(n.id);
    return p ? { ...n, parentId: gid, extent: "parent" as const, position: p, selected: false } as AnvilNode : n;
  });
  return { nodes: sortByDepth(fitGroupInside(out, gid)), edges: kept, moved: movers.length };
}

export function ungroup(nodes: AnvilNode[], edges: AnvilEdge[], gid: string): { nodes: AnvilNode[]; edges: AnvilEdge[] } {
  const g = nodes.find((n) => n.id === gid);
  if (!g || g.type !== "group") return { nodes, edges };
  const parent = g.parentId;
  const keep: AnvilEdge[] = [];
  const intoPort = new Map<string, AnvilEdge[]>();   // port -> pipes arriving at the port
  const outOfPort = new Map<string, AnvilEdge[]>();  // port -> pipes leaving the port
  for (const e of edges) {
    if (e.target === gid) {
      const h = parseHandle(e.targetHandle)!;
      intoPort.set(h.port, [...(intoPort.get(h.port) ?? []), e]);
    } else if (e.source === gid) {
      const h = parseHandle(e.sourceHandle)!;
      outOfPort.set(h.port, [...(outOfPort.get(h.port) ?? []), e]);
    } else keep.push(e);
  }
  // reconnect: everything that arrived at a port now goes straight to where the port led
  // (a pass-through inside the group may chain several ports, so repeat until stable)
  const pending = [...keep];
  const queue: AnvilEdge[] = [];
  for (const [port, ins] of intoPort) for (const a of ins) for (const b of outOfPort.get(port) ?? []) {
    queue.push({ id: uid("e"), source: a.source, sourceHandle: a.sourceHandle, target: b.target, targetHandle: b.targetHandle,
      data: a.data?.maxHops != null ? a.data : b.data });
  }
  let guard = 0;
  while (queue.length && guard++ < 10000) {
    const e = queue.shift()!;
    if (e.target === gid) {
      const h = parseHandle(e.targetHandle)!;
      for (const b of outOfPort.get(h.port) ?? []) queue.push({ ...e, id: uid("e"), target: b.target, targetHandle: b.targetHandle });
      continue;
    }
    if (e.source === gid) continue;
    if (!pending.some((p) => p.source === e.source && p.target === e.target && p.sourceHandle === e.sourceHandle && p.targetHandle === e.targetHandle)) pending.push(e);
  }
  const nextNodes = nodes.filter((n) => n.id !== gid).map((n) => n.parentId === gid
    ? { ...n, parentId: parent, extent: parent ? ("parent" as const) : undefined,
        position: { x: n.position.x + g.position.x, y: n.position.y + g.position.y } }
    : n);
  return { nodes: sortByDepth(nextNodes as AnvilNode[]), edges: pending };
}

// ---------- file format ----------
export function toFlow(name: string, nodes: AnvilNode[], edges: AnvilEdge[]): Flow {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const out: FlowNode[] = nodes.map((n) => {
    const base = { id: n.id, parent: n.parentId ?? null, label: n.data.label, ...(n.data.detail?.trim() ? { detail: n.data.detail } : {}),
      x: Math.round(n.position.x), y: Math.round(n.position.y), inputs: n.data.inputs, outputs: n.data.outputs };
    if (n.type === "box") {
      const d = n.data;
      return { ...base, kind: "box", executor: d.executor, trigger: d.trigger, concurrency: d.concurrency, requires: d.requires,
        ...(d.ai_lock ? { ai_lock: d.ai_lock } : {}),
        ...(d.notes?.length ? { notes: d.notes } : {}),
        ...(d.on_fail && d.outputs.some((p) => p.id === d.on_fail) ? { on_fail: d.on_fail } : {}),
        ...(d.picture_hours ? { picture_hours: d.picture_hours } : {}) };
    }
    if (n.type === "gate") {
      return { ...base, kind: "gate", gate: { type: n.data.gtype, ...n.data.config } };
    }
    if (n.type === "sticker") {
      const d = n.data, size = stickerHeight(n), usual = stickerSize(d.mark);
      // a post-it's width is its own; a badge's follows from its height
      const width = isNote(d.mark) && size !== undefined ? stickerWidth(n) : undefined;
      const resized = size !== undefined && (size !== usual.h || (width !== undefined && width !== usual.w));
      return { ...base, kind: "sticker", sticker: { mark: d.mark, ...(d.color ? { color: d.color } : {}),
        ...(resized ? { size, ...(width !== undefined ? { width } : {}) } : {}),
        ...(isNote(d.mark) && d.text ? { text: d.text } : {}) } };
    }
    const size = n.data.collapsed && n.data.expanded ? n.data.expanded : nodeSize(n);
    return { ...base, kind: "group", w: Math.round(size.w), h: Math.round(size.h), collapsed: n.data.collapsed };
  });
  const fe: FlowEdge[] = [];
  for (const e of edges) {
    const sh = parseHandle(e.sourceHandle), th = parseHandle(e.targetHandle);
    if (!sh || !th || !byId.has(e.source) || !byId.has(e.target)) continue;
    fe.push({ id: e.id, from: { node: e.source, port: sh.port }, to: { node: e.target, port: th.port },
      ...(e.data?.maxHops ? { maxHops: e.data.maxHops } : {}),
      ...(e.data?.color ? { color: e.data.color } : {}), ...(e.data?.lane ? { lane: e.data.lane.map(Math.round) } : {}) });
  }
  return { schema: "anvil-flow/1", name, nodes: out, edges: fe };
}

/** What opening an older file changed, for a message to the user (empty = nothing changed). */
export function migrationNote(r: { migrated: number; agents: number }) {
  const parts = [];
  if (r.migrated) parts.push(`แปลงกล่องที่เคยตั้ง "รอให้ครบ" ${r.migrated} กล่องเป็นเกต AND`);
  if (r.agents) parts.push(`ย้ายคำสั่งงานของกล่อง AI ${r.agents} กล่องไปเป็น AGENTS.md`);
  return parts.length ? `${parts.join(" และ")} แล้ว กดบันทึกเพื่อเก็บ` : "";
}

/** 💬 a box's / gate's / group's รายละเอียด from the file: only text, and only when there is some */
const detailOf = (f: FlowNode) => (typeof f.detail === "string" && f.detail.trim() ? { detail: f.detail } : {});

export function fromFlow(flow: Flow): { nodes: AnvilNode[]; edges: AnvilEdge[]; migrated: number; agents: number } {
  const agents = flow.nodes.filter((f) => f.kind === "box" && f.executor?.type === "llm-cli").length;
  const nodes: AnvilNode[] = flow.nodes.map((f) => {
    const common = { id: f.id, position: { x: f.x, y: f.y }, ...(f.parent ? { parentId: f.parent, extent: "parent" as const } : {}) };
    if (f.kind === "box") {
      const n: BoxNode = { ...common, type: "box", data: {
        label: f.label, ...detailOf(f), inputs: f.inputs ?? [], outputs: f.outputs ?? [],
        executor: migrateExecutor(f.executor ?? { type: "passthrough" }), trigger: f.trigger ?? "each",
        concurrency: f.concurrency ?? null, requires: f.requires ?? [], ...(f.notes?.length ? { notes: f.notes } : {}),
        ...(f.ai_lock ? { ai_lock: f.ai_lock } : {}),
        ...(f.on_fail ? { on_fail: f.on_fail } : {}),
        ...(f.picture_hours ? { picture_hours: f.picture_hours } : {}) } };
      return n;
    }
    if (f.kind === "gate") {
      const { type, ...config } = f.gate ?? { type: "or" as const };
      const g: GateNode = { ...common, type: "gate", data: {
        label: f.label, ...detailOf(f), gtype: type, config, inputs: f.inputs ?? [], outputs: f.outputs ?? [] } };
      return g;
    }
    if (f.kind === "sticker") {
      // a mark this screen does not know shows as ✓ (the server's check says it is wrong)
      const mark = isStickerMark(f.sticker?.mark) ? f.sticker.mark : "check";
      const lim = stickerLimits(mark), fits = (v: unknown): v is number => typeof v === "number" && Number.isInteger(v) && v >= lim.min && v <= lim.max;
      const size = f.sticker?.size, width = f.sticker?.width;
      const sized = fits(size) ? stickerSize(mark, size, isNote(mark) && fits(width) ? width : undefined) : null;
      const text = isNote(mark) && typeof f.sticker?.text === "string" ? f.sticker.text.slice(0, NOTE_TEXT_MAX) : "";
      // never in a group (a file from 27 Nov may have one there): parent dropped, place made absolute below
      const st: StickerNode = { id: f.id, position: { x: f.x, y: f.y }, ...(f.parent ? { parentId: f.parent } : {}),
        ...(sized ? { width: sized.w, height: sized.h } : {}), type: "sticker", data: { label: stickerInfo(mark).name,
          inputs: [], outputs: [], mark, ...(typeof f.sticker?.color === "string" && f.sticker.color ? { color: f.sticker.color } : {}),
          ...(text ? { text } : {}) } };
      return st;
    }
    const data: GroupData = { label: f.label, ...detailOf(f), inputs: f.inputs ?? [], outputs: f.outputs ?? [], collapsed: !!f.collapsed,
      expanded: { w: f.w ?? 420, h: f.h ?? 260 } };
    const g: GroupNode = { ...common, type: "group", data,
      width: data.collapsed ? COLLAPSED_W : f.w ?? 420, height: data.collapsed ? groupPortsHeight(data) : f.h ?? 260 };
    return g;
  });
  const byId = new Map(nodes.map((n) => [n.id, n]));
  // a sticker kept in a group (27 Nov) comes out of it where it was: its place counted from the canvas, not the group
  for (const n of nodes) {
    if (n.type !== "sticker" || !n.parentId) continue;
    const at = { ...n.position };
    for (let p: string | undefined = n.parentId, k = 0; p && k < 50; p = byId.get(p)?.parentId, k++) {
      const g = byId.get(p);
      if (!g) break;
      at.x += g.position.x; at.y += g.position.y;
    }
    n.position = at;
    delete n.parentId;
  }
  const edges: AnvilEdge[] = [];
  for (const e of flow.edges) {
    const s = byId.get(e.from.node), t = byId.get(e.to.node);
    if (!s || !t) continue;
    edges.push({ id: e.id, source: s.id, target: t.id, sourceHandle: sourceHandleFor(s, e.from.port),
      targetHandle: targetHandleFor(t, e.to.port), data: { maxHops: e.maxHops ?? null,
        ...(typeof e.color === "string" && e.color ? { color: e.color } : {}),
        ...(Array.isArray(e.lane) && e.lane.length % 2 === 1 && e.lane.every((v) => typeof v === "number") ? { lane: e.lane } : {}) } });
  }
  const migrated = migrateWaitingBoxes(nodes, edges);
  return { nodes: applyVisibility(sortByDepth(migrated.nodes)), edges: migrated.edges, migrated: migrated.count, agents };
}

/** Older AI boxes had a typed task ("คำสั่งงาน"); it becomes the box's AGENTS.md. */
export function migrateExecutor(ex: Executor): Executor {
  if (ex.type !== "llm-cli") return ex;
  const { prompt, ...rest } = ex;
  return { ...rest, type: "agent", agents_md: prompt ?? "" };
}

// ---------- AGENTS.md / attached files ----------
/** Read check, layer 3: what the editor shows about an AGENTS.md before it is used. */
export const AGENTS_MD_LONG = 60_000; // same limit as the server's warning
export function agentsMdInfo(text: string) {
  const lines = text.replace(/\r\n?/g, "\n").replace(/\n+$/, "").split("\n");
  const headings = lines.filter((l) => /^#{1,6}\s+\S/.test(l)).map((l) => l.replace(/^#+\s+/, ""));
  return { lines: text.trim() ? lines.length : 0, headings, chars: text.length,
    bytes: new TextEncoder().encode(text).length, long: text.length > AGENTS_MD_LONG };
}
/** golden triangle numbers as people read them: 42 วิ / 3.5 นาที / 1.2 ชม. · 27k token */
export function secText(s: number) {
  if (s < 60) return `${s < 10 ? s.toFixed(1) : Math.round(s)} วิ`;
  if (s < 3600) return `${(s / 60).toFixed(1)} นาที`;
  return `${(s / 3600).toFixed(1)} ชม.`;
}
export function tokText(n: number) {
  if (n < 1000) return `${Math.round(n)}`;
  if (n < 1_000_000) return `${(n / 1000).toFixed(n < 10_000 ? 1 : 0)}k`;
  return `${(n / 1_000_000).toFixed(1)}M`;
}
/** QC scores are out of 100: shown as whole numbers (an average of 71.67 reads 72) */
export function scoreText(n: number) {
  return `${Math.round(n)}`;
}

export function sizeText(bytes: number) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
export const ATTACH_LABEL: Record<string, string> = {
  none: "ยังไม่แปะ", agent: "Agent", python: "Python", "agent-python": "Agent + Python",
  passthrough: "ส่งผ่าน", script: "คำสั่ง", "llm-cli": "AI", docs: "📄 คลังเอกสาร",
  api: "🔌 ส่ง API", combine: "📋 รวมโจทย์",
};

/** Boxes no longer wait by themselves: a box set to "wait for all ports" (old files) becomes an
 * AND gate in front of the box, one gate leg per old port, each leg out to the box's own port again. */
export function migrateWaitingBoxes(nodes: AnvilNode[], edges: AnvilEdge[]) {
  let count = 0;
  const outNodes: AnvilNode[] = [];
  let outEdges = edges;
  for (const n of nodes) {
    if (n.type !== "box" || n.data.trigger !== "join") { outNodes.push(n); continue; }
    count++;
    const ports = n.data.inputs;
    if (ports.length < 2) { outNodes.push({ ...n, data: { ...n.data, trigger: "each" } }); continue; }
    const gate = newGate("and", { x: n.position.x - GATE_W - 60, y: n.position.y }, n.parentId);
    const legs = ports.map((p) => ({ id: `l_${p.id}`, name: p.name }));
    gate.data = { ...gate.data, label: `รอครบ · ${n.data.label}`, inputs: legs, outputs: andOutputs(legs) };
    outEdges = outEdges.map((e) => {
      const h = parseHandle(e.targetHandle);
      return e.target === n.id && h ? { ...e, target: gate.id, targetHandle: `in:l_${h.port}` } : e;
    });
    for (const p of ports) {
      outEdges.push({ id: uid("e"), source: gate.id, sourceHandle: `out:o_l_${p.id}`, target: n.id, targetHandle: `in:${p.id}`,
        data: { maxHops: null } });
    }
    outNodes.push(gate, { ...n, data: { ...n.data, trigger: "each" } });
  }
  return { nodes: outNodes, edges: outEdges, count };
}

export function removePortEdges(edges: AnvilEdge[], nodeId: string, portId: string) {
  return edges.filter((e) => !((e.source === nodeId && parseHandle(e.sourceHandle)?.port === portId) ||
    (e.target === nodeId && parseHandle(e.targetHandle)?.port === portId)));
}

/** "เปลี่ยนเป็นกล่องเก็บของ" (phase 7 item 49): a gate at the end of the flow (a valve, an OR collecting the ends)
 *  becomes a 📥 กล่องเก็บของ with the same id, so what already sits at it stays with it. Every pipe into it goes
 *  into its one way in; pipes out of any way out but "out" are dropped (one pipe per start and end). */
export function asStore(nodes: AnvilNode[], edges: AnvilEdge[], id: string): { nodes: AnvilNode[]; edges: AnvilEdge[] } {
  const seen = new Set<string>();
  const out: AnvilEdge[] = [];
  for (const e of edges) {
    let x = e;
    if (e.target === id) x = { ...e, targetHandle: "in:in" };
    if (e.source === id && parseHandle(e.sourceHandle)?.port !== "out") continue;
    const k = `${x.source}|${x.sourceHandle}|${x.target}|${x.targetHandle}`;
    if (seen.has(k)) continue;
    seen.add(k);
    out.push(x);
  }
  return {
    nodes: nodes.map((n) => n.id !== id || n.type !== "gate" ? n : ({ ...n, data: { ...n.data, gtype: "store", config: {},
      inputs: [{ id: "in", name: "เข้า" }], outputs: [{ id: "out", name: "ปล่อยออก" }] } } as AnvilNode)),
    edges: out,
  };
}

export function describeEnd(nodes: AnvilNode[], nodeId: string, handle: string | null | undefined) {
  const n = nodes.find((m) => m.id === nodeId);
  const h = parseHandle(handle);
  if (!n || !h) return "?";
  const name = portName(n, h.port);
  return `${n.data.label} · ${name}`;
}
