import { useEffect, useMemo, useState } from "react";
import { api, projectNameProblem, projectsApi, type FactoryLink, type FsList, type ProjectCheck, type ProjectsList } from "../api";

/** หน้าโปรเจกต์, สร้างโปรเจกต์ใหม่, เปิดโฟลเดอร์ (phase 4 "โปรเจกต์ = โฟลเดอร์", demo project-folder.html) */

const when = (iso: string | null | undefined) => {
  if (!iso) return "";
  const d = new Date(iso);
  const today = new Date();
  return d.toDateString() === today.toDateString()
    ? `วันนี้ ${d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}`
    : d.toLocaleDateString("th-TH", { day: "numeric", month: "short" });
};
const parentOf = (p: string) => p.replace(/[\\/][^\\/]+[\\/]?$/, "") || p;

export function ProjectsHome({ current, unsaved, onOpen, onOpenLegacy, onCreate, onOpenFolder, onClose, say }: {
  current: string | null; unsaved: string | null;
  onOpen: (name: string) => void; onOpenLegacy: (name: string) => void;
  onCreate: () => void; onOpenFolder: (start?: string) => void; onClose: (() => void) | null; say: (m: string) => void;
}) {
  const [list, setList] = useState<ProjectsList | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const refresh = () => projectsApi.list().then((l) => { setList(l); setErr(""); }).catch((e) => setErr((e as Error).message));
  useEffect(() => { refresh(); }, []);
  // phase 7 10C: which factory sends to which (from the saved flows)
  const [links, setLinks] = useState<FactoryLink[]>([]);
  useEffect(() => { api.factories().then((r) => setLinks(r.links)).catch(() => {}); }, []);
  const migrate = async () => {
    setBusy(true);
    try {
      const r = await projectsApi.migrate();
      say(r.failed.length ? `ย้ายแล้ว ${r.moved.length} ผัง · ย้ายไม่ได้ ${r.failed.length}: ${r.failed.map((f) => `${f.name} (${f.error})`).join(", ")}`
        : `ย้ายเข้าโฟลเดอร์แล้ว ${r.moved.length} ผัง ที่ ${r.root}`);
      await refresh();
    } catch (e) { say(`ย้ายไม่ได้: ${(e as Error).message}`); }
    setBusy(false);
  };
  const forget = async (name: string) => {
    try { await projectsApi.forget(name); await refresh(); } catch (e) { say((e as Error).message); }
  };
  const setTeam = async (name: string, open: boolean) => {
    try {
      await projectsApi.setTeam(name, open);
      say(open ? `เปิด "${name}" ให้ทีมแล้ว · สมาชิกที่อนุมัติแล้วเปิดจากเว็บทีมได้` : `ปิด "${name}" จากทีมแล้ว · ทีมมองไม่เห็นผังนี้`);
      await refresh();
    } catch (e) { say((e as Error).message); }
  };
  return (
    <div className="modal-back">
      <div className="modal proj-home" onClick={(e) => e.stopPropagation()}>
        <div className="proj-head">
          <h3>📁 โปรเจกต์</h3>
          {onClose && <button className="link" onClick={onClose} title="กลับไปที่ผังที่เปิดอยู่">✕</button>}
        </div>
        <div className="small muted">แต่ละอันคือ 1 โฟลเดอร์ในเครื่อง · ก๊อบโฟลเดอร์ไปเครื่องอื่นแล้วกด "เปิดโฟลเดอร์" จะเห็นทั้งโรงงาน</div>
        <div className="row-btns" style={{ margin: "12px 0 4px" }}>
          <button className="proj-new" onClick={onCreate}>+ สร้างโปรเจกต์ใหม่</button>
          <button onClick={() => onOpenFolder()}>📂 เปิดโฟลเดอร์…</button>
        </div>
        {err && <div className="lv-error small">ต่อ Server ไม่ได้: {err}</div>}
        {!list && !err && <div className="muted small">กำลังโหลด…</div>}
        {list && list.projects.length > 0 && <div className="muted small" style={{ marginTop: 10 }}>เปิดล่าสุด</div>}
        {list?.projects.map((p) => (
          <div key={p.name} className={`proj-item${p.missing ? " missing" : ""}`} role="button" tabIndex={0}
            onClick={() => (p.missing ? onOpenFolder(parentOf(p.path)) : onOpen(p.name))}
            onKeyDown={(e) => { if (e.key === "Enter" && !p.missing) onOpen(p.name); }}>
            <div className="ic">{p.missing ? "❔" : "🏭"}</div>
            <div className="grow">
              <div className="name">{p.name}{p.name === current && <span className="tag">เปิดอยู่</span>}
                {p.name === unsaved && <span className="tag warn">● มีที่ยังไม่บันทึก</span>}</div>
              <div className="muted small path-line">{p.path}
                {p.missing ? <span className="lv-error"> · หาโฟลเดอร์ไม่เจอ (ถูกย้ายหรือลบ?)</span>
                  : <> · {p.boxes ?? "?"} กล่อง{p.saved_at ? ` · บันทึกล่าสุด ${when(p.saved_at)}` : ""}</>}
                {p.error && <span className="lv-error"> · {p.error}</span>}</div>
            </div>
            {!p.missing && (
              <button className={p.team ? "team-on" : "team-off"} onClick={(e) => { e.stopPropagation(); setTeam(p.name, !p.team); }}
                title={p.team ? "สมาชิกที่อนุมัติแล้วเปิดผังนี้จากเว็บทีมได้ · กดเพื่อปิด" : "ทีมยังมองไม่เห็นผังนี้ · กดเพื่อให้สมาชิกที่อนุมัติแล้วเปิดจากเว็บทีมได้"}>
                {p.team ? "👥 ทีมเห็นอยู่" : "เปิดให้ทีม"}</button>
            )}
            {p.missing && <>
              <button onClick={(e) => { e.stopPropagation(); onOpenFolder(parentOf(p.path)); }}>หาใหม่…</button>
              <button onClick={(e) => { e.stopPropagation(); forget(p.name); }} title="ไม่ลบอะไรในเครื่อง แค่เอาออกจากรายการนี้">เอาออกจากรายการ</button>
            </>}
          </div>
        ))}
        {links.length > 0 && (
          <div className="proj-links">
            <div className="muted small" style={{ marginTop: 12 }}>ท่อระหว่างโรงงาน</div>
            {links.map((l) => (
              <div key={`${l.from}:${l.gate}`} className={`proj-link small${l.ok ? "" : " bad"}`}>
                <button className="link" onClick={() => onOpen(l.from)}>🏭 {l.from}</button>
                <span className="muted"> · {l.label} → </span>
                <button className="link" onClick={() => onOpen(l.to)}>🏭 {l.to}</button>
                <span className="muted"> · ช่องรับ {l.inbox_label ?? "?"}</span>
                {!l.ok && <span className="lv-error"> · หาช่องรับไม่เจอ</span>}
              </div>
            ))}
          </div>
        )}
        {list && list.projects.length === 0 && list.legacy.length === 0 && (
          <div className="muted small" style={{ marginTop: 12 }}>ยังไม่มีโปรเจกต์ · กด "+ สร้างโปรเจกต์ใหม่" เพื่อเริ่ม</div>
        )}
        {list && list.legacy.length > 0 && (
          <div className="proj-banner">
            📦 <b>ผังเดิม {list.legacy.length} ผังยังไม่ได้อยู่ในโฟลเดอร์</b> (เก็บแบบเก่าใน ANVIL\data)
            <button disabled={busy} onClick={migrate} style={{ marginLeft: 8 }}>{busy ? "กำลังย้าย…" : "ย้ายเข้าโฟลเดอร์ทีเดียว"}</button>
            <div className="muted small" style={{ marginTop: 4 }}>
              ทำครั้งเดียว: สร้างโฟลเดอร์ละ 1 ผังใน {list.root} พร้อมแผงและชุดค่ารัน · ไฟล์เดิมย้ายไปไว้ใน data\flows\ย้ายเข้าโฟลเดอร์แล้ว ไม่ได้ลบ
            </div>
            <div className="legacy-list">
              {list.legacy.map((n) => <button key={n} className="link small" onClick={() => onOpenLegacy(n)} title="เปิดแบบเดิม (ยังไม่อยู่ในโฟลเดอร์)">{n}</button>)}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/** the folder browser (server side: folders on the Server's machine) */
function FolderBrowser({ start, picked, onPick, onEnter }: {
  start?: string; picked: string | null; onPick: (path: string) => void; onEnter?: (path: string) => void;
}) {
  const [at, setAt] = useState<FsList | null>(null);
  const [err, setErr] = useState("");
  const go = (p?: string) => projectsApi.fs(p).then((r) => { setAt(r); setErr(""); onPick(r.path); }).catch((e) => setErr((e as Error).message));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { go(start); }, [start]);
  const crumbs = useMemo(() => {
    if (!at) return [];
    const parts = at.path.split(/[\\/]/).filter(Boolean);
    return parts.map((name, i) => ({ name, path: parts.slice(0, i + 1).join("\\") + (i === 0 ? "\\" : "") }));
  }, [at]);
  return (
    <div className="fb">
      <div className="fb-side">{at?.places.map((p) => <button key={p.path} onClick={() => go(p.path)}>{p.label}</button>)}</div>
      <div className="fb-crumbs">
        {crumbs.map((c, i) => <span key={c.path}>{i > 0 && " › "}<button className="link" onClick={() => go(c.path)}>{c.name}</button></span>)}
        {at?.is_project && <span className="tag">ANVIL</span>}
      </div>
      {err && <div className="lv-error small" style={{ padding: "6px 10px" }}>{err}</div>}
      <div className="fb-list">
        {at?.parent && <div className="fb-item" onClick={() => go(at.parent!)}>⬆ ..</div>}
        {at?.dirs.length === 0 && <div className="muted small" style={{ padding: "6px 10px" }}>ไม่มีโฟลเดอร์ย่อย</div>}
        {at?.dirs.map((d) => (
          <div key={d.path} className={`fb-item${picked === d.path ? " sel" : ""}`}
            onClick={() => onPick(d.path)} onDoubleClick={() => (d.project && onEnter ? onEnter(d.path) : go(d.path))}>
            📁 {d.name} {d.project && <span className="tag">ANVIL{d.project.boxes != null ? ` · ${d.project.boxes} กล่อง` : ""}</span>}
          </div>
        ))}
      </div>
    </div>
  );
}

export function CreateProject({ root: root0, copyFrom, onDone, onCancel, say }: {
  root?: string; copyFrom?: string; onDone: (name: string) => void; onCancel: () => void; say: (m: string) => void;
}) {
  const [list, setList] = useState<ProjectsList | null>(null);
  const [name, setName] = useState(copyFrom ? `${copyFrom} สำเนา` : "");
  const [root, setRoot] = useState(root0 ?? "");
  const [from, setFrom] = useState(copyFrom ?? "");
  const [picking, setPicking] = useState(false);
  const [picked, setPicked] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => { projectsApi.list().then((l) => { setList(l); if (!root0) setRoot(l.root); }).catch((e) => setErr((e as Error).message)); }, [root0]);
  const taken = [...(list?.projects.map((p) => p.name) ?? []), ...(list?.legacy ?? [])];
  const problem = projectNameProblem(name, taken);
  const sources = [...(list?.projects.filter((p) => !p.missing).map((p) => p.name) ?? []), ...(list?.legacy ?? [])];
  const make = async () => {
    setBusy(true); setErr("");
    try { const r = await projectsApi.create(name.trim(), root, from || undefined); say(`สร้างโปรเจกต์แล้ว: ${r.path}`); onDone(r.name); }
    catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  return (
    <div className="modal-back">
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <h3>+ สร้างโปรเจกต์ใหม่</h3>
        <label className="field-label">ชื่อโปรเจกต์ (= ชื่อโฟลเดอร์)</label>
        <input className="wide-input" autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder="เช่น โรงงานหาข่าว"
          onKeyDown={(e) => { if (e.key === "Enter" && !problem && !busy && list) make(); }} />
        <div className={`small ${problem ? "lv-error" : "lv-ok"}`}>{name && list ? (problem ?? "✓ ใช้ชื่อนี้ได้") : " "}</div>
        <label className="field-label">เก็บไว้ที่</label>
        {!picking ? (
          <div className="row-line">
            <div className="path-box grow">{root || "…"}</div>
            {list?.local !== false && <button onClick={() => setPicking(true)}>เปลี่ยนที่…</button>}
          </div>
        ) : (
          <>
            <FolderBrowser start={root} picked={picked} onPick={setPicked} />
            <div className="row-btns end">
              <button onClick={() => setPicking(false)}>ยกเลิก</button>
              <button className="primary" disabled={!picked} onClick={() => { setRoot(picked!); setPicking(false); }}>ใช้โฟลเดอร์นี้</button>
            </div>
          </>
        )}
        <div className="muted small">ไม่ควรเก็บในโฟลเดอร์โปรแกรม ANVIL บน Desktop จะได้ไม่ปนกับตัวโปรแกรม</div>
        <label className="field-label">จะได้โฟลเดอร์</label>
        <div className="path-box">{root}{root && !/[\\/]$/.test(root) ? "\\" : ""}<b>{name.trim() || "…"}</b></div>
        <label className="field-label">เริ่มจาก</label>
        <div className="row-line">
          <label><input type="radio" checked={!from} onChange={() => setFrom("")} /> ผังว่าง</label>
          <label><input type="radio" checked={!!from} disabled={!sources.length} onChange={() => setFrom(sources[0] ?? "")} /> ก๊อบจากโปรเจกต์ที่มีอยู่</label>
          {from && <select value={from} onChange={(e) => setFrom(e.target.value)}>{sources.map((s) => <option key={s}>{s}</option>)}</select>}
        </div>
        {from && <div className="muted small">ได้ผัง แผง ไฟล์แนบ และชุดค่ารันเหมือนกัน · ประวัติการรันเริ่มใหม่</div>}
        {err && <div className="lv-error small" style={{ marginTop: 8 }}>{err}</div>}
        <div className="row-btns end">
          <button onClick={onCancel}>ยกเลิก</button>
          <button className="primary" disabled={!!problem || busy || !list || picking} onClick={make}>{busy ? "กำลังสร้าง…" : "สร้างแล้วเปิด"}</button>
        </div>
      </div>
    </div>
  );
}

export function OpenFolder({ start, onOpened, onCreateIn, onCancel }: {
  start?: string; onOpened: (name: string, otherMachine: boolean) => void; onCreateIn: (root: string) => void; onCancel: () => void;
}) {
  const [local, setLocal] = useState<boolean | null>(null);
  const [picked, setPicked] = useState<string | null>(null);
  const [typed, setTyped] = useState("");
  const [check, setCheck] = useState<ProjectCheck | null>(null);
  const [notProject, setNotProject] = useState<string | null>(null);
  const [mode, setMode] = useState<"open" | "replace" | "new">("open");
  const [newName, setNewName] = useState("");
  const [taken, setTaken] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  useEffect(() => {
    projectsApi.list().then((l) => { setLocal(l.local); setTaken([...l.projects.map((p) => p.name), ...l.legacy]); }).catch(() => setLocal(false));
  }, []);
  useEffect(() => { if (picked) setTyped(picked); }, [picked]);
  const inspect = async (path: string) => {
    setBusy(true); setErr(""); setNotProject(null);
    try {
      const r = await projectsApi.inspect(path.trim().replace(/^"|"$/g, ""));
      if (!r.project) { setNotProject(r.path); setBusy(false); return; }
      if (r.project.known) { onOpened(r.project.known, false); return; }
      setCheck(r.project);
      const c = r.project.conflict;
      setMode(!r.project.name_ok ? "new" : c ? (c.missing ? "replace" : "new") : "open");
      setNewName(`${r.project.name} 2`);
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const open = async () => {
    if (!check) return;
    setBusy(true); setErr("");
    try { const r = await projectsApi.open(check.path, mode, mode === "new" ? newName.trim() : undefined); onOpened(r.name, r.other_machine); }
    catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const nameProblem = mode === "new" ? projectNameProblem(newName, taken) : null;

  if (check) {
    const c = check;
    return (
      <div className="modal-back">
        <div className="modal wide" onClick={(e) => e.stopPropagation()}>
          <h3>🏭 {c.name}{c.other_machine ? " · มาจากเครื่องอื่น" : ""}</h3>
          <div className="small muted">{c.path} · ตรวจให้ก่อนเปิด (ยังไม่แก้อะไรในโฟลเดอร์)</div>
          <div className="check-card">
            <h4>ได้มาครบ</h4>
            <div><span className="lv-ok">✓</span> ผัง {c.boxes} กล่อง · ท่อ {c.edges} เส้น · ตำแหน่งเหมือนเดิม</div>
            <div><span className="lv-ok">✓</span> ข้อความถึง Agent (AGENTS.md) {c.agents} กล่อง</div>
            {c.panels.map((p) => <div key={p.box}><span className="lv-ok">✓</span> แผงควบคุมกล่อง {p.box} ({p.count} ปุ่ม) พร้อมค่าที่ตั้งไว้</div>)}
            <div><span className="lv-ok">✓</span> ชุดค่ารัน {c.presets} ชุด</div>
            {c.missing.length > 0 && <div><span className="lv-error">✗</span> ไฟล์หาย {c.missing.length} ไฟล์: {c.missing.slice(0, 4).join(", ")}{c.missing.length > 4 ? " …" : ""}</div>}
          </div>
          {c.other_machine && (
            <div className="check-card">
              <h4>ต้องตั้งในเครื่องนี้</h4>
              <div><span className="lv-warning">!</span> ล็อกอิน Google (ถ้ามีกล่องที่ส่งเข้า Google Sheet) — ไม่ติดมากับโฟลเดอร์ เพื่อกันกุญแจหลุด</div>
              {(c.schedule_active || c.clocks > 0) && <div><span className="lv-warning">!</span> การทำงานตามเวลา{c.schedule_active ? " (เครื่องเดิมเปิดไว้)" : ""} — <b>ปิดไว้ก่อน</b> กันสองเครื่องรันซ้ำกัน · เปิดเองได้ที่เกตนาฬิกา</div>}
            </div>
          )}
          {c.other_machine && (
            <div className="check-card">
              <h4>ไม่ได้มา (อยู่ที่เครื่องเดิม)</h4>
              <div><span className="muted">–</span> ประวัติการรันและผลงานเก่าทุกรอบ</div>
            </div>
          )}
          {(c.conflict || !c.name_ok) && (
            <div className="check-card warn">
              <h4>{!c.name_ok ? "ชื่อในโฟลเดอร์นี้ใช้เป็นชื่อโปรเจกต์ไม่ได้" : c.conflict!.missing ? "เครื่องนี้มีโปรเจกต์ชื่อนี้ แต่หาโฟลเดอร์เดิมไม่เจอ"
                : c.conflict!.legacy ? "เครื่องนี้มีผังชื่อนี้ (แบบเก่า) อยู่แล้ว" : "เครื่องนี้มีโปรเจกต์ชื่อนี้อยู่แล้ว"}</h4>
              {c.conflict && <div className="small muted">อันเดิม: {c.conflict.path}{c.conflict.same_id ? " (เป็นโปรเจกต์เดียวกัน คนละสำเนา)" : ""}</div>}
              {c.name_ok && (
                <label className="opt"><input type="radio" checked={mode === "replace"} onChange={() => setMode("replace")} />
                  {c.conflict!.missing ? " ใช้โฟลเดอร์นี้แทน (ประวัติรันต่อกัน)" : " แทนอันเดิม — ใช้โฟลเดอร์นี้แทนในรายการ (อันเดิมไม่ถูกลบ)"}</label>
              )}
              <label className="opt"><input type="radio" checked={mode === "new"} onChange={() => setMode("new")} /> เปิดเป็นโปรเจกต์ใหม่ (ประวัติรันแยกกัน) ชื่อ</label>
              {mode === "new" && <>
                <input className="wide-input" value={newName} onChange={(e) => setNewName(e.target.value)} />
                <div className={`small ${nameProblem ? "lv-error" : "muted"}`}>{nameProblem ?? "ชื่อใหม่จะถูกเขียนลง ผัง.anvil.json ในโฟลเดอร์นี้ (ชื่อโฟลเดอร์ไม่เปลี่ยน)"}</div>
              </>}
            </div>
          )}
          {err && <div className="lv-error small">{err}</div>}
          <div className="row-btns end">
            <button onClick={() => setCheck(null)}>กลับ</button>
            <button className="primary" disabled={busy || !!nameProblem || (mode === "open" && (!!c.conflict || !c.name_ok))} onClick={open}>
              {busy ? "กำลังเปิด…" : "เปิดเลย"}</button>
          </div>
        </div>
      </div>
    );
  }
  return (
    <div className="modal-back">
      <div className="modal wide" onClick={(e) => e.stopPropagation()}>
        <h3>📂 เปิดโฟลเดอร์</h3>
        <div className="small muted">เลือกโฟลเดอร์โปรเจกต์ · โฟลเดอร์ที่เป็นโปรเจกต์ ANVIL มีป้าย <span className="tag">ANVIL</span> (ดับเบิลคลิกเพื่อเปิด)</div>
        {local && <FolderBrowser start={start} picked={picked} onPick={(p) => { setPicked(p); setNotProject(null); }} onEnter={inspect} />}
        {local === false && <div className="muted small" style={{ margin: "8px 0" }}>เปิดจากเครื่องอื่นอยู่ เลือกโฟลเดอร์จากรายการไม่ได้ วางที่อยู่โฟลเดอร์บนเครื่อง Server แทน</div>}
        <label className="field-label">หรือวางที่อยู่โฟลเดอร์</label>
        <input className="wide-input" value={typed} onChange={(e) => setTyped(e.target.value)} placeholder="C:\Users\...\โรงงานหาข่าว"
          onKeyDown={(e) => { if (e.key === "Enter" && typed.trim()) inspect(typed); }} />
        {notProject && (
          <div className="check-card warn">
            โฟลเดอร์นี้ยังไม่ใช่โปรเจกต์ ANVIL (ไม่มี ผัง.anvil.json)
            <div className="row-btns"><button onClick={() => onCreateIn(notProject)}>สร้างโปรเจกต์ใหม่ไว้ในโฟลเดอร์นี้…</button></div>
          </div>
        )}
        {err && <div className="lv-error small">{err}</div>}
        <div className="row-btns end">
          <button onClick={onCancel}>ยกเลิก</button>
          <button className="primary" disabled={busy || !typed.trim()} onClick={() => inspect(typed)}>{busy ? "กำลังตรวจ…" : "เปิดโปรเจกต์นี้"}</button>
        </div>
      </div>
    </div>
  );
}
