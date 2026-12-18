import type { Edge, Node } from "@xyflow/react";

/** format = the kind of file that goes through the port (an extension: md, pdf, jpg …); none = any */
/** `when` = ➡ ส่งเมื่อ… on a box's output: when work goes out this way (the Agent reads it beside the next stop) */
export type Port = { id: string; name: string; required?: boolean; format?: string; when?: string };

/** What a box has attached: none (not chosen yet, passes pieces through), agent (AGENTS.md),
 * python (uploaded .py), agent-python (both). passthrough / script / llm-cli are the older kinds:
 * hidden from the menu, old flows still run. */
export type ExecutorType = "none" | "agent" | "python" | "agent-python" | "passthrough" | "script" | "llm-cli" | "docs"
  | "docs-watch" | "comments-open" | "comments-collect"
  /** 🔌 ส่ง API · 📋 รวมโจทย์ (phase 7 item 250, server chatbox.py): the 📝 โจทย์ทีม gate's text + what came in, sent to
   *  another company's AI by the Server (api) or joined into one file for a person to copy (combine) */
  | "api" | "combine";
export type FileRef = { name: string; sha256: string; size: number };
/** an example file for an agent; a PDF also carries the text the server read out of it
 *  (words = 0: nothing readable, e.g. a scanned PDF) */
export type ExampleRef = FileRef & { text?: { sha256: string; size: number; pages: number; words: number } };

// ---- control panel (phase 4, docs/archive/DESIGN-phase4.md 3.1) ----
export type BlobRef = { sha256: string; size: number };
export type PanelRef = { controls: BlobRef; values: BlobRef; count: number; preset?: string | null };
export type ControlType = "switch" | "steps" | "number" | "chance" | "weighted" | "select" | "multi" | "text";
/** example = what the work looks like with this value (shown to the owner, and sent to the Agent with the value) */
export type ControlOption = { label: string; text: string; weight?: number; example?: string };
export type ValueText = { text: string; example?: string };
export type ControlPlace = { replace?: string; under?: string };
export type Control = {
  id: string; type: ControlType | string; name: string; group?: string; help?: string; place?: ControlPlace;
  default?: unknown;
  off?: ValueText; on?: ValueText;
  options?: ControlOption[];
  min?: number; max?: number; step?: number; unit?: string; text?: string;
  hit?: ValueText; miss?: ValueText;
  /** number: examples at some values (the Agent gets the nearest) · text: one example */
  examples?: { at: number; text: string }[]; example?: string;
};
/** A clash rule (phase 7 item 204): while control a has one of its values and control b one of its values, the two
 *  give opposite instructions. Only controls with fixed values (switch / steps / select / multi) can be named. */
export type ClashSide = { control: string; values: (string | boolean)[] };
export type ClashRule = { id: string; a: ClashSide; b: ClashSide; why: string };
/** group_order: the box's group names top to bottom = most important first (Main too); others follow as they appear.
 *  A group is what the panel screen calls a skill (สกิล). clashes: the rules above. */
export type PanelDoc = { schema: "anvil-panel/1"; controls: Control[]; group_order?: string[]; clashes?: ClashRule[] };
export type PanelPreset = { name: string; values: Record<string, unknown> };
/** off: controls switched off on their card (value kept, nothing goes into AGENTS.md) ·
 *  paused: skills (groups) paused on the panel, every card of them adds nothing, each keeps its value and its off */
export type ValuesDoc = { schema: "anvil-panel-values/1"; values: Record<string, unknown>; presets: PanelPreset[]; preset: string | null; off?: string[]; paused?: string[] };
export type PanelBuild = {
  /** text and marks are missing when asked without the text (the preview pane is closed) */
  text?: string; marks?: [number, number][]; problems: Record<string, string>;
  unsupported: { id: string; name?: string; type?: string }[]; count: number; usable: number; chars: number;
  random: { control: string; name: string; type: string }[];
  /** item 204: the skills paused, the clash rules that hold now (their ids), rules that cannot be checked {กฎ id: why} */
  paused: string[]; clashes: string[]; clash_problems: Record<string, string>;
};
export type Extra = "image" | "plugins" | "subagents";
export const EXTRAS: Extra[] = ["image", "plugins", "subagents"];
export type Executor = {
  type: ExecutorType;
  /** the library Agent this box holds (phase 3 section 10); the other fields are its settings */
  agent?: { id: string; name: string;
    /** which version of the library's Agent this copy is (the Server gives it; phase 7 item 189 step 2ก): a change of
     *  the copy goes back with it, so one made from an older copy is refused instead of written over a newer one */
    rev?: string };
  /** Work (makes things, the default) or QC (checks what it gets and gives {"score": n}) */
  role?: "work" | "qc";
  /** "อนุญาตให้ออกเน็ต" (off by default): web search for this box's agent; it writes _แหล่งที่มา.md */
  internet?: boolean;
  /** "เครื่องมือเสริมของ AI" (phase 7 item 73): what of the machine's own Codex this box may use besides the plain tools
   *  (commands, look at a picture, web search with the internet switch). Absent = everything (boxes made before);
   *  a new AI box starts with none */
  extras?: Extra[];
  command?: string;
  /** codex / claude: an AI box's tool (older boxes; the run picks it now) · openai: the company a 🔌 ส่ง API box asks */
  provider?: "codex" | "claude" | "openai";
  /** older AI boxes only; new boxes use agents_md */
  prompt?: string;
  agents_md?: string;
  scripts?: FileRef[];
  /** python: the script that is run */
  main?: string;
  /** Python packages the scripts import (found from their import lines when they are uploaded);
   *  only machines that have all of them take the box's jobs */
  packages?: string[];
  /** agent / agent-python: md, txt, pdf, jpg, png files placed read-only in ตัวอย่าง/ on every job */
  examples?: ExampleRef[];
  /** control panel (phase 4): two stored files, the controls and the values + presets */
  panel?: PanelRef;
  model?: string;
  effort?: "low" | "medium" | "high" | "xhigh" | "max" | "ultra";
  timeout?: number;
  /** KB of the input files' text put into the prompt (phase 7 item 80; absent = 200, a form box 600; 0 = none) */
  attach_kb?: number;
  /** 📄 คลังเอกสาร (phase 7 item 81): missing (default) = use the store's copy when there is one · always = fetch again */
  refresh?: "missing" | "always";
  /** "ตอบเป็นแบบฟอร์ม" (phase 7 item 80, round 2): the agent answers one JSON that fits `form.schema`, with no tools;
   *  the box's rules (`form.rules`, before / after) say what to ask and make the files; the worker sends them on */
  answer?: "form";
  form?: { schema?: FileRef; rules?: FileRef };
  /** 🔗 ANVIL ใส่ลิงก์ให้ (phase 7 item 268): the AI never types a link, it cites ids ([L1] · [turn0search3]) and the
   *  worker puts the links back letter for letter · the form mode only (compile refuses it elsewhere) */
  links?: "anvil";
  /** 🔎 ตัวตรวจหลังงาน (phase 7 item 85): an ordinary Agent box's code check, `python <file> after <job folder>` once the
   *  agent is done, before anything goes on; it writes `_check_result.json` = {} (passed) or {error, retry} */
  check?: FileRef;
};

/** 🔒 a box's own AI (phase 7 item 260, owner 4 Dec 2026: "ถ้าติ๊กเลือกไว้กล่องนี้จะใช้โมเดลตามที่ตั้งค่าไว้ในกล่อง จะไม่ใช้
 *  ค่าที่ตั้งไว้ในรัน"): the provider and model always named (server ai_rules.lock_problem), effort empty = the AI's own */
export type AiLock = { provider: "codex" | "claude"; model: string; effort?: string };

export type BoxData = {
  label: string;
  /** 💬 รายละเอียด (phase 7 item 129): what this one is for, in the owner's words · shown when the mouse rests on it
   *  and on every one with "💬 รายละเอียด" at the board's bottom left · read by people only: no run, no AI sees it */
  detail?: string;
  inputs: Port[];
  outputs: Port[];
  executor: Executor;
  trigger: "each" | "join";
  /** "ทำพร้อมกันไม่เกิน n งานเสมอ" (phase 7 item 260): counted over every run and machine, whatever the run dialog says */
  concurrency: number | null;
  /** 🔒 ล็อกโมเดลที่กล่อง (phase 7 item 260): this box's AI jobs use this, never the run dialog's pick */
  ai_lock?: AiLock;
  requires: string[];
  /** 📝 Notes stuck on the box (phase 7 item 17): read by its Agent before every job · rw = it may change them */
  notes?: NoteRef[];
  /** ⚠ ทางของงานพัง (phase 7 item 116): the output a job's files leave by when the box gives up after its last try */
  on_fail?: string;
  /** 🖼 ลบรูปหลัง N ชม. (phase 8 item 283): the pictures this box sends out go once used and this many hours old */
  picture_hours?: number;
};

/** how a box uses a Note (server compile.NOTE_MODES): r = the Agent reads it · rw = and changes it · code / code_rw = only
 *  the box's programs (Python, the form's rules, the check) read / change it, the AI never sees it (phase 7 item 186) */
export type NoteMode = "r" | "rw" | "code" | "code_rw";
export const NOTE_MODES: { mode: NoteMode; label: string; mark: string; tip: (name: string) => string }[] = [
  { mode: "r", label: "Agent อ่าน", mark: "", tip: (n) => `Agent อ่าน Note "${n}" ก่อนทุกงาน` },
  { mode: "rw", label: "Agent อ่าน + แก้ได้", mark: " ✎", tip: (n) => `Agent อ่านและแก้ Note "${n}" ได้` },
  { mode: "code", label: "ให้โปรแกรมอ่าน (AI ไม่เห็น)", mark: " ⚙",
    tip: (n) => `โปรแกรมของกล่องอ่าน Note "${n}" · AI ไม่เห็น (Note ยาวแค่ไหนก็ไม่กิน token)` },
  { mode: "code_rw", label: "ให้โปรแกรมอ่าน + จด (AI ไม่เห็น)", mark: " ⚙✎",
    tip: (n) => `โปรแกรมของกล่องอ่านและจดลง Note "${n}" ได้ · AI ไม่เห็น (Note ยาวแค่ไหนก็ไม่กิน token)` },
];
export const noteMode = (m: NoteMode) => NOTE_MODES.find((x) => x.mode === m) ?? NOTE_MODES[0];

/** a Note of the factory stuck on a box */
export type NoteRef = { id: string; mode: NoteMode };

export type GroupData = {
  label: string;
  detail?: string;
  inputs: Port[];
  outputs: Port[];
  collapsed: boolean;
  expanded?: { w: number; h: number };
};

export type GateType = "or" | "and" | "xor" | "timeout" | "buffer" | "filter" | "switch" | "valve" | "clock" | "delay" | "not" | "send" | "receive" | "memory" | "claim" | "store" | "backup" | "paste";
/** 🛢 ถังจำ (phase 7 item 43): one thing a piece is looked up by. from: a value sent with it (field) · the first
 *  line of its file · the whole file; match: the same, or alike by at least `percent` % */
export type MemoryKey = { from: "value" | "first_line" | "file"; field?: string; match?: "exact" | "similar"; percent?: number };
export type GateConfig = {
  /** and: pair / all · paste (📝 แปะข้อความ, item 250): prompt = 📝 โจทย์ทีม, answer = 📝 วางคำตอบ ·
   *  store: cabinet = 🗂 ตู้เอกสาร (item 256) */
  mode?: "pair" | "all" | "prompt" | "answer" | "cabinet";
  /** store, cabinet kind (🗂 ตู้เอกสาร, item 256): the id of the factory's Note that gives the order ("1 ทอง: ทอง, gold"),
   *  how many of what it sent the other factory may have not started yet, how many days a piece may wait in it
   *  (field: the piece's value the Note's words are looked for in, as `field` above) */
  note?: string;
  room?: number;
  keep_days?: number;
  /** paste, prompt kind: the team's prompt as they pasted it */
  text?: string;
  /** paste, prompt kind: the team's example files (the zip's ตัวอย่าง/, the text ones to 🔌 ส่ง API) */
  examples?: ExampleRef[];
  seconds?: number;
  size?: number;
  scope?: "run" | "flow";
  field?: string;
  /** newer / older: a date's age in days, value = the days (phase 7 item 43: "เชควันที่ข่าว") */
  op?: "=" | "!=" | ">" | ">=" | "<" | "<=" | "contains" | "exists" | "newer" | "older";
  value?: string | number;
  open?: boolean;
  every_minutes?: number;
  daily?: string;
  /** Timer weekdays, 0 = Monday … 6 = Sunday; missing = every day. */
  days?: number[];
  /** send (phase 7 10C): the other factory (its name) and its inbox (the id of a receive gate there) */
  factory?: string;
  inbox?: string;
  /** receive: what kind of file it takes (none = any), and whether a piece arriving starts a run by itself */
  format?: string;
  autostart?: boolean;
  /** memory: the bucket's name, what tells a piece seen before, how many days back count (0 = always), whether a
   *  new piece is written into the bucket, how many alike old ones go along for the next box */
  bucket?: string;
  keys?: MemoryKey[];
  within_days?: number;
  record?: boolean;
  near?: number;
  /** claim, 🎫 จองคิว (phase 7 item 191): the value holding the list to choose from, the value of each item that says
   *  which it is (empty = the whole item), how many to take at a time · bucket and within_days as memory */
  list?: string;
  key?: string;
  take?: number;
  /** claim: 📋 เก็บรายชื่อไว้ (phase 7 item 262): a list that comes in is kept, and handed out in the same run only
   *  when the run also has boxes after the gate (phase 8 item 272); a run started at the
   *  gate (▶ แจกงาน) asks it one item per job, until the list runs out */
  keep?: boolean;
  /** store (phase 7 item 49) and backup (item 163): the box's colour on the canvas (#rrggbb; none = the usual one) */
  color?: string;
  /** store: ✋ ใช้เก็บสำเนาด้วยมือ, no pipe in on purpose (phase 7 item 120): the check says so as information */
  manual?: boolean;
  /** store: 🖼 ลบรูปหลัง N ชม. (phase 8 item 283): the pictures of what came in go once used and this many hours old */
  picture_hours?: number;
};
export type GateData = {
  label: string;
  detail?: string;
  gtype: GateType;
  config: GateConfig;
  inputs: Port[];
  outputs: Port[];
};

/** 🏷 a sticker (owner 27 Nov 2026: "มันไม่มีฟังค์ชั่นอะไร แค่ใช้เป็นเหมือนสติ๊กเกอร์ แปะไว้ในผังเฉยๆ"): a mark stuck on the
 *  canvas, moved like a box, never part of a run. label = the mark's name (for messages); inputs / outputs are always
 *  empty, so code that walks every node's ports finds none */
export type StickerMark = "check" | "cross" | "0" | "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "good" | "normal" | "bad"
  | "pass" | "fail" | "fixing" | "note";
/** text: what is written on a 📝 post-it (note only, owner 29 Nov 2026: "สติ๊กเกอร์แบบ โพสอิท แปะแล้ว พิมพ์ข้อความเข้าไปได้") */
export type StickerData = { label: string; detail?: string; inputs: Port[]; outputs: Port[]; mark: StickerMark; color?: string; text?: string };

export type BoxNode = Node<BoxData, "box">;
export type GroupNode = Node<GroupData, "group">;
export type GateNode = Node<GateData, "gate">;
export type StickerNode = Node<StickerData, "sticker">;
export type AnvilNode = BoxNode | GroupNode | GateNode | StickerNode;
/** a pipe's look (owner 10 Nov 2026: "ตัวเส้นที่เชื่อมแต่ละอันอะ ควร customize ได้นะ แบบลากขึ้นลากลงได้ หรือเติมสีได้"):
 *  color = its colour (missing: the usual grey) · lane = laid by hand (missing: laid by route.ts by itself,
 *  never on top of another pipe). lane: the pipe's free coordinates in turn, x of its first upright piece, y of the level piece
 *  after it, x of the next upright piece … (always an odd count), each relative to where the pipe starts, so
 *  moving the whole thing keeps the shape */
export type PipeLook = { color?: string; lane?: number[] };
export type AnvilEdge = Edge<{ maxHops?: number | null } & PipeLook>;

// ---- file format anvil-flow/1 (see docs/flow-format.md) ----
export type FlowEndpoint = { node: string; port: string };
export type FlowNode = {
  id: string;
  kind: "box" | "group" | "gate" | "sticker";
  sticker?: { mark: StickerMark; color?: string; size?: number; width?: number; text?: string };
  gate?: { type: GateType } & GateConfig;
  parent: string | null;
  label: string;
  detail?: string;
  x: number;
  y: number;
  inputs: Port[];
  outputs: Port[];
  executor?: Executor;
  trigger?: "each" | "join";
  concurrency?: number | null;
  ai_lock?: AiLock;
  requires?: string[];
  notes?: NoteRef[];
  on_fail?: string;
  picture_hours?: number;
  w?: number;
  h?: number;
  collapsed?: boolean;
};
export type FlowEdge = { id: string; from: FlowEndpoint; to: FlowEndpoint; maxHops?: number | null } & PipeLook;
export type Flow = { schema: "anvil-flow/1"; name: string; nodes: FlowNode[]; edges: FlowEdge[] };

export type Issue = {
  level: "error" | "warning" | "info";
  code: string;
  message: string;
  node: string | null;
  edge: string | null;
};
export type CompileResult = {
  ok: boolean;
  boxes: Record<string, { label: string; path: string[] }>;
  gates?: Record<string, { label: string; type: GateType }>;
  routes: Record<string, { box: string; port: string; via: string[]; maxHops: number | null }[]>;
  entries: string[];
  /** "box:port" of the start boxes' ports with no pipe into them (where a run puts its pieces) */
  entry_ports?: string[];
  sinks: string[];
  issues: Issue[];
};
