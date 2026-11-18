/** 💬 รายละเอียด of a box / gate / group on the board (phase 7 item 129, owner 18 Nov 2026: "เมื่อเอาเม้าท์ไปชี้ที่กล่องนั้น
 *  ค้างไว้ มันจะมีคำอธิบายตรงนี้ โผล่ขึ้นมา" · "ปุ่มดีเทล พอกดแล้ว มันจะ tongle ดีเทลขึ้นมาทุกกล่องเลย แบบคาเอาไว้").
 *
 *  Always drawn when there is a detail, and shown by the stylesheet only: the mouse resting on the box a moment, or the
 *  board having the class "show-details" (the 💬 button). So the button draws no box again, and the card floats outside
 *  the box: the box keeps its size and no pipe moves. It takes no clicks (the box under it still gets them). */
export default function NodeDetail({ text, place }: { text: string | undefined; place: "below" | "above" }) {
  if (!text?.trim()) return null;
  return <div className={`node-detail ${place}`}>{text.trim()}</div>;
}
