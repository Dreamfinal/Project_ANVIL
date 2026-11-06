import type { Edge, Node } from "@xyflow/react";

export type Port = { id: string; name: string; required?: boolean };

export type ExecutorType = "passthrough" | "script" | "llm-cli";
export type Executor = {
  type: ExecutorType;
  command?: string;
  provider?: "codex" | "claude";
  prompt?: string;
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
