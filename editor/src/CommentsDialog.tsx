/** 💬 คำขอคำชี้แจง (phase 7 item 82; the two-box design agreed with Codex 15 Nov 2026): the questions the boxes
 * opened for people named in a story. ANVIL never sends them: someone on the team does, then records here who sent
 * it, when, how, and the proof of contact; then what came back (the original answer, who answered and in what role,
 * when, how they may be named, what they did not answer). No proof of sending = "รอคนส่ง". An answer recorded after
 * 💬 รวมคำตอบ closed the round goes to 7.1 by itself (waiting there for ▶). */
import { useEffect, useState } from "react";
import { api, type CommentAnswer, type CommentFile, type CommentRequest } from "./api";
import { TEAM } from "./team/mode";

const when = (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "");
const KIND: Record<string, string> = { full: "ตอบครบ", partial: "ตอบบางส่วน", declined: "ปฏิเสธชัดแจ้ง" };
const TONE: Record<string, string> = {
  waiting_send: "cm-warn", sent: "cm-wait", partial: "cm-wait", answered: "cm-ok", declined: "cm-ok", no_reply: "cm-bad", unreachable: "cm-bad",
};
const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);
const who = (r: CommentRequest) => [r.recipient?.name || r.recipient?.org, r.recipient?.role].filter(Boolean).join(" · ");

type Mode = "" | "sent" | "answer" | "unreachable";

function FilePick({ file, set, busy }: { file: CommentFile | null; set: (f: CommentFile | null) => void; busy: (b: boolean) => void }) {
  const [err, setErr] = useState("");
  const pick = async (f: File | undefined) => {
    if (!f) return;
    busy(true); setErr("");
    try { set((await api.commentFile(f)).file); } catch (e) { setErr((e as Error).message); } finally { busy(false); }
  };
  return (
    <span className="cm-file">
      <label className="file-btn">📎 {file ? "เปลี่ยนไฟล์" : "แนบไฟล์"}
        <input type="file" hidden onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
      </label>
      {file && <span className="small">✓ {file.name} <button className="link" onClick={() => set(null)}>เอาออก</button></span>}
      {err && <span className="form-error small">{err}</span>}
    </span>
  );
}

function Act({ r, mode, done }: { r: CommentRequest; mode: Mode; done: (msg: string) => void }) {
  const [f, setF] = useState<Record<string, string>>({ channel: "อีเมล", kind: "full" });
  const [file, setFile] = useState<CommentFile | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const v = (k: string) => f[k] ?? "";
  const on = (k: string) => (e: { target: { value: string } }) => setF((x) => ({ ...x, [k]: e.target.value }));
  const go = async () => {
    if (!mode) return;
    setBusy(true); setErr("");
    try {
      // a route each (server bodies.CommentSent / CommentAnswer / CommentUnreachable)
      const { request } = mode === "sent"
        ? await api.commentAction(r.id, "sent", { channel: v("channel"), to: v("to"), by: v("by"), at: v("at") || undefined,
          proof_note: v("proof_note"), proof_file: file })
        : mode === "answer"
          ? await api.commentAction(r.id, "answer", { kind: v("kind") as CommentAnswer["kind"], responder: v("responder"),
            role: v("role"), received_at: v("received_at") || undefined, text: v("text"), file, attribution: v("attribution"),
            answered_points: lines(v("answered")), unanswered_points: lines(v("unanswered")), answer_id: v("answer_id") || undefined })
          : await api.commentAction(r.id, "unreachable", { note: v("note") });
      const late = request.late;
      done(late?.packet ? `บันทึกแล้ว · คำตอบมาหลังปิดรอบ ส่งไปรอที่ 7.1 ในโรงงาน ${late.to} แล้ว (กด ▶ ที่กล่องนั้น)`
        : late?.why ? `บันทึกแล้ว · คำตอบมาหลังปิดรอบ: ${late.why}` : `บันทึกแล้ว · ${request.status}`);
    } catch (e) { setErr((e as Error).message); } finally { setBusy(false); }
  };
  return (
    <div className="cm-form">
      {mode === "sent" && <>
        <div className="small muted">ANVIL ไม่ได้ส่งให้ ต้องส่งเองก่อน (อีเมล โทร LINE จดหมาย) แล้วจดที่นี่ · ต้องมีหลักฐานการติดต่อที่ตรวจย้อนได้</div>
        <div className="cm-grid">
          <label>ช่องทาง<select value={v("channel")} onChange={on("channel")}>
            {["อีเมล", "โทรศัพท์", "LINE", "จดหมาย", "แบบฟอร์มบนเว็บ", "พบตัว", "อื่นๆ"].map((x) => <option key={x}>{x}</option>)}</select></label>
          <label>ส่งถึง (อีเมล / เบอร์ / ผู้รับ)<input value={v("to")} onChange={on("to")} /></label>
          <label>ผู้ส่ง (เว้นว่าง = คุณ)<input value={v("by")} onChange={on("by")} /></label>
          <label>เวลาส่ง (เว้นว่าง = ตอนนี้)<input type="datetime-local" value={v("at")} onChange={on("at")} /></label>
        </div>
        <label className="cm-wide">หลักฐานการติดต่อ (เลขอ้างอิงอีเมล เวลาโทร เบอร์ปลายทาง ผู้รับสาย …)
          <textarea rows={2} value={v("proof_note")} onChange={on("proof_note")} /></label>
        <FilePick file={file} set={setFile} busy={setBusy} />
      </>}
      {mode === "answer" && <>
        <div className="cm-grid">
          <label>คำตอบเป็นแบบไหน<select value={v("kind")} onChange={on("kind")}>
            {Object.entries(KIND).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
          <label>ผู้ตอบ (ชื่อ / หน่วยงาน)<input value={v("responder")} onChange={on("responder")} /></label>
          <label>บทบาท<input value={v("role")} onChange={on("role")} placeholder="เลขานุการบริษัท, ประธานกรรมการ …" /></label>
          <label>เวลารับคำตอบ (เว้นว่าง = ตอนนี้)<input type="datetime-local" value={v("received_at")} onChange={on("received_at")} /></label>
        </div>
        <label className="cm-wide">คำตอบตามต้นฉบับ (คัดลอกทั้งหมด ไม่สรุป)<textarea rows={4} value={v("text")} onChange={on("text")} /></label>
        <FilePick file={file} set={setFile} busy={setBusy} />
        <label className="cm-wide">เงื่อนไขการอ้างชื่อ<input value={v("attribution")} onChange={on("attribution")} placeholder="อ้างชื่อได้ / อ้างตำแหน่งเท่านั้น / ไม่ให้อ้าง …" /></label>
        <div className="cm-grid">
          <label>ข้อที่ตอบ (บรรทัดละข้อ)<textarea rows={2} value={v("answered")} onChange={on("answered")} /></label>
          <label>ข้อที่ยังไม่ตอบ (บรรทัดละข้อ)<textarea rows={2} value={v("unanswered")} onChange={on("unanswered")} /></label>
        </div>
        {r.answers.length > 0 && (
          <label>แก้คำตอบที่บันทึกไว้<select value={v("answer_id")} onChange={on("answer_id")}>
            <option value="">ไม่ใช่ · เป็นคำตอบใหม่</option>
            {r.answers.map((a) => <option key={a.answer_id} value={a.answer_id}>{a.answer_id} รุ่น {a.version} · {a.responder}</option>)}
          </select></label>
        )}
      </>}
      {mode === "unreachable" && (
        <label className="cm-wide">ติดต่อทางไหนแล้วไม่สำเร็จ (อีเมลตีกลับ โทรไม่มีผู้รับ …)
          <textarea rows={2} value={v("note")} onChange={on("note")} /></label>
      )}
      {err && <div className="form-error">{err}</div>}
      <div className="row-btns"><button className="primary" disabled={busy} onClick={go}>{busy ? "กำลังบันทึก…" : "บันทึก"}</button></div>
    </div>
  );
}

function Row({ r, reload }: { r: CommentRequest; reload: (msg: string) => void }) {
  const [mode, setMode] = useState<Mode>("");
  const [more, setMore] = useState(false);
  const req = r.request ?? {};
  return (
    <div className="cm-row">
      <div className="cm-head">
        <span className={`cm-status ${TONE[r.status_code] ?? ""}`}>{r.status}</span>
        <b>{r.case_id} · {r.request_id}</b>
        <span className="small">ถึง {who(r) || "-"}</span>
        {r.deadline_at && <span className="small muted">กำหนดรอ {when(r.deadline_at)}</span>}
        {r.flow && <span className="small muted">{r.flow}{r.box ? ` · ${r.box}` : ""}</span>}
      </div>
      {(req.sentence || req.claim) && <div className="small"><span className="muted">ข้ออ้างในข่าว{r.claim_ids.length ? ` (${r.claim_ids.join(", ")})` : ""}: </span>{req.sentence || req.claim}</div>}
      <div className="small cm-question"><span className="muted">คำถาม: </span>{r.question}</div>
      {req.if_answered && <div className="small"><span className="muted">ถ้าได้คำตอบ จะเปลี่ยนในข่าว: </span>{req.if_answered}</div>}
      {r.sent_at && (
        <div className="small">📨 ส่งแล้ว {when(r.sent_at)} โดย {r.sent_by} ทาง {r.channel}
          {r.proof?.note ? ` · ${r.proof.note}` : ""}{r.proof?.file ? ` · 📎 ${r.proof.file.name}` : ""}</div>
      )}
      {r.answers.map((a) => (
        <div key={`${a.answer_id}-${a.version}`} className="small cm-answer">
          📥 {KIND[a.kind]} · {a.responder}{a.role ? ` (${a.role})` : ""} · รับ {when(a.received_at)} · {a.answer_id} รุ่น {a.version}
          {a.attribution ? ` · อ้างชื่อ: ${a.attribution}` : ""}{a.file ? ` · 📎 ${a.file.name}` : ""}
          {a.text && <div className="cm-quote">{a.text}</div>}
          {a.unanswered_points.length > 0 && <div>ยังไม่ตอบ: {a.unanswered_points.join(" · ")}</div>}
        </div>
      ))}
      {r.note && <div className="small">⚠ {r.note}</div>}
      {r.changed_after_send ? <div className="small form-error">คำขอในแฟ้มเปลี่ยนหลังส่งไปแล้ว ที่บันทึกไว้ยังเป็นแบบที่ส่ง</div> : null}
      {r.late.map((l) => (
        <div key={`${l.answer_id}-${l.version}`} className="small">
          ⏱ {l.answer_id} รุ่น {l.version} มาหลังปิดรอบ · {l.packet ? `ส่งไปรอที่ 7.1 (${l.to}) แล้ว` : l.why}</div>
      ))}
      <div className="row-btns cm-btns">
        <button onClick={() => setMode(mode === "sent" ? "" : "sent")}>📨 {r.sent_at ? "แก้การส่ง" : "บันทึกการส่ง"}</button>
        <button disabled={!r.sent_at} title={r.sent_at ? "" : "บันทึกการส่งก่อน"} onClick={() => setMode(mode === "answer" ? "" : "answer")}>📥 บันทึกคำตอบ</button>
        <button onClick={() => setMode(mode === "unreachable" ? "" : "unreachable")}>⚠ ติดต่อไม่สำเร็จ</button>
        <button className="link" onClick={() => setMore(!more)}>{more ? "ซ่อนรายละเอียด" : "หลักฐาน + ประวัติ"}</button>
      </div>
      {more && (
        <div className="small cm-more">
          {req.evidence != null && <pre className="cm-pre">{typeof req.evidence === "string" ? req.evidence : JSON.stringify(req.evidence, null, 2)}</pre>}
          {req.cutoff_at && <div>เวลาตัดข่าว {req.cutoff_at}</div>}
          {r.history.map((h, i) => <div key={i} className="muted">{when(h.at)} · {h.by} · {h.what}</div>)}
        </div>
      )}
      {mode && <Act key={mode} r={r} mode={mode} done={(m) => { setMode(""); reload(m); }} />}
    </div>
  );
}

export default function CommentsDialog({ onClose }: { onClose: () => void }) {
  const [list, setList] = useState<CommentRequest[] | null>(null);
  const [all, setAll] = useState(false);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const load = () => api.comments(all).then((r) => { setList(r.requests); setErr(""); }).catch((e) => setErr(String(e.message || e)));
  useEffect(() => { load(); }, [all]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);
  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide docs-dialog cm-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>💬 คำขอคำชี้แจง</h3>
        <div className="small muted">
          คำถามถึงผู้ที่ถูกพูดถึงในข่าว ที่กล่อง 💬 เปิดคำขอ ลงคิวไว้ · ANVIL ไม่ส่งอีเมลหรือข้อความเอง คนในทีมเป็นผู้ส่ง แล้วบันทึกที่นี่พร้อมหลักฐาน
          · ไม่มีหลักฐานการส่ง = "รอคนส่ง" · คำตอบที่มาหลังกล่อง 💬 รวมคำตอบ ปิดรอบแล้ว จะไปรอที่ 7.1 ให้บรรณาธิการตัดสิน
        </div>
        {TEAM && <div className="muted small">คิวอยู่บนเครื่องหัวหน้า ใช้ร่วมกันทุกคน · บันทึกได้เฉพาะสมาชิกที่แก้และรันได้ (บันทึกเป็นชื่อคุณ)</div>}
        <label className="small cm-check"><input type="checkbox" checked={all} onChange={(e) => setAll(e.target.checked)} /> แสดงที่ปิดแล้วด้วย (ตอบแล้ว ปฏิเสธ ติดต่อไม่สำเร็จ)</label>
        {err && <div className="form-error">{err}</div>}
        {msg && <div className="docs-done small">{msg}</div>}
        {list === null ? <div className="muted">กำลังโหลด…</div> : list.length === 0 ? (
          <div className="muted">{all ? "ยังไม่มีคำขอ" : "ไม่มีคำขอที่รออยู่ ✓"}</div>
        ) : list.map((r) => <Row key={r.id} r={r} reload={(m) => { setMsg(m); load(); }} />)}
        <div className="row-btns docs-close"><button onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}
