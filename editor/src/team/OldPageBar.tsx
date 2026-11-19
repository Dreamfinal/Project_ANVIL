/** the bar at the top of the team web when a newer one was uploaded (phase 7 item 162, team/fresh.ts) */
import { useOldPage } from "./fresh";

export default function OldPageBar() {
  const old = useOldPage();
  if (!old) return null;
  return (
    <div className="old-page-bar" role="alert">
      <span>🔄 <b>เว็บทีมมีรุ่นใหม่แล้ว</b> หน้านี้ยังเป็นรุ่นเก่า บางปุ่มอาจกดแล้วไม่ไป หรือขึ้นว่าเครื่องหัวหน้าปิด</span>
      <button className="primary" onClick={() => window.location.reload()}>โหลดหน้าใหม่</button>
    </div>
  );
}
