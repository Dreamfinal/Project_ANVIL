import { Fragment, memo, useEffect, useState, type ReactNode } from "react";
import { api, sitting, type FactoryInfo, type ReadLink, type StockBox, type WorkerInfo } from "./api";
import { later } from "./later";
import { TEAM } from "./team/mode";
import DocsDialog from "./DocsDialog";
import { CHAT_DEFAULT, CHAT_MODELS, ChatApiField, PasteAnswerField, PromptGateField } from "./ChatBox";
import { EXAMPLES_READ, ExampleFiles, exampleText } from "./ExampleFiles";
import FileRead from "./FileRead";
import { ClaimFields } from "./ClaimGate";
import { MemoryFields } from "./MemoryGate";
import { NumInput } from "./NumInput";
import { AI_BOX_TYPES, AiSelects, DEFAULT_EFFORT, lockLabel, useLockPick } from "./AiPick";
import { useEditor } from "./context";
import { DAY_NAMES, GATE_INFO, SWITCH_OTHER, agentsMdInfo, andOneOut, andOutputs, daysText, describeEnd, gateKey, sizeText, stickerInfo, uid, isNote, NOTE_TEXT_MAX } from "./model";
import { NOTE_SMALL, StickerFace } from "./StickerNode";
import { KIND_ICON, KIND_LABEL, KINDS, NO_CATEGORY, isKind, type AgentLibrary, type Kind } from "./agents/useLibrary";
import { dropUnsaved, useUnsaved } from "./agents/unsaved";
import { emptyPanel, emptyValues } from "./panel/model";
import { useMainCount } from "./panel/mainCount";
import { EXTRAS } from "./types";
import type { AiLock, AnvilEdge, AnvilNode, BoxData, Executor, Extra, FileRef, GateConfig, GateData, GroupData, PanelDoc, PanelRef, Port, StickerData, ValuesDoc } from "./types";

// opened from here now and then: fetched the first time (later.tsx, phase 7 item 97)
const ReadTestDialog = later(() => import("./ReadTestDialog"));
const CommentsDialog = later(() => import("./CommentsDialog"));
const TuneScreen = later(() => import("./panel/TuneScreen"));

export type GateActions = {
  valveOpen: (gid: string) => boolean;
  setValve: (gid: string, open: boolean) => void;
  fireClock: (gid: string) => void;
  schedule: { active: boolean; next: Record<string, string> } | null;
  setSchedule: (active: boolean) => void;
  /** phase 7 10C: the open factory's name, what waits in its inboxes, and the factory pipes */
  flowName?: string;
  inboxWaiting?: Record<string, number>;
  clearInbox?: (gid: string) => void;
  /** "นำเข้าไฟล์ / โฟลเดอร์": folder = the folder's name when it goes in as one piece (null: each file one piece) */
  importInbox?: (gid: string, files: { file: File; path: string }[], folder: string | null) => Promise<{ waiting: number; taken: number }>;
  openFactory?: (name: string) => void;
  /** phase 7 item 49, 📥 กล่องเก็บของ: what sits at each gate · open it · "▶ ปล่อยออก" (undefined: not now) ·
   *  turn an end gate into a store (undefined: may not edit) · a pipe leaves its "out" */
  stock?: Record<string, StockBox>;
  openStock?: (gid: string) => void;
  releaseStore?: (gid: string) => void;
  makeStore?: (gid: string) => void;
  outWired?: (gid: string) => boolean;
  /** 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237): the owner, and 🛡 แอดมิน on the team web */
  readLinks?: boolean;
};

/** the colour of a 📥 กล่องเก็บของ or a 🗄 กล่อง Backup on the canvas (owner 11 Nov 2026: "กล่องของดีเป็นสีฟ้า
 *  กล่องของเสียเป็นสีแดง … ฉันจะได้ปรับสีเองได้") */
function BoxColor({ c, cfg, usual }: { c: GateConfig; cfg: (p: Partial<GateConfig>) => void; usual: string }) {
  return (
    <div className="field"><label>สีกล่อง</label>
      <ColorSwatches color={c.color} usual={`สีปกติ (${usual})`} start="#2f6fdb" onPick={(color) => cfg({ color })} />
      <div className="muted small">เช่น กล่องของดีเป็นสีฟ้า กล่องของเสียเป็นสีแดง · 🎨 = เลือกสีเองได้ทุกสี</div>
    </div>
  );
}

/** the colour row of a 📥 / 🗄 box and a 🏷 sticker: "ปกติ" (undefined) · the pipe colours · 🎨 any colour (start = where 🎨 opens) */
function ColorSwatches({ color, usual, start, onPick }: { color?: string; usual: string; start: string; onPick: (c: string | undefined) => void }) {
  const custom = !!color && !PIPE_COLORS.some((p) => p.v === color);
  return (
    <div className="pipe-colors">
      <button className={`pipe-sw none${!color ? " on" : ""}`} title={usual} onClick={() => onPick(undefined)}>ปกติ</button>
      {PIPE_COLORS.map((p) => (
        <button key={p.v} className={`pipe-sw${color === p.v ? " on" : ""}`} style={{ background: p.v }} title={p.name}
          aria-label={p.name} onClick={() => onPick(p.v)} />
      ))}
      <label className={`pipe-sw custom${custom ? " on" : ""}`} title="เลือกสีเอง" style={custom ? { background: color } : undefined}>
        {custom ? "" : "🎨"}
        <input type="color" value={color ?? start} onChange={(e) => onPick(e.target.value)} />
      </label>
    </div>
  );
}

/** 🗄 กล่อง Backup (phase 7 item 163, owner 19 Nov 2026: "เวลาจะแบ๊คอัพงานที่คา ก็แค่เลือกว่าจะ backup ไปกล่องไหน
 *  (โดยไม่ต้องต่อท่อ …)" · "เวลากดคืน ก็จะคืนกลับมาที่เดิมเสมอ") */
/** 🗂 ตู้เอกสาร (phase 7 item 256, owner 3 Dec 2026: "คอนเซปคือ "ทำก่อน"" · "ส่งเมื่อเฝ้า 2 ว่าง"): the Note that gives the
 *  order, the value its words are looked for in, how many the other factory may have waiting, how many days a piece
 *  stays, its switch, and what waits in it by topic. Server: anvil/cabinet.py */
function CabinetFields({ id, c, cfg, actions }: { id: string; c: GateConfig; cfg: (p: Partial<GateConfig>) => void; actions: GateActions }) {
  const notes = useEditor((s) => s.notes) ?? [];
  const openNote = useEditor((s) => s.openNote);
  const st = actions.stock?.[id];
  const info = st?.cabinet;
  const n = sitting(st);
  const open = actions.valveOpen(id);
  const picked = notes.find((x) => x.id === c.note);
  return (<>
    <div className="how-box small store-guide">
      <b>📖 ตู้เอกสารทำงานอย่างไร</b>
      <div>ตู้คือห้องรอคิวหน้าประตูโรงงานถัดไป ของที่ไหลมาถึงไม่ถูกส่งทันที แต่รอในตู้</div>
      <ul>
        <li><b>ส่งเมื่อปลายทางว่าง:</b> ทุกไม่กี่วินาที ตู้ดูว่าโรงงานปลายทางมีของรอเริ่มทำกี่ชิ้น ถ้าน้อยกว่าที่ตั้งไว้ ตู้ส่งชิ้นที่อยู่หัวคิวไปเติม</li>
        <li><b>หัวคิว:</b> ชิ้นที่ตรงเรื่องลำดับ 1 ใน Note ไปก่อน หมดแล้วจึงเรื่อง 2 ไล่ลงไป · เรื่องเดียวกัน ชิ้นใหม่กว่าไปก่อน · ชิ้นที่ไม่ตรงเรื่องไหนอยู่ท้ายสุด</li>
        <li><b>แก้ Note เมื่อไร</b> คิวเรียงใหม่ทันที ไม่ต้องรันใหม่</li>
        <li><b>อยู่ในตู้เกินจำนวนวันที่ตั้งไว้</b> ตู้ทิ้งเองและจดไว้ในประวัติ</li>
      </ul>
      <div><b>ตัวอย่าง:</b> Note เขียน "1 ทอง" "2 น้ำมัน" · ในตู้มีข่าวทอง 2 น้ำมัน 3 หุ้น 1 · ปลายทางว่าง 2 ที่ → ส่งทอง 2 ข่าว · ว่างอีก → น้ำมันชิ้นใหม่สุด · ข่าวหุ้นไปหลังสุด</div>
      <div>ตู้ไม่ใช้ AI ไม่แก้เนื้อข่าว แค่เลือกว่าชิ้นไหนไปก่อน · เรียงได้ด้วย Note เดียวกับช่องเดียว</div>
    </div>
    <div className="field"><label>Note ลำดับ</label>
      <select value={picked ? c.note : ""} onChange={(e) => cfg({ note: e.target.value })}>
        <option value="" disabled>— เลือก Note ของโรงงานนี้ —</option>
        {notes.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
      </select>
      {picked && openNote && <div className="row-btns"><button onClick={() => openNote(picked.id)}>📝 เปิด Note นี้</button></div>}
      <div className="muted small">
        {!notes.length ? "โรงงานนี้ยังไม่มี Note · สร้าง Note ที่แถบซ้ายก่อน แล้วกลับมาเลือก"
          : c.note && !picked ? "Note ที่เลือกไว้ไม่มีแล้ว ตู้หยุดส่ง · เลือก Note ใหม่" : null}
      </div>
      <div className="how-box small">
        <b>เขียน Note บรรทัดละเรื่อง ขึ้นต้นด้วยเลขลำดับ</b>
        <pre className="note-sample">{"1 ทอง: ทอง, ทองคำ, gold, XAU\n2 ฟุตบอล: ฟุตบอล, football\n3 มันไก่"}</pre>
        <div>คำหลัง : คือคำที่ใช้ค้น (ไม่ใส่ = ใช้ชื่อเรื่อง) · บรรทัดที่ไม่ขึ้นต้นด้วยเลข ตู้ไม่อ่าน เขียนหมายเหตุได้ · คำภาษาอังกฤษต้องเป็นคำทั้งคำ (gold ไม่นับ golden)</div>
      </div>
    </div>
    <div className="field"><label>ค้นคำในช่องไหนของข่าว</label>
      <input value={c.field ?? ""} onChange={(e) => cfg({ field: e.target.value })} placeholder="title" />
      <div className="muted small">ชื่อช่องที่ข่าวพกมา หรือในไฟล์ .json ของข่าว · title = หัวข่าว · ถ้ากล่องก่อนหน้าติดป้ายเรื่องให้แล้ว ใส่ชื่อช่องป้ายนั้นแทน</div>
    </div>
    <div className="field"><label>ให้โรงงานปลายทางมีของรอไว้ไม่เกิน</label>
      <div className="row-btns"><NumInput min={1} max={500} value={c.room ?? 10} onChange={(v) => cfg({ room: v })} /> <span>ชิ้น</span></div>
      <div className="muted small">นับของที่ตู้ส่งไปแล้วแต่ปลายทางยังไม่ได้เริ่มทำ (รอในช่องรับ หรือรอคิวในรอบ) · ต่ำกว่านี้ตู้ส่งหัวคิวไปเติม · ไม่ใช่จังหวะลงเว็บ แค่ให้ปลายทางมีงานทำตลอดโดยไม่กองไว้ที่นั่น</div>
    </div>
    <div className="field"><label>เก็บในตู้ได้ไม่เกิน</label>
      <div className="row-btns"><NumInput min={1} max={30} value={c.keep_days ?? 7} onChange={(v) => cfg({ keep_days: v })} /> <span>วัน</span></div>
      <div className="muted small">นับจากเวลาที่เข้าตู้ · เกินแล้วตู้ทิ้งเอง (จดไว้ในประวัติของกล่อง) ไม่ส่งออกไป</div>
    </div>
    <div className="field"><label>การส่ง</label>
      <div className="row-btns">
        <span className={`light-text ${open ? "on" : "off"}`}>{open ? "🔓 ส่งเองอยู่" : "🔒 หยุดส่งอยู่"}</span>
        <button onClick={() => actions.setValve(id, !open)}>{open ? "หยุดส่ง" : "เริ่มส่ง"}</button>
      </div>
      <div className="muted small">{open ? "Server ส่งหัวคิวเองทุกไม่กี่วินาที เมื่อปลายทางว่าง · ปิดโรงงาน (⏸) ก็หยุดส่งเหมือนกัน"
        : "หยุดอยู่: ของรอในตู้ ไม่ถูกส่ง ไม่ถูกทิ้ง · ต่อขาออกเข้าเกต 'ส่งไปโรงงานอื่น' แล้วกดเริ่มส่ง"}</div>
    </div>
    <div className="field"><label>ในตู้ตอนนี้</label>
      <div className="row-btns">
        <span><b>{n.toLocaleString()}</b> ชิ้น</span>
        {n > 0 && actions.openStock && <button onClick={() => actions.openStock!(id)}>📦 ดู / ลบ</button>}
      </div>
      {info && <div className="small">
        {info.counts.map((t, i) => <div key={i}>{i + 1}. {t.name} <b>{t.n.toLocaleString()}</b> ชิ้น</div>)}
        <div>ไม่ตรงเรื่องไหน (ท้ายคิว) <b>{info.other.toLocaleString()}</b> ชิ้น</div>
        {!!info.unread && <div className="muted">ยังไม่ได้อ่านช่อง {c.field} {info.unread.toLocaleString()} ชิ้น (อ่านต่อในรอบถัดไป)</div>}
        {info.pending != null && <div className="muted">{info.target ?? "ปลายทาง"} ยังไม่ได้เริ่มทำ {info.pending}/{info.room} ชิ้น</div>}
        {info.problems.map((p, i) => <div key={`p${i}`} className="warn-text">⚠ {p}</div>)}
      </div>}
    </div>
    {actions.readLinks && actions.flowName && <ReadLinkField flow={actions.flowName} gate={id} />}
  </>);
}

function BackupFields({ id, c, cfg, actions }: { id: string; c: GateConfig; cfg: (p: Partial<GateConfig>) => void; actions: GateActions }) {
  const n = sitting(actions.stock?.[id]);
  return (<>
    <BoxColor c={c} cfg={cfg} usual="ม่วง" />
    <div className="field"><label>สำเนาที่เก็บไว้</label>
      <div className="row-btns">
        <span><b>{n.toLocaleString()}</b> ชิ้น</span>
        {n > 0 && actions.openStock && <button onClick={() => actions.openStock!(id)}>🗄 ดู / คืน / ลบ</button>}
      </div>
    </div>
    <div className="how-box small store-guide">
      <b>📖 วิธีใช้กล่อง Backup</b>
      <div>ที่เก็บสำเนางาน ไม่ต้องต่อท่อเข้าหรือออก ตอนรันไม่มีงานไหลเข้าออกกล่องนี้</div>
      <ul>
        <li><b>🗄 แบ็กอัป:</b> กด 📦 ที่กล่องที่มีงานคา (หรือผลท้ายผัง หรือกล่องเก็บของ) แล้วเลือกกล่อง Backup ที่จะเก็บ · ของเดิมยังอยู่ที่เดิม</li>
        <li><b>↩ คืนที่เดิม:</b> กด 📦 ที่กล่องนี้ แล้วกดคืน · งานกลับไปอยู่ที่ที่มันมาเสมอ รอกล่องถัดไปเหมือนตอนแบ็กอัป · สำเนายังอยู่ในกล่องนี้</li>
        <li><b>🗑 ลบ:</b> สำเนาที่ไม่ใช้แล้ว ลบได้ทีละชิ้นหรือทั้งหมด</li>
      </ul>
      <div>ทุกอย่างไม่ต้องรัน ไม่ใช้ AI ไม่เสียโควตา · ผังหนึ่งมีกล่อง Backup ได้หลายกล่อง เช่น แยกตามกรุ๊ป</div>
    </div>
  </>);
}

/** 🔗 ลิงก์อ่าน of a 📥 กล่องเก็บของ (phase 7 item 237, owner 30 Nov 2026: "ส่งลิ้งให้ทีมแล้วทีมเข้ามาดูได้เลย ส่วนข่าวเราก็ยิงใส่
 *  เรื่อยๆ สะสมไปเรื่อยๆ ไม่ต้องรอมาคอยรวม" · "ใครมีลิงก์ก็เปิดได้"). The owner's screen, and 🛡 แอดมิน on the team web ("admin ก็ควรเห็นสิ"). */
function ReadLinkField({ flow, gate }: { flow: string; gate: string }) {
  const [base, setBase] = useState("");
  const [link, setLink] = useState<ReadLink | null | undefined>(undefined);  // undefined: not known yet
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    setLink(undefined); setMsg(null);
    api.readLinks(flow).then((r) => { if (live) { setBase(r.base); setLink(r.links.find((l) => l.gate === gate) ?? null); } },
      (e) => { if (live) { setLink(null); setMsg(String(e.message ?? e)); } });
    return () => { live = false; };
  }, [flow, gate]);
  const act = async (fn: () => Promise<ReadLink | { closed: true }>, said: string) => {
    setBusy(true); setMsg(null);
    try { const r = await fn(); setLink("closed" in r ? null : r); setMsg(said); } catch (e) { setMsg(String((e as Error).message ?? e)); } finally { setBusy(false); }
  };
  const url = link ? base + link.secret : "";
  return (
    <div className="field"><label>🔗 ลิงก์อ่าน</label>
      {link === undefined ? <div className="muted small">กำลังดู…</div> : !link ? (<>
        <div className="row-btns"><button disabled={busy} onClick={() => act(() => api.readLink(flow, "make", gate), "ทำลิงก์แล้ว")}>🔗 ทำลิงก์ให้คนอื่นเปิดอ่าน</button></div>
        <div className="muted small">ได้ลิงก์ถาวรหนึ่งลิงก์ ใครมีลิงก์ก็เปิดอ่านของในกล่องนี้ได้ ไม่ต้องล็อกอิน · ของใหม่ที่ไหลเข้ากล่องโผล่ในลิงก์เดิมเอง</div>
      </>) : (<>
        <div className="row-btns">
          <input readOnly value={url} onFocus={(e) => e.currentTarget.select()} style={{ flex: 1, minWidth: 0 }} aria-label="ลิงก์อ่าน" />
          <button onClick={() => navigator.clipboard?.writeText(url).then(() => setMsg("คัดลอกลิงก์แล้ว"), () => setMsg(url))}>📋 คัดลอก</button>
          <a className="link small" href={url} target="_blank" rel="noopener noreferrer">เปิดดู ↗</a>
        </div>
        <div className="muted small">หน้าอ่าน: {link.page ? <b>{link.page.name}</b> : "รายการไฟล์ธรรมดา"}</div>
        <div className="row-btns">
          <label className="link-btn small" style={{ cursor: "pointer" }}>📄 เลือกไฟล์ .html เป็นหน้าอ่าน
            <input type="file" accept=".html,.htm,text/html" hidden disabled={busy} onChange={(e) => {
              const file = e.target.files?.[0]; e.target.value = "";
              if (file) void act(() => api.readLinkPage(flow, gate, file), "ใช้ " + file.name + " เป็นหน้าอ่านแล้ว");
            }} />
          </label>
          {link.page && <button disabled={busy} onClick={() => act(() => api.readLink(flow, "plain-page", gate), "กลับเป็นรายการไฟล์ธรรมดาแล้ว")}>ใช้รายการไฟล์ธรรมดา</button>}
        </div>
        <div className="row-btns">
          <button disabled={busy} onClick={() => { if (confirm("เปลี่ยนรหัสลิงก์?\nลิงก์เดิมจะเปิดไม่ได้ทันที ต้องส่งลิงก์ใหม่ให้ทุกคนอีกครั้ง")) void act(() => api.readLink(flow, "renew", gate), "เปลี่ยนรหัสแล้ว ลิงก์เดิมเปิดไม่ได้แล้ว"); }}>🔄 เปลี่ยนรหัส</button>
          <button disabled={busy} onClick={() => { if (confirm("ปิดลิงก์นี้?\nทุกคนที่มีลิงก์จะเปิดไม่ได้อีก · ของในกล่องยังอยู่ครบ")) void act(() => api.readLink(flow, "close", gate), "ปิดลิงก์แล้ว"); }}>⛔ ปิดลิงก์</button>
        </div>
        <div className="muted small">ใครมีลิงก์ก็เปิดอ่านได้ (อ่านอย่างเดียว) · เห็นของที่อยู่ในกล่องตอนเปิด: ลบหรือปล่อยออกแล้วหายจากลิงก์ด้วย · ลิงก์หลุดไปถึงคนที่ไม่ควรเห็น กด เปลี่ยนรหัส · เครื่องของหัวหน้า (Server) ต้องเปิดอยู่ลิงก์ถึงเปิดได้</div>
      </>)}
      {msg && <div className="small">{msg}</div>}
    </div>
  );
}

/** 🖼 ลบรูปหลัง N ชม. (phase 8 item 283, owner 18 Dec 2026: "ถ้ายิงขึ้นเว็บไปแล้ว และข่าวนั้นเก่ากว่า 24ชม ให้ลบ asset ทิ้ง"):
 *  of a box (what it sends out) and of a 📥 store (what came in); the Server (pictures.py) keeps any picture still needed */
function PictureHours({ hours, onChange, what }: { hours?: number; onChange: (h: number | undefined) => void; what: string }) {
  return (
    <div className="field">
      <label>
        <input type="checkbox" style={{ width: "auto" }} checked={hours != null}
          onChange={(e) => onChange(e.target.checked ? 24 : undefined)} /> 🖼 ลบ{what} หลัง
        {hours != null && <> <NumInput min={3} max={720} style={{ width: 64 }} value={hours} onChange={(h) => onChange(h)} /> ชม.</>}
      </label>
      <div className="muted small">{hours != null
        ? "ลบเฉพาะไฟล์รูป ตัวข่าวและไฟล์อื่นอยู่ครบ · ไม่ลบรูปที่ยังมีงานรอใช้ (ชิ้นที่ยังรอ ข่าวเดียวกันภาษาอื่น รอบที่ยังเดิน) · มีผลกับรอบที่รันหลังบันทึก · Server เช็กทุก 3 ชม."
        : "ไม่ติ๊ก = เก็บรูปไว้ตลอด"}</div>
    </div>
  );
}

/** 📥 กล่องเก็บของ (phase 7 item 49) */
function StoreFields({ id, c, cfg, actions }: { id: string; c: GateConfig; cfg: (p: Partial<GateConfig>) => void; actions: GateActions }) {
  const st = actions.stock?.[id];
  const n = sitting(st);
  const wired = actions.outWired?.(id) ?? false;
  const open = actions.valveOpen(id);
  return (<>
    <BoxColor c={c} cfg={cfg} usual="เหลืองทอง" />
    {/* phase 7 item 120 (Codex 17 Nov 2026): a store filled by hand has no pipe in, on purpose; the check says it as
        information instead of "ยังไม่มีท่อเข้า" */}
    <div className="field">
      <label className="check">
        <input type="checkbox" checked={!!c.manual} onChange={(e) => cfg({ manual: e.target.checked || undefined })} />
        ✋ ใช้เก็บสำเนาด้วยมือ (ไม่ต่อท่อเข้า)
      </label>
      <div className="muted small">
        {c.manual ? "ตัวตรวจผังจะบอกเป็นข้อมูลว่ากล่องนี้ตั้งใจไม่มีท่อเข้า ไม่ขึ้นเตือน · ถ้าต่อท่อเข้าภายหลัง ของที่ไหลมาก็เก็บเหมือนเดิม"
          : "ติ๊กเมื่อกล่องนี้เก็บของที่ดูดหรือก๊อปปี้มาเอง ไม่ได้รับงานจากท่อตอนรัน · ไม่ติ๊ก = ถ้ายังไม่มีท่อเข้า ตัวตรวจผังจะเตือน · อยากแบ็กอัปงาน ใช้ 🗄 กล่อง Backup"}
      </div>
    </div>
    <PictureHours hours={c.picture_hours} onChange={(picture_hours) => cfg({ picture_hours })} what="รูปของชิ้นที่มาถึงที่นี่" />
    <div className="field"><label>ช่องออก</label>
      <div className="row-btns">
        <span className={`light-text ${open ? "on" : "off"}`}>{open ? "🔓 เปิดอยู่" : "🔒 ปิดอยู่"}</span>
        <button onClick={() => actions.setValve(id, !open)}>{open ? "ปิดช่องออก" : "เปิดช่องออก"}</button>
      </div>
      <div className="muted small">
        {open ? <>เปิดอยู่: กด <b>▶ ปล่อยออก</b> เมื่อจะส่งของออกไปใช้ · ไม่ต้องต่อวาล์วเพิ่ม</>
          : <>ปิดไว้ = ยังไม่เอาของไปใช้ ของเก็บไว้ในกล่อง ต่อท่อออกทิ้งไว้ก่อนได้ · เปิดเมื่อพร้อมใช้ (ไม่ต้องต่อวาล์วเพิ่ม)</>}
      </div>
    </div>
    <div className="field"><label>ของที่เก็บไว้</label>
      <div className="row-btns">
        <span><b>{n.toLocaleString()}</b> ชิ้น</span>
        {n > 0 && actions.openStock && <button onClick={() => actions.openStock!(id)}>📦 ดู / ลบ</button>}
        {wired && open && (st?.release ?? 0) > 0 && (actions.releaseStore
          ? <button className="primary" onClick={() => actions.releaseStore!(id)}>▶ ปล่อยออก</button>
          : <span className="muted small">ปล่อยได้เมื่อไม่มีรอบที่ดูอยู่กำลังรัน</span>)}
      </div>
      <div className="muted small">
        ของที่ไหลเข้ามาเก็บอยู่ที่นี่ทุกรอบ ไม่หายเมื่อเริ่มรอบใหม่ และไม่ไหลต่อเอง ·{" "}
        {!wired ? <>อยากใช้ของ: ต่อท่อจากขา <b>ปล่อยออก</b> ไปกล่องถัดไป เปิดช่องออก แล้วกด ▶ ปล่อยออก</>
          : open ? <>กด <b>▶ ปล่อยออก</b> ของทั้งหมดจะไหลไปตามท่อจนสุดผัง</>
          : <>ต่อท่อออกไว้แล้ว แต่ช่องออกปิดอยู่ ของจึงยังไม่ออกไปไหน</>}
      </div>
    </div>
    {actions.readLinks && actions.flowName && <ReadLinkField flow={actions.flowName} gate={id} />}
    {/* owner 11 Nov 2026: "ทำคู่มือใส่กล่องเก็บของด้วยอะ คนจะได้อ่านจากแทปขวามือได้ ว่ากล่องนี้มันใช้ยังไงได้บ้าง" */}
    <div className="how-box small store-guide">
      <b>📖 วิธีใช้กล่องเก็บของ</b>
      <div>ที่เก็บของของโรงงาน ของที่เข้ามาอยู่ที่นี่ข้ามรอบ ไม่หาย และไม่ไหลต่อเอง จนกว่าจะสั่งปล่อยออก</div>
      <b>เอาของเข้า มี 3 แบบ</b>
      <ul>
        <li><b>ไหลเข้าตอนรัน:</b> ต่อท่อเข้าขา "เข้า" ของที่ไหลมาถึงเก็บไว้ทุกชิ้น</li>
        <li><b>📥 ดูด:</b> กด 📦 ที่กล่องที่มีงานเสร็จคาอยู่ แล้วกด "ดูด" = ย้ายมาที่นี่ หายจากกล่องเดิม กล่องถัดไปจะไม่ได้ชิ้นนั้น</li>
        <li><b>📋 ก๊อปปี้:</b> เหมือนดูด แต่ของเดิมยังอยู่ที่กล่องเดิม</li>
      </ul>
      <div>ดูดและก๊อปปี้ไม่ต้องรัน ไม่ใช้ AI ไม่เสียโควตา แต่ต้องมีท่อจากกล่องนั้นมาที่นี่ก่อน (ผ่านวาล์วได้ ถ้าวาล์วปิดจะส่งเข้าไม่ได้)</div>
      <b>ไม่อยากให้ของไหลเข้าเองตอนรัน</b>
      <ul>
        <li>ใส่วาล์วคั่นท่อที่เข้ากล่องนี้ แล้วปิดวาล์วไว้ (ท่อจะจางลง) · ตอนรัน ของไม่เข้ามา</li>
        <li>อยากเก็บชิ้นไหน: เปิดวาล์ว → กด 📦 ที่กล่องต้นทาง → ดูด หรือ ก๊อปปี้ → ปิดวาล์วกลับ</li>
      </ul>
      <b>เอาของออกไปใช้</b>
      <ul>
        <li>ต่อท่อจากขา "ปล่อยออก" ไปกล่องที่จะใช้ → เปิดช่องออก → กด <b>▶ ปล่อยออก</b></li>
        <li>ของทั้งหมดในกล่องไหลไปตามท่อจนสุดผัง ไม่ต้องรันกล่องก่อนหน้า แล้วหายจากกล่องนี้</li>
      </ul>
      <b>ตัวอย่าง</b>
      <div>วันนี้: ต่อ 1.1 → วาล์ว → กล่องเก็บของ · เปิดวาล์ว กด 📦 ที่ 1.1 แล้วก๊อปปี้ชิ้นที่อยากเก็บ · ปิดวาล์วกลับ<br />
        วันหลัง: ต่อกล่องเก็บของ → 1.2 แล้วกด ▶ ปล่อยออก · 1.2 ได้งานไปทำเลย ไม่ต้องรัน 1.1 ใหม่</div>
      <div style={{ marginTop: 4 }}>อื่นๆ: กด 📦 บนกล่องเพื่อดู อ่านไฟล์ หรือลบ · ใช้เป็นที่พักของเสียก็ได้ (ตั้งชื่อและสีเอง) ·
        อยากเก็บสำเนางานไว้คืนทีหลัง ใช้ <b>🗄 กล่อง Backup</b> แทน ไม่ต้องต่อท่อ กดคืนแล้วกลับที่เดิม</div>
    </div>
  </>);
}

/** "ส่งไปโรงงานอื่น": choose the factory and its inbox (from the saved flows on this machine) */
function SendFields({ c, cfg, actions }: { c: GateConfig; cfg: (p: Partial<GateConfig>) => void; actions: GateActions }) {
  const [list, setList] = useState<FactoryInfo[] | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    let alive = true;
    api.factories().then((r) => { if (alive) setList(r.factories); }).catch((e) => { if (alive) setErr((e as Error).message); });
    return () => { alive = false; };
  }, []);
  const others = (list ?? []).filter((f) => f.name !== actions.flowName);
  const target = others.find((f) => f.name === c.factory);
  const inbox = target?.inboxes.find((i) => i.id === c.inbox);
  return (
    <div className="field"><label>ส่งไปโรงงาน</label>
      {list == null && !err ? <div className="muted small">กำลังโหลดรายชื่อโรงงาน…</div> : err ? (
        <input value={c.factory ?? ""} placeholder="ชื่อโรงงานปลายทาง" onChange={(e) => cfg({ factory: e.target.value, inbox: undefined })} />
      ) : (
        <select value={c.factory ?? ""} onChange={(e) => {
          const f = others.find((x) => x.name === e.target.value);
          cfg({ factory: e.target.value || undefined, inbox: f?.inboxes.length === 1 ? f.inboxes[0].id : undefined });
        }}>
          <option value="">— เลือกโรงงาน —</option>
          {c.factory && !target && <option value={c.factory}>{c.factory} ({TEAM ? "หัวหน้าไม่ได้เปิดให้ทีม" : "ไม่พบแล้ว"})</option>}
          {others.map((f) => <option key={f.name} value={f.name}>{f.name}{f.inboxes.length ? "" : " (ยังไม่มีช่องรับ)"}</option>)}
        </select>
      )}
      {c.factory && (<>
        <label style={{ marginTop: 10 }}>ช่องรับของโรงงานนั้น</label>
        {target && target.inboxes.length === 0 ? (
          <div className="muted small">โรงงาน {c.factory} ยังไม่มีช่องรับ เปิดโรงงานนั้นแล้ววางชิ้นส่วน "รับจากโรงงานอื่น" ก่อน (บันทึกด้วย)</div>
        ) : (
          <select value={c.inbox ?? ""} onChange={(e) => cfg({ inbox: e.target.value || undefined })}>
            <option value="">— เลือกช่องรับ —</option>
            {c.inbox && !inbox && <option value={c.inbox}>{c.inbox} (ไม่พบแล้ว)</option>}
            {(target?.inboxes ?? []).map((i) => <option key={i.id} value={i.id}>{i.label}{i.format ? ` · .${i.format}` : ""}{i.autostart ? " · เริ่มรันเอง" : ""}</option>)}
          </select>
        )}
        {actions.openFactory && <div className="row-btns"><button onClick={() => actions.openFactory!(c.factory!)}>เปิดโรงงาน {c.factory}</button></div>}
      </>)}
      <div className="muted small">ของที่ไหลมาถึงชิ้นนี้ไปรอในช่องรับของโรงงานนั้น ถ้าโรงงานนั้นกำลังรันอยู่ เข้าทำต่อทันที · ของที่ส่งไปไม่นับเป็นผลลัพธ์ของโรงงานนี้</div>
    </div>
  );
}

/** files the system makes by itself (not the owner's work): left out of an import */
const JUNK = /^(\.|~\$)|^(thumbs\.db|desktop\.ini)$/i;
const IMPORT_MAX = 5000;

/** "นำเข้าไฟล์ / โฟลเดอร์" (owner 10 Nov 2026: "บางทีมันเป็นแบบ รับ import ไฟล์ หรือ folder อันนึงมา แล้วเอาจาก folder
 *  นั้นมาใช้ต่อ"): the owner puts files into this inbox by hand; they wait like pieces another factory sent */
function ImportFields({ id, c, actions }: { id: string; c: GateConfig; actions: GateActions }) {
  const [whole, setWhole] = useState(true); // a folder goes in as one piece (else each file one piece)
  const [busy, setBusy] = useState("");
  const [note, setNote] = useState("");
  const ext = (n: string) => n.split(".").pop()?.toLowerCase() ?? "";
  const fits = (n: string) => !c.format || ext(n) === c.format || (c.format === "jpg" && ext(n) === "jpeg");
  const go = async (list: FileList | null, fromFolder: boolean) => {
    const all = Array.from(list ?? []).filter((f) => !JUNK.test(f.name) && !(f.webkitRelativePath || "").split("/").some((s) => s.startsWith(".")));
    if (!all.length) { setNote("ไม่มีไฟล์ให้นำเข้า"); return; }
    const folder = fromFolder && whole ? (all[0].webkitRelativePath.split("/")[0] || "โฟลเดอร์") : null;
    // one piece per file: only the kind this inbox takes · a whole folder: everything in it
    const take = folder ? all : all.filter((f) => fits(f.name));
    const skipped = all.length - take.length;
    if (!take.length) { setNote(`ไม่มีไฟล์ .${c.format} ในที่เลือก (ช่องรับนี้รับเฉพาะ .${c.format})`); return; }
    if (take.length > IMPORT_MAX) { setNote(`ไฟล์เยอะเกินไป (${take.length.toLocaleString()} ไฟล์) นำเข้าได้ครั้งละไม่เกิน ${IMPORT_MAX.toLocaleString()} ไฟล์`); return; }
    const what = folder ? `โฟลเดอร์ "${folder}" (${take.length.toLocaleString()} ไฟล์) เป็นของ 1 ชิ้น` : `${take.length.toLocaleString()} ไฟล์ เป็นของ ${take.length.toLocaleString()} ชิ้น`;
    if (!window.confirm(`นำเข้า ${what} ไว้ในช่องรับนี้?${skipped ? `\n(ข้าม ${skipped.toLocaleString()} ไฟล์ที่ไม่ใช่ .${c.format})` : ""}`)) return;
    setNote(""); setBusy(`กำลังนำเข้า ${take.length.toLocaleString()} ไฟล์…`);
    try {
      const files = take.map((f) => ({ file: f, path: folder ? f.webkitRelativePath.split("/").slice(1).join("/") || f.name : f.name }));
      const r = await actions.importInbox!(id, files, folder);
      setNote(`✓ นำเข้าแล้ว ${(r.waiting + r.taken).toLocaleString()} ชิ้น${r.taken ? " · รอบที่รันอยู่รับไปทำต่อแล้ว" : ""}${skipped ? ` · ข้าม ${skipped.toLocaleString()} ไฟล์ที่ไม่ใช่ .${c.format}` : ""}`);
    } catch (e) { setNote(`นำเข้าไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(""); }
  };
  return (
    <div className="field import-box">
      <label>📂 นำเข้าไฟล์ / โฟลเดอร์เอง</label>
      <div className="muted small">ไม่ต้องมีโรงงานอื่นส่งมา ใส่ไฟล์จากเครื่องนี้ไว้ในช่องรับได้เลย ของจะรอเหมือนของที่โรงงานอื่นส่งมา</div>
      <div className="row-btns">
        <label className={`file-btn${busy ? " disabled" : ""}`}>📄 เลือกไฟล์
          <input type="file" multiple hidden disabled={!!busy} onChange={(e) => { const l = e.target.files; go(l, false); e.target.value = ""; }} />
        </label>
        <label className={`file-btn${busy ? " disabled" : ""}`}>📁 เลือกโฟลเดอร์
          <input type="file" hidden disabled={!!busy} {...{ webkitdirectory: "", directory: "" }}
            onChange={(e) => { const l = e.target.files; go(l, true); e.target.value = ""; }} />
        </label>
      </div>
      <div className="import-how small">
        <span className="muted">เลือกโฟลเดอร์แล้ว</span>
        <label><input type="radio" checked={whole} onChange={() => setWhole(true)} /> ทั้งโฟลเดอร์ = ของ 1 ชิ้น</label>
        <label><input type="radio" checked={!whole} onChange={() => setWhole(false)} /> แต่ละไฟล์ = ของ 1 ชิ้น</label>
      </div>
      <div className="muted small">{whole
        ? "ทั้งโฟลเดอร์ = กล่องถัดไปได้ไฟล์ทั้งโฟลเดอร์ไปทำในงานเดียว"
        : "แต่ละไฟล์ = กล่องถัดไปทำทีละไฟล์ (ไฟล์ละ 1 งาน)"}{c.format ? ` · ทีละไฟล์รับเฉพาะ .${c.format}` : ""}</div>
      {busy && <div className="small">{busy}</div>}
      {note && <div className={`small${note.startsWith("✓") ? " lv-ok" : " lv-warning"}`}>{note}</div>}
    </div>
  );
}

/** "รับจากโรงงานอื่น": this factory's inbox */
function ReceiveFields({ id, c, cfg, actions }: { id: string; c: GateConfig; cfg: (p: Partial<GateConfig>) => void; actions: GateActions }) {
  const n = actions.inboxWaiting?.[id] ?? 0;
  return (<>
    <div className="field">
      <label>รับไฟล์แบบไหน</label>
      <PortFormat value={c.format} onChange={(format) => cfg({ format })} />
      <label className="small" style={{ marginTop: 8, display: "block" }}>
        <input type="checkbox" style={{ width: "auto" }} checked={!!c.autostart} onChange={(e) => cfg({ autostart: e.target.checked })} /> เริ่มรันเองเมื่อมีของเข้า
      </label>
      <div className="muted small">{c.autostart
        ? "มีของเข้ามาตอนโรงงานนี้ไม่ได้รัน Server เริ่มรอบใหม่ให้เอง (ใช้ผังที่บันทึกล่าสุด) ภายในไม่กี่วินาที"
        : "มีของเข้ามาตอนโรงงานนี้ไม่ได้รัน ของรออยู่ที่นี่ ตอนกดรันเลือกได้ว่าจะเอาของที่รออยู่"}</div>
      {!TEAM && <div className="row-btns">
        <span className="small">{n ? `📥 ${n.toLocaleString()} ชิ้นรออยู่` : "ไม่มีของรออยู่"}</span>
        {n > 0 && actions.clearInbox && <button className="link danger" onClick={() => {
          if (window.confirm(`ทิ้งของ ${n.toLocaleString()} ชิ้นที่รออยู่ในช่องรับนี้?\nของที่ทิ้งจะไม่เข้ารอบรันไหนอีก`)) actions.clearInbox!(id);
        }}>ทิ้งของที่รออยู่</button>}
      </div>}
      <div className="muted small">ชื่อบนผัง คือชื่อที่โรงงานอื่นเห็นตอนเลือกช่องรับ · ต้องบันทึกผังก่อน โรงงานอื่นถึงจะเห็นช่องรับนี้</div>
    </div>
    {/* the team web too (phase 7 item 137): what a member imports is theirs, their run takes it */}
    {actions.importInbox && <ImportFields id={id} c={c} actions={actions} />}
  </>);
}

type Props = {
  nodes: AnvilNode[];
  node: AnvilNode | null;
  edge: AnvilEdge | null;
  /** what the flow check says about the selected pipe (why it is red) */
  edgeIssues?: { level: string; code: string; message: string }[];
  gateActions: GateActions;
  onNodeData: (id: string, patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData> | Partial<StickerData>) => void;
  onRemovePort: (id: string, portId: string) => void;
  onEdgeData: (id: string, maxHops: number | null) => void;
  /** a pipe's colour / laid by hand (undefined: may not edit) */
  onPipe?: (id: string, look: { lane?: number[] | null; color?: string | null }) => void;
  onDeleteEdge: (id: string) => void;
  onDeleteNode: (id: string) => void;
  onUngroup: (id: string) => void;
  /** change a box's executor from its current state (for saves that finish later, e.g. the control panel) */
  onExecutor: (id: string, fn: (ex: Executor) => Executor) => void;
  /** why control panels cannot be changed now (the flow is running), or null */
  panelLock?: string | null;
  /** the Agent library (phase 3 section 10) */
  library?: AgentLibrary;
  /** "📚 เลือกจากคลัง" of a box without an Agent: the factory's library opens for this box (phase 7 item 203) */
  onPickAgent?: (boxId: string) => void;
};

/** the colours a pipe can have (owner 10 Nov 2026: "เติมสีได้"): strong enough to tell apart on the dotted canvas */
const PIPE_COLORS = [
  { v: "#2f6fdb", name: "ฟ้า" }, { v: "#2e9d5b", name: "เขียว" }, { v: "#d0602a", name: "ส้ม" }, { v: "#c23b30", name: "แดง" },
  { v: "#7a4fd0", name: "ม่วง" }, { v: "#c79a12", name: "เหลือง" }, { v: "#2a9aa8", name: "เขียวน้ำทะเล" }, { v: "#d14b93", name: "ชมพู" },
  { v: "#3d3b36", name: "ดำ" },
];

// the kinds of file a port can be set to (owner 9 Nov 2026: "มีร่องรอยให้ตาม format เป็นอะไร md/pdf/jpg/อื่นๆ")
const FORMATS = ["md", "txt", "pdf", "jpg", "png", "json", "csv", "docx", "xlsx", "html"];
function PortFormat({ value, onChange }: { value?: string; onChange: (v: string | undefined) => void }) {
  const other = !!value && !FORMATS.includes(value);
  const [typing, setTyping] = useState(other);
  if (typing || other) {
    return (
      <input className="port-format" value={value ?? ""} placeholder="นามสกุล" maxLength={8} title="นามสกุลไฟล์ เช่น mp4 · ลบให้ว่าง = ทุกแบบ"
        onChange={(e) => onChange(e.target.value.replace(/[^A-Za-z0-9]/g, "").toLowerCase() || undefined)}
        onBlur={() => { if (!value) setTyping(false); }} />
    );
  }
  return (
    <select className="port-format" value={value ?? ""} title="ไฟล์แบบไหนผ่านพอร์ตนี้ (ส่งผิดแบบ = งานล้มเหลวแล้วทำใหม่)"
      onChange={(e) => { if (e.target.value === "*other") { setTyping(true); onChange(undefined); } else onChange(e.target.value || undefined); }}>
      <option value="">ทุกแบบ</option>
      {FORMATS.map((f) => <option key={f} value={f}>.{f}</option>)}
      <option value="*other">อื่นๆ…</option>
    </select>
  );
}

/** a server-side limit too (compile.PORT_WHEN_MAX) */
const PORT_WHEN_MAX = 300;

function PortList({ title, ports, showRequired, showWhen, onChange, onRemove }: {
  title: string; ports: Port[]; showRequired?: boolean;
  /** ➡ ส่งเมื่อ… under each output of a box, once it has two or more (owner 18 Nov 2026: a desk head picks the reporter) */
  showWhen?: boolean;
  onChange: (ports: Port[]) => void; onRemove: (portId: string) => void;
}) {
  return (
    <div className="field">
      <div className="field-head">
        <span>{title}</span>
        <button className="link" onClick={() => onChange([...ports, { id: uid("p"), name: `พอร์ต ${ports.length + 1}`, ...(showRequired ? { required: true } : {}) }])}>+ เพิ่ม</button>
      </div>
      {ports.length === 0 && <div className="muted small">ยังไม่มีพอร์ต</div>}
      {ports.map((p, i) => (
        <Fragment key={p.id}>
        <div className="port-row">
          <input value={p.name} onChange={(e) => onChange(ports.map((q, j) => j === i ? { ...q, name: e.target.value } : q))} />
          <PortFormat value={p.format} onChange={(format) => onChange(ports.map((q, j) => j === i ? { ...q, format } : q))} />
          {showRequired && (
            <label className="small" title="ต้องมีของเข้าพอร์ตนี้ก่อน (ใช้กับโหมดรอครบ)">
              <input type="checkbox" checked={p.required !== false}
                onChange={(e) => onChange(ports.map((q, j) => j === i ? { ...q, required: e.target.checked } : q))} /> บังคับ
            </label>
          )}
          <button className="icon-btn" title="ลบพอร์ตนี้และท่อที่ต่ออยู่" onClick={() => onRemove(p.id)}>✕</button>
        </div>
        {showWhen && (ports.length >= 2 || p.when) && (
          <input className="port-when" value={p.when ?? ""} maxLength={PORT_WHEN_MAX} placeholder="ส่งเมื่อ… เช่น ข่าวการเมือง สภา เลือกตั้ง"
            title="AI ของกล่องนี้อ่านข้อความนี้คู่กับชื่อกล่องที่ท่อนี้ไปถึง แล้วเลือกเองว่างานแต่ละชิ้นส่งทางไหน · ลบให้ว่าง = เลือกจากชื่อช่องอย่างเดียว"
            onChange={(e) => onChange(ports.map((q, j) => j === i ? { ...q, when: e.target.value || undefined } : q))} />
        )}
        </Fragment>
      ))}
    </div>
  );
}

const FILTER_OP_WORDS: Record<string, string> = {
  contains: "มีคำว่า", exists: "มีค่านี้", newer: "อายุไม่เกิน (วัน)", older: "เก่ากว่า (วัน)",
};

function GateInspector({ id, d, set, actions, onRemovePort, onDelete }: {
  id: string; d: GateData; set: (patch: Partial<GateData>) => void; actions: GateActions;
  onRemovePort: (pid: string) => void; onDelete: () => void;
}) {
  const info = GATE_INFO[gateKey(d)];
  const c = d.config;
  const cfg = (patch: Partial<GateConfig>) => set({ config: { ...c, ...patch } });
  /** Timer weekdays; an empty list or all 7 days is stored as "no days" = every day. */
  const setDays = (days: number[]) => {
    const { days: _old, ...rest } = c;
    set({ config: days.length && days.length < 7 ? { ...rest, days } : rest });
  };
  const many = d.gtype === "or" || d.gtype === "and" || d.gtype === "xor";
  return (
    <div className="inspector">
      <h3>เกต · {info?.name}</h3>
      {/* 📝 วางคำตอบ: its button first, above the name and help (owner 3 Dec 2026: "มันอยู่ข้างล่าง ฉันขี้เกียจเลื่อนสกอเม้าท์") */}
      {d.gtype === "paste" && c.mode !== "prompt" && <PasteAnswerField flow={actions.flowName} gate={id} label={d.label} />}
      {d.gtype === "not" ? (
        <div className="not-ready">ยังทำไม่เสร็จ<br />หา use case ใช้งานไม่ได้ เลยยังไม่ทำ
          <small>วางบนผังเพื่อลองไอเดียได้ แต่ถ้าต่อท่อเข้า NOT ผังจะยังรันไม่ได้</small></div>
      ) : <p className="muted small">{info?.hint}</p>}
      <div className="field"><label>ชื่อบนผัง</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>
      <DetailField value={d.detail} onChange={(detail) => set({ detail })} />

      {d.gtype === "and" && (
        <div className="field"><label>แบบรอ</label>
          <select value={c.mode ?? "pair"} onChange={(e) => cfg({ mode: e.target.value as "pair" | "all" })}>
            <option value="pair">คู่: ทุกขามาขาละ 1 ชิ้นของข่าวเดียวกัน</option>
            <option value="all">ครบทุกชิ้น: รอจนต้นทางเงียบ แล้วรวมทุกชิ้น</option>
          </select></div>
      )}

      {many && (() => {
        // AND: each leg has its own way out with the same name (phase 7, owner 10 Nov 2026); kept in step here
        const split = d.gtype === "and" && !andOneOut(d);
        const legs = (inputs: GateData["inputs"]) => set(split ? { inputs, outputs: andOutputs(inputs) } : { inputs });
        return (
          <div className="field">
            <div className="field-head"><span>{split ? `ขาเข้า → ขาออก (${d.inputs.length})` : `ขาเข้า (${d.inputs.length})`}</span>
              <button className="link" onClick={() => legs([...d.inputs, { id: uid("in"), name: String(d.inputs.length + 1) }])}>+ เพิ่มขา</button></div>
            {d.inputs.map((pt) => (
              <div key={pt.id} className="port-row">
                <input value={pt.name} onChange={(e) => legs(d.inputs.map((q) => q.id === pt.id ? { ...q, name: e.target.value } : q))} />
                <button className="icon-btn" disabled={d.inputs.length <= 2} title="ลบขานี้ (ต้องเหลืออย่างน้อย 2)"
                  onClick={() => { onRemovePort(pt.id); if (split) onRemovePort(`o_${pt.id}`); }}>✕</button>
              </div>
            ))}
            {split && <div className="muted small">ของที่เข้าขาไหน ออกขาที่ชื่อเดียวกัน · ต่อขาออกแต่ละขาเข้าช่องของกล่องถัดไปได้ตรงช่อง (เช่น ข้อความ → ข้อความ, รูป → รูป) ครบแล้วกล่องได้ทุกชิ้นในงานเดียวกัน</div>}
            {d.gtype === "and" && !split && (
              <div className="and-old small">
                เกตนี้มีขาออกเดียว (แบบเดิม) · ทุกชิ้นออกทาง "ออก" เข้ากล่องถัดไปช่องเดียว แยกเป็นโฟลเดอร์ตามชื่อขา
                <button className="small" onClick={() => { onRemovePort("out"); set({ outputs: andOutputs(d.inputs) }); }}
                  title="ท่อที่ต่อจาก 'ออก' จะถูกลบ ต้องต่อขาออกใหม่">แยกขาออกตามขาเข้า</button>
              </div>
            )}
          </div>
        );
      })()}

      {d.gtype === "delay" && (
        <div className="field"><label>หน่วงไว้กี่นาที (นับถอยหลังทีละชิ้น)</label>
          <NumInput min={1} value={Math.max(1, Math.round((c.seconds ?? 60) / 60))} onChange={(n) => cfg({ seconds: n * 60 })} />
          <div className="muted small">แต่ละชิ้นเริ่มนับเมื่อมาถึง ครบเวลาแล้วค่อยส่งต่อ</div></div>
      )}

      {d.gtype === "timeout" && (
        <div className="field"><label>รอได้นานกี่นาที</label>
          <NumInput min={1} value={Math.round((c.seconds ?? 60) / 60)} onChange={(n) => cfg({ seconds: n * 60 })} />
          <div className="muted small">ต่อขา "เริ่มนับ" จากจุดที่เริ่มรอ และขา "มาแล้ว" จากสิ่งที่รอ ถ้าไม่มาในเวลา จะส่งของจากขาเริ่มนับออกทาง "เกินเวลา"</div></div>
      )}

      {d.gtype === "buffer" && (
        <>
          <div className="field"><label>สะสมให้ครบกี่ชิ้นแล้วปล่อย</label>
            <NumInput min={1} value={c.size ?? 10} onChange={(n) => cfg({ size: n })} /></div>
          <div className="field"><label>สะสมข้ามรอบรันไหม</label>
            <select value={c.scope ?? "run"} onChange={(e) => cfg({ scope: e.target.value as "run" | "flow" })}>
              <option value="run">เฉพาะในรอบรันเดียวกัน</option>
              <option value="flow">ข้ามรอบได้ (สะสมต่อจากรอบก่อน)</option>
            </select>
            <div className="muted small">ไม่ปล่อยเองเมื่อหมดเวลา ถ้าต้องการ "ครบ N หรือถึงเวลา" ให้ต่อนาฬิกาเข้าขา "สั่งปล่อย"</div></div>
        </>
      )}

      {d.gtype === "filter" && (
        <div className="field"><label>เงื่อนไข</label>
          <div className="filter-row">
            <input placeholder="ชื่อค่า เช่น คะแนน" value={c.field ?? ""} onChange={(e) => cfg({ field: e.target.value })} />
            <select value={c.op ?? ">="} onChange={(e) => {
              const op = e.target.value as GateConfig["op"];
              const age = op === "newer" || op === "older";
              cfg({ op, ...(age && typeof c.value !== "number" ? { value: 7 } : {}) });
            }}>
              {["=", "!=", ">", ">=", "<", "<=", "contains", "exists", "newer", "older"].map((o) => (
                <option key={o} value={o}>{FILTER_OP_WORDS[o] ?? o}</option>))}
            </select>
            {c.op === "newer" || c.op === "older" ? (
              <span className="mem-pct"><NumInput min={0} float value={typeof c.value === "number" ? c.value : 7}
                onChange={(n) => cfg({ value: n })} />วัน</span>
            ) : c.op !== "exists" && <input placeholder="ค่า" value={String(c.value ?? "")}
              onChange={(e) => cfg({ value: e.target.value !== "" && !isNaN(Number(e.target.value)) ? Number(e.target.value) : e.target.value })} />}
          </div>
          <div className="muted small">กล่องก่อนหน้าแนบค่าได้ด้วยไฟล์คู่ <code>ชื่อไฟล์.values.json</code> เช่น {"{\"คะแนน\": 8}"} · ถ้าไม่ได้แนบ ดูจากช่องในไฟล์ <code>.json</code> ของชิ้นนั้นด้วย</div>
          {(c.op === "newer" || c.op === "older") && (
            <div className="muted small if-age-help">
              <b>เช็กอายุข่าว:</b> {c.op === "newer" ? `ข่าวที่ลงไม่เกิน ${c.value ?? 7} วันไปขา "จริง"` : `ข่าวที่เก่ากว่า ${c.value ?? 7} วันไปขา "จริง"`} นับจากตอนที่ของมาถึงเกต
              <br />อ่านวันที่ได้หลายแบบ: <code>2026-11-10</code> · <code>2026-11-10T08:30:00Z</code> · <code>10/11/2569</code> (วันก่อนเดือน ปี พ.ศ. หรือ ค.ศ.) · <code>10 พ.ย. 2569</code> · <code>10 พฤศจิกายน 2569</code> · <code>Nov 10, 2026</code> · <code>Mon, 10 Nov 2026 08:30:00 GMT</code> (RSS)
              <br /><b>⚠ ข้อจำกัด:</b> อ่านคำอย่าง "เมื่อวาน" หรือ "2 ชั่วโมงที่แล้ว" ไม่ได้ · วันที่ที่อ่านไม่ออกหรือไม่มีค่านี้ ไปขา "ไม่จริง" · <code>10/11</code> อ่านเป็นวันที่ 10 เดือน 11 เสมอ (ไม่ใช่แบบอเมริกัน) · วันที่ไม่มีเวลาโซน ถือเป็นเวลาไทย
            </div>
          )}</div>
      )}

      {d.gtype === "switch" && (() => {
        // phase 7 item 242: the ways are the gate's outputs, each named after the value it takes; "other" stays last
        const ways = d.outputs.filter((o) => o.id !== "other");
        const other = d.outputs.find((o) => o.id === "other") ?? { id: "other", name: SWITCH_OTHER };
        const setWays = (next: typeof ways) => set({ outputs: [...next, other] });
        const names = ways.map((w) => w.name.trim());
        return (
          <>
            <div className="field"><label>ดูป้ายชื่อ</label>
              <input placeholder="ชื่อช่อง เช่น โต๊ะ" value={c.field ?? ""} onChange={(e) => cfg({ field: e.target.value })} />
              <div className="muted small">ค่าที่ส่งมากับชิ้นงาน หรือช่องชื่อนี้ในไฟล์ <code>.json</code> ใดก็ได้ของชิ้นนั้น เช่น <code>{"{\"โต๊ะ\": \"ค่าเงิน\"}"}</code> (ดูทุกไฟล์ .json ไม่ใช่แค่ไฟล์แรก)</div></div>
            <div className="field">
              <div className="field-head"><span>ทาง ({ways.length}) · ชื่อทาง = ค่าในป้าย</span>
                <button className="link" onClick={() => setWays([...ways, { id: uid("w"), name: `ทาง ${ways.length + 1}` }])}>+ เพิ่มทาง</button></div>
              {ways.map((w, i) => (
                <Fragment key={w.id}>
                  <div className="port-row">
                    <input value={w.name} onChange={(e) => setWays(ways.map((q) => q.id === w.id ? { ...q, name: e.target.value } : q))}
                      className={!names[i] || names.indexOf(names[i]) !== i ? "bad" : undefined} />
                    <button className="icon-btn" disabled={ways.length <= 1} title="ลบทางนี้ (ท่อที่ต่ออยู่ถูกลบด้วย · ต้องเหลืออย่างน้อย 1 ทาง)"
                      onClick={() => onRemovePort(w.id)}>✕</button>
                  </div>
                  {/* phase 7 item 244: the AI of the box before this gate reads every way with its "ส่งเมื่อ…" */}
                  <input className="port-when" value={w.when ?? ""} maxLength={PORT_WHEN_MAX} placeholder="ส่งเมื่อ… เช่น ข่าวค่าเงิน Forex"
                    title="AI ของกล่องที่ส่งงานเข้าเกตนี้อ่านชื่อทางกับข้อความนี้ทุกทาง แล้วเลือกเองว่างานแต่ละชิ้นไปทางไหน · ลบให้ว่าง = เลือกจากชื่อทางอย่างเดียว"
                    onChange={(e) => setWays(ways.map((q) => q.id === w.id ? { ...q, when: e.target.value || undefined } : q))} />
                </Fragment>
              ))}
              <div className="port-row"><input value={other.name} disabled title="ขานี้มีเสมอ ลบหรือเปลี่ยนชื่อไม่ได้" /></div>
              <div className="muted small">ป้ายตรงชื่อทางไหน ไปทางนั้น (ไม่สนช่องว่างหน้าหลัง · ตัวเลขเขียนเป็นเลขได้) · ไม่มีป้าย ค่าไม่ตรงทางไหน หรือมีป้ายหลายใบที่ค่าขัดกัน ไปขา "{other.name}" · ต่อขานี้เข้า 📥 พักงาน งานจะไม่หายเงียบ</div>
            </div>
          </>
        );
      })()}

      {d.gtype === "valve" && (
        <div className="field">{!TEAM && <><label>สถานะตอนนี้</label>
          <div className="row-btns">
            <span className={`light-text ${actions.valveOpen(id) ? "on" : "off"}`}>{actions.valveOpen(id) ? "● เปิดอยู่" : "● ปิดอยู่"}</span>
            <button onClick={() => actions.setValve(id, !actions.valveOpen(id))}>{actions.valveOpen(id) ? "ปิดวาล์ว" : "เปิดวาล์ว"}</button>
          </div></>}
          <label className="small" style={{ marginTop: 8, display: "block" }}>
            <input type="checkbox" style={{ width: "auto" }} checked={c.open !== false} onChange={(e) => cfg({ open: e.target.checked })} /> ค่าเริ่มต้นเมื่อยังไม่เคยสั่ง: เปิด
          </label>
          {/* owner 11 Nov 2026: "นายควรเขียนใส่คำอธิบายการใช้วาว ด้วย จะได้ไม่มีคนถามแบบฉันอีก" */}
          <div className="how-box small">
            <b>วิธีใช้วาล์ว</b>
            <ul>
              <li><b>เปิด</b> = ของไหลผ่านไปตามท่อ</li>
              <li><b>ปิด</b> = ของไม่ไหลเส้นนี้เลย เหมือนถอดสายออกชั่วคราว · ไม่มีของมากองที่วาล์ว · ท่อเข้าและท่อออกของวาล์วจางลง ให้รู้ว่าเส้นนี้ปิด</li>
              <li>ถ้าวาล์วที่ปิดเป็น <b>ทางเดียว</b> ที่กล่องก่อนหน้าส่งของต่อได้ ของที่ทำเสร็จจะคาอยู่ที่กล่องนั้น (ไม่หาย) · เปิดวาล์วแล้ว ของไม่ไหลเอง กด ▶ ที่กล่องหลังวาล์วเพื่อให้ทำ</li>
              <li>อยากให้ของ <b>กองเก็บไว้</b> ใช้ทีหลัง ใช้ 📥 กล่องเก็บของ แทน</li>
              <li><b>ขาออกเดียวต่อหลายท่อ</b> = ของถูกถ่ายสำเนาไปทุกท่อพร้อมกัน (1 ชิ้นกลายเป็นหลายชิ้น ทำงานแยกกัน ไม่รอกัน)</li>
            </ul>
            <b>ตัวอย่าง:</b> ขาออก "ส่งต่อ" ต่อวาล์ว 2 ตัว ตัวหนึ่งไปกรุ๊ปเขียนข่าว อีกตัวไปส่งโรงงานอื่น
            <ul>
              <li>เปิดทั้งคู่ = ส่งทั้งสองที่</li>
              <li>เปิดตัวเดียว = ส่งเฉพาะทางที่เปิด</li>
              <li>อยากให้ไปทางเดียว ต้องปิดอีกทางเอง ระบบไม่เลือกทางให้</li>
            </ul>
          </div></div>
      )}

      {d.gtype === "clock" && (
        <div className="field"><label>ตั้งเวลา</label>
          <select value={c.every_minutes ? "every" : "daily"}
            onChange={(e) => set({ config: { ...(e.target.value === "every" ? { every_minutes: 60 } : { daily: "06:00" }),
                                               ...(c.days ? { days: c.days } : {}) } })}>
            <option value="daily">ตามเวลา…</option>
            <option value="every">ทุก N นาที</option>
          </select>
          {c.every_minutes
            ? <NumInput min={1} value={c.every_minutes} onChange={(n) => cfg({ every_minutes: n })} />
            : <input type="time" value={c.daily ?? "06:00"} onChange={(e) => cfg({ daily: e.target.value })} />}
          <label style={{ marginTop: 10 }}>วันที่ทำงาน · {daysText(c.days)}</label>
          <div className="day-row">
            {DAY_NAMES.map((n, i) => {
              const on = !c.days?.length || c.days.includes(i);
              const all = c.days?.length ? c.days : [0, 1, 2, 3, 4, 5, 6];
              const next = on ? all.filter((x) => x !== i) : [...all, i].sort((a, b) => a - b);
              return (
                <button key={i} className={`day${on ? " on" : ""}`} disabled={on && all.length === 1}
                  title={on && all.length === 1 ? "ต้องเหลืออย่างน้อย 1 วัน" : undefined}
                  onClick={() => setDays(next)}>{n}</button>
              );
            })}
          </div>
          <div className="row-btns">
            <button onClick={() => setDays([])}>ทุกวัน</button>
            <button onClick={() => setDays([0, 1, 2, 3, 4])}>จ–ศ</button>
          </div>
          {TEAM ? <div className="muted small">การเปิดใช้งานตามเวลาทำบน ANVIL ของหัวหน้า</div> : <><div className="row-btns">
            <button onClick={() => actions.fireClock(id)}>ทดสอบเดี๋ยวนี้</button>
            <button className={actions.schedule?.active ? "danger" : "primary"} onClick={() => actions.setSchedule(!actions.schedule?.active)}>
              {actions.schedule?.active ? "หยุดทำงานตามเวลา" : "เปิดใช้งานตามเวลา"}</button>
          </div>
          <div className="muted small">
            {actions.schedule?.active
              ? <>ทำงานตามเวลาอยู่ · ครั้งถัดไป {actions.schedule.next[id] ? new Date(actions.schedule.next[id]).toLocaleString("th-TH") : "—"}</>
              : "ยังไม่ทำงานตามเวลา กด 'เปิดใช้งานตามเวลา' แล้ว Server จะเริ่มรอบให้เองตามที่ตั้ง (ใช้ผังที่บันทึกล่าสุด)"}
          </div></>}</div>
      )}

      {d.gtype === "send" && <SendFields c={c} cfg={cfg} actions={actions} />}
      {d.gtype === "receive" && <ReceiveFields id={id} c={c} cfg={cfg} actions={actions} />}
      {d.gtype === "memory" && <MemoryFields c={c} cfg={cfg} />}
      {d.gtype === "claim" && <ClaimFields c={c} cfg={cfg} />}
      {d.gtype === "store" && c.mode !== "cabinet" && <StoreFields id={id} c={c} cfg={cfg} actions={actions} />}
      {d.gtype === "store" && c.mode === "cabinet" && <CabinetFields id={id} c={c} cfg={cfg} actions={actions} />}
      {d.gtype === "backup" && <BackupFields id={id} c={c} cfg={cfg} actions={actions} />}
      {d.gtype === "paste" && c.mode === "prompt" && <PromptGateField text={c.text ?? ""} setText={(text) => cfg({ text })}
        examples={c.examples ?? []} setExamples={(examples) => cfg({ examples: examples.length ? examples : undefined })} />}
      {(d.gtype === "valve" || d.gtype === "or" || d.gtype === "xor") && actions.makeStore && !(actions.outWired?.(id) ?? true) && (
        <div className="field">
          <label>เกตนี้อยู่ปลายผัง</label>
          <div className="muted small">ของที่ไหลมาถึงตอนนี้คาไว้ที่เกตนี้ {sitting(actions.stock?.[id]).toLocaleString()} ชิ้น ·
            เปลี่ยนเป็น <b>📥 กล่องเก็บของ</b> ได้ ของเดิมยังอยู่ ท่อที่เข้ามาทุกเส้นย้ายเข้าขาเดียว แล้วใช้ ▶ ปล่อยออก ได้ภายหลัง</div>
          <div className="row-btns"><button onClick={() => actions.makeStore!(id)}>📥 เปลี่ยนเป็นกล่องเก็บของ</button></div>
        </div>
      )}

      <button className="danger" onClick={onDelete}>ลบเกต</button>
    </div>
  );
}

const ATTACH_OPTIONS: [Executor["type"], string][] = [
  ["none", "ยังไม่ได้เลือก"],
  ["agent", "Agent · AGENTS.md"],
  ["python", "Python · สคริปต์ .py (ไม่ใช้ AI)"],
  ["agent-python", "Agent + Python · Agent คุมสคริปต์เอง"],
  ["docs", "📄 คลังเอกสาร · โหลดเอกสารที่แฟ้มขอ (ไม่ใช้ AI)"],
  ["docs-watch", "📄 เฝ้าแหล่งแล้วเทียบฉบับ · บอกว่าอะไรเปลี่ยน (ไม่ใช้ AI)"],
  ["comments-open", "💬 เปิดคำขอ · ลงคิวคำขอคำชี้แจง (ไม่ใช้ AI)"],
  ["comments-collect", "💬 รวมคำตอบ · เติมผลคำชี้แจงลงแฟ้ม (ไม่ใช้ AI)"],
  ["api", "🔌 ส่ง API · โจทย์ทีม + ของที่รับ ส่งให้ AI เจ้าอื่น (ใช้เงินจริง)"],
  ["combine", "📋 รวมโจทย์ · โจทย์ทีม + ของที่รับ เป็นไฟล์ zip ให้คนเอาไปวางใน ChatGPT เอง"],
];
const OLD_KINDS: Partial<Record<Executor["type"], string>> = {
  passthrough: "ส่งผ่าน (แบบเดิม ใช้ทดสอบท่อ)", script: "คำสั่งแบบข้อความ (แบบเดิม)", "llm-cli": "AI คำสั่งงาน (แบบเดิม)",
};

function download(name: string, text: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown;charset=utf-8" }));
  a.download = name; a.click();
  URL.revokeObjectURL(a.href);
}

/** A button that only reads (opens the panel, downloads a file). It is an <a>, so it still works inside a
 *  <fieldset disabled>: the team web's 👁 view-only link and a box someone else is editing put the whole Inspector
 *  in one (owner 17 Nov 2026: "อยากให้มันกดดูได้ กดดาวโหลด agent.md ได้ แค่ห้ามเปลี่ยนเซท"). Never for a change. */
function ReadButton({ className, title, off, onClick, children }: {
  className?: string; title?: string; off?: boolean; onClick: () => void; children: ReactNode;
}) {
  const go = () => { if (!off) onClick(); };
  return (
    <a role="button" tabIndex={off ? -1 : 0} aria-disabled={off || undefined} title={title}
      className={`read-btn${className ? ` ${className}` : ""}${off ? " off" : ""}`}
      onClick={(e) => { e.preventDefault(); go(); }}
      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } }}>{children}</a>
  );
}

/** The Agent loaded in a box (the bullet in the gun, phase 3 section 10). */
function AgentSlot({ boxId, agentRef, library }: { boxId: string; agentRef: { id: string; name: string }; library: AgentLibrary }) {
  const a = library.lib?.find((x) => x.id === agentRef.id);
  const kind = a && isKind(a.kind) ? a.kind : "agent";
  const used = library.boxesOf.get(agentRef.id)?.length ?? 0;
  return (
    <div className="field agent-slot">
      <div className="field-head">
        <span>{KIND_ICON[kind]} Agent ในกล่องนี้</span>
        <button className="link" onClick={() => library.detach(boxId)} title="เอาออกจากกล่อง Agent กลับเข้าคลัง (+1)">เอาออก (คืนเข้าคลัง)</button>
      </div>
      <input value={a?.name ?? agentRef.name} disabled={!a} onChange={(e) => a && library.update(a.id, { name: e.target.value })}
        title="ชื่อ Agent (เปลี่ยนแล้วเปลี่ยนทุกกล่องที่ใช้)" />
      {a ? (
        <div className="muted small">
          {a.category || NO_CATEGORY} · เหลือในคลัง {library.remaining(a)}/{a.total} ตัว · ใช้อยู่ {used} กล่อง
          · <b>แก้ค่าด้านล่าง = แก้ Agent ตัวนี้ ทุกกล่องที่ใช้เปลี่ยนตาม</b> · อยากได้ตัวที่ต่างออกไป กด ⋯ → ทำสำเนา ในคลัง
        </div>
      ) : <div className="muted small">กำลังโหลดคลัง…</div>}
    </div>
  );
}

/** A box without an Agent (a gun without a bullet): it still passes pieces through, with a big warning. */
function EmptySlot({ boxId, label, library, onPick }: { boxId: string; label: string; library?: AgentLibrary; onPick?: (boxId: string) => void }) {
  const make = async (kind: Kind) => {
    const a = await library?.create(kind, label || KIND_LABEL[kind]);
    if (a) library?.attach(boxId, a.id);
  };
  return (
    <div className="field empty-slot">
      <div className="empty-slot-title">⚠ กล่องนี้ยังไม่มี Agent</div>
      <div className="small">ตอนรันจะส่งของผ่านไปเฉยๆ · <b>เลือกจากคลังของโรงงานนี้</b> (หรือลาก Agent จากคลังมาวางที่กล่อง) หรือสร้างใหม่ใส่กล่องนี้เลย:</div>
      {onPick && <div className="row-btns"><button className="primary" onClick={() => onPick(boxId)}>📚 เลือกจากคลัง</button></div>}
      {library && (
        <div className="row-btns">
          {KINDS.map((k) => <button key={k} onClick={() => make(k)}>{KIND_ICON[k]} {KIND_LABEL[k]}</button>)}
        </div>
      )}
    </div>
  );
}

/** "แผงควบคุม" (phase 4): make or open the box's control panel. The panel itself opens full screen. */
/** 🔒 ล็อกโมเดลที่กล่อง (phase 7 item 260, owner 4 Dec 2026: "ถ้าติ๊กเลือกไว้กล่องนี้จะใช้โมเดลตามที่ตั้งค่าไว้ในกล่อง จะไม่ใช้
 *  ค่าที่ตั้งไว้ในรัน"): ticked = Luna high to start with, then the run dialog's three drop-downs · Claude on the owner's
 *  screen is greyed out as in the run dialog (the Server refuses such a run: queue.check_locks) */
function LockField({ lock, onChange }: { lock: AiLock | undefined; onChange: (l: AiLock | undefined) => void }) {
  return (
    <div className="field">
      <label>
        <input type="checkbox" style={{ width: "auto" }} checked={!!lock}
          onChange={(e) => onChange(e.target.checked ? { provider: "codex", model: "gpt-6-luna", effort: DEFAULT_EFFORT } : undefined)} />
        {" "}🔒 ล็อกโมเดลที่กล่องนี้
      </label>
      {lock ? <LockPick lock={lock} onChange={onChange} />
        : <div className="muted small">ไม่ติ๊ก = ใช้ AI ที่เลือกในหน้ารัน</div>}
      <details className="how-box small">
        <summary><b>📖 กล่องนี้ใช้ AI ตัวไหน</b></summary>
        <ul>
          <li><b>ติ๊ก 🔒:</b> กล่องนี้ใช้ AI ที่ตั้งตรงนี้ทุกรอบ ไม่ว่าคนกดรันจะเลือกอะไร</li>
          <li><b>ไม่ติ๊ก:</b> ใช้ AI ที่เลือกในหน้ารัน · หน้ารันไม่ได้เลือก = Luna high</li>
          <li><b>ตัวอย่าง:</b> หน้ารันเลือก Luna high · กล่องตรวจติ๊กล็อก Terra high → กล่องตรวจใช้ Terra กล่องอื่นทั้งหมดใช้ Luna</li>
          <li>ค่าโมเดลเก่าที่เคยตั้งในไฟล์ของกล่องไม่มีผลแล้ว ใช้แค่ช่องนี้</li>
          {!TEAM && <li>ล็อกเป็น Claude แล้วกดรันจากหน้าจอนี้ไม่ได้ เหมือนในหน้ารัน</li>}
        </ul>
      </details>
    </div>
  );
}

function LockPick({ lock, onChange }: { lock: AiLock; onChange: (l: AiLock) => void }) {
  const pick = useLockPick(lock, onChange);
  return <>
    <AiSelects pick={pick} claudeLocked={!TEAM} />
    <div className="muted small">{lockLabel(lock, pick.models)} · กล่องนี้ใช้ค่านี้ทุกรอบ ไม่ใช้ค่าที่เลือกในหน้ารัน</div>
  </>;
}

function PanelField({ ex, label, setPanel, lock, requires }: {
  ex: Executor; label: string; setPanel: (p: PanelRef | undefined) => void; lock: string | null; requires: string[];
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const p = ex.panel;
  const main = useMainCount();
  const create = async (doc: PanelDoc, values?: ValuesDoc) => {
    setBusy("กำลังสร้างแผง…"); setErr("");
    try {
      const [controls, vals] = await Promise.all([api.putJson(doc), api.putJson(values ?? emptyValues())]);
      setPanel({ controls, values: vals, count: doc.controls.length, preset: values?.preset ?? null });
      setOpen(true);
    } catch (e) { setErr(`สร้างแผงไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(""); }
  };
  const importFile = async (f: File | undefined) => {
    if (!f) return;
    try {
      const doc = JSON.parse(await f.text());
      if (doc?.schema !== "anvil-panel/1" || !Array.isArray(doc.controls)) { setErr("ไฟล์นี้ไม่ใช่แผงควบคุม (anvil-panel/1)"); return; }
      if (p && !window.confirm(`แทนแผงเดิม (${p.count} ปุ่ม) ด้วยไฟล์ ${f.name}?`)) return;
      await create({ schema: "anvil-panel/1", controls: doc.controls });
    } catch { setErr("อ่านไฟล์ไม่ได้ (ต้องเป็น JSON)"); }
  };
  return (
    <div className="field">
      <div className="field-head">
        <span>🎛 แผงควบคุม{p ? ` (${p.count.toLocaleString()} ปุ่ม${main > 0 ? ` + Main ${main.toLocaleString()}` : ""})`
          : main > 0 ? ` (มีหมวด Main ${main.toLocaleString()} ปุ่ม)` : ""}</span>
        {p && <a className="link-btn" href={`/api/blobs/${p.controls.sha256}`} download="แผงควบคุม.json" title="ดาวน์โหลดรายการปุ่ม">ดาวน์โหลด</a>}
      </div>
      {p ? (
        <>
          <div className="row-btns">
            <ReadButton className="primary" onClick={() => setOpen(true)}
              title={lock ? `เปิดดูได้ ปรับไม่ได้ · ${lock}` : undefined}>{lock ? "เปิดดูแผงควบคุม" : "เปิดแผงควบคุม"}</ReadButton>
            <label className="link-btn">นำเข้าไฟล์แผง<input type="file" accept=".json" hidden onChange={(e) => { importFile(e.target.files?.[0]); e.target.value = ""; }} /></label>
            <button className="link danger" onClick={() => { if (window.confirm("เอาแผงควบคุมออกจากกล่องนี้? Agent จะได้ AGENTS.md ต้นฉบับ")) setPanel(undefined); }}>เอาแผงออก</button>
          </div>
          <div className="muted small">ปรับปุ่มแล้วได้ AGENTS.md ที่ใช้จริงฉบับใหม่ ต้นฉบับด้านบนไม่ถูกแก้ · ปรับได้เฉพาะตอนผังนี้ไม่ได้รัน</div>
        </>
      ) : (
        <>
          <div className="muted small">ยังไม่มีแผง · แผงให้ปรับพฤติกรรมของ Agent ด้วยปุ่ม (ปิด/เปิด น้อย/มาก สุ่ม ฯลฯ) โดยไม่ต้องแก้ AGENTS.md เอง
            {" · สร้างแผงแล้วกด 🤖 ให้ AI วิเคราะห์ ให้ AI อ่าน AGENTS.md แล้วสร้างปุ่มให้"}{TEAM ? " (ทำบนเครื่องรับงานของคุณ ใช้โควตา Codex ของคุณ)" : ""}</div>
          <div className="row-btns">
            <button onClick={() => create(emptyPanel())} disabled={!!busy}>สร้างแผงเปล่า</button>
            <label className="link-btn">นำเข้าไฟล์แผง (.json)<input type="file" accept=".json" hidden onChange={(e) => { importFile(e.target.files?.[0]); e.target.value = ""; }} /></label>
          </div>
        </>
      )}
      {busy && <div className="muted small">{busy}</div>}
      {err && <div className="form-error">{err}</div>}
      {open && p && (
        <TuneScreen label={label} agentsMd={ex.agents_md ?? ""} panel={p} locked={!!lock} lockReason={lock ?? ""}
          onSaved={(ref) => setPanel(ref)} onClose={() => setOpen(false)} executor={ex} requires={requires} />
      )}
    </div>
  );
}

/** "ไฟล์ตัวอย่าง" of a box: md / txt / pdf / jpg / png files the agent gets in ตัวอย่าง/ on every job. */
function ExamplesField({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const list = ex.examples ?? [];
  const codex = (ex.provider ?? "codex") === "codex";
  // the same warning as the flow check's EXAMPLES_CUT (phase 8 item 271): the form mode puts them whole in the prompt
  const words = exampleText(list);
  const cut = ex.answer !== "form" && words > EXAMPLES_READ;
  return (
    <ExampleFiles list={list} setList={(examples) => setEx({ examples })}
      empty="ยังไม่มี · แนบตัวอย่างงานที่ดีให้ Agent ดูเป็นแบบได้ (md, txt, pdf, jpg, png)"
      many="ตัวอย่างเยอะ ทุกไฟล์ถูกส่งให้ Agent ทุกงาน ยิ่งเยอะยิ่งช้าและเปลืองโควตา แนะนำ 2–5 ไฟล์แบบสั้น"
      warn={cut && <>⚠ ตัวอย่างรวม {sizeText(words)} เกิน {sizeText(EXAMPLES_READ)} AI อาจอ่านไม่ครบ (ถ้าเปิดรวดเดียวจะเห็นราว{" "}
        {Math.floor((100 * EXAMPLES_READ) / words)}% · ยิ่งเกินมาก ยิ่งเห็นน้อยลง) · ถ้าอยากให้อ่านครบ ใช้โหมด 🧠 AI คิดอย่างเดียว
        หรือลดไฟล์ตัวอย่างลง</>}>
      อยู่ในโฟลเดอร์ <code>ตัวอย่าง/</code> อ่านอย่างเดียว · อ้างใน AGENTS.md ได้ เช่น "ดูรูปแบบจาก <code>ตัวอย่าง/{list[0]?.name ?? "ข่าวดี-01.md"}</code>"
      · PDF: Server อ่านข้อความออกมาให้ · รูป: {codex ? "แนบไปกับคำสั่งงานของ Codex" : "Claude เปิดดูเอง"}{" "}
      · กด "ใช้ผลนี้เป็นตัวอย่าง" ในหน้าผลลัพธ์ได้ · แนะนำ 2–5 ไฟล์แบบสั้น
    </ExampleFiles>
  );
}

const EXTRA_TEXT: Record<Extra, [string, string]> = {
  image: ["🎨 สร้างภาพ", "AI สร้างรูปเองได้ เช่น ภาพประกอบบทความ (รูปต้องบันทึกลง out/ ตามกติกาข้อ 8)\nClaude สร้างภาพไม่ได้"],
  plugins: ["🧩 ปลั๊กอินและ MCP ของเครื่อง",
    "ที่ติดตั้งไว้ในแอป Codex ของเครื่องที่รับงาน เช่น PDF · Word · Excel · สไลด์ · เบราว์เซอร์ · Google Drive · ควบคุมคอม\n"
    + "Codex เปิดได้ทั้งชุดเท่านั้น เลือกทีละตัวไม่ได้ · เปิดลิงก์ PDF บนเว็บใช้การค้นเว็บ (สวิตช์ออกเน็ต) ไม่ต้องติ๊กช่องนี้"],
  subagents: ["👥 แตกงานให้ AI ตัวย่อย", "AI เปิด AI ตัวช่วยมาทำงานย่อยพร้อมกันได้ (กิน token เพิ่ม)"],
};

/** "เครื่องมือเสริมของ AI" (phase 7 item 73, owner 13 Nov 2026: "ถ้าเราเลือกเครื่องมือเองได้ มันน่าจะไวขึ้นนะ"): every job
 *  used to carry all the extras of the machine's Codex; only the ticked ones go now */
function ExtrasField({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const cur = ex.extras ?? EXTRAS;
  const flip = (e: Extra, on: boolean) => setEx({ extras: EXTRAS.filter((x) => (x === e ? on : cur.includes(x))) });
  return (
    <div className="field">
      <label>🧰 เครื่องมือเสริมของ AI</label>
      {EXTRAS.map((e) => (
        <label key={e} className="check" title={EXTRA_TEXT[e][1]}>
          <input type="checkbox" checked={cur.includes(e)} onChange={(v) => flip(e, v.target.checked)} />
          {EXTRA_TEXT[e][0]} <span className="muted small">เฉพาะ Codex</span>
        </label>
      ))}
      <div className="muted small">ได้เสมอ: รันคำสั่งในโฟลเดอร์งาน · ดูรูป · ค้นเว็บ (เมื่อเปิดออกเน็ต) · ติ๊กเฉพาะที่งานใช้ งานจะเบาและเร็วขึ้น
        {ex.extras === undefined && <> · <b>กล่องนี้ทำก่อนมีช่องนี้ จึงยังได้ทุกอย่างของเครื่องแบบเดิม</b></>}</div>
      {cur.length > 0 && <div className="warn-note small">รันด้วย Claude: งานยังทำได้ แต่ไม่มี{cur.map((e) => EXTRA_TEXT[e][0].split(" ").slice(1).join(" ")).join(" · ")}
        {cur.includes("image") && <> · <b>Claude สร้างภาพไม่ได้</b> กล่องที่ต้องได้รูปให้รันด้วย Codex</>}</div>}
    </div>
  );
}

/** The box's AI settings in one fold (phase 7 item 105, owner 17 Nov 2026: "หรือว่าไม่ต้องแยกหมวด??? รวมไปเลยเซทง่ายดี
 *  แค่มีคำเตือนเรื่องภาพก็พอว่า claude มันเจนภาพไม่ได้นะ" · before: "หมวดควรย่อ/ขยายได้นะ จะได้ไม่กินพื้นที่"). One set of
 *  switches for Codex and Claude, the AI is picked in the run dialog; what only Codex has says so. Folded, the head
 *  still says what is ticked; open or folded is remembered in this browser. */
function AiSettings({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const key = "anvil.inspector.ai";
  const [open, setOpen] = useState(() => { try { return localStorage.getItem(key) !== "0"; } catch { return true; } });
  const flip = () => {
    const v = !open;
    setOpen(v);
    try { localStorage.setItem(key, v ? "1" : "0"); } catch { /* private window */ }
  };
  const extras = ex.extras === undefined ? ["เครื่องมือเสริมทุกอย่าง (กล่องเก่า)"] : ex.extras.map((e) => EXTRA_TEXT[e][0].split(" ").slice(1).join(" "));
  const summary = [ex.internet && "ออกเน็ต", ...extras, ex.answer === "form" && "AI คิดอย่างเดียว",
    ex.answer === "form" && ex.links === "anvil" && "ANVIL ใส่ลิงก์"].filter(Boolean).join(" · ");
  return (
    <div className={`field ai-sec${open ? " open" : ""}`}>
      <button className="ai-sec-head" onClick={flip} aria-expanded={open}>
        <span className="ai-sec-caret">{open ? "▾" : "▸"}</span>
        <b>🤖 ตั้งค่า AI</b>
        <span className="muted small">{summary || "ไม่ได้ติ๊กอะไร"}</span>
      </button>
      {open && <div className="ai-sec-body">
        <div className="muted small">ใช้ได้ทั้ง Codex และ Claude (เลือกค่ายตอนกด ▶ รัน) ยกเว้นที่เขียนว่าเฉพาะ Codex</div>
        <div className="field">
          <label className="check" title={"Agent ค้นเว็บและอ่านหน้าเว็บได้ และเขียน _แหล่งที่มา.md บอกทุกลิงก์ที่ใช้\n"
            + "ความเสี่ยง: หน้าเว็บอาจมีข้อความหลอกให้ Agent ทำอย่างอื่น และ Agent อ่านไฟล์บนเครื่อง Worker ได้ (เขียนไม่ได้)\n"
            + "อย่าใส่ข้อมูลลับใน AGENTS.md หรือไฟล์ตัวอย่างของกล่องนี้ · เปิดเฉพาะกล่องที่ต้องใช้ เช่น กล่องหาข่าว"}>
            <input type="checkbox" checked={!!ex.internet} onChange={(e) => setEx({ internet: e.target.checked })} />
            🌐 อนุญาตให้ออกเน็ต
          </label>
        </div>
        <ExtrasField ex={ex} setEx={setEx} />
        <FormField ex={ex} setEx={setEx} />
      </div>}
    </div>
  );
}

/** "📋 ตอบเป็นแบบฟอร์ม" (phase 7 item 80, round 2; owner 14 Nov 2026: "แต่ละกล่องยังทำงาน 5นาที ++ อยู่เลย"): the agent
 *  reads everything from the prompt and answers once, the worker writes the files. Codex and Claude (item 105), boxes
 *  without internet */
function FormField({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const on = ex.answer === "form";
  const form = ex.form ?? {};
  // Codex or Claude, the run picks (phase 7 item 105) · with 🌐 ออกเน็ต the AI may search the web, nothing else (item 183)
  const put = async (key: "schema" | "rules", f: File | undefined) => {
    if (!f) return;
    const ext = key === "schema" ? ".json" : ".py";
    if (!f.name.toLowerCase().endsWith(ext)) { setErr(`ไฟล์ ${key === "schema" ? "แบบฟอร์ม" : "กติกา"} ต้องเป็น ${ext}`); return; }
    setErr("");
    if (key === "schema") {
      try { JSON.parse(await f.text()); } catch { setErr(`${f.name} ไม่ใช่ JSON ที่ถูกต้อง`); return; }
    }
    setBusy("กำลังอัปโหลด…");
    try {
      const ref = await api.upload(f);
      setEx({ form: { ...form, [key]: ref } });
    } catch (e) {
      setErr(`อัปโหลดไม่สำเร็จ: ${(e as Error).message} (Server ต้องเปิดอยู่)`);
    } finally { setBusy(""); }
  };
  const drop = (key: "schema" | "rules") => {
    const next = { ...form };
    delete next[key];
    setEx({ form: next });
  };
  const row = (key: "schema" | "rules", title: string, ext: string) => (
    <div className="script-row">
      <span>{title}:</span>
      {form[key]
        ? <><span className="script-name" title={form[key]!.sha256}>{form[key]!.name}</span>
          <span className="muted small">{sizeText(form[key]!.size)}</span>
          <button className="icon-btn" title="เอาไฟล์นี้ออก" onClick={() => drop(key)}>✕</button></>
        : <span className="muted small">{key === "schema" ? "ยังไม่มี (ต้องมี)" : "ไม่มี (ANVIL เก็บคำตอบเป็นไฟล์เดียว ส่งตามท่อที่ AI เลือก)"}</span>}
      <label className="link-btn">{form[key] ? "เปลี่ยน" : "+ อัปโหลด"} {ext}
        <input type="file" accept={ext} hidden onChange={(e) => { put(key, e.target.files?.[0]); e.target.value = ""; }} /></label>
    </div>
  );
  return (
    <div className="field">
      <label className="check" title={"AI อ่านแฟ้มจากคำสั่งงานแล้วตอบครั้งเดียว ไม่ต้องเปิดไฟล์ รันคำสั่ง หรือเขียนไฟล์เอง\n"
        + "ANVIL ตรวจคำตอบ ทำไฟล์ผลงาน และส่งต่อตามท่อให้ · โมเดลและระดับคิดเหมือนเดิม"}>
        <input type="checkbox" checked={on}
          onChange={(e) => setEx(e.target.checked ? { answer: "form" } : { answer: undefined, links: undefined })} />
        🧠 AI คิดอย่างเดียว
      </label>
      {/* the name is the concept (owner 26 Nov 2026: "แก้ชื่อระบบ เป็น AI คิดอย่างเดียว ตามคอนเซปของมัน แล้วค่อยอธิบายว่า
          มันคือการตอบเป็นแบบฟอร์ม"); executor.answer stays "form" in the flow file */}
      <div className="muted small">คือการให้ AI ตอบเป็นแบบฟอร์ม: ANVIL อ่านแฟ้มใส่ในคำสั่งให้ AI คิดแล้วตอบตามช่องในแบบฟอร์มครั้งเดียว
        จากนั้น ANVIL ตรวจคำตอบ เขียนไฟล์ และส่งต่อตามท่อให้เอง</div>
      <div className="muted small">ได้อะไร: งานเร็วขึ้นมาก (กล่อง 3.4 ที่ทดลอง จากราว 12 นาทีเหลือราว 1 นาที) เพราะ AI อ่านแล้วตอบทีเดียว
        ไม่ต้องเปิดไฟล์หรือรันคำสั่งเอง · ต้องมีไฟล์แบบฟอร์มที่ผู้ออกแบบผังเตรียมให้ · ใช้ได้ทั้ง Codex และ Claude</div>
      {on && <>
        {row("schema", "แบบฟอร์มคำตอบ", ".json")}
        {row("rules", "กติกาของกล่อง", ".py")}
        {busy && <div className="muted small">{busy}</div>}
        {err && <div className="form-error">{err}</div>}
        {ex.internet && <div className="muted small">🌐 เปิดออกเน็ตอยู่: AI ค้นเว็บได้อย่างเดียว ไม่รันคำสั่งและไม่เขียนไฟล์
          (เหมาะกับกล่องค้น · กติกาของกล่องเป็นคนเขียนผลค้นลงแฟ้ม)</div>}
        {/* phase 7 item 268, owner 5 Dec 2026: "ติ๊ก ไม่ให้ ai จด url / anvil จะทำให้ … เหมือนพวกโหมด ai คิดอย่างเดียว" */}
        <label className="check" title={"AI ไม่พิมพ์ลิงก์เองเลย: ลิงก์ในแฟ้มกลายเป็นรหัส [L1] [L2] … หน้าเว็บที่ค้นเจอใช้รหัสของเครื่องมือค้นเว็บ (เช่น turn0search3)\n"
          + "พอ AI ตอบ ANVIL เปลี่ยนรหัสเป็นลิงก์ตัวจริงทุกตัวอักษรก่อนกติกาของกล่องอ่าน · AI พิมพ์ลิงก์เองที่ไม่ตรงกับตัวจริง = ตีกลับให้ตอบใหม่\n"
          + "ออกเน็ต + ติ๊กนี้ ต้องรันด้วย Codex (Claude ไม่มีรหัสหน้าเว็บ) · เครื่องที่ยังไม่อัปเดต ANVIL จะไม่หยิบงานของกล่องนี้"}>
          <input type="checkbox" checked={ex.links === "anvil"}
            onChange={(e) => setEx({ links: e.target.checked ? "anvil" : undefined })} />
          🔗 ไม่ให้ AI พิมพ์ลิงก์ (ANVIL ใส่ลิงก์ให้)
        </label>
        <div className="muted small">ลิงก์ไม่มีวันเพี้ยน เพราะ AI อ้างแค่รหัส ANVIL คัดลิงก์ตัวจริงจากแฟ้มหรือจากเครื่องมือค้นเว็บใส่ให้
          (ทดลอง 5 ธ.ค.: นักเจาะอ้างรหัสถูก 9/9 ไม่พิมพ์ลิงก์เองเลย)</div>
        <div className="muted small">แบบฟอร์มคำตอบ = บอกว่า AI ต้องตอบช่องอะไรบ้าง · กติกาของกล่อง = ตรวจว่าตอบครบ เลือกท่อที่จะส่งต่อ
          และทำไฟล์ผลงาน (ไม่มีก็ได้) · ในโหมดนี้ไม่มีใบยืนยันการอ่าน · ไฟล์ตัวอย่างส่งไปกับคำสั่งให้ AI ดู (PDF ที่เป็นภาพสแกนส่งไม่ได้) · คู่มือ (AGENTS.md) เขียนแค่เรื่องเนื้องาน</div>
      </>}
    </div>
  );
}

/** "🔎 ตัวตรวจหลังงาน" (phase 7 item 85, Codex 16 Nov 2026: 5.4 rewrote a draft and dropped a fact that had passed):
 *  code the flow's designer writes checks what the agent wrote before it goes on; not passed = done again, told why */
function CheckField({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const put = async (f: File | undefined) => {
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".py")) { setErr("ตัวตรวจหลังงานต้องเป็นไฟล์ .py"); return; }
    setErr("");
    setBusy("กำลังอัปโหลด…");
    try {
      setEx({ check: await api.upload(f) });
    } catch (e) {
      setErr(`อัปโหลดไม่สำเร็จ: ${(e as Error).message} (Server ต้องเปิดอยู่)`);
    } finally { setBusy(""); }
  };
  return (
    <div className="field">
      <label title={"โค้ด Python ที่ผู้ออกแบบผังเขียน ANVIL รันหลัง AI จบงาน ก่อนส่งต่อ (ไม่ใช้ AI)\n"
        + "ไม่ผ่าน = งานนี้ทำใหม่ และ AI ได้รู้เหตุผล · ใช้กับกล่อง Agent ปกติ (กล่อง AI คิดอย่างเดียวใช้กติกาของกล่องแทน)"}>
        🔎 ตัวตรวจหลังงาน</label>
      <div className="script-row">
        {ex.check
          ? <><span className="script-name" title={ex.check.sha256}>{ex.check.name}</span>
            <span className="muted small">{sizeText(ex.check.size)}</span>
            <button className="icon-btn" title="เอาตัวตรวจออก" onClick={() => setEx({ check: undefined })}>✕</button></>
          : <span className="muted small">ไม่มี (ส่งต่อทันทีที่ AI จบงาน)</span>}
        <label className="link-btn">{ex.check ? "เปลี่ยน" : "+ อัปโหลด"} .py
          <input type="file" accept=".py" hidden onChange={(e) => { put(e.target.files?.[0]); e.target.value = ""; }} /></label>
      </div>
      {busy && <div className="muted small">{busy}</div>}
      {err && <div className="form-error">{err}</div>}
      <div className="muted small">ANVIL รัน <code>python ไฟล์นี้ after โฟลเดอร์งาน</code> · ไฟล์เขียน <code>_check_result.json</code>
        {" "}เป็น {"{}"} = ผ่าน หรือ {"{\"error\": \"เหตุผล\", \"retry\": true}"} = ไม่ผ่าน ทำใหม่ · AI เห็นไฟล์นี้ (อ่านอย่างเดียว)</div>
    </div>
  );
}

/** "แนบเนื้อแฟ้มที่ได้รับ" (phase 7 item 80): the input files' text goes into the prompt, so the agent need not open them */
function AttachField({ ex, setEx }: { ex: Executor; setEx: (patch: Partial<Executor>) => void }) {
  const def = ex.answer === "form" ? 600 : 200;
  const cur = ex.attach_kb ?? def;
  return (
    <div className="field">
      <label title={"แฟ้มข้อความที่กล่องได้รับ (.json .md .txt .csv …) ANVIL ใส่ให้ AI อ่านในคำสั่งงานเลย\n"
        + "ใช้ได้กับแฟ้มที่ขนาดรวมไม่เกินตัวเลขนี้ · ใส่ 0 = ปิด"}>📎 ส่งแฟ้มให้ AI อ่านทันที · ขนาดรวมไม่เกิน (KB)</label>
      <NumInput min={0} max={2000} step={50} float value={cur} onChange={(v) => setEx({ attach_kb: v === def ? undefined : v })} />
      <div className="muted small">{cur === 0
        ? "ปิดอยู่: AI ต้องเปิดไฟล์เองทีละไฟล์ (ช้ากว่า)"
        : ex.answer === "form"
          ? `ได้อะไร: AI เห็นแฟ้มทั้งหมดทันที · ถ้าแฟ้มใหญ่กว่านี้ งานจะหยุดเลยโดยไม่เสียโควตา ให้เพิ่มตัวเลขนี้ · ค่าเริ่มต้น ${def} KB`
          : `ได้อะไร: AI ไม่ต้องเสียเวลาเปิดไฟล์เอง งานเร็วขึ้น · แฟ้มที่ใหญ่กว่านี้ AI เปิดเองเหมือนเดิม · ค่าเริ่มต้น ${def} KB · ใส่ 0 = ปิด`}</div>
    </div>
  );
}

/** The settings of an Agent (or of an old box kind): its kind and the files that go with it (phase 3).
 *  kindsOnly: an Agent from the library, which is always Agent / Python / Agent + Python. */
export function AttachPanel({ ex, setEx, box, kindsOnly }: {
  ex: Executor; setEx: (patch: Partial<Executor>) => void; kindsOnly?: boolean;
  /** id / flow: the box on the canvas and the open factory (🔌 ✋ ask the Server about them; a library Agent has none) */
  box: { label: string; requires: string[]; lock: string | null; setPanel: (p: PanelRef | undefined) => void; id?: string; flow?: string };
}) {
  const [busy, setBusy] = useState("");
  const [readTest, setReadTest] = useState(false);
  const [err, setErr] = useState("");
  const [pip, setPip] = useState<Record<string, string>>({});
  const [online, setOnline] = useState<WorkerInfo[] | null>(null);
  const [docsOpen, setDocsOpen] = useState(false);
  const [commentsOpen, setCommentsOpen] = useState(false);
  const [reading, setReading] = useState<FileRef | null>(null);
  const t = ex.type;
  const agent = t === "agent" || t === "agent-python";
  const scripted = t === "python" || t === "agent-python";
  const chat = t === "api" || t === "combine";
  const text = ex.agents_md ?? "";
  const info = agentsMdInfo(text);
  const scripts = ex.scripts ?? [];
  const unsaved = useUnsaved(ex.agent?.id);

  const pick = (type: Executor["type"]) => {
    // switching keeps what was typed or uploaded, so switching back loses nothing
    const patch: Partial<Executor> = { type };
    if (type === "python" && !ex.main && scripts.length) patch.main = scripts[0].name;
    // a new AI box starts with no extras (item 73); a box made before keeps everything until someone unticks
    if ((type === "agent" || type === "agent-python") && t === "none" && ex.extras === undefined) patch.extras = [];
    // 🔌 starts with the one company and model the Server has a price for (item 250)
    if (type === "api" && !(ex.provider && CHAT_MODELS[ex.provider])) Object.assign(patch, CHAT_DEFAULT);
    setEx(patch);
  };
  const loadMd = async (f: File | undefined) => {
    if (!f) return;
    if (text.trim() && !window.confirm(`แทนที่ AGENTS.md เดิมด้วยไฟล์ ${f.name}?`)) return;
    setEx({ agents_md: await f.text() });
  };
  /** the packages the scripts import, read from their import lines on the server (one patch with the
   *  scripts themselves: setEx works on the executor as it was when this panel was drawn) */
  const scan = async (list: FileRef[]): Promise<Partial<Executor>> => {
    if (!list.length) return { packages: [] };
    try {
      const r = await api.scriptPackages(list);
      setPip(r.pip);
      return { packages: r.packages };
    } catch (e) {
      setErr(`หาแพ็กเกจที่สคริปต์ใช้ไม่ได้: ${(e as Error).message}`);
      return {};
    }
  };
  const addScripts = async (files: File[]) => {
    if (!files.length) return;
    setErr("");
    const bad = files.filter((f) => !/\.py$/i.test(f.name));
    if (bad.length) { setErr(`รับเฉพาะไฟล์ .py: ${bad.map((f) => f.name).join(", ")}`); return; }
    setBusy(`กำลังอัปโหลด ${files.length} ไฟล์…`);
    try {
      let next = [...scripts];
      for (const f of files) {
        const ref = await api.upload(f);
        next = [...next.filter((s) => s.name.toLowerCase() !== ref.name.toLowerCase()), ref];
      }
      setEx({ scripts: next, ...(t === "python" && !ex.main ? { main: next[0].name } : {}), ...(await scan(next)) });
    } catch (e) {
      setErr(`อัปโหลดไม่สำเร็จ: ${(e as Error).message} (Server ต้องเปิดอยู่)`);
    } finally { setBusy(""); }
  };
  const removeScript = async (name: string) => {
    const next = scripts.filter((s) => s.name !== name);
    setEx({ scripts: next, ...(ex.main === name ? { main: next[0]?.name } : {}), ...(await scan(next)) });
  };
  const rescan = async () => { setErr(""); setBusy("กำลังหาแพ็กเกจ…"); setEx(await scan(scripts)); setBusy(""); };

  // which online machines have each package (and the pip names for the hint), refreshed when the list changes
  const packages = ex.packages ?? [];
  const pkgKey = packages.join(",");
  useEffect(() => {
    if (!scripted) return;
    let alive = true;
    api.workers().then((w) => { if (alive) setOnline(w.workers.filter((x) => x.online)); }).catch(() => { if (alive) setOnline(null); });
    if (scripts.length && packages.length) api.scriptPackages(scripts).then((r) => { if (alive) setPip(r.pip); }).catch(() => {});
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scripted, pkgKey]);
  const missing = online ? packages.filter((pk) => !online.some((w) => (w.py ?? []).includes(pk))) : [];
  const ready = online ? online.filter((w) => packages.every((pk) => (w.py ?? []).includes(pk))).length : 0;

  return (
    <>
      <div className="field">
        <label>{kindsOnly ? "แบบของ Agent" : "แปะอะไร"}</label>
        <select value={t} onChange={(e) => pick(e.target.value as Executor["type"])}>
          {ATTACH_OPTIONS.filter(([v]) => !kindsOnly || (v !== "none" && v !== "api" && v !== "combine")).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          {OLD_KINDS[t] && <option value={t}>{OLD_KINDS[t]}</option>}
        </select>
        {t === "none" && <div className="muted small">ยังไม่ได้แปะ Agent หรือสคริปต์ ตอนรันกล่องนี้จะส่งของผ่านไปเฉยๆ (ใช้ทดสอบท่อได้)</div>}
        {t === "python" && <div className="muted small">เครื่อง Worker รันสคริปต์ตรงๆ ไม่ใช้ AI ไม่เสีย token · รันด้วยสิทธิ์ของเครื่องนั้น ไม่มี sandbox</div>}
        {t === "agent-python" && <div className="muted small">Agent อ่าน AGENTS.md แล้วตัดสินใจเองว่าจะรันสคริปต์ไหน เมื่อไร</div>}
        {t === "docs" && (
          <div className="muted small">
            ได้อะไร: กล่องถัดไปได้เนื้อเอกสารที่ขอไว้เป็นข้อความแยกหน้า อ่านได้โดยไม่ต้องออกเน็ต ไม่ใช้ AI ไม่เสียโควตา
            · แฟ้มที่เข้ามาบอกเอกสารที่ต้องการในช่อง <code>document_requests</code> (มี <code>request_id</code> และ <code>url</code>)
            · ผลอยู่ในช่อง <code>document_results</code> ของแฟ้มเดิม และไฟล์ข้อความในโฟลเดอร์ <code>เอกสาร/</code>
            · เว็บที่กันโปรแกรมอัตโนมัติ ANVIL จะไม่ฝ่า แต่จดไว้ให้ทีมเปิดในเบราว์เซอร์แล้ววางไฟล์ลงคลัง
            · ต่อช่องออกชื่อ <code>missing</code> ไว้ ถ้าอยากแยกแฟ้มที่ยังขาดเอกสาร
          </div>
        )}
        {t === "docs" && (
          <select value={ex.refresh ?? "missing"} onChange={(e) => setEx({ refresh: e.target.value as Executor["refresh"] })}
            title="เอกสารที่เคยเก็บไว้แล้ว ใช้ของในคลังเลย หรือโหลดใหม่ทุกครั้ง (โหลดใหม่แล้วเนื้อเปลี่ยน = เก็บเป็นรุ่นใหม่ รุ่นเดิมยังอยู่)">
            <option value="missing">ใช้ของในคลังถ้ามีแล้ว · โหลดเฉพาะที่ยังไม่มี (แนะนำ)</option>
            <option value="always">โหลดใหม่ทุกครั้ง · ใช้กับหน้าเว็บที่เนื้อเปลี่ยนบ่อย</option>
          </select>
        )}
        {t === "docs" && (
          <div className="row-btns">
            <button onClick={() => setDocsOpen(true)} title="เอกสารที่กล่องโหลดเองไม่ได้ (เช่น เว็บ SET กันโปรแกรมอัตโนมัติ) · เปิดลิงก์ในเบราว์เซอร์แล้ววางไฟล์ลงคลัง">
              📄 เอกสารที่รอ · วางไฟล์</button>
          </div>
        )}
        {docsOpen && <DocsDialog onClose={() => setDocsOpen(false)} />}
        {t === "docs-watch" && (
          <div className="muted small">
            ได้อะไร: แฟ้มผลเทียบ (<code>anvil-watch/0</code>) หนึ่งแฟ้มต่อหนึ่งแหล่ง บอกว่าต้นฉบับสองรุ่นต่างกันตรงไหน
            ทั้งกรณีเปลี่ยนและคงเดิม ไม่ใช้ AI ไม่เสียโควตา
            · แฟ้มที่เข้ามาบอกสิ่งที่เฝ้าในช่อง <code>watch_requests</code> (มี <code>watch_id</code> <code>source</code> <code>mode</code>)
            · รุ่นนี้รับ <code>source: "replay"</code> คือคู่ต้นฉบับที่แนบมาในชิ้นงาน ใช้ทดสอบย้อนหลังได้ทันที
            ไม่ดึงเว็บ และไม่บันทึกอะไรลงคลังหรือประวัติเฝ้า
            · ทุกแฟ้มออกช่องแรก พร้อมค่าให้เกตแยกทาง (<code>status</code> <code>cells_changed</code> <code>structure_same</code> <code>run_kind</code>)
          </div>
        )}
        {t === "comments-open" && (
          <div className="muted small">
            ได้อะไร: คำขอคำชี้แจงทุกข้อในแฟ้มลงคิวกลาง ให้คนในทีมส่งถึงผู้เกี่ยวข้อง · ANVIL ไม่ส่งอีเมลหรือข้อความเอง
            · แฟ้มบอกคำขอในช่อง <code>comment_requests</code> (มี <code>request_id</code> <code>case_id</code> <code>recipient</code> คนเดียว
            และ <code>question</code>) · แฟ้มเดิมผ่านซ้ำ ไม่เปิดคำขอซ้ำ · แฟ้มไปต่อทันที ไม่ต้องรอ
          </div>
        )}
        {t === "comments-collect" && (
          <div className="muted small">
            ได้อะไร: ผลคำชี้แจงของแต่ละข้อ ณ ตอนนี้ ในช่อง <code>comment_results</code> ของแฟ้ม และไฟล์คำตอบในโฟลเดอร์ <code>คำชี้แจง/</code>
            · ไม่มีหลักฐานการส่ง = "รอคนส่ง" เสมอ
            · ต่อช่องออกชื่อ <code>pending</code> ไว้ ถ้าอยากแยกแฟ้มที่ยังมีข้ออ้างรอคำตอบ
            · ต่อช่องออกชื่อ <code>late</code> ไปที่ 7.1: คำตอบที่มาหลังกล่องนี้ปิดรอบ จะไปรอที่ 7.1 ให้บรรณาธิการกด ▶ เอง
          </div>
        )}
        {(t === "comments-open" || t === "comments-collect") && (
          <div className="row-btns">
            <button onClick={() => setCommentsOpen(true)} title="คำขอที่รอคนส่ง · บันทึกการส่งพร้อมหลักฐาน · บันทึกคำตอบ">
              💬 คำขอคำชี้แจง</button>
          </div>
        )}
        {commentsOpen && <CommentsDialog onClose={() => setCommentsOpen(false)} />}
        {t === "script" && (
          <textarea rows={3} placeholder="python my_step.py" value={ex.command ?? ""} onChange={(e) => setEx({ command: e.target.value })} />
        )}
      </div>

      {t === "api" && box.id && <ChatApiField ex={ex} setEx={setEx} flow={box.flow} box={box.id} />}
      {chat && (
        // phase 7 item 250 (owner 2 Dec 2026: "กล่องอะ มันควรเป็นกล่องแบบเดิมป่าว ทีมจะได้ไม่งง"): the prompt is not kept in
        // the box, it comes from the 📝 โจทย์ทีม gate piped in; what the box does with it is said here, nothing more
        <div className="field">
          <div className="muted small">
            {t === "api"
              ? <>โจทย์มาจากเกต <b>📝 โจทย์ทีม</b> ที่ต่อท่อเข้ากล่องนี้ · Server ส่ง <b>โจทย์ทีม + ไฟล์ข้อความทุกไฟล์ที่ได้รับ</b> ไปให้ AI
                  แล้วคำตอบไหลออกช่องแรกเป็นข่าวเดิม (บทความ/รหัสข่าว.md)</>
              : <>โจทย์มาจากเกต <b>📝 โจทย์ทีม</b> ที่ต่อท่อเข้ากล่องนี้ · สคริปต์ของ Server ใส่ <b>โจทย์.md + ทุกไฟล์ที่ได้รับ</b> ลงไฟล์
                  zip เดียว ครบทุกคำ ไม่มีย่อ (ไม่ใช้ AI ไม่ใช้เครื่อง ไม่เสียเงิน) · ต่อท่อออกไปเกต <b>📝 วางคำตอบ</b>
                  ให้คนดาวน์โหลด zip ไปวางใน ChatGPT</>}
          </div>
        </div>
      )}

      {(agent || t === "python") && (
        <div className="field">
          <label>ชนิดกล่อง</label>
          <span className="seg">
            <button className={ex.role !== "qc" ? "on" : ""} onClick={() => setEx({ role: "work" })}>Work · ทำ</button>
            <button className={ex.role === "qc" ? "on" : ""} onClick={() => setEx({ role: "qc" })}>QC · ตรวจ</button>
          </span>
          {ex.role === "qc"
            ? <div className="muted small">ตรวจของที่ได้รับแล้วให้คะแนน <b>เต็ม 100</b>: ทุกไฟล์ผลลัพธ์ต้องมีไฟล์คู่ <code>&lt;ชื่อไฟล์&gt;.values.json</code> ที่มี{" "}
                <code>{'{"score": 82}'}</code> (เกณฑ์ให้คะแนนเขียนใน {agent ? "AGENTS.md" : "สคริปต์"}) · ไม่มี score ไม่ใช่ตัวเลข หรือไม่อยู่ในช่วง 0–100
                = ล้มเหลวแล้วลองใหม่ · คะแนนไปติดที่ชิ้นงานที่ตรวจ และนับเข้ากล่องที่ทำชิ้นนั้น · ต่อ IF ถ้า… หลังกล่องนี้ได้ เช่น score ≥ 70</div>
            : <div className="muted small">สร้างงาน (ค่าเริ่มต้น)</div>}
        </div>
      )}

      {agent && (
        <div className="field">
          <div className="field-head">
            <span>AGENTS.md</span>
            <span className="head-actions">
              <label className="link-btn">อัปโหลด
                <input type="file" accept=".md,.txt,text/markdown,text/plain" hidden
                  onChange={(e) => { loadMd(e.target.files?.[0]); e.target.value = ""; }} /></label>
              <ReadButton className="link" off={!text} onClick={() => download("AGENTS.md", text)}>ดาวน์โหลด</ReadButton>
            </span>
          </div>
          <textarea className="agents-md" rows={12} value={text} onChange={(e) => setEx({ agents_md: e.target.value })}
            placeholder={"ใส่ทุกอย่างของ Agent ไว้ที่นี่ที่เดียว เช่น\n# หน้าที่\n# ขั้นตอน\n# รูปแบบผลลัพธ์\n# ข้อห้าม\n# ข้อผิดพลาดที่เคยเจอ"} />
          <div className="md-stats small">
            {info.lines} บรรทัด · {info.headings.length} หัวข้อ · {sizeText(info.bytes)}
          </div>
          {unsaved && ex.agent && (
            // what was typed and not saved, because someone changed the Agent first (unsaved.ts, item 189 step 2ก)
            <div className="warn-note small">
              <div>คำที่คุณพิมพ์ไว้ยังไม่ได้บันทึก: Agent {unsaved.name} ในคลังเปลี่ยนไปก่อน ข้างบนคือรุ่นล่าสุด
                · คัดลอกส่วนที่ต้องการไปใส่ใหม่ได้</div>
              <textarea className="agents-md" rows={6} readOnly value={unsaved.agentsMd} />
              <button type="button" className="link-btn" onClick={() => { void navigator.clipboard?.writeText(unsaved.agentsMd); }}>คัดลอก</button>
              {" · "}
              <button type="button" className="link-btn" onClick={() => dropUnsaved(ex.agent!.id)}>ทิ้ง</button>
            </div>
          )}
          {info.long && <div className="warn-note small">ยาว {info.chars.toLocaleString()} ตัวอักษร AI อาจลืมช่วงกลาง ลองตัดให้สั้นลง</div>}
          {info.headings.length > 0 && (
            <details className="md-heads small">
              <summary>รายชื่อหัวข้อ</summary>
              <ol>{info.headings.map((h, i) => <li key={i}>{h}</li>)}</ol>
            </details>
          )}
          <div className="muted small">ทุกบรรทัดถูกส่งให้ Agent ในคำสั่งงานโดยตรง พร้อมเลขบรรทัด และทุกงาน Agent ต้องเขียน
            ใบยืนยันการอ่าน (คัดลอกบรรทัดที่ระบบสุ่ม + รายชื่อหัวข้อ) ไม่ตรง = งานล้มเหลวแล้วทำใหม่</div>
          {/* the team web too (owner 12 Nov 2026: "น้องๆฉันใช้ปุ่มทดลองอ่านไม่ได้"): on the member's own machine */}
          <div className="row-btns">
            <button disabled={!text.trim()} onClick={() => setReadTest(true)}
              title={"เช็กว่า Agent เข้าใจคำสั่งที่คุณเขียนถูกไหม ก่อนให้ทำงานจริง\n"
                + "Agent อ่าน AGENTS.md แล้วสรุปทุกหัวข้อ ให้คุณอ่านเทียบกับที่เขียนไว้\n"
                + "ไม่ได้ทำงานจริง · ใช้โควตา AI 1 ครั้งต่อการกด"}>ทดสอบอ่าน</button>
            <span className="muted small">เช็กว่า Agent เข้าใจคำสั่งถูกไหม ก่อนทำงานจริง · ไม่ทำงานจริง · ใช้โควตา AI 1 ครั้ง{TEAM ? " (ของเครื่องคุณ)" : ""}</span>
          </div>
          {readTest && <ReadTestDialog box={{ label: box.label, executor: ex, requires: box.requires }} onClose={() => setReadTest(false)} />}
        </div>
      )}

      {agent && <ExamplesField ex={ex} setEx={setEx} />}

      {agent && <PanelField ex={ex} label={box.label} lock={box.lock} requires={box.requires} setPanel={box.setPanel} />}

      {scripted && (
        <div className="field">
          <div className="field-head">
            <span>สคริปต์ Python ({scripts.length})</span>
            <label className="link-btn">+ อัปโหลด .py
              <input type="file" accept=".py" multiple hidden onChange={(e) => {
                // copy first: clearing the input empties its live file list while the upload is still running
                addScripts([...(e.target.files ?? [])]); e.target.value = ""; }} /></label>
          </div>
          {scripts.length === 0 && <div className="muted small">ยังไม่มีสคริปต์</div>}
          {scripts.map((s) => (
            <div key={s.name} className="script-row">
              {t === "python" && (
                <input type="radio" name="main-script" title="ไฟล์หลักที่จะรัน" checked={ex.main === s.name}
                  onChange={() => setEx({ main: s.name })} />
              )}
              <span className="script-name" title={s.sha256}>{s.name}</span>
              {t === "python" && ex.main === s.name && <span className="badge">ไฟล์หลัก</span>}
              <span className="muted small">{sizeText(s.size)}</span>
              {/* read and download only, so a view-only member can still see what the script does (owner 29 Nov 2026:
                  "พอเป็นสคิป ฉันอ่านอะไรไม่ได้เลยมันเฝ้าหน้าไหนบ้างก็ไม่รู้") */}
              <ReadButton className="link" title="เปิดอ่านโค้ดทั้งไฟล์ (แก้ไม่ได้)" onClick={() => setReading(s)}>อ่าน</ReadButton>
              <a className="read-btn link" href={`/api/blobs/${s.sha256}`} download={s.name} title="ดาวน์โหลดไฟล์ .py นี้">ดาวน์โหลด</a>
              <button className="icon-btn" title="เอาสคริปต์นี้ออก" onClick={() => removeScript(s.name)}>✕</button>
            </div>
          ))}
          {reading && <FileRead file={reading} got={[]} onClose={() => setReading(null)} />}
          {busy && <div className="muted small">{busy}</div>}
          {err && <div className="form-error">{err}</div>}
          <div className="muted small">
            {t === "python"
              ? <>เลือกไฟล์หลัก (●) ที่จะรัน · สคริปต์อ่านของจาก in/&lt;พอร์ตรับ&gt;/ แล้วเขียนผลลง out/&lt;พอร์ตส่ง&gt;/ · รหัสจบไม่ใช่ 0 = ล้มเหลวแล้วลองใหม่</>
              : <>สคริปต์อยู่ในโฟลเดอร์ <code>เครื่องมือ/</code> ให้ AGENTS.md บอกว่าจะรันตัวไหน เมื่อไร ด้วยค่าอะไร</>}
          </div>
        </div>
      )}

      {scripted && scripts.length > 0 && (
        <div className="field">
          <div className="field-head">
            <span>แพ็กเกจที่สคริปต์ใช้ ({packages.length})</span>
            <button className="link" onClick={rescan} title="อ่านบรรทัด import ของสคริปต์อีกครั้ง">หาใหม่</button>
          </div>
          {packages.length === 0
            ? <div className="muted small">ไม่มี สคริปต์ใช้แค่ของที่มากับ Python ทุกเครื่องรับงานกล่องนี้ได้</div>
            : (
              <div className="pkg-list">
                {packages.map((pk) => {
                  const n = online ? online.filter((w) => (w.py ?? []).includes(pk)).length : null;
                  return (
                    <span key={pk} className={`pkg ${n === null ? "" : n ? "ok" : "missing"}`}
                      title={pip[pk] && pip[pk] !== pk ? `ติดตั้งด้วย pip install ${pip[pk]}` : undefined}>
                      {pk}{pip[pk] && pip[pk] !== pk ? <span className="muted"> ({pip[pk]})</span> : null}
                      {n !== null && <span className="small"> {n ? `✓ ${n} เครื่อง` : "⚠ ไม่มีเครื่องไหน"}</span>}
                    </span>
                  );
                })}
              </div>
            )}
          {packages.length > 0 && online && (missing.length
            ? <div className="warn-note small">ยังไม่มีเครื่องที่ออนไลน์อยู่ติดตั้ง {missing.join(", ")} งานของกล่องนี้จะรอในคิว
                จนกว่าจะมีเครื่องที่มีครบ · ติดตั้งบนเครื่อง Worker ด้วย <code>pip install {missing.map((pk) => pip[pk] ?? pk).join(" ")}</code>{" "}
                (เครื่องรู้เองภายใน 1 นาที ไม่ต้องปิดเปิด Worker)</div>
            : <div className="muted small">เครื่องที่ออนไลน์และมีครบ {ready} เครื่อง · งานของกล่องนี้ไปเฉพาะเครื่องที่มีครบทุกตัว</div>)}
          <div className="muted small">หาให้เองจากบรรทัด <code>import</code> ของสคริปต์ทุกครั้งที่อัปโหลด
            (ไม่นับของที่มากับ Python, สคริปต์ของกล่องนี้เอง และ import ที่อยู่ใน try … except ImportError)</div>
        </div>
      )}

      {/* no provider / model / effort in the box: one place, the run dialog (owner 10 Nov 2026), and no notes about it
          either (owner 11 Nov 2026: "ตั้งแต่ตรงเนี้ยลงไป ไม่มีอะไรที่มีประโยชน์เลย ยกเว้นปุ่มลบ กับปุ่มอนุญาตให้ออกเนท") */}
      {t === "llm-cli" && (
        <div className="field">
          <label>คำสั่งให้ AI</label>
          <textarea rows={6} value={ex.prompt ?? ""} onChange={(e) => setEx({ prompt: e.target.value })} />
        </div>
      )}

      {agent && <AiSettings ex={ex} setEx={setEx} />}

      {agent && <AttachField ex={ex} setEx={setEx} />}
      {agent && ex.answer !== "form" && <CheckField ex={ex} setEx={setEx} />}
    </>
  );
}

/** 💬 รายละเอียด (phase 7 item 129, owner 18 Nov 2026: "อยากให้กล่องงานมันมีกล่องดีเทล เพิ่มขึ้นมาด้วย เอาไว้ใส่รายละเอียดเฉยๆ
 *  ว่ากล่องนี้ใช้ทำอะไร"): words for people only, shown when the mouse rests on the box and with "💬 รายละเอียด" */
function DetailField({ value, onChange }: { value: string | undefined; onChange: (v: string) => void }) {
  return (
    <div className="field"><label>รายละเอียด</label>
      <textarea className="detail-input" rows={3} value={value ?? ""} placeholder="ใช้ทำอะไร ทำงานอย่างไร (ไม่ใส่ก็ได้)"
        onChange={(e) => onChange(e.target.value)} />
      <div className="muted small">ไว้ให้คนอ่าน AI ไม่เห็น · ชี้เมาส์ค้างไว้บนผังเพื่อดู หรือกด 💬 รายละเอียด ที่มุมซ้ายล่างของผังเพื่อเปิดดูทุกกล่อง</div>
    </div>
  );
}

function Inspector(p: Props) {
  if (p.edge) {
    const e = p.edge;
    return (
      <div className="inspector">
        <h3>ท่อ</h3>
        <div className="kv"><span>จาก</span><b>{describeEnd(p.nodes, e.source, e.sourceHandle)}</b></div>
        <div className="kv"><span>ไป</span><b>{describeEnd(p.nodes, e.target, e.targetHandle)}</b></div>
        {/* why the pipe is red (owner 10 Nov 2026: a pipe into a group's exit that led nowhere looked like "forced to loop back") */}
        {(p.edgeIssues ?? []).filter((i) => i.level !== "info").map((i, k) => (
          <div key={k} className={i.level === "error" ? "form-error small" : "warn-note small"}>
            ⚠ <b>ท่อนี้เป็นสีแดงเพราะ:</b> {i.message}
            {i.code === "DEAD_END" && <div>วิธีแก้: ที่ขอบขวาด้านนอกของกรุ๊ป ลากจากจุดของพอร์ตนั้นไปต่อกับกล่องหรือเกตถัดไป
              (หรือถ้าตั้งใจให้ของจบตรงนั้น ไม่ต้องทำอะไร)</div>}
          </div>
        ))}
        {p.onPipe && <div className="field">
          <label>สีเส้น</label>
          <div className="pipe-colors">
            <button className={`pipe-sw none${!e.data?.color ? " on" : ""}`} title="สีปกติ (เทา)" onClick={() => p.onPipe!(e.id, { color: null })}>ปกติ</button>
            {PIPE_COLORS.map((c) => (
              <button key={c.v} className={`pipe-sw${e.data?.color === c.v ? " on" : ""}`} style={{ background: c.v }} title={c.name}
                aria-label={c.name} onClick={() => p.onPipe!(e.id, { color: c.v })} />
            ))}
          </div>
          <label style={{ marginTop: 12 }}>ทางเดินของเส้น</label>
          {e.data?.lane ? (<>
            <div className="small"><b>ลากเองอยู่</b> · เส้นอื่นจะหลบเส้นนี้</div>
            <div className="row-btns"><button onClick={() => p.onPipe!(e.id, { lane: null })}>↺ ให้ระบบจัดเส้นนี้เอง</button></div>
          </>) : <div className="small"><b>อัตโนมัติ</b> · ระบบวางให้เอง ไม่ทับเส้นอื่น ไม่ทับกล่อง</div>}
          <div className="muted small">ลากปุ่มเล็กสีขาวบนเส้น (ขึ้นลง หรือซ้ายขวา) เพื่อย้ายเส้นช่วงนั้น · ลากช่วงที่ติดพอร์ตขึ้นลง = เพิ่มขั้นบันไดให้เส้น</div>
        </div>}
        <details className="field edge-more" open={!!e.data?.maxHops}>
          <summary className="small">ท่อวนกลับ (ใช้เฉพาะท่อที่ส่งย้อนไปกล่องก่อนหน้า · ท่อปกติไม่ต้องตั้ง)</summary>
          <label>เพดานรอบ</label>
          <input type="number" min={1} placeholder="ไม่จำกัด" value={e.data?.maxHops ?? ""}
            onChange={(ev) => p.onEdgeData(e.id, ev.target.value === "" ? null : Math.max(1, parseInt(ev.target.value, 10) || 1))} />
          <div className="muted small">ของเรื่องเดียวกันวิ่งผ่านท่อนี้ได้ไม่เกินกี่รอบ (กันวนไม่รู้จบ) · ท่อวนกลับจะเป็นเส้นประสีส้ม</div>
        </details>
        <button className="danger" onClick={() => p.onDeleteEdge(e.id)}>ลบท่อ</button>
      </div>
    );
  }

  const n = p.node;
  if (!n) {
    return (
      <div className="inspector">
        <h3>วิธีใช้</h3>
        <ul className="help">
          <li>ลากจาก <b>จุดขวา</b> (ส่ง) ไป <b>จุดซ้าย</b> (รับ) เพื่อต่อท่อ</li>
          <li>เลือกหลายกล่อง (Ctrl + คลิก หรือกด Shift ค้างแล้วลากกรอบ) แล้วกด <b>จับกรุ๊ป</b></li>
          <li>ในกรุ๊ป: จุดซ้ายด้านนอกคือทางเข้า จุดที่อยู่ข้างในคือทางส่งต่อให้กล่องแรก</li>
          <li>กด ▾ บนหัวกรุ๊ปเพื่อยุบ/ขยาย · ลาก<b>หัวกรุ๊ป</b>เพื่อย้ายกรุ๊ป · ลาก<b>ที่ว่างในกรุ๊ป</b>เพื่อเลื่อนผัง เหมือนลากที่ว่างนอกกรุ๊ป</li>
          <li>คลิกที่<b>แผนที่</b>มุมขวาล่าง ผังจะเลื่อนไปตรงนั้น</li>
          <li>เลือกกรุ๊ปแล้วคลิกชิ้นส่วนในแถบซ้าย จะเพิ่มชิ้นนั้นเข้าไปในกรุ๊ป</li>
          <li>ลากกล่อง กรุ๊ป หรือเกตจาก<b>แถบชิ้นส่วนด้านซ้าย</b>มาวางบนผัง หรือวางลงในกรุ๊ปได้เลย</li>
          <li>กล่องทำงานทันทีที่มีของเข้า ถ้าต้องการเงื่อนไข (รอครบ, สะสม, รอเวลา) ให้วาง<b>เกต</b>ไว้หน้ากล่อง</li>
          <li>Delete หรือ Backspace เพื่อลบสิ่งที่เลือก</li>
        </ul>
      </div>
    );
  }

  const set = (patch: Partial<BoxData> | Partial<GroupData> | Partial<GateData> | Partial<StickerData>) => p.onNodeData(n.id, patch);

  if (n.type === "sticker") {
    const d = n.data, info = stickerInfo(d.mark);
    return (
      <div className="inspector">
        <h3>สติ๊กเกอร์</h3>
        <div className="sticker-pick"><StickerFace mark={d.mark} color={d.color} size={isNote(d.mark) ? NOTE_SMALL : undefined} /><span>{info.name}</span></div>
        {isNote(d.mark) && (
          <div className="field"><label>ข้อความ</label>
            <textarea rows={5} value={d.text ?? ""} maxLength={NOTE_TEXT_MAX} placeholder="เขียนอะไรก็ได้ (หรือดับเบิลคลิกที่โพสอิทบนผัง)"
              onChange={(e) => set({ text: e.target.value })} />
          </div>
        )}
        <div className="field"><label>สี</label>
          <ColorSwatches color={d.color} usual="สีของสติ๊กเกอร์นี้เอง" start={info.color} onPick={(color) => set({ color })} />
        </div>
        <div className="muted small">สติ๊กเกอร์เป็นแค่ป้ายแปะไว้ดูเอง ไม่มีผลกับงาน · ลากย้ายที่ได้เหมือนกล่อง · ลากมุมเพื่อย่อขยาย · Delete เพื่อลบ</div>
        <button className="danger" onClick={() => p.onDeleteNode(n.id)}>ลบสติ๊กเกอร์</button>
      </div>
    );
  }

  if (n.type === "gate") {
    return <GateInspector id={n.id} d={n.data} set={set} actions={p.gateActions}
      onRemovePort={(pid) => p.onRemovePort(n.id, pid)} onDelete={() => p.onDeleteNode(n.id)} />;
  }

  if (n.type === "group") {
    const d = n.data;
    return (
      <div className="inspector">
        <h3>กรุ๊ป</h3>
        <div className="field"><label>ชื่อ</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>
        <DetailField value={d.detail} onChange={(detail) => set({ detail })} />
        <PortList title="พอร์ตเข้า (ด้านซ้าย)" ports={d.inputs} onChange={(inputs) => set({ inputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
        <PortList title="พอร์ตออก (ด้านขวา)" ports={d.outputs} onChange={(outputs) => set({ outputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
        <div className="row-btns">
          <button onClick={() => p.onUngroup(n.id)}>แยกกรุ๊ป</button>
          <button className="danger" onClick={() => p.onDeleteNode(n.id)}>ลบทั้งกรุ๊ป</button>
        </div>
      </div>
    );
  }

  const d = n.data as BoxData;
  const ex = d.executor;
  const setEx = (patch: Partial<Executor>) => set({ executor: { ...ex, ...patch } });
  return (
    <div className="inspector">
      <h3>กล่อง</h3>
      <div className="field"><label>ชื่อ</label><input value={d.label} onChange={(e) => set({ label: e.target.value })} /></div>
      <DetailField value={d.detail} onChange={(detail) => set({ detail })} />
      <PortList title="พอร์ตรับ (ด้านซ้าย)" ports={d.inputs} showRequired onChange={(inputs) => set({ inputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
      <PortList title="พอร์ตส่ง (ด้านขวา)" ports={d.outputs} showWhen onChange={(outputs) => set({ outputs })} onRemove={(pid) => p.onRemovePort(n.id, pid)} />
      {/* ⚠ ทางของงานพัง (phase 7 item 116, owner 17 Nov 2026: "ถ้างานเสร็จไปท่อนี้ ถ้างานพังไปอีกท่อนี้ ฉันจะต้องเห็นใน
          หน้า uxui จริงๆว่ามันไหลไปไหน") */}
      {d.outputs.length > 0 && (
        <div className="field">
          <label>⚠ ถ้างานพัง (ลองครบแล้วยังไม่ผ่าน)</label>
          <select value={d.on_fail && d.outputs.some((o) => o.id === d.on_fail) ? d.on_fail : ""}
            onChange={(e) => set({ on_fail: e.target.value || undefined })}>
            <option value="">ค้างที่กล่องนี้ ไม่ส่งต่อ</option>
            {d.outputs.map((o) => <option key={o.id} value={o.id}>ส่งแฟ้มที่รับมาออกทาง "{o.name}"</option>)}
          </select>
          <div className="muted small">
            {d.on_fail && d.outputs.some((o) => o.id === d.on_fail)
              ? <>ทางนี้มีป้าย <span className="port-fail">⚠ งานพัง</span> บนกล่อง · แฟ้มที่กล่องรับมาจะไหลไปตามท่อของทางนั้น พร้อมบอกว่าพังเพราะอะไร · ทางนี้ยังใช้ส่งงานปกติได้ด้วย (เช่น Agent สั่งพักเอง)</>
              : "งานที่พังจะค้างที่กล่องนี้ ขึ้นว่า \"พัง\" ในหน้ารัน · เลือกทางส่งออก ถ้าอยากให้แฟ้มไหลไปกล่องพักงาน"}
          </div>
        </div>
      )}

      {ex.agent && p.library && <AgentSlot boxId={n.id} agentRef={ex.agent} library={p.library} />}
      {ex.type === "none" && !ex.agent && <EmptySlot boxId={n.id} label={d.label} library={p.library} onPick={p.onPickAgent} />}
      {(ex.agent || ex.type !== "none") && (
        <AttachPanel ex={ex} setEx={setEx} kindsOnly={!!ex.agent} box={{ label: ex.agent?.name ?? d.label, requires: d.requires, lock: p.panelLock ?? null,
          id: n.id, flow: p.gateActions.flowName,
          // the panel saves a moment after a change: apply it to the box as it is then, not as it was
          setPanel: (panel) => p.onExecutor(n.id, (cur) => { const { panel: _old, ...rest } = cur; return panel ? { ...rest, panel } : rest; }) }} />
      )}

      {/* phase 7 item 260 (owner 4 Dec 2026: "ต้องมีการตั้งค่ากล่องได้ ว่ากล่องนี้รันทีละ 1 เสมอ แม้ว่าจะตั้งค่ารันยังไงก็ตาม
          … ต้องมีให้ติ๊กอะ" · "รวมถึงติ๊ก lock model ด้วย"): set here again (taken off on 11 Nov 2026, when only the run
          dialog set how many at once) */}
      <div className="field">
        <label>
          <input type="checkbox" style={{ width: "auto" }} checked={d.concurrency != null}
            onChange={(e) => set({ concurrency: e.target.checked ? 1 : null })} /> ทำพร้อมกันไม่เกิน
          {d.concurrency != null && <> <NumInput min={1} max={100} style={{ width: 64 }} value={d.concurrency}
            onChange={(c) => set({ concurrency: c })} /> งาน เสมอ</>}
        </label>
        <div className="muted small">{d.concurrency != null
          ? `นับรวมทุกรอบรันและทุกเครื่อง ไม่ว่าหน้ารันจะตั้งพร้อมกันกี่งาน${d.concurrency === 1 ? " · 1 = ทำทีละงาน งานถัดไปเห็นผลของงานก่อนหน้าเสมอ" : ""}`
          : "ไม่ติ๊ก = ทำพร้อมกันได้ตามที่ตั้งในหน้ารัน"}</div>
      </div>
      <PictureHours hours={d.picture_hours} onChange={(picture_hours) => set({ picture_hours })}
        what="รูปที่กล่องนี้ส่งออก" />
      {/* a lock left on a box that is no longer AI shows too, to be taken off (compile says AI_LOCK_NOT_AI) */}
      {(AI_BOX_TYPES.has(ex.type) || d.ai_lock) && <LockField lock={d.ai_lock} onChange={(ai_lock) => set({ ai_lock })} />}
      {/* machine tags are no longer set here (owner 11 Nov 2026); a box that already has some still works by them */}
      {d.requires.length > 0 && (
        <div className="muted small field">
          <div>ต้องใช้เครื่องที่มีแท็ก {d.requires.join(", ")}{" "}
            <button className="link" onClick={() => set({ requires: [] })}>เอาออก</button></div>
        </div>
      )}

      <button className="danger" onClick={() => p.onDeleteNode(n.id)}>ลบกล่อง</button>
    </div>
  );
}

// drawn again only when its props change (phase 7 item 152; App hands it useSteadyProps)
export default memo(Inspector);
