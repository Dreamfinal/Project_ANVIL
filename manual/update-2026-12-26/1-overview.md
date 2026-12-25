# 1. Overview: ANVIL คืออะไร

## ANVIL ในหนึ่งย่อหน้า

ANVIL (Agent Network Visual Integration Layer) คือโปรแกรมสร้าง **"โรงงาน" งาน AI แบบลากกล่องต่อท่อ**

- เจ้าของวาดผังบนจอ: กล่องงาน (AI, Python, แบบฟอร์ม), เกต (AND/OR/วาล์ว/ถังจำ …), กรุ๊ปซ้อนกรุ๊ป และท่อเชื่อมกัน
- กด ▶ แล้วงานจริงจะไหลตามท่อ
  - Server แตกงานเป็นชิ้น (job) เข้าคิว
  - เครื่องรับงาน (worker) หลายเครื่องหลายบ้านหยิบไปทำ ด้วย Codex CLI, Claude Code หรือ Python
  - ผลไหลต่อไปกล่องถัดไปจนถึงปลายผัง
- ทีมเข้ามาแก้ผังพร้อมกันได้ผ่าน **เว็บทีม** (Cloudflare Pages) และกดรันบนเครื่องของตัวเองได้

ภาพทีมต่อเครื่องหัวหน้า: `docs/DESIGN-phase7.md:16-28`

ตอนนี้ใช้หลักกับ **โรงงานข่าว** ของคุณTop ซึ่งเป็น AI ล้วน ไม่ติดต่อคนจริง

- สายหลัก: เฝ้า 1 → 2 → 3 → 4 → 5 → "โรงงานอัพขึ้นเว็บ WCB"
- เฝ้า 1–5 มีคู่กันโรงงานละสองตัว: ตัวที่ใช้งานจริง (โปรดักชัน) และตัวที่ลงท้ายชื่อด้วย "Dev" ที่ทีมพัฒนาอยู่
  - แก้ตัวหนึ่งแล้วต้องแก้อีกตัวด้วย ไม่อย่างนั้นของที่แก้จะหายตอนย้าย Dev ขึ้นมา

## คำศัพท์ (ไทย ↔ ชื่อในโค้ด)

| คำที่คุณTopใช้ | ชื่อในโค้ด | ความหมาย |
|---|---|---|
| โรงงาน / ผัง / โปรเจกต์ | flow, project, factory | ผังหนึ่งผัง มีชื่อไม่ซ้ำ มีฐานข้อมูลของตัวเอง (`store.for_flow`, `server/anvil/store.py:254`) |
| กล่อง | box (`kind: "box"`) | ทำงานหนึ่งอย่าง ชนิดอยู่ที่ `executor.type` (`editor/src/types.ts:10`) |
| กล่องแบบฟอร์ม | `executor.answer: "form"` | AI ตอบ JSON ตามแบบ (schema) อย่างเดียว ส่วนกติกา `rules.py` before/after ทำไฟล์ (`editor/src/types.ts:96-99`) |
| กล่อง Agent | `executor.type: "agent"` | AI (Codex/Claude) ทำงานในโฟลเดอร์งานเองตาม `AGENTS.md` |
| เกต | gate (`kind: "gate"`) | จุดแยก/รวม/กัก ชนิดทั้งหมดอยู่ที่ `editor/src/types.ts:160` |
| ท่อ | edge / route | ทางจากพอร์ตขาออกไปพอร์ตขาเข้า (`FlowEdge`, `editor/src/types.ts:275`) |
| ชิ้นงาน / ซอง | packet (`pk_…`) | ของที่ไหลในท่อ: ไฟล์ (`items`) + ค่า (`data`) + `trace` |
| รอบรัน | run (`run_<key>_…`) | การกด ▶ หนึ่งครั้ง |
| งาน | job (`job_<key>_…`) | กล่องหนึ่งกล่องทำของหนึ่งชุด หนึ่งครั้ง |
| เครื่องรับงาน | worker | โปรแกรม `server/run_worker.py` ที่หยิบงานไปทำ |
| Server | `server/run_api.py` → `anvil.api` | FastAPI พอร์ต 8790 + MongoDB พอร์ต 27027 |
| 📚 คลัง Agent | `agents` (ต่อโรงงาน) | Agent ที่กล่องอ้างถึง (ข้อ 203) |
| 📝 Note / 📒 สมุด | `notes` | หน่วยความจำของโรงงาน กล่องอ่าน/เขียนได้ |
| 🛢 ถังจำ | memory gate | จำของที่ผ่านมาแล้ว เช็กซ้ำ (ถังใช้ร่วมกันทุกโรงงานตามชื่อ) |
| 📥 กล่องเก็บของ / 🗄 Backup | store / backup gate | พักชิ้นงานไว้ ดูด/ก๊อปปี้/คืนที่เดิม |
| 🎫 จองคิว · ⑂ แยกทาง · 📝 วางคำตอบ · 🔌 ส่ง API · 🗂 ตู้เอกสาร | claim · switch · paste · chat API · cabinet | เกตและกล่องพิเศษของเฟส 7 |
| ห้องผังสด | live room (`server/anvil/live.py`) | หลายคนแก้ผังเดียวกันพร้อมกัน เห็นกันใน 1–2 วินาที |
| เว็บทีม | team web (`editor/dist-team`) | หน้าจอเดียวกับของเจ้าของ แต่บิ้วด์แบบ `--mode team` |
| 🏭 นิคม 3D | park (`editor/src/park/`) | โหมดดูโรงงานเป็นภาพ 3 มิติ ดูอย่างเดียว เข้าด้วยการกดโลโก้ค้าง 3 วินาที (ข้อ 273) |
| สมาชิก | member (`mk_…` key) | คนในทีมที่คุณTopอนุมัติ มีสิทธิ์ view / edit / admin |

## โฟลเดอร์

| โฟลเดอร์ | คืออะไร |
|---|---|
| `server/anvil/` | Server, ตัวคลี่ผัง (compile), คิวงาน, เครื่องรับงาน ทั้งหมดเป็น Python |
| `server/tests/` | เทสต์ (`test_runtime.py` ใหญ่สุด ราว 7,800 บรรทัด) |
| `server/aitool/` | 🧰 เครื่องมือ AI ของทีม (MCP แบบ stdio) ให้ Claude/Codex ของทีมแก้โรงงานผ่าน Server |
| `server/anvil_lint.py` + `server/lint_baseline.json` | ด่านตรวจโค้ด L1–L5 (ดู [4-api-contract.md](4-api-contract.md)) |
| `editor/src/` | หน้าจอ React + TypeScript + React Flow |
| `editor/src/park/` | 🏭 โหมดนิคม 3D (three.js แยกไฟล์ หน้าผังไม่ต้องโหลด) |
| `editor/src/team/` | ส่วนที่ใช้เฉพาะเว็บทีม (Pyodide, ต่อเครื่องหัวหน้า, ตัวติดตั้ง) |
| `docs/` | บันทึกการออกแบบรายเฟส คู่มือเว็บทีม (`guide-team-web.md`) คู่มือเครื่องรับงาน (`guide-worker.md`) และรูปแบบไฟล์ผัง (`flow-format.md`) |
| `scripts/` | เปิด/ปิด MongoDB (`mongo-start.ps1`), เปิดทั้งชุด (`start-anvil.ps1`), บ้านจำลอง (`far_house_proxy.py`) |
| `data/` | ข้อมูลของเครื่องนี้: `db/` ของ MongoDB, `backups/`, `projects.json`, รหัสลับ (ไม่เข้า Git) |
| `work/` | **งานโรงงานของผู้ใช้ ไม่ใช่โค้ด** เริ่มอ่านที่ `work/สารบัญ.md` |
| `mockups/`, `examples/`, `edge-feed-test/` | ของทดลองและตัวอย่าง |

## ติดตั้งครั้งแรก

| ต้องติดตั้ง | รุ่น | ใช้ทำอะไร | ติดตั้งด้วย |
|---|---|---|---|
| Node.js | LTS 22 ขึ้นไป | หน้าจอ (`editor/`) | `winget install -e --id OpenJS.NodeJS.LTS` |
| Python | 3.13 | Server, ตัวคลี่ผัง, เครื่องรับงาน (`server/`) | `winget install -e --id Python.Python.3.13` |
| Git | ล่าสุด | เก็บประวัติโค้ด | `winget install -e --id Git.Git` |
| MongoDB | 8.0 (ใช้แค่ `mongod.exe`) แบบ replica set เครื่องเดียว | คิวงาน ผังที่เผยแพร่ ชิ้นงาน คลังไฟล์ (GridFS) | วางไฟล์ตามข้อล่าง |

- **MongoDB:** วาง `mongod.exe` รุ่น 8.0 ไว้ที่ `.runtime\mongodb\bin\mongod.exe` (โฟลเดอร์นี้ไม่เข้า Git)
  - ได้จาก zip ทางการ `https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-8.0.32.zip` (ราว 770 MB ข้างในอยู่ที่ `bin\mongod.exe`) หรือคัดลอกจากเครื่องที่มีอยู่แล้ว
  - ANVIL ใช้พอร์ต **27027** และเก็บข้อมูลที่ `data\db` แยกจากโปรแกรมอื่นบนเครื่อง
- **เครื่องที่เป็นแค่เครื่องรับงาน** (ช่วยรันงานจากบ้านอื่น) ต้องมีแค่ Python กับเครื่องมือที่กล่องใช้ เช่น Codex CLI
  - ไม่ต้องมี Node.js หรือ MongoDB และไม่ต้องลงแพ็กเกจ Python เพิ่ม
  - ทีมติดตั้งผ่านเว็บทีมได้เลย ดู [5-key-flows.md](5-key-flows.md) หัวข้อ 4

```powershell
# ครั้งแรก (ที่โฟลเดอร์ ANVIL)
cd server; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt; cd ..
cd editor; npm install; cd ..
git config core.hooksPath .githooks              # เปิดด่านก่อนคอมมิท
```

**ตั้งบนเครื่องใหม่หรือย้ายเครื่อง:** ทำตาม [7-move-to-new-machine.md](7-move-to-new-machine.md) ซึ่งรวมการวางฐานข้อมูล การกู้คืนจากไฟล์สำรอง และกุญแจที่ต้องทำใหม่

## เปิดใช้งาน

```powershell
.\scripts\mongo-start.ps1                        # MongoDB พอร์ต 27027 (ปิดด้วย .\scripts\mongo-stop.ps1)
server\.venv\Scripts\python server\run_api.py    # Server พอร์ต 8790
cd editor; npm run dev                           # หน้าจอเจ้าของ http://localhost:5173
```

- **บนเครื่องของคุณTop ใช้ `scripts/start-anvil.ps1` เท่านั้น** เปิดทั้งสามอย่างให้ และข้ามตัวที่เปิดอยู่แล้ว
  - Windows เรียกให้เองตอนเข้าเครื่อง (ทางลัดในโฟลเดอร์ Startup) ดูผลที่ `data/start-anvil.log`
  - ห้ามเปิด mongod, `run_api.py` หรือ vite ตรงๆ จากเทอร์มินัลของแอป AI แอปปิดหรืออัปเดตเมื่อไหร่ ANVIL จะดับตาม (เกิดจริง 11 พ.ย. 2569)
  - ปล่อยให้สคริปต์ทำจนจบ (ไม่ถึง 2 นาที) หยุดกลางทางแล้วฐานข้อมูลกับ Server จะดับ (เกิดจริง 9 ธ.ค. 2569)
- พอร์ต Server มาจาก `ANVIL_PORT` (ค่าเริ่ม 8790, `server/anvil/api.py:5109`)
- ฐานข้อมูลมาจาก `server/anvil/db.py:17-18`
- เครื่องรับงานของเครื่องนี้: แท็บ "เครื่อง" → **เปิด Worker เครื่องนี้** (หรือกด ▶ แล้วระบบเปิดให้เองเมื่อไม่มีเครื่องว่าง)

## คำสั่งที่ใช้บ่อย (`server/anvil_cli.py`, คำสั่งย่อยอยู่ที่ `server/anvil/cli.py:174-184`)

```powershell
# สำรองและกู้คืน (Server สำรองเองทุก 24 ชม. ไปที่ data\backups เก็บ 2 ชุด · ไม่มีรหัสลับ)
server\.venv\Scripts\python server\anvil_cli.py backup
server\.venv\Scripts\python server\anvil_cli.py backups
server\.venv\Scripts\python server\anvil_cli.py restore <ชื่อไฟล์ใน data\backups>   # ปิด Server ก่อน (MongoDB เปิดไว้) · ระบบสำรองของตอนนั้นไว้ให้ก่อนเสมอ

# รันผังจากคำสั่ง (ใส่ของที่ "กล่อง:พอร์ต")
server\.venv\Scripts\python server\anvil_cli.py run "<ชื่อโรงงาน>" --input "<กล่อง>:<พอร์ต>=ข้อความ"
server\.venv\Scripts\python server\anvil_cli.py status <run_id> --watch
server\.venv\Scripts\python server\anvil_cli.py results <run_id>

# เครื่องรับงานจากบ้านอื่นแบบคำสั่ง (ปกติทีมใช้ตัวติดตั้งจากเว็บทีมแทน)
python server/run_worker.py --server sheet --join-token <รหัสเข้าร่วม> --name <ชื่อเครื่อง> --slots <จำนวน>

# บัญชี Google ที่ Server ใช้เขียนที่อยู่ลง Sheet (ครั้งเดียว) และตรวจแถว
server\.venv\Scripts\python server\anvil_cli.py google-import <ไฟล์ authorized_user>
server\.venv\Scripts\python server\anvil_cli.py sheet-check
```

- ไฟล์สำรองอยู่บนดิสก์เดียวกับเครื่อง ควรคัดลอกไปที่อื่นเป็นครั้งคราว
- คู่มือของเจ้าของเครื่องรับงาน: `docs/guide-worker.md` · คู่มือเว็บทีม: `docs/guide-team-web.md`

**ข้อห้ามสำหรับ Server ที่กำลังใช้งานจริง** (จาก `AGENTS.md`):

- ก่อนปิดหรือเปิด Server ใหม่ ต้องเช็กว่าทุกเครื่องว่าง (busy 0) **ในคำสั่งเดียวกับที่ปิด**
  - การปิด Server จะฆ่าเครื่องรับงานของเครื่องนี้ไปด้วย
- ถ้าแก้แค่โค้ดเครื่องรับงาน ให้เปิดแค่เครื่องรับงานใหม่ด้วย `POST /api/local-worker` ไม่ต้องปิด Server
- ห้ามแตะการตั้งค่าระบบของ Windows

## รันเทสต์

```
cd server
.venv/Scripts/python.exe anvil_lint.py
.venv/Scripts/python.exe -m unittest tests.test_lint tests.test_compile
.venv/Scripts/python.exe -m unittest tests.test_runtime      # ราว 20 นาที ต้องมี MongoDB พอร์ต 27027 · รันเบื้องหลัง
cd ../editor && npx tsc --noEmit
```

- ถ้าจะพิมพ์ภาษาไทยออกจอ ให้ตั้ง `PYTHONIOENCODING=utf-8`
- ด่านก่อนคอมมิทอยู่ที่ `.githooks/pre-commit` (เปิดครั้งเดียวด้วย `git config core.hooksPath .githooks`)
  - ด่านนี้รัน `anvil_lint.py` (`.githooks/pre-commit:14`)
  - ห้ามข้ามด้วย `--no-verify`

## กติกาหลักที่ต้องจำ (ย่อจาก `AGENTS.md`)

1. **โค้ดเดิมคือตัวอย่างที่ AI รุ่นต่อไปจะลอก**
   - ลอกจากตัวอย่างที่ถูกเท่านั้น: ครอบครัวคำสั่ง 📦 stock (`server/anvil/api.py:2175-2219`), แบบฟอร์มใน `server/anvil/bodies.py`, และ `Pick`/`ALL` ใน `editor/src/api.ts:524-525`
   - เปลี่ยนแบบเก่าเป็นแบบใหม่ทั้งครอบครัวในคราวเดียว
2. **API ต้องใช้ผิดได้ยาก**
   - ค่าผิดต้องถูกปฏิเสธเป็นภาษาไทย ห้ามเดา
   - "ทั้งหมด" ต้องบอกชัดด้วย `{"all": true}`
   - ค่าเริ่มต้นต้องเป็นทางที่ทำน้อยกว่าเสมอ
   - หนึ่งคำสั่งทำงานอย่างเดียว
3. **คำสั่งคู่ของเจ้าของกับของทีมใช้ฟังก์ชันเดียวกัน** ฝั่งทีมเพิ่มแค่การเช็กสิทธิ์และ `check_open`
4. **บัญชียกเว้นของ lint ลดได้อย่างเดียว** ตอนนี้ `server/lint_baseline.json` เป็น `{}` แปลว่าไม่มีของเก่าค้างเลย
5. **คอมมิทเมื่อคุณTopสั่งเท่านั้น** ห้าม push เว้นแต่คุณTopสั่ง และห้ามสลับ branch

## ระบบใหญ่แค่ไหน (26 ธ.ค. 2569)

- คำสั่ง HTTP 336 คำสั่ง ทั้งหมดอยู่ใน `server/anvil/api.py` (ราว 5,100 บรรทัด)
  - ของทีม 129 · ของเครื่องรับงานและไฟล์ 22 · ที่ใครก็เรียกได้ 10 · ที่เหลือเป็นของเจ้าของ (ข้อ 281 ถอดคำสั่งดัชนีประกาศร่วม 3 ตัว)
- โค้ด Server และหน้าจอราว 61,000 บรรทัด ไม่รวมเทสต์
- ไฟล์ใหญ่ที่สุด:
  - `server/anvil/queue.py` (ราว 4,000 บรรทัด)
  - `server/anvil/worker.py` (ราว 3,800)
  - `server/anvil/stock.py` (ราว 2,100)
  - `server/anvil/bodies.py` (ราว 1,700, แบบฟอร์มที่ต่อจาก `Strict` 133 แบบ)
- โรงงานในรายชื่อ 22 แห่ง · สมาชิกทีม 8 คน (แอดมิน 2)
- ข้อมูลงานถูกล้างเป็นศูนย์ 26 ธ.ค. 2569 (ไม่มีรอบรันหรือชิ้นงานค้าง) ผัง Agent Note สมาชิก และเครื่องรับงานยังอยู่
- บันทึกการออกแบบ (สารบัญอยู่ที่ `docs/README.md`):
  - **ข้อใหม่เขียนที่ `docs/DESIGN-phase8.md`** และมีรายการของที่ยังค้างจริง
  - `docs/DESIGN-phase7.md` (ปิดแล้ว) สรุปข้อ 0–270 ข้อละบรรทัดในหัวข้อ 11 (`docs/DESIGN-phase7.md:198`)
  - บันทึกเต็มของเฟสเก่าอยู่ใน `docs/archive/`
