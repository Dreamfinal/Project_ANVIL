import { useEffect, useState } from "react";
import { api, type NoteDoc, type NoteVersion } from "./api";
import { NOTE_MODES, noteMode, type NoteRef } from "./types";

/** the drag type of a Note dragged from the left tab onto a box */
export const NOTE_DRAG = "application/x-anvil-note";

type Uses = { box: string; label: string; mode: NoteRef["mode"] }[];

/** 📝 The left tab "Note" (phase 7 item 17, owner 10 Nov 2026: "ทีมจะทำเป็นลิส จะทำเป็นเชคบอค จะทำเป็นอะไรก็ได้" ·
 *  "ถ้าเอา note ใส่ input agent จะอ่านมันเสมอ"): the factory's Notes; drag one onto a box to stick it there. */
export default function NotesTab({ notes, error, usesOf, canEdit, onOpen, onCreate, onPoint }: {
  notes: NoteDoc[] | null; error: string;
  usesOf: (id: string) => Uses;
  canEdit: boolean;
  onOpen: (id: string) => void;
  onCreate: () => void;
  /** pointing at a Note: the boxes it is stuck on light up (there are no lines to follow) */
  onPoint: (id: string | null) => void;
}) {
  return (
    <div className="notes-tab">
      <div className="muted small" style={{ margin: "0 2px 6px" }}>{canEdit ? "ลากไปวางบนกล่อง Agent จะอ่านทุกงาน" : "ดูได้อย่างเดียว"}</div>
      {error && <div className="form-error small">{error}</div>}
      {!notes && !error && <div className="muted small">กำลังโหลด…</div>}
      {notes?.length === 0 && <div className="muted small">ยังไม่มี Note</div>}
      {notes?.map((n) => {
        const uses = usesOf(n.id);
        return (
          <div key={n.id} className="shelf-note" draggable={canEdit} role="button" tabIndex={0}
            onDragStart={(e) => { e.dataTransfer.setData(NOTE_DRAG, n.id); e.dataTransfer.effectAllowed = "copy"; }}
            onClick={() => onOpen(n.id)} onKeyDown={(e) => { if (e.key === "Enter") onOpen(n.id); }}
            onMouseEnter={() => onPoint(n.id)} onMouseLeave={() => onPoint(null)}
            title={canEdit ? "ลากไปวางบนกล่องเพื่อแปะ · กดเพื่อเปิดอ่านและแก้" : "กดเพื่อเปิดอ่าน"}>
            <b>📝 {n.name}</b>
            <div className="pv">{n.text.slice(0, 300) || "(ว่าง)"}</div>
            <div className="on-boxes">{uses.length ? `แปะที่ ${uses.map((u) => u.label + noteMode(u.mode).mark).join(" · ")}` : "ยังไม่ได้แปะกล่องไหน"}</div>
          </div>
        );
      })}
      {canEdit && <button className="note-add" onClick={onCreate}>+ Note ใหม่</button>}
    </div>
  );
}

/** Read and change one Note: free text, the boxes it is stuck on (and whether each may change it), older versions. */
export function NoteDialog({ flow, note, uses, canEdit, onSetMode, onDetach, onSaved, onDeleted, onClose, say }: {
  flow: string; note: NoteDoc; uses: Uses; canEdit: boolean;
  onSetMode: (box: string, mode: NoteRef["mode"]) => void;
  onDetach: (box: string) => void;
  onSaved: (n: NoteDoc) => void; onDeleted: () => void; onClose: () => void; say: (m: string) => void;
}) {
  const [name, setName] = useState(note.name);
  const [text, setText] = useState(note.text);
  const [busy, setBusy] = useState(false);
  const [versions, setVersions] = useState<NoteVersion[] | null>(null);
  const dirty = name !== note.name || text !== note.text;
  // someone else (or an Agent) saved it meanwhile and nothing is typed here: show theirs
  useEffect(() => { if (!dirty) { setName(note.name); setText(note.text); } }, [note.rev, note.name]); // eslint-disable-line react-hooks/exhaustive-deps
  const loadVersions = () => api.noteHistory(flow, note.id).then((r) => setVersions(r.versions)).catch(() => setVersions([]));
  useEffect(() => { loadVersions(); }, [note.id, note.rev]); // eslint-disable-line react-hooks/exhaustive-deps

  const save = async () => {
    setBusy(true);
    try { const n = await api.saveNote(flow, note.id, { name, text }); onSaved(n); say(`บันทึก Note "${n.name}" แล้ว · งานถัดไปอ่านฉบับนี้`); }
    catch (e) { say(`บันทึกไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(false); }
  };
  const back = async (v: NoteVersion) => {
    if (!window.confirm(`ย้อน Note "${note.name}" ไปฉบับ ${v.at ? new Date(v.at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : ""} ของ ${v.by}?\nฉบับตอนนี้ยังเก็บไว้ในประวัติ`)) return;
    setBusy(true);
    try { const n = await api.saveNote(flow, note.id, { text: v.text }); setText(n.text); onSaved(n); say("ย้อนแล้ว"); }
    catch (e) { say(`ย้อนไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(false); }
  };
  const remove = async () => {
    if (!window.confirm(`ลบ Note "${note.name}"?${uses.length ? `\nจะถูกถอดออกจาก ${uses.map((u) => u.label).join(", ")} ด้วย` : ""}\nกู้คืนไม่ได้`)) return;
    try { await api.deleteNote(flow, note.id); onDeleted(); say("ลบ Note แล้ว"); }
    catch (e) { say(`ลบไม่ได้: ${(e as Error).message}`); }
  };
  const clearHistory = async () => {
    if (!versions?.length) return;
    if (!window.confirm(`ลบประวัติของ Note "${note.name}" ทั้ง ${versions.length} ฉบับ?\nเนื้อหาตอนนี้ยังอยู่ · ฉบับเก่าจะย้อนกลับไปไม่ได้อีก`)) return;
    setBusy(true);
    try { const r = await api.noteHistoryClear(flow, note.id); setVersions([]); say(`ลบประวัติแล้ว ${r.deleted} ฉบับ`); }
    catch (e) { say(`ลบประวัติไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(false); }
  };
  const when = (at: string | null) => (at ? new Date(at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "");

  return (
    <div className="modal-back" onClick={() => { if (!dirty || window.confirm("ทิ้งที่แก้ไว้ใน Note นี้?")) onClose(); }}>
      <div className="modal wide note-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>📝 Note</h3>
        <div className="hint">กระดาษจดหนึ่งแผ่นของโรงงาน · เขียนรูปแบบไหนก็ได้ (หัวข้อ รายการ ช่องติ๊ก <code>- [ ]</code> ตาราง) · Agent ของกล่องที่แปะ Note นี้อ่านทุกงาน ฉบับล่าสุดเสมอ</div>
        <div className="field"><label>ชื่อ</label><input value={name} disabled={!canEdit} onChange={(e) => setName(e.target.value)} /></div>
        <div className="field">
          <label>เนื้อหา <span className="muted small">· {text.length.toLocaleString()} ตัวอักษร (ยาวมาก = Agent ใช้ token มากขึ้นทุกงาน ยกเว้นกล่องที่แปะแบบให้โปรแกรมอ่าน)</span></label>
          <textarea className="note-text" rows={16} value={text} readOnly={!canEdit} onChange={(e) => setText(e.target.value)} />
          <div className="muted small">แก้ล่าสุด {when(note.at)} · {note.by}</div>
        </div>
        <div className="field">
          <label>แปะอยู่ที่กล่อง</label>
          {uses.length === 0 ? <div className="muted small">ยังไม่ได้แปะ · ลาก Note จากแท็บชิ้นส่วน (ล่างสุด) ไปวางบนกล่อง</div>
            : uses.map((u) => (
              <div key={u.box} className="note-use">
                <span>▸ {u.label}</span>
                <select value={u.mode} disabled={!canEdit} onChange={(e) => onSetMode(u.box, e.target.value as NoteRef["mode"])}>
                  {NOTE_MODES.map((m) => <option key={m.mode} value={m.mode}>📝{m.mark.trim()} {m.label}</option>)}
                </select>
                {canEdit && <button className="link small danger-link" onClick={() => onDetach(u.box)}>ถอดออก</button>}
              </div>
            ))}
        </div>
        <details className="note-hist">
          <summary>ประวัติ ({versions?.length ?? "…"})</summary>
          {versions?.length === 0 && <div className="muted small">ยังไม่มีฉบับเก่า</div>}
          {versions?.map((v) => (
            <div key={v.id} className="note-ver">
              <span className="muted">{when(v.at)}</span> <span>{v.by}</span>
              <span className="muted small">· {v.text.length.toLocaleString()} ตัวอักษร</span>
              {canEdit && <button className="link small" disabled={busy} onClick={() => back(v)}>ย้อนไปฉบับนี้</button>}
            </div>
          ))}
          {canEdit && !!versions?.length && <button className="link small danger-link" disabled={busy} onClick={clearHistory}>🗑 ลบประวัติ Note นี้</button>}
        </details>
        <div className="row-btns">
          {canEdit && <button className="danger" onClick={remove}>ลบ Note</button>}
          <span className="grow" />
          <button onClick={() => { if (!dirty || window.confirm("ทิ้งที่แก้ไว้ใน Note นี้?")) onClose(); }}>ปิด</button>
          {canEdit && <button className="primary" disabled={busy || !dirty || !name.trim()} onClick={save}>{busy ? "กำลังบันทึก…" : "บันทึก"}</button>}
        </div>
      </div>
    </div>
  );
}
