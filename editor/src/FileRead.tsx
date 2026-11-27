import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "./api";

type Item = { name: string; sha256: string; size: number };

/** A text file a station made, read in full over the page (owner 9 Nov 2026: "เอาเม้าท์ไปชี้แล้วดูได้ว่ามันเป็นยังไง …
 *  มันต้องดูได้ทุกสถานี"). got = the files the station got: with one of the same name (or a text one), what the
 *  station itself wrote is shown first ("เฉพาะที่สถานีนี้เขียน"), the whole file a press away. The one reader of
 *  DonePeek (ชี้ที่ "เสร็จ"), 📦 StockDialog and 🧭 PathDialog: a fourth place opens this, it does not copy it. */
export default function FileRead({ file, got, onClose }: { file: { name: string; sha256: string }; got: Item[]; onClose: () => void }) {
  const [text, setText] = useState<string | null>(null);
  const [added, setAdded] = useState<string | null>(null);
  const [whole, setWhole] = useState(false);
  useEffect(() => {
    let gone = false;
    setText(null);
    setAdded(null);
    Promise.all([api.text(file.sha256).catch((e) => `อ่านไฟล์ไม่ได้: ${(e as Error).message}`), inputText(got, file.name)])
      .then(([t, inp]) => {
        if (gone) return;
        setText(t);
        const a = inp ? addedPart(t, inp) : null;
        setAdded(a);
        setWhole(!a);
      });
    return () => { gone = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- got is new each render of the caller; the file says what to read
  }, [file.sha256, file.name]);
  return createPortal(
    <div className="modal-back" onClick={(e) => { e.stopPropagation(); onClose(); }}>
      <div className="modal wide peek-read" onClick={(e) => e.stopPropagation()}>
        <div className="peek-read-head">
          <h3>📄 {file.name}</h3>
          {added && (
            <span className="seg small">
              <button className={whole ? "" : "on"} onClick={() => setWhole(false)}>เฉพาะที่สถานีนี้เขียน</button>
              <button className={whole ? "on" : ""} onClick={() => setWhole(true)}>ทั้งไฟล์</button>
            </span>
          )}
          <a className="link-btn" href={`/api/blobs/${file.sha256}`} download={file.name}>ดาวน์โหลด</a>
          <button onClick={onClose}>ปิด</button>
        </div>
        {text == null ? <div className="muted">กำลังโหลด…</div>
          : <pre className="peek-full">{whole || !added ? text : added}</pre>}
      </div>
    </div>, document.body);
}

/** a file worth reading as text (not a score file, not huge) */
export const textFile = (it: { name: string; size: number }) =>
  /\.(md|txt|json|csv)$/i.test(it.name) && !it.name.endsWith(".values.json") && it.size < 2_000_000;

/** The text of the file the station got under the same name (or its first text file), or null. */
export async function inputText(got: Item[], name: string): Promise<string | null> {
  const ins = got.filter(textFile);
  const same = ins.find((it) => it.name === name) ?? ins[0];
  return same ? api.text(same.sha256).catch(() => null) : null;
}

/** What a box added to the file it got: the lines of its output that were not in its input (in order; a gap
 *  where lines it kept were skipped is shown as …). No input = the whole output. */
export function addedPart(out: string, inp: string | null): string {
  if (!inp) return out.trim();
  const have = new Map<string, number>();
  for (const l of inp.split(/\r?\n/)) have.set(l, (have.get(l) ?? 0) + 1);
  const res: string[] = [];
  let skipped = false;
  for (const l of out.split(/\r?\n/)) {
    const n = have.get(l) ?? 0;
    if (n > 0) { have.set(l, n - 1); if (l.trim()) skipped = true; continue; }
    if (skipped && res.length && res[res.length - 1] !== "…") res.push("…");
    skipped = false;
    res.push(l);
  }
  const text = res.join("\n").trim();
  return text || "(สถานีนี้ไม่ได้เขียนอะไรเพิ่มในไฟล์ ส่งต่อไฟล์เดิม)";
}
