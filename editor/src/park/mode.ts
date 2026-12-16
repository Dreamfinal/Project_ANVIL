/** 🏭 โหมดนิคม (phase 8 item 273, owner 14 Dec 2026: "ถ้าคลิ๊กที่โลโก Anvil ค้างไว้ 3วิ หน้าทั้งหน้าจะรีเฟรช แล้วเปลี่ยน
 *  เป็นโหมด 3d เห็นเป็นนิคมอุตสาหกรรม"). The page loads again as the estate instead of the board: the board is not there
 *  at all, so nothing done while walking can reach a flow. Kept per tab (sessionStorage): another tab keeps its board. */
const KEY = "anvil.park";
export const inPark = () => { try { return sessionStorage.getItem(KEY) === "1"; } catch { return false; } };
export function enterPark() {
  try { sessionStorage.setItem(KEY, "1"); } catch { return; } // no storage: loading again would only show the board
  window.location.reload();
}
export function leavePark() {
  try { sessionStorage.removeItem(KEY); } catch { /* ignore */ }
  window.location.reload();
}

/** the estates one can walk in: each is a 🗂 group of the project list, plus the factories its own send work to.
 *  The first one is the owner's pick; "นิคมอื่นๆค่อยว่ากัน" */
export type Estate = { name: string; group: string };
export const ESTATES: [Estate, ...Estate[]] = [{ name: "นิคมเฝ้าคู่แข่ง", group: "โรงงานเฝ้าคู่แข่ง" }];
