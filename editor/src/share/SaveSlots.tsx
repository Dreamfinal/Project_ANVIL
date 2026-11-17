import { useEffect, useRef, useState } from "react";
import { projectsApi, type EditPoint } from "../api";

const stamp = (iso: string) => {
  const d = new Date(iso);
  const time = d.toLocaleTimeString("th-TH", { hour: "2-digit", minute: "2-digit" });
  return d.toDateString() === new Date().toDateString() ? `วันนี้ ${time}` : `${d.toLocaleDateString("th-TH", { day: "numeric", month: "short" })} ${time}`;
};

/** 💾 ช่องบันทึก, right beside บันทึก (phase 7 item 109, owner 17 Nov 2026: "ฟังค์ชั่น save ควรไปอยู่ข้างๆ ปุ่มบันทึก และฉันอยาก
 *  ให้ทีมใช้งานฟังค์ชั่นนี้ได้ด้วยนะ"): save the flow into a slot (item 107: kept until a person deletes it), go back to a
 *  slot, delete one. A member who may edit: any slot to go back to, only their own to save over or delete. */
export default function SaveSlots({ project, canSave, shared, beforeSave, onRestored, say }: {
  project: string; /** may save and go back (the owner, or a member who may edit) */ canSave: boolean;
  /** being edited together right now: going back is seen by everyone */ shared: boolean;
  /** what is on the board goes up first */ beforeSave: () => Promise<unknown>;
  onRestored: (live: boolean) => void; say: (m: string) => void;
}) {
  const [open, setOpen] = useState(false);
  const [points, setPoints] = useState<EditPoint[] | null>(null);
  const [count, setCount] = useState(10);
  const [label, setLabel] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [asking, setAsking] = useState<{ n: number; p: EditPoint; changes: string[]; total: number } | null>(null);
  const ref = useRef<HTMLSpanElement>(null);
  const busyRef = useRef(false);
  busyRef.current = busy;

  const load = () => projectsApi.edits(project).then((r) => { setPoints(r.points.filter((p) => p.slot != null)); setCount(r.slots ?? 10); },
    (e) => setErr((e as Error).message));
  useEffect(() => {
    if (!open) { setAsking(null); setErr(""); return; }
    load();
    const down = (e: PointerEvent) => { if (!busyRef.current && !ref.current?.contains(e.target as Node)) setOpen(false); };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape" && !busyRef.current) setOpen(false); };
    window.addEventListener("pointerdown", down);
    window.addEventListener("keydown", key);
    return () => { window.removeEventListener("pointerdown", down); window.removeEventListener("keydown", key); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, project]);

  const by = new Map((points ?? []).map((p) => [p.slot!, p]));
  const rows = Array.from({ length: count }, (_, i) => ({ n: i + 1, p: by.get(i + 1) ?? null }));
  const doing = async (f: () => Promise<void>) => {
    setBusy(true); setErr("");
    try { await f(); } catch (e) { setErr((e as Error).message); }
    setBusy(false);
  };

  const save = (n: number, was: EditPoint | null) => {
    if (was && !window.confirm(`ช่อง ${n} มี${was.label ? ` "${was.label}"` : "ที่บันทึกไว้"} (${stamp(was.at)}) อยู่แล้ว\nบันทึกทับ? ของเดิมจะไม่อยู่ในช่องแล้ว`)) return;
    return doing(async () => {
      await beforeSave();
      const r = await projectsApi.saveSlot(project, n, label);
      say(`💾 บันทึกผังลงช่อง ${r.slot} แล้ว${r.label ? ` (${r.label})` : ""} · ระบบไม่ลบ`);
      setLabel("");
      await load();
    });
  };
  const drop = (n: number, p: EditPoint) => {
    if (!window.confirm(`ลบที่บันทึกในช่อง ${n}${p.label ? ` "${p.label}"` : ""} (${stamp(p.at)})?\nลบแล้วกู้คืนไม่ได้`)) return;
    return doing(async () => {
      await projectsApi.deleteSlot(project, n);
      say(`ลบที่บันทึกในช่อง ${n} แล้ว`);
      await load();
    });
  };
  const ask = (n: number, p: EditPoint) => doing(async () => {
    await beforeSave();
    const r = await projectsApi.restore(project, p.id, true);
    if (!r.n) say(`ผังตอนนี้เหมือนช่อง ${n} อยู่แล้ว ไม่มีอะไรต้องย้อน`);
    else setAsking({ n, p, changes: r.changes, total: r.n });
  });
  const go = () => doing(async () => {
    if (!asking) return;
    const r = await projectsApi.restore(project, asking.p.id, false);
    say(`ย้อนผังไปช่อง ${asking.n} แล้ว · เปลี่ยน ${r.n} อย่าง · ผังก่อนย้อนสำรองไว้แล้ว (ดูใน ประวัติการแก้)`);
    setAsking(null); setOpen(false);
    onRestored(!!r.live);
  });

  return (
    <span ref={ref} className="menu-wrap">
      <button className={open ? "on" : ""} onClick={() => setOpen((o) => !o)}
        title="ช่องบันทึก: เก็บผังตอนนี้ไว้ในช่อง ระบบไม่ลบ · ย้อนกลับมาที่ช่องได้ทุกเมื่อ">💾 ช่อง ▾</button>
      {open && (
        <div className="slot-pop" role="dialog" aria-label="ช่องบันทึก">
          <div className="slot-pop-head"><b>💾 ช่องบันทึก</b> <span className="muted small">ระบบไม่ลบของในช่อง ลบได้เฉพาะคนที่บันทึก</span></div>
          {err && <div className="form-error">{err}</div>}
          {asking ? (
            <div className="eh-ask">
              <b>ย้อนผังไปช่อง {asking.n}{asking.p.label ? ` · ${asking.p.label}` : ""}?</b>
              <div className="small">จะเปลี่ยน {asking.total} อย่าง · ผังตอนนี้จะถูกสำรองไว้ก่อน กลับมาได้จาก ประวัติการแก้{shared ? " · ทุกคนที่เปิดผังนี้อยู่จะเห็นด้วย" : ""}</div>
              <ul className="small share-ul">{asking.changes.slice(0, 10).map((c, i) => <li key={i}>{c}</li>)}
                {asking.total > 10 && <li className="muted">และอีก {asking.total - 10} อย่าง</li>}</ul>
              <div className="row-btns end">
                <button onClick={() => setAsking(null)} disabled={busy}>ยกเลิก</button>
                <button className="primary" onClick={go} disabled={busy}>{busy ? "กำลังย้อน…" : "ย้อนผังไปช่องนี้"}</button>
              </div>
            </div>
          ) : (
            <>
              {canSave && (
                <input className="slot-name" value={label} maxLength={60} disabled={busy} placeholder="ชื่อที่จะบันทึก (ไม่ใส่ก็ได้) เช่น ก่อนแก้ใหญ่"
                  onChange={(e) => setLabel(e.target.value)} />
              )}
              {!points && !err && <div className="muted small">กำลังโหลด…</div>}
              {points && (
                <div className="slot-list">
                  {rows.map(({ n, p }) => (
                    <div key={n} className={`slot-row${p ? " full" : ""}`}>
                      <span className="slot-n">{n}</span>
                      <span className="slot-what">
                        {p ? <><b>{p.label || "ไม่มีชื่อ"}</b> <span className="muted small">{stamp(p.at)}{p.by ? ` · ${p.by}` : ""} · {p.boxes} กล่อง</span></>
                          : <span className="muted small">ว่าง</span>}
                      </span>
                      {canSave && (!p || p.mine !== false) && <button className="small" disabled={busy} onClick={() => save(n, p)}
                        title={p ? "บันทึกผังตอนนี้ทับช่องนี้" : "บันทึกผังตอนนี้ลงช่องนี้"}>{p ? "บันทึกทับ" : "💾 บันทึก"}</button>}
                      {canSave && p && <button className="small" disabled={busy} onClick={() => ask(n, p)}>ย้อนไป</button>}
                      {canSave && p && p.mine !== false && <button className="small danger" disabled={busy} onClick={() => drop(n, p)}>ลบ</button>}
                    </div>
                  ))}
                </div>
              )}
              {!canSave && <div className="muted small">สิทธิ์ของคุณดูได้อย่างเดียว · บันทึกหรือย้อนไม่ได้</div>}
            </>
          )}
        </div>
      )}
    </span>
  );
}
