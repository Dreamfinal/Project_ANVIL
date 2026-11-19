/** "? อ่านภาพตอนรัน": how to read the board while a run goes (moved out of App.tsx, phase 7 item 97) */
export default function RunLegend({ onClose }: { onClose: () => void }) {
  return (
    <div className="legend" onClick={onClose}>
      <div className="lg-row"><b>อ่านภาพตอนรัน</b><span className="grow" /><button className="link small">ปิด</button></div>
      <div className="lg-row"><span className="crew inline"><span className="dots"><i style={{ background: "#168a7a" }} /><i style={{ background: "#3557c4" }} /></span><b>2</b><span className="s">⚡<b>3</b></span></span>
        ป้ายบนกล่อง: กี่เครื่อง (จุดสี = เครื่องไหน) และกี่ session ที่ทำพร้อมกันอยู่</div>
      <div className="lg-row"><span className="slot" style={{ ["--c" as string]: "#3557c4" }}><span className="f" style={{ width: "55%" }} /></span>
        ① กำลังทำ: 1 แถบ = 1 session สีของเครื่องที่ทำ แถบเต็มเมื่อใกล้เวลาเฉลี่ยของกล่อง</div>
      <div className="lg-row"><span className="slot done" /> ② ทำเสร็จ: ขึ้น ✓ เขียว</div>
      <div className="lg-row"><span className="lg-dot" /> ③ ไหลไปกล่องถัดไป: จุดวิ่งตามท่อครั้งเดียวแล้วหาย สีเดียวกับเครื่องที่ทำ</div>
      <div className="lg-row muted">สีของแต่ละเครื่องดูได้ในแท็บ "เครื่อง" ทางขวา</div>
      {/* phase 7 item 96: the pipes, one look one meaning */}
      <div className="lg-row lg-sub"><b>ท่อ</b></div>
      <div className="lg-row"><svg className="lg-pipe" width="40" height="12"><line x1="0" y1="6" x2="40" y2="6" stroke="#b1b1b7" strokeWidth="1.5" /><circle cx="26" cy="6" r="4.5" fill="#2e7d4f" /></svg>
        จุดใหญ่วิ่งเร็วครั้งเดียว = มีซองเพิ่งออกไป<b>ตอนนี้</b></div>
      {/* phase 7 item 170: green with beads = work in hand, grey again once it is done */}
      <div className="lg-row"><svg className="lg-pipe" width="40" height="12"><line x1="0" y1="6" x2="40" y2="6" stroke="#2e7d4f" strokeWidth="2" />
        <circle cx="12" cy="6" r="4.2" fill="#2e7d4f" stroke="#fff" strokeWidth="1.5" /></svg>
        เขียว + เม็ดวิ่งเรื่อยๆ = งานที่มาตามท่อนี้ กำลังทำหรือรอคิวอยู่ที่ปลายท่อ · ทั้งผังนิ่ง = จบรอบ หรือไม่มีเครื่องทำต่อ</div>
      <div className="lg-row"><svg className="lg-pipe" width="40" height="12"><line x1="0" y1="6" x2="40" y2="6" stroke="#b1b1b7" strokeWidth="1.5" /></svg>
        เทา = ไม่มีงานจากท่อนี้ค้างที่ปลายท่อ · มี "3 ซอง" สีเทา = รอบนี้ส่งไปแล้ว 3 ซอง ทำเสร็จหมดแล้ว</div>
      <div className="lg-row"><svg className="lg-pipe" width="40" height="12"><line x1="0" y1="6" x2="40" y2="6" stroke="#c98a1b" strokeWidth="1.5" strokeDasharray="6 4" /></svg>
        ส้มประ (นิ่ง) + "↺" = ท่อวนกลับ เส้นรอง ส่งงานย้อนไปทำใหม่ได้ตามจำนวนรอบที่ตั้ง</div>
      <div className="lg-row"><svg className="lg-pipe" width="40" height="12"><line x1="0" y1="6" x2="40" y2="6" stroke="#b1b1b7" strokeWidth="1.5" opacity="0.28" /></svg>
        จาง = วาล์วปิด ไม่มีอะไรผ่าน</div>
      <div className="lg-row muted">ชี้เมาส์ที่ท่อ จะบอกว่าท่อนั้นเป็นแบบไหน</div>
    </div>
  );
}
