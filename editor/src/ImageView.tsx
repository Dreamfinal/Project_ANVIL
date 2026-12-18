import { useEffect, useState } from "react";
import { createPortal } from "react-dom";

/** Pictures a box made, seen where its work is looked at (owner 10 Nov 2026: "ตัวอย่าง output แบบ md เราดูได้
 *  แล้วถ้าเป็นรูปอะ มันดูได้ปะ ดูรูป"): a small picture in the list, the whole picture on a click. */

type Item = { name: string; sha256: string; size: number };

const MIME: Record<string, string> = { png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif", webp: "image/webp", bmp: "image/bmp" };
const extOf = (name: string) => name.toLowerCase().match(/\.([a-z0-9]+)$/)?.[1] ?? "";
export const isImage = (name: string) => extOf(name) in MIME;
const MAX_BYTES = 25_000_000; // a bigger picture is downloaded, not shown

// pictures are fetched like any stored file (in the team web that goes through the member's key, which an <img src>
// cannot do), kept as object URLs; the oldest are let go so a long list does not hold every picture in memory
const urls = new Map<string, Promise<string>>();
const KEEP = 60;
function blobUrl(it: Item): Promise<string> {
  const hit = urls.get(it.sha256);
  if (hit) {
    urls.delete(it.sha256);
    urls.set(it.sha256, hit); // most recently used last
    return hit;
  }
  const p = fetch(`/api/blobs/${it.sha256}`).then(async (r) => {
    // 410 = deleted on purpose once used (phase 8 item 283): the Server says when and why
    if (!r.ok) throw new Error(r.status === 410 ? String((await r.json().catch(() => null))?.detail ?? "รูปนี้ลบแล้ว") : `โหลดรูปไม่ได้ (${r.status})`);
    return URL.createObjectURL(new Blob([await r.arrayBuffer()], { type: MIME[extOf(it.name)] }));
  });
  p.catch(() => urls.delete(it.sha256));
  urls.set(it.sha256, p);
  while (urls.size > KEEP) {
    const [old, op] = urls.entries().next().value as [string, Promise<string>];
    urls.delete(old);
    op.then((u) => URL.revokeObjectURL(u)).catch(() => {});
  }
  return p;
}

function usePicture(it: Item | null): { url: string | null; err: string } {
  const [url, setUrl] = useState<string | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => {
    setUrl(null); setErr("");
    if (!it) return;
    if (it.size > MAX_BYTES) { setErr("รูปใหญ่เกิน ดาวน์โหลดเพื่อดู"); return; }
    let alive = true;
    blobUrl(it).then((u) => { if (alive) setUrl(u); }, (e) => { if (alive) setErr((e as Error).message); });
    return () => { alive = false; };
  }, [it?.sha256]); // eslint-disable-line react-hooks/exhaustive-deps
  return { url, err };
}

/** a small picture; click = see it whole */
export function ImageThumb({ item, onOpen }: { item: Item; onOpen: (it: Item) => void }) {
  const { url, err } = usePicture(item);
  return (
    <button className="img-thumb" onClick={(e) => { e.stopPropagation(); onOpen(item); }} title={`${item.name} · กดเพื่อดูรูปเต็ม`}>
      {url ? <img src={url} alt={item.name} loading="lazy" /> : <span className="muted small">{err || "กำลังโหลดรูป…"}</span>}
      <span className="img-thumb-name">🖼 {item.name}</span>
    </button>
  );
}

/** the whole picture, over everything; Esc or a click outside closes it */
export function ImageViewer({ item, onClose }: { item: Item | null; onClose: () => void }) {
  const { url, err } = usePicture(item);
  useEffect(() => {
    if (!item) return;
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { e.stopPropagation(); onClose(); } };
    window.addEventListener("keydown", key, true);
    return () => window.removeEventListener("keydown", key, true);
  }, [item, onClose]);
  if (!item) return null;
  return createPortal(
    <div className="modal-back img-view-back" onClick={(e) => { e.stopPropagation(); onClose(); }}>
      <div className="modal wide img-view" onClick={(e) => e.stopPropagation()}>
        <div className="peek-read-head">
          <h3>🖼 {item.name}</h3>
          <a className="link-btn" href={`/api/blobs/${item.sha256}`} download={item.name}>ดาวน์โหลด</a>
          <button onClick={onClose}>ปิด</button>
        </div>
        <div className="img-view-body">
          {url ? <img src={url} alt={item.name} /> : <div className="muted">{err || "กำลังโหลดรูป…"}</div>}
        </div>
      </div>
    </div>, document.body);
}
