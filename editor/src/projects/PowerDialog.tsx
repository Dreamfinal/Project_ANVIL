import { useEffect, useState } from "react";
import { ALL_FACTORIES, api, NO_GROUP, projectsApi, type FactoryPick, type PowerResult, type ProjectGroup, type ProjectRow } from "../api";

/** ⏸ เปิดปิดโรงงาน (phase 7 item 251, owner 2 Dec 2026: "เพิ่มอีกหมวดได้นะ คือเมนูเปิดปิดโรงงาน จะได้กดแล้วปิดโรงงานทุก
 *  โรงงานทีเดียวได้ หรือปิดเฉพาะหมวดๆ"): every factory this page lists, by its 🗂 group, switched all at once, a group
 *  at once, or one by one. The same window on the owner's home and on the team web (there: the factories opened to the
 *  team, the Server says who may). A factory with a run still going is not switched off: said, with what to do. */
export default function PowerDialog({ onClose, say }: { onClose: () => void; say: (m: string) => void }) {
  const [rows, setRows] = useState<ProjectRow[] | null>(null);
  const [groups, setGroups] = useState<ProjectGroup[]>([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<string>("");
  // why each factory of the last press stayed on (a machine works on a job of it), said under its own row
  const [stayed, setStayed] = useState<Record<string, string>>({});

  const load = () => api.projectsOverview()
    .then((r) => { setRows(r.projects.filter((p) => !p.missing)); setGroups(r.groups ?? []); setErr(""); })
    .catch((e) => setErr((e as Error).message));
  useEffect(() => { load(); }, []);

  const parts = (() => {
    if (!rows) return [];
    const by = new Map(rows.map((p) => [p.name, p]));
    const placed = new Set<string>();
    const out: { name: string; grouped: boolean; rows: ProjectRow[] }[] = [];
    for (const g of groups) {
      const rs = g.projects.map((n) => by.get(n)).filter((p): p is ProjectRow => !!p);
      rs.forEach((p) => placed.add(p.name));
      if (rs.length) out.push({ name: g.name, grouped: true, rows: rs });
    }
    const rest = rows.filter((p) => !placed.has(p.name));
    if (rest.length) out.push({ name: groups.length ? NO_GROUP : "ทุกโรงงาน", grouped: false, rows: rest });
    return out;
  })();

  const switchThem = async (pick: FactoryPick, on: boolean, what: string) => {
    if (busy) return;
    setBusy(true); setResult(""); setStayed({});
    try {
      const r: PowerResult = await projectsApi.powerMany(pick, on);
      const verb = on ? "เปิด" : "ปิด";
      let msg = r.done.length ? `${verb}${what}แล้ว ${r.done.length} โรงงาน` : `ไม่มีโรงงานที่${verb}ได้`;
      if (r.refused.length) {
        msg += ` · ปิดไม่ได้ ${r.refused.length} โรงงาน เพราะมีเครื่องกำลังทำงานอยู่: ${r.refused.map((x) => x.name).join(", ")}`
          + " (รอให้เสร็จ แล้วค่อยกดปิดอีกครั้ง)";
      }
      setStayed(Object.fromEntries(r.refused.map((x) => [x.name, x.message])));
      setResult(msg);
      say(msg);
    } catch (e) { setResult((e as Error).message); }
    await load();
    setBusy(false);
  };

  const offCount = rows?.filter((p) => p.off).length ?? 0;
  const onCount = (rows?.length ?? 0) - offCount;
  const names = (rs: ProjectRow[]) => ({ names: rs.map((p) => p.name) });

  return (
    <div className="modal-back" onClick={onClose}>
      <div className="modal proj-home power-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="proj-head">
          <h3>⏸ เปิดปิดโรงงาน</h3>
          <button className="link" onClick={onClose} title="ปิดหน้าต่างนี้">✕</button>
        </div>
        <div className="small muted">โรงงานที่ปิดอยู่: กดรันไม่ได้ เครื่องไม่หยิบงาน Server ไม่เข้าไปตรวจ ของที่โรงงานอื่นส่งมารออยู่ในช่องรับของ ไม่หาย
          · งานที่รอเครื่องอยู่ รออยู่เฉยๆ เปิดโรงงานแล้วทำต่อ · ปิดไม่ได้ตอนที่มีเครื่องกำลังทำงานของโรงงานนั้นอยู่</div>
        {err && <div className="lv-error small">ต่อ Server ไม่ได้: {err}</div>}
        {!rows && !err && <div className="muted small">กำลังโหลด…</div>}
        {rows && rows.length === 0 && <div className="muted small" style={{ marginTop: 10 }}>ยังไม่มีโรงงาน</div>}
        {rows && rows.length > 0 && (
          <div className="power-all">
            <span className="small"><b>ทุกโรงงาน</b> · เปิด {onCount} · ปิด {offCount}</span>
            <button disabled={busy || onCount === 0} onClick={() => switchThem(ALL_FACTORIES, false, "ทุกโรงงาน")}>⏸ ปิดทุกโรงงาน</button>
            <button disabled={busy || offCount === 0} onClick={() => switchThem(ALL_FACTORIES, true, "ทุกโรงงาน")}>▶ เปิดทุกโรงงาน</button>
          </div>
        )}
        {result && <div className="small power-result">{result}</div>}
        {parts.map((g) => {
          const off = g.rows.filter((p) => p.off).length;
          return (
            <div key={(g.grouped ? "g:" : "n:") + g.name} className={`home-group${g.grouped ? "" : " none"}`}>
              <div className="power-group-head">
                <span className="home-group-name">{g.grouped ? `🗂 ${g.name}` : g.name}</span>
                <span className="proj-count">{g.rows.length} โรงงาน · ปิด {off}</span>
                <span className="grow" />
                <button className="small" disabled={busy || off === g.rows.length}
                  onClick={() => switchThem(names(g.rows), false, "ทั้งหมวด")}>⏸ ปิดทั้งหมวด</button>
                <button className="small" disabled={busy || off === 0}
                  onClick={() => switchThem(names(g.rows), true, "ทั้งหมวด")}>▶ เปิดทั้งหมวด</button>
              </div>
              <div className="home-group-rows">
                {g.rows.map((p) => (<div key={p.name}>
                  <div className={`power-row${p.off ? " off" : ""}`}>
                    <span className="grow">🏭 {p.name}</span>
                    {p.off ? <span className="proj-off">⏸ ปิดอยู่</span>
                      : p.running ? <span className="small power-running">● มีงานอยู่</span> : <span className="small muted">เปิดอยู่</span>}
                    <button className="link small" disabled={busy}
                      onClick={() => switchThem({ names: [p.name] }, !!p.off, "")}>{p.off ? "▶ เปิด" : "⏸ ปิด"}</button>
                  </div>
                  {stayed[p.name] && <div className="small lv-warning power-stayed">⚠ {stayed[p.name]}</div>}
                </div>))}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
