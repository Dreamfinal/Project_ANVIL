import { useEffect, useMemo, useRef, useState } from "react";
import type { Control, ControlOption, ControlType } from "../types";
import { TEAM } from "../team/mode";
import ControlCard from "./ControlCard";
import { DEFAULT_GROUP, MAIN_GROUP, VALUE_MARK, defaultValue, exampleOf, knownType, newId, sayOf, whereOf } from "./model";

/** The kinds of control, in the words of someone who is not a programmer (owner 17 Nov 2026: making a panel by
 *  hand was "ใช้งานยากมาก"). The first row is what most controls are; the second row is the rarer kinds. */
const KINDS: { t: ControlType; icon: string; name: string; what: string }[] = [
  { t: "switch", icon: "⏻", name: "เปิด / ปิด", what: "ใส่หรือไม่ใส่คำสั่งหนึ่ง" },
  { t: "select", icon: "☰", name: "เลือก 1 แบบ", what: "มีหลายแบบ ใช้ทีละแบบ" },
  { t: "steps", icon: "▁▃▅", name: "ระดับ น้อย → มาก", what: "เลื่อนเป็นขั้นๆ" },
  { t: "multi", icon: "☑", name: "เลือกได้หลายข้อ", what: "ติ๊กได้หลายอย่างพร้อมกัน" },
  { t: "number", icon: "#", name: "ตัวเลข", what: "เช่น จำนวนข่าว จำนวนวัน" },
  { t: "text", icon: "✎", name: "ให้พิมพ์เอง", what: "คนพิมพ์คำลงไปตอนใช้" },
  { t: "chance", icon: "🎲", name: "สุ่ม ใส่ / ไม่ใส่", what: "บางงานใส่ บางงานไม่ใส่" },
  { t: "weighted", icon: "🎲", name: "สุ่มเลือกแบบ", what: "แต่ละงานสุ่มแบบตามสัดส่วน" },
];
const OPTION_KINDS: ControlType[] = ["select", "steps", "multi", "weighted"];

/** one choice of a control with options; key stays the same while the label is typed, so its example stays with it */
type Row = { key: string; label: string; text: string; example: string; weight: string; showEx: boolean };
type Pair = { text: string; example: string };
let rowSeq = 0;
const row = (o?: Partial<ControlOption>): Row => ({
  key: `r${++rowSeq}`, label: o?.label ?? "", text: o?.text ?? "", example: o?.example ?? "",
  weight: String(o?.weight ?? 1), showEx: !!o?.example?.trim(),
});

/** a number / text control's sentence: the part before the value and the part after it */
function splitAround(s: string): [string, string] {
  const i = s.indexOf(VALUE_MARK);
  return i < 0 ? [s, ""] : [s.slice(0, i), s.slice(i + VALUE_MARK.length)];
}
function joinAround(before: string, after: string): string {
  const b = before.trimEnd(), a = after.trimStart();
  return `${b}${b ? " " : ""}${VALUE_MARK}${a ? " " : ""}${a}`;
}

const HEAD = /^(#{1,6})\s+(.*\S)\s*$/;
const headTitle = (line: string) => HEAD.exec(line)?.[2].replace(/^#+/, "").trim();

/** Where the mouse selection is inside the original text: each line is a [data-ln] div holding one text node,
 *  so the selection maps back to the exact characters of AGENTS.md (no copying by hand, owner 17 Nov 2026). */
export function selectedSource(root: HTMLElement, lines: string[]): string {
  const sel = window.getSelection();
  if (!sel || sel.isCollapsed || !sel.rangeCount) return "";
  const r = sel.getRangeAt(0);
  if (!root.contains(r.startContainer) || !root.contains(r.endContainer)) return "";
  const at = (node: Node, off: number): [number, number] | null => {
    const el = (node.nodeType === Node.TEXT_NODE ? node.parentElement : node as Element)?.closest("[data-ln]");
    if (!el) return null;
    const ln = Number(el.getAttribute("data-ln"));
    if (!(ln >= 0 && ln < lines.length)) return null;
    // the row's own text node is the line; anything else in the row (a line number) is before or after it
    const text = [...el.childNodes].find((n) => n.nodeType === Node.TEXT_NODE);
    if (node === text) return [ln, off];
    if (!text) return [ln, 0];
    const r = document.createRange();
    r.setStart(text, 0);
    return [ln, r.comparePoint(node, off) <= 0 ? 0 : lines[ln].length];
  };
  const a = at(r.startContainer, r.startOffset), z = at(r.endContainer, r.endOffset);
  if (!a || !z) return "";
  if (a[0] === z[0]) return lines[a[0]].slice(a[1], z[1]);
  return [lines[a[0]].slice(a[1]), ...lines.slice(a[0] + 1, z[0]), lines[z[0]].slice(0, z[1])].join("\n");
}

/** Add or edit one control by hand (the AI only drafts; people may change everything, section 4).
 *  Redesigned 17 Nov 2026 for people who are not programmers: pick the kind from pictures, one box per choice
 *  ("Agent จะได้คำสั่งว่า…"), pick the place by clicking the original text, and try the card before saving.
 *  The file it writes is the same as before, so what Codex makes opens here and the other way round. */
export default function ControlEditor({ initial, groups, agentsMd, pick, onSave, onClose }: {
  initial: Control | null; groups: string[]; agentsMd: string;
  /** text of the original AGENTS.md chosen with the mouse: the new control replaces it ("ทำปุ่มจากข้อความ") */
  pick?: string;
  onSave: (c: Control) => void; onClose: () => void;
}) {
  const c0 = useMemo<Control>(() => {
    if (initial) return initial;
    const base: Control = { id: newId(), type: "select", name: "", group: DEFAULT_GROUP };
    // from a picked sentence: the first choice is the sentence as it is now, so nothing changes until another is picked
    return pick ? { ...base, place: { replace: pick }, options: [{ label: "แบบเดิม", text: pick }, { label: "", text: "" }], default: "แบบเดิม" } : base;
  }, [initial, pick]);
  const [type, setType] = useState<ControlType>(knownType(c0.type) ? c0.type : "switch");
  const [name, setName] = useState(c0.name);
  const [group, setGroup] = useState(c0.group ?? DEFAULT_GROUP);
  const [help, setHelp] = useState(c0.help ?? "");
  const [where, setWhere] = useState<"end" | "under" | "replace">(c0.place?.replace != null ? "replace" : c0.place?.under != null ? "under" : "end");
  const [under, setUnder] = useState(c0.place?.under ?? "");
  const [replace, setReplace] = useState(c0.place?.replace ?? "");
  const [on, setOn] = useState<Pair>({ text: c0.on?.text ?? "", example: c0.on?.example ?? "" });
  const [off, setOff] = useState<Pair>({ text: c0.off?.text ?? "", example: c0.off?.example ?? "" });
  const [hit, setHit] = useState<Pair>({ text: c0.hit?.text ?? "", example: c0.hit?.example ?? "" });
  const [miss, setMiss] = useState<Pair>({ text: c0.miss?.text ?? "", example: c0.miss?.example ?? "" });
  const [rows, setRows] = useState<Row[]>(() => (c0.options?.length ? c0.options.map((o) => row(o)) : [row(), row()]));
  // the default: switch true/false, chance %, the label of a select / steps, the labels of a multi, a number, a text
  const [defOn, setDefOn] = useState(c0.default === true);
  const [defPct, setDefPct] = useState(typeof c0.default === "number" && c0.type === "chance" ? c0.default : 50);
  const [defKey, setDefKey] = useState<string | null>(() => {
    const i = (c0.options ?? []).findIndex((o) => o.label === c0.default);
    return i >= 0 ? rows[i]?.key ?? null : null;
  });
  const [multiOn, setMultiOn] = useState<Set<string>>(() => {
    const d = Array.isArray(c0.default) ? c0.default as string[] : [];
    return new Set(rows.filter((r) => d.includes(r.label)).map((r) => r.key));
  });
  const [min, setMin] = useState(String(c0.min ?? 1));
  const [max, setMax] = useState(String(c0.max ?? 10));
  const [step, setStep] = useState(String(c0.step ?? 1));
  const [unit, setUnit] = useState(c0.unit ?? "");
  const [numDef, setNumDef] = useState(c0.type === "number" && c0.default != null ? String(c0.default) : "");
  const [textDef, setTextDef] = useState(c0.type === "text" && typeof c0.default === "string" ? c0.default : "");
  // the sentence of a number / text control as two boxes; the stored text is kept as it is unless they are typed in
  const [[before, after], setAround] = useState<[string, string]>(() => splitAround(c0.text ?? ""));
  const [aroundTouched, setAroundTouched] = useState(false);
  const [exText, setExText] = useState(c0.example ?? "");
  const [exNum, setExNum] = useState<{ at: string; text: string }[]>(() => (c0.examples ?? []).map((x) => ({ at: String(x.at), text: x.text })));
  // a missing piece is shown in red only after "บันทึก" was pressed once (before that, in grey as a hint)
  const [showErr, setShowErr] = useState(false);
  const hasOpts = OPTION_KINDS.includes(type);

  // ---- the original AGENTS.md, readable, to pick the place from
  const lines = useMemo(() => agentsMd.replace(/\r\n?/g, "\n").split("\n"), [agentsMd]);
  const src = useMemo(() => lines.join("\n"), [lines]);
  const headings = useMemo(() => lines.map(headTitle).filter(Boolean) as string[], [lines]);
  const view = useRef<HTMLDivElement>(null);
  const [selText, setSelText] = useState("");
  const replaceAt = where === "replace" && replace ? src.indexOf(replace.replace(/\r\n?/g, "\n")) : -1;
  const marked = useMemo(() => {
    const s = new Set<number>();
    if (where === "under") { const i = lines.findIndex((l) => headTitle(l) === under.replace(/^#+/, "").trim()); if (i >= 0) s.add(i); }
    if (replaceAt >= 0) {
      const first = src.slice(0, replaceAt).split("\n").length - 1;
      const n = replace.replace(/\r\n?/g, "\n").split("\n").length;
      for (let k = first; k < first + n; k++) s.add(k);
    }
    return s;
  }, [where, under, replaceAt, src, lines, replace]);
  // open where the control is now (or where the picked text is)
  useEffect(() => {
    const first = Math.min(...marked);
    const box = view.current;
    const el = Number.isFinite(first) ? box?.querySelector<HTMLElement>(`[data-ln="${Math.max(0, first - 2)}"]`) : null;
    // only the text box scrolls (scrollIntoView would also scroll the form down to step 3)
    if (box && el) box.scrollTop = el.offsetTop;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [where]);

  // ---- switching kind: choices typed so far are carried over where they fit
  const changeType = (t: ControlType) => {
    const wasOpts = hasOpts, toOpts = OPTION_KINDS.includes(t);
    const blank = rows.every((r) => !r.label.trim() && !r.text.trim());
    if (toOpts && !wasOpts && blank) {
      const pair = type === "chance" ? [["ติด", hit], ["ไม่ติด", miss]] as const : [["เปิด", on], ["ปิด", off]] as const;
      if (pair.some(([, p]) => p.text.trim())) setRows(pair.map(([label, p]) => row({ label, text: p.text, example: p.example })));
    }
    if (!toOpts && wasOpts && (t === "switch" || t === "chance") && !rows.every((r) => !r.text.trim())) {
      const [a, b] = rows;
      const empty = (p: Pair) => !p.text.trim() && !p.example.trim();
      if (t === "switch" && empty(on) && empty(off)) { setOn({ text: a?.text ?? "", example: a?.example ?? "" }); setOff({ text: b?.text ?? "", example: b?.example ?? "" }); }
      if (t === "chance" && empty(hit) && empty(miss)) { setHit({ text: a?.text ?? "", example: a?.example ?? "" }); setMiss({ text: b?.text ?? "", example: b?.example ?? "" }); }
    }
    setType(t);
  };

  const setRow = (key: string, patch: Partial<Row>) => setRows((rs) => rs.map((r) => (r.key === key ? { ...r, ...patch } : r)));
  const moveRow = (k: number, by: -1 | 1) => setRows((rs) => {
    const j = k + by;
    if (j < 0 || j >= rs.length) return rs;
    const n = [...rs];
    [n[k], n[j]] = [n[j], n[k]];
    return n;
  });

  // ---- the control as it would be saved, or why it cannot be yet
  const draft = useMemo((): { c: Control; err: string } => {
    const ex = (s: string) => (s.trim() ? { example: s.trim() } : {});
    const c: Control = { id: c0.id, type, name: name.trim(), group: group.trim() || DEFAULT_GROUP, ...(help.trim() ? { help: help.trim() } : {}) };
    let e = "";
    const fail = (m: string) => { if (!e) e = m; };
    if (where === "under") { if (under.trim()) c.place = { under: under.trim() }; else fail("ขั้น 3: กดเลือกหัวข้อที่จะวางคำสั่ง"); }
    if (where === "replace") {
      if (replace.trim()) c.place = { replace };
      else fail("ขั้น 3: ลากคลุมประโยคในคำสั่งเดิมที่ปุ่มนี้จะแทน");
      if (replace.trim() && src.indexOf(replace.replace(/\r\n?/g, "\n")) < 0) fail("ขั้น 3: ประโยคที่จะแทนไม่มีอยู่ในคำสั่งเดิมแล้ว ลากคลุมใหม่อีกครั้ง");
    }
    if (type === "switch") Object.assign(c, { off: { text: off.text, ...ex(off.example) }, on: { text: on.text, ...ex(on.example) }, default: defOn });
    if (type === "chance") Object.assign(c, { hit: { text: hit.text, ...ex(hit.example) }, miss: { text: miss.text, ...ex(miss.example) }, default: defPct });
    if (hasOpts) {
      const used = rows.filter((r) => r.label.trim() || r.text.trim() || r.example.trim());
      const o: ControlOption[] = used.map((r) => ({ label: r.label.trim(), text: r.text.trim(), ...ex(r.example),
        ...(type === "weighted" ? { weight: Math.max(0, Number(r.weight) || 0) } : {}) }));
      c.options = o;
      if (o.length < 2) fail("ขั้น 2: ใส่อย่างน้อย 2 แบบ");
      else if (o.some((x) => !x.label)) fail("ขั้น 2: ทุกแบบต้องมีชื่อ (ช่องบนของแต่ละแบบ)");
      else if (new Set(o.map((x) => x.label)).size !== o.length) fail("ขั้น 2: มีแบบที่ชื่อซ้ำกัน");
      const labelOf = (key: string | null) => used.find((r) => r.key === key)?.label.trim();
      if (type === "steps" || type === "select") c.default = labelOf(defKey) || o[0]?.label || "";
      if (type === "multi") c.default = used.filter((r) => multiOn.has(r.key)).map((r) => r.label.trim());
      if (type === "weighted") {
        c.default = Object.fromEntries(o.map((x) => [x.label, x.weight ?? 1]));
        if (o.length >= 2 && !o.some((x) => (x.weight ?? 0) > 0)) fail("ขั้น 2: อย่างน้อยหนึ่งแบบต้องมีสัดส่วนมากกว่า 0");
      }
    }
    if (type === "number" || type === "text") {
      const text = aroundTouched || !c0.text?.includes(VALUE_MARK) ? joinAround(before, after) : c0.text;
      if (type === "number") {
        const lo = Number(min), hi = Number(max), st = Number(step), d = numDef === "" ? lo : Number(numDef);
        if (!(lo <= hi)) fail("ขั้น 2: ตัวเลขน้อยสุดต้องไม่เกินมากสุด");
        else if (!(st > 0)) fail("ขั้น 2: เพิ่มทีละ ต้องมากกว่า 0");
        else if (!(d >= lo && d <= hi)) fail(`ขั้น 2: ค่าตั้งต้นต้องอยู่ระหว่าง ${lo}–${hi}`);
        if (where !== "replace" && !before.trim() && !after.trim()) fail("ขั้น 2: เขียนประโยคที่ Agent จะได้ (ก่อนหรือหลังตัวเลข)");
        const exs = exNum.filter((x) => x.text.trim()).map((x) => ({ at: Number(x.at), text: x.text.trim() }));
        if (exs.some((x) => !(x.at >= lo && x.at <= hi))) fail("ขั้น 2: ตัวอย่างต้องอยู่ที่ค่าในช่วงน้อยสุด–มากสุด");
        Object.assign(c, { min: lo, max: hi, step: st, ...(unit.trim() ? { unit: unit.trim() } : {}), text, default: Number.isFinite(d) ? d : lo,
          ...(exs.length ? { examples: exs } : {}) });
      } else {
        Object.assign(c, { text, default: textDef, ...ex(exText) });
      }
    }
    if (!c.name) fail("ขั้น 4: ตั้งชื่อปุ่ม");
    return { c, err: e };
  }, [c0, type, name, group, help, where, under, replace, src, off, on, defOn, hit, miss, defPct, hasOpts, rows, defKey, multiOn,
    aroundTouched, before, after, min, max, step, numDef, unit, exNum, textDef, exText]);

  // ---- the card on the right, to try before saving (its value starts again when the choices change)
  const shape = JSON.stringify([type, draft.c.options?.map((o) => o.label), draft.c.min, draft.c.max, draft.c.default]);
  const [tryVal, setTryVal] = useState<{ shape: string; v: unknown } | null>(null);
  const tv = tryVal && tryVal.shape === shape ? tryVal.v : defaultValue(draft.c);
  const say = sayOf(draft.c, tv);
  const tryEx = type === "chance" || type === "weighted" ? "" : exampleOf(draft.c, tv);

  const save = () => {
    if (draft.err) { setShowErr(true); return; }
    onSave(draft.c);
  };

  const exBox = (value: string, set: (s: string) => void, label = "ตัวอย่างผลงานเมื่อใช้แบบนี้") => (
    <label className="ce-ex">{label}<textarea rows={3} value={value} onChange={(e) => set(e.target.value)}
      placeholder="งานจะออกมาหน้าตาแบบไหน (เรื่องสมมติ 2–5 บรรทัด) · Agent ได้ตัวอย่างนี้ไปพร้อมคำสั่ง" /></label>
  );
  const emptyMeans = where === "replace" ? "ว่างไว้ = เอาประโยคเดิมออก" : "ว่างไว้ = ไม่ใส่อะไร";
  const pairBox = (title: string, p: Pair, set: (p: Pair) => void, star?: React.ReactNode) => (
    <div className="ce-choice">
      <div className="ce-choice-head"><b>{title}</b><span className="grow" />{star}</div>
      <label>Agent จะได้คำสั่งว่า<textarea rows={2} value={p.text} placeholder={emptyMeans} onChange={(e) => set({ ...p, text: e.target.value })} /></label>
      <ExampleToggle open={!!p.example}>{exBox(p.example, (s) => set({ ...p, example: s }))}</ExampleToggle>
    </div>
  );

  const pickFromView = () => {
    // spaces at the ends are left out, so the chosen text and the first choice ("แบบเดิม") are the same
    setSelText(view.current ? selectedSource(view.current, lines).trim() : "");
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal ctl-editor" onClick={(e) => e.stopPropagation()}>
        <div className="ce-top">
          <h3>{initial ? `แก้ปุ่ม${initial.name ? `: ${initial.name}` : ""}` : pick ? "ทำปุ่มจากข้อความที่เลือก" : "เพิ่มปุ่ม"}</h3>
          <span className="grow" />
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" onClick={save}>{initial ? "บันทึกปุ่ม" : "เพิ่มปุ่ม"}</button>
        </div>
        <div className="ce-body">
          <div className="ce-form">
            {/* ---- 1. the kind */}
            <section className="ce-step">
              <div className="ce-step-title"><span className="ce-no">1</span>ปุ่มนี้ให้ปรับแบบไหน</div>
              <div className="ce-kinds">
                {KINDS.map((k) => (
                  <button key={k.t} className={`ce-kind${type === k.t ? " on" : ""}`} onClick={() => changeType(k.t)}>
                    <span className="ce-kind-icon">{k.icon}</span><b>{k.name}</b><span className="small muted">{k.what}</span>
                  </button>
                ))}
              </div>
            </section>

            {/* ---- 2. what the Agent gets for each choice */}
            <section className="ce-step">
              <div className="ce-step-title"><span className="ce-no">2</span>
                {type === "number" ? "ประโยคที่ Agent จะได้ และช่วงตัวเลข" : type === "text" ? "ประโยคที่ Agent จะได้" : "แต่ละแบบ บอก Agent ว่าอะไร"}</div>
              {type === "switch" && <>
                {pairBox("ตอนเปิด", on, setOn, <label className="ce-star"><input type="radio" checked={defOn} onChange={() => setDefOn(true)} />ตั้งต้นเป็นแบบนี้</label>)}
                {pairBox("ตอนปิด", off, setOff, <label className="ce-star"><input type="radio" checked={!defOn} onChange={() => setDefOn(false)} />ตั้งต้นเป็นแบบนี้</label>)}
              </>}
              {type === "chance" && <>
                <div className="ce-inline">ตั้งต้นให้ติด <input type="range" min={0} max={100} value={defPct} onChange={(e) => setDefPct(Number(e.target.value))} /><b>{defPct}%</b>
                  <span className="small muted">ของงาน (ทุกงานสุ่มใหม่)</span></div>
                {pairBox("ตอนสุ่มติด", hit, setHit)}
                {pairBox("ตอนสุ่มไม่ติด", miss, setMiss)}
              </>}
              {hasOpts && <>
                {type === "steps" && <div className="small muted ce-note">เรียงจากน้อยไปมาก บนสุด = ซ้ายสุดของแถบเลื่อน</div>}
                {rows.map((r, k) => {
                  const isDef = type === "steps" || type === "select" ? (defKey ? defKey === r.key : k === 0) : false;
                  return (
                    <div key={r.key} className={`ce-choice${isDef ? " def" : ""}`}>
                      <div className="ce-choice-head">
                        <input className="ce-label" value={r.label} placeholder={`ชื่อแบบที่ ${k + 1} (ขึ้นบนปุ่ม) เช่น ${type === "steps" ? ["น้อย", "กลาง", "มาก"][k % 3] : ["สั้น", "ยาว", "ละเอียด"][k % 3]}`}
                          onChange={(e) => setRow(r.key, { label: e.target.value })} />
                        {(type === "steps" || type === "select") && (
                          <label className="ce-star" title="ค่าที่ปุ่มเป็นตอนเริ่ม"><input type="radio" checked={isDef} onChange={() => setDefKey(r.key)} />ตั้งต้น</label>)}
                        {type === "multi" && (
                          <label className="ce-star" title="ติ๊กไว้ตั้งแต่แรก"><input type="checkbox" checked={multiOn.has(r.key)}
                            onChange={(e) => setMultiOn((s) => { const n = new Set(s); if (e.target.checked) n.add(r.key); else n.delete(r.key); return n; })} />ติ๊กไว้ตั้งต้น</label>)}
                        {type === "weighted" && (
                          <label className="ce-star" title="ยิ่งมาก ยิ่งสุ่มได้บ่อย">สัดส่วน<input className="ce-w" type="number" min={0} value={r.weight}
                            onChange={(e) => setRow(r.key, { weight: e.target.value })} /></label>)}
                        <button className="icon-btn" title="เลื่อนขึ้น" disabled={k === 0} onClick={() => moveRow(k, -1)}>▲</button>
                        <button className="icon-btn" title="เลื่อนลง" disabled={k === rows.length - 1} onClick={() => moveRow(k, 1)}>▼</button>
                        <button className="icon-btn" title="ลบแบบนี้" disabled={rows.length <= 1} onClick={() => setRows((rs) => rs.filter((x) => x.key !== r.key))}>✕</button>
                      </div>
                      <label>Agent จะได้คำสั่งว่า<textarea rows={2} value={r.text} placeholder={emptyMeans} onChange={(e) => setRow(r.key, { text: e.target.value })} /></label>
                      <ExampleToggle open={r.showEx}>{exBox(r.example, (s) => setRow(r.key, { example: s }))}</ExampleToggle>
                    </div>
                  );
                })}
                <button className="ce-add" onClick={() => setRows((rs) => [...rs, row()])}>+ เพิ่มอีกแบบ</button>
              </>}
              {(type === "number" || type === "text") && <>
                <div className="ce-sentence">
                  <input value={before} placeholder={type === "number" ? "ข้อความก่อนตัวเลข เช่น หาข่าว" : "ข้อความก่อนสิ่งที่พิมพ์ เช่น เน้นข่าวเรื่อง"}
                    onChange={(e) => { setAroundTouched(true); setAround([e.target.value, after]); }} />
                  <span className="ce-slot">{type === "number" ? "ตัวเลข" : "สิ่งที่พิมพ์"}</span>
                  <input value={after} placeholder={type === "number" ? "ข้อความหลังตัวเลข เช่น ข่าว" : "ข้อความหลัง (ว่างได้)"}
                    onChange={(e) => { setAroundTouched(true); setAround([before, e.target.value]); }} />
                </div>
                {type === "number" && (
                  <div className="ce-grid">
                    <label>น้อยสุด<input type="number" value={min} onChange={(e) => setMin(e.target.value)} /></label>
                    <label>มากสุด<input type="number" value={max} onChange={(e) => setMax(e.target.value)} /></label>
                    <label>เพิ่มทีละ<input type="number" value={step} onChange={(e) => setStep(e.target.value)} /></label>
                    <label>หน่วย (ขึ้นบนปุ่ม)<input value={unit} onChange={(e) => setUnit(e.target.value)} placeholder="ข่าว, วัน" /></label>
                    <label>ค่าตั้งต้น<input type="number" value={numDef} onChange={(e) => setNumDef(e.target.value)} placeholder={min} /></label>
                  </div>
                )}
                {type === "text" && <label>คำที่ใส่ไว้ตั้งต้น<input value={textDef} onChange={(e) => setTextDef(e.target.value)}
                  placeholder={where === "replace" ? "ว่างได้ (ว่าง = ใช้ประโยคเดิม)" : "ว่างได้ (ว่าง = ไม่ใส่อะไร)"} /></label>}
                {type === "number" && (
                  <div className="ce-numex">
                    {exNum.map((x, k) => (
                      <div key={k} className="ce-choice">
                        <div className="ce-choice-head"><b>ตัวอย่างผลงานเมื่อค่าใกล้</b>
                          <input className="ce-w" type="number" value={x.at} onChange={(ev) => setExNum((l) => l.map((y, j) => (j === k ? { ...y, at: ev.target.value } : y)))} />
                          {unit}<span className="grow" />
                          <button className="icon-btn" title="ลบตัวอย่างนี้" onClick={() => setExNum((l) => l.filter((_, j) => j !== k))}>✕</button></div>
                        <textarea rows={3} value={x.text} placeholder="งานจะออกมาหน้าตาแบบไหน (เรื่องสมมติ)" onChange={(ev) => setExNum((l) => l.map((y, j) => (j === k ? { ...y, text: ev.target.value } : y)))} />
                      </div>
                    ))}
                    <button className="ce-add" onClick={() => setExNum((l) => [...l, { at: String(l.length ? max : min), text: "" }])}>+ ใส่ตัวอย่างผลงาน (ไม่บังคับ)</button>
                  </div>
                )}
                {type === "text" && <ExampleToggle open={!!exText}>{exBox(exText, setExText, "ตัวอย่างผลงานเมื่อพิมพ์ใส่")}</ExampleToggle>}
              </>}
            </section>

            {/* ---- 3. where in AGENTS.md */}
            <section className="ce-step">
              <div className="ce-step-title"><span className="ce-no">3</span>ใส่ไว้ตรงไหนในคำสั่งของ Agent</div>
              <div className="ce-where">
                <button className={where === "end" ? "on" : ""} onClick={() => setWhere("end")}><b>ต่อท้ายคำสั่ง</b><span className="small">รวมไว้ท้ายสุด ตามหมวด</span></button>
                <button className={where === "under" ? "on" : ""} onClick={() => { setWhere("under"); if (!under && headings[0]) setUnder(headings[0]); }}>
                  <b>ใต้หัวข้อ</b><span className="small">กดชื่อหัวข้อด้านล่าง</span></button>
                <button className={where === "replace" ? "on" : ""} onClick={() => setWhere("replace")}><b>แทนประโยคเดิม</b><span className="small">ลากคลุมประโยคด้านล่าง</span></button>
              </div>
              {where !== "end" && (
                agentsMd.trim() ? <>
                  <div className="small muted ce-note">{where === "under"
                    ? "คำสั่งเดิมของ Agent: กดที่หัวข้อ (ตัวหนา) ที่อยากให้คำสั่งของปุ่มนี้ไปอยู่ข้างใต้"
                    : "คำสั่งเดิมของ Agent: ใช้เมาส์ลากคลุมประโยคที่อยากให้ปุ่มนี้แทน แล้วกด \"ใช้ประโยคที่เลือก\""}</div>
                  <div className={`ce-src${where === "under" ? " pick-head" : ""}`} ref={view} onMouseUp={where === "replace" ? pickFromView : undefined}>
                    {lines.map((l, i) => {
                      const h = headTitle(l);
                      return <div key={i} data-ln={i} className={`${h ? "h" : ""}${marked.has(i) ? " on" : ""}`}
                        onClick={where === "under" && h ? () => setUnder(h) : undefined}>{l}</div>;
                    })}
                  </div>
                  {where === "replace" && selText && selText !== replace && (
                    <div className="ce-pickbar">เลือกไว้: <q>{selText.length > 80 ? `${selText.slice(0, 80)}…` : selText}</q>
                      <button className="primary" onClick={() => { setReplace(selText); setSelText(""); window.getSelection()?.removeAllRanges(); }}>ใช้ประโยคที่เลือก</button></div>
                  )}
                  {where === "under" && <div className="ce-status">{under ? <>วางใต้หัวข้อ <b>{under}</b>
                    {!headings.includes(under.replace(/^#+/, "").trim()) && <span className="lv-error"> · ✗ ไม่มีหัวข้อนี้ในคำสั่งเดิมแล้ว กดเลือกใหม่</span>}</> : "ยังไม่ได้เลือกหัวข้อ"}</div>}
                  {where === "replace" && (
                    <div className="ce-status">
                      {replace ? (replaceAt >= 0 ? <span className="lv-ok">✓ เจอประโยคนี้ในคำสั่งเดิม (ไฮไลต์ไว้ด้านบน)</span>
                        : <span className="lv-error">✗ ไม่เจอประโยคนี้ในคำสั่งเดิม ลากคลุมใหม่อีกครั้ง</span>) : "ยังไม่ได้เลือกประโยค"}
                      {replace && <details className="ce-raw"><summary>ดู / แก้ประโยคที่จะแทนแบบพิมพ์เอง</summary>
                        <textarea rows={2} value={replace} onChange={(e) => setReplace(e.target.value)} /></details>}
                    </div>
                  )}
                </> : <div className="small lv-warning">Agent นี้ยังไม่มีคำสั่ง (AGENTS.md ว่าง) ใช้ "ต่อท้ายคำสั่ง" ไปก่อน</div>
              )}
            </section>

            {/* ---- 4. name, what it does, group */}
            <section className="ce-step">
              <div className="ce-step-title"><span className="ce-no">4</span>ชื่อปุ่มและคำอธิบาย</div>
              <div className="ce-grid two">
                <label>ชื่อปุ่ม (ขึ้นบนการ์ด)<input value={name} onChange={(e) => setName(e.target.value)} placeholder="เช่น ความยาวข่าว" /></label>
                <label>อยู่ในหมวด<input list="ctl-groups" value={group} onChange={(e) => setGroup(e.target.value)} /></label>
              </div>
              <label>คำอธิบายสั้นๆ ว่าปรับแล้วงานเปลี่ยนอย่างไร (ขึ้นใต้การ์ด)<input value={help} onChange={(e) => setHelp(e.target.value)}
                placeholder={type === "switch" ? "เปิด = … · ปิด = …" : "เช่น มาก = ข่าวยาวและละเอียดขึ้น"} /></label>
              <datalist id="ctl-groups">{groups.map((g) => <option key={g} value={g} />)}</datalist>
              {group.trim() === MAIN_GROUP && (
                <div className="ps-main-note">⭐ ปุ่มในหมวด <b>Main</b> ใช้ร่วมกันทุก Agent ทุกผัง{TEAM ? " ของหัวหน้าและทั้งทีม" : " (รวมทีมที่ใช้เว็บทีม)"} บันทึกแล้วทุก Agent จะมีปุ่มนี้เหมือนกัน (ค่าที่ตั้งยังแยกกันแต่ละกล่อง)</div>
              )}
            </section>
          </div>

          {/* ---- the card as it will be, to try */}
          <aside className="ce-try">
            <div className="ce-step-title">ลองกดดูก่อนบันทึก</div>
            <div className="ce-card">
              <ControlCard c={{ ...draft.c, name: draft.c.name || "(ยังไม่มีชื่อ)" }} value={tv} changed={false} locked={false} selected={false} off={false}
                onToggleOff={() => {}} onChange={(_, v) => setTryVal({ shape, v })} onReset={() => {}} onEdit={() => {}} onDelete={() => {}} onSelect={() => {}} />
            </div>
            <div className="ce-try-lab">Agent จะได้รับ</div>
            <div className={`ps-quote${say || tryEx ? "" : " off"}`}>{say || (tryEx ? "" : where === "replace" ? "(ประโยคเดิมถูกเอาออก)" : "ไม่ใส่อะไร")}
              {tryEx && <div className="ps-quote-ex">ตัวอย่างผลที่ต้องการ (เรื่องสมมติ):<pre>{tryEx}</pre></div>}</div>
            {where === "replace" && replace && (
              <><div className="ce-try-lab">แทนประโยคเดิม</div><div className="ps-quote off ce-was">{replace}</div></>
            )}
            <div className="ce-try-lab">อยู่ตรงไหน</div>
            <div className="small">{whereOf(draft.c)}</div>
            <div className="ce-check">{draft.err
              ? <span className={showErr ? "lv-error" : "muted"}>{showErr ? "⚠ " : "ยังไม่ครบ · "}{draft.err}</span>
              : <span className="lv-ok">✓ พร้อมบันทึก</span>}</div>
          </aside>
        </div>
      </div>
    </div>
  );
}

/** an example box, folded away until it is wanted (examples are optional) */
function ExampleToggle({ open, children }: { open: boolean; children: React.ReactNode }) {
  const [shown, setShown] = useState(open);
  return shown ? <>{children}</> : <button className="link small ce-exbtn" onClick={() => setShown(true)}>+ ใส่ตัวอย่างผลงาน (ไม่บังคับ)</button>;
}
