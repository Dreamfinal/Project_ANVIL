# 5. Key Flows: เส้นทางหลักของระบบ

## 1. กด ▶ จนงานไหลผ่านท่อ

### 1.1 หน้าจอ: กด ▶ → บันทึก → เผยแพร่ → เริ่มรอบ

1. **ปุ่ม ▶ รัน** เรียก `openRun()` (`editor/src/App.tsx:995`)
   - โหลดของที่คาอยู่ (`api.stockAsDrawn`) แล้วเปิด `RunDialog`
2. **กดเริ่มในหน้าต่างรัน** `submit` (`editor/src/RunDialog.tsx:558`) เรียก `onStart` ซึ่งต่อกับ `startRun` (`App.tsx:2711`)
3. **`startRun`** (`App.tsx:1045`) ทำตามลำดับ:
   - บันทึกผัง (`persist()`)
   - `api.publish` (`App.tsx:1052`): `POST /api/flows/{name}/publish` (`editor/src/api.ts:652`)
   - เตรียมของที่ใส่ (บรรทัดข้อความ / ไฟล์ / ซองเปล่า) แล้ว `api.startRun` (`App.tsx:1060`): `POST /api/runs` หรือ `/api/runs/group` (`api.ts:656-662`)
   - ถ้าไม่มีเครื่องว่าง `workerForRun()` (`App.tsx:965`) เปิดเครื่องรับงานของเครื่องนี้ให้
   - เว็บทีมใช้ทางเดียวกัน แต่ `team/server.ts` ส่งไป `/api/team/flows/{name}/publish` และ `/api/team/runs`
4. **ตรวจผังระหว่างแก้** (ไม่ใช่ตอนกด ▶): `POST /api/compile` (`api.py:586`) → `flowcheck.check` (`server/anvil/flowcheck.py:16`)
   - เว็บทีมตรวจด้วย Pyodide ในเบราว์เซอร์แทน

### 1.2 Server: คลี่ผัง → เวอร์ชัน → รอบ → งานแรก

5. **`queue.publish`** (`server/anvil/queue.py:169`) ทำตามลำดับ:
   - ดึง Agent จากคลังของโรงงานมาใส่กล่อง (`agent_refs.resolve`, `server/anvil/agent_refs.py:37`)
   - `compile_flow` (`queue.py:176`) ถ้าผังมี error ตอบ 422 `FLOW_HAS_ERRORS`
   - เช็กว่าไฟล์ของกล่องอัปขึ้นคลังครบ
   - สร้าง AGENTS.md จากแผงควบคุม (`attach_built`, `queue.py:197`)
   - บันทึกลง `flow_versions` (`queue.py:202`)
6. **`compile_flow`** (`server/anvil/compile.py:108`) คลี่กรุ๊ปเป็นท่อตรง
   - ผลที่ได้คือ `{boxes, gates, routes, upstream, entries, entry_ports, sinks, issues, ok}` (`compile.py:683-693`)
   - ทุกกล่องได้ **`requires`** คือป้ายที่เครื่องรับงานต้องมี (`_check_executor`, `compile.py:825`) เช่น:
     - ค่าย AI `codex` / `claude`
     - `chat-api` (`compile.py:923-924`)
     - **`link-ids`** (`compile.py:891-892`)
     - `py:<แพ็กเกจ>` (`compile.py:956-957`)
7. **`queue.start_run`** (`queue.py:654`) ทำตามลำดับ:
   - เช็กล็อก AI
   - เช็กซองเปล่า: ซองที่ไม่มีอะไรเลยถูกปฏิเสธ `BLANK_PIECE` (`queue.py:701`)
   - เลือก AI เริ่มต้นเป็น Luna high (`with_default`, `queue.py:579`)
   - **ใน transaction เดียว:** สร้าง `runs` (`queue.py:856`) → สร้างชิ้นแรกพร้อม `trace` ใหม่ → `_deliver` (`queue.py:906`)
   - ปลุกตัวจับเวลา (`store.wake`, `queue.py:910`)
8. **`_deliver`** (`queue.py:1736`) ส่งชิ้นเข้าเกต (`gates.gate_receive`) หรือเข้ากล่อง (`_deliver_box`, `queue.py:1751`)
   - กล่องที่ต้องรอของครบทุกขา จะรอใน `join_buffers` ตาม `run:box:trace` (`queue.py:1761-1777`)
9. **`_new_job`** (`queue.py:1795`) สร้างงาน READY (หรือ HELD ถ้ารอบถูกพัก) ใน `jobs` พร้อมข้อมูลเหล่านี้:
   - `requires` ที่แทนค่ายด้วย AI ของรอบแล้ว (`_needs`, `queue.py:604`)
   - เครื่องที่อนุญาต `workers` / `member`
   - เพดาน `run_cap` / `box_cap` / `concurrency`

### 1.3 คิว: เครื่องรับงานหยิบงาน

10. **ส่งคำขอหยิบงาน:** เครื่องรับงานส่ง `POST /api/worker/claim` (`api.py:4757`) → `q.claim_many` (`queue.py:2239`)
11. **`_may_take`** (`queue.py:2169`) กรองว่าเครื่องนี้หยิบงานไหนได้:
    - **ทุกป้ายใน `requires` ต้องอยู่ในป้ายที่เครื่องเสนอ** (`queue.py:2171`)
    - งาน 📋 ที่ Server ทำเอง (`by_server`) ไม่ให้เครื่องหยิบ
    - รอบของเจ้าของใช้ได้แค่ Codex
    - เครื่องของสมาชิกหยิบได้แค่รอบของสมาชิกคนนั้น หรืองานที่เจ้าของส่งให้เครื่องนั้นตรงๆ
12. **`claim`** (`queue.py:2274`) เลือกงานแบบนี้:
    - เลือกโรงงานที่มีงาน READY เก่าที่สุด แล้วดู 25 งานที่เก่าที่สุด **ไม่มีช่องลำดับความสำคัญ เก่าก่อนได้ก่อน**
    - เพดานต่อกล่องนับด้วย `box_counters` (`queue.py:2332`)
    - **การจองคือ `find_one_and_update({_id, status: "READY"} → CLAIMED + lease)` ครั้งเดียว** (`queue.py:2338`) จึงไม่มีสองเครื่องได้งานเดียวกัน
    - ใบจองอายุ `LEASE_SECONDS` = 180 วิ ลองได้ `MAX_ATTEMPTS` = 3 ครั้ง (`queue.py:39-40`)
13. **ชีพจร:** `POST /api/worker/beat` (`api.py:4987`) → `machine_beat` (`queue.py:2470`)
    - ต่อใบจองเมื่อเหลือไม่ถึง 2/3
    - ถ้าใบจองหลุด ตอบ `LEASE_LOST` และเครื่องจะหยุดงานนั้นทันที (`worker.py:1739`)
14. **ใบจองหมดอายุ:** `_reaper` (`api.py:144`) เรียก `reap_expired` (`queue.py:2770`) ทุก 5 วิ
    - งานกลับเป็น READY หรือเป็น DEAD ถ้าครบจำนวนครั้ง
15. **ไม่มีเครื่องที่มีป้ายครบ:**
    - งานค้าง READY ไปเรื่อยๆ ไม่มีอะไรทำให้พัง
    - `_waiting_for` (`queue.py:3364`) เทียบ `requires` กับป้ายของเครื่องที่ออนไลน์ แล้วบอกว่าขาดอะไร
    - หน้าจอขึ้น "⏳ รอเครื่องที่มี …" (`editor/src/RunPanel.tsx:193`)

### 1.4 เครื่องรับงาน: ทำกล่อง

16. **`Job.run`** (`server/anvil/worker.py:1848`) → `execute` (`worker.py:1910`) แยกตามชนิดกล่อง:
    - python / script / passthrough
    - `api` → `_run_chat_api` (🔌)
    - docs / comments
    - **แบบฟอร์ม** เมื่อ `answer == "form"` → `_run_form` (`worker.py:3054`)
    - **Agent** → `_run_llm` (`worker.py:2316`) ตามด้วย 🔎 ตัวตรวจหลังงานถ้ามี
    - สุดท้าย `_collect` (`worker.py:3385`): หนึ่งไฟล์หรือหนึ่งโฟลเดอร์ใน `out/<port>/` = หนึ่งชิ้น
17. **กล่อง Agent** (`_run_llm`) รัน AI ในโฟลเดอร์งาน:
    - Codex: `codex exec … -s workspace-write` (`worker.py:2514`)
    - Claude: `claude -p --permission-mode acceptEdits` (`worker.py:2485`)
    - ตรวจใบยืนยันการอ่าน AGENTS.md ระหว่างงาน
18. **กล่องแบบฟอร์ม** (`_run_form`) มีกติกา before/after:
    - วางไฟล์แบบ (`.json`) และกติกา (`rules.py`) แบบอ่านอย่างเดียว แล้วเขียน `_form_job.json`
    - **`python rules.py before <โฟลเดอร์งาน>`** (`worker.py:3097`, ผ่าน `_rules`): บอกว่าจะถามอะไร แนบอะไร
      - ถ้าตอบ `{"result": …}` = จบงานเองไม่เรียก AI 0 token (ข้อ 267, `FORM_BEFORE` `worker.py:690`)
    - เรียก AI ให้ตอบ JSON ตามแบบ:
      - Codex: `exec -s read-only --output-schema` (`worker.py:3279`)
      - Claude: `--json-schema` (`worker.py:3250`)
    - ถ้าติ๊ก 🔗 ANVIL ใส่ลิงก์ให้ จะเปลี่ยนรหัสลิงก์กลับเป็นลิงก์จริง (ข้อ 1.5)
    - ตรวจกับแบบ (`worker.py:3314`)
    - **`python rules.py after <โฟลเดอร์งาน>`** (`worker.py:3321`): ตรวจผลและทำไฟล์ขาออก → `_form_write` (`worker.py:3339`)
    - หมายเหตุ: `ai_rules.py` และ `memory_rules.py` **ไม่ใช่** กติกา before/after
      - สองไฟล์นี้เป็นตัวตรวจการตั้งค่าที่ไม่ใช้ฐานข้อมูล (เว็บทีมใช้ด้วย)
19. **ส่งผลกลับ:** `_send("complete" | "fail")` (`worker.py:1772`) ลองซ้ำได้ 8 ครั้งด้วย `request_id` เดิม
    - Server ไม่ทำซ้ำเพราะมี `receipts` (`_with_receipt`, `queue.py:2502`)

### 1.5 ข้อ 268: 🔗 ANVIL ใส่ลิงก์ให้

- **ปัญหาที่แก้:** AI ไม่ได้คัดลอกลิงก์ แต่พิมพ์ใหม่ ลิงก์ยาวจึงเพี้ยน (`docs/archive/DESIGN-phase7-items-100-270.md:35-37`)
- **ตั้งค่า:** `executor.links: "anvil"` (`editor/src/types.ts:100-103`) ติ๊กได้เฉพาะกล่องแบบฟอร์ม
  - compile ปฏิเสธค่าอื่นและกล่องชนิดอื่น
  - compile เติมป้าย `link-ids` ใน `requires` (`LINK_IDS_TAG`, `compile.py:67`, `compile.py:882-892`)
  - ผลคือเครื่องรุ่นเก่าที่ไม่รู้จักวิธีนี้จะ **ไม่หยิบงานเลย** (ไม่ใช่หยิบแล้วทำผิด)
- **`LinkTable`** (`server/anvil/worker.py:825`) ทำงานแบบนี้:
  - `mask` เปลี่ยนลิงก์ทุกตัวในไฟล์ขาเข้า Note กติกา และผลตรวจครั้งก่อน เป็น `[L1] [L2] …`
  - AI อ้างหน้าเว็บที่ค้นเจอด้วยรหัสของเครื่องมือค้น (`turn0search3`)
  - `fill` เปลี่ยนรหัสทุกตัวกลับเป็นลิงก์จริงทุกตัวอักษร **ก่อน** ตรวจแบบและก่อนกติกา after (`worker.py:3309`)
  - ลิงก์ที่ AI พิมพ์เองแล้วไม่ตรงตัวจริง = ตีกลับให้ตอบใหม่
  - คำตอบดิบเก็บใน `_form_answer_ai.json`

### 1.6 หลังงานเสร็จ: ส่งต่อท่อ

20. **`q.complete`** (`queue.py:2592`) ทำใน transaction เดียว:
    - ปิดงานเป็น DONE
    - เขียน Note
    - คะแนน QC
    - `_route_outputs` (`queue.py:1981`)
    - `gates.sweep`
    - `_series_after`
21. **`_route_outputs`** สร้างชิ้นใหม่ที่ `trace` เดิม `origin{box, port, job, n}` แล้ว `send` (`queue.py:1878`):
    - ข้ามท่อที่เข้าวาล์วปิด (`open_routes`, `queue.py:1841`)
    - ไม่มีท่อต่อ = ผลท้ายผัง (`sink`)
    - นับ `hops` ต่อท่อ เกิน `maxHops` (ค่าเริ่ม 10) ไปทางพังของกล่อง หรือตกหล่น
22. **เกต** (`gates.gate_receive`, `server/anvil/gates.py:55`):
    - AND จับคู่ตาม trace (`gates.py:75`)
    - ⑂ แยกทาง (`switch_way`, `gates.py:357`)
    - วาล์ว
    - ส่งโรงงานอื่น (`factories.arrive`, `factories.py:145`)
    - 📥 กล่องเก็บของ
    - 📝 วางคำตอบ (`chatbox.paste_arrive`, `chatbox.py:492`)
    - 🛢 ถังจำ (`memory.gate`, `memory.py:290`)
    - 🎫 จองคิว
    - หน่วงเวลา (`gate_timers` ที่ `gates.tick` ปลุก)
23. **งานพัง:** `q.fail` (`queue.py:2721`)
    - ถ้ายังลองได้ กลับ READY พร้อม `not_before` ที่เว้นนานขึ้นทุกครั้ง และงานรอบใหม่ได้ `previous_error` ไปด้วย
    - ถ้าหมดสิทธิ์ลอง ใช้ `_after_terminal` (`queue.py:2803`) ส่งของขาเข้าออกทางพัง (`on_fail`) ของกล่อง
24. **รอบจบเมื่อไร:** ไม่มีช่อง "จบ"
    - `_status_of` (`queue.py:2920`) คำนวณว่าไม่มีงาน READY/CLAIMED ไม่มีเกตกักของ ไม่ได้พัก และไม่ได้วน
    - หยุดรอบ: `stop_run` (`queue.py:1360`) ทำ READY → HELD
    - ยกเลิกรอบ: `cancel_run` (`queue.py:3611`) ทำทุกงานเป็น CANCELLED แล้วชีพจรครั้งถัดไปของเครื่องที่ทำอยู่จะได้ `LEASE_LOST`

## 2. ห้องผังสด (live room)

- **การรับส่ง:** ไม่ใช้ websocket ใช้ **HTTP ถามทุก 1–2.5 วิ**
  - ทุกหน้าที่เปิดผังส่ง `POST /api/live/{name}/sync` (เจ้าของ, `api.py:1405`) หรือ `/api/team/live/{name}/sync` (ทีม, `api.py:1425`)
  - ทั้งสองเข้า `_live_sync` (`api.py:1394`) ซึ่ง **เรียก `check_open` ก่อน**
  - แปลว่ามีห้องเฉพาะโรงงานที่เปิดให้ทีม
  - ฝั่งหน้าจอ: `editor/src/live.ts:296`, รอบถาม `live.ts:362` (ซ่อนแท็บ 5 วิ · มีคนอื่น 1 วิ · อยู่คนเดียว 2.5 วิ)
- **ห้อง** = `class Room` (`server/anvil/live.py:59`) หนึ่งห้องต่อหนึ่งผัง เก็บในหน่วยความจำของ Server:
  - `epoch`, `rev`
  - `nodes`/`edges`
  - log ล่าสุด 5000 รายการ
  - `people` (ใครเปิดอยู่)
  - `locks`
  - ห้องที่ไม่มีใครอยู่ 60 วิจะถูกปิด
- **ปฏิบัติการ (op)** มีสองชนิด:
  - `{k:"node", id, set, unset, new}` หรือ `{k:"node", id, del:true}`
  - `{k:"edge", id, v}`
  - ใช้ที่ `_apply` (`live.py:308`) **คนเขียนหลังชนะ ทีละช่อง**
  - หน้าจอคิดส่วนต่างด้วย `diffOps` (`editor/src/live.ts:38`)
- **ลำดับของการเปลี่ยน:**
  - ทุก op ได้ `rev` เพิ่มทีละหนึ่ง
  - หน้าจอส่ง `epoch` + `since` แล้วได้เฉพาะ op ของคนอื่นที่ใหม่กว่า
  - ถ้า epoch ไม่ตรงหรือ log ไม่พอ จะได้ทั้งผังแทน
- **บันทึก:** ไม่มีปุ่มบันทึกของห้อง
  - `live.tick` เขียนโฟลเดอร์เอง หลังนิ่ง 1.2 วิ หรืออย่างน้อยทุก 5 วิ (`live.py:53-54`)
  - `_write` (`live.py:682`) เรียก `compile_flow` ก่อน ผังที่พังจะไม่ถูกเขียน
  - ห้องจดประวัติการแก้ (`history.record`) และจุดย้อนราวทุก 10 นาที
- **กันผังเก่าทับผังจริง:**
  - Server ปฏิเสธ op ที่ลบเกิน 80% ของกล่อง (`_wipes`, `live.py:528-537`)
  - หน้าจอเข้าห้องหลังโหลดผังจาก Server เสร็จแล้วเท่านั้น ผังที่เปิดให้ทีมไม่ใช้ผังที่เบราว์เซอร์จำไว้ (`App.tsx:2098-2113`)
  - การแก้ Agent ต้องส่ง `executor.agent.rev` มาด้วย ถ้ารุ่นไม่ตรงคลังจะถูกปฏิเสธ (`_agent_in`, `live.py:189-259`)
- **ล็อก:** แก้ตั้งค่ากล่องที่คนอื่นถืออยู่ไม่ได้ ล็อกหลุดเมื่อเงียบ 30 วิหรือไม่แก้ 5 นาที
  - เจ้าของกด "ขอแก้แทน" ได้
- **สคริปต์ที่เปลี่ยนผัง** ต้องเตะคนอื่นออกก่อน
  - ใช้ `POST /api/live/{name}/kick` (`api.py:1417`, `LiveKick` `bodies.py:800`, `live.kick` `live.py:772`)
  - หน้าที่ถูกเตะจะได้ 409 `LIVE_SENT_OUT` และหยุดถาม (`_not_sent_out`, `live.py:759`)
  - ในโค้ดไม่มีฟังก์ชันชื่อ `send_out_others` ทางที่ใช้จริงคือ `live.kick`
- **เครื่องมือ AI ของทีม** เข้าห้องผ่าน `live.opened` + `put_checked` (`live.py:411, 422`) แบบทั้งหมดหรือไม่เลย

## 3. 📚 คลัง Agent ต่อโรงงาน (ข้อ 203)

- **ที่เก็บ:** Agent อยู่ใน collection `agents` **ในฐานของแต่ละโรงงาน** (`server/anvil/store.py:51`, `server/anvil/agents.py:1-16`)
  - ทุกคนที่เปิดโรงงานเห็นชุดเดียวกัน ไม่ว่าเปิดจากเครื่องไหน
- **กล่องอ้าง Agent อย่างไร:** `executor = {...ตัว Agent, agent: {id, name, rev}}`
  - `agent_refs.resolve` (`agent_refs.py:37`) แทน executor ของทุกกล่องด้วยรุ่นปัจจุบันในคลัง ตอนเผยแพร่และตอนเปิดห้อง
  - `agent_refs.py` ไม่ใช้อะไรนอก Python มาตรฐาน เพราะเว็บทีมต้องรันใน Pyodide ได้
- **แก้ Agent** (`agents.update`, `agents.py:212`) ต้องส่ง `base` (= rev ที่เห็น) มาด้วย
  - ถ้าไม่ตรง ได้ `AgentStale` ไม่เขียนทับรุ่นใหม่กว่า
- **คำสั่ง:**
  - เจ้าของ: `/api/flows/{name}/agents…` (`api.py:2571-2617`)
  - ทีม: `/api/team/flows/{name}/agents…` (`api.py:2622-2687`, co + M/ME)
  - ทั้งคู่ใช้ `_agents_*` ร่วมกัน
- **ของเก่าที่ถูกถอด:** `/api/agents*`, `/api/shelves*` และคลังกลางถูกถอดแล้ว (`docs/archive/DESIGN-phase7-items-100-270.md:707`)
  - ย้ายของเก่าครั้งเดียวด้วย `agents.move_to_factories` (`agents.py:430`)
- **หน้าจอ:**
  - `editor/src/agents/useLibrary.ts` ถามคลังทุก 3 วิ และส่ง `base` ตอนแก้
  - ข้อความที่ถูกปฏิเสธเก็บไว้ใน `unsaved.ts`
  - เว็บทีมตอบ `/api/flows/{x}/agents` ในเบราว์เซอร์ แล้วส่งต่อไปเครื่องหัวหน้า (`editor/src/team/server.ts:397-401`)
- **สคริปต์ของโรงงาน** ให้ใช้ `/api/flows/<name>/agents` เท่านั้น
- **ระวัง (ข้อ 269):** หน้าที่โหลดใหม่จากผังที่เบราว์เซอร์จำไว้ เคยสร้าง Agent ที่ลบแล้วกลับมาแปะทับกล่อง
  - ตอนนี้มีกันใน `useLibrary.ts` (`fromDraft` / `loadSeq`) ดู [6-risks.md](6-risks.md)

## 4. อัปเดตเครื่องรับงานของทีม

1. **ชุดโปรแกรม (kit):** `installer.worker_kit()` (`server/anvil/installer.py:168`)
   - zip ของ `run_worker.py` + โมดูล `anvil/*.py` ทุกตัวที่ `worker.py` import ถึง (`kit_files`, `installer.py:90` ไล่ตาม import)
   - แนบ `anvil/kit_version.txt` = sha256 16 ตัวแรกของไฟล์ทั้งหมด (`_kit` `installer.py:128`, `kit_version` `installer.py:163`)
   - ถ้าไล่ import แล้วไฟล์ไม่ครบ ตอบ 503 `KIT_INCOMPLETE` ไม่ส่งชุดที่พังออกไป
2. **รู้ว่ารุ่นเก่า:**
   - เครื่องส่งรุ่นของตัวเองในหัว `X-Anvil-Kit` ทุกครั้งที่ขอหยิบงาน (`worker.py:3757`)
   - `queue.kit_state` (`queue.py:2109`) ตัดสินว่าเป็น current / old / reinstall
3. **มีคนสั่งอัปเดต:**
   - สมาชิกกด "⟳ อัพเดท" (`editor/src/team/MachineUpdate.tsx` → `POST /api/team/worker/update`, `api.py:3844`)
   - หรือเจ้าของกดที่แท็บเครื่อง (`POST /api/workers/{wid}/update`, `api.py:3839`)
   - ทั้งสองเรียก `_ask_update` → `queue.ask_update` (`queue.py:2142`) ตั้ง `update_asked`
4. **ครั้งถัดไปที่เครื่องขอหยิบงาน:** `note_kit` (`queue.py:2126`) ตอบ `{"job": null, "update": true}` (`api.py:4763-4764`)
5. **เครื่องอัปเดตตัวเอง:** หยุดรับงาน ทำงานที่ถือจนจบ แล้ว `self_update` (`worker.py:1525`):
   - ดาวน์โหลด `GET /api/worker/kit` (`api.py:4775`) แล้วแตกไปที่ `app.new`
   - **ลอง import `anvil.worker` ในโปรเซสแยกก่อน** ถ้าเปิดไม่ขึ้นก็ไม่เปลี่ยน
   - สลับโฟลเดอร์ (`app` → `app.old`, `app.new` → `app`) ถ้าพังก็คืนของเดิม
   - ออกด้วยรหัส `UPDATED_EXIT = 75` (`worker.py:56`)
   - ตัวเปิดของ installer วนเปิดใหม่เมื่อเห็นรหัส 75 (`server/anvil/installer.ps1:281`, `server/anvil/installer_mac.sh:206`)
6. **เครื่องที่ต้องติดตั้งใหม่ ("reinstall"):** ปุ่มบอกเป็นข้อความอย่างเดียว ต้องโหลดตัวติดตั้งใหม่จากเว็บทีม
7. **เครื่องรับงานของเครื่อง Server เอง** ใช้ไฟล์ของ Server ตรงๆ ไม่ส่งรุ่น จึงไม่อัปเดตตัวเอง
   - ถ้าแก้โค้ดเครื่องรับงาน ให้เปิดใหม่ด้วย `POST /api/local-worker` (`api.py:4191`)
   - เช็ก busy 0 ก่อนทุกครั้ง

## 5. บิ้วด์และดีพลอยเว็บทีม

1. **บิ้วด์:** `cd editor && npm run build:team`
   - ใน `editor/package.json:10` คือ `tsc --noEmit && vite build --mode team`
2. **`vite.config.ts` ตอน `mode === "team"`** (`editor/vite.config.ts:37-42`):
   - ออกที่ `editor/dist-team`
   - คัดลอก Pyodide ไปไว้ใน `py/<รุ่น>/`
   - เขียน `version.json` (build id)
   - ใช้ `editor/team-public/` เป็นของสาธารณะ (`_headers` สำหรับ cache ของ Cloudflare และ `privacy.html`)
3. **ดีพลอย:** **อัปด้วยมือ** ในหน้า Cloudflare (`docs/guide-team-web.md:88-91`)
   - ไปที่ Workers & Pages → โปรเจกต์เว็บทีม → Deployments → New deployment → เลือกโฟลเดอร์ `editor\dist-team` → Deploy
   - ไม่มี wrangler หรือสคริปต์ดีพลอย
   - คนอัปคือคุณTop
4. **หน้าที่ทีมเปิดค้างไว้** จะเห็นแถบ "รุ่นใหม่ขึ้นแล้ว" ภายใน 5 นาที (`editor/src/team/fresh.ts`, `OldPageBar.tsx`)
5. **ก่อนบิ้วด์** ให้รัน `TeamWebPythonTests` ใน `server/tests/test_compile.py`
   - ถ้า `compile.py` หรือไฟล์ที่เว็บทีมแนบไป import ของที่ใช้ฐานข้อมูลหรือ pydantic การตรวจผังบนเว็บทีมจะพังทุกโรงงาน
6. **รู้ได้อย่างไรว่าเว็บทีมเป็นรุ่นไหน:** อย่าดูแค่ช่อง `[ ] อัปโหลด` ในบันทึกออกแบบ เพราะชุดที่อัปทีหลังมักมีของข้อก่อนๆ ไปด้วย แต่ไม่มีใครกลับไปติ๊ก
   - เทียบ `/version.json` บนเว็บทีมกับ `editor/dist-team/version.json` (build id = เวลาบิ้วด์แบบ UTC)
   - ไฟล์ใน `editor/src/` (และไฟล์ Python ที่ `py.worker.ts` แนบ) ที่แก้หลังเวลาบิ้วด์ชุดที่ใช้อยู่ = ของที่เว็บทีมยังไม่มี
   - หน้าเจ้าของ (vite สด) ได้ของใหม่ทันที แต่เว็บทีมยังเป็นรุ่นก่อนจนกว่าจะอัป
