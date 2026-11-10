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
  const where = team ? (chosen.length > 1 ? "บนเครื่องของคุณ ทุกโรงงานในรอบนี้" : "บนเครื่องของคุณ") : `ใช้ ${used.filter((w) => w.online).length} เครื่อง ${fmt(slots)} ช่องงาน`;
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
                : <span className="lv-warning">○ ปิดอยู่ · งานจะรอจนกว่าคุณเปิดเครื่องรับงาน (ไอคอน "เปิดเครื่องรับงาน ANVIL")</span>}</div>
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
