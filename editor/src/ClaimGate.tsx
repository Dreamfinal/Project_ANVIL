/** 🎫 จองคิว, the claim gate (phase 7 item 191; owner 25 Nov 2026: "กล่องนี้ไม่ว่าจะตั้งรันกี่ session มันก็จะไม่สนใจ มันจะ
 *  รันครั้งละ 1 เท่านั้น" · "อันนึงมันใช้เชคซ้ำ อีกอันมันใช้จองคิว … แยกกล่องจะดีกว่า" · "อย่าลืมทำคำอธิบายให้แต่ละโหมดด้วยอะ
 *  ไม่งั้นคนใช้จะงง"): its settings and how to use it. It writes into the buckets of 🛢 ถังจำ (MemoryGate.tsx), so the
 *  bucket picker, the bucket's contents and "which one to pick" are shared. Server: anvil/memory.py claim */
import { useEffect, useState } from "react";
import { api, type ClaimListView } from "./api";
import { BucketField, BucketView, Modal, WhichGate, useBuckets } from "./MemoryGate";
import { NumInput } from "./NumInput";
import { TEAM } from "./team/mode";
import type { GateConfig } from "./types";

const MAX_TAKE = 50;

export function ClaimFields({ c, cfg }: { c: GateConfig; cfg: (p: Partial<GateConfig>) => void }) {
  const buckets = useBuckets();
  const [guide, setGuide] = useState(false);
  const [look, setLook] = useState(false);
  const bucket = c.bucket?.trim() ?? "";
  const days = c.within_days ?? 30;
  return (<>
    <div className="row-btns">
      <button className="primary" onClick={() => setGuide(true)}>📖 วิธีใช้</button>
      {!TEAM && bucket && <button onClick={() => setLook(true)}>🛢 เปิดดูในถัง</button>}
    </div>
    <div className="muted small">แจกของจากรายการให้หลายงานโดยไม่หยิบชนกัน · อยากเช็กของทีละชิ้นว่าเคยเห็นไหม ใช้ 🛢 ถังจำ</div>

    <BucketField c={c} cfg={cfg} buckets={buckets} example="หัวข่าวที่แจกไปแล้ว" />

    <div className="field"><label>รายการให้เลือกอยู่ในค่าชื่อ</label>
      <input value={c.list ?? ""} placeholder="เช่น ranking หรือ candidates" onChange={(e) => cfg({ list: e.target.value })} />
      <div className="muted small">ค่าที่เป็นรายการ <code>[ … ]</code> ในค่าที่แนบมากับชิ้นงาน หรือในไฟล์ <code>.json</code> ของชิ้นนั้น · ชี้ข้างในด้วยจุดได้ เช่น <code>board.ranking</code> · หยิบตามลำดับในรายการ ตัวแรกก่อน</div>
    </div>

    <div className="field"><label>แต่ละตัวในรายการ ดูว่าเป็นตัวไหนจากค่าชื่อ</label>
      <input value={c.key ?? ""} placeholder="เช่น url หรือ story_key (เว้นว่างได้)" onChange={(e) => cfg({ key: e.target.value })} />
      <div className="muted small">ค่านี้ตรงกัน = ตัวเดียวกัน (ลิงก์เทียบแบบไม่สน https:// www. และ utm_) · เว้นว่าง = ใช้ทั้งตัวรายการ เหมาะกับรายการที่เป็นข้อความธรรมดา</div>
    </div>

    {/* phase 7 item 262 (owner 4 Dec 2026, group ryt9: "ตัวอัพเดทรายชื่อ" apart, "ควรเริ่มรันจากเกตจองได้ ฉันจะได้ส่ง 10 session
        ไปลุยหยิบงานในคิวไปทำ") */}
    <div className="field">
      <label><input type="checkbox" style={{ width: "auto" }} checked={!!c.keep} onChange={(e) => cfg({ keep: e.target.checked || undefined })} />
        {" "}📋 เก็บรายชื่อไว้ แจกทีละชิ้นให้กล่องหลังเกต</label>
      <div className="muted small">{c.keep
        ? "รายการที่ไหลเข้ามา = อัปเดตรายชื่อของเกตนี้ (แทนของเดิม) · รอบที่ติ๊กกล่องหลังเกตไว้ด้วย แจกต่อให้เองจนหมด · รอบที่มีแค่กล่องก่อนเกต เก็บรายชื่อไว้อย่างเดียว · รอบ 📡 เฝ้ากล่อง ที่กล่องหลังเกต หยิบไปทำทีละตัวเอง · หรือกด ▶ แจกงาน บนเกต (หรือรันกรุ๊ปที่เริ่มที่เกตนี้) ก็ได้ · แต่ละงานได้ตัวที่ยังว่าง 1 ตัว ตั้งกี่ session ก็ได้ไม่หยิบซ้ำกัน · รายชื่อหมด รอบหยุดเอง ไม่มีชิ้นออกขา หมดคิว"
        : "ไม่ติ๊ก = รายการที่ไหลเข้ามาถูกหยิบทันทีตามจำนวนข้างล่าง ตัวรายการไปกับชิ้นนั้นครั้งเดียว"}</div>
    </div>

    <div className="field"><label>{c.keep ? "แต่ละงานที่ขอ ได้กี่ตัว" : "ของ 1 ชิ้นที่เข้ามา หยิบกี่ตัว"}</label>
      <NumInput min={1} max={MAX_TAKE} value={c.take ?? 1} onChange={(n) => cfg({ take: n })} />
      <div className="muted small">ตัวที่หยิบได้ออกขา "ได้คิว" ตัวละชิ้น · อยากให้หลายงานได้คนละตัว ตั้ง 1 แล้วเปิดหลาย session ที่การรัน</div>
    </div>

    <div className="field"><label>นับว่าจองอยู่ภายในกี่วัน</label>
      <div className="mem-bucket-row">
        <NumInput min={0} value={days} onChange={(n) => cfg({ within_days: n })} />
        <span className="small">{days === 0 ? "ตลอด (หยิบแล้วไม่มีวันว่างอีก)" : days === 1 ? "24 ชั่วโมงล่าสุด" : "วันล่าสุด"}</span>
      </div>
      <div className="muted small">จองไว้นานกว่านี้ ถือว่าว่าง หยิบได้อีก</div>
    </div>

    {guide && <ClaimGuide onClose={() => setGuide(false)} />}
    {look && bucket && <BucketView bucket={bucket} onClose={() => { setLook(false); buckets.load(); }} />}
  </>);
}

/** a list going in, the free ones out one by one, the taken ones left */
function GuidePicture() {
  return (
    <svg viewBox="0 0 520 230" className="mem-pic" role="img" aria-label="ภาพตัวอย่าง: รายการหัวข่าวเข้าเกตจองคิว ตัวที่ยังว่างออกขาได้คิวทีละชิ้น ถ้าไม่เหลือออกขาหมดคิว">
      <defs><marker id="claim-ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#888780" /></marker></defs>
      <rect x="10" y="70" width="140" height="90" rx="8" className="mem-pic-box" />
      <text x="80" y="92" textAnchor="middle" className="mem-pic-t">รายการหัวข่าว</text>
      <text x="80" y="112" textAnchor="middle" className="mem-pic-s">1. เรื่อง A (มีคนหยิบแล้ว)</text>
      <text x="80" y="130" textAnchor="middle" className="mem-pic-s">2. เรื่อง B</text>
      <text x="80" y="148" textAnchor="middle" className="mem-pic-s">3. เรื่อง C</text>
      <path d="M150 115 H196" stroke="#888780" strokeWidth="1.6" fill="none" markerEnd="url(#claim-ar)" />
      <path d="M200 92 H300 V106 A8 8 0 0 0 300 124 V138 H200 V124 A8 8 0 0 0 200 106 Z" className="mem-pic-can" />
      <text x="250" y="112" textAnchor="middle" className="mem-pic-t">จองคิว</text>
      <text x="250" y="130" textAnchor="middle" className="mem-pic-s">หยิบ 1 ตัว</text>
      <text x="332" y="98" className="mem-pic-s">ได้คิว</text>
      <text x="332" y="142" className="mem-pic-s">หมดคิว</text>
      <path d="M300 100 H326 V52 H356" stroke="#1D9E75" strokeWidth="1.8" fill="none" markerEnd="url(#claim-ar)" />
      <path d="M300 130 H326 V180 H356" stroke="#D85A30" strokeWidth="1.8" fill="none" markerEnd="url(#claim-ar)" />
      <rect x="360" y="26" width="150" height="54" rx="8" className="mem-pic-box" />
      <text x="435" y="49" textAnchor="middle" className="mem-pic-t">ทำข่าว</text>
      <text x="435" y="68" textAnchor="middle" className="mem-pic-s">ได้เรื่อง B (ข้าม A)</text>
      <rect x="360" y="154" width="150" height="54" rx="8" className="mem-pic-box dup" />
      <text x="435" y="177" textAnchor="middle" className="mem-pic-t">ไม่มีเรื่องว่าง</text>
      <text x="435" y="196" textAnchor="middle" className="mem-pic-s">บอกเหตุใน _data.json</text>
    </svg>
  );
}

export function ClaimGuide({ onClose }: { onClose: () => void }) {
  return (
    <Modal onClose={onClose} wide>
        <h3>📖 วิธีใช้เกตจองคิว</h3>
        <p className="small">เกตนี้เป็น <b>ตัวแจกคิว</b>: ของที่เข้ามามีรายการให้เลือก เกตหยิบตัวแรกๆ ที่ยังไม่มีใครหยิบ จดลงถังว่าถูกจองแล้ว แล้วส่งออกขา <b>ได้คิว</b> ตัวละชิ้น · ถ้าไม่เหลือตัวว่าง ออกขา <b>หมดคิว</b> พร้อมเหตุผล · ทำที่ Server ทันที ไม่ใช้ AI ไม่เสียโควตา</p>
        <p className="small"><b>เปิดกี่ session ก็ไม่หยิบชนกัน:</b> ทุก session หยิบผ่านเกตนี้ทีละคิว ถ้าสองงานจะหยิบตัวเดียวกันในเวลาเดียวกัน งานที่ช้ากว่าจะเห็นว่าตัวนั้นถูกจองแล้ว และหยิบตัวถัดไปแทน</p>
        <GuidePicture />
        <WhichGate />

        <h4>ตั้งค่า 5 ขั้น</h4>
        <ol className="small mem-steps">
          <li><b>ลากเกต "จองคิว"</b> จากแถบชิ้นส่วน หมวด "ข้อมูล" มาวาง แล้วต่อท่อจากกล่องที่ส่งรายการเข้าขา "เข้า"</li>
          <li><b>เลือกถัง</b> หรือกด "+ ถังใหม่" · เกตจองคิวหลายตัว (หรือหลายโรงงาน) ที่ใช้ถังเดียวกัน จะไม่หยิบตัวเดียวกัน</li>
          <li><b>บอกว่ารายการอยู่ตรงไหน</b> เช่น <code>ranking</code> · กล่องก่อนหน้าต้องเรียงรายการตามที่อยากได้มาก่อน ตัวแรกถูกหยิบก่อน</li>
          <li><b>บอกว่าแต่ละตัวดูว่าเป็นตัวไหนจากอะไร</b> เช่น <code>url</code> · สองตัวที่ค่านี้ตรงกันถือเป็นตัวเดียวกัน</li>
          <li><b>ตั้งว่าหยิบกี่ตัว</b> และ <b>จองไว้กี่วัน</b> แล้วต่อขา "ได้คิว" ไปกล่องที่ทำงานต่อ · ขา "หมดคิว" ไปที่พักงาน หรือไม่ต่อก็ได้</li>
        </ol>

        <h4>ตัวอย่าง</h4>
        <table className="small mem-table"><tbody>
          <tr><td>แจกหัวข่าวให้หลาย session</td><td>รายการ <code>ranking</code> · ดูจาก <code>story_key</code> · หยิบ 1 ตัว · จอง 1 วัน · เปิด 3 session = ได้ 3 เรื่องไม่ซ้ำ</td></tr>
          <tr><td>แจกลูกค้าให้พนักงานขาย</td><td>รายการ <code>customers</code> · ดูจาก <code>phone</code> · หยิบ 5 ตัว · จอง 30 วัน</td></tr>
          <tr><td>แจกหัวข้อบทความ</td><td>รายการ <code>topics</code> (ข้อความธรรมดา) · ไม่ต้องใส่ค่าที่ดู · หยิบ 1 ตัว · จองตลอด (0)</td></tr>
        </tbody></table>

        <h4>กล่องถัดไปได้อะไร</h4>
        <p className="small">ชิ้นที่ได้คิวมีค่าของตัวที่หยิบได้ (เช่น <code>url</code>, <code>title</code>) รวมกับค่าเดิมที่แนบมา (ยกเว้นตัวรายการ) และบันทึกของเกตใน <code>_data.json</code> เช่น</p>
        <pre className="mem-code">{`"จองคิว": {
  "ถัง": "หัวข่าวที่แจกไปแล้ว",
  "รายการ": "ranking",
  "ทั้งหมด": 8,
  "มีคนหยิบไปแล้ว": 1,
  "ได้ตัวที่": 2,
  "ได้": "เรื่อง B"
}`}</pre>
        <p className="small">ชิ้นที่หมดคิวคือชิ้นเดิมทั้งชิ้น พร้อม <code>"เหตุ"</code> เช่น "ทุกตัวในรายการมีคนหยิบไปแล้ว"</p>

        <h4 className="mem-limit-title">⚠ ข้อจำกัด</h4>
        <ul className="small mem-limits">
          <li><b>จองทันทีที่หยิบ:</b> ถ้ากล่องหลังเกตพัง ตัวนั้นยังนับว่าถูกจองจนพ้นจำนวนวันที่ตั้ง · อยากให้หยิบได้อีก เปิดดูในถังแล้วเอารายการนั้นออก</li>
          <li><b>เทียบแบบตรงกันเท่านั้น</b> ไม่มี "คล้ายกัน" · ข่าวเดียวกันที่เขียนคนละถ้อยคำ เกตนี้ถือเป็นคนละตัว ใช้ 🛢 ถังจำ แบบคล้ายกันช่วยกรองก่อนหรือหลัง</li>
          <li><b>ตัวในรายการที่ไม่มีค่าที่ตั้งให้ดู</b> ไม่ถูกหยิบ · ใน _data.json บอกว่ามีกี่ตัว</li>
          <li><b>ไฟล์ของชิ้นที่เข้ามาไม่ได้ตามไป</b> กับชิ้นที่ได้คิว (มันคือรายการทั้งชุด) · ชิ้นที่ได้คิวมีแค่ค่า · ของที่กล่องถัดไปต้องใช้ ให้ใส่ไว้ในแต่ละตัวของรายการ</li>
          <li><b>รายการต้องอยู่ในค่าที่แนบมา</b> หรือในไฟล์ .json ไม่เกิน 2 MB (อ่าน 3 ไฟล์แรกของชิ้นงาน)</li>
          <li>เปิดดูและลบของในถังได้เฉพาะ ANVIL ของหัวหน้า · สมาชิกทีมเลือกถังและตั้งค่าเกตได้</li>
        </ul>
        <div className="row-btns"><button className="primary" onClick={onClose}>เข้าใจแล้ว</button></div>
    </Modal>
  );
}

/** 📋 ดูรายชื่อ of a 🎫 จองคิว gate that keeps its list (phase 7 item 266; owner 5 Dec 2026, 1.2 จองคิว · แจกข่าว ryt9
 *  after clearing its bucket: "ไอตรงนั้นมันเซพไว้ตรงไหน ทำไมมันกดดูก็ไม่ได้ กดลบก็ไม่ได้"): the list sits in the gate,
 *  not in the bucket · each item handed out already or still free · 🗑 ล้างรายชื่อ (the bucket stays). */
export function ClaimListDialog({ flow, gate, label, canClear, say, onCleared, onClose }: {
  flow: string; gate: string; label: string; canClear: boolean;
  say: (m: string) => void; onCleared: () => void; onClose: () => void;
}) {
  const [view, setView] = useState<ClaimListView | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { api.claimList(flow, gate).then(setView).catch((e) => setError((e as Error).message)); }, [flow, gate]);
  const clear = async () => {
    if (!view) return;
    if (!window.confirm(`ล้างรายชื่อ ${view.n.toLocaleString()} ตัวที่ ${label} เก็บไว้?\nถังจองไม่ถูกแตะ · ▶ แจกงาน จะแจกไม่ได้จนกว่ากล่องก่อนหน้าส่งรายชื่อชุดใหม่มา\nเอาคืนไม่ได้`)) return;
    setBusy(true);
    try {
      const r = await api.claimListClear(flow, gate);
      say(`ล้างรายชื่อของ ${label} แล้ว ${r.deleted.toLocaleString()} ตัว`);
      onCleared(); onClose();
    } catch (e) { say(`ล้างรายชื่อไม่ได้: ${(e as Error).message}`); }
    finally { setBusy(false); }
  };
  return (
    <Modal onClose={onClose} wide>
      <h3>📋 รายชื่อที่ {label} เก็บไว้</h3>
      <div className="hint">รายชื่อนี้อยู่ในตัวเกต ไม่ได้อยู่ในถัง · ถังจำแค่ว่าตัวไหนแจกไปแล้ว ล้างถัง = ทุกตัวกลับมาว่าง แต่รายชื่อยังอยู่
        · รายชื่อชุดใหม่ที่กล่องก่อนหน้าส่งมา จะแทนชุดนี้ทั้งชุด</div>
      {error && <div className="form-error small">{error}</div>}
      {!view && !error && <div className="muted small">กำลังโหลด…</div>}
      {view && (<>
        <div className="small" style={{ margin: "6px 0" }}>
          ทั้งหมด <b>{view.n.toLocaleString()}</b> ตัว · ยังว่าง <b>{view.free.toLocaleString()}</b> · แจกไปแล้ว {view.items.filter((r) => r.taken).length.toLocaleString()}
          {view.more > 0 && ` (นับจาก ${view.items.length.toLocaleString()} ตัวแรก)`}
          {view.at && <span className="muted"> · ได้รายชื่อเมื่อ {new Date(view.at).toLocaleString("th-TH", { dateStyle: "short", timeStyle: "short" })}</span>}
        </div>
        {view.items.length === 0 ? <div className="muted small">ไม่มีรายชื่อเก็บไว้</div> : (
          <div style={{ maxHeight: "55vh", overflow: "auto" }}>
            <table className="small mem-table"><tbody>
              {view.items.map((r) => (
                <tr key={r.n} className={r.taken || r.no_key ? "muted" : undefined}>
                  <td>{r.n}</td>
                  <td>{r.no_key ? "⚪ ไม่มีค่าที่ใช้ดู" : r.taken ? "✔ แจกแล้ว" : "🟢 ว่าง"}</td>
                  <td>{r.label}{r.key && r.key !== r.label && <div className="muted">{r.key}</div>}</td>
                </tr>
              ))}
            </tbody></table>
            {view.more > 0 && <div className="muted small">… อีก {view.more.toLocaleString()} ตัว</div>}
          </div>
        )}
      </>)}
      <div className="row-btns">
        {canClear && !!view?.n && <button className="danger" disabled={busy} onClick={clear}>🗑 ล้างรายชื่อ</button>}
        <span className="grow" />
        <button onClick={onClose}>ปิด</button>
      </div>
    </Modal>
  );
}
