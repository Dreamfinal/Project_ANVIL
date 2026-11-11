import { useState } from "react";
import type { Control, ControlOption, ControlType } from "../types";
import { TEAM } from "../team/mode";
import { DEFAULT_GROUP, MAIN_GROUP, TYPE_LABEL, TYPES, VALUE_MARK, knownType, newId } from "./model";

const optLines = (opts: ControlOption[] | undefined, weights: boolean) =>
  (opts ?? []).map((o) => [o.label, o.text, ...(weights ? [String(o.weight ?? 1)] : [])].join(" | ")).join("\n");

function parseOpts(text: string, weights: boolean): ControlOption[] {
  return text.split("\n").map((ln) => ln.trim()).filter(Boolean).map((ln) => {
    const [label, body = "", w] = ln.split("|").map((s) => s.trim());
    return { label, text: body, ...(weights ? { weight: Math.max(0, Number(w ?? 1) || 0) } : {}) };
  });
}

/** Add or edit one control by hand (the AI only drafts; people may change everything, section 4). */
export default function ControlEditor({ initial, groups, headings, onSave, onClose }: {
  initial: Control | null; groups: string[]; headings: string[];
  onSave: (c: Control) => void; onClose: () => void;
}) {
  const c0 = initial ?? { id: newId(), type: "switch", name: "", group: DEFAULT_GROUP } as Control;
  const [type, setType] = useState<ControlType>(knownType(c0.type) ? c0.type : "switch");
  const [name, setName] = useState(c0.name);
  const [group, setGroup] = useState(c0.group ?? DEFAULT_GROUP);
  const [help, setHelp] = useState(c0.help ?? "");
  const [where, setWhere] = useState<"end" | "under" | "replace">(c0.place?.replace != null ? "replace" : c0.place?.under != null ? "under" : "end");
  const [under, setUnder] = useState(c0.place?.under ?? headings[0] ?? "");
  const [replace, setReplace] = useState(c0.place?.replace ?? "");
  const [offText, setOffText] = useState(c0.off?.text ?? "");
  const [onText, setOnText] = useState(c0.on?.text ?? "");
  const [hitText, setHitText] = useState(c0.hit?.text ?? "");
  const [missText, setMissText] = useState(c0.miss?.text ?? "");
  const [opts, setOpts] = useState(optLines(c0.options, c0.type === "weighted"));
  const [min, setMin] = useState(String(c0.min ?? 1));
  const [max, setMax] = useState(String(c0.max ?? 10));
  const [step, setStep] = useState(String(c0.step ?? 1));
  const [unit, setUnit] = useState(c0.unit ?? "");
  const [text, setText] = useState(c0.text ?? "");
  const [def, setDef] = useState<string>(c0.default == null ? "" : typeof c0.default === "object" ? "" : String(c0.default));
  // examples: what the work looks like with each value (owner's design 8 Nov 2026)
  const [exOn, setExOn] = useState(c0.on?.example ?? "");
  const [exOff, setExOff] = useState(c0.off?.example ?? "");
  const [exHit, setExHit] = useState(c0.hit?.example ?? "");
  const [exMiss, setExMiss] = useState(c0.miss?.example ?? "");
  const [exText, setExText] = useState(c0.example ?? "");
  const [exOpt, setExOpt] = useState<Record<string, string>>(() => Object.fromEntries((c0.options ?? []).map((o) => [o.label, o.example ?? ""])));
  const [exNum, setExNum] = useState<{ at: string; text: string }[]>(() => {
    const e = (c0.examples ?? []).map((x) => ({ at: String(x.at), text: x.text }));
    return e.length ? e : [{ at: String(c0.min ?? 1), text: "" }, { at: String(c0.max ?? 10), text: "" }];
  });
  const [err, setErr] = useState("");
  const hasOpts = type === "steps" || type === "select" || type === "multi" || type === "weighted";
  const ex = (s: string) => (s.trim() ? { example: s.trim() } : {});
  const exArea = (label: string, value: string, set: (s: string) => void) => (
    <label className="ex-field">{label}<textarea rows={3} value={value} onChange={(e) => set(e.target.value)}
      placeholder="งานจะออกมาหน้าตาแบบไหนเมื่อใช้ค่านี้ (เรื่องสมมติ 2–5 บรรทัด)" /></label>
  );

  const save = () => {
    if (!name.trim()) return setErr("ใส่ชื่อปุ่ม");
    const c: Control = { id: c0.id, type, name: name.trim(), group: group.trim() || DEFAULT_GROUP, ...(help.trim() ? { help: help.trim() } : {}) };
    if (where === "under") { if (!under.trim()) return setErr("เลือกหัวข้อ"); c.place = { under: under.trim() }; }
    if (where === "replace") { if (!replace.trim()) return setErr("ใส่ข้อความเดิมที่จะถูกแทน"); c.place = { replace }; }
    if (type === "switch") { Object.assign(c, { off: { text: offText, ...ex(exOff) }, on: { text: onText, ...ex(exOn) }, default: def === "true" }); }
    if (type === "chance") {
      const p = Number(def || 50);
      if (!(p >= 0 && p <= 100)) return setErr("โอกาสติดต้องเป็น 0–100");
      Object.assign(c, { hit: { text: hitText, ...ex(exHit) }, miss: { text: missText, ...ex(exMiss) }, default: p });
    }
    if (hasOpts) {
      const o = parseOpts(opts, type === "weighted").map((x) => ({ ...x, ...ex(exOpt[x.label] ?? "") }));
      if (o.length < 2) return setErr("ใส่ตัวเลือกอย่างน้อย 2 บรรทัด แบบ ป้าย | ข้อความ");
      if (new Set(o.map((x) => x.label)).size !== o.length || o.some((x) => !x.label)) return setErr("ป้ายของตัวเลือกต้องไม่ว่างและไม่ซ้ำ");
      c.options = o;
      if (type === "steps" || type === "select") c.default = o.some((x) => x.label === def) ? def : o[0].label;
      if (type === "multi") c.default = ((initial?.default as string[]) ?? []).filter((x) => o.some((y) => y.label === x));
    }
    if (type === "number") {
      const lo = Number(min), hi = Number(max), st = Number(step), d = def === "" ? lo : Number(def);
      if (!(lo <= hi) || !(st > 0)) return setErr("ช่วงตัวเลขไม่ถูกต้อง (ต่ำสุด ≤ สูงสุด และขั้นมากกว่า 0)");
      if (!(d >= lo && d <= hi)) return setErr("ค่าเริ่มต้นต้องอยู่ในช่วง");
      if (!text.includes(VALUE_MARK)) return setErr(`ข้อความต้องมี ${VALUE_MARK} ไว้ใส่ตัวเลข`);
      const exs = exNum.filter((e) => e.text.trim()).map((e) => ({ at: Number(e.at), text: e.text.trim() }));
      if (exs.some((e) => !(e.at >= lo && e.at <= hi))) return setErr("ค่าของตัวอย่างต้องอยู่ในช่วงต่ำสุด–สูงสุด");
      Object.assign(c, { min: lo, max: hi, step: st, ...(unit.trim() ? { unit: unit.trim() } : {}), text, default: d, ...(exs.length ? { examples: exs } : {}) });
    }
    if (type === "text") {
      if (!text.includes(VALUE_MARK)) return setErr(`ข้อความต้องมี ${VALUE_MARK} ไว้ใส่สิ่งที่พิมพ์`);
      Object.assign(c, { text, default: def, ...ex(exText) });
    }
    onSave(c);
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal ctl-editor" onClick={(e) => e.stopPropagation()}>
        <h3>{initial ? "แก้ปุ่ม" : "เพิ่มปุ่ม"}</h3>
        <div className="two-col">
          <label>ชนิด<select value={type} onChange={(e) => setType(e.target.value as ControlType)}>
            {TYPES.map((t) => <option key={t} value={t}>{TYPE_LABEL[t]}</option>)}</select></label>
          <label>ชื่อปุ่ม<input value={name} onChange={(e) => setName(e.target.value)} placeholder="เช่น แหล่งข่าว" /></label>
          <label>หมวด<input list="ctl-groups" value={group} onChange={(e) => setGroup(e.target.value)} /></label>
          <label>คำอธิบายสั้นๆ (ขึ้นบนการ์ด)<input value={help} onChange={(e) => setHelp(e.target.value)}
            placeholder={type === "switch" ? "เปิด = … · ปิด = …" : "ปรับแล้วงานเปลี่ยนอย่างไร"} /></label>
        </div>
        <datalist id="ctl-groups">{groups.map((g) => <option key={g} value={g} />)}</datalist>
        {group.trim() === MAIN_GROUP && (
          <div className="ps-main-note">⭐ ปุ่มในหมวด <b>Main</b> ใช้ร่วมกันทุก Agent ทุกผัง{TEAM ? " ของหัวหน้าและทั้งทีม" : " (รวมทีมที่ใช้เว็บทีม)"} บันทึกแล้วทุก Agent จะมีปุ่มนี้เหมือนกัน (ค่าที่ตั้งยังแยกกันแต่ละกล่อง)</div>
        )}

        <div className="field">
          <label>ข้อความไปอยู่ตรงไหนใน AGENTS.md</label>
          <div className="seg">
            <button className={where === "end" ? "on" : ""} onClick={() => setWhere("end")}>ท้ายไฟล์ (ตามหมวด)</button>
            <button className={where === "under" ? "on" : ""} onClick={() => setWhere("under")}>ใต้หัวข้อ</button>
            <button className={where === "replace" ? "on" : ""} onClick={() => setWhere("replace")}>แทนข้อความเดิม</button>
          </div>
          {where === "under" && (headings.length
            ? <select value={under} onChange={(e) => setUnder(e.target.value)}>{headings.map((h) => <option key={h} value={h}>{h}</option>)}</select>
            : <input value={under} onChange={(e) => setUnder(e.target.value)} placeholder="ชื่อหัวข้อ" />)}
          {where === "replace" && <textarea rows={2} value={replace} onChange={(e) => setReplace(e.target.value)}
            placeholder="คัดลอกข้อความจาก AGENTS.md ต้นฉบับมาวางให้ตรงทุกตัวอักษร เช่น หาข่าวจาก CNN" />}
        </div>

        {type === "switch" && (
          <div className="two-col">
            <label>ข้อความตอนปิด<input value={offText} onChange={(e) => setOffText(e.target.value)} /></label>
            <label>ข้อความตอนเปิด<input value={onText} onChange={(e) => setOnText(e.target.value)} /></label>
            <label>ค่าเริ่มต้น<select value={def === "true" ? "true" : "false"} onChange={(e) => setDef(e.target.value)}>
              <option value="false">ปิด</option><option value="true">เปิด</option></select></label>
          </div>
        )}
        {type === "chance" && (
          <div className="two-col">
            <label>ข้อความตอนติด<input value={hitText} onChange={(e) => setHitText(e.target.value)} /></label>
            <label>ข้อความตอนไม่ติด (ว่างได้)<input value={missText} onChange={(e) => setMissText(e.target.value)} /></label>
            <label>โอกาสติดเริ่มต้น (%)<input type="number" min={0} max={100} value={def} onChange={(e) => setDef(e.target.value)} /></label>
          </div>
        )}
        {hasOpts && (
          <div className="field">
            <label>ตัวเลือก บรรทัดละ 1 แบบ: <code>ป้าย | ข้อความที่ Agent ได้{type === "weighted" ? " | น้ำหนัก" : ""}</code></label>
            <textarea rows={5} value={opts} onChange={(e) => setOpts(e.target.value)}
              placeholder={type === "weighted" ? "จริงจัง | เขียนจริงจัง | 50\nเป็นกันเอง | เขียนเป็นกันเอง | 30" : "1 ชม. | ข่าวไม่เกิน 1 ชั่วโมง\n1 วัน | ข่าวไม่เกิน 1 วัน"} />
            {(type === "steps" || type === "select") && (
              <label>ค่าเริ่มต้น (ป้าย)<input value={def} onChange={(e) => setDef(e.target.value)} placeholder="ว่าง = ตัวแรก" /></label>
            )}
          </div>
        )}
        {type === "number" && (
          <div className="two-col">
            <label>ต่ำสุด<input type="number" value={min} onChange={(e) => setMin(e.target.value)} /></label>
            <label>สูงสุด<input type="number" value={max} onChange={(e) => setMax(e.target.value)} /></label>
            <label>ขั้น<input type="number" value={step} onChange={(e) => setStep(e.target.value)} /></label>
            <label>หน่วย<input value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="ข่าว, ชั่วโมง" /></label>
            <label>ค่าเริ่มต้น<input type="number" value={def} onChange={(e) => setDef(e.target.value)} /></label>
          </div>
        )}
        {(type === "number" || type === "text") && (
          <div className="field">
            <label>ข้อความที่ Agent ได้ (ใส่ <code>{VALUE_MARK}</code> ตรงที่จะเติม{type === "number" ? "ตัวเลข" : "สิ่งที่พิมพ์"})</label>
            <input value={text} onChange={(e) => setText(e.target.value)} placeholder={type === "number" ? "หาข่าว {ค่า} ข่าว" : "เน้นข่าวที่มีคำว่า {ค่า}"} />
          </div>
        )}
        {type === "text" && <label>ค่าเริ่มต้น<input value={def} onChange={(e) => setDef(e.target.value)} placeholder="ว่างได้" /></label>}

        <div className="field ex-block">
          <label>ตัวอย่างผลงาน <span className="muted small">(ไม่บังคับ · คนเห็นเทียบกันในแถบขวา · Agent ได้ตัวอย่างของค่าที่เลือกไปกับคำสั่ง)</span></label>
          {type === "switch" && <div className="two-col">{exArea("ตอนเปิด", exOn, setExOn)}{exArea("ตอนปิด", exOff, setExOff)}</div>}
          {type === "chance" && <div className="two-col">{exArea("ตอนติด", exHit, setExHit)}{exArea("ตอนไม่ติด", exMiss, setExMiss)}</div>}
          {hasOpts && <div className="two-col">{parseOpts(opts, type === "weighted").filter((o) => o.label).map((o) =>
            <div key={o.label}>{exArea(o.label, exOpt[o.label] ?? "", (s) => setExOpt((m) => ({ ...m, [o.label]: s })))}</div>)}</div>}
          {type === "number" && exNum.map((e, k) => (
            <div key={k} className="ex-num">
              <label>ที่ค่า<input type="number" value={e.at} onChange={(ev) => setExNum((l) => l.map((x, j) => (j === k ? { ...x, at: ev.target.value } : x)))} /></label>
              {exArea(`ตัวอย่างเมื่อค่าใกล้ ${e.at || "…"}${unit ? ` ${unit}` : ""}`, e.text, (s) => setExNum((l) => l.map((x, j) => (j === k ? { ...x, text: s } : x))))}
            </div>
          ))}
          {type === "text" && exArea("เมื่อพิมพ์ใส่", exText, setExText)}
        </div>

        {err && <div className="form-error">{err}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" onClick={save}>{initial ? "บันทึกปุ่ม" : "เพิ่มปุ่ม"}</button>
        </div>
      </div>
    </div>
  );
}
