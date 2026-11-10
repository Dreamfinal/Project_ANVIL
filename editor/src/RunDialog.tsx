import { useMemo, useState } from "react";
import type { RunPreset, RunSettings, SavedRun, WorkersState } from "./api";
import { colorOf } from "./machines";
import type { AnvilNode } from "./types";

export type PortInput = { box: string; port: string; lines: string; files: File[]; count: number };

type Props = {
  entries: string[];
  entryPorts?: string[];
  nodes: AnvilNode[];
  workers: WorkersState | null;
  colors: Record<string, string>;
  busy: boolean;
  presets: RunPreset[];
  onSavePreset: (name: string, s: SavedRun) => void;
  onDeletePreset: (id: string) => void;
  onStart: (inputs: PortInput[], settings: RunSettings) => void;
  onStartLocalWorker: () => void;
  onClose: () => void;
  /** phase 7 10C: pieces other factories sent while this one was not running, per inbox (receive gate) */
  inboxWaiting?: Record<string, number>;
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

export default function RunDialog({ entries, entryPorts, nodes, workers, colors, busy, presets, onSavePreset, onDeletePreset, onStart, onStartLocalWorker, onClose, inboxWaiting = {}, team }: Props) {
  const inboxes = nodes.flatMap((n) => (n.type === "gate" && n.data.gtype === "receive" ? [{ id: n.id, label: n.data.label, n: inboxWaiting[n.id] ?? 0 }] : []));
  const waitingAll = inboxes.reduce((a, x) => a + x.n, 0);
  const [takeInbox, setTakeInbox] = useState(true);
  const fromInbox = takeInbox && waitingAll > 0;
  const order = useMemo(() => boxesInOrder(nodes), [nodes]);
  const label = (id: string) => { const n = nodes.find((m) => m.id === id); return n && n.type === "box" ? n.data.label : id; };
  const [s, setS] = useState<SavedRun>(DEFAULT_RUN);
  const [presetId, setPresetId] = useState("");
  const [part, setPart] = useState(false); // "รันเฉพาะบางกล่อง"
  const [naming, setNaming] = useState<string | null>(null);
  // a team member's machine only takes runs that member starts (phase 7 item 2): not offered here
  const machines = (workers?.workers ?? []).filter((w) => w.approved && !w.member);
  const [off, setOff] = useState<Set<string>>(new Set()); // machines not used this time
  const [vals, setVals] = useState<Record<string, PortInput>>({});
  const [error, setError] = useState<string | null>(null);

  const from = part ? (s.from ?? entries[0] ?? order[0]?.id) : undefined;
  const to = part ? (s.to ?? order[order.length - 1]?.id) : undefined;
  const startBoxes = part && from ? [from] : entries;
  const ports = startBoxes.flatMap((bid) => {
    const n = nodes.find((m) => m.id === bid);
    // a start box that also gets pieces sent back on another port: only its ports with no pipe take new pieces
    const open = (pid: string) => part || !entryPorts || entryPorts.includes(`${bid}:${pid}`);
    return n && n.type === "box" ? n.data.inputs.filter((p) => open(p.id)).map((p) => ({ box: bid, boxLabel: n.data.label, port: p.id, portName: p.name })) : [];
  });
  const valOf = (key: string, i: number, box: string, port: string): PortInput =>
    vals[key] ?? { box, port, lines: "", files: [], count: i === 0 ? s.perSet : 0 };
  const set = (key: string, cur: PortInput, patch: Partial<PortInput>) => { setError(null); setPresetId(""); setVals((v) => ({ ...v, [key]: { ...cur, ...patch } })); };
  const change = (patch: Partial<SavedRun>) => { setError(null); setPresetId(""); setS((x) => ({ ...x, ...patch })); };
  const packetsOf = (v: PortInput) => v.lines.split("\n").filter((l) => l.trim()).length + v.files.length + (v.count || 0);
  const current = ports.map((p, i) => valOf(`${p.box}:${p.port}`, i, p.box, p.port));
  const perSet = current.reduce((a, v) => a + packetsOf(v), 0);
  const total = s.forever ? Infinity : s.conc * s.rounds;
  const fi = from ? order.findIndex((n) => n.id === from) : 0;
  const ti = to ? order.findIndex((n) => n.id === to) : order.length - 1;
  const used = machines.filter((w) => !off.has(w.worker_id));
  const slots = used.filter((w) => w.online && !w.paused).reduce((a, w) => a + w.slots, 0);

  const problems: string[] = [];
  // only what waits in the inboxes: one plain run, no sets
  const onlyInbox = fromInbox && perSet === 0 && !part;
  if (ports.length === 0 && !onlyInbox) problems.push(part ? "กล่องแรกของช่วงไม่มีพอร์ตรับ"
    : inboxes.length ? "ผังนี้เริ่มจากช่องรับของโรงงานอื่น แต่ยังไม่มีของรออยู่ (ตั้งที่ช่องรับให้เริ่มรันเองเมื่อมีของเข้าได้)"
    : "ผังนี้ไม่มีกล่องเริ่มต้น (กล่องที่ไม่มีท่อเข้า)");
  if (perSet === 0 && ports.length > 0 && !onlyInbox) problems.push("ใส่ของอย่างน้อย 1 ซองต่อชุด");
  if (part && fromInbox) problems.push("ของที่รออยู่เข้าทางช่องรับ ใช้กับ \"รันเฉพาะบางกล่อง\" ไม่ได้ เอาติ๊ก \"เอาของที่รออยู่\" ออกก่อน");
  if (part && fi > ti) problems.push("กล่องสุดท้ายต้องอยู่หลังกล่องแรก");
  if (s.forever && !s.stOut && !s.stTok && !s.stTime) problems.push("วนไปเรื่อยๆ ต้องติ๊กเป้าหยุดอย่างน้อย 1 ข้อ ไม่อย่างนั้นจะไม่หยุดเลย");
  if (machines.length > 0 && used.length === 0) problems.push("ต้องเลือกเครื่องอย่างน้อย 1 เครื่อง");
  if (Number.isFinite(total) && total * perSet > 1_000_000) problems.push("รวมแล้วเกิน 1,000,000 ซอง");

  const stops = [s.stOut && `ได้ชิ้นงานครบ ${fmt(s.nOut)} ชิ้น`, s.stTok && `ใช้ token ครบ ${tok(s.nTok)}`, s.stTime && `ผ่านไป ${fmt(s.nTime)} นาที`].filter(Boolean) as string[];
  const range = part && from && to ? `เฉพาะ ${label(from)} → ${label(to)}` : "ทั้งผัง";
  const summary = <>รัน{range} <b>พร้อมกัน {fmt(s.conc)} ชุด</b>{s.forever ? <> <b>วนไปเรื่อยๆ</b></> : <> <b>ชุดละ {fmt(s.rounds)} รอบ</b> (รวม {fmt(total)} ชุด)</>}
    {" "}ชุดละ {fmt(perSet)} ซอง · {stops.length ? <><b>หยุดเมื่อ</b>{stops.join(" หรือ ")}{stops.length > 1 ? " (อันไหนถึงก่อน)" : ""} แล้ว{s.how === "now" ? "หยุดทันที" : "ทำงานที่ค้างให้จบ"}</> : "หยุดเมื่อครบทุกชุด"}
    {" "}· {team ? "บนเครื่องของคุณ" : <>ใช้ {used.filter((w) => w.online).length} เครื่อง {fmt(slots)} ช่องงาน</>}</>;

  const usePreset = (id: string) => {
    setPresetId(id);
    const p = presets.find((x) => x.id === id);
    if (!p) return;
    setS({ ...DEFAULT_RUN, ...p.settings });
    setPart(!!(p.settings.from && p.settings.to));
    setVals({});
  };
  const saved = (): SavedRun => ({ ...s, perSet, ...(part && from && to ? { from, to } : { from: undefined, to: undefined }) });
  const submit = () => {
    if (problems.length) { setError(problems[0]); return; }
    const workersList = off.size ? used.map((w) => w.worker_id) : undefined;
    if (onlyInbox) { onStart([], { inbox: true, ...(workersList ? { workers: workersList } : {}) }); return; }
    onStart(current.filter((v) => packetsOf(v) > 0), { ...toSettings(saved(), workersList), ...(fromInbox ? { inbox: true } : {}) });
  };
  const num = (v: string, lo: number, hi: number) => Math.max(lo, Math.min(hi, parseInt(v, 10) || 0));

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

        {inboxes.length > 0 && (
          <div className="rd-sec rd-inbox">
            <div className="rd-head"><span className="rd-num">📥</span><b>ของที่โรงงานอื่นส่งมา</b>
              <span className="hint">{waitingAll ? inboxes.filter((x) => x.n).map((x) => `${x.label} ${fmt(x.n)} ชิ้น`).join(" · ") : "ยังไม่มีของรออยู่"}</span></div>
            {waitingAll > 0 && <div className="rd-line"><label className="small"><input type="checkbox" checked={takeInbox} onChange={(e) => setTakeInbox(e.target.checked)} />
              {" "}เอาของที่รออยู่ {fmt(waitingAll)} ชิ้นเข้ารอบนี้ (เข้าครั้งเดียว ไม่ซ้ำทุกชุด)</label></div>}
            <div className="hint">ระหว่างรอบนี้รันอยู่ ของที่โรงงานอื่นส่งมาใหม่เข้ารอบนี้ทันที</div>
          </div>
        )}

        <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">1</span><b>ใส่ของ</b><span className="hint">1 บรรทัด / 1 ไฟล์ / 1 ซองทดสอบ = 1 เรื่องที่ไหลไปตามท่อ · ทุกชุดได้ของชุดนี้เหมือนกัน</span></div>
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
          <div className="rd-head"><span className="rd-num">2</span><b>รันกี่ชุด</b><span className="hint">1 ชุด = ของในข้อ 1 ไหลผ่านผังจนจบ 1 ครั้ง</span></div>
          <div className="rd-line">
            <label>รันพร้อมกัน <input type="number" min={1} max={10000} value={s.conc} onChange={(e) => change({ conc: num(e.target.value, 1, 10000) })} /> ชุด</label>
            <label>ชุดละ <input type="number" min={1} max={100000} value={s.rounds} disabled={s.forever} onChange={(e) => change({ rounds: num(e.target.value, 1, 100000) })} /> รอบ</label>
            <label className="small"><input type="checkbox" checked={s.forever} onChange={(e) => change({ forever: e.target.checked })} /> วนไปเรื่อยๆ จนถึงเป้าหยุดในข้อ 4</label>
          </div>
          <div className="hint">{s.forever ? `รันพร้อมกัน ${fmt(s.conc)} ชุดตลอด ชุดไหนจบก็เริ่มชุดใหม่แทน`
            : <>รวม <b>{fmt(total)}</b> ชุด ({fmt(total * perSet)} ซอง) · ทำพร้อมกันทีละ {fmt(s.conc)} ชุด ชุดไหนจบก็เริ่มรอบถัดไป</>}</div>
        </div>

        <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">3</span><b>รันกล่องไหนบ้าง</b>
            <label className="small"><input type="checkbox" checked={part} onChange={(e) => { setPart(e.target.checked); setPresetId(""); setVals({}); }} /> รันเฉพาะบางกล่อง</label></div>
          {part ? <>
            <div className="rd-line">
              <label>ตั้งแต่ <select value={from} onChange={(e) => { change({ from: e.target.value }); setVals({}); }}>
                {order.map((n) => <option key={n.id} value={n.id}>{n.type === "box" ? n.data.label : n.id}</option>)}</select></label>
              <label>ถึง <select value={to} onChange={(e) => change({ to: e.target.value })}>
                {order.map((n) => <option key={n.id} value={n.id}>{n.type === "box" ? n.data.label : n.id}</option>)}</select></label>
            </div>
            <div className="rd-strip">{order.map((n, i) => <span key={n.id} className={i >= fi && i <= ti ? "in" : ""}>{n.type === "box" ? n.data.label : n.id}</span>)}</div>
            <div className="hint">กล่องนอกช่วงไม่รันรอบนี้ · ของที่ออกจากกล่องสุดท้ายในช่วงนับเป็นผลลัพธ์</div>
          </> : <div className="hint">ทั้งผัง (ติ๊กเพื่อเลือกตั้งแต่กล่องไหนถึงกล่องไหน)</div>}
        </div>

        <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">4</span><b>หยุดเมื่อ</b><span className="hint">ติ๊กได้หลายข้อ อันไหนถึงก่อนหยุดอันนั้น · ไม่ติ๊กเลย = หยุดเมื่อครบทุกชุด</span></div>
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
          <div className="hint">ของที่ยังไม่ได้ทำตอนหยุดไม่หาย เก็บไว้ กด "รันต่อ" ได้ทีหลัง</div>
        </div>

        {team ? (
          <div className="rd-sec">
            <div className="rd-head"><span className="rd-num">5</span><b>รันบนเครื่องของคุณ</b><span className="hint">ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า</span></div>
            {team.worker ? <div>{team.worker.name} {team.worker.online ? <span className="lv-ok">● ออนไลน์</span>
              : <span className="lv-warning">○ ปิดอยู่ · งานจะรอจนกว่าคุณเปิดเครื่องรับงาน (ไอคอน "เปิดเครื่องรับงาน ANVIL")</span>}</div>
              : <div className="lv-warning">ยังไม่ได้ติดตั้งเครื่องรับงาน · งานจะรอจนกว่าเครื่องของคุณต่อเข้ามา (หน้าแรก → ต่อเครื่องหัวหน้า → โหลดตัวติดตั้ง)</div>}
            <div className="hint">งานรอบนี้ไม่ไปเครื่องอื่น ทั้งของหัวหน้าและของเพื่อน</div>
          </div>
        ) : <div className="rd-sec">
          <div className="rd-head"><span className="rd-num">5</span><b>ใช้เครื่องไหน</b><span className="hint">กดเพื่อไม่ใช้เครื่องนั้นในรอบนี้</span></div>
          {machines.length === 0 ? <div className="hint">ยังไม่มีเครื่อง งานจะรอในคิวจนกว่าจะมีเครื่องมาหยิบ</div> : (
            <div className="mchips">{machines.filter((w) => w.online).map((w) => (
              <span key={w.worker_id} className={`mchip${off.has(w.worker_id) ? " off" : ""}`} role="button" tabIndex={0}
                onClick={() => setOff((o) => { const n = new Set(o); if (n.has(w.worker_id)) n.delete(w.worker_id); else n.add(w.worker_id); return n; })}>
                <i style={{ background: colorOf(colors, w.worker_id) }} />{w.name} · {w.slots} ช่อง{w.paused ? " (พักอยู่)" : ""}
              </span>
            ))}
            {machines.some((w) => !w.online) && <span className="hint">· ออฟไลน์อยู่ {machines.filter((w) => !w.online).length} เครื่อง ต่อเข้ามาเมื่อไรก็ช่วยรันได้</span>}</div>
          )}
        </div>}

        <div className={`rd-summary${problems.length ? " bad" : ""}`}>{problems.length ? <>⚠ {problems.join(" · ")}</>
          : onlyInbox ? <>รันของที่รออยู่ <b>{fmt(waitingAll)} ชิ้น</b> 1 รอบ (ข้อ 2 และ 4 ไม่ใช้) · ใช้ {used.filter((w) => w.online).length} เครื่อง {fmt(slots)} ช่องงาน</>
          : <>{summary}{fromInbox && <> · บวกของที่รออยู่ {fmt(waitingAll)} ชิ้น</>}</>}</div>
        {slots === 0 && !team && <div className="worker-note warn">ยังไม่มีเครื่องที่เลือกออนไลน์ งานจะรอในคิว
          {!workers?.local.running && <button className="link" onClick={onStartLocalWorker}>เปิด Worker บนเครื่องนี้</button>}</div>}
        {error && <div className="form-error">{error}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" disabled={busy || problems.length > 0} onClick={submit}>
            {busy ? "กำลังเริ่ม…" : onlyInbox ? `▶ รันของที่รออยู่ ${fmt(waitingAll)} ชิ้น` : s.forever ? "▶ รันวนไปเรื่อยๆ" : `▶ รัน ${fmt(total)} ชุด`}</button>
        </div>
      </div>
    </div>
  );
}
