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
          <span className="muted small">{now ? "ขึ้นแทนประกาศเดิม · " : ""}เด้งกลางจอของทุกคนในทีม จนกว่าเขาจะกดรับทราบ และขึ้นอีกทุกครั้งที่เข้าเว็บ จนกว่าคุณจะลบ</span>
        </div>
      </div>
    </>
  );
}

/** the team web: the notice in the middle of the screen, over everything, until รับทราบ. รับทราบ holds for this
 *  visit only (kept in the page, not the browser): opening the web again shows it again, like a game's patch notes,
 *  until the owner deletes it. A new notice (a new id) pops up even after รับทราบ on the old one. */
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
    return () => { alive = false; stop(); };
  }, [on]);
  if (!notice || seen.current.has(notice.id)) return null;
  const ack = () => { seen.current.add(notice.id); setAck((n) => n + 1); };
  return (
    <div className="notice-back" role="dialog" aria-modal="true" aria-labelledby="notice-title">
      <div className="notice-pop">
        <h3 id="notice-title">📢 ประกาศจากหัวหน้า</h3>
        <div className="muted small">{when(notice.at)}</div>
        <div className="notice-text">{notice.text}</div>
        <div className="notice-go"><button className="primary" autoFocus onClick={ack}>รับทราบ</button></div>
      </div>
    </div>
  );
}
