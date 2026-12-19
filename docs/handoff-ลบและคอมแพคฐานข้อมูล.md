# Handoff: ลบข้อมูลและ compact ฐานข้อมูลของ ANVIL

ไฟล์นี้สำหรับ AI ที่มาดูแลการลบข้อมูลและ compact ฐานข้อมูล อ่านให้จบก่อนลบอะไร และทำตาม AGENTS.md ด้วย (คุยกับคุณTop เป็นภาษาไทยง่ายๆ, คอมมิทเมื่อสั่งเท่านั้น, ห้าม push)
ไฟล์นี้เก็บแค่สภาพปัจจุบันและวิธีทำ ไม่จดประวัติ ทำอะไรเสร็จแล้วให้แก้ข้อ 5 ให้เป็นปัจจุบัน อย่าต่อตารางบันทึก

- **ตรวจกับโค้ดและฐานจริง 13 ธ.ค. 2569** (สคริปต์ 6.8 เพิ่ม 15 ธ.ค.) (ชื่อ collection, เลขจำกัด, คำสั่ง, ขนาด)
  - สคริปต์ 6.1 และ 6.7, 6.8 (แบบนับอย่างเดียว) เป็นตัวที่ลองได้โดยไม่ลบอะไร · 6.2, 6.3, 6.4 **ไม่มีโหมดลองดู** รันเมื่อไหร่ลบเมื่อนั้น
- ตัวเลขสภาพปัจจุบันอยู่ที่ข้อ 5 ที่เดียว

---

## 1. ข้อมูลอยู่ที่ไหน

- **MongoDB 8.0** เป็น replica set ชื่อ `rs0` มีเครื่องเดียว (`127.0.0.1:27027`) ต่อด้วย
  `MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)`
- **ฐานข้อมูลกลาง `anvil`** (ของที่ทุกโรงงานใช้ร่วม)
  - `factory_dbs`: รายชื่อโรงงาน `{_id, name, db, created_at, deleted_at?, off?, off_at?, off_by?, run_at?, renamed_at?}`
    - โรงงานที่ลบแล้วยังมีแถวอยู่ (มี `deleted_at` ชื่อลงท้าย "· ลบแล้ว <key>") ตั้งใจเก็บไว้ บอกว่าเคยมีโรงงานนี้
    - โค้ดข้ามแถวพวกนี้ด้วย `store.LIVE` (ข้อ 184) และ `store.for_flow` ไม่เปิดให้ (ข้อ 280) จึงไม่สร้างฐานของโรงงานที่ลบแล้วขึ้นมาใหม่
    - โรงงานที่กด ⏸ ปิดโรงงาน (`off: true`, ข้อ 251) **ยังเป็นโรงงานที่ใช้อยู่** แค่ไม่รัน ห้ามลบฐานของมัน
    - แถวที่ชื่อลงท้าย "· เก่า <key>" (ทำโดย `store.rename` ตอนตั้งชื่อใหม่ทับชื่อเก่า) ไม่มี `deleted_at` สคริปต์จึงนับเป็นโรงงานที่ยังอยู่ ถ้าจะลบต้องถามคุณTop ก่อน
  - **คลังไฟล์ GridFS bucket `blobs`** (`blobs.files`, `blobs.chunks`) ตั้งชื่อไฟล์ด้วย sha256 ของเนื้อไฟล์ เป็นส่วนที่ใหญ่ที่สุด
  - ที่ใช้ร่วมอื่นๆ เช่น `workers`, `members`, `settings`, `factory_inbox` (📥 ของที่ส่งข้ามโรงงาน), `memory_buckets` / `memory_entries` / `memory_keys` (🛢 ถังจำ ใช้ร่วมทุกโรงงานตามชื่อถัง), `agent_past`, `doc_store` / `doc_urls` / `doc_wanted` (📄 คลังเอกสาร), `tool_uploads`, `run_presets`, `flow_schedules`, `run_groups`, `gate_controls` (สวิตช์วาล์ว), `read_links` (🔗 ลิงก์อ่าน), `comment_requests`, `team_made`, `share_imports`, `flow_renames` (ชื่อเก่า → ชื่อใหม่ของโรงงาน), `notice`
- **ฐานข้อมูลของแต่ละโรงงาน `anvil_f_<key>`** รายชื่อเต็มอยู่ที่ `store.FACTORY_COLLECTIONS` (นอกรายชื่อนั้นยังมี `about` แถวเดียว บอกว่าฐานนี้เป็นของโรงงานไหน `store.ABOUT`)
  - งานของรอบรัน: `runs`, `jobs`, `packets`, `join_buffers`, `gate_held`, `gate_timers`, `gate_seen`, `series_locks`, `series_done`, `receipts`, `box_counters`, `memory_hits`, `claim_lists` (📋 รายชื่อของเกต 🎫 จองคิว, ข้อ 262)
  - ผังและประวัติ: `flow_versions`, `edit_points` (จุดย้อนผัง แถวเล็ก ตัวผังเก็บเป็นไฟล์ในคลัง จุดละราว 2–10 MB ก่อนบีบ), `edit_log`
  - ของคนและของทีม: `notes`, `note_hist`, `stock_log` (🕘 ใครทำอะไรที่กล่อง), `agents` / `agents_undo` (📚 คลัง Agent ของโรงงาน, ข้อ 203), `change_requests` / `box_past` (🧰 เครื่องมือ AI ทีม, 🛡 รุ่นเก่าของกล่อง), `about`
- **ด่านในโค้ด vs สคริปต์**
  - Server ใช้ `store.CentralDB` ซึ่งปฏิเสธชื่อในรายการข้างบนด้วย `WrongDatabase` ถ้าเรียกจากฐานกลาง
  - **สคริปต์ในข้อ 6 ต่อ `MongoClient` ตรงๆ ไม่มีด่านนี้**: `c.anvil.jobs` จะได้ collection ว่างเงียบๆ ต้องเข้าฐานโรงงานด้วย `c[r["db"]]` เสมอ
  - กฎ Lint (L4, L5) ตรวจแค่โค้ดใน `server/` สคริปต์ใน scratchpad ไม่ถูกตรวจ ต้องทำตามกติกาข้อ 2 เอง
- **ไฟล์สำรอง** `data/backups/anvil-*.zip`
  - **อัตโนมัติ** (`anvil-auto-*`): ทำเมื่อไฟล์อัตโนมัติล่าสุดอายุครบ `ANVIL_BACKUP_HOURS` ชั่วโมง (ค่าเริ่มต้น 24) เช็กทุก 10 นาที (`api._backup_loop`)
    - เวลาจึงเลื่อนช้าลงทุกวัน (1 ธ.ค. 20:54 → 12 ธ.ค. 22:41) ใช้เวลาราว 9 นาที
    - เก็บไว้ `ANVIL_BACKUP_KEEP` ไฟล์ (ค่าเริ่มต้น 2 ตั้งแต่ 16 ธ.ค. 2569 เดิม 7, `backup.AUTO_KEEP`) ที่เก่ากว่านั้นลบเอง (`backup.prune`)
  - **กดเอง** (`anvil-manual-*`) และ **ก่อนย้อนข้อมูล** (`anvil-before-restore-*`): ระบบไม่เคยลบให้ ต้องลบเอง
  - ข้างในมีทุกฐานในรายชื่อ `factory_dbs` รวมโรงงานที่ลบแล้วที่ฐานยังอยู่ (`backup._collections`)
  - แต่ละฐานอ่านจากภาพของตัวเอง แล้วค่อยคัดลอกไฟล์ในคลังทีหลัง (ข้อ 205) ช่อง `"snapshot"` ใน manifest บอกว่าอ่านแบบไหน (`false` = MongoDB รักษาภาพไม่ไหว `backup.SNAPSHOT_LOST` จึงอ่านใหม่แบบธรรมดาทั้งชุด)
  - ย้อนข้อมูล (`anvil_cli.py restore <zip>` ตอน Server ปิด) **ลบฐานโรงงานทุกฐานก่อน** (`store.drop_all`) แล้วใส่ของในไฟล์กลับ โรงงานที่ลบฐานไปแล้วแต่ยังอยู่ในไฟล์สำรอง จะกลับมา

## 2. กติกาก่อนลบ (ห้ามข้าม)

1. **คุณTop เลือกขอบเขตเอง** บอกเป็นตัวเลข (กี่ชิ้น/กี่ MB) และบอกว่าเอาคืนไม่ได้ ห้ามขยายขอบเขตเอง
2. **ห้ามลบจุดใน 💾 ช่องบันทึก** (`edit_points` ที่มี `slot`) ถ้าจะลบต้องถามคุณTop ชัดๆ ก่อน
3. **ต้องมีไฟล์สำรองอายุไม่เกิน 24 ชั่วโมง** ก่อนลบไฟล์ในคลัง (ยกเว้นตัวลบรูปที่ใช้เสร็จแล้ว `pictures.py` ข้อ 283 ซึ่งลบตามชั่วโมงที่ตั้งไว้ที่กล่อง) (คำสั่ง 🧹 ของ Server ก็เช็ก: `SWEEP_BACKUP_HOURS` ใน `api.py` นับไฟล์สำรองทุกแบบ)
4. **ลบไฟล์ในคลังผ่าน `server/anvil/blobs.py` เท่านั้น** (กฎ L5)
   - `sweep` เช็กว่าไม่มีอะไรชี้ไฟล์นั้นอยู่ (`blobs._look`) และไม่ลบไฟล์ที่ใช้ภายใน `GRACE` (7 วัน)
   - `_delete_if_idle` ไม่ลบไฟล์ที่ใช้ภายใน `DROP_IDLE` (2 ชั่วโมง)
   - `blobs.drop` **ไม่เช็กว่ามีอะไรชี้** ใช้ได้แค่ในโค้ดของ `history` ห้ามใช้ในสคริปต์
5. **ลบไฟล์สำรองเก่าได้เมื่อไฟล์ใหม่ผ่าน `backup.check` แล้ว** และต้องเหลืออย่างน้อยหนึ่งไฟล์
6. **ลบหรือ compact ตอนทุกเครื่องว่าง** (busy 0 จาก `GET /api/workers`) และเช็กในคำสั่งเดียวกับที่ลงมือ
   - "งานกำลังรัน" ให้ดูจาก `status` ที่ไม่ใช่ DONE/CANCELLED/FAILED/HELD/DEAD (เหลือ READY/CLAIMED) ห้ามดูจาก `lease` เพราะงาน DONE ยังมี `lease` ค้างอยู่
7. **ก่อนลบฐานเทสต์หรือ compact ต้องเช็กว่าไม่มี unittest รันอยู่** (session อื่นรันเทสต์บ่อย) ถ้ามีให้รอแบบเบื้องหลังจนจบ · คำสั่งเช็กอยู่ใต้สคริปต์ 6.1
8. **ของในข้อ 3.ซ ห้ามลบเอง** ถ้าคุณTop อยากลบ ให้บอกผลเสียก่อนแล้วรอคำตอบ

## 3. ของที่ลบได้ และวิธีลบ

ที่กินดิสก์จริงคือ**ไฟล์ในคลัง**กับ**ไฟล์สำรอง** ส่วนชิ้นงานที่ขึ้นลบกินที่น้อยมาก (หลักร้อยชิ้นยังไม่ถึง 1 MB)

### ก. ไฟล์ในคลังที่ไม่มีใครใช้ (ข้อ 166)

- ดูก่อน (อ่านอย่างเดียว ราว 4 นาที): `curl -s -m 600 http://127.0.0.1:8790/api/files/unused`
  - ถ้า curl หมดเวลาก่อน Server ยังนับต่อ สั่งซ้ำจะได้ "กำลังนับหรือกวาดไฟล์อยู่" ให้รอ
- ลบไฟล์ที่ไม่มีใครใช้เกิน 7 วัน:
  `curl -s -X POST http://127.0.0.1:8790/api/files/unused/delete -H "Content-Type: application/json" -d "{\"all\": true}"`
  - ต้องส่ง `{"all": true}` เท่านั้น (`bodies.UnusedFilesDelete`) ไม่มีไฟล์สำรองอายุไม่เกิน 24 ชม. ได้ 409
  - กำลังนับหรือกวาดอยู่แล้วได้ 409 · อ่านทุกฐานในภาพเดียวไม่ทัน ได้ 503 (`blobs.SweepError`) ไม่มีอะไรถูกลบ ลองใหม่ตอนเครื่องว่าง
- ถ้าคุณTop สั่งลบไฟล์ที่ยังไม่ครบ 7 วันด้วย ให้ใช้สคริปต์ 6.3 (`grace=blobs.DROP_IDLE`)
- ยังไม่มีปุ่มในหน้าจอ (ค้างใน `docs/DESIGN-phase8.md`) และยังไม่ทำงานเองตามเวลา (เคยเสนอให้กวาดต่อท้ายการสำรองอัตโนมัติ คุณTop ยังไม่ได้ตัดสินใจ)

### ข. ชิ้นงานและงานที่ขึ้นลบ

- การกดลบแค่ทำเครื่องหมาย `deleted: true` (+ `deleted_at`) มาจาก 3 ทาง
  - 📦 งานคา `stock.delete`: packets ได้ `deleted: true` · jobs ที่ HELD ได้ `status: CANCELLED, deleted: true` · งานที่ทำชิ้นนั้นได้ `stats_off: true`
  - 🗄 สำเนาที่ "คืนแล้วลบสำเนา" (`stock._settle`)
  - 🗑 ลบข่าวที่เกต 📝 วางคำตอบ (`chatbox.py`, ข้อ 252)
- ลบออกจากฐานได้เมื่อคุณTop เลือก ใช้สคริปต์ 6.2
  - `stock._still_there` ถือว่าชิ้นที่หายไปจากฐานเท่ากับชิ้นที่ลบ (สำเนาที่รอชิ้นนั้นจะได้ `kept_back` แทน)
  - 🧭 ดูเส้นทาง / 🌳 Family tree จะไม่เห็นแถว "ถูกลบแล้ว" ของชิ้นนั้นอีก (`lineage.py`)
- หลังลบ ไฟล์แนบของชิ้นพวกนั้นจะกลายเป็นไฟล์ที่ไม่มีใครใช้ (ข้อ ก.)
- ของที่ส่งข้ามโรงงานแล้วถูกทิ้งที่ 📥 ช่องรับ เป็นแถว `factory_inbox` ในฐานกลาง `status: "thrown"` **ไม่ใช่** `deleted` สคริปต์ 6.2 ไม่แตะ (ดูข้อ ซ.)

### ค. ฐานเทสต์ที่ค้าง

- ชื่อที่เทสต์ใช้: `anvil_test_*`, `test_*` (เช่น `test_piece_path_*`, `test_family_tree_*`), `probe_life`
- **แต่ละฐานเทสต์มีฐานโรงงานของมันเองด้วย** `<ชื่อฐานเทสต์>_f_<key>` ต้องลบไปด้วย
- ดูด้วยสคริปต์ 6.1 (ส่วน "other db") แล้วลบด้วย `c.drop_database(name)` หลังเช็กกติกาข้อ 2.7 ในคำสั่งเดียวกัน
- **ห้ามลบ** `anvil_tunetest` และ `anvil_tunetest_f_*` (Server ทดลองแผง 🎛 ชื่อ `anvil-tune-server` ใน `.claude/launch.json`)
- ฐาน `anvil_f_*` ที่ไม่อยู่ใน `factory_dbs` ห้ามลบเอง ถามคุณTop ก่อน (ตัวกวาดยังอ่านฐานพวกนี้ `blobs._databases`)

### ง. ฐานทั้งก้อนของโรงงานที่ลบแล้ว

- `store.retire` ไม่ลบฐานของโรงงาน แค่เปลี่ยนชื่อในรายชื่อและใส่ `deleted_at`
  - ฐานจึงยังมีรอบรัน งาน ชิ้นงาน และกันไม่ให้ตัวกวาดลบไฟล์ที่ฐานนั้นชี้ (`blobs._databases` อ่านทุกแถวใน `factory_dbs`)
  - ไฟล์สำรองก็ยังเก็บฐานนั้นไว้ทุกวัน
- ดูด้วยสคริปต์ 6.1 ว่าโรงงานที่ลบแล้วแห่งไหนยังมีฐาน ถ้ามี **ต้องถามคุณTop ก่อน** แล้วใช้สคริปต์ 6.4
- ลบแล้ว ถ้าเอาโฟลเดอร์ของโรงงานคืนจากถังขยะ จะได้แค่ผัง ไม่มีประวัติรอบรันเก่า

### จ. ประวัติการแก้ของโรงงานที่ยังใช้อยู่

- `history.trim` (เรียกทุกครั้งที่เก็บจุดใหม่)
  - เก็บทุกจุดของ 2 วันล่าสุด (`KEEP_ALL_DAYS`, ไม่เกิน `MAX_RECENT` 300 จุด)
  - ก่อนหน้านั้นเก็บจุดสุดท้ายของแต่ละวัน**ตลอดไป** จึงโตวันละไม่เกิน 1 จุดต่อโรงงาน
  - จุดใน 💾 ช่องบันทึกไม่ถูกตัด (โรงงานละไม่เกิน 10 ช่อง, `history.SLOTS`)
- `edit_log` ตัดเองเมื่อเกิน 5,000 แถวต่อโรงงาน (`history.MAX_ROWS`)
- **คุณTop ต้องการให้เก็บแค่ 💾 ช่องบันทึก** (22 พ.ย. 2569: "เก็บไว้แค่ slot ที่คนๆนั้นจงใจบันทึกไว้ก็พอ", บันทึก "ใครแก้อะไร" ก็ "เคลียเลย ฉันชอบคลีนๆ")
  - ลบด้วยสคริปต์ 6.7 ได้เมื่อคุณTop สั่ง
  - ยังไม่ได้แก้ `trim` ให้ทำเองอัตโนมัติ (ถ้าจะแก้ต้องจดข้อใหม่ใน `docs/DESIGN-phase8.md` และวางแผนให้คุณTop ดูก่อน)
- **ห้ามใช้ `blobs.drop` ลบไฟล์ของจุดเอง** มันไม่เช็กโรงงานอื่น (โรงงานที่ก๊อปมาอาจชี้ไฟล์ผังเดียวกัน) ให้ลบจุดก่อน แล้วใช้ `blobs._look` หาไฟล์ที่ไม่มีอะไรชี้ (สคริปต์ 6.7)
- `edit_log` แถว key `tool:<id>` เป็นตัวกันเขียนซ้ำของ 🧰 เครื่องมือ AI ของทีม (`toolchange._done`)
  - เขียนทั้งในโรงงานที่สั่ง และโรงงานอื่นที่คำขอนั้นแก้ Agent ไปด้วย
  - ลบได้ตอนที่ไม่มีคำขอค้างในโรงงานไหนเลย (`change_requests.state` เป็น planned/library/room/folder/undoing = `toolchange.OPEN_STATES`) เท่านั้น

### ฉ. ของที่ไม่ได้อยู่ในสถานะลบ แต่กินดิสก์

- **oplog** (`local.oplog.rs`) ราว 965 MB เพดาน 2,174 MB มีที่ว่างข้างในใช้ซ้ำเอง
  - MongoDB ไม่ยอมให้เล็กกว่า 990 MB คุณTop เลือก "ปล่อยไว้เหมือนเดิม" ห้ามเปลี่ยนโดยไม่ถามใหม่
- **`data/mongod.log`** ไม่มีอะไรตัดให้
  - ช่วงนี้โตราว 10 MB ต่อวัน ช่วงรันเทสต์บ่อยเคยโตราว 300 MB ต่อวัน (บรรทัดสร้างและลบฐานเทสต์)
  - ตัดได้โดยไม่ต้องปิด Server: `c.admin.command("logRotate")` MongoDB จะเปลี่ยนชื่อไฟล์เดิมเป็น `mongod.log.<เวลา>` แล้วเริ่มไฟล์ใหม่ จากนั้นลบไฟล์ที่เปลี่ยนชื่อ
- **`data/db/diagnostic.data`** ราว 250 MB MongoDB จำกัดขนาดเอง ไม่ต้องทำอะไร
- **`data/news-scout-pilot`** ราว 424 MB (ที่ทำงานของบันไดคิด/ตรวจสูตร2 ไม่ใช่ฐานข้อมูล) ยังไม่มีวิธีลบที่ตรวจแล้วว่าปลอดภัย ห้ามลบเอง

### ช. ของที่มีปุ่มในหน้าจอ หรือหมดอายุเอง (ไม่ต้องใช้สคริปต์)

- **ตัวเลขที่กดล้างแล้วของกล่อง** (jobs ที่มี `stats_cleared`): ปุ่ม 🗑 ลบถาวร (ข้อ 261, `queue.purge_box_stats`, `POST /api/flows/{name}/stats/{box}/purge`)
  - ไม่ลบงานที่ยังไม่จบ และงานของรอบที่ยังเดินอยู่ · ชิ้นงานยังอยู่
  - ใช้ปุ่มนี้ ไม่ต้องลบด้วยสคริปต์ · หลังลบ เลข "รอบที่" ในหน้าตัวเลขของกล่องนับใหม่จาก 1 (`queue.box_rounds`)
- **🕘 `stock_log`**: เกิน 30 วันหายเอง (`stock.LOG_DAYS`) · ปุ่ม 🗑 ลบประวัติกล่องนี้ (ข้อ 264, `stock.clear_log`)
- **`note_hist`**: เก็บ 30 รุ่นต่อ Note (`notes.HIST_KEPT`) · ปุ่ม 🗑 ลบประวัติ Note (ข้อ 265)
- **`claim_lists`**: ปุ่ม 🗑 ล้างรายชื่อ ของเกต 🎫 จองคิว (ข้อ 266, `memory.clear_list`) ถังจำไม่ถูกแตะ
- **หมดอายุเองด้วย TTL index**
  - `change_requests`: 24 ชั่วโมงหลังจบ (`finished_at`, `store.CHANGE_REQUESTS_KEPT`, ข้อ 230) อันที่ยังไม่จบไม่มี `finished_at` จึงไม่หาย
  - `agents_undo`: 24 ชั่วโมง (`at`) หลังจากนั้นกด เลิกทำ ไม่ได้
  - `tool_uploads` (ฐานกลาง): 48 ชั่วโมง (`at`, `2 × toolchange.UPLOADS_KEPT`)

### ซ. ห้ามลบเอง (ยังไม่มีทางปลอดภัย หรือระบบต้องใช้)

- **ของที่รอบรันใช้ทำงาน**: `join_buffers`, `gate_held`, `gate_timers`, `gate_seen`, `series_locks`, `series_done`, `receipts`, `box_counters`, `memory_hits` ลบแล้วรอบที่ยังเดินเพี้ยน
- **รอบรันเก่าทั้งรอบ** (`runs` + `jobs` + `packets`): ลบได้เฉพาะเมื่อคุณTop สั่ง ด้วยสคริปต์ 6.8 เท่านั้น
  - บอกคุณTop ก่อนว่าชิ้นงานที่ยังคาอยู่ในรอบพวกนั้นหายไปด้วย และตัวเลขของกล่องจะนับเฉพาะรอบที่เหลือ
  - 6.8 ข้ามรอบที่ยังมีงานค้าง (READY/CLAIMED/HELD), ของค้างที่ประตู, ตัวจับเวลา, ของรอจับคู่ หรือรอรอบถัดไปของซีรีส์
  - แถวอื่นที่ผูกกับรอบ (`series_locks`, `series_done`, `gate_seen`, `memory_hits` ฯลฯ) ห้ามลบตาม (ข้อแรกของ ซ.)
- **`flow_versions`**: ยังไม่มีวิธีลบที่ปลอดภัย
- **`box_past`** (ฐานโรงงาน) และ **`agent_past`** (ฐานกลาง): ด่าน 🛡 กันรุ่นเก่ากลับมาทับ (`past.py`) ลบแล้วด่านจำรุ่นเก่าไม่ได้ และไฟล์รุ่นเก่าจะถูกตัวกวาดลบ
- **`agents`** (คลัง Agent ของโรงงาน), **`notes`** (โปรแกรมของกล่องอ่าน), **`about`**
- **ฐานกลาง**
  - `memory_buckets` / `memory_entries` / `memory_keys`: ถังจำใช้ร่วมทุกโรงงานที่ตั้งชื่อถังเดียวกัน
  - `factory_inbox` รวมแถว `taken` / `thrown`: 🧭 ดูเส้นทาง และ 🗂 ตู้เอกสาร ใช้ตามหาที่มาของชิ้น (`lineage.py`, `cabinet.py`)
  - `doc_store` / `doc_urls` / `doc_wanted` (📄 คลังเอกสาร เก็บโดยตั้งใจ), `workers`, `members`, `settings` (รวม `split_10d`), `factory_dbs`
- **`edit_points` ที่มี `slot`** (กติกาข้อ 2.2)
- **ฐาน `anvil_tunetest` / `anvil_tunetest_f_*`** (ข้อ ค.)
- **ห้ามเรียก `store.drop_all`**: ลบฐานของทุกโรงงานและล้างรายชื่อ ใช้แค่ตอนย้อนข้อมูลและในเทสต์
- **อะไรที่ข้อ ก.–ช. ไม่ได้บอกว่าลบได้ ถือว่าห้ามลบ** (รวม collection ฐานกลางตามรายชื่อในข้อ 1)

## 4. Compact (คืนที่ดิสก์ให้ Windows)

- ลบข้อมูลแล้วดิสก์ไม่ลดเอง WiredTiger เก็บที่ว่างไว้ใช้กับข้อมูลใหม่ ถ้าแค่ไม่อยากให้โตต่อ ไม่ต้อง compact
- **compact จะไม่คืนอะไรถ้าที่ว่างต่ำกว่าราว 20% ของไฟล์** เช็กก่อนเสมอ ด้วยสคริปต์ 6.1 (ส่วน free space) และสคริปต์ 6.5 แบบไม่ใส่ `--do` (dryRun)
- ลบไฟล์ในคลังแล้วที่ว่างในฐานได้น้อยกว่าขนาดไฟล์ (13 ธ.ค. ลบราว 60 MB ที่ว่างใน `blobs.chunks` เพิ่มราว 37 MB)
- dryRun แค่ `blobs.chunks` / `blobs.files` พอ (สคริปต์ 6.5 ทำอย่างนั้น) dryRun ทุก collection ใช้ราว 15 นาทีและไม่ได้อะไรเพิ่ม
- สั่งได้โดยไม่ต้องปิด Server แต่หนักเครื่อง ต้องใส่ `force=True` (เครื่องเดียวเป็น primary ไม่ใส่จะถูกปฏิเสธ code 20) ใช้สคริปต์ 6.5
- **ลบฐานหรือ collection ทั้งก้อน ได้ดิสก์คืนทันที** ไม่ต้อง compact
- compact ไม่ทำให้ไฟล์สำรองเล็กลง (ไฟล์สำรองเก็บข้อมูล ไม่เก็บที่ว่าง)

## 5. สภาพล่าสุด (19 ธ.ค. 2569)

- **ลบ 19 ธ.ค. 02:55–03:10** (คุณTop สั่งทั้ง 5 ข้อ): ไฟล์สำรอง 17 ธ.ค. 3.2 GB · `mongod.log` 115 MB · จุดย้อนอัตโนมัติ 86 จุด + บันทึกการแก้ 929 แถว (ไฟล์ 77 ไฟล์ 92 MB) · คลังเอกสาร 📄 `doc_store` 216 + `doc_urls` 215 แถว (ไฟล์ 410 ไฟล์ 282 MB)
  - คลังเอกสาร: ไม่มีกล่องชนิด `docs` ในโรงงานไหนแล้ว เอกสารทั้งหมดเครื่องนี้ดาวน์โหลดเอง ครั้งสุดท้าย 26 พ.ย. · `doc_wanted` (รายการเอกสารที่ขอ) 31 แถว ยังไม่ได้ลบ
  - หลังลบ: คลังไฟล์ 5,370 ไฟล์ 250 MB · C: ว่าง 34 GB · มีไฟล์สำรองไฟล์เดียว `anvil-auto-20261219-002133.zip` 6.0 GB (ผ่าน `backup.check`) มีของที่ลบรอบนี้ แต่**ไม่มี**เฝ้า 1–5 ตัวจริงและเฝ้า 5 ประกอบซ่อมที่ลบ 18 ธ.ค.
- **กวาดไฟล์และบีบฐาน 19 ธ.ค. 00:48–02:26** (คุณTop สั่ง): ลบ 131,713 ไฟล์ 5.5 GB (ใช้ 90 นาที) เหลือในคลัง 5,847 ไฟล์ · `blobs.chunks` 3,669 → 718 → 563 MB (สองรอบ) · C: ว่าง 29 → 32 GB · ฐานทั้งหมด 2.9 GB (ในนี้ oplog 1.4 GB)
  - ตารางของโรงงานที่ล้างแล้ว (`packets`, `jobs`, `flow_versions` รวมราว 750 MB) บีบสองรอบแล้วยังไม่คืน ที่ว่างข้างในใช้ซ้ำเองเมื่อรันใหม่ · สคริปต์ `work/ล้างศูนย์_11โรงงาน_19ธค/บีบ.py`
- **ลบช่องบันทึก 💾 ครบ 11 ช่องทุกโรงงาน 19 ธ.ค. ราว 01:00** (คุณTop สั่งและยืนยัน: ทีมกดทิ้งไว้แต่ไม่ค่อยใช้) ผ่าน `DELETE /api/projects/<ชื่อ>/slots/<n>` · ตอนนี้ 💾 เหลือ 0 ช่อง · จุดย้อนอัตโนมัติไม่ได้แตะ
- **ล้างศูนย์ 11 โรงงาน 19 ธ.ค. ราว 00:50** (คุณTop สั่งและยืนยัน: อัพขึ้นเว็บ WCB, เฝ้า 1–5 v2 ในกลุ่ม "old", เฝ้า 1–5 Dev): รอบ 1,309 · งาน 51,986 · ชิ้น 107,768 (รวมที่คา) · `factory_inbox` 5,867 แถว (หมดทั้งตาราง) · ผังรุ่นเก่า 1,241 รุ่น · รายการในถังจำของ v2 และ Dev 8,311 (ตัวถัง 52 ชื่อยังใช้ต่อ)
  - ไม่แตะ ผัง Agent Note 💾 วาล์ว (เทียบ `dbHash` แล้ว) · สคริปต์ `work/ล้างศูนย์_11โรงงาน_19ธค/` (ล้าง.py · กวาดไฟล์.py) · ไฟล์สำรอง 19 ธ.ค. 00:35 มีของก่อนล้าง
- **ลบโรงงานที่ไม่มีกลุ่ม 10 แห่ง 19 ธ.ค. 00:35** (คุณTop สั่งและยืนยัน): แล็บซ่อมกิ่ง เฝ้า 3 · แล็บไม้บรรทัด เฝ้า 2, 3 · แล็บผัง เฝ้า 1 · แล็บดึงข่าว ryt9 · แล็บ 4.1ข รุ่น 2.8 · ทดสอบย้าย เฝ้า 1–3 · ทดลอง competitor (ของคุณนุ) · ถังจำ 12 ถัง (658 รายการ)
  - เหลือโรงงานบนหน้าจอ 22 แห่ง อยู่ในกลุ่มทั้งหมด · สคริปต์ `work/ลบโรงงานไม่มีกลุ่ม_19ธค/` · ไฟล์สำรอง 19 ธ.ค. 00:35 ยังมี 10 แห่งนี้
- **ลบกลุ่ม "โรงงานเฝ้าคู่แข่ง old" 18 ธ.ค. ราว 23:00** (คุณTop สั่งและยืนยัน): 6 โรงงาน (เฝ้า 1–5 ตัวจริง + เฝ้า 5 ประกอบซ่อม) ทั้งฐาน 💾 ลิงก์อ่าน และถังจำ 20 ถัง (937 รายการ) · แล้วกลุ่ม v2 ได้ชื่อ "old" แทน · สคริปต์ `work/ลบกลุ่ม_old_18ธค/ลบ.py`
  - เก็บไว้: `factory_inbox` 611 แถวที่เฝ้า 2 ตัวเก่าส่งให้เฝ้า 3 Dev · ถังจำ 4 ถังที่ "ทดสอบย้าย เฝ้า 1" ใช้ด้วย (ถังเก่าของเฝ้า 1 เดิมที่ไม่มีใครใช้อีก 5 ถัง 1,090 รายการ ลบแล้วตามคำสั่ง) · ไฟล์สำรอง 16–17 ธ.ค. ยังมี 6 โรงงานนี้
- **ลบ 17 ธ.ค. 20:53–21:07** (คุณTop สั่งข้อ 1–6): ไฟล์สำรอง 15 ธ.ค. 3.7 GB · `mongod.log` 75 MB (โตวันละราว 75 MB) · ชิ้นงานที่ขึ้นลบ 1,080 ชิ้น · จุดย้อน 99 จุด + บันทึกการแก้ 400 แถว (ไฟล์ 96 ไฟล์ 115 MB) · ไฟล์ไม่มีใครใช้ 335 ไฟล์ 33 MB · C: 27 → 30 GB
  - compact 12 ตารางของโรงงานเก่าที่ว่างข้างใน 100% (รวมราว 290 MB) ไม่ได้ที่คืนเลย ตรงกับข้อสังเกตข้างล่างว่าต้องรอสักพักแล้วบีบซ้ำ
  - ยังไม่ลบ: ชิ้นงานที่ใช้ไปแล้วของสาย v2 และ Dev ราว 23,000 ชิ้น (ไฟล์ที่มีแค่ชิ้นพวกนี้ใช้ราว 700 MB) เพราะกำลังทดสอบ v2 อยู่
- **ล้างงานทุกโรงงาน ยกเว้น Dev 5 แห่ง 16 ธ.ค. 18:00–18:43** (คุณTop สั่ง ยืนยันว่าขึ้นเว็บหมดแล้ว): รอบ 1,049 · งาน 4,195 · ชิ้น 58,834 · `factory_inbox` ที่ไม่เกี่ยวกับ Dev 10,966 แถว · ผังรุ่นเก่า 4,262 รุ่น · ไฟล์ในคลัง 41,606 ไฟล์ (721 MB)
  - สคริปต์อยู่ที่ `work/ล้างทุกโรงงาน_16ธค/` (ล้าง.py · กวาดไฟล์.py · บีบ.py) ล้าง.py เช็กฐาน Dev ด้วย `dbHash` ก่อนและหลัง
  - `flow_versions` ลบได้เมื่อโรงงานนั้นไม่เหลือรอบรันแล้ว และต้องเก็บรุ่นล่าสุดไว้ 1 รุ่น (โค้ดอ่านเฉพาะรุ่นของรอบ กับรุ่นล่าสุด)
  - หลังจบ: ฐานของ ANVIL 1.29 GB บนดิสก์ (ไม่รวม oplog 1.55 GB) · คลังไฟล์ 12,347 ไฟล์ · ตัวเลขด้านล่างที่เป็นของก่อนเวลานี้จึงเก่าแล้ว
  - บีบรอบแรกทันทีหลังลบได้คืนไม่ครบ บีบซ้ำหลังผ่านไปไม่กี่นาทีได้เพิ่ม
- **ลบรอบก่อนหน้า 16 ธ.ค. 15:07–16:40** (คุณTop สั่งทั้ง 7 ข้อ): ชิ้นงานที่ขึ้นลบ 7,618 ชิ้น · รอบรันเกิน 7 วัน 182 รอบ (งาน 1,287 ชิ้นงาน 5,187 รวมชิ้นที่คา 161) · ชิ้นที่ใช้ไปแล้วของ "เฝ้า 5 รูป-แปล" 34,874 ชิ้น (เก็บ 13 ชิ้นที่ยังรอ) · จุดย้อน 40 จุด + บันทึกการแก้ 232 แถว · `mongod.log` 440 MB · ไฟล์ไม่มีใครใช้เกิน 2 ชั่วโมง 46,899 ไฟล์ 3.1 GB (สคริปต์ 6.3 ใช้ราว 45 นาที)
  - **รูปหนักอยู่ที่ชิ้นที่ใช้ไปแล้วของเฝ้า 5** ไม่ใช่ชิ้นที่กดลบ รูปเดียวกันมีหลายชิ้นและ `factory_inbox` ชี้อยู่ กดลบบนหน้าจอแล้วไฟล์จึงยังอยู่ · วิธีลบ: เก็บชิ้นที่ `stock.PARKED` และยังมีทางไป (`stock._visible`) ชิ้นที่ trace เดียวกัน และชิ้นของรอบที่ยังมีงานหรือของค้างที่เกต แล้วลบที่เหลือ ต่อด้วย 6.3 (ต้องถามคุณTop ก่อน เพราะดูเส้นทางย้อนหลังและทำซ้ำจากชิ้นเก่าไม่ได้)
  - กด "ลบถาวร" ที่ตัวเลขของกล่อง งานหายจากฐาน บันทึกการทำงานของ AI จึงกลายเป็นไฟล์ไม่มีใครใช้ (ราว 1.8 GB รอบนี้)
  - บีบ `blobs.chunks` แล้ว 3,053 → 1,262 MB ใน 43 วินาที
- **ลบ 16 ธ.ค. 01:40–02:45** (คุณTop สั่ง): ชิ้นงานที่ขึ้นลบ 596 + 2,090 ชิ้น · จุดย้อน 186 จุด + บันทึกการแก้ 1,749 แถว · ไฟล์ไม่มีใครใช้เกิน 7 วัน 18,221 ไฟล์ 498 MB · ไฟล์สำรอง 15 ธ.ค. 10:48 · ฐานเปล่า 77 ฐาน
  - ฐานเปล่าเกิดจากสคริปต์ทดสอบที่เรียก `store.for_flow` กับโรงงานที่ลบแล้ว · แก้ `for_flow` แล้ว (ข้อ 280 ใน `docs/DESIGN-phase8.md`) · สคริปต์ที่ไล่ทุกโรงงานให้ใช้ `store.all_factories`
- **ลบ 15 ธ.ค. 08:06–08:12** (คุณTop สั่ง): ชิ้นงานที่ขึ้นลบ 4,005 ชิ้น · ฐานของ "เฝ้า 3.1 ต้นไม้ · ลบแล้ว" · รอบรันเกิน 7 วัน 469 รอบ (งาน 8,160 ชิ้นงาน 23,842 รวมชิ้นที่ยังคา) · ไฟล์สำรอง 12–13 ธ.ค.
- **ลบโรงงาน 12 แห่ง 15 ธ.ค. ช่วงสาย** (คุณTop สั่ง ทีมยืนยันว่าไม่ใช้แล้ว): กลุ่ม "โรงงานข่าว สูตร2" 2 แห่ง · "โรงงานข่าว สูตร3" 4 แห่ง · "Lab (ห้องทดลอง)" 6 แห่ง และหัวกลุ่มทั้ง 3
  - ลบผ่าน `POST /api/projects/<ชื่อ>/delete` (โฟลเดอร์ไปถังขยะ Windows) แล้วลบฐานด้วยสคริปต์ 6.4 ที่ล็อกไว้แค่ 12 key นี้ · 💾 หายไป 13 ช่อง · ไฟล์ที่มีแค่ 12 ฐานนี้ใช้ 3,011 ไฟล์ (213.7 MB)
  - เศษในฐานกลางลบแล้ว (คุณTop สั่ง): ถังความจำ 7 ถัง (21 รายการ) · ประวัติรับส่งงาน `factory_inbox` ที่ส่งถึง 12 แห่งนี้ 234 แถว
  - ถังเก่าชื่อ "มือโปร" / "สูตร2" / "ทดลอง - ..." อีก 19 ถัง (3 รายการ) เช็กแล้วไม่มีโรงงานไหนใช้ ลบแล้ว (คุณTop สั่ง)
- **ยังไม่ได้ลบ:** ไม่มีรายการค้างจากรอบ 16 ธ.ค. บ่าย
- **คลังไฟล์:** 53,934 ไฟล์ · `blobs.chunks` 1,262 MB บนดิสก์
- **ฐาน:** บีบแล้ว 16 ธ.ค. 16:23 ไม่ต้อง compact ซ้ำ · oplog 1,475 MB ว่าง 6%
- **โรงงาน:** ในทะเบียนที่ยังไม่ลบ 38 ตรงกับบนหน้าจอ · ลบแล้ว 87 ไม่มีฐานเหลือ · 💾 เหลือ 24 ช่อง
- **ไฟล์สำรอง:** มีไฟล์เดียว `anvil-auto-20261215-231347.zip` 3.7 GB ผ่าน `backup.check` แล้ว ทำก่อนลบรอบ 16 ธ.ค. จึงมีของที่ลบเฉพาะที่เกิดก่อน 23:13 ของ 15 ธ.ค.
  - อย่าลบไฟล์ `auto` จนหมด: ตัวสำรองอัตโนมัติดูเวลาของไฟล์ `auto` ล่าสุด ถ้าไม่เหลือเลยมันจะสำรองทันที แล้วรอบประจำวันจะย้ายมาเวลานั้น
- **ดิสก์:** C: ว่าง 30.8 GB (16 ธ.ค. เย็น) · ใน `%TEMP%` ห้ามลบ `anvil-work` กับ `claude` ที่กำลังใช้
- **ลบของเก่า 16 ธ.ค. เย็น** (คุณTop สั่ง): แล็บเก่าใน `.runtime` 3 โฟลเดอร์ (623 MB) · worktree `gifted-varahamihira` · โรงงานทดสอบ 10 แห่งที่ไม่อยู่บนหน้าจอ (ผังแบบเก่า 2 ไฟล์ย้ายไป `data/flows/ลบแล้ว`) · `data/news-scout-pilot` 424 MB เหลือเป็น `data/_คลังเก่า_news-scout-pilot_16ธค.zip` 159 MB · แชต Codex เก่ากว่า 7 วัน 2,539 แชต
- **ของเก่าที่ยังรอคุณTop ตัดสิน:** โฟลเดอร์แล็บ 6–12 ธ.ค. ใน `work` (ราว 180 MB) · โรงงานแล็บ 10 แห่งที่ไม่มีกลุ่ม · โรงงานสูตร 1, ออฟฟิเชี่ยล และบทความทั่วไป (ของทีม)
- **ย้ายฐานข้อมูลไปเครื่องอื่น:** ยังไม่ได้ย้าย · เช็ก 16 ธ.ค. 01:47 ฐานของ dev (`10.0.0.35:27017`) ตอบเร็ว (0.8 ms) แต่**ยังไม่ได้เปิด replica set** จึงยังย้ายไม่ได้ · ไฟล์นี้กับสคริปต์ข้อ 6 ยังชี้ฐานในเครื่อง (`127.0.0.1:27027`) ย้ายเมื่อไหร่ต้องแก้ที่อยู่ในสคริปต์ด้วย
- รอบก่อนๆ ดูข้อ 5 ของไฟล์นี้ในประวัติ git (ถึง 8 ธ.ค. อยู่ในคอมมิท c2c143f)

### เรื่องที่ยังรอคุณTop

- ข้อ 3.ก (กวาดไฟล์อัตโนมัติ และปุ่มบนหน้าจอ)
- ข้อ 3.จ (ให้ `trim` เก็บแค่ 💾 เองไหม)
- ข้อ 3.ฉ (ให้ตัด `mongod.log` เองตามเวลาไหม)

## 6. สคริปต์

**6.2, 6.3, 6.4 ลบทันทีที่รัน ไม่มี `--do`** รันเมื่อคุณTop เลือกแล้วเท่านั้น

วางไว้ใน scratchpad ของ session ตัวเอง แล้วรันจาก `server/`:
`PYTHONIOENCODING=utf-8 PYTHONPATH=. .venv/Scripts/python.exe <ไฟล์>` (Bash) · ทุกตัวต่อ `MongoClient(URI, tz_aware=True, serverSelectionTimeoutMS=3000)` โดย `URI = "mongodb://127.0.0.1:27027/?directConnection=true"`

### 6.1 สำรวจ (อ่านอย่างเดียว)

```python
# READ ONLY: what is marked deleted, test and other databases, free space inside the data files, backups, disk.
import shutil, time
from pathlib import Path
from pymongo import MongoClient
MB = 1024 * 1024
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
there = set(c.list_database_names())
regs = list(c.anvil.factory_dbs.find())
gone = [r for r in regs if r.get("deleted_at")]
print(f"factories live {len(regs)-len(gone)} (switched off {sum(1 for r in regs if r.get('off') and not r.get('deleted_at'))})"
      f" · deleted {len(gone)} · deleted that still have a database {[r['name'] for r in gone if r['db'] in there]}")
for r in regs:
    if r.get("deleted_at") or r["db"] not in there:
        continue
    f = c[r["db"]]
    p = f.packets.count_documents({"deleted": True}); j = f.jobs.count_documents({"deleted": True})
    run = f.jobs.count_documents({"status": {"$nin": ["DONE", "CANCELLED", "FAILED", "HELD", "DEAD"]}})
    if p or j or run:
        print(f"  {r['name']}: pieces deleted {p} · jobs deleted {j} · jobs not finished {run}")
# every database that is not MongoDB's own, the central one or a factory on the list: tests (anvil_test_*, test_*,
# probe_life and their <name>_f_<key>), or an anvil_f_* nobody lists (ask first). anvil_tunetest* is the 🎛 tuning
# Server's own (.claude/launch.json anvil-tune-server): kept.
listed = {r["db"] for r in regs}
for n in sorted(there):
    if n in ("admin", "local", "config", "anvil") or n in listed or n.startswith("anvil_tunetest"):
        continue
    s = c[n].command("dbStats")
    kind = "factory db NOT on the list (ask)" if n.startswith("anvil_f_") else "other db"
    print(f"  {kind} {n} {(s['storageSize']+s['indexSize'])/MB:.1f} MB")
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

เครื่องว่างไหม: `curl -s http://127.0.0.1:8790/api/workers` (ดูช่อง `busy` ของทุกเครื่อง) · มีเทสต์รันอยู่ไหม (PowerShell, อ่านไม่ได้ = ถือว่าไม่ว่าง):
`(Get-CimInstance Win32_Process -Filter "name='python.exe'" | Where-Object { $_.CommandLine -match 'unittest' }).Count`

### 6.2 ลบชิ้นงานและงานที่ขึ้นลบ (เฉพาะเมื่อ busy 0 และคุณTop เลือกแล้ว)

```python
# Remove pieces and jobs marked deleted in the live factories. Deleted jobs are only the HELD ones stock.delete
# cancelled (status CANCELLED); anything else marked deleted is left and reported. Only when no machine is busy.
import json, sys, urllib.request
from pymongo import MongoClient
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
if [x for x in w if x.get("busy")]:
    sys.exit("NOTHING DONE: machines busy")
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

- ถ้ามีงานค้างคิว (READY) นานๆ ที่ไม่มีเครื่องหยิบ สคริปต์จะหยุด ให้บอกคุณTop ก่อน อย่าแก้สถานะงานเอง
- `places` ต้องตรงกับ `api._file_places` (`data/flows` + ทุกโฟลเดอร์ใน `data/projects.json`) ไม่งั้นไฟล์ที่ผังบนดิสก์ชี้อยู่จะถูกลบ
- ได้ `SweepError` = อ่านทุกฐานในภาพเดียวไม่ทัน ยังไม่ได้ลบอะไร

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
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg_file.get("projects", {}).values()
                                       if isinstance(e, dict) and e.get("path")]
_, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"length": 1})}
cut = blobs._now() - blobs.DROP_IDLE
done = [fid for fid in doomed if fid in files and blobs._delete_if_idle(db, fid, cut)]
print(f"dropped {len(gone)} · files deleted {len(done)} ({sum(files[f].get('length') or 0 for f in done)/MB:.1f} MB)")
```

- ถ้า `blobs._look` ล้ม (`SweepError`) หลัง drop ไปแล้ว ไม่เป็นไร ไฟล์ที่เหลือจะถูกตัวกวาดปกติเก็บหลัง 7 วัน

### 6.5 Compact (เฉพาะเมื่อ busy 0, ไม่มีเทสต์รัน และที่ว่างเกิน 20% · ไม่ใส่ `--do` = dryRun อย่างเดียว)

```python
# compact blobs.chunks / blobs.files of the central database. Without --do: dryRun (how much it would free).
# Stops unless no machine is busy and no unittest runs (a count that cannot be read counts as busy).
import json, subprocess, sys, time, urllib.request
from pymongo import MongoClient
DO = "--do" in sys.argv
MB = 1024 * 1024
w = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=10).read())
tests = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "(Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | "
                        "Where-Object { $_.CommandLine -match 'unittest' }).Count"],
                       capture_output=True, text=True, timeout=60).stdout.strip()
if [x for x in w["workers"] if x.get("busy")] or tests != "0":
    sys.exit(f"NOT COMPACTED: machines busy or tests running ({tests!r})")
db = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", serverSelectionTimeoutMS=3000)["anvil"]
for coll in ("blobs.chunks", "blobs.files"):
    if not DO:
        r = db.command("compact", coll, force=True, dryRun=True)
        print(f"{coll}: would free {(r.get('estimatedBytesFreed') or 0)/MB:.0f} MB")
        continue
    s = db.command("collStats", coll); before = s["storageSize"] + s["totalIndexSize"]; t = time.time()
    db.command("compact", coll, force=True)  # the one member is the primary: compact refuses there without force
    s = db.command("collStats", coll)
    print(f"{coll}: {before/MB:.0f} -> {(s['storageSize']+s['totalIndexSize'])/MB:.0f} MB in {time.time()-t:.0f} s")
```

### 6.6 สำรองใหม่และตรวจ

- สำรอง: `curl -s -m 900 -X POST http://127.0.0.1:8790/api/backups`
  - ราว 9 นาที สั่งซ้ำระหว่างนั้นได้ 409
  - **อย่าสั่งตอนสำรองอัตโนมัติกำลังทำ** (12 ธ.ค. เริ่ม 22:41 และเลื่อนช้าลงทุกวัน ดูเวลาจากชื่อไฟล์อัตโนมัติล่าสุด) ตัวอัตโนมัติไม่ได้ใช้ล็อกเดียวกับปุ่ม จึงทำซ้อนกันได้
  - ผลควรมี `"snapshot": true`
- ตรวจ (ใน `server/`): `.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'.'); from pathlib import Path; from anvil import backup; print(backup.check(Path(r'<ไฟล์>')))"`
  - `backup.check` เช็กแค่ว่าเปิดได้และทุกส่วนอ่านได้ (CRC) ไม่ได้ลองย้อนข้อมูลจริง

### 6.7 ลบประวัติการแก้ เก็บแค่ 💾 (เฉพาะเมื่อคุณTop สั่ง · ไม่ใส่ `--do` = นับอย่างเดียว)

```python
# Owner 22 Nov 2026: "ลบให้หมด" edit points + "เคลียเลย" edit log, "เก็บไว้แค่ slot ที่คนๆนั้นจงใจบันทึกไว้".
# In every live factory: delete every edit point that is not in a 💾 slot, and every edit_log row. Then delete the
# flow files those points held, only ones nothing names any more (blobs._look, no grace) and not used in the last
# DROP_IDLE (blobs._delete_if_idle). Stops unless no machine is busy, no team-tool change is half done (in any
# factory: a change writes its tool:<id> row into every factory it touched), and a backup younger than 24 h exists.
# Pass --do to delete; without it, counts only.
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

### 6.8 ลบรอบรันเก่าเกิน 7 วัน (เฉพาะเมื่อ busy 0 และคุณTop สั่ง · ไม่ใส่ `--do` = นับอย่างเดียว)

```python
# Delete whole runs older than 7 days (runs + jobs + packets) in the live factories. Owner 15 Dec 2026: "ถ้ามันเก่าเกิน
# 7วันก็ลบเลย" (pieces still parked in those runs go too). A run is left if any job is READY/CLAIMED/HELD, if a gate
# still holds or times something for it, if a join buffer waits in it, or if its series waits for a next round.
# Other run-bound rows (series_locks, series_done, gate_seen, memory_hits, receipts ...) are left alone. The stored
# files those pieces named become unused and the normal 7-day sweep takes them. Stops unless no machine is busy.
# Pass --do to delete; without it, counts only.
import json, sys, urllib.request
from datetime import datetime, timedelta, timezone
from pymongo import MongoClient
DO = "--do" in sys.argv
w = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=30))["workers"]
busy = [x["name"] for x in w if x.get("busy")]
if busy:
    sys.exit(f"NOTHING DONE: machines busy {busy}")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
cut = datetime.now(timezone.utc) - timedelta(days=7)
there = set(c.list_database_names())
T = [0, 0, 0]
for r in c.anvil.factory_dbs.find({"deleted_at": {"$exists": False}}):
    if r["db"] not in there:
        continue
    f = c[r["db"]]
    names = set(f.list_collection_names())
    alive = set(f.jobs.distinct("run_id", {"status": {"$in": ["READY", "CLAIMED", "HELD"]}}))
    for coll in ("gate_held", "gate_timers", "join_buffers"):
        if coll in names:
            alive |= set(f[coll].distinct("run_id"))
    if "gate_held" in names:
        alive |= set(f.gate_held.distinct("runs"))
    ids = [x["_id"] for x in f.runs.find({"created_at": {"$lt": cut}}, {"series.next_in": 1})
           if x["_id"] not in alive and not (x.get("series") or {}).get("next_in")]
    if not ids:
        continue
    n = [len(ids), f.jobs.count_documents({"run_id": {"$in": ids}}), f.packets.count_documents({"run_id": {"$in": ids}})]
    if DO:
        for i in range(0, len(ids), 50):
            part = ids[i:i + 50]
            f.packets.delete_many({"run_id": {"$in": part}})
            f.jobs.delete_many({"run_id": {"$in": part}})
            f.runs.delete_many({"_id": {"$in": part}})
    print(f"  {r['name']}: runs {n[0]} · jobs {n[1]} · pieces {n[2]}")
    T = [a + b for a, b in zip(T, n)]
print(f"{'DELETED' if DO else 'would delete'}: runs {T[0]} · jobs {T[1]} · pieces {T[2]}")
```

## 7. หลุมที่เคยตก

- **`compact` ถูกปฏิเสธบน primary** ต้องใส่ `force=True`
- **อ่านใน snapshot session แล้ว `listCollections` ถูกปฏิเสธ (code 72)** ให้ list collection ก่อนเปิด snapshot (ดู `blobs._named_in_databases`, `backup._collections`)
- **ตัวกวาดไฟล์อ่านทุกฐานในภาพเดียว** MongoDB รักษาภาพได้แค่ 300 วินาที (`minSnapshotHistoryWindowInSeconds`) ฐานใหญ่ขึ้นหรือเครื่องหนักจะได้ 503 / `SweepError` (code 239) ไม่มีอะไรถูกลบ ลองตอนเครื่องว่าง (ความเสี่ยงที่ยังเปิดใน `docs/DESIGN-phase8.md`)
- **`blobs.have()` ทำเครื่องหมาย `used_at` ทุกชั่วโมงที่มีคนเช็ก** ไฟล์ที่ถูกเช็กบ่อยจึงไม่ถูกกวาด (ตั้งใจ)
- **อย่า compact ตอนรัน `test_runtime`** เทสต์ใช้ MongoDB ตัวเดียวกันและจะช้าจนล้ม
- **ใน PowerShell `$` ในคำสั่ง `-c` ถูกกลืน** ให้เขียนสคริปต์ลงไฟล์หรือใช้ Bash
- **ใน Bash อย่าพิมพ์ `python` เฉยๆ** (13 ธ.ค. ค้างเกิน 2 นาที) ใช้ `server/.venv/Scripts/python.exe`
- **อย่าวัดขนาด `data/db` ด้วย `du` หรือค้นข้อความทั้ง repo รวม `data/`** ช้าเกินเวลา ใช้ `dbStats` / `collStats`
- **รันสคริปต์ที่ `import anvil` แล้วได้ `ModuleNotFoundError`** ต้องรันจาก `server/` พร้อม `PYTHONPATH=.`
- **เครื่องนี้ไม่มี `wmic`** คำสั่ง `wmic ... | grep -c unittest` ได้ 0 เสมอ ตัวรอจึงไม่เห็นเทสต์ที่รันอยู่
  - ใช้คำสั่ง `Get-CimInstance Win32_Process` ใต้สคริปต์ 6.1 (หรือแบบที่ฝังในสคริปต์ 6.5) และถือว่าอ่านไม่ได้ = ไม่ว่าง
- **ฐานเทสต์มีฐานโรงงานของตัวเอง** (`<ชื่อ>_f_<key>`) ลบแต่ตัวหลักจะเหลือฐานลูกค้าง · ชื่อเทสต์ไม่ได้ขึ้นต้น `anvil_test_` เสมอ (`test_piece_path_*`)
- **สคริปต์ต่อ `MongoClient` ตรงๆ ไม่มี `WrongDatabase` คอยเตือน** ถ้าพิมพ์ `c.anvil.packets` จะได้ 0 แถวเงียบๆ แล้วนึกว่าไม่มีอะไรให้ลบ
