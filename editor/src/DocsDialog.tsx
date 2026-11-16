/** 📄 เอกสารที่รอ (phase 7 item 81): what the 📄 boxes asked for and could not fetch. Some sites turn programs
 * away (SET sends a bot-check page), and ANVIL does not work around that: someone opens the link in their own
 * browser, saves the file, and drops it in here. The next run finds it in the store. */
import { useEffect, useState } from "react";
import { api, type DocStored, type DocWanted } from "./api";
import { TEAM } from "./team/mode";

const QUALITY: Record<string, string> = {
  ok: "อ่านได้", garbled: "สระเพี้ยนบางจุด", no_text: "ไม่มีข้อความ (ภาพสแกน?)", unreadable: "เปิดไม่ได้",
};
const when = (iso: string | null) => (iso ? new Date(iso).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" }) : "");

export default function DocsDialog({ onClose }: { onClose: () => void }) {
  const canDrop = true; // a view-only member is told so by the owner's machine when they try
  const [list, setList] = useState<DocWanted[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState("");
  const [done, setDone] = useState<{ url: string; doc: DocStored }[]>([]);
  const [otherUrl, setOtherUrl] = useState("");

  const load = () => api.docsWanted().then((r) => { setList(r.wanted); setErr(""); }).catch((e) => setErr(String(e.message || e)));
  useEffect(() => { load(); }, []);
  useEffect(() => {
    const k = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);

  const drop = async (url: string, f: File | undefined) => {
    if (!f) return;
    setBusy(url); setErr("");
    try {
      const { doc } = await api.docsUpload(url.trim(), f);
      setDone((d) => [{ url: url.trim(), doc }, ...d]);
      if (url === otherUrl) setOtherUrl("");
      await load();
    } catch (e) { setErr(`วางไฟล์ไม่สำเร็จ: ${(e as Error).message}`); }
    finally { setBusy(""); }
  };
  const picker = (url: string, label = "📎 วางไฟล์") => (
    <label className={`file-btn${busy === url ? " disabled" : ""}`} title="เลือกไฟล์ที่โหลดจากลิงก์นี้ในเบราว์เซอร์ของคุณ (PDF หรือหน้าเว็บที่บันทึกไว้)">
      {busy === url ? "กำลังส่ง…" : label}
      <input type="file" accept=".pdf,.html,.htm,.txt,application/pdf,text/html" hidden disabled={!!busy}
        onChange={(e) => { drop(url, e.target.files?.[0]); e.target.value = ""; }} />
    </label>
  );

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal wide docs-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>📄 เอกสารที่รอ</h3>
        <div className="small muted">
          เอกสารที่กล่อง 📄 คลังเอกสารโหลดเองไม่ได้ เช่น เว็บ SET ที่ส่งหน้ากันโปรแกรมอัตโนมัติมาแทน PDF
          · ANVIL จะไม่ฝ่าหน้ากันนี้ ให้กดเปิดลิงก์ในเบราว์เซอร์ของคุณ บันทึกไฟล์ แล้วกด "วางไฟล์"
          · รอบถัดไป กล่องจะเจอเอกสารในคลังเอง (แฟ้มที่พักไว้เพราะขาดเอกสาร ส่งเข้ากล่องอีกครั้งได้เลย)
        </div>
        {err && <div className="form-error">{err}</div>}
        {TEAM && <div className="muted small">ไฟล์ที่วางไปอยู่ในคลังบนเครื่องหัวหน้า ใช้ร่วมกันทุกคน · วางได้เฉพาะสมาชิกที่แก้และรันได้</div>}
        {list === null ? <div className="muted">กำลังโหลด…</div> : list.length === 0 ? (
          <div className="muted">ไม่มีเอกสารที่รออยู่ ✓</div>
        ) : (
          <table className="docs-table">
            <thead><tr><th>เอกสาร</th><th>ทำไมโหลดไม่ได้</th><th>ขอเพื่อ</th><th></th></tr></thead>
            <tbody>
              {list.map((w) => (
                <tr key={w.url}>
                  <td className="docs-url">
                    <a href={w.url} target="_blank" rel="noreferrer noopener" title="เปิดในเบราว์เซอร์ของคุณ">{w.url}</a>
                    <div className="muted small">{[w.box && `กล่อง ${w.box}`, w.asks > 1 && `ขอ ${w.asks} ครั้ง`, when(w.last_at)].filter(Boolean).join(" · ")}</div>
                  </td>
                  <td className="small">{w.note}</td>
                  <td className="small">{w.reason ?? ""}</td>
                  <td>{canDrop && picker(w.url)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
        {canDrop && (
          <div className="field docs-other">
            <label>วางไฟล์ของลิงก์อื่น (ที่ยังไม่อยู่ในรายการ)</label>
            <span className="docs-other-row">
              <input type="url" placeholder="https://…" value={otherUrl} onChange={(e) => setOtherUrl(e.target.value)} />
              {/^https?:\/\/\S+$/i.test(otherUrl.trim()) ? picker(otherUrl) : <span className="muted small">ใส่ลิงก์ก่อน</span>}
            </span>
          </div>
        )}
        {done.length > 0 && (
          <div className="docs-done">
            <b>เพิ่งวางเข้าคลัง</b>
            {done.map(({ url, doc }) => (
              <div key={`${url}:${doc.sha256}`} className="small">
                ✓ {url} · รุ่น {doc.version} · {doc.kind === "pdf" ? `${doc.pages} หน้า` : doc.kind}
                · ข้อความ{QUALITY[doc.text_quality?.status ?? ""] ?? doc.text_quality?.status ?? "-"}
                {doc.text_quality?.note ? ` · ${doc.text_quality.note}` : ""}
                {doc.published_at ? ` · เผยแพร่ ${when(doc.published_at)} (${doc.published_from})` : ""}
              </div>
            ))}
          </div>
        )}
        <div className="row-btns docs-close"><button onClick={onClose}>ปิด</button></div>
      </div>
    </div>
  );
}
