import type { Edge, Node } from "@xyflow/react";

export type Port = { id: string; name: string; required?: boolean };

/** What a box has attached: none (not chosen yet, passes pieces through), agent (AGENTS.md),
 * python (uploaded .py), agent-python (both). passthrough / script / llm-cli are the older kinds:
 * hidden from the menu, old flows still run. */
export type ExecutorType = "none" | "agent" | "python" | "agent-python" | "passthrough" | "script" | "llm-cli";
export type FileRef = { name: string; sha256: string; size: number };
/** an example file for an agent; a PDF also carries the text the server read out of it
 *  (words = 0: nothing readable, e.g. a scanned PDF) */
export type ExampleRef = FileRef & { text?: { sha256: string; size: number; pages: number; words: number } };
export type Executor = {
  type: ExecutorType;
  /** Work (makes things, the default) or QC (checks what it gets and gives {"score": n}) */
  role?: "work" | "qc";
  /** "อนุญาตให้ออกเน็ต" (off by default): web search for this box's agent; it writes _แหล่งที่มา.md */
  internet?: boolean;
  command?: string;
  provider?: "codex" | "claude";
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
  model?: string;
  effort?: "low" | "medium" | "high";
  timeout?: number;
};

export type BoxData = {
  label: string;
  inputs: Port[];
  outputs: Port[];
  executor: Executor;
  trigger: "each" | "join";
  concurrency: number | null;
  requires: string[];
};

export type GroupData = {
  label: string;
  inputs: Port[];
  outputs: Port[];
  collapsed: boolean;
  expanded?: { w: number; h: number };
};

export type GateType = "or" | "and" | "xor" | "timeout" | "buffer" | "filter" | "valve" | "clock" | "delay" | "not";
export type GateConfig = {
  mode?: "pair" | "all";
  seconds?: number;
  size?: number;
  scope?: "run" | "flow";
  field?: string;
  op?: "=" | "!=" | ">" | ">=" | "<" | "<=" | "contains" | "exists";
  value?: string | number;
  open?: boolean;
  every_minutes?: number;
  daily?: string;
  /** Timer weekdays, 0 = Monday … 6 = Sunday; missing = every day. */
  days?: number[];
};
export type GateData = {
  label: string;
  gtype: GateType;
  config: GateConfig;
  inputs: Port[];
  outputs: Port[];
};

export type BoxNode = Node<BoxData, "box">;
export type GroupNode = Node<GroupData, "group">;
export type GateNode = Node<GateData, "gate">;
export type AnvilNode = BoxNode | GroupNode | GateNode;
export type AnvilEdge = Edge<{ maxHops?: number | null }>;

// ---- file format anvil-flow/1 (see docs/flow-format.md) ----
export type FlowEndpoint = { node: string; port: string };
export type FlowNode = {
  id: string;
  kind: "box" | "group" | "gate";
  gate?: { type: GateType } & GateConfig;
  parent: string | null;
  label: string;
  x: number;
  y: number;
  inputs: Port[];
  outputs: Port[];
  executor?: Executor;
  trigger?: "each" | "join";
  concurrency?: number | null;
  requires?: string[];
  w?: number;
  h?: number;
  collapsed?: boolean;
};
export type FlowEdge = { id: string; from: FlowEndpoint; to: FlowEndpoint; maxHops?: number | null };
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
  sinks: string[];
  issues: Issue[];
};
