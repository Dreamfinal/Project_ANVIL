import { useEffect, useMemo, useState } from "react";
import { api, projectNameProblem, projectsApi, runsInTheWay, type DeleteInfo, type FactoryLink, type FolderStamp, type FsList, type ProjectCheck, type ProjectGroup, type ProjectItem, type ProjectsList, type RunInTheWay } from "../api";
import { partLabel, sections, useGroupsOpen } from "./groups";
import PowerDialog from "./PowerDialog";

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

export function ProjectsHome({ current, unsaved, knownGroups, onOpen, onOpenLegacy, onCreate, onOpenFolder, onClose, onDeleted, onRenamed, onArrange, say }: {
  current: string | null; unsaved: string | null;
  /** 🗂 the groups the left tab has already (null = not known yet): the page opens in them at once */
  knownGroups: ProjectGroup[] | null;
  onOpen: (name: string) => void; onOpenLegacy: (name: string) => void;
  onCreate: () => void; onOpenFolder: (start?: string) => void; onClose: (() => void) | null;
  /** a factory was deleted (the canvas lets go of it when it was the one open) */
  onDeleted: (name: string) => void;
  /** a factory got a new name (the canvas follows when it is the one open) */
  onRenamed: (from: string, r: FolderStamp & { name: string; path: string }) => void;
  /** 🗂 จัดกลุ่มโปรเจกต์ (phase 7 item 164) */
  onArrange: () => void;
  say: (m: string) => void;
}) {
  // ✎ เปลี่ยนชื่อ (owner 10 Nov 2026: "นอกจากลบ แล้ว อยากให้มีปุ่มเปลี่ยนชื่อโรงงานด้วย")
  const [ren, setRen] = useState<{ from: string; to: string; folder: boolean; err: string; busy: boolean;
    /** phase 7 item 161: the runs that refused the new name, to cancel here */
    inTheWay?: RunInTheWay[] } | null>(null);
  const doRename = async () => {
    if (!ren) return;
    const to = ren.to.trim();
    const bad = projectNameProblem(to, (list?.projects ?? []).map((p) => p.name).filter((n) => n !== ren.from));
    if (bad) { setRen({ ...ren, err: bad }); return; }
    if (to === ren.from) { setRen(null); return; }
    setRen({ ...ren, busy: true, err: "" });
    try {
      const r = await projectsApi.rename(ren.from, to, ren.folder);
      setRen(null);
      say(ren.folder ? `เปลี่ยนชื่อ "${ren.from}" เป็น "${r.name}" แล้ว · ชื่อโฟลเดอร์เปลี่ยนตาม` : `เปลี่ยนชื่อ "${ren.from}" เป็น "${r.name}" แล้ว (โฟลเดอร์ชื่อเดิม)`);
      onRenamed(ren.from, r);
      // the Server keeps it at its place in its group: so does the screen, before the groups come again
      setGroups((gs) => gs && gs.map((g) => ({ ...g, projects: g.projects.map((n) => (n === ren.from ? r.name : n)) })));
      await refresh();
    } catch (e) {
      const inTheWay = runsInTheWay(e);
      setRen((x) => (x ? { ...x, busy: false, err: inTheWay.length ? "" : (e as Error).message, inTheWay } : x));
    }
  };
  // 🗑 ลบโรงงาน (owner 10 Nov 2026: "ฉันสามารถลบโรงงานได้ไหม" → "ทำเลย"): asked first, with what it takes away
  const [del, setDel] = useState<{ name: string; info: DeleteInfo | null; err: string; busy: boolean } | null>(null);
  const askDelete = async (name: string) => {
    setDel({ name, info: null, err: "", busy: false });
    try { const info = await projectsApi.deleteInfo(name); setDel((d) => (d?.name === name ? { ...d, info } : d)); }
    catch (e) { setDel((d) => (d?.name === name ? { ...d, err: (e as Error).message } : d)); }
  };
  const doDelete = async () => {
    if (!del) return;
    setDel({ ...del, busy: true, err: "" });
    try {
      const r = await projectsApi.deleteProject(del.name);
      setDel(null);
      say(`ลบ "${r.deleted}" แล้ว${r.trash ? ` · โฟลเดอร์อยู่ใน${r.trash.includes("Recycle") ? r.trash : ` ${r.trash}`} กู้คืนได้จากที่นั่น` : ""}`);
      onDeleted(r.deleted);
      await refresh();
    } catch (e) { setDel((d) => (d ? { ...d, busy: false, err: (e as Error).message } : d)); }
  };
  const [list, setList] = useState<ProjectsList | null>(null);
  const [powering, setPowering] = useState(false); // ⏸ เปิดปิดโรงงาน (item 251)
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  // 🗂 the owner's groups, the same as the left tab (phase 7 item 164; owner 19 Nov 2026: "ไหนๆตอนนี้ก็จัดกลุ่ม
  // โปรเจคแล้ว หน้านี่ก็ควรจัดกลุ่มด้วยนะ"). They come with the overview, which is slow (who has each open, what runs:
  // 1.7–7 s), so it is asked at the same time as the list, not after it, and the list waits for the groups when they
  // are not known yet (owner 19 Nov 2026: "มันจะขึ้นหน้าเดิมก่อน พอรอซักพักมันถึงจะจัดกลุ่มให้"). Not had (an old
  // Server, an error) = no groups, the list is flat as before.
  const [groups, setGroups] = useState<ProjectGroup[] | null>(knownGroups);
  const refresh = () => {
    api.projectsOverview().then((r) => setGroups(r.groups ?? [])).catch(() => setGroups((g) => g ?? []));
    return projectsApi.list().then((l) => { setList(l); setErr(""); }).catch((e) => setErr((e as Error).message));
  };
  useEffect(() => { refresh(); }, []);
  // open/closed is this page's own (kept in this browser): a group not said yet is open, this page shows everything
  const [open, toggle] = useGroupsOpen("anvil.home.groups.open");
  const shown = groups ? list : null; // the list waits for the groups: it does not show flat, then jump
  const parts = shown && groups?.length ? sections(shown.projects, groups) : null;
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
  /** one project; `label` is its name under its group (the group's name in front left out, only on screen) */
  const item = (p: ProjectItem, label: string) => (
          <div key={p.name} className={`proj-item${p.missing ? " missing" : ""}`} role="button" tabIndex={0}
            title={label !== p.name ? `ชื่อเต็ม: ${p.name}` : undefined}
            onClick={() => (p.missing ? onOpenFolder(parentOf(p.path)) : onOpen(p.name))}
            onKeyDown={(e) => { if (e.key === "Enter" && !p.missing) onOpen(p.name); }}>
            <div className="ic">{p.missing ? "❔" : "🏭"}</div>
            <div className="grow">
              <div className="name">{label}{p.name === current && <span className="tag">เปิดอยู่</span>}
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
            {!p.missing && (
              <button className="proj-ren" onClick={(e) => { e.stopPropagation(); setRen({ from: p.name, to: p.name, folder: true, err: "", busy: false }); }}
                title="เปลี่ยนชื่อโรงงานนี้" aria-label={`เปลี่ยนชื่อ ${p.name}`}>✎</button>
            )}
            {!p.missing && (
              <button className="proj-del" onClick={(e) => { e.stopPropagation(); askDelete(p.name); }}
                title="ลบโรงงานนี้ (ถามก่อน · โฟลเดอร์ไปอยู่ในถังขยะ กู้คืนได้)" aria-label={`ลบ ${p.name}`}>🗑</button>
            )}
            {p.missing && <>
              <button onClick={(e) => { e.stopPropagation(); onOpenFolder(parentOf(p.path)); }}>หาใหม่…</button>
              <button onClick={(e) => { e.stopPropagation(); forget(p.name); }} title="ไม่ลบอะไรในเครื่อง แค่เอาออกจากรายการนี้">เอาออกจากรายการ</button>
            </>}
          </div>
  );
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
          <button onClick={onArrange} disabled={!list?.projects.length} title="จัดโปรเจกต์เป็นกลุ่มในแถบซ้าย">🗂 จัดกลุ่ม…</button>
          {/* ⏸ เปิดปิดโรงงาน (phase 7 item 251, owner 2 Dec 2026): every factory, a group, or one at once */}
          <button onClick={() => setPowering(true)} disabled={!list?.projects.length}
            title="ปิดโรงงานที่ไม่ได้ใช้ ทุกโรงงานทีเดียว ทีละหมวด หรือทีละโรงงาน">⏸ เปิดปิดโรงงาน…</button>
        </div>
        {powering && <PowerDialog say={say} onClose={() => setPowering(false)} />}
        {err && <div className="lv-error small">ต่อ Server ไม่ได้: {err}</div>}
        {!shown && !err && <div className="muted small">กำลังโหลด…</div>}
        {shown && shown.projects.length > 0 && !parts && <div className="muted small" style={{ marginTop: 10 }}>เปิดล่าสุด</div>}
        {!parts && shown?.projects.map((p) => item(p, p.name))}
        {parts?.map((g) => {
          const isOpen = open[g.name] ?? true;
          const here = g.rows.some((p) => p.name === current);
          const team = g.rows.filter((p) => p.team).length;
          return (
            <div key={(g.grouped ? "g:" : "n:") + g.name} className={`home-group${g.grouped ? "" : " none"}`}>
              <button className="home-group-head" onClick={() => toggle(g.name, isOpen)} aria-expanded={isOpen}
                title={isOpen ? "กดเพื่อย่อ" : "กดเพื่อขยาย"}>
                <span className="proj-caret">{isOpen ? "▾" : "▸"}</span>
                <span className="home-group-name">{g.grouped ? `🗂 ${g.name}` : g.name}</span>
                <span className="proj-count">{g.rows.length} โปรเจกต์{team ? ` · 👥 ทีมเห็น ${team}` : ""}</span>
                {!isOpen && here && <span className="tag">เปิดอยู่</span>}
              </button>
              {isOpen && <div className="home-group-rows">{g.rows.map((p) => item(p, g.grouped ? partLabel(p.name, g.name) : p.name))}</div>}
            </div>
          );
        })}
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
      {del && <DeleteAsk del={del} onYes={doDelete} onNo={() => setDel(null)} onAgain={() => askDelete(del.name)} />}
      {ren && (
        <div className="modal-back" onClick={(e) => { e.stopPropagation(); if (!ren.busy) setRen(null); }}>
          <div className="modal del-ask" onClick={(e) => e.stopPropagation()}>
            <h3>✎ เปลี่ยนชื่อโรงงาน "{ren.from}"</h3>
            <div className="field">
              <label>ชื่อใหม่</label>
              <input autoFocus value={ren.to} maxLength={64} disabled={ren.busy}
                onChange={(e) => setRen({ ...ren, to: e.target.value, err: "" })}
                onFocus={(e) => e.target.select()}
                onKeyDown={(e) => { if (e.key === "Enter") doRename(); if (e.key === "Escape") setRen(null); }} />
            </div>
            <label className="small"><input type="checkbox" checked={ren.folder} disabled={ren.busy}
              onChange={(e) => setRen({ ...ren, folder: e.target.checked })} /> เปลี่ยนชื่อโฟลเดอร์ตามด้วย</label>
            <div className="muted small" style={{ marginTop: 6 }}>
              ประวัติการรัน ของที่คาตามกล่อง และ Note ไปกับชื่อใหม่ · ถ้าเปิดให้ทีมอยู่ ทีมยังเห็นต่อในชื่อใหม่ · คนที่เปิดอยู่จะถูกปิดหน้าผังนี้ แล้วเปิดใหม่ได้
              · โรงงานอื่นที่ส่งของมาที่นี่ ต้องแก้ชื่อปลายทางที่เกตส่งเอง</div>
            {!!ren.inTheWay?.length && <RunsInTheWay runs={ren.inTheWay} then="เปลี่ยนชื่อ"
              onCancelled={() => setRen((x) => (x ? { ...x, inTheWay: [] } : x))} />}
            {ren.err && <div className="form-error">{ren.err}</div>}
            <div className="row-btns">
              <span className="grow" />
              <button onClick={() => setRen(null)} disabled={ren.busy}>ยกเลิก</button>
              <button className="primary" onClick={doRename} disabled={ren.busy || !ren.to.trim() || ren.to.trim() === ren.from}>
                {ren.busy ? "กำลังเปลี่ยน…" : "เปลี่ยนชื่อ"}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

/** phase 7 item 161: the runs that keep a factory from being deleted or renamed, whose they are, and ⏹ cancel them
 * here (19 Nov 2026: the screen said only "กำลังรันอยู่ 1 งาน" for a run of a member taken off the team; the owner
 * could not find it) */
function RunsInTheWay({ runs, then, onCancelled }: { runs: RunInTheWay[]; then: string; onCancelled: () => void }) {
  const [sure, setSure] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const jobs = runs.reduce((n, r) => n + r.jobs, 0);
  const cancel = async () => {
    setBusy(true); setErr("");
    try { for (const r of runs) await api.cancelRun(r.run_id); onCancelled(); }
    catch (e) { setErr(`ยกเลิกไม่ได้: ${(e as Error).message}`); }
    setBusy(false); setSure(false);
  };
  return (
    <div className="lv-error">
      ⛔ กำลังรันอยู่ {jobs.toLocaleString()} งาน · หยุดหรือยกเลิกรอบก่อนจึง{then}ได้
      <ul className="del-list">
        {runs.map((r) => <li key={r.run_id}>{r.who} · {r.jobs.toLocaleString()} งาน{r.created_at.startsWith("0001") ? "" : ` · สั่งเมื่อ ${when(r.created_at)}`}</li>)}
      </ul>
      {sure
        ? <button className="danger" disabled={busy} onClick={cancel}>{busy ? "กำลังยกเลิก…" : "แน่ใจ? กดอีกครั้งเพื่อยกเลิก"}</button>
        : <button onClick={() => setSure(true)}>⏹ ยกเลิก{runs.length > 1 ? `ทั้ง ${runs.length} รอบ` : "รอบนี้"}</button>}
      {err && <div className="form-error">{err}</div>}
    </div>
  );
}

/** the question before deleting a factory: what goes with it, and that the folder can be put back */
function DeleteAsk({ del, onYes, onNo, onAgain }: {
  del: { name: string; info: DeleteInfo | null; err: string; busy: boolean }; onYes: () => void; onNo: () => void;
  /** look again (the runs in the way were cancelled) */
  onAgain: () => void;
}) {
  const i = del.info;
  // only here: a Server not restarted since item 161 sends `running` without the list, and this page may be newer
  const inTheWay = i?.in_the_way ?? [];
  const blocked = !!i && (i.running > 0 || i.scheduled);
  return (
    <div className="modal-back" onClick={(e) => { e.stopPropagation(); if (!del.busy) onNo(); }}>
      <div className="modal del-ask" onClick={(e) => e.stopPropagation()}>
        <h3>🗑 ลบโรงงาน "{del.name}"?</h3>
        {!i && !del.err && <div className="muted small">กำลังดูว่ามีอะไรอยู่ในโรงงานนี้…</div>}
        {i && <>
          {inTheWay.length > 0 && <RunsInTheWay runs={inTheWay} then="ลบ" onCancelled={onAgain} />}
          {i.running > 0 && !inTheWay.length && <div className="lv-error">⛔ กำลังรันอยู่ {i.running.toLocaleString()} งาน · หยุดหรือยกเลิกรอบก่อนจึงลบได้</div>}
          {i.scheduled && <div className="lv-error">⛔ เปิดทำงานตามเวลาอยู่ · ปิดการทำงานตามเวลาก่อนจึงลบได้</div>}
          <ul className="del-list">
            <li>โฟลเดอร์ <code>{i.folder || "(หาไม่เจอ)"}</code> ย้ายไป<b>ถังขยะ</b> · ลบผิด กู้คืนจากถังขยะได้</li>
            {i.pieces > 0 && <li>📦 งานที่คาอยู่ตามกล่อง <b>{i.pieces.toLocaleString()} ชิ้น</b> หายไปด้วย</li>}
            {i.runs > 0 && <li>ประวัติการรัน {i.runs.toLocaleString()} รอบ หายจากหน้าจอ</li>}
            {i.notes > 0 && <li>📝 Note {i.notes.toLocaleString()} ใบของโรงงานนี้หายไปด้วย</li>}
            {i.waiting > 0 && <li>📥 ของที่โรงงานอื่นส่งมารออยู่ {i.waiting.toLocaleString()} ชิ้น ถูกทิ้ง</li>}
            {i.team && <li>👥 ปิดจากทีม{i.people.length ? ` · ตอนนี้ ${i.people.join(", ")} เปิดอยู่ จะถูกปิดหน้าผังนี้` : ""}</li>}
            {!i.team && i.people.length > 0 && <li>ตอนนี้ {i.people.join(", ")} เปิดอยู่ จะถูกปิดหน้าผังนี้</li>}
            {i.senders.length > 0 && <li className="lv-warning">⚠ {i.senders.join(", ")} ส่งของมาที่นี่ · หลังลบ ท่อนั้นจะหาปลายทางไม่เจอ (แก้ที่โรงงานนั้นเอง)</li>}
          </ul>
        </>}
        {del.err && <div className="form-error">{del.err}</div>}
        <div className="row-btns">
          <span className="grow" />
          <button onClick={onNo} disabled={del.busy}>ไม่ลบ</button>
          <button className="danger" onClick={onYes} disabled={!i || blocked || del.busy}>{del.busy ? "กำลังลบ…" : "ลบ ย้ายไปถังขยะ"}</button>
        </div>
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
