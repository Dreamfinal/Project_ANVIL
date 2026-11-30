# Handoff: ลบข้อมูลและ compact ฐานข้อมูลของ ANVIL

ไฟล์นี้สำหรับ AI ที่มาดูแลการลบข้อมูลและ compact ฐานข้อมูล อ่านให้จบก่อนลบอะไร และทำตาม AGENTS.md ด้วย (คุยกับคุณTop เป็นภาษาไทยง่ายๆ, คอมมิทเมื่อสั่งเท่านั้น, ห้าม push)
ไฟล์นี้เก็บแค่สภาพปัจจุบันและวิธีทำ ไม่จดประวัติ ทำอะไรเสร็จแล้วให้แก้ข้อ 5 ให้เป็นปัจจุบัน อย่าต่อตารางบันทึก

---

## 1. ข้อมูลอยู่ที่ไหน

- **MongoDB 8.0** เป็น replica set ชื่อ `rs0` มีเครื่องเดียว (`127.0.0.1:27027`) ต่อด้วย
  `MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)`
- **ฐานข้อมูลกลาง `anvil`**
  - `factory_dbs`: รายชื่อโรงงาน `{_id, name, db, created_at, deleted_at?}`
    - โรงงานที่ลบแล้วยังมีแถวอยู่ (มี `deleted_at` ชื่อลงท้าย "· ลบแล้ว xxxx") ตั้งใจเก็บไว้ บอกว่าเคยมีโรงงานนี้
    - โค้ดข้ามแถวพวกนี้ด้วย `store.LIVE` (ข้อ 184) จึงไม่เปิดหรือสร้างฐานของโรงงานที่ลบแล้วขึ้นมาใหม่
  - **คลังไฟล์ GridFS bucket `blobs`** (`blobs.files`, `blobs.chunks`) ตั้งชื่อไฟล์ด้วย sha256 ของเนื้อไฟล์ เป็นส่วนที่ใหญ่ที่สุด
- **ฐานข้อมูลของแต่ละโรงงาน `anvil_f_<key>`**: runs, jobs, packets, `edit_points` (จุดย้อนผัง ราว 2.4 MB ต่อจุด), `edit_log`
- **ไฟล์สำรอง** `data/backups/anvil-*.zip` ไฟล์ละราว 2 GB
  - **อัตโนมัติ** (`anvil-auto-*`): ทุก `ANVIL_BACKUP_HOURS` ชั่วโมง (ค่าเริ่มต้น 24, ราว 18:50 ทุกวัน) เก็บไว้ `ANVIL_BACKUP_KEEP` ไฟล์ (ค่าเริ่มต้น 7 ≈ 14 GB) ดิสก์ C: มี 99 GB
  - **กดเอง** (`anvil-manual-*`): ระบบไม่เคยลบให้ ต้องลบเอง

## 2. กติกาก่อนลบ (ห้ามข้าม)

1. **คุณTop เลือกขอบเขตเอง** บอกเป็นตัวเลข (กี่ชิ้น/กี่ MB) และบอกว่าเอาคืนไม่ได้ ห้ามขยายขอบเขตเอง
2. **ห้ามลบจุดใน 💾 ช่องบันทึก** (`edit_points` ที่มี `slot`) ถ้าจะลบต้องถามคุณTop ชัดๆ ก่อน
3. **ต้องมีไฟล์สำรองอายุไม่เกิน 24 ชั่วโมง** ก่อนลบไฟล์ในคลัง (คำสั่ง 🧹 ของ Server ก็เช็ก: `SWEEP_BACKUP_HOURS`)
4. **ลบไฟล์ในคลังผ่าน `server/anvil/blobs.py` เท่านั้น** (กฎ L5) ฟังก์ชันในนั้นไม่ลบไฟล์ที่เพิ่งถูกใช้ (`DROP_IDLE` 2 ชั่วโมง, `GRACE` 7 วันสำหรับตัวกวาด) และเช็กว่าไม่มีอะไรชี้ไฟล์นั้นอยู่ (`blobs._look`)
5. **ลบไฟล์สำรองเก่าได้เมื่อไฟล์ใหม่ผ่าน `backup.check` แล้ว** และต้องเหลืออย่างน้อยหนึ่งไฟล์
6. **ลบหรือ compact ตอนทุกเครื่องว่าง** (busy 0 จาก `GET /api/workers`) และเช็กในคำสั่งเดียวกับที่ลงมือ
   - "งานกำลังรัน" ให้ดูจาก `status` ที่ไม่ใช่ DONE/CANCELLED/FAILED/HELD/DEAD ห้ามดูจาก `lease` เพราะงาน DONE ยังมี `lease` ค้างอยู่
7. **ก่อนลบฐานเทสต์หรือ compact ต้องเช็กว่าไม่มี unittest รันอยู่** (session อื่นรันเทสต์บ่อย) ถ้ามีให้รอแบบเบื้องหลังจนจบ

## 3. ของที่ลบได้ และวิธีลบ

### ก. ไฟล์ในคลังที่ไม่มีใครใช้ (ข้อ 166)

- ดูก่อน (อ่านอย่างเดียว ราว 3 นาที): `curl -s http://127.0.0.1:8790/api/files/unused`
- ลบไฟล์ที่ไม่มีใครใช้เกิน 7 วัน:
  `curl -s -X POST http://127.0.0.1:8790/api/files/unused/delete -H "Content-Type: application/json" -d "{\"all\": true}"`
- ถ้าคุณTop สั่งลบไฟล์ที่ยังไม่ครบ 7 วันด้วย ให้ใช้สคริปต์ 6.3 (`grace=blobs.DROP_IDLE`)
- ยังไม่มีปุ่มในหน้าจอ และยังไม่ทำงานเองตามเวลา (เคยเสนอให้กวาดต่อท้ายการสำรองอัตโนมัติ คุณTop ยังไม่ได้ตัดสินใจ)

### ข. ชิ้นงานและงานที่กดลบใน 📦 งานคา

- การกดลบแค่ทำเครื่องหมาย: packets ได้ `deleted: true`, jobs ที่ HELD ได้ `status: CANCELLED, deleted: true` (`stock.delete`)
- ลบออกจากฐานได้เลยเมื่อคุณTop เลือก (`stock._still_there` ถือว่าชิ้นที่หายเท่ากับชิ้นที่ลบ) ใช้สคริปต์ 6.2
- หลังลบ ไฟล์แนบของชิ้นพวกนั้นจะกลายเป็นไฟล์ที่ไม่มีใครใช้ (ข้อ ก.)

### ค. ฐานเทสต์ที่ค้าง (`anvil_test_*`, `probe_life`)

- ดูอายุด้วยสคริปต์ 6.1 แล้วลบด้วย `c.drop_database(name)` หลังเช็กกติกาข้อ 2.7 ในคำสั่งเดียวกัน

### ง. ฐานทั้งก้อนของโรงงานที่ลบแล้ว

- `store.retire` ไม่ลบฐานของโรงงาน แค่เปลี่ยนชื่อในรายชื่อ ฐานจึงยังมีรอบรัน งาน ชิ้นงาน และกันไม่ให้ตัวกวาดลบไฟล์ที่ฐานนั้นชี้
- ตอนนี้โรงงานที่ลบแล้วทั้ง 46 แห่งไม่มีฐานเหลือแล้ว ถ้ามีโรงงานถูกลบเพิ่ม **ต้องถามคุณTop ก่อน** แล้วใช้สคริปต์ 6.4
- ลบแล้ว ถ้าเอาโฟลเดอร์ของโรงงานคืนจากถังขยะ จะได้แค่ผัง ไม่มีประวัติรอบรันเก่า

### จ. ประวัติการแก้ของโรงงานที่ยังใช้อยู่

- `history.trim` เก็บทุกจุดของ 2 วันล่าสุด (ไม่เกิน 300 จุด) ก่อนหน้านั้นเก็บจุดสุดท้ายของแต่ละวัน**ตลอดไป** จึงโตวันละไม่เกิน 1 จุดต่อโรงงาน (จุดละ 2–10 MB)
- **คุณTop ต้องการให้เก็บแค่ 💾 ช่องบันทึก** (22 พ.ย. 2569: "เก็บไว้แค่ slot ที่คนๆนั้นจงใจบันทึกไว้ก็พอ", บันทึก "ใครแก้อะไร" ก็ "เคลียเลย ฉันชอบคลีนๆ")
  - ลบด้วยสคริปต์ 6.7 ได้เมื่อคุณTop สั่ง ยังไม่ได้แก้ `trim` ให้ทำเองอัตโนมัติ (ถ้าจะแก้ต้องจดข้อใหม่ใน `docs/DESIGN-phase7.md` และวางแผนให้คุณTop ดูก่อน)
- **ห้ามใช้ `blobs.drop` ลบไฟล์ของจุดเอง** มันไม่เช็กโรงงานอื่น (โรงงานที่ก๊อปมาอาจชี้ไฟล์ผังเดียวกัน) ให้ลบจุดก่อน แล้วใช้ `blobs._look` หาไฟล์ที่ไม่มีอะไรชี้ (สคริปต์ 6.7)
- `edit_log` แถว key `tool:<id>` เป็นตัวกันเขียนซ้ำของ 🧰 เครื่องมือ AI ของทีม (`toolchange._done`) ลบตอนที่ไม่มีคำขอค้าง (`change_requests.state` ไม่ใช่ done/failed/stopped) เท่านั้น

### ฉ. ของที่ไม่ได้อยู่ในสถานะลบ แต่กินดิสก์

- **oplog** (`local.oplog.rs`) ราว 965 MB เพดาน 2,174 MB มีที่ว่างข้างในใช้ซ้ำเอง
  - MongoDB ไม่ยอมให้เล็กกว่า 990 MB คุณTop เลือก "ปล่อยไว้เหมือนเดิม" ห้ามเปลี่ยนโดยไม่ถามใหม่
- **`data/mongod.log`** ไม่มีอะไรตัดให้ โตราว 300 MB ต่อวัน ส่วนใหญ่เป็นบรรทัดสร้างและลบฐานเทสต์ (index build, dropDatabase) จาก session ที่รันเทสต์
  - ตัดได้โดยไม่ต้องปิด Server: `c.admin.command("logRotate")` MongoDB จะเปลี่ยนชื่อไฟล์เดิมเป็น `mongod.log.<เวลา>` แล้วเริ่มไฟล์ใหม่ จากนั้นลบไฟล์ที่เปลี่ยนชื่อ
  - คุณTop สั่งตัดแล้วเมื่อ 23 พ.ย. 01:12 (ลบไป 1.2 GB)
- **`data/db/diagnostic.data`** ราว 256 MB MongoDB จำกัดขนาดเอง ไม่ต้องทำอะไร
- **collection `before10d_*` / `before145_*`** ในฐานกลาง (ของเดิมก่อนย้ายข้อมูล) รวมราว 2 MB ไม่คุ้มลบ

## 4. Compact (คืนที่ดิสก์ให้ Windows)

- ลบข้อมูลแล้วดิสก์ไม่ลดเอง WiredTiger เก็บที่ว่างไว้ใช้กับข้อมูลใหม่ ถ้าแค่ไม่อยากให้โตต่อ ไม่ต้อง compact
- **compact จะไม่คืนอะไรถ้าที่ว่างต่ำกว่าราว 20% ของไฟล์** เช็กด้วยสคริปต์ 6.1 (ส่วน free space) ก่อนเสมอ
- ไฟล์ในคลังถูกบีบอัดอยู่แล้ว ลบไฟล์ 166 MB ได้ที่ว่างในฐานราว 50 MB
- สั่งได้โดยไม่ต้องปิด Server แต่หนักเครื่อง ต้องใส่ `force=True` (เครื่องเดียวเป็น primary ไม่ใส่จะถูกปฏิเสธ code 20) ใช้สคริปต์ 6.5
- **ลบฐานหรือ collection ทั้งก้อน ได้ดิสก์คืนทันที** ไม่ต้อง compact
- compact ไม่ทำให้ไฟล์สำรองเล็กลง (ไฟล์สำรองเก็บข้อมูล ไม่เก็บที่ว่าง)

## 5. สภาพล่าสุด (26 พ.ย. 2569 17:45 หลังลบรอบล่าสุด)

- ชิ้นงาน/งานที่ขึ้นลบ 0 (ลบ 156+2 เมื่อ 26 พ.ย. 17:37) · ฐานเทสต์ 0 · ฐานของโรงงานที่ลบแล้ว 0 (3 โรงงานทดลองที่ลบ 25 พ.ย. ยังมีในไฟล์สำรอง 25 พ.ย.)
- ประวัติการแก้: 26 พ.ย. 17:37 ลบจุดอัตโนมัติ 209 จุด + บันทึก "ใครแก้อะไร" 5,610 แถว (สคริปต์ 6.7 เต็ม ไม่ใช่ `--points-only`) + ไฟล์ผัง 169 ไฟล์ (305 MB ก่อนบีบ) เหลือ 💾 43 ช่อง · จุดอัตโนมัติโตราว 100–200 จุดต่อวัน
- กวาดไฟล์ในคลังที่ไม่มีอะไรใช้เกิน 7 วัน (`blobs.sweep`) 72 ไฟล์ 7 MB · อีก ~240 ไฟล์ยังไม่ถึง 7 วัน
- **ข่าวที่ทีมลบมักไม่เหลือให้กวาด:** ชิ้นงานที่ขึ้นลบเล็กมาก (156 ชิ้น 0.2 MB) ที่กินที่คือไฟล์ในคลัง และไฟล์ที่ใช้อยู่จริงคือ 2.65 GB ก่อนบีบ (30,310 ไฟล์)
- compact 26 พ.ย. 17:45: **ไม่ได้ทำ** ที่ว่างใน `blobs.chunks` แค่ 65 MB จาก 1,394 MB (ต่ำกว่า 20%) dryRun ตอบ 0 · ที่ว่างที่ได้จากการลบจะถูกใช้กับข้อมูลใหม่ก่อน ฐานจึงโตช้าลงแต่ดิสก์ไม่เพิ่ม · compact ก่อนหน้า: 26 พ.ย. 01:40 1301 → 1171 MB · ครั้งหน้า dryRun แค่ `blobs.chunks` ก็พอ (ทุก collection ใช้ ~15 นาที ได้ผลแค่ตัวนี้)
- ไฟล์สำรองเหลือ `anvil-auto-20261126-195106.zip` (2.9 GB, snapshot, ผ่าน `backup.check` ใน 97 วินาที) ไฟล์เดียว · ลบ `anvil-auto-20261125-193357.zip` (2.8 GB) เมื่อ 26 พ.ย. 23:22 ตามที่คุณTop สั่ง · 3 โรงงานทดลองที่ลบ 25 พ.ย. จึงไม่มีในไฟล์สำรองแล้ว · ดิสก์ C: ว่าง 27 GB
- **ไฟล์ในคลังแยกตามชนิด (26 พ.ย. 23:00, ก่อนบีบ):** รูป ~200 MB (372 ไฟล์) · PDF/หน้าเว็บใน 📄 คลังเอกสาร ~280 MB (213 ฉบับ, เก็บโดยตั้งใจ) · ข้อมูลของรอบรันที่ผ่านมา (jobs/packets) ~1.9 GB คือก้อนใหญ่สุด · ผังรุ่นเก่า (flow_versions) ~300 MB · ลบรอบรันเก่าต้องออกแบบก่อน (ยังไม่มีทางปลอดภัย)
- **รอบ 27 พ.ย. 18:25** (คุณTop เลือกทั้ง 4 อย่าง รอเครื่องคุณนุว่างก่อน): ชิ้นงานที่ขึ้นลบ 627 ชิ้น (465 ใน "เฝ้า 1 เฝ้าคู่แข่ง") · ฐานเทสต์ 58 อัน · จุดย้อนอัตโนมัติ 287 จุด + บันทึก 4,466 แถว + ไฟล์ผัง 241 ไฟล์ (219 MB ก่อนบีบ) เหลือ 💾 38 ช่อง · ตัด `mongod.log` (ลบ 628 MB) · compact dryRun 0 MB ไม่ได้บีบ · โรงงานเพิ่มเป็น 39 แห่ง (off 1–5, เฝ้า 1–5) จุดย้อนจึงโตเร็วขึ้น
- **รอบ 28 พ.ย. 22:12** (คุณTop เลือกทั้ง 4 อย่าง + ไฟล์สำรอง 26/27 พ.ย.): ชิ้นงานที่ขึ้นลบ 95 ชิ้น + งานยกเลิก 1 (ชุด เฝ้า 1–5) · ฐานเทสต์ 1 · จุดย้อนอัตโนมัติ 125 จุด (มากสุด "ทดลอง competitor" 59 จุด) + บันทึก 1,050 แถว + ไฟล์ผัง 117 ไฟล์ (153 MB ก่อนบีบ) เหลือ 💾 38 · ตัด `mongod.log` 141 MB · ลบ `anvil-auto-20261126-195106.zip` + `anvil-auto-20261127-195753.zip` (6 GB) · เหลือ `anvil-auto-20261128-200913.zip` (3.3 GB, ผ่าน `backup.check`) + `anvil-manual-20261128-151906.zip` (3.3 GB, มีคนกดเอง ไม่ได้ลบ) · ดิสก์ C: 18 → 24 GB · compact dryRun 0 MB
- **ไฟล์สำรองตั้งแต่ 27 พ.ย. ได้ `"snapshot": false` ทุกไฟล์** (26 พ.ย. ยังเป็น true) คือ MongoDB รักษาภาพฐาน ณ เวลาเดียวไว้ไม่ไหว (`SNAPSHOT_LOST` 239/246 ใน `backup.py`) จึงอ่านแบบธรรมดา ถ้ามีงานรันระหว่างสำรอง ส่วนต่างๆ อาจเป็นคนละเวลา · **สาเหตุ (ลองอ่านแบบเดียวกับ `_write` ในภาพเดียว ไม่เขียนไฟล์ 28 พ.ย. 22:30):** ตารางกลาง 1 วินาที · ฐานของโรงงาน 157 วินาที · ไฟล์ในคลังหลุดที่ 299 วินาที code 239 SnapshotTooOld (MongoDB `minSnapshotHistoryWindowInSeconds` = 300) · พอหลุดแล้ว `make_backup` เริ่มใหม่ทั้งชุด เวลาจึงเป็นราวสองเท่า (26 พ.ย. 5:12 นาที ผ่าน · 28 พ.ย. 12:43 นาที ไม่ผ่าน) · ทางแก้ที่เสนอ: ไฟล์ในคลังตั้งชื่อตามเนื้อ (sha256) ไม่เปลี่ยนเลย ให้เอารายชื่อจากในภาพ แต่คัดลอกเนื้อไฟล์นอกภาพ (รอคุณTop ตกลง)
- **รอบ 29 พ.ย. 02:36** (คุณTop เลือก: จุดย้อน + บันทึกการแก้ + ชิ้นงานที่ขึ้นลบ + `mongod.log` + ตามหาฐานชั่วคราวและตัวเลขที่กดล้างแล้วกดคืนได้): ชิ้นงานที่ขึ้นลบ 4 · **งานที่ตัวเลขถูกกดล้าง (`stats_cleared`) 117 งาน ลบทิ้งทั้งหมด** (ไม่ใช่สำเนา คือบันทึกงานจริงที่ติดป้ายซ่อน 100 งานยังเป็นที่มาของชิ้นงานที่อยู่ คุณTop เลือกลบทั้งหมด) · **สำเนาเก่าตอนย้ายแยกโรงงาน `before10d_*` 10 กอง + `before145_memory_hits` (1.9 MB)** drop แล้ว (`store.migrate` ดูจาก settings `split_10d` ไม่ได้ดูกองเหล่านี้) · จุดย้อน 70 จุด + บันทึก 771 แถว + ไฟล์ผัง 15 ไฟล์ (20 MB) เหลือ 💾 42 · ตัด `mongod.log` 87 MB · ไม่ลบ: `anvil_tunetest` (Server ทดลองแผง 🎛 ใน `.claude/launch.json`), `local` 964 MB (บันทึกการเปลี่ยนแปลงของ MongoDB เอง) · เลข "รอบที่" ในหน้าตัวเลขของกล่องนับใหม่จาก 1 หลังล้าง (`queue.box_rounds` นับเฉพาะรอบที่กล่องยังแสดง)
- **รอบ 30 พ.ย. 09:21 (เชคใหญ่)** คุณTop เลือก: จุดย้อน + บันทึกการแก้ + ฐานเทสต์ที่ค้าง + ไฟล์สำรองอัตโนมัติ 28 พ.ย. · ไม่เลือก: ชิ้นงานที่ขึ้นลบ (237 ชิ้น + งาน 17 ตอนจบ), `mongod.log` 161 MB, ไฟล์ในคลังที่ไม่มีใครใช้ (เกิน 7 วัน 75 ไฟล์ 1.2 MB · ยังไม่ถึง 7 วัน 1,683 ไฟล์ 199 MB), ไฟล์สำรองที่มีคนกดเอง 28 พ.ย. · ทำ: จุดย้อน 191 จุด + บันทึก 2,149 แถว + ไฟล์ผัง 156 ไฟล์ (192 MB) เหลือ 💾 43 · ฐานเทสต์ `test_piece_path_*` 2 ฐาน (ชื่อไม่ขึ้นต้น `anvil_test_` ตัวลบเดิมจึงไม่เห็น ให้ดูทุกฐานที่ไม่อยู่ในรายชื่อโรงงาน) · ลบ `anvil-auto-20261128-200913.zip` (3.3 GB) หลัง `anvil-auto-20261129-202449.zip` ผ่าน `backup.check` (`"snapshot": true` ชุดแรกของข้อ 205) · ดิสก์ C: 21 → 24 GB · ที่ว่างใน `blobs.chunks` 6 MB ไม่ต้อง compact · **ไม่ต้องลบเอง:** 🧰 `change_requests` (104 MB) หมดอายุเองหลังจบ 7 วัน (TTL `finished_at`) · ไม่มีทางลบที่ปลอดภัย: `flow_versions` 202 MB, รอบรันเกิน 7 วัน 649 รอบ, `data/news-scout-pilot` 451 MB (ที่ทำงานของบันไดคิด/ตรวจสูตร2)
- เรื่องที่ยังรอคุณTop: ข้อ 3.ก (กวาดอัตโนมัติ), 3.จ (ให้ `trim` เก็บแค่ 💾 เองไหม), 3.ฉ (ให้ตัด `mongod.log` เองตามเวลาไหม)

## 6. สคริปต์

วางไว้ใน scratchpad ของ session ตัวเอง แล้วรันจาก `server/`:
`PYTHONIOENCODING=utf-8 PYTHONPATH=. .venv/Scripts/python.exe <ไฟล์>` (Bash) · ทุกตัวต่อ `MongoClient(URI, tz_aware=True, serverSelectionTimeoutMS=3000)` โดย `URI = "mongodb://127.0.0.1:27027/?directConnection=true"`

### 6.1 สำรวจ (อ่านอย่างเดียว)

```python
# READ ONLY: what is marked deleted, test databases, free space inside the data files, backups, disk.
import shutil, time
from pathlib import Path
from pymongo import MongoClient
MB = 1024 * 1024
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
there = set(c.list_database_names())
regs = list(c.anvil.factory_dbs.find())
gone = [r for r in regs if r.get("deleted_at")]
print(f"factories live {len(regs)-len(gone)} · deleted {len(gone)} · deleted that still have a database "
      f"{[r['name'] for r in gone if r['db'] in there]}")
for r in regs:
    if r.get("deleted_at") or r["db"] not in there:
        continue
    f = c[r["db"]]
    p = f.packets.count_documents({"deleted": True}); j = f.jobs.count_documents({"deleted": True})
    run = f.jobs.count_documents({"status": {"$nin": ["DONE", "CANCELLED", "FAILED", "HELD", "DEAD"]}})
    if p or j or run:
        print(f"  {r['name']}: pieces deleted {p} · jobs deleted {j} · jobs not finished {run}")
for n in sorted(x for x in there if x.startswith("anvil_test_") or x == "probe_life"):
    s = c[n].command("dbStats"); print(f"  test db {n} {(s['storageSize']+s['indexSize'])/MB:.1f} MB")
rows = []
for n in there:
    for coll in c[n].list_collection_names():
        try:
            s = c[n].command("collStats", coll)
        except Exception:
            continue
        free = s.get("wiredTiger", {}).get("block-manager", {}).get("file bytes available for reuse", 0)
        rows.append((free, s.get("storageSize", 0), f"{n}.{coll}"))
for free, size, name in sorted(rows, reverse=True)[:5]:
    print(f"  free {free/MB:.0f} / {size/MB:.0f} MB ({100*free/size if size else 0:.0f}%) {name}")
for p in sorted(Path(r"C:\Users\win11\Desktop\ANVIL\data\backups").glob("*.zip")):
    print(f"  backup {p.name} {p.stat().st_size/1024**3:.1f} GB {(time.time()-p.stat().st_mtime)/3600:.0f} h old")
print(f"disk C: free {shutil.disk_usage('C:\\').free/1024**3:.1f} GB")
```

เครื่องว่างไหม: `curl -s http://127.0.0.1:8790/api/workers` · มีเทสต์รันอยู่ไหม (PowerShell):
`(Get-CimInstance Win32_Process -Filter "name='python.exe'" | Where-Object { $_.CommandLine -match 'unittest' }).Count`

### 6.2 ลบชิ้นงานและงานที่ขึ้นลบ (เช็ก busy 0 ก่อนในคำสั่งเดียวกัน)

```python
# Remove pieces and jobs marked deleted in the live factories. Deleted jobs are only the HELD ones stock.py cancelled
# (status CANCELLED); anything else marked deleted is left and reported.
from pymongo import MongoClient
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
there = set(c.list_database_names())
for r in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}}):
    if r["db"] not in there:
        continue
    f = c[r["db"]]
    odd = f.jobs.count_documents({"deleted": True, "status": {"$ne": "CANCELLED"}})
    p = f.packets.delete_many({"deleted": True}).deleted_count
    j = f.jobs.delete_many({"deleted": True, "status": "CANCELLED"}).deleted_count
    if p or j or odd:
        print(f"{r['name']}: pieces {p} · jobs {j}" + (f" · LEFT {odd} deleted jobs not CANCELLED" if odd else ""))
```

### 6.3 กวาดไฟล์ที่ไม่มีใครใช้ แม้ยังไม่ครบ 7 วัน (เฉพาะเมื่อคุณTop สั่ง)

```python
# Sweep unused files with a 2-hour grace (blobs.DROP_IDLE) instead of 7 days. Stops unless no machine is busy,
# no job is unfinished, and a backup younger than 24 h exists (the files are in it).
import json, sys, time, urllib.request
from pathlib import Path
from pymongo import MongoClient
from anvil import blobs
ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
busy = [x["name"] for x in w if x.get("busy")]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
there = set(c.list_database_names())
live = [r for r in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}}) if r["db"] in there]
running = sum(c[r["db"]].jobs.count_documents({"status": {"$nin": ["DONE", "CANCELLED", "FAILED", "HELD", "DEAD"]}})
              for r in live)
ages = [(time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data" / "backups").glob("*.zip")]
print(f"busy {busy} · jobs unfinished {running} · newest backup {min(ages, default=999):.1f} h")
if busy or running or not ages or min(ages) > 24:
    sys.exit("ABORT")
reg = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg.get("projects", {}).values()
                                       if isinstance(e, dict) and e.get("path")]
print(json.dumps(blobs.sweep(c["anvil"], places, grace=blobs.DROP_IDLE), ensure_ascii=False))
```

ถ้ามีงานค้างคิว (READY) นานๆ ที่ไม่มีเครื่องหยิบ สคริปต์จะหยุด ให้บอกคุณTop ก่อน อย่าแก้สถานะงานเอง

### 6.4 ลบฐานทั้งก้อนของโรงงานที่ลบแล้ว (เฉพาะเมื่อ busy 0 และคุณTop เลือกแล้ว)

```python
# Drop the database of every factory marked deleted that still has one, then delete the stored files only those
# databases named: ones nothing else names now (blobs._look, no grace) and not used in the last DROP_IDLE.
# The registry rows stay. Only when no machine is busy.
import json, sys, urllib.request
from datetime import timedelta
from pathlib import Path
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument
from pymongo import MongoClient
from anvil import blobs
ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
MB = 1024 * 1024
w = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=10).read())
if [x for x in w["workers"] if x.get("busy")]:
    sys.exit("NOTHING DONE: machines busy")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
db = c["anvil"]
there = set(c.list_database_names())
regs = list(db.factory_dbs.find())
live_dbs = {r["db"] for r in regs if not r.get("deleted_at")}
gone = [r for r in regs if r.get("deleted_at") and r["db"] in there]
for r in gone:
    assert r["db"].startswith("anvil_f_") and "· ลบแล้ว" in r["name"] and r["db"] not in live_dbs, r
print("to drop:", [r["name"] for r in gone])
known = {d["filename"] for d in db[blobs.FILES].find({}, {"filename": 1})}
cand: set[str] = set()
raw = CodecOptions(document_class=RawBSONDocument)
for r in gone:
    f = c[r["db"]]
    for coll in f.list_collection_names():
        if not coll.startswith("system."):
            for doc in f.get_collection(coll, codec_options=raw).find({}, batch_size=500):
                blobs._shas_in(doc.raw, known, cand)
blobs._named_in_files(db, cand, known)
for r in gone:
    c.drop_database(r["db"])
reg_file = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg_file.get("projects", {}).values() if e.get("path")]
_, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"length": 1})}
cut = blobs._now() - blobs.DROP_IDLE
done = [fid for fid in doomed if fid in files and blobs._delete_if_idle(db, fid, cut)]
print(f"dropped {len(gone)} · files deleted {len(done)} ({sum(files[f].get('length') or 0 for f in done)/MB:.1f} MB)")
```

### 6.5 Compact (เฉพาะเมื่อ busy 0, ไม่มีเทสต์รัน และที่ว่างเกิน 20%)

```python
import json, sys, time, urllib.request
from pymongo import MongoClient
MB = 1024 * 1024
w = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=10).read())
if [x for x in w["workers"] if x.get("busy")]:
    sys.exit("NOT COMPACTED: machines busy")
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", serverSelectionTimeoutMS=3000)["anvil"]
for coll in ("blobs.chunks", "blobs.files"):
    s = db.command("collStats", coll); before = s["storageSize"] + s["totalIndexSize"]; t = time.time()
    db.command("compact", coll, force=True)  # the one member is the primary: compact refuses there without force
    s = db.command("collStats", coll)
    print(f"{coll}: {before/MB:.0f} -> {(s['storageSize']+s['totalIndexSize'])/MB:.0f} MB in {time.time()-t:.0f} s")
```

### 6.6 สำรองใหม่และตรวจ

- สำรอง: `curl -s -m 900 -X POST http://127.0.0.1:8790/api/backups` (ราว 1–2 นาที, สั่งซ้ำระหว่างนั้นได้ 409) ผลควรมี `"snapshot": true`
- ตรวจ (ใน `server/`): `.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'.'); from pathlib import Path; from anvil import backup; print(backup.check(Path(r'<ไฟล์>')))"`

### 6.7 ลบประวัติการแก้ เก็บแค่ 💾 (เฉพาะเมื่อคุณTop สั่ง · ไม่ใส่ `--do` = นับอย่างเดียว)

```python
# Owner 22 Nov 2026: "ลบให้หมด" edit points + "เคลียเลย" edit log, "เก็บไว้แค่ slot ที่คนๆนั้นจงใจบันทึกไว้".
# In every live factory: delete every edit point that is not in a 💾 slot, and every edit_log row. Then delete the
# flow files those points held, only ones nothing names any more (blobs._look, no grace) and not used in the last
# DROP_IDLE (blobs._delete_if_idle). Stops unless no machine is busy, no team-tool change is half done, and a backup
# younger than 24 h exists. Pass --do to delete; without it, counts only.
import json, sys, time, urllib.request
from datetime import timedelta
from pathlib import Path
from pymongo import MongoClient
from anvil import blobs
DO = "--do" in sys.argv
MB = 1024 * 1024
ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
busy = [x["name"] for x in w if x.get("busy")]
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
db = c["anvil"]
there = set(c.list_database_names())
live = [r for r in db.factory_dbs.find({"deleted_at": {"$exists": False}}) if r["db"] in there]
open_req = {}
for r in live:
    f = c[r["db"]]
    if "change_requests" in f.list_collection_names():
        n = f.change_requests.count_documents({"state": {"$nin": ["done", "failed", "stopped"]}})
        if n:
            open_req[r["name"]] = n
ages = [(time.time() - p.stat().st_mtime) / 3600 for p in (ROOT / "data" / "backups").glob("*.zip")]
print(f"busy {busy} · team-tool changes not finished {open_req} · newest backup {min(ages, default=999):.1f} h")
if busy or open_req or not ages or min(ages) > 24:
    sys.exit("ABORT")
size = {d["filename"]: d.get("length") or 0 for d in db[blobs.FILES].find({}, {"filename": 1, "length": 1})}
cand, tp, tl, ts = set(), 0, 0, 0
for r in live:
    f = c[r["db"]]
    pts = list(f.edit_points.find({"slot": {"$exists": False}}, {"sha": 1}))
    keep = {p["sha"] for p in f.edit_points.find({"slot": {"$exists": True}}, {"sha": 1})}
    nl = f.edit_log.count_documents({})
    ns = f.edit_points.count_documents({"slot": {"$exists": True}})
    cand |= {p["sha"] for p in pts} - keep
    tp += len(pts); tl += nl; ts += ns
    if pts or nl or ns:
        print(f"  {r['name']}: points {len(pts)} · log rows {nl} · 💾 kept {ns}")
        if DO:
            f.edit_points.delete_many({"_id": {"$in": [p["_id"] for p in pts]}})
            f.edit_log.delete_many({})
print(f"points {tp} · log rows {tl} · 💾 kept {ts} · candidate files {len(cand)} ({sum(size.get(s, 0) for s in cand)/MB:.0f} MB)")
if not DO:
    sys.exit("count only; pass --do")
reg = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg.get("projects", {}).values()
                                       if isinstance(e, dict) and e.get("path")]
_, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"length": 1})}
mine = [fid for fid in doomed if fid in files]
cut = blobs._now() - blobs.DROP_IDLE
done = [fid for fid in mine if blobs._delete_if_idle(db, fid, cut)]
print(f"files deleted {len(done)} ({sum(files[x].get('length') or 0 for x in done)/MB:.0f} MB) · "
      f"named elsewhere {len(files) - len(mine)} · used in the last {blobs.DROP_IDLE} kept {len(mine) - len(done)}")
```

## 7. หลุมที่เคยตก

- **`compact` ถูกปฏิเสธบน primary** ต้องใส่ `force=True`
- **อ่านใน snapshot session แล้ว `listCollections` ถูกปฏิเสธ (code 72)** ให้ list collection ก่อนเปิด snapshot (ดู `blobs._named_in_databases`)
- **`blobs.have()` ทำเครื่องหมาย `used_at` ทุกชั่วโมงที่มีคนเช็ก** ไฟล์ที่ถูกเช็กบ่อยจึงไม่ถูกกวาด (ตั้งใจ)
- **อย่า compact ตอนรัน `test_runtime`** เทสต์ใช้ MongoDB ตัวเดียวกันและจะช้าจนล้ม
- **ใน PowerShell `$` ในคำสั่ง `-c` ถูกกลืน** ให้เขียนสคริปต์ลงไฟล์หรือใช้ Bash
- **รันสคริปต์ที่ `import anvil` แล้วได้ `ModuleNotFoundError`** ต้องรันจาก `server/` พร้อม `PYTHONPATH=.`
- **เครื่องนี้ไม่มี `wmic` แล้ว (29 พ.ย.)** คำสั่ง `wmic ... | grep -c unittest` ได้ 0 เสมอ ตัวรอจึงไม่เห็นเทสต์ที่รันอยู่ · ใช้ `count_tests.ps1` (`Get-CimInstance Win32_Process`) และถือว่าอ่านไม่ได้ = ไม่ว่าง
