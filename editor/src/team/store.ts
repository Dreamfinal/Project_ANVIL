/** What the team web keeps in this browser (IndexedDB "anvil-team"): stored files by sha256, the Agent
 *  library, and the flows ("projects") a team member works on. Nothing leaves the browser except the
 *  .anvil files the member downloads. */
import type { LibAgent } from "../api";
import type { Bundle } from "../share/bundle";
import type { Flow } from "../types";

export type TeamProject = {
  name: string;
  flow: Flow;
  /** the owner's version this was opened from (null = started here) */
  base: Bundle["base"];
  /** the file it was opened from */
  /** edited together (phase 7 item 6): the flow as the owner's Server last had it */
  live_base?: Flow | null;
  /** live = opened straight from the owner's machine (phase 7 item 3), not from a file */
  from: { by: string; side: "boss" | "team"; made_at: string; live?: boolean } | null;
  created_at: string;
  saved_at: string;
  /** when it was last sent to the owner, and the flow as it was then */
  sent_at: string | null;
  sent_key: string | null;
};

const DB = "anvil-team";
let dbp: Promise<IDBDatabase> | null = null;
function db(): Promise<IDBDatabase> {
  dbp ??= new Promise((resolve, reject) => {
    const r = indexedDB.open(DB, 1);
    r.onupgradeneeded = () => {
      const d = r.result;
      d.createObjectStore("blobs");
      d.createObjectStore("agents", { keyPath: "id" });
      d.createObjectStore("projects", { keyPath: "name" });
    };
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error ?? new Error("เปิดที่เก็บในเบราว์เซอร์ไม่ได้"));
  });
  return dbp;
}
function req<T>(r: IDBRequest<T>): Promise<T> {
  return new Promise((resolve, reject) => { r.onsuccess = () => resolve(r.result); r.onerror = () => reject(r.error); });
}
async function store(name: string, mode: IDBTransactionMode = "readonly") {
  return (await db()).transaction(name, mode).objectStore(name);
}

// ---- files
export async function getBlob(sha: string): Promise<Uint8Array | null> {
  const v = await req((await store("blobs")).get(sha));
  return v ? new Uint8Array(v as ArrayBuffer) : null;
}
export async function hasBlob(sha: string): Promise<boolean> {
  return (await req((await store("blobs")).count(sha))) > 0;
}
export async function putBlob(sha: string, data: Uint8Array): Promise<void> {
  const copy = data.slice().buffer;
  await req((await store("blobs", "readwrite")).put(copy, sha));
}

// ---- Agents
export async function listAgents(): Promise<LibAgent[]> {
  const all = (await req((await store("agents")).getAll())) as LibAgent[];
  return all.sort((a, b) => (a.category + a.name).localeCompare(b.category + b.name, "th"));
}
export async function getAgent(id: string): Promise<LibAgent | null> {
  return ((await req((await store("agents")).get(id))) as LibAgent | undefined) ?? null;
}
export async function putAgent(a: LibAgent): Promise<void> { await req((await store("agents", "readwrite")).put(a)); }
export async function deleteAgent(id: string): Promise<void> { await req((await store("agents", "readwrite")).delete(id)); }

// ---- flows
export async function listProjects(): Promise<TeamProject[]> {
  const all = (await req((await store("projects")).getAll())) as TeamProject[];
  return all.sort((a, b) => (a.saved_at < b.saved_at ? 1 : -1));
}
export async function getProject(name: string): Promise<TeamProject | null> {
  return ((await req((await store("projects")).get(name))) as TeamProject | undefined) ?? null;
}
export async function putProject(p: TeamProject): Promise<void> { await req((await store("projects", "readwrite")).put(p)); }
export async function deleteProject(name: string): Promise<void> { await req((await store("projects", "readwrite")).delete(name)); }

/** ask the browser not to clear what is kept here when the disk runs low (it may still say no) */
export async function keepStorage(): Promise<boolean> {
  try { return (await navigator.storage?.persist?.()) ?? false; } catch { return false; }
}
