import { useState } from "react";
import type { WorkersState } from "./api";
import type { AnvilNode } from "./types";

export type PortInput = { box: string; port: string; lines: string; files: File[]; count: number };

type Props = {
  entries: string[];
  nodes: AnvilNode[];
  workers: WorkersState | null;
  busy: boolean;
  onStart: (inputs: PortInput[]) => void;
  onStartLocalWorker: () => void;
  onClose: () => void;
};

export default function RunDialog({ entries, nodes, workers, busy, onStart, onStartLocalWorker, onClose }: Props) {
  const ports = entries.flatMap((bid) => {
    const n = nodes.find((m) => m.id === bid);
    return n && n.type === "box" ? n.data.inputs.map((p) => ({ box: bid, boxLabel: n.data.label, port: p.id, portName: p.name })) : [];
  });
  const [vals, setVals] = useState<Record<string, PortInput>>(() =>
    Object.fromEntries(ports.map((p, i) => [`${p.box}:${p.port}`, { box: p.box, port: p.port, lines: "", files: [], count: i === 0 ? 1 : 0 }])));
  const [error, setError] = useState<string | null>(null);

  const set = (key: string, patch: Partial<PortInput>) => { setError(null); setVals((v) => ({ ...v, [key]: { ...v[key], ...patch } })); };
  const packetsOf = (v: PortInput) => v.lines.split("\n").filter((l) => l.trim()).length + v.files.length + (v.count || 0);
  const total = Object.values(vals).reduce((a, v) => a + packetsOf(v), 0);
  const online = (workers?.workers ?? []).filter((w) => w.online);
  const slots = online.reduce((a, w) => a + w.slots, 0);

  const submit = () => {
    if (ports.length === 0) { setError("ผังนี้ไม่มีกล่องเริ่มต้น (กล่องที่ไม่มีท่อเข้า)"); return; }
    if (total === 0) { setError("ใส่ของอย่างน้อย 1 ซองก่อนรัน"); return; }
    if (total > 10000) { setError("ใส่ได้ไม่เกิน 10,000 ซองต่อรอบ"); return; }
    onStart(Object.values(vals).filter((v) => packetsOf(v) > 0));
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <h3>รันผังนี้</h3>
        <p className="muted small">ใส่ของเข้ากล่องเริ่มต้น หนึ่งบรรทัด หนึ่งไฟล์ หรือหนึ่งซองทดสอบ = หนึ่งเรื่องที่จะไหลไปตามท่อ</p>

        {ports.map((p) => {
          const key = `${p.box}:${p.port}`;
          const v = vals[key];
          return (
            <div key={key} className="run-port">
              <div className="run-port-head"><b>{p.boxLabel}</b> <span className="muted">· พอร์ต {p.portName}</span>
                <span className="grow" /><span className="muted small">{packetsOf(v)} ซอง</span></div>
              <textarea rows={3} placeholder="พิมพ์ข้อความ หนึ่งบรรทัดต่อหนึ่งซอง" value={v.lines}
                onChange={(e) => set(key, { lines: e.target.value })} />
              <div className="run-port-row">
                <label className="file-btn">แนบไฟล์
                  <input type="file" multiple hidden onChange={(e) => { set(key, { files: [...v.files, ...Array.from(e.target.files ?? [])] }); e.target.value = ""; }} />
                </label>
                {v.files.length > 0 && <span className="small">{v.files.map((f) => f.name).join(", ")} <button className="link" onClick={() => set(key, { files: [] })}>ล้าง</button></span>}
                <span className="grow" />
                <label className="small">ซองทดสอบ
                  <input type="number" min={0} max={10000} value={v.count} style={{ width: 80, marginLeft: 6 }}
                    onChange={(e) => set(key, { count: Math.max(0, Math.min(10000, parseInt(e.target.value, 10) || 0)) })} />
                </label>
              </div>
            </div>
          );
        })}

        <div className={`worker-note ${online.length ? "ok" : "warn"}`}>
          {online.length
            ? <>มี Worker ออนไลน์ {online.length} เครื่อง รวม {slots} ช่องงาน</>
            : <>ยังไม่มี Worker เปิดอยู่ งานจะรอในคิวจนกว่าจะมีเครื่องมาหยิบ
                {!workers?.local.running && <button className="link" onClick={onStartLocalWorker}>เปิด Worker บนเครื่องนี้</button>}</>}
        </div>
        {error && <div className="form-error">{error}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" disabled={busy} onClick={submit}>{busy ? "กำลังเริ่ม…" : `▶ รัน ${total} ซอง`}</button>
        </div>
      </div>
    </div>
  );
}
