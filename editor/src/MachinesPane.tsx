import { memo, useEffect, useState } from "react";
import { api, ROLE_LABEL, type Backups, type Gateway, type LiveJobs, type MemberInfo, type MemberRole, type ViewLink, type WorkersState, type WorkerInfo } from "./api";
import { colorOf, type Crew } from "./machines";
import { TEAM, teamUrl } from "./team/mode";
import { every, ifNew } from "./poll";
import { NoticeBox } from "./Notice";

type Props = {
  workers: WorkersState | null;
  server: "online" | "offline" | "checking";
  live: LiveJobs | undefined;
  colors: Record<string, string>;
  boxLabel: (id: string) => string;
  /** the box selected on the canvas: what it needs and who works on it now */
  focus: { label: string; needs: string[]; crew: Crew | undefined } | null;
  onLocal: (action: "start" | "stop") => void;
  onChanged: () => void;
  say: (msg: string) => void;
  /** phase 7 item 5: open a team member's run (its flow, then its run bar) */
  onWatchRun?: (flow: string, runId: string) => void;
};

const TOOL_TAGS = ["codex", "claude"];
const ago = (iso: string | null) => {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  return s < 90 ? "เมื่อสักครู่" : s < 5400 ? `${Math.round(s / 60)} นาทีก่อน` : s < 172800 ? `${Math.round(s / 3600)} ชม. ก่อน` : `${Math.round(s / 86400)} วันก่อน`;
};
const ROLES: MemberRole[] = ["edit", "view", "admin"];
/** a member's right: แก้และรันได้ (the usual), ดูอย่างเดียว, or 🛡 แอดมิน (also ▶ รัน on the machines picked) */
const RolePick = ({ value, onChange }: { value: MemberRole; onChange: (r: MemberRole) => void }) => (
  <select value={value} title="สิทธิ์ของคนนี้ · แอดมิน = แก้และรันได้ และเลือกให้งานไปรันบนเครื่องอื่นได้ (เช่นเครื่อง Server) ใช้โควตาของเครื่องนั้น"
    onChange={(e) => onChange(e.target.value as MemberRole)}>
    {ROLES.map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
  </select>
);

/** The "เครื่อง" tab of the right panel (phase 5): the server, machines waiting for approval, and every machine
 *  with its load and what it works on. */
function MachinesPane({ workers, server, live, colors, boxLabel, focus, onLocal, onChanged, say, onWatchRun }: Props) {
  const [token, setToken] = useState<string | null>(null);
  const [confirm, setConfirm] = useState<string | null>(null);  const [backups, setBackups] = useState<Backups | null>(null);
  const [backingUp, setBackingUp] = useState(false);
  useEffect(() => {
    if (server !== "online") return;
    api.backups().then(setBackups, () => setBackups(null));
  }, [server]);
  const backupNow = async () => {
    setBackingUp(true);
    try {
      const b = await api.backupNow();
      say(`สำรองข้อมูลแล้ว ${b.name} (${(b.size / 1048576).toFixed(1)} MB)`);
      setBackups(await api.backups());
    } catch (e) { say(`สำรองไม่ได้: ${(e as Error).message}`); }
    setBackingUp(false);
  };
  const lastBackup = backups?.backups[0];
  // the way in from other houses (phase 5 C1/C6): asked every 5 s while this tab is open
  const [gw, setGw] = useState<Gateway | null>(null);
  const [gwBusy, setGwBusy] = useState(false);
  useEffect(() => {
    if (server !== "online") return;
    let alive = true;
    const load = () => api.gateway().then((g) => { if (alive) setGw(ifNew<Gateway | null>(g)); }, () => {});
    load();
    const stop = every(load, 5000);
    return () => { alive = false; stop(); };
  }, [server]);
  const switchGateway = async (open: boolean) => {
    setGwBusy(true);
    try { setGw(await api.setGateway(open)); say(open ? "กำลังเปิดทางเข้า รอราว 10–30 วินาที" : "ปิดทางเข้าแล้ว เครื่องบ้านอื่นต่อเข้ามาไม่ได้จนกว่าจะเปิดใหม่"); }
    catch (e) { say(`ทำไม่ได้: ${(e as Error).message}`); }
    setGwBusy(false);
  };
  // team members (phase 7 item 2): requests from the team web and the people let in, asked every 5 s
  const [members, setMembers] = useState<MemberInfo[] | null>(null);
  const [roles, setRoles] = useState<Record<string, MemberRole>>({});
  const loadMembers = () => api.members().then((r) => setMembers(ifNew<MemberInfo[] | null>(r.members)), () => setMembers(null));
  useEffect(() => {
    if (server !== "online") return;
    loadMembers();
    return every(loadMembers, 5000);
  }, [server]);
  /** the role the request's drop-down shows: what is approved is what the owner saw */
  const shownRole = (m: MemberInfo) => roles[m.member_id] ?? "edit";
  /** approve: with the role given (the shown one for a request, the one they had when access comes back) */
  const memberAct = async (m: MemberInfo, act: { approve: MemberRole } | { role: MemberRole } | "reject" | "suspend" | "remove", msg: string) => {
    try {
      await (typeof act === "string" ? api.manageMember(m.member_id, act)
        : "role" in act ? api.setMemberRole(m.member_id, act.role) : api.approveMember(m.member_id, act.approve));
      say(msg); loadMembers(); onChanged();
    } catch (e) { say(`ทำไม่ได้: ${(e as Error).message}`); }
  };
  // 👁 the view-only link (phase 7 item 76, owner 13 Nov 2026: "เขาแค่อยากดูโรงงาน แต่ไม่ได้อยากแก้ไขหรือรันอะไร … แบบที่
  // ไม่ต้องลงทะเบียน"): no sign-up, sees what a "ดูอย่างเดียว" member sees
  const [view, setView] = useState<ViewLink | null>(null);
  useEffect(() => {
    if (server !== "online" || TEAM) return;
    api.viewLink().then(setView, () => setView(null));
  }, [server]);
  const viewUrl = view?.on && teamUrl() ? `${teamUrl().replace(/[#/]+$/, "")}/#view=${view.key}` : "";
  const copyView = (url: string) => navigator.clipboard?.writeText(url).then(() => say("คัดลอกลิงก์ดูอย่างเดียวแล้ว"), () => {});
  const changeView = async (action: "new" | "off") => {
    setConfirm(null);
    try {
      const v = await api.setViewLink(action);
      setView(v);
      if (v.on && teamUrl()) copyView(`${teamUrl().replace(/[#/]+$/, "")}/#view=${v.key}`);
      say(action === "off" ? "ปิดลิงก์ดูอย่างเดียวแล้ว คนที่เปิดอยู่ดูต่อไม่ได้"
        : view?.on ? "สร้างลิงก์ใหม่แล้ว (คัดลอกให้แล้ว) · ลิงก์เก่าใช้ไม่ได้อีก" : "สร้างลิงก์ดูอย่างเดียวแล้ว (คัดลอกให้แล้ว)");
    } catch (e) { say(`ทำไม่ได้: ${(e as Error).message}`); }
  };
  const asking = (members ?? []).filter((m) => m.status === "pending");
  const people = (members ?? []).filter((m) => m.status !== "pending");
  const list = workers?.workers ?? [];
  const pending = list.filter((w) => !w.approved && !w.member); // a member's machine is approved with the member
  const machines = list.filter((w) => w.approved);
  const online = machines.filter((w) => w.online);
  const localName = workers?.local.name;
  const hasLocalRow = machines.some((w) => w.name === localName);
  // machines that have been away a long time are folded away, the ones online come first
  const [showAway, setShowAway] = useState(false);
  const away = machines.filter((w) => !w.online && w.name !== localName);
  const rows = [...machines.filter((w) => w.name === localName), ...machines.filter((w) => w.online && w.name !== localName),
    ...(showAway ? away : [])];

  /** a machine: approve / reject / revoke, or { paused } to pause (true) or let it take work again (false) */
  const act = async (w: WorkerInfo, action: "approve" | "reject" | "revoke" | { paused: boolean }, msg?: string) => {
    try {
      await (typeof action === "string" ? api.manageWorker(w.worker_id, action) : api.pauseWorker(w.worker_id, action.paused));
      if (msg) say(msg); onChanged();
    } catch (e) { say(`ทำไม่ได้: ${(e as Error).message}`); }
  };
  const doing = (id: string) => {
    if (!live) return "";
    const per: string[] = [];
    for (const [box, jobs] of Object.entries(live.claimed)) {
      const n = jobs.filter((j) => j.w === id).length;
      if (n) per.push(`${boxLabel(box)} ${n}`);
    }
    return per.join(" · ");
  };
  const showToken = async () => {
    if (token) { setToken(null); return; }
    try { setToken((await api.joinToken()).join_token); } catch (e) { say(`เปิดรหัสไม่ได้: ${(e as Error).message}`); }
  };
  const askTwice = (id: string) => {
    setConfirm(id);
    window.setTimeout(() => setConfirm((x) => (x === id ? null : x)), 3000);
  };
  const newToken = async () => {
    setConfirm(null);
    try {
      setToken((await api.newJoinToken()).join_token);
      say("เปลี่ยนรหัสเข้าร่วมแล้ว รหัสเก่าใช้เพิ่มเครื่องใหม่ไม่ได้อีก เครื่องที่เข้าร่วมแล้วใช้ต่อได้ตามเดิม");
    } catch (e) { say(`เปลี่ยนรหัสไม่ได้: ${(e as Error).message}`); }
  };
  const lacks = (w: WorkerInfo) => !!focus && focus.needs.some((t) => !w.tags.includes(t));

  return (
    <div className="machines">
      {focus && (
        <div className="m-focus">
          <b>{focus.label}</b>
          {focus.needs.length > 0 && <span className="muted small"> · ต้องใช้เครื่องที่มี {focus.needs.join(", ")}</span>}
          <div>{focus.crew?.sessions.length
            ? <>ตอนนี้ <b>{focus.crew.machines.length}</b> เครื่อง ทำพร้อมกัน <b>{focus.crew.sessions.length}</b> session</>
            : live ? "ตอนนี้ไม่มีเครื่องทำกล่องนี้" : "ยังไม่ได้รัน"}</div>
          {!!focus.crew?.machines.length && (
            <div className="who">{focus.crew.machines.map((m) => (
              <span key={m.id}><i style={{ background: colorOf(colors, m.id) }} />{live?.workers[m.id] ?? "เครื่อง"} · {m.n}</span>
            ))}</div>
          )}
          {focus.needs.length > 0 && <div className="muted small">เครื่องที่จางข้างล่าง ทำกล่องนี้ไม่ได้</div>}
        </div>
      )}

      {!TEAM && <NoticeBox say={say} />}

      <div className="m-title">SERVER (เครื่องแม่)</div>
      <div className={`srv ${server === "online" ? "" : "off"}`}>
        <div>{server === "online" ? <><b className="lv-ok">● เปิดอยู่</b></> : server === "offline" ? <b className="lv-error">● ต่อไม่ได้</b> : "กำลังเชื่อม…"}</div>
        <div><span className="k">ทางเข้าจากบ้านอื่น</span>{" "}
          {!gw ? <span className="muted">…</span>
            : gw.status === "ready" ? <b className="lv-ok">● เปิดอยู่</b>
            : gw.status === "starting" ? <span className="lv-warning">กำลังเปิด…</span>
            : gw.status === "unreachable" ? <span className="lv-warning">● เข้าไม่ถึงชั่วคราว กำลังลองใหม่</span>
            : gw.status === "error" ? <span className="lv-error">● เปิดไม่สำเร็จ กำลังลองใหม่</span>
            : <span className="muted">ปิดอยู่</span>}{" "}
          {gw && (gw.open
            ? <button className="link small" disabled={gwBusy} onClick={() => switchGateway(false)}>ปิดทางเข้า</button>
            : <button className="link small" disabled={gwBusy || !gw.cloudflared} onClick={() => switchGateway(true)}>เปิดทางเข้า</button>)}
          {gw?.url && <div className="small"><span className="addr" title="ที่อยู่ https ชั่วคราวจาก Cloudflare เปลี่ยนทุกครั้งที่เปิดใหม่">{gw.url}</span>{" "}
            <button className="link small" onClick={() => { navigator.clipboard?.writeText(gw.url!).then(() => say("คัดลอกที่อยู่แล้ว"), () => {}); }}>คัดลอก</button></div>}
          {gw?.error && gw.status === "error" && <div className="small lv-error">{gw.error}</div>}
          {gw?.open && (
            <div className="muted small">
              {!gw.google ? "ยังไม่ได้ตั้งบัญชี Google: เครื่องบ้านอื่นต้องพิมพ์ที่อยู่ข้างบนเอง (เปลี่ยนทุกครั้งที่เปิดใหม่)"
                : gw.sheet.ok ? <>ประกาศใน Google Sheet แล้ว ({ago(gw.sheet.at)}) · Worker บ้านอื่นใช้ <code>--server sheet</code> ตามที่อยู่ใหม่ได้เอง</>
                : gw.sheet.error ? <span className="lv-warning">ประกาศใน Google Sheet ไม่ได้: {gw.sheet.error}</span>
                : "รอประกาศใน Google Sheet…"}
            </div>
          )}
          {gw && !gw.cloudflared && <div className="muted small">ไม่พบ cloudflared ใน .runtime\cloudflared</div>}
        </div>
        <div><span className="k">รหัสเข้าร่วม</span> <span className="addr">{token ?? "••••••••"}</span>{" "}
          <button className="link small" onClick={showToken}>{token ? "ซ่อน" : "แสดง"}</button>
          {token && <button className="link small" onClick={() => { navigator.clipboard?.writeText(token).then(() => say("คัดลอกรหัสแล้ว"), () => {}); }}>คัดลอก</button>}
          {token && (confirm === "token"
            ? <button className="link small danger-link" onClick={newToken}>แน่ใจ? กดอีกครั้งเพื่อเปลี่ยน</button>
            : <button className="link small" onClick={() => askTwice("token")}>เปลี่ยนรหัส</button>)}
          <div className="muted small">ให้เจ้าของเครื่องอื่นใส่ตอนเปิด Worker แล้วรอคุณกดอนุมัติที่นี่</div>
        </div>
        <div><span className="k">เว็บทีม</span>{" "}
          <span className="addr">{teamUrl() || "ยังไม่ได้ตั้ง"}</span>{" "}
          {teamUrl() && <button className="link small" onClick={() => { navigator.clipboard?.writeText(teamUrl()).then(() => say("คัดลอกลิงก์เว็บทีมแล้ว"), () => {}); }}>คัดลอก</button>}
          <div className="muted small">ส่งลิงก์นี้ให้ทีม · เขากด "ขอเข้าทีม" แล้วคุณอนุมัติที่นี่ · ผังที่ทีมเห็นคือผังที่กด "เปิดให้ทีม" ในหน้าโปรเจกต์</div>
        </div>
        {!TEAM && view && teamUrl() && (
          <div><span className="k">👁 ลิงก์ดูอย่างเดียว</span>{" "}
            {view.on ? <>
              <span className="addr" title={viewUrl}>{viewUrl.slice(0, 48)}…</span>{" "}
              <button className="link small" onClick={() => copyView(viewUrl)}>คัดลอก</button>
              {confirm === "view-new"
                ? <button className="link small danger-link" onClick={() => changeView("new")}>แน่ใจ? ลิงก์เก่าจะใช้ไม่ได้</button>
                : <button className="link small" onClick={() => askTwice("view-new")}>สร้างใหม่</button>}
              {confirm === "view-off"
                ? <button className="link small danger-link" onClick={() => changeView("off")}>แน่ใจ? กดอีกครั้งเพื่อปิด</button>
                : <button className="link small" onClick={() => askTwice("view-off")}>ปิดลิงก์</button>}
              <div className="muted small">ใครได้ลิงก์นี้ เปิดดูได้เลยไม่ต้องขอเข้าทีม · เห็นผัง การตั้งค่าในกล่อง สถานะรอบรัน และงานที่เสร็จ
                ของทุกผังที่ "เปิดให้ทีม" · แก้ไม่ได้ รันไม่ได้ · ส่งต่อกันได้ ถ้าไม่อยากให้ใครดูแล้ว กด "สร้างใหม่" หรือ "ปิดลิงก์"
                {view.last_seen ? ` · มีคนเปิดดูล่าสุด ${ago(view.last_seen)}` : " · ยังไม่มีใครเปิด"}</div>
            </> : <>
              <span className="muted">ปิดอยู่</span>{" "}
              <button className="link small" onClick={() => changeView("new")}>สร้างลิงก์</button>
              <div className="muted small">สำหรับคนที่แค่อยากดูโรงงาน ไม่ต้องลงทะเบียน แก้ไม่ได้ รันไม่ได้</div>
            </>}
          </div>
        )}
        {backups && (
          <div><span className="k">สำรองข้อมูล</span>{" "}
            {lastBackup ? <>ล่าสุด {ago(lastBackup.created_at)}</> : <span className="muted">ยังไม่มี</span>}{" "}
            <button className="link small" disabled={backingUp} onClick={backupNow}>{backingUp ? "กำลังสำรอง…" : "สำรองตอนนี้"}</button>
            {/* where the backups are: File Explorer on the Server's machine, the newest one picked (owner 11 Nov 2026) */}
            {!TEAM && <button className="link small" onClick={() => api.revealBackups().then(
              (r) => say(r.picked ? `เปิดโฟลเดอร์สำรองแล้ว · เลือกชุดล่าสุด ${r.picked} ไว้ให้` : "เปิดโฟลเดอร์สำรองแล้ว"),
              (e) => say(`เปิดไม่ได้: ${(e as Error).message}`))}>📂 เปิดโฟลเดอร์</button>}
            <div className="muted small">
              {backups.every_hours > 0 ? `สำรองเองทุก ${backups.every_hours} ชม. เก็บ ${backups.keep_auto} ชุดล่าสุด · ` : ""}
              มี {backups.backups.length} ชุด (ไฟล์ .zip) อยู่ที่</div>
            <div className="small backup-dir"><span className="addr">{backups.dir}</span></div>
          </div>
        )}
      </div>

      {asking.length > 0 && <>
        <div className="m-title">ทีมขอสิทธิ์รัน ({asking.length})</div>
        {asking.map((m) => (
          <div key={m.member_id} className="pend member-ask">
            <b>{m.name}</b> ขอสิทธิ์จากเว็บทีม <span className="muted small">· {ago(m.created_at)}</span>
            <div className="pair-code" title="รหัสจับคู่">{m.code}</div>
            <div className="small">ทักถาม {m.name} ก่อนว่าเห็นรหัส <b>{m.code}</b> บนเว็บทีมตรงกันไหม ถ้าไม่ตรงหรือไม่รู้จัก กด "ไม่รับ"</div>
            <div className="small muted">{m.worker
              ? <>เครื่องรับงาน: {m.worker.name} · {m.worker.tools.length ? m.worker.tools.map((t) => (t === "codex" ? "Codex" : "Claude")).join(", ") : "ไม่มี Codex / Claude"}{m.worker.online ? "" : " · ออฟไลน์"}</>
              : "ยังไม่ได้เปิดเครื่องรับงาน (อนุมัติก่อนได้ เครื่องต่อมาทีหลังก็เข้าได้เลย)"}</div>
            <div className="row-btns">
              <RolePick value={shownRole(m)} onChange={(role) => setRoles((r) => ({ ...r, [m.member_id]: role }))} />
              <button className="primary" onClick={() => memberAct(m, { approve: shownRole(m) }, `อนุมัติ ${m.name} แล้ว`)}>อนุมัติ</button>
              <button onClick={() => memberAct(m, "reject", `ไม่รับคำขอของ ${m.name}`)}>ไม่รับ</button>
            </div>
          </div>
        ))}
      </>}

      {people.length > 0 && <>
        <div className="m-title">สมาชิกทีม ({people.filter((m) => m.status === "approved").length})</div>
        {people.map((m) => (
          <div key={m.member_id} className={`mrow member${m.status === "suspended" ? " paused" : m.online ? "" : " offline"}`}
            style={{ ["--c" as string]: m.status === "approved" && m.online ? "#3b82c4" : "#c9c7be" }}>
            <div className="m-top">
              <span className="m-name">{m.name}</span><span className="grow" />
              {m.status === "suspended" ? <span className="small lv-warning">⛔ ระงับสิทธิ์</span>
                : m.online ? <span className="small lv-ok">● ออนไลน์</span>
                : <span className="small muted">○ {m.last_seen ? `เข้าล่าสุด ${ago(m.last_seen)}` : "ยังไม่เคยเข้า"}</span>}
            </div>
            <div className="m-tags">
              {/* 🛡 the right of someone let in changes here at once (owner 28 Nov 2026: "ฉันอยากให้มันกำหนดสิทธิ์ได้ โดยปรกติ
                  ทุกคนจะเป็น member … ถ้าปรับเป็น admin คนๆนั้นจะได้สิทธิ์แบบ server คือสั่งรันเครื่องอื่นได้") */}
              <RolePick value={m.role} onChange={(role) => memberAct(m, { role }, `เปลี่ยนสิทธิ์ ${m.name} เป็น "${ROLE_LABEL[role]}" แล้ว`)} />
              {m.worker ? <span className="badge tool" title="เครื่องนี้รับเฉพาะงานที่คนนี้สั่ง ใช้โควตา Codex ของเขาเอง">
                🖥 {m.worker.name}{m.worker.online ? " · ออนไลน์" : ""}</span>
                : <span className="badge">ยังไม่มีเครื่องรับงาน</span>}
              {/* phase 7 item 130: the member's machine runs older files than this machine has */}
              {m.worker?.kit === "reinstall" && <span className="badge" title="ติดตั้งไว้ก่อนที่เครื่องรับงานจะอัพเดทเองได้ ให้เขากด ติดตั้งใหม่ ที่หน้าแรกเว็บทีมครั้งเดียว ครั้งต่อไปกดอัพเดทได้เลย">
                ⚠ รุ่นเก่า ต้องติดตั้งใหม่ครั้งเดียว</span>}
              {m.worker?.kit === "old" && (m.worker.updating
                ? <span className="badge" title="ทำงานที่ค้างให้เสร็จก่อน แล้วโหลดรุ่นใหม่และเปิดใหม่เอง (ถ้าเครื่องปิดอยู่ อัพเดทตอนเปิด)">⟳ กำลังอัพเดท</span>
                : <button className="link small" title="เครื่องนี้ทำงานที่ค้างให้เสร็จก่อน แล้วโหลดรุ่นใหม่จากเครื่องนี้และเปิดใหม่เอง"
                  onClick={() => { const w = m.worker!; api.updateWorker(w.worker_id).then(() => { say(`สั่งอัพเดทเครื่อง ${w.name} แล้ว`); loadMembers(); },
                    (e) => say(`อัพเดทไม่ได้: ${(e as Error).message}`)); }}>⟳ อัพเดทเครื่องรับงาน</button>)}
              {/* 🧰 phase 7 item 189 step 5ข: their AI tool, one badge per machine (key) */}
              {m.tool?.keys.map((k, i) => (
                <span key={k.id} className="badge" title={`เครื่องมือ AI เครื่องที่ ${i + 1} · ติดตั้ง ${k.created_at ? ago(k.created_at) : "-"}`
                  + ` · รุ่นล่าสุดที่หัวหน้าแจกคือ ${m.tool!.latest}${k.old ? " · ให้เขาโหลดชุดใหม่จากเว็บทีมแล้วติดตั้งทับ" : ""}`}>
                  🧰 {k.version ? `รุ่น ${k.version}` : "ยังไม่เคยใช้"}{k.old ? " ⚠ รุ่นเก่า" : ""}
                  {k.last_seen ? ` · ใช้ล่าสุด ${ago(k.last_seen)}` : ""}</span>))}
            </div>
            {!!m.runs?.length && onWatchRun && (
              <div className="small m-runs">รันล่าสุด:{" "}
                {m.runs.map((r, i) => <span key={r.run_id}>{i > 0 && " · "}
                  <button className="link small" onClick={() => onWatchRun(r.name, r.run_id)} title="เปิดผังนี้แล้วดูแถบรันของรอบนี้">
                    {r.name} {ago(r.created_at)}{r.cancelled ? " (ยกเลิก)" : ""}</button></span>)}
              </div>
            )}
            <div className="m-acts">
              {m.status === "approved" ? (confirm === m.member_id
                ? <button className="link danger-link" onClick={() => { setConfirm(null); memberAct(m, "suspend", `ระงับสิทธิ์ ${m.name} แล้ว เว็บและเครื่องของเขาใช้ไม่ได้ทันที`); }}>แน่ใจ? กดอีกครั้งเพื่อระงับ</button>
                : <button className="link danger-link" onClick={() => askTwice(m.member_id)}>ระงับสิทธิ์</button>)
                : <>
                  <button className="link" onClick={() => memberAct(m, { approve: m.role }, `คืนสิทธิ์ ${m.name} แล้ว`)}>คืนสิทธิ์</button>
                  {confirm === m.member_id
                    ? <button className="link danger-link" onClick={() => { setConfirm(null); memberAct(m, "remove", `ลบ ${m.name} ออกจากรายชื่อแล้ว${m.open_runs ? ` · ยกเลิกรอบที่ยังไม่จบ ${m.open_runs} รอบ` : ""}`); }}>
                      {/* phase 7 item 161: only their machine takes those jobs, and it goes with them */}
                      แน่ใจ? {m.open_runs ? `รอบที่ ${m.name} สั่งไว้และยังไม่จบ ${m.open_runs} รอบจะถูกยกเลิก · ` : ""}กดอีกครั้งเพื่อลบ</button>
                    : <button className="link danger-link" onClick={() => askTwice(m.member_id)}>ลบออกจากรายชื่อ</button>}
                </>}
            </div>
          </div>
        ))}
      </>}

      {pending.length > 0 && <>
        <div className="m-title">รออนุมัติ ({pending.length})</div>
        {pending.map((w) => (
          <div key={w.worker_id} className="pend">
            <b>{w.name}</b> ขอเข้าร่วม <span className="muted small">· {ago(w.created_at)}</span>
            <div className="small">{w.tags.filter((t) => TOOL_TAGS.includes(t)).join(", ") || "ไม่มี Codex / Claude"}{w.online ? "" : " · ตอนนี้ออฟไลน์"}</div>
            <div className="small muted">ใส่รหัสเข้าร่วมถูก แต่ยังรับงานไม่ได้จนกว่าคุณจะอนุมัติ</div>
            <div className="row-btns">
              <button className="primary" onClick={() => act(w, "approve", `อนุมัติ ${w.name} แล้ว เริ่มรับงานได้เลย`)}>อนุมัติ</button>
              <button onClick={() => act(w, "reject", `ไม่รับ ${w.name}`)}>ไม่รับ</button>
            </div>
          </div>
        ))}
      </>}

      <div className="m-title">เครื่องลูก ({online.length} ออนไลน์)</div>
      {!hasLocalRow && workers && (
        <div className="mrow offline" style={{ ["--c" as string]: "#c9c7be" }}>
          <div className="m-top"><span className="m-name">เครื่องนี้ (Server)</span><span className="grow" /><span className="small muted">○ Worker ปิดอยู่</span></div>
          <div className="m-acts"><button className="link" onClick={() => onLocal("start")}>เปิด Worker เครื่องนี้</button></div>
        </div>
      )}
      {machines.length === 0 && !workers && <div className="muted small">กำลังโหลด…</div>}
      {rows.map((w) => {
        const isLocal = w.name === localName;
        const c = colorOf(colors, w.worker_id);
        const d = doing(w.worker_id);
        return (
          <div key={w.worker_id} className={`mrow${w.online ? "" : " offline"}${w.paused ? " paused" : ""}${lacks(w) ? " cant" : ""}`}
            style={{ ["--c" as string]: w.online ? c : "#c9c7be" }}>
            <div className="m-top">
              <span className="m-name" title={w.member ? `เครื่องของ ${w.member.name}: รับเฉพาะงานที่ ${w.member.name} สั่ง` : w.name}>
                {isLocal ? "เครื่องนี้ (Server)" : w.name}</span><span className="grow" />
              {!w.online ? <span className="small muted">○ ออฟไลน์ {ago(w.last_seen)}</span>
                : w.paused ? <span className="small lv-warning">❚❚ พักไว้</span> : <span className="small lv-ok">● ออนไลน์</span>}
            </div>
            <div className="m-tags">
              {w.tags.filter((t) => TOOL_TAGS.includes(t)).map((t) => <span key={t} className="badge tool">{t === "codex" ? "Codex" : "Claude"}</span>)}
              {w.py.length > 0 && <span className="badge tool" title={w.py.join(", ")}>Python {w.py.length} แพ็กเกจ</span>}
              {w.tags.filter((t) => !TOOL_TAGS.includes(t)).slice(0, 4).map((t) => <span key={t} className="badge">{t}</span>)}
            </div>
            {w.online && <>
              {/* no "busy/slots" bar (owner 10 Nov 2026): how many at once is set when you press run, the machine follows */}
              {w.busy > 0 && <div className="m-load"><span>ทำอยู่ {w.busy} งาน</span></div>}
              <div className="m-doing">{d ? `ทำอยู่: ${d}` : w.paused ? "ไม่หยิบงานใหม่" : "ว่าง"}</div>
            </>}
            <div className="m-acts">
              {isLocal && (workers?.local.running
                ? <button className="link" onClick={() => onLocal("stop")}>ปิด Worker เครื่องนี้</button>
                : !w.online && <button className="link" onClick={() => onLocal("start")}>เปิด Worker เครื่องนี้</button>)}
              {w.online && <button className="link" onClick={() => act(w, { paused: !w.paused }, w.paused ? `${w.name} รับงานต่อแล้ว` : `พัก ${w.name}: งานที่ทำอยู่ทำต่อจนจบ แต่ไม่หยิบงานใหม่`)}>
                {w.paused ? "ให้รับงานต่อ" : "พักเครื่อง"}</button>}
              {!isLocal && (confirm === w.worker_id
                ? <button className="link danger-link" onClick={() => { setConfirm(null); act(w, "revoke", `ถอนสิทธิ์ ${w.name} แล้ว งานที่ทำอยู่คืนเข้าคิวให้เครื่องอื่น`); }}>แน่ใจ? กดอีกครั้งเพื่อถอนสิทธิ์</button>
                : <button className="link danger-link" onClick={() => askTwice(w.worker_id)}>ถอนสิทธิ์</button>)}
            </div>
          </div>
        );
      })}
      {away.length > 0 && (
        <button className="link small" onClick={() => setShowAway((x) => !x)}>
          {showAway ? "▾ ซ่อนเครื่องที่ออฟไลน์" : `▸ ออฟไลน์อยู่ ${away.length} เครื่อง`}</button>
      )}
    </div>
  );
}

// drawn again only when its props change (phase 7 item 152; App hands it useSteadyProps)
export default memo(MachinesPane);
