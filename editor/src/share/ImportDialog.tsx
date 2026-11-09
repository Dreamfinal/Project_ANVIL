import { useEffect, useMemo, useRef, useState } from "react";
import type { LibAgent } from "../api";
import type { Flow } from "../types";
import { canon, changes, fingerprint, readBundle, wouldLose, type Bundle, type Change } from "./bundle";
import { controlCounter, shareState } from "./state";

const when = (iso: string) => new Date(iso).toLocaleString("th-TH", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const KIND = { add: ["plus", "เพิ่ม"], edit: ["edit", "แก้"], remove: ["minus", "ลบ"] } as const;

export function ChangeList({ list, onLook, lostMode }: { list: Change[]; onLook?: (c: Change) => void; lostMode?: boolean }) {
  return (
    <table className="share-diff"><tbody>
      {list.map((c) => (
        <tr key={c.key}>
          <td><span className={lostMode ? "minus" : KIND[c.kind][0]}>{lostMode ? "หาย" : KIND[c.kind][1]}</span></td>
          <td>{c.label || "ผัง"}</td>
          <td>{c.text}{onLook && c.key.endsWith(":md") && <button className="link small" onClick={() => onLook(c)}>ดูเทียบ</button>}</td>
        </tr>
      ))}
    </tbody></table>
  );
}

export type ImportPlan = { bundle: Bundle; changes: Change[] };

/** "📥 นำเข้างานจากทีม…" on the owner's ANVIL (phase 6): read the file, say what it changes on the open
 *  flow and what it would wipe out, then overwrite the whole flow (a backup is made first) */
export default function ImportDialog({ project, flow, lib, usedIn, dirty, onApply, onShareInstead, onClose }: {
  project: string | null; flow: Flow; lib: LibAgent[] | null; usedIn: (id: string) => Record<string, number>; dirty: boolean;
  onApply: (p: ImportPlan) => Promise<void>; onShareInstead: () => void; onClose: () => void;
}) {
  const [bundle, setBundle] = useState<Bundle | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [an, setAn] = useState<{ chg: Change[]; lost: Change[]; theirs: Change[]; same: boolean; others: { agent: string; flows: string[] }[] } | null>(null);
  const [look, setLook] = useState<Change | null>(null);
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const current = useMemo(() => shareState(flow, lib), [flow, lib]);

  const pick = async (f: File | undefined) => {
    if (!f) return;
    setErr(""); setBundle(null); setAn(null);
    try { setBundle(await readBundle(f)); } catch (e) { setErr((e as Error).message); }
  };
  useEffect(() => {
    if (!bundle) return;
    let alive = true;
    (async () => {
      const count = controlCounter(bundle.blobs);
      const incoming = { flow: bundle.flow, agents: bundle.agents };
      const chg = await changes(current, incoming, count);
      let lost: Change[] = [], theirs: Change[] = [], same = false;
      if (bundle.base) {
        same = (await fingerprint(current)) === bundle.base.fingerprint;
        theirs = await changes(bundle.base, incoming, count);
        if (!same) lost = await changes(bundle.base, current, count, wouldLose(bundle.base, current, incoming));
      }
      const byId = new Map((lib ?? []).map((a) => [a.id, a]));
      const others = bundle.agents.flatMap((a) => {
        const cur = byId.get(a.id);
        if (!cur || canon(cur.def) === canon(a.def)) return [];
        const flows = Object.keys(usedIn(a.id)).filter((f) => f !== project);
        return flows.length ? [{ agent: a.name, flows }] : [];
      });
      if (alive) setAn({ chg, lost, theirs, same, others });
    })().catch((e) => { if (alive) setErr((e as Error).message); });
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [bundle]);

  const who = bundle?.made_by.side === "boss" ? "ไฟล์ของคุณเอง" : bundle?.made_by.name || "ทีม";
  const apply = async () => {
    if (!bundle || !an) return;
    setBusy(true); setErr("");
    try { await onApply({ bundle, changes: an.chg }); onClose(); } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };
  const mdOf = (f: Flow | undefined, c: Change) => f?.nodes.find((n) => n.id === c.node)?.executor?.agents_md ?? "";

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal share-dialog" onClick={(e) => e.stopPropagation()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files?.[0]); }}>
        <h3>📥 นำเข้างานจากทีม</h3>
        {!project && <div className="worker-note warn">เปิดโปรเจกต์ที่จะทับก่อน (ไฟล์ ▾ → เปิดโปรเจกต์…) แล้วค่อยนำเข้า</div>}
        {!bundle ? (
          <div className={`share-drop${over ? " over" : ""}`} onClick={() => input.current?.click()} role="button" tabIndex={0}>
            <div className="ic">📦</div>
            <b>เลือกไฟล์ .anvil ที่ทีมส่งมา</b>
            <div className="muted small">หรือลากไฟล์มาวางตรงนี้</div>
          </div>
        ) : (
          <div className="share-file"><span className="ic">📦</span><div className="grow">
            <b>{bundle.project}</b>
            <div className="muted small">จาก <b>{who}</b> · ทำไฟล์เมื่อ {when(bundle.made_at)}
              {bundle.base ? ` · แก้ต่อจากฉบับที่คุณส่งไป ${when(bundle.base.made_at)}` : ""}</div></div>
            <button onClick={() => input.current?.click()}>เลือกไฟล์อื่น</button></div>
        )}
        <input ref={input} type="file" accept=".anvil" hidden onChange={(e) => { pick(e.target.files?.[0]); e.target.value = ""; }} />
        {err && <div className="form-error">{err}</div>}

        {bundle && !an && !err && <div className="muted small">กำลังเทียบกับผังบนเครื่องนี้…</div>}
        {bundle && an && <>
          {bundle.note.trim() && <div className="share-card"><b>💬 {who} บอกว่า</b><div className="small pre">{bundle.note}</div></div>}
          {project && bundle.project !== project && (
            <div className="worker-note warn">ไฟล์นี้เป็นของผัง "<b>{bundle.project}</b>" แต่ที่เปิดอยู่คือ "<b>{project}</b>" ทับแล้วผัง {project} จะกลายเป็นของในไฟล์นี้</div>
          )}
          {an.lost.length > 0 && (
            <div className="share-bad">
              ⚠ <b>หลังจากส่งไฟล์ให้ {who} ผังบนเครื่องนี้เปลี่ยนไปแล้ว</b> ถ้าทับด้วยไฟล์นี้ สิ่งเหล่านี้จะหาย:
              <ChangeList list={an.lost} lostMode />
              <div className="muted small">ทางที่ดี: ส่งผังฉบับล่าสุดให้ {who} แก้ต่อ แล้วให้ส่งกลับมาใหม่</div>
            </div>
          )}
          {an.lost.length > 0 && an.theirs.length > 0 && (
            <div className="share-card"><b>{who} แก้</b><ChangeList list={an.theirs} /></div>
          )}
          <div className="share-card">
            <b>เทียบกับผัง "{project ?? "—"}" บนเครื่องนี้</b>
            {an.chg.length ? <ChangeList list={an.chg} onLook={setLook} />
              : <div className="small muted">เหมือนกันทุกอย่าง (ต่างกันแค่ตำแหน่งบนจอ หรือไม่ต่างเลย)</div>}
          </div>
          {an.others.map((o) => (
            <div key={o.agent} className="worker-note warn">Agent "{o.agent}" ในคลังจะเปลี่ยนตาม และผังอื่นที่ใช้ Agent นี้จะเปลี่ยนด้วย: <b>{o.flows.join(", ")}</b></div>
          ))}
          {an.lost.length === 0 && (
            <div className="worker-note ok">
              {!bundle.base ? "✓ ไฟล์นี้ไม่ได้แก้ต่อจากผังที่คุณส่งไป ทับได้ ANVIL สำรองผังเดิมไว้ก่อนให้เอง"
                : an.same ? "✓ ผังบนเครื่องนี้ไม่ได้เปลี่ยนเลยตั้งแต่ส่งไป ทับได้โดยไม่มีอะไรหาย · ANVIL สำรองผังเดิมไว้ก่อนให้เอง"
                  : "✓ ผังบนเครื่องนี้เปลี่ยนไปบ้างหลังส่ง แต่ไฟล์นี้มีครบ ไม่มีอะไรหาย · ANVIL สำรองผังเดิมไว้ก่อนให้เอง"}
            </div>
          )}
          {dirty && <div className="muted small">ที่ยังไม่บันทึกบนจอจะอยู่ในไฟล์สำรองด้วย</div>}
        </>}

        <div className="row-btns end">
          {an && an.lost.length > 0 && <button onClick={() => { onClose(); onShareInstead(); }}>📤 ส่งผังล่าสุดให้ {who} แทน</button>}
          <button onClick={onClose}>ยกเลิก</button>
          {bundle && an && project && (
            <button className={an.lost.length ? "danger" : "primary"} disabled={busy} onClick={apply}>
              {busy ? "กำลังนำเข้า…" : an.lost.length ? `ทับอยู่ดี (ของที่ว่าจะหาย ย้อนกลับได้)` : `ทับผังเดิมด้วยงานของ${who === "ไฟล์ของคุณเอง" ? "ไฟล์นี้" : who}`}
            </button>
          )}
        </div>
        {look && bundle && (
          <div className="modal-back" onClick={() => setLook(null)}>
            <div className="modal improve" onClick={(e) => e.stopPropagation()}>
              <h3>{look.label} · AGENTS.md</h3>
              <div className="diff-cols">
                <div><div className="muted small">บนเครื่องนี้ตอนนี้</div><pre>{mdOf(flow, look)}</pre></div>
                <div><div className="muted small">ในไฟล์ของ {who}</div><pre>{mdOf(bundle.flow, look)}</pre></div>
              </div>
              <div className="row-btns end"><button onClick={() => setLook(null)}>ปิด</button></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
