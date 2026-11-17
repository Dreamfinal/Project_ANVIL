import { useEffect, useMemo, useRef, useState } from "react";
import { api, type LibAgent, type ShelfAgent, type ShelfMachine } from "../api";
import { KIND_ICON, KIND_LABEL, KINDS, NO_CATEGORY, isKind, type AgentLibrary, type Kind } from "./useLibrary";

/** The button on the left shelf that opens the library from the bottom (owner 9 Nov 2026: "ถ้ากดคลัง agents
 *  ที่ซ้ายมือ คลังจะงอกออกมาจากข้างล่างขึ้นมา เราต้อง manage agents จำนวนมาก"). */
export function AgentShelfButton({ count, open, onToggle }: { count: number | null; open: boolean; onToggle: () => void }) {
  return (
    <div className="agent-shelf">
      <button className={`shelf-open${open ? " on" : ""}`} onClick={onToggle} title={open ? "เก็บคลังลง" : "เปิดคลัง Agent จากข้างล่าง"}>
        <span>📚 คลัง Agent</span><span className="muted small">{count ?? "…"}</span><span className="shelf-arrow">{open ? "▾" : "▴"}</span>
      </button>
      <div className="muted small palette-tip">{open ? "ลากการ์ดในคลังไปวางที่กล่องงาน" : "กดเพื่อเปิดคลังจากข้างล่าง"}</div>
    </div>
  );
}

type UseFilter = "all" | "here" | "unused" | "full";
const USE_LABEL: Record<UseFilter, string> = { all: "ทุกตัว", here: "ใช้ในผังนี้", unused: "ยังไม่ได้ใช้ที่ไหน", full: "ใช้ครบแล้ว" };
const ALL = "\u0000all";
const H_KEY = "anvil.drawer.h";
const CAT_KEY = "anvil.drawer.cat";

const readNum = (k: string, d: number) => { try { const v = Number(localStorage.getItem(k)); return v > 0 ? v : d; } catch { return d; } };
const readStr = (k: string, d: string) => { try { return localStorage.getItem(k) ?? d; } catch { return d; } };
const keep = (k: string, v: string) => { try { localStorage.setItem(k, v); } catch { /* ignore */ } };

/** The Agent library drawer: slides up from the bottom of the board, as wide as the board. */
export default function AgentDrawer({ library, flowName, ducking, onGrab, onEdit, onClose }: {
  library: AgentLibrary; flowName: string;
  /** an Agent is being dragged out: the drawer gets out of the way so the boxes show */
  ducking: boolean;
  onGrab: (e: React.PointerEvent, a: LibAgent) => void;
  onEdit: (id: string) => void;
  onClose: () => void;
}) {
  const { lib, remaining, usedIn, update, copy, remove, create, inDraft } = library;
  const [h, setH] = useState(() => readNum(H_KEY, 300));
  const [cat, setCat] = useState(() => readStr(CAT_KEY, ALL));
  const [q, setQ] = useState("");
  const [kind, setKind] = useState<Kind | "all">("all");
  const [use, setUse] = useState<UseFilter>("all");
  const [sort, setSort] = useState<"name" | "recent">("name");
  const [adding, setAdding] = useState(false);
  const searchRef = useRef<HTMLInputElement>(null);
  // 📚 whose shelf (phase 7 item 111, owner 17 Nov 2026: "สรุปคลังนี้จะเป็นของใครของมันของเครื่องตัวเอง แต่เราจะเห็นคลังของ
  // เครื่องคนอื่นได้ และก๊อบ agent มาใส่เครื่องเราเองได้"): "me" = this machine's own; another = look and copy
  const [where, setWhere] = useState("me");
  const [machines, setMachines] = useState<ShelfMachine[]>([]);
  const [other, setOther] = useState<ShelfAgent[] | null>(null);
  const [note, setNote] = useState("");
  const [copying, setCopying] = useState<string | null>(null);
  useEffect(() => { api.shelves().then((r) => setMachines(r.machines), () => { /* the owner's machine away: only mine */ }); }, []);
  useEffect(() => {
    setOther(null); setNote("");
    if (where === "me") return;
    let live = true;
    api.shelf(where).then((r) => { if (live) setOther(r.agents); }, (e) => { if (live) { setOther([]); setNote((e as Error).message); } });
    return () => { live = false; };
  }, [where]);
  // the team web: the owner's Agents this browser holds show under เครื่อง Server, not as mine
  const mine = useMemo(() => (lib ?? []).filter((a) => !a.server), [lib]);
  const localById = useMemo(() => new Map((lib ?? []).map((a) => [a.id, a])), [lib]);
  const pool: { name: string; category: string }[] | null = where === "me" ? (lib ? mine : null) : other;
  const machineName = machines.find((m) => m.key === where)?.name ?? "";
  const take = async (s: ShelfAgent) => {
    setCopying(s.id); setNote("");
    try {
      const { agent } = await api.shelfAgent(where, s.id);
      const k = isKind(agent.def.type) ? agent.def.type : "agent";
      const a = await create(k, agent.name, agent.category || machineName, agent.def, agent.total);
      if (a) setNote(`ก๊อบ "${a.name}" มาไว้ในเครื่องฉันแล้ว (หมวด ${a.category || NO_CATEGORY}) · แก้ได้เลย ไม่กระทบของ${machineName}`);
    } catch (e) { setNote(`ก๊อบไม่ได้: ${(e as Error).message}`); }
    setCopying(null);
  };

  useEffect(() => { searchRef.current?.focus({ preventScroll: true }); }, []);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape" || ducking) return;
      const t = e.target as HTMLElement | null;
      if (t?.closest(".modal, .agent-editor")) return;
      onClose();
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [onClose, ducking]);

  // categories with their numbers: this flow first, then the others by name
  const cats = useMemo(() => {
    const m = new Map<string, number>();
    for (const a of pool ?? []) { const c = a.category || NO_CATEGORY; m.set(c, (m.get(c) ?? 0) + 1); }
    return [...m].sort(([a], [b]) => (a === flowName ? -1 : b === flowName ? 1 : a.localeCompare(b, "th")));
  }, [pool, flowName]);
  useEffect(() => { if (cat !== ALL && pool && !cats.some(([c]) => c === cat)) setCat(ALL); }, [cats, cat, pool]);

  // another machine's shelf: the same search, kind and order (what is used here is about mine only)
  const shownOther = useMemo(() => {
    const words = q.trim().toLowerCase();
    return (other ?? []).filter((a) => (cat === ALL || (a.category || NO_CATEGORY) === cat) && (kind === "all" || (isKind(a.kind) ? a.kind : "agent") === kind)
      && (!words || `${a.name} ${a.category}`.toLowerCase().includes(words)))
      .sort(sort === "recent" ? (a, b) => (b.updated_at ?? "").localeCompare(a.updated_at ?? "") : (a, b) => a.name.localeCompare(b.name, "th"));
  }, [other, cat, kind, q, sort]);

  const shown = useMemo(() => {
    const words = q.trim().toLowerCase();
    const list = mine.filter((a) => {
      if (cat !== ALL && (a.category || NO_CATEGORY) !== cat) return false;
      const k = isKind(a.def.type) ? a.def.type : "agent";
      if (kind !== "all" && k !== kind) return false;
      if (words && !`${a.name} ${a.category}`.toLowerCase().includes(words)) return false;
      if (use === "here" && !inDraft.get(a.id)) return false;
      if (use === "unused" && Object.keys(usedIn(a.id)).length) return false;
      if (use === "full" && remaining(a) > 0) return false;
      return true;
    });
    return list.sort(sort === "recent"
      ? (a, b) => (b.updated_at ?? "").localeCompare(a.updated_at ?? "")
      : (a, b) => a.name.localeCompare(b.name, "th"));
  }, [mine, cat, kind, q, use, sort, inDraft, usedIn, remaining]);

  const make = async (k: Kind) => {
    setAdding(false);
    const a = await create(k, `${KIND_LABEL[k]} ใหม่`, cat === ALL ? flowName : cat);
    if (a) onEdit(a.id);
  };
  const pickCat = (c: string) => { setCat(c); keep(CAT_KEY, c); };

  // drag the top edge to make the drawer taller or shorter
  const resize = (e: React.PointerEvent) => {
    e.preventDefault();
    const y0 = e.clientY, h0 = h;
    const box = (e.currentTarget as HTMLElement).closest(".canvas") as HTMLElement | null;
    const max = Math.max(200, (box?.clientHeight ?? 600) - 60);
    let last = h0;
    const move = (ev: PointerEvent) => { last = Math.min(max, Math.max(150, h0 + (y0 - ev.clientY))); setH(last); };
    const up = () => { window.removeEventListener("pointermove", move); keep(H_KEY, String(Math.round(last))); };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up, { once: true });
  };

  const filtered = q.trim() || kind !== "all" || use !== "all";
  return (
    <div className={`agent-drawer${ducking ? " ducking" : ""}`} style={{ height: h }} onPointerDown={(e) => e.stopPropagation()}>
      <div className="drawer-grip" onPointerDown={resize} title="ลากขึ้นลงเพื่อปรับความสูง" />
      <div className="drawer-head">
        <b>📚 คลัง Agent</b>
        {where !== "me" && <b className="shelf-of">· {machineName}</b>}
        <span className="muted small">{pool ? `${pool.length.toLocaleString()} ตัว · ${cats.length} หมวด` : "กำลังโหลด…"}</span>
        <input ref={searchRef} className="drawer-search" placeholder="ค้นหาชื่อหรือหมวด" value={q} onChange={(e) => setQ(e.target.value)} />
        <select value={kind} onChange={(e) => setKind(e.target.value as Kind | "all")} title="ชนิด">
          <option value="all">ทุกชนิด</option>
          {KINDS.map((k) => <option key={k} value={k}>{KIND_ICON[k]} {KIND_LABEL[k]}</option>)}
        </select>
        <select value={use} onChange={(e) => setUse(e.target.value as UseFilter)} title="การใช้งาน">
          {(Object.keys(USE_LABEL) as UseFilter[]).map((u) => <option key={u} value={u}>{USE_LABEL[u]}</option>)}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value as "name" | "recent")} title="เรียง">
          <option value="name">เรียงตามชื่อ</option>
          <option value="recent">แก้ล่าสุดก่อน</option>
        </select>
        {filtered && <button className="link small" onClick={() => { setQ(""); setKind("all"); setUse("all"); }}>ล้างตัวกรอง</button>}
        <span className="grow" />
        {where === "me" && <span className="drawer-new">
          <button className="primary" onClick={() => setAdding(!adding)} title={`สร้าง Agent ใหม่ในหมวด ${cat === ALL ? flowName : cat}`}>+ สร้าง</button>
          {adding && (
            <div className="drawer-new-menu">
              {KINDS.map((k) => <button key={k} onClick={() => make(k)}>{KIND_ICON[k]} {KIND_LABEL[k]}</button>)}
            </div>
          )}
        </span>}
        <button className="icon-btn" onClick={onClose} title="เก็บคลังลง (Esc)" aria-label="เก็บคลังลง">✕</button>
      </div>
      <div className="drawer-body">
        <div className="drawer-cats">
          {machines.length > 0 && (
            <div className="shelf-machines" title="คลังของใครของมัน · ดูคลังของเครื่องอื่น แล้วก๊อบ Agent มาไว้ที่เครื่องฉันได้">
              <button className={where === "me" ? "on" : ""} onClick={() => setWhere("me")}><span>💻 เครื่องฉัน</span><span className="n">{mine.length}</span></button>
              {machines.map((m) => (
                <button key={m.key} className={where === m.key ? "on" : ""} onClick={() => setWhere(m.key)} title={m.key === "server" ? "Agent ในผังที่หัวหน้าเปิดให้ทีม" : `คลังของ${m.name.replace(/^เครื่อง/, "")}`}>
                  <span className="nm">🖥 {m.name}</span>{m.count != null && <span className="n">{m.count}</span>}
                </button>
              ))}
            </div>
          )}
          <button className={cat === ALL ? "on" : ""} onClick={() => pickCat(ALL)}><span>ทุกหมวด</span><span className="n">{pool?.length ?? 0}</span></button>
          {cats.map(([c, n]) => (
            <button key={c} className={cat === c ? "on" : ""} onClick={() => pickCat(c)} title={c}>
              <span className="nm">{c}{c === flowName && <span className="here"> · ผังนี้</span>}</span><span className="n">{n}</span>
            </button>
          ))}
        </div>
        <div className="drawer-grid">
          {note && <div className="small shelf-note">{note}</div>}
          {where !== "me" && other && other.length === 0 && !note && <div className="muted drawer-empty">{machineName} ยังไม่มี Agent ให้ดู</div>}
          {where !== "me" && other && other.length > 0 && shownOther.length === 0 && <div className="muted drawer-empty">ไม่มี Agent ที่ตรงกับที่ค้นหาหรือตัวกรอง</div>}
          {where !== "me" && shownOther.map((s) => {
            const k = isKind(s.kind) ? s.kind : "agent";
            const here = localById.get(s.id); // the owner's Agent this browser holds: it can go into a box as it is
            return (
              <div key={s.id} className="agent-card big other"
                title={`${s.name} · ${KIND_LABEL[k]} · ${machineName}${here ? "\nลากไปวางที่กล่องงานได้ · " : "\n"}กด ⧉ เพื่อก๊อบมาไว้ที่เครื่องฉัน แล้วแก้ได้เอง`}
                onPointerDown={(e) => { if (here && e.button === 0 && !(e.target as HTMLElement).closest("button")) onGrab(e, here); }}>
                <span className="agent-icon">{KIND_ICON[k]}</span>
                <span className="agent-name">{s.name}</span>
                <span className="agent-left muted">{s.total} ตัว</span>
                <span className="agent-where muted">{s.category || NO_CATEGORY}</span>
                <span className="agent-tools">
                  <button className="small" disabled={copying !== null} onClick={() => take(s)}>{copying === s.id ? "กำลังก๊อบ…" : "⧉ ก๊อบมาเครื่องฉัน"}</button>
                </span>
              </div>
            );
          })}
          {where === "me" && lib && mine.length === 0 && <div className="muted drawer-empty">ยังไม่มี Agent ในเครื่องฉัน · กด "+ สร้าง"{machines.length ? " หรือไปก๊อบจากเครื่องอื่นทางซ้าย" : ""}</div>}
          {where === "me" && mine.length > 0 && shown.length === 0 && <div className="muted drawer-empty">ไม่มี Agent ที่ตรงกับที่ค้นหาหรือตัวกรอง</div>}
          {where === "me" && shown.map((a) => {
            const left = remaining(a);
            const k = isKind(a.def.type) ? a.def.type : "agent";
            const where = Object.entries(usedIn(a.id)).map(([f, n]) => `${f} ${n} กล่อง`).join(", ");
            return (
              <div key={a.id} className={`agent-card big${left <= 0 ? " empty" : ""}${inDraft.get(a.id) ? " here" : ""}`}
                title={`${a.name} · ${KIND_LABEL[k]}\nเหลือ ${left} จาก ${a.total} ตัว${where ? `\nใช้อยู่: ${where}` : ""}\n${left > 0 ? "ลากไปวางที่กล่องงาน · กดเพื่อแก้" : "ใช้ครบแล้ว เพิ่มจำนวนก่อน"}`}
                onPointerDown={(e) => { if (left > 0 && e.button === 0 && !(e.target as HTMLElement).closest("button")) onGrab(e, a); }}
                onClick={(e) => { if (left <= 0 && !(e.target as HTMLElement).closest("button")) onEdit(a.id); }}>
                <span className="agent-icon">{KIND_ICON[k]}</span>
                <span className="agent-name">{a.name}</span>
                <span className={`agent-left${left <= 0 ? " lv-error" : ""}`}>{left}/{a.total}</span>
                <span className="agent-where muted">{cat === ALL ? `${a.category || NO_CATEGORY} · ` : ""}{where || "ยังไม่ได้ใช้"}</span>
                <span className="agent-tools">
                  <button className="icon-btn" title="เพิ่มจำนวนตัว" onClick={() => update(a.id, { total: a.total + 1 })}>＋</button>
                  <button className="icon-btn" title="ลดจำนวนตัว" disabled={a.total <= 1 || left <= 0}
                    onClick={() => update(a.id, { total: a.total - 1 })}>－</button>
                  <button className="icon-btn" title="แก้ Agent" onClick={() => onEdit(a.id)}>✎</button>
                  <button className="icon-btn" title="copy agent: ทำสำเนาเป็น Agent ตัวใหม่ แก้แยกได้" onClick={() => copy(a.id)}>⧉</button>
                  <button className="icon-btn" title="ลบ Agent ออกจากคลัง" onClick={() => remove(a.id)}>✕</button>
                </span>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
