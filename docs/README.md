# docs/ — สารบัญ

จัดใหม่ 8 ธ.ค. 2569 · ภาพรวมของระบบทั้งหมดดูที่ [คู่มือโปรเจกต์](../manual/update-2026-12-08/README.md) ก่อน

## ใช้อยู่ (แก้ตามของจริงเสมอ)

| ไฟล์ | คืออะไร | ใครแก้ |
|---|---|---|
| [DESIGN-phase8.md](DESIGN-phase8.md) | **บันทึกการออกแบบของงานใหม่** (เลขข้อต่อจาก 270) และของที่ยังค้างจริง | ทุก session ที่ทำข้อใหม่ |
| [DESIGN-phase7.md](DESIGN-phase7.md) | เฟส 7 (ปิดแล้ว): แบบของทีมต่อเครื่องหัวหน้า + **สรุปข้อ 0–270 ข้อละบรรทัด** ในหัวข้อ 11 · โค้ดที่เขียนว่า "phase 7 item N" ให้หาข้อ N ที่นี่ | ไม่แก้ต่อ (ยกเว้นแก้คำผิด) |
| [flow-format.md](flow-format.md) | รูปแบบไฟล์ผัง `anvil-flow/1` | เมื่อเปลี่ยน `editor/src/types.ts` หรือ `server/anvil/compile.py` |
| [guide-team-web.md](guide-team-web.md) | คู่มือเว็บทีม: อัปขึ้น Cloudflare และวิธีใช้ของหัวหน้ากับทีม | เมื่อหน้าจอทีมหรือขั้นอัปเปลี่ยน |
| [guide-worker.md](guide-worker.md) | คู่มือเจ้าของเครื่องรับงาน | เมื่อตัวติดตั้งหรือเครื่องรับงานเปลี่ยน |
| [handoff-ลบและคอมแพคฐานข้อมูล.md](handoff-ลบและคอมแพคฐานข้อมูล.md) | วิธีลบข้อมูลและ compact ฐานข้อมูลอย่างปลอดภัย + สภาพล่าสุด | AI ที่ดูแลการลบข้อมูล |

## ประวัติ (`archive/` — เก็บไว้อ่านย้อนหลัง ไม่แก้)

| ไฟล์ | คืออะไร |
|---|---|
| [archive/DESIGN-phase1.md](archive/DESIGN-phase1.md) | เฟส 1: ต่อกล่อง ต่อท่อ งานไหลได้จริง (6–7 พ.ย. 2569) |
| [archive/DESIGN-phase2.md](archive/DESIGN-phase2.md) | เฟส 2: เกตควบคุมการไหล + ไฟสถานะ |
| [archive/DESIGN-phase3.md](archive/DESIGN-phase3.md) | เฟส 3: แปะ Agent / Python ให้กล่อง · คลัง Agent รุ่นแรก |
| [archive/DESIGN-phase4.md](archive/DESIGN-phase4.md) | เฟส 4: แผงควบคุม Agent |
| [archive/DESIGN-phase5.md](archive/DESIGN-phase5.md) | เฟส 5: รันของจริง (Server · ฐานข้อมูล · เครื่องลูก · AI จริง) |
| [archive/DESIGN-phase6.md](archive/DESIGN-phase6.md) | เฟส 6: เว็บทีมรุ่นแรก (ส่งไฟล์ `.anvil` ไม่มีการรัน) |
| [archive/DESIGN-phase7-items-0-99.md](archive/DESIGN-phase7-items-0-99.md) | บันทึกเต็มของเฟส 7 ข้อ 0–99 |
| [archive/DESIGN-phase7-items-100-270.md](archive/DESIGN-phase7-items-100-270.md) | บันทึกเต็มของเฟส 7 ข้อ 100–270 |

- หน้าเดโม `docs/demo/`, จดหมาย `docs/ทดลองมุมข่าว/` และ `docs/examples/` ถูกลบแล้ว 8 ธ.ค. 2569 เพราะมีของจริงแทนแล้ว
  - ถ้าจำเป็นต้องดู ดูได้ใน git history ก่อนคอมมิทที่ลบ
- ลิงก์ในไฟล์ประวัติที่ชี้ไปของที่ลบแล้วจะเปิดไม่ได้ ตั้งใจปล่อยไว้ตามที่เขียนตอนนั้น
