import { useEffect, useRef, useState } from "react";
import { api, NOTICE_MAX, type Notice } from "./api";
import { every, ifNew } from "./poll";
import { loadMember, memberCall } from "./team/member";

/** 📢 ประกาศจาก Server (phase 7 item 208; owner 29 Nov 2026: "เมื่อฉันพิมพ์อะไรลงในนั้นแล้วกด ประกาศ เครื่อง client จะมี
 *  ป๊อบอัพ ประกาศเด้งขึ้นมา … จนกว่า user จะกดรับทราบ" · "คล้ายๆประกาศแพทเกมส์"). Server side: server/anvil/notice.py. */

const when = (iso: string) => new Date(iso).toLocaleString("th-TH", { dateStyle: "medium", timeStyle: "short" });

/** the owner's 📢 box on top of the machines tab: write, ประกาศ (takes the place of the one up), ลบประกาศ */
export function NoticeBox({ say }: { say: (msg: string) => void }) {
  const [now, setNow] = useState<Notice | null | undefined>(undefined);  // undefined: not asked yet
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [sure, setSure] = useState(false);  // ลบประกาศ: a second press
  const [unread, setUnread] = useState<string | null>(null);  // the Server did not answer (an old one: no such route)
  useEffect(() => {
    api.notice().then((r) => { setNow(r.notice); setUnread(null); },
      (e) => { setNow(undefined); setUnread((e as Error).message); });
  }, []);
  useEffect(() => { if (!sure) return; const t = window.setTimeout(() => setSure(false), 4000); return () => window.clearTimeout(t); }, [sure]);
  const text = draft.trim();
  const post = async () => {
    setBusy(true);
    try {
      const r = await api.postNotice(text);
      setNow(r.notice); setDraft("");
      say(now ? "ประกาศแล้ว · ขึ้นแทนประกาศเดิม ทุกคนในทีมจะเห็นภายในไม่กี่วินาที" : "ประกาศแล้ว · ทุกคนในทีมจะเห็นภายในไม่กี่วินาที");
    } catch (e) { say(`ประกาศไม่ได้: ${(e as Error).message}`); }
    setBusy(false);
  };
  const drop = async () => {
    if (!now) return;
    setBusy(true); setSure(false);
    try { await api.deleteNotice(now.id); setNow(null); say("ลบประกาศแล้ว · หน้าต่างประกาศที่เครื่องทีมจะหายไปเอง"); }
    catch (e) {
      say(`ลบไม่ได้: ${(e as Error).message}`);
      api.notice().then((r) => setNow(r.notice), () => {});  // show what is up now
    }
    setBusy(false);
  };
  return (
    <>
      <div className="m-title">📢 ประกาศถึงทีม</div>
      <div className="notice-box">
        {now === undefined ? <div className="muted small">{unread
          ? <span className="lv-warning">อ่านประกาศจาก Server ไม่ได้ ({unread}) · ถ้า Server ยังไม่ได้เปิดใหม่หลังเพิ่มเรื่องประกาศ ต้องเปิดใหม่ก่อน</span>
          : "…"}</div> : now ? (
          <div className="notice-now">
            <div className="small"><b className="lv-ok">● ประกาศอยู่</b> <span className="muted">ตั้งแต่ {when(now.at)}</span></div>
            <div className="notice-text">{now.text}</div>
            <button className="link small" disabled={busy} onClick={() => setDraft(now.text)} title="เอาข้อความนี้ลงช่องข้างล่างไปแก้ แล้วกดประกาศใหม่">แก้ข้อความ</button>{" "}
            {sure
              ? <button className="link small danger-link" disabled={busy} onClick={drop}>แน่ใจ? กดอีกครั้งเพื่อลบ</button>
              : <button className="link small" disabled={busy} onClick={() => setSure(true)}>ลบประกาศ</button>}
          </div>
        ) : <div className="muted small">ยังไม่มีประกาศ</div>}
        <textarea value={draft} maxLength={NOTICE_MAX} rows={3} placeholder="พิมพ์ข้อความที่จะให้ทีมเห็น…"
          onChange={(e) => setDraft(e.target.value)} />
        <div className="notice-go">
          <button className="primary" disabled={busy || !text || now === undefined} onClick={post}>📢 ประกาศ</button>
          <span className="muted small">{now ? "ขึ้นแทนประกาศเดิม · " : ""}เด้งกลางจอของทุกคนในทีม จนกว่าเขาจะกดค้าง 3 วิ เพื่อรับทราบ · รับทราบแล้วไม่ขึ้นอีก (กด F5 ก็ไม่ขึ้น) จนกว่าคุณจะประกาศอันใหม่</span>
        </div>
      </div>
    </>
  );
}

/** the team web: the notice in the middle of the screen, over everything, until the member holds the button for 3
 *  seconds (owner 29 Nov 2026: "ปุ่มรับทราบอะ ให้เขียนว่า "กดค้าง3วิ เพื่อรับทราบ"" · "พอน้องกดแล้ว ประกาศจะไม่ขึ้นมาอีก
 *  เลย แม้จะกด F5 ก็จะไม่ขึ้นมา จนกว่าServer จะลบประกาศเก่า แล้วสร้างประกาศใหม่"). รับทราบ is kept in the browser by
 *  the notice's id: F5 or opening the web again does not bring it back; a new notice (a new id) pops up again. */
const HOLD_MS = 3000;
const ACK_KEY = "anvil.notice.ack.v1";
const ACK_KEPT = 20;  // ids remembered: the newest ones, enough for any notice still up
const ackedIds = (): string[] => {
  try { const v = JSON.parse(localStorage.getItem(ACK_KEY) || "[]"); return Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []; }
  catch { return []; }
};
const keepAck = (id: string) => {
  try { localStorage.setItem(ACK_KEY, JSON.stringify([id, ...ackedIds().filter((x) => x !== id)].slice(0, ACK_KEPT))); }
  catch { /* a private window: remembered for this page only (seen) */ }
};

/** รับทราบ only after a 3-second hold (mouse, finger, or Space / Enter): let go early and nothing happens */
function HoldToAck({ onDone }: { onDone: () => void }) {
  const [holding, setHolding] = useState(false);
  const timer = useRef<number | null>(null);
  const stop = () => { if (timer.current !== null) { window.clearTimeout(timer.current); timer.current = null; } setHolding(false); };
  const start = () => {
    if (timer.current !== null) return;
    setHolding(true);
    timer.current = window.setTimeout(() => { timer.current = null; setHolding(false); onDone(); }, HOLD_MS);
  };
  useEffect(() => () => { if (timer.current !== null) window.clearTimeout(timer.current); }, []);
  const isKey = (k: string) => k === " " || k === "Enter";
  return (
    <button className={`primary notice-hold${holding ? " holding" : ""}`} autoFocus
      onPointerDown={start} onPointerUp={stop} onPointerLeave={stop} onPointerCancel={stop} onBlur={stop}
      onKeyDown={(e) => { if (isKey(e.key)) { e.preventDefault(); if (!e.repeat) start(); } }}
      onKeyUp={(e) => { if (isKey(e.key)) stop(); }}
      onContextMenu={(e) => e.preventDefault()}>
      <span className="notice-fill" style={{ animationDuration: `${HOLD_MS}ms` }} />
      <span className="notice-label">กดค้าง 3 วิ เพื่อรับทราบ</span>
    </button>
  );
}

export function NoticePopup({ on }: { on: boolean }) {
  const [notice, setNotice] = useState<Notice | null>(null);
  const seen = useRef(new Set<string>());
  const [, setAck] = useState(0);
  useEffect(() => {
    if (!on) { setNotice(null); return; }
    let alive = true;
    const ask = async () => {
      const m = loadMember();
      if (!m) { if (alive) setNotice(null); return; }
      try { const r = await memberCall<{ notice: Notice | null }>(m, "GET", "/api/team/notice"); if (alive) setNotice(ifNew(r.notice)); }
      catch { /* the owner's machine did not answer: keep what is on the screen, ask again next time */ }
    };
    ask();
    const stop = every(ask, 10000);
    // รับทราบ in another tab of this browser: gone here too
    const other = (e: StorageEvent) => { if (e.key === ACK_KEY) setAck((n) => n + 1); };
    window.addEventListener("storage", other);
    return () => { alive = false; stop(); window.removeEventListener("storage", other); };
  }, [on]);
  if (!notice || seen.current.has(notice.id) || ackedIds().includes(notice.id)) return null;
  const ack = () => { seen.current.add(notice.id); keepAck(notice.id); setAck((n) => n + 1); };
  return (
    <div className="notice-back" role="dialog" aria-modal="true" aria-labelledby="notice-title">
      <div className="notice-pop">
        <h3 id="notice-title">📢 ประกาศจากหัวหน้า</h3>
        <div className="muted small">{when(notice.at)}</div>
        <div className="notice-text">{notice.text}</div>
        <div className="notice-go"><HoldToAck onDone={ack} /></div>
      </div>
    </div>
  );
}
