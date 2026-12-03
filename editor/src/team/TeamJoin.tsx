import { useEffect, useState, type ReactNode } from "react";
import PowerDialog from "../projects/PowerDialog";
import { myName, setMyName } from "./mode";
import { clearMember, createTeamFlow, downloadInstaller, downloadToolKit, loadMember, MAC_INSTALLER, MemberCallError, onMac, renameTeamFlow, requestAccess, myState,
  takeViewLink, teamFlow, teamFlows, TOOL_KIT, viewKeyInLink,
  type InstallOs, type MemberState, type Membership, type TeamFlow, type TeamPackage } from "./member";

const when = (iso: string | null | undefined) => {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toDateString() === new Date().toDateString()
    ? `วันนี้ ${d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}`
    : d.toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};

/** the versions the member's machines said, each once (the 🧰 card's line) */
const versionsOf = (keys: { version: string | null }[]) =>
  [...new Set(keys.map((k) => k.version).filter((v): v is string => !!v))];

/** one of the three steps on the team web's first page: ① เข้าทีม ② เครื่องรับงาน ③ ผังของทีม
 *  (owner 10 Nov 2026: everything goes through the web now, no files; simple, one step after another) */
function step(n: number, title: string, state: "done" | "now" | "later", body: ReactNode, aside?: ReactNode) {
  return (
    <div className={`team-step ${state}`}>
      <div className="team-step-head">
        <span className="team-step-num">{state === "done" ? "✓" : n}</span>
        <b>{title}</b>
        {aside && <span className="team-step-aside">{aside}</span>}
      </div>
      <div className="team-step-body">{body}</div>
    </div>
  );
}

/** The team web's first page (phase 7): join the owner's team (their machine is found by itself in the signed
 *  Sheet), set up this person's receiving machine once, then open the flows the owner opened to the team. */
export default function TeamJoin({ say, onOpenFlow, current }: {
  say: (m: string) => void; onOpenFlow: (p: TeamPackage) => Promise<boolean>; current: string | null;
}) {
  const [mem, setMem] = useState<Membership | null>(() => loadMember());
  const [st, setSt] = useState<MemberState | null>(null);
  const [err, setErr] = useState("");
  const blankForm = () => ({ name: myName(), server: "", typed: false });
  const [form, setForm] = useState<{ name: string; server: string; typed: boolean } | null>(() => (loadMember() ? null : blankForm()));
  const [busy, setBusy] = useState(false);
  const [flows, setFlows] = useState<TeamFlow[] | null>(null);
  const [flowsErr, setFlowsErr] = useState("");
  const [opening, setOpening] = useState<string | null>(null);
  // 👁 opened with a view-only link (phase 7 item 76): no name, no code, no approval
  const [linking, setLinking] = useState(() => !!viewKeyInLink());
  useEffect(() => {
    if (!viewKeyInLink()) return;
    takeViewLink().then((r) => {
      if (r === "member") say("เบราว์เซอร์นี้เข้าทีมอยู่แล้ว ใช้สิทธิ์ของคุณเอง (ไม่ต้องใช้ลิงก์ดูอย่างเดียว)");
      else if (r) { setMem(r); setForm(null); }
    }, (e) => {
      const ce = e as MemberCallError;
      setErr(ce.status === 401 ? "ลิงก์ดูอย่างเดียวนี้ถูกปิดหรือเปลี่ยนแล้ว ขอลิงก์ใหม่จากหัวหน้า" : ce.message);
    }).finally(() => setLinking(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  const guest = !!mem?.guest;

  useEffect(() => {
    if (!mem) { setSt(null); return; }
    let alive = true;
    let timer = 0;
    const ask = async () => {
      try {
        const s = await myState(mem);
        if (!alive) return;
        setSt(s); setErr("");
        timer = window.setTimeout(ask, s.status === "pending" || !s.worker?.online ? 5000 : 20000);
      } catch (e) {
        if (!alive) return;
        const ce = e as MemberCallError;
        if (ce.status === 401) { // gone: refused and taken off the list, or the request ran out of time
          setSt((s) => ({ ...(s ?? { member_id: mem.member_id, name: mem.name, code: mem.code, role: null, role_label: "", worker: null }), status: "rejected" }));
          return;
        }
        setErr(ce.message);
        timer = window.setTimeout(ask, 10000);
      }
    };
    ask();
    return () => { alive = false; window.clearTimeout(timer); };
  }, [mem]);

  // the flows the owner opened to the team, once approved
  const approved = st?.status === "approved";
  const loadFlows = async () => {
    if (!mem) return;
    try { const r = await teamFlows(mem); setFlows(r.flows); setFlowsErr(""); }
    catch (e) { setFlowsErr((e as Error).message); }
  };
  useEffect(() => {
    if (!approved) { setFlows(null); return; }
    loadFlows();
    const t = window.setInterval(loadFlows, 20000);
    return () => window.clearInterval(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [approved, mem]);

  const open = async (f: TeamFlow) => {
    if (!mem || opening) return;
    setOpening(f.name); setFlowsErr("");
    try { await onOpenFlow(await teamFlow(mem, f.name)); }
    catch (e) { setFlowsErr((e as Error).message); loadFlows(); }
    setOpening(null);
  };

  // + โรงงานใหม่ (owner 10 Nov 2026: "ลูกทีมฉันไม่สามารถ new โรงงานใหม่ได้"): members who may edit and run
  const [made, setMade] = useState<{ name: string; from: string } | null>(null);
  const [powering, setPowering] = useState(false);
  const [making, setMaking] = useState(false);
  const make = async () => {
    if (!mem || !made || making) return;
    const name = made.name.trim();
    if (!name) return;
    setMaking(true); setFlowsErr("");
    try {
      const r = await createTeamFlow(mem, name, made.from);
      setMade(null);
      say(`สร้างโรงงาน "${r.name}" แล้ว · เปิดให้ทีมเห็นแล้ว`);
      await loadFlows();
      await onOpenFlow(await teamFlow(mem, r.name));
    } catch (e) { setFlowsErr((e as Error).message); }
    setMaking(false);
  };

  // ✏️ เปลี่ยนชื่อ (owner 16 Nov 2026: "อยากให้ทีมสามารถเปลี่ยนชื่อโรงงานได้ … ทุกคนในทีม รวมเรา จะเห็นชื่อเปลี่ยนไป")
  const [ren, setRen] = useState<{ from: string; to: string; err: string } | null>(null);
  const [renaming, setRenaming] = useState(false);
  const rename = async () => {
    if (!mem || !ren || renaming) return;
    const to = ren.to.trim();
    if (!to || to === ren.from) { setRen(null); return; }
    setRenaming(true);
    try {
      const r = await renameTeamFlow(mem, ren.from, to);
      setRen(null);
      say(`เปลี่ยนชื่อ "${ren.from}" เป็น "${r.name}" แล้ว · ทุกคนในทีมและหัวหน้าเห็นชื่อใหม่`
        + (r.senders.length ? ` · ท่อส่งของ ${r.senders.join(", ")} ชี้ชื่อใหม่แล้ว` : ""));
      await loadFlows();
    } catch (e) { setRen((x) => (x ? { ...x, err: (e as Error).message } : x)); }
    setRenaming(false);
  };

  const submit = async () => {
    if (!form) return;
    const name = form.name.trim();
    if (!name) { setErr("ใส่ชื่อของคุณก่อน"); return; }
    if (form.typed && !form.server.trim()) { setErr("ใส่ที่อยู่เครื่องหัวหน้า หรือกด \"ให้เว็บหาเอง\""); return; }
    setBusy(true); setErr("");
    try {
      setMyName(name);
      const m = await requestAccess(form.typed ? form.server : "", name);
      setMem(m); setForm(null);
      say(`ส่งคำขอแล้ว รหัสจับคู่ของคุณคือ ${m.code}`);
    } catch (e) {
      const ce = e as MemberCallError;
      setErr(ce.message);
      // the Sheet route failed: offer to type the address the owner gives
      if (!form.typed && ce.status === 0) setForm({ ...form, typed: true });
    }
    setBusy(false);
  };
  const again = () => { clearMember(); setMem(null); setSt(null); setErr(""); setForm(blankForm()); };
  const forget = () => {
    if (!window.confirm(guest ? "ออกจากโหมดดูอย่างเดียวในเบราว์เซอร์นี้? (กลับมาดูใหม่ เปิดลิงก์จากหัวหน้าอีกครั้ง)" : st?.status === "pending" ? "ยกเลิกคำขอนี้? (ขอใหม่จะได้รหัสจับคู่ใหม่)" : "ออกจากทีมในเบราว์เซอร์นี้? (กลับเข้าต้องขอใหม่ และหัวหน้าต้องอนุมัติอีกครั้ง)")) return;
    again();
  };

  const [installing, setInstalling] = useState(false);
  const [os, setOs] = useState<InstallOs>(() => (onMac() ? "mac" : "windows"));
  // the newest installer in Downloads: a browser names a second download "anvil-worker-install (1).command", and
  // the plain name would run the old one (phase 7 item 102)
  const macCmd = `bash "$(ls -t ~/Downloads/${MAC_INSTALLER.replace(".command", "")}*.command | head -1)"`;
  const [macGot, setMacGot] = useState(false);
  const install = async (replace: boolean) => {
    if (!mem) return;
    if (replace && !window.confirm(`ติดตั้งใหม่?\nเครื่องที่ติดตั้งครั้งนี้จะแทน "${st?.worker?.name ?? "เครื่องเดิม"}" (เครื่องเดิมหยุดรับงาน)`)) return;
    setInstalling(true);
    try {
      const f = await downloadInstaller(mem, os);
      if (os === "mac") setMacGot(true);
      say(os === "mac" ? `โหลด "${f}" แล้ว · อย่าดับเบิลคลิก · เปิดแอป Terminal แล้ววางคำสั่งที่อยู่ในหน้านี้` : `โหลด "${f}" แล้ว · ดับเบิลคลิกเปิดไฟล์นี้`);
    }
    catch (e) { say(`ทำตัวติดตั้งไม่ได้: ${(e as Error).message}`); }
    setInstalling(false);
  };
  const copy = (text: string, what: string) => navigator.clipboard?.writeText(text).then(() => say(`คัดลอก${what}แล้ว`), () => {});
  // how to open the Mac installer (phase 7 item 102: a double-click gets Apple's "cannot verify" warning, since the
  // installer is not signed with Apple; Terminal runs it without the warning)
  const macHelp = <div className="small muted">
    โหลดแล้ว <b>อย่าดับเบิลคลิกไฟล์</b> ให้เปิดแอป <b>Terminal</b> (⌘ + Space พิมพ์ Terminal กด Enter) วางคำสั่งนี้แล้วกด Enter:
    <div><code>{macCmd}</code> <button className="link small" onClick={() => copy(macCmd, "คำสั่ง")}>คัดลอก</button></div>
    คำสั่งนี้เปิดตัวติดตั้งที่โหลดล่าสุดเอง (ตัวเก่าในโฟลเดอร์ดาวน์โหลดไม่ต้องลบ) · ตอบคำถามในหน้าต่าง Terminal แล้วล็อกอิน Codex ด้วยบัญชีของคุณ
    <div>ถ้าเผลอดับเบิลคลิกแล้วขึ้น "Apple ไม่สามารถตรวจสอบ…" กด <b>เสร็จสิ้น</b> (ไม่ใช่ย้ายไปถังขยะ) แล้วใช้คำสั่งข้างบน
      หรือไปที่ การตั้งค่าระบบ → ความเป็นส่วนตัวและความปลอดภัย → เลื่อนลงล่าง กด <b>เปิดอยู่ดี</b></div>
  </div>;

  // ---------------------------------------------------------------- ① เข้าทีม
  const status = mem ? st?.status ?? "pending" : null;
  const join = linking ? step(1, "เข้าทีม", "now", <div className="small">👁 กำลังเปิดลิงก์ดูอย่างเดียว…</div>)
    : guest && status === "approved" ? step(1, "ดูอย่างเดียว", "done", null, <span className="small">👁 เปิดจากลิงก์ของหัวหน้า · แก้ไม่ได้ รันไม่ได้</span>)
    : guest && !st ? step(1, "ดูอย่างเดียว", "now", <div className="small">{err ? <span className="lv-warning">{err}</span> : "👁 กำลังต่อเครื่องหัวหน้า…"}</div>)
    : guest ? step(1, "ดูอย่างเดียว", "now", <>
      <div className="small lv-warning">ลิงก์ดูอย่างเดียวนี้ถูกปิดหรือเปลี่ยนแล้ว ขอลิงก์ใหม่จากหัวหน้า</div>
      <div className="row-btns"><button onClick={again}>ขอเข้าทีมแทน</button></div>
    </>)
    : !mem ? step(1, "เข้าทีม", "now", form && <>
    <div className="small">ชื่อของคุณ (หัวหน้าจะเห็นชื่อนี้)</div>
    <input autoFocus value={form.name} maxLength={40} placeholder="เช่น สมชาย" onChange={(e) => setForm({ ...form, name: e.target.value })}
      onKeyDown={(e) => { if (e.key === "Enter") submit(); }} />
    {form.typed && <>
      <div className="small">ที่อยู่เครื่องหัวหน้า <span className="muted">(ขอจากหัวหน้า: แท็บ "เครื่อง" → ทางเข้าจากบ้านอื่น → คัดลอก)</span></div>
      <input value={form.server} placeholder="https://….trycloudflare.com" onChange={(e) => setForm({ ...form, server: e.target.value })}
        onKeyDown={(e) => { if (e.key === "Enter") submit(); }} />
    </>}
    {err && <div className="form-error">{err}</div>}
    <div className="row-btns">
      <button className="primary" disabled={busy || !form.name.trim()} onClick={submit}>
        {busy ? (form.typed ? "กำลังส่ง…" : "กำลังหาเครื่องหัวหน้า…") : "ขอเข้าทีม"}</button>
      {form.typed
        ? <button className="link small" onClick={() => setForm({ ...form, typed: false, server: "" })}>ให้เว็บหาเครื่องหัวหน้าเอง</button>
        : <button className="link small" onClick={() => setForm({ ...form, typed: true })}>ใส่ที่อยู่เครื่องหัวหน้าเอง</button>}
    </div>
  </>)
    : status === "pending" ? step(1, "เข้าทีม", "now", <>
      <div className="small">บอกรหัสนี้กับหัวหน้า หัวหน้ากดอนุมัติแล้วหน้านี้ไปต่อเอง</div>
      <div className="pair-code">{mem.code}</div>
      {err && <div className="small lv-warning">{err}</div>}
    </>, <button className="link small" onClick={forget}>ยกเลิกคำขอ</button>)
    : status === "approved" ? step(1, "เข้าทีม", "done", null,
      <span className="small">{st?.name} · {st?.role_label}</span>)
    : step(1, "เข้าทีม", "now", <>
      <div className="small lv-warning">{status === "suspended" ? "⛔ หัวหน้าระงับสิทธิ์ของคุณแล้ว" : "คำขอนี้ไม่มีแล้ว (หัวหน้าไม่รับ หรือรอนานเกิน 24 ชั่วโมง)"}</div>
      <div className="row-btns"><button className="primary" onClick={again}>ขอเข้าทีมใหม่</button></div>
    </>);

  // ---------------------------------------------------------------- ② เครื่องรับงาน
  const viewOnly = approved && st?.role === "view";
  const canMake = approved && (st?.role === "edit" || st?.role === "admin"); // 🛡 แอดมิน may all that "edit" may
  const w = st?.worker;
  const machine = !(status === "pending" || status === "approved")
    ? step(2, "เครื่องรับงาน", "later", <div className="small muted">ทำหลังเข้าทีม · เครื่องที่ใช้รันงานของคุณ ติดตั้งครั้งเดียว</div>)
    : viewOnly ? step(2, "เครื่องรับงาน", "later", <div className="small muted">{guest ? "ดูอย่างเดียว" : "สิทธิ์ของคุณคือดูอย่างเดียว"} ไม่ต้องใช้เครื่องรับงาน</div>)
    : w ? step(2, "เครื่องรับงาน", w.online && !macGot ? "done" : "now", w.online && !macGot ? null : <>
        {!w.online && <div className="small">เครื่องรับงานปิดอยู่ · เปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อปของเครื่องนั้น</div>}
        {macGot && macHelp}
      </>,
      <span className="small">{w.name} · {w.online ? <span className="lv-ok">● ออนไลน์</span> : <span className="muted">○ ปิดอยู่</span>}
        {" "}<button className="link small" disabled={installing} onClick={() => install(true)}>ติดตั้งใหม่</button></span>)
    : step(2, "เครื่องรับงาน", "now", <>
      <div className="small">ติดตั้งครั้งเดียวบนคอมที่จะใช้รันงาน · งานที่คุณกดรันจะทำบนเครื่องนี้ ใช้โควตา Codex ของคุณ</div>
      <div className="row-btns">
        <button className="primary" disabled={installing} onClick={() => install(false)}>
          {installing ? "กำลังทำตัวติดตั้ง…" : `⬇ ติดตั้ง (${os === "mac" ? "Mac" : "Windows"})`}</button>
        <button className="link small" onClick={() => setOs(os === "mac" ? "windows" : "mac")}>{os === "mac" ? "ใช้ Windows?" : "ใช้ Mac?"}</button>
      </div>
      {os === "mac" ? macHelp
        :<div className="small muted">โหลดแล้วดับเบิลคลิกเปิดไฟล์ · ถ้าขึ้น "Windows protected your PC" กด More info → Run anyway · แล้วล็อกอิน Codex ด้วยบัญชีของคุณ</div>}
      <div className="small muted">ติดตั้งเสร็จ ข้อนี้ขึ้น ✓ เอง</div>
    </>);

  // ---------------------------------------------------------------- 🧰 เครื่องมือ AI (phase 7 item 189 step 5ข)
  // the member's Claude / Codex app edits factories through the tool (owner 21 Nov 2026: dragging the screen "ทำงานผิด
  // และช้ามาก") · a view-only member too: the tool reads, the owner's Server refuses their changes · not for a guest link
  const [kitting, setKitting] = useState(false);
  const tool = st?.tool;
  // what the Server said of this member's machines: a machine that installs calls the Server, so this changes
  // (Codex 22 Nov 2026: ✓ goes by the Server's latest answer, not by a download made on this page)
  const seen = JSON.stringify(tool?.keys.map((k) => [k.id, k.version, k.last_seen]) ?? []);
  const [kitGot, setKitGot] = useState<string | null>(null);  // `seen` when the kit was downloaded here
  const getKit = async () => {
    if (!mem) return;
    setKitting(true);
    try {
      const f = await downloadToolKit(mem);
      setKitGot(seen);
      say(`โหลด "${f}" แล้ว · แตกไฟล์ แล้วเปิดตัวติดตั้งตามวิธีในหน้านี้`);
    } catch (e) { say(`ทำชุดเครื่องมือ AI ไม่ได้: ${(e as Error).message}`); }
    setKitting(false);
  };
  const used = tool?.keys.filter((k) => k.last_seen) ?? [];
  // how to install stays open after a download until a machine answers the Server
  const how = !used.length || !!tool?.old || kitGot === seen;
  const toolStep = !approved || guest || !tool ? null
    : step(4, "เครื่องมือ AI ให้ Claude / Codex", used.length && !tool.old ? "done" : "now", <>
      {tool.old && <div className="small lv-warning">⚠ <b>มีเครื่องที่ใช้ใน 30 วันที่ผ่านมายังเป็นรุ่นเก่า</b> · รุ่นใหม่คือ {tool.latest} ·
        โหลดชุดใหม่แล้วติดตั้งทับในเครื่องนั้น (การตั้งค่าอื่นในแอปอยู่ครบ)</div>}
      {how && <>
        {!used.length && <div className="small">ให้แอป <b>Claude</b> หรือแอป <b>Codex</b> ในเครื่องคุณอ่านและแก้โรงงานของทีมได้เอง
          โดยไม่ต้องคุมหน้าจอเว็บ{viewOnly ? " · สิทธิ์ของคุณคือดูอย่างเดียว: AI อ่านผังได้ แก้ไม่ได้" : ""}</div>}
        <div className="small lv-warning">🔒 ชุดนี้เป็นของคุณคนเดียว อย่าส่งต่อ (มีตั๋วของคุณ ใช้ได้ครั้งเดียว ภายใน 7 วัน)</div>
        <div className="row-btns">
          <button className="primary" disabled={kitting} onClick={getKit}>
            {kitting ? "กำลังทำชุดเครื่องมือ…" : tool.old ? "⬇ โหลดชุดรุ่นใหม่" : "⬇ โหลดชุดเครื่องมือ AI"}</button>
        </div>
        <div className="small muted">
          <div><b>Windows:</b> คลิกขวาที่ไฟล์ zip → Extract All → เปิดโฟลเดอร์ <code>{TOOL_KIT}</code> → ดับเบิลคลิก <code>ติดตั้ง-Windows.cmd</code>
            (ถ้าขึ้น "Windows protected your PC" กด More info → Run anyway)</div>
          {/* Codex 22 Nov 2026: dragged in, the file of the folder just unzipped is the one (a second download unzips as
              "ANVIL-AI-tool 2"), and an old folder may stay */}
          <div><b>Mac:</b> ดับเบิลคลิกไฟล์ zip ใน Downloads แล้วเปิดโฟลเดอร์ที่เพิ่งแตก · เปิดแอป <b>Terminal</b> (⌘ + Space พิมพ์ Terminal)
            พิมพ์ <code>bash</code> แล้วเว้นวรรคหนึ่งครั้ง · ลากไฟล์ <code>ติดตั้ง-Mac.command</code> จากโฟลเดอร์นั้นลงในหน้าต่าง Terminal แล้วกด Enter</div>
          <div>ตอบคำถามในหน้าต่าง แล้วดูบรรทัด "แต่ละแอป:" ท้ายหน้าต่าง · เสร็จแล้วปิดแอป Claude / Codex แล้วเปิดใหม่
            พิมพ์ถาม AI ว่า "เช็กเครื่องมือ ANVIL"</div>
          <div>อ่านวิธีเต็มในไฟล์ <code>อ่านก่อน-สำหรับคน.md</code> ในชุด</div>
        </div>
      </>}
    </>, used.length ? <span className="small">{used.length} เครื่อง · รุ่น {versionsOf(used).join(", ")}
      {!how && <>{" "}<button className="link small" disabled={kitting} onClick={getKit}>โหลดชุดใหม่</button></>}</span> : undefined);

  // ---------------------------------------------------------------- ③ ผังของทีม
  const list = !approved ? step(3, "ผังของทีม", "later", <div className="small muted">เห็นหลังหัวหน้าอนุมัติ</div>)
    : step(3, "ผังของทีม", "now", <>
      {flows === null && !flowsErr && <div className="muted small">กำลังโหลด…</div>}
      {flows?.length === 0 && <div className="muted small">ยังไม่มี · {canMake ? "กด + โรงงานใหม่ หรือ" : ""}บอกหัวหน้าให้กด "เปิดให้ทีม" ที่ผังในหน้าโปรเจกต์</div>}
      {flows?.map((f) => (
        <div key={f.name} className="proj-item" role="button" tabIndex={0} onClick={() => open(f)}
          onKeyDown={(e) => { if (e.key === "Enter") open(f); }}>
          <div className="ic">🏭</div>
          <div className="grow">
            <div className="name">{f.name}{f.name === current && <span className="tag">เปิดอยู่</span>}</div>
            <div className="muted small">{f.boxes} กล่อง{f.saved_at ? ` · แก้ล่าสุด ${when(f.saved_at)}` : ""}</div>
          </div>
          {canMake && <button className="link" title="เปลี่ยนชื่อโรงงาน (ทุกคนในทีมและหัวหน้าเห็นชื่อใหม่)" disabled={renaming}
            onClick={(e) => { e.stopPropagation(); setRen({ from: f.name, to: f.name, err: "" }); }}>✏️</button>}
          <button className="primary" disabled={!!opening} onClick={(e) => { e.stopPropagation(); open(f); }}>
            {opening === f.name ? "กำลังเปิด…" : "เปิด"}</button>
        </div>
      ))}
      {ren && (
        <div className="team-new-flow">
          <div className="small">เปลี่ยนชื่อ "{ren.from}" เป็น</div>
          <input autoFocus value={ren.to} maxLength={64}
            onChange={(e) => setRen({ ...ren, to: e.target.value, err: "" })}
            onKeyDown={(e) => { if (e.key === "Enter") rename(); if (e.key === "Escape") setRen(null); }} />
          <div className="muted small">ทุกคนในทีมและหัวหน้าเห็นชื่อใหม่ · คนที่เปิดอยู่ไปที่ชื่อใหม่เอง · โฟลเดอร์ในเครื่องหัวหน้าชื่อเดิม · เปลี่ยนตอนกำลังรันไม่ได้</div>
          {ren.err && <div className="small lv-warning">{ren.err}</div>}
          <div className="row-btns">
            <button className="primary" disabled={renaming || !ren.to.trim()} onClick={rename}>{renaming ? "กำลังเปลี่ยน…" : "เปลี่ยนชื่อ"}</button>
            <button className="link small" disabled={renaming} onClick={() => setRen(null)}>ยกเลิก</button>
          </div>
        </div>
      )}
      {canMake && flows && (made ? (
        <div className="team-new-flow">
          <div className="small">ชื่อโรงงานใหม่</div>
          <input autoFocus value={made.name} maxLength={64} placeholder="เช่น โรงงานสรุปข่าว"
            onChange={(e) => setMade({ ...made, name: e.target.value })}
            onKeyDown={(e) => { if (e.key === "Enter") make(); if (e.key === "Escape") setMade(null); }} />
          {flows.length > 0 && (
            <label className="small">เริ่มจาก{" "}
              <select value={made.from} onChange={(e) => setMade({ ...made, from: e.target.value })}>
                <option value="">ผังว่าง</option>
                {flows.map((f) => <option key={f.name} value={f.name}>คัดลอก {f.name}</option>)}
              </select>
            </label>
          )}
          <div className="muted small">เก็บในเครื่องหัวหน้า · ทุกคนในทีมเห็นทันที · เปลี่ยนชื่อได้ที่ ✏️ · ลบ ให้หัวหน้าทำ</div>
          <div className="row-btns">
            <button className="primary" disabled={making || !made.name.trim()} onClick={make}>{making ? "กำลังสร้าง…" : "สร้าง"}</button>
            <button className="link small" disabled={making} onClick={() => setMade(null)}>ยกเลิก</button>
          </div>
        </div>
      ) : <div className="row-btns"><button onClick={() => setMade({ name: "", from: "" })}>+ โรงงานใหม่</button>
        {/* ⏸ เปิดปิดโรงงาน (phase 7 item 251, owner 2 Dec 2026): every factory of the team, a group, or one at once */}
        {flows.length > 0 && <button onClick={() => setPowering(true)} title="ปิดโรงงานที่ไม่ได้ใช้ ทุกโรงงานทีเดียว ทีละหมวด หรือทีละโรงงาน">⏸ เปิดปิดโรงงาน…</button>}</div>)}
      {powering && <PowerDialog say={say} onClose={() => setPowering(false)} />}
      {flowsErr && <div className="small lv-warning">{flowsErr}</div>}
      {flows && flows.length > 0 && <div className="muted small">{viewOnly ? "เห็นที่หัวหน้าและทีมแก้ภายใน 1–2 วินาที · ดูอย่างเดียว แก้ไม่ได้ รันไม่ได้"
        : "แก้พร้อมกันกับหัวหน้าและเพื่อนได้ เห็นกันภายใน 1–2 วินาที บันทึกเอง"}</div>}
      {err && <div className="small lv-warning">⚠ {err}</div>}
    </>);

  return (
    <div className="team-steps">
      {join}
      {machine}
      {list}
      {toolStep}
      {approved && <div className="row-btns end"><button className="link small" onClick={forget}>
        {guest ? "ออกจากโหมดดูอย่างเดียว" : "ออกจากทีมในเบราว์เซอร์นี้"}</button></div>}
    </div>
  );
}
