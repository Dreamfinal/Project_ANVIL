import { useEffect, useMemo, useState } from "react";
import { api, NO_GROUP, projectsApi, type ProjectGroup } from "../api";
import { byName, partLabel, suggestGroup } from "./groups";

/** 🗂 จัดกลุ่มโปรเจกต์ (phase 7 item 164, owner 19 Nov 2026: "ถ้ามีหน้าในการ manage โปรเจค และจัดเรียงให้เป็นแบบใน
 *  ตัวอย่างได้ มันจะดีมาก"). Everything here is a draft until บันทึก, which sends the whole layout at once. The
 *  owner only: the team sees the groups in its left tab, it does not arrange them. */

type Draft = { key: number; name: string; projects: string[] };
let nextKey = 1;
const draftOf = (gs: ProjectGroup[]): Draft[] => gs.map((g) => ({ key: nextKey++, name: g.name, projects: [...g.projects] }));
const plain = (ds: Draft[]): ProjectGroup[] => ds.map((d) => ({ name: d.name.trim(), projects: d.projects }));
const move = <T,>(xs: T[], i: number, by: number): T[] => {
  const j = i + by;
  if (j < 0 || j >= xs.length) return xs;
  const out = [...xs];
  [out[i], out[j]] = [out[j], out[i]];
  return out;
};

export default function GroupsDialog({ onClose, onSaved, say }: {
  onClose: () => void;
  onSaved: (groups: ProjectGroup[]) => void;
  say: (m: string) => void;
}) {
  const [names, setNames] = useState<string[] | null>(null);
  const [saved, setSaved] = useState<ProjectGroup[]>([]);
  const [draft, setDraft] = useState<Draft[]>([]);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [leaving, setLeaving] = useState(false);
  useEffect(() => {
    api.projectsOverview().then((r) => {
      setNames(r.projects.map((p) => p.name));
      setSaved(r.groups ?? []);
      setDraft(draftOf(r.groups ?? []));
    }).catch((e) => setErr(`โหลดรายการไม่ได้: ${(e as Error).message}`));
  }, []);

  const inGroup = useMemo(() => new Set(draft.flatMap((d) => d.projects)), [draft]);
  const loose = useMemo(() => (names ?? []).filter((n) => !inGroup.has(n)).sort(byName), [names, inGroup]);
  const dirty = JSON.stringify(plain(draft)) !== JSON.stringify(saved);
  const problem = useMemo(() => {
    const seen = new Set<string>();
    for (const d of draft) {
      const n = d.name.trim();
      if (!n) return "มีกลุ่มที่ยังไม่ได้ตั้งชื่อ";
      if (n.length > 80) return `ชื่อกลุ่มยาวเกิน 80 ตัวอักษร: ${n.slice(0, 20)}…`;
      if (n.toLowerCase() === NO_GROUP) return `ตั้งชื่อกลุ่มว่า "${NO_GROUP}" ไม่ได้`;
      if (seen.has(n.toLowerCase())) return `มีกลุ่มชื่อซ้ำกัน: ${n}`;
      seen.add(n.toLowerCase());
    }
    return "";
  }, [draft]);

  const edit = (key: number, f: (d: Draft) => Draft) => setDraft((ds) => ds.map((d) => (d.key === key ? f(d) : d)));
  /** a project to another group (key) or to no group (null): at the bottom of where it goes */
  const putIn = (name: string, key: number | null) => setDraft((ds) => ds.map((d) => {
    const without = d.projects.filter((n) => n !== name);
    return d.key === key ? { ...d, projects: [...without, name] } : { ...d, projects: without };
  }));
  const addGroup = () => {
    let n = 1;
    const taken = new Set(draft.map((d) => d.name.trim()));
    while (taken.has(`กลุ่มใหม่ ${n}`)) n++;
    setDraft((ds) => [...ds, { key: nextKey++, name: `กลุ่มใหม่ ${n}`, projects: [] }]);
  };
  /** ✨ จากชื่อ: only the projects in no group; into a group of that name (made if there is none). Nothing is saved. */
  const fromNames = () => {
    const found = new Map<string, string[]>();
    for (const n of loose) {
      const g = suggestGroup(n);
      if (g && g.toLowerCase() !== NO_GROUP) found.set(g, [...(found.get(g) ?? []), n]);
    }
    let moved = 0;
    const next = draft.map((d) => ({ ...d, projects: [...d.projects] }));
    for (const [g, ps] of found) {
      const have = next.find((d) => d.name.trim() === g);
      if (!have && ps.length < 2) continue; // one project alone is no group
      ps.sort(byName);
      if (have) have.projects.push(...ps);
      else next.push({ key: nextKey++, name: g, projects: ps });
      moved += ps.length;
    }
    setDraft(next);
    say(moved ? `จัดให้ ${moved} โปรเจกต์จากชื่อ · ดูแล้วกด "บันทึก" (ยังไม่ได้บันทึก)` : "ไม่เจอโปรเจกต์ที่ชื่อบอกกลุ่ม (เช่น \"ชื่อกลุ่ม - Part1\")");
  };
  const save = async () => {
    if (problem) return;
    setBusy(true);
    setErr("");
    try {
      const r = await projectsApi.saveGroups(plain(draft));
      onSaved(r.groups);
      say(r.groups.length ? `บันทึกการจัดกลุ่มแล้ว · ${r.groups.length} กลุ่ม` : "บันทึกแล้ว · ไม่มีกลุ่ม รายการเรียงตามชื่อเหมือนเดิม");
      onClose();
    } catch (e) { setErr((e as Error).message); setBusy(false); }
  };
  const close = () => { if (dirty && !leaving) { setLeaving(true); return; } onClose(); };

  const pickTo = (name: string, here: number | null) => (
    <select className="grp-move" value="" aria-label={`ย้าย ${name}`}
      onChange={(e) => { const v = e.target.value; if (v) putIn(name, v === "none" ? null : Number(v)); }}>
      <option value="">{here === null ? "ใส่กลุ่ม…" : "ย้ายไป…"}</option>
      {draft.filter((d) => d.key !== here).map((d) => <option key={d.key} value={d.key}>{d.name.trim() || "(ยังไม่ตั้งชื่อ)"}</option>)}
      {here !== null && <option value="none">{NO_GROUP}</option>}
    </select>
  );

  return (
    <div className="modal-back" onClick={close}>
      <div className="modal grp-dialog" onClick={(e) => e.stopPropagation()}>
        <div className="proj-head">
          <h3>🗂 จัดกลุ่มโปรเจกต์</h3>
          <button className="link" onClick={close} title="ปิด">✕</button>
        </div>
        <div className="small muted">จัดโปรเจกต์ที่ทำงานต่อกันไว้ในกลุ่มเดียวกัน แถบซ้ายจะโชว์เป็นกลุ่มที่กดขยาย/ย่อได้ ·
          ทีมเห็นกลุ่มเดียวกัน (เฉพาะโปรเจกต์ที่เปิดให้ทีม) · ลบกลุ่มแล้วโปรเจกต์ไม่หาย แค่กลับไปอยู่ "{NO_GROUP}"</div>
        <div className="row-btns" style={{ margin: "12px 0 4px" }}>
          <button className="proj-new" onClick={addGroup} disabled={!names}>+ กลุ่มใหม่</button>
          <button onClick={fromNames} disabled={!names || loose.length === 0}
            title={'ดูจากชื่อ เช่น "เขียนข่าว_1 - Part1 เฝ้า" → กลุ่ม "เขียนข่าว_1" · จัดเฉพาะโปรเจกต์ที่ยังไม่มีกลุ่ม · ยังไม่บันทึกจนกว่าจะกดบันทึก'}>
            ✨ จัดกลุ่มจากชื่อ</button>
        </div>
        {!names && !err && <div className="muted small">กำลังโหลด…</div>}
        {names && (
          <div className="grp-list">
            {draft.map((d, gi) => (
              <div key={d.key} className="grp-card">
                <div className="grp-head">
                  <input value={d.name} maxLength={80} aria-label="ชื่อกลุ่ม" placeholder="ชื่อกลุ่ม"
                    onChange={(e) => edit(d.key, (x) => ({ ...x, name: e.target.value }))} />
                  <button className="grp-arrow" onClick={() => setDraft((ds) => move(ds, gi, -1))} disabled={gi === 0} title="เลื่อนกลุ่มขึ้น">▲</button>
                  <button className="grp-arrow" onClick={() => setDraft((ds) => move(ds, gi, 1))} disabled={gi === draft.length - 1} title="เลื่อนกลุ่มลง">▼</button>
                  <button className="grp-del" onClick={() => setDraft((ds) => ds.filter((x) => x.key !== d.key))}
                    title="ลบกลุ่มนี้ (โปรเจกต์ข้างในไม่หาย กลับไปอยู่ ไม่มีกลุ่ม)">🗑</button>
                </div>
                {d.projects.length === 0 && <div className="muted small grp-empty">ยังว่าง · เลือกโปรเจกต์จาก "{NO_GROUP}" ข้างล่างมาใส่</div>}
                {d.projects.map((n, pi) => (
                  <div key={n} className="grp-item">
                    <span className="grp-name" title={n}>{partLabel(n, d.name.trim())}</span>
                    <button className="grp-arrow" onClick={() => edit(d.key, (x) => ({ ...x, projects: move(x.projects, pi, -1) }))} disabled={pi === 0} title="เลื่อนขึ้น">▲</button>
                    <button className="grp-arrow" onClick={() => edit(d.key, (x) => ({ ...x, projects: move(x.projects, pi, 1) }))} disabled={pi === d.projects.length - 1} title="เลื่อนลง">▼</button>
                    {pickTo(n, d.key)}
                  </div>
                ))}
              </div>
            ))}
            <div className="grp-card none">
              <div className="grp-head"><b>{NO_GROUP}</b><span className="muted small">({loose.length})</span></div>
              {loose.length === 0 && <div className="muted small grp-empty">ทุกโปรเจกต์อยู่ในกลุ่มแล้ว</div>}
              {loose.map((n) => (
                <div key={n} className="grp-item">
                  <span className="grp-name" title={n}>{n}</span>
                  {draft.length > 0 ? pickTo(n, null) : <span className="muted small">กด + กลุ่มใหม่ ก่อน</span>}
                </div>
              ))}
            </div>
          </div>
        )}
        {(problem || err) && <div className="form-error small" style={{ marginTop: 8 }}>{problem || err}</div>}
        {leaving && dirty && <div className="warnbar small" style={{ marginTop: 8 }}><span>ยังไม่ได้บันทึก · กด ✕ อีกครั้งเพื่อทิ้งที่จัดไว้</span></div>}
        <div className="row-btns" style={{ marginTop: 12, justifyContent: "flex-end" }}>
          <button onClick={onClose}>ยกเลิก</button>
          <button className="proj-new" onClick={save} disabled={busy || !names || !!problem || !dirty}>{busy ? "กำลังบันทึก…" : "บันทึก"}</button>
        </div>
      </div>
    </div>
  );
}
