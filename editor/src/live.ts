import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, LiveGone, type LiveLock, type LiveOp, type LivePerson, type LiveReply } from "./api";
import { fromFlow, toFlow } from "./model";
import { ifNew } from "./poll";
import { same as alikeValue } from "./undo";
import { keepUnsaved } from "./agents/unsaved";
import type { AnvilEdge, AnvilNode, Executor, Flow, FlowEdge, FlowNode } from "./types";

/** Editing a flow together (phase 7 item 6; server side: anvil/live.py). The board stays the editor's own
 *  React state; this hook compares it with what the Server has (field by field), sends the differences about
 *  once a second and puts the others' changes on the board. Nobody has to call it from each place that edits. */

type Maps = { nodes: Map<string, FlowNode>; edges: Map<string, FlowEdge> };
type Rec = Record<string, unknown>;
export type LiveStatus = "off" | "joining" | "on" | "offline" | "closed";
export type LiveConflict = { k: "node" | "edge"; id: string; label: string; fields: string[] | null };
export type LiveMark = { people: { name: string; color: string }[]; lock?: { name: string; color: string; key: string } };
type Change<T> = { b: T | null; a: T | null };
type Group = { n: Map<string, Change<FlowNode>>; e: Map<string, Change<FlowEdge>>; at: number };

// compared value by value, stopping at what is the very same object (an executor with its AGENTS.md is passed on
// as it is): turning both sides into text (canon) every second cost every box's AGENTS.md twice (phase 7 item 153)
const same = alikeValue;
const mapsOf = (f: Flow): Maps => ({ nodes: new Map(f.nodes.map((n) => [n.id, n])), edges: new Map(f.edges.map((e) => [e.id, e])) });
const normal = (f: Flow): Flow => { const r = fromFlow(f); return toFlow(f.name, r.nodes, r.edges); };
const copyMaps = (m: Maps): Maps => ({ nodes: new Map(m.nodes), edges: new Map(m.edges) });
/** the same pieces, object for object (a change always puts a new object in: applyOp, tidy) */
const sameObjects = (a: Maps | null, b: Maps) => !!a && a.nodes.size === b.nodes.size && a.edges.size === b.edges.size
  && [...b.nodes].every(([k, v]) => a.nodes.get(k) === v) && [...b.edges].every(([k, v]) => a.edges.get(k) === v);
const fieldsOf = (a: object | null | undefined, b: object | null | undefined) =>
  [...new Set([...Object.keys(a ?? {}), ...Object.keys(b ?? {})])].filter((k) => k !== "id");
const val = (x: unknown, k: string) => (x as Rec | null | undefined)?.[k];

/** the most changes one sync carries (server bodies.py MAX_LIVE_OPS refuses more): the rest go with the next sync */
const MAX_OPS = 500;

/** what is different between what the Server has and the board, as ops */
function diffOps(base: Maps, f: Flow): LiveOp[] {
  const ops: LiveOp[] = [];
  const nodes = new Set<string>();
  for (const n of f.nodes) {
    nodes.add(n.id);
    const b = base.nodes.get(n.id);
    const { id, ...rest } = n;
    if (!b) { ops.push({ k: "node", id, new: true, set: rest as Rec }); continue; }
    const set: Rec = {}; const unset: string[] = [];
    for (const k of fieldsOf(n, b)) {
      if (same(val(n, k), val(b, k))) continue;
      if (val(n, k) === undefined) unset.push(k); else set[k] = val(n, k);
    }
    if (Object.keys(set).length || unset.length) ops.push({ k: "node", id, set, unset });
  }
  for (const id of base.nodes.keys()) if (!nodes.has(id)) ops.push({ k: "node", id, del: true });
  const edges = new Set<string>();
  for (const e of f.edges) {
    edges.add(e.id);
    const b = base.edges.get(e.id);
    if (!b || !same(e, b)) ops.push({ k: "edge", id: e.id, v: e });
  }
  for (const id of base.edges.keys()) if (!edges.has(id)) ops.push({ k: "edge", id, v: null });
  return ops;
}

function applyOp(m: Maps, op: LiveOp) {
  if (op.k === "edge") { if (op.v) m.edges.set(op.id, { ...(op.v as FlowEdge), id: op.id }); else m.edges.delete(op.id); return; }
  if (op.del) { m.nodes.delete(op.id); return; }
  const next = { ...(m.nodes.get(op.id) ?? { id: op.id }), ...(op.set ?? {}) } as Rec;
  for (const k of op.unset ?? []) delete next[k];
  m.nodes.set(op.id, next as FlowNode);
}

const flowOf = (name: string, m: Maps): Flow => ({ schema: "anvil-flow/1", name, nodes: [...m.nodes.values()], edges: [...m.edges.values()] });
/** boxes as the Server sends them (a refusal puts back the box as the folder has it, a program outside may
 *  leave out what has a default) get the defaults the board fills in, so they do not look changed here and
 *  get sent again and again */
function tidy(m: Maps, ids: Iterable<string>) {
  const want = [...ids].filter((id) => m.nodes.has(id));
  if (!want.length) return;
  const n = mapsOf(normal(flowOf("", m))).nodes;
  for (const id of want) { const v = n.get(id); if (v) m.nodes.set(id, v); }
}
const words = (g: Group) => {
  const list = [...g.n.values()], pipes = [...g.e.values()];
  const added = list.filter((c) => !c.b).length, gone = list.filter((c) => !c.a).length;
  const moved = list.filter((c) => c.a && c.b && (c.a.x !== c.b.x || c.a.y !== c.b.y)).length;
  const edited = list.filter((c) => c.a && c.b && fieldsOf(c.a, c.b).some((k) => k !== "x" && k !== "y" && !same(val(c.a, k), val(c.b, k)))).length;
  return [added && `เพิ่ม ${added} ชิ้น`, gone && `ลบ ${gone} ชิ้น`, pipes.filter((c) => !c.b).length && `ต่อท่อ ${pipes.filter((c) => !c.b).length} เส้น`,
    pipes.filter((c) => !c.a).length && `ลบท่อ ${pipes.filter((c) => !c.a).length} เส้น`, moved && `ย้าย ${moved} ชิ้น`, edited && `แก้ ${edited} ชิ้น`]
    .filter(Boolean).join(" · ") || "แก้ผัง";
};

export function useLive({ on, name, loadSeq, nodes, edges, selected, nodesRef, setNodes, setEdges, getBase, onBase, onAgent, onStamp, updateInternals, say }: {
  on: boolean; name: string; loadSeq: number; nodes: AnvilNode[]; edges: AnvilEdge[]; selected: string[];
  nodesRef: React.MutableRefObject<AnvilNode[]>;
  setNodes: (ns: AnvilNode[]) => void; setEdges: (es: AnvilEdge[]) => void;
  /** the flow as last seen on the Server, from before this page (to tell what changed here from what changed there) */
  getBase: () => Flow | null;
  /** team web: keep what the Server has, for a visit that starts without a connection */
  onBase?: (f: Flow) => void;
  /** a box was changed by someone else: its Agent is that Agent in the library here too */
  onAgent: (id: string, name: string, def: Executor) => void;
  onStamp?: (stamp: string) => void;
  updateInternals: (ids: string[]) => void;
  say: (m: string) => void;
}) {
  const [status, setStatus] = useState<LiveStatus>("off");
  const [people, setPeople] = useState<LivePerson[]>([]);
  const [locks, setLocks] = useState<LiveLock[]>([]);
  const [canEdit, setCanEdit] = useState(true);
  const [conflicts, setConflicts] = useState<LiveConflict[]>([]);
  // why editing together ended, for this opened flow; it stays after the page stops asking (e.g. the member was
  // suspended: the team link then turns `on` off, and the reason must not vanish with it)
  const [closed, setClosed] = useState<{ why: string; key: string; to?: string } | null>(null);
  const openedKey = `${name}:${loadSeq}`;
  // which flow the board (nodesRef) holds right now: set in the same render as the board's new boxes
  const boardKey = useRef(openedKey);
  boardKey.current = openedKey;
  const closedWhy = closed?.key === openedKey ? closed.why : "";
  /** the factory open here got a new name (phase 7 item 84) */
  const closedTo = closed?.key === openedKey ? closed.to ?? "" : "";
  const [, bump] = useState(0);
  const cid = useRef(`c${Math.random().toString(36).slice(2, 12)}`).current;
  const edgesRef = useRef(edges);
  edgesRef.current = edges;
  const selectedRef = useRef(selected);
  selectedRef.current = selected;
  const fns = useRef({ getBase, onBase, onAgent, onStamp, updateInternals, say });
  fns.current = { getBase, onBase, onAgent, onStamp, updateInternals, say };
  const canEditRef = useRef(true);

  type Session = { alive: boolean; joined: boolean; epoch: string | null; rev: number; base: Maps; prev: Maps; baseKnown: boolean;
    undo: Group[]; redo: Group[]; mode: null | "undo" | "redo"; offline: boolean; paused: boolean; inFlight: boolean; again: boolean;
    timer: number; last: number; baseSaved: number; baseKept: Maps | null; docTheirs: Maps | null; lastError: string;
    lastKeep: string };
  const s = useRef<Session | null>(null);
  const boxWant = useRef(new Set<string>());
  const agentWant = useRef<string | null>(null);
  const takeoverKey = useRef<string | null>(null);
  const currentFlow = useCallback(() => toFlow(name, nodesRef.current, edgesRef.current), [name, nodesRef]);

  /** put a changed flow on the board; what was not touched keeps its objects (selection, measured size) */
  const applyFlow = useCallback((f: Flow, touchedN: Set<string>, touchedE: Set<string>) => {
    const r = fromFlow(f);
    const oldN = new Map(nodesRef.current.map((n) => [n.id, n]));
    const nextN = r.nodes.map((n) => {
      const o = oldN.get(n.id);
      if (!o) return n;
      if (!touchedN.has(n.id)) return o.hidden === n.hidden ? o : { ...o, hidden: n.hidden } as AnvilNode;
      return { ...n, selected: o.selected, dragging: o.dragging, measured: o.measured, position: o.dragging ? o.position : n.position } as AnvilNode;
    });
    const oldE = new Map(edgesRef.current.map((e) => [e.id, e]));
    const nextE = r.edges.map((e) => { const o = oldE.get(e.id); return o && !touchedE.has(e.id) ? o : { ...e, selected: o?.selected }; });
    nodesRef.current = nextN;
    edgesRef.current = nextE;
    setNodes(nextN);
    setEdges(nextE);
    for (const id of touchedN) {
      const b = f.nodes.find((n) => n.id === id);
      const ref = b?.executor?.agent;
      if (ref) fns.current.onAgent(ref.id, ref.name, b!.executor!);
    }
    if (touchedN.size) window.setTimeout(() => fns.current.updateInternals([...touchedN].filter((id) => nextN.some((n) => n.id === id))), 0);
    return toFlow(f.name, nextN, nextE);
  }, [nodesRef, setNodes, setEdges]);

  /** what changed on this page since the last look: one step of Ctrl+Z, and something to send */
  const scan = useCallback(() => {
    const st = s.current;
    if (!st?.joined) return false;
    const f = toFlow(name, nodesRef.current, edgesRef.current);
    const now = mapsOf(f);
    const g: Group = { n: new Map(), e: new Map(), at: Date.now() };
    for (const id of new Set([...st.prev.nodes.keys(), ...now.nodes.keys()])) {
      const b = st.prev.nodes.get(id) ?? null, a = now.nodes.get(id) ?? null;
      if (!same(a, b)) g.n.set(id, { b, a });
    }
    for (const id of new Set([...st.prev.edges.keys(), ...now.edges.keys()])) {
      const b = st.prev.edges.get(id) ?? null, a = now.edges.get(id) ?? null;
      if (!same(a, b)) g.e.set(id, { b, a });
    }
    if (!g.n.size && !g.e.size) return false;
    if (!canEditRef.current) { // may only look: the board goes back to what the Server has
      const back = applyFlow(flowOf(name, st.base), new Set(g.n.keys()), new Set(g.e.keys()));
      st.prev = mapsOf(back);
      fns.current.say("สิทธิ์ของคุณดูได้อย่างเดียว การแก้ไม่ถูกเก็บ");
      return false;
    }
    st.prev = now;
    if (st.mode) {
      (st.mode === "undo" ? st.redo : st.undo).push(g);
    } else {
      const last = st.undo[st.undo.length - 1];
      const dragging = nodesRef.current.some((n) => n.dragging);
      if (last && (dragging || g.at - last.at < 350)) { // a drag, or typing: one step
        for (const [k, c] of g.n) { const o = last.n.get(k); last.n.set(k, o ? { b: o.b, a: c.a } : c); }
        for (const [k, c] of g.e) { const o = last.e.get(k); last.e.set(k, o ? { b: o.b, a: c.a } : c); }
        last.at = g.at;
      } else {
        st.undo.push(g);
        if (st.undo.length > 100) st.undo.shift();
      }
      st.redo = [];
    }
    bump((x) => x + 1);
    return true;
  }, [name, nodesRef, applyFlow]);

  // ---------------------------------------------------------------- talking to the Server

  /** the whole flow came (joining, back after no connection, the Server restarted): what changed here is kept,
   *  what changed there comes in, and where both changed the same thing the person chooses */
  const takeDoc = useCallback((st: Session, doc: { nodes: FlowNode[]; edges: FlowEdge[] }) => {
    const d = mapsOf(normal({ schema: "anvil-flow/1", name, nodes: doc.nodes, edges: doc.edges }));
    const local = currentFlow();
    const l = mapsOf(local);
    const b: Maps = st.baseKnown ? st.base : l; // nothing known from before: the Server's copy is the one
    const touchedN = new Set<string>(), touchedE = new Set<string>();
    const found: LiveConflict[] = [];
    for (const id of new Set([...b.nodes.keys(), ...l.nodes.keys(), ...d.nodes.keys()])) {
      const bn = b.nodes.get(id), ln = l.nodes.get(id), dn = d.nodes.get(id);
      if (same(ln, dn)) continue;
      const mine = !same(ln, bn), theirs = !same(dn, bn);
      if (!theirs) continue; // only changed here: goes up by itself
      if (!mine) { if (dn) l.nodes.set(id, dn); else l.nodes.delete(id); touchedN.add(id); continue; }
      if (!ln || !dn) { found.push({ k: "node", id, label: (ln ?? dn ?? bn)?.label ?? id, fields: null }); continue; }
      const next = { ...ln } as Rec;
      const clash: string[] = [];
      for (const k of fieldsOf(ln, dn)) {
        if (same(val(ln, k), val(dn, k))) continue;
        const m = !same(val(ln, k), val(bn, k)), t = !same(val(dn, k), val(bn, k));
        if (m && t) clash.push(k);
        else if (t) { if (val(dn, k) === undefined) delete next[k]; else next[k] = val(dn, k); }
      }
      l.nodes.set(id, next as FlowNode);
      touchedN.add(id);
      if (clash.length) found.push({ k: "node", id, label: ln.label, fields: clash });
    }
    for (const id of new Set([...b.edges.keys(), ...l.edges.keys(), ...d.edges.keys()])) {
      const be = b.edges.get(id), le = l.edges.get(id), de = d.edges.get(id);
      if (same(le, de) || same(de, be)) continue;
      if (same(le, be)) { if (de) l.edges.set(id, de); else l.edges.delete(id); touchedE.add(id); continue; }
      found.push({ k: "edge", id, label: "ท่อ", fields: null });
    }
    st.base = d;
    st.baseKnown = true;
    st.docTheirs = d;
    const after = touchedN.size || touchedE.size ? applyFlow(flowOf(name, l), touchedN, touchedE) : local;
    st.prev = mapsOf(after);
    if (found.length) { st.paused = true; setConflicts(found); }
  }, [name, currentFlow, applyFlow]);

  /** the others' changes, in order; a field changed here and not sent yet stays as it is (it goes up after) */
  const takeOps = useCallback((st: Session, ops: LiveOp[]) => {
    if (!ops.length) return;
    const l = mapsOf(currentFlow());
    const touchedN = new Set<string>(), touchedE = new Set<string>();
    for (const op of ops) {
      if (op.k === "edge") {
        const pending = !same(l.edges.get(op.id), st.base.edges.get(op.id));
        applyOp(st.base, op);
        if (!pending) { applyOp(l, op); touchedE.add(op.id); }
        continue;
      }
      if (op.del) { applyOp(st.base, op); applyOp(l, op); touchedN.add(op.id); continue; }
      const had = l.nodes.get(op.id), was = st.base.nodes.get(op.id);
      const set: Rec = {}; const unset: string[] = [];
      for (const [k, v] of Object.entries(op.set ?? {})) if (!had || same(val(had, k), val(was, k))) set[k] = v;
      for (const k of op.unset ?? []) if (!had || same(val(had, k), val(was, k))) unset.push(k);
      applyOp(st.base, op);
      if (Object.keys(set).length || unset.length) { applyOp(l, { ...op, set, unset }); touchedN.add(op.id); }
    }
    tidy(st.base, ops.filter((o) => o.k === "node" && !o.del).map((o) => o.id));
    if (!touchedN.size && !touchedE.size) return;
    const after = mapsOf(applyFlow(flowOf(name, l), touchedN, touchedE));
    for (const id of touchedN) { const v = after.nodes.get(id); if (v) st.prev.nodes.set(id, v); else st.prev.nodes.delete(id); }
    for (const id of touchedE) { const v = after.edges.get(id); if (v) st.prev.edges.set(id, v); else st.prev.edges.delete(id); }
  }, [name, currentFlow, applyFlow]);

  const tick = useCallback(async (st: Session) => {
    if (!st.alive || st.inFlight) { st.again = true; return; }
    st.inFlight = true;
    st.again = false;
    window.clearTimeout(st.timer);
    let delay = 1000;
    try {
      scan();
      // not joined, or back after no connection: ask for the whole flow first, send after
      const inStep = st.joined && !st.offline && st.epoch != null;
      const all = inStep && !st.paused && canEditRef.current ? diffOps(st.base, currentFlow()) : [];
      const ops = all.slice(0, MAX_OPS);
      // only these go into the base below: the rest are still different, and go with the sync right after this one
      const want = [...boxWant.current, ...(agentWant.current ? [agentWant.current] : [])];
      const take = takeoverKey.current;
      takeoverKey.current = null;
      st.last = Date.now();
      const r: LiveReply = await api.liveSync(name, { cid, ...(inStep ? { epoch: st.epoch, since: st.rev } : {}), ops, selected: selectedRef.current, want,
        ...(take ? { takeover: take } : {}) });
      if (!st.alive) return;
      canEditRef.current = r.can_edit;
      setCanEdit(r.can_edit);
      if (r.doc) {
        takeDoc(st, r.doc);
        st.joined = true;
      } else {
        takeOps(st, r.ops ?? []);
        for (const op of ops) applyOp(st.base, op);
      }
      st.epoch = r.epoch;
      st.rev = r.rev;
      st.offline = false;
      // refused: it is what the Server says it is. "keep" (its old version could not be kept yet, live.NOT_KEPT_WHY):
      // only the Server's side is put back, the screen keeps what was typed, so the next sync sends it again
      const kept = r.fix.filter((f) => f.keep);
      for (const f of kept) {
        const m = f.k === "node" ? "nodes" : "edges";
        if (f.v) (st.base[m] as Map<string, unknown>).set(f.id, f.v); else st.base[m].delete(f.id);
      }
      tidy(st.base, kept.filter((f) => f.k === "node").map((f) => f.id));
      const keepWhy = kept.map((f) => f.why ?? "").find(Boolean) ?? "";
      if (keepWhy && keepWhy !== st.lastKeep) fns.current.say(keepWhy);  // once, not every 2.5 seconds
      if (!kept.length) st.lastKeep = ""; else st.lastKeep = keepWhy;
      const fixes = r.fix.filter((f) => !f.keep);
      if (fixes.length) {
        const l = mapsOf(currentFlow());
        const tn = new Set<string>(), te = new Set<string>();
        for (const f of fixes) {
          const m = f.k === "node" ? "nodes" : "edges";
          if (f.stale) {
            // made from an older version of the box's Agent (item 189 step 2ก): the box takes the library's, what
            // was typed waits in its AGENTS.md (unsaved.ts)
            const ex = l.nodes.get(f.id)?.executor;
            if (ex?.agent) keepUnsaved(ex.agent.id, ex.agent.name, ex.agents_md);
          }
          for (const t of [st.base, l] as Maps[]) {
            if (f.v) (t[m] as Map<string, unknown>).set(f.id, f.v); else t[m].delete(f.id);
          }
          (f.k === "node" ? tn : te).add(f.id);
          if (f.why) fns.current.say(f.why);
        }
        tidy(st.base, tn);
        st.prev = mapsOf(applyFlow(flowOf(name, l), tn, te));
      }
      for (const n of r.notes) {
        if (n.key) { boxWant.current.delete(n.key); if (agentWant.current === n.key) agentWant.current = null; }
        fns.current.say(n.text);
      }
      setPeople(ifNew(r.people));  // the same people and locks as a moment ago: nothing on the page is drawn again
      setLocks(ifNew(r.locks));
      setStatus("on");
      if (r.error && r.error !== st.lastError) fns.current.say(`⚠ ${r.error}`);
      st.lastError = r.error ?? "";
      if (r.stamp) fns.current.onStamp?.(r.stamp);
      // (while a question is open the base is not kept: it is asked again next visit)
      // kept only when it changed (phase 7 item 156b): Part2's base, 3 MB, went into the browser's storage every 2.5 s
      // with nothing changed, heavy on a member's MacBook Air
      if (fns.current.onBase && !st.paused && Date.now() - st.baseSaved > 2000 && !sameObjects(st.baseKept, st.base)) {
        st.baseSaved = Date.now();
        st.baseKept = copyMaps(st.base);
        fns.current.onBase(flowOf(name, st.base));
      }
      const others = r.people.some((p) => p.cid !== cid);
      delay = document.hidden ? 5000 : others ? 1000 : 2500;
      if (all.length > ops.length) st.again = true;
    } catch (e) {
      if (!st.alive) return;
      if (e instanceof LiveGone) {
        st.alive = false;
        setStatus("closed");
        setClosed({ why: e.message, key: `${name}:${loadSeq}`, to: e.renamedTo });
        setPeople([]); // no longer in the room: nobody's marks or locks are known here
        setLocks([]);
        return;
      }
      st.offline = true;
      setStatus("offline");
      setPeople((p) => p.filter((x) => x.cid === cid)); // who is here and who holds what is not known now
      setLocks([]);
      delay = 3000;
    } finally {
      st.inFlight = false;
    }
    if (st.alive) st.timer = window.setTimeout(() => tick(st), st.again ? 100 : delay);
  }, [cid, name, loadSeq, scan, currentFlow, takeDoc, takeOps, applyFlow]);

  const kick = useCallback(() => {
    const st = s.current;
    if (!st?.alive) return;
    if (st.inFlight) { st.again = true; return; }
    window.clearTimeout(st.timer);
    st.timer = window.setTimeout(() => tick(st), Math.max(0, 300 - (Date.now() - st.last)));
  }, [tick]);

  // one session per opened flow
  useEffect(() => {
    if (!on) { setStatus("off"); setPeople([]); setLocks([]); setConflicts([]); s.current = null; return; }
    const base = fns.current.getBase();
    const baseMaps = base ? mapsOf(normal(base)) : { nodes: new Map(), edges: new Map() } as Maps;
    const st: Session = { alive: true, joined: false, epoch: null, rev: 0, base: baseMaps, prev: copyMaps(baseMaps), baseKnown: !!base, undo: [], redo: [], mode: null,
      offline: false, paused: false, inFlight: false, again: false, timer: 0, last: 0, baseSaved: 0, baseKept: base ? copyMaps(baseMaps) : null,
      docTheirs: null, lastError: "", lastKeep: "" };
    s.current = st;
    boxWant.current = new Set();
    takeoverKey.current = null;
    setStatus("joining");
    setClosed(null);
    setConflicts([]);
    canEditRef.current = true;
    const myKey = `${name}:${loadSeq}`;
    tick(st);
    return () => {
      // what was done just before leaving still goes up; locks are let go. When another flow is opened, the
      // board already holds THAT flow's boxes here: what goes up is this flow's board as last looked at, never
      // the new one (10 Nov 2026 this sent "delete every box" to the news factory when an empty one was opened)
      const board = boardKey.current === myKey ? toFlow(name, nodesRef.current, edgesRef.current) : flowOf(name, st.prev);
      const pending = st.joined && !st.offline && !st.paused && canEditRef.current ? diffOps(st.base, board).slice(0, MAX_OPS) : [];
      st.alive = false;
      window.clearTimeout(st.timer);
      if (st.joined) api.liveSync(name, { cid, epoch: st.epoch, since: st.rev, ops: pending, selected: [], want: [] }).catch(() => {});
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [on, name, loadSeq]);

  // the board changed: a moment later it is looked at and sent
  useEffect(() => {
    if (!s.current?.joined) return;
    const t = window.setTimeout(() => { if (scan()) kick(); }, 120);
    return () => window.clearTimeout(t);
  }, [nodes, edges, scan, kick]);

  // who has which box selected goes with the next sync; soon, so it shows quickly
  const selKey = selected.join(",");
  useEffect(() => { kick(); }, [selKey, kick]);

  // ---------------------------------------------------------------- Ctrl+Z: only what this person did

  const step = useCallback((back: boolean) => {
    const st = s.current;
    if (!st?.joined) return;
    scan();
    const g = (back ? st.undo : st.redo).pop();
    if (!g) { fns.current.say(back ? "ไม่มีอะไรให้ย้อนแล้ว" : "ไม่มีอะไรให้ทำซ้ำ"); return; }
    const cur = mapsOf(currentFlow());
    const tn = new Set<string>(), te = new Set<string>();
    let skipped = 0;
    for (const [id, ch] of g.n) {
      const from = back ? ch.a : ch.b, to = back ? ch.b : ch.a;
      const c = cur.nodes.get(id);
      if (!to) { // it was added: take it away, unless someone has worked on it since
        if (!c) continue;
        if (!from || fieldsOf(c, from).some((k) => k !== "x" && k !== "y" && !same(val(c, k), val(from, k)))) { skipped++; continue; }
        cur.nodes.delete(id); tn.add(id);
      } else if (!from) { // it was removed: bring it back, if where it lived is still there
        if (c) { skipped++; continue; }
        if (to.parent && !cur.nodes.has(to.parent) && !g.n.get(to.parent)) { skipped++; continue; }
        cur.nodes.set(id, to); tn.add(id);
      } else {
        if (!c) { skipped++; continue; }
        const next = { ...c } as Rec;
        let did = false;
        for (const k of fieldsOf(from, to)) {
          if (same(val(from, k), val(to, k))) continue;
          if (!same(val(c, k), val(from, k))) { skipped++; continue; } // someone changed it after
          if (val(to, k) === undefined) delete next[k]; else next[k] = val(to, k);
          did = true;
        }
        if (did) { cur.nodes.set(id, next as FlowNode); tn.add(id); }
      }
    }
    for (const [id, ch] of g.e) {
      const from = back ? ch.a : ch.b, to = back ? ch.b : ch.a;
      const c = cur.edges.get(id);
      if (!to) { if (c && same(c, from)) { cur.edges.delete(id); te.add(id); } else if (c) skipped++; continue; }
      if (from ? !same(c, from) : !!c) { skipped++; continue; }
      if (!cur.nodes.has(to.from.node) || !cur.nodes.has(to.to.node)) { skipped++; continue; }
      cur.edges.set(id, to); te.add(id);
    }
    applyFlow(flowOf(name, cur), tn, te);
    st.mode = back ? "undo" : "redo";
    scan();
    st.mode = null;
    kick();
    fns.current.say(`${back ? "↶ ย้อน" : "↷ ทำซ้ำ"}: ${words(g)}${skipped ? ` · ข้าม ${skipped} อย่างเพราะมีคนแก้ต่อไปแล้ว` : ""}`);
    bump((x) => x + 1);
  }, [name, scan, kick, currentFlow, applyFlow]);

  // ---------------------------------------------------------------- locks and what the page shows

  const others = useMemo(() => people.filter((p) => p.cid !== cid), [people, cid]);
  const lockMap = useMemo(() => new Map(locks.filter((l) => l.cid !== cid).map((l) => [l.key, l])), [locks, cid]);
  const lockOf = useCallback((n: AnvilNode | null | undefined): LiveLock | null => {
    if (!n) return null;
    const aid = n.type === "box" ? n.data.executor.agent?.id : undefined;
    return lockMap.get(n.id) ?? (aid ? lockMap.get(`agent:${aid}`) : undefined) ?? null;
  }, [lockMap]);
  const lockOfAgent = useCallback((id: string | null): LiveLock | null => (id ? lockMap.get(`agent:${id}`) ?? null : null), [lockMap]);
  const marks = useMemo(() => {
    const m: Record<string, LiveMark> = {};
    if (status === "off") return m;
    for (const p of others) for (const id of p.selected) (m[id] ??= { people: [] }).people.push({ name: p.name, color: p.color });
    for (const n of nodes) {
      const l = lockOf(n);
      if (l) (m[n.id] ??= { people: [] }).lock = { name: l.name, color: l.color, key: l.key };
    }
    return m;
  }, [others, nodes, lockOf, status]);

  /** this person started changing a box's settings: it is theirs until they select something else */
  const touch = useCallback((id: string) => {
    if (!s.current?.alive) return;
    const n = nodesRef.current.find((x) => x.id === id);
    const aid = n?.type === "box" ? n.data.executor.agent?.id : undefined;
    const key = aid ? `agent:${aid}` : id;
    if (!boxWant.current.has(key)) { boxWant.current.add(key); kick(); }
  }, [nodesRef, kick]);
  const clearBox = useCallback(() => { if (boxWant.current.size) { boxWant.current.clear(); kick(); } }, [kick]);
  const holdAgent = useCallback((id: string | null) => { agentWant.current = id ? `agent:${id}` : null; kick(); }, [kick]);
  const takeover = useCallback((key: string) => {
    takeoverKey.current = key;
    if (key.startsWith("agent:")) agentWant.current = key; else boxWant.current.add(key);
    kick();
  }, [kick]);

  const resolve = useCallback((mine: boolean) => {
    const st = s.current;
    if (!st) return;
    if (!mine && st.docTheirs) {
      const l = mapsOf(currentFlow());
      const tn = new Set<string>(), te = new Set<string>();
      for (const c of conflicts) {
        if (c.k === "edge") { const v = st.docTheirs.edges.get(c.id); if (v) l.edges.set(c.id, v); else l.edges.delete(c.id); te.add(c.id); continue; }
        const v = st.docTheirs.nodes.get(c.id);
        if (!v) { l.nodes.delete(c.id); tn.add(c.id); continue; }
        if (!c.fields) { l.nodes.set(c.id, v); tn.add(c.id); continue; }
        const next = { ...(l.nodes.get(c.id) ?? v) } as Rec;
        for (const k of c.fields) { if (val(v, k) === undefined) delete next[k]; else next[k] = val(v, k); }
        l.nodes.set(c.id, next as FlowNode);
        tn.add(c.id);
      }
      st.prev = mapsOf(applyFlow(flowOf(name, l), tn, te));
    }
    st.paused = false;
    st.docTheirs = null;
    setConflicts([]);
    kick();
  }, [conflicts, name, currentFlow, applyFlow, kick]);

  /** everything done here has reached the Server (and, on the owner's ANVIL, the folder) */
  const flushNow = useCallback(async () => {
    const st = s.current;
    if (!st?.joined) return;
    for (let i = 0; i < 100 && st.inFlight; i++) await new Promise((r) => window.setTimeout(r, 50));
    await tick(st);
  }, [tick]);

  const st = s.current;
  return { status, active: status !== "off", people, others, me: cid, canEdit, closedWhy, closedTo, conflicts, resolve, marks, lockOf, lockOfAgent, touch, clearBox, holdAgent, takeover, flushNow,
    undo: useCallback(() => step(true), [step]), redo: useCallback(() => step(false), [step]),
    canUndo: !!st?.undo.length, canRedo: !!st?.redo.length };
}
export type Live = ReturnType<typeof useLive>;
