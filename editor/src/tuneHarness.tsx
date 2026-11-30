/** The tuning screen alone on tune-harness.html (phase 7 item 204), with a sample panel on a test Server, so the
 *  screen can be tried without opening a factory (opening a real one in the browser pane joins its live room).
 *  ?fake=20000 = a generated panel of that many controls (speed check). */
import { createRoot } from "react-dom/client";
import "./styles.css";
import { api } from "./api";
import TuneScreen from "./panel/TuneScreen";
import type { PanelDoc, PanelRef, ValuesDoc } from "./types";

const MD = `# บก.วางโครง
หน้าที่: รับข่าวดิบจากนักหาข่าว แล้ววางโครงเรื่องส่งต่อให้นักเขียนข่าวเศรษฐกิจ

# วิธีทำงาน
วางโครง 4 หัวข้อหลัก หัวข้อละ 2–3 ประเด็นย่อย
ย่อหน้าแรกเปิดด้วยผลกระทบต่อผู้อ่าน

# ข้อห้าม
ห้ามแต่งตัวเลขเอง
`;
const opt = (label: string, text: string) => ({ label, text });
const DOC: PanelDoc = {
  schema: "anvil-panel/1",
  group_order: ["ตรวจข้อเท็จจริง", "โครงเรื่อง", "ร่างโครงเร็ว", "Main", "เชื่อมข่าวเก่า", "ผู้อ่านเป้าหมาย"],
  controls: [
    { id: "missing", type: "select", name: "เมื่อข้อมูลสำคัญขาด", group: "ตรวจข้อเท็จจริง", default: "หยุดรอข้อมูล", help: "หยุดรอ = ไม่ร่างต่อจนกว่าข้อมูลครบ · ทำเครื่องหมาย = ใส่ [รอยืนยัน] แล้วไปต่อ",
      options: [opt("หยุดรอข้อมูล", "เมื่อข้อมูลสำคัญขาด ให้หยุดวางโครง แจ้งว่าขาดอะไร แล้วรอจนได้ข้อมูลครบ"),
        opt("ทำเครื่องหมายแล้วไปต่อ", "เมื่อข้อมูลสำคัญขาด ให้ใส่เครื่องหมาย [รอยืนยัน] ตรงจุดนั้น แล้ววางโครงต่อ")] },
    { id: "sources", type: "switch", name: "ที่มาของตัวเลข", group: "ตรวจข้อเท็จจริง", default: true,
      on: { text: "ตัวเลขทุกตัวต้องมีที่มากำกับ ถ้าหาที่มาไม่ได้ ห้ามใส่ตัวเลขนั้น" }, off: { text: "" } },
    { id: "detail", type: "steps", name: "ความละเอียด", group: "โครงเรื่อง", default: "กลาง", place: { replace: "วางโครง 4 หัวข้อหลัก หัวข้อละ 2–3 ประเด็นย่อย" },
      options: [opt("หัวข้อเดียว", "วางโครงเป็นหัวข้อหลักเดียว ไม่แตกประเด็นย่อย"), opt("สั้น", "วางโครง 3 หัวข้อหลัก หัวข้อละ 1 บรรทัด"),
        opt("กลาง", "วางโครง 4 หัวข้อหลัก หัวข้อละ 2–3 ประเด็นย่อย"), opt("ละเอียด", "วางโครง 5 หัวข้อหลัก หัวข้อละ 2–3 ประเด็นย่อย และบอกข้อมูลที่ต้องใช้"),
        opt("ละเอียดมาก", "วางโครง 6 หัวข้อหลัก หัวข้อละ 3–4 ประเด็นย่อย และบอกข้อมูลที่ต้องใช้ ที่มา และตัวเลขที่ต้องหาเพิ่ม")] },
    { id: "angles", type: "number", name: "จำนวนมุมข่าว", group: "โครงเรื่อง", min: 1, max: 5, default: 2, unit: "มุม", text: "คิดมุมเล่าข่าว {ค่า} มุม แล้วเลือกมุมที่ดีที่สุดมาวางโครง" },
    { id: "opening", type: "select", name: "เปิดเรื่องด้วย", group: "โครงเรื่อง", default: "ผลกระทบ", place: { replace: "ย่อหน้าแรกเปิดด้วยผลกระทบต่อผู้อ่าน" },
      options: [opt("ตัวเลข", "ย่อหน้าแรกเปิดด้วยตัวเลขที่สำคัญที่สุดของข่าว"), opt("ผลกระทบ", "ย่อหน้าแรกเปิดด้วยผลกระทบต่อผู้อ่าน"), opt("เหตุการณ์", "ย่อหน้าแรกเปิดด้วยเหตุการณ์ที่เพิ่งเกิด")] },
    { id: "assume", type: "switch", name: "ข้อมูลขาด → ตั้งสมมติฐานแล้วร่างต่อ", group: "ร่างโครงเร็ว", default: true,
      on: { text: "เมื่อข้อมูลสำคัญขาด ให้ตั้งสมมติฐานที่เป็นไปได้มากที่สุด แล้วร่างต่อทันที" }, off: { text: "" } },
    { id: "minutes", type: "number", name: "เวลาต่อชิ้น", group: "ร่างโครงเร็ว", min: 2, max: 15, default: 5, unit: "นาที", text: "ส่งโครงให้เสร็จภายใน {ค่า} นาที" },
    { id: "timeline", type: "switch", name: "ไทม์ไลน์ย้อนหลัง", group: "เชื่อมข่าวเก่า", default: true, on: { text: "ใส่ไทม์ไลน์ข่าวก่อนหน้าไว้ท้ายโครง" }, off: { text: "" } },
    { id: "readers", type: "multi", name: "กลุ่มผู้อ่าน", group: "ผู้อ่านเป้าหมาย", default: ["นักลงทุน", "คนทั่วไป"],
      options: [opt("นักลงทุน", "เขียนให้นักลงทุนอ่านรู้เรื่อง"), opt("เจ้าของ SME", "เขียนให้เจ้าของ SME อ่านรู้เรื่อง"), opt("คนทั่วไป", "เขียนให้คนทั่วไปอ่านรู้เรื่อง"), opt("คนทำนโยบาย", "เขียนให้คนทำนโยบายอ่านรู้เรื่อง")] },
    { id: "luck", type: "chance", name: "แทรกคำถามชวนคิด", group: "ผู้อ่านเป้าหมาย", default: 30, hit: { text: "ปิดโครงด้วยคำถามชวนคิด 1 ข้อ" }, miss: { text: "" } },
  ],
  clashes: [{ id: "k1", a: { control: "missing", values: ["หยุดรอข้อมูล"] }, b: { control: "assume", values: [true] },
    why: "เมื่อข้อมูลสำคัญขาด ข้างหนึ่งสั่งให้หยุดรอ อีกข้างสั่งให้ตั้งสมมติฐานแล้วร่างต่อ" }],
};
const MAIN: PanelDoc = { schema: "anvil-panel/1", controls: [
  { id: "m-tone", type: "steps", name: "ระดับภาษา", group: "Main", default: "กลาง",
    options: [opt("ทางการ", "ใช้ภาษาทางการแบบหนังสือพิมพ์ธุรกิจ"), opt("กลาง", "ใช้ภาษากลาง อ่านง่าย ไม่เป็นทางการเกินไป"), opt("เป็นกันเอง", "ใช้ภาษาเป็นกันเอง เหมือนเล่าให้เพื่อนฟัง")] },
  { id: "m-jargon", type: "switch", name: "อธิบายศัพท์เทคนิค", group: "Main", default: true, on: { text: "ศัพท์เทคนิคทุกคำ ให้มีคำอธิบายสั้นๆ ในวงเล็บ" }, off: { text: "" } },
] };
const VALUES: ValuesDoc = { schema: "anvil-panel-values/1", values: {}, presets: [], preset: null, off: [], paused: ["เชื่อมข่าวเก่า"] };

async function start() {
  const fake = Number(new URLSearchParams(location.search).get("fake") || 0);
  let md = MD, panel: PanelRef;
  if (fake) {
    const f = await api.panelFake(fake) as unknown as { agents_md: string; controls: PanelRef["controls"]; values: PanelRef["values"] };
    md = f.agents_md; panel = { controls: f.controls, values: f.values, count: fake };
  } else {
    await api.setPanelMain(await api.putJson(MAIN));
    panel = { controls: await api.putJson(DOC), values: await api.putJson(VALUES), count: DOC.controls.length };
  }
  const w = window as unknown as { __saved: PanelRef[] };
  w.__saved = [];
  createRoot(document.getElementById("root")!).render(
    <TuneScreen label="บก.วางโครง" agentsMd={md} panel={panel} locked={false} lockReason=""
      onSaved={(r) => w.__saved.push(r)} onClose={() => { document.body.dataset.closed = "1"; }} executor={undefined} />);
}
void start();
