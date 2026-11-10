import { useEffect, useRef, useState } from "react";
import { fingerprint, fromBase64, makeBundle, readBundle, type Bundle } from "../share/bundle";
import { bringIn } from "../share/state";
import type { Flow } from "../types";
import { loadMember, type TeamPackage } from "./member";
import * as store from "./store";
import TeamJoin from "./TeamJoin";

const when = (iso: string | null | undefined) => {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toDateString() === new Date().toDateString()
    ? `วันนี้ ${d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}`
    : d.toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};
/** a flow's own fingerprint (positions left out): to tell whether it changed since it was opened or sent */
export const flowKey = (flow: Flow) => fingerprint({ flow, agents: [] });

/** open a .anvil file into this browser: its files and Agents, and the flow as a team project */
export async function openBundle(b: Bundle, live = false): Promise<string> {
  const flow = await bringIn(b, await store.listAgents(), { readPdfs: false });
  const base = b.base ?? { fingerprint: b.fingerprint, made_at: b.made_at, flow: b.flow, agents: b.agents };
  const t = new Date().toISOString();
  const old = await store.getProject(b.project);
  await store.putProject({ name: b.project, flow: { ...flow, name: b.project }, base,
    from: { by: b.made_by.name, side: b.made_by.side, made_at: b.made_at, ...(live ? { live: true } : {}) },
    created_at: old?.created_at ?? t, saved_at: t, sent_at: null, sent_key: await flowKey({ ...flow, name: b.project }) });
  return b.project;
}

/** a flow the owner opened to the team, straight from their machine (phase 7 item 3): made into the same
 *  bundle a .anvil file from the owner would be, so from here on it is the same */
async function openPackage(p: TeamPackage): Promise<{ name: string; missing: number }> {
  const { bundle, missing } = await makeBundle({ flow: p.flow, agents: p.agents },
    { project: p.project, by: { name: "หัวหน้า", side: "boss" }, base: null },
    async (sha) => (p.blobs[sha] ? fromBase64(p.blobs[sha]) : null));
  return { name: await openBundle(bundle, true), missing: missing.length + p.missing.length };
}

type Row = store.TeamProject & { unsent: boolean; together: boolean };
type Tab = "boss" | "file";
const TAB_KEY = "anvil.team.tab";

/** the first page of the team web (phase 6, demo step 2) */
export default function TeamHome({ current, onOpen, onClose, say }: {
  current: string | null; onOpen: (name: string) => void; onClose: (() => void) | null; say: (m: string) => void;
}) {
  const [rows, setRows] = useState<Row[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [naming, setNaming] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const refresh = async () => {
    try {
      const ps = await store.listProjects();
      setRows(await Promise.all(ps.map(async (p) => {
        const key = await flowKey(p.flow);
        // edited together (phase 7 item 6): what the owner's machine last had is what counts, not a file sent
        const together = !!p.from?.live && !!p.live_base;
        const unsent = together ? key !== await flowKey({ ...p.live_base!, name: p.flow.name })
          : p.sent_key ? key !== p.sent_key : p.flow.nodes.length > 0;
        return { ...p, unsent, together };
      })));
    } catch (e) { setErr((e as Error).message); }
  };
  useEffect(() => { refresh(); store.keepStorage(); }, []);
  // ต่อเครื่องหัวหน้า / ส่งไฟล์ (phase 7 item 3): the last one chosen; at first, connected once asked for access
  const [tab, setTabState] = useState<Tab>(() => {
    try { const t = localStorage.getItem(TAB_KEY); if (t === "boss" || t === "file") return t; } catch { /* ignore */ }
    return loadMember() ? "boss" : "file";
  });
  const setTab = (t: Tab) => { setTabState(t); setErr(""); try { localStorage.setItem(TAB_KEY, t); } catch { /* ignore */ } };

  /** a flow from the owner's machine; false = the person chose to keep what they have */
  const fromBoss = async (p: TeamPackage): Promise<boolean> => {
    const old = rows?.find((r) => r.name === p.project);
    if (old?.unsent && !window.confirm(`ผัง "${p.project}" ในเบราว์เซอร์นี้มีงานที่ยังไม่ได้ส่งให้หัวหน้า\nเปิดฉบับจากเครื่องหัวหน้าแล้วงานนั้นจะหาย เปิดเลยไหม?`)) return false;
    const { name, missing } = await openPackage(p);
    say(`เปิด "${name}" จากเครื่องหัวหน้าแล้ว${missing ? ` · ไฟล์แนบหาย ${missing} ไฟล์ (ที่เครื่องหัวหน้าหาไม่เจอ)` : ""}`);
    onOpen(name);
    return true;
  };

  const openFile = async (f: File | undefined) => {
    if (!f) return;
    setErr(""); setBusy(true);
    try {
      const b = await readBundle(f);
      const old = rows?.find((r) => r.name === b.project);
      if (old?.unsent && !window.confirm(`ผัง "${b.project}" ในเบราว์เซอร์นี้มีงานที่ยังไม่ได้ส่งให้หัวหน้า\nเปิดไฟล์ใหม่แล้วงานนั้นจะหาย เปิดเลยไหม?`)) { setBusy(false); return; }
      const name = await openBundle(b);
      say(`เปิด "${name}" จากไฟล์ของ${b.made_by.side === "boss" ? "หัวหน้า" : ` ${b.made_by.name}`}แล้ว`);
      onOpen(name);
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const create = async () => {
    const n = (naming ?? "").trim();
    if (!n) return;
    if (/[\\/:*?"<>|]/.test(n) || n.length > 64) { setErr('ชื่อใช้ตัวเหล่านี้ไม่ได้: \\ / : * ? " < > | และยาวไม่เกิน 64 ตัว'); return; }
    if (rows?.some((r) => r.name === n)) { setErr(`มีผังชื่อ "${n}" ในเบราว์เซอร์นี้แล้ว`); return; }
    const t = new Date().toISOString();
    await store.putProject({ name: n, flow: { schema: "anvil-flow/1", name: n, nodes: [], edges: [] }, base: null, from: null,
      created_at: t, saved_at: t, sent_at: null, sent_key: null });
    onOpen(n);
  };
  const remove = async (r: Row) => {
    if (!window.confirm(`ลบผัง "${r.name}" ออกจากเบราว์เซอร์นี้?${r.unsent ? "\nมีงานที่ยังไม่ได้ส่งให้หัวหน้า ลบแล้วหายเลย" : ""}`)) return;
    await store.deleteProject(r.name);
    refresh();
  };

  return (
    <div className="modal-back">
      <div className={`modal proj-home team-home${over ? " over" : ""}`} onClick={(e) => e.stopPropagation()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); openFile(e.dataTransfer.files?.[0]); }}>
        <div className="proj-head">
          <h3>ANVIL <span className="team-sub">สำหรับทีม · ออกแบบอย่างเดียว ไม่มีการรัน</span></h3>
          {onClose && <button className="link" onClick={onClose} title="กลับไปที่ผังที่เปิดอยู่">✕</button>}
        </div>
        <div className="small">จัดผัง เขียน AGENTS.md ทำปุ่มควบคุม แล้วส่งให้หัวหน้าไปรัน</div>
        <div className="team-tabs" role="tablist">
          <button role="tab" aria-selected={tab === "boss"} className={tab === "boss" ? "on" : ""} onClick={() => setTab("boss")}>
            🔗 ต่อเครื่องหัวหน้า</button>
          <button role="tab" aria-selected={tab === "file"} className={tab === "file" ? "on" : ""} onClick={() => setTab("file")}>
            📂 ส่งไฟล์</button>
        </div>
        {tab === "boss" ? <TeamJoin say={say} onOpenFlow={fromBoss} current={current} /> : <>
        <div className="team-big">
          <button className="big" disabled={busy} onClick={() => input.current?.click()}>
            <span className="ic">📂</span><span><b>{busy ? "กำลังเปิด…" : "เปิดไฟล์จากหัวหน้า"}</b>
              <span className="muted small">เลือกไฟล์ .anvil ที่หัวหน้าส่งมา หรือลากไฟล์มาวางตรงนี้</span></span></button>
          {naming == null ? (
            <button className="big" onClick={() => { setNaming(""); setErr(""); }}>
              <span className="ic">➕</span><span><b>เริ่มผังเปล่า</b><span className="muted small">ออกแบบโรงงานใหม่ตั้งแต่ต้น</span></span></button>
          ) : (
            <div className="team-name">
              <input autoFocus placeholder="ชื่อผัง เช่น โรงงานใหม่" value={naming} onChange={(e) => setNaming(e.target.value)}
                onKeyDown={(e) => { if (e.key === "Enter") create(); if (e.key === "Escape") setNaming(null); }} />
              <button className="primary" disabled={!naming.trim()} onClick={create}>สร้าง</button>
              <button className="link" onClick={() => setNaming(null)}>ยกเลิก</button>
            </div>
          )}
        </div>
        <div className="muted small" style={{ marginTop: 6 }}>ใช้เมื่อยังไม่ได้ขอสิทธิ์ หรือเครื่องหัวหน้าปิดอยู่: หัวหน้าส่งไฟล์ .anvil มา แก้แล้วส่งไฟล์กลับ</div>
        </>}
        <input ref={input} type="file" accept=".anvil" hidden onChange={(e) => { openFile(e.target.files?.[0]); e.target.value = ""; }} />
        {err && <div className="form-error">{err}</div>}
        {rows && rows.length > 0 && <div className="muted small" style={{ marginTop: 10 }}>ทำค้างไว้ในเบราว์เซอร์นี้</div>}
        {rows?.map((r) => (
          <div key={r.name} className="proj-item" role="button" tabIndex={0} onClick={() => onOpen(r.name)}
            onKeyDown={(e) => { if (e.key === "Enter") onOpen(r.name); }}>
            <div className="ic">🏭</div>
            <div className="grow">
              <div className="name">{r.name}{r.name === current && <span className="tag">เปิดอยู่</span>}</div>
              <div className="muted small">
                {r.from ? r.from.live ? `จากเครื่องหัวหน้า ${when(r.from.made_at)}`
                  : `จากไฟล์ของ${r.from.side === "boss" ? "หัวหน้า" : ` ${r.from.by}`} ${when(r.from.made_at)}` : "เริ่มในเบราว์เซอร์นี้"}
                {" · "}{r.flow.nodes.filter((n) => n.kind === "box").length} กล่อง · แก้ล่าสุด {when(r.saved_at)}
                {" · "}{r.unsent ? <span className="lv-warning">ยังไม่ได้ส่งให้หัวหน้า</span> : r.together ? <span className="lv-ok">แก้ร่วมกัน · อยู่ที่เครื่องหัวหน้าแล้ว</span> : r.sent_at ? <span className="lv-ok">ส่งแล้ว {when(r.sent_at)}</span> : "ยังไม่ได้แก้"}
              </div>
            </div>
            <button onClick={(e) => { e.stopPropagation(); remove(r); }}>ลบ</button>
          </div>
        ))}
        <div className="worker-note warn" style={{ marginTop: 12 }}>
          ⚠ <b>งานเก็บอยู่ในเบราว์เซอร์นี้เครื่องเดียว</b> ล้างประวัติเบราว์เซอร์ เปิดโหมดไม่ระบุตัวตน หรือเปลี่ยนเครื่อง = งานหาย · ส่งให้หัวหน้าบ่อยๆ
        </div>
      </div>
    </div>
  );
}
