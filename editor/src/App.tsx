import {
  Background, BackgroundVariant, Controls, MarkerType, MiniMap, ReactFlow, ReactFlowProvider,
  addEdge, useEdgesState, useNodesState, useReactFlow, useUpdateNodeInternals,
  type Connection,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import BoxNode from "./BoxNode";
import GateNode from "./GateNode";
import GroupNode from "./GroupNode";
import Inspector from "./Inspector";
import Palette from "./Palette";
import RunDialog, { toSettings, type PortInput } from "./RunDialog";
import RunPanel from "./RunPanel";
import FlowEdge from "./FlowEdge";
import MachinesPane from "./MachinesPane";
import Menu from "./Menu";
import { colorMap, colorOf, crewOf, type Crew } from "./machines";
import { api, type BoxStats, type RunInput, type RunPreset, type RunSettings, type RunStatus, type SavedRun, type WorkersState } from "./api";
import { EditorContext, sumCounts, type LiveView, type Pulse } from "./context";
import { demoFlow } from "./demo";
import {
  COLLAPSED_W, GROUP_HEAD, applyVisibility, connectionProblem, depthOf, descendants, fromFlow, migrationNote,
  groupPortsHeight, groupSelection, newBox, newGate, newGroup, nodeSize, parseHandle, removePortEdges, sortByDepth, toFlow, ungroup, uid,
} from "./model";
import type { AnvilEdge, AnvilNode, BoxData, CompileResult, Executor, FileRef, Flow, GateData, GroupData } from "./types";
import AgentEditor from "./agents/AgentEditor";
import AgentShelf from "./agents/AgentShelf";
import { KIND_ICON, isKind, useAgentLibrary } from "./agents/useLibrary";
import type { LibAgent } from "./api";

const nodeTypes = { box: BoxNode, group: GroupNode, gate: GateNode };
// every pipe: the usual bezier, plus dots running along it while a run is watched (phase 5 D)
const edgeTypes = { default: FlowEdge };
const LOCAL_KEY = "anvil.draft.v1";
const RUN_KEY = "anvil.run.v1";

function readRunId(): string | null {
  try { return localStorage.getItem(RUN_KEY); } catch { return null; }
}
function writeRunId(id: string | null) {
  try { if (id) localStorage.setItem(RUN_KEY, id); else localStorage.removeItem(RUN_KEY); } catch { /* ignore */ }
}

function loadInitial(): { name: string; flow: Flow } {
  try {
    const raw = localStorage.getItem(LOCAL_KEY);
    if (raw) {
      const j = JSON.parse(raw);
      if (j?.flow?.schema === "anvil-flow/1") return { name: j.name || "ไม่มีชื่อ", flow: j.flow };
    }
  } catch { /* storage may be unavailable */ }
  return { name: "ตัวอย่าง", flow: demoFlow() };
}

function Editor() {
  const initial = useMemo(loadInitial, []);
  const start = useMemo(() => fromFlow(initial.flow), [initial]);
  const [nodes, setNodes, onNodesChange] = useNodesState<AnvilNode>(start.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<AnvilEdge>(start.edges);
  const [name, setName] = useState(initial.name);
  const sel = useMemo(() => ({
    nodes: nodes.filter((n) => n.selected).map((n) => n.id),
    edges: edges.filter((e) => e.selected).map((e) => e.id),
  }), [nodes, edges]);
  const [result, setResult] = useState<CompileResult | null>(null);
  const [server, setServer] = useState<"unknown" | "online" | "offline">("unknown");
  const [toast, setToast] = useState<string | null>(null);
  const [savedList, setSavedList] = useState<{ name: string; updated_at: string }[] | null>(null);
  const [runOpen, setRunOpen] = useState(false);
  const [runBusy, setRunBusy] = useState(false);
  const [runId, setRunId] = useState<string | null>(readRunId);
  const [run, setRun] = useState<RunStatus | null>(null);
  // numbers on boxes (time · tokens · score): of the run being watched, or added up over every run of the flow
  const [statsMode, setStatsMode] = useState<"run" | "all">("run");
  const [flowStats, setFlowStats] = useState<{ runs: number; stats: Record<string, BoxStats> } | null>(null);
  const [workers, setWorkers] = useState<WorkersState | null>(null);
  // side panels can be folded away to give the canvas more room; remembered in this browser
  const [panels, setPanelsState] = useState<{ left: boolean; right: boolean }>(() => {
    try { return { left: true, right: true, ...JSON.parse(localStorage.getItem("anvil.panels.v1") || "{}") }; }
    catch { return { left: true, right: true }; }
  });
  const leftOpen = panels.left, rightOpen = panels.right;
  const setPanels = (patch: Partial<{ left: boolean; right: boolean }>) => {
    setPanelsState((p) => {
      const next = { ...p, ...patch };
      try { localStorage.setItem("anvil.panels.v1", JSON.stringify(next)); } catch { /* ignore */ }
      return next;
    });
  };
  // phase 5: the right panel's tab, the issues bar folded to one line while a run goes, the "? อ่านภาพตอนรัน" card
  const [sideTab, setSideTab] = useState<"set" | "mac">("set");
  const [issuesOpen, setIssuesOpen] = useState(true);
  const [legendOpen, setLegendOpen] = useState(false);
  const legendSeen = useRef<boolean>((() => { try { return !!localStorage.getItem("anvil.legend.v1"); } catch { return false; } })());
  useEffect(() => { if (legendOpen) try { localStorage.setItem("anvil.legend.v1", "1"); } catch { /* ignore */ } }, [legendOpen]);
  const [valves, setValves] = useState<Record<string, boolean>>({});
  const [schedule, setScheduleState] = useState<{ active: boolean; next: Record<string, string> } | null>(null);
  const lastProblem = useRef<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const rf = useReactFlow<AnvilNode, AnvilEdge>();
  const updateInternals = useUpdateNodeInternals();

  const say = useCallback((msg: string) => { setToast(msg); window.setTimeout(() => setToast((t) => (t === msg ? null : t)), 3500); }, []);

  // ---------- Agent library: a box is the gun, the Agent is the bullet (phase 3 section 10) ----------
  const nodesRef = useRef(nodes);
  nodesRef.current = nodes;
  const [loadSeq, setLoadSeq] = useState(0); // a flow was opened: boxes take their Agents from the library
  const library = useAgentLibrary({ flowName: name, nodes, setNodes, loadSeq, say });
  const libraryRef = useRef(library);
  libraryRef.current = library;
  const [editAgent, setEditAgent] = useState<string | null>(null);
  type AgentDrag = { agentId: string | null; fromBox: string | null; label: string; x: number; y: number; sx: number; sy: number; moved: boolean; over: string | null };
  const [agentDrag, setAgentDragState] = useState<AgentDrag | null>(null);
  const agentDragRef = useRef<AgentDrag | null>(null);
  const setAgentDrag = (d: AgentDrag | null) => { agentDragRef.current = d; setAgentDragState(d); };
  // the box under the pointer, looking through every layer (the mini map or a label may be drawn on top);
  // the shelf itself never counts as a box
  const boxAt = (x: number, y: number) => {
    for (const el of document.elementsFromPoint(x, y)) {
      if (el.closest(".palette")) return null;
      const id = (el.closest(".react-flow__node") as HTMLElement | null)?.getAttribute("data-id");
      if (id && nodesRef.current.find((n) => n.id === id && n.type === "box")) return id;
    }
    return null;
  };
  const grabFromShelf = (e: React.PointerEvent, a: LibAgent) => {
    e.preventDefault();
    setAgentDrag({ agentId: a.id, fromBox: null, label: `${KIND_ICON[isKind(a.def.type) ? a.def.type : "agent"]} ${a.name}`,
      x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, moved: false, over: null });
  };
  const startAgentDrag = useCallback((e: React.PointerEvent, boxId: string) => {
    const b = nodesRef.current.find((n) => n.id === boxId);
    if (!b || b.type !== "box" || !b.data.executor.agent || e.button !== 0) return;
    e.preventDefault(); e.stopPropagation();
    const k = isKind(b.data.executor.type) ? b.data.executor.type : "agent";
    setAgentDrag({ agentId: b.data.executor.agent.id, fromBox: boxId, label: `${KIND_ICON[k]} ${b.data.executor.agent.name}`,
      x: e.clientX, y: e.clientY, sx: e.clientX, sy: e.clientY, moved: false, over: null });
  }, []);
  useEffect(() => {
    if (!agentDrag) return;
    const move = (e: PointerEvent) => {
      const d = agentDragRef.current;
      if (!d) return;
      const moved = d.moved || Math.hypot(e.clientX - d.sx, e.clientY - d.sy) > 5;
      setAgentDrag({ ...d, x: e.clientX, y: e.clientY, moved, over: moved ? boxAt(e.clientX, e.clientY) : null });
    };
    const up = (e: PointerEvent) => {
      const d = agentDragRef.current;
      setAgentDrag(null);
      if (!d) return;
      const lib = libraryRef.current;
      if (!d.moved) { if (!d.fromBox && d.agentId) setEditAgent(d.agentId); return; }
      const target = boxAt(e.clientX, e.clientY);
      if (d.fromBox) {
        if (target && target !== d.fromBox) lib.move(d.fromBox, target);
        else if (!target) lib.detach(d.fromBox); // dropped on the library or empty canvas: back to the library
      } else if (d.agentId && target) lib.attach(target, d.agentId);
      else if (d.agentId) say("ปล่อย Agent บนกล่องงาน");
    };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") setAgentDrag(null); };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up, { once: true });
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", up); window.removeEventListener("keydown", key); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [agentDrag?.agentId, agentDrag?.fromBox]);

  // ---------- derived display ----------
  const issueByNode = useMemo(() => {
    const m = new Map<string, "error" | "warning">();
    for (const i of result?.issues ?? []) if (i.node && i.level !== "info") {
      if (m.get(i.node) !== "error") m.set(i.node, i.level as "error" | "warning");
    }
    return m;
  }, [result]);

  const displayNodes = useMemo(() => {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    return nodes.map((n) => {
      const d = depthOf(n.id, byId);
      const flag = issueByNode.get(n.id);
      const target = agentDrag?.moved && agentDrag.over === n.id ? " agent-drop" : "";
      return { ...n, zIndex: n.type === "group" ? d * 10 : d * 10 + 5, className: (flag ? `issue-${flag}` : "") + target || undefined };
    });
  }, [nodes, issueByNode, agentDrag?.over, agentDrag?.moved]);

  // the machines' colours (phase 5 D), by the order they joined
  const colors = useMemo(() => colorMap(workers?.workers), [workers]);

  // pieces that just left a box run along its pipes as dots in the colour of the machine that made them
  const [pulses, setPulses] = useState<Record<string, Pulse[]>>({});
  const seenDone = useRef<Set<string>>(new Set());
  useEffect(() => {
    const recent = run?.live?.recent;
    if (!recent?.length) return;
    const add: Record<string, Pulse[]> = {};
    for (const r of recent) {
      if (seenDone.current.has(r.id)) continue;
      seenDone.current.add(r.id);
      if (r.ago > 1.5) continue; // opened the page in the middle of a run: older ones are not drawn
      for (const e of edges) if (e.source === r.box) (add[e.id] ??= []).push({ key: `${r.id}:${e.id}`, color: colorOf(colors, r.w) });
    }
    if (seenDone.current.size > 5000) seenDone.current = new Set([...seenDone.current].slice(-2000));
    const keys = new Set(Object.values(add).flat().map((p) => p.key));
    if (!keys.size) return;
    setPulses((p) => { const n = { ...p }; for (const [k, v] of Object.entries(add)) n[k] = [...(n[k] ?? []), ...v]; return n; });
    window.setTimeout(() => setPulses((p) => {
      const n: Record<string, Pulse[]> = {};
      for (const [k, v] of Object.entries(p)) { const keep = v.filter((x) => !keys.has(x.key)); if (keep.length) n[k] = keep; }
      return n;
    }), 1000);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [run]);

  // live numbers from the run being watched; a group shows the sum of every box inside it
  const live: LiveView = useMemo(() => {
    if (!run) return null;
    const boxes: Record<string, NonNullable<LiveView>["boxes"][string]> = {};
    for (const [bid, c] of Object.entries(run.boxes)) { const { label: _l, ...counts } = c; boxes[bid] = counts; }
    const crew: Record<string, Crew> = {};
    for (const n of nodes) if (n.type === "box") crew[n.id] = crewOf(run.live, [n.id]);
    for (const g of nodes) if (g.type === "group") {
      const inside = [...descendants(g.id, nodes)];
      boxes[g.id] = sumCounts(inside.map((id) => boxes[id]).filter(Boolean));
      crew[g.id] = crewOf(run.live, inside);
    }
    const stats = statsMode === "all" ? flowStats?.stats ?? {} : run.stats ?? {};
    const avg: Record<string, number> = {};
    for (const [b, s] of Object.entries({ ...(flowStats?.stats ?? {}), ...(run.stats ?? {}) })) if (s.seconds?.avg) avg[b] = s.seconds.avg;
    return { running: run.state === "running" || run.state === "stopping", boxes, gates: run.gates ?? {}, stats,
      crew, colors, names: run.live?.workers ?? {}, avg, pulses };
  }, [run, nodes, statsMode, flowStats, colors, pulses]);

  const displayEdges = useMemo(() => {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const issueEdges = new Set((result?.issues ?? []).filter((i) => i.edge && i.level !== "info").map((i) => i.edge));
    return edges.map((e) => {
      const s = byId.get(e.source), t = byId.get(e.target);
      const sh = parseHandle(e.sourceHandle), th = parseHandle(e.targetHandle);
      const innerOfCollapsed = s?.type === "group" && s.data.collapsed && (sh?.inner || th?.inner) && e.source === e.target;
      const hidden = !!(s?.hidden || t?.hidden || innerOfCollapsed);
      const scope = s?.type === "group" && sh?.inner ? s.id : s?.parentId;
      const depth = scope ? depthOf(scope, byId) + 1 : 0;
      const loop = e.data?.maxHops != null;
      const flowed = run?.edges[e.id];
      const label = run
        ? (flowed ? `${flowed} ซอง` : undefined)
        : loop ? `วนได้ ${e.data?.maxHops} รอบ` : undefined;
      return {
        ...e, hidden, zIndex: depth * 10 + 3,
        animated: !!(run?.state === "running" && flowed),
        className: [issueEdges.has(e.id) ? "edge-issue" : loop ? "edge-loop" : "", run && flowed ? "edge-flowed" : ""].join(" ").trim() || undefined,
        label,
      };
    });
  }, [edges, nodes, result, run]);

  // ---------- live validation via server ----------
  const flow = useMemo(() => toFlow(name, nodes, edges), [name, nodes, edges]);
  const structureKey = useMemo(() => JSON.stringify({
    n: flow.nodes.map(({ x, y, w, h, ...rest }) => rest), e: flow.edges,
  }), [flow]);
  useEffect(() => {
    const t = window.setTimeout(async () => {
      try { setResult(await api.compile(flow)); setServer("online"); } catch { setServer("offline"); }
    }, 400);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [structureKey]);
  useEffect(() => {
    const t = window.setTimeout(() => {
      try { localStorage.setItem(LOCAL_KEY, JSON.stringify({ name, flow })); } catch { /* ignore */ }
    }, 500);
    return () => window.clearTimeout(t);
  }, [flow, name]);

  // ---------- runs ----------
  const refreshWorkers = useCallback(async () => { try { setWorkers(await api.workers()); } catch { /* server offline */ } }, []);
  useEffect(() => {
    refreshWorkers();
    const t = window.setInterval(refreshWorkers, 3000);
    return () => window.clearInterval(t);
  }, [refreshWorkers]);

  // saved run settings ("แบบการรัน") of this flow, phase 5 E
  const [presets, setPresets] = useState<RunPreset[]>([]);
  const loadPresets = useCallback(async () => { try { setPresets(await api.runPresets(name)); } catch { setPresets([]); } }, [name]);
  useEffect(() => { loadPresets(); }, [loadPresets]);
  const savePreset = async (title: string, s: SavedRun) => {
    try { await api.addRunPreset(name, title, s); await loadPresets(); say(`บันทึกแบบการรัน "${title}" แล้ว · อยู่ในเมนู ▾ ข้างปุ่มรันด้วย`); }
    catch (e) { say(`บันทึกไม่ได้: ${(e as Error).message}`); }
  };
  const deletePreset = async (id: string) => {
    try { await api.deleteRunPreset(name, id); await loadPresets(); say("ลบแบบการรันแล้ว"); } catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); }
  };

  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const [v, sch] = await Promise.all([api.valves(name), api.schedule(name)]);
        if (alive) { setValves(v); setScheduleState(sch); }
      } catch { /* server offline */ }
    };
    tick();
    const t = window.setInterval(tick, 4000);
    return () => { alive = false; window.clearInterval(t); };
  }, [name]);

  useEffect(() => {
    if (!runId) { setRun(null); return; }
    let alive = true;
    let timer = 0;
    const tick = async () => {
      try {
        const st = await api.runStatus(runId);
        if (!alive) return;
        setRun(st);
        if (st.state === "running" || st.state === "stopping") timer = window.setTimeout(tick, 1000);
        else if (st.state === "waiting" || st.state === "stopped") timer = window.setTimeout(tick, 2000);
      } catch {
        if (alive) timer = window.setTimeout(tick, 3000);
      }
    };
    tick();
    return () => { alive = false; window.clearTimeout(timer); };
  }, [runId]);

  // "สะสมทุกรอบ": every run of the flow the watched run belongs to, refreshed as the run moves on
  const doneJobs = run?.jobs.DONE ?? 0;
  useEffect(() => {
    if (statsMode !== "all" || !run?.name) { setFlowStats(null); return; }
    let alive = true;
    api.flowStats(run.name).then((r) => { if (alive) setFlowStats(r); }).catch(() => {});
    return () => { alive = false; };
  }, [statsMode, run?.name, doneJobs, run?.state]);

  const startLocalWorker = async () => {
    try { await api.localWorker("start", 2); setWorkers(await api.workers()); say("เปิด Worker บนเครื่องนี้แล้ว (2 ช่องงาน) · อาจใช้เวลาสักครู่กว่าจะขึ้นออนไลน์"); }
    catch (e) { say(`เปิด Worker ไม่ได้: ${(e as Error).message}`); }
  };
  const stopLocalWorker = async () => {
    try { await api.localWorker("stop"); setWorkers(await api.workers()); say("ปิด Worker บนเครื่องนี้แล้ว"); }
    catch (e) { say(`ปิด Worker ไม่ได้: ${(e as Error).message}`); }
  };

  const runActive = run && ["running", "waiting", "stopping"].includes(run.state);
  const canRun = () => {
    if (server !== "online") { say("ต่อ Server ไม่ได้ เปิด Server ก่อน"); return false; }
    if (!result?.ok) { say("ผังยังมีจุดผิด แก้ตามแถบตรวจผังด้านล่างก่อนรัน"); return false; }
    if (runActive) { say("รอบที่ดูอยู่ยังรันอยู่ กดหยุดหรือรอให้จบก่อน (หรือกดปิดแถบรอบรันเพื่อเลิกดู)"); return false; }
    return true;
  };
  const openRun = () => { if (canRun()) setRunOpen(true); };

  const startRun = async (ports: PortInput[], settings: RunSettings) => {
    setRunBusy(true);
    try {
      await api.save(name, flow);
      const v = await api.publish(name, flow);
      const inputs: RunInput[] = [];
      for (const p of ports) {
        for (const line of p.lines.split("\n").map((l) => l.trim()).filter(Boolean)) inputs.push({ box: p.box, port: p.port, data: { text: line } });
        for (const f of p.files) inputs.push({ box: p.box, port: p.port, items: [await api.upload(f)], data: null });
        for (let i = 0; i < p.count; i++) inputs.push({ box: p.box, port: p.port, data: { n: i } });
      }
      const r = await api.startRun(v.version_id, inputs, settings);
      seenDone.current = new Set();
      writeRunId(r.run_id); setRunId(r.run_id); setRunOpen(false);
      setIssuesOpen(false);
      say(r.sets == null ? `เริ่มรันแล้ว ชุดละ ${r.inputs} ซอง · วนไปจนถึงเป้าหยุด` : `เริ่มรันแล้ว ${r.sets.toLocaleString()} ชุด ชุดละ ${r.inputs} ซอง`);
      if (!legendSeen.current) { legendSeen.current = true; setLegendOpen(true); window.setTimeout(() => setLegendOpen(false), 8000); }
    } catch (e) {
      say(`เริ่มรันไม่ได้: ${(e as Error).message}`);
    } finally {
      setRunBusy(false);
    }
  };
  // ▾ next to ▶ รัน: run right away with a saved setting, its test packets into the first box
  const quickRun = (p: RunPreset) => {
    if (!canRun()) return;
    const first = p.settings.from && p.settings.to ? [p.settings.from] : result?.entries ?? [];
    const ports: PortInput[] = first.flatMap((bid) => {
      const n = nodes.find((m) => m.id === bid);
      return n && n.type === "box" && n.data.inputs[0] ? [{ box: bid, port: n.data.inputs[0].id, lines: "", files: [], count: p.settings.perSet || 1 }] : [];
    }).slice(0, 1);
    if (!ports.length) { say("ผังนี้ไม่มีกล่องเริ่มต้น"); return; }
    say(`รันด้วย "${p.name}"`);
    startRun(ports, toSettings(p.settings));
  };

  const cancelRun = async () => {
    if (!runId || !window.confirm("ยกเลิกรอบนี้? ของที่ยังไม่ได้ทำจะถูกทิ้ง (ถ้าอยากเก็บไว้รันต่อทีหลัง ใช้ \"หยุดรับงานใหม่\" แทน)")) return;
    try { const r = await api.cancelRun(runId); say(`ยกเลิกแล้ว ตัดงานที่รออยู่ ${r.cancelled_jobs} งาน`); }
    catch (e) { say(`ยกเลิกไม่ได้: ${(e as Error).message}`); }
  };
  const stopRun = async (how: "finish" | "now") => {
    if (!runId) return;
    try {
      const r = await api.stopRun(runId, how);
      say(how === "now" ? `หยุดทันทีแล้ว · เก็บงานไว้ ${r.held + r.taken_back} งาน กดรันต่อได้` : `หยุดรับงานใหม่แล้ว · งานที่ทำอยู่ทำต่อจนจบ เก็บไว้ ${r.held} งาน`);
    } catch (e) { say(`หยุดไม่ได้: ${(e as Error).message}`); }
  };
  const resumeRun = async () => {
    if (!runId) return;
    try { const r = await api.resumeRun(runId); say(`รันต่อแล้ว ${r.resumed_jobs} งาน`); setRun((x) => (x ? { ...x, state: "running" } : x)); }
    catch (e) { say(`รันต่อไม่ได้: ${(e as Error).message}`); }
  };
  const closeRun = () => { writeRunId(null); setRunId(null); setIssuesOpen(true); setPulses({}); };

  const onlineWorkers = (workers?.workers ?? []).filter((w) => w.online && w.approved);
  const pendingWorkers = (workers?.workers ?? []).filter((w) => !w.approved);
  const onlineSlots = onlineWorkers.filter((w) => !w.paused).reduce((a, w) => a + w.slots, 0);

  // ---------- gates ----------
  const valveOpen = useCallback((gid: string) => {
    if (gid in valves) return valves[gid];
    const g = nodes.find((n) => n.id === gid);
    return g?.type === "gate" ? g.data.config.open !== false : true;
  }, [valves, nodes]);
  const setValve = useCallback(async (gid: string, open: boolean) => {
    try {
      const r = await api.setValve(name, gid, open);
      setValves((v) => ({ ...v, [gid]: open }));
      say(open ? `เปิดวาล์วแล้ว${r.released ? ` ปล่อยของที่ถือไว้ ${r.released} ชิ้น` : ""}` : "ปิดวาล์วแล้ว ของที่มาถึงจะถูกถือไว้");
    } catch (e) { say(`สั่งวาล์วไม่ได้: ${(e as Error).message}`); }
  }, [name, say]);
  const fireClock = async (gid: string) => {
    if (!result?.ok) { say("ผังยังมีจุดผิด แก้ก่อนทดสอบนาฬิกา"); return; }
    try {
      await api.save(name, flow);
      const r = await api.fireClock(name, gid, flow);
      writeRunId(r.run_id); setRunId(r.run_id); say("ยิงนาฬิกาแล้ว เริ่มรอบใหม่");
    } catch (e) { say(`ทดสอบนาฬิกาไม่ได้: ${(e as Error).message}`); }
  };
  const setSchedule = async (active: boolean) => {
    if (active && !result?.ok) { say("ผังยังมีจุดผิด แก้ก่อนเปิดใช้งานตามเวลา"); return; }
    try {
      if (active) await api.save(name, flow);
      setScheduleState(await api.setSchedule(name, active, active ? flow : undefined));
      say(active ? "เปิดใช้งานตามเวลาแล้ว Server จะเริ่มรอบให้เองตามนาฬิกา" : "หยุดทำงานตามเวลาแล้ว");
    } catch (e) { say(`ตั้งเวลาไม่ได้: ${(e as Error).message}`); }
  };
  const addGate = (kind: string) => {
    const { parentId, position } = placeFor();
    const g = { ...newGate(kind, position, parentId), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), g], edges);
  };

  // ---------- parts shelf (drag onto the canvas, or into a group) ----------
  const canvasRef = useRef<HTMLDivElement>(null);
  const overCanvas = useCallback((x: number, y: number) => {
    const r = canvasRef.current?.getBoundingClientRect();
    return !!r && x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  }, []);
  const clickPart = useCallback((kind: string) => {
    if (kind === "box") addBox(); else if (kind === "group") addGroup(); else addGate(kind);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges]);
  const dropPart = useCallback((kind: string, clientX: number, clientY: number) => {
    const p = rf.screenToFlowPosition({ x: clientX, y: clientY });
    // the deepest open group under the pointer becomes the parent
    let parent: AnvilNode | null = null;
    let parentDepth = -1;
    const byId = new Map(nodes.map((n) => [n.id, n]));
    for (const g of nodes) {
      if (g.type !== "group" || g.hidden || g.data.collapsed) continue;
      const abs = rf.getInternalNode(g.id)?.internals.positionAbsolute;
      if (!abs) continue;
      const { w, h } = nodeSize(g);
      if (p.x >= abs.x && p.x <= abs.x + w && p.y >= abs.y + GROUP_HEAD && p.y <= abs.y + h) {
        const d = depthOf(g.id, byId);
        if (d > parentDepth) { parent = g; parentDepth = d; }
      }
    }
    const base = parent ? rf.getInternalNode(parent.id)!.internals.positionAbsolute : { x: 0, y: 0 };
    const at = { x: p.x - base.x - 60, y: p.y - base.y - 20 };
    const pid = parent?.id;
    const made = kind === "box" ? newBox(at, pid) : kind === "group" ? newGroup(at, pid) : newGate(kind, at, pid);
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), { ...made, selected: true } as AnvilNode], edges);
    if (parent) say(`วาง${kind === "box" ? "กล่อง" : kind === "group" ? "กรุ๊ป" : "เกต"}ลงในกรุ๊ป "${parent.data.label}" แล้ว`);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges, rf]);

  // ---------- helpers ----------
  const replaceAll = useCallback((ns: AnvilNode[], es: AnvilEdge[]) => {
    setNodes(applyVisibility(sortByDepth(ns)));
    setEdges(es);
  }, [setNodes, setEdges]);

  const selectedNode = sel.nodes.length === 1 && sel.edges.length === 0 ? nodes.find((n) => n.id === sel.nodes[0]) ?? null : null;
  const selectedEdge = sel.edges.length === 1 && sel.nodes.length === 0 ? edges.find((e) => e.id === sel.edges[0]) ?? null : null;
  // phase 5: who works on the selected box / group now, and what a machine needs to take it
  const selectedCrew = live && selectedNode && selectedNode.type !== "gate" ? live.crew[selectedNode.id] : undefined;
  const machinesFocus = selectedNode && selectedNode.type !== "gate" ? {
    label: selectedNode.data.label,
    needs: selectedNode.type === "box" ? [...new Set([...(selectedNode.data.requires ?? []),
      ...(["agent", "agent-python"].includes(selectedNode.data.executor.type) ? [selectedNode.data.executor.provider ?? "codex"] : [])])] : [],
    crew: selectedCrew,
  } : null;

  const isValidConnection = useCallback((c: Connection | AnvilEdge) => {
    const p = connectionProblem(c, nodes, edges);
    lastProblem.current = p;
    return p === null;
  }, [nodes, edges]);

  const onConnect = useCallback((c: Connection) => {
    const p = connectionProblem(c, nodes, edges);
    if (p) { say(p); return; }
    setEdges((es) => addEdge({ ...c, id: uid("e"), data: { maxHops: null } }, es));
  }, [nodes, edges, setEdges, say]);

  const onConnectEnd = useCallback(() => {
    if (lastProblem.current) say(lastProblem.current);
    lastProblem.current = null;
  }, [say]);

  // ---------- actions ----------
  const placeFor = useCallback((): { parentId?: string; position: { x: number; y: number } } => {
    if (selectedNode?.type === "group" && !selectedNode.data.collapsed) {
      const inside = nodes.filter((n) => n.parentId === selectedNode.id).length;
      return { parentId: selectedNode.id, position: { x: 60 + (inside % 3) * 30, y: GROUP_HEAD + 30 + (inside % 5) * 30 } };
    }
    const el = document.querySelector(".react-flow");
    const r = el?.getBoundingClientRect();
    const p = rf.screenToFlowPosition({ x: (r?.left ?? 0) + (r?.width ?? 800) / 2, y: (r?.top ?? 0) + (r?.height ?? 600) / 2 });
    // top-level boxes must not land on top of a group, or they look like they are inside it
    const rects = nodes.filter((n) => !n.parentId && !n.hidden).map((n) => {
      const i = rf.getInternalNode(n.id);
      const s = nodeSize(n);
      return { x: i?.internals.positionAbsolute.x ?? n.position.x, y: i?.internals.positionAbsolute.y ?? n.position.y, w: s.w, h: s.h };
    });
    let pos = { x: p.x - 105, y: p.y - 45 };
    for (let k = 0; k < 40; k++) {
      const hit = rects.find((q) => pos.x < q.x + q.w + 20 && pos.x + 230 > q.x && pos.y < q.y + q.h + 20 && pos.y + 110 > q.y);
      if (!hit) break;
      pos = { x: pos.x, y: hit.y + hit.h + 40 };
    }
    return { position: pos };
  }, [selectedNode, nodes, rf]);

  const addBox = () => {
    const { parentId, position } = placeFor();
    const b = { ...newBox(position, parentId), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), b], edges);
  };
  const addGroup = () => {
    const { parentId, position } = placeFor();
    const g = { ...newGroup(position, parentId), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), g], edges);
  };
  const doGroup = () => {
    const r = groupSelection(nodes, edges, sel.nodes);
    if ("error" in r) { say(r.error); return; }
    replaceAll(r.nodes, r.edges);
    say("จับกรุ๊ปแล้ว ท่อที่ข้ามขอบถูกต่อผ่านพอร์ตของกรุ๊ปให้อัตโนมัติ");
  };
  const doUngroup = (gid?: string) => {
    const id = gid ?? (selectedNode?.type === "group" ? selectedNode.id : null);
    if (!id) { say("เลือกกรุ๊ปที่จะแยกก่อน"); return; }
    const g = nodes.find((n) => n.id === id);
    if (g?.type === "group" && g.data.collapsed) { say("ขยายกรุ๊ปก่อนแยก"); return; }
    const r = ungroup(nodes, edges, id);
    replaceAll(r.nodes, r.edges);
  };
  const deleteNode = (id: string) => {
    const gone = new Set([id, ...descendants(id, nodes)]);
    replaceAll(nodes.filter((n) => !gone.has(n.id)), edges.filter((e) => !gone.has(e.source) && !gone.has(e.target)));
  };
  const onNodesDelete = useCallback((deleted: AnvilNode[]) => {
    // removing a group also removes everything inside it
    setNodes((ns) => {
      const gone = new Set<string>();
      for (const d of deleted) { gone.add(d.id); descendants(d.id, ns).forEach((x) => gone.add(x)); }
      setEdges((es) => es.filter((e) => !gone.has(e.source) && !gone.has(e.target)));
      return ns.filter((n) => !gone.has(n.id));
    });
  }, [setNodes, setEdges]);

  const toggleCollapse = useCallback((gid: string) => {
    setNodes((ns) => applyVisibility(ns.map((n) => {
      if (n.id !== gid || n.type !== "group") return n;
      if (!n.data.collapsed) {
        const size = nodeSize(n);
        return { ...n, width: COLLAPSED_W, height: groupPortsHeight(n.data), data: { ...n.data, collapsed: true, expanded: size } };
      }
      const size = n.data.expanded ?? { w: 420, h: 260 };
      return { ...n, width: size.w, height: size.h, data: { ...n.data, collapsed: false } };
    })));
    window.setTimeout(() => updateInternals(gid), 0);
  }, [setNodes, updateInternals]);

  const countInside = useCallback((gid: string) =>
    [...descendants(gid, nodes)].filter((id) => nodes.find((n) => n.id === id)?.type === "box").length, [nodes]);

  const onNodeData = (id: string, patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData>) => {
    // a box's work settings are its Agent's settings: change the Agent (every box holding it follows)
    const box = nodes.find((n) => n.id === id);
    const agentId = box?.type === "box" ? box.data.executor.agent?.id : undefined;
    if (agentId && "executor" in patch && patch.executor) {
      const { executor, ...rest } = patch as Partial<BoxData>;
      library.updateFromBox(agentId, executor!);
      if (!Object.keys(rest).length) return;
      patch = rest;
    }
    setNodes((ns) => ns.map((n) => {
      if (n.id !== id) return n;
      const next = { ...n, data: { ...n.data, ...patch } } as AnvilNode;
      if (next.type === "group" && next.data.collapsed) next.height = groupPortsHeight(next.data);
      else if (next.type === "group") next.height = Math.max(nodeSize(next).h, groupPortsHeight(next.data) + 40);
      return next;
    }));
    window.setTimeout(() => updateInternals(id), 0);
  };
  const onExecutor = useCallback((id: string, fn: (ex: Executor) => Executor) => {
    const box = nodesRef.current.find((n) => n.id === id);
    const agentId = box?.type === "box" ? box.data.executor.agent?.id : undefined;
    if (box?.type === "box" && agentId) { libraryRef.current.updateFromBox(agentId, fn(box.data.executor)); return; }
    setNodes((ns) => ns.map((n) => (n.id === id && n.type === "box" ? { ...n, data: { ...n.data, executor: fn(n.data.executor) } } : n)));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [setNodes]);
  // control panels can only be changed while this flow is not running (phase 4, decision 8.1)
  const panelLock = run && run.name === name && (run.state === "running" || run.state === "waiting")
    ? "ผังนี้กำลังรันอยู่ ปรับได้เมื่อรอบจบหรือกดยกเลิกรอบ"
    : schedule?.active ? "ผังนี้เปิดใช้งานตามเวลา (Timer) อยู่ ปิดการทำงานตามเวลาก่อนจึงปรับได้" : null;
  const onRemovePort = (id: string, portId: string) => {
    setEdges((es) => removePortEdges(es, id, portId));
    setNodes((ns) => ns.map((n) => n.id !== id ? n : ({ ...n, data: { ...n.data,
      inputs: n.data.inputs.filter((p) => p.id !== portId), outputs: n.data.outputs.filter((p) => p.id !== portId) } } as AnvilNode)));
    window.setTimeout(() => updateInternals(id), 0);
  };
  /** "ใช้ผลนี้เป็นตัวอย่าง" on the results page: the result file becomes an example file of the box
   *  that made it, in the flow that is open now (save the flow to keep it) */
  const agentBox = (id: string) => {
    const n = nodes.find((m) => m.id === id);
    return n?.type === "box" && (n.data.executor.type === "agent" || n.data.executor.type === "agent-python") ? n : null;
  };
  const addAsExample = async (boxId: string, item: FileRef): Promise<string> => {
    const n = agentBox(boxId);
    if (!n || n.type !== "box") return "กล่องนี้ไม่ได้แปะ Agent ในผังที่เปิดอยู่";
    const ref = await api.toExample(item);
    const list = n.data.executor.examples ?? [];
    if (list.some((e) => e.sha256 === ref.sha256)) return `มีไฟล์นี้ในตัวอย่างของ ${n.data.label} อยู่แล้ว`;
    // same name, other content: keep both (ชื่อ-2.md)
    let name = ref.name;
    const dot = name.lastIndexOf(".");
    for (let k = 2; list.some((e) => e.name.toLowerCase() === name.toLowerCase()); k++)
      name = `${ref.name.slice(0, dot)}-${k}${ref.name.slice(dot)}`;
    onNodeData(n.id, { executor: { ...n.data.executor, examples: [...list, { ...ref, name }] } });
    say(`เพิ่ม ${name} เป็นไฟล์ตัวอย่างของ ${n.data.label} แล้ว กดบันทึกผังเพื่อเก็บไว้`);
    return `✓ เพิ่มเป็นตัวอย่างของ ${n.data.label} แล้ว (${name}) กดบันทึกผัง`;
  };
  const onEdgeData = (id: string, maxHops: number | null) =>
    setEdges((es) => es.map((e) => (e.id === id ? { ...e, data: { ...e.data, maxHops } } : e)));

  const focusOn = (nodeId: string | null, edgeId: string | null) => {
    const target = nodeId ?? (edgeId ? edges.find((e) => e.id === edgeId)?.source : null);
    if (!target) return;
    const n = rf.getInternalNode(target);
    if (!n) { say("สิ่งนี้อยู่ในกรุ๊ปที่ยุบไว้"); return; }
    const { x, y } = n.internals.positionAbsolute;
    rf.setCenter(x + (n.measured.width ?? 200) / 2, y + (n.measured.height ?? 100) / 2, { zoom: 1.1, duration: 400 });
    setNodes((ns) => ns.map((m) => ({ ...m, selected: m.id === nodeId })));
    setEdges((es) => es.map((e) => ({ ...e, selected: e.id === edgeId })));
  };

  // ---------- files ----------
  const save = async () => {
    try { const r = await api.save(name, flow); library.refresh(); say(r.ok ? `บันทึก "${name}" แล้ว` : `บันทึก "${name}" แล้ว (ยังมีจุดผิดที่ต้องแก้)`); }
    catch (e) { say(`บันทึกไม่สำเร็จ: ${(e as Error).message}`); }
  };
  const openList = async () => {
    try { setSavedList(await api.list()); } catch (e) { say(`เปิดรายการไม่ได้: ${(e as Error).message}`); }
  };
  const openFlow = async (n: string) => {
    try {
      const f = await api.load(n);
      const r = fromFlow(f);
      setName(n); replaceAll(r.nodes, r.edges); setSavedList(null); setLoadSeq((k) => k + 1);
      if (migrationNote(r)) say(migrationNote(r));
      window.setTimeout(() => rf.fitView({ padding: 0.15 }), 50);
    } catch (e) { say(`เปิดไม่สำเร็จ: ${(e as Error).message}`); }
  };
  const loadFlowObject = (f: Flow, n: string) => {
    if (f?.schema !== "anvil-flow/1") { say("ไฟล์นี้ไม่ใช่ผัง ANVIL"); return; }
    const r = fromFlow(f); setName(n); replaceAll(r.nodes, r.edges); setLoadSeq((k) => k + 1);
    if (migrationNote(r)) say(migrationNote(r));
    window.setTimeout(() => rf.fitView({ padding: 0.15 }), 50);
  };
  const exportJson = () => {
    const blob = new Blob([JSON.stringify(flow, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob); a.download = `${name || "flow"}.anvil.json`; a.click();
    URL.revokeObjectURL(a.href);
  };
  const importJson = (file: File) => {
    file.text().then((t) => loadFlowObject(JSON.parse(t), file.name.replace(/\.anvil\.json$|\.json$/i, ""))).catch(() => say("อ่านไฟล์ไม่ได้"));
  };
  const newFlow = () => {
    if (!window.confirm("เริ่มผังใหม่? ผังที่ยังไม่บันทึกจะหายไป")) return;
    setName("ผังใหม่"); replaceAll([], []); setLoadSeq((k) => k + 1);
  };

  const counts = useMemo(() => ({
    boxes: nodes.filter((n) => n.type === "box").length,
    groups: nodes.filter((n) => n.type === "group").length,
    routes: Object.values(result?.routes ?? {}).reduce((a, r) => a + r.length, 0),
  }), [nodes, result]);
  const issues = result?.issues ?? [];
  const errors = issues.filter((i) => i.level === "error").length;
  const warnings = issues.filter((i) => i.level === "warning").length;
  const label = (id: string) => result?.boxes[id]?.label ?? nodes.find((n) => n.id === id)?.data.label ?? id;
  const portLabel = (key: string) => {
    const [nid, pid] = key.split(":");
    const n = nodes.find((m) => m.id === nid);
    const p = n && [...n.data.inputs, ...n.data.outputs].find((q) => q.id === pid);
    return `${label(nid)} · ${p?.name ?? pid}`;
  };

  return (
    <EditorContext.Provider value={{ toggleCollapse, countInside, live, valveOpen, setValve, startAgentDrag }}>
      <div className="app">
        <header className="toolbar">
          <div className="brand">ANVIL</div>
          <input className="flow-name" value={name} onChange={(e) => setName(e.target.value)} title="ชื่อผัง" />
          <div className="sep" />
          <button onClick={doGroup} disabled={sel.nodes.length === 0}>จับกรุ๊ป</button>
          <button onClick={() => doUngroup()} disabled={selectedNode?.type !== "group"}>แยกกรุ๊ป</button>
          <div className="sep" />
          {/* phase 5: the file buttons in one menu; บันทึก stays outside because it is used all the time */}
          <Menu button={(open, toggle) => <button className={open ? "on" : ""} onClick={toggle}>ไฟล์ ▾</button>} items={[
            { label: "ใหม่", onClick: newFlow },
            { label: "เปิด…", onClick: openList },
            "sep",
            { label: "นำเข้า JSON…", onClick: () => fileInput.current?.click() },
            { label: "ส่งออก JSON", onClick: exportJson },
          ]} />
          <button className="primary" onClick={save}>บันทึก</button>
          <input ref={fileInput} type="file" accept=".json" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) importJson(f); e.target.value = ""; }} />
          <div className="sep" />
          <span className="split">
            <button className="run-btn" onClick={openRun} title="บันทึก เผยแพร่ แล้วเริ่มรันผังนี้">▶ รัน</button>
            <Menu title="รันด้วยแบบการรันที่บันทึกไว้" button={(_o, toggle) => <button className="run-btn caret" onClick={toggle}>▾</button>} items={[
              { title: presets.length ? "รันเลยด้วยแบบที่บันทึกไว้" : "ยังไม่มีแบบการรันที่บันทึกไว้" },
              ...presets.map((p) => ({ label: `▶ ${p.name}`, onClick: () => quickRun(p) })),
              "sep",
              { label: "ตั้งค่าเอง…", hint: "เปิดหน้าต่างรัน", onClick: openRun },
            ]} />
          </span>
          <div className="grow" />
          {/* phase 5: one status button instead of the Worker chip, the local-worker link and the Server chip */}
          <button className={`status-btn ${server !== "online" ? "bad" : onlineWorkers.length ? "" : "warn"}`}
            onClick={() => { setPanels({ right: true }); setSideTab("mac"); }}
            title={onlineWorkers.map((w) => `${w.name}: ทำอยู่ ${w.busy}/${w.slots}`).join("\n") || "ยังไม่มีเครื่องออนไลน์"}>
            <span className={`sv ${server}`}>{server === "online" ? "Server" : server === "offline" ? "Server ต่อไม่ได้" : "กำลังเชื่อม…"}</span>
            <span className="bar-sep" />
            {onlineWorkers.length ? `🖥 ${onlineWorkers.length} เครื่อง · ${onlineSlots} ช่องงาน` : "ยังไม่มีเครื่องรับงาน"}
            {pendingWorkers.length > 0 && <span className="pend-dot">{pendingWorkers.length} รออนุมัติ</span>}
          </button>
        </header>

        <div className="main" style={{ gridTemplateColumns: `${leftOpen ? 172 : 52}px minmax(0, 1fr) ${rightOpen ? 320 : 30}px` }}>
          <Palette onDrop={dropPart} onClick={clickPart} overCanvas={overCanvas}
            collapsed={!leftOpen} onToggle={() => setPanels({ left: !leftOpen })}>
            <AgentShelf library={library} flowName={name} onGrab={grabFromShelf} onEdit={setEditAgent} />
          </Palette>
          <div className="canvas" ref={canvasRef}>
            <ReactFlow<AnvilNode, AnvilEdge>
              nodes={displayNodes}
              edges={displayEdges}
              nodeTypes={nodeTypes}
              edgeTypes={edgeTypes}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onConnectEnd={onConnectEnd}
              onNodesDelete={onNodesDelete}
              isValidConnection={isValidConnection}
              defaultEdgeOptions={{ markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16 } }}
              deleteKeyCode={["Delete", "Backspace"]}
              multiSelectionKeyCode={["Control", "Meta"]}
              selectionKeyCode="Shift"
              elevateNodesOnSelect={false}
              connectionRadius={28}
              fitView
              fitViewOptions={{ padding: 0.15 }}
              minZoom={0.05}
            >
              <Background variant={BackgroundVariant.Dots} gap={18} size={1} />
              <MiniMap pannable zoomable nodeStrokeWidth={2} />
              <Controls />
            </ReactFlow>
            {toast && <div className="toast">{toast}</div>}
            <button className="help-btn" onClick={() => setLegendOpen((o) => !o)}>? อ่านภาพตอนรัน</button>
            {legendOpen && (
              <div className="legend" onClick={() => setLegendOpen(false)}>
                <div className="lg-row"><b>อ่านภาพตอนรัน</b><span className="grow" /><button className="link small">ปิด</button></div>
                <div className="lg-row"><span className="crew inline"><span className="dots"><i style={{ background: "#168a7a" }} /><i style={{ background: "#3557c4" }} /></span><b>2</b><span className="s">⚡<b>3</b></span></span>
                  ป้ายบนกล่อง: กี่เครื่อง (จุดสี = เครื่องไหน) และกี่ session ที่ทำพร้อมกันอยู่</div>
                <div className="lg-row"><span className="slot" style={{ ["--c" as string]: "#3557c4" }}><span className="f" style={{ width: "55%" }} /></span>
                  ① กำลังทำ: 1 แถบ = 1 session สีของเครื่องที่ทำ แถบเต็มเมื่อใกล้เวลาเฉลี่ยของกล่อง</div>
                <div className="lg-row"><span className="slot done" /> ② ทำเสร็จ: ขึ้น ✓ เขียว</div>
                <div className="lg-row"><span className="lg-dot" /> ③ ไหลไปกล่องถัดไป: จุดวิ่งตามท่อ สีเดียวกับเครื่องที่ทำ</div>
                <div className="lg-row muted">สีของแต่ละเครื่องดูได้ในแท็บ "เครื่อง" ทางขวา</div>
              </div>
            )}
            {agentDrag?.moved && (
              <div className={`drag-ghost agent-ghost${agentDrag.over ? " ok" : ""}`} style={{ left: agentDrag.x + 12, top: agentDrag.y + 8 }}>
                {agentDrag.label}{agentDrag.over ? " · ปล่อยเพื่อแปะ" : agentDrag.fromBox ? " · ปล่อยนอกกล่อง = คืนเข้าคลัง" : " · ปล่อยบนกล่องงาน"}
              </div>
            )}
            {editAgent && <AgentEditor id={editAgent} library={library} lock={panelLock} onClose={() => setEditAgent(null)} />}
          </div>
          {rightOpen ? (
            <aside className="side">
              <div className="panel-head side-head side-tabs">
                <button className="icon-btn panel-toggle" onClick={() => setPanels({ right: false })}
                  title="หุบแผงขวา" aria-label="หุบแผงขวา">»</button>
                <button className={`tab${sideTab === "set" ? " on" : ""}`} onClick={() => setSideTab("set")}>ตั้งค่า</button>
                <button className={`tab${sideTab === "mac" ? " on" : ""}`} onClick={() => setSideTab("mac")}>
                  เครื่อง{pendingWorkers.length > 0 && <span className="tdot" title="เครื่องรออนุมัติ">{pendingWorkers.length}</span>}</button>
              </div>
              {sideTab === "set" ? <>
                {selectedCrew && (
                  <div className="runnow">ตอนรัน: {selectedCrew.sessions.length
                    ? <><b>{selectedCrew.machines.length}</b> เครื่อง ทำพร้อมกัน <b>{selectedCrew.sessions.length}</b> session</> : "ไม่มีเครื่องทำกล่องนี้อยู่"}
                    {" · "}<button className="link small" onClick={() => setSideTab("mac")}>ดูในแท็บเครื่อง</button></div>
                )}
                <Inspector nodes={nodes} node={selectedNode} edge={selectedEdge}
                  gateActions={{ valveOpen, setValve, fireClock, schedule, setSchedule }}
                  onNodeData={onNodeData} onRemovePort={onRemovePort} onEdgeData={onEdgeData}
                  onDeleteEdge={(id) => setEdges((es) => es.filter((e) => e.id !== id))}
                  onDeleteNode={deleteNode} onUngroup={(id) => doUngroup(id)}
                  onExecutor={onExecutor} panelLock={panelLock} library={library} />
              </> : (
                <MachinesPane workers={workers} server={server === "unknown" ? "checking" : server} live={run?.live} colors={colors}
                  boxLabel={label} focus={machinesFocus} say={say} onChanged={refreshWorkers}
                  onLocal={(a) => (a === "start" ? startLocalWorker() : stopLocalWorker())} />
              )}
            </aside>
          ) : (
            <button className="side-strip" onClick={() => setPanels({ right: true })} title="ขยายแผงขวา">
              <span className="strip-arrow">«</span>
              <span className="strip-text">ตั้งค่า · เครื่อง{pendingWorkers.length ? ` · ${pendingWorkers.length} รออนุมัติ` : ""}{selectedNode || selectedEdge ? " · มีสิ่งที่เลือก" : ""}</span>
            </button>
          )}
        </div>

        {run && <RunPanel run={run} portLabel={portLabel} boxLabel={label} onCancel={cancelRun} onClose={closeRun}
          onStop={stopRun} onResume={resumeRun}
          useAsExample={addAsExample} canTakeExamples={(b) => !!agentBox(b)}
          statsMode={statsMode} setStatsMode={setStatsMode} flowRuns={flowStats?.runs ?? null} />}

        {runOpen && result && (
          <RunDialog entries={result.entries} nodes={nodes} workers={workers} colors={colors} busy={runBusy}
            presets={presets} onSavePreset={savePreset} onDeletePreset={deletePreset}
            onStart={startRun} onStartLocalWorker={startLocalWorker} onClose={() => setRunOpen(false)} />
        )}

        <footer className={`issues${issuesOpen ? "" : " min"}`}>
          <div className="issues-head">
            <b>ตรวจผัง</b>
            <span>กล่อง {counts.boxes} · กรุ๊ป {counts.groups} · ท่อ {edges.length} · เส้นทางจริงหลังคลี่กรุ๊ป {counts.routes}</span>
            <span className={errors ? "lv-error" : "lv-ok"}>{errors ? `ผิด ${errors}` : "ไม่มีจุดผิด"}</span>
            {warnings > 0 && <span className="lv-warning">เตือน {warnings}</span>}
            {result && <span className="muted">จุดเริ่ม: {result.entries.map(label).join(", ") || "—"} · ปลายทาง: {result.sinks.map(portLabel).join(", ") || "—"}</span>}
            <span className="grow" />
            {(issues.length > 0 || server === "offline") && (
              <button className="link small" onClick={() => setIssuesOpen((o) => !o)}>{issuesOpen ? "▾ ย่อ" : "▸ แสดงรายการ"}</button>
            )}
          </div>
          <div className="issues-list">
            {server === "offline" && <div className="issue lv-error">ต่อ Server ไม่ได้ เปิด Server ก่อน (ดู README) ระหว่างนี้แก้ผังได้ตามปกติ</div>}
            {issues.map((i, k) => (
              <button key={k} className={`issue lv-${i.level}`} onClick={() => focusOn(i.node, i.edge)}>
                <span className="lv">{i.level === "error" ? "ผิด" : i.level === "warning" ? "เตือน" : "ข้อมูล"}</span> {i.message}
              </button>
            ))}
          </div>
        </footer>

        {savedList && (
          <div className="modal-back" onClick={() => setSavedList(null)}>
            <div className="modal" onClick={(e) => e.stopPropagation()}>
              <h3>เปิดผังที่บันทึกไว้</h3>
              {savedList.length === 0 && <div className="muted">ยังไม่มีผังที่บันทึก</div>}
              {savedList.map((f) => (
                <button key={f.name} className="list-item" onClick={() => openFlow(f.name)}>
                  <b>{f.name}</b><span className="muted small">{new Date(f.updated_at).toLocaleString("th-TH")}</span>
                </button>
              ))}
              <div className="row-btns">
                <button onClick={() => { loadFlowObject(demoFlow(), "ตัวอย่าง"); setSavedList(null); }}>เปิดผังตัวอย่าง</button>
                <button onClick={() => setSavedList(null)}>ปิด</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </EditorContext.Provider>
  );
}

export default function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}
