import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, type LibAgent } from "../api";
import { TEAM } from "../team/mode";
import type { AnvilNode, BoxNode, Executor } from "../types";
import { every } from "../poll";
import { canon } from "../share/bundle";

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

/** The Agent library as the editor sees it: the server's list, plus the boxes of the flow being edited
 *  (not saved yet) when counting how many units are left. */
export function useAgentLibrary({ flowName, nodes, setNodes, loadSeq, say }: {
  flowName: string; nodes: AnvilNode[]; loadSeq: number; say: (m: string) => void;
  setNodes: (fn: (ns: AnvilNode[]) => AnvilNode[]) => void;
}) {
  const [lib, setLib] = useState<LibAgent[] | null>(null);
  const [uses, setUses] = useState<Record<string, Record<string, number>>>({});
  const nodesRef = useRef(nodes);
  nodesRef.current = nodes;
  const libRef = useRef(lib);
  libRef.current = lib;

  const refresh = useCallback(async () => {
    try { const r = await api.agents(); setLib(r.agents); setUses(r.uses); } catch { /* server offline: keep what we have */ }
  }, []);
  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => { // not loaded yet (the server was not up): try again every few seconds
    if (lib !== null) return;
    return every(refresh, 3000);
  }, [lib, refresh]);

  const inDraft = useMemo(() => {
    const m = new Map<string, number>();
    for (const n of nodes) { const id = agentOf(n); if (id) m.set(id, (m.get(id) ?? 0) + 1); }
    return m;
  }, [nodes]);
  /** units left: total − boxes in other saved flows − boxes in this flow (as it is on screen) */
  const remaining = useCallback((a: LibAgent) => {
    const others = Object.entries(uses[a.id] ?? {}).reduce((s, [f, n]) => s + (f === flowName ? 0 : n), 0);
    return a.total - others - (inDraft.get(a.id) ?? 0);
  }, [uses, inDraft, flowName]);
  const usedIn = useCallback((id: string) => {
    const m: Record<string, number> = { ...(uses[id] ?? {}) };
    delete m[flowName];
    if (inDraft.get(id)) m[flowName] = inDraft.get(id)!;
    return m;
  }, [uses, inDraft, flowName]);

  /** every box holding this Agent gets its new settings / name (all units are the same Agent) */
  const spread = useCallback((a: LibAgent) => {
    setNodes((ns) => ns.map((n) => (agentOf(n) === a.id && n.type === "box"
      ? { ...n, data: { ...n.data, executor: { ...a.def, agent: { id: a.id, name: a.name } } } } as BoxNode : n)));
  }, [setNodes]);

  // changes are sent to the server a moment after the last one (typing in AGENTS.md changes it on every key)
  const pending = useRef(new Map<string, { body: Partial<LibAgent>; timer: number }>());
  const update = useCallback((id: string, patch: Partial<Pick<LibAgent, "name" | "category" | "total" | "def">>) => {
    const cur = libRef.current?.find((a) => a.id === id);
    if (!cur) return;
    const next: LibAgent = { ...cur, ...patch, ...(patch.def ? { def: settings(patch.def) } : {}) };
    setLib((l) => l?.map((a) => (a.id === id ? next : a)) ?? l);
    libRef.current = libRef.current?.map((a) => (a.id === id ? next : a)) ?? null;
    if (patch.def || patch.name) spread(next);
    const p = pending.current.get(id);
    if (p) window.clearTimeout(p.timer);
    const body = { ...(p?.body ?? {}), ...patch, ...(patch.def ? { def: next.def } : {}) };
    const timer = window.setTimeout(() => {
      pending.current.delete(id);
      api.updateAgent(id, body).catch((e) => say(`บันทึก Agent ${next.name} ไม่ได้: ${(e as Error).message}`));
    }, 600);
    pending.current.set(id, { body, timer });
  }, [spread, say]);
  /** a box's settings changed (from the right panel): they are the Agent's settings */
  const updateFromBox = useCallback((id: string, ex: Executor) => update(id, { def: ex }), [update]);

  /** someone else changed a box that holds this Agent (editing together, phase 7 item 6): the library here follows.
   *  On the owner's ANVIL the Server's library has it already; the team web keeps its own in the browser. */
  const absorb = useCallback((id: string, name: string, ex: Executor) => {
    const def = settings(ex);
    const cur = libRef.current?.find((a) => a.id === id);
    if (cur && cur.name === name && JSON.stringify(cur.def) === JSON.stringify(def)) return;
    if (!cur) {
      if (TEAM) api.createAgent({ id, name, category: flowName, total: 1, def }).then(() => refresh()).catch(() => {});
      else refresh();
      return;
    }
    const next = { ...cur, name, def };
    setLib((l) => l?.map((a) => (a.id === id ? next : a)) ?? l);
    libRef.current = libRef.current?.map((a) => (a.id === id ? next : a)) ?? null;
    if (TEAM) api.updateAgent(id, { name, def }).catch(() => {});
  }, [flowName, refresh]);

  const create = useCallback(async (kind: Kind, name: string, category = flowName, def?: Executor, total = 1) => {
    try {
      const a = await api.createAgent({ name, category, total, def: def ? settings(def) : blankDef(kind) });
      setLib((l) => [...(l ?? []), a]);
      libRef.current = [...(libRef.current ?? []), a];
      return a;
    } catch (e) { say(`สร้าง Agent ไม่ได้: ${(e as Error).message}`); return null; }
  }, [flowName, say]);
  const copy = useCallback(async (id: string) => {
    try { const a = await api.copyAgent(id); setLib((l) => [...(l ?? []), a]); say(`ทำสำเนาเป็น "${a.name}" แล้ว`); return a; }
    catch (e) { say(`ทำสำเนาไม่ได้: ${(e as Error).message}`); return null; }
  }, [say]);
  const remove = useCallback(async (id: string) => {
    const a = libRef.current?.find((x) => x.id === id);
    if (!a) return;
    if (inDraft.get(id)) { say(`"${a.name}" ยังแปะอยู่ในกล่องของผังนี้ เอาออกจากกล่องก่อนจึงลบได้`); return; }
    if (!window.confirm(`ลบ Agent "${a.name}" ออกจากคลัง? ลบแล้วกู้คืนไม่ได้`)) return;
    try { await api.deleteAgent(id); setLib((l) => l?.filter((x) => x.id !== id) ?? l); say(`ลบ "${a.name}" แล้ว`); }
    catch (e) { say((e as Error).message); }
  }, [inDraft, say]);

  // ---- loading the gun, unloading it
  const attach = useCallback((boxId: string, id: string) => {
    const a = libRef.current?.find((x) => x.id === id);
    if (!a) return false;
    const box = nodesRef.current.find((n) => n.id === boxId);
    if (!box || box.type !== "box") return false;
    if (box.data.executor.agent?.id === id) return true;
    if (remaining(a) <= 0) { say(`"${a.name}" ใช้ครบ ${a.total} ตัวแล้ว เพิ่มจำนวนในคลังก่อน`); return false; }
    setNodes((ns) => ns.map((n) => (n.id === boxId && n.type === "box"
      ? { ...n, data: { ...n.data, executor: { ...a.def, agent: { id: a.id, name: a.name } } } } as BoxNode : n)));
    const old = box.data.executor.agent;
    say(old ? `เปลี่ยน ${old.name} เป็น ${a.name} (${old.name} กลับเข้าคลัง)` : `แปะ ${a.name} ที่กล่อง ${box.data.label} แล้ว`);
    return true;
  }, [remaining, setNodes, say]);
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
  const synced = useRef(-1);
  useEffect(() => {
    if (!lib || synced.current === loadSeq) return;
    synced.current = loadSeq;
    (async () => {
      const byId = new Map(lib.map((a) => [a.id, a]));
      const assign = new Map<string, Executor>(); // box id → executor
      const counts = new Map<string, number>();
      for (const n of nodesRef.current) { const id = agentOf(n); if (id) counts.set(id, (counts.get(id) ?? 0) + 1); }
      let moved = 0;
      let followed = 0;
      let unnamed = 0;
      for (const n of nodesRef.current) {
        if (n.type !== "box") continue;
        const ex = n.data.executor;
        const carried = ex.agent?.id;
        if (!carried && !isKind(ex.type)) continue; // passthrough / script / llm-cli stay in their boxes
        if (!carried && !flowName.trim()) { unnamed += 1; continue; } // no name = no id that stays the same
        const id = carried ?? movedInId(flowName, n.id);
        const name = (ex.agent?.name || n.data.label || "").trim() || "Agent"; // as the library keeps it (trimmed)
        let a = byId.get(id) ?? null;
        if (!a) {
          try {
            a = await api.createAgent({ id, name, category: flowName,
              total: Math.max(1, carried ? counts.get(id) ?? 1 : 1), def: settings(ex) });
            moved += 1;
          } catch {
            // refused, e.g. another window moved the same box in a moment ago ("มี Agent รหัสนี้ในคลังแล้ว"):
            // use it only if the library really has it now
            a = (await api.agents().catch(() => null))?.agents.find((x) => x.id === id) ?? null;
          }
          if (!a) continue;
        }
        if (!carried && (a.name !== name || canon(a.def) !== canon(settings(ex)))) {
          // the saved file does not hold the id yet, so its box is what was saved: it wins over the copy the last open
          // moved in (the flow file was edited in between, e.g. by Codex, or the library copy was changed and the flow
          // never saved). Same as before item 142, when each open made a fresh copy, minus the copy.
          try { a = await api.updateAgent(id, { name, def: settings(ex) }); followed += 1; }
          catch { continue; } // the box keeps its own settings and no id: the next open tries again
        }
        byId.set(a.id, a);
        assign.set(n.id, { ...a.def, agent: { id: a.id, name: a.name } });
      }
      if (unnamed) say(`ยังไม่ได้ย้าย Agent ของกล่องเดิม ${unnamed} กล่องเข้าคลัง: ตั้งชื่อผังก่อน แล้วเปิดผังใหม่`);
      if (followed && !moved) await refresh();
      if (followed) say(`Agent ในคลังของกล่องเดิม ${followed} กล่องเปลี่ยนตามไฟล์ผังแล้ว (ไฟล์ถูกแก้หลังเปิดครั้งก่อน)`);
      if (moved) { await refresh(); say(`ย้าย Agent ของกล่องเดิม ${moved} กล่องเข้าคลังแล้ว (หมวด ${flowName})`); }
      if (assign.size) {
        setNodes((ns) => ns.map((n) => (assign.has(n.id) && n.type === "box"
          ? { ...n, data: { ...n.data, executor: assign.get(n.id)! } } as BoxNode : n)));
      }
    })();
  }, [lib, loadSeq, flowName, refresh, setNodes, say]);

  return { lib, uses, inDraft, remaining, usedIn, refresh, update, updateFromBox, absorb, create, copy, remove, attach, detach, move };
}
export type AgentLibrary = ReturnType<typeof useAgentLibrary>;
