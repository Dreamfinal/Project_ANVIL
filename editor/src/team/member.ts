/** The team web asking the owner's Server for access (phase 7 item 2, design section 4) and opening the flows
 *  the owner opened to the team (item 3). These calls go to the owner's machine itself (through its https way
 *  in), not to the in-browser server of the design-only web. The address is found in the signed Google Sheet
 *  (team/discover.ts) and found again when the owner's tunnel opens on a new address. */
import { useCallback, useEffect, useState } from "react";
import { atPrimary, FindError, findBoss, health, PRIMARY } from "./discover";
import { checkFresh, pageIsOld } from "./fresh";
import { haveFor, type SentAgent } from "./open";

const KEY = "anvil.team.member";

/** what this browser keeps after "ขอสิทธิ์รัน": the member key is useless until the owner approves.
 *  found = the address came from the Sheet (look it up again when it stops answering) */
export type Membership = { server: string; server_id?: string; found?: boolean; member_id: string; key: string; code: string;
  ticket: string; name: string; at: string; guest?: boolean };
export type MemberState = { member_id: string; name: string; code: string; status: "pending" | "approved" | "rejected" | "suspended";
  /** admin = 🛡 แอดมิน: edit, and ▶ รัน on the machines picked (the Server's too) */
  role: "admin" | "edit" | "view" | null; role_label: string; worker: MyMachine | null; guest?: boolean;
  /** 🧰 the AI tool (phase 7 item 189 step 5ข); absent on an owner's Server from before it */
  tool?: ToolState };
/** the member's AI tool, machine by machine (one key each): old = a machine used in the last 30 days said a
 *  version below latest (server members.tool_state) */
export type ToolState = { latest: string; old: boolean;
  keys: { id: string; version: string | null; old: boolean; last_seen: string | null; created_at: string | null }[] };
/** the member's own Worker. kit (phase 7 item 130): "current" · "old" = newer files on the owner's machine, ⟳ อัพเดท
 *  loads them · "reinstall" = installed before machines could update themselves (the installer once more) */
export type MyMachine = { name: string; online: boolean; kit?: "current" | "old" | "reinstall"; updating?: boolean };

/** 👁 the view-only link (phase 7 item 76): "…workers.dev/#view=mk_…" (after "#", so it never reaches any server's log) */
export const viewKeyInLink = (): string | null => {
  const m = /[#&]view=(mk_[A-Za-z0-9_-]{20,})/.exec(window.location.hash);
  return m ? m[1] : null;
};
const dropViewKey = () => {
  try { window.history.replaceState(null, "", window.location.pathname + window.location.search); } catch { /* ignore */ }
};

/** open the team web with a view-only link: the owner's machine from the Sheet, the link's key kept in this browser.
 *  null = no link; a browser that already joined the team keeps its own membership (the link is not needed there) */
export async function takeViewLink(): Promise<Membership | "member" | null> {
  const key = viewKeyInLink();
  if (!key) return null;
  const old = loadMember();
  if (old && !old.guest) { dropViewKey(); return "member"; }
  if (old?.guest && old.key === key) { dropViewKey(); return old; }
  let found;
  try { found = await findBoss(); } catch (e) { throw asCallError(e); }
  const st = await call<MemberState>(found.origin, "GET", "/api/members/me", undefined, key);
  const m: Membership = { server: found.origin, server_id: found.server_id, found: true, member_id: st.member_id, key, code: "",
    ticket: "", name: st.name, at: new Date().toISOString(), guest: true };
  saveMember(m);
  dropViewKey();
  return m;
}
export type TeamFlow = { name: string; boxes: number; saved_at: string | null };
/** a flow opened to the team, as the owner's machine sends it (server teamshare.package) */
export type TeamPackage = { project: string; saved_at: string | null; flow: import("../types").Flow;
  agents: SentAgent[]; blobs: Record<string, string>; missing: string[] };

export const loadMember = (): Membership | null => {
  try { const v = localStorage.getItem(KEY); return v ? JSON.parse(v) as Membership : null; } catch { return null; }
};
export const saveMember = (m: Membership) => { try { localStorage.setItem(KEY, JSON.stringify(m)); } catch { /* private window */ } };
export const clearMember = () => { try { localStorage.removeItem(KEY); } catch { /* ignore */ } };

/** "abc.trycloudflare.com" → https://abc.trycloudflare.com · this machine keeps http */
export function serverUrl(raw: string): string {
  let s = raw.trim().replace(/\/+$/, "");
  if (!s) return "";
  if (!/^https?:\/\//i.test(s)) s = (/^(localhost|127\.0\.0\.1)(:|$)/.test(s) ? "http://" : "https://") + s;
  return s;
}

export class MemberCallError extends Error {
  constructor(message: string, public status: number, public code: string, public body?: unknown) { super(message); }
}

/** phase 7 item 159 (owner 19 Nov 2026, after the A/B test: "เอาแบบบีบแหละ"): a JSON body over 256 KB leaves the
 *  member's house squeezed with gzip (a 15 MB factory goes up as 2.6 MB, ~9 s less at 10 Mbps for ~0.8 s squeezing).
 *  Only when this browser can (CompressionStream: Chrome/Edge 80+, Safari 16.4+) and the owner's Server says it
 *  unpacks ("gzip_in" in /api/health, asked once per page); otherwise the body goes as before */
const SQUEEZE_FROM = 256 * 1024;
const unpacks = new Map<string, Promise<boolean>>();
function serverUnpacks(server: string): Promise<boolean> {
  let p = unpacks.get(server);
  if (!p) {
    p = fetch(`${server}/api/health`, { cache: "no-store", redirect: "error" })
      .then((r) => r.json()).then((h) => h?.gzip_in === true)
      .catch(() => { unpacks.delete(server); return false; });  // could not ask: plain this time, ask again next time
    unpacks.set(server, p);
  }
  return p;
}
/** size: the bytes that go on the way (squeezed or not), for the fixed address's ceiling (item 162) */
async function jsonBody(server: string, body: unknown): Promise<{ data: BodyInit; gzip: boolean; size: number }> {
  const text = JSON.stringify(body);
  const plain = new Blob([text]);
  if (plain.size <= SQUEEZE_FROM || typeof CompressionStream !== "function" || !(await serverUnpacks(server))) {
    return { data: text, gzip: false, size: plain.size };
  }
  try {
    const squeezed = await new Response(plain.stream().pipeThrough(new CompressionStream("gzip"))).blob();
    return { data: squeezed, gzip: true, size: squeezed.size };
  } catch {
    return { data: text, gzip: false, size: plain.size };
  }
}

/** phase 7 item 162: the fixed address cuts a request over about 10 MB (item 156 measured 8 MB through, 12 MB = 413)
 *  with no answer the page can read, so it looked like "เครื่องหัวหน้าปิด". Over this it is not sent at all, and says why */
const PRIMARY_TAKES = 9.5 * 1024 * 1024;
const mb = (n: number) => (n / 1024 / 1024).toFixed(1);

/** a call that got no answer (item 162): was the owner's machine off, or is it on and only this call did not get
 *  through (too big, cut on the way, an old team web page)? The machine's /api/health is asked to tell them apart */
async function noAnswer(server: string, size: number): Promise<MemberCallError> {
  const [on, oldPage] = await Promise.all([
    health(server, undefined, 6000).then(() => true, () => false),
    checkFresh(),
  ]);
  if (!on) return new MemberCallError("ต่อเครื่องหัวหน้าไม่ได้ (เครื่องหัวหน้าปิดอยู่ ทางเข้าปิดอยู่ หรือที่อยู่ผิด)", 0, "UNREACHABLE");
  if (oldPage) {
    return new MemberCallError("เครื่องหัวหน้าเปิดอยู่ แต่คำสั่งนี้ไปไม่ถึง เพราะเว็บทีมหน้านี้เป็นรุ่นเก่า · กด Ctrl+Shift+R โหลดหน้าใหม่ แล้วกดอีกครั้ง",
      0, "OLD_PAGE");
  }
  const big = size > 1024 * 1024 ? ` (ข้อมูลที่ส่ง ${mb(size)} MB อาจใหญ่เกินที่ทางเข้ารับได้)` : "";
  return new MemberCallError(`เครื่องหัวหน้าเปิดอยู่ แต่คำสั่งนี้ไปไม่ถึง${big} · ลองกดอีกครั้ง ถ้ายังไม่ได้ กด Ctrl+Shift+R โหลดหน้าใหม่`,
    0, "NOT_THROUGH");
}

async function call<T>(server: string, method: string, path: string, body?: unknown, key?: string): Promise<T> {
  let res: Response;
  const sent = body ? await jsonBody(server, body) : null;
  const size = sent?.size ?? 0;
  if (server === PRIMARY && size > PRIMARY_TAKES) {
    throw new MemberCallError(`ข้อมูลที่จะส่ง ${mb(size)} MB ใหญ่เกินที่ทางเข้าของเครื่องหัวหน้ารับได้ (ราว 10 MB) จึงไม่ได้ส่ง`
      + (pageIsOld() ? " · เว็บทีมหน้านี้เป็นรุ่นเก่า กด Ctrl+Shift+R โหลดหน้าใหม่ แล้วกดอีกครั้ง" : ""), 413, "TOO_BIG");
  }
  try {
    res = await fetch(server + path, {
      method, cache: "no-store", redirect: "error",
      headers: { ...(body ? { "Content-Type": "application/json" } : {}), ...(sent?.gzip ? { "Content-Encoding": "gzip" } : {}),
        ...(key ? { "X-Member-Key": key } : {}) },
      body: sent?.data,
    });
  } catch {
    throw await noAnswer(server, size);
  }
  const j = await res.json().catch(() => null);
  if (!res.ok) {
    throw new MemberCallError(typeof j?.detail === "string" ? j.detail : `เครื่องหัวหน้าตอบ ${res.status}`, res.status, j?.code ?? "", j);
  }
  return j as T;
}

const asCallError = (e: unknown) => (e instanceof FindError ? new MemberCallError(e.message, 0, e.code) : e);

/** "ขอสิทธิ์รัน": the owner's machine from the Sheet (or the address typed in), checked first, then ask */
export async function requestAccess(rawServer: string, name: string): Promise<Membership> {
  let server = serverUrl(rawServer);
  let server_id: string;
  const found = !server;
  try {
    if (found) ({ origin: server, server_id } = await findBoss());
    else ({ server_id } = await health(server));
  } catch (e) { throw asCallError(e); }
  const r = await call<{ member_id: string; code: string; key: string; ticket: string }>(server, "POST", "/api/members/request", { name });
  const m: Membership = { server, server_id, found, ...r, name: name.trim(), at: new Date().toISOString() };
  saveMember(m);
  return m;
}

/** a member call; when the owner's machine stopped answering on the address the Sheet gave, look it up again
 *  (the tunnel opens on a new address each time) and try once more there */
let primaryAsked = false;
async function withBoss<T>(m: Membership, go: (server: string) => Promise<T>): Promise<T> {
  // on the Sheet's address (the fixed one was down): once per page, the fixed one again (owner 16 Nov 2026)
  if (PRIMARY && m.found && m.server !== PRIMARY && !primaryAsked) {
    primaryAsked = true;
    if (await atPrimary(m.server_id)) { m.server = PRIMARY; saveMember(m); }
  }
  try {
    return await go(m.server);
  } catch (e) {
    // only when the machine did not answer at all: on but the call not through (item 162) is not a new address
    if (!(e instanceof MemberCallError) || e.code !== "UNREACHABLE" || !m.found) throw e;
    let f;
    try { f = await findBoss(m.server_id); } catch (e2) { throw asCallError(e2); }
    if (f.origin === m.server) throw e;
    m.server = f.origin;
    saveMember(m);
    return go(m.server);
  }
}

/** which installer: Windows (.cmd) or Mac (a bash script run in Terminal) */
export type InstallOs = "windows" | "mac";
export const MAC_INSTALLER = "anvil-worker-install.command";
export const onMac = () => /Mac/i.test(navigator.platform || "") || /Mac OS X/.test(navigator.userAgent);

/** "⬇ โหลดตัวติดตั้งเครื่องรับงาน" (phase 7 item 4): the owner's machine makes a .cmd with a fresh one-time
 *  ticket for this member (the ticket kept before stops working) and the web saves it as a download */
export async function downloadInstaller(m: Membership, os: InstallOs = "windows"): Promise<string> {
  const r = await withBoss(m, (s) => call<{ filename: string; text: string; ticket: string }>(s, "POST", "/api/members/installer",
    { server: s, sheet: !!m.found, os }, m.key));
  m.ticket = r.ticket;
  saveMember(m);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([new TextEncoder().encode(r.text)], { type: "application/octet-stream" }));
  a.download = r.filename;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  return r.filename;
}

/** the zip of the AI tool (phase 7 item 189 step 5): one zip for Windows and Mac */
export const TOOL_KIT = "ANVIL-AI-tool";

/** "⬇ โหลดชุดเครื่องมือ AI": the owner's machine makes the zip with a fresh one-time tool ticket of this member
 *  (POST /api/team/tool/kit) and the web saves it as a download · the zip is the member's own: it is never kept here */
export async function downloadToolKit(m: Membership): Promise<string> {
  const data = await withBoss(m, async (s) => {
    let res: Response;
    const body = JSON.stringify({ server: s, sheet: !!m.found });
    try {
      res = await fetch(`${s}/api/team/tool/kit`, { method: "POST", cache: "no-store", redirect: "error",
        headers: { "Content-Type": "application/json", "X-Member-Key": m.key }, body });
    } catch {
      throw await noAnswer(s, body.length);
    }
    if (!res.ok) {
      const j = await res.json().catch(() => null);
      throw new MemberCallError(typeof j?.detail === "string" ? j.detail : `เครื่องหัวหน้าตอบ ${res.status}`, res.status, j?.code ?? "", j);
    }
    return res.blob();
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(data);
  a.download = `${TOOL_KIT}.zip`;
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  return a.download;
}

// ---------------------------------------------------------------- runs on the owner's machine (phase 7 item 5)

/** a member call to the owner's machine (the team web's /api/... runs are passed on with this) */
export const memberCall = <T,>(m: Membership, method: string, path: string, body?: unknown) =>
  withBoss(m, (s) => call<T>(s, method, path, body, m.key));

/** 📄 a file a member opened in their own browser, dropped into the owner's document store (phase 7 item 81) */
export async function memberDocUpload(m: Membership, url: string, data: Uint8Array, type: string): Promise<unknown> {
  let res: Response;
  try {
    res = await fetch(`${m.server}/api/team/docs/upload?url=${encodeURIComponent(url)}`, { method: "POST", redirect: "error",
      headers: { "Content-Type": type || "application/octet-stream", "X-Member-Key": m.key }, body: new Blob([data.slice().buffer]) });
  } catch { throw new MemberCallError("ส่งไฟล์ขึ้นเครื่องหัวหน้าไม่ได้ (เน็ตหลุด?)", 0, "UNREACHABLE"); }
  const j = await res.json().catch(() => null);
  if (!res.ok) throw new MemberCallError(typeof j?.detail === "string" ? j.detail : `เครื่องหัวหน้าตอบ ${res.status}`, res.status, j?.code ?? "");
  return j;
}

/** 💬 a proof of contact or an answer's original, into the owner's comment queue (phase 7 item 82) */
export async function memberCommentFile(m: Membership, name: string, data: Uint8Array): Promise<unknown> {
  let res: Response;
  try {
    res = await fetch(`${m.server}/api/team/comments/file?name=${encodeURIComponent(name)}`, { method: "POST", redirect: "error",
      headers: { "Content-Type": "application/octet-stream", "X-Member-Key": m.key }, body: new Blob([data.slice().buffer]) });
  } catch { throw new MemberCallError("ส่งไฟล์ขึ้นเครื่องหัวหน้าไม่ได้ (เน็ตหลุด?)", 0, "UNREACHABLE"); }
  const j = await res.json().catch(() => null);
  if (!res.ok) throw new MemberCallError(typeof j?.detail === "string" ? j.detail : `เครื่องหัวหน้าตอบ ${res.status}`, res.status, j?.code ?? "");
  return j;
}

/** files sent at once (phase 7 item 156): a factory's AGENTS.md go up as files now, 126 of them for Part2 the first
 *  time; one after the other each waited a trip to the owner's house */
const UPLOAD_AT_ONCE = 6;

/** the owner's machine gets the files it does not have yet (by sha256), from this browser's store */
export async function uploadMissing(m: Membership, shas: string[], get: (sha: string) => Promise<Uint8Array | null>): Promise<number> {
  if (!shas.length) return 0;
  const { missing } = await memberCall<{ missing: string[] }>(m, "POST", "/api/team/blobs/missing", { shas });
  const queue = [...missing];
  const lane = async () => { for (let sha = queue.shift(); sha; sha = queue.shift()) await uploadOne(m, sha, get); };
  await Promise.all(Array.from({ length: Math.min(UPLOAD_AT_ONCE, queue.length) }, lane));
  return missing.length;
}

async function uploadOne(m: Membership, sha: string, get: (sha: string) => Promise<Uint8Array | null>): Promise<void> {
  const data = await get(sha);
  if (!data) throw new MemberCallError("ไฟล์แนบบางไฟล์หายจากเบราว์เซอร์นี้ (เปิดผังจากเครื่องหัวหน้าใหม่ หรือแนบไฟล์ใหม่)", 0, "BLOB_LOST");
  let res: Response;
  try {
    res = await fetch(`${m.server}/api/team/blobs/${sha}`, { method: "PUT", redirect: "error",
      headers: { "Content-Type": "application/octet-stream", "X-Member-Key": m.key }, body: new Blob([data.slice().buffer]) });
  } catch { throw new MemberCallError("ส่งไฟล์ขึ้นเครื่องหัวหน้าไม่ได้ (เน็ตหลุด?)", 0, "UNREACHABLE"); }
  if (!res.ok) {
    const j = await res.json().catch(() => null);
    throw new MemberCallError(typeof j?.detail === "string" ? j.detail : `เครื่องหัวหน้าตอบ ${res.status}`, res.status, j?.code ?? "");
  }
}

/** a file a run made, from the owner's machine */
export async function runBlob(m: Membership, runId: string, sha: string): Promise<Response | null> {
  try {
    const r = await fetch(`${m.server}/api/team/runs/${encodeURIComponent(runId)}/blobs/${sha}`, { headers: { "X-Member-Key": m.key }, redirect: "error" });
    return r.ok ? r : null;
  } catch { return null; }
}

/** 📝 วางคำตอบ (phase 7 item 250): the zip a story waits with, as the Server answered (a refusal keeps its message) */
export async function pasteZipFile(m: Membership, path: string): Promise<Response> {
  return fetch(`${m.server}${path}`, { headers: { "X-Member-Key": m.key }, redirect: "error" });
}

/** a file a flow opened to the team holds (someone attached it while editing together) */
export async function flowBlob(m: Membership, flow: string, sha: string): Promise<Uint8Array | null> {
  try {
    const r = await fetch(`${m.server}/api/team/flows/${encodeURIComponent(flow)}/blobs/${sha}`, { headers: { "X-Member-Key": m.key }, redirect: "error" });
    return r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  } catch { return null; }
}

/** the owner's Main group file (phase 7 10B: one Main for the whole team) */
export async function mainBlob(m: Membership): Promise<Uint8Array | null> {
  try {
    const r = await fetch(`${m.server}/api/team/panel-main/file`, { headers: { "X-Member-Key": m.key }, redirect: "error" });
    return r.ok ? new Uint8Array(await r.arrayBuffer()) : null;
  } catch { return null; }
}

/** the member's standing as the editor needs it (▶ รัน shows for "แก้และรันได้"): asked every 30 s */
export type TeamLink = { status: MemberState["status"]; role: MemberState["role"]; name: string; worker: MemberState["worker"] } | null;
export function useTeamLink(on: boolean): [TeamLink, () => void] {
  const [link, setLink] = useState<TeamLink>(null);
  const [nudge, setNudge] = useState(0);
  useEffect(() => {
    if (!on) { setLink(null); return; }
    let alive = true;
    const ask = async () => {
      const m = loadMember();
      if (!m) { if (alive) setLink(null); return; }
      try { const s = await myState(m); if (alive) setLink({ status: s.status, role: s.role, name: s.name, worker: s.worker }); }
      catch (e) { if (alive && (e as MemberCallError).status === 401) setLink(null); }
    };
    ask();
    const t = window.setInterval(ask, 30000);
    window.addEventListener("focus", ask);
    return () => { alive = false; window.clearInterval(t); window.removeEventListener("focus", ask); };
  }, [on, nudge]);
  const again = useCallback(() => setNudge((n) => n + 1), []);
  return [link, again];
}

export const myState = (m: Membership) => withBoss(m, (s) => call<MemberState>(s, "GET", "/api/members/me", undefined, m.key));
/** ⟳ อัพเดท (phase 7 item 130): the member's machine finishes what it holds, loads the new files and opens itself again */
export const updateMyMachine = (m: Membership) => memberCall<{ updating: boolean }>(m, "POST", "/api/team/worker/update");
export const teamFlows = (m: Membership) =>
  withBoss(m, (s) => call<{ flows: TeamFlow[]; role: string; name: string }>(s, "GET", "/api/team/flows", undefined, m.key));
/** Open this person's receiving machine (owner 10 Nov 2026: "แค่กดรันมันก็ควรจะเปิดให้โดยอัติโนมัติ พอเลิกรันก็ปิดไป"):
 *  the installer registers "anvil-worker://" for this Windows user; it starts the machine without a window, and it
 *  closes itself after 10 minutes without work. The browser asks the first time ("เปิด ANVIL เครื่องรับงาน?").
 *  Nothing happens on a machine installed before (it needs "ติดตั้งใหม่" once) or on a Mac. */
export function wakeMachine(): void {
  try {
    const a = document.createElement("a");
    a.href = "anvil-worker://start";
    a.rel = "noopener";
    a.click();
  } catch { /* the browser said no: the icon on the desktop still works */ }
}

/** + โรงงานใหม่ (members who may edit and run): empty, or a copy of a flow opened to the team; opened to the team at once */
export const createTeamFlow = (m: Membership, name: string, copyFrom?: string) =>
  withBoss(m, (s) => call<{ name: string; by: string }>(s, "POST", "/api/team/flows", { name, copy_from: copyFrom || undefined }, m.key));
/** ✏️ เปลี่ยนชื่อ (phase 7 item 84, members who may edit and run): a factory opened to the team; everyone sees the new name */
export const renameTeamFlow = (m: Membership, name: string, newName: string) =>
  withBoss(m, (s) => call<{ name: string; by: string; senders: string[] }>(s, "POST", `/api/team/flows/${encodeURIComponent(name)}/rename`,
    { new_name: newName }, m.key));
/** a flow opened to the team. `light`: without the files and Agents' work this browser already holds (phase 7
 *  phase 7 item 87); an owner's machine from before that answers the whole flow */
export async function teamFlow(m: Membership, name: string, light = true): Promise<TeamPackage> {
  const path = `/api/team/flows/${encodeURIComponent(name)}`;
  if (light) {
    const have = await haveFor(name).catch(() => null);
    if (have) {
      try { return await withBoss(m, (s) => call<TeamPackage>(s, "POST", `${path}/open`, have, m.key)); }
      catch (e) { if (!(e instanceof MemberCallError) || (e.status !== 404 && e.status !== 405)) throw e; }
    }
  }
  return withBoss(m, (s) => call<TeamPackage>(s, "GET", path, undefined, m.key));
}
