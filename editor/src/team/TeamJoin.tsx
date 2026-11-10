import { useEffect, useState } from "react";
import { myName, setMyName } from "./mode";
import { clearMember, downloadInstaller, loadMember, MemberCallError, requestAccess, myState, teamFlow, teamFlows,
  type MemberState, type Membership, type TeamFlow, type TeamPackage } from "./member";

const when = (iso: string | null | undefined) => {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toDateString() === new Date().toDateString()
    ? `วันนี้ ${d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" })}`
    : d.toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};
const host = (url: string) => { try { return new URL(url).host; } catch { return url; } };

/** "🔗 ต่อเครื่องหัวหน้า" on the team web (phase 7 items 2–3): ask the owner's machine for access (found by
 *  itself in the signed Sheet), show the pairing code to check with the owner, wait for the answer, then list
 *  the flows the owner opened to the team. ▶ รัน from here comes with items 4–5. */
export default function TeamJoin({ say, onOpenFlow, current }: {
  say: (m: string) => void; onOpenFlow: (p: TeamPackage) => Promise<boolean>; current: string | null;
}) {
  const [mem, setMem] = useState<Membership | null>(() => loadMember());
  const [st, setSt] = useState<MemberState | null>(null);
  const [err, setErr] = useState("");
  const [form, setForm] = useState<{ name: string; server: string; typed: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [flows, setFlows] = useState<TeamFlow[] | null>(null);
  const [flowsErr, setFlowsErr] = useState("");
  const [opening, setOpening] = useState<string | null>(null);

  useEffect(() => {
    if (!mem) { setSt(null); return; }
    let alive = true;
    let timer = 0;
    const ask = async () => {
      try {
        const s = await myState(mem);
        if (!alive) return;
        setSt(s); setErr("");
        timer = window.setTimeout(ask, s.status === "pending" ? 5000 : 20000);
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

  // the flows the owner opened to the team (item 3), once approved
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
  const forget = () => {
    if (st?.status === "pending" && !window.confirm("ยกเลิกคำขอนี้ในเบราว์เซอร์นี้? (ถ้าจะขอใหม่ จะได้รหัสจับคู่ใหม่)")) return;
    clearMember(); setMem(null); setSt(null); setErr("");
  };
  const [installing, setInstalling] = useState(false);
  const install = async (replace: boolean) => {
    if (!mem) return;
    if (replace && !window.confirm(`โหลดตัวติดตั้งใหม่?\nเปิดตัวติดตั้งนี้แล้ว เครื่องที่ติดตั้งจะแทน "${st?.worker?.name ?? "เครื่องเดิม"}" (เครื่องเดิมหยุดรับงาน)`)) return;
    setInstalling(true);
    try { const f = await downloadInstaller(mem); say(`โหลด "${f}" แล้ว · เปิดไฟล์นี้บนเครื่องที่จะใช้รันงาน`); }
    catch (e) { say(`ทำตัวติดตั้งไม่ได้: ${(e as Error).message}`); }
    setInstalling(false);
  };
  const copy = (text: string, what: string) => navigator.clipboard?.writeText(text).then(() => say(`คัดลอก${what}แล้ว`), () => {});

  if (!mem) {
    return (
      <div className="team-join">
        {!form ? <>
          <b>🔑 ต่อเครื่องหัวหน้า</b>
          <div className="small">เปิดผังที่หัวหน้าเปิดให้ทีมได้เลย ไม่ต้องรอไฟล์ · ต่อไปจะกดรันได้ด้วยเครื่องของคุณ ใช้โควตา Codex ของคุณ ผลเก็บที่เครื่องหัวหน้า</div>
          <div className="small muted">ต้องขอสิทธิ์จากหัวหน้าก่อน ครั้งเดียว</div>
          <div className="row-btns"><button className="primary" onClick={() => setForm({ name: myName(), server: "", typed: false })}>ขอสิทธิ์</button></div>
        </> : <>
          <b>ขอสิทธิ์จากหัวหน้า</b>
          <div className="small">ชื่อของคุณ (หัวหน้าจะเห็นชื่อนี้)</div>
          <input autoFocus value={form.name} maxLength={40} placeholder="เช่น สมชาย" onChange={(e) => setForm({ ...form, name: e.target.value })}
            onKeyDown={(e) => { if (e.key === "Enter") submit(); }} />
          {form.typed ? <>
            <div className="small">ที่อยู่เครื่องหัวหน้า <span className="muted">(ขอจากหัวหน้า: แท็บ "เครื่อง" → ทางเข้าจากบ้านอื่น → คัดลอก)</span></div>
            <input value={form.server} placeholder="https://….trycloudflare.com" onChange={(e) => setForm({ ...form, server: e.target.value })}
              onKeyDown={(e) => { if (e.key === "Enter") submit(); }} />
            <button className="link small" onClick={() => setForm({ ...form, typed: false, server: "" })}>ให้เว็บหาเอง</button>
          </> : <div className="small muted">เว็บหาเครื่องหัวหน้าเอง (หัวหน้าต้องเปิดเครื่องและเปิดทางเข้าจากบ้านอื่นไว้)
            {" "}<button className="link small" onClick={() => setForm({ ...form, typed: true })}>ใส่ที่อยู่เอง</button></div>}
          {err && <div className="form-error">{err}</div>}
          <div className="row-btns">
            <button className="primary" disabled={busy || !form.name.trim()} onClick={submit}>
              {busy ? (form.typed ? "กำลังส่ง…" : "กำลังหาเครื่องหัวหน้า…") : "ส่งคำขอ"}</button>
            <button className="link" onClick={() => { setForm(null); setErr(""); }}>ยกเลิก</button>
          </div>
        </>}
      </div>
    );
  }

  const status = st?.status ?? "pending";
  const workerCmd = `python run_worker.py --server ${mem.found ? "sheet" : mem.server} --ticket ${mem.ticket} --name "${mem.name}"`;
  return (
    <div className="team-join">
      {status === "pending" && <>
        <b>⏳ รอหัวหน้าอนุมัติ</b> <span className="muted small">· {mem.name}</span>
        <div className="small">บอกหัวหน้าว่ารหัสจับคู่ของคุณคือ</div>
        <div className="pair-code">{mem.code}</div>
        <div className="small muted">หัวหน้าจะเห็นรหัสเดียวกันในแท็บ "เครื่อง" แล้วกดอนุมัติ หน้านี้รู้เองเมื่ออนุมัติแล้ว</div>
      </>}
      {status === "approved" && <>
        <b className="lv-ok">✓ ต่อเครื่องหัวหน้าแล้ว</b> <span className="small">· {st?.name} · สิทธิ์: {st?.role_label}</span>
        {err ? <div className="small lv-warning">⚠ {err} · ใช้แบบส่งไฟล์ไปก่อนได้</div>
          : <div className="small muted">เครื่องหัวหน้า: {host(mem.server)}{mem.found ? " (หาเองจาก Sheet)" : ""}</div>}
        <div className="team-flows">
          <div className="small"><b>ผังที่หัวหน้าเปิดให้ทีม</b></div>
          {flows === null && !flowsErr && <div className="muted small">กำลังโหลด…</div>}
          {flows?.length === 0 && <div className="muted small">ยังไม่มี · บอกหัวหน้าให้กด "เปิดให้ทีม" ที่ผังที่อยากให้คุณเห็น (หน้าโปรเจกต์ หรือ 📤 ส่งผังให้ทีม)</div>}
          {flows?.map((f) => (
            <div key={f.name} className="proj-item" role="button" tabIndex={0} onClick={() => open(f)}
              onKeyDown={(e) => { if (e.key === "Enter") open(f); }}>
              <div className="ic">🏭</div>
              <div className="grow">
                <div className="name">{f.name}{f.name === current && <span className="tag">เปิดอยู่</span>}</div>
                <div className="muted small">{f.boxes} กล่อง{f.saved_at ? ` · หัวหน้าบันทึกล่าสุด ${when(f.saved_at)}` : ""}</div>
              </div>
              <button className="primary" disabled={!!opening} onClick={(e) => { e.stopPropagation(); open(f); }}>
                {opening === f.name ? "กำลังเปิด…" : "เปิด"}</button>
            </div>
          ))}
          {flowsErr && <div className="small lv-warning">{flowsErr}</div>}
          {flows && flows.length > 0 && <div className="muted small">เปิดแล้วแก้พร้อมกันกับหัวหน้าและเพื่อนได้เลย ใครแก้อะไรเห็นกันภายใน 1–2 วินาที บันทึกเอง</div>}
        </div>
      </>}
      {status === "suspended" && <b className="lv-warning">⛔ หัวหน้าระงับสิทธิ์ของคุณแล้ว</b>}
      {status === "rejected" && <>
        <b className="lv-warning">คำขอนี้ไม่มีแล้ว</b>
        <div className="small">หัวหน้าไม่รับ หรือคำขอหมดเวลา (24 ชั่วโมง) ขอใหม่ได้</div>
      </>}
      {(status === "pending" || status === "approved") && (
        <div className="small team-worker">
          <b>เครื่องรับงานของคุณ:</b>{" "}
          {st?.worker ? <>
            {st.worker.name} {st.worker.online ? <span className="lv-ok">● ออนไลน์</span> : <span className="muted">○ ปิดอยู่ (เปิดจากไอคอน "เปิดเครื่องรับงาน ANVIL" บนเดสก์ท็อป)</span>}
            {" "}<button className="link small" disabled={installing} onClick={() => install(true)}>ติดตั้งใหม่ / ย้ายไปเครื่องอื่น</button>
          </> : <>
            ยังไม่ได้ต่อ
            <div className="row-btns"><button className="primary" disabled={installing} onClick={() => install(false)}>
              {installing ? "กำลังทำตัวติดตั้ง…" : "⬇ โหลดตัวติดตั้งเครื่องรับงาน"}</button></div>
            <div className="muted">เปิดไฟล์ที่โหลดมาบนเครื่อง Windows ที่จะใช้รันงาน · ลง Python และ Codex ให้ถ้ายังไม่มี (ถามก่อน) แล้วให้คุณล็อกอิน Codex เอง
              · ถ้า Windows ขึ้น "Windows protected your PC" กด More info → Run anyway · ไฟล์นี้ใช้ได้ครั้งเดียว ภายใน 7 วัน</div>
            <details><summary className="muted">มีโค้ด ANVIL อยู่แล้ว: เปิดด้วยคำสั่ง</summary>
              <code>{workerCmd}</code> <button className="link small" onClick={() => copy(workerCmd, "คำสั่ง")}>คัดลอก</button>
            </details>
          </>}
        </div>
      )}
      {status !== "approved" && err && <div className="small lv-warning">{err}</div>}
      <div className="row-btns">
        {status === "rejected" || status === "suspended"
          ? <button onClick={() => { clearMember(); setMem(null); setSt(null); setForm({ name: mem.name, server: mem.found ? "" : mem.server, typed: !mem.found }); }}>ขอสิทธิ์ใหม่</button>
          : null}
        <button className="link small" onClick={forget}>{status === "pending" ? "ยกเลิกคำขอ" : "ลืมสิทธิ์ในเบราว์เซอร์นี้"}</button>
      </div>
    </div>
  );
}
