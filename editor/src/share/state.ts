/** Getting a flow into and out of a .anvil file, on either side: the owner's ANVIL (files on its server)
 *  and the team web (files in the browser, answered by team/server.ts through the same /api calls). */
import { api, type LibAgent } from "../api";
import type { ExampleRef, Executor, Flow } from "../types";
import { agentIds, canon, fromBase64, type Bundle, type ShareAgent, type ShareState } from "./bundle";

export async function getBlob(sha: string): Promise<Uint8Array | null> {
  const r = await fetch(`/api/blobs/${sha}`);
  return r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
}
async function putBlob(sha: string, data: Uint8Array): Promise<void> {
  const r = await fetch(`/api/blobs/${sha}`, { method: "PUT", headers: { "Content-Type": "application/octet-stream" }, body: new Blob([data.slice().buffer]) });
  if (!r.ok) throw new Error(`เก็บไฟล์แนบไม่ได้ (${r.status})`);
}

/** how many controls a stored panel file holds; also reads a panel inside a file not brought in yet */
export function controlCounter(extra?: Record<string, string>) {
  const cache = new Map<string, number | null>();
  return async (sha: string): Promise<number | null> => {
    if (cache.has(sha)) return cache.get(sha)!;
    let n: number | null = null;
    try {
      const data = extra?.[sha] ? fromBase64(extra[sha]) : await getBlob(sha);
      if (data) { const doc = JSON.parse(new TextDecoder().decode(data)); n = Array.isArray(doc?.controls) ? doc.controls.length : null; }
    } catch { n = null; }
    cache.set(sha, n);
    return n;
  };
}

/** the flow on screen and the library Agents its boxes hold */
export function shareState(flow: Flow, lib: LibAgent[] | null): ShareState {
  const byId = new Map((lib ?? []).map((a) => [a.id, a]));
  const agents: ShareAgent[] = [];
  for (const id of agentIds(flow)) {
    const a = byId.get(id);
    const box = flow.nodes.find((n) => n.executor?.agent?.id === id);
    if (a) agents.push({ id, name: a.name, category: a.category, total: a.total, def: a.def });
    else if (box?.executor) {
      const { agent, ...def } = box.executor;
      agents.push({ id, name: agent!.name, category: flow.name, total: flow.nodes.filter((n) => n.executor?.agent?.id === id).length, def });
    }
  }
  return { flow, agents };
}

/** what a bundle holds, for the dialogs */
export function stateSummary(s: ShareState) {
  const boxes = s.flow.nodes.filter((n) => n.kind === "box");
  return {
    boxes: boxes.length,
    agentsMd: boxes.filter((n) => (n.executor?.agents_md ?? "").trim()).length,
    examples: boxes.reduce((k, n) => k + (n.executor?.examples?.length ?? 0), 0),
    scripts: boxes.reduce((k, n) => k + (n.executor?.scripts?.length ?? 0), 0),
    panels: boxes.filter((n) => n.executor?.panel).length,
    agents: s.agents.length,
  };
}

/** put a bundle's files and Agents into this browser (the team web keeps a copy of a flow from the owner's machine)
 *  and give the flow to show. Agents keep their ids: a box points at the same Agent on both sides. keep = how an
 *  Agent is written (the team web's own store: never the factory's library on the Server, which the copies here
 *  must not go back over, phase 7 item 203). PDFs the team web could not read get their text read here (readPdfs). */
export async function bringIn(b: Bundle, lib: LibAgent[] | null, opts: { readPdfs: boolean; keep: (a: LibAgent) => Promise<void> }): Promise<Flow> {
  for (const [sha, b64] of Object.entries(b.blobs)) await putBlob(sha, fromBase64(b64));
  // PDF examples without their text
  const texts = new Map<string, ExampleRef["text"]>();
  const fill = async (ex: Executor | undefined): Promise<Executor | undefined> => {
    if (!ex?.examples?.length || !opts.readPdfs) return ex;
    const examples: ExampleRef[] = [];
    for (const f of ex.examples) {
      if (!/\.pdf$/i.test(f.name) || f.text) { examples.push(f); continue; }
      if (!texts.has(f.sha256)) { try { texts.set(f.sha256, await api.pdfText(f.sha256)); } catch { texts.set(f.sha256, undefined); } }
      const t = texts.get(f.sha256);
      examples.push(t ? { ...f, text: t } : f);
    }
    return { ...ex, examples };
  };
  const nodes = [];
  for (const n of b.flow.nodes) nodes.push(n.executor ? { ...n, executor: await fill(n.executor) } : n);
  const flow: Flow = { ...b.flow, nodes };
  const have = new Map((lib ?? []).map((a) => [a.id, a]));
  for (const a of b.agents) {
    const def = (await fill(a.def)) ?? a.def;
    const used = flow.nodes.filter((n) => n.executor?.agent?.id === a.id).length;
    const cur = have.get(a.id);
    if (cur) {
      const total = Math.max(cur.total, a.total, used, 1);
      // the category follows the owner's (phase 7 item 110, owner 17 Nov 2026: "คลัง Agent เครื่อง BIG กับ เบน เห็นไม่
      // ตรงกัน"): the owner merged categories, and a browser that held the Agents from before kept the old names
      const category = a.category || cur.category;
      if (canon(cur.def) !== canon(def) || cur.name !== a.name || cur.total !== total || (cur.category ?? "") !== (category ?? "")) {
        await opts.keep({ ...cur, name: a.name, def, total, category, updated_at: new Date().toISOString() });
      }
    } else {
      await opts.keep({ id: a.id, name: a.name, category: a.category, total: Math.max(a.total, used, 1), def, updated_at: new Date().toISOString() });
    }
  }
  return flow;
}

/** the owner's record of what was brought in (server, Mongo "share_imports") */
export type ImportRecord = { id: string; project: string; at: string; kind: "import" | "undo"; by: string; note: string;
  made_at: string | null; backup: string; received: string | null; changes: string[] };
export const importsApi = {
  list: async (project: string): Promise<ImportRecord[]> => {
    const r = await fetch(`/api/projects/${encodeURIComponent(project)}/imports`);
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json();
  },
  add: async (project: string, rec: Omit<ImportRecord, "id" | "at" | "project">): Promise<ImportRecord> => {
    const r = await fetch(`/api/projects/${encodeURIComponent(project)}/imports`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(rec) });
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json();
  },
};

/** keep a bundle as a stored file (the owner's backups) and read it back */
export async function storeBundle(b: Bundle): Promise<string> {
  const ref = await api.putJson(b);
  return ref.sha256;
}
export const loadBundle = (sha: string) => api.json<Bundle>(sha);
