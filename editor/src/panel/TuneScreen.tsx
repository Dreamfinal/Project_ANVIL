import { memo, useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { TEAM } from "../team/mode";
import type { Control, Executor, PanelDoc, PanelRef, ValuesDoc } from "../types";
import AnalyzeDialog from "./AnalyzeDialog";
import { ClashBar, ClashEditor } from "./Clashes";
import { fixText } from "./clash";
import { ControlBody } from "./ControlCard";
import ControlEditor from "./ControlEditor";
import ImproveDialog from "./ImproveDialog";
import LiveDoc from "./LiveDoc";
import { DEFAULT_GROUP, MAIN_GROUP, TYPE_LABEL, exampleChoices, exampleOf, hasExamples, isRandom, knownType, rollOnce, sayOf, valueOf, valueText, whereOf } from "./model";
import PresetBar from "./PresetBar";
import { usePanel } from "./usePanel";
import VirtualList, { type VirtualListHandle } from "./VirtualList";
import "./tune.css";

/** 🎛 แผงจูน (phase 7 item 204, owner 28 Nov 2026, from the mockup คุณTop tried): two surfaces instead of three.
 *  Left, one strip per skill (a skill is a group of controls): its rank is the big number on the left (importance),
 *  its colour chip says whose it is (Main = every Agent, the rest = this box), its controls are turned in the strip.
 *  Right, AGENTS.md ที่ใช้จริง, always on, marking what the last press changed. Clash rules turn both strips red.
 *  Few words on screen (owner 28 Nov 2026: "text เยอะจนลายตา"): what each mark means lives under "?" and in the
 *  pointer tips; row buttons show when the hand is on the row; rarely used tools sit under "⋯". */

const RAIL = 48, MOD_MIN = 232, HEAD_H = 46, MOD_H = 96, DETAIL_H = 300, GAP_H = 10, ORDER_H = 46, TRAYHEAD_H = 34, TRAY_H = 40;
const skillName = (g: string) => (g === MAIN_GROUP ? "Main" : g);

const SHARED_ICON = <svg viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true"><circle cx="5" cy="5.5" r="2.2" /><circle cx="11" cy="5.5" r="2.2" /><path d="M1.5 13c.5-2.2 2-3.4 3.5-3.4S8 10.8 8.5 13M7.5 13c.5-2.2 2-3.4 3.5-3.4s3 1.2 3.5 3.4" /></svg>;
/** only the shared skill carries a chip; no chip = this box's own skill (said under "?") */
function Scope({ g }: { g: string }) {
  return g === MAIN_GROUP
    ? <span className="tn-scope shared" title="สกิลร่วม: ปุ่มชุดเดียวกันทุก Agent ทุกผัง · ค่าที่หมุนตั้งแยกกันแต่ละกล่อง">{SHARED_ICON}ร่วม</span>
    : null;
}

/** "?": what the marks on this screen mean, so the screen itself can stay quiet */
function HelpDialog({ label, onClose }: { label: string; onClose: () => void }) {
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal tn-help" onClick={(e) => e.stopPropagation()}>
        <h3>อ่านแผงนี้ยังไง</h3>
        <ul>
          <li><b>เลขทางซ้าย = อันดับ</b> บนสุด Agent อ่านก่อน และถือเป็นหลักเมื่อคำสั่งขัดกัน · กด ⇅ จัดลำดับ เพื่อย้าย</li>
          <li><b>ป้ายเขียว <span className="tn-scope shared">{SHARED_ICON}ร่วม</span> = สกิลร่วม (Main)</b> ปุ่มชุดเดียวกันทุก Agent · ไม่มีป้าย = สกิลของกล่องนี้เท่านั้น</li>
          <li><b>หมุน ลาก กด เปลี่ยนเฉพาะ {label} เสมอ</b> “✎ แก้ปุ่ม” ของสกิลร่วมเท่านั้นที่ไปถึง Agent อื่น</li>
          <li><b>กดชื่อปุ่ม</b> เพื่อดูรายละเอียด ตัวอย่างผลงาน และประโยคที่ Agent จะได้รับ · เอาเมาส์ชี้เพื่อดูคำอธิบาย</li>
          <li><b>⏸ พัก</b> เอาทั้งสกิลออกจาก AGENTS.md ค่าและอันดับเก็บไว้ครบ · สวิตช์เล็กข้างชื่อปุ่ม ปิดทีละปุ่ม</li>
          <li><b>สีบนปุ่ม</b> เส้นฟ้าซ้าย = ปรับแล้ว · ลายทอง = ปุ่มสุ่ม · แดง = ใช้ไม่ได้หรือขัดกัน</li>
          <li><b>⋯</b> เก็บเครื่องมือที่ใช้ไม่บ่อย: กฎขัดกัน ให้ AI วิเคราะห์ ปรับปรุงแผง เพิ่มปุ่ม คืนค่าทั้งแผง</li>
        </ul>
        <div className="row-btns"><span className="grow" /><button className="primary" onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}

type Row =
  | { kind: "gap" }
  | { kind: "head"; g: string; rank: number; n: number; changed: number; closed: boolean; bottom: boolean }
  | { kind: "mods"; g: string; items: Control[]; bottom: boolean }
  | { kind: "detail"; g: string; c: Control; bottom: boolean }
  | { kind: "order"; g: string; rank: number; n: number }
  | { kind: "trayhead"; n: number }
  | { kind: "tray"; g: string; back: number; n: number };

/** one control in a strip: drawn again only when its own value or state changes */
const ControlModule = memo(function ControlModule({ c, value, changed, problem, clash, locked: lockedAll, selected, off, flash, onChange, onToggleOff, onReset, onOpen }: {
  c: Control; value: unknown; changed: boolean; problem?: string; clash?: string; locked: boolean; selected: boolean; off: boolean; flash: boolean;
  onChange: (id: string, v: unknown) => void; onToggleOff: (id: string) => void; onReset: (id: string) => void;
  /** the name pressed: the control's details open under its row (turning it does not open them) */
  onOpen: (id: string) => void;
}) {
  const locked = lockedAll || off;
  const known = knownType(c.type), random = isRandom(c);
  const say = known ? sayOf(c, value) : "";
  const tip = c.help?.trim();
  return (
    <div className={`tn-mod${changed ? " changed" : ""}${random ? " random" : ""}${selected ? " selected" : ""}${off ? " is-off" : ""}${clash ? " clash" : ""}${flash ? " flash" : ""}`}
      data-ctrl={c.id}>
      <div className="tn-mhead">
        <span className="tn-mname" role="button" tabIndex={0} onClick={() => onOpen(c.id)} onKeyDown={(e) => { if (e.key === "Enter") onOpen(c.id); }}
          title={`${c.name}${tip ? `\n${tip}` : ""}${say ? `\n\nAgent จะได้รับ: ${say}` : ""}\n\nกดชื่อเพื่อดูรายละเอียด${known && hasExamples(c) ? " และตัวอย่างผลงานของแต่ละค่า" : ""}`}>{random ? "🎲 " : ""}{c.name}</span>
        {changed && !locked && <button className="icon-btn reset" title="คืนค่าเริ่มต้น" onClick={(e) => { e.stopPropagation(); onReset(c.id); }}>↺</button>}
        <button className={`tn-use${off ? "" : " on"}`} disabled={lockedAll} role="switch" aria-checked={!off} aria-label={off ? "ปุ่มนี้ปิดอยู่" : "ปุ่มนี้ใช้อยู่"}
          title={off ? "ปุ่มนี้ปิดอยู่: ไม่ใส่อะไรลง AGENTS.md · กดเพื่อเปิดใช้" : "กดเพื่อปิดปุ่มนี้ (ไม่ใส่อะไรลง AGENTS.md ค่าที่ตั้งยังจำไว้)"}
          onClick={(e) => { e.stopPropagation(); onToggleOff(c.id); }}><i /></button>
      </div>
      <div className="tn-mbody">{known ? <ControlBody c={c} value={value} locked={locked} set={(v) => onChange(c.id, v)} /> : <span className="muted small">ชนิดที่ยังไม่รองรับ: {c.type}</span>}</div>
      {/* a line under the control only when something is wrong; what the Agent gets is in the name's tip and in AGENTS.md */}
      {clash ? <div className="tn-msay clash" title={clash}>→ {clash}</div>
        : problem ? <div className="tn-msay bad" title={problem}>⚠ {problem}</div>
        : off ? <div className="tn-msay">ปิดอยู่</div> : null}
    </div>
  );
});

export default function TuneScreen({ label, agentsMd, panel, locked, lockReason, onSaved, onClose, executor, requires = [], onOldScreen }: {
  label: string; agentsMd: string; panel: PanelRef; locked: boolean; lockReason: string;
  onSaved: (ref: PanelRef) => void; onClose: () => void; executor?: Executor; requires?: string[];
  /** ชั่วคราว (item 204): back to the old panel screen while คุณTop tries this one */
  onOldScreen?: () => void;
}) {
  const [showDoc, setShowDoc] = useState(true);
  const P = usePanel({ panel, agentsMd, onSaved, showText: showDoc });
  const { doc, vals, values, controls, allGroups, offSet, pausedSet, byId, changedIds, randoms, rules, build } = P;
  const [search, setSearch] = useState("");
  const q = useDeferredValue(search.trim().toLowerCase());
  const [filter, setFilter] = useState<"" | "changed" | "bad" | "random" | "off">("");
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  const [sel, setSel] = useState<string | null>(null);
  const [reorder, setReorder] = useState(false);
  const [editing, setEditing] = useState<Control | "new" | null>(null);
  const [pickFor, setPickFor] = useState<string | undefined>(undefined);
  const [analyzing, setAnalyzing] = useState(false);
  const [improving, setImproving] = useState(false);
  const [rulesOpen, setRulesOpen] = useState(false);
  const [moreOpen, setMoreOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [flash, setFlash] = useState<{ id: string; at: number } | null>(null);
  const [toast, setToast] = useState<{ text: string; undo: boolean; at: number } | null>(null);
  const [width, setWidth] = useState(900);
  const list = useRef<VirtualListHandle>(null);
  useEffect(() => { if (!toast) return; const t = window.setTimeout(() => setToast(null), 7000); return () => window.clearTimeout(t); }, [toast]);
  const say = (text: string, undo = false) => setToast({ text, undo, at: Date.now() });

  // "ปรับปรุงแผง" keeps the panel it replaced so "↺ ย้อนกลับแผงเดิม" can bring it back (same key as the old screen)
  const UNDO_KEY = `anvil.improve.undo.${label}`;
  const [undoImp, setUndoImp] = useState<{ controls: PanelRef["controls"]; values: PanelRef["values"]; count: number } | null>(() => {
    try { return JSON.parse(localStorage.getItem(UNDO_KEY) || "null"); } catch { return null; }
  });
  const keepUndoImp = (u: typeof undoImp) => {
    setUndoImp(u);
    try { if (u) localStorage.setItem(UNDO_KEY, JSON.stringify(u)); else localStorage.removeItem(UNDO_KEY); } catch { /* ignore */ }
  };
  const undoImprove = async () => {
    if (!undoImp || !window.confirm(`กลับไปใช้แผงก่อนกด "ปรับปรุงแผง" (${undoImp.count} ปุ่ม) พร้อมค่าที่ตั้งไว้ตอนนั้น?\nสิ่งที่แก้บนแผงหลังจากนั้นจะหายไปด้วย`)) return;
    try {
      const [d, v] = await Promise.all([P.load<PanelDoc>(undoImp.controls), P.load<ValuesDoc>(undoImp.values)]);
      await P.saveDoc(d, { schema: "anvil-panel-values/1", values: { ...(v.values ?? {}) }, presets: v.presets ?? [], preset: v.preset ?? null,
        off: Array.isArray(v.off) ? v.off : [], paused: Array.isArray(v.paused) ? v.paused : [] });
      keepUndoImp(null);
    } catch (e) { P.setSaveErr(`ย้อนกลับไม่ได้: ${(e as Error).message}`); }
  };

  // ---- skills: the active ones in rank order, the paused ones in the tray (each keeps its place)
  const active = useMemo(() => allGroups.filter((g) => !pausedSet.has(g)), [allGroups, pausedSet]);
  const rankOf = useCallback((g: string) => active.indexOf(g) + 1 || allGroups.indexOf(g) + 1, [active, allGroups]);
  const problems = build?.problems ?? {};
  const index = useMemo(() => controls.map((c) => `${c.name} ${c.group ?? ""} ${c.help ?? ""} ${c.type}`.toLowerCase()), [controls]);
  const shown = useMemo(() => controls.filter((c, i) => (!q || index[i].includes(q))
    && (filter !== "changed" || changedIds.has(c.id)) && (filter !== "bad" || !!problems[c.id])
    && (filter !== "random" || isRandom(c)) && (filter !== "off" || offSet.has(c.id))), [controls, index, q, filter, changedIds, problems, offSet]);
  const byGroup = useMemo(() => {
    const m = new Map<string, Control[]>();
    for (const c of shown) { const g = c.group || DEFAULT_GROUP; if (!m.has(g)) m.set(g, []); m.get(g)!.push(c); }
    return m;
  }, [shown]);
  const countBy = (pred: (c: Control) => boolean) => {
    const m = new Map<string, number>();
    for (const c of controls) if (pred(c)) { const g = c.group || DEFAULT_GROUP; m.set(g, (m.get(g) ?? 0) + 1); }
    return m;
  };
  const changedBy = useMemo(() => countBy((c) => changedIds.has(c.id)), [controls, changedIds]); // eslint-disable-line react-hooks/exhaustive-deps
  const sizeBy = useMemo(() => countBy(() => true), [controls]); // eslint-disable-line react-hooks/exhaustive-deps

  // ---- clashes that hold now (the server's answer): the notes on both controls and both strips
  const activeClash = build?.clashes ?? [];
  const clashNote = useMemo(() => {
    const m = new Map<string, string>();
    for (const r of rules) {
      if (!activeClash.includes(r.id)) continue;
      for (const [s, o] of [[r.a, r.b], [r.b, r.a]] as const) {
        const oc = byId.get(o.control), c = byId.get(s.control);
        if (oc && c) m.set(s.control, fixText(c, s));
      }
    }
    return m;
  }, [rules, activeClash, byId]);
  const clashGroups = useMemo(() => new Set([...clashNote.keys()].map((id) => byId.get(id)?.group || DEFAULT_GROUP)), [clashNote, byId]);

  // ---- the virtual rows
  const perRow = Math.max(1, Math.floor((width - RAIL - 26) / MOD_MIN));
  const { rows, heights, headAt } = useMemo(() => {
    const rows: Row[] = [{ kind: "gap" }], heights: number[] = [4], headAt = new Map<string, number>();
    const push = (r: Row, h: number) => { rows.push(r); heights.push(h); };
    active.forEach((g, k) => {
      if (reorder) { headAt.set(g, rows.length); push({ kind: "order", g, rank: k + 1, n: sizeBy.get(g) ?? 0 }, ORDER_H); push({ kind: "gap" }, 6); return; }
      const cs = byGroup.get(g);
      if (!cs) return;
      const closed = collapsed.has(g);
      headAt.set(g, rows.length);
      push({ kind: "head", g, rank: k + 1, n: cs.length, changed: changedBy.get(g) ?? 0, closed, bottom: closed }, HEAD_H);
      if (!closed) {
        for (let i = 0; i < cs.length; i += perRow) {
          const items = cs.slice(i, i + perRow), end = i + perRow >= cs.length;
          const selHere = !!sel && items.some((c) => c.id === sel);
          push({ kind: "mods", g, items, bottom: end && !selHere }, MOD_H);
          if (selHere) push({ kind: "detail", g, c: byId.get(sel!)!, bottom: end }, DETAIL_H);
        }
      }
      push({ kind: "gap" }, GAP_H);
    });
    const paused = allGroups.filter((g) => pausedSet.has(g));
    if (paused.length) push({ kind: "trayhead", n: paused.length }, TRAYHEAD_H);
    for (const g of paused) push({ kind: "tray", g, back: allGroups.slice(0, allGroups.indexOf(g)).filter((x) => !pausedSet.has(x)).length + 1, n: sizeBy.get(g) ?? 0 }, TRAY_H);
    push({ kind: "gap" }, 40);
    return { rows, heights, headAt };
  }, [active, allGroups, pausedSet, byGroup, collapsed, changedBy, sizeBy, perRow, sel, reorder, byId]);

  // ---- actions
  const open = useCallback((id: string) => setSel((s) => (s === id ? null : id)), []);
  const goCtrl = (id: string) => {
    const c = byId.get(id);
    if (!c) return;
    const g = c.group || DEFAULT_GROUP;
    setReorder(false); setSearch(""); setFilter("");
    setCollapsed((s) => { if (!s.has(g)) return s; const n = new Set(s); n.delete(g); return n; });
    setSel(id);
    setFlash({ id, at: Date.now() });
    window.setTimeout(() => list.current?.scrollToIndex(Math.max(0, (headAt.get(g) ?? 0) - 1)), 0);
  };
  const pause = (g: string) => {
    P.setPaused(g, true);
    if (sel && (byId.get(sel)?.group || DEFAULT_GROUP) === g) setSel(null);
    say(`พัก “${skillName(g)}” แล้ว${g === MAIN_GROUP ? " เฉพาะตัวนี้ · Agent อื่นยังใช้ต่อ" : ""}`, true);
  };
  const resume = (g: string) => { P.setPaused(g, false); say(`เปิด “${skillName(g)}” กลับที่อันดับเดิม`, true); };
  const resetGroup = (g: string) => {
    const ids = controls.filter((c) => (c.group || DEFAULT_GROUP) === g && changedIds.has(c.id)).map((c) => c.id);
    if (ids.length && window.confirm(`คืนค่าเริ่มต้น ${ids.length.toLocaleString()} ปุ่มในสกิล "${skillName(g)}"?`)) P.resetIds(ids, `คืนค่าสกิล “${skillName(g)}”`);
  };
  const rename = (g: string) => {
    const n = window.prompt(`ชื่อใหม่ของสกิล "${g}"`, g)?.trim().slice(0, 60);
    if (!n || n === g) return;
    if (n === MAIN_GROUP) { window.alert(`"${MAIN_GROUP}" เป็นชื่อของสกิลที่ทุก Agent ใช้ร่วมกัน ใช้ชื่ออื่นนะ`); return; }
    if (allGroups.includes(n) && !window.confirm(`มีสกิล "${n}" อยู่แล้ว รวมปุ่มของ "${g}" เข้าไปในสกิลนั้นเลยไหม?`)) return;
    P.renameGroup(g, n);
  };
  /** move among the active skills; paused ones keep their place in the order */
  const moveActive = (g: string, to: number) => {
    const act = active.filter((x) => x !== g);
    act.splice(Math.max(0, Math.min(to, act.length)), 0, g);
    const target = allGroups.map((x) => (pausedSet.has(x) ? x : null));
    let k = 0;
    const order = target.map((x) => x ?? act[k++]);
    P.moveGroup(g, order.indexOf(g));
    if (activeClash.length > 0) say(`ย้าย “${skillName(g)}” ไปอันดับ ${act.indexOf(g) + 1} · ยังขัดกันอยู่จนกว่าจะแก้ค่า`, true);
  };
  const roll = () => {
    const take = randoms.slice(0, 6);
    say(take.length ? `🎲 ทอยลองดู: ${take.map((c) => `${c.name}: ${rollOnce(c, valueOf(c, values))}`).join(" · ")}${randoms.length > take.length ? ` · และอีก ${(randoms.length - take.length).toLocaleString()} ปุ่ม` : ""}` : "แผงนี้ไม่มีปุ่มสุ่ม");
  };
  const close = async () => {
    if (P.dirtyNow.current && !(await P.saveVals())) return;
    onClose();
  };

  // drag to reorder (reorder mode)
  const drag = useRef<string | null>(null);
  const [drop, setDrop] = useState<{ g: string; before: boolean } | null>(null);

  const renderRow = (i: number) => {
    const r = rows[i];
    switch (r.kind) {
      case "gap": return null;
      case "trayhead": return <div className="tn-trayhead" title="ไม่ถูกส่งให้ Agent · ค่าและอันดับเก็บไว้ครบ">⏸ พักไว้ {r.n.toLocaleString()}</div>;
      case "tray": return (
        <div className="tn-tray">
          <span className="tn-name" title={`${r.n.toLocaleString()} ปุ่ม`}>{skillName(r.g)}</span><Scope g={r.g} />
          <span className="grow" />{!locked && <button onClick={() => resume(r.g)} title={`กลับไปอันดับ ${r.back} พร้อมค่าเดิม`}>เปิดกลับ</button>}
        </div>
      );
      case "order": {
        const clash = clashGroups.has(r.g);
        return (
          <div className={`tn-row top bottom tn-order${clash ? " clash" : ""}${drag.current === r.g ? " dragging" : ""}${drop?.g === r.g ? (drop.before ? " drop-before" : " drop-after") : ""}`}
            draggable={!locked}
            onDragStart={(e) => { drag.current = r.g; e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", r.g); }}
            onDragEnd={() => { drag.current = null; setDrop(null); }}
            onDragOver={(e) => { if (!drag.current || drag.current === r.g) return; e.preventDefault(); const b = e.currentTarget.getBoundingClientRect(); setDrop({ g: r.g, before: e.clientY < b.top + b.height / 2 }); }}
            onDrop={(e) => {
              e.preventDefault();
              const g = drag.current; drag.current = null;
              if (!g || !drop) { setDrop(null); return; }
              const rest = active.filter((x) => x !== g);
              moveActive(g, rest.indexOf(drop.g) + (drop.before ? 0 : 1));
              setDrop(null);
            }}>
            <div className="tn-rail">{r.rank}</div>
            <div className="tn-head">
              <span className="tn-grip" aria-hidden="true">⋮⋮</span><span className="tn-name" title={`${r.n.toLocaleString()} ปุ่ม`}>{skillName(r.g)}</span><Scope g={r.g} />
              {clash && (() => { const win = r.rank === Math.min(...[...clashGroups].map(rankOf));
                return <span className="tn-clashhint" title={win ? "มีคำสั่งขัดกัน · อยู่สูงกว่า Agent ถือสกิลนี้" : "มีคำสั่งขัดกัน · อยู่ต่ำกว่า"}>⚔ {win ? "ชนะ" : "แพ้"}</span>; })()}
              {!locked && <span className="tn-actions">
                <button disabled={r.rank === 1} onClick={() => moveActive(r.g, r.rank - 2)} aria-label="เลื่อนขึ้น">▲</button>
                <button disabled={r.rank === active.length} onClick={() => moveActive(r.g, r.rank)} aria-label="เลื่อนลง">▼</button>
              </span>}
            </div>
          </div>
        );
      }
      case "head": {
        const clash = clashGroups.has(r.g);
        return (
          <div className={`tn-row top${r.bottom ? " bottom" : ""}${clash ? " clash" : ""}`}>
            <div className="tn-rail" title={`อันดับ ${r.rank} · ${r.rank === 1 ? "Agent อ่านก่อนสุด และถือเป็นหลักเมื่อคำสั่งขัดกัน" : "อันดับสูงกว่าชนะเมื่อคำสั่งขัดกัน"}`}>{r.rank}</div>
            <div className="tn-head">
              <button className="tn-toggle" aria-label={r.closed ? "กางสกิลนี้" : "พับสกิลนี้"} onClick={() => setCollapsed((s) => { const n = new Set(s); if (n.has(r.g)) n.delete(r.g); else n.add(r.g); return n; })}>{r.closed ? "▸" : "▾"}</button>
              <span className="tn-name" title={`${r.n.toLocaleString()} ปุ่ม${r.changed ? ` · ปรับแล้ว ${r.changed.toLocaleString()}` : ""}`}>{skillName(r.g)}</span><Scope g={r.g} />
              {r.closed && <span className="tn-count">{r.n.toLocaleString()} ปุ่ม</span>}
              {!locked && <span className="tn-actions">
                {r.changed > 0 && <button className="ghost" title={`คืนค่าเริ่มต้น ${r.changed.toLocaleString()} ปุ่มที่ปรับในสกิลนี้`} onClick={() => resetGroup(r.g)}>↺ คืนค่า</button>}
                {r.g !== MAIN_GROUP && <button className="ghost" title="เปลี่ยนชื่อสกิล" onClick={() => rename(r.g)}>✎ ชื่อ</button>}
                <button className="ghost" onClick={() => pause(r.g)} title={r.g === MAIN_GROUP ? "พักเฉพาะ Agent ตัวนี้ · Agent อื่นยังใช้ต่อ" : "เอาออกจาก AGENTS.md เก็บค่าและอันดับไว้"}>⏸ พัก</button>
              </span>}
            </div>
          </div>
        );
      }
      case "mods": return (
        <div className={`tn-row${r.bottom ? " bottom" : ""}${clashGroups.has(r.g) ? " clash" : ""}`}>
          <div className="tn-rail" />
          <div className="tn-mods" style={{ gridTemplateColumns: `repeat(${perRow}, minmax(0, 1fr))` }}>
            {r.items.map((c) => (
              <ControlModule key={c.id} c={c} value={valueOf(c, values)} changed={changedIds.has(c.id)} problem={problems[c.id]} clash={clashNote.get(c.id)}
                locked={locked} selected={sel === c.id} off={offSet.has(c.id)} flash={flash?.id === c.id && Date.now() - flash.at < 3500}
                onChange={P.change} onToggleOff={P.toggleOff} onReset={P.reset} onOpen={open} />
            ))}
          </div>
        </div>
      );
      case "detail": return (
        <div className={`tn-row${r.bottom ? " bottom" : ""}${clashGroups.has(r.g) ? " clash" : ""}`}>
          <div className="tn-rail" />
          {detail(r.c)}
        </div>
      );
    }
  };

  function detail(c: Control) {
    const v = valueOf(c, values), known = knownType(c.type);
    const ch = known ? exampleChoices(c) : [];
    const s = known ? sayOf(c, v) : "", ex = known && !isRandom(c) ? exampleOf(c, v) : "";
    return (
      <div className="tn-detail">
        <h4>{c.name}
          <span className={`badge${isRandom(c) ? " rnd" : ""}`}>{known ? TYPE_LABEL[c.type as keyof typeof TYPE_LABEL] : `ยังไม่รองรับ: ${c.type}`}</span>
          {changedIds.has(c.id) && <span className="badge changed">ปรับแล้ว</span>}
          {offSet.has(c.id) && <span className="badge warn">ปิดอยู่</span>}
          <span className="grow" />
          <button className="link small" onClick={() => setSel(null)}>✕ ปิดรายละเอียด</button>
        </h4>
        {c.help && <p className="small muted wide" style={{ margin: 0 }}>{c.help}</p>}
        {problems[c.id] && <div className="ps-problem wide">⚠ {problems[c.id]}</div>}
        <div className="field"><label>ค่าตอนนี้</label>{valueText(c, v)} <span className="muted small">· ค่าเริ่มต้น {valueText(c, valueOf(c, {}))}</span></div>
        <div className="field"><label>อยู่ตรงไหนใน AGENTS.md</label>{whereOf(c)}</div>
        <div className="field wide"><label>Agent จะได้รับ</label>
          {offSet.has(c.id) ? <div className="ps-quote off">ไม่ใส่อะไร (ปุ่มนี้ปิดอยู่)</div>
            : <div className={`ps-quote${s || ex ? "" : " off"}`}>{s || (ex ? "" : "ไม่ใส่อะไร (ปิดหรือว่างอยู่)")}
              {ex && <div className="ps-quote-ex">ตัวอย่างผลที่ต้องการ (เรื่องสมมติ):<pre>{ex}</pre></div>}</div>}
        </div>
        {ch.length > 0 && (
          <div className="field wide"><label>ตัวอย่างผลงาน{ch.some((x) => x.value !== undefined) && !locked ? " · กดเพื่อเลือกค่านั้น" : ""}</label>
            <div className="ps-examples">
              {ch.map((x) => {
                const now = x.now(v), pick = x.value !== undefined && !locked && !now;
                return (
                  <div key={x.key} className={`ps-example${now ? " now" : ""}${pick ? " pick" : ""}`} onClick={pick ? () => P.change(c.id, x.value) : undefined}>
                    <div className="ps-example-lab">{x.label}{now && <span className="now-tag">ตอนนี้</span>}</div>
                    <pre>{x.example}</pre>
                  </div>
                );
              })}
            </div>
          </div>
        )}
        {!locked && <div className="row-btns">
          <button onClick={() => P.reset(c.id)} disabled={!changedIds.has(c.id)}>↺ คืนค่าเริ่มต้น</button>
          <button onClick={() => setEditing(c)}>✎ แก้ปุ่ม{c.group === MAIN_GROUP ? " (ทุก Agent)" : ""}</button>
          <button className="danger" onClick={() => { P.del(c.id); setSel(null); }}>✕ ลบ</button>
          {isRandom(c) && <button onClick={() => say(`🎲 ${c.name}: ${rollOnce(c, v)}`)}>🎲 ทอยลองดู</button>}
        </div>}
      </div>
    );
  }

  const nProblems = Object.keys(problems).length;
  const changedCount = changedIds.size;
  const offCount = useMemo(() => controls.filter((c) => offSet.has(c.id)).length, [controls, offSet]);
  // filter chips show only when there is something to filter, so an ordinary panel shows none
  const F = (k: typeof filter, text: string, n: number) => (n > 0 || filter === k) && (
    <button key={k} className={`tn-chip${filter === k ? " on" : ""}`} onClick={() => setFilter(filter === k ? "" : k)} title="แสดงเฉพาะปุ่มกลุ่มนี้ · กดอีกครั้งเพื่อแสดงทั้งหมด">{text} {n.toLocaleString()}</button>);
  const filters = [F("changed", "ปรับแล้ว", changedCount), F("bad", "⚠ ใช้ไม่ได้", nProblems), F("random", "🎲 สุ่ม", randoms.length), F("off", "ปิดอยู่", offCount)].filter(Boolean);
  /** a tool under "⋯": the menu closes when one is picked */
  const M = (text: string, run: () => void, opts: { title?: string; disabled?: boolean } = {}) => (
    <button role="menuitem" title={opts.title} disabled={opts.disabled} onClick={() => { setMoreOpen(false); run(); }}>{text}</button>);

  return createPortal(
    <div className="tune-screen">
      <div className="tn-top">
        <b className="tn-title">{label}</b><span className="tn-sub">แผงจูน</span>
        {activeClash.length > 0 ? <span className="tn-chip bad">⚠ ขัดกัน {activeClash.length.toLocaleString()}</span>
          : rules.length > 0 ? <span className="tn-chip good" title={`ตรวจตามกฎ ${rules.length.toLocaleString()} ข้อ`}>✓ ไม่มีคำสั่งขัดกัน</span> : null}
        <input className="tn-search" placeholder="ค้นหาปุ่ม" title="ค้นจากชื่อปุ่ม ชื่อสกิล และคำอธิบาย" value={search} onChange={(e) => setSearch(e.target.value)} />
        {vals && <PresetBar vals={vals} locked={locked} onChange={P.setPreset} />}
        <span className="grow" />
        <span className={`small ${P.saveErr ? "lv-error" : P.dirty ? "lv-warning" : "muted"}`}>{P.saveErr || (P.dirty ? "● ยังไม่บันทึก" : "✓ บันทึกแล้ว")}</span>
        <div className="tn-tools">
          {!locked && <button onClick={P.undo} disabled={!P.canUndo} title="ย้อนการกดครั้งล่าสุด (ค่า การพัก และอันดับ)">↶ เลิกทำ</button>}
          {!locked && <button className={reorder ? "primary" : ""} onClick={() => setReorder((x) => !x)}>{reorder ? "✓ เสร็จ" : "⇅ จัดลำดับ"}</button>}
          <div className="tn-morewrap">
            <button className="tn-icon" aria-haspopup="menu" aria-expanded={moreOpen} title="เครื่องมืออื่น" onClick={() => setMoreOpen((x) => !x)}>⋯</button>
            {moreOpen && <>
              <div className="tn-menuback" onClick={() => setMoreOpen(false)} />
              <div className="tn-menu" role="menu">
                {M(`⚔ กฎคำสั่งขัดกัน${rules.length ? ` (${rules.length.toLocaleString()})` : ""}`, () => setRulesOpen(true), { title: "ปุ่มไหนค่าไหน สั่งตรงข้ามกับปุ่มไหนค่าไหน" })}
                {!locked && executor && M("🤖 ให้ AI วิเคราะห์", () => setAnalyzing(true), { disabled: !doc || !agentsMd.trim(),
                  title: agentsMd.trim() ? `ให้ AI อ่าน AGENTS.md แล้วสร้างปุ่มให้${TEAM ? " · ทำบนเครื่องรับงานของคุณ ใช้โควตา Codex ของคุณ" : ""}` : "ยังไม่มี AGENTS.md" })}
                {!TEAM && !locked && executor && controls.length > 0 && M("✨ ปรับปรุงแผง", () => setImproving(true), { disabled: !doc || !agentsMd.trim(),
                  title: "เอาแผงที่มีอยู่มาทำให้อ่านรู้เรื่องขึ้น: ชื่อชัด คำอธิบายบอกผล มีตัวอย่างทุกค่า" })}
                {!locked && undoImp && M("↺ ย้อนกลับแผงเดิม", () => void undoImprove(), { title: `กลับไปใช้แผงก่อนกด "ปรับปรุงแผง" (${undoImp.count} ปุ่ม)` })}
                {!locked && M("+ เพิ่มปุ่ม", () => setEditing("new"))}
                {randoms.length > 0 && M(`🎲 ทอยปุ่มสุ่มลองดู (${randoms.length.toLocaleString()})`, roll)}
                {!locked && M("↺ คืนค่าทั้งแผง", () => { if (window.confirm("คืนค่าเริ่มต้นทุกปุ่มบนแผง? (ปุ่มที่ปิดไว้และสกิลที่พักไว้จะเปิดกลับด้วย)")) P.resetAll(); },
                  { disabled: !changedCount && !offCount && !pausedSet.size })}
                {onOldScreen && M("แผงแบบเดิม (ชั่วคราว)", onOldScreen, { title: "ชั่วคราว ระหว่างลองแผงแบบใหม่" })}
              </div>
            </>}
          </div>
          <button className="tn-icon ghost" title="อ่านแผงนี้ยังไง" aria-label="อ่านแผงนี้ยังไง" onClick={() => setHelpOpen(true)}>?</button>
          <button onClick={close}>ปิด</button>
        </div>
      </div>
      {locked && <div className="ps-lock">🔒 {lockReason}</div>}
      {(P.loadErr || P.buildErr) && <div className="form-error">{P.loadErr || `ประกอบ AGENTS.md ไม่ได้: ${P.buildErr}`}</div>}
      {/* a Server from before item 204 answers without these: pausing and the clash check would do nothing there */}
      {build && !("paused" in build) && <div className="form-error">Server ยังเป็นรุ่นก่อนแผงจูน ต้องเปิด Server ใหม่ก่อน ปุ่ม “พัก” และคำเตือนคำสั่งขัดกันจึงจะทำงาน (หมุนปรับค่าได้ตามปกติ)</div>}
      <div className={`tn-work${showDoc ? "" : " no-doc"}`}>
        <section className="tn-tune" aria-label="สกิลและตัวปรับ">
          {filters.length > 0 && <div className="tn-filters"><span>แสดงเฉพาะ</span>{filters}</div>}
          <ClashBar rules={rules} active={activeClash} problems={build?.clash_problems ?? {}} byId={byId} values={values} rankOf={rankOf}
            onGo={goCtrl} onEdit={() => setRulesOpen(true)} />
          {reorder && <div className="tn-tip">ลากขึ้นลง หรือกด ▲ ▼ · อยู่สูงกว่าชนะเมื่อขัดกัน</div>}
          <div className="tn-list">
            {!doc && !P.loadErr && <div className="muted ps-empty">กำลังเปิดแผง…</div>}
            {doc && controls.length === 0 && <div className="muted ps-empty">{locked ? "ยังไม่มีปุ่ม" : <>
              <div>ยังไม่มีปุ่ม · ลากคลุมประโยคใน AGENTS.md ทางขวาเพื่อทำเป็นปุ่มก็ได้</div>
              <div className="row-btns">
                {executor && <button className="primary" onClick={() => setAnalyzing(true)} disabled={!agentsMd.trim()}>🤖 ให้ AI วิเคราะห์</button>}
                <button onClick={() => setEditing("new")}>+ เพิ่มปุ่ม</button>
              </div></>}</div>}
            {doc && controls.length > 0 && <VirtualList ref={list} heights={heights} render={renderRow} onWidth={setWidth} />}
          </div>
        </section>
        {showDoc
          ? <LiveDoc build={build} press={P.press} label={label} locked={locked} agentsMd={agentsMd}
              nowValue={(id) => { const c = byId.get(id); return c ? valueText(c, valueOf(c, values)) : undefined; }}
              onHide={() => setShowDoc(false)} onPick={(t) => { setPickFor(t); setEditing("new"); }} />
          : <button className="tn-docside" onClick={() => setShowDoc(true)}>AGENTS.md ที่ใช้จริง ◂</button>}
      </div>
      <div className="tn-foot" title={P.openMs !== null ? `เปิดแผงใน ${(P.openMs / 1000).toFixed(2)} วินาที` : undefined}>
        {nProblems ? <span className="lv-error">⚠ ใช้ไม่ได้ {nProblems.toLocaleString()} ปุ่ม</span> : <span className="lv-ok">✓ ทุกปุ่มใช้ได้</span>}
        <span className="muted">{controls.length.toLocaleString()} ปุ่ม</span>
      </div>
      {toast && (
        <div className="tn-toast" key={toast.at} role="status">
          <span>{toast.text}</span>
          {toast.undo && P.canUndo && <button onClick={() => { P.undo(); setToast({ text: "เลิกทำแล้ว", undo: false, at: Date.now() }); }}>เลิกทำ</button>}
        </div>
      )}
      {helpOpen && <HelpDialog label={label} onClose={() => setHelpOpen(false)} />}
      {rulesOpen && <ClashEditor rules={rules} active={activeClash} problems={build?.clash_problems ?? {}} controls={controls} locked={locked}
        onSave={P.setRules} onClose={() => setRulesOpen(false)} />}
      {analyzing && executor && doc && (
        <AnalyzeDialog label={label} executor={executor} requires={requires} current={doc.controls} onClose={() => setAnalyzing(false)}
          onApply={(cs, removed) => {
            const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
            if (nv) for (const id of removed) delete nv.values[id];
            void P.saveDoc({ ...doc, controls: cs }, nv);
            setAnalyzing(false);
          }} />
      )}
      {improving && executor && doc && (
        <ImproveDialog label={label} executor={executor} requires={requires} doc={doc} onClose={() => setImproving(false)}
          onApply={(next, removed) => {
            keepUndoImp({ controls: P.ctrlRef, values: P.valRef, count: doc.controls.length });
            const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
            if (nv) for (const id of removed) delete nv.values[id];
            void P.saveDoc({ ...doc, controls: next }, nv);
            setImproving(false);
          }} />
      )}
      {editing && (
        <ControlEditor initial={editing === "new" ? null : editing} groups={[...new Set([MAIN_GROUP, ...controls.map((c) => c.group || DEFAULT_GROUP)])]}
          agentsMd={agentsMd} pick={editing === "new" ? pickFor : undefined}
          onSave={(c) => { if (P.saveControl(c)) { setEditing(null); setPickFor(undefined); } }}
          onClose={() => { setEditing(null); setPickFor(undefined); }} />
      )}
    </div>,
    document.body,
  );
}
