import {
  Background, BackgroundVariant, Controls, MarkerType, MiniMap, ReactFlow, ReactFlowProvider,
  addEdge, useEdgesState, useNodesState, useReactFlow, useStoreApi, useUpdateNodeInternals,
  type Connection, type NodeChange,
} from "@xyflow/react";
import { ClaimListDialog } from "./ClaimGate";  // already loaded with the side panel (Inspector)
import "@xyflow/react/dist/style.css";
import { Profiler, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { onCanvasRender, perfHooks } from "./perfClock";
import FarView from "./farView";
import BoxNode from "./BoxNode";
import MeasureFix from "./MeasureFix";
import SnapGuides from "./SnapGuides";
import { keepOffPorts, sameGuides, snapDrag, type Guide } from "./snap";
import GateNode from "./GateNode";
import GroupNode, { GROUP_DRAG } from "./GroupNode";
import StickerNode from "./StickerNode";
import Inspector from "./Inspector";
import Palette from "./Palette";
import { groupBoxes, groupEntries, toSettings, type PortInput } from "./runSettings";
import { aiBody, aiLabel, keptPick, RUN_AI_PICK } from "./AiPick";
import { later, warm } from "./later";
import Toast, { sayToast } from "./Toast";
import RunLegend from "./RunLegend";
import RunPanel from "./RunPanel";
import WorkFinder from "./WorkFinder";
import IssueList from "./IssueList";
import FlowEdge from "./FlowEdge";
import { beltPipes } from "./belt";
import Menu, { type MenuItem } from "./Menu";
import { colorMap, colorOf, crewOf, type Crew } from "./machines";
import { openRoutes, routesSaved, routesWritable } from "./route";
import { ALL, api, canEdit, ChangedOutside, projectsApi, runnable, sitting, type BoxStats, type FolderStamp, type RunInput, type RunPreset, type NoteDoc, type ProjectGroup, type ProjectRow, type RunSettings, type RunStatus, type SavedRun, type StockBox, type WorkersState, type BoardPulse, type PulsePart, type ServerRun, type ChatMoney } from "./api";
import { CreateProject, OpenFolder, ProjectsHome } from "./projects/Projects";
import GroupsDialog from "./projects/GroupsDialog";
import { EditorContext, editorStore, PulseContext, pulseStore, sumCounts, useSteadyApi, useSteadyProps, type LiveView, type Pulses } from "./context";
import { demoFlow } from "./demo";
import {
  COLLAPSED_W, GROUP_HEAD, applyVisibility, connectionProblem, depthOf, descendants, fromFlow, migrationNote,
  ZONE_TOP, arrangeNodes, asStore, fitGroupInside, groupPortsHeight, groupSelection, groupSides, placeInGroup, groupUnder, lyingOn, moveIntoGroup, newBox, newGate, newGroup, newSticker, copyBoard, pasteBoard, clipCountText, BOARD_CLIP, type ClipNote, nodeSize, stickerInfo, stickerOfKind, parseHandle, removePortEdges, sortByDepth, toFlow, ungroup, uid,
} from "./model";
import type { AnvilEdge, AnvilNode, BoxData, CompileResult, Executor, FileRef, Flow, GateData, GroupData, NoteRef, StickerData, StickerMark } from "./types";
import AgentDrawer from "./agents/AgentShelf";
import ProjectsTab from "./ProjectsTab";
import NotesTab, { NoteDialog } from "./NotesTab";
import type { SideTab } from "./Palette";
import { same, useUndo } from "./undo";
import { KIND_ICON, forCheck, isKind, useAgentLibrary } from "./agents/useLibrary";
import type { GoingRun, LibAgentInfo, PieceAt, Pick } from "./api";
import { bakGate } from "./bak";
import { TEAM } from "./team/mode";
import TeamHome, { openTeamFlow } from "./team/TeamHome";
import { NoticePopup } from "./Notice";
import { loadMember, useTeamLink, viewKeyInLink, wakeMachine } from "./team/member";
import MachineUpdate from "./team/MachineUpdate";
import { useLive } from "./live";
import HoldBrand from "./park/HoldBrand";
import { litAround } from "./focus";
import { every, ifNew, useCalmKey } from "./poll";
import { alsoRunsOf, closedRuns, followRun, forgetRun, goingState, keepAlsoRuns, keepRunOf, markClosed, mergeRuns, readRunId, runOf, writeRunId } from "./runMemory";

// fetched the first time they are opened, or once the page has settled (later.tsx, phase 7 item 97)
const RunDialog = later(() => import("./RunDialog"));
const MachinesPane = later(() => import("./MachinesPane"));
const StockDialog = later(() => import("./StockDialog"));
const BoxStatsDialog = later(() => import("./BoxStatsDialog"));
const EditHistory = later(() => import("./share/EditHistory"));
const SaveSlots = later(() => import("./share/SaveSlots"));

const nodeTypes = { box: BoxNode, group: GroupNode, gate: GateNode, sticker: StickerNode };
// what the canvas is given that never changes: made once, so React Flow and its mini map are not set up again at every
// redraw of the page (phase 7 item 97: the map's colour functions, made anew each time, redrew every box on it)
const EDGE_OPTIONS = { markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16 } };
const FIT_OPTIONS = { padding: 0.15 };
const DELETE_KEYS = ["Delete", "Backspace"];
const MULTI_KEYS = ["Control", "Meta"];
const mapColor = (n: AnvilNode) => (n.type === "group" ? "rgba(225, 222, 212, 0.55)" : n.type === "gate" ? "#8a8f98"
  : n.type === "sticker" ? n.data.color ?? stickerInfo(n.data.mark).color : "#4f6fae");
const mapStroke = (n: AnvilNode) => (n.type === "group" ? "#9a958a" : "transparent");
// every pipe: the usual bezier, plus dots running along it while a run is watched (phase 5 D)
const edgeTypes = { default: FlowEdge };
const LOCAL_KEY = "anvil.draft.v1";
/** a run moving on asks again for the flow's stats / the work at the boxes at most this often, ms (phase 7 item 147) */
const STATS_EVERY = 10_000;
const NO_GOING: GoingRun[] = [];
const STOCK_EVERY = 5_000;
/** team web: the run was started and the member's receiving machine is being opened (anvil-worker://) */
const WAKING_NOTE = " · กำลังเปิดเครื่องรับงานของคุณ (ถ้าเบราว์เซอร์ถาม ให้กด \"เปิด\") ถ้าไม่ขึ้นใน 1 นาที กด ติดตั้งใหม่ ที่หน้าแรกครั้งเดียว";

/** the work on the canvas, kept in this browser between visits: project = the project it belongs to,
 *  dirty = it had changes not saved into the folder yet */
type Draft = { name: string; flow: Flow; project?: string | null; dirty?: boolean };
// The boxes' AGENTS.md are kept under a key of their own (phase 7 item 179, owner 19 Nov 2026: "ทำให้มันลื่น"): the
// draft is written 0.4 s after every change, and "Part 2 หาข่าว" as one text was 7.7 MB, about 75 ms of a frozen page
// each time. Now the flow without them is written each time (0.2 MB) and the texts only when one of them changed.
// The flow's `texts` names the stamp of the texts it goes with: another stamp = not this draft's texts, and the
// draft is not used at all (a box is never given back without its AGENTS.md). A draft from before has no `texts`.
const TEXTS_KEY = "anvil.draft.texts.v1";
type DraftTexts = { stamp: string; texts: Record<string, string> };
/** what the two keys held when last read or written here (each read was a parse of up to 7.7 MB, four at a page load) */
let draftSeen: { raw: string; draft: Draft | null } | null = null;
let textsSeen: { raw: string; t: DraftTexts | null } | null = null;
function readTexts(): DraftTexts | null {
  const raw = localStorage.getItem(TEXTS_KEY);
  if (!raw) return null;
  if (textsSeen?.raw !== raw) {
    let t: DraftTexts | null = null;
    try { const j = JSON.parse(raw); if (typeof j?.stamp === "string" && j.texts && typeof j.texts === "object") t = j; } catch { /* broken */ }
    textsSeen = { raw, t };
  }
  return textsSeen.t;
}
function readDraft(): Draft | null {
  try {
    const raw = localStorage.getItem(LOCAL_KEY);
    if (!raw) return null;
    if (draftSeen?.raw === raw) return draftSeen.draft;
    const { texts: stamp, ...j } = JSON.parse(raw) ?? {};
    let draft: Draft | null = null;
    if (j?.flow?.schema === "anvil-flow/1") {
      draft = { ...j, name: j.name || "ไม่มีชื่อ" } as Draft;
      if (typeof stamp === "string") {
        const t = readTexts();
        draft = t && t.stamp === stamp ? { ...draft, flow: { ...draft.flow, nodes: draft.flow.nodes.map((n) =>
          n.executor && Object.prototype.hasOwnProperty.call(t.texts, n.id) ? { ...n, executor: { ...n.executor, agents_md: t.texts[n.id] } } : n) } } : null;
      }
    }
    draftSeen = { raw, draft };
    return draft;
  } catch { /* storage may be unavailable */ }
  return null;
}
function writeDraft(d: Draft) {
  try {
    const texts: Record<string, string> = {};
    const nodes = d.flow.nodes.map((n) => {
      const md = n.executor?.agents_md;
      if (typeof md !== "string" || !md) return n;
      texts[n.id] = md;
      return { ...n, executor: { ...n.executor!, agents_md: "" } }; // its place kept (the order of the folder's file)
    });
    const ids = Object.keys(texts);
    let stamp: string | null = null;
    if (ids.length) {
      const had = readTexts();
      const same = had && Object.keys(had.texts).length === ids.length && ids.every((id) => had.texts[id] === texts[id]);
      if (same) stamp = had.stamp;
      else {
        const t: DraftTexts = { stamp: `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 8)}`, texts };
        const raw = JSON.stringify(t);
        localStorage.setItem(TEXTS_KEY, raw); // refused (full): the draft kept before stays, whole, as it was
        textsSeen = { raw, t };
        stamp = t.stamp;
      }
    }
    const raw = JSON.stringify({ ...d, flow: { ...d.flow, nodes }, ...(stamp ? { texts: stamp } : {}) });
    localStorage.setItem(LOCAL_KEY, raw);
    draftSeen = { raw, draft: d };
  } catch { /* storage full or unavailable */ }
}
function loadInitial(): { name: string; flow: Flow; project?: string | null } {
  return readDraft() ?? { name: "ตัวอย่าง", flow: demoFlow() };
}
/** the flow as text with keys in order (and without its name), to tell "changed since saved" */
function stableKey(flow: Flow): string {
  const { name: _n, ...rest } = flow;
  return canon(rest);
}
function canon(value: unknown): string {
  const walk = (v: unknown): unknown => {
    if (Array.isArray(v)) return v.map(walk);
    if (v && typeof v === "object") {
      const o: Record<string, unknown> = {};
      for (const k of Object.keys(v as object).sort()) {
        const x = (v as Record<string, unknown>)[k];
        if (x !== undefined) o[k] = walk(x);
      }
      return o;
    }
    return v;
  };
  return JSON.stringify(walk(value ?? null));
}
/** the work kept in this browser differs from what is saved (a draft from before folders counts for its name) */
function draftDiffers(n: string, saved: Flow, isProject: boolean): boolean {
  const d = readDraft();
  if (!d || d.name !== n) return false;
  if (isProject ? !(d.project === n || d.project == null) : !!d.project) return false;
  if (d.project === n && d.dirty === false) return false;
  // another flow that only had the same name (e.g. an old flow replaced by a new one): not its draft
  const ids = new Set(saved.nodes.map((x) => x.id));
  const shared = d.flow.nodes.filter((x) => ids.has(x.id)).length;
  if (saved.nodes.length && shared * 2 < Math.max(saved.nodes.length, d.flow.nodes.length)) return false;
  return stableKey(toFlow(n, fromFlow(d.flow).nodes, fromFlow(d.flow).edges)) !== stableKey(saved);
}
/** the files that differ between two fingerprints, as the user sees them in the folder */
function changedFiles(a: Record<string, string>, b: Record<string, string>): string[] {
  const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
  return [...keys].filter((k) => a[k] !== b[k]).map((k) => k.replace(/^กล่อง\//, "").replace(/\//g, "\\"));
}
/** a box's parts as people call them (the "งานชนกัน" window) */
const FIELD_WORDS: Record<string, string> = { label: "ชื่อ", x: "ตำแหน่ง", y: "ตำแหน่ง", parent: "กรุ๊ปที่อยู่", inputs: "พอร์ต", outputs: "พอร์ต", executor: "งานของกล่อง", gate: "ค่าของเกต", w: "ขนาด", h: "ขนาด", collapsed: "ยุบ/ขยาย" };
type Proj = { name: string; path: string; stamp: string; files: Record<string, string> };
type Screen = null | { k: "home" } | { k: "groups"; back?: "home" } | { k: "create"; root?: string; copyFrom?: string } | { k: "open"; start?: string };

function Editor() {
  const initial = useMemo(loadInitial, []);
  const start = useMemo(() => fromFlow(initial.flow), [initial]);
  const [nodes, setNodes, onNodesChange] = useNodesState<AnvilNode>(start.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<AnvilEdge>(start.edges);
  const [name, setName] = useState(initial.name);
  // while a box is being dragged the board changes every frame, but only where it is: what is worked out from the
  // whole flow (the check, the draft kept in this browser, the Agent library, the run's numbers, the pipes' looks)
  // waits for the box to be let go and keeps the flow from before the drag (phase 7 item 97)
  const calmRef = useRef(nodes);
  if (!nodes.some((n) => n.dragging)) calmRef.current = nodes;
  const calmNodes = calmRef.current;
  // the same lists while the selection is the same, so what depends on it is not worked out again every frame
  const selRef = useRef<{ nodes: string[]; edges: string[] }>({ nodes: [], edges: [] });
  const sel = useMemo(() => {
    const next = { nodes: nodes.filter((n) => n.selected).map((n) => n.id), edges: edges.filter((e) => e.selected).map((e) => e.id) };
    const was = selRef.current;
    if (next.nodes.join("\n") === was.nodes.join("\n") && next.edges.join("\n") === was.edges.join("\n")) return was;
    return (selRef.current = next);
  }, [nodes, edges]);
  // 🔦 a pick lights its pipes and what is at their other ends, the rest fades (phase 7 item 246, focus.ts)
  const lit = useMemo(() => litAround(sel.nodes, calmNodes, edges), [sel.nodes, calmNodes, edges]);
  const [result, setResult] = useState<CompileResult | null>(null);
  const [server, setServer] = useState<"unknown" | "online" | "offline">("unknown");
  // ---- the project (folder) this canvas belongs to; legacy = an old-style flow in data/flows
  const [proj, setProj] = useState<Proj | null>(null);
  const projRef = useRef<Proj | null>(null);
  projRef.current = proj;
  const [legacy, setLegacy] = useState(false);
  // a page that loads again (the computer woke up, the dev server reconnected) goes back into the project that was
  // open, not to the projects page (owner 10 Nov 2026: "เวลาพับจอ … พอย้อนกลับมาดู มันจะเด้งกลับมาหน้านี้เสมอเลย")
  // a view-only link opened (phase 7 item 76): the team page takes it first
  const [screen, setScreen] = useState<Screen>(() => (readDraft()?.project && (!TEAM || (loadMember() && !viewKeyInLink())) ? null : { k: "home" }));
  const [unsavedOf] = useState<string | null>(() => { const d = readDraft(); return d?.dirty && d.project ? d.project : null; });
  const snapFlow = useRef<Flow | null>(null); // the flow as it is in the folder (a panel's own autosave patches it)
  const setSnap = (f: Flow) => { snapFlow.current = f; };
  /** the board differs from what is in the folder (the name aside). Compared piece by piece, not as text: a big
   *  factory turned into text took about 30 ms a moment after every change (phase 7 item 98) */
  const unsaved = (f: Flow) => {
    const b = snapFlow.current;
    if (!b) return true;
    const { name: _a, ...x } = f; const { name: _b, ...y } = b;
    return !same(x, y);
  };
  const [dirty, setDirty] = useState(false);
  const dirtyRef = useRef(false);
  dirtyRef.current = dirty;
  const saving = useRef(false);
  const [savedAt, setSavedAt] = useState<Date | null>(null);
  const [outside, setOutside] = useState<{ files: string[]; now: FolderStamp | null } | null>(null);
  const [nameDraft, setNameDraft] = useState(initial.name);
  const [renaming, setRenaming] = useState<string | null>(null);
  const [diff, setDiff] = useState<{ box: string; mine: string; theirs: string }[] | "other" | null>(null);
  const [runOpen, setRunOpen] = useState(false);
  /** the run dialog opened by "▶ ทำ" on a box: set to that box alone (null: the usual ▶ รัน) */
  const [runFor, setRunFor] = useState<string | null>(null);
  /** the run dialog opened by ⚙ ปรับแต่ง on a saved run: that one loaded (null: none) */
  const [runPreset, setRunPreset] = useState<string | null>(null);
  const [runBusy, setRunBusy] = useState(false);
  /** why the last start from the run window failed: shown in the window itself (phase 7 item 91) */
  const [runFailed, setRunFailed] = useState<string | null>(null);
  const [runId, setRunId] = useState<string | null>(readRunId);
  const [run, setRun] = useState<RunStatus | null>(null);
  // phase 7 item 5: a member the owner approved ("แก้และรันได้") runs from the team web on their own machine
  const [teamLink, refreshTeamLink] = useTeamLink(TEAM);
  const teamLinked = TEAM && teamLink?.status === "approved";
  const teamCanRun = teamLinked && canEdit(teamLink?.role);
  // 🛡 แอดมิน (owner 28 Nov 2026): ▶ รัน from the team web on the machines picked, the Server's too
  const teamAdmin = teamLinked && teamLink?.role === "admin";
  // numbers on boxes (time · tokens · score): of the run being watched, or added up over every run of the flow
  const [statsMode, setStatsMode] = useState<"run" | "all">("run");
  const [flowStats, setFlowStats] = useState<{ name?: string; runs: number; stats: Record<string, BoxStats> } | null>(null);
  // phase 7 item 77: a box's numbers run by run (opened from its bottom line); statsSeq refetches after clearing
  const [boxStatsOf, setBoxStatsOf] = useState<{ box: string; label: string; qc: boolean } | null>(null);
  const [claimListOf, setClaimListOf] = useState<string | null>(null);  // 📋 of a 🎫 จองคิว gate (item 266)
  const [statsSeq, setStatsSeq] = useState(0);
  const [workers, setWorkers] = useState<WorkersState | null>(null);
  // 🛡 the team web has no machines of its own: a แอดมิน's run window asks the Server for the ones to pick from
  useEffect(() => {
    if (!TEAM || !teamAdmin || !runOpen) return;
    let alive = true;
    const look = () => api.workers().then((w) => { if (alive) setWorkers(ifNew<WorkersState | null>(w)); }, () => { /* offline */ });
    look();
    const t = setInterval(look, 5000);
    return () => { alive = false; clearInterval(t); };
  }, [teamAdmin, runOpen]);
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
  // the list of issues starts folded: one line, the board gets the room; it opens itself when there is an error
  const [issuesOpen, setIssuesOpen] = useState(false);
  const [legendOpen, setLegendOpen] = useState(false);
  // 🎯 ไปดูงาน (WorkFinder.tsx): "📌 ตามงาน" on/off, off again at a pan or zoom by hand · the box the view went to, ringed
  // for a moment (n: a new ring at every move, also to the same box)
  const [follow, setFollow] = useState(false);
  const [workLit, setWorkLit] = useState<{ id: string; n: number } | null>(null);
  const flashWork = useCallback((id: string) => setWorkLit((w) => ({ id, n: (w?.n ?? 0) + 1 })), []);
  useEffect(() => { if (!workLit) return; const t = window.setTimeout(() => setWorkLit(null), 3000); return () => window.clearTimeout(t); }, [workLit]);
  const handMoved = useCallback((e: unknown) => { if (e) setFollow(false); }, []); // e is null when the page moved the view itself
  const legendSeen = useRef<boolean>((() => { try { return !!localStorage.getItem("anvil.legend.v1"); } catch { return false; } })());
  useEffect(() => { if (legendOpen) try { localStorage.setItem("anvil.legend.v1", "1"); } catch { /* ignore */ } }, [legendOpen]);
  // 💬 รายละเอียด of every box, kept open (phase 7 item 129, owner 18 Nov 2026: "เอาไว้อ่านภาพรวมของผังว่าแต่ละกล่องมันใช้ทำอะไร"):
  // a class on the board, the cards show by the stylesheet (NodeDetail.tsx) · remembered on this computer
  const [detailsOn, setDetailsOn] = useState<boolean>(() => { try { return localStorage.getItem("anvil.details.v1") === "1"; } catch { return false; } });
  useEffect(() => { try { localStorage.setItem("anvil.details.v1", detailsOn ? "1" : "0"); } catch { /* ignore */ } }, [detailsOn]);
  // the team works on the owner's flows through the web (phase 7): no .anvil files to send or import (owner 10 Nov 2026)
  const [editsOpen, setEditsOpen] = useState(false); // ประวัติการแก้ (phase 7 item 7)
  const [valves, setValves] = useState<Record<string, boolean>>({});
  const [schedule, setScheduleState] = useState<{ active: boolean; next: Record<string, string> } | null>(null);
  const lastProblem = useRef<string | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const rf = useReactFlow<AnvilNode, AnvilEdge>();
  const updateInternals = useUpdateNodeInternals();

  const say = useCallback((msg: string) => sayToast(msg), []); // Toast.tsx: only the message line is drawn again

  // ---------- Agent library: a box is the gun, the Agent is the bullet (phase 3 section 10) ----------
  const nodesRef = useRef(nodes);
  nodesRef.current = nodes;
  const [loadSeq, setLoadSeq] = useState(0); // a flow was opened: boxes take their Agents from the library
  // the library slides up from the bottom of the board (owner 9 Nov 2026), open or not is remembered
  const [drawerOpen, setDrawerOpenState] = useState(() => { try { return localStorage.getItem("anvil.drawer.open") === "1"; } catch { return false; } });
  const setDrawerOpen = (o: boolean) => { setDrawerOpenState(o); try { localStorage.setItem("anvil.drawer.open", o ? "1" : "0"); } catch { /* ignore */ } };
  // 📚 each factory's own library (phase 7 item 203): what others change shows within seconds while it is open
  // fromDraft (item 269): until a flow is opened, the canvas shows what this browser kept, whose factory the page opens
  // from the Server next: no Agent of that kept flow goes into the library or onto a box
  const library = useAgentLibrary({ flowName: name, nodes: calmNodes, setNodes, loadSeq, fromDraft: loadSeq === 0 && !!initial.project,
    say, watching: drawerOpen });
  const libraryRef = useRef(library);
  libraryRef.current = library;
  // the Agent in the library's edit pane (beside the list, item 203): opening one opens the library too
  const [editAgent, setEditAgentState] = useState<string | null>(null);
  const setEditAgent = (id: string | null) => { setEditAgentState(id); if (id) setDrawerOpen(true); };
  // "📚 เลือกจากคลัง" of a box without an Agent: the library's rows say "ใส่กล่องนี้"
  const [agentFor, setAgentFor] = useState<{ id: string; label: string } | null>(null);
  useEffect(() => { setAgentFor(null); setEditAgentState(null); }, [name]);
  // ---------- editing together (phase 7 item 6): a flow opened to the team, on the owner's ANVIL and the team web ----------
  const [sharedFlow, setSharedFlow] = useState(false); // owner: opened to the team · team web: opened from the owner's machine
  const liveBase = useRef<Flow | null>(null); // the flow as the owner's Server last had it, as far as this page knows
  const live = useLive({ on: !!proj && sharedFlow && (!TEAM || teamLinked), name, loadSeq, nodes: calmNodes, edges, selected: sel.nodes, nodesRef, setNodes, setEdges,
    getBase: () => liveBase.current,
    onBase: TEAM ? (f) => { api.liveBase(name, f).catch(() => {}); } : undefined,
    onAgent: (id, n, ex) => libraryRef.current.absorb(id, n, ex),
    onStamp: (stamp) => { const p = projRef.current; if (p && p.stamp !== stamp) { const next = { ...p, stamp }; projRef.current = next; setProj(next); } },
    updateInternals: (ids) => { if (ids.length) updateInternals(ids); }, say });
  const liveRun = live.status === "joining" || live.status === "on" || live.status === "offline";
  // team web: the owner's machine stopped the editing (suspended, flow closed to the team): ask about the
  // standing now, so ▶ รัน and "ต่อเครื่องหัวหน้าแล้ว" go away at once instead of within 30 seconds
  useEffect(() => { if (TEAM && live.status === "closed") refreshTeamLink(); }, [live.status, refreshTeamLink]);
  const liveRunRef = useRef(false);
  liveRunRef.current = liveRun;
  const liveRef = useRef(live);
  liveRef.current = live;
  const viewOnly = liveRun && !live.canEdit;
  const sharedUndo = useRef<{ undo: () => void; redo: () => void } | null>(null);
  sharedUndo.current = liveRun ? { undo: live.undo, redo: live.redo } : null;
  const selectedId = sel.nodes.length === 1 && !sel.edges.length ? sel.nodes[0] : null;
  useEffect(() => { liveRef.current.clearBox(); }, [selectedId]); // a box's lock ends when something else is selected
  useEffect(() => { liveRef.current.holdAgent(editAgent); }, [editAgent, liveRun]);
  const history = useUndo({ nodes, edges, setNodes, setEdges, resetKey: loadSeq, say, shared: sharedUndo });
  // 〰 the pipes as last laid, kept in the project folder (phase 7 item 165): drawn at once when a flow opens
  const keepsRoutes = !viewOnly && (TEAM ? !!teamCanRun : true);
  // before the project is found, the draft kept in this browser already says which one it is (its pipes are asked
  // for at once, not laid on the page first)
  // the project whose boxes are on the canvas: changed together with them (showFlow), not with `proj`, which changes a
  // moment earlier, while the library loads and the factory open before is still drawn (phase 8 item 284)
  const [onCanvas, setOnCanvas] = useState<string | null>(initial.project ?? null);
  useEffect(() => { openRoutes(onCanvas, keepsRoutes, loadSeq); }, [loadSeq, onCanvas]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { routesWritable(keepsRoutes); }, [keepsRoutes]);
  // Ctrl+A on the board selects every box and pipe on it, not the text of the page (owner's wet test, 9 Nov 2026).
  // In a field it still selects the letters; over the panel screen or a dialog the board is left alone.
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey || e.key.toLowerCase() !== "a") return;
      const t = e.target as HTMLElement | null;
      if (t && t.closest("input, textarea, select, [contenteditable=''], [contenteditable='true']")) return;
      if (document.querySelector(".panel-screen, .modal-back, .agent-editor")) return;
      e.preventDefault();
      setNodes((ns) => ns.map((n) => (n.hidden || n.selected ? n : { ...n, selected: true })));
      setEdges((es) => es.map((x) => (x.hidden || x.selected ? x : { ...x, selected: true })));
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [setNodes, setEdges]);
  // 📋 Ctrl+C / Ctrl+V of what is picked: groups with all that is in them, boxes, gates, stickers and post-its, the
  // pipes between them (phase 7 item 227, model.copyBoard; stickers as item 201 round 4 had them). The page's own
  // copy / paste is used, so the clipboard needs no permission and another factory's page can paste them; in a field,
  // over the panel screen or a dialog it is left alone, and a page that may only look can copy but not paste. A paste
  // lands with its top left where the mouse is on the canvas (else the middle of it), the next one at the same place
  // a little lower.
  // Agents are copied (in this factory too) and, into another factory, its Notes made there first (landBoard); then
  // the pieces go in as one change.
  const clipState = useRef({ nodes, edges, sel: sel.nodes, viewOnly, name });
  clipState.current = { nodes, edges, sel: sel.nodes, viewOnly, name };
  const boardNotes = useRef<NoteDoc[] | null>(null);  // this factory's Notes as the page has them (set where they are read)
  useEffect(() => {
    let pointer: { x: number; y: number } | null = null, last: { x: number; y: number; n: number } | null = null;
    const move = (e: PointerEvent) => { pointer = { x: e.clientX, y: e.clientY }; };
    const boardKey = (e: ClipboardEvent) => {
      const t = e.target as HTMLElement | null;
      if (t && t.closest("input, textarea, select, [contenteditable=''], [contenteditable='true']")) return false;
      if (document.querySelector(".panel-screen, .modal-back, .agent-editor")) return false;
      return !window.getSelection()?.toString(); // letters picked on the page copy as letters
    };
    const copy = (e: ClipboardEvent) => {
      if (!boardKey(e) || !e.clipboardData) return;
      const s = clipState.current;
      const c = copyBoard(s.nodes, s.edges, s.sel, s.name, boardNotes.current);
      if (!c) return;
      e.preventDefault();
      e.clipboardData.setData(BOARD_CLIP, c.clip);
      e.clipboardData.setData("text/plain", c.text);
      last = null;
      say(`📋 ก๊อบ ${clipCountText(c.count)} แล้ว กด Ctrl+V เพื่อวาง (ในโรงงานนี้หรือโรงงานอื่นก็ได้)`
        + (c.pipesLeft ? ` · ท่อ ${c.pipesLeft} เส้นที่ต่อกับของนอกที่ก๊อบไม่ได้ไปด้วย ต่อเองหลังวาง` : ""));
    };
    const paste = (e: ClipboardEvent) => {
      if (!boardKey(e) || !e.clipboardData) return;
      const raw = e.clipboardData.getData(BOARD_CLIP);
      if (!raw) return;
      e.preventDefault();
      if (clipState.current.viewOnly) { say("หน้านี้ดูได้อย่างเดียว วางไม่ได้"); return; }
      const r = document.querySelector(".react-flow")?.getBoundingClientRect();
      const inside = r && pointer && pointer.x >= r.left && pointer.x <= r.right && pointer.y >= r.top && pointer.y <= r.bottom;
      const scr = inside ? pointer! : { x: (r?.left ?? 0) + (r?.width ?? 800) / 2, y: (r?.top ?? 0) + (r?.height ?? 600) / 2 };
      const n = last && last.x === scr.x && last.y === scr.y ? last.n + 1 : 0;
      last = { ...scr, n };
      const p = rf.screenToFlowPosition(scr);
      const got = pasteBoard(raw, { x: p.x + n * 24, y: p.y + n * 24 });
      if (!got) { say("สิ่งที่ก๊อบมาวางในผังไม่ได้"); return; }
      void landBoard(got);
    };
    /** the pasted pieces into this factory. From another one: its Notes (a Note this factory has with the same name and
     *  words is used, else one is made, "… (สำเนา)" when the name is taken) and an Agent of this factory's own for each
     *  Agent the boxes hold (boxes that shared one share the new one), made before the pieces go in; any of it refused =
     *  nothing is pasted. In this factory too every Agent gets a copy ("… (สำเนา)"), the Notes stay the same ones. */
    const landBoard = async (got: NonNullable<ReturnType<typeof pasteBoard>>) => {
      const here = clipState.current.name;
      const lib = libraryRef.current;
      let pieces = got.nodes;
      const held = new Map<string, number>();
      for (const x of pieces) if (x.type === "box" && x.data.executor.agent) held.set(x.data.executor.agent.id, (held.get(x.data.executor.agent.id) ?? 0) + 1);
      const extra: string[] = [];
      const away = got.factory !== here;
      try {
        const to = new Map<string, string>();
        let madeNotes = 0, lost = 0;
        const refs = away ? new Set(pieces.flatMap((x) => (x.type === "box" ? (x.data.notes ?? []).map((r) => r.id) : []))) : new Set<string>();
        if (refs.size) {
          const have = [...(boardNotes.current ?? (await api.notes(here)).notes)];
          for (const nid of refs) {
            const src = got.notes.find((x: ClipNote) => x.id === nid);
            if (!src) { lost += 1; continue; }
            const same = have.find((x) => x.name === src.name && x.text === src.text);
            if (same) { to.set(nid, same.id); continue; }
            const taken = new Set(have.map((x) => x.name));
            let nm = src.name;
            for (let k = 1; taken.has(nm); k++) nm = `${src.name} (สำเนา${k > 1 ? ` ${k}` : ""})`;
            const made = await api.createNote(here, nm, src.text);
            have.push(made); to.set(nid, made.id); madeNotes += 1;
          }
          setNotesSeq((k) => k + 1);
        }
        // every Agent the boxes hold gets a copy of its own (owner 30 Nov 2026: "มันควรแยกเป้นตัวสำเนา แก้แล้วอีกตัวไม่
        // กระทบ"): in this factory named "… (สำเนา)" as the library's own copy is, from another one with its name
        const agents = new Map<string, Executor>();
        for (const [aid, units] of held) {
          const ex = pieces.find((x) => x.type === "box" && x.data.executor.agent?.id === aid)!.data as BoxData;
          const nm = away ? ex.executor.agent!.name : `${ex.executor.agent!.name} (สำเนา)`.slice(0, 80);
          const a = await lib.create("agent", nm, "", ex.executor, units);
          if (!a) return; // said by the library
          agents.set(aid, { ...a.def, agent: { id: a.id, name: a.name, ...(a.rev ? { rev: a.rev } : {}) } });
        }
        pieces = pieces.map((x) => (x.type !== "box" ? x : { ...x, data: { ...x.data,
          ...(x.data.executor.agent && agents.has(x.data.executor.agent.id) ? { executor: agents.get(x.data.executor.agent.id)! } : {}),
          ...(away && x.data.notes?.length ? { notes: x.data.notes.flatMap((r) => (to.has(r.id) ? [{ ...r, id: to.get(r.id)! }] : [])) } : {}) } }));
        if (agents.size) extra.push(away ? `คัดลอก Agent ${agents.size} ตัวมาไว้ในคลังของโรงงานนี้`
          : `ทำสำเนา Agent ${agents.size} ตัวในคลัง (ชื่อ "… (สำเนา)") แก้กล่องที่วางแล้วต้นฉบับไม่เปลี่ยน`);
        if (madeNotes) extra.push(`สร้าง Note ${madeNotes} อันในโรงงานนี้`);
        if (lost) extra.push(`Note ${lost} อันไม่ได้มาด้วย (ตอนก๊อบ หน้าต้นทางยังโหลด Note ไม่เสร็จ) ก๊อบใหม่อีกครั้ง`);
      } catch (err) { say(`วางไม่ได้: ${(err as Error).message}`); return; }
      const cur = clipState.current;
      replaceAll([...cur.nodes.map((x) => (x.selected ? { ...x, selected: false } : x)), ...pieces],
        [...cur.edges.map((x) => (x.selected ? { ...x, selected: false } : x)), ...got.edges]);
      say(`📋 วาง ${clipCountText(got.count)} แล้ว${extra.length ? ` · ${extra.join(" · ")}` : ""}`);
    };
    window.addEventListener("pointermove", move, { passive: true });
    document.addEventListener("copy", copy);
    document.addEventListener("paste", paste);
    return () => { window.removeEventListener("pointermove", move); document.removeEventListener("copy", copy); document.removeEventListener("paste", paste); };
  }, [rf, say]); // eslint-disable-line react-hooks/exhaustive-deps
  type AgentDrag = { agentId: string | null; fromBox: string | null; label: string; x: number; y: number; sx: number; sy: number; moved: boolean; over: string | null };
  const [agentDrag, setAgentDragState] = useState<AgentDrag | null>(null);
  const agentDragRef = useRef<AgentDrag | null>(null);
  const setAgentDrag = (d: AgentDrag | null) => { agentDragRef.current = d; setAgentDragState(d); };
  // the label that follows the pointer is moved by hand: the page is drawn again only when what is under it changes
  // (phase 7 item 97: every move of the mouse drew the whole page)
  const ghostRef = useRef<HTMLDivElement>(null);
  // the box under the pointer, looking through every layer (the mini map or a label may be drawn on top);
  // the shelf itself never counts as a box
  const boxAt = (x: number, y: number) => {
    for (const el of document.elementsFromPoint(x, y)) {
      if (el.closest(".palette, .agent-drawer")) return null;
      const id = (el.closest(".react-flow__node") as HTMLElement | null)?.getAttribute("data-id");
      if (id && nodesRef.current.find((n) => n.id === id && n.type === "box")) return id;
    }
    return null;
  };
  const grabFromShelf = (e: React.PointerEvent, a: LibAgentInfo) => {
    e.preventDefault();
    setAgentDrag({ agentId: a.id, fromBox: null, label: `${KIND_ICON[isKind(a.kind) ? a.kind : "agent"]} ${a.name}`,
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
      const next = { ...d, x: e.clientX, y: e.clientY, moved, over: moved ? boxAt(e.clientX, e.clientY) : null };
      if (next.moved !== d.moved || next.over !== d.over) setAgentDrag(next);
      else {
        agentDragRef.current = next;
        const g = ghostRef.current;
        if (g) { g.style.left = `${next.x + 12}px`; g.style.top = `${next.y + 8}px`; }
      }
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

  // a box whose look did not change is handed over as the very same object as before, so React Flow keeps it as it
  // is instead of making all of them again (phase 7 item 97: dragging one box made every box over at each frame)
  const shownNodes = useRef(new Map<string, { from: AnvilNode; z: number; cls?: string; grip: boolean; out: AnvilNode }>());
  const displayNodes = useMemo(() => {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const next = new Map<string, { from: AnvilNode; z: number; cls?: string; grip: boolean; out: AnvilNode }>();
    const out = nodes.map((n) => {
      const d = depthOf(n.id, byId);
      const flag = issueByNode.get(n.id);
      const target = agentDrag?.moved && agentDrag.over === n.id ? " agent-drop" : "";
      // an open group moves by its head; its empty room moves the view (phase 7 item 95)
      const grip = n.type === "group" && !(n.data as { collapsed?: boolean }).collapsed;
      // 🔦 (item 246): an open group is a frame, never faded (what is in it fades or not on its own)
      const faded = lit && !lit.nodes.has(n.id) && !(n.type === "group" && !(n.data as { collapsed?: boolean }).collapsed);
      const z = n.type === "group" ? d * 10 : d * 10 + 5;
      const cls = [flag ? `issue-${flag}` : "", target.trim(), faded ? "node-dim" : ""].filter(Boolean).join(" ") || undefined;
      const had = shownNodes.current.get(n.id);
      const o = had && had.from === n && had.z === z && had.cls === cls && had.grip === grip ? had.out
        : { ...n, ...(grip ? { dragHandle: `.${GROUP_DRAG}` } : {}), zIndex: z, className: cls };
      next.set(n.id, { from: n, z, cls, grip, out: o });
      return o;
    });
    shownNodes.current = next;
    return out;
  }, [nodes, issueByNode, agentDrag?.over, agentDrag?.moved, lit]);

  // the machines' colours (phase 5 D), by the order they joined
  const colors = useMemo(() => colorMap(workers?.workers), [workers]);

  // the other runs of this flow that go at the same time (see ALSO_RUNS): asked every 1.5 s while they go
  const [alsoIds, setAlsoIdsState] = useState<string[]>(() => alsoRunsOf(initial.name));
  const [alsoRuns, setAlsoRuns] = useState<Record<string, RunStatus>>({});
  const alsoFlow = useRef(name);
  alsoFlow.current = name;
  const setAlsoIds = useCallback((fn: (ids: string[]) => string[]) => {
    setAlsoIdsState((ids) => { const next = fn(ids); keepAlsoRuns(alsoFlow.current, next); return next; });
  }, []);
  useEffect(() => { setAlsoIdsState(alsoRunsOf(name)); setAlsoRuns({}); }, [name]);
  // every run of this flow that goes now, whoever pressed ▶ and in which browser (phase 8 item 275, owner 14 Dec 2026:
  // "อยากให้ตอนกดรันงาน คนอื่นก็มองเห็นเส้น มองเห็นหลอดการทำงานด้วย"): told by the Server every few seconds, drawn on
  // the canvas with the ones known here. Never kept in this browser, and no run bar comes up by itself for them.
  const [going, setGoing] = useState<{ flow: string; runs: GoingRun[] }>({ flow: "", runs: [] });
  const goingHere = going.flow === name ? going.runs : NO_GOING;
  const watchIds = [...new Set([...alsoIds, ...goingHere.map((g) => g.run_id)])].filter((id) => id !== runId);
  const alsoKey = watchIds.join(",");
  useEffect(() => {
    if (!watchIds.length || (TEAM && !teamLinked)) { setAlsoRuns({}); return; }
    let alive = true;
    let timer = 0;
    const tick = async () => {
      // the page is not on the screen: asked again as soon as it is (phase 7 item 97)
      if (document.hidden) { timer = window.setTimeout(tick, 1000); return; }
      const got: Record<string, RunStatus> = {};
      const over: string[] = [];
      const moved: Record<string, string> = {};
      await Promise.all(watchIds.map(async (id) => {
        try {
          const st = await api.runStatus(id);
          // "ทำงานไปเรื่อยๆ" (item 234): a round put aside with ปิด goes on to its next round, so the canvas and the
          // stop button keep the chain (before, the old round dropped off and the new one was on no list: no ⏹)
          if (st.loop?.next_run) { moved[id] = st.loop.next_run; return; }
          if (goingState(st.state) || (st.state === "stopped" && (st.jobs.HELD ?? 0) > 0)) got[id] = st; else over.push(id);
        } catch { /* asked again next time */ }
      }));
      if (!alive) return;
      setAlsoRuns(ifNew(got));
      if (alsoIds.some((x) => over.includes(x) || moved[x])) setAlsoIds((ids) => {
        const next = ids.filter((x) => !over.includes(x)).map((x) => moved[x] ?? x); // finished or cancelled: off the list
        return next.filter((x, i) => next.indexOf(x) === i); // (the one on the bar is left out by alsoList)
      });
      timer = window.setTimeout(tick, 1500);
    };
    tick();
    return () => { alive = false; window.clearTimeout(timer); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [alsoKey, teamLinked]);
  /** a run comes onto the run bar: the one there, if it still goes, keeps going beside it (and on the canvas) */
  const watchRun = (id: string) => {
    // one that has finished drops off the list by itself at the next look (the 1.5 s ask)
    const keep = runId && runId !== id && !(run?.run_id === runId && (run.state === "finished" || run.state === "cancelled")) && !othersRun(runId) ? runId : null;
    setAlsoIds((ids) => [...ids.filter((x) => x !== id && x !== keep), ...(keep ? [keep] : [])]);
    writeRunId(id); setRunId(id);
  };
  /** ปิด on the run bar of a run that still goes: off the bar only · it stays on the canvas and in the stop menu
   *  with the others (phase 7 item 231; before, it was gone from both while it went on at the Server) */
  const putAside = () => {
    if (!run || run.run_id !== runId || run.name !== name) return;
    if (othersRun(run.run_id)) return; // the Server's list keeps it on the canvas while it goes
    if (goingState(run.state) || (run.state === "stopped" && (run.jobs.HELD ?? 0) > 0))
      setAlsoIds((ids) => [...ids.filter((x) => x !== run.run_id), run.run_id]);
  };
  const othersRun = (id: string) => goingHere.some((g) => g.run_id === id && !g.mine);
  const alsoList = watchIds.map((id) => alsoRuns[id]).filter((r): r is RunStatus => !!r && r.name === name && r.run_id !== runId);
  /** the runs drawn on the canvas: the one on the bar and the others that still go */
  const drawnRuns = useMemo(() => [...(run ? [run] : []), ...alsoList.filter((r) => goingState(r.state))],
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [run, alsoRuns, alsoKey, runId, name]);
  const viewRun = useMemo(() => mergeRuns(drawnRuns[0] ?? null, drawnRuns.slice(1)), [drawnRuns]);

  // pieces that just left a box run along its pipes as dots in the colour of the machine that made them
  const [pulseBox] = useState(pulseStore);  // the dots: drawn by their pipes, not by this page (phase 7 item 152)
  const setPulses = pulseBox.set;
  const seenDone = useRef<Set<string>>(new Set());
  // what each pipe had carried at the last look of this run (phase 7 item 96): a pipe that does not start at a box
  // (an input, a gate, a group's way out) has no finished job to start its dots, so its count going up does
  const seenEdges = useRef<{ run: string; n: Record<string, number> }>({ run: "", n: {} });
  useEffect(() => {
    if (!viewRun) return;
    const recent = viewRun.live?.recent ?? [];
    const add: Pulses = {};
    const counts = viewRun.edges ?? {};
    if (seenEdges.current.run !== viewRun.run_id) seenEdges.current = { run: viewRun.run_id, n: { ...counts } };
    else {
      const kind = new Map(nodes.map((n) => [n.id, n.type]));
      for (const e of edges) {
        const now = counts[e.id] ?? 0, more = now - (seenEdges.current.n[e.id] ?? 0);
        if (more <= 0 || kind.get(e.source) === "box") continue;
        for (let k = 0; k < Math.min(more, 3); k++) (add[e.id] ??= []).push({ key: `e:${e.id}:${now}:${k}`, color: "#2e7d4f" });
      }
      seenEdges.current.n = { ...counts };
    }
    for (const r of recent) {
      if (seenDone.current.has(r.id)) continue;
      seenDone.current.add(r.id);
      if (r.ago > 1.5) continue; // opened the page in the middle of a run: older ones are not drawn
      // only the pipes of the ways out its pieces went (owner 12 Nov 2026: "มันวิ่งไปทั้งสองเส้น ไปทั้เส้นกล่องทิ้ง และไปทั้ง 1.3")
      for (const e of edges) {
        if (e.source !== r.box) continue;
        if (r.ports && !r.ports.includes(parseHandle(e.sourceHandle)?.port ?? "")) continue;
        (add[e.id] ??= []).push({ key: `${r.id}:${e.id}`, color: colorOf(colors, r.w) });
      }
    }
    if (seenDone.current.size > 5000) seenDone.current = new Set([...seenDone.current].slice(-2000));
    const keys = new Set(Object.values(add).flat().map((p) => p.key));
    if (!keys.size) return;
    setPulses((p) => { const n = { ...p }; for (const [k, v] of Object.entries(add)) n[k] = [...(n[k] ?? []), ...v]; return n; });
    window.setTimeout(() => setPulses((p) => {
      const n: Pulses = {};
      for (const [k, v] of Object.entries(p)) { const keep = v.filter((x) => !keys.has(x.key)); if (keep.length) n[k] = keep; }
      return n;
    }), 1000);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewRun]);

  // live numbers from the runs being watched; a group shows the sum of every box inside it
  const liveView: LiveView = useMemo(() => {
    const run = viewRun;
    if (!run) return null;
    const boxes: Record<string, NonNullable<LiveView>["boxes"][string]> = {};
    for (const [bid, c] of Object.entries(run.boxes)) { const { label: _l, ...counts } = c; boxes[bid] = counts; }
    const crew: Record<string, Crew> = {};
    const nodes = calmNodes;
    for (const n of nodes) if (n.type === "box") crew[n.id] = crewOf(run.live, [n.id]);
    for (const g of nodes) if (g.type === "group") {
      const inside = [...descendants(g.id, nodes)];
      boxes[g.id] = sumCounts(inside.map((id) => boxes[id]).filter(Boolean));
      crew[g.id] = crewOf(run.live, inside);
    }
    // "รอบนี้": a box with no finished job in the runs watched yet keeps showing its averages of every run, as before
    // ▶ (phase 7 item 235, owner 30 Nov 2026: "พอกดรันงาน เวลากับtoken ตรงนี้กลับหายไปเฉยๆ และโชวว่ายังไม่ได้รันงาน")
    const stats = statsMode === "all" ? flowStats?.stats ?? {}
      : { ...(flowStats?.stats ?? {}), ...Object.fromEntries(Object.entries(run.stats ?? {}).filter(([, s]) => s.seconds?.n)) };
    const avg: Record<string, number> = {};
    for (const [b, s] of Object.entries({ ...(flowStats?.stats ?? {}), ...(run.stats ?? {}) })) if (s.seconds?.avg) avg[b] = s.seconds.avg;
    const doneIn: Record<string, string[]> = {};
    for (const r of drawnRuns) for (const [b, c] of Object.entries(r.boxes)) if (c.DONE) (doneIn[b] ??= []).push(r.run_id);
    return { runId: run.run_id, running: run.state === "running" || run.state === "stopping", doneIn, boxes, gates: run.gates ?? {}, stats,
      crew, colors, names: run.live?.workers ?? {}, avg };
  }, [viewRun, calmNodes, statsMode, flowStats, colors]);

  // the pipes whose work is still in hand at their far end, in every run drawn on the canvas (phase 7 item 170)
  const belt = useMemo(() => beltPipes(viewRun, calmNodes, edges), [viewRun, calmNodes, edges]);
  // like the boxes: a pipe whose look did not change is the same object as before (phase 7 item 97)
  const shownEdges = useRef(new Map<string, { from: AnvilEdge; key: string; out: AnvilEdge }>());
  const displayEdges = useMemo(() => {
    const nodes = calmNodes;
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const next = new Map<string, { from: AnvilEdge; key: string; out: AnvilEdge }>();
    const issueEdges = new Set((result?.issues ?? []).filter((i) => i.edge && i.level !== "info").map((i) => i.edge));
    const out = edges.map((e) => {
      const s = byId.get(e.source), t = byId.get(e.target);
      const sh = parseHandle(e.sourceHandle), th = parseHandle(e.targetHandle);
      const innerOfCollapsed = s?.type === "group" && s.data.collapsed && (sh?.inner || th?.inner) && e.source === e.target;
      const hidden = !!(s?.hidden || t?.hidden || innerOfCollapsed);
      const scope = s?.type === "group" && sh?.inner ? s.id : s?.parentId;
      const depth = scope ? depthOf(scope, byId) + 1 : 0;
      const loop = e.data?.maxHops != null;
      const run = viewRun;  // every run drawn, as the boxes' numbers (phase 8 item 275)
      const flowed = run?.edges[e.id];
      // phase 7 item 96 (owner 16 Nov 2026: "เส้นวิ่งๆแบบนี้ ทำไมถึงมีแค่บางกล่อง และบางชนิดที่เป็นเส้นประอะ"): each look
      // means one thing. A dot running once = a piece that just left (FlowEdge) · green with beads drifting = work it
      // brought is still in hand at its far end (item 170, belt.ts) · grey with "n ซอง" in grey = carried this run,
      // nothing of it left there · orange dashed ↺ = a way back (a side line, not the main one) · faded = valve shut
      const off = shutValve(s, valves) || shutValve(t, valves) || (s?.type === "gate" && s.data.gtype === "store" && !gateOpen(s, valves));
      const busy = belt.has(e.id) && !off;
      const label = loop
        ? `↺ วนได้ ${e.data?.maxHops} รอบ${run && flowed ? ` · ${flowed} ซอง` : ""}`
        : run && flowed ? `${flowed} ซอง` : undefined;
      // a pipe given a colour: that colour, the arrow too (red for a problem, blue when selected still win)
      const color = e.data?.color;
      // (off, above) owner 11 Nov 2026: "เส้นนี้ ที่ถูกวาวปิด มันจะจางลง ให้รู้ว่าสายนี้ถูกปิด"
      // what the pipe is, said when the mouse is on it
      const inHand = busy ? " · เม็ดวิ่ง = งานที่มาตามท่อนี้ กำลังทำหรือรอคิวอยู่ที่ปลายท่อ" : "";
      const tip = off ? "วาล์วปิดอยู่ · ไม่มีอะไรผ่านท่อนี้"
        : loop ? `↺ ท่อวนกลับ: ส่งงานย้อนไปทำใหม่ได้สูงสุด ${e.data?.maxHops} รอบ${run ? (flowed ? ` · รอบนี้ส่งไปแล้ว ${flowed} ซอง` : " · รอบนี้ยังไม่มีอะไรวนกลับ") : ""}${inHand}`
        : run ? (flowed ? `รอบนี้ส่งไปแล้ว ${flowed} ซอง${inHand || " · ที่ปลายท่อไม่มีงานจากท่อนี้ค้างแล้ว"} · จุดวิ่งครั้งเดียว = ซองที่เพิ่งออกไปตอนนี้` : `รอบนี้ยังไม่มีอะไรผ่านท่อนี้${inHand}`)
        : undefined;
      const className = [issueEdges.has(e.id) ? "edge-issue" : loop ? "edge-loop" : "", busy ? "edge-busy" : run && flowed ? "edge-carried" : "",
        color ? "edge-colored" : "", e.data?.lane ? "edge-hand" : "", off ? "edge-off" : "",
        lit ? (lit.edges.has(e.id) ? "edge-lit" : "edge-dim") : ""].join(" ").trim() || undefined;
      const z = depth * 10 + 3 + (lit?.edges.has(e.id) ? 1 : 0); // a lit pipe is drawn over the faded ones
      const key = `${hidden}|${z}|${className}|${label}|${tip}`;
      const had = shownEdges.current.get(e.id);
      const o = had && had.from === e && had.key === key ? had.out : {
        ...e, hidden, zIndex: z, className,
        ...(color ? { style: { ...e.style, ["--pipe" as string]: color }, markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16, color } } : {}),
        label, data: { ...e.data, tip, ...(busy ? { belt: true } : {}) },
      } as AnvilEdge;
      next.set(e.id, { from: e, key, out: o });
      return o;
    });
    shownEdges.current = next;
    return out;
  }, [edges, calmNodes, result, viewRun, valves, belt, lit]);

  // ---------- live validation via server ----------
  // the same flow object while nothing in it changed: selecting a box, a box measured again, or the board drawn again
  // for any other reason does not count as an edit, so the check, the draft and the unsaved mark below do not run
  // (phase 7 item 98: a click on a box of a 171-box factory took about 240 ms, half of it the flow turned into text)
  const flowPrev = useRef<Flow | null>(null);
  const flow = useMemo(() => {
    const f = toFlow(name, calmNodes, edges), p = flowPrev.current;
    if (p && same(p, f)) return p;
    flowPrev.current = f;
    return f;
  }, [name, calmNodes, edges]);
  // the check is asked again only when what is in the flow changed, not where things are
  const structPrev = useRef<Flow | null>(null);
  const structSeq = useRef(0);
  const structureKey = useMemo(() => {
    const p = structPrev.current;
    structPrev.current = flow;
    const bare = (f: Flow) => f.nodes.map(({ x: _x, y: _y, w: _w, h: _h, ...rest }) => rest);
    if (p && (p === flow || (same(p.edges, flow.edges) && same(bare(p), bare(flow))))) return structSeq.current;
    return ++structSeq.current;
  }, [flow]);
  // only the answer to the newest check counts: while editing together changes come in bursts and the checks
  // overlap; an older answer arriving last showed problems already fixed (10 Nov 2026: "ยังไม่มี AGENTS.md"
  // on a box whose Agent had just been put in from another screen)
  const checkSeq = useRef(0);
  useEffect(() => {
    const t = window.setTimeout(async () => {
      const mine = ++checkSeq.current;
      try { const r = await api.compile(forCheck(flow, libraryRef.current.lib)); if (mine === checkSeq.current) { setResult(r); setServer("online"); } }
      catch { if (mine === checkSeq.current) setServer("offline"); }
    }, 400);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [structureKey]);
  // "● มีที่ยังไม่บันทึก": the canvas differs from what is in the folder (checked a moment after a change)
  useEffect(() => {
    const t = window.setTimeout(() => {
      if (snapFlow.current === null) return; // nothing opened yet: the work kept from last time stays as it is
      // edited together on the owner's ANVIL: the Server keeps the folder up to date by itself
      const d = !(liveRunRef.current && !TEAM) && unsaved(flow);
      setDirty(d);
      writeDraft({ name, flow, project: projRef.current?.name ?? null, dirty: d });
    }, 400);
    return () => window.clearTimeout(t);
  }, [flow, name]);
  // a control panel saves itself as you turn it (into the Agent library): into the project's folder too,
  // so "✓ บันทึกแล้ว" on the panel means the folder has it
  const flowRef = useRef(flow);
  flowRef.current = flow;
  useEffect(() => {
    if (!projRef.current || !snapFlow.current || liveRunRef.current) return; // edited together: the Server writes the folder
    const t = window.setTimeout(async () => {
      if (liveRunRef.current) return;
      const p = projRef.current, base = snapFlow.current;
      if (!p || !base) return;
      const before = new Map(base.nodes.map((n) => [n.id, n]));
      for (const n of flowRef.current.nodes) {
        const s = before.get(n.id);
        if (n.kind !== "box" || !s || s.kind !== "box" || canon(n.executor?.panel) === canon(s.executor?.panel)) continue;
        const panel = n.executor?.panel ?? null;
        saving.current = true;
        try {
          const r = await projectsApi.savePanel(p.name, n.id, panel);
          const cur = snapFlow.current;
          if (cur) setSnap({ ...cur, nodes: cur.nodes.map((m) => {
            if (m.id !== n.id || m.kind !== "box" || !m.executor) return m;
            const { panel: _old, ...rest } = m.executor;
            return { ...m, executor: panel ? { ...rest, panel } : rest };
          }) });
          const now = projRef.current;
          // nobody else changed the folder meanwhile: this write is ours, the fingerprint moves on
          if (now && now.name === p.name && r.was.stamp === now.stamp) {
            const next = { ...now, stamp: r.stamp, files: r.files };
            projRef.current = next; setProj(next);
          }
          setDirty(unsaved(flowRef.current));
        } catch (e) { say(`บันทึกแผงของ ${n.label} ลงโฟลเดอร์ไม่ได้: ${(e as Error).message}`); }
        finally { saving.current = false; }
      }
    }, 800);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [flow]);

  // ---------- runs ----------
  // team members asking for access (phase 7 item 2) count with the machines waiting for approval
  const [pendingMembers, setPendingMembers] = useState(0);
  const refreshWorkers = useCallback(async () => {
    try { const w = await api.workers(); setWorkers(ifNew<WorkersState | null>(w)); } catch { /* server offline */ }
    try { setPendingMembers((await api.members()).members.filter((m) => m.status === "pending").length); } catch { /* older server */ }
  }, []);
  // (asked every few seconds with the rest: "pulse" below; refreshWorkers is for right after a change)

  // saved run settings ("แบบการรัน") of this flow, phase 5 E
  const [presets, setPresets] = useState<RunPreset[]>([]);
  const loadPresets = useCallback(async () => {
    if (TEAM && !teamLinked) { setPresets([]); return; } // the team web: the owner's machine keeps them (one list for everyone)
    try { setPresets(await api.runPresets(name)); } catch { setPresets([]); }
  }, [name, teamLinked]);
  useEffect(() => { loadPresets(); }, [loadPresets]);
  const savePreset = async (title: string, s: SavedRun) => {
    try { await api.addRunPreset(name, title, s); await loadPresets(); say(`บันทึกแบบการรัน "${title}" แล้ว · อยู่ในเมนู ▾ ข้างปุ่มรันด้วย`); }
    catch (e) { say(`บันทึกไม่ได้: ${(e as Error).message}`); }
  };
  const deletePreset = async (id: string) => {
    try { await api.deleteRunPreset(name, id); await loadPresets(); say("ลบแบบการรันแล้ว"); } catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); }
  };
  const updatePreset = async (id: string, title: string, s: SavedRun) => {
    try { await api.updateRunPreset(name, id, title, s); await loadPresets(); say(`บันทึกทับแบบการรัน "${title}" แล้ว`); }
    catch (e) { say(`บันทึกไม่ได้: ${(e as Error).message}`); }
  };

  // (valves and clocks: asked with the rest, "pulse" below; none in the team web, they act on runs)

  useEffect(() => {
    if (!runId || (TEAM && !teamLinked)) { setRun(null); return; }
    setRun((r) => (r && r.run_id === runId ? r : null)); // another run: the old one's bar does not linger
    let alive = true;
    let timer = 0;
    const tick = async () => {
      if (document.hidden) { timer = window.setTimeout(tick, 1000); return; } // asked again once it is on the screen
      try {
        const st = await api.runStatus(runId);
        if (!alive) return;
        // "ทำงานไปเรื่อยๆ" (phase 7 item 234): the next round has started as a run of its own: the bar goes on to it
        if (st.loop?.next_run) { followRun(runId, st.loop.next_run); writeRunId(st.loop.next_run); setRunId(st.loop.next_run); return; }
        setRun(ifNew<RunStatus | null>(st));
        if (st.state === "running" || st.state === "stopping") timer = window.setTimeout(tick, 1000);
        else if (st.state === "waiting" || st.state === "stopped") timer = window.setTimeout(tick, 2000);
      } catch {
        if (alive) timer = window.setTimeout(tick, 3000);
      }
    };
    tick();
    return () => { alive = false; window.clearTimeout(timer); };
  }, [runId, teamLinked]);

  // "สะสมทุกรอบ": every run of the flow the watched run belongs to, refreshed as the run moves on
  // … at most every STATS_EVERY: a busy run finishes a job every second, and each time the stats of every run of the
  // flow were asked for again (phase 7 item 147)
  const doneJobs = useCalmKey(String(viewRun?.jobs.DONE ?? 0), STATS_EVERY);
  // asked whatever the stats mode: a box's average time over every run is what "~%" of a job in progress is
  // measured against (owner 10 Nov 2026: "มันน่าจะมี % ขยับนะ"), also for the first job of a run
  // with no run open: the flow on the board, so each box keeps its averages after the run is closed (item 74)
  const statsFlow = run?.name ?? name;
  useEffect(() => {
    if (!statsFlow) { setFlowStats(null); return; }
    let alive = true;
    api.flowStats(statsFlow).then((r) => { if (alive) setFlowStats(ifNew<typeof flowStats>({ ...r, name: statsFlow })); }).catch(() => { if (alive) setFlowStats(null); });
    return () => { alive = false; };
  }, [statsFlow, doneJobs, viewRun?.state, statsSeq]);

  // 💰 of the 🔌 ส่ง API boxes (phase 7 item 250): asked when the flow has one, again as runs move on
  const hasChatApi = nodes.some((n) => n.type === "box" && n.data.executor.type === "api");
  const [chatMoney, setChatMoney] = useState<{ name: string; boxes: Record<string, ChatMoney>; rate: number } | null>(null);
  useEffect(() => {
    if (!name || !hasChatApi) { setChatMoney(null); return; }
    let alive = true;
    api.chatUsage(name).then((u) => { if (alive) setChatMoney(ifNew<typeof chatMoney>({ name, boxes: u.boxes, rate: u.thb_per_usd })); })
      .catch(() => { if (alive) setChatMoney(null); });
    return () => { alive = false; };
  }, [name, hasChatApi, doneJobs, viewRun?.state, statsSeq]);

  const startLocalWorker = async () => {
    try { await api.localWorker("start"); setWorkers(await api.workers()); say("เปิด Worker บนเครื่องนี้แล้ว · อาจใช้เวลาสักครู่กว่าจะขึ้นออนไลน์"); }
    catch (e) { say(`เปิด Worker ไม่ได้: ${(e as Error).message}`); }
  };
  const stopLocalWorker = async () => {
    try { await api.localWorker("stop"); setWorkers(await api.workers()); say("ปิด Worker บนเครื่องนี้แล้ว"); }
    catch (e) { say(`ปิด Worker ไม่ได้: ${(e as Error).message}`); }
  };

  /** a run (or a resumed one) with no machine online to take its jobs: turn the worker of this machine on
   *  by itself, so ▶ รัน never sits still waiting for a machine nobody started (owner 9 Nov 2026) */
  const workerForRun = async (): Promise<string> => {
    try {
      const w = await api.workers();
      const free = w.workers.some((x) => x.online && x.approved && !x.paused && !x.member);
      if (free || w.local.running) return "";
      await api.localWorker("start");
      setWorkers(await api.workers());
      return " · ยังไม่มีเครื่องรับงาน เลยเปิด Worker เครื่องนี้ให้แล้ว";
    } catch (e) { return ` · ⚠ ยังไม่มีเครื่องรับงาน และเปิด Worker เครื่องนี้ไม่ได้: ${(e as Error).message}`; }
  };

  /** someone else is working on this box or Agent: read only, and the owner may take it over */
  const lockNote = (l: { key: string; name: string } | null) => (l ? (
    <div className="live-lock">🔒 <b>{l.name}</b> กำลังแก้อยู่ · ดูได้ แก้ไม่ได้จนกว่าจะเสร็จ
      {!TEAM && <button className="small" onClick={() => live.takeover(l.key)} title="คนที่แก้อยู่จะเห็นข้อความเตือน">ขอแก้แทน</button>}</div>
  ) : null);
  const canRun = () => {
    if (server !== "online") { say("ต่อ Server ไม่ได้ เปิด Server ก่อน"); return false; }
    if (!result?.ok) { say("ผังยังมีจุดผิด แก้ตามแถบตรวจผังด้านล่างก่อนรัน"); return false; }
    return true;
  };
  // what waits, counted with the pipes as drawn now: a pipe moved since the last publish counts as the run will take
  // it (owner 12 Nov 2026: "ฉันรัน 1.2 แล้ว งานยังคา 1.1 อยู่เลย" · 1.1 re-piped to 1.2, the window saw nothing
  // waiting and put a blank piece in)
  const [runStock, setRunStock] = useState<Record<string, StockBox> | null>(null);
  // the boxes / groups selected on the board when ▶ รัน was pressed: the run window opens with them ticked (item 71)
  const [runPick, setRunPick] = useState<string[]>([]);
  const [runGate0, setRunGate] = useState<{ label: string; n: number; ask?: string } | null>(null);
  /** pick = what the window opens set to instead of the board's selection · gate = it was opened from a gate's
   *  "▶ รันต่อ" (phase 7 item 245), said on its head */
  const openRun = async (box?: string, preset?: string, pick?: string[], gate?: { label: string; n: number; ask?: string }) => {
    if (!canRun()) return;
    if (TEAM) refreshTeamLink();
    setRunBusy(true);
    try {
      const r = await Promise.race([api.stockAsDrawn(name, flow), new Promise<null>((ok) => window.setTimeout(() => ok(null), 4000))]);
      setRunStock(r ? r.boxes : null);
    } catch { setRunStock(null); } finally { setRunBusy(false); }
    setRunFor(box ?? null); setRunPreset(preset ?? null); setRunPick(pick ?? (box || preset ? [] : sel.nodes)); setRunGate(gate ?? null);
    setRunFailed(null); setRunOpen(true);
  };
  /** "▶ รันต่อ" on a gate with work at it (phase 7 item 245, owner 1 Dec 2026: "ถ้างานมันไปคาที่แยกทาง จะกดเริ่มงานไม่ได้เลย
   *  เพราะตอนเริ่มงานต้องเลือกกล่อง แต่เริ่มงานมันไม่ใช่กล่อง" · "เราควรทำ รันให้มันเริ่มรันที่เกตได้ด้วย" · chose the gate's
   *  group): what the gate let through waits for the boxes behind it (counted "📦 คา" at the gate, Nu's ⑂ แยกทาง: the
   *  writer it went to sat folded in its group), or waits for the gate to choose ("🔎 รอแยกทาง"). The run window opens
   *  set to the group the gate is in (a group inside a group: หลายกล่อง with its boxes ticked), so the work goes on
   *  until the group ends · a gate in no group: the boxes right behind it. The Server takes the work through the gate
   *  (stock.take: a box's targets are the gates before it). A gate at the end of the flow keeps results: nothing to run.
   *  Its pipe may go into a group (a 📥 รับ gate before one, phase 8 item 274): that group is what runs. */
  const runGate = (gid: string) => {
    const g = nodes.find((n) => n.id === gid);
    if (!g) return;
    const outs = edges.filter((e) => e.source === gid);
    if (!outs.length) { say("ประตูนี้อยู่ปลายทาง ของที่คาคือผลที่ออกมาแล้ว ไม่มีกล่องให้รันต่อ"); return; }
    const behind = [...new Set([...Object.entries(stock).filter(([, b]) => (b.checks?.[gid] ?? 0) > 0).map(([b]) => b),
      ...outs.map((e) => e.target).filter((t) => nodes.some((n) => n.id === t && (n.type === "box" || n.type === "group")))])];
    const pick = g.parentId ? [g.parentId] : behind;
    if (!pick.length) { say("ไม่เจอกล่องหลังประตูนี้ที่จะรับงานต่อ"); return; }
    const st = stock[gid];
    const label = (g.data as { label?: string }).label || "ประตูนี้";
    // 📋 a 🎫 จองคิว gate that keeps its list (phase 7 item 262): the run asks it, one item per job, n = still free
    if (st?.list) { openRun(undefined, undefined, pick, { label, n: st.list.free, ask: gid }); return; }
    openRun(undefined, undefined, pick, { label, n: (st?.check ?? 0) || sitting(st) });
  };
  /** a saved run in the ▾ menu: ▶ runs it at once · ⚙ ปรับแต่ง (the run dialog with it loaded) / ลบ */
  const presetItem = (p: RunPreset) => ({
    label: `▶ ${p.name}`, onClick: () => quickRun(p), moreTitle: `ปรับแต่ง หรือลบ "${p.name}"`,
    more: [
      { label: "⚙ ปรับแต่ง…", onClick: () => openRun(undefined, p.id) },
      { label: "🗑 ลบ", danger: true, onClick: () => { if (window.confirm(`ลบแบบการรัน "${p.name}"?`)) deletePreset(p.id); } },
    ],
  });

  /** team web: the member's receiving machine is installed but off → open it (anvil-worker://), and look again soon */
  const wakeIfOff = () => {
    if (!TEAM || !teamLink?.worker || teamLink.worker.online) return false;
    wakeMachine();
    window.setTimeout(refreshTeamLink, 6000);
    window.setTimeout(refreshTeamLink, 15000);
    return true;
  };
  const startRun = async (ports: PortInput[], settings: RunSettings) => {
    setRunBusy(true);
    setRunFailed(null);
    // the member's receiving machine is off: open it (right away, while the press still counts for the browser)
    const waking = wakeIfOff();
    try {
      await persist();
      const v = await api.publish(name, flow);
      const inputs: RunInput[] = [];
      for (const p of ports) {
        for (const line of p.lines.split("\n").map((l) => l.trim()).filter(Boolean)) inputs.push({ box: p.box, port: p.port, data: { text: line } });
        for (const f of p.files) inputs.push({ box: p.box, port: p.port, items: [await api.upload(f)], data: null });
        // blank envelopes set by hand (a first box with no in-port: its starts), said as blank (phase 7 item 172)
        for (let i = 0; i < p.count; i++) inputs.push({ box: p.box, port: p.port, blank: true });
      }
      const r = await api.startRun(v.version_id, inputs, settings);
      watchRun(r.run_id); setRunOpen(false);
      setIssuesOpen(false);
      const note = TEAM && settings.workers?.length ? " · 🛡 บนเครื่องที่เลือก (ใช้โควตาของเครื่องนั้น)"
        : TEAM ? (teamLink?.worker?.online ? " · บนเครื่องของคุณ" : waking ? WAKING_NOTE : " · ⚠ เครื่องรับงานของคุณยังไม่ได้เปิด งานรออยู่")
        : await workerForRun();
      const fromInbox = r.from_inbox ? ` · เอาของที่รออยู่ ${r.from_inbox.toLocaleString()} ชิ้น` : "";
      if (r.from_inbox) setInboxWaiting({});
      const taken = r.runs ? r.runs.reduce((a, x) => a + x.taken, 0) : r.taken ?? 0;
      const facs = r.runs && r.runs.length > 1 ? ` · ${r.runs.length} โรงงาน (${r.runs.map((x) => x.flow).join(" · ")})` : "";
      // only what waits also goes with the run's settings now (phase 7 item 75): told by "no new pieces", not "no settings"
      const stockOnly = !settings.limits || inputs.length === 0;
      const atOnce = settings.limits ? ` · ทีละ ${settings.limits.at_once.toLocaleString()} งาน` : "";
      say((settings.wait ? `📡 เริ่มเฝ้ากล่องแล้ว${taken ? ` · หยิบของที่คาไป ${taken.toLocaleString()} ชิ้น` : " · ตอนนี้ยังไม่มีงานเข้ามา"}`
          + `${atOnce} · งานที่ไหลมาถึงจะหยิบไปทำเอง`
        : stockOnly ? `เริ่มทำของที่คาอยู่แล้ว${taken ? ` · เข้าไปก่อน ${taken.toLocaleString()} ชิ้น ที่เหลือเข้าเมื่อมีช่องว่าง` : ""}${atOnce}`
        // "ส่งครั้งเดียว / ส่งซ้ำ" (phase 7 item 207); a script may still send n sets
        : r.sets == null ? `เริ่มรันแล้ว ส่ง ${r.inputs} งาน ซ้ำในรอบเดียวจนถึงเงื่อนไขหยุด`
        : r.sets === 1 ? `เริ่มรันแล้ว ส่ง ${r.inputs} งาน`
        : `เริ่มรันแล้ว ส่ง ${r.inputs} งาน ${r.sets.toLocaleString()} ครั้ง`) + (!stockOnly && taken ? ` + ของที่คา ${taken.toLocaleString()} ชิ้น` : "")
        + facs + fromInbox + note);
      setStockSeq((x) => x + 1);
      if (!legendSeen.current) { legendSeen.current = true; setLegendOpen(true); window.setTimeout(() => setLegendOpen(false), 8000); }
    } catch (e) {
      say(`เริ่มรันไม่ได้: ${(e as Error).message}`);
      setRunFailed(`เริ่มรันไม่ได้: ${(e as Error).message}`);
    } finally {
      setRunBusy(false);
    }
  };
  // ▾ next to ▶ รัน: run right away with a saved setting, its test packets into the first box
  const quickRun = (p: RunPreset) => {
    if (!canRun()) return;
    // the AI the run window last picked, never a costly one by itself: Luna high (phase 7 item 182, owner 20 Nov 2026:
    // "ถ้าจะกดรันด้วย Astra จะต้องมี pop up เตือนด้วย" · ▾ sent none, and the machine's own gpt-6.2-astra ran)
    const pick = keptPick(RUN_AI_PICK);
    const ai = aiBody(pick);
    const said = `รันด้วย "${p.name}" · AI ${aiLabel(pick)}`;
    // "รันเฉพาะกรุ๊ป" (phase 7 item 101): the group's boxes as they are now
    const gNode = p.settings.group ? nodes.find((n) => n.id === p.settings.group && n.type === "group") : undefined;
    if (p.settings.group && !gNode) { say(`"${p.name}" รันกรุ๊ปที่ไม่มีในผังแล้ว · เปิดหน้าต่างรันแล้วเลือกกรุ๊ปใหม่`); return; }
    // "หลายกล่อง" (phase 7 item 131): the boxes it ticked; one deleted since is not run in its place by another
    const ticked = !gNode && p.settings.boxes?.length ? p.settings.boxes : null;
    if (ticked && ticked.some((b) => !nodes.some((n) => n.id === b && n.type === "box"))) {
      say(`"${p.name}" ติ๊กกล่องที่ไม่มีในผังแล้ว · เปิดหน้าต่างรันแล้วติ๊กใหม่`); return;
    }
    const gBoxes = gNode ? groupBoxes(nodes, gNode.id) : [];
    // the boxes of the run, for the rows of its limits (phase 7 item 190): a box deleted since has none
    const runBoxes = gNode ? gBoxes : ticked ?? (p.settings.from && p.settings.to ? [p.settings.from]
      : nodes.filter((n) => n.type === "box").map((n) => n.id));
    // hasNew: new pieces go in, their sets counted ("ส่งครั้งเดียว" / "ส่งซ้ำ"), else the waiting pieces taken (item 207)
    const settings = (hasNew: boolean) => toSettings(p.settings, hasNew, undefined,
      gNode && gNode.type === "group" ? { boxes: gBoxes, label: gNode.data.label } : undefined, runBoxes);
    const boxy = !!(gNode || ticked || (p.settings.from && p.settings.to));
    // saved before phase 7 item 172: new pieces, as ▾ ran them then · "ทั้งสองอย่าง" of a box or group is gone (item 233):
    // the new pieces it keeps, as the run window opens it
    const src0 = p.settings.src ?? "new";
    const src = boxy && src0 === "both" ? "new" : src0;
    // what waits / 📡 เฝ้ากล่อง: no new pieces (a whole factory takes what waits anywhere in it)
    const take: RunSettings = src === "new" ? {} : { take: boxy ? "first" : "all", ...(src === "wait" && boxy ? { wait: true as const } : {}) };
    if (src === "stock" || src === "wait") {
      say(said);
      startRun([], { ...settings(false), ...take, ...(ai ? { ai } : {}) });
      return;
    }
    const first = gNode ? groupEntries(gBoxes, nodes, edges) : ticked ? groupEntries(ticked, nodes, edges)
      : p.settings.from && p.settings.to ? [p.settings.from] : result?.entries ?? [];
    const ports: PortInput[] = first.flatMap((bid) => {
      const n = nodes.find((m) => m.id === bid);
      // the first port that takes new pieces (a start box may also get pieces sent back on another port)
      // a first box with no input at all just starts (port "") · one that takes pieces gets blank envelopes only when
      // the saved run says so (phase 7 item 172: a saved run used to put 1 in by itself)
      const port = n && n.type === "box" ? (n.data.inputs.length === 0 ? { id: "" }
        : n.data.inputs.find((q) => !result?.entry_ports || p.settings.from || gNode || ticked || result.entry_ports.includes(`${bid}:${q.id}`))) : undefined;
      return n && n.type === "box" && port ? [{ box: bid, port: port.id, lines: "", files: [], count: port.id === "" ? 1 : p.settings.blanks ?? 0 }] : [];
    }).slice(0, 1);
    if (!ports.length) { say("ผังนี้ไม่มีกล่องเริ่มต้น"); return; }
    if (!ports.some((x) => x.count > 0) && src === "new") {
      say(`"${p.name}" ไม่มีของใหม่ให้ใส่ (ระบบไม่ใส่ซองเปล่าให้เองแล้ว) · กด ⚙ ปรับแต่ง เพื่อพิมพ์ แนบไฟล์ หรือเลือก "📡 เฝ้ากล่อง"`);
      return;
    }
    say(said);
    const given = ports.filter((x) => x.count > 0);
    startRun(given, { ...settings(given.length > 0), ...take, ...(ai ? { ai } : {}) });
  };

  const cancelRun = async (id: string | null = runId) => {
    if (!id || !window.confirm("ยกเลิกรอบนี้? ของที่ยังไม่ได้ทำจะถูกทิ้ง (ถ้าอยากเก็บไว้รันต่อทีหลัง ใช้ \"หยุดรับงานใหม่\" แทน)")) return;
    try { const r = await api.cancelRun(id); say(`ยกเลิกแล้ว ตัดงานที่รออยู่ ${r.cancelled_jobs} งาน`); }
    catch (e) { say(`ยกเลิกไม่ได้: ${(e as Error).message}`); }
  };
  const stopRun = async (how: "finish" | "now", id: string | null = runId) => {
    if (!id) return;
    try {
      const r = await api.stopRun(id, how);
      say(how === "now" ? `หยุดทันทีแล้ว · เก็บงานไว้ ${r.held + r.taken_back} งาน กดรันต่อได้` : `หยุดรับงานใหม่แล้ว · งานที่ทำอยู่ทำต่อจนจบ เก็บไว้ ${r.held} งาน`);
    } catch (e) { say(`หยุดไม่ได้: ${(e as Error).message}`); }
  };
  const resumeRun = async (id: string | null = runId) => {
    if (!id) return;
    try {
      const r = await api.resumeRun(id);
      if (id === runId) setRun((x) => (x ? { ...x, state: "running" } : x));
      say(`รันต่อแล้ว ${r.resumed_jobs} งาน${TEAM ? "" : await workerForRun()}`);
    }
    catch (e) { say(`รันต่อไม่ได้: ${(e as Error).message}`); }
  };
  const closeRun = () => { if (run) { forgetRun(run.run_id); markClosed(run.run_id); } writeRunId(null); setRunId(null); setPulses(() => ({})); };
  // another flow was opened: the bar of a run of the old one is put away with that flow (the run itself goes on
  // at the Server) and comes back when that flow is opened again · owner's wet test 9 Nov 2026
  useEffect(() => {
    if (run && run.name !== name) {
      keepRunOf(run.name, run.run_id);
      writeRunId(null); setRunId(null); setPulses(() => ({}));
      // the run kept with this flow is the very one of the other flow (a piece it sent waits here): not its bar
      const back = runOf(name);
      if (back === run.run_id) keepRunOf(name, null);
      else if (back) { writeRunId(back); setRunId(back); }
      return;
    }
    if (!runId) { const back = runOf(name); if (back) { writeRunId(back); setRunId(back); } }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadSeq, run?.run_id]);

  // a team member's machine only works on that member's runs: not one of the machines for the owner's runs
  const onlineWorkers = (workers?.workers ?? []).filter((w) => w.online && w.approved && !w.member);
  const pendingCount = (workers?.workers ?? []).filter((w) => !w.approved && !w.member).length + pendingMembers;
  const onlineBusy = onlineWorkers.reduce((a, w) => a + (w.busy ?? 0), 0);

  // ---------- gates ----------
  // by id, not nodes.find: every valve and store gate asks this each time the board is told (phase 7 item 152)
  const nodeById = useMemo(() => new Map(nodes.map((n) => [n.id, n])), [nodes]);
  const valveOpen = useCallback((gid: string) => gateOpen(nodeById.get(gid), valves), [valves, nodeById]);
  const setValve = useCallback(async (gid: string, open: boolean) => {
    const isStore = nodes.some((n) => n.id === gid && n.type === "gate" && n.data.gtype === "store");
    const isCabinet = nodes.some((n) => n.id === gid && n.type === "gate" && n.data.gtype === "store" && n.data.config.mode === "cabinet");
    // the team web too turns the switch a run obeys, on the owner's Server (owner 30 Nov 2026 "แก้เลย": it only changed
    // how the valve is drawn, so it said open while the Server kept a switch shut and the news never reached 1.5)
    try {
      const r = await api.setValve(name, gid, open);
      setValves((v) => ({ ...v, [gid]: open }));
      say(isCabinet ? (open ? "🗂 ตู้เริ่มส่งเองแล้ว ตามลำดับใน Note เมื่อโรงงานปลายทางว่าง" : "🗂 ตู้หยุดส่งแล้ว ของรออยู่ในตู้")
        : isStore ? (open ? "เปิดช่องออกแล้ว กด ▶ ปล่อยออก เมื่อจะส่งของออกไปใช้" : "ปิดช่องออกแล้ว ของเก็บไว้ในกล่อง ยังไม่ออกไปไหน")
        : open ? `เปิดวาล์วแล้ว ของไหลเส้นนี้ได้${r.released ? ` (ปล่อย ${r.released} ชิ้น)` : ""}` : "ปิดวาล์วแล้ว ของจะไม่ไหลเส้นนี้ · ท่อจางลงให้รู้ว่าปิดอยู่");
    } catch (e) { say(`สั่ง${isStore ? "ช่องออก" : "วาล์ว"}ไม่ได้: ${(e as Error).message}`); }
  }, [name, say, setNodes, nodes]);
  const fireClock = async (gid: string) => {
    if (!result?.ok) { say("ผังยังมีจุดผิด แก้ก่อนทดสอบนาฬิกา"); return; }
    try {
      await persist();
      const r = await api.fireClock(name, gid, flow);
      watchRun(r.run_id); say("ยิงนาฬิกาแล้ว เริ่มรอบใหม่");
    } catch (e) { say(`ทดสอบนาฬิกาไม่ได้: ${(e as Error).message}`); }
  };
  const setSchedule = async (active: boolean) => {
    if (active && !result?.ok) { say("ผังยังมีจุดผิด แก้ก่อนเปิดใช้งานตามเวลา"); return; }
    try {
      if (active) await persist();
      setScheduleState(await api.setSchedule(name, active, active ? flow : undefined));
      say(active ? "เปิดใช้งานตามเวลาแล้ว Server จะเริ่มรอบให้เองตามนาฬิกา" : "หยุดทำงานตามเวลาแล้ว");
    } catch (e) { say(`ตั้งเวลาไม่ได้: ${(e as Error).message}`); }
  };
  // ---------- pipes to other factories (phase 7 10C) ----------
  const receiveIds = useMemo(() => nodes.filter((n) => n.type === "gate" && n.data.gtype === "receive").map((n) => n.id).join(","), [nodes]);
  const [inboxWaiting, setInboxWaiting] = useState<Record<string, number>>({});
  useEffect(() => { if (TEAM || !receiveIds) setInboxWaiting({}); }, [receiveIds]); // asked with the rest: "pulse"
  // a run the Server started by itself for this factory (pieces came in from another factory with "start by itself" on,
  // or the clock's time came): its run bar comes up here too, when no other run is being watched here and the bar
  // was not closed with ✕ before · phase 7 10C
  const runState = run && run.run_id === runId ? run.state : null;
  // asked only while no run that still goes is watched here (or being loaded)
  const wantsServerRun = !(runId && runState !== "finished" && runState !== "cancelled");
  const onServerRun = useRef<(sr: ServerRun) => void>(() => {});
  onServerRun.current = (sr) => {
    if (!sr || !wantsServerRun || sr.run_id === runId || closedRuns().includes(sr.run_id)) return;
    writeRunId(sr.run_id); setRunId(sr.run_id);
    say(sr.why === "clock" ? "ถึงเวลาตามนาฬิกา Server เริ่มรอบให้เองแล้ว" : sr.why === "inbox"
      ? "มีของจากโรงงานอื่นเข้ามา Server เริ่มรอบให้เองแล้ว" : "Server เริ่มรอบให้เองแล้ว");
  };

  // ---------- what the board asks the Server every few seconds (phase 7 item 98) ----------
  // One question every 3 s instead of six on six clocks: machines and members waiting, valves and clocks, pieces
  // waiting in inboxes, a run the Server started by itself. When nothing changed the Server says only "same" and
  // the last answer stands (put again, so a value changed here meanwhile is set back to what the Server has).
  // A Server from before item 98 (not started again yet) does not know the question: then the six are asked one by one.
  const pulseWants = useRef({ inbox: false, serverRun: false });
  pulseWants.current = { inbox: !!receiveIds, serverRun: wantsServerRun };
  const pulseNow = useRef<() => void>(() => {});
  // the team web: 📥 what waits in this flow's inboxes, every 5 s while it has one (phase 7 item 112, the team's report
  // 17 Nov 2026: "ป้าย 📥 N ชิ้นรออยู่ บนช่องรับไม่ขึ้นเลย แม้มีของรอ"); the Server of before item 112 does not know it: nothing shows
  useEffect(() => {
    if (!TEAM || !name || !receiveIds) return;
    let alive = true;
    const look = () => api.inbox(name).then((r) => { if (alive) setInboxWaiting(ifNew(r.waiting)); }, () => { /* offline or an older Server */ });
    look();
    const t = setInterval(look, 5000);
    return () => { alive = false; clearInterval(t); };
  }, [name, receiveIds]);
  // the team web: the valve switches of this flow on the owner's Server, every 5 s while it has a valve or a 📥
  // กล่องเก็บของ (owner 30 Nov 2026: the screen showed only how a valve was drawn, not what a run obeys)
  const switchIds = useMemo(() => nodes.filter((n) => n.type === "gate" && (n.data.gtype === "valve" || n.data.gtype === "store"))
    .map((n) => n.id).join(","), [nodes]);
  useEffect(() => {
    if (!TEAM || !name || !switchIds) return;
    let alive = true;
    const look = () => api.valves(name).then((r) => { if (alive) setValves(ifNew(r)); }, () => { /* offline, view only or an older Server */ });
    look();
    const t = setInterval(look, 5000);
    return () => { alive = false; clearInterval(t); };
  }, [name, switchIds]);
  // the team web: the runs of this flow that go, whoever pressed ▶ (phase 8 item 275)
  useEffect(() => {
    if (!TEAM || !name || !teamLinked) return;
    let alive = true;
    const look = () => api.going(name).then((r) => { if (alive) setGoing(ifNew({ flow: name, runs: r.runs })); }, () => { /* offline or an older Server */ });
    look();
    const stop = every(look, 3000);
    return () => { alive = false; stop(); };
  }, [name, teamLinked]);
  useEffect(() => {
    if (TEAM) return; // the team web has no machines or runs of its own (its valves: just above)
    let alive = true, legacy = false, busy = false;
    let last: BoardPulse | null = null;
    const put = (r: BoardPulse) => {
      if (r.workers) setWorkers(ifNew<WorkersState | null>(r.workers));
      if (r.pending_members !== undefined) setPendingMembers(r.pending_members);
      if (r.valves) setValves(ifNew(r.valves));
      if (r.schedule) setScheduleState(ifNew<{ active: boolean; next: Record<string, string> } | null>(r.schedule));
      if (r.inbox) setInboxWaiting(ifNew(r.inbox.waiting));
      if (r.server_run) onServerRun.current(r.server_run.run);
      if (r.going) { const runs = r.going.runs; setGoing(ifNew({ flow: name, runs })); }  // an older Server does not say it
    };
    const oneByOne = async (parts: PulsePart[]): Promise<BoardPulse> => {
      const r: BoardPulse = { v: "" };
      const ask = async <T,>(want: boolean, f: () => Promise<T>, keep: (x: T) => void) => {
        if (!want) return;
        try { keep(await f()); } catch { /* server offline */ }
      };
      await Promise.all([
        ask(parts.includes("workers"), () => api.workers(), (x) => { r.workers = x; }),
        ask(parts.includes("workers"), () => api.members(), (x) => { r.pending_members = x.members.filter((m) => m.status === "pending").length; }),
        ask(parts.includes("valves"), () => api.valves(name), (x) => { r.valves = x; }),
        ask(parts.includes("valves"), () => api.schedule(name), (x) => { r.schedule = x; }),
        ask(parts.includes("inbox"), () => api.inbox(name), (x) => { r.inbox = x; }),
        ask(parts.includes("server_run"), () => api.serverRun(name), (x) => { r.server_run = x; }),
        ask(parts.includes("going"), () => api.going(name), (x) => { r.going = x; }),
      ]);
      return r;
    };
    const tick = async () => {
      if (busy) return;
      busy = true;
      try {
        const w = pulseWants.current;
        const parts: PulsePart[] = ["workers", ...(name ? ["valves" as const, "going" as const] : []), ...(name && w.inbox ? ["inbox" as const] : []),
          ...(name && w.serverRun ? ["server_run" as const] : [])];
        let r: BoardPulse;
        if (legacy) r = await oneByOne(parts);
        else {
          try {
            r = await api.pulse(name || "-", parts, last?.v ?? "");
            if (r.same && last) r = last;
          } catch (e) {
            if (!/not found|^404$/i.test((e as Error).message)) return; // offline: asked again on the next tick
            legacy = true;
            r = await oneByOne(parts);
          }
        }
        if (!alive) return;
        last = r.v ? r : null;
        put(r);
      } finally { busy = false; }
    };
    pulseNow.current = () => { void tick(); };
    tick();
    const stop = every(tick, 3000);
    return () => { alive = false; stop(); pulseNow.current = () => {}; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [name]);
  // asked again at once when what it needs changed: a receive gate added, a run started, opened or ended
  useEffect(() => { pulseNow.current(); }, [receiveIds, runId, runOpen, runState]);
  const clearInbox = async (gid: string) => {
    try {
      const r = await api.clearInbox(name, gid);
      setInboxWaiting((w) => ({ ...w, [gid]: 0 }));
      say(`ทิ้งของที่รออยู่แล้ว ${r.thrown.toLocaleString()} ชิ้น`);
    } catch (e) { say(`ทิ้งไม่ได้: ${(e as Error).message}`); }
  };
  /** "นำเข้าไฟล์ / โฟลเดอร์" on a receive gate: upload, then each file (or the whole folder) waits as a piece */
  const importInbox = async (gid: string, files: { file: File; path: string }[], folder: string | null) => {
    const items = [];
    for (const f of files) items.push({ ...(await api.upload(f.file)), name: f.path });
    const pieces = folder ? [{ items, data: { folder } }] : items.map((it) => ({ items: [it], data: null }));
    const r = await api.importInbox(name, gid, pieces, folder ? `โฟลเดอร์ ${folder}` : "นำเข้าไฟล์");
    if (r.waiting) setInboxWaiting((w) => ({ ...w, [gid]: (w[gid] ?? 0) + r.waiting }));
    setStockSeq((x) => x + 1);
    say(r.taken ? `นำเข้าแล้ว ${r.taken.toLocaleString()} ชิ้น · รอบที่รันอยู่รับไปทำต่อทันที`
      : `นำเข้าแล้ว ${r.waiting.toLocaleString()} ชิ้น รออยู่ในช่องรับ · กด ▶ รัน แล้วเลือก "ทำต่อของที่คาอยู่" (หรือเปิด "เริ่มรันเองเมื่อมีของเข้า")`);
    return r;
  };
  const openFactory = (n: string) => { if (!TEAM && n && n !== name) openProject(n); };

  // ---------- 📝 Notes of the factory (phase 7 item 17) ----------
  const [notes, setNotes] = useState<NoteDoc[] | null>(null);
  boardNotes.current = notes;  // 📋 a copy carries the Notes its boxes have (item 227)
  const [notesErr, setNotesErr] = useState("");
  const [noteOpen, setNoteOpen] = useState<string | null>(null);
  const [noteLit, setNoteLit] = useState<string | null>(null);
  const [notesSeq, setNotesSeq] = useState(0);
  const notesFor = useRef("");
  useEffect(() => {
    if (notesFor.current !== name) { notesFor.current = name; setNotes(null); setNoteOpen(null); }
    if (TEAM && !teamLinked) { setNotes([]); return; }
    let alive = true;
    // asked again every 15 s: an Agent may have changed one during a run, someone else may have saved one
    const tick = () => api.notes(name).then((r) => { if (alive) { setNotes(ifNew<NoteDoc[] | null>(r.notes)); setNotesErr(""); } })
      .catch((e) => { if (alive) setNotesErr(`โหลด Note ไม่ได้: ${(e as Error).message}`); });
    tick();
    const stop = every(tick, 15000);
    return () => { alive = false; stop(); };
  }, [name, teamLinked, notesSeq, run?.jobs.DONE]);
  const canEditNotes = !viewOnly && (TEAM ? !!teamCanRun : true);
  const noteUses = (nid: string) => nodes.flatMap((n) => (n.type === "box" && n.data.notes?.some((r) => r.id === nid)
    ? [{ box: n.id, label: n.data.label, mode: n.data.notes.find((r) => r.id === nid)!.mode }] : []));
  const setBoxNotes = (boxId: string, f: (refs: NoteRef[]) => NoteRef[]) => {
    const box = nodes.find((n) => n.id === boxId);
    if (box?.type !== "box") return;
    onNodeData(boxId, { notes: f(box.data.notes ?? []) });
  };
  const notesEdit = canEditNotes ? {
    stick: (boxId: string, nid: string) => {
      const box = nodes.find((n) => n.id === boxId);
      const nm = notes?.find((x) => x.id === nid)?.name ?? "Note";
      if (box?.type !== "box") return;
      if (box.data.notes?.some((r) => r.id === nid)) { say(`"${nm}" แปะที่ ${box.data.label} อยู่แล้ว`); return; }
      setBoxNotes(boxId, (refs) => [...refs, { id: nid, mode: "r" }]);
      say(`แปะ Note "${nm}" ที่ ${box.data.label} แล้ว · Agent อ่านอย่างเดียว (กดป้ายเพื่อให้แก้ได้)`);
    },
    mode: (boxId: string, nid: string, mode: NoteRef["mode"]) => setBoxNotes(boxId, (refs) => refs.map((r) => (r.id === nid ? { ...r, mode } : r))),
    off: (boxId: string, nid: string) => setBoxNotes(boxId, (refs) => refs.filter((r) => r.id !== nid)),
  } : undefined;
  const createNote = async () => {
    const taken = new Set((notes ?? []).map((n) => n.name));
    let k = (notes?.length ?? 0) + 1;
    while (taken.has(`Note ${k}`)) k++;
    try { const n = await api.createNote(name, `Note ${k}`, ""); setNotes((x) => [...(x ?? []), n]); setNoteOpen(n.id); }
    catch (e) { say(`สร้าง Note ไม่ได้: ${(e as Error).message}`); }
  };

  // ---------- the left tab: projects | parts (phase 7 10F; the Notes are the last part of "ชิ้นส่วน") ----------
  const [leftTab, setLeftTabState] = useState<SideTab>(() => {
    try { const v = localStorage.getItem("anvil.left.tab"); return v === "parts" || v === "notes" ? "parts" : "projects"; } catch { return "projects"; }
  });
  const setLeftTab = (t: SideTab) => { setLeftTabState(t); try { localStorage.setItem("anvil.left.tab", t); } catch { /* private window */ } };
  const [overview, setOverview] = useState<ProjectRow[] | null>(null);
  const [overviewErr, setOverviewErr] = useState("");
  const [overviewGroups, setOverviewGroups] = useState<ProjectGroup[]>([]);
  const showList = leftOpen && leftTab === "projects" && (!TEAM || teamLinked);
  useEffect(() => {
    if (!showList) return; // asked only while the list is on screen
    let alive = true;
    const tick = () => api.projectsOverview()
      .then((r) => { if (alive) { setOverview(ifNew<ProjectRow[] | null>(r.projects)); setOverviewGroups(ifNew(r.groups ?? [])); setOverviewErr(""); } })
      .catch((e) => { if (alive) setOverviewErr(`โหลดรายการไม่ได้: ${(e as Error).message}`); });
    tick();
    const stop = every(tick, 6000);
    return () => { alive = false; stop(); };
  }, [showList, name]);
  /** ⏸ / ▶ the factory open now (phase 7 item 251): said on screen, the list shows it at once */
  const powerFactory = async (n: string, on: boolean) => {
    try {
      await projectsApi.power(n, on);
      say(on ? `▶ เปิดโรงงาน ${n} แล้ว` : `⏸ ปิดโรงงาน ${n} แล้ว · รันไม่ได้และ Server ไม่เข้าไปตรวจ จนกว่าจะกดเปิด`);
      const r = await api.projectsOverview();
      setOverview(r.projects);
      setOverviewGroups(r.groups ?? []);
    } catch (e) {
      say((e as Error).message);
    }
  };
  /** another project from the left tab: one flow at a time, the one open now is closed first (openProject
   *  replaces it and asks about unsaved changes; the team web fetches the owner's flow first) */
  const openFromTab = async (n: string) => {
    setStockOpen(null);
    if (!TEAM) { openProject(n); return; }
    try {
      const r = await openTeamFlow(n);
      refreshTeamLink();
      openProject(r.name);
      if (r.missing) say(`ไฟล์แนบหาย ${r.missing} ไฟล์ (ที่เครื่องหัวหน้าหาไม่เจอ)`);
    } catch (e) { say(`เปิดไม่ได้: ${(e as Error).message}`); }
  };

  // renamed while open here (phase 7 item 84: by the owner or by someone in the team): go along with it
  useEffect(() => {
    const to = live.closedTo;
    if (!to) return;
    say(`โรงงานนี้เปลี่ยนชื่อเป็น "${to}" แล้ว · เปิดชื่อใหม่ให้แล้ว`);
    openFromTab(to);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [live.closedTo]);

  // ---------- work sitting at the boxes over every run (phase 7 10E, owner 10 Nov 2026: "งานเรามันเป็นงานต่อเนื่อง") ----------
  const [stock, setStock] = useState<Record<string, StockBox>>({});
  const [stockOpen, setStockOpen] = useState<string | null>(null);
  // the window shows what waits for the box ("👁 ดู" next to "▶ ทำต่อ"), not what sits at it
  const [stockWaiting, setStockWaiting] = useState(false);
  /** the piece "ดูแฟ้มใน 6.4" in the run window opens the store at (phase 7 item 116) */
  const [stockFocus, setStockFocus] = useState<string | undefined>(undefined);
  const [stockSeq, setStockSeq] = useState(0);
  const stockFor = useRef("");
  // asked again whenever the watched run moves on (a box finished, a run stopped), else every 10 s
  // … and when a job gives up: its files may have gone down its ⚠ ทางของงานพัง into a store (phase 7 item 116)
  // (the counts at most every STOCK_EVERY, phase 7 item 147; a run that starts or stops is asked about at once)
  const stockMoves = useCalmKey(`${viewRun?.jobs.DONE ?? 0}|${viewRun?.jobs.HELD ?? 0}|${viewRun?.jobs.CANCELLED ?? 0}|${(viewRun?.jobs.FAILED ?? 0) + (viewRun?.jobs.DEAD ?? 0)}`, STOCK_EVERY);
  const stockKey = `${viewRun?.run_id}|${viewRun?.state}|${stockMoves}`;
  useEffect(() => {
    if (stockFor.current !== name) { stockFor.current = name; setStock({}); }
    if (TEAM && !teamLinked) { setStock({}); return; }
    let alive = true;
    const tick = () => api.stock(name).then((r) => { if (alive) setStock(ifNew(r.boxes)); }).catch(() => {});
    tick();
    const stop = every(tick, 10000);
    return () => { alive = false; stop(); };
  }, [name, teamLinked, stockKey, stockSeq]);
  const canRunBox = TEAM ? teamCanRun : true;
  /** the run being watched is one this person may stop (the owner: any · a team member: their own) */
  const ownRun = !!run && run.name === name && (TEAM ? !!teamCanRun && run.mine !== false : true);
  /** the runs of this flow this person may stop that still go (or wait stopped, with work kept): the one on the run
   *  bar and the others (see ALSO_RUNS), in the order they started */
  const stoppable = (r: RunStatus) => goingState(r.state) || (r.state === "stopped" && (r.jobs.HELD ?? 0) > 0);
  const myRuns = [...(ownRun && stoppable(run!) && !othersRun(run!.run_id) ? [run!] : []),
    ...alsoList.filter((r) => stoppable(r) && !othersRun(r.run_id) && (TEAM ? !!teamCanRun && r.mine !== false : true))]
    .sort((a, b) => a.created_at.localeCompare(b.created_at)); // รอบ 1 = the one started first
  /** runs of this flow somebody else pressed ▶ on, that go now: drawn on the canvas, said by name in the toolbar. The
   *  owner may stop one from its menu (named), never from the red ⏹, which is for their own */
  const othersGoing = goingHere.filter((g) => !g.mine).map((g) => ({ ...g, run: g.run_id === run?.run_id ? run : alsoRuns[g.run_id] }));
  const othersNames = [...new Set(othersGoing.map((g) => g.who))].join(", ");
  // boxes but no group: the boxes ticked in "หลายกล่อง" (phase 7 item 131)
  const runWhat = (r: RunStatus) => (r.range ? (r.range.group != null ? `กรุ๊ป ${r.range.group}` : r.range.boxes != null ? `${r.range.boxes} กล่องที่ติ๊ก`
    : r.range.from === r.range.to ? `กล่อง ${label(r.range.from)}`
    : `${label(r.range.from)} → ${label(r.range.to ?? "")}`) : "ทั้งผัง");
  const runProgress = (r: RunStatus) => (r.state === "stopped" ? `หยุดไว้ ${r.jobs.HELD ?? 0} งาน` : r.state === "stopping" ? "กำลังหยุด"
    // 📡 เฝ้ากล่อง (เดิม ⏳ รอรับงาน, phase 7 item 172, owner: "ไม่งั้นคนกดรันจะคิดว่าตัวเองค้าง ควรมีอะไรบางอย่างเขียนว่ากำลังรองาน")
    : r.state === "waiting" && r.series?.wait ? `⏳ กำลังรองาน · เสร็จ ${r.jobs.DONE ?? 0}`
    : `${r.series?.wait ? "เฝ้ากล่อง · " : ""}ทำอยู่ ${r.jobs.CLAIMED ?? 0} · รอ ${r.jobs.READY ?? 0} · เสร็จ ${r.jobs.DONE ?? 0}`);
  /** "▶" on a box opens the run dialog set to that box alone, working on what waits for it, so the AI is picked like any
   *  run (owner 12 Nov 2026: "ถ้ารันจากตรงนี้ มันจะใช้ astra สูงสุดเลย แทนที่จะเลือกโมเดลได้") · see openRun */

  /** "▶ ปล่อยออก" on a 📥 กล่องเก็บของ (phase 7 item 49): what is kept there goes along its pipe to the end of the flow */
  const releaseStore = async (gate: string) => {
    if (!canRun()) return;
    const label = nodes.find((n) => n.id === gate)?.data.label ?? gate;
    const kept = stock[gate]?.release ?? 0;
    if (!window.confirm(`ปล่อยของ ${kept.toLocaleString()} ชิ้นออกจาก ${label}?\nของจะไหลไปตามท่อ "ปล่อยออก" จนสุดผัง (กล่อง Agent ต่อจากนี้จะใช้โควตา AI) และหายจากกล่องนี้`)) return;
    setRunBusy(true);
    const waking = wakeIfOff();
    try {
      await persist();
      const v = await api.publish(name, flow);
      const r = await api.releaseStore(v.version_id, gate);
      watchRun(r.run_id);
      setIssuesOpen(false);
      const note = TEAM ? (teamLink?.worker?.online ? " · บนเครื่องของคุณ" : waking ? WAKING_NOTE : " · ⚠ เครื่องรับงานของคุณยังไม่ได้เปิด งานรออยู่")
        : await workerForRun();
      say(`▶ ปล่อยของออกจาก ${label} ${r.inputs.toLocaleString()} ชิ้น${note}`);
      setStockSeq((x) => x + 1);
    } catch (e) {
      say(`ปล่อยไม่ได้: ${(e as Error).message}`);
    } finally {
      setRunBusy(false);
    }
  };
  /** "ดูด" (move) / "ก๊อปปี้" finished pieces at a node into a 📥 กล่องเก็บของ its pipe leads to, with no run (phase 7
   *  phase 7 item 53, owner 11 Nov 2026: "กดดูดไปได้เลยโดยไม่ต้องรัน" · "คือมีดูด กับก๊อปปี้"). The flow as it is now (the new pipe
   *  to the store) is saved and made a version first, like ▶ ปล่อยออก. pick: these pieces, or ALL that can go. */
  const toStore = async (node: string, store: string, pick: Pick, move: boolean): Promise<boolean> => {
    const what = move ? "ดูด" : "ก๊อปปี้";
    try {
      await persist();
      const v = await api.publish(name, flow);
      const r = await api.stockToStore(name, { version_id: v.version_id, node, store, move, ...pick });
      const n = (move ? r.moved : r.copied) ?? 0;
      const toBox = nodes.find((x) => x.id === store)?.type === "box";
      say(n && toBox ? `${what}ไปรอที่ ${label(store)} แล้ว ${n.toLocaleString()} ชิ้น · กด ▶ ที่ ${label(store)} เมื่อจะให้ทำ${move ? " · หายจากกล่องนี้แล้ว" : " · ของเดิมยังเก็บไว้"}`
        : n ? `${what}เข้า ${label(store)} แล้ว ${n.toLocaleString()} ชิ้น${move ? " · หายจากกล่องนี้แล้ว" : " · ของเดิมยังอยู่ที่กล่องนี้"}`
        : `ไม่มีชิ้นที่${what}ได้ (ต้องเป็นของที่เสร็จแล้ว และออกทางขาที่ต่อไป ${label(store)})`);
      setStockSeq((x) => x + 1);
      return true;
    } catch (e) {
      say(`${what}ไม่ได้: ${(e as Error).message}`);
      return false;
    }
  };
  /** "🗄 แบ็กอัป" (phase 7 item 163, owner 19 Nov 2026: "แค่เลือกว่าจะ backup ไปกล่องไหน (โดยไม่ต้องต่อท่อ …)"): a copy
   *  of pieces sitting at node into a 🗄 กล่อง Backup of this flow. The flow as it is now (a backup box just put down)
   *  is saved and made a version first, like ดูด / ก๊อปปี้. */
  const backupTo = async (node: string, backup: string, pick: Pick): Promise<boolean> => (await backupPieces(node, backup, pick)) !== null;
  /** the same, telling how many went in (null: it could not be done; what happened is said) */
  const backupPieces = async (node: string, backup: string, pick: Pick): Promise<number | null> => {
    try {
      await persist();
      const v = await api.publish(name, flow);
      const r = await api.stockBackup(name, { version_id: v.version_id, node, backup, ...pick });
      const also = r.already ? ` · ${r.already.toLocaleString()} ชิ้นมีใน ${label(backup)} อยู่แล้ว ไม่เก็บซ้ำ` : "";
      say(r.backed_up ? `แบ็กอัปเข้า ${label(backup)} แล้ว ${r.backed_up.toLocaleString()} ชิ้น · ของเดิมยังอยู่ที่ ${label(node)}${also}`
        : r.already ? `ไม่มีอะไรต้องแบ็กอัป: ${r.already.toLocaleString()} ชิ้นนี้มีใน ${label(backup)} อยู่แล้ว` : "ไม่มีชิ้นที่แบ็กอัปได้");
      setStockSeq((x) => x + 1);
      return r.backed_up;
    } catch (e) {
      say(`แบ็กอัปไม่ได้: ${(e as Error).message}`);
      return null;
    }
  };
  /** "BAK" on a box (bak.ts, owner 29 Nov 2026): a 🗄 กล่อง Backup put beside it, named like it ("(2)" … when one has
   *  that name), then everything sitting there copied in. The copy waits for the page to be drawn with the new box,
   *  so the flow saved and made a version first has it. Nothing went in (only work not done yet, or it failed): the
   *  new box is taken away again, so no empty box is left behind. */
  const [bakOf, setBakOf] = useState<{ from: string; backup: string; going?: true } | null>(null);
  const bakBox = (id: string) => {
    if (bakOf) return;
    const src = nodes.find((n) => n.id === id);
    if (!src) return;
    const g = { ...bakGate(nodes, src), selected: true };
    const out = [...nodes.map((n) => ({ ...n, selected: false })), g];
    replaceAll(src.parentId ? fitGroupInside(out, src.parentId) : out, edges);
    setBakOf({ from: id, backup: g.id });
  };
  useEffect(() => {
    if (!bakOf || bakOf.going || !nodes.some((n) => n.id === bakOf.backup)) return;
    const { from, backup } = bakOf;
    setBakOf({ from, backup, going: true }); // once: the page is drawn again while it goes
    backupPieces(from, backup, ALL).then((n) => {
      if (!n) {
        setNodes((ns) => ns.filter((x) => x.id !== backup));
        if (n === 0) say(`ไม่มีชิ้นที่แบ็กอัปได้ที่ ${label(from)} (ต้องเป็นงานที่เสร็จแล้ว) · จึงไม่ได้วางกล่อง Backup ไว้`);
      }
      setBakOf(null);
    });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bakOf, nodes]);
  /** "↩ คืนที่เดิม" ("เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ"): copies in a 🗄 กล่อง Backup go back to where each one sat,
   *  waiting for the boxes it waited for then. move: the copies that went back are gone from the backup (item 167),
   *  else they stay there too. Saved and made a version first. */
  const restoreBackup = async (backup: string, pick: Pick, move: boolean): Promise<boolean> => {
    try {
      await persist();
      const v = await api.publish(name, flow);
      const r = await api.stockRestore(name, { version_id: v.version_id, backup, move, ...pick });
      const notes = [r.already ? `${r.already.toLocaleString()} ชิ้นยังอยู่ที่เดิม ไม่คืนซ้ำ` : "",
        r.stayed ? `${r.stayed.toLocaleString()} ชิ้นคืนไม่ได้ (กล่องหรือขาออกเดิมไม่มีในผังแล้ว)` : ""].filter(Boolean).join(" · ");
      // item 185: with "ลบสำเนา" the copy goes once the piece put back went on (never before: thrown away there, it stays)
      const copies = r.drop_later ? `สำเนา ${r.drop_later.toLocaleString()} ชิ้นจะหายจาก ${label(backup)} เองเมื่อกล่องถัดไปรับงานไปแล้ว` : "สำเนายังเก็บไว้";
      const took = Object.entries(r.took_before ?? {}).map(([b, n]) => `${b} เคยรับไปแล้ว ${n.toLocaleString()} ชิ้น (ส่งให้อีกครั้ง)`).join(" · ");
      say(r.restored ? `คืนที่เดิมแล้ว ${r.restored.toLocaleString()} ชิ้น · รอกล่องถัดไปเหมือนตอนแบ็กอัป · ${copies}${took ? ` · ${took}` : ""}${notes ? ` · ${notes}` : ""}`
        : notes ? `ไม่ได้คืน: ${notes}` : "ไม่มีชิ้นที่คืนได้");
      setStockSeq((x) => x + 1);
      return true;
    } catch (e) {
      say(`คืนที่เดิมไม่ได้: ${(e as Error).message}`);
      return false;
    }
  };
  /** "↻ ทำใหม่ที่ …" (phase 7 item 173): failed pieces kept in a 📥 กล่องเก็บของ go back to the way in of the box that
   *  failed, waiting for "▶" there. Saved and made a version first, so the box's fix is what does it again. */
  const redoFailed = async (store: string, pick: Pick, box?: string): Promise<boolean> => {
    try {
      await persist();
      const v = await api.publish(name, flow);
      // box (phase 7 item 196): a piece held on purpose goes to the box the owner picked, on its own story
      const r = await api.stockRedo(name, { version_id: v.version_id, store, ...pick, ...(box ? { box } : {}) });
      const sent = Object.entries(r.to).map(([b, n]) => `${b} ${n.toLocaleString()} งาน`).join(", ");
      const notes = [r.already ? `${r.already.toLocaleString()} งานถูกส่งกลับไปก่อนหน้านี้แล้ว` : "",
        ...[...new Set(r.stayed.map((x) => x.why))].map((why) => `${r.stayed.filter((x) => x.why === why).length.toLocaleString()} งานยังอยู่ที่นี่: ${why}`)]
        .filter(Boolean).join(" · ");
      say(r.jobs ? `ส่งกลับไปรอทำใหม่แล้ว: ${sent} · กด ▶ ที่กล่องนั้นเมื่อจะให้ทำ${notes ? ` · ${notes}` : ""}`
        : notes ? `ไม่ได้ส่ง: ${notes}` : "ไม่มีงานพังที่ส่งกลับได้");
      setStockSeq((x) => x + 1);
      return true;
    } catch (e) {
      say(`ส่งกลับไปทำใหม่ไม่ได้: ${(e as Error).message}`);
      return false;
    }
  };
  /** a gate at the end (valve, OR) becomes a 📥 กล่องเก็บของ, same id: what sits there stays with it */
  const makeStore = (gate: string) => {
    const r = asStore(nodes, edges, gate);
    replaceAll(r.nodes, r.edges);
    window.setTimeout(() => updateInternals(gate), 0);
    if (!TEAM && gate in valves) { // a valve's old switch would carry over: the new box starts with its way out closed
      setValves((v) => ({ ...v, [gate]: false }));
      api.setValve(name, gate, false).catch(() => {});
    }
    say("เปลี่ยนเป็นกล่องเก็บของแล้ว · ของที่เคยคาอยู่ยังอยู่ · ช่องออกปิดไว้ · กดบันทึกเพื่อเก็บผัง");
  };

  const addGate = (kind: string) => {
    const { parentId, position } = placeFor(nodeSize(newGate(kind, { x: 0, y: 0 })));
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
    const mark = stickerOfKind(kind);
    if (mark) addSticker(mark); else if (kind === "box") addBox(); else if (kind === "group") addGroup(); else addGate(kind);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodes, edges]);
  const dropPart = useCallback((kind: string, clientX: number, clientY: number) => {
    const p = rf.screenToFlowPosition({ x: clientX, y: clientY });
    const mark = stickerOfKind(kind);
    if (mark) {
      // a sticker lands centred on the pointer, on the canvas itself even over a group (never in one, newSticker)
      const s = nodeSize(newSticker(mark, { x: 0, y: 0 }));
      const st = { ...newSticker(mark, { x: p.x - s.w / 2, y: p.y - s.h / 2 }), selected: true };
      replaceAll([...nodes.map((n) => ({ ...n, selected: false })), st], edges);
      return;
    }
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
    // dropped into a group: not onto its port names (item 141)
    if (parent?.type === "group") made.position = placeInGroup(parent.data, nodeSize(parent).w, at, nodeSize(made as AnvilNode));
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
  // a sticker has no work and no machine, like a gate
  const worksHere = selectedNode && (selectedNode.type === "box" || selectedNode.type === "group") ? selectedNode : null;
  const selectedCrew = liveView && worksHere ? liveView.crew[worksHere.id] : undefined;
  const machinesFocus = worksHere ? {
    label: worksHere.data.label,
    needs: worksHere.type === "box" ? [...new Set([...(worksHere.data.requires ?? []),
      ...(["agent", "agent-python"].includes(worksHere.data.executor.type) ? [worksHere.data.executor.provider ?? "codex"] : [])])] : [],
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
  const placeFor = useCallback((s: { w: number; h: number }): { parentId?: string; position: { x: number; y: number } } => {
    if (selectedNode?.type === "group" && !selectedNode.data.collapsed) {
      const inside = nodes.filter((n) => n.parentId === selectedNode.id).length;
      // beside the port names, not on them (item 141)
      const left = groupSides(selectedNode.data).left;
      const at = { x: left + (inside % 3) * 30, y: ZONE_TOP + 18 + (inside % 5) * 30 };
      return { parentId: selectedNode.id, position: placeInGroup(selectedNode.data, nodeSize(selectedNode).w, at, s) };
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
    const { parentId, position } = placeFor(nodeSize(newBox({ x: 0, y: 0 })));
    const b = { ...newBox(position, parentId), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), b], edges);
  };
  const addSticker = (mark: StickerMark) => {
    // in the middle of the canvas as it shows, over a group or not (never in one, newSticker)
    const s = nodeSize(newSticker(mark, { x: 0, y: 0 }));
    const r = document.querySelector(".react-flow")?.getBoundingClientRect();
    const p = rf.screenToFlowPosition({ x: (r?.left ?? 0) + (r?.width ?? 800) / 2, y: (r?.top ?? 0) + (r?.height ?? 600) / 2 });
    const st = { ...newSticker(mark, { x: p.x - s.w / 2, y: p.y - s.h / 2 }), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), st], edges);
  };
  const addGroup = () => {
    const { parentId, position } = placeFor(nodeSize(newGroup({ x: 0, y: 0 })));
    const g = { ...newGroup(position, parentId), selected: true };
    replaceAll([...nodes.map((n) => ({ ...n, selected: false })), g], edges);
  };
  const doGroup = () => {
    const r = groupSelection(nodes, edges, sel.nodes);
    if ("error" in r) { say(r.error); return; }
    replaceAll(r.nodes, r.edges);
    say("จับกรุ๊ปแล้ว ท่อที่ข้ามขอบถูกต่อผ่านพอร์ตของกรุ๊ปให้อัตโนมัติ");
  };
  const canArrange = sel.nodes.length >= 2 || (selectedNode?.type === "group" && !selectedNode.data.collapsed);
  const doArrange = () => {
    const r = arrangeNodes(nodes, edges, sel.nodes);
    if ("error" in r) { say(r.error); return; }
    replaceAll(r.nodes, edges);
    say(`จัดเรียงแล้ว ${r.moved} ชิ้น ตามลำดับงานจากซ้ายไปขวา · ไม่ชอบกด Ctrl+Z ย้อนได้`);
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
    setNodes((ns) => {
      let out = applyVisibility(ns.map((n) => {
        if (n.id !== gid || n.type !== "group") return n;
        if (!n.data.collapsed) {
          const size = nodeSize(n);
          return { ...n, width: COLLAPSED_W, height: groupPortsHeight(n.data), data: { ...n.data, collapsed: true, expanded: size } };
        }
        const size = n.data.expanded ?? { w: 420, h: 260 };
        return { ...n, width: size.w, height: size.h, data: { ...n.data, collapsed: false } };
      }));
      // a group opened inside another group: the groups around it grow to hold it, never smaller (phase 7 item 242:
      // Nu's "ทีมนักเขียน" kept folded inside Nu spilled out of Nu's frame when opened)
      const opened = out.find((n) => n.id === gid);
      if (opened?.type === "group" && !opened.data.collapsed) {
        for (let p = opened.parentId; p; p = out.find((n) => n.id === p)?.parentId) out = fitGroupInside(out, p);
      }
      return out;
    });
    window.setTimeout(() => updateInternals(gid), 0);
  }, [setNodes, updateInternals]);

  // counted once per change of the board (each group reads its number at every look, phase 7 item 97)
  const groupCounts = useMemo(() => {
    const kind = new Map(calmNodes.map((n) => [n.id, n.type]));
    const inside = new Map<string, number>(), lying = new Map<string, number>();
    for (const g of calmNodes) if (g.type === "group") {
      if (g.data.collapsed) inside.set(g.id, [...descendants(g.id, calmNodes)].filter((id) => kind.get(id) === "box").length);
      else lying.set(g.id, lyingOn(calmNodes, g.id).length);
    }
    return { inside, lying };
  }, [calmNodes]);
  const countInside = useCallback((gid: string) => groupCounts.inside.get(gid) ?? 0, [groupCounts]);

  // ---- into a group (owner 10 Nov 2026: a box dragged onto a group did not move or collapse with it)
  const nameOf = (id: string) => nodes.find((n) => n.id === id)?.data.label ?? "";
  const putInto = (ids: string[], gid: string) => {
    if (viewOnly) return;
    const r = moveIntoGroup(nodes, edges, ids, gid);
    if ("error" in r) { say(r.error); return; }
    replaceAll(r.nodes, r.edges);
    window.setTimeout(() => updateInternals([gid, ...ids]), 0);
    say(`ย้าย${r.moved > 1 ? ` ${r.moved} ชิ้น` : ` "${nameOf(ids[0])}"`} เข้ากรุ๊ป "${nameOf(gid)}" แล้ว · ยุบหรือลากกรุ๊ป ของข้างในไปด้วย`
      + (edges.length !== r.edges.length ? " · ท่อที่ข้ามขอบต่อผ่านพอร์ตของกรุ๊ปให้แล้ว" : ""));
  };
  const lyingCount = useCallback((gid: string) => groupCounts.lying.get(gid) ?? 0, [groupCounts]);
  const adoptInto = (gid: string) => {
    const ids = lyingOn(nodes, gid);
    if (!ids.length) { say("ไม่มีกล่องหรือเกตที่วางทับกรุ๊ปนี้อยู่"); return; }
    putInto(ids, gid);
  };
  /** a drag ended: what was dropped onto an open group goes into it */
  const mapClick = useCallback((_: unknown, p: { x: number; y: number }) => { setFollow(false); rf.setCenter(p.x, p.y, { zoom: rf.getZoom(), duration: 300 }); }, [rf]);
  // the same function at every redraw (it calls the newest one), so the canvas is not set up again (item 97)
  const dragStopRef = useRef<(e: unknown, n: AnvilNode, d: AnvilNode[]) => void>(() => {});
  const onNodeDragStop = useCallback((e: unknown, n: AnvilNode, d: AnvilNode[]) => dragStopRef.current(e, n, d), []);
  dragStopRef.current = (_e: unknown, _n: AnvilNode, dragged: AnvilNode[]) => {
    setGuides((g) => (g.length ? [] : g));
    dragActive.current = false;
    if (viewOnly || !dragged.length) return;
    const now = dragged.map((d) => nodes.find((n) => n.id === d.id)).filter((n): n is AnvilNode => !!n);
    const target = now.length ? groupUnder(nodes, { ...now[0], position: dragged[0].position } as AnvilNode) : null;
    if (!target) return;
    const ids = now.filter((n) => (n.parentId ?? null) === (now[0].parentId ?? null)).map((n) => n.id);
    putInto(ids, target);
  };

  // ---- soft snap while dragging (snap.ts): a weak pull toward a straight pipe or a lined-up edge; Alt = no pull
  const flowStore = useStoreApi<AnvilNode, AnvilEdge>();
  const [guides, setGuides] = useState<Guide[]>([]);
  const altDown = useRef(false);
  const dragActive = useRef(false);
  useEffect(() => {
    const key = (e: KeyboardEvent) => { altDown.current = e.altKey; };
    const blur = () => { altDown.current = false; };
    window.addEventListener("keydown", key); window.addEventListener("keyup", key); window.addEventListener("blur", blur);
    return () => { window.removeEventListener("keydown", key); window.removeEventListener("keyup", key); window.removeEventListener("blur", blur); };
  }, []);
  const onNodesChangeSnap = useCallback((changes: NodeChange<AnvilNode>[]) => {
    const dragMoves = changes.filter((c) => c.type === "position" && c.position);
    const dragging = dragMoves.some((c) => c.type === "position" && c.dragging);
    // only a mouse drag pulls (and the last step of one, so the piece stays where it was pulled to);
    // a nudge with the arrow keys moves by the step asked for
    const inDrag = dragging || dragActive.current;
    dragActive.current = dragging;
    const st = flowStore.getState();
    if (!dragMoves.length || !inDrag || altDown.current) {
      if (dragMoves.length) setGuides((g) => (g.length ? [] : g));
      // not onto a group's port names, Alt or not (item 141)
      onNodesChange(dragMoves.length ? keepOffPorts(changes, st.nodeLookup) : changes);
      return;
    }
    const r = canvasRef.current?.getBoundingClientRect();
    const [tx, ty, zoom] = st.transform;
    const view = r ? { x: -tx / zoom, y: -ty / zoom, w: r.width / zoom, h: r.height / zoom } : { x: -1e9, y: -1e9, w: 2e9, h: 2e9 };
    const snapped = snapDrag(changes, st.nodeLookup, displayEdges, zoom, view);
    // the same lines as the frame before: the same list, so the page is not drawn again for them (phase 7 item 181:
    // a drag drew the whole page three times a frame, one of them for an empty list of lines made anew each time)
    const lines = dragging ? snapped.guides : [];
    setGuides((g) => (sameGuides(g, lines) ? g : lines));
    onNodesChange(keepOffPorts(snapped.changes, st.nodeLookup));
  }, [onNodesChange, flowStore, displayEdges]);

  const onNodeData = (id: string, patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData> | Partial<StickerData>) => {
    liveRef.current.touch(id); // editing together: this box is locked for this person from the first change
    // a box's work settings are its Agent's settings: change the Agent (every box holding it follows)
    const box = nodes.find((n) => n.id === id);
    const agentId = box?.type === "box" ? box.data.executor.agent?.id : undefined;
    if (agentId && "executor" in patch && patch.executor) {
      const { executor, ...rest } = patch as Partial<BoxData>;
      library.updateFromBox(agentId, executor!);
      if (!Object.keys(rest).length) return;
      patch = rest;
    }
    setNodes((ns) => {
      const out = ns.map((n) => {
        if (n.id !== id) return n;
        const next = { ...n, data: { ...n.data, ...patch } } as AnvilNode;
        if (next.type === "group" && next.data.collapsed) next.height = groupPortsHeight(next.data);
        else if (next.type === "group") next.height = Math.max(nodeSize(next).h, groupPortsHeight(next.data) + 40);
        return next;
      });
      // a group's ports added or renamed: its columns of names may be wider, so what stands on them moves off (item 141)
      return "inputs" in patch || "outputs" in patch ? fitGroupInside(out, id) : out;
    });
    window.setTimeout(() => updateInternals(id), 0);
  };
  const onExecutor = useCallback((id: string, fn: (ex: Executor) => Executor) => {
    liveRef.current.touch(id);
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
  /** a pipe's look (owner 10 Nov 2026: "ลากขึ้นลากลงได้ หรือเติมสีได้ หรือกด auto ระบบจะตั้งเส้นให้เอง") */
  const setPipe = (id: string, look: { lane?: number[] | null; color?: string | null }) =>
    setEdges((es) => es.map((e) => {
      if (e.id !== id) return e;
      const data = { ...e.data };
      if (look.lane !== undefined) { if (look.lane) data.lane = look.lane; else delete data.lane; }
      if (look.color !== undefined) { if (look.color) data.color = look.color; else delete data.color; }
      return { ...e, data };
    }));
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

  /** 📍 a press on a piece of the run bar's "ชิ้นงานอยู่ที่ไหน" (owner 26 Nov 2026: "เมื่อกดที่ชิ้นงาน หน้าต่างผังจะเลื่อนไป
   *  ที่กล่องนั้นให้เลย"): the folded groups around the box open (outermost first, as a press on each would), then the
   *  view goes to it and rings it (no selection: the panel on the right stays as it was) */
  const goToBox = (node: string) => {
    const byId = new Map(nodes.map((n) => [n.id, n]));
    const n = byId.get(node);
    if (!n) { say("กล่องนี้ไม่อยู่ในผังที่เปิดอยู่แล้ว (อาจถูกลบหรือเปลี่ยนไปหลังรอบนี้)"); return; }
    const folded: string[] = [];
    for (let p = n.parentId ? byId.get(n.parentId) : undefined; p; p = p.parentId ? byId.get(p.parentId) : undefined)
      if (p.type === "group" && p.data.collapsed) folded.unshift(p.id);
    folded.forEach(toggleCollapse);
    let tries = 0;
    const go = () => {
      const m = rf.getInternalNode(node);
      if ((!m || m.hidden || !m.measured.width) && tries++ < 10) { window.setTimeout(go, 60); return; }
      if (!m) return;
      const { x, y } = m.internals.positionAbsolute;
      setFollow(false);
      rf.setCenter(x + (m.measured.width ?? 200) / 2, y + (m.measured.height ?? 100) / 2, { zoom: Math.max(rf.getZoom(), 0.9), duration: 500 });
      flashWork(node);
    };
    window.setTimeout(go, folded.length ? 60 : 0);
  };
  // a piece in another factory of a group run: that factory opens (its run bar with it), then the view goes there
  const [goAfterOpen, setGoAfterOpen] = useState<{ flow: string; node: string; at: number } | null>(null);
  const goToPiece = (p: PieceAt) => {
    if (p.flow === name) { goToBox(p.node); return; }
    if (TEAM) { say(`ชิ้นนี้อยู่ในโรงงาน ${p.flow} · เปิดโรงงานนั้นจากแถบซ้ายเพื่อดูกล่อง ${p.label}`); return; }
    keepRunOf(p.flow, p.run_id);
    setGoAfterOpen({ flow: p.flow, node: p.node, at: Date.now() });
    openProject(p.flow);
  };
  const openedFor = goAfterOpen && goAfterOpen.flow === name && nodes.some((n) => n.id === goAfterOpen.node);
  useEffect(() => {
    if (!goAfterOpen || !openedFor) return;
    if (Date.now() - goAfterOpen.at > 30_000) { setGoAfterOpen(null); return; } // the factory did not open (left on purpose)
    const t = window.setTimeout(() => { setGoAfterOpen(null); goToBox(goAfterOpen.node); }, 300);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- goToBox is new each render; run once the factory is on the board
  }, [goAfterOpen, openedFor]);

  // ---------- files ----------
  /** save: a project into its folder (refused with ChangedOutside when another program changed it since),
   *  an old-style flow into data/flows */
  const persist = async (force = false): Promise<boolean> => {
    const p = projRef.current;
    saving.current = true;
    try {
      if (p && liveRunRef.current && !TEAM && live.status !== "offline") {
        // edited together: everything goes up first, then the Server writes the folder now
        await live.flushNow();
        const r = await api.liveFlush(name);
        if (r.error) throw new Error(r.error);
        setSnap(flow); setDirty(false); setSavedAt(new Date()); routesSaved();
        return result?.ok ?? true;
      }
      if (p) {
        try {
          const r = await projectsApi.save(name, flow, p.stamp, force);
          setProj((x) => (x ? { ...x, stamp: r.stamp ?? x.stamp, files: r.files ?? x.files } : x));
          setOutside(null);
          setSnap(flow); setDirty(false); setSavedAt(new Date()); routesSaved();
          return r.ok;
        } catch (e) {
          if (e instanceof ChangedOutside) setOutside({ files: changedFiles(p.files, e.now.files), now: e.now });
          throw e;
        }
      }
      const r = await api.save(name, flow);
      setSnap(flow); setDirty(false); setSavedAt(new Date());
      return r.ok;
    } finally { saving.current = false; }
  };
  const save = async () => {
    try {
      const ok = await persist(); library.refresh();
      say(ok ? `บันทึก "${name}" แล้ว` : `บันทึก "${name}" แล้ว (ยังมีจุดผิดที่ต้องแก้)`);
    } catch (e) {
      say(e instanceof ChangedOutside ? "ยังไม่ได้บันทึก: ไฟล์ในโฟลเดอร์ถูกแก้จากข้างนอก เลือกที่แถบสีส้มด้านบน" : `บันทึกไม่สำเร็จ: ${(e as Error).message}`);
    }
  };
  /** project: the project these boxes are of (its pipes are kept in its folder), null: not a project */
  const showFlow = (f: Flow, n: string, project: string | null, fit = true) => {
    const r = fromFlow(f);
    setName(n); setNameDraft(n); replaceAll(r.nodes, r.edges); setLoadSeq((k) => k + 1); setOnCanvas(project);
    if (migrationNote(r)) say(migrationNote(r));
    if (fit) window.setTimeout(() => rf.fitView({ padding: 0.15 }), 50);
    return r;
  };
  const leaveOk = (next: string) =>
    !dirtyRef.current || next === projRef.current?.name ||
    window.confirm(`"${name}" ยังมีที่ยังไม่บันทึก เปิด "${next}" เลยไหม? ที่ยังไม่บันทึกจะหายไป`);
  // a project is being opened: the folder check every 3 s waits (19 Nov 2026, 22:07: while the library loaded in
  // openProject it saw "opened to the team" and switched editing together on itself, with the canvas still showing
  // the flow this browser kept from before; 584 changes put โรงงานนักหาข่าวมือโปร back to 111 pieces 516 pipes)
  const opening = useRef(false);
  /** open a project from its folder; reload = the folder changed (keep the view, no questions) */
  const openProject = async (n: string, opts: { note?: string; reload?: boolean; restore?: boolean } = {}) => {
    if (!opts.reload && !opts.restore && !leaveOk(n)) return;
    opening.current = true;
    try {
      const r = await projectsApi.load(n);
      const folderFlow = toFlow(n, fromFlow(r.flow).nodes, fromFlow(r.flow).edges);
      // a flow edited together: the room already holds every change anyone made, so what this browser kept is never
      // offered (19 Nov 2026: a browser pane answered "ใช้ต่อไหม?" with OK by itself, and the canvas then showed a
      // flow kept hours before; every difference went up as edits, 518 of them put โรงงานนักหาข่าวมือโปร back)
      const shared = !!(TEAM ? r.live : r.team);
      const keptHere = !opts.reload && draftDiffers(n, folderFlow, true);
      const useDraft = keptHere && !shared &&
        window.confirm(`มีงานที่ยังไม่บันทึกของ "${n}" ค้างอยู่จากครั้งก่อน ใช้ต่อไหม?\n\nตกลง = ใช้งานที่ค้างไว้ (ยังไม่บันทึก)\nยกเลิก = เปิดตามที่อยู่ในโฟลเดอร์`);
      const draft = useDraft ? readDraft() : null;
      setProj({ name: n, path: r.path, stamp: r.stamp, files: r.files }); projRef.current = { name: n, path: r.path, stamp: r.stamp, files: r.files };
      setLegacy(false); setOutside(null); setRenaming(null); setSavedAt(null);
      setSnap(folderFlow);
      // editing together starts only once the canvas shows this project's flow (19 Nov 2026: a page opened with
      // the flow its browser kept from an earlier visit joined the room while the library loaded below, and sent
      // that old flow as its changes: 596 of them put โรงงานนักหาข่าวมือโปร back as it was an hour before)
      setSharedFlow(opts.reload ? shared : false);
      liveBase.current = TEAM ? r.live_base ?? null : folderFlow;
      // the boxes take their Agents from the library when shown: it must already have what the folder
      // just gave it (an AGENTS.md edited with another program)
      await library.refresh();
      showFlow(useDraft ? draft!.flow : r.flow, n, n, !opts.reload);
      if (!opts.reload) setSharedFlow(shared);
      setDirty(useDraft);
      const notes = [opts.note, keptHere && shared ? "ผังนี้แก้ร่วมกัน: เปิดตามห้องแก้ผัง ไม่ใช้ผังที่เบราว์เซอร์นี้จำไว้จากครั้งก่อน" : "",
        r.synced ? `ใช้ Agent ที่แก้ในโฟลเดอร์ ${r.synced} กล่อง (ใหม่กว่าในคลัง)` : "",
        r.warnings.length ? `⚠ ${r.warnings[0]}${r.warnings.length > 1 ? ` และอีก ${r.warnings.length - 1} เรื่อง` : ""}` : ""].filter(Boolean);
      if (notes.length) say(notes.join(" · "));
    } catch (e) { say(`เปิดไม่สำเร็จ: ${(e as Error).message}`); }
    finally { opening.current = false; }
  };
  /** 🗑 the factory open on the canvas was deleted: the canvas lets go of it (an empty, unnamed board; the
   *  projects page stays up) */
  const closeDeleted = (n: string) => {
    keepRunOf(n, null);
    if (projRef.current?.name !== n) return;
    setProj(null); projRef.current = null; setSharedFlow(false); setLegacy(false); setOutside(null); setSavedAt(null);
    setRunId(null);
    const blank: Flow = { schema: "anvil-flow/1", name: "ไม่มีชื่อ", nodes: [], edges: [] };
    setSnap(blank);
    showFlow(blank, "ไม่มีชื่อ", null, false);
    setDirty(false);
  };
  const openLegacy = async (n: string) => {
    if (!leaveOk(n)) return;
    try {
      const f = await api.load(n);
      const fileFlow = toFlow(n, fromFlow(f).nodes, fromFlow(f).edges);
      const useDraft = draftDiffers(n, fileFlow, false) &&
        window.confirm(`มีงานที่ยังไม่บันทึกของ "${n}" ค้างอยู่ในเบราว์เซอร์นี้ ใช้ต่อไหม?\n\nตกลง = ใช้งานที่ค้างไว้ (ยังไม่บันทึก)\nยกเลิก = เปิดตามที่บันทึกไว้`);
      const draft = useDraft ? readDraft() : null;
      setProj(null); projRef.current = null; setLegacy(true); setOutside(null); setSavedAt(null);
      setSharedFlow(false);
      setSnap(fileFlow);
      showFlow(draft ? draft.flow : f, n, null); setDirty(!!draft);
    } catch (e) { say(`เปิดไม่สำเร็จ: ${(e as Error).message}`); }
  };
  // the page loaded again: open the project the canvas was on (a draft not saved yet is offered as usual);
  // gone or unreadable: the projects page after all
  const restored = useRef(false);
  useEffect(() => {
    if (restored.current) return;
    restored.current = true;
    const last = readDraft()?.project;
    if (!last || (TEAM && !loadMember())) return;
    openProject(last, { restore: true }).then(() => { if (!projRef.current) setScreen({ k: "home" }); });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const migrateThis = async () => {
    if (dirtyRef.current) { try { await persist(); } catch (e) { say(`บันทึกก่อนย้ายไม่ได้: ${(e as Error).message}`); return; } }
    try {
      const r = await projectsApi.migrate();
      const mine = r.moved.find((m) => m.name === name);
      if (mine) { await openProject(name, { note: `ย้ายเข้าโฟลเดอร์แล้ว: ${mine.path}`, reload: true }); }
      else say(r.failed.find((f) => f.name === name)?.error ?? "ย้ายไม่ได้");
    } catch (e) { say(`ย้ายไม่ได้: ${(e as Error).message}`); }
  };
  // the folder changed by another program: reload by itself when nothing is unsaved, otherwise ask (orange bar)
  useEffect(() => {
    if (!proj?.name) return;
    const pname = proj.name;
    const t = window.setInterval(async () => {
      if (document.hidden || saving.current || opening.current) return;
      try {
        const now = await projectsApi.stamp(pname);
        if (opening.current) return; // opening began while this asked: what it says is for the board before
        const p = projRef.current;
        if (!TEAM && p?.name === pname) setSharedFlow((was) => { if (!was && now.team) liveBase.current = snapFlow.current; return !!now.team; });
        if (liveRunRef.current) return; // edited together: the Server watches the folder
        if (!p || p.name !== pname || saving.current || now.stamp === p.stamp) return;
        const files = changedFiles(p.files, now.files);
        if (!dirtyRef.current) openProject(pname, { reload: true, note: `โหลดใหม่แล้ว: ${files.join(", ") || "ผัง"} ถูกแก้จากโปรแกรมอื่น` });
        else setOutside({ files, now });
      } catch (e) {
        if (/หาโฟลเดอร์/.test((e as Error).message)) setOutside({ files: [], now: null });
      }
    }, 3000);
    return () => window.clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [proj?.name]);
  const showDiff = async () => {
    try {
      const theirs = await api.load(name);
      const byId = new Map(theirs.nodes.map((n) => [n.id, n]));
      const out: { box: string; mine: string; theirs: string }[] = [];
      for (const n of flow.nodes) {
        const o = byId.get(n.id);
        const a = n.executor?.agents_md ?? "", b = o?.executor?.agents_md ?? "";
        if (n.kind === "box" && (a || b) && a !== b) out.push({ box: n.label, mine: a, theirs: b });
      }
      setDiff(out.length ? out : "other");
    } catch (e) { say(`ดูความต่างไม่ได้: ${(e as Error).message}`); }
  };
  const doRename = async (folder: boolean, to?: string) => {
    const next = (to ?? renaming)?.trim();
    if (!proj || !next) return;
    try {
      const r = await projectsApi.rename(proj.name, next, folder);
      setProj({ name: r.name, path: r.path, stamp: r.stamp, files: r.files }); projRef.current = { name: r.name, path: r.path, stamp: r.stamp, files: r.files };
      setName(r.name); setNameDraft(r.name); setRenaming(null); setOnCanvas(r.name);
      say(TEAM ? `เปลี่ยนชื่อผังเป็น "${r.name}" แล้ว` : folder ? `เปลี่ยนชื่อโปรเจกต์และโฟลเดอร์เป็น "${r.name}" แล้ว` : `เปลี่ยนชื่อผังเป็น "${r.name}" แล้ว (โฟลเดอร์ชื่อเดิม)`);
    } catch (e) { say(`เปลี่ยนชื่อไม่ได้: ${(e as Error).message}`); setNameDraft(proj.name); }
  };
  /** ✎ renamed from the projects page: the canvas follows when it is the one open */
  const followRename = (from: string, r: FolderStamp & { name: string; path: string }) => {
    const run = runOf(from);
    if (run) { keepRunOf(r.name, run); keepRunOf(from, null); }
    if (projRef.current?.name !== from) return;
    const p = { name: r.name, path: r.path, stamp: r.stamp, files: r.files };
    setProj(p); projRef.current = p;
    setName(r.name); setNameDraft(r.name); setRenaming(null); setOnCanvas(r.name);
  };
  const commitName = () => {
    const v = nameDraft.trim();
    if (!proj) { if (v) setName(v); return; }
    if (v && v !== proj.name) { if (TEAM) doRename(true, v); else setRenaming(v); } else setNameDraft(proj.name);
  };
  const loadFlowObject = (f: Flow, n: string) => {
    if (f?.schema !== "anvil-flow/1") { say("ไฟล์นี้ไม่ใช่ผัง ANVIL"); return; }
    // into the project that is open (its name stays); without one, the file's name
    const keep = projRef.current?.name ?? n;
    const r = fromFlow(f); setName(keep); setNameDraft(keep); replaceAll(r.nodes, r.edges); setLoadSeq((k) => k + 1);
    say(projRef.current ? `นำเข้าแล้ว กดบันทึกเพื่อเขียนลงโฟลเดอร์ ${projRef.current.name}` : "นำเข้าแล้ว");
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

  // the team web keeps a copy by itself a moment after each change (there is no บันทึก button; the flow
  // itself goes to the owner's machine through the live sync)
  useEffect(() => {
    if (!TEAM || !dirty || !proj) return;
    const t = window.setTimeout(() => { persist().catch((e) => say(`เก็บงานในเบราว์เซอร์ไม่ได้: ${(e as Error).message}`)); }, 1200);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [TEAM && dirty, flow, proj?.name]);

  const counts = useMemo(() => ({
    boxes: nodes.filter((n) => n.type === "box").length,
    groups: nodes.filter((n) => n.type === "group").length,
    routes: Object.values(result?.routes ?? {}).reduce((a, r) => a + r.length, 0),
  }), [nodes, result]);
  const issues = result?.issues ?? [];
  const errors = issues.filter((i) => i.level === "error").length;
  const warnings = issues.filter((i) => i.level === "warning").length;
  useEffect(() => { if (errors > 0) setIssuesOpen(true); }, [errors]);
  const label = (id: string) => result?.boxes[id]?.label ?? nodes.find((n) => n.id === id)?.data.label ?? id;
  const portLabel = (key: string) => {
    const [nid, pid] = key.split(":");
    const n = nodes.find((m) => m.id === nid);
    const p = n && [...n.data.inputs, ...n.data.outputs].find((q) => q.id === pid);
    return `${label(nid)} · ${p?.name ?? pid}`;
  };

  // what the boxes and pipes read (context.ts): put in while the page is drawn, the boxes told once it is on screen,
  // each drawn again only if its own part changed (phase 7 item 97)
  const boardApi = useSteadyApi({ toggleCollapse, countInside, lyingOn: lyingCount, adoptInto, live: liveView, boardStats: flowStats?.name === name ? flowStats.stats : undefined,
    chatMoney: chatMoney?.name === name ? { boxes: chatMoney.boxes, rate: chatMoney.rate } : undefined, valveOpen, setValve, startAgentDrag, inboxWaiting, openFactory, marks: live.marks,
      stock, openStock: (id: string) => { setStockWaiting(false); setStockFocus(undefined); setStockOpen(id); },
      openWaiting: (id: string) => { setStockWaiting(true); setStockFocus(undefined); setStockOpen(id); }, runBox: canRunBox && !runBusy ? (b: string) => openRun(b) : undefined,
      releaseStore: canRunBox && !runBusy ? releaseStore : undefined,
      runGate: canRunBox && !runBusy ? runGate : undefined,  // GateNode's ▶ รันต่อ / ▶ แจกงาน (items 245, 262)
      openClaimList: setClaimListOf,
      bakBox: canRunBox && !viewOnly && !bakOf ? bakBox : undefined,
      setStickerText: viewOnly ? undefined : (id: string, text: string) => onNodeData(id, { text }),
      notes: notes ?? undefined, noteLit, workLit, notesEdit, openNote: setNoteOpen, setPipe: viewOnly ? undefined : setPipe,
      openBoxStats: statsFlow ? (box: string, lbl: string, qc: boolean) => setBoxStatsOf({ box, label: lbl, qc }) : undefined });
  const [board] = useState(() => editorStore(boardApi));
  board.put(boardApi);
  useLayoutEffect(() => board.tell());
  useEffect(() => { warm(); }, []);
  // the speed checks (perf.ts) reach the board through these, in the dev server only
  useEffect(() => {
    if (!import.meta.env.DEV) return;
    perfHooks({ show: (f) => { setScreen(null); setProj(null); projRef.current = null; setLegacy(false); showFlow(f, f.name, null); },
      change: onNodesChangeSnap, rf, say, setRun, name: () => name });
  });
  // the side panels are drawn again only when what they show changed (phase 7 item 152): a run's poll every second
  // drew the Inspector, the machines tab and the run window each time
  const edgeIssues = useMemo(() => (selectedEdge ? (result?.issues ?? []).filter((i) => i.edge === selectedEdge.id) : undefined),
    [selectedEdge, result]);
  const gateActions = useSteadyProps({ valveOpen, setValve, fireClock, schedule, setSchedule, flowName: name, inboxWaiting, clearInbox, importInbox, openFactory,
    stock, openStock: (id: string) => { setStockWaiting(false); setStockFocus(undefined); setStockOpen(id); },
    releaseStore: canRunBox && !runBusy ? releaseStore : undefined,
    runGate: canRunBox && !runBusy ? runGate : undefined,
    makeStore: viewOnly ? undefined : makeStore,
    outWired: (id: string) => edges.some((e) => e.source === id && e.sourceHandle === "out:out"),
    readLinks: !TEAM || teamAdmin });
  const steadyLibrary = useSteadyProps(library);  // a new object at each draw of the page: its functions made steady
  const pickAgentFor = useCallback((boxId: string) => {
    const n = nodesRef.current.find((x) => x.id === boxId);
    setAgentFor({ id: boxId, label: (n?.type === "box" ? n.data.label : "") || boxId });
    setEditAgentState(null);
    setDrawerOpenState(true); try { localStorage.setItem("anvil.drawer.open", "1"); } catch { /* ignore */ }
  }, []);
  const inspectorProps = useSteadyProps({ nodes, node: selectedNode, edge: selectedEdge, edgeIssues, gateActions,
    onNodeData, onRemovePort, onEdgeData, onPipe: viewOnly ? undefined : setPipe,
    onDeleteEdge: (id: string) => setEdges((es) => es.filter((e) => e.id !== id)),
    onDeleteNode: deleteNode, onUngroup: (id: string) => doUngroup(id),
    onExecutor, library: steadyLibrary, onPickAgent: viewOnly ? undefined : pickAgentFor,
    panelLock: live.lockOf(selectedNode) ? `${live.lockOf(selectedNode)!.name} กำลังแก้กล่องนี้อยู่` : viewOnly ? "สิทธิ์ของคุณดูได้อย่างเดียว" : panelLock });
  const machinesProps = useSteadyProps({ workers, server: server === "unknown" ? ("checking" as const) : server, live: viewRun?.live, colors,
    boxLabel: label, focus: machinesFocus, say, onChanged: refreshWorkers,
    onWatchRun: (flowName: string, rid: string) => {
      if (flowName === name) { watchRun(rid); return; } // the one watched before stays on the canvas (item 231)
      keepRunOf(flowName, rid); openProject(flowName); // its bar comes back with the flow
    },
    onLocal: (a: "start" | "stop") => (a === "start" ? startLocalWorker() : stopLocalWorker()) });
  const runPanelProps = useSteadyProps({ portLabel, boxLabel: label, onClose: () => { putAside(); closeRun(); },
    openPiece: (node: string, piece: string) => { setStockWaiting(false); setStockFocus(piece); setStockOpen(node); },
    goToPiece, useAsExample: addAsExample, canTakeExamples: (b: string) => !!agentBox(b),
    statsMode, setStatsMode, flowRuns: flowStats?.runs ?? null });
  return (
    <EditorContext.Provider value={board}><PulseContext.Provider value={pulseBox}>
      <div className="app">
        <header className="toolbar">
          {/* held for 3 seconds: the 3D estate (phase 8 item 273) · what was just changed goes up first; a draft stays in this browser as on any reload */}
          <HoldBrand before={async () => { if (liveRunRef.current) await live.flushNow(); }} onError={(e) => say(`ยังเข้าโหมดนิคมไม่ได้: ${e instanceof Error ? e.message : String(e)}`)}>
            ANVIL
            <span className="brand-full" role="tooltip">
              <b><u>A</u>gent <u>N</u>etwork <u>V</u>isual <u>I</u>ntegration <u>L</u>ayer</b>
              <span>โรงงานสร้างโรงงาน</span>
            </span>
          </HoldBrand>
          <input className="flow-name" value={nameDraft} title={proj ? "ชื่อโปรเจกต์ (กด Enter เพื่อเปลี่ยน)" : "ชื่อผัง"}
            onChange={(e) => { setNameDraft(e.target.value); if (!proj) setName(e.target.value); }}
            onBlur={commitName} onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); if (e.key === "Escape") { setNameDraft(name); } }} />
          <div className="sep" />
          <button onClick={history.undo} disabled={!(liveRun ? live.canUndo : history.canUndo)} title={liveRun ? "ย้อนเฉพาะที่คุณแก้ (Ctrl+Z)" : "ย้อน (Ctrl+Z)"} aria-label="ย้อน">↶</button>
          <button onClick={history.redo} disabled={!(liveRun ? live.canRedo : history.canRedo)} title="ทำซ้ำ (Ctrl+Y)" aria-label="ทำซ้ำ">↷</button>
          {live.active && (
            <span className={`live-bar ${live.status}`} title={live.people.map((p) => `${p.name}${p.cid === live.me ? " (คุณ)" : ""}`).join("\n")}>
              {live.status === "offline" ? "⚠ ต่อไม่ได้" : live.status === "closed" ? "⚠ เลิกแก้ร่วมกันแล้ว" : <>
                {live.people.map((p) => <span key={p.cid} className="live-dot" style={{ background: p.color }}>{p.name.slice(0, 1)}</span>)}
                {live.status === "joining" ? "กำลังเชื่อม…" : `แก้ร่วมกัน ${live.people.length} คน`}{viewOnly ? " · ดูอย่างเดียว" : ""}</>}
            </span>
          )}
          {/* shown only while there is something to arrange, so the bar stays one row */}
          {canArrange && !viewOnly && <button onClick={doArrange}
            title={sel.nodes.length >= 2 ? "จัดชิ้นที่เลือกเรียงจากซ้ายไปขวาตามลำดับงาน (ท่อตรง ไม่ทับกัน) · Ctrl+Z ย้อนได้"
              : "จัดทุกอย่างในกรุ๊ปนี้เรียงจากซ้ายไปขวาตามลำดับงาน กรุ๊ปขยาย/หดให้พอดี · Ctrl+Z ย้อนได้"}>▦ จัดเรียง</button>}
          <button onClick={doGroup} disabled={sel.nodes.length === 0}>จับกรุ๊ป</button>
          <button onClick={() => doUngroup()} disabled={selectedNode?.type !== "group"}>แยกกรุ๊ป</button>
          <div className="sep" />
          {/* everything about files and folders in ONE menu (owner 10 Nov 2026: "ไอคอนโฟเดอร์ กับ ไฟล์ ตรงแถบบน มันทำงาน
              ซ้ำซ้อนกันปะ … เอาให้มันอยู่ที่เดียวกัน"): the old 📁 chip is gone, its items are here under "โปรเจกต์นี้".
              บันทึก stays outside because it is used all the time */}
          <Menu right button={(open, toggle) => <button className={`${open ? "on" : ""}${legacy && !TEAM ? " lv-warning" : ""}`} onClick={toggle}
            title={proj && !TEAM ? `โฟลเดอร์: ${proj.path}` : legacy && !TEAM ? "ผังนี้ยังเก็บแบบเก่า ยังไม่อยู่ในโฟลเดอร์" : undefined}>ไฟล์ ▾</button>} items={TEAM ? [
            { label: "หน้าแรก", hint: "ผังของทีม · เครื่องรับงาน", onClick: () => setScreen({ k: "home" }) },
            ...(proj && liveRun ? ["sep" as const, { label: "ประวัติการแก้…", hint: "ใครแก้อะไรเมื่อไร", onClick: () => setEditsOpen(true) }] : []),
          ] : [
            { label: "+ โปรเจกต์ใหม่…", onClick: () => setScreen({ k: "create" }) },
            { label: "เปิดโปรเจกต์…", hint: "รายการในเครื่องนี้", onClick: () => setScreen({ k: "home" }) },
            { label: "เปิดโฟลเดอร์…", hint: "เช่น ที่ก๊อบมาจากเครื่องอื่น", onClick: () => setScreen({ k: "open" }) },
            ...(proj ? [
              "sep" as const,
              { title: `โปรเจกต์นี้ · ${proj.path}` },
              { label: "📂 เปิดโฟลเดอร์ใน File Explorer", onClick: () => projectsApi.reveal(proj.name).catch((e) => say(`เปิดไม่ได้: ${(e as Error).message}`)) },
              { label: "📋 ก๊อบที่อยู่โฟลเดอร์", onClick: () => navigator.clipboard.writeText(proj.path).then(() => say("ก๊อบที่อยู่แล้ว"), () => say(proj.path)) },
              { label: "📦 บีบเป็น .zip เพื่อส่งต่อ", hint: "ทั้งโฟลเดอร์", onClick: () => { const a = document.createElement("a"); a.href = projectsApi.zipUrl(proj.name); a.click(); } },
              { label: "📑 ทำสำเนาเป็นโปรเจกต์ใหม่…", onClick: () => setScreen({ k: "create", copyFrom: proj.name }) },
              { label: "🕘 ประวัติการแก้…", hint: "ใครแก้อะไรเมื่อไร · ย้อนผังไปจุดเก่า", onClick: () => setEditsOpen(true) },
            ] : legacy ? [
              "sep" as const,
              { title: "ผังนี้ยังเก็บแบบเก่าใน ANVIL\\data" },
              { label: "📦 ย้ายเข้าโฟลเดอร์", hint: "พร้อมแผงและชุดค่ารัน", onClick: migrateThis },
            ] : []),
            "sep",
            { label: "นำเข้า JSON…", onClick: () => fileInput.current?.click() },
            { label: "ส่งออก JSON", onClick: exportJson },
          ]} />
          {/* right beside its button (phase 7 item 93, owner 16 Nov 2026: "จุดที่เขียนว่าบันทึกแล้ว กับปุ่มบันทึก อยู่ห่างกัน
              คนละฝากเลย"): what is saved and the button that saves it are read together */}
          {!TEAM && (proj || legacy) && (
            <span className={`save-state small ${dirty ? "lv-warning" : "lv-ok"}`}
              title={dirty ? "มีที่แก้แต่ยังไม่บันทึก" : savedAt ? `บันทึก${proj ? "ลงโฟลเดอร์" : ""}แล้ว ${savedAt.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}` : "ตรงกับที่บันทึกไว้"}>
              {dirty ? "● ยังไม่บันทึก" : savedAt ? `✓ บันทึก ${savedAt.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}` : "✓ บันทึกแล้ว"}
            </span>
          )}
          {!TEAM && <button className="primary" onClick={save}>บันทึก</button>}
          {/* 💾 ช่องบันทึก right beside บันทึก, the team too (phase 7 item 109, owner 17 Nov 2026: "ฟังค์ชั่น save ควรไปอยู่ข้างๆ
              ปุ่มบันทึก และฉันอยากให้ทีมใช้งานฟังค์ชั่นนี้ได้ด้วยนะ") · a project in a folder; the team: a flow edited together */}
          {proj && (!TEAM || liveRun) && (
            <SaveSlots project={proj.name} canSave={TEAM ? teamCanRun && !viewOnly : true} shared={liveRun} say={say}
              beforeSave={async () => { if (TEAM) await live.flushNow(); else if (dirtyRef.current || liveRunRef.current) await persist(); }}
              onRestored={(wasLive) => { if (!wasLive) openProject(proj.name, { reload: true }); else library.refresh(); }} />
          )}
          <input ref={fileInput} type="file" accept=".json" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) importJson(f); e.target.value = ""; }} />
          <div className="sep" />
          {/* each run that goes has its own stop (owner 10 Nov 2026: "เมื่อกดรันแล้ว ปุ่มรันข้างบนควรเปลี่ยนเป็นหยุด" · 12 Nov:
              "ปุ่มหยุดก็ต้องแยกกัน เป็นชุดๆ ไม่งั้นถ้ากดหยุดมันหยุดหมดเลยแน่ๆ"), and ▶ รัน stays to start one more beside
              them (owner 12 Nov 2026: "ปุ่มรันควรงอกออกมาเพิ่มได้ ถ้ารันอันแรกอยู่") · a team member: only their own runs */}
          {othersGoing.length > 0 && (
            <Menu title="รอบที่คนอื่นกดรัน" button={(_o, toggle) => (
              <button className="run-others" onClick={toggle} title="เส้นและหลอดบนผังรวมรอบเหล่านี้ด้วย · กดเพื่อดูทีละรอบ">{othersGoing.every((g) => g.run?.state === "waiting") ? `⏳ ${othersNames} กำลังรองาน` : `▶ ${othersNames} กำลังรัน`}</button>
            )} items={othersGoing.flatMap((g): MenuItem[] => [
              { title: `รอบของ ${g.who}${g.run ? ` · ${runWhat(g.run)} · ${runProgress(g.run)}` : ""}` },
              g.run_id === runId ? { label: "✓ เปิดอยู่ที่แถบล่าง", onClick: () => {} }
                : { label: "👁 ดูรอบนี้ที่แถบล่าง", hint: "ตัวเลขบนผังยังรวมทุกรอบที่รันอยู่", onClick: () => watchRun(g.run_id) },
              ...(!TEAM ? [
                ...(g.run?.state !== "stopping" ? [{ label: `⏹ หยุดรับงานใหม่ (รอบของ ${g.who})`, hint: "งานที่ทำอยู่ทำต่อจนจบ ของที่เหลือคาไว้ที่กล่อง", onClick: () => stopRun("finish", g.run_id) }] : []),
                { label: `⏹ หยุดทันที (รอบของ ${g.who})`, hint: "ตัดงานที่ทำอยู่ด้วย ของคาไว้ที่กล่อง", onClick: () => stopRun("now", g.run_id) },
              ] : []),
              "sep",
            ]).slice(0, -1)} />
          )}
          {myRuns.length === 1 ? (() => {
            const r = myRuns[0];
            return goingState(r.state) ? (<>
              {r.state === "waiting" && r.series?.wait && <span className="run-wait" title={`ยังไม่มีงานเข้ามา ไม่ได้ค้าง · งานที่ไหลมาถึง${runWhat(r)}จะหยิบไปทำเอง`}>⏳ กำลังรองาน</span>}
              <span className="split">
                <button className="run-btn stop" onClick={() => stopRun(r.state === "stopping" ? "now" : "finish", r.run_id)}
                  title={(r.state === "stopping" ? "ตัดงานที่กำลังทำอยู่ด้วย ของที่ยังไม่ได้ทำคาไว้ที่กล่อง ทำต่อได้"
                    : "ไม่หยิบงานใหม่ งานที่ทำอยู่ทำต่อจนจบ ของที่เหลือคาไว้ที่กล่อง ทำต่อได้") + ` · ${runWhat(r)}`}>
                  {r.state === "stopping" ? "⏹ หยุดทันที" : "⏹ หยุด"}</button>
                <Menu title="หยุดรอบนี้" button={(_o, toggle) => <button className="run-btn stop caret" onClick={toggle}>▾</button>} items={[
                  { title: `${r.state === "stopping" ? "กำลังหยุด รองานที่ทำอยู่ให้จบ" : r.series?.wait ? `รอบนี้เฝ้ากล่อง · ${runProgress(r)}` : "รอบนี้กำลังรัน"} · ${runWhat(r)}` },
                  ...(r.state !== "stopping" ? [{ label: "⏹ หยุดรับงานใหม่", hint: "งานที่ทำอยู่ทำต่อจนจบ ของที่เหลือคาไว้ที่กล่อง", onClick: () => stopRun("finish", r.run_id) }] : []),
                  { label: "⏹ หยุดทันที", hint: "ตัดงานที่ทำอยู่ด้วย (token ที่ใช้ไปแล้วเสียเปล่า) ของคาไว้ที่กล่อง", onClick: () => stopRun("now", r.run_id) },
                  "sep",
                  { label: <span className="lv-error">✕ ยกเลิกรอบ</span>, hint: "ทิ้งของที่ยังไม่ได้ทำ", onClick: () => cancelRun(r.run_id) },
                ]} />
              </span>
            </>) : (
              <span className="split">
                <button className="run-btn" onClick={() => resumeRun(r.run_id)} title={`ทำของที่หยุดไว้ให้จบ ไม่เริ่มชุดใหม่ · ${runWhat(r)}`}>▶ รันต่อ ({r.jobs.HELD})</button>
                <Menu title="รอบที่หยุดไว้" button={(_o, toggle) => <button className="run-btn caret" onClick={toggle}>▾</button>} items={[
                  { title: `หยุดไว้ · ${runWhat(r)} · ของที่ยังไม่ได้ทำ ${r.jobs.HELD} ชิ้น` },
                  { label: "▶ รันต่อจนของที่ค้างหมด", onClick: () => resumeRun(r.run_id) },
                  "sep",
                  { label: <span className="lv-error">✕ ยกเลิกรอบ</span>, hint: "ทิ้งของที่ยังไม่ได้ทำ", onClick: () => cancelRun(r.run_id) },
                ]} />
              </span>
            );
          })() : myRuns.length > 1 ? (
            <Menu title={`${myRuns.length} รอบของโรงงานนี้ · หยุดได้ทีละรอบ`} button={(_o, toggle) => (<>
              {myRuns.some((r) => r.state === "waiting" && r.series?.wait) && <span className="run-wait" title="รอบที่เฝ้ากล่อง ยังไม่มีงานเข้ามา ไม่ได้ค้าง · กดดูทีละรอบได้">⏳ กำลังรองาน</span>}
              <button className="run-btn stop" onClick={toggle} title="แต่ละรอบหยุดแยกกัน กดเพื่อเลือกรอบที่จะหยุด">
                ⏹ หยุด… ({myRuns.length} รอบ) ▾</button>
            </>)} items={[
              ...myRuns.flatMap((r, i): MenuItem[] => [
                { title: `รอบ ${i + 1} · ${runWhat(r)} · ${runProgress(r)}${r.run_id === runId ? " · แถบล่าง" : ""}` },
                ...(r.run_id !== runId ? [{ label: "👁 ดูรอบนี้ที่แถบล่าง", hint: "ตัวเลขบนผังยังรวมทุกรอบที่รันอยู่", onClick: () => watchRun(r.run_id) }] : []),
                ...(goingState(r.state) ? [
                  ...(r.state !== "stopping" ? [{ label: "⏹ หยุดรับงานใหม่", hint: "เฉพาะรอบนี้ · งานที่ทำอยู่ทำต่อจนจบ ของที่เหลือคาไว้ที่กล่อง", onClick: () => stopRun("finish", r.run_id) }] : []),
                  { label: "⏹ หยุดทันที", hint: "เฉพาะรอบนี้ · ตัดงานที่ทำอยู่ด้วย ของคาไว้ที่กล่อง", onClick: () => stopRun("now", r.run_id) },
                ] : [{ label: `▶ รันต่อ (${r.jobs.HELD})`, hint: "ทำของที่หยุดไว้ของรอบนี้ให้จบ", onClick: () => resumeRun(r.run_id) }]),
                { label: <span className="lv-error">✕ ยกเลิกรอบนี้</span>, hint: "ทิ้งของที่ยังไม่ได้ทำของรอบนี้", onClick: () => cancelRun(r.run_id) },
                "sep",
              ]),
              { label: "⏹ หยุดรับงานใหม่ทุกรอบ", hint: "งานที่ทำอยู่ของทุกรอบทำต่อจนจบ", onClick: () => { for (const r of myRuns) if (goingState(r.state) && r.state !== "stopping") stopRun("finish", r.run_id); } },
            ]} />
          ) : null}
          {TEAM ? <>
            {teamCanRun && <span className="split">
              <button className="run-btn" onClick={() => openRun()}
                title={myRuns.length ? "เริ่มอีกรอบ รันคู่กับรอบที่รันอยู่ · บนเครื่องรับงานของคุณ" : "รันผังนี้บนเครื่องรับงานของคุณ ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า"}>
                {myRuns.length ? "▶ รันเพิ่ม" : "▶ รัน"}</button>
              <Menu right title="รันด้วยแบบการรันที่บันทึกไว้" button={(_o, toggle) => <button className="run-btn caret" onClick={toggle}>▾</button>} items={[
                { title: presets.length ? "รันเลยด้วยแบบที่บันทึกไว้ · บนเครื่องของคุณ" : "ยังไม่มีแบบการรันที่บันทึกไว้" },
                ...presets.map((p) => presetItem(p)),
                "sep",
                { label: "ตั้งค่าเอง…", hint: "เปิดหน้าต่างรัน", onClick: () => openRun() },
              ]} />
            </span>}
            {/* ⟳ อัพเดท the member's machine: there only while it runs older files (phase 7 item 130) */}
            {teamLinked && <MachineUpdate worker={teamLink?.worker} say={say} onAsked={refreshTeamLink} />}
          </> : <span className="split">
            <button className="run-btn" onClick={() => openRun()}
              title={myRuns.length ? "เริ่มอีกรอบ รันคู่กับรอบที่รันอยู่ (บันทึก เผยแพร่ แล้วเริ่ม)" : "บันทึก เผยแพร่ แล้วเริ่มรันผังนี้"}>
              {myRuns.length ? "▶ รันเพิ่ม" : "▶ รัน"}</button>
            <Menu title="รันด้วยแบบการรันที่บันทึกไว้" button={(_o, toggle) => <button className="run-btn caret" onClick={toggle}>▾</button>} items={[
              { title: presets.length ? "รันเลยด้วยแบบที่บันทึกไว้" : "ยังไม่มีแบบการรันที่บันทึกไว้" },
              ...presets.map((p) => presetItem(p)),
              "sep",
              { label: "ตั้งค่าเอง…", hint: "เปิดหน้าต่างรัน", onClick: () => openRun() },
            ]} />
          </span>}
          <div className="grow" />
          {/* phase 5: one status button instead of the Worker chip, the local-worker link and the Server chip */}
          {!TEAM && <button className={`status-btn ${server !== "online" ? "bad" : onlineWorkers.length ? "" : "warn"}`}
            onClick={() => { setPanels({ right: true }); setSideTab("mac"); }}
            title={onlineWorkers.map((w) => `${w.name}: ทำอยู่ ${w.busy} งาน`).join("\n") || "ยังไม่มีเครื่องออนไลน์"}>
            <span className={`sv ${server}`}>{server === "online" ? "Server" : server === "offline" ? "Server ต่อไม่ได้" : "กำลังเชื่อม…"}</span>
            <span className="bar-sep" />
            {/* no slot count (owner 10 Nov 2026): how many run at once is picked in the run dialog, not by the machine */}
            {onlineWorkers.length ? `🖥 ${onlineWorkers.length} เครื่อง${onlineBusy ? ` · ทำอยู่ ${onlineBusy} งาน` : ""}` : "ยังไม่มีเครื่องรับงาน"}
            {pendingCount > 0 && <span className="pend-dot">{pendingCount} รออนุมัติ</span>}
          </button>}
          {/* bars inside the header (a row of their own): the page grid keeps its rows */}
          {TEAM && (
            <div className="team-bar">{teamLinked
              ? <>👤 {teamLink?.name}
                {teamLink?.worker ? (teamLink.worker.online ? " · เครื่องรับงาน ● ออนไลน์ (ว่าง 10 นาทีปิดเอง กดรันแล้วเปิดเอง)" : <>
                  {" · ⚠ เครื่องรับงานปิดอยู่ "}
                  <button className="link small" onClick={() => { wakeIfOff(); say(WAKING_NOTE.slice(3)); }}
                    title="เปิดเครื่องรับงานของคุณแบบไม่มีหน้าต่าง (กดรันก็เปิดให้เอง) · ถ้ากดแล้วไม่ขึ้น: ติดตั้งใหม่ครั้งเดียวที่หน้าแรก หรือเปิดจากไอคอนบนเดสก์ท็อป">
                    ▶ เปิดเครื่องรับงาน</button>
                </>)
                  : " · ⚠ ยังไม่ได้ติดตั้งเครื่องรับงาน (ไฟล์ ▾ → หน้าแรก)"}
                {liveRun ? " · แก้ร่วมกัน บันทึกที่เครื่องหัวหน้าเอง" : ""}</>
              : <>ยังไม่ได้เข้าทีม · ไฟล์ ▾ → หน้าแรก</>}</div>
          )}
        {live.status === "offline" && <div className="warnbar"><span>⚠ ต่อเครื่องหัวหน้าไม่ได้ · แก้ต่อได้ งานเก็บไว้ที่นี่ พอต่อกลับจะส่งขึ้นไปเอง ถ้าชนกับของคนอื่นจะถามก่อนทับ</span></div>}
        {live.closedWhy && <div className="warnbar"><span>⚠ เลิกแก้ร่วมกันแล้ว: {live.closedWhy} · ผังนี้ยังอยู่ที่นี่ แต่การแก้ไม่ถูกส่งขึ้นไปอีก</span></div>}
        </header>
        {renaming && proj && (
          <div className="warnbar">
            <span>เปลี่ยนชื่อเป็น "<b>{renaming}</b>" · ชื่อโฟลเดอร์จะเปลี่ยนตามด้วย (ต้องไม่มีโปรแกรมอื่นเปิดไฟล์ในโฟลเดอร์ค้างไว้)</span>
            <button onClick={() => doRename(true)}>เปลี่ยนทั้งคู่</button>
            <button onClick={() => doRename(false)}>เปลี่ยนแค่ชื่อผัง</button>
            <button className="link" onClick={() => { setRenaming(null); setNameDraft(proj.name); }}>ยกเลิก</button>
          </div>
        )}
        {outside && proj && (
          outside.now === null ? (
            <div className="warnbar"><span>⚠ <b>หาโฟลเดอร์ของโปรเจกต์นี้ไม่เจอ</b> ({proj.path}) ถูกย้ายหรือลบ?</span>
              <button onClick={() => setScreen({ k: "open" })}>เปิดโฟลเดอร์…</button></div>
          ) : (
            <div className="warnbar"><span>⚠ <b>ไฟล์ในโฟลเดอร์ถูกแก้จากข้างนอก</b> · {outside.files.join(", ") || "ผัง"}</span>
              <button onClick={() => openProject(proj.name, { reload: true, note: "โหลดของในโฟลเดอร์แล้ว" })}>โหลดของในโฟลเดอร์</button>
              <button onClick={() => persist(true).then(() => say("เก็บของคุณแล้ว (เขียนทับในโฟลเดอร์)"), (e) => say(`บันทึกไม่ได้: ${(e as Error).message}`))}>เก็บของฉัน (เขียนทับ)</button>
              <button onClick={showDiff}>ดูความต่าง</button>
            </div>
          )
        )}

        <div className="main" style={{ gridTemplateColumns: `${leftOpen ? 208 : 30}px minmax(0, 1fr) ${rightOpen ? 320 : 30}px` }}>
          {/* hidden: a thin strip like the right one, so the board gets the room (owner 9 Nov 2026) */}
          {leftOpen ? (
            <Palette onDrop={dropPart} onClick={clickPart} overCanvas={overCanvas}
              collapsed={false} onToggle={() => setPanels({ left: false })} tab={leftTab} onTab={setLeftTab}
              projects={<ProjectsTab rows={overview} groups={overviewGroups} error={overviewErr} current={proj?.name ?? null} onOpen={openFromTab}
                onMore={() => setScreen({ k: "home" })} moreLabel={TEAM ? (teamCanRun ? "+ โรงงานใหม่ / หน้าแรกของทีม" : "หน้าแรกของทีม") : "+ โปรเจกต์ใหม่ / เปิดโฟลเดอร์…"}
                onArrange={TEAM ? undefined : () => setScreen({ k: "groups" })}
                onPower={!TEAM || teamCanRun ? powerFactory : undefined} />}
              notes={<NotesTab notes={notes} error={notesErr} usesOf={noteUses} canEdit={canEditNotes}
                onOpen={setNoteOpen} onCreate={createNote} onPoint={setNoteLit} />} />
          ) : (
            <button className="side-strip left" onClick={() => setPanels({ left: true })} title="ขยายแถบซ้าย">
              <span className="strip-arrow">»</span>
              <span className="strip-text">โปรเจกต์ · ชิ้นส่วน</span>
            </button>
          )}
          <div className={`canvas${detailsOn ? " show-details" : ""}`} ref={canvasRef}>
            <Profiler id="canvas" onRender={onCanvasRender}>
            <ReactFlow<AnvilNode, AnvilEdge>
              nodes={displayNodes}
              edges={displayEdges}
              nodeTypes={nodeTypes}
              edgeTypes={edgeTypes}
              onNodesChange={onNodesChangeSnap}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              onConnectEnd={onConnectEnd}
              onNodesDelete={onNodesDelete}
              onNodeDragStop={onNodeDragStop}
              isValidConnection={isValidConnection}
              defaultEdgeOptions={EDGE_OPTIONS}
              deleteKeyCode={viewOnly ? null : DELETE_KEYS}
              nodesDraggable={!viewOnly}
              nodesConnectable={!viewOnly}
              multiSelectionKeyCode={MULTI_KEYS}
              selectionKeyCode="Shift"
              elevateNodesOnSelect={false}
              connectionRadius={28}
              fitView
              fitViewOptions={FIT_OPTIONS}
              minZoom={0.05}
              onMove={handMoved}
            >
              <Background variant={BackgroundVariant.Dots} gap={18} size={1} />
              <FarView />
              {/* a click on the map takes the view there, at the same zoom (phase 7 item 94, owner 16 Nov 2026: "map ตรงมุม
                  ขวาล่างของนายจะมีไปทำไม ถ้ามันกดอะไรไม่ได้เลย จริงๆเวลาคลิีกแมพ ผังควรจะมูฟไปตรงนั้นนะ") · dragging it still
                  moves the view, the wheel on it zooms · groups are frames on it, boxes are solid, so it can be read */}
              <MiniMap pannable zoomable nodeStrokeWidth={2} className="anvil-map" ariaLabel="แผนที่ผัง · คลิกเพื่อไปตรงนั้น"
                onClick={mapClick} nodeColor={mapColor} nodeStrokeColor={mapStroke}
                maskColor="rgba(40, 40, 40, 0.18)" maskStrokeColor="#2f6fe4" maskStrokeWidth={3} />
              <Controls />
              <MeasureFix />
              <SnapGuides guides={guides} />
            </ReactFlow>
            </Profiler>
            <Toast />
            {liveView && <WorkFinder live={liveView} nodes={calmNodes} edges={edges} follow={follow} setFollow={setFollow} flash={flashWork} />}
            <div className="board-btns">
              {!TEAM && <button className="help-btn" onClick={() => setLegendOpen((o) => !o)}>? อ่านภาพตอนรัน</button>}
              <button className={`help-btn${detailsOn ? " on" : ""}`} aria-pressed={detailsOn} onClick={() => setDetailsOn((o) => !o)}
                title={detailsOn ? "ซ่อนรายละเอียดของทุกกล่อง (ชี้เมาส์ค้างที่กล่องยังดูได้)" : "เปิดรายละเอียดของทุกกล่องค้างไว้ ไว้อ่านภาพรวมของผัง · ตั้งรายละเอียดได้ในแผงขวาเมื่อเลือกกล่อง · ซูมออกไกลมาก รายละเอียดจะซ่อน"}>
                💬 รายละเอียด{detailsOn ? " · เปิดอยู่" : ""}</button>
            </div>
            {legendOpen && <RunLegend onClose={() => setLegendOpen(false)} />}
            {agentDrag?.moved && (
              <div ref={ghostRef} className={`drag-ghost agent-ghost${agentDrag.over ? " ok" : ""}`} style={{ left: agentDrag.x + 12, top: agentDrag.y + 8 }}>
                {agentDrag.label}{agentDrag.over ? " · ปล่อยเพื่อแปะ" : agentDrag.fromBox ? " · ปล่อยนอกกล่อง = คืนเข้าคลัง" : " · ปล่อยบนกล่องงาน"}
              </div>
            )}
            {drawerOpen ? (
              <AgentDrawer library={library} ducking={!!agentDrag?.moved && !agentDrag.fromBox}
                onGrab={grabFromShelf} editId={editAgent} onEdit={setEditAgent} onClose={() => { setDrawerOpen(false); setAgentFor(null); setEditAgentState(null); }}
                forBox={agentFor} onForBoxDone={() => setAgentFor(null)} onShowBox={goToBox}
                lockOf={(id) => { const l = live.lockOfAgent(id); return l && l.cid !== live.me ? l.name : null; }}
                paneLock={panelLock}
                paneLockedBy={(id) => lockNote(live.lockOfAgent(id)) ?? (viewOnly ? <div className="live-lock">สิทธิ์ของคุณดูได้อย่างเดียว</div> : undefined)} />
            ) : (
              <button className="drawer-tab" onClick={() => setDrawerOpen(true)} title="เปิดคลัง Agent จากข้างล่าง">📚 คลัง Agent ▴</button>
            )}
          </div>
          {rightOpen ? (
            <aside className="side">
              <div className="panel-head side-head side-tabs">
                <button className="icon-btn panel-toggle" onClick={() => setPanels({ right: false })}
                  title="หุบแผงขวา" aria-label="หุบแผงขวา">»</button>
                <button className={`tab${sideTab === "set" || TEAM ? " on" : ""}`} onClick={() => setSideTab("set")}>ตั้งค่า</button>
                {!TEAM && <button className={`tab${sideTab === "mac" ? " on" : ""}`} onClick={() => setSideTab("mac")}>
                  เครื่อง{pendingCount > 0 && <span className="tdot" title="เครื่องรออนุมัติ">{pendingCount}</span>}</button>}
              </div>
              {sideTab === "set" || TEAM ? <>
                {selectedCrew && (
                  <div className="runnow">ตอนรัน: {selectedCrew.sessions.length
                    ? <><b>{selectedCrew.machines.length}</b> เครื่อง ทำพร้อมกัน <b>{selectedCrew.sessions.length}</b> session</> : "ไม่มีเครื่องทำกล่องนี้อยู่"}
                    {" · "}<button className="link small" onClick={() => setSideTab("mac")}>ดูในแท็บเครื่อง</button></div>
                )}
                {lockNote(live.lockOf(selectedNode))}
                {viewOnly && (selectedNode || selectedEdge) && <div className="live-lock">สิทธิ์ของคุณดูได้อย่างเดียว</div>}
                <fieldset className="live-fs" disabled={!!live.lockOf(selectedNode) || viewOnly}>
                <Inspector {...inspectorProps} />
                </fieldset>
              </> : (
                <MachinesPane {...machinesProps} />
              )}
            </aside>
          ) : (
            <button className="side-strip" onClick={() => setPanels({ right: true })} title="ขยายแผงขวา">
              <span className="strip-arrow">«</span>
              <span className="strip-text">{TEAM ? "ตั้งค่า" : "ตั้งค่า · เครื่อง"}{pendingCount ? ` · ${pendingCount} รออนุมัติ` : ""}{selectedNode || selectedEdge ? " · มีสิ่งที่เลือก" : ""}</span>
            </button>
          )}
        </div>

        {run && <RunPanel run={run} {...runPanelProps} />}
        {noteOpen && notes?.find((n) => n.id === noteOpen) && (() => {
          const n = notes.find((x) => x.id === noteOpen)!;
          return <NoteDialog flow={name} note={n} uses={noteUses(n.id)} canEdit={canEditNotes} say={say}
            onSetMode={(box, mode) => notesEdit?.mode(box, n.id, mode)} onDetach={(box) => notesEdit?.off(box, n.id)}
            onSaved={(x) => setNotes((list) => (list ?? []).map((y) => (y.id === x.id ? x : y)))}
            onDeleted={() => {
              for (const u of noteUses(n.id)) notesEdit?.off(u.box, n.id);
              setNotes((list) => (list ?? []).filter((y) => y.id !== n.id)); setNoteOpen(null); setNotesSeq((s) => s + 1);
            }}
            onClose={() => setNoteOpen(null)} />;
        })()}
        {boxStatsOf && statsFlow && <BoxStatsDialog flow={statsFlow} box={boxStatsOf.box} label={boxStatsOf.label} qc={boxStatsOf.qc}
          canClear={canEditNotes} onClose={() => setBoxStatsOf(null)}
          onChanged={() => { setStatsSeq((x) => x + 1); if (runId) api.runStatus(runId).then((st) => setRun((r) => (r && r.run_id === st.run_id ? st : r))).catch(() => {}); }} />}
        {claimListOf && <ClaimListDialog flow={name} gate={claimListOf} label={label(claimListOf)} canClear={TEAM ? !!teamCanRun : true}
          say={say} onCleared={() => setStockSeq((x) => x + 1)} onClose={() => setClaimListOf(null)} />}
        {stockOpen && <StockDialog key={`${stockOpen}:${stockWaiting}:${stockFocus ?? ""}`} waiting={stockWaiting} focus={stockFocus} flow={name} box={stockOpen} label={label(stockOpen)} stock={stock[stockOpen]}
          canDelete={TEAM ? !!teamCanRun : true} say={say}
          onRun={!canRunBox || runBusy ? undefined
            : runnable(stock[stockOpen]) > 0 ? () => { const b = stockOpen; setStockOpen(null); openRun(b); }
            // a gate that chooses the way, work waiting at it: start there (phase 7 item 245)
            : ((stock[stockOpen]?.check ?? 0) > 0 || (sitting(stock[stockOpen]) > 0 && edges.some((e) => e.source === stockOpen)))
              && nodes.some((n) => n.id === stockOpen && n.type === "gate" && n.data.gtype !== "store" && n.data.gtype !== "backup")
            ? () => { const g = stockOpen; setStockOpen(null); runGate(g); } : undefined}
          store={nodes.some((n) => n.id === stockOpen && n.type === "gate" && n.data.gtype === "store")}
          onRelease={canRunBox && !runBusy && (stock[stockOpen]?.release ?? 0) > 0 && valveOpen(stockOpen) && !stock[stockOpen]?.cabinet
            ? () => { const g = stockOpen; setStockOpen(null); releaseStore(g); } : undefined}
          stores={stockWaiting ? [] : storesFrom(stockOpen, nodes, edges, valves)}
          onToStore={(TEAM ? teamCanRun : true) ? (store, pick, move) => toStore(stockOpen, store, pick, move) : undefined}
          backup={nodes.some((n) => n.id === stockOpen && n.type === "gate" && n.data.gtype === "backup")}
          backups={stockWaiting ? [] : nodes.filter((n) => n.type === "gate" && n.data.gtype === "backup" && n.id !== stockOpen)
            .map((n) => ({ id: n.id, label: n.data.label }))}
          onBackup={!stockWaiting && (TEAM ? teamCanRun : true) ? (backup, pick) => backupTo(stockOpen, backup, pick) : undefined}
          onRestore={!stockWaiting && (TEAM ? teamCanRun : true) ? (pick, move) => restoreBackup(stockOpen, pick, move) : undefined}
          onRedo={!stockWaiting && (TEAM ? teamCanRun : true) ? (pick, box) => redoFailed(stockOpen, pick, box) : undefined}
          onChanged={() => { setStockSeq((x) => x + 1); setStatsSeq((x) => x + 1); /* deleting pieces takes their numbers away (10E) */ }} onClose={() => setStockOpen(null)} />}

        {editsOpen && proj && <EditHistory project={proj.name} canRestore={!TEAM} shared={liveRun} say={say} onClose={() => setEditsOpen(false)}
          beforeRestore={async () => { if (dirtyRef.current || liveRunRef.current) await persist(); }}
          onRestored={(wasLive) => { if (!wasLive) openProject(proj.name, { reload: true }); else library.refresh(); }} />}
        {live.conflicts.length > 0 && (
          <div className="modal-back">
            <div className="modal">
              <h3>งานชนกับของคนอื่น {live.conflicts.length} จุด</h3>
              <div className="small">ระหว่างที่ต่อไม่ได้ คุณกับคนอื่นแก้สิ่งเดียวกัน จุดอื่นรวมกันให้แล้ว เหลือจุดเหล่านี้ที่ต้องเลือก</div>
              <ul className="small">{live.conflicts.slice(0, 12).map((c) => <li key={`${c.k}:${c.id}`}>{c.label}{c.fields ? ` (${[...new Set(c.fields.map((f) => FIELD_WORDS[f] ?? "ค่าตั้ง"))].join(", ")})` : " (ถูกลบที่ฝั่งหนึ่ง)"}</li>)}</ul>
              {live.conflicts.length > 12 && <div className="muted small">และอีก {live.conflicts.length - 12} จุด</div>}
              <div className="row-btns end">
                <button onClick={() => live.resolve(false)}>ใช้ของคนอื่น (ทิ้งที่ฉันแก้ตรงนี้)</button>
                <button className="primary" onClick={() => live.resolve(true)}>ใช้ของฉัน (ส่งทับ)</button>
              </div>
            </div>
          </div>
        )}

        {runOpen && result && (
          <RunDialog key={`${runFor ?? ""}|${runPreset ?? ""}|${runPick.join(",")}|${runGate0?.ask ?? ""}`} startBox={runFor ?? undefined} startPreset={runPreset ?? undefined} pick={runPick} startGate={runGate0 ?? undefined} onAskGate={canRunBox ? runGate : undefined} onUpdatePreset={updatePreset} flowName={name} stock={runStock ?? stock} edges={edges} entries={result.entries} entryPorts={result.entry_ports} nodes={nodes} workers={workers} colors={colors} busy={runBusy} failed={runFailed}
            presets={presets} onSavePreset={savePreset} onDeletePreset={deletePreset}
            onStart={startRun} onStartLocalWorker={startLocalWorker} onClose={() => setRunOpen(false)}
            team={TEAM ? { worker: teamLink?.worker ?? null, admin: teamAdmin } : undefined} />
        )}

        <footer className={`issues${issuesOpen ? "" : " min"}`}>
          <div className="issues-head">
            <b>ตรวจผัง</b>
            <span>กล่อง {counts.boxes} · กรุ๊ป {counts.groups} · ท่อ {edges.length} · เส้นทางจริงหลังคลี่กรุ๊ป {counts.routes}</span>
            <span className={errors ? "lv-error" : "lv-ok"}>{errors ? `ผิด ${errors}` : "ไม่มีจุดผิด"}</span>
            {warnings > 0 && <span className="lv-warning">เตือน {warnings}</span>}
            {result && (() => {
              const t = `จุดเริ่ม: ${result.entries.map(label).join(", ") || "—"} · ปลายทาง: ${result.sinks.map(portLabel).join(", ") || "—"}`;
              return <span className="muted issues-ends" title={t}>{t}</span>;
            })()}
            {(issues.length > 0 || server === "offline") && (
              <button className="link small" onClick={() => setIssuesOpen((o) => !o)}>{issuesOpen ? "▾ ย่อ" : "▸ แสดงรายการ"}</button>
            )}
          </div>
          <div className="issues-list">
            {server === "offline" && <div className="issue lv-error">{TEAM
              ? "ตัวตรวจผังในเบราว์เซอร์นี้เปิดไม่ได้ ลองโหลดหน้าใหม่ ระหว่างนี้แก้ผังได้ตามปกติ"
              : "ต่อ Server ไม่ได้ เปิด Server ก่อน (ดู README) ระหว่างนี้แก้ผังได้ตามปกติ"}</div>}
            {TEAM && server === "unknown" && <div className="issue lv-info">กำลังเตรียมตัวตรวจผังในเบราว์เซอร์ (ครั้งแรกใช้เวลาสักครู่)…</div>}
            <IssueList issues={issues} focusOn={focusOn} />
          </div>
        </footer>

        {/* 📢 ประกาศจาก Server (phase 7 item 208): over everything, the team home too, until รับทราบ */}
        {TEAM && <NoticePopup on={teamLinked} />}
        {TEAM && screen?.k === "home" && (
          <TeamHome current={proj?.name ?? null} say={say}
            onOpen={(n) => { setScreen(null); refreshTeamLink(); openProject(n); }} onClose={proj ? () => { setScreen(null); refreshTeamLink(); } : null} />
        )}
        {!TEAM && screen?.k === "home" && (
          <ProjectsHome current={proj?.name ?? (legacy ? name : null)} unsaved={unsavedOf} say={say} knownGroups={overview ? overviewGroups : null}
            onOpen={(n) => { setScreen(null); openProject(n); }} onOpenLegacy={(n) => { setScreen(null); openLegacy(n); }}
            onCreate={() => setScreen({ k: "create" })} onOpenFolder={(start) => setScreen({ k: "open", start })}
            onClose={proj || legacy ? () => setScreen(null) : null} onDeleted={closeDeleted} onRenamed={followRename}
            onArrange={() => setScreen({ k: "groups", back: "home" })} />
        )}
        {!TEAM && screen?.k === "groups" && (
          <GroupsDialog say={say} onSaved={setOverviewGroups} onClose={() => setScreen(screen.back === "home" || !(proj || legacy) ? { k: "home" } : null)} />
        )}
        {screen?.k === "create" && (
          <CreateProject root={screen.root} copyFrom={screen.copyFrom} say={say}
            onDone={(n) => { setScreen(null); openProject(n); }} onCancel={() => setScreen(proj || legacy ? null : { k: "home" })} />
        )}
        {screen?.k === "open" && (
          <OpenFolder start={screen.start} onCancel={() => setScreen(proj || legacy ? null : { k: "home" })}
            onCreateIn={(root) => setScreen({ k: "create", root })}
            onOpened={(n, other) => { setScreen(null); openProject(n, other ? { note: "เปิดโปรเจกต์จากเครื่องอื่นแล้ว · การทำงานตามเวลาปิดไว้ก่อน" } : {}); }} />
        )}
        {diff && (
          <div className="modal-back" onClick={() => setDiff(null)}>
            <div className="modal improve" onClick={(e) => e.stopPropagation()}>
              <h3>ความต่าง: ของคุณ (ยังไม่บันทึก) กับในโฟลเดอร์</h3>
              {diff === "other" ? <div className="small">AGENTS.md เหมือนกันทุกกล่อง ที่ต่างคือส่วนอื่น ({outside?.files.join(", ")})</div>
                : diff.map((d) => (
                  <div key={d.box} className="diff-box">
                    <b>{d.box} · AGENTS.md</b>
                    <div className="diff-cols">
                      <div><div className="muted small">ของคุณ</div><pre>{d.mine}</pre></div>
                      <div><div className="muted small">ในโฟลเดอร์</div><pre>{d.theirs}</pre></div>
                    </div>
                  </div>
                ))}
              <div className="row-btns end"><button onClick={() => setDiff(null)}>ปิด</button></div>
            </div>
          </div>
        )}
      </div>
    </PulseContext.Provider></EditorContext.Provider>
  );
}

export default function App() {
  return (
    <ReactFlowProvider>
      <Editor />
    </ReactFlowProvider>
  );
}

/** a valve / a 📥 กล่องเก็บของ's way out: open now? (the switch as set, else how it starts) */
function gateOpen(g: AnvilNode | undefined, valves: Record<string, boolean>): boolean {
  if (g?.type !== "gate") return true;
  if (g.id in valves) return valves[g.id];
  // a 📥 กล่องเก็บของ's way out starts closed (owner: "กล่องเก็บของ ควรปิดช่องออกได้นะ ฉันจะได้ไม่ต้องต่อวาว")
  return g.data.gtype === "store" ? g.data.config.open === true : g.data.config.open !== false;
}
const shutValve = (g: AnvilNode | undefined, valves: Record<string, boolean>) => g?.type === "gate" && g.data.gtype === "valve" && !gateOpen(g, valves);

/** "ดูด / ก๊อปปี้" (phase 7 item 53): the 📥 กล่องเก็บของ a pipe from this node leads to, straight or through valves / OR
 *  (and the edge of a group), and why not now (a closed valve on every way there). From a store, the boxes as well
 *  (owner 12 Nov 2026: "ทำไมนายไม่ทำให้มันดูด/ก๊อบโดยอิงจากเส้นทางล่ะ"): what goes there waits for "▶" on that box. */
function storesFrom(node: string, nodes: AnvilNode[], edges: AnvilEdge[], valves: Record<string, boolean>): { id: string; label: string; shut: string | null; box?: boolean }[] {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const self = byId.get(node);
  const fromStore = self?.type === "gate" && self.data.gtype === "store";
  const found = new Map<string, { label: string; shut: string | null; box?: boolean }>();
  const keep = (id: string, v: { label: string; shut: string | null; box?: boolean }) => {
    const had = found.get(id);
    if (!had || (had.shut && !v.shut)) found.set(id, v);
  };
  // handle: through a group's edge, only the pipes on the other side of that same port. The two sides of a group's
  // port have two handles (model.ts: in from outside "gin:p" → out inside "gin:p:inner", in from inside
  // "gout:p:inner" → out outside "gout:p"), so the pipe in is matched to the pipes out by the other side's handle
  // (Big 26 Nov 2026: a 📥 กล่องเก็บของ at a group's end could not ดูด/ก๊อปปี้ into the next group: the walk looked for
  // the pipe in's own handle on the far side, found nothing, and the window showed no way out)
  const otherSide = (h: string | null | undefined) => !h ? null : h.endsWith(":inner") ? h.slice(0, -":inner".length) : `${h}:inner`;
  const walk = (from: string, handle: string | null, closed: string | null, seen: Set<string>) => {
    for (const e of edges) {
      if (e.source !== from || (handle !== null && e.sourceHandle !== handle)) continue;
      const t = byId.get(e.target);
      if (!t || seen.has(t.id) || t.id === node) continue;
      if (t.type === "group") { walk(t.id, otherSide(e.targetHandle), closed, new Set([...seen, t.id])); continue; }
      if (t.type === "box") { if (fromStore) keep(t.id, { label: t.data.label, shut: closed, box: true }); continue; }
      if (t.type !== "gate") continue;
      const g = t.data.gtype;
      if (g === "store") keep(t.id, { label: t.data.label, shut: closed });
      else if (g === "valve" || g === "or") {
        walk(t.id, null, closed ?? (g === "valve" && !gateOpen(t, valves) ? t.data.label : null), new Set([...seen, t.id]));
      }
    }
  };
  // from a 📥 กล่องเก็บของ (owner 12 Nov 2026: "ดูดของจากกล่องไปใส่อีกกล่องนึง"): its way out is a switch like a valve
  walk(node, null, fromStore && !gateOpen(self, valves) ? `ช่องออกของ ${self.data.label}` : null, new Set());
  return [...found].map(([id, v]) => ({ id, ...v }));
}
