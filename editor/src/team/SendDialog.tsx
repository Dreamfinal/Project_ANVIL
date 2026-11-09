import { useEffect, useMemo, useState } from "react";
import type { LibAgent } from "../api";
import { bundleName, changes, download, makeBundle, type Change } from "../share/bundle";
import { ChangeList } from "../share/ImportDialog";
import { controlCounter, getBlob, shareState } from "../share/state";
import type { Flow } from "../types";
import { myName, setMyName } from "./mode";
import * as store from "./store";
import { flowKey } from "./TeamHome";

/** "📤 ส่งให้หัวหน้า" on the team web (phase 6, demo step 4): the flow as a .anvil file for the owner */
export default function SendDialog({ project, flow, lib, persist, onClose, say }: {
  project: string; flow: Flow; lib: LibAgent[] | null; persist: () => Promise<unknown>; onClose: () => void; say: (m: string) => void;
}) {
  const [me, setMe] = useState(myName);
  const [note, setNote] = useState("");
  const [p, setP] = useState<store.TeamProject | null>(null);
  const [chg, setChg] = useState<Change[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const state = useMemo(() => shareState(flow, lib), [flow, lib]);
  useEffect(() => {
    let alive = true;
    (async () => {
      const pr = await store.getProject(project);
      if (!alive) return;
      setP(pr);
      const base = pr?.base ?? { flow: { schema: "anvil-flow/1" as const, name: project, nodes: [], edges: [] }, agents: [] };
      const c = await changes(base, state, controlCounter());
      if (alive) setChg(c);
    })().catch((e) => { if (alive) setErr((e as Error).message); });
    return () => { alive = false; };
  }, [project, state]);

  const fileName = bundleName({ project, made_by: { name: me.trim() || "ชื่อคุณ", side: "team" }, made_at: new Date().toISOString() } as never);
  const go = async () => {
    if (!me.trim()) { setErr("ใส่ชื่อคุณก่อน หัวหน้าจะได้รู้ว่างานของใคร"); return; }
    setBusy(true); setErr("");
    try {
      setMyName(me);
      await persist();
      const { bundle, missing } = await makeBundle(state, { project, by: { name: me.trim(), side: "team" }, note: note.trim(), base: p?.base ?? null }, getBlob);
      if (missing.length) { setErr(`หาไฟล์แนบไม่เจอ ${missing.length} ไฟล์ ลองแนบไฟล์นั้นใหม่`); setBusy(false); return; }
      download(bundle);
      const pr = await store.getProject(project);
      if (pr) await store.putProject({ ...pr, sent_at: bundle.made_at, sent_key: await flowKey(flow) });
      say(`ดาวน์โหลด ${bundleName(bundle)} แล้ว · ส่งไฟล์นี้ให้หัวหน้าทาง LINE หรือ Google Drive`);
      onClose();
    } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal share-dialog" onClick={(e) => e.stopPropagation()}>
        <h3>📤 ส่งให้หัวหน้า</h3>
        <label className="small"><b>ชื่อคุณ</b></label>
        <input value={me} onChange={(e) => setMe(e.target.value)} placeholder="เช่น สมชาย" />
        <div className="muted small">ใส่ครั้งแรกครั้งเดียว ครั้งหน้าจำไว้ให้</div>
        <label className="small" style={{ display: "block", marginTop: 10 }}><b>แก้อะไรไปบ้าง</b> (บอกหัวหน้าสั้นๆ)</label>
        <textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="เช่น เพิ่มปุ่มเลือกกลุ่มคนอ่านในสถานี 2" />
        <div className="share-card">
          <b>{p?.base ? "ANVIL เห็นว่าแก้ (เทียบกับไฟล์ที่หัวหน้าส่งมา)" : "ผังนี้เริ่มในเบราว์เซอร์นี้ (ไม่ได้มาจากไฟล์ของหัวหน้า)"}</b>
          {!chg ? <div className="muted small">กำลังเทียบ…</div>
            : chg.length ? <ChangeList list={chg} /> : <div className="muted small">ยังไม่ได้แก้อะไร (ต่างแค่ตำแหน่งบนจอ หรือไม่ต่างเลย)</div>}
        </div>
        <div className="share-file"><span className="ic">📦</span><div className="grow"><b>{fileName}</b></div></div>
        {err && <div className="form-error">{err}</div>}
        <div className="row-btns end">
          <button onClick={onClose}>ยกเลิก</button>
          <button className="primary team" disabled={busy} onClick={go}>{busy ? "กำลังทำไฟล์…" : "⬇ ดาวน์โหลดไฟล์ แล้วส่งให้หัวหน้า"}</button>
        </div>
      </div>
    </div>
  );
}
