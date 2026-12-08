import { useEffect, useState } from "react";
import { api, type FamilyTree as Tree, type TreeState } from "./api";

/** 🌳 Family tree (phase 7 item 270, owner 5 Dec 2026: "ไม่มีมุมมองเดินหน้า ว่าข่าวแม่แตกเป็นกี่ชิ้น ตอนนี้อยู่ไหน" →
 *  "เปลี่ยนชื่อเป็น family tree โดยตรงไปเลย สื่อสารง่ายกว่า"): shown inside 🧭 PathDialog. From where the piece's family
 *  started, every piece made of it, across factories, each with where it is now; the piece asked from is marked ★.
 *  Clicking a piece opens its own 🧭 way (open). A redo of a station (again) is said as such, not as a split. */
const STATE: Record<TreeState, [string, string]> = {
  wait: ["รอ", "lv-warning"], work: ["กำลังทำ", "lv-warning"], fail: ["พัง", "lv-error"], end: ["ถึงปลายทาง", "lv-ok"],
  stop: ["หยุดรอ", "lv-warning"], gone: ["ทิ้ง / ลบ", "muted"], sent: ["ส่งข้ามโรงงาน", "muted"],
};
const ORDER: TreeState[] = ["work", "wait", "stop", "fail", "end", "sent", "gone"];

export default function FamilyTree({ flow, piece, open }: { flow: string; piece: string; open: (flow: string, piece: string) => void }) {
  const key = `${flow}|${piece}`;
  const [got, setGot] = useState<{ key: string; tree: Tree | null; error?: string } | null>(null);
  useEffect(() => {
    let gone = false;
    api.familyTree(flow, piece)
      .then((tree) => { if (!gone) setGot({ key, tree }); })
      .catch((e: Error) => { if (!gone) setGot({ key, tree: null, error: e.message }); });
    return () => { gone = true; };
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  if (!got || got.key !== key) return <div className="muted">กำลังไล่ทั้งตระกูล…</div>;
  const tree = got.tree;
  // a Server started before this route existed answers "Not Found" (live vite reaches the page first)
  if (!tree) return <div className="form-error">ไล่ Family tree ไม่ได้: {got.error === "Not Found" || got.error === "ไม่รู้จักคำขอนี้"
    ? "Server ยังเป็นรุ่นก่อนมีปุ่มนี้ ต้องเปิด Server ใหม่ก่อน" : got.error}</div>;
  const s = tree.summary;
  const states = ORDER.filter((x) => s.states[x]);
  return (
    <div className="tree-wrap">
      <div className="small muted path-total">
        ทั้งตระกูล {s.nodes.toLocaleString()} ชิ้น{s.factories > 1 ? ` · ${s.factories} โรงงาน` : ""}
        {s.splits > 0 ? ` · แตกออกเป็นหลายชิ้น ${s.splits} ครั้ง` : ""}{s.again > 0 ? ` · ทำซ้ำ ${s.again} ครั้ง` : ""}
        {states.length > 0 && <> · ตอนนี้: {states.map((x, i) => <span key={x} className={STATE[x][1]}>{i ? " · " : ""}{STATE[x][0]} {s.states[x]}</span>)}</>}
        {" · "}เรียงจากต้นตระกูลลงมา ★ คือชิ้นที่เปิดอยู่ กดชิ้นไหนเพื่อดูเส้นทางของชิ้นนั้น
      </div>
      {tree.cut && <div className="path-cross small lv-warning">⋯ ตระกูลนี้ใหญ่เกิน 300 ชิ้น แสดงเฉพาะ 300 ชิ้นแรก</div>}
      <ul className="tree">
        <Branch tree={tree} id={tree.root} open={open} />
      </ul>
    </div>
  );
}

function Branch({ tree, id, open }: { tree: Tree; id: number; open: (flow: string, piece: string) => void }) {
  const n = tree.nodes[id];
  const parent = n.parent == null ? null : tree.nodes[n.parent];
  const mine = n.children.filter((c) => tree.nodes[c].parent === id);
  const also = n.children.filter((c) => tree.nodes[c].parent !== id);
  return (
    <li className={n.here ? "tree-here" : undefined}>
      {(!parent || parent.flow !== n.flow) && <div className="tree-flow small">{parent ? "⤵ ข้ามไป" : ""}โรงงาน <b>{n.flow}</b></div>}
      <div className="tree-node">
        <button className="link" onClick={() => open(n.flow, n.packet)} title="ดูเส้นทางของชิ้นนี้ (กด ← กลับ เพื่อกลับมาที่ Family tree)">
          {n.here && "★ "}<b>{n.label}</b>{n.port && <span className="muted"> → {n.port}</span>}
        </button>
        {n.again > 0 && <span className="badge warn small" title="สถานีนี้ทำชิ้นเดิมซ้ำ (กดรันใหม่ ↻ หรือทำต่อของที่คา) ไม่ใช่การแตกเป็นชิ้นใหม่">ทำซ้ำครั้งที่ {n.again + 1}</span>}
        {n.title && <span className="small tree-title">{n.title}</span>}
        {n.places.map((p, i) => <span key={i} className={`small tree-place ${STATE[p.state]?.[1] ?? "muted"}`}>
          {p.text}{p.n > 1 ? ` ×${p.n}` : ""}</span>)}
      </div>
      {(mine.length > 0 || also.length > 0) && (
        <ul className="tree">
          {mine.map((c) => <Branch key={c} tree={tree} id={c} open={open} />)}
          {also.map((c) => <li key={`a${c}`} className="small muted">↳ ต่อกับ {tree.nodes[c].label} (แสดงไว้ใต้อีกทางที่เข้ามาคู่กัน)</li>)}
        </ul>
      )}
    </li>
  );
}

