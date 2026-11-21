# Handoff: ลบข้อมูลและ compact ฐานข้อมูลของ ANVIL

เขียนเมื่อ 19 พ.ย. 2569 จาก session ที่ทำข้อ 166 (กวาดไฟล์ที่ไม่มีใครใช้) และลบประวัติของโรงงานที่ลบแล้ว
ไฟล์นี้สำหรับ AI ใน session ใหม่ อ่านให้จบก่อนลบอะไร และทำตาม AGENTS.md ด้วย (คุยกับคุณTop เป็นภาษาไทยง่ายๆ, คอมมิทเมื่อสั่งเท่านั้น, ห้าม push)

---

## 1. ข้อมูลอยู่ที่ไหน

- **MongoDB 8.0** เป็น replica set ชื่อ `rs0` มีเครื่องเดียว (`127.0.0.1:27027`) ต่อด้วย
  `MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True)`
- **ฐานข้อมูลกลาง `anvil`**
  - `factory_dbs`: รายชื่อโรงงานทั้งหมด `{_id, name, db, created_at, deleted_at?}`
    - โรงงานที่ลบแล้วไม่ได้หายไป แค่มี `deleted_at` และชื่อลงท้ายด้วย "· ลบแล้ว xxxx"
  - **คลังไฟล์ GridFS bucket `blobs`** (`blobs.files` และ `blobs.chunks`)
    - ตั้งชื่อไฟล์ด้วย sha256 ของเนื้อไฟล์ (เนื้อเหมือนกันเก็บครั้งเดียว)
    - เป็นส่วนที่ใหญ่ที่สุดของฐานข้อมูล
- **ฐานข้อมูลของแต่ละโรงงาน `anvil_f_<key>`**
  - runs, jobs, packets …
  - `edit_points`: จุดย้อนผัง แต่ละจุดชี้ไฟล์ผังทั้งผังใน `blobs` ด้วย `sha` ราว 2.4 MB ต่อจุด
  - `edit_log`: แถวบันทึกว่าใครแก้อะไร (เล็ก)
- **ไฟล์สำรอง** อยู่ที่ `data/backups/anvil-*.zip`
  - **แบบอัตโนมัติ** (`anvil-auto-*`): ทำทุก `ANVIL_BACKUP_HOURS` ชั่วโมง (ค่าเริ่มต้น 24) และเก็บไว้ `ANVIL_BACKUP_KEEP` ไฟล์ (ค่าเริ่มต้น 7)
  - **แบบกดเอง** (`anvil-manual-*`) **ระบบไม่เคยลบให้** จะกองเพิ่มเรื่อยๆ ต้องลบเอง

ขนาดเมื่อ 19 พ.ย. หลังงานในข้อ 5:
- ฐานข้อมูลกลางบนดิสก์ราว 690 MB ส่วนใหญ่เป็น `blobs.chunks`
- ประวัติของโรงงานที่ยังใช้อยู่ราว 750 MB (ขนาดก่อนบีบอัด)
- ไฟล์สำรองหนึ่งไฟล์ราว 1.5 GB

## 2. กติกาก่อนลบ (ห้ามข้าม)

1. **คุณTop ต้องเลือกขอบเขตเอง** บอกเป็นตัวเลขว่าจะลบกี่ชิ้น/กี่ MB และย้ำว่าเอาคืนไม่ได้ ห้ามขยายขอบเขตเอง
   - 19 พ.ย. คุณTop เลือก "ลบเฉพาะประวัติของโรงงานที่ลบไปแล้ว" ไม่ได้เลือกลบประวัติของโรงงานที่ยังใช้อยู่
2. **ห้ามลบจุดใน 💾 ช่องบันทึก** (`edit_points` ที่มี `slot`) คุณTop สั่งไว้ว่า "มีแค่คนเท่านั้นที่เข้ามาลบเอง" (`history.py` หัวไฟล์) ถ้าจะลบต้องถามคุณTop ชัดๆ ก่อน
3. **ต้องมีไฟล์สำรองที่อายุไม่เกิน 24 ชั่วโมง** ก่อนลบไฟล์ในคลัง เพราะไฟล์ที่ลบแล้วกลับมาได้จากไฟล์สำรองเท่านั้น (คำสั่ง 🧹 ของ Server ก็เช็กข้อนี้: `SWEEP_BACKUP_HOURS`)
4. **ลบไฟล์ในคลังผ่าน `server/anvil/blobs.py` เท่านั้น** (กฎ L5) ห้ามสั่ง `blobs.files.delete_*` หรือ `bucket.delete` เอง
   - ฟังก์ชันใน blobs.py ไม่ลบไฟล์ที่เพิ่งถูกเก็บหรือถูกใช้ (`DROP_IDLE` = 2 ชั่วโมง, `GRACE` = 7 วันสำหรับตัวกวาด) จึงไม่ชนกับงานที่กำลังเขียนไฟล์เดียวกันอยู่
5. **ก่อนลบไฟล์ ต้องเช็กว่าไม่มีอะไรอื่นชี้ไฟล์นั้นอยู่**
   - sha เดียวกันอาจถูกใช้ทั้งจุดของโรงงานที่ลบแล้วและโรงงานที่ยังอยู่ (โรงงานที่ก๊อปมา)
   - ใช้ `blobs._look(db, places, grace)` ซึ่งอ่านทุกฐานข้อมูลและไฟล์ผังบนดิสก์ แล้วลบเฉพาะไฟล์ที่ไม่มีใครชี้
6. **ลบไฟล์สำรองเก่าได้ก็ต่อเมื่อทำไฟล์ใหม่และตรวจผ่านแล้ว** (`backup.check(path)` ตรวจ CRC ของทุกส่วน) ต้องเหลือไฟล์สำรองอย่างน้อยหนึ่งไฟล์เสมอ
7. **compact หรืองานหนักอื่นๆ ให้ทำตอนที่ทุกเครื่องว่าง** (busy 0 จาก `GET /api/workers`) และให้เช็กในคำสั่งเดียวกับที่ลงมือ

## 3. การลบมีสามแบบ

### ก. ไฟล์ที่ไม่มีใครใช้แล้ว (มีคำสั่งให้แล้ว, ข้อ 166)

- ดูก่อน (อ่านอย่างเดียว ใช้เวลาเป็นนาที):
  ```
  curl -s http://127.0.0.1:8790/api/files/unused
  ```
- ลบจริง (ต้องมีไฟล์สำรองอายุไม่เกิน 24 ชั่วโมง):
  ```
  curl -s -X POST http://127.0.0.1:8790/api/files/unused/delete -H "Content-Type: application/json" -d "{\"all\": true}"
  ```
- ลบเฉพาะไฟล์ที่ไม่มีอะไรชี้ และไม่มีใครใช้มา 7 วัน
- ยังไม่มีปุ่มในหน้าจอ และยังไม่ทำงานเองตามเวลา
  - ทางที่เสนอไว้: ให้กวาดต่อท้ายการสำรองอัตโนมัติแต่ละรอบ
  - คุณTop ยังไม่ได้ตัดสินใจ

### ข. ประวัติการแก้ (edit history)

- **ระบบลบเองอยู่แล้วบางส่วน** (`history.trim`): เก็บทุกจุดของ 2 วันล่าสุด (ไม่เกิน 300 จุด) และก่อนหน้านั้นเก็บจุดสุดท้ายของแต่ละวัน**ตลอดไป** ประวัติจึงโตเรื่อยๆ ตามจำนวนวันที่มีคนแก้
- **โรงงานที่ลบแล้ว:** ลบประวัติไปแล้วเมื่อ 19 พ.ย. ด้วยสคริปต์ในข้อ 6.1 และตอนค่ำวันเดียวกันก็ลบฐานข้อมูลทั้งก้อนของโรงงานพวกนี้ไปด้วย (ข้อ 3.ง)
- **โรงงานที่ยังใช้อยู่:** ยังไม่ได้ลบ และต้องให้คุณTop เลือกก่อน ตัวเลือกที่เคยเสนอไว้ (ตัวเลขของวันที่ 19 พ.ย.):
  - เก็บไว้แค่ช่อง 💾 กับจุดล่าสุดของแต่ละโรงงาน ได้คืนราว 750 MB
  - ลบหมดรวมช่อง 💾 (ขัดกับกติกาข้อ 2.2 ต้องให้คุณTop ยืนยันเรื่องนี้โดยตรง)
  - ทางกลาง: ตั้งให้ `trim` เก็บจุดรายวันไว้แค่ N วันแทนที่จะเก็บตลอดไป
    - ต้องแก้ `history.py` และจดเป็นข้อใหม่ใน `docs/DESIGN-phase7.md`
    - ต้องวางแผนให้คุณTop ดูก่อนลงมือ
- **วิธีลบจุดให้ถูก:**
  - ลบ `edit_points` ก่อน แล้วค่อยลบไฟล์ของจุดนั้นเฉพาะเมื่อไม่มีจุดอื่นหรือสิ่งอื่นชี้แล้ว (ดู `history._drop` และกติกาข้อ 2.5)
  - หลังลบประวัติ หน้า "ประวัติการแก้" ของโรงงานนั้นจะย้อนไปจุดที่ลบไม่ได้แล้ว

### ค. ชิ้นงานที่กดลบใน 📦 งานคา

- การกดลบเป็นแค่การทำเครื่องหมายไว้ ข้อมูลยังอยู่
  - packets ได้ `deleted: true, deleted_at`
  - jobs ที่ค้างอยู่ได้ `status: CANCELLED, deleted: true` (`stock.py` ฟังก์ชัน `delete`)
- ไฟล์แนบของชิ้นเหล่านี้ยังมีเอกสารชี้อยู่ ตัวกวาดในข้อ ก. จึงยังไม่ลบ
- **ยังไม่ได้ทำ (ขั้น 2 ของแผน)**
  - ต้องออกแบบก่อนว่าชิ้นที่ลบแล้วจะเก็บไว้นานแค่ไหน ใครเอาคืนได้บ้าง และรายงานผลรันเก่าที่อ้างชิ้นนั้นจะเป็นอย่างไร
  - ต้องวางแผนให้คุณTop ดูก่อน

### ง. ฐานข้อมูลทั้งก้อนของโรงงานที่ลบแล้ว (ทำแล้ว 19 พ.ย. ค่ำ)

- `store.retire` ไม่ลบฐานข้อมูลของโรงงาน แค่เปลี่ยนชื่อในรายชื่อ เผื่อมีคนเอาโฟลเดอร์คืนจากถังขยะ ฐานข้อมูลจึงยังมีรอบรัน งาน ชิ้นงาน และรุ่นผังครบ
  - ไฟล์ในคลังที่เอกสารพวกนี้ชี้อยู่ ตัวกวาดก็ลบไม่ได้ เพราะ `blobs._databases` อ่านทุกฐานข้อมูล รวมฐานของโรงงานที่ลบแล้วด้วย
- 19 พ.ย. คุณTop เลือกให้ลบทั้งก้อน ใช้สคริปต์ในข้อ 6.4 ซึ่งเช็ก busy ก่อน ลบฐานข้อมูล แล้วลบไฟล์ที่มีแค่ฐานพวกนั้นชี้
- แถวใน `factory_dbs` ยังเก็บไว้ (บอกว่าเคยมีโรงงานนี้) แต่ชี้ไปฐานข้อมูลที่ไม่มีแล้ว
  - **ระวัง (เคยพลาด):** โค้ดก่อนข้อ 184 ไล่ดูโรงงานที่ลบแล้วด้วย และสร้างดัชนีให้ตอน Server เปิด ฐานทั้ง 46 จึงกลับมาเป็นฐานเปล่าหลัง Server เปิดใหม่ 20 พ.ย. 02:24
  - ข้อ 184 (`store.LIVE` ใน `all_factories` / `by_key`) แก้แล้ว และลบฐานเปล่า 46 ฐานอีกรอบหลัง Server เปิดใหม่ 20 พ.ย. 10:48
- **ผลที่ตามมา:** ถ้าเอาโฟลเดอร์ของโรงงานพวกนี้คืนจากถังขยะ จะได้แค่ผัง ไม่มีประวัติรอบรันเก่า
- ถ้ามีโรงงานถูกลบเพิ่ม ต้องถามคุณTop ก่อนลบฐานของโรงงานนั้น การเลือกครั้งนี้ใช้กับ 46 โรงงานชุดนี้เท่านั้น

### จ. ของที่ไม่ได้อยู่ในสถานะลบ แต่กินดิสก์ (พบ 19 พ.ย. ค่ำ, ยังไม่ได้ทำ)

- **oplog** (`local.oplog.rs`) กินพื้นที่ 969 MB และโตได้ถึง 2,173 MB
  - เป็นบันทึกการเขียนแบบวนทับที่ replica set ต้องมี โค้ดของ ANVIL ไม่ได้ใช้ change stream (ค้น `.watch(` แล้วไม่เจอ)
  - ย่อขนาดได้ด้วย `replSetResizeOplog` แล้วตามด้วย `compact` ที่ `local.oplog.rs`
  - **แต่ MongoDB ไม่ยอมให้เล็กกว่า 990 MB** (code 2 "value must be >= 990") จึงย่อให้เล็กกว่าที่ใช้อยู่ตอนนี้ไม่ได้ ได้แค่ตั้งเพดานไม่ให้โตเกิน 990 MB
  - 19 พ.ย. คุณTop สั่งให้ย่อเหลือ 512 MB แต่ทำไม่ได้ พอถามว่าจะตั้งเพดาน 990 MB ไหม คุณTop เลือก "ปล่อยไว้เหมือนเดิม" จึงไม่ได้เปลี่ยนอะไร
  - การตั้งเพดานเป็นการแก้ค่าตั้งของ MongoDB แบบถาวร ถ้าจะทำต้องถามคุณTop ใหม่
- **`data/mongod.log`** ขนาด 261 MB ไม่เคยถูกตัด
- **`data/db/diagnostic.data`** ขนาด 257 MB (MongoDB จำกัดขนาดเองที่ราว 200–250 MB อยู่แล้ว)
- **ฐานทดสอบที่ค้างอยู่** `anvil_test_*` (17 ฐาน) และ `probe_life` รวมราว 20 MB
  - ก่อนลบต้องเช็กว่าไม่ได้กำลังรัน `test_runtime` อยู่

## 4. Compact (คืนที่ดิสก์ให้ Windows)

- **ลบแล้วดิสก์ไม่ลดเอง**
  - MongoDB (WiredTiger) เก็บที่ว่างไว้ในไฟล์ของมันเพื่อใช้กับข้อมูลใหม่ จึงไม่คืนให้ Windows
  - ถ้าแค่ไม่อยากให้โตต่อ ไม่ต้อง compact
  - ถ้าอยากได้ที่คืนจริง ต้อง compact
- **ดูว่ามีที่ว่างข้างในเท่าไร** (ค่า `freeStorageSize` คือที่ที่ compact น่าจะคืนได้):
  `db.command("collStats", "blobs.chunks")` ดู `storageSize` และ `freeStorageSize`
- **ใน MongoDB 8.0** สั่ง `compact` ได้โดยไม่ต้องปิด Server ระหว่างนั้นยังอ่านและเขียนได้ แต่หนักเครื่อง
  - สั่งทีละ collection: `db.command("compact", "blobs.chunks")` แล้วตามด้วย `"blobs.files"`
  - ถ้า collection ไหนในฐานโรงงานเพิ่งถูกลบข้อมูลเยอะ ก็ compact collection นั้นด้วย
- ใช้สคริปต์ในข้อ 6.2 ซึ่งเช็ก busy ก่อน และพิมพ์ขนาดก่อนและหลัง
- **ต้องใส่ `force=True`** เพราะเครื่อง MongoDB เครื่องเดียวนี้เป็น primary ถ้าไม่ใส่จะถูกปฏิเสธ (code 20 "will not run compact on an active replica set primary")
- **compact จะไม่ทำอะไรถ้าที่ว่างน้อย** WiredTiger ข้ามไฟล์ที่ที่ว่างไม่ถึงราว 20% ของไฟล์
  - 19 พ.ย. ค่ำ `blobs.chunks` มีที่ว่าง 17 MB จาก 680 MB เลยไม่ได้คืนอะไร (681 → 681 MB)
  - ที่ว่างที่เหลือ MongoDB จะใช้ซ้ำกับไฟล์ใหม่เอง ไฟล์จึงไม่โตจนกว่าที่ว่างนั้นเต็ม
  - เช็ก `freeStorageSize` ก่อน ถ้าต่ำกว่า 20% ไม่ต้องสั่ง
- **ลบฐานข้อมูลหรือ collection ทั้งก้อนแล้ว ได้ดิสก์คืนทันที** ไม่ต้อง compact เพราะไฟล์ของมันถูกลบไปด้วย
- **compact ไม่ทำให้ไฟล์สำรองเล็กลง** เพราะไฟล์สำรองเก็บข้อมูล ไม่ได้เก็บที่ว่าง ถ้าอยากให้ไฟล์สำรองเล็กลง ต้องลบข้อมูลจริง (ข้อ 3.ข)

## 5. ทำอะไรไปแล้วบ้าง (19 พ.ย. 2569)

| เวลา | งาน | ผล |
|---|---|---|
| 14:39 | สำรองก่อนกวาด (ข้อ 166) | `anvil-manual-20261119-143642.zip` (ลบไปแล้วตอน 15:44) |
| หลังจากนั้น | กวาดไฟล์ที่ไม่มีใครใช้ | ลบ 513 ไฟล์ 35.9 MB |
| ~15:40 | ลบประวัติของ 46 โรงงานที่ลบแล้ว | 103 จุด, 4,723 แถวบันทึก, ไฟล์ 95/97 (67.6 MB) อีก 2 ไฟล์เพิ่งถูกใช้ไม่ถึง 2 ชั่วโมงจึงเก็บไว้ ตัวกวาดจะลบเองเมื่อครบ 7 วัน |
| 15:42 | สำรองใหม่ผ่าน `POST /api/backups` | `anvil-manual-20261119-154200.zip` 1.54 GB, `snapshot: true`, ผ่าน `backup.check` |
| 15:44 | ลบไฟล์สำรองเก่า 2 ไฟล์ | `anvil-auto-20261119-122913.zip` และ `anvil-manual-20261119-143642.zip` ได้ที่คืนราว 1.5 GB |
| ค่ำ | สำรวจของที่อยู่ในสถานะลบ (อ่านอย่างเดียว) | ฐานของ 46 โรงงานที่ลบแล้ว 72 MB บนดิสก์, ชิ้นงานที่ลบใน 📦 318 ชิ้น (ไฟล์ที่มีแค่ชิ้นพวกนี้ใช้ 0.2 MB จึงไม่ได้ลบ), กล่องรับ `thrown` 1 รายการ |
| ค่ำ | ตรวจไฟล์สำรอง `anvil-auto-20261119-155050.zip` | ผ่าน `backup.check` และมีข้อมูลของ 46 โรงงานครบ |
| ค่ำ | ลบฐานข้อมูลของ 46 โรงงานที่ลบแล้ว (ข้อ 3.ง, สคริปต์ 6.4) | ลบ 46 ฐาน ได้ดิสก์คืนราว 72 MB และลบไฟล์ 610/844 ไฟล์ (66.3 MB ก่อนบีบอัด) อีก 234 ไฟล์มีที่อื่นใช้อยู่ |
| ค่ำ | กวาดไฟล์ที่ไม่มีใครใช้เกิน 7 วัน | 129 ไฟล์ 3.4 MB อีก 430 ไฟล์ 157 MB ยังไม่ครบ 7 วัน จะกวาดได้ราว 26 พ.ย. |
| ค่ำ | compact (สคริปต์ 6.2) | ไม่ได้คืนเลย เพราะที่ว่างไม่ถึง 20% (ดูข้อ 4) |
| 18:31 | สำรองใหม่ | `anvil-manual-20261119-183132.zip` 1.64 GB, `snapshot: true`, ผ่าน `backup.check` |
| 18:33 | ลบไฟล์สำรองเก่า 2 ไฟล์ | `anvil-auto-20261119-155050.zip` และ `anvil-manual-20261119-154200.zip` ได้ที่คืนราว 3.2 GB เหลือไฟล์สำรองไฟล์เดียว |
| 20 พ.ย. 10:48 | แก้ข้อ 184 (โรงงานที่ลบแล้วไม่ถูกเปิดอีก) แล้วเปิด Server ใหม่ | ฐานของโรงงานที่ลบแล้วไม่กลับมาอีก (ตรวจซ้ำ 20 พ.ย. 18:42 และ 21 พ.ย. 03:52 ได้ 0 ทั้งสองครั้ง) |
| 21 พ.ย. 03:55 | ตรวจไฟล์สำรอง `anvil-auto-20261120-184514.zip` | 2.1 GB, ผ่าน `backup.check` |
| 21 พ.ย. 03:59 | ลบไฟล์สำรองเก่า `anvil-auto-20261119-184042.zip` | ได้ที่คืน 1.6 GB เหลือไฟล์สำรองไฟล์เดียว (ไฟล์ manual 18:31 ของ 19 พ.ย. หายไปก่อนหน้านั้นแล้ว ไม่ได้ลบรอบนี้) |
| 21 พ.ย. 04:00 | ลบชิ้นงานและงานที่ขึ้นว่าลบแล้วในโรงงานที่ใช้อยู่ | ชิ้นงาน 494 และงาน 7 (CANCELLED ทั้งหมด) ใน 8 โรงงาน รวมราว 0.4 MB โค้ด `stock._still_there` ถือว่าชิ้นที่หายจากฐานเท่ากับชิ้นที่ลบ จึงลบได้ |
| 21 พ.ย. 04:03 | กวาดไฟล์ที่ไม่มีใครใช้เกิน 7 วัน | 8 ไฟล์ 0.13 MB อีก 545 ไฟล์ 166 MB ยังไม่ครบ 7 วัน (เพิ่มขึ้นเพราะชิ้นงานที่เพิ่งลบปล่อยไฟล์ของมัน) |
| 21 พ.ย. 04:06 | ลบฐานข้อมูลที่เหลือจากการเทสต์ | 20 ฐาน ราว 25 MB ทุกฐานเขียนครั้งสุดท้ายนานกว่า 25 ชั่วโมง หรือไม่มีวันที่ และเช็กในคำสั่งเดียวกันว่าไม่มีเทสต์รันอยู่ |
| 21 พ.ย. 04:08 | ดูว่าควร compact ไหม | ไม่ทำ ที่ว่างนอก oplog เหลือราว 69 MB ก้อนใหญ่ที่สุดคือ `anvil.blobs.chunks` 43 MB (5%) ซึ่งต่ำกว่า 20% |
| 21 พ.ย. ~04:20 | เจ้าของสั่ง "ลบเลย" ไฟล์ที่ไม่มีใครใช้แต่ยังไม่ครบ 7 วัน | `blobs.sweep(..., grace=blobs.DROP_IDLE)` (2 ชั่วโมง) หลังเช็กในสคริปต์เดียวกันว่าเครื่อง busy 0 ไม่มีงานค้างรัน และไฟล์สำรองอายุ 9.5 ชั่วโมง ลบ 545 ไฟล์ 166 MB เหลือไฟล์ที่ไม่มีใครใช้ 0 |
| 21 พ.ย. ~04:25 | ดูว่าควร compact ไหมอีกครั้ง | ไม่ทำ `anvil.blobs.chunks` ว่าง 94 MB จาก 906 MB (10%) ยังต่ำกว่า 20% (ไฟล์ถูกบีบอัดในฐาน 166 MB จึงคืนเป็นที่ว่างราว 50 MB) ที่ว่างนี้ไฟล์ใหม่จะใช้ซ้ำก่อน ไฟล์ฐานจึงยังไม่โตขึ้นสักพัก |

## 6. สคริปต์

สคริปต์ทั้งหมดอยู่ในไฟล์นี้ เพราะโฟลเดอร์ scratchpad ของ session เดิมจะถูกล้าง เวลาใช้ให้วางไว้ใน scratchpad ของ session ตัวเองแล้วรันด้วย
`PYTHONIOENCODING=utf-8 C:\Users\win11\Desktop\ANVIL\server\.venv\Scripts\python.exe <ไฟล์>`

### 6.1 ลบประวัติของโรงงานที่ลบแล้ว (ไม่ใส่ `--do` = นับอย่างเดียว)

```python
# Delete the edit history (edit_points, edit_log) of every factory marked deleted, then the stored flow files those
# points held: only ones no remaining point names and nothing else in the databases or on disk names (blobs._look with
# no grace), and only when not used in the last DROP_IDLE (blobs._delete_if_idle). Pass --do to delete.
import json
import sys
from datetime import timedelta
from pathlib import Path

ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
sys.path.insert(0, str(ROOT / "server"))
from pymongo import MongoClient  # noqa: E402

from anvil import blobs  # noqa: E402

DO = "--do" in sys.argv
MB = 1024 * 1024
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
db = c["anvil"]
gone, live = [], []
for reg in db["factory_dbs"].find():
    (gone if reg.get("deleted_at") else live).append(reg)
cand, pts, logs = set(), 0, 0
for reg in gone:
    f = c[reg["db"]]
    cand |= {p["sha"] for p in f.edit_points.find({}, {"sha": 1})}
    pts += f.edit_points.count_documents({})
    logs += f.edit_log.count_documents({})
still = set()
for reg in live:
    still |= {p["sha"] for p in c[reg["db"]].edit_points.find({}, {"sha": 1})}
cand -= still
print(f"deleted factories {len(gone)} · points {pts} · log rows {logs} · files only they hold {len(cand)}")
if not DO:
    raise SystemExit("count only; pass --do")
for reg in gone:
    f = c[reg["db"]]
    f.edit_points.delete_many({})
    f.edit_log.delete_many({})
reg_file = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg_file.get("projects", {}).values() if e.get("path")]
report, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"filename": 1, "length": 1})}
mine = [fid for fid in doomed if fid in files]
cut = blobs._now() - blobs.DROP_IDLE
deleted = freed = 0
for fid in mine:
    if blobs._delete_if_idle(db, fid, cut):
        deleted += 1
        freed += files[fid].get("length") or 0
print(f"candidate files {len(files)} · nothing names {len(mine)} · deleted {deleted} ({freed/MB:.1f} MB) · "
      f"named elsewhere {len(files) - len(mine)} · used in the last {blobs.DROP_IDLE} kept {len(mine) - deleted}")
```

### 6.2 Compact (ทำเฉพาะเมื่อ busy 0)

```python
# Compact the file store (and the emptied history collections of deleted factories), only when no machine is busy.
import json, time, urllib.request
from pymongo import MongoClient
MB = 1024 * 1024
w = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=10).read())
busy = [(x["name"], x["busy"]) for x in w["workers"] if x.get("busy")]
print("busy:", busy or 0)
if busy:
    raise SystemExit("NOT COMPACTED: machines busy")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", serverSelectionTimeoutMS=3000)
db = c["anvil"]
def size(d, coll):
    s = d.command("collStats", coll)
    return s["storageSize"] + s["totalIndexSize"]
for coll in ("blobs.chunks", "blobs.files"):
    before = size(db, coll); t = time.time()
    r = db.command("compact", coll, force=True)  # the one member is the primary: compact refuses there without force
    print(f"{coll}: {before/MB:.0f} MB -> {size(db, coll)/MB:.0f} MB in {time.time()-t:.0f} s · {r}")
tot = 0
for reg in db["factory_dbs"].find({"deleted_at": {"$exists": True}}):
    f = c[reg["db"]]
    for coll in ("edit_points", "edit_log"):
        if coll in f.list_collection_names():
            b = size(f, coll); f.command("compact", coll, force=True); tot += b - size(f, coll)
print(f"deleted factories' history collections: {tot/MB:.1f} MB back")
```

ถ้าต้องรอให้เครื่องว่าง ให้รันแบบเบื้องหลัง (`run_in_background`) วนเช็ก busy ทุก 30 วินาที แล้วค่อยรันสคริปต์นี้ ห้ามใช้ sleep รอแบบค้างหน้าจอ

### 6.3 สำรองใหม่ ตรวจ แล้วลบไฟล์เก่า

```
curl -s -m 900 -X POST http://127.0.0.1:8790/api/backups
```
- ใช้เวลาราว 1–2 นาที ระหว่างนั้นถ้าสั่งซ้ำจะได้ 409
- ผลที่ได้ควรมี `"snapshot": true` ซึ่งแปลว่าอ่านจากภาพข้อมูลเดียวกันทั้งชุด (ข้อ 169)

จากนั้นตรวจไฟล์ใหม่ใน `server/`:
```
.venv/Scripts/python.exe -c "import sys; sys.path.insert(0,'.'); from pathlib import Path; from anvil import backup; backup.check(Path(r'<ไฟล์ใหม่>')); print('OK')"
```
ผ่านแล้วค่อยลบไฟล์เก่าที่คุณTop ตกลงแล้วเท่านั้น

### 6.4 ลบฐานข้อมูลทั้งก้อนของโรงงานที่ลบแล้ว (ทำเฉพาะเมื่อ busy 0 และคุณTop เลือกแล้ว)

```python
# Drop the whole database of every factory marked deleted (owner 19 Nov 2026 chose this), then delete the stored
# files only those databases named: ones nothing else names now (blobs._look, no grace) and not used in the last
# DROP_IDLE (blobs._delete_if_idle). The registry rows stay (they say the factory existed). Only when no machine is busy.
import json
import sys
import urllib.request
from datetime import timedelta
from pathlib import Path

ROOT = Path(r"C:\Users\win11\Desktop\ANVIL")
sys.path.insert(0, str(ROOT / "server"))
from bson.codec_options import CodecOptions  # noqa: E402
from bson.raw_bson import RawBSONDocument  # noqa: E402
from pymongo import MongoClient  # noqa: E402

from anvil import blobs  # noqa: E402

MB = 1024 * 1024
w = json.loads(urllib.request.urlopen("http://127.0.0.1:8790/api/workers", timeout=10).read())
busy = [(x["name"], x["busy"]) for x in w["workers"] if x.get("busy")]
print("busy:", busy or 0)
if busy:
    raise SystemExit("NOTHING DONE: machines busy")
c = MongoClient("mongodb://127.0.0.1:27027/?directConnection=true", tz_aware=True, serverSelectionTimeoutMS=3000)
db = c["anvil"]
regs = list(db["factory_dbs"].find())
live_dbs = {r["db"] for r in regs if not r.get("deleted_at")}
gone = [r for r in regs if r.get("deleted_at")]
for r in gone:
    assert r["db"].startswith("anvil_f_") and "· ลบแล้ว" in r["name"] and r["db"] not in live_dbs, r
print(f"deleted factories {len(gone)}")
known = {d["filename"] for d in db[blobs.FILES].find({}, {"filename": 1})}
cand: set[str] = set()
raw = CodecOptions(document_class=RawBSONDocument)
there = set(c.list_database_names())
for r in gone:
    if r["db"] not in there:
        continue
    f = c[r["db"]]
    for coll in f.list_collection_names():
        if not coll.startswith("system."):
            for doc in f.get_collection(coll, codec_options=raw).find({}, batch_size=500):
                blobs._shas_in(doc.raw, known, cand)
blobs._named_in_files(db, cand, known)
print(f"files their databases name {len(cand)}")
dropped = 0
for r in gone:
    if r["db"] in there:
        c.drop_database(r["db"])
        dropped += 1
print(f"databases dropped {dropped}")
reg_file = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
places = [ROOT / "data" / "flows"] + [Path(e["path"]) for e in reg_file.get("projects", {}).values() if e.get("path")]
report, doomed, _ = blobs._look(db, places, timedelta(0))
files = {d["_id"]: d for d in db[blobs.FILES].find({"filename": {"$in": list(cand)}}, {"filename": 1, "length": 1})}
mine = [fid for fid in doomed if fid in files]
cut = blobs._now() - blobs.DROP_IDLE
deleted = freed = 0
for fid in mine:
    if blobs._delete_if_idle(db, fid, cut):
        deleted += 1
        freed += files[fid].get("length") or 0
print(f"candidate files {len(files)} · nothing names {len(mine)} · deleted {deleted} ({freed/MB:.1f} MB) · "
      f"named elsewhere {len(files) - len(mine)} · used in the last {blobs.DROP_IDLE} kept {len(mine) - deleted}")
```

## 7. หลุมที่เคยตก

- **`compact` ถูกปฏิเสธบน primary** ต้องใส่ `force=True` (ข้อ 4)
- **`getParameter` แบบ `featureCompatibilityVersion` ต้องสั่งเป็น `{"getParameter": 1, "featureCompatibilityVersion": 1}`** ถ้าส่งเป็นค่าตำแหน่งจะได้ code 72

- **การอ่านใน snapshot session ปฏิเสธ `listCollections` (code 72)** ให้ list collection ก่อนเปิด snapshot (ดู `blobs._named_in_databases`)
- **`blobs.have()` ทำเครื่องหมาย `used_at` ทุกชั่วโมงที่มีคนเช็ก** ไฟล์ที่มีคนเช็กบ่อยจึงไม่ถูกกวาด ซึ่งตั้งใจไว้แบบนั้น
- **อย่าสั่ง `compact` ตอนกำลังรันเทสต์ `test_runtime`** เทสต์ใช้ MongoDB ตัวเดียวกัน (พอร์ต 27027) และจะช้าจนล้มได้
- **ใน PowerShell `$` ในคำสั่ง `-c` ถูกกลืน** ให้เขียนสคริปต์ลงไฟล์ หรือใช้ Bash แทน
