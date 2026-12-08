/** A ".anvil" file (phase 6): one file carries a whole flow between the owner's ANVIL and the team web —
 *  boxes, pipes, groups, gates, AGENTS.md, example files, scripts, control panels and the Agents it uses.
 *  The same file goes both ways. `base` = the owner's version a team member worked from, so the owner's
 *  ANVIL can tell what an import would wipe out (docs/archive/DESIGN-phase6.md section 6). */
import type { ExampleRef, Executor, Flow, FlowNode } from "../types";

export const SHARE_SCHEMA = "anvil-share/1";
export const SHARE_EXT = ".anvil";

export type ShareAgent = { id: string; name: string; category: string; total: number; def: Executor };
/** a flow as it stands, with the library Agents its boxes hold */
export type ShareState = { flow: Flow; agents: ShareAgent[] };
export type Bundle = ShareState & {
  schema: typeof SHARE_SCHEMA;
  made_at: string;
  made_by: { name: string; side: "boss" | "team" };
  note: string;
  /** the project (flow) name it belongs to */
  project: string;
  fingerprint: string;
  /** the owner's version this was edited from (null = this file is the owner's own) */
  base: (ShareState & { fingerprint: string; made_at: string }) | null;
  /** every stored file the flow names: sha256 → base64 */
  blobs: Record<string, string>;
};

// ---------------------------------------------------------------- canonical text and hashes

export function canon(value: unknown): string {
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

export async function sha256Hex(data: BufferSource): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function toBase64(bytes: Uint8Array): string {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
export function fromBase64(b64: string): Uint8Array {
  const s = atob(b64);
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

// ---------------------------------------------------------------- what a flow is made of

/** sha256 of every stored file one box's work holds */
export function executorRefs(ex: Executor | undefined): string[] {
  if (!ex) return [];
  const out: string[] = [];
  if (ex.panel) { out.push(ex.panel.controls.sha256, ex.panel.values.sha256); }
  for (const f of ex.examples ?? []) { out.push(f.sha256); if (f.text) out.push(f.text.sha256); }
  for (const f of ex.scripts ?? []) out.push(f.sha256);
  // the form mode's schema and rules (phase 7 item 80) and the code check after the work (item 85): left out here,
  // a member's browser never sent them up, and nobody else could run the factory (phase 7 item 91, Big 16 Nov 2026)
  out.push(ex.form?.schema?.sha256 ?? "", ex.form?.rules?.sha256 ?? "", ex.check?.sha256 ?? "");
  return out.filter((s) => typeof s === "string" && /^[0-9a-f]{64}$/.test(s));
}
/** sha256 of every stored file one node holds: a box's work, a 📝 โจทย์ทีม gate's example files (phase 7 item 250) */
export function nodeRefs(n: { executor?: Executor; gate?: { examples?: ExampleRef[] } } | null | undefined): string[] {
  if (!n) return [];
  const out = executorRefs(n.executor);
  for (const f of n.gate?.examples ?? []) { out.push(f.sha256); if (f.text) out.push(f.text.sha256); }
  return out.filter((s) => typeof s === "string" && /^[0-9a-f]{64}$/.test(s));
}
export function stateRefs(s: ShareState): string[] {
  const all = [...s.flow.nodes.flatMap((n) => nodeRefs(n)), ...s.agents.flatMap((a) => executorRefs(a.def))];
  return [...new Set(all)];
}

/** the Agents (library ids) the boxes of a flow hold */
export const agentIds = (flow: Flow) =>
  [...new Set(flow.nodes.map((n) => n.executor?.agent?.id).filter((x): x is string => !!x))];

type Facet = { node?: string; edge?: string; what: string; value: string };
const KIND_NAME: Record<FlowNode["kind"], string> = { box: "กล่อง", group: "กรอบ", gate: "เกต", sticker: "สติ๊กเกอร์" };

/** a flow taken apart into the things a person changes, each as text to compare: positions on the canvas
 *  are left out (moving a box around is not a change worth a warning) */
export function facets(s: ShareState): Map<string, Facet> {
  const m = new Map<string, Facet>();
  const put = (key: string, f: Facet) => m.set(key, f);
  for (const n of s.flow.nodes) {
    const { id, kind, label, x: _x, y: _y, w: _w, h: _h, inputs, outputs, executor, parent, collapsed: _c, ...opts } = n;
    put(`n:${id}`, { node: id, what: "exists", value: kind });
    put(`n:${id}:label`, { node: id, what: "label", value: label });
    put(`n:${id}:ports`, { node: id, what: "ports", value: canon({ inputs, outputs }) });
    put(`n:${id}:parent`, { node: id, what: "parent", value: String(parent ?? "") });
    put(`n:${id}:opts`, { node: id, what: "opts", value: canon(opts) });
    if (kind === "box" && executor) {
      const { agent, agents_md, panel, examples, scripts, packages: _p, ...rest } = executor;
      put(`n:${id}:agent`, { node: id, what: "agent", value: agent ? `${agent.id}|${agent.name}` : "" });
      put(`n:${id}:md`, { node: id, what: "md", value: agents_md ?? "" });
      put(`n:${id}:panel`, { node: id, what: "panel", value: panel ? `${panel.controls.sha256}|${panel.values.sha256}` : "" });
      put(`n:${id}:examples`, { node: id, what: "examples", value: canon((examples ?? []).map((f) => [f.name, f.sha256])) });
      put(`n:${id}:scripts`, { node: id, what: "scripts", value: canon((scripts ?? []).map((f) => [f.name, f.sha256])) });
      put(`n:${id}:exec`, { node: id, what: "exec", value: canon(rest) });
    }
  }
  for (const e of s.flow.edges) put(`e:${e.id}`, { edge: e.id, what: "edge", value: canon({ from: e.from, to: e.to, maxHops: e.maxHops ?? null }) });
  const { name: _n, nodes: _ns, edges: _es, schema: _s, ...rest } = s.flow as Flow & Record<string, unknown>;
  put("flow", { what: "flow", value: canon(rest) });
  return m;
}

export async function fingerprint(s: ShareState): Promise<string> {
  const f = facets(s);
  const flat = [...f.entries()].sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, v]) => [k, v.value]);
  return sha256Hex(new TextEncoder().encode(JSON.stringify(flat)));
}

// ---------------------------------------------------------------- changes, in words

export type Change = { key: string; kind: "add" | "remove" | "edit"; node: string | null; label: string; text: string };

const EXEC_NAME: Record<string, string> = {
  type: "ชนิดงาน", provider: "เครื่องมือ AI", model: "โมเดล", effort: "ระดับการคิด", internet: "สวิตช์ออกเน็ต", extras: "เครื่องมือเสริมของ AI",
  role: "Work / QC", timeout: "เวลาสูงสุด", main: "สคริปต์หลัก", command: "คำสั่ง", prompt: "ข้อความสั่ง",
};

function lineDiff(a: string, b: string): { plus: number; minus: number } {
  // blank lines do not count: "+5 บรรทัด" for two lines of text and three empty ones reads wrong
  const count = (s: string) => { const m = new Map<string, number>(); for (const l of s.split("\n")) if (l.trim()) m.set(l, (m.get(l) ?? 0) + 1); return m; };
  const ca = count(a), cb = count(b);
  let plus = 0, minus = 0;
  for (const [l, n] of cb) plus += Math.max(0, n - (ca.get(l) ?? 0));
  for (const [l, n] of ca) minus += Math.max(0, n - (cb.get(l) ?? 0));
  return { plus, minus };
}
const listDiff = (a: string, b: string) => {
  const pa = JSON.parse(a) as [string, string][], pb = JSON.parse(b) as [string, string][];
  const sa = new Set(pa.map((x) => x.join("|"))), sb = new Set(pb.map((x) => x.join("|")));
  return { plus: pb.filter((x) => !sa.has(x.join("|"))).map((x) => x[0]), minus: pa.filter((x) => !sb.has(x.join("|"))).map((x) => x[0]) };
};

/** how many controls a panel file holds (null = the file is not here) */
export type CountControls = (sha: string) => Promise<number | null>;

/** what changed from a to b, one line per thing, in words; `only` = compare just these keys */
export async function changes(a: ShareState, b: ShareState, countControls?: CountControls, only?: Set<string>): Promise<Change[]> {
  const fa = facets(a), fb = facets(b);
  const nodeA = new Map(a.flow.nodes.map((n) => [n.id, n])), nodeB = new Map(b.flow.nodes.map((n) => [n.id, n]));
  const nameOf = (id: string) => nodeB.get(id)?.label ?? nodeA.get(id)?.label ?? id;
  const kindOf = (id: string) => KIND_NAME[(nodeB.get(id) ?? nodeA.get(id))?.kind ?? "box"];
  const edgeText = (v: string) => { const e = JSON.parse(v); return `${nameOf(e.from.node)} → ${nameOf(e.to.node)}`; };
  const out: Change[] = [];
  const keys = [...new Set([...fa.keys(), ...fb.keys()])].filter((k) => !only || only.has(k));
  const born = new Set<string>(), gone = new Set<string>();
  for (const k of keys) if (/^n:[^:]+$/.test(k)) { const id = k.slice(2); if (!fa.has(k)) born.add(id); else if (!fb.has(k)) gone.add(id); }
  for (const k of keys) {
    const x = fa.get(k), y = fb.get(k);
    if (x?.value === y?.value) continue;
    const f = (y ?? x)!;
    const node = f.node ?? null;
    if (node && (born.has(node) || gone.has(node)) && f.what !== "exists") continue;
    const label = node ? nameOf(node) : "";
    const add = (kind: Change["kind"], text: string) => out.push({ key: k, kind, node, label, text });
    switch (f.what) {
      case "exists": add(y ? "add" : "remove", `${y ? "เพิ่ม" : "ลบ"}${kindOf(node!)}`); break;
      case "label": add("edit", `เปลี่ยนชื่อจาก "${x!.value}"`); break;
      case "ports": add("edit", "พอร์ตเปลี่ยน"); break;
      case "parent": add("edit", "ย้ายกรอบ"); break;
      case "opts": add("edit", "ตั้งค่าเปลี่ยน"); break;
      case "agent": add("edit", y!.value ? `ใช้ Agent "${y!.value.split("|").slice(1).join("|")}"` : "เอา Agent ออก"); break;
      case "md": { const d = lineDiff(x!.value, y!.value); add("edit", `AGENTS.md (+${d.plus} −${d.minus} บรรทัด)`); break; }
      case "panel": {
        if (!y!.value) { add("edit", "ลบแผงควบคุม"); break; }
        const [ca, va] = x!.value.split("|"), [cb] = y!.value.split("|");
        if (!x!.value) { const n = countControls ? await countControls(cb) : null; add("edit", `เพิ่มแผงควบคุม${n != null ? ` ${n} ปุ่ม` : ""}`); break; }
        if (ca === cb) { add("edit", "ค่าที่ตั้งในแผงควบคุมเปลี่ยน"); break; }
        const na = countControls ? await countControls(ca) : null, nb = countControls ? await countControls(cb) : null;
        add("edit", `แผงควบคุม${na != null && nb != null ? (na === nb ? ` (ปุ่มเปลี่ยน ${nb} ปุ่มเท่าเดิม)` : ` (${na} → ${nb} ปุ่ม)`) : "เปลี่ยน"}${va !== y!.value.split("|")[1] ? " · ค่าที่ตั้งเปลี่ยน" : ""}`);
        break;
      }
      case "examples": case "scripts": {
        const d = listDiff(x?.value ?? "[]", y?.value ?? "[]");
        const what = f.what === "examples" ? "ไฟล์ตัวอย่าง" : "สคริปต์";
        add("edit", `${what}${d.plus.length ? ` +${d.plus.join(", ")}` : ""}${d.minus.length ? ` −${d.minus.join(", ")}` : ""}`);
        break;
      }
      case "exec": {
        const ea = JSON.parse(x?.value ?? "{}"), eb = JSON.parse(y?.value ?? "{}");
        const ks = [...new Set([...Object.keys(ea), ...Object.keys(eb)])].filter((q) => canon(ea[q]) !== canon(eb[q]));
        add("edit", `ตั้งค่า Agent: ${ks.map((q) => EXEC_NAME[q] ?? q).join(", ")}`);
        break;
      }
      case "edge": add(!x ? "add" : !y ? "remove" : "edit", !x ? `เพิ่มท่อ ${edgeText(y!.value)}` : !y ? `ลบท่อ ${edgeText(x.value)}` : `ท่อ ${edgeText(y.value)}: จำนวนรอบวนเปลี่ยน`); break;
      default: add("edit", "ตั้งค่าผังเปลี่ยน");
    }
  }
  const order = { add: 0, edit: 1, remove: 2 };
  return out.sort((p, q) => (p.label === q.label ? order[p.kind] - order[q.kind] : p.label.localeCompare(q.label, "th", { numeric: true })));
}

/** things changed on the owner's side since `base` that the incoming file would undo:
 *  changed in `now` (vs base) and different in `incoming` */
export function wouldLose(base: ShareState, now: ShareState, incoming: ShareState): Set<string> {
  const fb = facets(base), fn = facets(now), fi = facets(incoming);
  const keys = new Set([...fb.keys(), ...fn.keys()]);
  const out = new Set<string>();
  for (const k of keys) if (fn.get(k)?.value !== fb.get(k)?.value && fi.get(k)?.value !== fn.get(k)?.value) out.add(k);
  return out;
}

// ---------------------------------------------------------------- making and reading the file

export async function makeBundle(state: ShareState, meta: { project: string; by: Bundle["made_by"]; note?: string; base: Bundle["base"] },
  getBlob: (sha: string) => Promise<Uint8Array | null>): Promise<{ bundle: Bundle; missing: string[] }> {
  const blobs: Record<string, string> = {};
  const missing: string[] = [];
  for (const sha of stateRefs(state)) {
    const data = await getBlob(sha);
    if (data) blobs[sha] = toBase64(data); else missing.push(sha);
  }
  const bundle: Bundle = {
    schema: SHARE_SCHEMA, made_at: new Date().toISOString(), made_by: meta.by, note: meta.note ?? "", project: meta.project,
    fingerprint: await fingerprint(state), base: meta.base, flow: state.flow, agents: state.agents, blobs,
  };
  return { bundle, missing };
}

export async function readBundle(file: File): Promise<Bundle> {
  let doc: Bundle;
  try { doc = JSON.parse(await file.text()); } catch { throw new Error("ไฟล์นี้ไม่ใช่ไฟล์ .anvil (อ่านไม่ออก)"); }
  if (doc?.schema !== SHARE_SCHEMA || doc.flow?.schema !== "anvil-flow/1" || !Array.isArray(doc.flow.nodes)) {
    throw new Error("ไฟล์นี้ไม่ใช่ไฟล์ .anvil ของ ANVIL");
  }
  doc.agents ??= []; doc.blobs ??= {}; doc.note ??= ""; doc.base ??= null;
  // every file must be what its name (sha256) says
  for (const [sha, b64] of Object.entries(doc.blobs)) {
    if ((await sha256Hex(fromBase64(b64))) !== sha) throw new Error("ไฟล์ .anvil เสีย: ไฟล์แนบบางไฟล์ไม่ตรงกับที่ระบุ");
  }
  return doc;
}

/** the file name a bundle is saved as */
export function bundleName(b: Bundle): string {
  const d = new Date(b.made_at);
  const p2 = (n: number) => String(n).padStart(2, "0");
  const when = `${d.getDate()}-${p2(d.getMonth() + 1)} ${p2(d.getHours())}-${p2(d.getMinutes())}`;
  const clean = (s: string) => s.replace(/[\\/:*?"<>|]/g, "_").trim();
  return b.made_by.side === "boss" ? `${clean(b.project)}${SHARE_EXT}` : `${clean(b.project)} · ${clean(b.made_by.name)} · ${when}${SHARE_EXT}`;
}

export function download(b: Bundle) {
  const blob = new Blob([JSON.stringify(b)], { type: "application/octet-stream" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = bundleName(b);
  a.click();
  window.setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

export const bundleSize = (b: Bundle) => Object.values(b.blobs).reduce((s, v) => s + Math.floor((v.length * 3) / 4), 0)
  + JSON.stringify(b.flow).length;
