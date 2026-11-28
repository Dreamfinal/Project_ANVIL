import { memo, useRef } from "react";
import type { Control } from "../types";
import { TYPE_LABEL, hasExamples, isRandom, knownType, sayOf, shares } from "./model";

type Props = {
  c: Control; value: unknown; changed: boolean; problem?: string; locked: boolean; selected: boolean;
  /** switched off in the card's corner: nothing goes into AGENTS.md */
  off: boolean; onToggleOff: (id: string) => void;
  onChange: (id: string, v: unknown) => void; onReset: (id: string) => void;
  onEdit: (id: string) => void; onDelete: (id: string) => void; onSelect: (id: string) => void;
};

const COLORS = ["#2f6fdb", "#d0602a", "#6a4fc9", "#2e7d4f", "#b07812", "#c23b30", "#3a8f9a", "#8a8880"];
/** options short enough to show as a row of buttons instead of a list */
const fitsRow = (labels: string[]) => labels.length <= 5 && labels.join("").length <= 22;

/** A weighted control: one bar split by share; drag a divider (or focus it and press ← →) to move share
 *  between the two options beside it. The values become whole percents once moved. */
function WeightBar({ c, value, locked, set }: { c: Control; value: Record<string, number>; locked: boolean; set: (v: unknown) => void }) {
  const bar = useRef<HTMLDivElement>(null);
  const opts = c.options ?? [];
  const pct = shares(c, value);
  // whole percents that add up to exactly 100, so a divider moves in 1% steps
  const whole = () => {
    const p = pct.map(([, n]) => n);
    const diff = 100 - p.reduce((a, b) => a + b, 0);
    if (diff && p.length) { const i = p.indexOf(Math.max(...p)); p[i] += diff; }
    return p;
  };
  const moveTo = (k: number, at: (p: number[]) => number) => {
    const p = whole();
    const before = p.slice(0, k).reduce((a, b) => a + b, 0);
    const pair = p[k] + p[k + 1];
    const left = Math.max(0, Math.min(pair, Math.round(at(p) - before)));
    p[k] = left; p[k + 1] = pair - left;
    set(Object.fromEntries(opts.map((o, i) => [o.label, p[i]])));
  };
  let acc = 0;
  return (
    <>
      <div className="wbar" ref={bar}>
        {pct.map(([label, n], i) => (
          <div key={label} className="wseg" style={{ width: `${n}%`, background: COLORS[i % COLORS.length] }} title={`${label} ${n}%`}>
            {n >= 14 ? `${n}%` : ""}
          </div>
        ))}
        {!locked && pct.slice(0, -1).map(([label, n], k) => {
          acc += n;
          return (
            <div key={label} className="whandle" style={{ left: `${acc}%` }} tabIndex={0} role="slider" aria-valuenow={n}
              title="ลากเพื่อแบ่งสัดส่วน (หรือกด ← →)"
              onKeyDown={(e) => {
                const d = e.key === "ArrowLeft" ? -1 : e.key === "ArrowRight" ? 1 : 0;
                if (d) { e.preventDefault(); moveTo(k, (p) => p.slice(0, k + 1).reduce((a, b) => a + b, 0) + d); }
              }}
              onPointerDown={(e) => {
                e.preventDefault(); e.stopPropagation();
                const el = e.currentTarget; el.setPointerCapture(e.pointerId);
                const box = bar.current!.getBoundingClientRect();
                el.onpointermove = (ev) => moveTo(k, () => ((ev.clientX - box.left) / box.width) * 100);
                el.onpointerup = () => { el.onpointermove = null; };
              }} />
          );
        })}
      </div>
      <div className="wlegend">
        {pct.map(([label, n], i) => (
          <span key={label} title={opts[i]?.text}><i style={{ background: COLORS[i % COLORS.length] }} />{label} <b>{n}%</b></span>
        ))}
      </div>
    </>
  );
}

/** One control on the panel, drawn like a box on the flow: a white card with a coloured strip on the left
 *  (grey = default, blue = changed, gold dashed = rolled on every job, red = cannot be used).
 *  memo: turning one control redraws that card only (section 7, method 4). */
/** The part of a control that is turned: a switch, a slider, buttons… (the card here and the tuning screen's strip,
 *  phase 7 item 204, draw the same thing) */
export function ControlBody({ c, value, locked, set }: { c: Control; value: unknown; locked: boolean; set: (v: unknown) => void }) {
  const opts = c.options ?? [];
  const labels = opts.map((o) => o.label);
  let body: React.ReactNode = null;
  switch (c.type) {
    case "switch": {
      const on = value === true;
      body = (
        <button className={`sw${on ? " on" : ""}`} disabled={locked} onClick={() => set(!on)}>
          <span className="sw-track" /><span className="sw-text">{on ? "เปิด" : "ปิด"}</span>
        </button>
      );
      break;
    }
    case "select":
      body = fitsRow(labels) ? (
        <div className="seg ps-seg">
          {labels.map((l) => <button key={l} className={l === value ? "on" : ""} disabled={locked} title={opts.find((o) => o.label === l)?.text} onClick={() => set(l)}>{l}</button>)}
        </div>
      ) : (
        <select value={String(value ?? "")} disabled={locked} onChange={(e) => set(e.target.value)}>
          {labels.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
      );
      break;
    case "steps": {
      const i = Math.max(0, labels.indexOf(String(value)));
      body = (
        <>
          <input type="range" min={0} max={Math.max(0, labels.length - 1)} step={1} value={i} disabled={locked}
            onChange={(e) => set(labels[Number(e.target.value)])} />
          {labels.length <= 5 ? (
            <div className="ticks">
              {labels.map((l, k) => <span key={l} className={k === i ? "on" : ""} onClick={() => !locked && set(l)}>{l}</span>)}
            </div>
          ) : (
            <div className="ticks"><span>{labels[0]}</span><span className="on">{labels[i]}</span><span>{labels[labels.length - 1]}</span></div>
          )}
        </>
      );
      break;
    }
    case "number": {
      const min = c.min ?? 0, max = c.max ?? 100, step = c.step ?? 1;
      const v = typeof value === "number" ? value : Number(c.default ?? min);
      body = (
        <>
          <div className="num-row">
            <input className="num" type="number" value={v} min={min} max={max} step={step} disabled={locked}
              onChange={(e) => { const n = Number(e.target.value); if (e.target.value !== "" && !Number.isNaN(n)) set(n); }} />
            {c.unit && <span className="muted">{c.unit}</span>}
            <span className="grow" />
            <span className="small muted">{min}–{max}</span>
          </div>
          <input type="range" min={min} max={max} step={step} value={v} disabled={locked} onChange={(e) => set(Number(e.target.value))} />
        </>
      );
      break;
    }
    case "chance": {
      const v = typeof value === "number" ? value : Number(c.default ?? 0);
      body = (
        <>
          <div className="chance-row">
            <span className="chance-big">🎲 {v}%</span>
            <span className="small muted">{v <= 0 ? "ไม่ติดเลย" : v >= 100 ? "ติดทุกงาน" : `ติดราว ${v} ใน 100 งาน`}</span>
          </div>
          <input className="rnd-range" type="range" min={0} max={100} step={1} value={v} disabled={locked} onChange={(e) => set(Number(e.target.value))} />
        </>
      );
      break;
    }
    case "weighted":
      body = <WeightBar c={c} value={(value ?? {}) as Record<string, number>} locked={locked} set={set} />;
      break;
    case "multi": {
      const on = new Set((value as string[] | undefined) ?? []);
      body = (
        <div className="chips">
          {opts.map((o) => (
            <button key={o.label} title={o.text} className={`chip${on.has(o.label) ? " on" : ""}`} disabled={locked}
              onClick={() => { const n = new Set(on); if (n.has(o.label)) n.delete(o.label); else n.add(o.label); set(labels.filter((x) => n.has(x))); }}>
              {o.label}
            </button>
          ))}
        </div>
      );
      break;
    }
    case "text":
      body = <input className="text-in" value={String(value ?? "")} disabled={locked}
        placeholder={c.place?.replace != null ? "ว่างไว้ = ใช้ข้อความเดิม" : "พิมพ์ได้ (ว่างไว้ = ไม่ใส่)"} onChange={(e) => set(e.target.value)} />;
      break;
  }
  return <>{body}</>;
}

function ControlCard({ c, value, changed, problem, locked: lockedAll, selected, off, onToggleOff, onChange, onReset, onEdit, onDelete, onSelect }: Props) {
  // a card switched off cannot be turned until it is switched on again (so nobody thinks the turn does something)
  const locked = lockedAll || off;
  const set = (v: unknown) => onChange(c.id, v);
  const body = <ControlBody c={c} value={value} locked={locked} set={set} />;
  const known = knownType(c.type);
  const random = isRandom(c);
  const say = known ? sayOf(c, value) : "";
  // the card's last line is for the owner: what this control does (its help, e.g. "เปิด = … · ปิด = …");
  // the instruction the Agent gets stays in the side bar ("ข้อความที่ Agent จะได้รับ") and in the tooltip
  const tip = c.help?.trim();
  return (
    <div className={`ps-card${random ? " random" : ""}${changed ? " changed" : ""}${problem ? " bad" : ""}${selected ? " selected" : ""}${off ? " is-off" : ""}`}
      onClick={() => onSelect(c.id)}
      onDoubleClick={(e) => { if (!locked && changed && (e.target as HTMLElement).closest(".ps-card-head")) onReset(c.id); }}>
      <div className="ps-card-head">
        <span className="ps-card-name" title={`${c.name}${c.help ? `\n${c.help}` : ""}`}>{c.name}</span>
        {known
          ? <span className={`badge${random ? " rnd" : ""}`}>{random ? "🎲 " : ""}{TYPE_LABEL[c.type as keyof typeof TYPE_LABEL]}</span>
          : <span className="badge warn">ยังไม่รองรับ</span>}
        {known && hasExamples(c) && <span className="badge ex" title="มีตัวอย่างผลงานของแต่ละค่า กดการ์ดแล้วดูในแถบขวา">ตัวอย่าง</span>}
        <span className="grow" />
        {changed && !locked && <button className="icon-btn reset" title="คืนค่าเริ่มต้น (หรือดับเบิลคลิกหัวการ์ด)" onClick={(e) => { e.stopPropagation(); onReset(c.id); }}>↺</button>}
        {!lockedAll && <button className="icon-btn tool" title="แก้ปุ่ม" onClick={(e) => { e.stopPropagation(); onEdit(c.id); }}>✎</button>}
        {!lockedAll && <button className="icon-btn tool" title="ลบปุ่ม" onClick={(e) => { e.stopPropagation(); onDelete(c.id); }}>✕</button>}
        <button className={`card-use${off ? "" : " on"}`} disabled={lockedAll} role="switch" aria-checked={!off}
          title={off ? "ปุ่มนี้ปิดอยู่: ไม่ใส่อะไรลง AGENTS.md · กดเพื่อเปิดใช้" : "ปุ่มนี้เปิดใช้อยู่ · กดเพื่อปิด (ไม่ใส่อะไรลง AGENTS.md ค่าที่ตั้งยังจำไว้)"}
          onClick={(e) => { e.stopPropagation(); onToggleOff(c.id); }} onDoubleClick={(e) => e.stopPropagation()}>
          <span className="card-use-track" /><span className="card-use-text">{off ? "ปิด" : "ใช้"}</span>
        </button>
      </div>
      <div className="ps-card-body" onPointerDown={() => onSelect(c.id)}>
        {known ? body : <span className="muted small">ชนิดที่ยังไม่รองรับ: {c.type}</span>}
      </div>
      {off ? (
        <div className="ps-card-say off" title="เปิดที่สวิตช์มุมขวาบนของการ์ด">⏸ ปิดอยู่ · ไม่ใส่อะไรลง AGENTS.md</div>
      ) : (
        <div className={`ps-card-say${problem ? " bad" : tip ? " help" : say ? "" : " off"}`}
          title={problem ?? (tip ? `${tip}\n\nAgent จะได้รับ: ${say || "(ไม่ใส่อะไรใน AGENTS.md)"}` : say)}>
          {problem ? `⚠ ${problem}` : tip ? tip : say ? `→ ${say}` : "→ (ไม่ใส่อะไรใน AGENTS.md)"}
        </div>
      )}
    </div>
  );
}

export default memo(ControlCard);
