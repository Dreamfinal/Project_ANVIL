# เครื่องมือวัดเส้นท่อแบบเดียวกับจอ (15 ธ.ค. 2569)

ใช้ก่อนขยับผังโรงงาน เพื่อเทียบ "ก่อน/หลัง" ด้วยตัวเลข ไม่ต้องเปิดโรงงานจริงในเบราว์เซอร์

- ขนาดกล่องจริงและตำแหน่งพอร์ต: `GET /api/flows/<ชื่อ>/routes` (เส้นท่อที่จอวางไว้ล่าสุด · `n` = x, y, กว้าง, สูง, แล้วพอร์ตทีละคู่)
- `build.py` ทำ Layout จากผัง (live sync) + ไฟล์ routes + ตำแหน่งที่จะขยับ
- `lay.ts` เรียก `layRoutes` ของ `editor/src/routeCore.ts` · สร้างก่อนใช้:
  `node editor/node_modules/esbuild/bin/esbuild editor/src/routeCore.ts --bundle --platform=node --format=esm --outfile=<ที่เดียวกับ lay>/routeCore.mjs`
  แล้วแก้บรรทัด import ใน lay.ts เป็น `./routeCore.mjs` และ bundle lay.ts เป็น lay.mjs
- `score.py` นับ ยาวรวม · ท่ออ้อม · ท่อทับท่อ · จุดตัด · ท่อผ่านกล่อง · `pic.py` วาดภาพ svg
- ตรวจแล้ว: วางจากตำแหน่งในไฟล์ routes ได้เส้นตรงกับจอ 110 จาก 130 ท่อ (ที่เหลือต่างไม่กี่จุด)
- `cand4.py` `nu.py` `final4.py` = ที่ใช้คิดแผนเฝ้า 4 (path scratchpad ในไฟล์ต้องแก้ถ้าใช้ใหม่)
