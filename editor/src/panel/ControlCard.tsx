import { memo } from "react";
import type { Control } from "../types";
import Knob from "./Knob";
import { TYPE_LABEL, knownType } from "./model";

type Props = {
  c: Control; value: unknown; changed: boolean; problem?: string; locked: boolean;
  onChange: (id: string, v: unknown) => void; onReset: (id: string) => void;
  onEdit: (id: string) => void; onDelete: (id: string) => void;
};

/** One control on the panel. memo: turning one knob redraws that card only (section 7, method 4). */
function ControlCard({ c, value, changed, problem, locked, onChange, onReset, onEdit, onDelete }: Props) {
  const set = (v: unknown) => onChange(c.id, v);
  const opts = c.options ?? [];
  let body: React.ReactNode = null;
  let note = "";
  switch (c.type) {
    case "switch": {
      const on = value === true;
      note = (on ? c.on?.text : c.off?.text) ?? "";
      body = (
        <button className={`toggle${on ? " on" : ""}`} disabled={locked} onClick={() => set(!on)}>
          <span className="toggle-dot" />{on ? "เปิด" : "ปิด"}
        </button>
      );
      break;
    }
    case "steps": {
      const i = Math.max(0, opts.findIndex((o) => o.label === value));
      note = opts[i]?.text ?? "";
      body = (
        <div className="knob-row">
          <Knob value={i} min={0} max={opts.length - 1} disabled={locked} onChange={(k) => set(opts[k].label)} />
          <b className="knob-value">{opts[i]?.label}</b>
        </div>
      );
      break;
    }
    case "number": {
      const v = typeof value === "number" ? value : Number(c.default ?? c.min ?? 0);
      note = (c.text ?? "").replace("{ค่า}", String(v));
      body = (
        <div className="knob-row">
          <Knob value={v} min={c.min ?? 0} max={c.max ?? 100} step={c.step ?? 1} disabled={locked} onChange={set} />
          <input className="num" type="number" value={v} min={c.min} max={c.max} step={c.step ?? 1} disabled={locked}
            onChange={(e) => { const n = Number(e.target.value); if (!Number.isNaN(n)) set(n); }} />
          {c.unit && <span className="muted">{c.unit}</span>}
        </div>
      );
      break;
    }
    case "chance": {
      const v = typeof value === "number" ? value : Number(c.default ?? 0);
      note = `ติด: ${c.hit?.text || "—"} · ไม่ติด: ${c.miss?.text || "(ไม่ใส่อะไร)"}`;
      body = (
        <div className="knob-row">
          <Knob value={v} min={0} max={100} disabled={locked} onChange={set} title="โอกาสติด ทอยใหม่ทุกงาน" />
          <b className="knob-value">{v}%</b><span className="muted small">ทอยทุกงาน</span>
        </div>
      );
      break;
    }
    case "weighted": {
      const w = (value ?? {}) as Record<string, number>;
      const sum = opts.reduce((a, o) => a + (w[o.label] ?? 0), 0) || 1;
      body = (
        <div className="weights">
          {opts.map((o) => (
            <label key={o.label} title={o.text}>
              <span>{o.label}</span>
              <input type="number" min={0} value={w[o.label] ?? 0} disabled={locked}
                onChange={(e) => set({ ...w, [o.label]: Math.max(0, Number(e.target.value) || 0) })} />
              <span className="muted">{Math.round(((w[o.label] ?? 0) / sum) * 100)}%</span>
            </label>
          ))}
        </div>
      );
      break;
    }
    case "select":
      note = opts.find((o) => o.label === value)?.text ?? "";
      body = (
        <select value={String(value ?? "")} disabled={locked} onChange={(e) => set(e.target.value)}>
          {opts.map((o) => <option key={o.label} value={o.label}>{o.label}</option>)}
        </select>
      );
      break;
    case "multi": {
      const on = new Set((value as string[] | undefined) ?? []);
      body = (
        <div className="chips">
          {opts.map((o) => (
            <button key={o.label} title={o.text} className={`chip${on.has(o.label) ? " on" : ""}`} disabled={locked}
              onClick={() => { const n = new Set(on); if (n.has(o.label)) n.delete(o.label); else n.add(o.label); set(opts.map((x) => x.label).filter((x) => n.has(x))); }}>
              {o.label}
            </button>
          ))}
        </div>
      );
      break;
    }
    case "text":
      note = String(value ?? "").trim() ? (c.text ?? "").replace("{ค่า}", String(value)) : "(ว่าง = ไม่ใส่อะไร)";
      body = <input className="text-in" value={String(value ?? "")} disabled={locked} placeholder="พิมพ์ที่นี่" onChange={(e) => set(e.target.value)} />;
      break;
  }
  const where = c.place?.replace != null ? `แทน "${c.place.replace}"` : c.place?.under != null ? `ใต้หัวข้อ ${c.place.under}` : "ท้ายไฟล์";
  return (
    <div className={`ctl${changed ? " changed" : ""}${problem ? " bad" : ""}`}>
      <div className="ctl-head">
        <span className={`lamp-dot${changed ? " lit" : ""}`} title={changed ? "ไม่ใช่ค่าเริ่มต้น" : "ค่าเริ่มต้น"} />
        <span className="ctl-name" title={`${c.name}${c.help ? `\n${c.help}` : ""}`}>{c.name}</span>
        <span className="ctl-tools">
          {changed && !locked && <button className="icon-btn" title="คืนค่าเริ่มต้นของปุ่มนี้" onClick={() => onReset(c.id)}>↺</button>}
          {!locked && <button className="icon-btn" title="แก้ปุ่ม" onClick={() => onEdit(c.id)}>✎</button>}
          {!locked && <button className="icon-btn" title="ลบปุ่ม" onClick={() => onDelete(c.id)}>✕</button>}
        </span>
      </div>
      <div className="ctl-body">{knownType(c.type) ? body : <span className="muted">ชนิดที่ยังไม่รองรับ: {c.type}</span>}</div>
      <div className="ctl-foot" title={problem ?? note}>
        {problem ? <span className="lv-error">⚠ {problem}</span> : <span className="muted">{note || (knownType(c.type) ? TYPE_LABEL[c.type] : "")}</span>}
      </div>
      <div className="ctl-where muted" title={where}>{where}</div>
    </div>
  );
}

export default memo(ControlCard);
