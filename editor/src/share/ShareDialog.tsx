import { useMemo, useState } from "react";
import type { LibAgent } from "../api";
import { setTeamUrl, teamUrl } from "../team/mode";
import type { Flow } from "../types";
import { bundleName, download, makeBundle, type Bundle } from "./bundle";
import { getBlob, shareState, stateSummary } from "./state";

const mb = (n: number) => (n >= 1024 * 1024 ? `${(n / 1024 / 1024).toFixed(1)} MB` : n < 1024 ? `${n} B` : `${Math.round(n / 1024)} KB`);

/** "📤 ส่งผังให้ทีม…" on the owner's ANVIL (phase 6): the whole flow as one .anvil file for the team web */
export default function ShareDialog({ project, flow, lib, dirty, persist, onClose, say }: {
  project: string; flow: Flow; lib: LibAgent[] | null; dirty: boolean;
  persist: () => Promise<unknown>; onClose: () => void; say: (m: string) => void;
}) {
  const state = useMemo(() => shareState(flow, lib), [flow, lib]);
  const sum = stateSummary(state);
  const [url, setUrl] = useState(teamUrl);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const size = useMemo(() => {
    const seen = new Set<string>();
    let n = JSON.stringify(flow).length;
    for (const node of flow.nodes) {
      const ex = node.executor;
      for (const f of [...(ex?.examples ?? []), ...(ex?.scripts ?? [])]) if (!seen.has(f.sha256)) { seen.add(f.sha256); n += f.size; }
      if (ex?.panel) n += (ex.panel.controls.size ?? 0) + (ex.panel.values.size ?? 0);
    }
    return Math.round(n * 1.34);
  }, [flow]);

  const go = async () => {
    setBusy(true); setErr("");
    try {
      if (dirty) await persist();
      const { bundle, missing } = await makeBundle(state, { project, by: { name: "หัวหน้า", side: "boss" }, base: null }, getBlob);
      if (missing.length) { setErr(`หาไฟล์แนบไม่เจอ ${missing.length} ไฟล์ (ลองบันทึกผังแล้วส่งใหม่)`); setBusy(false); return; }
      download(bundle as Bundle);
      say(`ดาวน์โหลด ${bundleName(bundle)} แล้ว · ส่งไฟล์นี้ให้ทีมพร้อมลิงก์เว็บทีม`);
      onClose();
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const copy = () => {
    if (!url.trim()) return;
    navigator.clipboard.writeText(url.trim()).then(() => say("คัดลอกลิงก์แล้ว"), () => say(url.trim()));
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal share-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>📤 ส่งผังให้ทีม</h3>
        <div className="small">ANVIL รวมทุกอย่างของผังนี้เป็นไฟล์เดียว ทีมเปิดไฟล์นี้ในเว็บทีมแล้วแก้ต่อได้เลย</div>
        <div className="share-file"><span className="ic">📦</span><div className="grow"><b>{project}.anvil</b>
          <div className="muted small">{sum.boxes} กล่อง · AGENTS.md {sum.agentsMd} · ไฟล์ตัวอย่าง {sum.examples} · สคริปต์ {sum.scripts}
            · แผงควบคุม {sum.panels} · Agent ในคลัง {sum.agents} · ประมาณ {mb(size)}</div></div></div>
        <div className="share-card">
          <b>ข้างในมี</b>
          <div className="small">ผัง กล่อง ท่อ กรอบ เกต · AGENTS.md · ไฟล์ตัวอย่าง · สคริปต์ Python · แผงควบคุมและชุดค่า · Agent ที่ผังนี้ใช้</div>
          <div className="muted small">ไม่มี: ผลการรัน · รหัสเข้าร่วม · รหัสผู้ดูแล · ข้อมูลเครื่อง</div>
        </div>
        <div className="share-card">
          <b>ลิงก์เว็บทีม</b>
          <div className="row-btns" style={{ marginTop: 4 }}>
            <input value={url} placeholder="เช่น https://anvil-team.pages.dev (ได้หลังอัปเว็บขึ้น Cloudflare)"
              onChange={(e) => setUrl(e.target.value)} onBlur={() => setTeamUrl(url)} style={{ flex: 1 }} />
            <button onClick={copy} disabled={!url.trim()}>คัดลอกลิงก์</button>
          </div>
          <div className="muted small">ส่งไฟล์กับลิงก์ทาง LINE หรือ Google Drive ก็ได้</div>
        </div>
        {dirty && <div className="worker-note warn">ผังนี้มีที่ยังไม่บันทึก ANVIL จะบันทึกให้ก่อนแล้วจึงทำไฟล์</div>}
        {err && <div className="form-error">{err}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary" disabled={busy} onClick={go}>{busy ? "กำลังทำไฟล์…" : "⬇ ดาวน์โหลดไฟล์ .anvil"}</button>
        </div>
      </div>
    </div>
  );
}
