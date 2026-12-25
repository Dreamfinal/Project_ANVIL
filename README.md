# ANVIL

**Agent Network Visual Integration Layer**: โปรแกรมสร้าง "โรงงาน" งาน AI แบบลากกล่องต่อท่อ

- วาดผังด้วยกล่อง (AI / Python / แบบฟอร์ม) เกต และกรุ๊ป แล้วกด ▶ ให้งานจริงไหลตามท่อ
- Server (FastAPI + MongoDB) แตกงานเข้าคิว
- เครื่องรับงานหลายเครื่องหลายบ้านหยิบงานไปทำด้วย Codex, Claude Code หรือ Python
- ทีมแก้ผังเดียวกันพร้อมกันผ่านเว็บทีม และกดรันบนเครื่องของตัวเองได้

## 📖 อ่านคู่มือก่อน

**คู่มือฉบับล่าสุด: [manual/update-2026-12-26/README.md](manual/update-2026-12-26/README.md)** (26 ธ.ค. 2569)

| หัวข้อ | เรื่อง |
|---|---|
| [1. Overview](manual/update-2026-12-26/1-overview.md) | ANVIL คืออะไร · คำศัพท์ · โฟลเดอร์ · ติดตั้งครั้งแรก · เปิดใช้งาน · คำสั่งที่ใช้บ่อย · รันเทสต์ |
| [2. Architecture](manual/update-2026-12-26/2-architecture.md) | Server, MongoDB, เครื่องรับงาน, หน้าจอ, เว็บทีม และคุยกันอย่างไร |
| [3. Data Model](manual/update-2026-12-26/3-data-model.md) | ฐานกลาง · ฐานต่อโรงงาน `anvil_f_<key>` · คลังไฟล์ blobs · การลบและการสำรอง |
| [4. API Contract](manual/update-2026-12-26/4-api-contract.md) | คำสั่งเจ้าของ `/api/...` เทียบกับทีม `/api/team/...` · สิทธิ์ · `bodies.py` · `@open_route` |
| [5. Key Flows](manual/update-2026-12-26/5-key-flows.md) | กด ▶ จนงานไหลผ่านท่อ · ห้องผังสด · คลัง Agent · อัปเดตเครื่องทีม · บิ้วด์เว็บทีม |
| [6. Risks](manual/update-2026-12-26/6-risks.md) | ของที่เคยพังจริง ด่านที่กันไว้ และเรื่องที่ยังเปิดอยู่ |
| [7. ย้ายไปเครื่องใหม่](manual/update-2026-12-26/7-move-to-new-machine.md) | **ตั้ง ANVIL บนเครื่องอื่น** · ฐานข้อมูลอยู่ตรงไหน · กู้คืนจากไฟล์สำรอง · ผังที่ส่งออกใน `exports/` · กุญแจที่ต้องทำใหม่ |
| [8. ส่งต่องาน](manual/update-2026-12-26/8-handoff.md) | **ถึงคนที่มารับงานต่อ:** ของอยู่ที่ไหน · โรงงานแต่ละตัวถึงไหน · งานที่ค้าง · หลักที่เรียนรู้มา (26 ธ.ค. 2569) |

## เริ่มเร็ว

ติดตั้งครั้งแรก (Node.js, Python 3.13, MongoDB 8.0) ดูที่ [1-overview.md](manual/update-2026-12-26/1-overview.md) แล้วเปิดด้วย:

```powershell
.\scripts\start-anvil.ps1    # เปิดฐานข้อมูล Server และหน้าจอ ตัวที่เปิดอยู่แล้วจะถูกข้ามไป
```

- หน้าจออยู่ที่ http://localhost:5173 · ดูผลการเปิดที่ `data/start-anvil.log`
- เครื่องของคุณTopเปิดเองตอนเข้า Windows อยู่แล้ว
- AI ที่มาแก้โค้ดห้ามเปิดสามตัวนี้ตรงๆ จากเทอร์มินัลของแอป (เหตุผลอยู่ใน [AGENTS.md](AGENTS.md))

ถ้าจะเปิดทีละตัวเอง ใช้หน้าต่าง PowerShell ธรรมดา:

```powershell
.\scripts\mongo-start.ps1                        # MongoDB พอร์ต 27027
server\.venv\Scripts\python server\run_api.py    # Server พอร์ต 8790
cd editor; npm run dev                           # หน้าจอ http://localhost:5173
```

## เอกสารอื่น

| ไฟล์ | ใช้เมื่อ |
|---|---|
| [AGENTS.md](AGENTS.md) | **กติกาของโปรเจกต์** สำหรับ AI ทุกยี่ห้อที่มาแก้โค้ด (`CLAUDE.md` ชี้มาที่ไฟล์นี้) |
| [docs/README.md](docs/README.md) | สารบัญบันทึกการออกแบบ · **งานใหม่เขียนที่ [docs/DESIGN-phase8.md](docs/DESIGN-phase8.md)** · "phase 7 item N" ดูสรุปที่ [docs/DESIGN-phase7.md](docs/DESIGN-phase7.md) หัวข้อ 11 · บันทึกเต็มของเฟสเก่าอยู่ใน `docs/archive/` |
| [docs/guide-team-web.md](docs/guide-team-web.md) | อัปเว็บทีมขึ้น Cloudflare และวิธีใช้ของหัวหน้ากับทีม |
| [docs/guide-worker.md](docs/guide-worker.md) | สำหรับเจ้าของเครื่องรับงาน |
| [docs/flow-format.md](docs/flow-format.md) | รูปแบบไฟล์ผัง `anvil-flow/1` |
| `work/สารบัญ.md` | งานโรงงานของผู้ใช้ (ไม่ใช่โค้ด) |

เมื่ออัปเดตคู่มือ ให้เปลี่ยนชื่อโฟลเดอร์ `manual/update-YYYY-MM-DD/` เป็นวันที่ใหม่ แล้วแก้ลิงก์ในไฟล์นี้ (ไฟล์อื่นใน `docs/` ชี้มาที่นี่ ไม่ต้องแก้)
