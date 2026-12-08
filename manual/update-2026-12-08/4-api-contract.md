# 4. API Contract: คำสั่งของ Server

คำสั่ง HTTP ทั้งหมด **333 คำสั่ง อยู่ใน `server/anvil/api.py` ไฟล์เดียว** ไม่มี `APIRouter` แยกไฟล์

| ประตู | จำนวน | ตัวเช็กสิทธิ์ |
|---|---|---|
| เจ้าของ `/api/...` | 177 | `require_admin` |
| ทีม `/api/team/...` | 126 | `require_member` 45 · `require_member_edit` 56 · `require_member_admin` 9 · `require_tool` 12 · `require_tool_edit` 3 · เปิด 1 |
| เครื่องรับงาน `/api/worker/...` | 18 | `require_worker` 13 · `require_disclosure_job` 3 · `require_path_job` 2 |
| ไฟล์ (เครื่องรับงานหรือเจ้าของ) | 3 | `worker_or_admin` |
| ใครก็เรียกได้ | 10 | `@open_route("เหตุผล")` (ซ้อนกับ `/api/team/tool/join` 1 คำสั่ง) |

## 1. ตัวเช็กสิทธิ์

| ตัวเช็ก | ที่อยู่ | ผ่านเมื่อ |
|---|---|---|
| `require_admin` | `api.py:327-332` | เรียกจากเครื่อง Server เอง (`is_local`, `api.py:320-324`: 127.0.0.1 และ **ไม่มี** หัว `x-forwarded-for` / `cf-connecting-ip` / `forwarded`) หรือมี `X-Admin-Token` ตรงกับรหัสลับใน `data/server-secrets.json` |
| `require_member` | `api.py:341-344` | `X-Member-Key` ของสมาชิกที่อนุมัติแล้ว สิทธิ์อย่างน้อย view |
| `require_member_edit` | `api.py:347-349` | สิทธิ์อย่างน้อย edit |
| `require_member_admin` | `api.py:352-355` | 🛡 สิทธิ์ admin ของทีม (รันบนเครื่องที่เลือกได้) แต่ **ไม่มีวันนับเป็นเจ้าของ** |
| `require_tool` / `require_tool_edit` | `api.py:358-372` | กุญแจ 🧰 เครื่องมือ AI (`X-Anvil-Tool-Key`) และรุ่นที่ Server ยังรับ (`X-Anvil-Tool`) ไม่ถาม `is_local` เลย |
| `require_worker` | `api.py:335-338` | `Authorization: Bearer wk_…` → `queue.authenticate` (`queue.py:2038-2048`) ปฏิเสธเครื่องที่ไม่รู้จัก ถูกถอนสิทธิ์ หรือรออนุมัติ |
| `worker_or_admin` | `api.py:424-429` | มีหัว Authorization = เช็กแบบเครื่อง · ไม่มี = เช็กแบบเจ้าของ |
| `require_disclosure_job` / `require_path_job` | `api.py:4783-4796`, `api.py:4814-4829` | สคริปต์ในงานส่ง token ของใบจองมาในหัว `X-Anvil-Job-Token` งานต้องกำลังถูกจองอยู่ และต้องมีป้ายที่ตรงกัน |

**สิทธิ์ของสมาชิก** (`server/anvil/members.py`)

- มีสามระดับ: `ROLES` = admin / edit / view (`members.py:29`) และ `RANK` = view 0, edit 1, admin 2 (`members.py:33`)
- `may(role, need)` (`members.py:37-39`) เช็กว่าสิทธิ์ถึงไหม สิทธิ์ที่ไม่รู้จักได้ -1 คือไม่มีสิทธิ์อะไรเลย
- `check()` (`members.py:141-155`) ปฏิเสธตามลำดับ:
  - กุญแจไม่รู้จัก: `MEMBER_UNKNOWN`
  - รออนุมัติ: `MEMBER_PENDING`
  - ถูกระงับหรือไม่รับ: `MEMBER_SUSPENDED` / `MEMBER_REJECTED`
  - สิทธิ์ไม่พอ: `MEMBER_VIEW_ONLY` / `MEMBER_NOT_ADMIN`
- `approve` และ `set_role` ปฏิเสธสิทธิ์ที่สะกดผิด (`members.py:331, 348`) ไม่เดาเป็น edit
- **ลิงก์ 👁 ดูอย่างเดียว** คือสมาชิกพิเศษ `m_viewlink` ที่มีสิทธิ์ view (`members.py:91, 102`)

**ด่านของโรงงานและรอบ** (`server/anvil/teamshare.py`) ฝั่งทีมต้องผ่านเพิ่ม:

- `check_open(db, ชื่อ)` (`teamshare.py:78-84`) ปฏิเสธโรงงานที่ไม่ได้เปิดให้ทีม
  - ตอบ 404 `NOT_SHARED` คือทำเหมือนไม่มีโรงงานนั้น
  - ถ้าโรงงานเปลี่ยนชื่อแล้ว ตอบ `RENAMED` พร้อมชื่อใหม่
- `open_run(db, run_id)` (`teamshare.py:221-230`) ดูได้เฉพาะรอบของโรงงานที่เปิดให้ทีม
- `own_run(db, run_id, member)` (`teamshare.py:233-239`) หยุด/ทำต่อ/ยกเลิกได้เฉพาะรอบที่ตัวเองสั่ง (`run.member` หรือ `run.admin`)
  - ถ้าไม่ใช่ ตอบ `NOT_YOUR_RUN`

**CORS ของเว็บทีม** (`api.py:376-398`)

- อนุญาตเฉพาะที่อยู่ใน `TEAM_ORIGINS` (ตั้งด้วย `ANVIL_TEAM_ORIGINS`)
- เรียกได้แค่ `/api/team/...` กับ `TEAM_PATHS` = `/api/members/request`, `/me`, `/installer`, `/api/health`
- หัวที่รับ: `Content-Type`, `X-Member-Key`, `Content-Encoding`

## 2. แบบฟอร์มตรวจค่า (`server/anvil/bodies.py`)

กติกาเขียนไว้บนสุดของไฟล์ (`bodies.py:1-16`):

- **`Strict`** (`bodies.py:30-32`) เป็นฐานของทุกแบบฟอร์มที่รับ body
  - ตั้งไว้ `extra="forbid", strict=True, frozen=True`
  - ช่องที่ไม่รู้จักถูกปฏิเสธ (พิมพ์ชื่อช่องผิดก็ถูกปฏิเสธ)
  - ชนิดต้องตรง ข้อความ `"false"` ไม่ใช่ `false`
- **`StrictQuery`** (`bodies.py:35-39`) สำหรับ `?key=value` ของ GET
  - ห้ามช่องที่ไม่รู้จัก แต่ยอมอ่าน `"20"` เป็นตัวเลข
- **ชนิดที่ใช้ร่วมกัน:**
  - `Text` = ข้อความ 1–200 ตัว
  - `Ids` = รายการ id 1–5000 ตัว (`bodies.py:42-45`)
- **`Pick`** (`bodies.py:116-130`) บอกว่าเลือกชิ้นไหน
  - ส่ง `ids` หรือ `all: true` อย่างใดอย่างหนึ่งเท่านั้น (`one_of`, `bodies.py:110-113`)
  - `chosen()` แปลง `all: true` เป็น `stock.ALL` (`server/anvil/stock.py:44`)
  - ฝั่งหน้าจอมีชนิดคู่กัน: `Pick = { ids } | { all: true }` และ `ALL` ที่ `editor/src/api.ts:518-519`
- **ค่าที่ส่งผิด** ถูกตอบ 422 `BAD_REQUEST` เป็นภาษาไทยบรรทัดเดียว (`thai_errors`, `bodies.py:1752`, ผ่าน `api.py:304-307`)
- **มีแบบฟอร์ม 165 แบบ**
- **วิธีเขียนคำสั่งใหม่:** สร้างแบบฟอร์มหนึ่งแบบต่อหนึ่งการกระทำ ต่อจาก `Strict` แล้วให้คำสั่งรับเป็นพารามิเตอร์ body
  - ตัวอย่างในหัวไฟล์ `bodies.py:11-13` แสดง `_stock_delete(name, body)`
  - แต่ฟังก์ชันจริงรับอาร์กิวเมนต์ที่สามด้วย คือ `by` (`api.py:2147`)

## 3. ครอบครัวคำสั่ง: เจ้าของ ↔ ทีม

ตัวย่อในตาราง: **co** = `check_open` · **ME** = `require_member_edit` · **M** = `require_member` · **MA** = `require_member_admin`

| ครอบครัว | ตัวอย่างคู่ (เจ้าของ · ทีม) | ด่านฝั่งทีม | ฟังก์ชันที่ใช้ร่วม | แบบฟอร์ม |
|---|---|---|---|---|
| **📦 ของที่คาอยู่** (ตัวอย่างที่ถูก) · 12/12 | `POST /api/flows/{name}/stock/delete` `api.py:3614` · `POST /api/team/flows/{name}/stock/delete` `api.py:2057` | อ่าน M · แก้ ME · co | `_stock_order` 2134 · `_stock_delete` 2147 · `_stock_to_store` 2163 · `_stock_backup` 2168 · `_stock_restore` 2173 · `_stock_redo` 2178 | `StockOrder` 134 · `StockDelete` 139 · `StockToStore` 155 · `StockBackup` 163 · `StockRestore` 170 · `StockRedo` 180 |
| **📝 Note** · 6/6 | `POST /api/flows/{name}/notes` 3683 · `/api/team/flows/{name}/notes` 1991 | M/ME · co | `_note_create` 3688 · `_note_save` 3700 · `_note_history_clear` 3722 | `NoteCreate` 1150 · `NoteSave` 1156 · `NoteHistClear` 1168 |
| **📚 คลัง Agent** · 10/10 | `POST /api/flows/{name}/agents/delete` 2597 · `/api/team/flows/{name}/agents/delete` 2657 | อ่าน M · แก้ ME · co | `_agents_list` 2502 … `_agents_search` 2555 | `AgentCreate` 1236 · `AgentUpdate` 1276 · `AgentTake` 1257 … |
| **▶ เริ่มรอบ** | `POST /api/runs` 3109 · `POST /api/team/runs` 1920 | ME (บนเครื่องตัวเอง) · MA (`/on`, เลือกเครื่อง + `check_machines`) · co ผ่าน `_team_version` 1909 | `q.start_run` · `stock.run_box` · `stock.release_store` · `_start_group` 3140 | `RunStart` 526 · `TeamRunStart` 542 · `TeamRunOn` 547 · `RunGroup` 599 |
| **⏹ คุมรอบ** | `POST /api/runs/{id}/stop` 3268 · `/api/team/runs/{id}/stop` 2385 | ME + `own_run` | `_stop_run` 3273 · `q.resume_run` · `q.cancel_run` | `RunStop` 233 |
| **ดูรอบ** | `GET /api/runs/{id}` 3395 · `/api/team/runs/{id}/{what}` 2364 (ตัวเดียวรับ results/read-checks/logs/rolls/where) | M + `open_run` | `_box_jobs` 4275 · `_piece_path` 4298 | `BoxJobsQuery` 242 · `PiecePathQuery` 251 |
| **เผยแพร่ผัง** | `POST /api/flows/{name}/publish` 3102 · `/api/team/flows/{name}/publish` 1895 | ME · co (ผ่าน `teamshare.member_flow`) | `q.publish` | `FlowDoc` 624 · `TeamPublish` 1141 |
| **🧭 / 🌳 เส้นทาง** | `GET /api/flows/{name}/path` 4286, `/tree` 4292 · ทีม 2326, 2338 | M · co | `_stock_path` 2357 · `_family_tree` 2350 (ส่ง `may_see`) | `StockPathQuery` 257 |
| **วาล์ว** | `POST /api/valves` 3426 · `/api/team/flows/{name}/valves` 3436 | ME · co | `_valve_set` 3413 · `_valves` 3421 | `ValveSet` 263 · `TeamValveSet` 270 |
| **ห้องผังสด** | `POST /api/live/{name}/sync` 1405 · `/api/team/live/{name}/sync` 1425 | M (สิทธิ์แก้ส่งเป็น `may(role,"edit")`) · co ใน `_live_sync` 1398 | `_live_sync` 1394 | `LiveSync` 795 · `TeamLiveSync` 778 |
| **ประวัติ / 💾 ช่องบันทึก** | `/api/projects/{name}/edits` 929 · `/api/team/flows/{name}/edits` 1431 | M/ME · co · ทีมย้อนได้เฉพาะช่องบันทึก | `_slot_save` 979 · `_slot_delete` 996 · `live.restore` | `EditRestore` 674 · `SlotSave` 679 |
| **แบบการรัน** · 4/4 | 3285… · 2196… | M/ME | `_run_preset_add` 3309 · `_run_preset_update` 3331 | `RunPresetSave` 1173 |
| **สถิติกล่อง** · 5/5 | 3728… · 2240… | M/ME · co | `_box_clear` 3755 · `_box_restore` 3760 · `_box_purge` 3765 | `BoxStatsClear` 295 · `BoxStatsPurge` 312 |
| **🔗 ลิงก์อ่าน** · 6/6 | 3455… · 3494… | **MA** · co | `readlink.*` | `ReadLinkGate` 278 · `ReadLinkPage` 283 |
| **⏸ เปิด/ปิดโรงงาน** | `/api/projects/{name}/power` 1318, `/api/projects/power` 1361 · `/api/team/flows/{name}/power` 1324, `/api/team/power` 1369 | ME · co | `_factory_switch` 1309 · `_factories_switch` 1332 | `FactorySwitch` 716 · `FactoriesSwitch` 723 |
| **🔌 ส่ง API / 📝 วางคำตอบ** | 4934 · 4969 | ME | `_paste_answer` 4897 · `_paste_drop` 4902 · `_chat_usage` 4876 | `PasteAnswer` 1495 · `PasteDrop` 1500 |
| **🧰 เครื่องมือ AI** · 10/18 | `POST /api/flows/{name}/changes` 1684 (ลองก่อนที่ `/changes/try` 1678) · `POST /api/team/tool/flows/{name}/changes` 1560 | T/TE · co ผ่าน `_tool_where` 1459 (เจ้าของก็ผ่าน co) | `toolchange.*` | `ToolChangesTry` 1079 · `ToolChanges` 1102 |
| **ไฟล์** | `PUT /api/blobs/{digest}` 4678 · `PUT /api/team/blobs/{digest}` 1889 | ME · ดาวน์โหลดต้องเป็นไฟล์ที่ผัง/รอบนั้นอ้างถึง (`teamshare.run_has_blob`) | `_put_blob` 4683 · `_blobs_missing` 1870 | `BlobsMissing` 1120 |

ตัวเลขในตาราง (ที่ไม่ได้เขียนชื่อไฟล์) คือเลขบรรทัดใน `server/anvil/api.py` หรือ `server/anvil/bodies.py` ตามคอลัมน์

**คำสั่งที่มีเฉพาะเจ้าของ:**

- ✅ อนุมัติ / ตั้งสิทธิ์ / ระงับ / ลบสมาชิก (`api.py:3993-4018`, `MemberApprove` 204, `MemberRoleSet` 210)
  - สคริปต์และ AI **ห้ามเรียก** อนุมัติสมาชิกเอง ต้องรอคุณTopกดเท่านั้น
- เครื่องรับงาน: พัก / ถอนสิทธิ์ / รหัสเข้าร่วม / `POST /api/local-worker` (`api.py:4191`)
- สำรองข้อมูล (`api.py:4037-4068`), tunnel (`api.py:4137`), กวาดไฟล์ (`api.py:4103-4122`), นาฬิกาปลุก (`api.py:3770-3792`), 📢 ประกาศ (`api.py:3930`)
- เตะคนออกจากห้องผังสด `POST /api/live/{name}/kick` (`api.py:1417`, `LiveKick` 800) และบังคับบันทึก `/flush` (`api.py:1410`)

## 4. คำสั่งที่ใครก็เรียกได้ (`@open_route`)

- **ตัวติดป้าย:** `open_route(why)` (`api.py:310-315`) แค่ติดป้ายไว้ที่ฟังก์ชัน ตัวที่บังคับคือ lint L2
- **ทั้งหมดมี 10 คำสั่ง** ต่างตัวเช็กสิ่งที่ตัวเองรับเอง:

| คำสั่ง | บรรทัด | เหตุผลที่เขียนไว้ |
|---|---|---|
| `GET /api/health` | `api.py:471` | เครื่องรับงานหรือเว็บทีมถามก่อนมีกุญแจ บอกแค่ว่านี่คือ ANVIL (และ `server_id`) |
| `POST /api/team/tool/join` | `api.py:1488` | เครื่องมือ AI แลกตั๋วใช้ครั้งเดียวเป็นกุญแจ |
| `GET /read/{secret}` · `/pieces` · `/files/{sha}` | `api.py:3542, 3551, 3558` | 🔗 ลิงก์อ่าน: รหัสลับในลิงก์คือกุญแจ อ่านอย่างเดียว เฉพาะของในกล่องของลิงก์นั้น |
| `POST /api/members/request` | `api.py:3851` | ใครมีที่อยู่ก็ขอเข้าร่วมได้ แต่เจ้าของต้องอนุมัติ |
| `GET /api/members/me` | `api.py:3859` | เช็ก `X-Member-Key` เอง (คำขอที่ยังรออนุมัติก็ถามได้) |
| `POST /api/members/installer` | `api.py:3867` | เช็ก `X-Member-Key` เองแล้วออกตั๋ว `mt_…` |
| `GET /api/members/worker-kit` | `api.py:3889` | เช็ก `X-Member-Ticket` เอง |
| `POST /api/workers/register` | `api.py:4742` | เช็ก `X-Join-Token` หรือ `X-Member-Ticket` เอง (เครื่องยังไม่มีกุญแจก่อนลงทะเบียน) |

## 5. คำสั่งของเครื่องรับงาน (`/api/worker/...`)

| คำสั่ง | บรรทัด | หน้าที่ |
|---|---|---|
| `POST /api/workers/register` | `api.py:4742` | ลงทะเบียน ได้กุญแจ `wk_…` (`queue.register_worker`, `queue.py:2026`) Server เก็บแค่ sha |
| `POST /api/worker/claim` | `api.py:4757` | หยิบงาน (`WorkerClaim` 1465) ถ้าหัว `X-Anvil-Kit` บอกว่ารุ่นเก่าและมีคนสั่งอัปเดต จะได้ `{"job": null, "update": true}` |
| `GET /api/worker/kit` | `api.py:4775` | zip ชุดโปรแกรมเครื่องรับงานรุ่นปัจจุบัน |
| `POST /api/worker/beat` | `api.py:4987` | ชีพจรของทั้งเครื่อง ต่อใบจองทุกงาน (`MachineBeat` 1526) |
| `POST /api/worker/jobs/{id}/complete` · `/fail` | `api.py:5001, 5008` | ส่งผล (`JobComplete` 1557 · `JobFail` 1565) ต้องมี `token` ของใบจอง + `request_id` กันทำซ้ำ |
| `POST /api/worker/jobs/{id}/chat-answer` | `api.py:4853` | 🔌 ให้ Server ยิง API ด้วยกุญแจของ Server แทนเครื่อง |
| `/api/worker/jobs/{id}/path`, `/disclosures/*` | `api.py:4832, 4799-4809` | ให้สคริปต์ในงานอ่าน 🧭 เส้นทาง / ดัชนีประกาศ ด้วย `X-Anvil-Job-Token` |

- **ชั้นที่สองของการยืนยัน:** ทุกการส่งผลต้องผ่าน `_owned_filter` (`queue.py:2397-2399`)
  - งานต้องเป็น CLAIMED
  - `lease.worker` ต้องเป็นเครื่องนี้
  - sha ของ token ต้องตรง
  - ใบจองต้องยังไม่หมดอายุ

## 6. ด่าน Lint (`server/anvil_lint.py`)

| กฎ | ตรวจอะไร | ที่อยู่ |
|---|---|---|
| L1 | อ่าน body เองด้วยมือ (`body: dict`, `body.get(...)`) | `rule_l1`, `anvil_lint.py:129` |
| L2 | คำสั่งที่ไม่มี `Depends(<ตัวเช็ก>)` และไม่ได้ติด `@open_route` (รายชื่อตัวเช็กอยู่ใน `GUARDS`, `anvil_lint.py:53-54`) | `rule_l2`, `anvil_lint.py:150` |
| L3 | `/api/team/flows/{name}…` หรือ `/api/team/tool/flows/{name}…` ที่ไม่ถึง `check_open` · `/api/team/runs/{run_id}…` ที่ไม่ถึง `open_run`/`own_run` (นับการเรียกผ่านฟังก์ชันอื่นด้วย, `_reaches` `anvil_lint.py:172`) | `rule_l3`, `anvil_lint.py:196` |
| L4 | collection ของโรงงานที่อ่านผ่านฐานกลาง | `rule_l4`, `anvil_lint.py:214` |
| L5 | แตะ `blobs.files` / `upload_from_stream` / `bucket.delete` เอง นอก `blobs.py`, `backup.py` | `rule_l5`, `anvil_lint.py:247` |

- **บัญชียกเว้น:** `server/lint_baseline.json` ตอนนี้เป็น `{}` แปลว่า **ของใหม่ทุกชิ้นต้องผ่านทั้งห้ากฎ**
- **ที่ที่ lint ถูกรัน:**
  - `server/tests/test_lint.py`
  - `.githooks/pre-commit`
- **จุดที่ L3 มองไม่เห็น** (เพราะ path ไม่ขึ้นต้นตามรูปแบบ) แต่โค้ดเช็กเองอยู่แล้ว:
  - `/api/team/tool/runs/{run_id}`: เช็ก `open_run` ที่ `api.py:1617`
  - `/api/team/live/{name}/sync`: เช็ก co ใน `_live_sync`
  - `/api/team/runs`: เช็กผ่าน `_team_version`
  - ถ้าเพิ่มคำสั่งในกลุ่มนี้ ต้องเช็กเองให้ครบ

## 7. เช็กลิสต์เมื่อเพิ่มคำสั่งใหม่

1. สร้างแบบฟอร์มใน `bodies.py` ต่อจาก `Strict` หนึ่งแบบต่อหนึ่งการกระทำ
   - ถ้าเป็น "ทั้งหมด" ใช้ `Pick` หรือ `all: Literal[True]`
2. เขียนฟังก์ชัน `_xxx(...)` ที่ทำงานจริงครั้งเดียว
3. คำสั่งเจ้าของ: `@app.post("/api/...", dependencies=[Depends(require_admin)])` แล้วเรียก `_xxx`
4. คำสั่งทีม (ถ้าทีมต้องใช้): `/api/team/...` + `require_member_*` + `check_open` / `open_run` / `own_run` แล้วเรียก `_xxx` ตัวเดียวกัน
5. ถ้าใครก็เรียกได้จริง ติด `@open_route("เหตุผล")` ไว้ใต้บรรทัด `@app...` และเช็กสิ่งที่รับเองในฟังก์ชัน
6. ฝั่งหน้าจอ: เพิ่มใน `editor/src/api.ts` ใช้ชนิด `Pick` ถ้าเลือกชิ้น
   - ถ้าเว็บทีมต้องใช้ ดูว่า `editor/src/team/server.ts` ส่งต่อคำสั่งนี้ไปเครื่องหัวหน้าหรือยัง
7. รัน `anvil_lint.py`, `test_lint`, `test_compile`, `npx tsc --noEmit`
