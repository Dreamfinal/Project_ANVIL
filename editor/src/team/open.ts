/** Opening a flow from the owner's machine without sending again what this browser already holds (phase 7 item
 *  87, owner 16 Nov 2026: "พอโรงงานใหญ่มาก มันโหลดผังช้ามาก"; a member: slow when opening a flow to look at).
 *  A big factory was ~7 MB through the owner's home internet on every open, mostly its Agents' AGENTS.md.
 *
 *  The browser says what it has: the stored files of the flow it opened last time, and for each library Agent
 *  the digest the owner's machine gave it last time, if that Agent was not changed here since. */
import type { ShareAgent } from "../share/bundle";
import { executorRefs } from "../share/bundle";
import * as store from "./store";

const SEEN = "anvil.team.agentDigests";
type Seen = Record<string, { d: string; at: string | null }>;
const seen = (): Seen => {
  try { const v = JSON.parse(localStorage.getItem(SEEN) || "{}"); return v && typeof v === "object" ? v as Seen : {}; } catch { return {}; }
};

/** an Agent as the owner's machine sends it: its work, or "same" = the one this browser holds */
export type SentAgent = Omit<ShareAgent, "def"> & { def?: ShareAgent["def"]; digest?: string; same?: boolean };
export type Have = { blobs: string[]; agents: Record<string, string> };

/** what this browser holds for `name` */
export async function haveFor(name: string): Promise<Have> {
  const p = await store.getProject(name).catch(() => null);
  const refs = new Set<string>();
  for (const f of p ? [p.flow, p.base?.flow] : []) for (const n of f?.nodes ?? []) for (const s of executorRefs(n.executor)) refs.add(s);
  for (const a of p?.base?.agents ?? []) for (const s of executorRefs(a.def)) refs.add(s);
  const blobs: string[] = [];
  for (const s of refs) if (await store.hasBlob(s)) blobs.push(s);
  const known = seen(), agents: Record<string, string> = {};
  for (const a of await store.listAgents()) {
    const k = known[a.id];
    if (k && a.updated_at && k.at === a.updated_at) agents[a.id] = k.d;
  }
  return { blobs, agents };
}

/** the Agents with their work: "same" ones from this browser's library; null when one is no longer here */
export async function withWork(agents: SentAgent[]): Promise<ShareAgent[] | null> {
  const out: ShareAgent[] = [];
  for (const a of agents) {
    let def = a.def;
    if (a.same || !def) {
      const mine = await store.getAgent(a.id);
      if (!mine) return null;
      def = mine.def;
    }
    out.push({ id: a.id, name: a.name, category: a.category, total: a.total, def });
  }
  return out;
}

/** after the flow is kept here: each Agent's digest, with this browser's copy as it now stands */
export async function remember(agents: SentAgent[]): Promise<void> {
  const known = seen();
  for (const a of agents) {
    if (!a.digest) continue;
    const mine = await store.getAgent(a.id);
    if (mine) known[a.id] = { d: a.digest, at: mine.updated_at }; else delete known[a.id];
  }
  try { localStorage.setItem(SEEN, JSON.stringify(known)); } catch { /* full or private: everything comes next time */ }
}
