import { useMemo, useState } from "react";
import type { ClashRule, ClashSide, Control } from "../types";
import { canClash, clashChoices, fixText, newRuleId, sideText } from "./clash";
import { DEFAULT_GROUP, MAIN_GROUP, sayOf, valueOf } from "./model";

const skillName = (g: string) => (g === MAIN_GROUP ? "Main" : g);

/** The red banner over the strips (phase 7 item 204): which two skills give opposite instructions now, which one the
 *  Agent follows (the higher rank), and the control on each side that would end it. One pair at a time, ‹ › for more. */
export function ClashBar({ rules, active, problems, byId, values, rankOf, onGo, onEdit }: {
  rules: ClashRule[]; active: string[]; problems: Record<string, string>; byId: Map<string, Control>;
  values: Record<string, unknown>; rankOf: (group: string) => number;
  onGo: (controlId: string) => void; onEdit: () => void;
}) {
  const on = useMemo(() => rules.filter((r) => active.includes(r.id)), [rules, active]);
  const [at, setAt] = useState(0);
  const nProb = Object.keys(problems).length;
  // a rule that cannot be checked is a fault to fix, so it keeps its own short line (the reason is in the tip)
  const probLine = nProb > 0 && (
    <button className="link small tn-ruleprob" onClick={onEdit} title={Object.values(problems)[0]}>⚠ กฎขัดกันใช้ไม่ได้ {nProb.toLocaleString()} ข้อ · ดูกฎ</button>);
  // nothing clashes: the green chip on the top bar says so, the strip list starts at once
  if (!on.length) return probLine || null;
  const r = on[Math.min(at, on.length - 1)];
  const group = (s: ClashSide) => byId.get(s.control)?.group || DEFAULT_GROUP;
  const [first, second] = rankOf(group(r.a)) <= rankOf(group(r.b)) ? [r.a, r.b] : [r.b, r.a];
  const same = group(r.a) === group(r.b);
  const side = (s: ClashSide, win: boolean) => {
    const c = byId.get(s.control);
    const g = group(s);
    const says = c ? sayOf(c, valueOf(c, values)) : "";
    return (
      <div className="tn-side">
        <div className="who"><span className="tn-rankdot">{rankOf(g)}</span>
          <span className="nm" title={`${skillName(g)} › ${c?.name ?? s.control}`}>{skillName(g)} › {c?.name ?? s.control}</span>
          {win && !same && <span className="tn-wintag" title="อยู่อันดับสูงกว่า Agent จึงถือข้อนี้ แต่ยังได้รับทั้งสองข้อ อาจทำปนกัน">Agent ถือข้อนี้</span>}</div>
        <q title={says || sideText(c, s)}>{says || sideText(c, s)}</q>
        {c && <button className="tn-fix" onClick={() => onGo(s.control)} title={`${c.name} → ${fixText(c, s)}`}>แก้ที่ตัวปรับนี้</button>}
      </div>
    );
  };
  return (
    <div className="tn-clash" role="alert">
      <div className="tt"><span className="why" title={same ? `${r.why}\nสองปุ่มนี้อยู่ในสกิลเดียวกัน Agent ได้รับทั้งสองข้อ` : r.why}>⚠ {r.why}</span>
        <span className="grow" />
        {on.length > 1 && <span className="nav">
          <button className="link small" aria-label="คู่ก่อน" onClick={() => setAt((on.length + at - 1) % on.length)}>‹</button>
          {Math.min(at, on.length - 1) + 1}/{on.length}
          <button className="link small" aria-label="คู่ถัดไป" onClick={() => setAt((at + 1) % on.length)}>›</button>
        </span>}
        <button className="link small" onClick={onEdit} title="ดูและแก้กฎคำสั่งขัดกันทั้งหมด">⚔ กฎ</button>
      </div>
      <div className="tn-pair">{side(first, true)}<div className="tn-vs" aria-label="ขัดกับ">⇄</div>{side(second, false)}</div>
      {probLine}
    </div>
  );
}

/** ⚔ กฎคำสั่งขัดกัน: the panel's rules, one per pair of controls, added by hand (item 204: the owner adds them this
 *  round; the AI may suggest them later). The screen offers only what a rule can be, so a rule cannot be made wrong. */
export function ClashEditor({ rules, active, problems, controls, locked, onSave, onClose }: {
  rules: ClashRule[]; active: string[]; problems: Record<string, string>; controls: Control[]; locked: boolean;
  onSave: (rules: ClashRule[]) => void; onClose: () => void;
}) {
  const usable = useMemo(() => controls.filter(canClash), [controls]);
  const byId = useMemo(() => new Map(controls.map((c) => [c.id, c])), [controls]);
  const groups = useMemo(() => {
    const m = new Map<string, Control[]>();
    for (const c of usable) { const g = c.group || DEFAULT_GROUP; if (!m.has(g)) m.set(g, []); m.get(g)!.push(c); }
    return m;
  }, [usable]);
  const [a, setA] = useState<ClashSide>({ control: "", values: [] });
  const [b, setB] = useState<ClashSide>({ control: "", values: [] });
  const [why, setWhy] = useState("");
  const ready = !!a.control && !!b.control && a.control !== b.control && a.values.length > 0 && b.values.length > 0 && why.trim().length > 0;
  const add = () => {
    if (!ready) return;
    onSave([...rules, { id: newRuleId(rules), a, b, why: why.trim().slice(0, 300) }]);
    setA({ control: "", values: [] }); setB({ control: "", values: [] }); setWhy("");
  };
  const pick = (s: ClashSide, set: (s: ClashSide) => void, other: string, title: string) => {
    const c = byId.get(s.control);
    return (
      <div className="side">
        <label className="small"><b>{title}</b></label>
        <select value={s.control} onChange={(e) => set({ control: e.target.value, values: [] })}>
          <option value="">เลือกปุ่ม…</option>
          {[...groups].map(([g, cs]) => (
            <optgroup key={g} label={skillName(g)}>
              {cs.map((x) => <option key={x.id} value={x.id} disabled={x.id === other}>{x.name}</option>)}
            </optgroup>
          ))}
        </select>
        {c && <>
          <span className="small muted">ขัดกันเมื่อปุ่มนี้เป็น{c.type === "multi" ? " (เลือกข้อไหนก็ได้ข้อหนึ่ง)" : ""}:</span>
          <div className="tn-vals">
            {clashChoices(c).map((x) => {
              const on = s.values.some((v) => v === x.value);
              return <button key={String(x.value)} className={`tn-chip${on ? " on" : ""}`} onClick={() =>
                set({ ...s, values: on ? s.values.filter((v) => v !== x.value) : [...s.values, x.value] })}>{x.label}</button>;
            })}
          </div>
        </>}
      </div>
    );
  };
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <h3>⚔ กฎคำสั่งขัดกัน</h3>
        <p className="small muted">บอกว่าปุ่มไหนค่าไหน สั่งตรงข้ามกับปุ่มไหนค่าไหน แผงจะขึ้นแดงทั้งสองแถวเมื่อค่าตรงตามกฎ ·
          ตั้งได้เฉพาะปุ่มแบบ สวิตช์ ระดับเป็นขั้น เลือก 1 แบบ และเลือกได้หลายอย่าง · กฎเก็บไว้กับกล่องนี้</p>
        <div className="tn-rules">
          {!rules.length && <div className="small muted">ยังไม่มีกฎ</div>}
          {rules.map((r) => {
            const prob = problems[`กฎ ${r.id}`];
            return (
              <div key={r.id} className={`tn-rule${active.includes(r.id) ? " on" : ""}`}>
                <span>{active.includes(r.id) ? "⚠ " : ""}{sideText(byId.get(r.a.control), r.a)} <b>ขัดกับ</b> {sideText(byId.get(r.b.control), r.b)}</span>
                {!locked && <button className="link small danger" onClick={() => onSave(rules.filter((x) => x !== r))}>✕ ลบกฎ</button>}
                <span className="why">{r.why}</span>
                {prob && <span className="prob">⚠ ใช้ไม่ได้: {prob}</span>}
              </div>
            );
          })}
        </div>
        {!locked && (usable.length < 2 ? <p className="small muted">แผงนี้ยังมีปุ่มที่ตั้งกฎได้ไม่ถึง 2 ปุ่ม</p> : (
          <div className="tn-newrule">
            {pick(a, setA, b.control, "ปุ่มที่ 1")}
            {pick(b, setB, a.control, "ปุ่มที่ 2")}
            <div className="wide field"><label>ขัดกันอย่างไร (ขึ้นบนแผงตอนขัดกัน)</label>
              <input value={why} maxLength={300} placeholder="เช่น ข้อมูลขาด: ข้างหนึ่งให้หยุดรอ อีกข้างให้ตั้งสมมติฐานแล้วร่างต่อ" onChange={(e) => setWhy(e.target.value)} /></div>
            <div className="wide row-btns"><button className="primary" disabled={!ready} onClick={add}>+ เพิ่มกฎ</button></div>
          </div>
        ))}
        <div className="row-btns"><span className="grow" /><button onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}
