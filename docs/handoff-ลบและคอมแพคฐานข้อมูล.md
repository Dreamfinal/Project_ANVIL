# Handoff: ลบข้อมูลและ compact ฐานข้อมูลของ ANVIL

ไฟล์นี้สำหรับ AI ที่มาดูแลการลบข้อมูลและ compact ฐานข้อมูล อ่านให้จบก่อนลบอะไร และทำตาม AGENTS.md ด้วย (คุยกับคุณTop เป็นภาษาไทยง่ายๆ, คอมมิทเมื่อสั่งเท่านั้น, ห้าม push)
ไฟล์นี้เก็บแค่สภาพปัจจุบันและวิธีทำ ไม่จดประวัติ ทำอะไรเสร็จแล้วให้แก้ข้อ 5 ให้เป็นปัจจุบัน อย่าต่อตารางบันทึก

- **ตรวจกับโค้ด 8 ธ.ค. 2569** (ชื่อ collection, เลขจำกัด, คำสั่ง, สคริปต์ ตรงกับโค้ดวันนี้)
- ตัวเลขที่มาจากฐานข้อมูล (จำนวน ขนาด วันที่ลบครั้งล่าสุด) ยังไม่ได้ต่อฐานตรวจใหม่ ติดป้าย **(ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)** ไว้
- ตัวเลขที่ติดป้าย "ดูจากดิสก์ 8 ธ.ค." ดูจากโฟลเดอร์ `data/` จริงวันนั้น

---

## 1. ข้อมูลอยู่ที่ไหน

- **MongoDB 8.0** เป็น replica set ชื่อ `rs0` มีเครื่องเดียว (`127.0.0.1:27027`) ต่อด้วย
  `MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)`
- **ฐานข้อมูลกลาง `anvil`** (ของที่ทุกโรงงานใช้ร่วม)
  - `factory_dbs`: รายชื่อโรงงาน `{_id, name, db, created_at, deleted_at?, off?, off_at?, off_by?, run_at?, renamed_at?}`
    - โรงงานที่ลบแล้วยังมีแถวอยู่ (มี `deleted_at` ชื่อลงท้าย "· ลบแล้ว <key>") ตั้งใจเก็บไว้ บอกว่าเคยมีโรงงานนี้
    - โค้ดข้ามแถวพวกนี้ด้วย `store.LIVE` (ข้อ 184) จึงไม่เปิดหรือสร้างฐานของโรงงานที่ลบแล้วขึ้นมาใหม่
    - โรงงานที่กด ⏸ ปิดโรงงาน (`off: true`, ข้อ 251) **ยังเป็นโรงงานที่ใช้อยู่** แค่ไม่รัน ห้ามลบฐานของมัน
    - แถวที่ชื่อลงท้าย "· เก่า <key>" (ทำโดย `store.rename` ตอนตั้งชื่อใหม่ทับชื่อเก่า) ไม่มี `deleted_at` สคริปต์จึงนับเป็นโรงงานที่ยังอยู่ ถ้าจะลบต้องถามคุณTop ก่อน
  - **คลังไฟล์ GridFS bucket `blobs`** (`blobs.files`, `blobs.chunks`) ตั้งชื่อไฟล์ด้วย sha256 ของเนื้อไฟล์ เป็นส่วนที่ใหญ่ที่สุด
  - ที่ใช้ร่วมอื่นๆ เช่น `workers`, `members`, `settings`, `factory_inbox` (📥 ของที่ส่งข้ามโรงงาน), `memory_buckets` / `memory_entries` / `memory_keys` (🛢 ถังจำ ใช้ร่วมทุกโรงงานตามชื่อถัง), `agent_past`, `doc_store` / `doc_urls` / `doc_wanted` (📄 คลังเอกสาร), `tool_uploads`, `run_presets`, `flow_schedules`
- **ฐานข้อมูลของแต่ละโรงงาน `anvil_f_<key>`** รายชื่อเต็มอยู่ที่ `store.FACTORY_COLLECTIONS`
  - งานของรอบรัน: `runs`, `jobs`, `packets`, `join_buffers`, `gate_held`, `gate_timers`, `gate_seen`, `series_locks`, `series_done`, `receipts`, `box_counters`, `memory_hits`, `claim_lists` (📋 รายชื่อของเกต 🎫 จองคิว, ข้อ 262)
  - ผังและประวัติ: `flow_versions`, `edit_points` (จุดย้อนผัง แถวเล็ก ตัวผังเก็บเป็นไฟล์ในคลัง จุดละราว 2–10 MB ก่อนบีบ), `edit_log`
  - ของคนและของทีม: `notes`, `note_hist`, `stock_log` (🕘 ใครทำอะไรที่กล่อง), `agents` / `agents_undo` (📚 คลัง Agent ของโรงงาน, ข้อ 203), `change_requests` / `box_past` (🧰 เครื่องมือ AI ทีม, 🛡 รุ่นเก่าของกล่อง), `disclosure_scans`, `disclosure_rows`, `about`
- **ด่านในโค้ด vs สคริปต์**
  - Server ใช้ `store.CentralDB` ซึ่งปฏิเสธชื่อในรายการข้างบนด้วย `WrongDatabase` ถ้าเรียกจากฐานกลาง
  - **สคริปต์ในข้อ 6 ต่อ `MongoClient` ตรงๆ ไม่มีด่านนี้**: `c.anvil.jobs` จะได้ collection ว่างเงียบๆ ต้องเข้าฐานโรงงานด้วย `c[r["db"]]` เสมอ
  - กฎ Lint (L4, L5) ตรวจแค่โค้ดใน `server/` สคริปต์ใน scratchpad ไม่ถูกตรวจ ต้องทำตามกติกาข้อ 2 เอง
- **ไฟล์สำรอง** `data/backups/anvil-*.zip` (ดูจากดิสก์ 8 ธ.ค.: 7 ไฟล์อัตโนมัติ 1–7 ธ.ค. ไฟล์ละ 1.4–2.9 GB รวมราว 12 GB · ไม่มีไฟล์ที่กดเอง · ดิสก์ C: 99 GB ว่าง 34 GB)
  - **อัตโนมัติ** (`anvil-auto-*`): ทำเมื่อไฟล์อัตโนมัติล่าสุดอายุครบ `ANVIL_BACKUP_HOURS` ชั่วโมง (ค่าเริ่มต้น 24) เช็กทุก 10 นาที (`api._backup_loop`)
    - เวลาจึงเลื่อนช้าลงทุกวัน (ดูจากดิสก์: 1 ธ.ค. 20:54 → 7 ธ.ค. 21:50) ใช้เวลาราว 8 นาที
    - เก็บไว้ `ANVIL_BACKUP_KEEP` ไฟล์ (ค่าเริ่มต้น 7, `backup.AUTO_KEEP`) ที่เก่ากว่านั้นลบเอง (`backup.prune`)
  - **กดเอง** (`anvil-manual-*`) และ **ก่อนย้อนข้อมูล** (`anvil-before-restore-*`): ระบบไม่เคยลบให้ ต้องลบเอง
  - ข้างในมีทุกฐานในรายชื่อ `factory_dbs` รวมโรงงานที่ลบแล้วที่ฐานยังอยู่ (`backup._collections`)
  - แต่ละฐานอ่านจากภาพของตัวเอง แล้วค่อยคัดลอกไฟล์ในคลังทีหลัง (ข้อ 205) ช่อง `"snapshot"` ใน manifest บอกว่าอ่านแบบไหน
  - ย้อนข้อมูล (`anvil_cli.py restore <zip>` ตอน Server ปิด) **ลบฐานโรงงานทุกฐานก่อน** (`store.drop_all`) แล้วใส่ของในไฟล์กลับ โรงงานที่ลบฐานไปแล้วแต่ยังอยู่ในไฟล์สำรอง จะกลับมา

## 2. กติกาก่อนลบ (ห้ามข้าม)

1. **คุณTop เลือกขอบเขตเอง** บอกเป็นตัวเลข (กี่ชิ้น/กี่ MB) และบอกว่าเอาคืนไม่ได้ ห้ามขยายขอบเขตเอง
2. **ห้ามลบจุดใน 💾 ช่องบันทึก** (`edit_points` ที่มี `slot`) ถ้าจะลบต้องถามคุณTop ชัดๆ ก่อน
3. **ต้องมีไฟล์สำรองอายุไม่เกิน 24 ชั่วโมง** ก่อนลบไฟล์ในคลัง (คำสั่ง 🧹 ของ Server ก็เช็ก: `SWEEP_BACKUP_HOURS` ใน `api.py` นับไฟล์สำรองทุกแบบ)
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

### ก. ไฟล์ในคลังที่ไม่มีใครใช้ (ข้อ 166)

- ดูก่อน (อ่านอย่างเดียว ราว 3 นาที (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)): `curl -s http://127.0.0.1:8790/api/files/unused`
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
- โรงงานที่ลบแล้วทั้ง 46 แห่งไม่มีฐานเหลือแล้ว (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ) · ถ้ามีโรงงานถูกลบเพิ่ม **ต้องถามคุณTop ก่อน** แล้วใช้สคริปต์ 6.4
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

- **oplog** (`local.oplog.rs`) ราว 965 MB เพดาน 2,174 MB มีที่ว่างข้างในใช้ซ้ำเอง (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)
  - MongoDB ไม่ยอมให้เล็กกว่า 990 MB คุณTop เลือก "ปล่อยไว้เหมือนเดิม" ห้ามเปลี่ยนโดยไม่ถามใหม่
- **`data/mongod.log`** ไม่มีอะไรตัดให้ (ดูจากดิสก์ 8 ธ.ค.: 539 MB)
  - โตราว 300 MB ต่อวัน ส่วนใหญ่เป็นบรรทัดสร้างและลบฐานเทสต์ (index build, dropDatabase) (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)
  - ตัดได้โดยไม่ต้องปิด Server: `c.admin.command("logRotate")` MongoDB จะเปลี่ยนชื่อไฟล์เดิมเป็น `mongod.log.<เวลา>` แล้วเริ่มไฟล์ใหม่ จากนั้นลบไฟล์ที่เปลี่ยนชื่อ
  - ตัดครั้งล่าสุด 29 พ.ย. (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)
- **`data/db/diagnostic.data`** ราว 256 MB MongoDB จำกัดขนาดเอง ไม่ต้องทำอะไร
- **collection `before10d_*` / `before145_*`** ในฐานกลาง drop แล้วเมื่อ 29 พ.ย. (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ) · โค้ดไม่ได้อ่าน (`store.migrate` ดูจาก settings `split_10d`) ถ้าเจออีกก็ลบได้เมื่อคุณTop เลือก

### ช. ของที่มีปุ่มในหน้าจอ หรือหมดอายุเอง (ไม่ต้องใช้สคริปต์)

- **ตัวเลขที่กดล้างแล้วของกล่อง** (jobs ที่มี `stats_cleared`): ปุ่ม 🗑 ลบถาวร (ข้อ 261, `queue.purge_box_stats`, `POST /api/flows/{name}/stats/{box}/purge`)
  - ไม่ลบงานที่ยังไม่จบ และงานของรอบที่ยังเดินอยู่ · ชิ้นงานยังอยู่
  - รอบลบ 29 พ.ย. เคยลบงานพวกนี้ด้วยมือ ตอนนี้ให้ใช้ปุ่มนี้แทน
- **🕘 `stock_log`**: เกิน 30 วันหายเอง (`stock.LOG_DAYS`) · ปุ่ม 🗑 ลบประวัติกล่องนี้ (ข้อ 264, `stock.clear_log`)
- **`note_hist`**: เก็บ 30 รุ่นต่อ Note (`notes.HIST_KEPT`) · ปุ่ม 🗑 ลบประวัติ Note (ข้อ 265)
- **`claim_lists`**: ปุ่ม 🗑 ล้างรายชื่อ ของเกต 🎫 จองคิว (ข้อ 266, `memory.clear_list`) ถังจำไม่ถูกแตะ
- **หมดอายุเองด้วย TTL index**
  - `change_requests`: 24 ชั่วโมงหลังจบ (`finished_at`, `store.CHANGE_REQUESTS_KEPT`, ข้อ 230 · เดิม 7 วัน) อันที่ยังไม่จบไม่มี `finished_at` จึงไม่หาย
  - `agents_undo`: 24 ชั่วโมง (`at`) หลังจากนั้นกด เลิกทำ ไม่ได้
  - `tool_uploads` (ฐานกลาง): 48 ชั่วโมง (`at`, `2 × toolchange.UPLOADS_KEPT`)

### ซ. ห้ามลบเอง (ยังไม่มีทางปลอดภัย หรือระบบต้องใช้)

- **ของที่รอบรันใช้ทำงาน**: `join_buffers`, `gate_held`, `gate_timers`, `gate_seen`, `series_locks`, `series_done`, `receipts`, `box_counters`, `memory_hits` ลบแล้วรอบที่ยังเดินเพี้ยน
- **รอบรันเก่าทั้งรอบ** (`runs` + `jobs` + `packets`) และ **`flow_versions`**: ยังไม่มีทางลบที่ปลอดภัย ต้องออกแบบก่อน
- **`box_past`** (ฐานโรงงาน) และ **`agent_past`** (ฐานกลาง): ด่าน 🛡 กันรุ่นเก่ากลับมาทับ (`past.py`) ลบแล้วด่านจำรุ่นเก่าไม่ได้ และไฟล์รุ่นเก่าจะถูกตัวกวาดลบ
- **`agents`** (คลัง Agent ของโรงงาน), **`notes`** (โปรแกรมของกล่องอ่าน), **`disclosure_scans` / `disclosure_rows`** (ดัชนีประกาศ), **`about`**
- **ฐานกลาง**
  - `memory_buckets` / `memory_entries` / `memory_keys`: ถังจำใช้ร่วมทุกโรงงานที่ตั้งชื่อถังเดียวกัน
  - `factory_inbox` รวมแถว `taken` / `thrown`: 🧭 ดูเส้นทาง และ 🗂 ตู้เอกสาร ใช้ตามหาที่มาของชิ้น (`lineage.py`, `cabinet.py`)
  - `doc_store` / `doc_urls` / `doc_wanted` (📄 คลังเอกสาร เก็บโดยตั้งใจ), `workers`, `members`, `settings` (รวม `split_10d`), `factory_dbs`
- **`edit_points` ที่มี `slot`** (กติกาข้อ 2.2)
- **ฐาน `anvil_tunetest` / `anvil_tunetest_f_*`** (ข้อ ค.)
- **ห้ามเรียก `store.drop_all`**: ลบฐานของทุกโรงงานและล้างรายชื่อ ใช้แค่ตอนย้อนข้อมูลและในเทสต์

## 4. Compact (คืนที่ดิสก์ให้ Windows)

- ลบข้อมูลแล้วดิสก์ไม่ลดเอง WiredTiger เก็บที่ว่างไว้ใช้กับข้อมูลใหม่ ถ้าแค่ไม่อยากให้โตต่อ ไม่ต้อง compact
- **compact จะไม่คืนอะไรถ้าที่ว่างต่ำกว่าราว 20% ของไฟล์** เช็กก่อนเสมอ ด้วยสคริปต์ 6.1 (ส่วน free space) และสคริปต์ 6.5 แบบไม่ใส่ `--do` (dryRun)
- ไฟล์ในคลังถูกบีบอัดอยู่แล้ว ลบไฟล์ 166 MB ได้ที่ว่างในฐานราว 50 MB (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)
- สั่งได้โดยไม่ต้องปิด Server แต่หนักเครื่อง ต้องใส่ `force=True` (เครื่องเดียวเป็น primary ไม่ใส่จะถูกปฏิเสธ code 20) ใช้สคริปต์ 6.5
- **ลบฐานหรือ collection ทั้งก้อน ได้ดิสก์คืนทันที** ไม่ต้อง compact
- compact ไม่ทำให้ไฟล์สำรองเล็กลง (ไฟล์สำรองเก็บข้อมูล ไม่เก็บที่ว่าง)

## 5. สภาพล่าสุด

### รอบลบ 8 ธ.ค. 2569 20:55–21:06 (คุณTop สั่ง "ลบเลย" ทุกข้อ)

- **ชิ้นงานที่ขึ้นลบ:** 845 ชิ้น (เฝ้า 1: 791)
- **งานค้าง:** 1 งาน (HELD ในเฝ้า 4 ตั้งแต่ 30 พ.ย.) ยกเลิกรอบผ่าน Server แล้วลบงานนั้น
- **รอบรันเกิน 7 วัน:** 321 รอบ
  - โรงงาน Part / off 313 รอบ และ โรงงานอัพขึ้นเว็บ WCB 8 รอบ
  - ไปพร้อมงาน 403 งาน และชิ้นงาน 1,411 ชิ้น
  - ไฟล์ที่ใช้ร่วมกันลบไป 951 ไฟล์ (36 MB)
- **จุดย้อนอัตโนมัติ (ทุกโรงงาน):** 104 จุด และบันทึกการแก้ 1,265 แถว
  - ไฟล์ผังลบไป 97 ไฟล์ (74 MB) · 💾 เหลือ 35
- **ไฟล์ที่ไม่มีใครใช้:** 375 ไฟล์ (54 MB) ด้วยสคริปต์ 6.3
- **`mongod.log`:** 518 MB ตัดด้วย logRotate เหลือ 0 MB
- **ไฟล์สำรอง:** คุณTop สั่ง "ลบเลยไม่ต้องรอดัน"
  - ลบ 6 ไฟล์ (1–6 ธ.ค. รวม 10.2 GB)
  - เก็บ `anvil-auto-20261207-215020.zip` ไว้ เพราะเป็นสำเนาเดียวของของที่ลบรอบนี้
- **ดิสก์ C:** ว่าง 35.3 → 45.6 GB
- **ไม่ได้ compact:** ที่ว่างในฐานมีแค่ใน oplog (22%) ซึ่งคุณTop เลือกปล่อยไว้
- **เหตุการณ์ก่อนรอบนี้:** เครื่องรีสตาร์ท 19:02 MongoDB หยุดเมื่อ 19:21 (หน้าต่างถูกปิด) แล้วกลับมาพร้อม Server เมื่อ 19:27

### ดูจากดิสก์ 8 ธ.ค. 2569 (ไม่ได้ต่อฐานข้อมูล)

- ไฟล์สำรอง: `anvil-auto-20261201-205451.zip` ถึง `anvil-auto-20261207-215020.zip` 7 ไฟล์ (1.4–2.9 GB รวมราว 12 GB) ครบเพดาน 7 แล้ว ตัวใหม่จะดันตัวเก่าสุดออกเอง
  - `anvil-manual-20261128-151906.zip` ไม่อยู่แล้ว · ยังไม่ได้รัน `backup.check` กับไฟล์ชุดนี้
- ดิสก์ C: ว่าง 34 GB · `data/mongod.log` 539 MB

### รอบลบ 26–30 พ.ย. (ข้อมูล ณ 30 พ.ย. 2569 ยังไม่ได้ตรวจซ้ำ)

- **รอบ 30 พ.ย. 09:21 (เชคใหญ่)** คุณTop เลือก: จุดย้อน + บันทึกการแก้ + ฐานเทสต์ที่ค้าง + ไฟล์สำรองอัตโนมัติ 28 พ.ย.
  - ไม่เลือก: ชิ้นงานที่ขึ้นลบ (237 ชิ้น + งาน 17 ตอนจบ), `mongod.log` 161 MB, ไฟล์ในคลังที่ไม่มีใครใช้ (เกิน 7 วัน 75 ไฟล์ 1.2 MB · ยังไม่ถึง 7 วัน 1,683 ไฟล์ 199 MB), ไฟล์สำรองที่มีคนกดเอง 28 พ.ย.
  - ทำ: จุดย้อน 191 จุด + บันทึก 2,149 แถว + ไฟล์ผัง 156 ไฟล์ (192 MB) เหลือ 💾 43
  - ฐานเทสต์ `test_piece_path_*` 2 ฐาน (ชื่อไม่ขึ้นต้น `anvil_test_` ตัวลบเดิมจึงไม่เห็น สคริปต์ 6.1 ตอนนี้ดูทุกฐานที่ไม่อยู่ในรายชื่อโรงงานแล้ว)
  - ลบ `anvil-auto-20261128-200913.zip` (3.3 GB) หลัง `anvil-auto-20261129-202449.zip` ผ่าน `backup.check` (`"snapshot": true` ชุดแรกของข้อ 205) · ดิสก์ C: 21 → 24 GB
  - ที่ว่างใน `blobs.chunks` 6 MB ไม่ต้อง compact
  - ไม่มีทางลบที่ปลอดภัย: `flow_versions` 202 MB, รอบรันเกิน 7 วัน 649 รอบ, `data/news-scout-pilot` 451 MB (ที่ทำงานของบันไดคิด/ตรวจสูตร2)
  - 🧰 `change_requests` 104 MB ตอนนั้นหมดอายุ 7 วันหลังจบ · **ตั้งแต่ 30 พ.ย. หมดอายุ 24 ชม.** (โค้ด `store.CHANGE_REQUESTS_KEPT`) ไม่ต้องลบเอง
- **รอบ 29 พ.ย. 02:36**: ชิ้นงานที่ขึ้นลบ 4
  - งานที่ตัวเลขถูกกดล้าง (`stats_cleared`) 117 งาน ลบทิ้งทั้งหมดด้วยมือ (ตอนนี้มีปุ่ม 🗑 ลบถาวร ข้อ 3.ช)
  - drop `before10d_*` 10 กอง + `before145_memory_hits` (1.9 MB)
  - จุดย้อน 70 จุด + บันทึก 771 แถว + ไฟล์ผัง 15 ไฟล์ (20 MB) เหลือ 💾 42 · ตัด `mongod.log` 87 MB
  - ไม่ลบ: `anvil_tunetest`, `local` 964 MB (บันทึกการเปลี่ยนแปลงของ MongoDB เอง)
  - เลข "รอบที่" ในหน้าตัวเลขของกล่องนับใหม่จาก 1 หลังล้าง (`queue.box_rounds` นับเฉพาะรอบที่กล่องยังแสดง)
- **รอบ 28 พ.ย. 22:12**: ชิ้นงานที่ขึ้นลบ 95 ชิ้น + งานยกเลิก 1 · ฐานเทสต์ 1 · จุดย้อน 125 จุด + บันทึก 1,050 แถว + ไฟล์ผัง 117 ไฟล์ (153 MB) เหลือ 💾 38 · ตัด `mongod.log` 141 MB · ลบไฟล์สำรอง 26/27 พ.ย. (6 GB) · ดิสก์ C: 18 → 24 GB · compact dryRun 0 MB
- **รอบ 27 พ.ย. 18:25**: ชิ้นงานที่ขึ้นลบ 627 ชิ้น (465 ใน "เฝ้า 1 เฝ้าคู่แข่ง") · ฐานเทสต์ 58 อัน · จุดย้อน 287 จุด + บันทึก 4,466 แถว + ไฟล์ผัง 241 ไฟล์ (219 MB) เหลือ 💾 38 · ตัด `mongod.log` 628 MB · compact dryRun 0 MB
- **รอบ 26 พ.ย. 17:37–17:45**: ชิ้นงาน/งานที่ขึ้นลบ 156+2 · จุดย้อน 209 จุด + บันทึก 5,610 แถว + ไฟล์ผัง 169 ไฟล์ (305 MB) เหลือ 💾 43 · `blobs.sweep` 72 ไฟล์ 7 MB
  - compact ไม่ได้ทำ: ที่ว่างใน `blobs.chunks` 65 MB จาก 1,394 MB (ต่ำกว่า 20%) dryRun ตอบ 0 · compact ก่อนหน้า 26 พ.ย. 01:40 1301 → 1171 MB
  - ครั้งหน้า dryRun แค่ `blobs.chunks` ก็พอ (ทุก collection ใช้ ~15 นาที ได้ผลแค่ตัวนี้)
- **ภาพรวมที่เห็นจากรอบเหล่านี้**
  - จุดย้อนอัตโนมัติโตราว 100–200 จุดต่อวัน (โรงงานเพิ่มเป็น 39 แห่งเมื่อ 27 พ.ย.)
  - ชิ้นงานที่ขึ้นลบเล็กมาก (156 ชิ้น 0.2 MB) ที่กินที่คือไฟล์ในคลัง ไฟล์ที่ใช้อยู่จริง 2.65 GB ก่อนบีบ (30,310 ไฟล์)
  - ไฟล์ในคลังแยกตามชนิด (26 พ.ย. ก่อนบีบ): รูป ~200 MB (372 ไฟล์) · 📄 คลังเอกสาร ~280 MB (213 ฉบับ, เก็บโดยตั้งใจ) · ข้อมูลของรอบรันที่ผ่านมา ~1.9 GB (ก้อนใหญ่สุด) · ผังรุ่นเก่า (`flow_versions`) ~300 MB
- **ไฟล์สำรอง `"snapshot": false` (27–28 พ.ย.)** แก้แล้วในข้อ 205 (`backup.make_backup`): แช่แข็งทีละฐาน แล้วคัดลอกไฟล์ในคลังนอกภาพ · ถ้า MongoDB ยังรักษาภาพไม่ไหว (code 239/246, `backup.SNAPSHOT_LOST`) จะอ่านใหม่แบบธรรมดาทั้งชุด และ manifest บอก `false`

### เรื่องที่ยังรอคุณTop

- ข้อ 3.ก (กวาดไฟล์อัตโนมัติ และปุ่มบนหน้าจอ)
- ข้อ 3.จ (ให้ `trim` เก็บแค่ 💾 เองไหม)
- ข้อ 3.ฉ (ให้ตัด `mongod.log` เองตามเวลาไหม)

## 6. สคริปต์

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
  - ราว 8 นาที (ดูจากดิสก์: สำรองอัตโนมัติ 7 ธ.ค. 21:50 → 21:58) สั่งซ้ำระหว่างนั้นได้ 409
  - **อย่าสั่งตอนสำรองอัตโนมัติกำลังทำ** (ราว 21–22 น. และเลื่อนช้าลงทุกวัน) ตัวอัตโนมัติไม่ได้ใช้ล็อกเดียวกับปุ่ม จึงทำซ้อนกันได้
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

## 7. หลุมที่เคยตก

- **`compact` ถูกปฏิเสธบน primary** ต้องใส่ `force=True`
- **อ่านใน snapshot session แล้ว `listCollections` ถูกปฏิเสธ (code 72)** ให้ list collection ก่อนเปิด snapshot (ดู `blobs._named_in_databases`, `backup._collections`)
- **ตัวกวาดไฟล์อ่านทุกฐานในภาพเดียว** MongoDB รักษาภาพได้แค่ 300 วินาที (`minSnapshotHistoryWindowInSeconds`) ฐานใหญ่ขึ้นหรือเครื่องหนักจะได้ 503 / `SweepError` (code 239) ไม่มีอะไรถูกลบ ลองตอนเครื่องว่าง (ความเสี่ยงที่ยังเปิดใน `docs/DESIGN-phase8.md`)
- **`blobs.have()` ทำเครื่องหมาย `used_at` ทุกชั่วโมงที่มีคนเช็ก** ไฟล์ที่ถูกเช็กบ่อยจึงไม่ถูกกวาด (ตั้งใจ)
- **อย่า compact ตอนรัน `test_runtime`** เทสต์ใช้ MongoDB ตัวเดียวกันและจะช้าจนล้ม
- **ใน PowerShell `$` ในคำสั่ง `-c` ถูกกลืน** ให้เขียนสคริปต์ลงไฟล์หรือใช้ Bash
- **รันสคริปต์ที่ `import anvil` แล้วได้ `ModuleNotFoundError`** ต้องรันจาก `server/` พร้อม `PYTHONPATH=.`
- **เครื่องนี้ไม่มี `wmic` แล้ว (29 พ.ย.)** คำสั่ง `wmic ... | grep -c unittest` ได้ 0 เสมอ ตัวรอจึงไม่เห็นเทสต์ที่รันอยู่
  - ใช้คำสั่ง `Get-CimInstance Win32_Process` ใต้สคริปต์ 6.1 (หรือแบบที่ฝังในสคริปต์ 6.5) และถือว่าอ่านไม่ได้ = ไม่ว่าง
  - ไฟล์ `count_tests.ps1` ที่เคยใช้อยู่ใน scratchpad ของ session เก่า ไม่ได้อยู่ใน repo
- **ฐานเทสต์มีฐานโรงงานของตัวเอง** (`<ชื่อ>_f_<key>`) ลบแต่ตัวหลักจะเหลือฐานลูกค้าง · ชื่อเทสต์ไม่ได้ขึ้นต้น `anvil_test_` เสมอ (`test_piece_path_*`)
- **สคริปต์ต่อ `MongoClient` ตรงๆ ไม่มี `WrongDatabase` คอยเตือน** ถ้าพิมพ์ `c.anvil.packets` จะได้ 0 แถวเงียบๆ แล้วนึกว่าไม่มีอะไรให้ลบ
