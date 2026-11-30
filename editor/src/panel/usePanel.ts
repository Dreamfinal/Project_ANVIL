import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";
import type { BlobRef, ClashRule, Control, PanelBuild, PanelDoc, PanelRef, ValuesDoc } from "../types";
import { rulesOf } from "./clash";
import { DEFAULT_GROUP, MAIN_GROUP, emptyPanel, isChanged, isRandom, orderGroups, valueText, valueOf } from "./model";
import { setMainCount } from "./mainCount";

/** The data of one box's control panel for the tuning screen (phase 7 item 204): the two files, the Main group,
 *  AGENTS.md ที่ใช้จริง from the server, saving, and เลิกทำ. (The panel screen before item 204 had these same rules;
 *  it was removed 29 Nov 2026 when คุณTop took the new one, and the owner's reasons for each rule moved here.) */

// the last few panels opened stay in memory, so switching between boxes does not download them again
const cache = new Map<string, unknown>();
export async function load<T>(ref: BlobRef): Promise<T> {
  if (cache.has(ref.sha256)) { const v = cache.get(ref.sha256); cache.delete(ref.sha256); cache.set(ref.sha256, v); return v as T; }
  const v = await api.json<T>(ref.sha256);
  cache.set(ref.sha256, v);
  while (cache.size > 6) cache.delete(cache.keys().next().value as string);
  return v;
}

const cleanVals = (v: Partial<ValuesDoc>): ValuesDoc => ({
  schema: "anvil-panel-values/1", values: { ...(v.values ?? {}) }, presets: v.presets ?? [], preset: v.preset ?? null,
  off: Array.isArray(v.off) ? v.off : [], paused: Array.isArray(v.paused) ? v.paused : [],
});

/** One press for เลิกทำ and for "what changed" above AGENTS.md. burst: presses of the same control close together
 *  (a drag) are one burst, so the text is compared with how it was before the drag began. */
export type Press = { n: number; burst: number; what: string; ctrl?: string; from?: string };
type Step = { vals: ValuesDoc; order?: string[] };

export function usePanel({ panel, agentsMd, onSaved, showText }: { panel: PanelRef; agentsMd: string; onSaved: (ref: PanelRef) => void; showText: boolean }) {
  const opened = useRef(performance.now());
  const [openMs, setOpenMs] = useState<number | null>(null);
  const [doc, setDoc] = useState<PanelDoc | null>(null);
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
  const [press, setPress] = useState<Press>({ n: 0, burst: 0, what: "" });
  const saved = useRef(onSaved);
  saved.current = onSaved;

  // ---- load the two files when the panel opens (a Main group that cannot be read must not keep the panel closed)
  useEffect(() => {
    let alive = true;
    const main = api.panelMain()
      .then(async (m) => (m.controls && m.count ? { d: await load<PanelDoc>(m.controls), ref: m.controls } : { d: emptyPanel(), ref: null }))
      .catch(() => ({ d: emptyPanel(), ref: null as BlobRef | null }));
    Promise.all([load<PanelDoc>(panel.controls), load<ValuesDoc>(panel.values), main])
      .then(([d, v, m]) => {
        if (!alive) return;
        setMainDoc(m.d);
        setMainCount(m.d.controls.length);
        setMainRef(m.ref);
        setDoc(d);
        setVals(cleanVals(v));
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

  const values = useMemo(() => vals?.values ?? {}, [vals]);
  const own = useMemo(() => doc?.controls ?? [], [doc]);
  const mainIds = useMemo(() => new Set((mainDoc?.controls ?? []).map((c) => c.id)), [mainDoc]);
  // Main first, then the box's own controls (one with a Main control's id is left out, like the server),
  // sorted by the box's group order: top = most important (owner 10 Nov 2026: "เรียงลำดับความสำคัญได้")
  const controls = useMemo(() => orderGroups([...(mainDoc?.controls ?? []).map((c) => ({ ...c, group: MAIN_GROUP })),
    ...own.filter((c) => !mainIds.has(c.id))], doc?.group_order), [mainDoc, own, mainIds, doc?.group_order]);
  const allGroups = useMemo(() => [...new Set(controls.map((c) => c.group || DEFAULT_GROUP))], [controls]);
  const offSet = useMemo(() => new Set(vals?.off ?? []), [vals]);
  const pausedSet = useMemo(() => new Set(vals?.paused ?? []), [vals]);
  const byId = useMemo(() => new Map(controls.map((c) => [c.id, c])), [controls]);
  const changedIds = useMemo(() => new Set(controls.filter((c) => isChanged(c, values)).map((c) => c.id)), [controls, values]);
  const randoms = useMemo(() => controls.filter(isRandom), [controls]);
  const rules = useMemo(() => doc?.clashes ?? [], [doc]);

  // ---- AGENTS.md ที่ใช้จริง, a moment after the last change (the whole text only while it is shown: for 20,000
  // controls it is about 1 MB). Only the answer to the latest ask is shown (owner 10 Nov 2026: the line count
  // "บางทีมันอัพเดท … บางทีก็นิ่งแบบเดิม": an older, slower answer came back after a newer one and put the old text back)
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

  // ---- values are saved a moment after the last turn (section 7, method 7), one save at a time, always the values
  // on screen at that moment (owner 18 Nov 2026: a Main card switched off still went into AGENTS.md. A press made
  // while the previous save was on its way was dropped: that save ended, said "บันทึกแล้ว", and its "not dirty"
  // stopped the timer that would have saved the press. Closing the panel within the wait dropped the last press too.)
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

  // ---- เลิกทำ: the values (and the skill order) before each press; a drag of one control is one step
  const history = useRef<Step[]>([]);
  const [canUndo, setCanUndo] = useState(false);
  const last = useRef({ key: "", at: 0 });
  const docNow = useRef(doc);
  docNow.current = doc;
  const mark = useCallback((key: string, what: string, ctrl?: string, from?: string) => {
    const now = Date.now(), same = key !== "" && key === last.current.key && now - last.current.at < 1500;
    last.current = { key, at: now };
    if (!same && valsNow.current) {
      history.current.push({ vals: valsNow.current, order: docNow.current?.group_order });
      if (history.current.length > 100) history.current.shift();
      setCanUndo(true);
    }
    setPress((p) => same ? { ...p, n: p.n + 1 } : { n: p.n + 1, burst: p.burst + 1, what, ctrl, from });
  }, []);
  const setV = useCallback((f: (v: ValuesDoc) => ValuesDoc) => {
    setVals((cur) => (cur ? f(cur) : cur));
    setDirty(true);
  }, []);

  const latestCtl = useRef({ byId, values });
  latestCtl.current = { byId, values };
  const change = useCallback((id: string, v: unknown) => {
    const c = latestCtl.current.byId.get(id);
    mark(`v:${id}`, c?.name ?? id, id, c ? valueText(c, valueOf(c, latestCtl.current.values)) : undefined);
    setV((cur) => ({ ...cur, values: { ...cur.values, [id]: v } }));
  }, [mark, setV]);
  const toggleOff = useCallback((id: string) => {
    const c = latestCtl.current.byId.get(id), off = valsNow.current?.off?.includes(id);
    mark("", `${off ? "เปิด" : "ปิด"}ปุ่ม “${c?.name ?? id}”`);
    setV((cur) => { const s = new Set(cur.off ?? []); if (s.has(id)) s.delete(id); else s.add(id); return { ...cur, off: [...s] }; });
  }, [mark, setV]);
  const reset = useCallback((id: string) => {
    const c = latestCtl.current.byId.get(id);
    mark("", `คืนค่าเริ่มต้น “${c?.name ?? id}”`);
    setV((cur) => { const n = { ...cur.values }; delete n[id]; return { ...cur, values: n }; });
  }, [mark, setV]);
  const resetIds = (ids: string[], what: string) => {
    mark("", what);
    setV((cur) => { const n = { ...cur.values }; for (const id of ids) delete n[id]; return { ...cur, values: n }; });
  };
  const resetAll = () => { mark("", "คืนค่าทั้งแผง"); setV((cur) => ({ ...cur, values: {}, off: [], paused: [] })); };
  /** พักสกิล: every card of the skill adds nothing; values, cards switched off and the skill's place are kept */
  const setPaused = (g: string, on: boolean) => {
    mark("", `${on ? "พัก" : "เปิดกลับ"} “${g === MAIN_GROUP ? "Main" : g}”`);
    setV((cur) => { const s = new Set(cur.paused ?? []); if (on) s.add(g); else s.delete(g); return { ...cur, paused: allGroups.filter((x) => s.has(x)) }; });
  };
  const setPreset = (next: ValuesDoc) => { mark("", next.preset ? `ใช้ชุดค่า “${next.preset}”` : "ชุดค่า"); setVals(next); setDirty(true); };

  // ---- the controls file (large, rarely changed) is saved again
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
  const undo = () => {
    const s = history.current.pop();
    setCanUndo(history.current.length > 0);
    if (!s) return;
    last.current = { key: "", at: 0 };
    setPress((p) => ({ n: p.n + 1, burst: p.burst + 1, what: "เลิกทำ" }));
    setVals(s.vals);
    setDirty(true);
    const d = docNow.current;
    if (d && JSON.stringify(d.group_order ?? null) !== JSON.stringify(s.order ?? null)) void saveDoc({ ...d, group_order: s.order });
  };

  // ---- skills: their order is the importance (the Agent reads top to bottom)
  const moveGroup = (g: string, to: number) => {
    const d = docNow.current;
    if (!d) return;
    const order = allGroups.filter((x) => x !== g);
    order.splice(Math.max(0, Math.min(to, order.length)), 0, g);
    if (order.join("\n") === allGroups.join("\n")) return;
    mark("", `ย้าย “${g === MAIN_GROUP ? "Main" : g}” ไปอันดับ ${order.indexOf(g) + 1}`);
    void saveDoc({ ...d, group_order: order });
  };
  const renameGroup = (g: string, n: string) => {
    if (!doc || g === MAIN_GROUP || !n || n === g) return;
    const order = (doc.group_order?.length ? doc.group_order : allGroups).map((x) => (x === g ? n : x));
    mark("", `เปลี่ยนชื่อสกิล “${g}” เป็น “${n}”`);
    const rename = (xs?: string[]) => xs?.map((x) => (x === g ? n : x));
    void saveDoc({ ...doc, group_order: [...new Set(order)], controls: doc.controls.map((c) => ((c.group || DEFAULT_GROUP) === g ? { ...c, group: n } : c)) },
      vals ? { ...vals, paused: [...new Set(rename(vals.paused))] } : undefined);
  };

  // ---- one control added, changed or deleted by hand
  const del = (id: string) => {
    const mc = mainDoc?.controls.find((x) => x.id === id);
    const gone = rulesOf(doc?.clashes, id);
    const also = gone.length ? `\nกฎคำสั่งขัดกันที่ใช้ปุ่มนี้ ${gone.length} ข้อจะถูกลบด้วย` : "";
    if (mc && mainDoc) {
      if (!window.confirm(`ลบปุ่ม "${mc.name}" ออกจากหมวด Main?\nทุก Agent ทุกผังจะไม่มีปุ่มนี้แล้ว${also}`)) return;
      void saveMain({ ...mainDoc, controls: mainDoc.controls.filter((x) => x.id !== id) });
      const nv = vals && id in vals.values ? { ...vals, values: Object.fromEntries(Object.entries(vals.values).filter(([k]) => k !== id)) } : undefined;
      if (doc && gone.length) void saveDoc({ ...doc, clashes: doc.clashes!.filter((r) => !gone.includes(r)) }, nv);
      else if (nv) { setVals(nv); setDirty(true); }
      return;
    }
    const c = doc?.controls.find((x) => x.id === id);
    if (!c || !doc || !window.confirm(`ลบปุ่ม "${c.name}"?${also}`)) return;
    const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
    if (nv) delete nv.values[id];
    void saveDoc({ ...doc, controls: doc.controls.filter((x) => x.id !== id), ...(gone.length ? { clashes: doc.clashes!.filter((r) => !gone.includes(r)) } : {}) }, nv);
  };
  /** returns false when the owner said no to a question on the way */
  const saveControl = (c: Control): boolean => {
    if (!doc) return false;
    const wasMain = mainIds.has(c.id);
    const toMain = (c.group ?? "").trim() === MAIN_GROUP;
    if (toMain && !window.confirm(`ปุ่ม "${c.name}" อยู่ในหมวด Main: ทุก Agent ทุกผังจะมีปุ่มนี้เหมือนกัน\nบันทึก?`)) return false;
    if (wasMain && !toMain && !window.confirm(`ย้ายปุ่ม "${c.name}" ออกจากหมวด Main?\nปุ่มนี้จะเหลือแค่กล่องนี้ Agent อื่นจะไม่มีแล้ว`)) return false;
    const old = byId.get(c.id);
    const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
    // a changed type or options may make the old value meaningless: start again from the default
    if (nv && old && (old.type !== c.type || JSON.stringify(old.options) !== JSON.stringify(c.options))) delete nv.values[c.id];
    const m = mainDoc ?? emptyPanel();
    if (toMain) {
      const mc = { ...c, group: MAIN_GROUP };
      void saveMain({ ...m, controls: wasMain ? m.controls.map((x) => (x.id === c.id ? mc : x)) : [...m.controls, mc] });
      if (doc.controls.some((x) => x.id === c.id)) void saveDoc({ ...doc, controls: doc.controls.filter((x) => x.id !== c.id) }, nv);
      else if (nv) { setVals(nv); setDirty(true); }
    } else {
      if (wasMain) void saveMain({ ...m, controls: m.controls.filter((x) => x.id !== c.id) });
      const exists = doc.controls.some((x) => x.id === c.id);
      void saveDoc({ ...doc, controls: exists ? doc.controls.map((x) => (x.id === c.id ? c : x)) : [...doc.controls, c] }, nv);
    }
    return true;
  };
  const setRules = (next: ClashRule[]) => {
    if (!doc) return;
    mark("", "แก้กฎคำสั่งขัดกัน");
    const rest: PanelDoc = { ...doc };
    delete rest.clashes;
    void saveDoc(next.length ? { ...rest, clashes: next } : rest);
  };

  return {
    doc, mainDoc, vals, values, controls, allGroups, offSet, pausedSet, byId, changedIds, randoms, rules, mainIds,
    build, buildErr, loadErr, saveErr, setSaveErr, dirty, openMs, press, canUndo, ctrlRef, valRef,
    change, toggleOff, reset, resetIds, resetAll, setPaused, setPreset, undo, moveGroup, renameGroup,
    del, saveControl, saveDoc, setRules, saveVals, dirtyNow, load,
  };
}
export type PanelData = ReturnType<typeof usePanel>;
