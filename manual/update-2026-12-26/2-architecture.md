# 2. Architecture: ชิ้นส่วนของระบบ

## ภาพรวม

```
                         เครื่องหัวหน้า (คุณTop)
 ┌──────────────────────────────────────────────────────────────────┐
 │  หน้าจอเจ้าของ (vite 5173) ── /api ──▶ Server FastAPI (8790)       │
 │                                         │  thread: reaper / live /  │
 │                                         │  db-guard / backup        │
 │                                         ▼                           │
 │                              MongoDB 27027 (replica set rs0)        │
 │                               ├ anvil          (ฐานกลาง + GridFS blobs)│
 │                               └ anvil_f_<key>  (ฐานของแต่ละโรงงาน)   │
 │  เครื่องรับงานของเครื่องนี้ (run_worker.py --no-claude) ── /api/worker │
 └──────────────▲───────────────────────────────▲───────────────────┘
                │ https (ที่อยู่หลัก หรือ Cloudflare tunnel)  │
   เว็บทีม (Cloudflare Pages)                        เครื่องรับงานของทีม
   = editor บิ้วด์ --mode team                        (ติดตั้งจากเว็บทีม, อัปเดตตัวเอง)
   Python ตรวจผังในเบราว์เซอร์ (Pyodide)
```

## 1. Server (`server/anvil/api.py`)

- **ทางเข้า:** `server/run_api.py` เรียก `anvil.api.main()`
  - uvicorn ฟังที่ `ANVIL_HOST` (ค่าเริ่ม 127.0.0.1) พอร์ต `ANVIL_PORT` (ค่าเริ่ม 8790) ที่ `server/anvil/api.py:5105-5116`
- **ตัว app:** `FastAPI(...)` ที่ `server/anvil/api.py:294`
  - ชั้นกลาง (middleware) มี:
    - `GunzipBody` (`api.py:297`) คลายคำสั่งที่บีบมา
    - `_team_cors` (`api.py:402-417`) ให้เว็บทีมเรียกได้เฉพาะ `/api/team/...` กับ `TEAM_PATHS`
    - `_TeamGzip` (`api.py:420-440`)
  - คำสั่งที่ส่งค่ามาผิด ถูกแปลงเป็นข้อความไทยบรรทัดเดียว (422 `BAD_REQUEST`) ที่ `api.py:323-326`
- **thread เบื้องหลัง** เริ่มใน `lifespan` (`api.py:239`):
  - `_reaper` (`api.py:143`) ทุก `REAP_SECONDS` = 5 วิ (`api.py:58`)
    - เก็บงานที่ใบจองหมดอายุ
    - จับเวลาเกต รันนาฬิกาปลุก ตู้เอกสาร และ autostart
  - `_live_loop` (`api.py:133`) ทุก 1 วิ เรียก `live.tick` ให้ห้องผังสดบันทึกลงโฟลเดอร์
  - `anvil-db-guard` (`api.py:189-198`) คอยดูว่า MongoDB ยังเปิดอยู่
  - สำรองข้อมูลทุก 24 ชม. (`ANVIL_BACKUP_HOURS`, `api.py:201`) ไปที่ `data/backups`
  - เปิด tunnel และเครื่องรับงานของเครื่องนี้คืนถ้าเคยเปิดไว้ (`api.py:271-286`)
- **thread pool** 100 ช่องสำหรับคำสั่งแบบ `def` ธรรมดา (`ANVIL_THREADS`, `api.py:51`)
- **คำถามที่หน้าจอถามซ้ำๆ** ผ่าน `server/anvil/polls.py` (ข้อ 278)
  - คำถามเดียวกันที่หลายหน้าถามพร้อมกัน คิดครั้งเดียวแล้วแจกทุกหน้า (`ask`, `polls.py:42`) คำตอบคิดหลังถามเสมอ ไม่ใช่ของเก่า
  - คิดพร้อมกันไม่เกิน 3 เรื่อง (`AT_ONCE`, `polls.py:25`) บน thread แยก หน้าจอจึงไม่แย่งคิวกับเครื่องที่ขอรับงานหรือส่งผล
  - ใช้กับสถานะรอบ, ของที่คาอยู่, สถิติ, รายการโปรเจกต์, pulse, เครื่อง และ stamp เจ้าของกับทีมใช้คำตอบเดียวกัน
  - คำสั่งอ่านที่หน้าจอต้องถามซ้ำบ่อยๆ ให้ใช้ทางนี้ ส่วนที่ต่างกันต่อคนให้เติมทีหลัง ห้ามแก้ของที่ `ask` คืนมา
- **โมดูลหลักที่ Server เรียก:**

| โมดูล | หน้าที่ |
|---|---|
| `compile.py` | คลี่ผัง (กรุ๊ป → ท่อตรง) ตรวจผัง ใส่ป้ายเครื่องที่ต้องใช้ (`compile_flow`, `compile.py:111`) |
| `flowcheck.py` | `compile_flow` + ตรวจแผงควบคุม + ท่อข้ามโรงงาน (`check`, `flowcheck.py:16`) |
| `queue.py` | เผยแพร่ผัง เริ่มรอบ สร้างงาน หยิบงาน รับผล ส่งต่อท่อ หยุด/ยกเลิก |
| `gates.py` | ทุกเกตตอนรัน (`gate_receive`, `gates.py:55`) |
| `stock.py` | 📦 ของที่คาอยู่ กล่องเก็บของ Backup ทำใหม่ |
| `store.py` | แยกฐานข้อมูลกลางกับฐานต่อโรงงาน (ดู [3-data-model.md](3-data-model.md)) |
| `blobs.py` | คลังไฟล์ (GridFS) ทางเดียวที่ให้เก็บ เช็ก และลบไฟล์ |
| `live.py` | ห้องผังสด |
| `agents.py`, `agent_refs.py` | 📚 คลัง Agent ต่อโรงงาน |
| `members.py`, `teamshare.py` | สมาชิก สิทธิ์ และโรงงานที่เปิดให้ทีม |
| `factories.py` | ท่อข้ามโรงงาน (`factory_inbox`) และรันหลายโรงงาน (`run_groups`) |
| `memory.py`, `cabinet.py`, `chatbox.py`, `notes.py`, `lineage.py`, `history.py` | ถังจำ · ตู้เอกสาร · 🔌 ส่ง API / 📝 วางคำตอบ · Note · 🧭 เส้นทาง / 🌳 Family tree · ประวัติการแก้และช่องบันทึก |
| `installer.py`, `gateway.py`, `discovery.py`, `ed25519.py` | ชุดติดตั้งเครื่องรับงาน · Cloudflare tunnel · ประกาศที่อยู่ Server แบบมีลายเซ็น |
| `toolchange.py`, `toolkit.py` | 🧰 เครื่องมือ AI ของทีม |
| `polls.py` | คำถามซ้ำๆ ของหน้าจอ คิดครั้งเดียวแจกทุกหน้า (ข้อ 278) |
| `scene.py` | ภาพของโรงงานสำหรับโหมดนิคม 3D: ผังที่ไม่มีเนื้องาน และงานในมือของทุกรอบ (ข้อ 273) |
| `backup.py` | สำรองและกู้คืน |
| `bodies.py` | แบบฟอร์มตรวจค่าของทุกคำสั่ง |

## 2. MongoDB

- **รุ่นและการตั้งค่า:** MongoDB 8.0 แบบ replica set เครื่องเดียว (`rs0`) พอร์ต **27027** ข้อมูลอยู่ที่ `data/db`
  - URI อยู่ที่ `server/anvil/db.py:17`
  - Server เปิด mongod เองถ้ายังไม่เปิด (`ensure_local_mongo` ใน `db.py`)
  - สคริปต์เปิดเองคือ `scripts/mongo-start.ps1`
- **ต้องเป็น replica set** เพราะ `queue.py` เขียนหลายเอกสารใน transaction เดียว (`in_txn`, `server/anvil/queue.py:137`)
- **มีฐานข้อมูลสองชั้น:** ฐานกลาง `anvil` และฐานของแต่ละโรงงาน `anvil_f_<key>` ใช้ client เดียวกัน จึงเขียนสองชั้นใน transaction เดียวได้ (`server/anvil/store.py:12-13`)
- **ข้อยกเว้น:** บัญชีงบของ 🔌 ส่ง API เก็บใน SQLite บนดิสก์ ไม่ได้อยู่ใน MongoDB (`server/anvil/chatbox.py:77-97`)

## 3. เครื่องรับงาน (`server/anvil/worker.py`)

- **ทางเข้า:** `server/run_worker.py` เรียก `anvil.worker.main` (`worker.py:3588`)
  - เป็น Python ล้วน ไม่ต้องลงแพ็กเกจเพิ่ม
- **ตอนเริ่ม:**
  - เสนอป้ายความสามารถ `piece-path`, `web-pages`, `chat-api`, `link-ids` (`worker.py:3612`)
  - เติม `codex` / `claude` ถ้าเจอโปรแกรมนั้นบนเครื่อง
- **วนรับงาน:**
  - ขอ `POST /api/worker/claim` พร้อมป้ายและหัว `X-Anvil-Kit` (`worker.py:3751`)
  - ได้งานแล้วแยกทำทีละ thread
  - ส่งชีพจร `POST /api/worker/beat` เพื่อต่อใบจอง
  - ส่งผลกลับด้วย `complete` / `fail`
- **ยืนยันตัว:** ใช้กุญแจเครื่อง `Authorization: Bearer wk_…` ทุกคำสั่ง (`require_worker`, `api.py:354`)
  - งานแต่ละงานมี token ของใบจองซ้อนอีกชั้น
- **ป้องกันการหลงไปหา Server ปลอม:** เครื่องหาที่อยู่ Server จากแถวใน Google Sheet ที่ Server เซ็นด้วย Ed25519
  - ตรวจลายเซ็นกับ `server/anvil/discovery_keys.json`
  - ถาม `/api/health` ว่า `server_id` ตรงกับที่จำไว้ตอนเข้าร่วม (`worker.py:3542-3583`)
  - จากนั้นจึงส่งกุญแจไป
- **เครื่องรับงานของเครื่อง Server เอง:**
  - เปิดผ่าน `POST /api/local-worker` (`api.py:4306`) ด้วย `--no-claude --parent-pid <Server>` (`api.py:4338-4349`)
  - ตายตาม Server เสมอ
  - ใช้ความสำคัญต่ำกว่าปกติ (`BELOW_NORMAL_PRIORITY_CLASS`, `api.py:4348`) CPU เต็มเมื่อไร Server กับฐานข้อมูลได้ก่อน (ข้อ 278)
  - ใช้ไฟล์ชุดเดียวกับ Server จึงไม่อัปเดตตัวเอง
- **เครื่องของทีม:**
  - ติดตั้งที่ `%LOCALAPPDATA%\ANVIL-Worker` บน Windows (`server/anvil/installer.ps1:16`) หรือ `~/Library/Application Support/ANVIL-Worker` บน Mac (`server/anvil/installer_mac.sh:16`)
  - อัปเดตตัวเองจาก `/api/worker/kit` (ดู [5-key-flows.md](5-key-flows.md) หัวข้อ 4)

## 4. หน้าจอ (`editor/`)

- React 18 + TypeScript + Vite + React Flow (`@xyflow/react`)
- **หน้าจอเจ้าของ:** `npm run dev` พอร์ต 5173 ส่ง `/api` ต่อไปที่ `127.0.0.1:8790` (`editor/vite.config.ts:66, 74-75`)
  - เป็น vite สด แก้ไฟล์แล้วหน้าของคุณTopได้ของใหม่ทันที
  - ใช้สายที่ต่อกับ Server ซ้ำ (`toServer`, `editor/vite.config.ts:10`) ไม่เปิดสายใหม่ทุกคำถาม
- **ไฟล์ที่ควรรู้:**

| ไฟล์ | หน้าที่ |
|---|---|
| `editor/src/App.tsx` | หน้าหลัก: เปิดโปรเจกต์ บันทึก ▶ รัน ห้องผังสด (ราว 77 จุดที่แยกโหมดทีม) |
| `editor/src/api.ts` | ทุกคำสั่งที่หน้าจอเรียก (`Pick`/`ALL` ที่ `api.ts:524-525`) |
| `editor/src/types.ts` | ชนิดข้อมูลของผัง กล่อง เกต executor |
| `editor/src/live.ts` | ฝั่งหน้าจอของห้องผังสด |
| `editor/src/RunDialog.tsx`, `RunPanel.tsx` | หน้าต่าง ▶ รัน และแถบรัน |
| `editor/src/Inspector.tsx` | แถบตั้งค่ากล่อง |
| `editor/src/StockDialog.tsx` | 📦 ของที่คาอยู่ (ตัวอย่างที่ถูกของการเรียก `Pick`) |
| `editor/src/PathDialog.tsx`, `FamilyTree.tsx` | 🧭 เส้นทาง และ 🌳 Family tree (ข้อ 270) |
| `editor/src/runMemory.ts` | รอบที่กดในเบราว์เซอร์นี้ · รอบของคนอื่นถามจาก Server ไม่จำไว้ (ข้อ 275) |
| `editor/src/park/` | 🏭 โหมดนิคม 3D (ข้อ 273) |
| `editor/src/agents/` | 📚 คลัง Agent (`useLibrary.ts`, `AgentShelf.tsx`, `AgentEditor.tsx`, `unsaved.ts`) |

**เส้นท่อที่วางแล้วของแต่ละโรงงาน (ข้อ 284):**

- หน้าจอจำโรงงานที่กล่องอยู่บนจอจริง (`onCanvas` ใน `editor/src/App.tsx`) และทิ้งงานวางเส้นของผังที่ออกจากจอไปแล้ว
- Server ปฏิเสธเส้นท่อที่ไม่มีกล่องไหนอยู่ในผังนั้นเลย (`OTHER_FLOW`, `write_routes` ใน `server/anvil/projects.py:581`) เจ้าของกับทีมใช้ทางเดียวกัน
- ก่อนแก้ เส้นของโรงงานที่เปิดก่อนหน้าถูกเก็บลงชื่อโรงงานใหม่ ภาพไม่ผิดแต่จอวางเส้นใหม่ทุกครั้งที่เปิด

**🏭 โหมดนิคม 3D (ข้อ 273):**

- กดโลโก้ค้าง 3 วินาที (`editor/src/park/HoldBrand.tsx`) หน้าโหลดใหม่แล้ว `main.tsx` เปิด `ParkApp` แทน `App` (`editor/src/main.tsx:23`) · Esc = กลับหน้าผัง
- ดูอย่างเดียว: ไม่เข้าห้องผังสด และเรียกเฉพาะ GET (`/api/flows/{name}/scene` และ `/scene/live`)
- นิคมแรกผูกกับชื่อกลุ่มโปรเจกต์ "โรงงานเฝ้าคู่แข่ง" (`ESTATES` ใน `editor/src/park/mode.ts`) ถ้าเปลี่ยนชื่อกลุ่มต้องแก้ตรงนี้ด้วย
- three.js อยู่ในไฟล์แยก คนที่ไม่เปิดโหมดนี้ไม่ต้องโหลด ใช้ในเว็บทีมได้ด้วย

## 5. เว็บทีม (`editor/src/team/` → `editor/dist-team`)

- **โค้ดชุดเดียวกับหน้าจอเจ้าของ** แยกโหมดด้วยตัวแปรตอนบิ้วด์
  - `VITE_ANVIL_TEAM=1` ใน `editor/.env.team` ถูกอ่านเมื่อสั่ง `vite --mode team`
  - ตัวแปรนี้กลายเป็น `TEAM` ที่ `editor/src/team/mode.ts:4`
- **ตอนเปิดหน้า:** `editor/src/main.tsx:16` เรียก `installTeamServer()`
  - ฟังก์ชันนี้ครอบ `window.fetch` (`editor/src/team/server.ts:772-793`) ให้ทุก `/api/...` ที่หน้าจอเรียกถูกตอบในเบราว์เซอร์ก่อน (`route`, `server.ts:295`) แล้วเลือกทางใดทางหนึ่ง:
    - ตอบจาก IndexedDB (`team/store.ts`)
    - ตรวจผังด้วย Python ในเบราว์เซอร์
    - ส่งต่อไปเครื่องหัวหน้าที่ `/api/team/...` พร้อมหัว `X-Member-Key` (`memberCall`, `editor/src/team/member.ts:248`)
- **Python ในเบราว์เซอร์ (Pyodide):**
  - `editor/src/team/py.worker.ts:6-13` แนบไฟล์ Python ของ Server เองเข้าไป ได้แก่ `agent_refs.py`, `ai_rules.py`, `cabinet_rules.py`, `compile.py`, `memory_rules.py`, `panel.py`, `panelstore.py`, `pyscan.py`
  - ไฟล์เหล่านี้ **ต้องไม่ import อะไรที่ใช้ฐานข้อมูลหรือ pydantic**
  - กันไว้ด้วยเทสต์ `TeamWebPythonTests` ใน `server/tests/test_compile.py`
- **หาเครื่องหัวหน้า:** `editor/src/team/discover.ts`
  - ลองที่อยู่หลักก่อน (`PRIMARY`, `discover.ts:23`)
  - ถ้าไม่ได้ อ่านแถวที่มีลายเซ็นใน Google Sheet
  - แล้วยืนยันด้วย `/api/health`
- **รู้ตัวเมื่อเปิดหน้ารุ่นเก่าค้างไว้:**
  - `editor/src/team/fresh.ts` เทียบ build id กับ `/version.json`
  - `OldPageBar.tsx` ขึ้นแถบให้โหลดหน้าใหม่
- **ทางเข้าจากบ้านอื่น:**
  - ที่อยู่หลักของทีม dev หรือ Cloudflare quick tunnel ที่ `server/anvil/gateway.py` เปิดด้วย `cloudflared` (ตัวสำรอง)
  - ลิงก์ Cloudflare (ข้อ 279):
    - ขอที่อยู่ใหม่ไม่ได้ จะเว้นนานขึ้นทุกครั้ง สูงสุด 10 นาที (`pause_after`, `gateway.py:106`) ขอถี่เกินไปแล้ว Cloudflare ปฏิเสธไม่หยุด
    - ถ้า Server บนเครื่องเองตอบช้า เก็บลิงก์เดิมไว้ ไม่ขอใหม่ (`_home_answers`, `gateway.py:324`)
    - เปิด Server ใหม่แล้วใช้ลิงก์เดิมต่อถ้ายังใช้ได้ (`_adopt`, `gateway.py:289`) ปิดลิงก์จริงได้จากหน้าจอเท่านั้น
  - คำขอที่ผ่าน tunnel **ไม่นับเป็นเครื่องเจ้าของ** เพราะ `is_local` ดูหัว `cf-connecting-ip` / `x-forwarded-for` (`api.py:339-343`)

## 6. 🧰 เครื่องมือ AI ของทีม (`server/aitool/`)

- `server/aitool/anvil_mcp.py` คือ MCP server แบบ stdio (Python ล้วน)
  - ให้ Claude หรือ Codex บนเครื่องทีมแก้โรงงานบน Server ของคุณTop ได้โดยไม่ต้องคุมหน้าจอ
- **ดาวน์โหลด:** เป็น zip ผ่าน `POST /api/team/tool/kit` (`api.py:1564` → `server/anvil/toolkit.py:52`)
- **ยืนยันตัว:** ใช้หัว `X-Anvil-Tool-Key` + `X-Anvil-Tool` (รุ่น) ผ่าน `require_tool` / `require_tool_edit` (`api.py:377-391`)
  - กุญแจนี้ไม่มีวันนับเป็นเจ้าของ
- **การแก้ผังจากเครื่องมือนี้:**
  - เข้าห้องผังสดแบบทั้งหมดหรือไม่เลย (`toolchange.py`, `/changes/try` แล้วค่อย `/changes`)
  - ฝั่งเจ้าของเองก็ใช้ได้เฉพาะโรงงานที่เปิดให้ทีม เพราะ `_tool_where` เรียก `check_open` (`api.py:1506`)

## หลักออกแบบที่เห็นทั่วระบบ

- **แยกโรงงานคนละฐานข้อมูล** ข้อมูลไม่ปนกันและไม่ช้าลงตามจำนวนโรงงาน (`server/anvil/store.py:1-2`)
- **คำสั่งเดียวกันสองประตู** เจ้าของ `/api/...` กับทีม `/api/team/...` เรียกฟังก์ชัน `_xxx` ตัวเดียวกัน
- **ไฟล์ทุกชิ้นอ้างด้วย sha256** เก็บครั้งเดียว ส่งเฉพาะที่อีกฝั่งยังไม่มี
  - ดู `/api/blobs/missing` และ `editor/src/team/open.ts`
- **งาน AI วิ่งบนเครื่องของคนกดรัน** ใช้โควตาของคนนั้น ผลกลับมาเก็บที่เครื่องหัวหน้า (`docs/DESIGN-phase7.md:28`)
- **ห้ามเดา** ทุกคำสั่งตรวจค่าด้วย `Strict` ก่อนทำงาน (`server/anvil/bodies.py:30-32`)
