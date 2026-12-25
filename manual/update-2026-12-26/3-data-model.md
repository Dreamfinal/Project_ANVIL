# 3. Data Model: ข้อมูลอยู่ที่ไหน

ANVIL ใช้ MongoDB ตัวเดียว (พอร์ต 27027) แต่แบ่งเป็น **ฐานกลาง 1 ฐาน + ฐานของแต่ละโรงงาน** และมี **คลังไฟล์ GridFS** อยู่ในฐานกลาง

ผังที่วาด (ไฟล์ `ผัง.anvil.json`) **ไม่ได้อยู่ใน MongoDB**
- อยู่ในโฟลเดอร์โปรเจกต์บนดิสก์ (`server/anvil/projects.py:43` `FLOW_FILE`, เขียนด้วย `write_project` ที่ `projects.py:278`)
- รายชื่อโปรเจกต์อยู่ที่ `data/projects.json`

## 1. ฐานกลางกับฐานต่อโรงงาน

| | ฐานกลาง | ฐานของโรงงาน |
|---|---|---|
| ชื่อ | `anvil` (ตั้งด้วย `ANVIL_DB`, `server/anvil/db.py:18`) | `anvil_f_<key>` (`db_name`, `server/anvil/store.py:73-74`) |
| เก็บอะไร | ของที่ทุกโรงงานใช้ร่วม: เครื่อง สมาชิก การตั้งค่า ท่อข้ามโรงงาน ถังจำ คลังไฟล์ | ของที่รอบรันของโรงงานนั้นทำ: runs, jobs, packets, Note, ประวัติการแก้, คลัง Agent |
| เขียนไว้ที่ | `server/anvil/store.py:1-18` (คำอธิบายบนสุดของไฟล์) | ชื่อ collection ทั้งหมดอยู่ใน `FACTORY_COLLECTIONS` (`store.py:34-53`) |

**`key` ของโรงงานมาจากไหน:**

- ทะเบียนโรงงานคือ collection `factory_dbs` ในฐานกลาง (`REGISTRY`, `store.py:57`) มีดัชนีไม่ซ้ำที่ `name`
- `store.for_flow(db, ชื่อโรงงาน)` (`store.py:254-286`) ทำตามลำดับ:
  - หาทะเบียนจากชื่อ
  - ถ้าไม่มี สร้าง key ใหม่ = `uuid4().hex[:8]` (`store.py:267`)
  - บันทึก `{_id: key, name, db, created_at}`
  - สร้างดัชนี และเขียน `about = {_id: "factory", key, name}` ลงฐานของโรงงาน
- **เปลี่ยนชื่อโรงงาน:** ใช้ `store.rename` (`store.py:504-522`) key เดิมไม่เปลี่ยน
- **ลบโรงงาน:** ใช้ `store.retire` (`store.py:525-540`)
  - ไม่ได้ลบฐานทิ้ง แค่ติด `deleted_at` และเปลี่ยนชื่อเป็น "… · ลบแล้ว <key>"
  - `for_flow` ไม่เปิดโรงงานที่ลบแล้ว (ข้อ 280, `store.py:280`): `create=False` ได้ `None` · `create=True` ถูกปฏิเสธ
    - ก่อนหน้านี้ สคริปต์ที่ไล่ทุกแถวใน `factory_dbs` เองทำให้ฐานเปล่ากลับมา 77 ฐาน
    - สคริปต์ที่ต้องไล่ทุกโรงงาน ให้ใช้ `store.all_factories(db)`
  - โค้ดที่วนทุกโรงงานกรองด้วย `LIVE = {"deleted_at": {"$exists": False}}` (`store.py:295`)
- **id ของรอบ งาน และเวอร์ชัน มี key ของโรงงานติดอยู่** เช่น `run_<key>_<hex>` (`scoped_id`, `store.py:155-158`)
  - หาเจอโดยไม่ต้องถามทุกโรงงาน
  - ใช้ผ่าน `store.on` / `queue.on_run` / `on_job` / `on_version` (`server/anvil/queue.py:145-164`)

**กันใช้ผิดฐาน (ข้อ 127):**

- `FactoryDB` (`store.py:77-110`) ทำตัวเหมือน Database ของ pymongo
  - ถ้าขอ collection ที่อยู่ใน `FACTORY_COLLECTIONS` จะไปฐานของโรงงาน
  - collection อื่นจะไปฐานกลาง (`_home`, `store.py:89-90`)
- `CentralDB` (`store.py:117-133`) คือฐานกลางที่ Server ถือ (`guarded`, ใช้ที่ `db.py:147`)
  - ถ้าขอ `runs`, `jobs`, `packets` … จะได้ `WrongDatabase` ทันที (`store.py:113-129`)
- `store.plain(db)` (`store.py:143-148`) ปิดการปฏิเสธนี้
  - ใช้ได้แค่ตัวย้ายข้อมูลครั้งเดียว (`migrate`, `store.py:635`) กับระบบสำรองข้อมูล
- lint **L4** จับกรณีเขียนตรงๆ ตั้งแต่ตอนเขียนโค้ด (`server/anvil_lint.py:214-244`)

## 2. Collection ในฐานกลาง (`anvil`)

| Collection | โมดูลที่ดูแล | ใช้ทำอะไร |
|---|---|---|
| `factory_dbs` | `store.py:269, 534` | ทะเบียนโรงงาน (+ `off` ปุ่ม ⏸, `run_at`, `deleted_at`) |
| `pictures_gone` | `pictures.py` | 🖼 รูปที่ลบเองหลังใช้เสร็จ (ข้อ 283) เก็บ 30 วัน ให้หน้าจอบอกเหตุผล |
| `workers` | `queue.py:2170` (`register_worker`) | เครื่องรับงาน: กุญแจ (เก็บแค่ sha) ป้าย อนุมัติ ถอนสิทธิ์ รุ่นชุดโปรแกรม |
| `members` | `members.py:86` | สมาชิกทีม: สถานะ สิทธิ์ (`ROLES`, `members.py:29`) และ sha ของกุญแจ |
| `settings` | `teamshare.py:44` (`team_share`), `panelstore.py:25` (`panel_main`), `store.py:647` | ค่าทั้ง Server เช่น โรงงานที่เปิดให้ทีม |
| `run_presets` | `api.py:3378` | แบบการรันที่บันทึกไว้ |
| `flow_schedules`, `gate_controls` | `gates.py:529`, `gates.py:489` | เวลาของเกตนาฬิกา · สวิตช์จริงของวาล์ว |
| `factory_inbox`, `run_groups` | `factories.py:176`, `factories.py:114` | ชิ้นที่ส่งข้ามโรงงาน · รันหลายโรงงานพร้อมกัน |
| `memory_buckets`, `memory_entries`, `memory_keys` | `memory.py:313-324` | 🛢 ถังจำ **ใช้ร่วมทุกโรงงานตามชื่อถัง** |
| `comment_requests` | `comments.py:203` | คิวคำขอคำชี้แจง |
| `doc_store`, `doc_urls`, `doc_wanted` | `docstore.py:408-453` | 📄 คลังเอกสาร (PDF/หน้าเว็บเป็นข้อความ) |
| `notice`, `read_links` | `notice.py:49`, `readlink.py:29` | 📢 ประกาศ · 🔗 ลิงก์อ่านของกล่องเก็บของ |
| `flow_renames`, `team_made`, `share_imports` | `teamshare.py:27`, `api.py:711`, `api.py:1062` | ชื่อเก่า→ใหม่ · โรงงานที่ทีมสร้าง · ของที่นำเข้าจากเว็บทีม |
| `tool_uploads`, `agent_past` | `toolchange.py:589-593`, `past.py:89` | ไฟล์ที่เครื่องมือ AI อัป (หมดอายุ 2 วัน) · Agent รุ่นเก่า |
| `blobs.files`, `blobs.chunks` | `blobs.py:33-35` | คลังไฟล์ GridFS (หัวข้อ 4) |

**ไม่มี** collection ของ session ผู้ใช้ สมาชิกใช้กุญแจ `mk_…` ที่เก็บเป็น sha ใน `members`

## 3. Collection ในฐานของโรงงาน (`anvil_f_<key>`)

| Collection | เขียนที่ | ใช้ทำอะไร |
|---|---|---|
| `flow_versions` | `queue.py:202` (`publish`) | ผังที่เผยแพร่แล้วพร้อมผลคลี่ (`compiled`) แต่ละรอบรันใช้เวอร์ชันของตัวเอง |
| `runs` | `queue.py:907` | รอบรัน |
| `jobs` | `queue.py:1957` (`_new_job`) | งานในคิว |
| `packets` | `queue.py:2040-2051` (`send`) | ชิ้นงานที่ไหลในท่อ |
| `join_buffers`, `gate_held`, `gate_timers`, `gate_seen` | `queue.py:1900`, `gates.py:71-159` | ของที่รอจับคู่ ของที่เกตกักไว้ ตัวจับเวลา เครื่องหมาย "มาก่อนได้ก่อน" |
| `series_locks`, `series_done` | `queue.py:1033-1036` | ล็อกตอนปิดชุดของรอบ |
| `receipts` | `queue.py:2710` | ใบรับของคำสั่งจากเครื่องรับงาน กันทำซ้ำเมื่อส่งซ้ำ |
| `box_counters` | `queue.py:2520` | นับงานที่กำลังทำของแต่ละกล่อง (ทำพร้อมกันไม่เกิน n) |
| `edit_log`, `edit_points` | `history.py:197, 234` | ประวัติการแก้ผัง · จุดย้อน และ 💾 ช่องบันทึก 10 ช่อง (`SLOTS`, `history.py:39`) |
| `notes`, `note_hist` | `notes.py:80, 86` | 📝 Note ของโรงงาน และประวัติ |
| `memory_hits`, `claim_lists` | `memory.py:330, 482` | ถังจำทำอะไรกับชิ้นไหน · รายชื่อของเกต 🎫 จองคิว |
| `stock_log` | `stock.py:90` | 🕘 ใครแบ็กอัป/คืน/ลบอะไรที่กล่องไหน (30 วัน) |
| `change_requests`, `box_past` | `toolchange.py:1319`, `past.py:89` | คำขอแก้จากเครื่องมือ AI (หมดอายุ 24 ชม.) · ของเดิมในกล่อง |
| `agents`, `agents_undo` | `agents.py:202, 377` | 📚 คลัง Agent ของโรงงาน และของที่เพิ่งลบ (เลิกทำได้ 1 วัน) |
| `about` | `store.py:279` | บอกว่าฐานนี้เป็นของโรงงานไหน |

**ของที่ไม่ได้เป็น collection แยก:**

- **🧭 เส้นทาง / 🌳 Family tree** คำนวณจาก `packets.origin.*` และ `jobs.took` ทุกครั้งที่ขอ (`server/anvil/lineage.py:35-40`)
- **🗂 ตู้เอกสาร** คือ packets + `factory_inbox` + Note (`server/anvil/cabinet.py:1-14`)
- **ห้องผังสด** อยู่ในหน่วยความจำของ Server แล้วเขียนลงโฟลเดอร์โปรเจกต์ (`server/anvil/live.py:3-16`)

## 4. คลังไฟล์ (blobs, `server/anvil/blobs.py`)

- **ที่เก็บ:** GridFS bucket ชื่อ `blobs` อยู่ในฐานกลางเสมอ (`BUCKET`, `blobs.py:33`)
- **ชื่อไฟล์:** ไฟล์ทุกชิ้นตั้งชื่อด้วย sha256 ของเนื้อไฟล์ จึงเก็บครั้งเดียวแม้หลายที่ใช้
- **ใครอ้างถึงไฟล์บ้าง:**
  - ไฟล์ในชิ้นงาน: `items[{name, sha256, size}]`
  - ไฟล์ของกล่อง: `scripts`, `examples`, `panel`, `form.schema/rules`
  - `agents_md_ref` ของเวอร์ชันผัง
  - log ของงาน
  - จุดย้อนของประวัติการแก้
  - เอกสารในคลังเอกสาร
- **ทางเดียวที่ให้ใช้** (lint **L5**, `server/anvil_lint.py:247-268`, ยกเว้น `blobs.py` และ `backup.py`):
  - `blobs.put(db, data)` (`blobs.py:72`): เก็บไฟล์ถ้ายังไม่มี และทำเครื่องหมายว่าใช้
  - `blobs.have(db, shas)` (`blobs.py:80`): เช็กว่ามีไหม และต่ออายุเครื่องหมาย `metadata.used_at` (ไม่เกินชั่วโมงละครั้ง, `TOUCH_EVERY`)
  - `blobs.drop(db, sha)` (`blobs.py:123`): ลบไฟล์ แต่ไม่ลบถ้าเพิ่งใช้ภายใน 2 ชม. (`DROP_IDLE`)
- **🖼 รูปที่ใช้เสร็จแล้วลบเอง (ข้อ 283, `server/anvil/pictures.py`):**
  - ตั้งชั่วโมงในช่อง `picture_hours` ของกล่อง (รูปที่ส่งออก) หรือของ 📥 กล่องเก็บของ (รูปที่มาถึง) ได้ 3–720 ค่าเริ่มต้นปิด
  - `pictures.sweep` (`pictures.py:127`) ลบเฉพาะไฟล์ที่เป็นรูปจริงผ่าน `blobs.drop_unused_since` (`blobs.py:142`) และไม่ลบรูปที่ยังมีงานรออยู่ในโรงงานไหนก็ตาม
  - ที่ลบแล้วจดใน `pictures_gone` 30 วัน · `GET /api/blobs/{sha}` ตอบ 410 พร้อมเหตุผล
- **ตัวกวาดไฟล์ที่ไม่มีใครใช้** (`unused` / `sweep`, `blobs.py:296-312`):
  - ไฟล์จะรอดถ้า:
    - sha ปรากฏในเอกสารใดๆ ของทุกฐาน (รวมโรงงานที่ลบแล้ว, `_named_in_databases`, `blobs.py:188`)
    - หรือปรากฏในไฟล์ผังบนดิสก์
    - หรือถูกใช้ภายใน 7 วัน (`GRACE`, `blobs.py:36`)
  - รันด้วยมือเท่านั้น: `GET /api/files/unused` และ `POST /api/files/unused/delete` (`api.py:4218-4237`)
  - ต้องมีชุดสำรองที่ใหม่กว่า 24 ชม. ก่อน (`SWEEP_BACKUP_HOURS`, `api.py:4197`)
  - เหตุผลที่ต้องผ่าน `blobs.py` เท่านั้น: โค้ดที่ดู `blobs.files` เองแล้วค่อยเขียนอ้างอิง จะชนกับตัวกวาด (`blobs.py:17-18`)

## 5. การลบและการสำรอง

- **ลบชิ้นงาน = ติดป้าย ไม่ได้ลบจริง**
  - packets ได้ `deleted: True, deleted_at` (`stock.py:956-957`)
  - งานที่พักไว้ได้ `CANCELLED` + `deleted` (`stock.py:960`)
  - ตัวอ่านทุกตัวกรอง `"deleted": {"$ne": True}`
- **ตัวกวาดของที่ติดป้ายลบ** ไม่ได้อยู่ในโค้ด ANVIL
  - คุณTopทำเองตามขั้นใน `docs/handoff-ลบและคอมแพคฐานข้อมูล.md` (§3 และสคริปต์ 6.2)
  - ข้อเท็จจริงสำคัญ: **ของที่ติดป้ายลบจะหายถาวรเมื่อไรก็ได้** ห้ามสร้างระบบ "ถังขยะ/เลิกทำ" บนข้อมูลที่ติดป้ายลบ (`stock.py:74-77`)
- **สำรองข้อมูล** (`server/anvil/backup.py`):
  - zip ทุก 24 ชม. เก็บ 2 ชุด (`AUTO_KEEP`, `backup.py:34`)
  - ข้างในมี:
    - ฐานกลาง `db/<coll>.jsonl`
    - ทุกโรงงาน `factories/<key>/<coll>.jsonl` (รวมที่ลบแล้ว)
    - `blobs/<sha256>`
    - `flows/`
    - โฟลเดอร์โปรเจกต์และ `projects.json`
    - `manifest.json` (มีช่อง `snapshot`)
  - **ไม่มีรหัสลับ** (`backup.py:12-14`)
  - อ่านทีละฐานใน snapshot ของตัวเอง (`backup.py:56-91`)
  - กู้คืนด้วย `server\anvil_cli.py restore <ไฟล์>` (ดู [1-overview.md](1-overview.md) หัวข้อ "คำสั่งที่ใช้บ่อย" และ [7-move-to-new-machine.md](7-move-to-new-machine.md) ข้อ 5)
- **ส่งออกผังเป็นไฟล์อ่านได้** (`scripts/export_factories.py`, 26 ธ.ค. 2569):
  - อ่านจาก Server ที่เปิดอยู่ ไม่แก้อะไร · ได้ผัง คลัง Agent ไฟล์ทุกไฟล์ที่ Agent อ้าง (ตรวจ sha256) Note และแบบการรัน ของทุกโรงงาน
  - ไม่มีรอบรัน ชิ้นงาน ถังจำ สมาชิก เครื่องรับงาน หรือกุญแจ
  - ชุด 26 ธ.ค. อยู่ที่ `exports/factories-2026-12-26/` (`exports/.gitattributes` สั่งให้ Git เก็บทุกไบต์ตามเดิม)
  - ยังไม่มีตัวนำเข้ากลับ ทางกู้ที่ครบคือไฟล์สำรอง zip

## 6. หน้าตาเอกสารหลัก

**ผัง (`anvil-flow/1`)**
- ตัวอย่างเต็มอยู่ที่ `docs/flow-format.md:5-33`
- ชนิดใน TypeScript:
  - `Flow` (`editor/src/types.ts:276`) = `{schema, name, nodes, edges}`
  - `FlowNode` (`types.ts:251-274`): `kind` เป็น box / group / gate / sticker
  - `Executor` (`types.ts:59-107`)
  - `GateConfig` (`types.ts:164-218`)

**เวอร์ชันที่เผยแพร่** (`queue.py:201-202`): `{_id: v_<key>_…, name, flow, compiled, created_at}`
- `compiled` = ผลของ `compile_flow`: `{boxes, gates, routes, upstream, entries, entry_ports, sinks, issues, ok}` (`compile.py:692-702`)

**รอบรัน (run)** (`queue.py:876-903`)
- ช่องหลัก: `_id`, `version_id`, `name`, `ai`, `inputs`, `range`, `workers`, `box_workers`, `member`/`admin`/`by`, `loop`, `series`, `counters`
- ช่องที่เพิ่มทีหลัง: `held`/`stop` (`queue.py:1479`) และ `cancelled` (`queue.py:3824`)
- **ไม่มีช่อง "จบแล้ว"** สถานะคำนวณใหม่ทุกครั้งที่ถาม (`_status_of`, `queue.py:3115`)

**งาน (job)** (`queue.py:1957-1976`)
- ช่องหลัก:
  - `run_id`, `box`
  - `inputs{port: [packet ids]}`, `trace`, `took`
  - `status`, `attempt`
  - `requires` (ป้ายที่เครื่องต้องมี)
  - `workers`/`member` (จำกัดเครื่อง)
  - `concurrency`, `run_cap`/`box_cap`, `not_before`
  - `lease{worker, token_hash, expires_at}`
- สถานะที่เป็นไปได้: READY · HELD · CLAIMED · DONE · FAILED · DEAD · CANCELLED

**ชิ้นงาน (packet)**
- ช่องหลัก: `{_id: pk_…, run_id, trace, origin, items, data, hops}` (`queue.py:956-957`)
- `origin{box, port, job, n}` บอกว่างานไหนทำออกมา (`queue.py:2139-2140`)
- `sink: True` = ผลท้ายผัง
- `dropped` + `drop_reason` = ตกหล่น เช่น เจอวาล์วปิด
- `sent_to` = ส่งไปโรงงานอื่นแล้ว
- `trace` คือ "เรื่องเดียวกัน": ชิ้นจากงานเดียวกันมี trace เดียวกัน ใช้จับคู่ที่เกต AND และกล่องที่รอของครบ
