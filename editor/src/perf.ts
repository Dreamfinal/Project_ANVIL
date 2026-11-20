/** Speed checks for developers (phase 7 item 97), in the dev server only: `anvilPerf` in the browser console.
 *  load(groups, perGroup) puts a big made-up flow on the board (no project, nothing saved), then
 *  drag / pan / toast / runTick each play 60 frames and say how long the page took per frame and how much
 *  React drew. Nothing here is in the built app (main.tsx installs it only when import.meta.env.DEV). */
import type { RunStatus } from "./api";
import type { Flow, FlowEdge, FlowNode } from "./types";

import { drawn, hooks, resetDrawn } from "./perfClock";
import { runDemo } from "./runDemo";

function bigFlow(groups: number, per: number, tag = "ทดสอบความเร็ว", name = "perf-test"): Flow {
  const nodes: FlowNode[] = [], edges: FlowEdge[] = [];
  let k = 0;
  const port = (id: string, name: string) => ({ id, name, required: true });
  const W = per * 260 + 120;
  for (let g = 0; g < groups; g++) {
    const gid = `g${g}`;
    nodes.push({ id: gid, kind: "group", parent: null, label: `ช่วงที่ ${g + 1} · ${tag}`, x: 0, y: g * 300, w: W, h: 240,
      collapsed: false, inputs: [port("in", "รับ")], outputs: [port("out", "ส่ง")] } as FlowNode);
    for (let b = 0; b < per; b++) {
      nodes.push({ id: `${gid}b${b}`, kind: "box", parent: gid, label: `กล่อง ${g + 1}.${b + 1}`, x: 60 + b * 260, y: 96,
        inputs: [port("in", "รับ")], outputs: [port("out", "ส่ง")], executor: { type: "none" }, trigger: "each", concurrency: null, requires: [] });
      const from = b === 0 ? { node: gid, port: "in" } : { node: `${gid}b${b - 1}`, port: "out" };
      edges.push({ id: `pe${++k}`, from, to: { node: `${gid}b${b}`, port: "in" } });
    }
    edges.push({ id: `pe${++k}`, from: { node: `${gid}b${per - 1}`, port: "out" }, to: { node: gid, port: "out" } });
    if (g > 0) edges.push({ id: `pe${++k}`, from: { node: `g${g - 1}`, port: "out" }, to: { node: gid, port: "in" } });
  }
  return { schema: "anvil-flow/1", name, nodes, edges };
}

const frame = () => new Promise<number>((ok) => requestAnimationFrame(ok));
async function play(what: string, frames: number, step: (i: number) => void) {
  await frame(); await frame();
  resetDrawn();
  const gaps: number[] = [];
  let last = await frame();
  for (let i = 0; i < frames; i++) {
    step(i);
    const t = await frame();
    gaps.push(t - last); last = t;
  }
  await frame();
  gaps.sort((a, b) => a - b);
  const avg = gaps.reduce((a, b) => a + b, 0) / gaps.length;
  const out = { what, frames, avgFrameMs: +avg.toFixed(1), p95FrameMs: +gaps[Math.floor(gaps.length * 0.95)].toFixed(1),
    worstFrameMs: +gaps[gaps.length - 1].toFixed(1), reactCommits: drawn().commits, reactMs: +drawn().ms.toFixed(1), pageMs: +drawn().pageMs.toFixed(1),
    domNodes: document.querySelectorAll(".react-flow__node").length, domElements: document.querySelectorAll(".react-flow *").length };
  console.table([out]);
  return out;
}

const api = {
  load(groups = 10, per = 20) {
    const h = hooks();
    if (!h) return "not ready";
    h.show(bigFlow(groups, per));
    return `${groups} groups × ${per} boxes`;
  },
  /** a saved flow file put on the board (no project, nothing saved): a copy of a real factory */
  async loadFile(url: string) {
    const h = hooks();
    if (!h) return "not ready";
    const f = await (await fetch(url)).json() as Flow;
    h.show({ schema: f.schema, name: "perf-test", nodes: f.nodes, edges: f.edges });
    return `${f.nodes.length} nodes · ${f.edges.length} pipes`;
  },
  /** one box dragged to the right, a frame at a time, as a mouse drag does */
  drag(frames = 60, id = "g4b9") {
    const h = hooks()!; const n = h.rf.getNode(id)!; const p0 = { ...n.position };
    return play("drag a box", frames, (i) => h.change([{ type: "position", id, position: { x: p0.x + i * 2, y: p0.y }, dragging: i < frames - 1 }]))
      .finally(() => h.change([{ type: "position", id, position: p0, dragging: false }]));
  },
  /** look at the middle of the flow at this zoom (1 = as drawn) */
  /** the view on a box or group of the open flow, at this zoom */
  look(id: string, zoom = 1) {
    const h = hooks()!; const n = h.rf.getInternalNode(id);
    if (!n) return "no such id";
    const p = n.internals.positionAbsolute;
    h.rf.setCenter(p.x + (n.measured.width ?? 0) / 2, p.y + (n.measured.height ?? 0) / 2, { zoom });
    return id;
  },
  ids() { return hooks()!.rf.getNodes().map((n) => `${n.id}:${n.type}`); },
  view(zoom = 1) {
    const h = hooks()!; h.rf.setCenter(2600, 1500, { zoom });
    return zoom;
  },
  /** the view moved a little every frame */
  pan(frames = 60) {
    const h = hooks()!; const v = h.rf.getViewport();
    return play("pan", frames, (i) => h.rf.setViewport({ ...v, x: v.x - i * 12 }));
  },
  zoom(frames = 60) {
    const h = hooks()!; const v = h.rf.getViewport();
    return play("zoom", frames, (i) => h.rf.setViewport({ ...v, zoom: v.zoom * (1 + 0.01 * Math.sin(i / 6)) }));
  },
  /** something small on the page changed (a message came up): nothing on the board did */
  toast(frames = 60) {
    const h = hooks()!;
    return play("message on the page", frames, (i) => h.say(`perf ${i}`));
  },
  /** a run is watched and one box's numbers move every frame */
  runTick(frames = 60, box = "g4b9", pipe = "pe90", keep = false) {
    const h = hooks()!; const name = h.name();
    const st = (i: number): RunStatus => ({ run_id: "perf", version_id: "v", name, state: "running", created_at: new Date().toISOString(),
      inputs: 1, jobs: { DONE: i }, boxes: { [box]: { label: "x", DONE: i, CLAIMED: 1 } }, gates: {}, edges: { [pipe]: i },
      results: 0, dropped: 0, waiting_joins: 0, live: { claimed: {}, recent: [], workers: {} } } as unknown as RunStatus);
    h.setRun(st(0));
    return play("run numbers move", frames, (i) => h.setRun(st(i + 1))).finally(() => { if (!keep) h.setRun(null); });
  },
  /** a made-up run put on the board as it is (null: none), to look at how the canvas draws a run
   *  (phase 7 item 170: which pipes are green with beads, which are grey again) */
  setRun(st: RunStatus | null) { hooks()!.setRun(st); return st ? "run shown" : "run gone"; },
  /** 🧪 เดโมการรัน (runDemo.ts): the board with a made-up run to try by hand, also at ?demo=run */
  runDemo() { return runDemo(bigFlow(10, 10, "เดโม", "เดโมการรัน")); },
  async all() {
    const out = [];
    for (const f of [api.toast, api.drag, api.pan, api.zoom, api.runTick]) out.push(await f());
    console.table(out);
    return out;
  },
};

export function installPerf() {
  (window as unknown as { anvilPerf: typeof api }).anvilPerf = api;
  // ?demo=run: the demo comes up by itself once the board is there
  if (new URLSearchParams(location.search).get("demo") === "run") {
    const wait = () => (hooks() ? api.runDemo() : window.setTimeout(wait, 300));
    wait();
  }
}
