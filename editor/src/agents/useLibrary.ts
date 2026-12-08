import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { agentInfo, api, ApiError, type AgentsDeleted, type LibAgent, type LibAgentInfo } from "../api";
import type { AnvilNode, BoxNode, Executor, Flow } from "../types";
import { every } from "../poll";
import { canon } from "../share/bundle";
import { keepUnsaved } from "./unsaved";

/** the three kinds of bullet; old kinds (passthrough / script / llm-cli) stay in their boxes */
export const KINDS = ["agent", "python", "agent-python"] as const;
export type Kind = (typeof KINDS)[number];
export const KIND_LABEL: Record<Kind, string> = { agent: "Agent", python: "Python", "agent-python": "Agent + Python" };
export const KIND_ICON: Record<Kind, string> = { agent: "👤", python: "⚙", "agent-python": "👤⚙" };
export const isKind = (t: string): t is Kind => (KINDS as readonly string[]).includes(t);
export const NO_CATEGORY = "ไม่มีหมวด";

const blankDef = (kind: Kind): Executor =>
  kind === "python" ? { type: "python", scripts: [] }
    : kind === "agent" ? { type: "agent", provider: "codex", agents_md: "", extras: [] }  // phase 7 item 73: a new Agent starts with no extras
      : { type: "agent-python", provider: "codex", agents_md: "", scripts: [], extras: [] };

const settings = (ex: Executor): Executor => { const { agent: _a, ...rest } = ex; return rest; };
const agentOf = (n: AnvilNode) => (n.type === "box" ? n.data.executor.agent?.id ?? null : null);

/** The library id a box made before the library gets when its flow is opened (phase 7 item 142): the same every
 *  time, made from the flow's name and the box's id, so opening the flow again (or in a second window) before
 *  บันทึก finds the Agent the first open moved in instead of making another one. Four FNV-1a hashes of the UTF-8
 *  text with different seeds = 128 bits; plain JS because the team web is not always a secure page
 *  (crypto.subtle is missing there). The "box" in the id says where it came from. */
export function movedInId(flowName: string, boxId: string): string {
  const bytes = new TextEncoder().encode(`${flowName}\n${boxId}`);
  let hex = "";
  for (const seed of [0x811c9dc5, 0x01000193, 0x9e3779b9, 0x85ebca6b]) {
    let h = seed >>> 0;
    for (const b of bytes) h = Math.imul(h ^ b, 0x01000193) >>> 0;
    hex += h.toString(16).padStart(8, "0");
  }
  return `ag_box${hex}`;
}

/** The flow to send for the check a moment after each change (phase 7 item 179): a box whose Agent is in the
 *  library goes without its AGENTS.md, because the check takes every such box's settings from the library anyway
 *  (agent_refs.resolve, also on the team web). "Part 2 หาข่าว" went up as 7.7 MB on each change, 0.2 MB like this.
 *  Only for the check: what is saved, published or run keeps every box whole. */
export function forCheck(flow: Flow, lib: LibAgentInfo[] | null): Flow {
  if (!lib?.length) return flow;
  const listed = new Set(lib.map((a) => a.id));
  return { ...flow, nodes: flow.nodes.map((n) => {
    const ex = n.executor;
    if (!ex?.agent?.id || !listed.has(ex.agent.id) || typeof ex.agents_md !== "string") return n;
    const { agents_md: _md, ...rest } = ex;
    return { ...n, executor: rest };
  }) };
}

/** The Agent library of the factory open on the screen (phase 7 item 203: each factory has its own, the same for
 *  everyone who opens it, whatever machine), plus the boxes of the flow being edited (not saved yet) when counting
 *  how many units are left. watching = the library is on the screen: what others change shows within seconds. */
export function useAgentLibrary({ flowName, nodes, setNodes, loadSeq, fromDraft, say, watching }: {
  flowName: string; nodes: AnvilNode[]; loadSeq: number; say: (m: string) => void;
  /** the canvas shows the flow this browser kept, its factory not opened from the Server yet (item 269) */
  fromDraft: boolean;
  setNodes: (fn: (ns: AnvilNode[]) => AnvilNode[]) => void; watching: boolean;
}) {
  const [lib, setLib] = useState<LibAgentInfo[] | null>(null);
  // the factory every call names: the one open now (a save typed before a switch goes to the factory it was typed in)
  const flowRef = useRef(flowName);
  flowRef.current = flowName;
  const nodesRef = useRef(nodes);
  nodesRef.current = nodes;
  const libRef = useRef(lib);
  libRef.current = lib;
  /** the list changed here (also before React draws it again) */
  const putLib = useCallback((fn: (l: LibAgentInfo[] | null) => LibAgentInfo[] | null) => {
    libRef.current = fn(libRef.current);
    setLib(libRef.current);
  }, []);

  // The settings of the Agents this screen has needed, by id (phase 7 item 178, owner 19 Nov 2026: "ทำให้มันลื่น โหลดไว"):
  // the list has none (738 Agents with their AGENTS.md were 21.6 MB on every page load). Whatever puts an Agent's
  // settings into a box or shows them asks loadFull first; the type of the list (LibAgentInfo) has no def to take.
  const [full, setFull] = useState<ReadonlyMap<string, LibAgent>>(() => new Map());
  const fullRef = useRef(full);
  const keepFull = useCallback((list: LibAgent[]) => {
    if (!list.length) return;
    const m = new Map(fullRef.current);
    for (const a of list) m.set(a.id, a);
    fullRef.current = m;
    setFull(m);
  }, []);
  // changes waiting to be sent (below): their Agent's settings here are newer than the Server's
  const pending = useRef(new Map<string, { body: Partial<LibAgent>; timer: number }>());
  /** these Agents with all their settings: the ones held here, the rest asked of the Server (1000 a call) · an id
   *  the library does not have is left out (so is everything when the Server cannot be reached) */
  const loadFull = useCallback(async (ids: string[]): Promise<ReadonlyMap<string, LibAgent>> => {
    const want = [...new Set(ids)];
    const ask = want.filter((id) => !fullRef.current.has(id));
    const flow = flowRef.current;
    for (let i = 0; i < ask.length && flow; i += 1000) {
      const part = ask.slice(i, i + 1000) as [string, ...string[]];
      try { keepFull((await api.agentsFull(flow, part)).agents.filter((a) => !fullRef.current.has(a.id))); }
      catch { /* the Server cannot be reached: the ones not held here are left out */ }
    }
    return new Map(want.flatMap((id) => { const a = fullRef.current.get(id); return a ? [[id, a] as const] : []; }));
  }, [keepFull]);

  const refresh = useCallback(async () => {
    const flow = flowRef.current;
    if (!flow) { putLib(() => []); return; }  // no factory open: no library
    try {
      const r = await api.agents(flow);
      if (flowRef.current !== flow) return;  // another factory was opened meanwhile
      putLib(() => r.agents);
      // settings held here that the Server has changed since (another window, another flow): asked again when needed
      const now = new Map(r.agents.map((a) => [a.id, a.updated_at]));
      const keep = new Map([...fullRef.current].filter(([id, a]) => pending.current.has(id) || (now.has(id) && now.get(id) === a.updated_at)));
      if (keep.size !== fullRef.current.size) { fullRef.current = keep; setFull(keep); }
    } catch { /* server offline: keep what we have */ }
  }, [putLib]);
  // another factory: its own library (nothing of the one before stays: a pick, a delete never reaches it)
  useEffect(() => {
    putLib(() => null);
    fullRef.current = new Map(); setFull(fullRef.current);
    refresh();
  }, [flowName, refresh, putLib]);
  useEffect(() => { // not loaded yet (the server was not up): try again every few seconds
    if (lib !== null) return;
    return every(refresh, 3000);
  }, [lib, refresh]);
  // what the others change (made, renamed, deleted): every 5 s while the library is on the screen, else every 30 s
  const loaded = lib !== null;
  useEffect(() => (loaded ? every(refresh, watching ? 5000 : 30000) : undefined), [loaded, watching, refresh]);

  const inDraft = useMemo(() => {
    const m = new Map<string, number>();
    for (const n of nodes) { const id = agentOf(n); if (id) m.set(id, (m.get(id) ?? 0) + 1); }
    return m;
  }, [nodes]);
  /** units left: total − the boxes of this factory holding it (as it is on screen: the library is this factory's own) */
  const remaining = useCallback((a: LibAgentInfo) => a.total - (inDraft.get(a.id) ?? 0), [inDraft]);
  /** the boxes on the screen holding each Agent: [{id, label}] (what the list says as "ใช้ในกล่อง …") */
  const boxesOf = useMemo(() => {
    const m = new Map<string, { id: string; label: string }[]>();
    for (const n of nodes) { const id = agentOf(n); if (id && n.type === "box") m.set(id, [...(m.get(id) ?? []), { id: n.id, label: n.data.label || n.id }]); }
    return m;
  }, [nodes]);

  /** every box holding this Agent gets its new name, and its new settings when they changed (all units are the same Agent) */
  const spread = useCallback((id: string, name: string, def?: Executor) => {
    setNodes((ns) => ns.map((n) => (agentOf(n) === id && n.type === "box"
      // the version the box holds stays (item 189 step 2ก): it is what this change was made from
      ? { ...n, data: { ...n.data, executor: { ...(def ?? n.data.executor), agent: { ...n.data.executor.agent, id, name } } } } as BoxNode : n)));
  }, [setNodes]);
  /** the library's version of this Agent, as it is now, in the list, here and in every box holding it */
  const takeLibrary = useCallback((a: LibAgent) => {
    keepFull([a]);
    putLib((l) => l?.map((x) => (x.id === a.id ? agentInfo(a) : x)) ?? l);
    setNodes((ns) => ns.map((n) => (agentOf(n) === a.id && n.type === "box"
      ? { ...n, data: { ...n.data, executor: { ...a.def, agent: { id: a.id, name: a.name, ...(a.rev ? { rev: a.rev } : {}) } } } } as BoxNode : n)));
  }, [keepFull, putLib, setNodes]);
  // one save of an Agent at a time: the next one is made from the version the last one gave (its base, item 189 step 2ก)
  const flying = useRef(new Map<string, Promise<void>>());
  // a draft: the changes of one Agent typed one after another here, made from one version (its origin, the one this
  // screen showed when the typing began; Codex 22 Nov 2026). Each save goes from the version the draft's last save
  // gave. One refused (someone saved another version meanwhile) = the draft stops: no save of it goes after (a later
  // one sent from the version the screen read then went over theirs), what was typed last waits in unsaved.ts, and
  // the next typing is a new draft from the library's version. A draft ends when all of it is in.
  const drafts = useRef(new Map<string, { n: number; base?: string; latest?: string; name: string }>());
  const draftN = useRef(0);

  // changes are sent to the server a moment after the last one (typing in AGENTS.md changes it on every key)
  const update = useCallback((id: string, patch: Partial<Pick<LibAgent, "name" | "category" | "total" | "def">>) => {
    const cur = libRef.current?.find((a) => a.id === id);
    if (!cur) return;
    const { def: given, ...fields } = patch;
    const def = given ? settings(given) : undefined;
    const next: LibAgentInfo = { ...cur, ...fields, ...(def ? { kind: def.type } : {}) };
    putLib((l) => l?.map((a) => (a.id === id ? next : a)) ?? l);
    const had = fullRef.current.get(id);
    let draft = drafts.current.get(id);
    if (!draft) { draft = { n: ++draftN.current, base: had?.rev, name: next.name }; drafts.current.set(id, draft); }
    draft.name = next.name;
    if (def?.agents_md !== undefined) draft.latest = def.agents_md;
    const mine = draft.n;
    if (def || had) keepFull([{ ...next, def: def ?? had!.def, ...(had?.rev ? { rev: had.rev } : {}) }]);
    if (def || patch.name) spread(id, next.name, def);
    const p = pending.current.get(id);
    if (p) window.clearTimeout(p.timer);
    const body = { ...(p?.body ?? {}), ...fields, ...(def ? { def } : {}) };
    const flow = flowRef.current;
    const send = (said: boolean) => {
      pending.current.delete(id);
      const run: Promise<void> = (flying.current.get(id) ?? Promise.resolve()).then(() => {
        const d = drafts.current.get(id);
        if (d?.n !== mine) return null;  // its draft was refused: nothing of it goes any more
        return api.updateAgent(flow, id, { ...body, ...(d.base && (body.def || body.name) ? { base: d.base } : {}) });
      }).then((a) => {
        if (!a) return;
        const d = drafts.current.get(id);
        // a save of the count or the group only (no name, no settings) was not checked against a version: the version
        // it gives back may be someone else's, saved meanwhile, so neither the draft nor the copy here takes it (else
        // the next save of text typed from the old version went over theirs with their version as its base; Codex 22
        // Nov 2026). The copy keeps its old time too, so the next look at the list reads the settings again.
        const checked = Boolean(body.def || body.name);
        if (checked && d?.n === mine) d.base = a.rev;  // the next save of the draft is made from this one
        // the Server's version of it and its time, so the next look at the list does not take these settings as old
        const held = fullRef.current.get(id);
        if (held && checked) keepFull([{ ...held, rev: a.rev, ...(pending.current.has(id) ? {} : { updated_at: a.updated_at }) }]);
        if (!pending.current.has(id)) putLib((l) => l?.map((x) => (x.id === id ? { ...x, updated_at: a.updated_at } : x)) ?? l);
        if (d?.n === mine && !pending.current.has(id) && flying.current.get(id) === run) drafts.current.delete(id);  // all of it is in
      }).catch(async (e) => {
        if (e instanceof ApiError && e.code === "AGENT_STALE") {
          // someone saved another version after this draft began: theirs stays, the draft stops, what was typed last
          // waits in the box's AGENTS.md (unsaved.ts), and the boxes show the library's version
          const d = drafts.current.get(id);
          if (d?.n !== mine) return;
          const w = pending.current.get(id);
          if (w) { window.clearTimeout(w.timer); pending.current.delete(id); }
          drafts.current.delete(id);
          keepUnsaved(id, d.name, d.latest ?? body.def?.agents_md);
          try { const fresh = (await api.agentsFull(flow, [id])).agents[0]; if (fresh) takeLibrary(fresh); } catch { /* the next look gets it */ }
          say(`${(e as Error).message} · คำที่พิมพ์ไว้ดูได้ที่ AGENTS.md ของกล่อง`);
          return;
        }
        // its old version could not be kept yet (agents.OldNotKept): what was typed stays here and goes again
        // (said once), unless a newer change of this Agent is on its way already
        const again = e instanceof ApiError && e.code === "OLD_NOT_KEPT";
        if (!again || !said) say(`บันทึก Agent ${next.name} ไม่ได้: ${(e as Error).message}`);
        if (again && !pending.current.has(id)) pending.current.set(id, { body, timer: window.setTimeout(() => send(true), 2500) });
      });
      flying.current.set(id, run);
    };
    pending.current.set(id, { body, timer: window.setTimeout(() => send(false), 600) });
  }, [spread, say, putLib, keepFull, takeLibrary]);
  /** a box's settings changed (from the right panel): they are the Agent's settings */
  const updateFromBox = useCallback((id: string, ex: Executor) => update(id, { def: ex }), [update]);

  /** someone else changed a box that holds this Agent (editing together, phase 7 item 6): the room wrote the factory's
   *  library already (live._agent_in, the owner's and the team's side alike, item 203): the list here looks again soon,
   *  and the settings held here of this Agent are read again when needed */
  const absorbTimer = useRef<number | null>(null);
  const absorb = useCallback((id: string, _name: string, _ex: Executor) => {
    if (!pending.current.has(id)) { const m = new Map(fullRef.current); m.delete(id); fullRef.current = m; setFull(m); }
    if (absorbTimer.current) window.clearTimeout(absorbTimer.current);
    absorbTimer.current = window.setTimeout(() => { absorbTimer.current = null; refresh(); }, 800);
  }, [refresh]);

  /** a whole Agent the Server just made or copied: in the list, and its settings held here */
  const added = useCallback((a: LibAgent) => {
    putLib((l) => [...(l ?? []), agentInfo(a)]);
    keepFull([a]);
  }, [putLib, keepFull]);
  const create = useCallback(async (kind: Kind, name: string, category = "", def?: Executor, total = 1) => {
    try {
      const a = await api.createAgent(flowRef.current, { name, category, total, def: def ? settings(def) : blankDef(kind) });
      added(a);
      return a;
    } catch (e) { say(`สร้าง Agent ไม่ได้: ${(e as Error).message}`); return null; }
  }, [say, added]);
  const copy = useCallback(async (id: string) => {
    try { const a = await api.copyAgent(flowRef.current, id); added(a); return a; }
    catch (e) { say(`ทำสำเนาไม่ได้: ${(e as Error).message}`); return null; }
  }, [say, added]);
  /** ลบ these (by id: there is no "every Agent"). One a box on the screen holds is not sent (the Server asks its own
   *  again right before, for a box someone else just put it on): both come back in skipped. null = refused (said). */
  const removeMany = useCallback(async (ids: string[]): Promise<AgentsDeleted | null> => {
    const here = ids.filter((id) => !inDraft.get(id));
    const held = ids.filter((id) => inDraft.get(id)).map((id) => ({ id, name: libRef.current?.find((x) => x.id === id)?.name ?? id,
      boxes: (boxesOf.get(id) ?? []).map((b) => b.label) }));
    if (!here.length) return { deleted: [], skipped: held, missing: [], undo: null };
    try {
      const r = await api.deleteAgents(flowRef.current, here as [string, ...string[]]);
      const gone = new Set(r.deleted);
      putLib((l) => l?.filter((x) => !gone.has(x.id)) ?? l);
      return { ...r, skipped: [...held, ...r.skipped] };
    } catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); return null; }
  }, [inDraft, boxesOf, say, putLib]);
  /** เลิกทำ one ลบ: every Agent of it back as it was */
  const restore = useCallback(async (undo: string) => {
    try { const r = await api.restoreAgents(flowRef.current, undo); await refresh(); return r; }
    catch (e) { say(`เลิกทำไม่ได้: ${(e as Error).message}`); return null; }
  }, [refresh, say]);
  /** คัดลอกมาโรงงานนี้: copies (ids of their own) of these Agents of another factory */
  const take = useCallback(async (from: string, ids: string[]) => {
    if (!ids.length) return null;
    try { const r = await api.takeAgents(flowRef.current, from, ids as [string, ...string[]]); for (const a of r.made) added(a); return r; }
    catch (e) { say(`คัดลอกไม่ได้: ${(e as Error).message}`); return null; }
  }, [added, say]);
  /** ย้ายหมวด: these into one group */
  const regroup = useCallback(async (ids: string[], category: string) => {
    if (!ids.length) return null;
    try {
      const r = await api.regroupAgents(flowRef.current, ids as [string, ...string[]], category);
      const moved = new Set(ids);
      putLib((l) => l?.map((x) => (moved.has(x.id) ? { ...x, category } : x)) ?? l);
      return r;
    } catch (e) { say(`ย้ายหมวดไม่ได้: ${(e as Error).message}`); return null; }
  }, [putLib, say]);

  // ---- loading the gun, unloading it
  const attach = useCallback(async (boxId: string, id: string) => {
    const a = libRef.current?.find((x) => x.id === id);
    if (!a) return false;
    const box = nodesRef.current.find((n) => n.id === boxId);
    if (!box || box.type !== "box") return false;
    if (box.data.executor.agent?.id === id) return true;
    if (remaining(a) <= 0) { say(`"${a.name}" ใช้ครบ ${a.total} ตัวแล้ว เพิ่มจำนวนในคลังก่อน`); return false; }
    const whole = (await loadFull([id])).get(id);
    if (!whole) { say(`อ่านค่าของ "${a.name}" จากคลังไม่ได้ ลองวางใหม่อีกครั้ง`); return false; }
    setNodes((ns) => ns.map((n) => (n.id === boxId && n.type === "box"
      ? { ...n, data: { ...n.data, executor: { ...whole.def, agent: { id: a.id, name: a.name, ...(whole.rev ? { rev: whole.rev } : {}) } } } } as BoxNode : n)));
    const old = box.data.executor.agent;
    say(old ? `เปลี่ยน ${old.name} เป็น ${a.name} (${old.name} กลับเข้าคลัง)` : `แปะ ${a.name} ที่กล่อง ${box.data.label} แล้ว`);
    return true;
  }, [remaining, setNodes, say, loadFull]);
  const detach = useCallback((boxId: string) => {
    const box = nodesRef.current.find((n) => n.id === boxId);
    if (!box || box.type !== "box" || !box.data.executor.agent) return;
    const name = box.data.executor.agent.name;
    setNodes((ns) => ns.map((n) => (n.id === boxId && n.type === "box"
      ? { ...n, data: { ...n.data, executor: { type: "none" } } } as BoxNode : n)));
    say(`เอา ${name} ออกจากกล่อง ${box.data.label} แล้ว (คืนเข้าคลัง)`);
  }, [setNodes, say]);
  const move = useCallback((fromBox: string, toBox: string) => {
    const from = nodesRef.current.find((n) => n.id === fromBox);
    const to = nodesRef.current.find((n) => n.id === toBox);
    if (!from || from.type !== "box" || !to || to.type !== "box" || fromBox === toBox || !from.data.executor.agent) return;
    const ex = from.data.executor;
    setNodes((ns) => ns.map((n) => {
      if (n.type !== "box") return n;
      if (n.id === toBox) return { ...n, data: { ...n.data, executor: ex } } as BoxNode;
      if (n.id === fromBox) return { ...n, data: { ...n.data, executor: { type: "none" } } } as BoxNode;
      return n;
    }));
    const old = to.data.executor.agent;
    say(`ย้าย ${ex.agent!.name} ไปกล่อง ${to.data.label}${old ? ` (${old.name} กลับเข้าคลัง)` : ""}`);
  }, [setNodes, say]);

  // ---- when a flow is opened: boxes take their Agent as the library has it now, and boxes made before
  // the library (or Agents the library does not have, e.g. a flow from another machine) are moved in.
  // A box made before the library has no Agent id: it is moved in under movedInId(flow, box), never a new random id
  // (phase 7 item 142, 18 Nov 2026: each open of an unsaved flow made every box's Agent again, 94 Agents for 27 boxes).
  // Only on a flow the canvas has really opened (phase 7 item 269, 5 Dec 2026: a page loaded again showed the flow its
  // browser kept from hours before while the factory was still being opened from the Server; this ran on that old
  // flow, put "4.1 บก.คัดข่าว v2", deleted at 03:19, back into เฝ้า 1's library and, the factory open by then, over the
  // Agent the box had: 29 jobs failed at ▶). fromDraft = that kept flow is what the canvas shows. A flow opened again
  // meanwhile (loadSeq moved on) or a box whose Agent changed meanwhile (the room, another window) is not touched.
  const synced = useRef(-1);
  const seqNow = useRef(loadSeq);
  seqNow.current = loadSeq;
  useEffect(() => {
    if (!lib || fromDraft || synced.current === loadSeq) return;
    synced.current = loadSeq;
    const seq = loadSeq;
    (async () => {
      // the settings of only the Agents this flow's boxes hold (item 178)
      const listed = new Set(lib.map((a) => a.id));
      const held = nodesRef.current.flatMap((n) => {
        if (n.type !== "box") return [];
        const id = n.data.executor.agent?.id ?? (isKind(n.data.executor.type) && flowName.trim() ? movedInId(flowName, n.id) : null);
        return id && listed.has(id) ? [id] : [];
      });
      const byId = new Map(await loadFull(held));
      const assign = new Map<string, Executor>(); // box id → executor
      const counts = new Map<string, number>();
      for (const n of nodesRef.current) { const id = agentOf(n); if (id) counts.set(id, (counts.get(id) ?? 0) + 1); }
      let moved = 0;
      let followed = 0;
      let unnamed = 0;
      const had = new Map<string, string | null>(); // box id → the Agent id it had when read here
      for (const n of nodesRef.current) {
        if (seqNow.current !== seq) return; // another flow on the canvas now: nothing of this one goes in
        if (n.type !== "box") continue;
        const ex = n.data.executor;
        const carried = ex.agent?.id;
        had.set(n.id, carried ?? null);
        if (!carried && !isKind(ex.type)) continue; // passthrough / script / llm-cli stay in their boxes
        if (!carried && !flowName.trim()) { unnamed += 1; continue; } // no name = no id that stays the same
        const id = carried ?? movedInId(flowName, n.id);
        const name = (ex.agent?.name || n.data.label || "").trim() || "Agent"; // as the library keeps it (trimmed)
        let a = byId.get(id) ?? null;
        if (!a) {
          try {
            a = await api.createAgent(flowName, { id, name, category: "",
              total: Math.max(1, carried ? counts.get(id) ?? 1 : 1), def: settings(ex) });
            moved += 1;
          } catch {
            // refused, e.g. another window moved the same box in a moment ago ("มี Agent รหัสนี้ในคลังแล้ว"):
            // use it only if the library really has it now
            a = (await api.agentsFull(flowName, [id]).catch(() => null))?.agents.find((x) => x.id === id) ?? null;
          }
          if (!a) continue;
        }
        if (!carried && (a.name !== name || canon(a.def) !== canon(settings(ex)))) {
          // the saved file does not hold the id yet and its box differs from the copy the last open moved in: which
          // version it was made from cannot be told, so the library's stays and the box takes it (item 189 step 2ก,
          // Codex 22 Nov 2026: before, the box's old settings went over a newer library with the newest base)
          followed += 1;
        }
        byId.set(a.id, a);
        assign.set(n.id, { ...a.def, agent: { id: a.id, name: a.name, ...(a.rev ? { rev: a.rev } : {}) } });
      }
      keepFull([...byId.values()].filter((a) => fullRef.current.get(a.id) !== a));
      if (unnamed) say(`ยังไม่ได้ย้าย Agent ของกล่องเดิม ${unnamed} กล่องเข้าคลัง: ตั้งชื่อผังก่อน แล้วเปิดผังใหม่`);
      if (followed && !moved) await refresh();  // (the boxes below take the library's)
      if (followed) say(`กล่องเดิม ${followed} กล่องใช้ Agent ตามที่อยู่ในคลัง (ไฟล์ผังไม่ได้บอกว่าสำเนาในกล่องเป็นรุ่นไหน จึงไม่เอาไปทับคลัง)`);
      if (moved) { await refresh(); say(`ย้าย Agent ของกล่องเดิม ${moved} กล่องเข้าคลังของโรงงานนี้แล้ว`); }
      if (assign.size && seqNow.current === seq) {
        setNodes((ns) => ns.map((n) => (assign.has(n.id) && n.type === "box" && (n.data.executor.agent?.id ?? null) === had.get(n.id)
          ? { ...n, data: { ...n.data, executor: assign.get(n.id)! } } as BoxNode : n)));
      }
    })();
  }, [lib, fromDraft, loadSeq, flowName, refresh, setNodes, say, loadFull, keepFull]);

  return { flowName, lib, full, loadFull, inDraft, boxesOf, remaining, refresh, update, updateFromBox, absorb, create, copy, removeMany, restore, take, regroup, attach, detach, move };
}
export type AgentLibrary = ReturnType<typeof useAgentLibrary>;
