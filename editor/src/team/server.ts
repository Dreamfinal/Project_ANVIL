/** The team web's "server" (phase 6): every /api/... call the editor makes is answered here, inside the
 *  browser, from IndexedDB (team/store.ts) and the server's own Python checks (team/py.ts).
 *  Running, machines and AI jobs do not exist here: those calls get a polite "not here". */
import { agentInfo, type LibAgent, type LiveOp, type LiveReply } from "../api";
import { executorRefs, nodeRefs, sha256Hex, stateRefs } from "../share/bundle";
import { shareState } from "../share/state";
import { flowBlob, loadMember, mainBlob, memberCall, pasteZipFile, memberCommentFile, memberDocUpload, runBlob, uploadMissing, type MemberCallError, type Membership } from "./member";
import type { Executor, Flow, PanelRef } from "../types";
import { TEAM_PLACE } from "./mode";
import { python, type Bridge } from "./py";
import * as store from "./store";

const NOT_HERE = "เว็บทีมทำส่วนนี้ไม่ได้ (รันและใช้ AI ได้เฉพาะบน ANVIL ของหัวหน้า)";
const SHA = /^[0-9a-f]{64}$/;

class Fail extends Error { constructor(public status: number, msg: string, public extra?: Record<string, unknown>) { super(msg); } }
const json = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), { status, headers: { "Content-Type": "application/json" } });
const pyOut = (s: string) => { if (s.startsWith("error:")) throw new Fail(422, s.slice(6)); return JSON.parse(s); };

/** AGENTS.md as the Server takes it from the team web on a run (phase 7 item 156, server teamshare._md_back) */
type MdRef = { sha256: string; size: number };
/** the executor with its AGENTS.md text swapped for {sha256, size}; keep = the text goes into this browser's files
 *  too, so the upload of what the Server lacks finds it. The same text in many boxes is hashed once (seen). */
async function mdRef<T extends object>(ex: T, seen: Map<string, MdRef>, keep: boolean): Promise<T> {
  const md = (ex as { agents_md?: unknown }).agents_md;
  if (typeof md !== "string" || !md) return ex;
  let ref = seen.get(md);
  if (!ref) {
    const data = new TextEncoder().encode(md);
    ref = { sha256: await sha256Hex(data), size: data.length };
    if (keep && !(await store.hasBlob(ref.sha256))) await store.putBlob(ref.sha256, data);
    seen.set(md, ref);
  }
  const out = { ...ex, agents_md_ref: ref } as Record<string, unknown>;
  delete out.agents_md;
  return out as T;
}

const now = () => new Date().toISOString();
const newAgentId = () => "ag_" + [...crypto.getRandomValues(new Uint8Array(8))].map((b) => b.toString(16).padStart(2, "0")).join("");

// ---------------------------------------------------------------- files the Python side needs

// what each Python (a new one starts if it stopped) already holds: files by sha256, Agents by id → updated_at
const sentBlobs = new WeakMap<Bridge, Set<string>>();
const sentAgents = new WeakMap<Bridge, Map<string, string>>();
async function giveBlobs(shas: string[]) {
  const py = await python();
  const sent = sentBlobs.get(py) ?? new Set<string>();
  sentBlobs.set(py, sent);
  for (const sha of shas) {
    if (!SHA.test(sha) || sent.has(sha)) continue;
    const data = await store.getBlob(sha);
    if (!data) continue; // the check itself says the file is missing
    await py.put_blob(sha, data);
    sent.add(sha);
  }
}
const panelShas = (p: PanelRef | undefined) => (p ? [p.controls?.sha256, p.values?.sha256].filter(Boolean) as string[] : []);

// ---------------------------------------------------------------- Agents

function cleanDef(def: unknown) {
  if (!def || typeof def !== "object" || !["agent", "python", "agent-python"].includes((def as { type?: string }).type ?? "")) {
    throw new Fail(422, "Agent ต้องเป็นแบบ agent, python หรือ agent-python");
  }
  const { agent: _a, ...rest } = def as Record<string, unknown>;
  return rest as LibAgent["def"];
}
const cleanName = (n: unknown) => {
  const s = String(n ?? "").trim();
  if (!s || s.length > 80) throw new Fail(422, "ชื่อ Agent ต้องมี 1–80 ตัวอักษร");
  return s;
};
const cleanTotal = (t: unknown) => {
  if (typeof t !== "number" || !Number.isInteger(t) || t < 1 || t > 1000) throw new Fail(422, "จำนวนตัวต้องเป็น 1–1000");
  return t;
};

// ---------------------------------------------------------------- flows

async function project(name: string) {
  const p = await store.getProject(name);
  if (!p) throw new Fail(404, `ไม่พบผัง "${name}" ในเบราว์เซอร์นี้`);
  return p;
}
const stampOf = (p: store.TeamProject) => ({ stamp: p.saved_at, files: {} as Record<string, string> });

// ---------------------------------------------------------------- the Main group of every panel (phase 7 10B)

const MAIN_KEY = "anvil.team.main";
type MainDoc = { controls: { sha256: string; size: number } | null; count: number; updated_at: string | null; updated_by?: string | null };
export function teamMain(): MainDoc {
  try { const v = JSON.parse(localStorage.getItem(MAIN_KEY) || "null"); if (v && typeof v === "object") return v as MainDoc; } catch { /* ignore */ }
  return { controls: null, count: 0, updated_at: null };
}
export function setTeamMain(m: MainDoc) { try { localStorage.setItem(MAIN_KEY, JSON.stringify(m)); } catch { /* ignore */ } }
/** a member linked to the owner uses the owner's Main (owner 11 Nov 2026: one Main for the whole team,
 *  members with "แก้และรันได้" change it): asked from there, its file kept in this browser for the checks */
async function ownerMain(mem: Membership): Promise<MainDoc> {
  let m: MainDoc;
  try { m = await memberCall<MainDoc>(mem, "GET", "/api/team/panel-main"); }
  catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
  const sha = m.count ? m.controls?.sha256 ?? "" : "";
  if (sha && !(await store.hasBlob(sha))) {
    const data = await mainBlob(mem);
    if (!data || (await sha256Hex(data)) !== sha) throw new Fail(502, "โหลดหมวด Main จากเครื่องหัวหน้าไม่ได้");
    await store.putBlob(sha, data);
  }
  setTeamMain(m);
  mainAsked = Date.now();
  return m;
}
let mainAsked = 0;
/** hand the Main group's file to Python before a check or a build */
async function withMain(py: Awaited<ReturnType<typeof python>>) {
  const mem = loadMember();
  if (mem && Date.now() - mainAsked > 60_000) await ownerMain(mem).catch(() => { mainAsked = Date.now(); }); // the owner may have changed it
  const m = teamMain();
  const sha = m.count ? m.controls?.sha256 ?? "" : "";
  if (sha) await giveBlobs([sha]);
  await py.set_main(sha);
}

// ---------------------------------------------------------------- runs looked at in this web (phase 7 item 5)

/** the runs looked at here, newest last: where a result file not in this browser is asked for */
const recentRuns: string[] = [];
function seenRun(id: string) {
  const i = recentRuns.indexOf(id);
  if (i >= 0) recentRuns.splice(i, 1);
  recentRuns.push(id);
  if (recentRuns.length > 10) recentRuns.shift();
}
/** flows whose work sitting at the boxes was looked at here (phase 7 10E): their pieces' files come from there */
const stockFlows = new Set<string>();
/** 🧭 a way saved with a 🗄 Backup / 📥 กล่องเก็บของ copy (item 255): its stations' runs were cleared away, so their
 *  files are asked through the factory that keeps the copy (the "saved" step names it) */
function savedFlows(got: { steps?: { kind?: string; flow?: string }[] }) {
  for (const s of got.steps ?? []) if (s.kind === "saved" && s.flow) stockFlows.add(s.flow);
}

/** 📚 the library of a factory on the owner's machine (phase 7 item 203): every call goes there, with the member key
 *  (the Server decides who may: "แก้และรันได้" to change). The files a changed Agent names go up first; the files
 *  of the Agents read come down, so the edit pane shows them. */
async function serverAgents(mem: Membership, method: string, flow: string, rest: string[], body: () => Promise<unknown>): Promise<Response> {
  const q = method === "GET" ? undefined : await body();
  const def = (q as { def?: Executor } | undefined)?.def;
  try {
    if (def) await uploadMissing(mem, executorRefs(def), store.getBlob);
    const path = `/api/team/flows/${encodeURIComponent(flow)}/agents${rest.length ? `/${rest.map(encodeURIComponent).join("/")}` : ""}`;
    const r = await memberCall<{ agents?: LibAgent[]; made?: LibAgent[] } & Partial<LibAgent>>(mem, method, path, q);
    const got = [...(rest[0] === "full" ? r.agents ?? [] : []), ...(r.made ?? []), ...(r.def ? [r as LibAgent] : [])];
    for (const sha of new Set(got.flatMap((x) => executorRefs(x.def)))) {
      if (await store.hasBlob(sha)) continue;
      const d = await flowBlob(mem, flow, sha).catch(() => null);
      if (d) await store.putBlob(sha, d);
    }
    // ...and the Agents themselves into this browser's copies: the check (route "compile") reads Agents from there.
    // An Agent made, copied or changed here after the factory was opened was not in them, so the check said
    // "ยังไม่มี AGENTS.md" for its boxes and ▶ was refused (owner 30 Nov 2026: groups pasted on the team web).
    await keepCopies(got);
    return json(r);
  } catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
}

/** These Agents as the factory's library has them now, into this browser's copies (phase 7 item 221: after a run
 *  the Server said this page held them older). Their files come down as the edit pane needs them. A failure here
 *  does not undo the run that was already made: the copies stay as they were until the factory is opened again. */
async function freshAgents(mem: Membership, flow: string, ids: string[]): Promise<void> {
  if (!ids.length) return;
  try {
    const r = await memberCall<{ agents?: LibAgent[] }>(mem, "POST", `/api/team/flows/${encodeURIComponent(flow)}/agents/full`, { ids });
    for (const a of r.agents ?? []) {
      for (const sha of new Set(executorRefs(a.def))) {
        if (await store.hasBlob(sha)) continue;
        const d = await flowBlob(mem, flow, sha).catch(() => null);
        if (d) await store.putBlob(sha, d);
      }
    }
    await keepCopies(r.agents ?? []);
  } catch (e) { console.warn("อ่าน Agent ล่าสุดจาก Server ไม่ได้", e); }
}

/** Agents as the factory's library sent them, into this browser's copies. The time is this browser's (now), not the
 *  Server's: the next open then finds no match in open.ts's digests and is sent these Agents whole again; it never
 *  takes a copy here for the Server's newer one. */
async function keepCopies(list: LibAgent[]): Promise<void> {
  for (const a of list) {
    if (!a?.id || !a.def) continue;
    const cur = await store.getAgent(a.id);
    await store.putAgent({ ...cur, id: a.id, name: a.name, category: a.category ?? cur?.category ?? "", total: Math.max(a.total ?? 1, cur?.total ?? 1),
      def: a.def, updated_at: now() });
  }
}

/** the boxes of this browser's flow holding each Agent (as the Server's in_boxes) */
async function localBoxes(flow: string): Promise<Record<string, { id: string; label: string }[]>> {
  const out: Record<string, { id: string; label: string }[]> = {};
  for (const n of (await store.getProject(flow).catch(() => null))?.flow.nodes ?? []) {
    const id = n.kind === "box" ? n.executor?.agent?.id : undefined;
    if (id) (out[id] ??= []).push({ id: n.id, label: n.label || n.id });
  }
  return out;
}
/** ลบ here, kept for เลิกทำ while the page is open (as the Server's agents_undo) */
const localUndo = new Map<string, LibAgent[]>();
const AGENT_ID = /^ag_[0-9A-Za-z]{6,40}$/;
function pickedIds(q: unknown): string[] {
  const ids = (q as { ids?: unknown } | null)?.ids;
  if (!Array.isArray(ids) || !ids.length || ids.length > 1000 || !ids.every((x) => typeof x === "string" && AGENT_ID.test(x)))
    throw new Fail(422, "ids: บอกรหัส Agent เป็นรายการ อย่างน้อย 1 อย่างมาก 1000 รหัส");
  return [...new Set(ids as string[])];
}

/** the library of a flow kept only in this browser: this browser's Agents */
async function localAgents(method: string, flow: string, rest: string[], body: () => Promise<unknown>): Promise<Response> {
  const [x, y] = rest;
  const one = (m: string, ...parts: (string | null)[]) => method === m && parts.length === rest.length && parts.every((p, i) => p === null || p === rest[i]);
  if (one("GET")) return json({ factory: flow, agents: (await store.listAgents()).map(agentInfo), boxes: await localBoxes(flow) });
  if (one("POST", "full")) {
    const ids = pickedIds(await body());
    const got = await Promise.all(ids.map((id) => store.getAgent(id)));
    return json({ agents: got.filter((g): g is LibAgent => !!g), missing: ids.filter((_id, i) => !got[i]) });
  }
  if (one("POST")) {
    const q = (await body()) as Partial<LibAgent>;
    let id = q.id;
    if (id != null) {
      if (!AGENT_ID.test(id)) throw new Fail(422, "รหัส Agent ไม่ถูกต้อง");
      if (await store.getAgent(id)) throw new Fail(409, "มี Agent รหัสนี้ในคลังแล้ว");
    } else id = newAgentId();
    const ag: LibAgent = { id, name: cleanName(q.name), category: String(q.category ?? "").slice(0, 80),
      total: cleanTotal(q.total ?? 1), def: cleanDef(q.def), updated_at: now() };
    await store.putAgent(ag);
    return json(ag);
  }
  if (one("PUT", null)) {
    const cur = await store.getAgent(x);
    if (!cur) throw new Fail(404, "ไม่พบ Agent นี้ในคลัง");
    const q = (await body()) as Partial<LibAgent>;
    const next: LibAgent = { ...cur, updated_at: now(),
      ...("name" in q ? { name: cleanName(q.name) } : {}), ...("category" in q ? { category: String(q.category ?? "").slice(0, 80) } : {}),
      ...("total" in q ? { total: cleanTotal(q.total) } : {}), ...("def" in q ? { def: cleanDef(q.def) } : {}) };
    await store.putAgent(next);
    return json(next);
  }
  if (one("POST", null, "copy")) {
    const cur = await store.getAgent(x);
    if (!cur) throw new Fail(404, "ไม่พบ Agent นี้ในคลัง");
    const ag: LibAgent = { ...cur, id: newAgentId(), name: `${cur.name} (สำเนา)`.slice(0, 80), total: 1, updated_at: now() };
    await store.putAgent(ag);
    return json(ag);
  }
  if (one("POST", "delete")) {
    const ids = pickedIds(await body());
    const used = await localBoxes(flow);
    const deleted: string[] = [], skipped: { id: string; name: string; boxes: string[] }[] = [], missing: string[] = [], gone: LibAgent[] = [];
    for (const id of ids) {
      const ag = await store.getAgent(id);
      if (!ag) { missing.push(id); continue; }
      if (used[id]?.length) { skipped.push({ id, name: ag.name, boxes: used[id].map((u) => u.label) }); continue; }
      await store.deleteAgent(id);
      deleted.push(id); gone.push(ag);
    }
    let undo: string | null = null;
    if (gone.length) { undo = "un_" + [...crypto.getRandomValues(new Uint8Array(10))].map((v) => v.toString(16).padStart(2, "0")).join(""); localUndo.set(undo, gone); }
    return json({ deleted, skipped, missing, undo });
  }
  if (one("POST", "restore")) {
    const u = String((await body() as { undo?: unknown })?.undo ?? "");
    const gone = localUndo.get(u);
    if (!gone) throw new Fail(404, "เลิกทำไม่ได้แล้ว: ไม่พบการลบนี้");
    const restored: string[] = [], kept: string[] = [];
    for (const ag of gone) { if (await store.getAgent(ag.id)) kept.push(ag.id); else { await store.putAgent(ag); restored.push(ag.id); } }
    localUndo.delete(u);
    return json({ restored, kept });
  }
  if (one("POST", "regroup")) {
    const q = (await body()) as { category?: unknown };
    const ids = pickedIds(q);
    const cat = String(q.category ?? "").trim().slice(0, 80);
    let moved = 0;
    for (const id of ids) { const ag = await store.getAgent(id); if (ag) { await store.putAgent({ ...ag, category: cat, updated_at: now() }); moved += 1; } }
    return json({ moved });
  }
  if (one("POST", "take")) throw new Fail(422, "ผังนี้เก็บไว้ในเบราว์เซอร์นี้เท่านั้น: คัดลอก Agent ข้ามโรงงานได้เฉพาะโรงงานที่เปิดจากเครื่องหัวหน้า");
  void y;
  throw new Fail(404, NOT_HERE);
}

// ---------------------------------------------------------------- the routes

async function route(method: string, path: string, body: () => Promise<unknown>, raw: () => Promise<Uint8Array>): Promise<Response> {
  const seg = path.split("?")[0].split("/").slice(2).map(decodeURIComponent); // after "/api/"
  const [a, b, c] = seg;
  const is = (m: string, ...parts: (string | null)[]) => method === m && parts.length === seg.length && parts.every((x, i) => x === null || x === seg[i]);

  if (is("GET", "health")) return json({ ok: true, service: "anvil", version: "team", team: true });

  // ---- checks (the server's Python, in this browser)
  if (is("POST", "compile")) {
    const flow = (await body()) as Flow;
    const lib = await store.listAgents();
    const ids = new Set(flow.nodes.map((n) => n.executor?.agent?.id).filter(Boolean));
    await giveBlobs([...flow.nodes.flatMap((n) => panelShas(n.executor?.panel)), ...lib.filter((x) => ids.has(x.id)).flatMap((x) => panelShas(x.def.panel))]);
    const py = await python();
    await withMain(py);
    // the library goes to Python once; after that only the Agents changed since (phase 7 item 87: a big factory's
    // ~3 MB of AGENTS.md was sent and read again on every edit)
    const held = sentAgents.get(py) ?? new Map<string, string>();
    sentAgents.set(py, held);
    const used = lib.filter((x) => ids.has(x.id));
    const fresh = used.filter((x) => held.get(x.id) !== `${x.updated_at}|${x.name}`);
    const answer = await py.compile_json(JSON.stringify(flow), JSON.stringify(fresh), JSON.stringify(used.map((x) => x.id)));
    for (const x of fresh) held.set(x.id, `${x.updated_at}|${x.name}`);
    return json(JSON.parse(answer));
  }
  if (is("POST", "panels", "build")) {
    const q = (await body()) as { controls?: { sha256?: string }; values?: { sha256?: string } };
    await giveBlobs([q.controls?.sha256, q.values?.sha256].filter(Boolean) as string[]);
    const py = await python();
    await withMain(py);
    return json(pyOut(await py.build_json(JSON.stringify(q))));
  }
  if (is("GET", "panel-main")) { const mem = loadMember(); return json(mem ? await ownerMain(mem).catch(() => teamMain()) : teamMain()); }
  if (is("PUT", "panel-main")) {
    const q = (await body()) as { controls?: { sha256?: string; size?: number } };
    const sha = String(q.controls?.sha256 ?? "");
    const data = /^[0-9a-f]{64}$/.test(sha) ? await store.getBlob(sha) : null;
    if (!data) throw new Fail(422, "ต้องระบุไฟล์รายการปุ่ม (controls.sha256)");
    const mem = loadMember();
    if (mem) { // the owner's Main: every Agent of the team changes with it (the owner's Server checks "แก้และรันได้")
      let m: MainDoc;
      try {
        await uploadMissing(mem, [sha], store.getBlob);
        m = await memberCall<MainDoc>(mem, "PUT", "/api/team/panel-main", { controls: { sha256: sha, size: data.length } });
      } catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
      setTeamMain(m);
      mainAsked = Date.now();
      return json(m);
    }
    let count = 0;
    try { count = (JSON.parse(new TextDecoder().decode(data)) as { controls: unknown[] }).controls.length; }
    catch { throw new Fail(422, "ไม่ใช่ไฟล์แผงควบคุม (anvil-panel/1)"); }
    const m: MainDoc = { controls: { sha256: sha, size: data.length }, count, updated_at: new Date().toISOString() };
    setTeamMain(m);
    return json(m);
  }
  if (is("POST", "panels", "health")) {
    const q = (await body()) as { controls?: unknown };
    return json(pyOut(await (await python()).health_json(JSON.stringify(q.controls ?? null))));
  }
  if (is("POST", "scripts", "packages")) {
    const q = (await body()) as { scripts?: { name: string; sha256: string }[] };
    const sources: Record<string, string> = {};
    for (const s of q.scripts ?? []) {
      const data = await store.getBlob(s.sha256);
      if (!data) throw new Fail(404, `ยังไม่ได้อัปโหลดสคริปต์ ${s.name}`);
      sources[s.name] = new TextDecoder().decode(data);
    }
    return json(JSON.parse(await (await python()).packages_json(JSON.stringify(sources))));
  }
  if (is("POST", "examples", "pdf-text")) throw new Fail(501, "เว็บทีมอ่านข้อความใน PDF ไม่ได้ ANVIL ของหัวหน้าจะอ่านให้ตอนนำเข้า");

  // ---- stored files
  if (method === "PUT" && a === "blobs" && seg.length === 2) {
    if (!SHA.test(b)) throw new Fail(400, "ชื่อไฟล์ต้องเป็น sha256 ตัวพิมพ์เล็ก");
    const data = await raw();
    if ((await sha256Hex(data)) !== b) throw new Fail(422, "เนื้อไฟล์ไม่ตรงกับ sha256 ที่ระบุ");
    const had = await store.hasBlob(b);
    if (!had) await store.putBlob(b, data);
    return json({ sha256: b, stored: !had });
  }
  if (method === "GET" && a === "blobs" && seg.length === 2) {
    const data = SHA.test(b) ? await store.getBlob(b) : null;
    if (data) return new Response(data.slice().buffer, { headers: { "Content-Type": "application/octet-stream" } });
    // not in this browser: a file a run made on the owner's machine (results, logs of the runs looked at here)
    const m = loadMember();
    if (m && SHA.test(b)) {
      for (const rid of [...recentRuns].reverse()) {
        const r = await runBlob(m, rid, b);
        if (r) return new Response(await r.arrayBuffer(), { headers: { "Content-Type": "application/octet-stream" } });
      }
      for (const flow of stockFlows) {
        const d = await flowBlob(m, flow, b);
        if (d) return new Response(d.slice().buffer, { headers: { "Content-Type": "application/octet-stream" } });
      }
    }
    throw new Fail(404, "ไม่พบไฟล์");
  }

  // ---- 📚 the Agent library of a factory (phase 7 item 203, owner 28 Nov 2026: Top and Big see the same Agents,
  // whatever machine they open it on). A factory on the owner's machine (opened from the team list): its library is
  // there, the same for everyone who opens it · a flow kept only in this browser: the library of this browser.
  if (a === "flows" && c === "agents" && seg.length >= 3 && seg.length <= 5) {
    const mem = loadMember();
    if (mem && (await store.getProject(b).catch(() => null))?.from?.live) return serverAgents(mem, method, b, seg.slice(3), body);
    return localAgents(method, b, seg.slice(3), body);
  }
  // 🔎 ค้นหาข้ามโรงงาน: the factories open to the team (a flow kept only in this browser is not a factory of the team)
  if (is("GET", "agents", "search")) {
    const mem = loadMember();
    if (!mem) return json({ agents: [], more: false });
    try { return json(await memberCall(mem, "GET", `/api/team/agents/search${path.includes("?") ? path.slice(path.indexOf("?")) : ""}`)); }
    catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
  }

  // ---- flows kept in this browser (the "projects" of the team web)
  if (is("GET", "projects")) {
    const ps = await store.listProjects();
    return json({ root: TEAM_PLACE, local: false, legacy: [], projects: ps.map((p) => ({ name: p.name, path: TEAM_PLACE, opened_at: p.saved_at,
      missing: false, boxes: p.flow.nodes.filter((n) => n.kind === "box").length, saved_at: p.saved_at })) });
  }
  if (is("GET", "projects", null, "load")) {
    const p = await project(b);
    return json({ flow: p.flow, path: TEAM_PLACE, warnings: [], changed: [], synced: 0, ...stampOf(p),
      live: !!p.from?.live, live_base: p.live_base ?? p.base?.flow ?? null });
  }
  if (is("GET", "projects", null, "stamp")) return json(stampOf(await project(b)));
  if (method === "PUT" && a === "flows" && seg.length === 2) {
    const flow = (await body()) as Flow;
    if (flow?.schema !== "anvil-flow/1") throw new Fail(422, "ไม่ใช่ผัง ANVIL");
    const p = (await store.getProject(b)) ?? { name: b, flow, base: null, from: null, created_at: now(), saved_at: now(), sent_at: null, sent_key: null };
    const next = { ...p, flow: { ...flow, name: b }, saved_at: now() };
    await store.putProject(next);
    return json({ saved: b, ok: true, path: TEAM_PLACE, ...stampOf(next) });
  }
  if (is("POST", "projects", null, "panel")) {
    const p = await project(b);
    const q = (await body()) as { box: string; panel: PanelRef | null };
    const was = stampOf(p);
    const nodes = p.flow.nodes.map((n) => {
      if (n.id !== q.box || n.kind !== "box" || !n.executor) return n;
      const { panel: _old, ...rest } = n.executor;
      return { ...n, executor: q.panel ? { ...rest, panel: q.panel } : rest };
    });
    const next = { ...p, flow: { ...p.flow, nodes }, saved_at: now() };
    await store.putProject(next);
    return json({ ...stampOf(next), was, written: [] });
  }
  if (is("POST", "projects", null, "rename")) {
    const p = await project(b);
    const q = (await body()) as { new_name: string };
    const to = String(q.new_name ?? "").trim();
    if (!to) throw new Fail(422, "ตั้งชื่อก่อน");
    const fromBoss = !!p.from?.live && to !== b;
    if (fromBoss) {
      // a factory opened to the team (phase 7 item 84): renamed on the owner's machine, everyone sees it
      const mem = loadMember();
      if (!mem) throw new Fail(403, "ยังไม่ได้เข้าทีม");
      try { await memberCall(mem, "POST", `/api/team/flows/${encodeURIComponent(b)}/rename`, { new_name: to }); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
      if (await store.getProject(to)) await store.deleteProject(to); // an old copy in this browser under that name
    } else if (to !== b && (await store.getProject(to))) throw new Fail(409, `มีผังชื่อ "${to}" ในเบราว์เซอร์นี้แล้ว`);
    const next = { ...p, name: to, flow: { ...p.flow, name: to }, saved_at: now() };
    await store.putProject(next);
    if (to !== b) await store.deleteProject(b);
    return json({ name: to, path: TEAM_PLACE, ...stampOf(next) });
  }
  if (method === "DELETE" && a === "projects" && seg.length === 2) { await store.deleteProject(b); return json({ removed: b }); }
  // ⏸ / ▶ เปิดปิดโรงงาน (phase 7 item 251): the owner's factory, switched on the owner's Server (who may: the Server says)
  if (is("POST", "projects", null, "power")) {
    const mem = loadMember();
    if (!mem) throw new Fail(403, "ยังไม่ได้เข้าทีม");
    try { return json(await memberCall(mem, "POST", `/api/team/flows/${encodeURIComponent(b)}/power`, await body())); }
    catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
  }
  // ⏸ เปิดปิดโรงงาน many at once: the factories opened to the team (the Server says which, and who may)
  if (is("POST", "projects", "power")) {
    const mem = loadMember();
    if (!mem) throw new Fail(403, "ยังไม่ได้เข้าทีม");
    try { return json(await memberCall(mem, "POST", "/api/team/power", await body())); }
    catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
  }

  // ---- runs, on the owner's machine (phase 7 item 5): passed on with the member key; the owner's Server
  //      decides who may (approved, "แก้และรันได้", a flow opened to the team, stop only your own run)
  const mem = loadMember();
  if (mem) {
    const pass = async <T,>(m: string, p: string, b?: unknown) => {
      try { return json(await memberCall<T>(mem, m, p, b)); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
    };
    const up = async (shas: string[]) => {
      try { await uploadMissing(mem, shas, store.getBlob); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
    };
    if (is("POST", "flows", null, "publish")) {
      // the flow as it is in this browser and every file its boxes name. Not the Agents this browser keeps (phase
      // 7 item 221): the Server runs each box's Agent as the factory's library has it, as the owner's ▶ does. They
      // went with it before and won over the library, so a box fixed on the Server ran its old rules from a page
      // that had not opened the factory again (29 Nov 2026, Ctrl+F5 did not help: they live in IndexedDB)
      const flow = (await body()) as Flow;
      // AGENTS.md as a file reference, its text up once like any other file (phase 7 item 156): sent as text it
      // went twice, in the box and in its Agent, 15 MB for Part2, past the 10 MB the fixed address takes
      const seen = new Map<string, MdRef>();
      const nodes = await Promise.all(flow.nodes.map(async (n) => (n.executor ? { ...n, executor: await mdRef(n.executor, seen, true) } : n)));
      await up([...stateRefs(shareState(flow, [])), ...[...seen.values()].map((r) => r.sha256)]);
      let v: { stale?: { box: string; agent: string }[] };
      try { v = await memberCall(mem, "POST", `/api/team/flows/${encodeURIComponent(b)}/publish`, { flow: { ...flow, name: b, nodes } }); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
      // the Agents this page held older than the library: read again, so the box settings show what runs
      await freshAgents(mem, b, [...new Set((v.stale ?? []).map((s) => s.agent))]);
      return json(v);
    }
    // ▶ a plain run · "▶" on a box · "ปล่อยออก" · several factories: a route each at the Server (phase 7 item 126); the
    // files put in go up first. Only what the team's routes take is passed on (no machines, no inboxes)
    if (is("POST", "runs") || is("POST", "runs", "group")) {
      const q = (await body()) as { version_id: string; inputs?: { items?: { sha256?: string }[] }[]; max_attempts?: number; limits?: unknown;
        range?: unknown; take?: string; factories?: string[]; ai?: { provider?: string; model?: string; effort?: string }; pick?: string[];
        /** 📡 เฝ้ากล่อง: dropped here before phase 7 item 190, so a member's run took what waited and did not wait */
        wait?: boolean;
        /** 🛡 a แอดมิน's machines picked: the run goes to /on (the Server refuses anyone else) */
        workers?: string[]; box_workers?: Record<string, string[]> };
      await up((q.inputs ?? []).flatMap((i) => (i.items ?? []).map((x) => x.sha256 ?? "")).filter((s) => SHA.test(s)));
      const on = q.workers?.length ? { workers: q.workers, ...(q.box_workers && Object.keys(q.box_workers).length ? { box_workers: q.box_workers } : {}) } : null;
      if (!on && q.box_workers && Object.keys(q.box_workers).length) throw new Fail(422, "เลือกเครื่องรายกล่องแล้ว ต้องเลือกเครื่องของทั้งรอบด้วย");
      return b === "group"
        ? pass<{ run_id: string }>("POST", on ? "/api/team/runs/group/on" : "/api/team/runs/group", { version_id: q.version_id, factories: q.factories,
          inputs: q.inputs ?? [], max_attempts: q.max_attempts, limits: q.limits, take: q.take, ai: q.ai, ...on })
        : pass<{ run_id: string }>("POST", on ? "/api/team/runs/on" : "/api/team/runs", { version_id: q.version_id, inputs: q.inputs ?? [],
          max_attempts: q.max_attempts, limits: q.limits, range: q.range, take: q.take, ai: q.ai, pick: q.pick, ...(q.wait ? { wait: true } : {}), ...on });
    }
    // ---- 🛡 the machines a แอดมิน may pick in the run window; anyone else gets none, as before (the Server refuses them)
    if (is("GET", "workers")) {
      try {
        const w = await memberCall<{ workers: unknown[]; server: string; mine: string | null }>(mem, "GET", "/api/team/workers");
        return json({ workers: w.workers, local: { running: false, slots: 0, pid: null, name: w.server }, mine: w.mine });
      } catch (e) {
        const ce = e as MemberCallError;
        if (ce.status !== 403) throw new Fail(ce.status || 502, ce.message);
      }
    }
    if (is("POST", "runs", "box")) {
      const q = (await body()) as { version_id: string; box: string };
      return pass("POST", "/api/team/runs/box", { version_id: q.version_id, box: q.box });
    }
    if (is("POST", "runs", "release")) {
      const q = (await body()) as { version_id: string; gate: string; ai?: unknown };
      return pass("POST", "/api/team/runs/release", { version_id: q.version_id, gate: q.gate, ai: q.ai });
    }
    // ---- the left tab's project list (phase 7 10F): the flows opened to the team
    if (is("GET", "projects", "overview")) return pass("GET", "/api/team/overview");
    // ---- the AI models Codex offers (the run dialog's "AI ที่ใช้รอบนี้", the panel's "ให้ AI วิเคราะห์")
    if (is("GET", "ai-models")) return pass("GET", "/api/team/ai-models");
    // ---- 🛢 ถังจำ (phase 7 item 43): the names of the buckets, for setting up a memory gate
    if (is("GET", "memory")) return pass("GET", "/api/team/memory");
    // ---- 📄 คลังเอกสาร (phase 7 item 81): the documents boxes could not fetch; a member drops in what they opened
    if (is("GET", "docs")) return pass("GET", "/api/team/docs");
    if (is("POST", "docs", "upload")) {
      const url = new URLSearchParams(path.includes("?") ? path.slice(path.indexOf("?")) : "").get("url") ?? "";
      try { return json(await memberDocUpload(mem, url, await raw(), "")); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
    }
    // ---- 💬 คำขอคำชี้แจง (phase 7 item 82): the owner's queue; a member records a send or an answer under their name
    if (is("GET", "comments")) return pass("GET", `/api/team/comments${path.includes("all=true") ? "?all=true" : ""}`);
    if (is("POST", "comments", "file")) {
      const name = new URLSearchParams(path.includes("?") ? path.slice(path.indexOf("?")) : "").get("name") ?? "";
      try { return json(await memberCommentFile(mem, name, await raw())); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
    }
    if (is("POST", "comments", null, null)) return pass("POST", `/api/team/comments/${encodeURIComponent(b)}/${encodeURIComponent(c)}`, await body());
    // ---- 🤖 ให้ AI วิเคราะห์ (owner 10 Nov 2026): on the member's own machine, with their Codex quota
    if (is("POST", "panels", "analyze")) return pass("POST", "/api/team/panels/analyze", await body());
    if (is("GET", "panels", "analyze", null)) return pass("GET", `/api/team/panels/analyze/${encodeURIComponent(c)}`);
    // ---- ทดสอบอ่าน (owner 12 Nov 2026: "น้องๆฉันใช้ปุ่มทดลองอ่านไม่ได้"): on the member's own machine, with their quota;
    //      the files the box's panel holds go up first (the Server builds the AGENTS.md as used from them)
    if (is("POST", "read-test")) {
      const q = (await body()) as { box?: { executor?: Executor } };
      await up(executorRefs(q.box?.executor));
      return pass("POST", "/api/team/read-test", q);
    }
    if (is("GET", "read-test", null)) return pass("GET", `/api/team/read-test/${encodeURIComponent(b)}`);
    if (is("POST", "read-test", null, "cancel")) return pass("POST", `/api/team/read-test/${encodeURIComponent(b)}/cancel`, {});
    // ---- 📝 Notes (phase 7 item 17): kept on the owner's machine, the same for everyone
    if (a === "flows" && c === "notes" && seg.length >= 3 && seg.length <= 6) {  // 6 = …/{id}/history/clear
      const rest = seg.slice(3).map(encodeURIComponent).join("/");
      const p = `/api/team/flows/${encodeURIComponent(b)}/notes${rest ? `/${rest}` : ""}`;
      return pass(method, p, method === "GET" || method === "DELETE" ? undefined : await body());
    }
    // 🧭 ดูเส้นทาง of a row of the 📦 window (owner 29 Nov 2026: every box, a 🗄 Backup's and a 📥 ช่องรับ's too):
    // as from a run, its stations' files are read through the runs that made them
    if (is("GET", "flows", null, "path")) {
      const query = path.includes("?") ? path.slice(path.indexOf("?")) : "";
      let got: { steps?: { blob_run?: string | null; kind?: string; flow?: string }[] };
      try { got = await memberCall(mem, "GET", `/api/team/flows/${encodeURIComponent(b)}/path${query}`); }
      catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
      for (const r of new Set((got.steps ?? []).map((s) => s.blob_run).filter((x): x is string => !!x))) seenRun(r);
      savedFlows(got);
      return json(got);
    }
    // 🌳 Family tree (phase 7 item 270): names and places only, a station's files are read through 🧭 ดูเส้นทาง
    if (is("GET", "flows", null, "tree")) {
      const query = path.includes("?") ? path.slice(path.indexOf("?")) : "";
      return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/tree${query}`);
    }
    // ---- 💰 🔌 ส่ง API · 📝 วางคำตอบ (phase 7 item 250): the spending to read (only the owner allows a box), the stories
    //      waiting for a person, the zip to drop in the AI's chat page, the pasted answer
    if (is("GET", "flows", null, "chat-usage")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/chat-usage`);
    if (is("GET", "flows", null, "paste", null)) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/paste/${encodeURIComponent(seg[3])}`);
    if (is("GET", "flows", null, "paste", null, null, "zip")) {
      let r: Response;
      try { r = await pasteZipFile(mem, `/api/team/flows/${encodeURIComponent(b)}/paste/${encodeURIComponent(seg[3])}/${encodeURIComponent(seg[4])}/zip`); }
      catch { throw new Fail(502, "ต่อ Server ของเจ้าของไม่ได้"); }
      if (!r.ok) {
        const j = await r.json().catch(() => null) as { detail?: unknown } | null;
        throw new Fail(r.status, typeof j?.detail === "string" ? j.detail : `Server ตอบ HTTP ${r.status}`);
      }
      return new Response(await r.arrayBuffer(), { headers: { "Content-Type": "application/zip" } });
    }
    if (is("POST", "flows", null, "paste", null, "drop")) {  // 🗑 ลบ ข่าวที่รอ (item 252)
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/paste/${encodeURIComponent(seg[3])}/drop`, await body());
    }
    if (is("POST", "flows", null, "paste", null, null, "answer")) {
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/paste/${encodeURIComponent(seg[3])}/${encodeURIComponent(seg[4])}/answer`, await body());
    }
    // ---- the work sitting at the boxes (phase 7 10E): the same for everyone, kept on the owner's machine
    if (method === "GET" && a === "flows" && c === "stock" && (seg.length === 3 || seg.length === 4)) {
      stockFlows.add(b);
      const query = path.includes("?") ? path.slice(path.indexOf("?")) : ""; // ?waiting=1: what waits for the box
      return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/stock${seg.length === 4 ? `/${encodeURIComponent(seg[3])}${query}` : ""}`);
    }
    if (is("POST", "flows", null, "stock", "as-drawn")) {
      // only the pipes count here: AGENTS.md goes as its reference, not uploaded (phase 7 item 156)
      const f = (await body()) as Flow;
      const seen = new Map<string, MdRef>();
      const nodes = await Promise.all(f.nodes.map(async (n) => (n.executor ? { ...n, executor: await mdRef(n.executor, seen, false) } : n)));
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/as-drawn`, { ...f, nodes });
    }
    // the valve switch a run obeys (owner 30 Nov 2026 "แก้เลย"): the team web's button only changed how the valve is
    // drawn, so it showed "เปิดอยู่" while the Server kept a switch shut since 26 Nov and the news never reached 1.5
    if (is("GET", "valves")) {
      const flow = new URLSearchParams(path.includes("?") ? path.slice(path.indexOf("?") + 1) : "").get("flow") ?? "";
      if (!flow) throw new Fail(422, "ขาดชื่อโรงงาน (flow) ของวาล์วที่จะดู");
      return pass("GET", `/api/team/flows/${encodeURIComponent(flow)}/valves`);
    }
    if (is("POST", "valves")) {
      const { flow, ...rest } = (await body()) as { flow?: unknown } & Record<string, unknown>;
      if (typeof flow !== "string" || !flow) throw new Fail(422, "ขาดชื่อโรงงาน (flow) ของวาล์วที่จะสั่ง");
      return pass("POST", `/api/team/flows/${encodeURIComponent(flow)}/valves`, rest);
    }
    // 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237): 🛡 แอดมิน only, the Server checks (owner 30 Nov 2026: "admin
    // ก็ควรเห็นสิ") · the page picked went into this browser first (PUT blobs above): up to the Server before it is named
    if (is("GET", "flows", null, "read-links")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/read-links`);
    if (is("POST", "flows", null, "read-link", null)) {
      const q = (await body()) as { sha256?: string };
      if (seg[3] === "page" && typeof q.sha256 === "string") await up([q.sha256]);
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/read-link/${encodeURIComponent(seg[3])}`, q);
    }
    if (is("POST", "flows", null, "stock", "order")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/order`, await body());
    if (is("POST", "flows", null, "stock", "delete")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/delete`, await body());
    if (is("POST", "flows", null, "stock", "to-store")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/to-store`, await body());
    if (is("POST", "flows", null, "stock", "backup")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/backup`, await body());
    if (is("POST", "flows", null, "stock", "restore")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/restore`, await body());
    // "↻ ทำใหม่ที่ …" (phase 7 item 173): the button was on the team web, the way to the owner's Server was not
    if (is("POST", "flows", null, "stock", "redo")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/redo`, await body());
    if (is("GET", "flows", null, "claim-list", null)) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/claim-list/${encodeURIComponent(seg[3])}`);
    if (is("POST", "flows", null, "claim-list", null, "clear"))
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/claim-list/${encodeURIComponent(seg[3])}/clear`, await body());
    if (is("POST", "flows", null, "stock", "log", "clear")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stock/log/clear`, await body());
    if (method === "GET" && a === "runs" && (seg.length === 2 || seg.length === 3)) {
      seenRun(b);
      const query = path.includes("?") ? path.slice(path.indexOf("?")) : "";
      if (c === "path") {
        // 🧭 ดูเส้นทาง (phase 7 item 200): its stations' files are of other runs, other factories too; the runs said
        // become runs looked at, so a file of a station is asked through the run that made it
        let got: { steps?: { blob_run?: string | null; kind?: string; flow?: string }[] };
        try { got = await memberCall(mem, "GET", `/api/team/runs/${encodeURIComponent(b)}/path${query}`); }
        catch (e) { const ce = e as MemberCallError; throw new Fail(ce.status || 502, ce.message); }
        for (const r of new Set((got.steps ?? []).map((s) => s.blob_run).filter((x): x is string => !!x))) seenRun(r);
        savedFlows(got);
        return json(got);
      }
      return pass("GET", `/api/team/runs/${encodeURIComponent(b)}${c ? `/${c}${query}` : ""}`);
    }
    if (method === "POST" && a === "runs" && seg.length === 3) return pass("POST", `/api/team/runs/${encodeURIComponent(b)}/${c}`, (await body()) ?? {});
    // ---- "ส่งไปโรงงานอื่น": the factories opened to the team, with their inboxes
    if (is("GET", "factories")) return pass("GET", "/api/team/factories");
    // ---- 〰 the pipes as last laid, in the owner's folder (phase 7 item 165): drawn at once when a flow opens
    // 🏭 the 3D estate (phase 8 item 273)
    if (is("GET", "flows", null, "scene")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/scene`);
    if (is("GET", "flows", null, "scene", "live")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/scene/live`);
    // every run of the factory that goes now, whoever pressed ▶ (phase 8 item 275)
    if (is("GET", "flows", null, "going")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/going`);
    if (is("GET", "flows", null, "routes")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/routes`);
    if (is("PUT", "flows", null, "routes")) return pass("PUT", `/api/team/flows/${encodeURIComponent(b)}/routes`, await body());
    // ---- "แบบการรัน" (one list for everyone, kept on the owner's machine) · "สะสมทุกรอบ"
    if (is("GET", "flows", null, "run-presets")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/run-presets`);
    if (is("POST", "flows", null, "run-presets")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/run-presets`, await body());
    if (is("PUT", "flows", null, "run-presets", null)) {
      return pass("PUT", `/api/team/flows/${encodeURIComponent(b)}/run-presets/${encodeURIComponent(seg[3])}`, await body());
    }
    if (is("DELETE", "flows", null, "run-presets", null)) {
      return pass("DELETE", `/api/team/flows/${encodeURIComponent(b)}/run-presets/${encodeURIComponent(seg[3])}`);
    }
    if (is("GET", "flows", null, "stats")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/stats`);
    if (is("GET", "flows", null, "stats", null)) {
      return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/stats/${encodeURIComponent(seg[3])}`);
    }
    if (is("POST", "flows", null, "stats", null, "clear")) {
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stats/${encodeURIComponent(seg[3])}/clear`, (await body()) ?? {});
    }
    if (is("POST", "flows", null, "stats", null, "restore")) {
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stats/${encodeURIComponent(seg[3])}/restore`);
    }
    if (is("POST", "flows", null, "stats", null, "purge")) {
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/stats/${encodeURIComponent(seg[3])}/purge`, (await body()) ?? {});
    }

    // ---- editing together (phase 7 item 6): the files changes hold go up first; the files the others'
    //      changes hold come down before the editor needs them
    if (is("POST", "live", null, "sync")) {
      const q = (await body()) as { ops?: LiveOp[] };
      // a box's files and a 📝 โจทย์ทีม gate's examples (item 250)
      await up([...new Set((q.ops ?? []).flatMap((o) => nodeRefs(o.set as Parameters<typeof nodeRefs>[0])))]);
      let r: LiveReply;
      try { r = await memberCall<LiveReply>(mem, "POST", `/api/team/live/${encodeURIComponent(b)}/sync`, q); }
      catch (e) {
        const ce = e as MemberCallError;
        // renamed (phase 7 item 84): the new name goes along, the editor opens it
        throw new Fail(ce.status || 502, ce.message, ce.code === "RENAMED" ? { code: ce.code, issues: (ce.body as { issues?: unknown } | undefined)?.issues } : undefined);
      }
      const refs = [...(r.ops ?? []).flatMap((o) => nodeRefs(o.set as Parameters<typeof nodeRefs>[0])),
        ...(r.doc?.nodes ?? []).flatMap((n) => nodeRefs(n)),
        ...r.fix.flatMap((f) => nodeRefs(f.v as Parameters<typeof nodeRefs>[0]))];
      for (const sha of new Set(refs)) {
        if (await store.hasBlob(sha)) continue;
        const data = await flowBlob(mem, b, sha);
        if (data) await store.putBlob(sha, data);
      }
      return json(r);
    }
    if (is("POST", "live", null, "base")) {
      const p = await store.getProject(b);
      if (p) await store.putProject({ ...p, live_base: (await body()) as Flow });
      return json({ ok: true });
    }
    if (is("POST", "live", null, "flush")) return json({ stamp: null, error: null });
    if (is("GET", "projects", null, "edits")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/edits`);
    // 📥 what waits in this flow's inboxes (phase 7 item 112): to see; "ทำต่อของที่คาอยู่" takes it
    if (is("GET", "flows", null, "inbox")) return pass("GET", `/api/team/flows/${encodeURIComponent(b)}/inbox`);
    // 📂 นำเข้าไฟล์ / โฟลเดอร์ (phase 7 item 137): the files go up first; the pieces are this member's (their run takes them)
    if (is("POST", "flows", null, "inbox", "import")) {
      const q = (await body()) as { inbox: string; pieces: { items: { sha256: string }[]; data?: unknown }[]; label?: string };
      await up([...new Set((q.pieces ?? []).flatMap((p) => (p.items ?? []).map((x) => x.sha256)).filter((s) => SHA.test(s)))]);
      return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/inbox/import`, q);
    }
    // 💾 the save slots (phase 7 item 109): a member who may edit saves, goes back to a slot, deletes their own ·
    //    going back to the history's other points stays the owner's (the Server refuses those)
    if (is("POST", "projects", null, "slots", null)) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/slots/${encodeURIComponent(seg[3])}`, await body());
    if (is("DELETE", "projects", null, "slots", null)) return pass("DELETE", `/api/team/flows/${encodeURIComponent(b)}/slots/${encodeURIComponent(seg[3])}`);
    if (is("POST", "projects", null, "edits", null, "restore")) return pass("POST", `/api/team/flows/${encodeURIComponent(b)}/edits/${encodeURIComponent(seg[3])}/restore`, await body());
  }

  // ---- asked for every few seconds by the full editor: nothing of that here
  if (is("GET", "workers")) return json({ workers: [], local: { running: false, slots: 0, pid: null, name: "เว็บทีม" } });
  if (is("GET", "valves")) return json({});
  if (is("GET", "flows", null, "schedule")) return json({ active: false, next: {} });
  if (is("GET", "flows", null, "run-presets")) return json([]);
  if (is("GET", "flows", null, "routes")) return json({ laid: null }); // none kept here: the pipes are laid on the page
  if (is("GET", "flows", null, "stock")) return json({ boxes: {} }); // not in the team yet: nothing to show
  if (is("GET", "projects", "overview")) return json({ projects: [] });
  if (is("GET", "flows", null, "notes")) return json({ notes: [] });
  if (is("GET", "flows")) return json([]);
  void c;
  throw new Fail(404, NOT_HERE);
}

/** answer /api/... inside the browser; everything else goes out as usual */
export function installTeamServer() {
  const real = window.fetch.bind(window);
  window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === "string" ? input : input instanceof URL ? input.pathname + input.search : input.url;
    const path = url.startsWith(location.origin) ? url.slice(location.origin.length) : url;
    if (!path.startsWith("/api/")) return real(input, init);
    const method = (init?.method ?? (input instanceof Request ? input.method : "GET")).toUpperCase();
    const bodyOf = init?.body;
    const raw = async () => {
      if (bodyOf instanceof Blob) return new Uint8Array(await bodyOf.arrayBuffer());
      if (typeof bodyOf === "string") return new TextEncoder().encode(bodyOf);
      if (bodyOf instanceof ArrayBuffer) return new Uint8Array(bodyOf);
      return new Uint8Array();
    };
    const body = async () => JSON.parse(new TextDecoder().decode(await raw()) || "null");
    try {
      return await route(method, path, body, raw);
    } catch (e) {
      const status = e instanceof Fail ? e.status : 500;
      return json({ detail: (e as Error).message || String(e), ...(e instanceof Fail ? e.extra : {}) }, status);
    }
  };
  // downloads by link (<a href="/api/blobs/…" download>) do not go through fetch: fetch them here
  document.addEventListener("click", async (ev) => {
    const el = (ev.target as HTMLElement | null)?.closest?.("a[href^='/api/blobs/']") as HTMLAnchorElement | null;
    if (!el) return;
    ev.preventDefault();
    const r = await window.fetch(el.getAttribute("href")!);
    if (!r.ok) return;
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob());
    a.download = el.getAttribute("download") || "ไฟล์";
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }, true);
}
