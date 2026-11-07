import type { ValuesDoc } from "../types";

export const DEFAULT_PRESET = "ค่าเริ่มต้น";

const stable = (v: Record<string, unknown>) => JSON.stringify(Object.keys(v).sort().map((k) => [k, v[k]]));

/** Named presets of a panel (phase 4 section 5.2): pick one and every control changes at once.
 *  "ค่าเริ่มต้น" (every control at its default) is always there. */
export default function PresetBar({ vals, locked, onChange }: {
  vals: ValuesDoc; locked: boolean; onChange: (next: ValuesDoc) => void;
}) {
  const current = vals.preset ?? DEFAULT_PRESET;
  const base = current === DEFAULT_PRESET ? {} : vals.presets.find((p) => p.name === current)?.values ?? {};
  const edited = stable(vals.values) !== stable(base);
  const names = vals.presets.map((p) => p.name);
  const ask = (q: string, start = "") => {
    const n = window.prompt(q, start)?.trim();
    if (!n) return null;
    if (n === DEFAULT_PRESET || names.includes(n)) { window.alert(`มีชุดชื่อ "${n}" แล้ว`); return null; }
    return n.slice(0, 60);
  };
  const pick = (name: string) => {
    if (edited && !window.confirm(`ค่าที่แก้ใน "${current}" ยังไม่ได้บันทึกเป็นชุด จะเปลี่ยนไปใช้ "${name}" เลยไหม?`)) return;
    const values = name === DEFAULT_PRESET ? {} : { ...(vals.presets.find((p) => p.name === name)?.values ?? {}) };
    onChange({ ...vals, values, preset: name === DEFAULT_PRESET ? null : name });
  };
  const saveNew = () => {
    const n = ask("ตั้งชื่อชุดค่าใหม่ (เช่น ข่าวด่วน, สรุปรายสัปดาห์)");
    if (n) onChange({ ...vals, presets: [...vals.presets, { name: n, values: { ...vals.values } }], preset: n });
  };
  const saveOver = () => onChange({ ...vals, presets: vals.presets.map((p) => (p.name === current ? { ...p, values: { ...vals.values } } : p)) });
  const rename = () => {
    const n = ask(`ชื่อใหม่ของชุด "${current}"`, current);
    if (n) onChange({ ...vals, presets: vals.presets.map((p) => (p.name === current ? { ...p, name: n } : p)), preset: n });
  };
  const duplicate = () => {
    const n = ask(`ชื่อของสำเนา "${current}"`, `${current} (สำเนา)`);
    if (n) onChange({ ...vals, presets: [...vals.presets, { name: n, values: { ...vals.values } }], preset: n });
  };
  const remove = () => {
    if (!window.confirm(`ลบชุด "${current}"? ค่าบนแผงตอนนี้ยังอยู่ แต่จะไม่มีชุดนี้ให้เลือกอีก`)) return;
    onChange({ ...vals, presets: vals.presets.filter((p) => p.name !== current), preset: null });
  };
  return (
    <span className="preset-bar">
      <span className="small">ชุดค่า</span>
      <select value={current} disabled={locked} onChange={(e) => pick(e.target.value)}>
        <option value={DEFAULT_PRESET}>{DEFAULT_PRESET}</option>
        {names.map((n) => <option key={n} value={n}>{n}</option>)}
      </select>
      {edited && <span className="lv-warning small" title="ค่าบนแผงต่างจากชุดที่เลือก">(แก้แล้ว)</span>}
      {!locked && (
        <>
          {edited && current !== DEFAULT_PRESET && <button className="link small" onClick={saveOver} title={`บันทึกค่าตอนนี้ทับชุด "${current}"`}>บันทึกทับ</button>}
          <button className="link small" onClick={saveNew} title="บันทึกค่าบนแผงตอนนี้เป็นชุดใหม่">บันทึกเป็นชุดใหม่</button>
          {current !== DEFAULT_PRESET && (
            <>
              <button className="link small" onClick={rename}>ตั้งชื่อใหม่</button>
              <button className="link small" onClick={duplicate}>ทำสำเนา</button>
              <button className="link small danger" onClick={remove}>ลบชุด</button>
            </>
          )}
        </>
      )}
    </span>
  );
}
