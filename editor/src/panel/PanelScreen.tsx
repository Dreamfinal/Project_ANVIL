import { useCallback, useDeferredValue, useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "../api";
import type { BlobRef, Control, Executor, PanelBuild, PanelDoc, PanelRef, ValuesDoc } from "../types";
import ControlCard from "./ControlCard";
import AnalyzeDialog from "./AnalyzeDialog";
import PresetBar from "./PresetBar";
import ControlEditor from "./ControlEditor";
import { DEFAULT_GROUP, isChanged, valueOf } from "./model";
import VirtualList, { type VirtualListHandle } from "./VirtualList";

const CARD_W = 236, CARD_H = 132, HEAD_H = 40, LINE_H = 18;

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

type Row = { kind: "head"; group: string; n: number } | { kind: "cards"; items: Control[] };

/** The control panel of one box, full screen over the flow (phase 4 section 5). */
export default function PanelScreen({ label, agentsMd, panel, locked, lockReason, onSaved, onClose, executor, requires = [] }: {
  label: string; agentsMd: string; panel: PanelRef; locked: boolean; lockReason: string;
  onSaved: (ref: PanelRef) => void; onClose: () => void;
  /** the Agent's settings, for "ให้ AI วิเคราะห์" (it runs on the same AI tool and machines) */
  executor?: Executor; requires?: string[];
}) {
  const [analyzing, setAnalyzing] = useState(false);
  const opened = useRef(performance.now());
  const [openMs, setOpenMs] = useState<number | null>(null);
  const [doc, setDoc] = useState<PanelDoc | null>(null);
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
  const [collapsed, setCollapsed] = useState<Set<string>>(new Set());
  const [showText, setShowText] = useState(false);
  const [editing, setEditing] = useState<Control | "new" | null>(null);
  const [width, setWidth] = useState(1000);
  const list = useRef<VirtualListHandle>(null);
  const saved = useRef(onSaved);
  saved.current = onSaved;

  // ---- load the two files when the panel opens (never before)
  useEffect(() => {
    let alive = true;
    Promise.all([load<PanelDoc>(panel.controls), load<ValuesDoc>(panel.values)])
      .then(([d, v]) => {
        if (alive) {
          setDoc(d);
          setVals({ schema: "anvil-panel-values/1", values: { ...(v.values ?? {}) }, presets: v.presets ?? [], preset: v.preset ?? null });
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
  const controls = doc?.controls ?? [];

  // ---- AGENTS.md ที่ใช้จริง, built by the server a moment after the last change
  // (the whole text only while it is shown: for 20,000 controls it is about 1 MB)
  useEffect(() => {
    if (!vals) return;
    const t = window.setTimeout(() => {
      api.panelBuild(agentsMd, ctrlRef, vals, showText).then((b) => { setBuild(b); setBuildErr(""); })
        .catch((e) => setBuildErr((e as Error).message));
    }, showText ? 150 : 60); // without the text the answer is small, so ask sooner
    return () => window.clearTimeout(t);
  }, [vals, ctrlRef, agentsMd, showText]);

  // ---- values are saved a moment after you stop turning (section 7, method 7)
  useEffect(() => {
    if (!vals || !dirty) return;
    const t = window.setTimeout(async () => {
      try {
        const ref = await api.putJson(vals);
        setValRef(ref);
        setDirty(false);
        setSaveErr("");
        saved.current({ controls: ctrlRef, values: ref, count: controls.length, preset: vals.preset });
      } catch (e) { setSaveErr(`บันทึกไม่ได้: ${(e as Error).message}`); }
    }, 700);
    return () => window.clearTimeout(t);
  }, [vals, dirty, ctrlRef, controls.length]);

  const change = useCallback((id: string, v: unknown) => {
    setVals((cur) => (cur ? { ...cur, values: { ...cur.values, [id]: v } } : cur));
    setDirty(true);
  }, []);
  const reset = useCallback((id: string) => {
    setVals((cur) => { if (!cur) return cur; const n = { ...cur.values }; delete n[id]; return { ...cur, values: n }; });
    setDirty(true);
  }, []);
  const resetAll = () => {
    if (!window.confirm("คืนค่าเริ่มต้นทุกปุ่มบนแผง?")) return;
    setVals((cur) => (cur ? { ...cur, values: {} } : cur));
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
  const byId = useMemo(() => new Map(controls.map((c) => [c.id, c])), [controls]);
  const edit = useCallback((id: string) => setEditing(byId.get(id) ?? null), [byId]);
  // the latest panel, for callbacks that must stay the same function (so cards are not redrawn)
  const latest = useRef({ doc, vals, saveDoc });
  latest.current = { doc, vals, saveDoc };
  const del = useCallback((id: string) => {
    const { doc: d, vals: v, saveDoc: save } = latest.current;
    const c = d?.controls.find((x) => x.id === id);
    if (!c || !d || !window.confirm(`ลบปุ่ม "${c.name}"?`)) return;
    const nv = v ? { ...v, values: { ...v.values } } : undefined;
    if (nv) delete nv.values[id];
    save({ ...d, controls: d.controls.filter((x) => x.id !== id) }, nv);
  }, []);
  const saveControl = (c: Control) => {
    if (!doc) return;
    const exists = doc.controls.some((x) => x.id === c.id);
    const old = byId.get(c.id);
    const nv = vals ? { ...vals, values: { ...vals.values } } : undefined;
    // a changed type or options may make the old value meaningless: start again from the default
    if (nv && old && (old.type !== c.type || JSON.stringify(old.options) !== JSON.stringify(c.options))) delete nv.values[c.id];
    saveDoc({ ...doc, controls: exists ? doc.controls.map((x) => (x.id === c.id ? c : x)) : [...doc.controls, c] }, nv);
    setEditing(null);
  };

  // ---- search index, built once per controls file (section 7, method 6)
  const index = useMemo(() => controls.map((c) => `${c.name} ${c.group ?? ""} ${c.help ?? ""} ${c.type}`.toLowerCase()), [controls]);
  const problems = build?.problems ?? {};
  const shown = useMemo(() => controls.filter((c, i) =>
    (!q || index[i].includes(q)) && (!onlyChanged || isChanged(c, values)) && (!onlyBad || problems[c.id])),
  [controls, index, q, onlyChanged, onlyBad, values, problems]);
  const groups = useMemo(() => {
    const m = new Map<string, Control[]>();
    for (const c of shown) { const g = c.group || DEFAULT_GROUP; if (!m.has(g)) m.set(g, []); m.get(g)!.push(c); }
    return m;
  }, [shown]);
  const perRow = Math.max(1, Math.floor((width - 16) / CARD_W));
  const { rows, heights, headAt } = useMemo(() => {
    const rows: Row[] = [], heights: number[] = [], headAt = new Map<string, number>();
    for (const [g, cs] of groups) {
      headAt.set(g, rows.length);
      rows.push({ kind: "head", group: g, n: cs.length }); heights.push(HEAD_H);
      if (collapsed.has(g)) continue;
      for (let i = 0; i < cs.length; i += perRow) { rows.push({ kind: "cards", items: cs.slice(i, i + perRow) }); heights.push(CARD_H); }
    }
    return { rows, heights, headAt };
  }, [groups, perRow, collapsed]);
  const changedCount = useMemo(() => controls.filter((c) => isChanged(c, values)).length, [controls, values]);
  const headings = useMemo(() => agentsMd.split("\n").map((l) => /^#{1,6}\s+(.*\S)/.exec(l)?.[1]).filter(Boolean) as string[], [agentsMd]);
  const toggle = (g: string) => setCollapsed((s) => { const n = new Set(s); if (n.has(g)) n.delete(g); else n.add(g); return n; });

  const renderRow = (i: number) => {
    const r = rows[i];
    if (r.kind === "head") {
      return (
        <div className="grp-head" onClick={() => toggle(r.group)}>
          <span>{collapsed.has(r.group) ? "▸" : "▾"}</span> <b>{r.group}</b> <span className="muted">{r.n.toLocaleString()} ปุ่ม</span>
        </div>
      );
    }
    return (
      <div className="ctl-row">
        {r.items.map((c) => (
          <ControlCard key={c.id} c={c} value={valueOf(c, values)} changed={isChanged(c, values)} problem={problems[c.id]}
            locked={locked} onChange={change} onReset={reset} onEdit={edit} onDelete={del} />
        ))}
      </div>
    );
  };

  const lines = useMemo(() => (build?.text ?? "").split("\n"), [build]);
  const marked = useMemo(() => {
    const s = new Set<number>();
    for (const [a, z] of build?.marks ?? []) for (let k = a; k <= z; k++) s.add(k);
    return s;
  }, [build]);
  const lineHeights = useMemo(() => lines.map(() => LINE_H), [lines]);

  return createPortal(
    <div className="panel-screen">
      <div className="ps-top">
        <b className="ps-title">🎛 แผงควบคุม · {label}</b>
        <input className="ps-search" placeholder="ค้นหาปุ่ม (ชื่อ หมวด คำอธิบาย)" value={search} onChange={(e) => setSearch(e.target.value)} />
        <label className="check small"><input type="checkbox" checked={onlyChanged} onChange={(e) => setOnlyChanged(e.target.checked)} />ดูเฉพาะที่ปรับแล้ว ({changedCount.toLocaleString()})</label>
        <label className="check small"><input type="checkbox" checked={onlyBad} onChange={(e) => setOnlyBad(e.target.checked)} />ดูเฉพาะที่ใช้ไม่ได้ ({Object.keys(problems).length.toLocaleString()})</label>
        {vals && <PresetBar vals={vals} locked={locked} onChange={(next) => { setVals(next); setDirty(true); }} />}
        <span className="grow" />
        <span className="muted small">
          {controls.length.toLocaleString()} ปุ่ม · AGENTS.md ที่ใช้จริง {build ? `${build.chars.toLocaleString()} ตัวอักษร` : "…"}
          {openMs !== null && ` · เปิดใน ${(openMs / 1000).toFixed(2)} วิ`}
        </span>
        <span className={`small ${saveErr ? "lv-error" : dirty ? "lv-warning" : "muted"}`}>{saveErr || (dirty ? "● ยังไม่บันทึก" : "✓ บันทึกแล้ว")}</span>
        {!locked && executor && <button onClick={() => setAnalyzing(true)} disabled={!doc || !agentsMd.trim()}
          title={agentsMd.trim() ? "ให้ AI อ่าน AGENTS.md แล้วสร้างปุ่มให้" : "ยังไม่มี AGENTS.md"}>🤖 ให้ AI วิเคราะห์</button>}
        {!locked && <button onClick={() => setEditing("new")}>+ เพิ่มปุ่ม</button>}
        {!locked && <button onClick={resetAll} disabled={!changedCount}>คืนค่าเริ่มต้นทั้งแผง</button>}
        <button className={showText ? "primary" : ""} onClick={() => setShowText(!showText)}>ดู AGENTS.md ที่ใช้จริง</button>
        <button onClick={onClose}>ปิด</button>
      </div>
      {locked && <div className="ps-lock">🔒 {lockReason}</div>}
      {(loadErr || buildErr) && <div className="form-error">{loadErr || `ประกอบ AGENTS.md ไม่ได้: ${buildErr}`}</div>}
      <div className="ps-main">
        <div className="ps-side">
          <div className="muted small">หมวด ({groups.size})</div>
          {[...groups].map(([g, cs]) => (
            <button key={g} className="ps-grp" onClick={() => { setCollapsed((s) => { const n = new Set(s); n.delete(g); return n; }); window.setTimeout(() => list.current?.scrollToIndex(headAt.get(g) ?? 0), 0); }}>
              <span>{g}</span><span className="muted">{cs.length.toLocaleString()}</span>
            </button>
          ))}
          {build && build.unsupported.length > 0 && (
            <div className="ps-unsup small">
              <b>ชนิดที่ยังไม่รองรับ ({build.unsupported.length})</b>
              {build.unsupported.slice(0, 30).map((u) => <div key={u.id} className="muted">{u.name ?? u.id} · {u.type}</div>)}
            </div>
          )}
          {build && build.random.length > 0 && <div className="muted small">ปุ่มสุ่ม {build.random.length.toLocaleString()} ปุ่ม ทอยใหม่ทุกงาน</div>}
        </div>
        <div className="ps-board">
          {!doc && !loadErr && <div className="muted ps-empty">กำลังเปิดแผง…</div>}
          {doc && controls.length === 0 && <div className="muted ps-empty">ยังไม่มีปุ่ม กด "🤖 ให้ AI วิเคราะห์" ให้ AI สร้างปุ่มจาก AGENTS.md หรือกด "+ เพิ่มปุ่ม" เอง</div>}
          {doc && controls.length > 0 && rows.length === 0 && <div className="muted ps-empty">ไม่มีปุ่มที่ตรงกับที่ค้นหา</div>}
          {doc && rows.length > 0 && <VirtualList ref={list} heights={heights} render={renderRow} onWidth={setWidth} />}
        </div>
        {showText && (
          <div className="ps-text">
            <div className="muted small ps-text-head">
              AGENTS.md ที่ใช้จริง · {lines.length.toLocaleString()} บรรทัด · <span className="from-panel">ส่วนที่มาจากแผง</span>
              {build && build.random.length > 0 && " · ⟦สุ่ม:n⟧ = Worker ทอยแล้วเติมทุกงาน"}
            </div>
            <VirtualList heights={lineHeights} render={(i) => (
              <div className={`md-line${marked.has(i + 1) ? " from-panel" : ""}`}><span className="ln">{i + 1}</span>{lines[i] || " "}</div>
            )} />
          </div>
        )}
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
      {editing && (
        <ControlEditor initial={editing === "new" ? null : editing} groups={[...new Set(controls.map((c) => c.group || DEFAULT_GROUP))]}
          headings={headings} onSave={saveControl} onClose={() => setEditing(null)} />
      )}
    </div>,
    document.body,
  );
}
