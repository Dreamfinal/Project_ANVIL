/** "ไฟล์ตัวอย่าง": a list of md / txt / pdf / jpg / png files, uploaded and kept by sha256 (compile._check_examples).
 *  One field for a box (the Agent gets them in ตัวอย่าง/ on every job) and for a 📝 โจทย์ทีม gate (they go in the zip's
 *  ตัวอย่าง/ and, the text ones, to 🔌 ส่ง API; phase 7 item 250, owner 2 Dec 2026: "แนบ prompt+ตัวอย่างไปด้วย"). */
import { useState, type ReactNode } from "react";
import { EXAMPLE_FILE, api } from "./api";
import { sizeText } from "./model";
import type { ExampleRef } from "./types";

export const EXAMPLES_MANY = 10; // same as the server's warning (compile.EXAMPLES_MANY / EXAMPLES_BIG)
export const EXAMPLES_BIG = 10 * 1024 * 1024;
export const EXAMPLES_READ = 40 * 1024; // same as compile.EXAMPLES_READ: what Codex shows the AI of one command's output

/** bytes of text the AI reads in the examples: md / txt, and the text read out of a PDF (a picture is not read) */
export const exampleText = (list: ExampleRef[]) =>
  list.reduce((a, f) => a + (/\.(md|txt)$/i.test(f.name) ? f.size : f.text?.words ? f.text.size : 0), 0);

export function ExampleFiles({ list, setList, empty, many, warn, children }: {
  list: ExampleRef[];
  setList: (next: ExampleRef[]) => void;
  /** said while there is none */
  empty: string;
  /** said when there are many or big ones */
  many: string;
  /** one more warning of the one who uses the list */
  warn?: ReactNode;
  /** how the files are used, under the list */
  children?: ReactNode;
}) {
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const total = list.reduce((a, f) => a + f.size, 0);
  const add = async (files: File[]) => {
    if (!files.length) return;
    setErr("");
    const bad = files.filter((f) => !EXAMPLE_FILE.test(f.name));
    if (bad.length) { setErr(`รับเฉพาะ md, txt, pdf, jpg, png: ${bad.map((f) => f.name).join(", ")}`); return; }
    setBusy(`กำลังอัปโหลด ${files.length} ไฟล์…`);
    try {
      let next = [...list];
      for (const f of files) {
        if (/\.pdf$/i.test(f.name)) setBusy(`กำลังอ่านข้อความใน ${f.name}…`);
        const ref = await api.toExample(await api.upload(f));
        next = [...next.filter((s) => s.name.toLowerCase() !== ref.name.toLowerCase()), ref];
      }
      setList(next);
    } catch (e) {
      setErr(`อัปโหลดไม่สำเร็จ: ${(e as Error).message} (Server ต้องเปิดอยู่)`);
    } finally { setBusy(""); }
  };
  const remove = (name: string) => setList(list.filter((s) => s.name !== name));

  return (
    <div className="field">
      <div className="field-head">
        <span>ไฟล์ตัวอย่าง ({list.length}{list.length ? ` · รวม ${sizeText(total)}` : ""})</span>
        <label className="link-btn">+ อัปโหลด
          <input type="file" accept=".md,.txt,.pdf,.jpg,.jpeg,.png" multiple hidden onChange={(e) => {
            void add([...(e.target.files ?? [])]); e.target.value = ""; }} /></label>
      </div>
      {list.length === 0 && <div className="muted small">{empty}</div>}
      {list.map((s) => (
        <div key={s.name} className="script-row">
          <span className="script-name" title={s.sha256}>
            <a href={`/api/blobs/${s.sha256}`} download={s.name}>{s.name}</a>
          </span>
          {s.text && (s.text.words
            ? <span className="badge" title="Server อ่านข้อความใน PDF ออกมาให้แล้ว อยู่ในไฟล์ .txt คู่กัน">{s.text.pages} หน้า · อ่านข้อความแล้ว</span>
            : <span className="badge warn" title="ไม่มีข้อความที่อ่านออก ต้องเปิดดู PDF เอง">⚠ ไม่มีข้อความ (ภาพสแกน?)</span>)}
          <span className="muted small">{sizeText(s.size)}</span>
          <button className="icon-btn" title="เอาไฟล์นี้ออก" onClick={() => remove(s.name)}>✕</button>
        </div>
      ))}
      {busy && <div className="muted small">{busy}</div>}
      {err && <div className="form-error">{err}</div>}
      {(list.length > EXAMPLES_MANY || total > EXAMPLES_BIG) && <div className="warn-note small">{many}</div>}
      {warn && <div className="warn-note small">{warn}</div>}
      {children && <div className="muted small">{children}</div>}
    </div>
  );
}
