# ANVIL

**Agent Network Visual Integration Layer** — โรงงานสร้างโรงงาน

เครื่องมือลากวางกล่อง (Agent) ต่อท่อ จับกรุ๊ปซ้อนกรุ๊ป แล้วให้งานไหลตามท่อจริง รันได้หลายเครื่องหลายบ้านพร้อมกัน

- แบบเฟส 1: [docs/DESIGN-phase1.md](docs/DESIGN-phase1.md)
- รูปแบบไฟล์ผัง: [docs/flow-format.md](docs/flow-format.md)

## เทคสแต็ก และสิ่งที่ต้องติดตั้งบนเครื่อง

| ต้องติดตั้ง | รุ่น | ใช้ทำอะไร | ติดตั้งด้วย |
|---|---|---|---|
| Node.js | LTS (22 ขึ้นไป) | สร้างและรันหน้าจอผืนผ้าใบ (`editor/`) | `winget install -e --id OpenJS.NodeJS.LTS` |
| Python | 3.13 | Server, ตัวคลี่ผัง, Worker (`server/`) | `winget install -e --id Python.Python.3.13` |
| Git | ล่าสุด | เก็บประวัติโค้ด | `winget install -e --id Git.Git` |
| MongoDB | 8.0 (ใช้แค่ `mongod.exe`) แบบ replica set เครื่องเดียว | คิวงาน ผังที่เผยแพร่ ซอง และไฟล์ (GridFS) | วาง `mongod.exe` ไว้ที่ `.runtime/mongodb/bin/` (ดูด้านล่าง) |

**MongoDB:** ใช้เฉพาะไฟล์ `mongod.exe` รุ่น 8.0 วางไว้ที่ `.runtime\mongodb\bin\mongod.exe` (โฟลเดอร์นี้ไม่เข้า Git) ได้จากไฟล์ zip ทางการ `https://fastdl.mongodb.org/windows/mongodb-windows-x86_64-8.0.32.zip` (770 MB, ข้างในอยู่ที่ `bin\mongod.exe`) หรือคัดลอกจากเครื่องที่มีอยู่แล้ว เครื่องนี้คัดลอกมาจาก WCB รุ่น 8.0.32 (SHA-256 `38F8E6DF…5361625522`) ANVIL ใช้พอร์ต **27027** และเก็บข้อมูลที่ `data\db` แยกจาก WCB ทั้งหมด

เครื่องที่เป็นแค่ **Worker** (ช่วยรันงานจากบ้านอื่น) ต้องมีแค่ Python กับเครื่องมือที่กล่องใช้ เช่น Codex CLI ไม่ต้องมี Node.js หรือ MongoDB และไม่ต้องติดตั้งแพ็กเกจ Python เพิ่ม

| ส่วน | เทคโนโลยี | โฟลเดอร์ |
|---|---|---|
| ผืนผ้าใบ | React 18 + TypeScript + Vite + React Flow (`@xyflow/react`) | `editor/` |
| Server | Python + FastAPI + Uvicorn | `server/anvil/api.py` |
| ตัวคลี่ผัง (กรุ๊ป → ท่อตรง) | Python ล้วน | `server/anvil/compile.py` |
| คิวงาน ใบจอง การส่งตามท่อ | Python + pymongo (transaction) | `server/anvil/queue.py` |
| Worker | Python ล้วน (ไม่ต้องลงแพ็กเกจ) | `server/anvil/worker.py` |
| ฐานข้อมูล | MongoDB 8.0 replica set + GridFS | `scripts/mongo-start.ps1` |

## เริ่มใช้งาน

```powershell
# ครั้งแรก (ที่โฟลเดอร์ ANVIL)
cd server; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt; cd ..
cd editor; npm install; cd ..

# ทุกครั้ง
.\scripts\mongo-start.ps1                        # MongoDB ของ ANVIL (เปิดค้างเบื้องหลัง)
server\.venv\Scripts\python server\run_api.py    # Server พอร์ต 8790 (หน้าต่างที่ 1)
cd editor; npm run dev                           # ผืนผ้าใบ http://localhost:5173 (หน้าต่างที่ 2)
```

ปิด MongoDB: `.\scripts\mongo-stop.ps1`

## รันงานจริง

```powershell
# 1) เปิด Worker อย่างน้อยหนึ่งตัว (หน้าต่างใหม่) — ครั้งแรกต้องใส่ join token จาก data\join_token.txt
server\.venv\Scripts\python server\run_worker.py --join-token <รหัสใน data\join_token.txt> --slots 2

# 2) สั่งรันผังที่บันทึกไว้ ใส่ของที่ "กล่อง:พอร์ต"
server\.venv\Scripts\python server\anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์=ข่าวทองคำ"
server\.venv\Scripts\python server\anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์=@C:\path\brief.txt"
server\.venv\Scripts\python server\anvil_cli.py run "ตัวอย่าง" --input "หาข่าว:โจทย์" --count 100   # ซองทดสอบ 100 ซอง

# 3) ดูความคืบหน้าและผลลัพธ์
server\.venv\Scripts\python server\anvil_cli.py status <run_id> --watch
server\.venv\Scripts\python server\anvil_cli.py results <run_id>
```

**Worker จากเครื่องอื่น/บ้านอื่น:** คัดลอกโฟลเดอร์ `server/` ไปเครื่องนั้น (หรือ `git clone`) แล้วรัน `python server/run_worker.py --server <URL ของ Server> --join-token <รหัส> --name <ชื่อเครื่อง> --tags <แท็ก> --slots <จำนวน>` เครื่องนั้นต้องต่อ Server ได้ (ขั้นที่ 7 จะทำทางเชื่อมข้ามบ้านให้)

**สัญญาของกล่อง:** ตัวทำงาน `script` และ `llm-cli` อ่านของจาก `in/<ชื่อพอร์ตรับ>/` แล้วเขียนผลลง `out/<ชื่อพอร์ตส่ง>/` หนึ่งไฟล์ (หรือหนึ่งโฟลเดอร์ย่อย) = หนึ่งซอง ไฟล์อยู่ในพอร์ตไหนจะไหลไปตามท่อของพอร์ตนั้น ตัวทำงาน `passthrough` ส่งของเข้าออกพอร์ตที่ตั้งไว้ทันที (ใช้ทดสอบท่อ)

## ทดสอบ

```powershell
cd server; .\.venv\Scripts\python -m unittest discover -s tests -v   # ต้องเปิด MongoDB ก่อน
cd editor; npm run typecheck
```

| ชุดทดสอบ | พิสูจน์อะไร |
|---|---|
| `test_compile.py` (15 ข้อ) | คลี่กรุ๊ปซ้อนกี่ชั้นก็ได้เส้นทางถูก, ต่อผสมกรุ๊ป/กล่อง, แตก/รวมท่อ, วงวน, ท่อทะลุขอบ, ท่อตัน, ผัง 2,000 กล่อง |
| `test_runtime.py` (5 ข้อ, Server + Worker จริง + MongoDB) | 100 ซองผ่านกรุ๊ป 20 กล่อง ได้ครบไม่ซ้ำ · ฆ่า Worker กลางงานแล้วงานย้ายไปเครื่องอื่นเอง · ผลที่ส่งช้าหลังใบจองหมดถูกปฏิเสธ และส่งซ้ำไม่เกิดงานซ้อน · ท่อวนกลับหยุดที่เพดานรอบ · กล่องรอครบรวมของเรื่องเดียวกันถูกคู่ |

## ใช้งานผืนผ้าใบ

| ทำอะไร | วิธี |
|---|---|
| ต่อท่อ | ลากจากจุดขวาของกล่อง (ส่ง) ไปจุดซ้ายของอีกกล่อง (รับ) |
| เลือกหลายกล่อง | Ctrl + คลิก หรือกด Shift ค้างแล้วลากกรอบ |
| จับกรุ๊ป | เลือกกล่องแล้วกด "จับกรุ๊ป" ท่อที่ข้ามขอบถูกต่อผ่านพอร์ตกรุ๊ปให้เอง |
| เข้าออกกรุ๊ป | จุดซ้ายด้านนอกคือทางเข้า จุดเล็กด้านในคือทางส่งต่อให้กล่องแรก ฝั่งขวากลับกัน |
| ยุบ/ขยายกรุ๊ป | กด ▾ บนหัวกรุ๊ป |
| เพิ่มกล่องในกรุ๊ป | เลือกกรุ๊ปแล้วกด "+ กล่อง" |
| แยกกรุ๊ป | เลือกกรุ๊ปแล้วกด "แยกกรุ๊ป" ท่อถูกต่อตรงให้เอง |
| แก้ชื่อ พอร์ต ตัวทำงาน | คลิกกล่องแล้วแก้ในแผงขวา |
| ตรวจผัง | แถบล่างตรวจให้อัตโนมัติ คลิกรายการเพื่อกระโดดไปที่จุดนั้น |

ผังที่กด "บันทึก" อยู่ที่ `data/flows/<ชื่อผัง>.json` ผังที่กำลังแก้ถูกสำรองในเบราว์เซอร์อัตโนมัติ

## สถานะ

| ขั้น | สถานะ |
|---|---|
| 1. ผืนผ้าใบ (กล่อง พอร์ต ท่อ กรุ๊ปซ้อน ยุบ/ขยาย บันทึก/เปิด) | เสร็จ ทดสอบในเบราว์เซอร์แล้ว |
| 2. ตัวคลี่และตรวจผัง | เสร็จ ทดสอบ 15 ข้อผ่าน |
| 3. Server + คิวงาน + Worker (ของไหลตามท่อจริง) | เสร็จ ทดสอบแบบรันจริง 5 ข้อผ่าน |
| 4. หลายเครื่องรุมกล่องเดียว / เครื่องดับกลางงาน | เสร็จบนเครื่องเดียว (Worker หลายโปรเซส) |
| 5. ผังสด (ตัวเลขบนกล่องขณะรัน) + ปุ่มรันจากหน้าจอ | ยังไม่เริ่ม (ตอนนี้สั่งรันและดูผลผ่าน `anvil_cli.py`) |
| 6. กล่อง AI จริง (`llm-cli`) | มีโค้ดแล้ว ยังไม่ได้ทดสอบกับ Codex/Claude จริง |
| 7. Worker ข้ามบ้านผ่านอินเทอร์เน็ต | ยังไม่เริ่ม |
