import { useEffect, useState } from "react";
import { loadMember, updateMyMachine, wakeMachine, type MyMachine } from "./member";

/** ⟳ อัพเดท the member's own receiving machine (phase 7 item 130, owner 18 Nov 2026: "ถ้ามันมีแจ้งเตือนว่าต้องอัพเดทก่อน
 *  พอกดปุ่มปุ๊บ มันจะอัพเดทได้เลย" · "เอาไปวางไว้ข้างๆปุ่มรันเลย ถ้ามีอัพเดท ไม่มีอัพเดท ก็จะไม่มีปุ่มงอกขึ้นมา"): a button
 *  beside ▶ รัน on the team web, there only while the machine runs older files than the owner's machine has. */
export default function MachineUpdate({ worker, say, onAsked }: {
  worker: MyMachine | null | undefined; say: (m: string) => void; onAsked: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const updating = !!worker?.updating;
  // while it updates: ask again every 5 s, so the button goes away as soon as the new files answer
  useEffect(() => {
    if (!updating) return;
    const t = window.setInterval(onAsked, 5000);
    return () => window.clearInterval(t);
  }, [updating, onAsked]);
  if (!worker?.kit || worker.kit === "current") return null;
  if (updating) {
    return <button className="run-btn" disabled
      title={worker.online ? "ทำงานที่ค้างอยู่ให้เสร็จก่อน แล้วโหลดรุ่นใหม่และเปิดใหม่เอง" : "เครื่องรับงานปิดอยู่: เปิดเครื่องรับงานแล้วอัพเดทเอง"}>
      ⟳ กำลังอัพเดท…</button>;
  }
  const go = async () => {
    if (worker.kit === "reinstall") {
      // installed before machines could update themselves: the installer once more (it lives on the first page)
      say("เครื่องรับงานรุ่นนี้อัพเดทเองไม่ได้ · ติดตั้งใหม่ครั้งเดียวที่ ไฟล์ ▾ → หน้าแรก → ติดตั้งใหม่ · ครั้งต่อไปกดอัพเดทตรงนี้ได้เลย");
      return;
    }
    const m = loadMember();
    if (!m) return;
    setBusy(true);
    try {
      await updateMyMachine(m);
      if (!worker.online) wakeMachine(); // Windows: the machine opens without a window and updates (a Mac: the desktop icon)
      say(worker.online ? "กำลังอัพเดทเครื่องรับงาน · ทำงานที่ค้างให้เสร็จก่อน แล้วโหลดรุ่นใหม่และเปิดใหม่เอง"
        : "กำลังเปิดเครื่องรับงานเพื่ออัพเดท (ถ้าเบราว์เซอร์ถาม ให้กด \"เปิด\") · Mac: เปิดจากไอคอน \"เปิดเครื่องรับงาน ANVIL\" บนเดสก์ท็อป");
      onAsked();
    } catch (e) { say(`อัพเดทไม่ได้: ${(e as Error).message}`); }
    setBusy(false);
  };
  return <button className="run-btn" disabled={busy} onClick={go}
    title="มีเครื่องรับงานรุ่นใหม่ · กดแล้วเครื่องทำงานที่ค้างให้เสร็จ โหลดรุ่นใหม่ แล้วเปิดใหม่เอง ไม่ต้องติดตั้งใหม่">
    {busy ? "⟳ กำลังสั่ง…" : "⟳ อัพเดท"}</button>;
}
