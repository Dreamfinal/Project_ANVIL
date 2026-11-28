import { useEffect, useMemo, useRef, useState } from "react";
import { api, type FarAgent, type LibAgent, type LibAgentInfo } from "../api";
import AgentEditor from "./AgentEditor";
import { KIND_ICON, KIND_LABEL, KINDS, NO_CATEGORY, isKind, type AgentLibrary, type Kind } from "./useLibrary";

/** 📚 the Agent library of the factory open on the screen (phase 7 item 203, owner 28 Nov 2026 "ใช้แบบ Claude", the
 *  mockup work/mockups/factory-agent-library-claude.html): a drawer from the bottom of the board, as wide as the board.
 *  Rows grouped by หมวด; the edit pane opens beside the list (the next Agent is one press away); ticks, Shift for a
 *  range, a group's tick for the whole group; ลบ goes at once and เลิกทำ brings the whole batch back. Every tick is of
 *  this factory: another factory opened = nothing ticked. */
type Tab = "here" | "far";
type UseFilter = "all" | "free" | "used";
const USE_LABEL: Record<UseFilter, string> = { all: "ทุกตัว", free: "ว่าง", used: "ใช้อยู่" };
const H_KEY = "anvil.drawer.h";
type Toast = { msg: string; warn?: string; undo?: () => void; extra?: [string, () => void][]; bad?: boolean };
type Menu = { x: number; y: number; items: ({ t: string; go: () => void; warn?: boolean } | "-" | { cap: string })[] };

const readNum = (k: string, d: number) => { try { const v = Number(localStorage.getItem(k)); return v > 0 ? v : d; } catch { return d; } };
const keep = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } };
const kindOf = (k: string): Kind => (isKind(k) ? k : "agent");
const byName = (a: { name: string }, b: { name: string }) => a.name.localeCompare(b.name, "th");

export default function AgentDrawer({ library, ducking, onGrab, editId, onEdit, onClose, forBox, onForBoxDone, lockOf, paneLock, paneLockedBy, onShowBox }: {
  library: AgentLibrary;
  /** an Agent is being dragged out: the drawer gets out of the way so the boxes show */
  ducking: boolean;
  onGrab: (e: React.PointerEvent, a: LibAgentInfo) => void;
  /** the Agent in the edit pane (null: none) */
  editId: string | null; onEdit: (id: string | null) => void;
  onClose: () => void;
  /** opened from a box without an Agent ("เลือกจากคลัง"): its rows say "ใส่กล่องนี้" */
  forBox: { id: string; label: string } | null; onForBoxDone: () => void;
  /** who else is editing this Agent now (editing together), or null */
  lockOf: (id: string) => string | null;
  paneLock: string | null; paneLockedBy: (id: string) => React.ReactNode | undefined;
  /** take the board to a box (the "ใช้ในกล่อง …" of a row) */
  onShowBox: (boxId: string) => void;
}) {
  const { lib, flowName, boxesOf, remaining } = library;
  const [h, setH] = useState(() => readNum(H_KEY, 420));
  const [tab, setTab] = useState<Tab>("here");
  const [q, setQ] = useState("");
  const [use, setUse] = useState<UseFilter>(forBox ? "free" : "all");
  const [kind, setKind] = useState<Kind | "all">("all");
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(new Set());
  const [picked, setPicked] = useState<ReadonlySet<string>>(new Set());
  const lastTick = useRef<string | null>(null);
  const [toast, setToast] = useState<Toast | null>(null);
  const toastTimer = useRef<number | null>(null);
  const [menu, setMenu] = useState<Menu | null>(null);
  const [adding, setAdding] = useState(false);
  const [far, setFar] = useState<{ agents: FarAgent[]; more: boolean } | null>(null);
  const [farErr, setFarErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [peek, setPeek] = useState<FarAgent | null>(null);
  const searchRef = useRef<HTMLInputElement>(null);

  const say = (t: Toast) => {
    if (toastTimer.current) window.clearTimeout(toastTimer.current);
    setToast(t);
    toastTimer.current = window.setTimeout(() => setToast(null), t.undo ? 12000 : 6000);  // เลิกทำ stays 12 s
  };
  // another factory: nothing of the one before stays ticked (a ลบ never reaches it), its own list
  useEffect(() => { setPicked(new Set()); lastTick.current = null; setTab("here"); setQ(""); setToast(null); setPeek(null); setFar(null); }, [flowName]);
  useEffect(() => { if (forBox) { setTab("here"); setUse("free"); } }, [forBox]);
  useEffect(() => { searchRef.current?.focus({ preventScroll: true }); }, []);

  // ---- this factory's rows, as shown (search, filters), grouped by หมวด
  const isUsed = (id: string) => (boxesOf.get(id)?.length ?? 0) > 0;
  const shown = useMemo(() => {
    const words = q.trim().toLowerCase();
    return (lib ?? []).filter((a) => {
      if (kind !== "all" && kindOf(a.kind) !== kind) return false;
      if (words && !`${a.name} ${a.category}`.toLowerCase().includes(words)) return false;
      if (use === "free" && isUsed(a.id)) return false;
      if (use === "used" && !isUsed(a.id)) return false;
      return true;
    });
  }, [lib, q, kind, use, boxesOf]);  // eslint-disable-line react-hooks/exhaustive-deps
  const groups = useMemo(() => {
    const m = new Map<string, LibAgentInfo[]>();
    for (const a of shown) { const g = a.category || NO_CATEGORY; m.set(g, [...(m.get(g) ?? []), a]); }
    return [...m].sort(([a], [b]) => (a === NO_CATEGORY ? 1 : b === NO_CATEGORY ? -1 : a.localeCompare(b, "th"))).map(([g, l]) => [g, l.sort(byName)] as const);
  }, [shown]);
  const order = useMemo(() => groups.flatMap(([g, l]) => (collapsed.has(g) ? [] : l)), [groups, collapsed]);

  // ---- 🔎 the other factories (the Server says which ones this person may open)
  useEffect(() => {
    if (tab !== "far") return;
    let alive = true;
    setFarErr("");
    const t = window.setTimeout(() => {
      api.searchAgents(q.trim(), flowName).then((r) => { if (alive) setFar(r); }, (e) => { if (alive) { setFar({ agents: [], more: false }); setFarErr((e as Error).message); } });
    }, 250);
    return () => { alive = false; window.clearTimeout(t); };
  }, [tab, q, flowName]);
  const farShown = useMemo(() => (far?.agents ?? []).filter((a) => kind === "all" || kindOf(a.kind) === kind), [far, kind]);
  const farGroups = useMemo(() => {
    const m = new Map<string, FarAgent[]>();
    for (const a of farShown) m.set(a.factory, [...(m.get(a.factory) ?? []), a]);
    return [...m].sort(([a], [b]) => a.localeCompare(b, "th")).map(([g, l]) => [g, l.sort(byName)] as const);
  }, [farShown]);
  const farOrder = useMemo(() => farGroups.flatMap(([g, l]) => (collapsed.has(g) ? [] : l)), [farGroups, collapsed]);
  const namesHere = useMemo(() => new Set((lib ?? []).map((a) => a.name)), [lib]);
  const farKey = (a: FarAgent) => `${a.factory}\u0000${a.id}`;

  // ---- ticks (of this tab only: a tab change clears them)
  const tickable = tab === "here" ? order.filter((a) => !isUsed(a.id)).map((a) => a.id) : farOrder.map(farKey);
  const visibleOrder = tab === "here" ? order.map((a) => a.id) : farOrder.map(farKey);
  const tick = (key: string, on: boolean, shift: boolean) => {
    const next = new Set(picked);
    const ok = new Set(tickable);
    if (shift && lastTick.current && lastTick.current !== key) {
      let i = visibleOrder.indexOf(lastTick.current), j = visibleOrder.indexOf(key);
      if (i >= 0 && j >= 0) {
        if (i > j) [i, j] = [j, i];
        for (const k of visibleOrder.slice(i, j + 1)) if (ok.has(k)) { if (on) next.add(k); else next.delete(k); }
      }
    } else if (on) next.add(key); else next.delete(key);
    lastTick.current = key;
    setPicked(next);
  };
  const tickMany = (keys: string[], on: boolean) => {
    const next = new Set(picked);
    for (const k of keys) { if (on) next.add(k); else next.delete(k); }
    setPicked(next);
  };
  // a ticked one put on a box meanwhile (here or by someone else) stays ticked: the Server says it was not deleted
  const pickedNow = [...picked].filter((k) => (tab === "here" ? (lib ?? []).some((a) => a.id === k) : farOrder.some((a) => farKey(a) === k)));
  const switchTab = (t: Tab) => { if (t === tab) return; setTab(t); setPicked(new Set()); lastTick.current = null; setPeek(null); };

  // ---- actions
  const doDelete = async (ids: string[]) => {
    if (!ids.length || busy) return;
    setBusy(true);
    const r = await library.removeMany(ids);
    setBusy(false);
    if (!r) return;
    const gone = new Set(r.deleted);
    setPicked((p) => new Set([...p].filter((k) => !gone.has(k) && !r.skipped.some((s) => s.id === k))));
    if (editId && gone.has(editId)) onEdit(null);
    const warn = r.skipped.length ? `ข้าม ${r.skipped.length} ตัวที่อยู่ในกล่อง: ${r.skipped.map((s) => `${s.name} (${s.boxes.join(", ")})`).join(", ")}` : undefined;
    if (!r.deleted.length) { say({ msg: "ไม่ได้ลบ", warn, bad: true }); return; }
    const one = r.deleted.length === 1 ? (lib ?? []).find((a) => a.id === r.deleted[0])?.name : null;
    const undo = r.undo;
    say({ msg: one ? `ลบ "${one}" แล้ว` : `ลบ ${r.deleted.length} ตัวแล้ว`, warn,
      undo: undo ? async () => { const b = await library.restore(undo); if (b) say({ msg: `คืน ${b.restored.length} ตัวแล้ว พร้อมชื่อ หมวด และคำสั่งเดิม` }); } : undefined });
  };
  const doTake = async (keys: string[]) => {
    const byFactory = new Map<string, string[]>();
    for (const k of keys) { const [f, id] = k.split("\u0000"); byFactory.set(f, [...(byFactory.get(f) ?? []), id]); }
    if (!byFactory.size || busy) return;
    setBusy(true);
    const made: LibAgent[] = [];
    for (const [f, ids] of byFactory) { const r = await library.take(f, ids); if (r) made.push(...r.made); }
    setBusy(false);
    setPicked(new Set());
    if (!made.length) return;
    say({ msg: `คัดลอก ${made.length} ตัวมาไว้ใน ${flowName} แล้ว (เป็นตัวใหม่ของโรงงานนี้ แก้แล้วต้นทางไม่เปลี่ยน)`,
      undo: async () => { const r = await library.removeMany(made.map((a) => a.id)); if (r?.deleted.length) say({ msg: "ยกเลิกการคัดลอกแล้ว" }); },
      extra: [["ไปดูในโรงงานนี้", () => { switchTab("here"); setQ(""); onEdit(made[0].id); setToast(null); }]] });
  };
  const doRegroup = async (cat: string) => {
    const ids = pickedNow;
    const was = new Map((lib ?? []).filter((a) => ids.includes(a.id)).map((a) => [a.id, a.category]));
    const r = await library.regroup(ids, cat);
    if (!r) return;
    setPicked(new Set());
    say({ msg: `ย้าย ${r.moved} ตัวไปหมวด "${cat || NO_CATEGORY}" แล้ว`, undo: async () => {
      const back = new Map<string, string[]>();
      for (const [id, c] of was) back.set(c, [...(back.get(c) ?? []), id]);
      for (const [c, l] of back) await library.regroup(l, c);
    } });
  };
  const make = async (k: Kind) => {
    setAdding(false);
    const a = await library.create(k, `${KIND_LABEL[k]} ใหม่`);
    if (!a) return;
    switchTab("here"); setQ(""); setUse("all");
    onEdit(a.id);
    say({ msg: `สร้าง "${a.name}" ใน ${flowName} แล้ว · ตั้งชื่อในช่องแก้ทางขวาได้เลย` });
  };
  const put = async (a: LibAgentInfo) => {
    if (!forBox) return;
    if (await library.attach(forBox.id, a.id)) { onShowBox(forBox.id); onForBoxDone(); }
  };
  const openMenu = (e: React.MouseEvent, items: Menu["items"]) => {
    e.stopPropagation();
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    setMenu({ x: Math.max(8, r.right - 230), y: r.bottom + 4, items });
  };
  const rowMenu = (e: React.MouseEvent, a: LibAgentInfo) => openMenu(e, [
    { t: "✎ แก้", go: () => onEdit(a.id) },
    { t: "⧉ ทำสำเนา", go: async () => { const c = await library.copy(a.id); if (c) { onEdit(c.id); say({ msg: `ทำสำเนาเป็น "${c.name}" แล้ว`, undo: async () => { await library.removeMany([c.id]); } }); } } },
    { t: "➕ เพิ่มจำนวนตัว", go: () => library.update(a.id, { total: a.total + 1 }) },
    ...(a.total > 1 && remaining(a) > 0 ? [{ t: "➖ ลดจำนวนตัว", go: () => library.update(a.id, { total: a.total - 1 }) }] : []),
    ...((boxesOf.get(a.id) ?? []).length ? ["-" as const, { cap: "ใช้อยู่ในกล่อง" },
      ...(boxesOf.get(a.id) ?? []).map((b) => ({ t: `↩ เอาออกจากกล่อง ${b.label}`, go: () => { library.detach(b.id); say({ msg: `เอา "${a.name}" ออกจากกล่อง ${b.label} แล้ว · ยังอยู่ในคลัง ใช้ต่อได้`, undo: () => { void library.attach(b.id, a.id); } }); } }))] : []),
  ]);
  const regroupMenu = (e: React.MouseEvent) => {
    const cats = [...new Set((lib ?? []).map((a) => a.category).filter(Boolean))].sort((a, b) => a.localeCompare(b, "th"));
    openMenu(e, [{ cap: `ย้าย ${pickedNow.length} ตัวไปหมวด` }, ...cats.map((c) => ({ t: c, go: () => doRegroup(c) })),
      { t: NO_CATEGORY, go: () => doRegroup("") }, "-",
      { t: "＋ หมวดใหม่…", go: () => { const c = window.prompt("ชื่อหมวดใหม่")?.trim(); if (c) doRegroup(c.slice(0, 80)); } }]);
  };

  // ---- keys: Esc closes what is on top · ↑ ↓ the next Agent in the pane (not while typing)
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (ducking) return;
      const t = e.target as HTMLElement | null;
      if (t?.closest(".modal")) return;
      if (e.key === "Escape") {
        if (menu) setMenu(null); else if (adding) setAdding(false); else if (peek) setPeek(null); else if (editId) onEdit(null); else onClose();
        return;
      }
      // ↑ ↓ from the search box too (it has no use for them, and it keeps the focus after a press on a row)
      if (t?.closest("input:not([type=checkbox]):not(.lib-search), textarea, select, [contenteditable=true]")) return;
      if ((e.key === "ArrowDown" || e.key === "ArrowUp") && editId && tab === "here") {
        const i = order.findIndex((a) => a.id === editId);
        const n = order[i + (e.key === "ArrowDown" ? 1 : -1)];
        if (n) { e.preventDefault(); onEdit(n.id); }
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [ducking, menu, adding, peek, editId, tab, order, onEdit, onClose]);
  useEffect(() => { if (!menu) return; const off = () => setMenu(null); window.addEventListener("pointerdown", off); return () => window.removeEventListener("pointerdown", off); }, [menu]);
  useEffect(() => { document.querySelector(`.lib-row[data-id="${CSS.escape(editId ?? "")}"]`)?.scrollIntoView({ block: "nearest" }); }, [editId]);

  // drag the top edge to make the drawer taller or shorter
  const resize = (e: React.PointerEvent) => {
    e.preventDefault();
    const y0 = e.clientY, h0 = h;
    const box = (e.currentTarget as HTMLElement).closest(".canvas") as HTMLElement | null;
    const max = Math.max(260, (box?.clientHeight ?? 600) - 40);
    let last = h0;
    const move = (ev: PointerEvent) => { last = Math.min(max, Math.max(220, h0 + (y0 - ev.clientY))); setH(last); };
    const up = () => { window.removeEventListener("pointermove", move); keep(H_KEY, String(Math.round(last))); };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up, { once: true });
  };

  const used = (lib ?? []).filter((a) => isUsed(a.id)).length;
  const editIdx = editId ? order.findIndex((a) => a.id === editId) : -1;
  const groupHead = (g: string, keys: string[], n: number, sub: string, icon = "") => {
    const all = keys.length > 0 && keys.every((k) => picked.has(k));
    const some = keys.some((k) => picked.has(k));
    return (
      <div className="lib-cat" key={`g:${g}`}>
        <input type="checkbox" disabled={!keys.length} checked={all} ref={(el) => { if (el) el.indeterminate = some && !all; }}
          title={tab === "here" ? "เลือกทุกตัวที่ว่างในหมวดนี้" : "เลือกทุกตัวในกลุ่มนี้"} onChange={(e) => tickMany(keys, e.target.checked)} />
        <button className="lib-tw" onClick={() => setCollapsed((c) => { const x = new Set(c); if (x.has(g)) x.delete(g); else x.add(g); return x; })}>
          {collapsed.has(g) ? "▸" : "▾"} {icon}{g}
        </button>
        <span className="muted">{n} ตัว{sub}</span>
      </div>
    );
  };

  const hereRow = (a: LibAgentInfo) => {
    const boxes = boxesOf.get(a.id) ?? [];
    const left = remaining(a);
    const k = kindOf(a.kind);
    const who = lockOf(a.id);
    const inThis = forBox ? boxes.some((b) => b.id === forBox.id) : false;
    return (
      <div key={a.id} data-id={a.id} className={`lib-row${picked.has(a.id) ? " sel" : ""}${editId === a.id ? " open" : ""}`}
        title={left > 0 ? "กดเพื่อแก้ · ลากไปวางที่กล่องงานได้" : "กดเพื่อแก้"}
        onPointerDown={(e) => { if (left > 0 && e.button === 0 && !(e.target as HTMLElement).closest("button, input, .lib-tag")) onGrab(e, a); }}
        onClick={(e) => { if (left <= 0 && !(e.target as HTMLElement).closest("button, input")) onEdit(a.id); }}>
        {boxes.length
          ? <span className="lib-lock" title={`ใช้อยู่ในกล่อง ${boxes.map((b) => b.label).join(", ")} · ลบไม่ได้ (เอาออกจากกล่องก่อน ทางเมนู ⋯)`}>🔒</span>
          : <input type="checkbox" checked={picked.has(a.id)} title="เลือก (Shift = เลือกทั้งช่วง)"
              onClick={(e) => { e.stopPropagation(); tick(a.id, (e.target as HTMLInputElement).checked, e.shiftKey); }} onChange={() => { /* onClick */ }} />}
        <span className="lib-ic">{KIND_ICON[k]}</span>
        <div className="lib-main">
          <div className="lib-nm">{a.name}</div>
          <div className="lib-sub">
            <span>{a.category || NO_CATEGORY} · {KIND_LABEL[k]}</span>
            {boxes.map((b) => <button key={b.id} className="lib-tag used" title="ไปดูกล่องนี้ในผัง" onClick={(e) => { e.stopPropagation(); onShowBox(b.id); }}>ใช้ในกล่อง {b.label} ↗</button>)}
            {left > 0 && <span className="lib-tag free">ว่าง {left} ตัว</span>}
            {a.from && <span className="lib-tag from" title="สำเนาของโรงงานนี้เอง แก้แล้วต้นทางไม่เปลี่ยน">จาก {a.from}</span>}
            {who && <span className="lib-tag edit">✎ {who} กำลังแก้</span>}
          </div>
        </div>
        <div className="lib-acts">
          {forBox && <button className={inThis ? "small" : "small primary"} disabled={inThis || left <= 0} title={left <= 0 && !inThis ? "ใช้ครบทุกตัวแล้ว" : ""}
            onClick={(e) => { e.stopPropagation(); void put(a); }}>{inThis ? "อยู่ในกล่องนี้" : "ใส่กล่องนี้"}</button>}
          <button className="icon-btn lib-trash" disabled={boxes.length > 0 || busy} title={boxes.length ? `ใช้อยู่ในกล่อง ${boxes.map((b) => b.label).join(", ")} · เอาออกจากกล่องก่อน (เมนู ⋯)` : "ลบ (เลิกทำได้)"}
            onClick={(e) => { e.stopPropagation(); void doDelete([a.id]); }}>🗑</button>
          <button className="icon-btn" title="อื่นๆ" onClick={(e) => rowMenu(e, a)}>⋯</button>
        </div>
      </div>
    );
  };

  const farRow = (a: FarAgent) => {
    const key = farKey(a);
    const k = kindOf(a.kind);
    return (
      <div key={key} className={`lib-row${picked.has(key) ? " sel" : ""}${peek && farKey(peek) === key ? " open" : ""}`} onClick={() => setPeek(a)}>
        <input type="checkbox" checked={picked.has(key)} title="เลือก (Shift = เลือกทั้งช่วง)"
          onClick={(e) => { e.stopPropagation(); tick(key, (e.target as HTMLInputElement).checked, e.shiftKey); }} onChange={() => { /* onClick */ }} />
        <span className="lib-ic">{KIND_ICON[k]}</span>
        <div className="lib-main">
          <div className="lib-nm">{a.name}</div>
          <div className="lib-sub">
            <span className="lib-tag from">🏭 {a.factory}</span>
            <span>{a.category || NO_CATEGORY} · {KIND_LABEL[k]}</span>
            {namesHere.has(a.name) && <span className="lib-tag dup">โรงงานนี้มีชื่อนี้แล้ว</span>}
          </div>
        </div>
        <div className="lib-acts">
          <button className="small" disabled={busy} onClick={(e) => { e.stopPropagation(); void doTake([key]); }}>⧉ คัดลอกมาโรงงานนี้</button>
        </div>
      </div>
    );
  };

  const n = pickedNow.length;
  const allTicked = tickable.length > 0 && tickable.every((k) => picked.has(k));
  const pane = tab === "here" && editId
    ? <AgentEditor id={editId} library={library} lock={paneLock} lockedBy={paneLockedBy(editId)} onClose={() => onEdit(null)}
        onPrev={editIdx > 0 ? () => onEdit(order[editIdx - 1].id) : null}
        onNext={editIdx >= 0 && editIdx < order.length - 1 ? () => onEdit(order[editIdx + 1].id) : null} />
    : tab === "far" && peek ? <FarPeek a={peek} onClose={() => setPeek(null)} onTake={() => doTake([farKey(peek)])} busy={busy} /> : null;

  return (
    <div className={`agent-drawer lib${ducking ? " ducking" : ""}`} style={{ height: h }} onPointerDown={(e) => e.stopPropagation()}>
      <div className="drawer-grip" onPointerDown={resize} title="ลากขึ้นลงเพื่อปรับความสูง" />
      <div className="drawer-head">
        <b>📚 คลัง Agent · <span className="lib-factory">{flowName || "ยังไม่ได้เปิดโรงงาน"}</span></b>
        <span className="muted small">{lib ? `${lib.length.toLocaleString()} ตัว · ใช้ในกล่อง ${used} · ว่าง ${lib.length - used} · ทุกคนในโรงงานนี้เห็นชุดเดียวกัน` : "กำลังโหลด…"}</span>
        <span className="grow" />
        <span className="drawer-new">
          <button className="primary" disabled={!flowName} onClick={() => setAdding(!adding)} title="สร้าง Agent ใหม่ในโรงงานนี้">+ สร้าง Agent ▾</button>
          {adding && (
            <div className="drawer-new-menu">
              <div className="muted small lib-cap">สร้างในโรงงานนี้ · เลือกชนิด</div>
              {KINDS.map((k) => <button key={k} onClick={() => make(k)}>{KIND_ICON[k]} {KIND_LABEL[k]}</button>)}
            </div>
          )}
        </span>
        <button className="icon-btn" onClick={onClose} title="เก็บคลังลง (Esc)" aria-label="เก็บคลังลง">✕</button>
      </div>
      {forBox && tab === "here" && (
        <div className="lib-forbox">🎯 กำลังเลือก Agent ให้กล่อง <b>{forBox.label}</b>
          <span className="small"> · กด "ใส่กล่องนี้" ที่แถวที่ว่าง หรือลากแถวไปวางที่กล่อง</span>
          <span className="grow" /><button className="link small" onClick={onForBoxDone}>เลิกเลือกให้กล่อง</button>
        </div>
      )}
      <div className="lib-tools">
        <div className="lib-tabs">
          <button className={tab === "here" ? "on" : ""} onClick={() => switchTab("here")}>โรงงานนี้<span className="n">{lib?.length ?? "…"}</span></button>
          <button className={tab === "far" ? "on" : ""} onClick={() => switchTab("far")}>🔎 ค้นหาข้ามโรงงาน</button>
        </div>
        <input ref={searchRef} className="lib-search" value={q} onChange={(e) => setQ(e.target.value)}
          placeholder={tab === "far" ? "ค้นชื่อ หมวด หรือชื่อโรงงานต้นทาง" : "ค้นชื่อ หรือหมวด ในโรงงานนี้"} />
        {tab === "here" && <span className="lib-chips">{(Object.keys(USE_LABEL) as UseFilter[]).map((u) =>
          <button key={u} className={`chip${use === u ? " on" : ""}`} onClick={() => setUse(u)}>{USE_LABEL[u]}</button>)}</span>}
        <select value={kind} onChange={(e) => setKind(e.target.value as Kind | "all")} title="ชนิด">
          <option value="all">ทุกชนิด</option>
          {KINDS.map((k) => <option key={k} value={k}>{KIND_ICON[k]} {KIND_LABEL[k]}</option>)}
        </select>
      </div>
      <div className={`lib-split${pane ? " pane" : ""}`}>
        <div className="lib-listwrap">
          <div className="lib-list">
            {tab === "here" && !lib && <div className="muted drawer-empty">กำลังโหลด…</div>}
            {tab === "here" && lib && !shown.length && <div className="muted drawer-empty">{lib.length
              ? "ไม่มี Agent ที่ตรงกับคำค้นหรือตัวกรอง" : "โรงงานนี้ยังไม่มี Agent · กด \"+ สร้าง Agent\" หรือไปที่ \"ค้นหาข้ามโรงงาน\""}</div>}
            {tab === "here" && groups.map(([g, l]) => [
              groupHead(g, l.filter((a) => !isUsed(a.id)).map((a) => a.id), l.length, ` · ว่าง ${l.filter((a) => !isUsed(a.id)).length}`),
              ...(collapsed.has(g) ? [] : l.map(hereRow)),
            ])}
            {tab === "far" && !far && <div className="muted drawer-empty">กำลังค้นหา…</div>}
            {tab === "far" && far && !farShown.length && <div className="muted drawer-empty">{farErr || "ไม่พบ Agent ที่ตรงกับคำค้นในโรงงานอื่นที่คุณเปิดได้"}</div>}
            {tab === "far" && farGroups.map(([g, l]) => [
              groupHead(g, l.map(farKey), l.length, "", "🏭 "),
              ...(collapsed.has(g) ? [] : l.map(farRow)),
            ])}
            {tab === "far" && far?.more && <div className="muted small drawer-empty">แสดง {far.agents.length} ตัวแรก · พิมพ์คำค้นให้แคบลง</div>}
          </div>
          <div className="lib-selbar">
            <label className="lib-all"><input type="checkbox" disabled={!tickable.length} checked={allTicked}
              ref={(el) => { if (el) el.indeterminate = n > 0 && !allTicked; }}
              onChange={(e) => tickMany(tickable, e.target.checked)} />
              <span className="small">{tab === "here" ? `เลือกทุกตัวที่ว่างในผลค้นหา (${tickable.length})` : `เลือกทุกตัวในผลค้นหา (${tickable.length})`}</span></label>
            <span className="grow" />
            {n > 0 ? <>
              <b>เลือก {n} ตัว</b>
              {tab === "here" ? <>
                <button onClick={regroupMenu}>ย้ายหมวด ▾</button>
                <button className="danger solid" disabled={busy} onClick={() => doDelete(pickedNow)}>🗑 ลบ {n} ตัวที่เลือก</button>
              </> : <button className="primary" disabled={busy} onClick={() => doTake(pickedNow)}>⧉ คัดลอก {n} ตัวมาโรงงานนี้</button>}
              <button className="link small" onClick={() => setPicked(new Set())}>ล้างที่เลือก</button>
            </> : <span className="muted small">{tab === "here" ? "ติ๊กแถว · Shift+ติ๊ก = เลือกทั้งช่วง · 🔒 = ใช้อยู่ในกล่อง ลบไม่ได้" : "ติ๊กหลายตัวเพื่อคัดลอกทีเดียว"}</span>}
          </div>
          {toast && (
            <div className="lib-toast">
              <span>{toast.bad ? "⚠ " : ""}{toast.msg}{toast.warn && <span className="lib-warn">⚠ {toast.warn}</span>}</span>
              {toast.extra?.map(([l, go]) => <button key={l} onClick={go}>{l}</button>)}
              {toast.undo && <button onClick={() => { const u = toast.undo!; setToast(null); u(); }}>↶ เลิกทำ</button>}
              <button onClick={() => setToast(null)} title="ปิด">✕</button>
            </div>
          )}
        </div>
        {pane}
      </div>
      {menu && (
        <div className="lib-menu" style={{ left: menu.x, top: menu.y }} onPointerDown={(e) => e.stopPropagation()}>
          {menu.items.map((it, i) => it === "-" ? <hr key={i} /> : "cap" in it ? <div key={i} className="lib-cap muted small">{it.cap}</div>
            : <button key={i} className={it.warn ? "warn" : ""} onClick={() => { setMenu(null); it.go(); }}>{it.t}</button>)}
        </div>
      )}
    </div>
  );
}

/** an Agent of another factory, to look at before copying (its settings read once; nothing of it changes here) */
function FarPeek({ a, onClose, onTake, busy }: { a: FarAgent; onClose: () => void; onTake: () => void; busy: boolean }) {
  const [md, setMd] = useState<string | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    let alive = true;
    setMd(null); setErr("");
    api.agentsFull(a.factory, [a.id]).then((r) => {
      if (!alive) return;
      const d = r.agents[0]?.def as { agents_md?: unknown } | undefined;
      setMd(typeof d?.agents_md === "string" ? d.agents_md : "");
    }, (e) => { if (alive) setErr((e as Error).message); });
    return () => { alive = false; };
  }, [a.factory, a.id]);
  const k = kindOf(a.kind);
  return (
    <div className="agent-pane">
      <div className="pe-head"><b>ดู Agent (โรงงานอื่น)</b><span className="grow" /><button className="icon-btn" title="ปิด (Esc)" onClick={onClose}>✕</button></div>
      <div className="pe-body">
        <div className="lib-readonly small">อยู่ใน 🏭 <b>{a.factory}</b> · ดูได้อย่างเดียว · คัดลอกแล้วได้ตัวของโรงงานนี้ (รหัสใหม่ แก้แล้วต้นทางไม่เปลี่ยน)</div>
        <div><b>{a.name}</b></div>
        <div className="muted small">{a.category || NO_CATEGORY} · {KIND_ICON[k]} {KIND_LABEL[k]} · {a.total} ตัว</div>
        <div className="muted small">AGENTS.md</div>
        {err ? <div className="lv-error small">{err}</div> : <pre className="lib-md">{md ?? "กำลังโหลด…"}</pre>}
        <button className="primary" disabled={busy} onClick={onTake}>⧉ คัดลอกมาโรงงานนี้</button>
      </div>
    </div>
  );
}
