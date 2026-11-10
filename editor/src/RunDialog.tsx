import { useEffect, useMemo, useState } from "react";
import { api, type ProjectRow, type RunPreset, type RunSettings, type SavedRun, type StockBox, type WorkersState } from "./api";
import { colorOf } from "./machines";
import type { AnvilNode } from "./types";

export type PortInput = { box: string; port: string; lines: string; files: File[]; count: number };

type Props = {
  /** the factory open in the editor */
  flowName: string;
  entries: string[];
  entryPorts?: string[];
  nodes: AnvilNode[];
  workers: WorkersState | null;
  colors: Record<string, string>;
  busy: boolean;
  presets: RunPreset[];
  /** phase 7 10E: what waits at each box of this factory */
  stock: Record<string, StockBox>;
  onSavePreset: (name: string, s: SavedRun) => void;
  onDeletePreset: (id: string) => void;
  onStart: (inputs: PortInput[], settings: RunSettings) => void;
  onStartLocalWorker: () => void;
  onClose: () => void;
  /** phase 7 item 5: run from the team web, on the member's own machine only */
  team?: { worker: { name: string; online: boolean } | null };
};

export const DEFAULT_RUN: SavedRun = { perSet: 1, conc: 1, rounds: 1, forever: false, stOut: false, nOut: 25, stTok: false, nTok: 600000,
  stTime: false, nTime: 60, how: "finish" };

/** boxes left to right as drawn (inside groups too): the order of "ตั้งแต่กล่อง…ถึงกล่อง…" */
export function boxesInOrder(nodes: AnvilNode[]): AnvilNode[] {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const abs = (n: AnvilNode): { x: number; y: number } => {
    const p = n.parentId ? byId.get(n.parentId) : undefined;
    const o = p ? abs(p) : { x: 0, y: 0 };
    return { x: o.x + n.position.x, y: o.y + n.position.y };
  };
  return nodes.filter((n) => n.type === "box").map((n) => ({ n, p: abs(n) }))
    .sort((a, b) => a.p.x - b.p.x || a.p.y - b.p.y).map((x) => x.n);
}

const AI_TYPES = new Set(["agent", "agent-python", "llm-cli"]);
const AI_PICK = "anvil.run.ai"; // the run dialog's last provider / model / effort pick
/** the AI tools a machine may run (owner 10 Nov 2026: "ในอนาคตจะได้ใช้ค่ายไหนก็ได้ในการรันโรงงาน") */
const PROVIDERS = [{ id: "codex", name: "Codex (OpenAI)" }, { id: "claude", name: "Claude Code (Anthropic)" }];
/** Claude Code's model names that always mean the newest of their kind */
const CLAUDE_MODELS = [{ id: "fable", name: "Fable (เก่งสุด)" }, { id: "opus", name: "Opus (เก่งมาก)" },
  { id: "sonnet", name: "Sonnet (สมดุล)" }, { id: "haiku", name: "Haiku (เร็ว ประหยัด)" }];
/** claude --effort (Claude Code 2.1.321 on the owner's machine, 10 Nov 2026) */
const CLAUDE_EFFORTS = ["low", "medium", "high", "xhigh", "max"];
const EFFORT_TH: Record<string, string> = { low: "น้อย", medium: "กลาง", high: "ลึก", xhigh: "ลึกมาก", max: "สูงสุด", ultra: "อัลตรา" };

/** what a saved run setting means for the server */
export function toSettings(s: SavedRun, workers?: string[]): RunSettings {
  return {
    series: { conc: s.conc, rounds: s.rounds, forever: s.forever, how: s.how,
      targets: { ...(s.stOut ? { results: s.nOut } : {}), ...(s.stTok ? { tokens: s.nTok } : {}), ...(s.stTime ? { minutes: s.nTime } : {}) } },
    ...(s.from && s.to ? { range: { from: s.from, to: s.to } } : {}),
    ...(workers ? { workers } : {}),
  };
}

const fmt = (n: number) => n.toLocaleString("th-TH");
const tok = (n: number) => (n >= 1e6 ? `${(n / 1e6).toFixed(2).replace(/\.?0+$/, "")} ล้าน` : n >= 1000 ? `${Math.round(n / 1000)}k` : String(n));

/** phase 7 10F (owner's choice from docs/demo/phase7-run-scope.html, 10 Nov 2026): "รันกล่องเดียว รันหลายกล่อง
 *  รันโรงงานเดียว รันหลายโรงงาน รันทุกโรงงานพร้อมกัน" */
type Scope = "box" | "range" | "fac" | "multi" | "all";
const SCOPES: { k: Scope; ic: string; t: string; hint: string }[] = [
  { k: "box", ic: "▣", t: "กล่องเดียว", hint: "กดชื่อกล่องในแถบข้างล่าง · กล่องนั้นทำงานกล่องเดียว ผลคาไว้ที่กล่องนั้น (เหมือนปุ่ม ▶ ทำต่อ บนกล่อง)" },
  { k: "range", ic: "▭▭", t: "หลายกล่อง", hint: "กดกล่องแรก แล้วกดกล่องสุดท้าย · ทำตั้งแต่กล่องแรกถึงกล่องสุดท้าย ผลคาไว้ที่กล่องสุดท้าย" },
  { k: "fac", ic: "🏭", t: "โรงงานเดียว", hint: "ทั้งผังที่เปิดอยู่" },
  { k: "multi", ic: "🏭🏭", t: "หลายโรงงาน", hint: "ติ๊กโรงงานที่จะรัน · ของไหลข้ามท่อแล้วทำต่อที่โรงงานถัดไปในรอบเดียวกัน" },
  { k: "all", ic: "🌐", t: "ทุกโรงงาน", hint: "ทุกโรงงานพร้อมกัน · ใส่ของใหม่ที่โรงงานนี้ และ/หรือ ทำต่อของที่คาอยู่ในทุกโรงงาน" },
];
/** what waits in a factory: pieces any box there would take (a piece going to two boxes counts twice) */
const waiting = (st: Record<string, StockBox> | undefined) => Object.values(st ?? {}).reduce((a, b) => a + b.ready, 0);

export default function RunDialog({ flowName, entries, entryPorts, nodes, workers, colors, busy, presets, stock, onSavePreset, onDeletePreset,
  onStart, onStartLocalWorker, onClose, team }: Props) {
  const order = useMemo(() => boxesInOrder(nodes), [nodes]);
  const label = (id: string) => { const n = nodes.find((m) => m.id === id); return n && n.type === "box" ? n.data.label : id; };
  const [s, setS] = useState<SavedRun>(DEFAULT_RUN);
  const [presetId, setPresetId] = useState("");
  const [scope, setScopeState] = useState<Scope>("fac");
  const [naming, setNaming] = useState<string | null>(null);
  // a team member's machine only takes runs that member starts (phase 7 item 2): not offered here
  const machines = (workers?.workers ?? []).filter((w) => w.approved && !w.member);
  const [off, setOff] = useState<Set<string>>(new Set()); // machines not used this time
  const [vals, setVals] = useState<Record<string, PortInput>>({});
  const [error, setError] = useState<string | null>(null);
  // where the pieces come from: box/range = what waits in front of the first box and/or new ones; else both ticks
  const [src, setSrc] = useState<"stock" | "new" | "both" | null>(null);
  const [useNew, setUseNew] = useState(true);
  const [useStock, setUseStock] = useState(false);
  const [onward, setOnward] = useState<"wait" | "go">("wait");
  const [facs, setFacs] = useState<ProjectRow[] | null>(null);
  const [picked, setPicked] = useState<Set<string> | null>(null);
  const [others, setOthers] = useState<Record<string, Record<string, StockBox>>>({});
  const [moreOpen, setMoreOpen] = useState(false);
  // 🤖 the AI model / effort of this run (owner 10 Nov 2026: "ค่าเริ่มต้นโมเดลตอนนี้มันรันด้วย luna medium มันต้องมีปุ่ม
  // ให้ปรับก่อนกดรันนะ"): empty = each box's own setting; the last pick is offered again next time
  const aiBoxes = nodes.filter((n) => n.type === "box" && AI_TYPES.has(n.data.executor.type)).length;
  const [models, setModels] = useState<Awaited<ReturnType<typeof api.aiModels>> | null>(null);
  useEffect(() => { if (aiBoxes) api.aiModels().then(setModels).catch(() => setModels({ models: [], default_model: null, default_effort: null })); }, [aiBoxes > 0]); // eslint-disable-line react-hooks/exhaustive-deps
  const [ai, setAi] = useState<{ provider: string; model: string; effort: string }>(() => {
    try {
      const j = JSON.parse(localStorage.getItem(AI_PICK) || "{}");
      return { provider: PROVIDERS.some((p) => p.id === j.provider) ? j.provider : "", model: String(j.model || ""), effort: String(j.effort || "") };
    } catch { return { provider: "", model: "", effort: "" }; }
  });
  const effortsFor = (m: string) => models?.models.find((x) => x.id === (m || models.default_model))?.efforts ?? ["low", "medium", "high", "xhigh"];
  const nameOf = (id: string) => models?.models.find((x) => x.id === id)?.name ?? id;
  const pickAi = (p: Partial<{ provider: string; model: string; effort: string }>) => {
    setAi((a) => {
      const n = { ...a, ...p };
      // a model that does not offer the level picked: back to the box's own
      if (n.provider !== "claude" && p.model !== undefined && n.effort && !effortsFor(n.model).includes(n.effort)) n.effort = "";
      if (n.provider === "claude" && n.effort && !CLAUDE_EFFORTS.includes(n.effort)) n.effort = "";
      try { localStorage.setItem(AI_PICK, JSON.stringify(n)); } catch { /* private window */ }
      return n;
    });
  };

  // the factories and their pipes (for "หลายโรงงาน / ทุกโรงงาน" and "รันต่อตามท่อ"); the team web: only those open to the team
  useEffect(() => {
    let alive = true;
    api.projectsOverview().then((r) => { if (alive) setFacs(r.projects.filter((p) => !p.missing)); }).catch(() => { if (alive) setFacs([]); });
    return () => { alive = false; };
  }, []);
  const sendsOf = (n: string) => facs?.find((f) => f.name === n)?.sends ?? [];
  const chain = useMemo(() => { // this factory and every one its pipes reach
    const out = [flowName], todo = [flowName];
    while (todo.length) for (const t of sendsOf(todo.pop()!)) if (!out.includes(t) && facs?.some((f) => f.name === t)) { out.push(t); todo.push(t); }
    return out;
  }, [facs, flowName]); // eslint-disable-line react-hooks/exhaustive-deps
  const chosen: string[] = scope === "multi" ? [...(picked ?? new Set([flowName, ...sendsOf(flowName)]))].filter((n) => n === flowName || facs?.some((f) => f.name === n))
    : scope === "all" ? [flowName, ...(facs ?? []).map((f) => f.name).filter((n) => n !== flowName)]
    : scope === "fac" && onward === "go" ? chain : [flowName];
  // what waits in the other factories, asked when they come into the run
  useEffect(() => {
    for (const n of chosen) if (n !== flowName && !(n in others)) {
      api.stock(n).then((r) => setOthers((o) => ({ ...o, [n]: r.boxes }))).catch(() => setOthers((o) => ({ ...o, [n]: {} })));
    }
  }, [chosen.join("|")]); // eslint-disable-line react-hooks/exhaustive-deps

  const single = scope === "box" || scope === "range";
  const from = single ? (s.from ?? order.find((n) => (stock[n.id]?.ready ?? 0) > 0)?.id ?? entries[0] ?? order[0]?.id) : undefined;
  const to = scope === "box" ? from : scope === "range" ? (s.to ?? order[order.length - 1]?.id) : undefined;
  // the box picked is brought into view in the strip (a long flow scrolls sideways)
  useEffect(() => {
    document.querySelector(".rd-strip.pick button.end")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [from, to, scope]);
  const fi = from ? order.findIndex((n) => n.id === from) : 0;
  const ti = to ? order.findIndex((n) => n.id === to) : order.length - 1;
  const firstReady = from ? stock[from]?.ready ?? 0 : 0;
  const srcNow = src ?? (firstReady > 0 ? "stock" : "new");
  const wantNew = single ? srcNow !== "stock" : useNew;
  const wantStock = single ? srcNow !== "new" : useStock;
  const stockAll = chosen.reduce((a, n) => a + waiting(n === flowName ? stock : others[n]), 0);

  const startBoxes = single && from ? [from] : entries;
  const ports = wantNew ? startBoxes.flatMap((bid) => {
    const n = nodes.find((m) => m.id === bid);
    // a start box that also gets pieces sent back on another port: only its ports with no pipe take new pieces
    const open = (pid: string) => single || !entryPorts || entryPorts.includes(`${bid}:${pid}`);
    return n && n.type === "box" ? n.data.inputs.filter((p) => open(p.id)).map((p) => ({ box: bid, boxLabel: n.data.label, port: p.id, portName: p.name })) : [];
  }) : [];
  const valOf = (key: string, i: number, box: string, port: string): PortInput =>
    vals[key] ?? { box, port, lines: "", files: [], count: i === 0 ? s.perSet : 0 };
  const set = (key: string, cur: PortInput, patch: Partial<PortInput>) => { setError(null); setPresetId(""); setVals((v) => ({ ...v, [key]: { ...cur, ...patch } })); };
  const change = (patch: Partial<SavedRun>) => { setError(null); setPresetId(""); setS((x) => ({ ...x, ...patch })); };
  const setScope = (k: Scope) => { setError(null); setPresetId(""); setScopeState(k); setVals({}); };
  const pickBox = (id: string) => {
    setError(null); setVals({});
    if (scope === "range" && from && to && from === to && id !== from) {
      const a = order.findIndex((n) => n.id === from), b = order.findIndex((n) => n.id === id);
      change(a <= b ? { from, to: id } : { from: id, to: from });
    } else change({ from: id, to: id });
    if (scope !== "box" && scope !== "range") setScopeState("box");
  };
  const packetsOf = (v: PortInput) => v.lines.split("\n").filter((l) => l.trim()).length + v.files.length + (v.count || 0);
  const current = ports.map((p, i) => valOf(`${p.box}:${p.port}`, i, p.box, p.port));
  const perSet = current.reduce((a, v) => a + packetsOf(v), 0);
  const total = s.forever ? Infinity : s.conc * s.rounds;
  const used = machines.filter((w) => !off.has(w.worker_id));
  // 🖥 กล่องไหนรันเครื่องไหน (owner 10 Nov 2026: "เลือกเครื่องTop ให้เครื่องTopรันกล่อง 1 … เลือกเครื่องนี้ รันกล่อง 2" ·
  // "หัวหน้าใช้ได้เลย"): every machine, a team member's too (their Codex / Claude quota)
  const everyMachine = (workers?.workers ?? []).filter((w) => w.approved)
    .sort((a, b) => Number(b.online) - Number(a.online) || Number(!!a.member) - Number(!!b.member));
  const isHere = (w: { local: boolean; name: string }) => w.local || w.name === workers?.local.name;
  const scopeBoxes = single && fi >= 0 && ti >= 0 ? order.slice(fi, ti + 1) : order;
  const [boxOn, setBoxOn] = useState<Record<string, string>>({});
  const boxWorkers = Object.fromEntries(scopeBoxes.filter((n) => boxOn[n.id]).map((n) => [n.id, [boxOn[n.id]]]));
  const boxesPicked = Object.keys(boxWorkers).length;
  const offPicked = scopeBoxes.filter((n) => boxOn[n.id] && !everyMachine.find((w) => w.worker_id === boxOn[n.id])?.online);
  const slots = used.filter((w) => w.online && !w.paused).reduce((a, w) => a + w.slots, 0);
  const newOn = wantNew && perSet > 0;

  const problems: string[] = [];
  if (wantNew && ports.length === 0 && !wantStock) problems.push(single ? "กล่องนี้ไม่มีพอร์ตรับ" : "ผังนี้ไม่มีกล่องเริ่มต้น (กล่องที่ไม่มีท่อเข้า) · ติ๊ก \"ทำต่อของที่คาอยู่\" แทน");
  if (single && fi > ti) problems.push("กล่องสุดท้ายต้องอยู่หลังกล่องแรก");
  if (scope === "multi" && chosen.length < 2) problems.push("ติ๊กโรงงานอย่างน้อย 2 โรงงาน (โรงงานเดียวใช้ \"โรงงานเดียว\")");
  const something = newOn || (wantStock && (single ? firstReady : stockAll) > 0);
  if (!something) problems.push(single
    ? (srcNow === "stock" ? `ไม่มีของรออยู่ก่อน ${from ? label(from) : "กล่องนี้"} · เลือก "ใส่ของใหม่" หรือเลือกกล่องอื่น` : "ใส่ของอย่างน้อย 1 ซอง")
    : (wantStock && !useNew ? "โรงงานที่รันยังไม่มีของคา · ติ๊ก \"ใส่ของใหม่\"" : "ใส่ของอย่างน้อย 1 ซอง หรือติ๊ก \"ทำต่อของที่คาอยู่\""));
  if (newOn && s.forever && !s.stOut && !s.stTok && !s.stTime) problems.push("วนไปเรื่อยๆ ต้องติ๊กเป้าหยุดอย่างน้อย 1 ข้อ ไม่อย่างนั้นจะไม่หยุดเลย");
  if (!team && machines.length > 0 && used.length === 0) problems.push("ต้องเลือกเครื่องอย่างน้อย 1 เครื่อง");
  if (newOn && Number.isFinite(total) && total * perSet > 1_000_000) problems.push("รวมแล้วเกิน 1,000,000 ซอง");

  const stops = [s.stOut && `ได้ชิ้นงานครบ ${fmt(s.nOut)} ชิ้น`, s.stTok && `ใช้ token ครบ ${tok(s.nTok)}`, s.stTime && `ผ่านไป ${fmt(s.nTime)} นาที`].filter(Boolean) as string[];
  const what = scope === "box" ? `กล่อง ${from ? label(from) : ""}` : scope === "range" ? `${from ? label(from) : ""} → ${to ? label(to) : ""}`
    : chosen.length > 1 ? `${fmt(chosen.length)} โรงงาน (${chosen.join(" · ")})` : "ทั้งผัง";
  const pieces = [newOn && <>ของใหม่ <b>{s.forever ? "วนไปเรื่อยๆ" : `${fmt(total)} ชุด`}</b> ชุดละ {fmt(perSet)} ซอง</>,
    wantStock && <>ของที่คา <b>{fmt(single ? firstReady : stockAll)} ชิ้น</b></>].filter(Boolean);
  // the machines take as many at once as the run asks for ("รันพร้อมกัน n ชุด", owner 10 Nov 2026: "ถ้าเลือกจะรัน 10 session
  // มันก็ต้องรันพร้อมกันได้ 10 session"), shared among the machines that are on
  const where = team ? (chosen.length > 1 ? "บนเครื่องของคุณ ทุกโรงงานในรอบนี้" : "บนเครื่องของคุณ")
    : `ใช้ ${used.filter((w) => w.online).length} เครื่อง${newOn && s.conc > 1 ? ` · ทำพร้อมกัน ${fmt(s.conc)} ชุดจริง (เครื่องเพิ่มช่องให้เอง)` : ""}`;
  const summary = <>รัน <b>{what}</b> · {pieces.map((p, i) => <span key={i}>{i ? " + " : ""}{p}</span>)}
    {newOn && <> · {stops.length ? <><b>หยุดเมื่อ</b>{stops.join(" หรือ ")} แล้ว{s.how === "now" ? "หยุดทันที" : "ทำงานที่ค้างให้จบ"}</> : "หยุดเมื่อครบทุกชุด"}</>}
    {" "}· {where}
    {scope === "fac" && onward === "wait" && sendsOf(flowName).length > 0 && <> · ของที่ส่งไป {sendsOf(flowName).join(", ")} รอที่นั่น</>}</>;

  const usePreset = (id: string) => {
    setPresetId(id);
    const p = presets.find((x) => x.id === id);
    if (!p) return;
    setS({ ...DEFAULT_RUN, ...p.settings });
    setScopeState(p.settings.from && p.settings.to ? (p.settings.from === p.settings.to ? "box" : "range") : "fac");
    setVals({});
  };
  const saved = (): SavedRun => ({ ...s, perSet, ...(single && from && to ? { from, to } : { from: undefined, to: undefined }) });
  const submit = () => {
    if (problems.length) { setError(problems[0]); return; }
    const workersList = !team && off.size ? used.map((w) => w.worker_id) : undefined;
    const base: RunSettings = newOn ? toSettings(saved(), workersList) : { ...(single && from && to ? { range: { from, to } } : {}), ...(workersList ? { workers: workersList } : {}) };
    onStart(newOn ? current.filter((v) => packetsOf(v) > 0) : [], {
      ...base,
      ...(wantStock ? { take: single ? "first" : "all" } : {}),
      ...(chosen.length > 1 ? { factories: chosen.filter((n) => n !== flowName) } : {}),
      ...(!team && boxesPicked ? { box_workers: boxWorkers } : {}),
      ...(ai.provider || ai.model || ai.effort ? { ai: { ...(ai.provider ? { provider: ai.provider } : {}), ...(ai.model ? { model: ai.model } : {}),
        ...(ai.effort ? { effort: ai.effort } : {}) } } : {}),
    });
  };
  const num = (v: string, lo: number, hi: number) => Math.max(lo, Math.min(hi, parseInt(v, 10) || 0));
  const opt = (v: "stock" | "new" | "both", title: React.ReactNode, sub: string) => (
    <label className={`rd-opt${srcNow === v ? " on" : ""}`}><input type="radio" checked={srcNow === v} onChange={() => { setSrc(v); setError(null); }} />
      <span>{title}{sub && <div className="hint">{sub}</div>}</span></label>
  );

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal run-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>รันผังนี้</h3>
        <div className="rd-preset">
          <span className="small muted">แบบการรันที่บันทึกไว้</span>
          <select value={presetId} onChange={(e) => usePreset(e.target.value)}>
            <option value="">— ตั้งเอง —</option>
            {presets.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
          {presetId && <button className="link small danger-link" onClick={() => { onDeletePreset(presetId); setPresetId(""); }}>ลบแบบนี้</button>}
          {naming == null
            ? <button className="link small" onClick={() => setNaming("")}>บันทึกแบบนี้</button>
            : <span className="rd-name"><input autoFocus placeholder="ชื่อแบบการรัน" value={naming} onChange={(e) => setNaming(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter" && naming.trim()) { onSavePreset(naming.trim(), saved()); setNaming(null); } if (e.key === "Escape") setNaming(null); }} />
                <button className="small" disabled={!naming.trim()} onClick={() => { onSavePreset(naming.trim(), saved()); setNaming(null); }}>บันทึก</button></span>}
        </div>

        <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">1</span><b>รันอะไร</b></div>
          <div className="rd-scopes">
            {SCOPES.map((x) => (
              <button key={x.k} className={`rd-scope${scope === x.k ? " on" : ""}`} onClick={() => setScope(x.k)}
                disabled={(x.k === "multi" || x.k === "all") && (facs?.length ?? 0) < 2}
                title={(x.k === "multi" || x.k === "all") && (facs?.length ?? 0) < 2 ? "มีโรงงานเดียว" : x.hint}>
                <span className="rd-scope-ic">{x.ic}</span>{x.t}</button>
            ))}
          </div>
          <div className="hint">{SCOPES.find((x) => x.k === scope)!.hint}</div>
          {single && <>
            <div className="rd-strip pick">{order.map((n, i) => {
              const r = stock[n.id]?.ready ?? 0;
              return (
                <button key={n.id} className={`${i >= fi && i <= ti ? "in" : ""}${n.id === from || n.id === to ? " end" : ""}`} onClick={() => pickBox(n.id)}
                  title={r ? `มีของรอให้กล่องนี้ทำ ${r} ชิ้น` : undefined}>
                  {n.type === "box" ? n.data.label : n.id}{r > 0 && <span className="rd-ready">▶ {fmt(r)}</span>}
                </button>
              );
            })}</div>
            {scope === "range" && <div className="hint">ตั้งแต่ <b>{from ? label(from) : "-"}</b> ถึง <b>{to ? label(to) : "-"}</b> · กล่องนอกช่วงไม่รัน · ของที่ออกจากกล่องสุดท้ายคาไว้ที่กล่องนั้น</div>}
          </>}
          {scope === "fac" && sendsOf(flowName).length > 0 && (
            <div className="rd-line col">
              <span className="small"><b>ของที่ส่งออกไป {sendsOf(flowName).join(", ")}</b></span>
              <label className="small"><input type="radio" checked={onward === "wait"} onChange={() => setOnward("wait")} /> ส่งไปรอที่โรงงานนั้น <span className="muted">(ไม่รันต่อ)</span></label>
              <label className="small"><input type="radio" checked={onward === "go"} onChange={() => setOnward("go")} /> รันต่อที่โรงงานนั้นด้วย ตามท่อจนสุด <span className="muted">({chain.join(" → ")})</span></label>
            </div>
          )}
          {scope === "multi" && (
            <div className="rd-facs">{(facs ?? []).map((f) => {
              const on = chosen.includes(f.name);
              const n = waiting(f.name === flowName ? stock : others[f.name]);
              return (
                <label key={f.name} className="small">
                  <input type="checkbox" checked={on} disabled={f.name === flowName}
                    onChange={(e) => setPicked(() => { const x = new Set(chosen); if (e.target.checked) x.add(f.name); else x.delete(f.name); return x; })} />
                  {" "}🏭 {f.name}{f.name === flowName && <span className="muted"> (เปิดอยู่)</span>}
                  {f.sends.length > 0 && <span className="muted"> → {f.sends.join(", ")}</span>}
                  {on && n > 0 && <span className="rd-ready">📦 {fmt(n)}</span>}
                </label>
              );
            })}</div>
          )}
          {scope === "all" && <div className="hint">{chosen.join(" · ")}</div>}
        </div>

        <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">2</span><b>ของที่จะทำ</b></div>
          {single ? <>
            {opt("stock", <>ทำต่อของที่คาอยู่ก่อน {from ? label(from) : "กล่องนี้"} <b>({fmt(firstReady)} ชิ้น)</b></>,
              firstReady ? "ของที่กล่องก่อนหน้าทำไว้แล้ว งานที่หยุดไว้ และของที่โรงงานอื่นส่งมา" : "ไม่มีของรออยู่ที่กล่องนี้")}
            {opt("new", `ใส่ของใหม่เข้า ${from ? label(from) : "กล่องนี้"}`, "พิมพ์ / แนบไฟล์ / ซองทดสอบ")}
            {opt("both", "ทั้งสองอย่าง", "")}
          </> : <>
            <label className={`rd-opt${useNew ? " on" : ""}`}><input type="checkbox" checked={useNew} onChange={(e) => { setUseNew(e.target.checked); setError(null); }} />
              <span>ใส่ของใหม่ที่กล่องเริ่มของ <b>{flowName}</b><div className="hint">พิมพ์ / แนบไฟล์ / ซองทดสอบ · ทุกชุดได้ของชุดนี้เหมือนกัน</div></span></label>
            <label className={`rd-opt${useStock ? " on" : ""}`}><input type="checkbox" checked={useStock} onChange={(e) => { setUseStock(e.target.checked); setError(null); }} />
              <span>ทำต่อของที่คาอยู่{chosen.length > 1 ? "ในทุกโรงงานที่รัน" : "ในโรงงานนี้"} <b>({fmt(stockAll)} ชิ้น)</b>
                <div className="hint">ของที่หยุดไว้กลางทาง · ของที่กล่องทำเสร็จแล้วยังไม่ได้ส่งต่อ · ของที่โรงงานอื่นส่งมารอใน 📥 (เข้าครั้งเดียว ไม่ซ้ำทุกชุด)</div></span></label>
          </>}
          {ports.map((p, i) => {
            const key = `${p.box}:${p.port}`;
            const v = valOf(key, i, p.box, p.port);
            return (
              <div key={key} className="run-port">
                <div className="run-port-head"><b>{p.boxLabel}</b> <span className="muted">· พอร์ต {p.portName}</span>
                  <span className="grow" /><span className="muted small">{packetsOf(v)} ซอง</span></div>
                <textarea rows={2} placeholder="พิมพ์ข้อความ หนึ่งบรรทัดต่อหนึ่งซอง" value={v.lines} onChange={(e) => set(key, v, { lines: e.target.value })} />
                <div className="run-port-row">
                  <label className="file-btn">แนบไฟล์
                    <input type="file" multiple hidden onChange={(e) => { set(key, v, { files: [...v.files, ...Array.from(e.target.files ?? [])] }); e.target.value = ""; }} />
                  </label>
                  {v.files.length > 0 && <span className="small">{v.files.map((f) => f.name).join(", ")} <button className="link" onClick={() => set(key, v, { files: [] })}>ล้าง</button></span>}
                  <span className="grow" />
                  <label className="small">ซองทดสอบ
                    <input type="number" min={0} max={10000} value={v.count} style={{ width: 80, marginLeft: 6 }}
                      onChange={(e) => set(key, v, { count: num(e.target.value, 0, 10000) })} />
                  </label>
                </div>
              </div>
            );
          })}
        </div>

        {aiBoxes > 0 && (
          <div className="rd-sec">
            <div className="rd-head"><span className="rd-num">🤖</span><b>AI ที่ใช้รอบนี้</b>
              <span className="hint">กล่อง AI {fmt(aiBoxes)} กล่อง{team ? ` · ใช้โควตา ${ai.provider === "claude" ? "Claude" : "Codex"} ของคุณ` : ""}</span></div>
            <div className="rd-line">
              <label className="small">ค่าย AI{" "}
                <select value={ai.provider} onChange={(e) => pickAi({ provider: e.target.value, model: "", effort: "" })}>
                  <option value="">ตามที่ตั้งในแต่ละกล่อง</option>
                  {PROVIDERS.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </label>
              <label className="small">โมเดล{" "}
                {ai.provider === "claude" ? (
                  <select value={ai.model} onChange={(e) => pickAi({ model: e.target.value })}>
                    <option value="">ค่าประจำของ Claude Code ในเครื่องที่รัน</option>
                    {CLAUDE_MODELS.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                  </select>
                ) : models && models.models.length > 0 ? (
                  <select value={ai.model} onChange={(e) => pickAi({ model: e.target.value })}>
                    <option value="">ตามที่ตั้งในแต่ละกล่อง{models.default_model ? ` (ค่าประจำ: ${nameOf(models.default_model)})` : ""}</option>
                    {models.models.map((m) => <option key={m.id} value={m.id}>{m.name}{m.id === models.default_model ? " · ค่าประจำ" : ""}</option>)}
                  </select>
                ) : (
                  <input style={{ width: 180 }} placeholder="ว่าง = ตามที่ตั้งในกล่อง" value={ai.model} onChange={(e) => pickAi({ model: e.target.value.trim() })} />
                )}
              </label>
              <label className="small">ความคิดลึก{" "}
                <select value={ai.effort} onChange={(e) => pickAi({ effort: e.target.value })}>
                  {ai.provider === "claude"
                    ? <option value="">ค่าประจำของ Claude Code</option>
                    : <option value="">ตามที่ตั้งในแต่ละกล่อง{models?.default_effort ? ` (ค่าประจำ: ${EFFORT_TH[models.default_effort] ?? models.default_effort})` : ""}</option>}
                  {(ai.provider === "claude" ? CLAUDE_EFFORTS : effortsFor(ai.model)).map((e) => <option key={e} value={e}>{EFFORT_TH[e] ?? e} ({e})</option>)}
                </select>
              </label>
            </div>
            <div className="hint">{ai.provider === "claude"
              ? <>ทุกกล่อง AI ในรอบนี้ใช้ <b>Claude Code</b> แทน Codex (ไม่แก้ที่ตั้งในกล่อง) · งานไปที่เครื่องที่ลง Claude Code ไว้เท่านั้น{team ? " (เครื่องรับงานของคุณต้องมี Claude Code และล็อกอินแล้ว)" : ""} · ใช้โควตา Claude ของเครื่องนั้น · คิดลึกขึ้น = ละเอียดขึ้น แต่ช้าขึ้นและใช้โควตามากขึ้น</>
              : ai.provider || ai.model || ai.effort
              ? "ทุกกล่อง AI ในรอบนี้ใช้ค่านี้ แทนที่ตั้งไว้ในกล่อง (ไม่แก้ที่ตั้งในกล่อง) · คิดลึกขึ้น = ละเอียดขึ้น แต่ช้าขึ้นและใช้โควตามากขึ้น"
              : "แต่ละกล่องใช้ตามที่ตั้งไว้ในกล่อง กล่องที่ไม่ได้ตั้ง ใช้ค่าประจำของ Codex ในเครื่องที่รัน"}</div>
            {ai.provider && !team && !machines.some((w) => w.online && (w.tags ?? []).includes(ai.provider)) && (
              <div className="worker-note warn">ตอนนี้ไม่มีเครื่องที่ลง {ai.provider === "claude" ? "Claude Code" : "Codex"} ออนไลน์อยู่ งานจะรอในคิวจนกว่าจะมี</div>
            )}
          </div>
        )}

        {!team && everyMachine.length > 1 && scopeBoxes.length > 0 && (
          <div className="rd-sec">
            <div className="rd-head"><span className="rd-num">🖥</span><b>กล่องไหนรันเครื่องไหน</b>
              <span className="hint">{boxesPicked ? `เลือกเครื่องไว้ ${fmt(boxesPicked)} กล่อง · กล่องอื่นเครื่องไหนก็ได้` : "ทุกกล่อง: เครื่องไหนก็ได้"}</span>
              {boxesPicked > 0 && <button className="link small" onClick={() => setBoxOn({})}>ล้างทั้งหมด</button>}</div>
            <div className="rd-boxmachines">
              {scopeBoxes.map((n) => (
                <label key={n.id} className="rd-bm small">
                  <span className="rd-bm-name" title={label(n.id)}>{label(n.id)}</span>
                  <select value={boxOn[n.id] ?? ""} onChange={(e) => setBoxOn((b) => ({ ...b, [n.id]: e.target.value }))}>
                    <option value="">เครื่องไหนก็ได้</option>
                    {everyMachine.map((w) => (
                      <option key={w.worker_id} value={w.worker_id}>
                        {w.online ? "● " : "○ "}{isHere(w) ? "เครื่องนี้ (Server)" : w.name}{w.member ? " · เครื่องของน้อง" : ""}{w.online ? "" : " (ปิดอยู่)"}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <div className="hint">เลือกเครื่องให้กล่องไหน งานของกล่องนั้นไปที่เครื่องนั้นเท่านั้น · เครื่องของน้องใช้โควตา Codex / Claude ของน้องคนนั้น
              · กล่องที่ไม่ได้เลือก ใช้เครื่องตาม "ใช้เครื่องไหน" ในตั้งค่าเพิ่ม (เครื่องของหัวหน้า)</div>
            {offPicked.length > 0 && <div className="worker-note warn">
              เครื่องที่เลือกให้ {offPicked.map((n) => label(n.id)).join(", ")} ปิดอยู่ · งานของกล่องนั้นจะรอจนกว่าเครื่องนั้นเปิด</div>}
          </div>
        )}

        <div className="rd-sec">
          <div className="rd-head rd-more" role="button" tabIndex={0} onClick={() => setMoreOpen((o) => !o)}
            onKeyDown={(e) => { if (e.key === "Enter") setMoreOpen((o) => !o); }}>
            <span className="rd-num">3</span><b>ตั้งค่าเพิ่ม</b>
            <span className="hint">{newOn ? `${s.forever ? "วนไปเรื่อยๆ" : `${fmt(s.conc)} ชุดพร้อมกัน × ${fmt(s.rounds)} รอบ`}${stops.length ? ` · หยุดเมื่อ${stops.join(" หรือ ")}` : ""}` : "ของที่คาเข้าครั้งเดียว"}
              {!team && ` · ${used.filter((w) => w.online).length} เครื่อง`}</span>
            <span className="grow" /><span className="muted small">{moreOpen ? "▴ ซ่อน" : "▾ ดู / แก้"}</span>
          </div>
          {moreOpen && <>
            <div className="rd-sub"><b className="small">รันกี่ชุด</b><span className="hint"> 1 ชุด = ของใหม่ในข้อ 2 ไหลผ่านจนจบ 1 ครั้ง (ใช้กับของใหม่เท่านั้น)</span></div>
            <div className="rd-line">
              <label>รันพร้อมกัน <input type="number" min={1} max={10000} value={s.conc} onChange={(e) => change({ conc: num(e.target.value, 1, 10000) })} /> ชุด</label>
              <label>ชุดละ <input type="number" min={1} max={100000} value={s.rounds} disabled={s.forever} onChange={(e) => change({ rounds: num(e.target.value, 1, 100000) })} /> รอบ</label>
              <label className="small"><input type="checkbox" checked={s.forever} onChange={(e) => change({ forever: e.target.checked })} /> วนไปเรื่อยๆ จนถึงเป้าหยุด</label>
            </div>
            <div className="rd-sub"><b className="small">หยุดเมื่อ</b><span className="hint"> ติ๊กได้หลายข้อ อันไหนถึงก่อนหยุดอันนั้น · ไม่ติ๊กเลย = หยุดเมื่อครบทุกชุด</span></div>
            <div className="rd-line"><label><input type="checkbox" checked={s.stOut} onChange={(e) => change({ stOut: e.target.checked })} /> ได้ชิ้นงาน (ผลลัพธ์) ครบ</label>
              <input type="number" min={1} value={s.nOut} onChange={(e) => change({ nOut: num(e.target.value, 1, 1e9) })} /> ชิ้น</div>
            <div className="rd-line"><label><input type="checkbox" checked={s.stTok} onChange={(e) => change({ stTok: e.target.checked })} /> ใช้ token ครบ</label>
              <input type="number" min={1000} step={1000} style={{ width: 120 }} value={s.nTok} onChange={(e) => change({ nTok: num(e.target.value, 1, 1e13) })} /> token</div>
            <div className="rd-line"><label><input type="checkbox" checked={s.stTime} onChange={(e) => change({ stTime: e.target.checked })} /> เวลาผ่านไป</label>
              <input type="number" min={1} value={s.nTime} onChange={(e) => change({ nTime: num(e.target.value, 1, 1e6) })} /> นาที</div>
            <div className="rd-line"><span className="small">ถึงเป้าแล้ว</span>
              <label className="small"><input type="radio" checked={s.how === "finish"} onChange={() => change({ how: "finish" })} /> ทำงานที่กำลังทำอยู่ให้จบ แล้วหยุด</label>
              <label className="small"><input type="radio" checked={s.how === "now"} onChange={() => change({ how: "now" })} /> หยุดทันที <span className="muted">(งานที่ทำค้างเสีย token ไปเปล่า)</span></label>
            </div>
            <div className="hint">ของที่ยังไม่ได้ทำตอนหยุดไม่หาย คาไว้ที่กล่อง ทำต่อได้ทีหลัง</div>
            {team ? (<>
              <div className="rd-sub"><b className="small">รันบนเครื่องของคุณ</b><span className="hint"> ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า</span></div>
              {team.worker ? <div>{team.worker.name} {team.worker.online ? <span className="lv-ok">● ออนไลน์</span>
                : <span className="lv-warning">○ ปิดอยู่ · กดรันแล้วเครื่องรับงานเปิดเอง (ถ้าเบราว์เซอร์ถาม ให้กด "เปิด") · ถ้าไม่ขึ้น: ติดตั้งใหม่ครั้งเดียวที่หน้าแรก หรือเปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" (Mac ต้องเปิดจากไอคอน)</span>}</div>
                : <div className="lv-warning">ยังไม่ได้ติดตั้งเครื่องรับงาน · งานจะรอจนกว่าเครื่องของคุณต่อเข้ามา (หน้าแรก → ต่อเครื่องหัวหน้า → โหลดตัวติดตั้ง)</div>}
            </>) : (<>
              <div className="rd-sub"><b className="small">ใช้เครื่องไหน</b><span className="hint"> กดเพื่อไม่ใช้เครื่องนั้นในรอบนี้</span></div>
              {machines.length === 0 ? <div className="hint">ยังไม่มีเครื่อง งานจะรอในคิวจนกว่าจะมีเครื่องมาหยิบ</div> : (
                <div className="mchips">{machines.filter((w) => w.online).map((w) => (
                  <span key={w.worker_id} className={`mchip${off.has(w.worker_id) ? " off" : ""}`} role="button" tabIndex={0}
                    onClick={() => setOff((o) => { const n = new Set(o); if (n.has(w.worker_id)) n.delete(w.worker_id); else n.add(w.worker_id); return n; })}>
                    <i style={{ background: colorOf(colors, w.worker_id) }} />{w.name} · {w.slots} ช่อง{w.paused ? " (พักอยู่)" : ""}
                  </span>
                ))}
                {machines.some((w) => !w.online) && <span className="hint">· ออฟไลน์อยู่ {machines.filter((w) => !w.online).length} เครื่อง ต่อเข้ามาเมื่อไรก็ช่วยรันได้</span>}</div>
              )}
            </>)}
          </>}
        </div>

        <div className={`rd-summary${problems.length ? " bad" : ""}`}>{problems.length ? <>⚠ {problems.join(" · ")}</> : summary}</div>
        {slots === 0 && !team && <div className="worker-note warn">ยังไม่มีเครื่องที่เลือกออนไลน์ งานจะรอในคิว
          {!workers?.local.running && <button className="link" onClick={onStartLocalWorker}>เปิด Worker บนเครื่องนี้</button>}</div>}
        {error && <div className="form-error">{error}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" disabled={busy || problems.length > 0} onClick={submit}>
            {busy ? "กำลังเริ่ม…" : !newOn ? `▶ ทำของที่คา ${fmt(single ? firstReady : stockAll)} ชิ้น` : s.forever ? "▶ รันวนไปเรื่อยๆ" : `▶ รัน ${fmt(total)} ชุด`}</button>
        </div>
      </div>
    </div>
  );
}
