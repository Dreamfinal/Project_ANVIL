import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "../api";
import { TEAM } from "../team/mode";
import type { BlobRef, Control, Executor, PanelBuild, PanelDoc, PanelRef, ValuesDoc } from "../types";
import ControlCard from "./ControlCard";
import AnalyzeDialog from "./AnalyzeDialog";
import ImproveDialog from "./ImproveDialog";
import PresetBar from "./PresetBar";
import ControlEditor, { selectedSource } from "./ControlEditor";
import { DEFAULT_GROUP, MAIN_GROUP, TYPE_LABEL, emptyPanel, exampleChoices, orderGroups, exampleOf, isChanged, isRandom, knownType, rollOnce, sayOf, valueOf, valueText, whereOf } from "./model";
import VirtualList, { type VirtualListHandle } from "./VirtualList";
import { setMainCount } from "./mainCount";

// card rows sit inside a dashed group frame (12 px margin + 10 px padding each side), cards 236 px or wider
const CARD_MIN = 236, CARD_GAP = 10, FRAME_X = 44, CARD_H = 168, HEAD_H = 40, GAP_H = 14, LINE_H = 18;
const MAX_CHARS = 60000;

// the last few panels opened stay in memory, so switching between boxes does not download them again;
// older ones are let go (section 7, method 2)
const cache = new Map<string, unknown>();
async function load<T>(ref: BlobRef): Promise<T> {
  if (cache.has(ref.sha256)) { const v = cache.get(ref.sha256); cache.delete(ref.sha256); cache.set(ref.sha256, v); return v as T; }
  const v = await api.json<T>(ref.sha256);
  cache.set(ref.sha256, v);
  while (cache.size > 6) cache.delete(cache.keys().next().value as string);
  return v;
}

type Row =
  | { kind: "gap" }
  | { kind: "head"; group: string; n: number; changed: number; closed: boolean }
  | { kind: "cards"; items: Control[]; last: boolean };
type Roll = { n: number; items: [string, string][]; more: number };

/** The control panel of one box, full screen over the flow (phase 4 section 5). */
/** a text file to the viewer's computer (the box's name may hold characters a file name cannot) */
function saveMd(name: string, text: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
  a.download = name.replace(/[\\/:*?"<>|]+/g, "-");
  a.click();
  URL.revokeObjectURL(a.href);
}

export default function PanelScreen({ label, agentsMd, panel, locked, lockReason, onSaved, onClose, executor, requires = [], onTryNew }: {
  label: string; agentsMd: string; panel: PanelRef; locked: boolean; lockReason: string;
  onSaved: (ref: PanelRef) => void; onClose: () => void;
  /** ชั่วคราว (item 204): over to the new tuning screen (PanelSwitch.tsx) */
  onTryNew?: () => void;
  /** the Agent's settings, for "ให้ AI วิเคราะห์" (it runs on the same AI tool and machines) */
  executor?: Executor; requires?: string[];
}) {
  const [analyzing, setAnalyzing] = useState(false);
  const [improving, setImproving] = useState(false);
  // "ปรับปรุงแผง" keeps the panel it replaced (the two blob refs) so "↺ ย้อนกลับแผงเดิม" can bring it back
  const UNDO_KEY = `anvil.improve.undo.${label}`;
  const [undo, setUndo] = useState<{ controls: PanelRef["controls"]; values: PanelRef["values"]; count: number } | null>(() => {
    try { return JSON.parse(localStorage.getItem(UNDO_KEY) || "null"); } catch { return null; }
  });
  const keepUndo = (u: typeof undo) => {
    setUndo(u);
    try { if (u) localStorage.setItem(UNDO_KEY, JSON.stringify(u)); else localStorage.removeItem(UNDO_KEY); } catch { /* ignore */ }
  };
  const opened = useRef(performance.now());
  const [openMs, setOpenMs] = useState<number | null>(null);
  const [doc, setDoc] = useState<PanelDoc | null>(null);
  // the Main group (phase 7 10B): the same controls on every Agent, kept once on the server
  const [mainDoc, setMainDoc] = useState<PanelDoc | null>(null);
  const [mainRef, setMainRef] = useState<BlobRef | null>(null);
  const [vals, setVals] = useState<ValuesDoc | null>(null);
  const [loadErr, setLoadErr] = useState("");
  const [ctrlRef, setCtrlRef] = useState(panel.controls);
  const [valRef, setValRef] = useState(panel.values);
  const [dirty, setDirty] = useState(false);
  const [saveErr, setSaveErr] = useState("");
  const [build, setBuild] = useState<PanelBuild | null>(null);
  const [buildErr, setBuildErr] = useState("");
  const [search, setSearch] = useState("");
  const q = useDeferredValue(search.trim().toLowerCase());
  const [onlyChanged, setOnlyChanged] = useState(false);
  const [onlyBad, setOnlyBad] = useState(false);
  const [onlyRandom, setOnlyRandom] = useState(false);
  const [onlyOff, setOnlyOff] = useState(false);
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  // the right side: the selected control, or AGENTS.md ที่ใช้จริง (the whole text is asked for only then)
  const [tab, setTab] = useState<"info" | "md">("info");
  const showText = tab === "md";
  const [sel, setSel] = useState<string | null>(null);
  const [rolls, setRolls] = useState<Roll[]>([]);
  const [editing, setEditing] = useState<Control | "new" | null>(null);
  // "ทำปุ่มจากข้อความ" (owner 17 Nov 2026): text chosen with the mouse in AGENTS.md ที่ใช้จริง; found in the original = can become a control
  const [picked, setPicked] = useState<{ text: string; ok: boolean } | null>(null);
  const [pickFor, setPickFor] = useState<string | undefined>(undefined);
  const [width, setWidth] = useState(1000);
  const list = useRef<VirtualListHandle>(null);
  const saved = useRef(onSaved);
  saved.current = onSaved;

  // ---- load the two files when the panel opens (never before)
  useEffect(() => {
    let alive = true;
    // a Main group that cannot be read must not keep the box's own panel closed
    const main = api.panelMain()
      .then(async (m) => (m.controls && m.count ? { d: await load<PanelDoc>(m.controls), ref: m.controls } : { d: emptyPanel(), ref: null }))
      .catch(() => ({ d: emptyPanel(), ref: null as BlobRef | null }));
    Promise.all([load<PanelDoc>(panel.controls), load<ValuesDoc>(panel.values), main])
      .then(([d, v, m]) => {
        if (alive) {
          setMainDoc(m.d);
          setMainCount(m.d.controls.length);
          setMainRef(m.ref);
          setDoc(d);
          setVals({ schema: "anvil-panel-values/1", values: { ...(v.values ?? {}) }, presets: v.presets ?? [], preset: v.preset ?? null,
            off: Array.isArray(v.off) ? v.off : [] });
        }
      })
      .catch((e) => { if (alive) setLoadErr(`เปิดแผงไม่ได้: ${(e as Error).message}`); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (doc && openMs === null) requestAnimationFrame(() => {
      const ms = performance.now() - opened.current;
      setOpenMs(ms);
      (window as unknown as { __anvilPanelOpenMs?: number }).__anvilPanelOpenMs = ms;
    });
  }, [doc, openMs]);

  const values = vals?.values ?? {};
  const own = useMemo(() => doc?.controls ?? [], [doc]);
  const mainIds = useMemo(() => new Set((mainDoc?.controls ?? []).map((c) => c.id)), [mainDoc]);
  // Main first, then the box's own controls (a box control with a Main control's id is left out, like the server),
  // then sorted by the box's group order (owner 10 Nov 2026: "เรียงลำดับความสำคัญได้")
  const groupOrder = doc?.group_order;
  const controls = useMemo(() => orderGroups([...(mainDoc?.controls ?? []).map((c) => ({ ...c, group: MAIN_GROUP })),
    ...own.filter((c) => !mainIds.has(c.id))], groupOrder), [mainDoc, own, mainIds, groupOrder]);
  // every group of the whole panel, top to bottom (search and filters do not change it)
  const allGroups = useMemo(() => [...new Set(controls.map((c) => c.group || DEFAULT_GROUP))], [controls]);
  const offSet = useMemo(() => new Set(vals?.off ?? []), [vals]);

  // ---- AGENTS.md ที่ใช้จริง, built by the server a moment after the last change
  // (the whole text only while it is shown: for 20,000 controls it is about 1 MB)
  // only the answer to the latest ask is shown (owner 10 Nov 2026: the line count "บางทีมันอัพเดท … บางทีก็นิ่งแบบเดิม":
  // an older, slower answer came back after a newer one and put the old text back)
  const buildSeq = useRef(0);
  useEffect(() => {
    if (!vals) return;
    const t = window.setTimeout(() => {
      const my = ++buildSeq.current;
      api.panelBuild(agentsMd, ctrlRef, vals, showText).then((b) => { if (my === buildSeq.current) { setBuild(b); setBuildErr(""); } })
        .catch((e) => { if (my === buildSeq.current) setBuildErr((e as Error).message); });
    }, showText ? 60 : 40); // without the text the answer is small, so ask sooner
    return () => window.clearTimeout(t);
  }, [vals, ctrlRef, agentsMd, showText, mainRef]);

  // ---- values are saved a moment after you stop turning (section 7, method 7)
  // One save at a time, always of the values on screen at that moment (owner 18 Nov 2026: a Main card switched off
  // still went into AGENTS.md. A press made while the previous save was on its way was dropped: that save ended,
  // said "บันทึกแล้ว", and its "not dirty" stopped the timer that would have saved the press. Closing the panel
  // within the wait dropped the last press too.)
  const valsNow = useRef(vals);
  valsNow.current = vals;
  const dirtyNow = useRef(dirty);
  dirtyNow.current = dirty;
  const saveTo = useRef({ ctrlRef, count: own.length });
  saveTo.current = { ctrlRef, count: own.length };
  const saving = useRef<Promise<boolean>>(Promise.resolve(true));
  /** save the values on screen now, after any save still on its way (so an older one never lands last) */
  const saveVals = useCallback((): Promise<boolean> => {
    const run = saving.current.then(async () => {
      const v = valsNow.current;
      if (!v) return true;
      try {
        const ref = await api.putJson(v);
        setValRef(ref);
        setSaveErr("");
        saved.current({ controls: saveTo.current.ctrlRef, values: ref, count: saveTo.current.count, preset: v.preset });
        // turned again while this was saving: still unsaved, the timer of that press saves it
        if (valsNow.current === v) { dirtyNow.current = false; setDirty(false); }
        return true;
      } catch (e) { setSaveErr(`บันทึกไม่ได้: ${(e as Error).message}`); return false; }
    });
    saving.current = run;
    return run;
  }, []);
  useEffect(() => {
    if (!vals || !dirty) return;
    const t = window.setTimeout(saveVals, 700);
    return () => window.clearTimeout(t);
  }, [vals, dirty, saveVals]);
  // the screen goes away some other way while a press waits to be saved: save it anyway
  useEffect(() => () => { if (dirtyNow.current) void saveVals(); }, [saveVals]);
  /** "ปิด": the last press is saved first (the panel stays open when it cannot be, so the error is seen) */
  const close = async () => {
    if (dirtyNow.current && !(await saveVals())) return;
    onClose();
  };

  // a press or a turn on the panel: the next AGENTS.md is compared with this one and the change shown
  const pressed = useRef(false);
  const change = useCallback((id: string, v: unknown) => {
    pressed.current = true;
    setVals((cur) => (cur ? { ...cur, values: { ...cur.values, [id]: v } } : cur));
    setDirty(true);
    setSel(id);
  }, []);
  const select = useCallback((id: string) => setSel(id), []);
  /** the switch in the card's corner (owner 10 Nov 2026: "ทุกเมนู ควรมีเปิดปิดด้วยนะ"): off = nothing goes into AGENTS.md,
   *  the value stays for when it is switched on again */
  const toggleOff = useCallback((id: string) => {
    pressed.current = true;
    setVals((cur) => {
      if (!cur) return cur;
      const off = new Set(cur.off ?? []);
      if (off.has(id)) off.delete(id); else off.add(id);
      return { ...cur, off: [...off] };
    });
    setDirty(true);
    setSel(id);
  }, []);
  const reset = useCallback((id: string) => {
    pressed.current = true;
    setVals((cur) => { if (!cur) return cur; const n = { ...cur.values }; delete n[id]; return { ...cur, values: n }; });
    setDirty(true);
  }, []);
  const resetAll = () => {
    if (!window.confirm("คืนค่าเริ่มต้นทุกปุ่มบนแผง? (ปุ่มที่ปิดไว้จะเปิดกลับด้วย)")) return;
    pressed.current = true;
    setVals((cur) => (cur ? { ...cur, values: {}, off: [] } : cur));
    setDirty(true);
  };

  // ---- controls changed by hand: the (large, rarely changing) controls file is saved again
  const saveDoc = async (next: PanelDoc, nextVals?: ValuesDoc) => {
    setDoc(next);
    try {
      const ref = await api.putJson(next);
      let vref = valRef;
      if (nextVals) { setVals(nextVals); vref = await api.putJson(nextVals); setValRef(vref); }
      cache.set(ref.sha256, next);
      setCtrlRef(ref);
      saved.current({ controls: ref, values: vref, count: next.controls.length, preset: (nextVals ?? vals)?.preset ?? null });
    } catch (e) { setSaveErr(`บันทึกปุ่มไม่ได้: ${(e as Error).message}`); }
  };
  /** the Main group changed: every Agent's panel changes with it */
  const saveMain = async (next: PanelDoc) => {
    setMainDoc(next);
    try {
      const ref = await api.putJson(next);
      cache.set(ref.sha256, next);
      const m = await api.setPanelMain(ref);
      setMainRef(m.controls);
      setMainCount(m.count || 0);
    } catch (e) { setSaveErr(`บันทึกหมวด Main ไม่ได้: ${(e as Error).message}`); }
  };
  const undoImprove = async () => {
    if (!undo || !window.confirm(`กลับไปใช้แผงก่อนกด "ปรับปรุงแผง" (${undo.count} ปุ่ม) พร้อมค่าที่ตั้งไว้ตอนนั้น?\nสิ่งที่แก้บนแผงหลังจากนั้นจะหายไปด้วย`)) return;
    try {
      const [d, v] = await Promise.all([load<PanelDoc>(undo.controls), load<ValuesDoc>(undo.values)]);
      await saveDoc(d, { schema: "anvil-panel-values/1", values: { ...(v.values ?? {}) }, presets: v.presets ?? [], preset: v.preset ?? null,
        off: Array.isArray(v.off) ? v.off : [] });
      keepUndo(null);
    } catch (e) { setSaveErr(`ย้อนกลับไม่ได้: ${(e as Error).message}`); }
  };
  const byId = useMemo(() => new Map(controls.map((c) => [c.id, c])), [controls]);
  const edit = useCallback((id: string) => setEditing(byId.get(id) ?? null), [byId]);
  // the latest panel, for callbacks that must stay the same function (so cards are not redrawn)
  const latest = useRef({ doc, vals, saveDoc, mainDoc, saveMain });
  latest.current = { doc, vals, saveDoc, mainDoc, saveMain };
  const del = useCallback((id: string) => {
    const { doc: d, vals: v, saveDoc: save, mainDoc: m, saveMain: saveM } = latest.current;
    const mc = m?.controls.find((x) => x.id === id);
    if (mc && m) {
      if (!window.confirm(`ลบปุ่ม "${mc.name}" ออกจากหมวด Main?\nทุก Agent ทุกผังจะไม่มีปุ่มนี้แล้ว`)) return;
      saveM({ ...m, controls: m.controls.filter((x) => x.id !== id) });
      if (v && id in v.values) { const n = { ...v.values }; delete n[id]; setVals({ ...v, values: n }); setDirty(true); }
      return;
    }
    const c = d?.controls.find((x) => x.id === id);
    if (!c || !d || !window.confirm(`ลบปุ่ม "${c.name}"?`)) return;
    const nv = v ? { ...v, values: { ...v.values } } : undefined;
    if (nv) delete nv.values[id];
    save({ ...d, controls: d.controls.filter((x) => x.id !== id) }, nv);
  }, []);
  const saveControl = (c: Control) => {
    if (!doc) return;
    const wasMain = mainIds.has(c.id);
    const toMain = (c.group ?? "").trim() === MAIN_GROUP;
    if (toMain && !window.confirm(`ปุ่ม "${c.name}" อยู่ในหมวด Main: ทุก Agent ทุกผังจะมีปุ่มนี้เหมือนกัน\nบันทึก?`)) return;
    if (wasMain && !toMain && !window.confirm(`ย้ายปุ่ม "${c.name}" ออกจากหมวด Main?\nปุ่มนี้จะเหลือแค่กล่องนี้ Agent อื่นจะไม่มีแล้ว`)) return;
    const old = byId.get(c.id);
    const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
    // a changed type or options may make the old value meaningless: start again from the default
    if (nv && old && (old.type !== c.type || JSON.stringify(old.options) !== JSON.stringify(c.options))) delete nv.values[c.id];
    const m = mainDoc ?? emptyPanel();
    if (toMain) {
      const mc = { ...c, group: MAIN_GROUP };
      saveMain({ ...m, controls: wasMain ? m.controls.map((x) => (x.id === c.id ? mc : x)) : [...m.controls, mc] });
      // a control of this box moved into Main: it leaves the box's own panel
      if (doc.controls.some((x) => x.id === c.id)) saveDoc({ ...doc, controls: doc.controls.filter((x) => x.id !== c.id) }, nv);
      else if (nv) { setVals(nv); setDirty(true); }
    } else {
      if (wasMain) saveMain({ ...m, controls: m.controls.filter((x) => x.id !== c.id) });
      const exists = doc.controls.some((x) => x.id === c.id);
      saveDoc({ ...doc, controls: exists ? doc.controls.map((x) => (x.id === c.id ? c : x)) : [...doc.controls, c] }, nv);
    }
    setEditing(null);
    setPickFor(undefined);
  };

  // ---- groups (owner 10 Nov 2026): sorted by importance (the Agent reads top to bottom) and renamed on the left
  const moveGroup = (g: string, by: -1 | 1) => {
    if (!doc) return;
    const order = [...allGroups];
    const i = order.indexOf(g), j = i + by;
    if (i < 0 || j < 0 || j >= order.length) return;
    [order[i], order[j]] = [order[j], order[i]];
    pressed.current = true;
    saveDoc({ ...doc, group_order: order });
  };
  const renameGroup = (g: string) => {
    if (!doc || g === MAIN_GROUP) return;
    const n = window.prompt(`ชื่อใหม่ของหมวด "${g}"`, g)?.trim().slice(0, 60);
    if (!n || n === g) return;
    if (n === MAIN_GROUP) { window.alert(`"${MAIN_GROUP}" เป็นชื่อของหมวดที่ทุก Agent ใช้ร่วมกัน ใช้ชื่ออื่นนะ`); return; }
    if (allGroups.includes(n) && !window.confirm(`มีหมวด "${n}" อยู่แล้ว รวมปุ่มของ "${g}" เข้าไปในหมวดนั้นเลยไหม?`)) return;
    const order = (doc.group_order?.length ? doc.group_order : allGroups).map((x) => (x === g ? n : x));
    pressed.current = true;
    saveDoc({ ...doc, group_order: [...new Set(order)],
      controls: doc.controls.map((c) => ((c.group || DEFAULT_GROUP) === g ? { ...c, group: n } : c)) });
    setCollapsed((s) => { if (!s.has(g)) return s; const x = new Set(s); x.delete(g); x.add(n); return x; });
  };

  // ---- search index, built once per controls file (section 7, method 6)
  const index = useMemo(() => controls.map((c) => `${c.name} ${c.group ?? ""} ${c.help ?? ""} ${c.type}`.toLowerCase()), [controls]);
  const problems = build?.problems ?? {};
  const changedIds = useMemo(() => new Set(controls.filter((c) => isChanged(c, values)).map((c) => c.id)), [controls, values]);
  const changedCount = changedIds.size;
  const randoms = useMemo(() => controls.filter(isRandom), [controls]);
  const shown = useMemo(() => controls.filter((c, i) =>
    (!q || index[i].includes(q)) && (!onlyChanged || changedIds.has(c.id)) && (!onlyBad || problems[c.id]) && (!onlyRandom || isRandom(c))
    && (!onlyOff || offSet.has(c.id))),
  [controls, index, q, onlyChanged, onlyBad, onlyRandom, onlyOff, changedIds, problems, offSet]);
  const offCount = useMemo(() => controls.filter((c) => offSet.has(c.id)).length, [controls, offSet]);
  const groups = useMemo(() => {
    const m = new Map<string, Control[]>();
    for (const c of shown) { const g = c.group || DEFAULT_GROUP; if (!m.has(g)) m.set(g, []); m.get(g)!.push(c); }
    return m;
  }, [shown]);
  // every group of the whole panel with its number of changed controls (the dots on the left, ↺ on a group)
  const changedByGroup = useMemo(() => {
    const m = new Map<string, number>();
    for (const c of controls) if (changedIds.has(c.id)) { const g = c.group || DEFAULT_GROUP; m.set(g, (m.get(g) ?? 0) + 1); }
    return m;
  }, [controls, changedIds]);
  const perRow = Math.max(1, Math.floor((width - FRAME_X + CARD_GAP) / (CARD_MIN + CARD_GAP)));
  const { rows, heights, headAt } = useMemo(() => {
    const rows: Row[] = [{ kind: "gap" }], heights: number[] = [GAP_H], headAt = new Map<string, number>();
    for (const [g, cs] of groups) {
      const closed = collapsed.has(g);
      headAt.set(g, rows.length);
      rows.push({ kind: "head", group: g, n: cs.length, changed: changedByGroup.get(g) ?? 0, closed }); heights.push(HEAD_H);
      if (!closed) {
        for (let i = 0; i < cs.length; i += perRow) {
          rows.push({ kind: "cards", items: cs.slice(i, i + perRow), last: i + perRow >= cs.length }); heights.push(CARD_H);
        }
      }
      rows.push({ kind: "gap" }); heights.push(GAP_H);
    }
    return { rows, heights, headAt };
  }, [groups, perRow, collapsed, changedByGroup]);
  const resetGroup = (g: string) => {
    const ids = controls.filter((c) => (c.group || DEFAULT_GROUP) === g && changedIds.has(c.id)).map((c) => c.id);
    if (!ids.length || !window.confirm(`คืนค่าเริ่มต้น ${ids.length.toLocaleString()} ปุ่มในหมวด "${g}"?`)) return;
    setVals((cur) => { if (!cur) return cur; const n = { ...cur.values }; for (const id of ids) delete n[id]; return { ...cur, values: n }; });
    setDirty(true);
  };
  const roll = () => {
    const take = randoms.slice(0, 8);
    setRolls((rs) => [{ n: (rs[0]?.n ?? 0) + 1, items: take.map((c) => [c.name, rollOnce(c, valueOf(c, values))] as [string, string]), more: randoms.length - take.length }, ...rs].slice(0, 5));
  };
  const toggle = (g: string) => setCollapsed((s) => { const n = new Set(s); if (n.has(g)) n.delete(g); else n.add(g); return n; });

  const renderRow = (i: number) => {
    const r = rows[i];
    if (r.kind === "gap") return null;
    if (r.kind === "head") {
      return (
        <div className={`ps-ghead${r.closed ? " closed" : ""}`} onClick={() => toggle(r.group)}>
          <span className="ps-gtoggle">{r.closed ? "▸" : "▾"}</span>
          {allGroups.length > 1 && <span className="ps-grp-no" title="ลำดับความสำคัญ (1 = Agent อ่านก่อน ถือเป็นหลักเมื่อขัดกัน)">{allGroups.indexOf(r.group) + 1}.</span>}
          <b className="ps-gtitle">{r.group === MAIN_GROUP ? "⭐ Main" : r.group}</b>
          {r.group === MAIN_GROUP && <span className="ps-main-tag" title="ปุ่มในหมวดนี้เป็นชุดเดียวกันทุก Agent ทุกผัง แก้ที่นี่ ทุก Agent เปลี่ยนตาม · ค่าที่ตั้งแยกกันแต่ละกล่อง">ใช้ร่วมกันทุก Agent</span>}
          <span className="small muted">{r.n.toLocaleString()} ปุ่ม{r.changed ? ` · ปรับแล้ว ${r.changed.toLocaleString()}` : ""}</span>
          <span className="grow" />
          {r.changed > 0 && !locked && <button className="link small" onClick={(e) => { e.stopPropagation(); resetGroup(r.group); }}>↺ คืนค่าหมวดนี้</button>}
        </div>
      );
    }
    return (
      <div className={`ps-crow${r.last ? " last" : ""}`} style={{ gridTemplateColumns: `repeat(${perRow}, minmax(0, 1fr))` }}>
        {r.items.map((c) => (
          <ControlCard key={c.id} c={c} value={valueOf(c, values)} changed={changedIds.has(c.id)} problem={problems[c.id]}
            locked={locked} selected={sel === c.id} off={offSet.has(c.id)} onToggleOff={toggleOff}
            onChange={change} onReset={reset} onEdit={edit} onDelete={del} onSelect={select} />
        ))}
      </div>
    );
  };
  const selC = sel ? byId.get(sel) : undefined;
  const chars = build?.chars ?? 0;
  const nProblems = Object.keys(problems).length;

  const lines = useMemo(() => (build?.text ?? "").split("\n"), [build]);
  const marked = useMemo(() => {
    const s = new Set<number>();
    for (const [a, z] of build?.marks ?? []) for (let k = a; k <= z; k++) s.add(k);
    return s;
  }, [build]);
  const lineHeights = useMemo(() => lines.map(() => LINE_H), [lines]);
  // what the last press changed in AGENTS.md (owner 10 Nov 2026: "เวลากดปุ่ม หรือกดจูน ไฟล์ agents.md ต้องเปลี่ยนแบบ
  // เรียลไทม์แบบเห็นๆเลย"): the lines, shown in orange and scrolled to at once; "ไม่เปลี่ยน" when the text is the same
  const mdList = useRef<VirtualListHandle>(null);
  const before = useRef<string[] | null>(null);
  const [lastChange, setLastChange] = useState<{ from: number; to: number; added: number; removed: number; at: number } | "same" | null>(null);
  useEffect(() => { before.current = null; setLastChange(null); }, [showText]);
  useEffect(() => {
    if (!build?.text && build?.text !== "") return;
    const old = before.current;
    before.current = lines;
    if (!old || !pressed.current) return;
    pressed.current = false;
    let p = 0;
    while (p < old.length && p < lines.length && old[p] === lines[p]) p++;
    if (p === old.length && p === lines.length) { setLastChange("same"); return; }
    let s = 0;
    while (s < old.length - p && s < lines.length - p && old[old.length - 1 - s] === lines[lines.length - 1 - s]) s++;
    const added = lines.length - p - s, removed = old.length - p - s;
    const from = p + 1, to = Math.max(from, p + added);
    setLastChange({ from, to, added, removed, at: Date.now() });
    requestAnimationFrame(() => mdList.current?.scrollToIndex(Math.max(0, p - 4)));
  }, [build]); // eslint-disable-line react-hooks/exhaustive-deps
  const fresh = lastChange && lastChange !== "same" ? lastChange : null;

  return createPortal(
    <div className="panel-screen">
      <div className="ps-top">
        <b className="ps-title">🎛 แผงควบคุม · {label}</b>
        <input className="ps-search" placeholder="ค้นหาปุ่ม (ชื่อ หมวด คำอธิบาย)" value={search} onChange={(e) => setSearch(e.target.value)} />
        {vals && <PresetBar vals={vals} locked={locked} onChange={(next) => { setVals(next); setDirty(true); }} />}
        <span className="grow" />
        <span className={`small ${saveErr ? "lv-error" : dirty ? "lv-warning" : "muted"}`}>{saveErr || (dirty ? "● ยังไม่บันทึก" : "✓ บันทึกแล้ว")}</span>
        {/* the team web too (owner 10 Nov 2026): on the member's own machine, with their Codex quota */}
        {!locked && executor && <button onClick={() => setAnalyzing(true)} disabled={!doc || !agentsMd.trim()}
          title={agentsMd.trim() ? `ให้ AI อ่าน AGENTS.md แล้วสร้างปุ่มให้${TEAM ? " · ทำบนเครื่องรับงานของคุณ ใช้โควตา Codex ของคุณ" : ""}` : "ยังไม่มี AGENTS.md"}>🤖 ให้ AI วิเคราะห์</button>}
        {!TEAM && !locked && executor && controls.length > 0 && <button onClick={() => setImproving(true)} disabled={!doc || !agentsMd.trim()}
          title="เอาแผงที่มีอยู่มาทำให้อ่านรู้เรื่องขึ้น: ชื่อชัด คำอธิบายบอกผล มีตัวอย่างทุกค่า ไม่ทำแผงใหม่">✨ ปรับปรุงแผง</button>}
        {!locked && undo && <button onClick={undoImprove} title={`กลับไปใช้แผงก่อนกด "ปรับปรุงแผง" (${undo.count} ปุ่ม)`}>↺ ย้อนกลับแผงเดิม</button>}
        {!locked && <button onClick={() => setEditing("new")}>+ เพิ่มปุ่ม</button>}
        {!locked && <button onClick={resetAll} disabled={!changedCount && !offCount}>↺ คืนค่าทั้งแผง</button>}
        {onTryNew && <button className="primary" onClick={onTryNew}>✨ ลองแผงแบบใหม่</button>}
        <button onClick={close}>ปิด</button>
      </div>
      {locked && <div className="ps-lock">🔒 {lockReason}</div>}
      {(loadErr || buildErr) && <div className="form-error">{loadErr || `ประกอบ AGENTS.md ไม่ได้: ${buildErr}`}</div>}
      <div className="ps-main">
        <div className="ps-side">
          <div className="palette-title">หมวด ({groups.size.toLocaleString()})</div>
          {mainDoc && mainDoc.controls.length === 0 && (
            <div className="ps-main-empty small muted">⭐ <b>Main</b> ยังไม่มีปุ่ม · ปุ่มในหมวดนี้ทุก Agent ใช้ร่วมกัน · ตอน "+ เพิ่มปุ่ม" ใส่หมวดเป็น Main</div>
          )}
          {allGroups.length > 1 && (
            <div className="ps-order-note small muted">
              ⬆ Agent อ่านจาก<b>บนลงล่าง</b> หมวดบนสุดสำคัญที่สุด ถ้าค่าในหมวดต่างๆ ขัดกัน Agent ถือหมวดที่อยู่บนกว่า
              {!locked && <> · กด ▲▼ เลื่อนลำดับ · ✎ เปลี่ยนชื่อ</>}
            </div>
          )}
          {[...groups].map(([g, cs]) => {
            const at = allGroups.indexOf(g);
            return (
              <div key={g} className="ps-grp-row">
                <button className="ps-grp" title={g} onClick={() => { setCollapsed((s) => { const n = new Set(s); n.delete(g); return n; }); window.setTimeout(() => list.current?.scrollToIndex(headAt.get(g) ?? 0), 0); }}>
                  <span className="ps-grp-no">{at + 1}</span>
                  <span className={`ps-dot${changedByGroup.get(g) ? " on" : ""}`} /><span className="ps-grp-name">{g === MAIN_GROUP ? "⭐ Main" : g}</span><span className="ps-grp-n">{cs.length.toLocaleString()}</span>
                </button>
                {!locked && doc && (
                  <span className="ps-grp-tools">
                    <button className="icon-btn" title="เลื่อนขึ้น (สำคัญขึ้น)" disabled={at <= 0} onClick={() => moveGroup(g, -1)}>▲</button>
                    <button className="icon-btn" title="เลื่อนลง" disabled={at < 0 || at >= allGroups.length - 1} onClick={() => moveGroup(g, 1)}>▼</button>
                    <button className="icon-btn" disabled={g === MAIN_GROUP}
                      title={g === MAIN_GROUP ? "ชื่อ Main เปลี่ยนไม่ได้ เป็นหมวดที่ทุก Agent ใช้ร่วมกัน" : "เปลี่ยนชื่อหมวด"} onClick={() => renameGroup(g)}>✎</button>
                  </span>
                )}
              </div>
            );
          })}
          <div className="palette-sep" />
          <div className="palette-title">ตัวกรอง</div>
          <label className="ps-filter"><input type="checkbox" checked={onlyChanged} onChange={(e) => setOnlyChanged(e.target.checked)} />เฉพาะที่ปรับแล้ว ({changedCount.toLocaleString()})</label>
          <label className="ps-filter"><input type="checkbox" checked={onlyBad} onChange={(e) => setOnlyBad(e.target.checked)} />เฉพาะที่ใช้ไม่ได้ ({nProblems.toLocaleString()})</label>
          <label className="ps-filter"><input type="checkbox" checked={onlyRandom} onChange={(e) => setOnlyRandom(e.target.checked)} />เฉพาะปุ่มสุ่ม ({randoms.length.toLocaleString()})</label>
          <label className="ps-filter"><input type="checkbox" checked={onlyOff} onChange={(e) => setOnlyOff(e.target.checked)} />เฉพาะที่ปิดอยู่ ({offCount.toLocaleString()})</label>
          <div className="palette-sep" />
          <div className="palette-title">AGENTS.md ที่ใช้จริง</div>
          <div className="ps-meter small" title="ตรวจผังเตือนเมื่อยาวเกิน 60,000 ตัวอักษร">
            <div className={`bar${chars > MAX_CHARS ? " over" : ""}`}><div style={{ width: `${Math.min(100, (chars / MAX_CHARS) * 100)}%` }} /></div>
            <div className={chars > MAX_CHARS ? "lv-warning" : "muted"}>{build ? `${chars.toLocaleString()} / ${MAX_CHARS.toLocaleString()} ตัวอักษร` : "…"}</div>
          </div>
          {build && build.unsupported.length > 0 && (
            <div className="ps-unsup small">
              <b>ชนิดที่ยังไม่รองรับ ({build.unsupported.length})</b>
              {build.unsupported.slice(0, 30).map((u) => <div key={u.id} className="muted">{u.name ?? u.id} · {u.type}</div>)}
            </div>
          )}
        </div>
        <div className="ps-board">
          {!doc && !loadErr && <div className="muted ps-empty">กำลังเปิดแผง…</div>}
          {doc && controls.length === 0 && <div className="muted ps-empty">{locked ? "ยังไม่มีปุ่ม"
            : 'ยังไม่มีปุ่ม กด "🤖 ให้ AI วิเคราะห์" ให้ AI สร้างปุ่มจาก AGENTS.md หรือกด "+ เพิ่มปุ่ม" เอง หรือเปิดแถบ "AGENTS.md ที่ใช้จริง" ทางขวา แล้วลากคลุมประโยคที่อยากปรับ'}</div>}
          {doc && controls.length > 0 && shown.length === 0 && <div className="muted ps-empty">ไม่มีปุ่มที่ตรงกับที่ค้นหาหรือตัวกรอง</div>}
          {doc && shown.length > 0 && <VirtualList ref={list} heights={heights} render={renderRow} onWidth={setWidth} />}
        </div>
        <div className={`ps-right${showText ? " wide" : ""}`}>
          <div className="ps-tabs">
            <div className="seg">
              <button className={tab === "info" ? "on" : ""} onClick={() => setTab("info")}>ปุ่มที่เลือก</button>
              <button className={tab === "md" ? "on" : ""} onClick={() => setTab("md")}>AGENTS.md ที่ใช้จริง</button>
            </div>
          </div>
          {tab === "info" && (
            <div className="ps-info">
              {selC ? (
                <>
                  <h3>{selC.name}</h3>
                  <div className="ps-badges">
                    <span className={`badge${isRandom(selC) ? " rnd" : ""}`}>{knownType(selC.type) ? TYPE_LABEL[selC.type] : `ยังไม่รองรับ: ${selC.type}`}</span>
                    <span className={`badge${mainIds.has(selC.id) ? " main" : ""}`}>หมวด {selC.group || DEFAULT_GROUP}{mainIds.has(selC.id) ? " · ใช้ร่วมทุก Agent" : ""}</span>
                    {changedIds.has(selC.id) && <span className="badge changed">ปรับแล้ว</span>}
                    {offSet.has(selC.id) && <span className="badge warn">ปิดอยู่</span>}
                  </div>
                  {selC.help && <p className="small muted ps-help">{selC.help}</p>}
                  {problems[selC.id] && <div className="ps-problem">⚠ {problems[selC.id]}</div>}
                  <div className="field"><label>ค่าตอนนี้</label>{valueText(selC, valueOf(selC, values))}</div>
                  <div className="field"><label>ค่าเริ่มต้น</label><span className="muted">{valueText(selC, valueOf(selC, {}))}</span></div>
                  {knownType(selC.type) && (() => {
                    // examples of every value side by side, the one in use framed (owner's design 8 Nov 2026)
                    const v = valueOf(selC, values);
                    const ch = exampleChoices(selC);
                    if (!ch.length) return <div className="field"><label>ตัวอย่างผลงาน</label><span className="muted small">ปุ่มนี้ยังไม่มีตัวอย่าง · กด ✎ แก้ปุ่ม เพื่อเขียนตัวอย่างของแต่ละค่า</span></div>;
                    return (
                      <div className="field"><label>ตัวอย่างผลงาน {ch.some((x) => x.value !== undefined) && !locked && <span className="muted small">· กดเพื่อเลือกค่านั้น</span>}</label>
                        <div className="ps-examples">
                          {ch.map((x) => {
                            const now = x.now(v);
                            const pick = x.value !== undefined && !locked && !now;
                            return (
                              <div key={x.key} className={`ps-example${now ? " now" : ""}${pick ? " pick" : ""}`}
                                onClick={pick ? () => change(selC.id, x.value) : undefined}>
                                <div className="ps-example-lab">{x.label}{now && <span className="now-tag">ตอนนี้</span>}</div>
                                <pre>{x.example}</pre>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    );
                  })()}
                  <div className="field"><label>Agent จะได้รับ</label>
                    {offSet.has(selC.id) ? <div className="ps-quote off">ไม่ใส่อะไร (ปุ่มนี้ปิดอยู่ · เปิดที่มุมขวาบนของการ์ด){selC.place?.replace != null && " · ใช้ข้อความเดิมของ AGENTS.md"}</div> : (() => {
                      const v = valueOf(selC, values);
                      const s = knownType(selC.type) ? sayOf(selC, v) : "";
                      const ex = knownType(selC.type) && !isRandom(selC) ? exampleOf(selC, v) : "";
                      return <div className={`ps-quote${s || ex ? "" : " off"}`}>{s || (ex ? "" : "ไม่ใส่อะไร (ปิดหรือว่างอยู่)")}
                        {ex && <div className="ps-quote-ex">ตัวอย่างผลที่ต้องการ (เรื่องสมมติ):<pre>{ex}</pre></div>}</div>;
                    })()}
                  </div>
                  <div className="field"><label>อยู่ตรงไหนใน AGENTS.md</label>{whereOf(selC)}</div>
                  <div className="row-btns ps-sel-btns">
                    {!locked && <button onClick={() => reset(selC.id)} disabled={!changedIds.has(selC.id)}>↺ คืนค่าเริ่มต้น</button>}
                    {!locked && <button onClick={() => edit(selC.id)}>✎ แก้ปุ่ม</button>}
                    {!locked && <button className="danger" onClick={() => del(selC.id)}>✕ ลบ</button>}
                    <button className="link" onClick={() => setTab("md")}>ดูใน AGENTS.md</button>
                  </div>
                </>
              ) : (
                <p className="muted ps-none">กดที่การ์ดปุ่มเพื่อดูรายละเอียด ค่าที่ Agent จะได้รับ และตำแหน่งใน AGENTS.md</p>
              )}
              <div className="ps-roll">
                <h4>🎲 ปุ่มสุ่ม {randoms.length.toLocaleString()} ปุ่ม</h4>
                {randoms.length ? (
                  <>
                    <div className="small">ทุกงาน Worker ทอยใหม่เอง ลองทอยดูว่างานหนึ่งจะออกมาแบบไหน</div>
                    <div className="row-btns ps-roll-btns">
                      <button onClick={roll}>🎲 ทอยลองดู</button>
                      {rolls.length > 0 && <button className="link" onClick={() => setRolls([])}>ล้าง</button>}
                    </div>
                    <ul className="ps-roll-list">
                      {rolls.map((r) => (
                        <li key={r.n}><b>ครั้งที่ {r.n}</b> · {r.items.map(([n, v]) => `${n}: ${v}`).join(" · ")}{r.more > 0 && ` · และอีก ${r.more.toLocaleString()} ปุ่ม`}</li>
                      ))}
                    </ul>
                  </>
                ) : <div className="small">แผงนี้ไม่มีปุ่มสุ่ม</div>}
              </div>
              <ul className="help small">
                <li>กดหรือลากบนการ์ดเพื่อปรับ ค่าบันทึกเองหลังหยุดปรับ <b>0.7 วิ</b></li>
                <li>บรรทัดล่างของการ์ด คือคำอธิบายว่าปุ่มทำอะไร (ไม่มีคำอธิบาย = ข้อความที่ Agent จะได้รับ)</li>
                <li>ป้าย <b>ตัวอย่าง</b> = ปุ่มนี้มีตัวอย่างผลงานของแต่ละค่า ดูเทียบกันได้ที่นี่</li>
                <li>ดับเบิลคลิกหัวการ์ด = คืนค่าเริ่มต้น</li>
                <li>สวิตช์เล็กมุมขวาบนของการ์ด = เปิด/ปิดปุ่มนั้นทั้งการ์ด · ปิด = ไม่ใส่อะไรลง AGENTS.md (ค่าที่ตั้งยังจำไว้)</li>
              </ul>
            </div>
          )}
          {tab === "md" && (
            <div className="ps-text">
              {!locked && (picked ? (
                <div className={`ps-pick${picked.ok ? "" : " bad"}`}>
                  <span className="ps-pick-text">เลือกไว้: <q>{picked.text.length > 90 ? `${picked.text.slice(0, 90)}…` : picked.text}</q></span>
                  {picked.ok
                    ? <button className="primary" onClick={() => { setPickFor(picked.text); setEditing("new"); setPicked(null); }}>🎛 ทำเป็นปุ่ม</button>
                    : <span className="small">ข้อความนี้มาจากปุ่มบนแผง ไม่ใช่คำสั่งเดิม · เลือกส่วนที่ไม่มีพื้นสีเหลือง</span>}
                  <button className="link small" onClick={() => { setPicked(null); window.getSelection()?.removeAllRanges(); }}>ยกเลิก</button>
                </div>
              ) : <div className="ps-pick hint small">✋ ลากคลุมประโยคไหนก็ได้ด้านล่าง แล้วกด "ทำเป็นปุ่ม" เพื่อให้ประโยคนั้นปรับได้จากแผง</div>)}
              <div className="muted small ps-text-head">
                {lines.length.toLocaleString()} บรรทัด · <span className="from-panel">ส่วนที่มาจากแผง</span>
                {" · "}<span className="just-changed-key">ที่เพิ่งเปลี่ยน</span>
                {build && build.random.length > 0 && " · ⟦สุ่ม:n⟧ = Worker ทอยแล้วเติมทุกงาน"}
                {/* owner 17 Nov 2026 ("กดดาวโหลด agent.md ได้"): the text as the Agent gets it, also on the 👁 view-only link
                    (the panel is portaled out of the read-only side panel, and a download changes nothing) */}
                {" · "}<button className="link small" disabled={!build?.text} onClick={() => saveMd(`AGENTS (ที่ใช้จริง · ${label}).md`, build?.text ?? "")}
                  title={build && build.random.length > 0 ? "ฉบับที่รวมค่าจากแผงแล้ว · ช่อง ⟦สุ่ม:n⟧ ยังเป็นช่อง (Worker ทอยทุกงาน)" : "ฉบับที่รวมค่าจากแผงแล้ว"}>⬇ ดาวน์โหลด</button>
              </div>
              {lastChange && (
                <div key={fresh?.at ?? "same"} className={`ps-change small${fresh ? " on" : ""}`}>
                  {fresh ? <>
                    เพิ่งเปลี่ยน{fresh.added > 0 || fresh.removed === 0 ? ` บรรทัด ${fresh.from.toLocaleString()}${fresh.to > fresh.from ? `–${fresh.to.toLocaleString()}` : ""}` : ` ตรงบรรทัด ${fresh.from.toLocaleString()}`}
                    {fresh.added !== fresh.removed && <> · {fresh.added > fresh.removed ? `เพิ่ม ${(fresh.added - fresh.removed).toLocaleString()}` : `หด ${(fresh.removed - fresh.added).toLocaleString()}`} บรรทัด</>}
                    {fresh.added === fresh.removed && " · จำนวนบรรทัดเท่าเดิม (แก้ข้อความในบรรทัด)"}
                    <button className="link small" onClick={() => mdList.current?.scrollToIndex(Math.max(0, fresh.from - 5))}>ไปที่บรรทัดนี้</button>
                  </> : "ปุ่มที่เพิ่งกดไม่ทำให้ข้อความเปลี่ยน (ค่านี้ได้ข้อความเดียวกับค่าเดิม)"}
                </div>
              )}
              <div className="ps-md-body" onMouseUp={(e) => {
                if (locked) return;
                const t = selectedSource(e.currentTarget, lines).trim();
                if (!t.trim()) return;
                setPicked({ text: t, ok: agentsMd.replace(/\r\n?/g, "\n").includes(t) });
              }}>
              <VirtualList ref={mdList} heights={lineHeights} render={(i) => {
                const n = i + 1;
                const now = !!fresh && n >= fresh.from && n <= fresh.to && (fresh.added > 0 || n === fresh.from);
                return <div className={`md-line${now ? (fresh!.added > 0 ? " just-changed" : " just-cut") : marked.has(n) ? " from-panel" : ""}`}
                  key={now ? `c${fresh!.at}` : undefined} data-ln={i}><span className="ln">{n}</span>{lines[i]}</div>;
              }} />
              </div>
            </div>
          )}
        </div>
      </div>
      <div className="ps-foot">
        {nProblems ? <span className="lv-error">⚠ ใช้ไม่ได้ {nProblems.toLocaleString()} ปุ่ม</span> : <span className="lv-ok">✓ ทุกปุ่มใช้ได้</span>}
        <span>{controls.length.toLocaleString()} ปุ่ม · ปรับแล้ว {changedCount.toLocaleString()}{offCount > 0 && ` · ปิดอยู่ ${offCount.toLocaleString()}`}</span>
        {randoms.length > 0 && <span className="muted">ปุ่มสุ่ม {randoms.length.toLocaleString()} ปุ่ม ทอยใหม่ทุกงาน</span>}
        <span className="muted">AGENTS.md ที่ใช้จริง {build ? `${chars.toLocaleString()} ตัวอักษร` : "…"}</span>
        {openMs !== null && <span className="muted">เปิดใน {(openMs / 1000).toFixed(2)} วิ</span>}
        <span className="grow" />
        <span className="muted small">แถบซ้ายสีฟ้า = ปรับแล้ว · เส้นประสีทอง = ปุ่มสุ่ม · สีแดง = ใช้ไม่ได้</span>
      </div>
      {analyzing && executor && doc && (
        <AnalyzeDialog label={label} executor={executor} requires={requires} current={doc.controls} onClose={() => setAnalyzing(false)}
          onApply={(controls, removed) => {
            const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
            if (nv) for (const id of removed) delete nv.values[id];
            saveDoc({ ...doc, controls }, nv);
            setAnalyzing(false);
          }} />
      )}
      {improving && executor && doc && (
        <ImproveDialog label={label} executor={executor} requires={requires} doc={doc} onClose={() => setImproving(false)}
          onApply={(next, removed) => {
            keepUndo({ controls: ctrlRef, values: valRef, count: doc.controls.length });
            const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
            if (nv) for (const id of removed) delete nv.values[id];
            saveDoc({ ...doc, controls: next }, nv);
            setImproving(false);
          }} />
      )}
      {editing && (
        <ControlEditor initial={editing === "new" ? null : editing} groups={[...new Set([MAIN_GROUP, ...controls.map((c) => c.group || DEFAULT_GROUP)])]}
          agentsMd={agentsMd} pick={editing === "new" ? pickFor : undefined} onSave={saveControl} onClose={() => { setEditing(null); setPickFor(undefined); }} />
      )}
    </div>,
    document.body,
  );
}
