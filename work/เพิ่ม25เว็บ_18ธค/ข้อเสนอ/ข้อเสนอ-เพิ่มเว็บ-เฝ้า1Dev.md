# รายงานเสนอ: เพิ่มเว็บข่าวคู่แข่ง 25 เว็บ ในโรงงาน เฝ้า 1 เฝ้าคู่แข่ง Dev

> **ถึง:** หัวหน้า · **จาก:** Rex (ตามคำสั่งคุณBig) · **วันที่:** 18 ธ.ค. 2569
> **สถานะ:** เป็นข้อเสนอเท่านั้น Rex ไม่ได้แก้อะไรบน ANVIL · หัวหน้าเป็นผู้สร้าง
> **อ่านไฟล์นี้ไฟล์เดียวพอ:** มีเหตุผล ผลทดสอบ วิธีสร้าง และค่าตั้งของแต่ละเว็บที่วางลงแม่แบบได้ทันที

---

## 1. สรุป

- เฝ้า 1 Dev ตอนนี้ดูอยู่ 10 เว็บ: ryt9, BBC, CNA, CNBC, Daily Upside, Guardian, Kitco, Straits Times, Yahoo Finance และ CoinDesk (กรุ๊ป 1 ryt9 · กรุ๊ปรายเว็บ 11–19 · และกรุ๊ป 10 "รวมทุกเว็บ" ที่รวมทั้ง 10 เว็บ)
- เสนอให้เพิ่มอีก **25 เว็บ** รวมเป็น **35 เว็บ** · คุณBig อนุมัติรายชื่อแล้ว
- **รูปแบบ: 1 กรุ๊ปต่อ 1 เว็บ** เหมือนกรุ๊ป 11–19 (กรุ๊ป 20–44) ตามที่คุณBig ต้องการ · ไม่ใส่รวมในกรุ๊ป 10
- ทุกเว็บใช้แม่แบบเดิมของหัวหน้าได้ทั้งหมด (`ดูรายชื่อ <เว็บ>.py` / `ทำใบข่าว <เว็บ>.py`) และเป็น Python ล้วน ไม่ใช้ AI · ต่างกันแค่ช่วง "ของเว็บนี้" ซึ่ง Rex เขียนไว้ให้ครบในหัวข้อ 6
- **ทดสอบจริง 18 ธ.ค.:** ใช้สคริปต์แม่แบบชุดเดียวกับกรุ๊ป 11–19 ที่ดึงจาก ANVIL Dev วันนี้ แล้วใส่ค่าตั้งของแต่ละเว็บ · ลองเว็บละ 5 ข่าว รวม 125 ข่าว **ทำใบข่าวได้ 120 ข่าว** · อีก 5 ข่าวลงพักงานตามกติกาเดิมของแม่แบบ (ข่าวสั้นบรรทัดเดียว 2 · ข่าวสมาชิก 2 · เนื้อข่าวติดเป็นก้อนเดียว 1)
- **ความเสี่ยงหลักมีเว็บเดียว:** Morningstar เริ่มตอบเป็นหน้าตรวจบอท (AWS WAF รหัส 202) หลังเปิดหน้ารวมข่าวซ้ำวันเดียวกัน (หัวข้อ 7)

## 2. ที่มาและสิ่งที่คุณBig ตัดสินแล้ว

ที่มา: รายงานทดสอบแหล่งข่าว 82 เว็บ (27 พ.ย. 2569) · วันนี้ Rex ทดสอบซ้ำ 56 เว็บที่ยังไม่อยู่ใน Dev และยังไม่ถูกตัดสินว่าใช้ไม่ได้ เหลือ 26 เว็บที่ใช้ได้สมบูรณ์

ใช้ได้สมบูรณ์ หมายถึง:
- เปิดหน้าข่าวได้ ไม่ติดสมาชิก
- เนื้อข่าวอย่างน้อย 3 ย่อหน้าและ 600 ตัวอักษร
- มีข่าวใหม่ของวันนี้หรือเมื่อวาน

คุณBig ตัดสินแล้ว (18 ธ.ค.):

| เรื่อง | ผล |
|---|---|
| เว็บที่ข่าวไม่ได้เจาะการเงินโดยตรง: DW, Euronews, Fox Business, OilPrice, Rigzone, Mining.com, The Nation TH | **ผ่าน** · The Nation ใช้ทุกหมวดใน business |
| ABC Australia (ฟีด business แต่ข่าวส่วนใหญ่เป็นข่าวท้องถิ่น) | **ตัดออก** |
| Al Jazeera | **ใช้ทุกหมวด** ไม่กรองเฉพาะ economy |
| Kiplinger (เน้นการเงินส่วนบุคคล) | **เก็บไว้** |
| ข้อควรระวังของ Morningstar, investingLive, CryptoNews | ให้ระบุในรายงาน (ใส่ไว้ในค่าตั้งแล้ว หัวข้อ 6 และ 7) |
| วิธีใส่เข้าโรงงาน | **1 กรุ๊ปต่อ 1 เว็บ** แบบกรุ๊ป 11–19 · หัวหน้าเป็นผู้สร้าง (หัวข้อ 4) |

## 3. ทะเบียน 25 เว็บ

ช่อง "ทดสอบ": จำนวนใบข่าวที่ทำได้จาก 5 ข่าวล่าสุด (สคริปต์แม่แบบจริง 18 ธ.ค.) · ช่วงขนาดเนื้อข่าวเป็นตัวอักษร

| # | เว็บ | หมวด | แหล่งรายชื่อข่าว | ข่าววันนี้/เมื่อวาน | ทดสอบ | ข้อควรรู้ |
|---|---|---|---|---|---|---|
| 1 | FXStreet | Forex | ฟีด RSS | 30 | 4/5 · 642–4,938 | ข่าวบรรทัดเดียว เช่น ค่ากลาง PBOC ลงพักงาน |
| 2 | investingLive | Forex | ฟีด RSS | 25 | 4/5 · 3,754–4,370 | ตัดหน้าบทเรียนและหน้าจัดอันดับโบรก · ข่าวบรรทัดเดียวลงพักงาน |
| 3 | Finance Magnates | Forex (อุตสาหกรรมโบรก) | ฟีด RSS | 13 | 5/5 · 5,750–8,366 | — |
| 4 | Mining.com | โลหะ | ฟีด RSS | 17 | 5/5 · 2,494–4,607 | มีข่าวสำรวจเหมืองปน |
| 5 | OilPrice.com | น้ำมัน/พลังงาน | ฟีด RSS | 15 | 5/5 · 3,813–7,271 | มีข่าวพลังงานทั่วไปปน |
| 6 | Rigzone | น้ำมัน/พลังงาน | ฟีด RSS | 13 | 5/5 · 1,910–6,071 | มีข่าวบริษัทปน |
| 7 | Gold.org (WGC) | ทองคำ | หน้าเว็บ Gold Focus | 1 | 5/5 · 672–6,517 | บทวิเคราะห์ ออกไม่กี่ชิ้นต่อสัปดาห์ · มีพอดแคสต์สั้นปน |
| 8 | Business Standard | หุ้นอินเดีย | ฟีด RSS | 31 | 4/5 · 1,725–4,726 | บางข่าวเนื้อติดเป็นก้อนเดียว ลงพักงาน |
| 9 | LiveMint | หุ้นอินเดีย | ฟีด RSS | 35 | 3/5 · 2,539–5,764 | ข่าว Mint Premium ลงพักงาน (2 จาก 5 ตอนทดสอบ) |
| 10 | Morningstar | หุ้นสหรัฐฯ | หน้าเว็บ MarketWatch + Dow Jones | 100 | 5/5 · 2,051–6,990 | **เสี่ยงโดนตรวจบอท** · เนื้อหาเป็นของ MarketWatch / Dow Jones |
| 11 | Kiplinger | การเงินส่วนบุคคล | ฟีด RSS | 13 | 5/5 · 2,620–7,071 | ส่วนใหญ่ไม่ใช่ข่าวตลาด |
| 12 | The Nation TH | ธุรกิจไทย | หน้าเว็บ (ข้อมูล JSON ในหน้า) | 12 | 5/5 · 2,615–8,516 | ใช้ทุกหมวดใน business · เก็บเฉพาะลิงก์ `/business/` เพราะหน้านี้มีข่าวหมวดอื่นปน |
| 13 | ฐานเศรษฐกิจ | หุ้นไทย | หน้าเว็บ (ข้อมูล JSON ในหน้า) | 10 | 5/5 · 1,785–3,918 | เก็บเฉพาะลิงก์ `/finance/` |
| 14 | กรุงเทพธุรกิจ | หุ้นไทย | หน้าเว็บ (ข้อมูล JSON ในหน้า) | 21 | 5/5 · 2,285–9,279 | เก็บเฉพาะลิงก์ `/finance/` |
| 15 | DW | เศรษฐกิจโลก | ฟีด RDF | 3 | 5/5 · 2,533–6,531 | — |
| 16 | Euronews | เศรษฐกิจโลก | ฟีด RSS | 11 | 5/5 · 1,709–5,148 | — |
| 17 | Fox Business | หุ้น/ธุรกิจสหรัฐฯ | ฟีด RSS | 1 | 5/5 · 2,151–4,031 | ฟีด markets ออกน้อย |
| 18 | Al Jazeera | ข่าวโลกทุกหมวด | ฟีด RSS | 16 | 5/5 · 2,391–4,868 | ส่วนใหญ่เป็นข่าวการเมืองและสงคราม |
| 19 | Cointelegraph | คริปโต | ฟีด RSS | 25 | 5/5 · 1,718–4,340 | — |
| 20 | Decrypt | คริปโต | ฟีด RSS | 15 | 5/5 · 3,370–4,732 | มีข่าว AI ทั่วไปปน |
| 21 | Bitcoin Magazine | คริปโต | ฟีด RSS | 7 | 5/5 · 4,733–5,402 | — |
| 22 | The Block | คริปโต | ฟีด RSS | 20 | 5/5 · 1,203–7,963 | — |
| 23 | CryptoSlate | คริปโต | ฟีด RSS | 10 | 5/5 · 4,099–5,870 | — |
| 24 | CryptoNews | คริปโต | ฟีด RSS | 4 | 5/5 · 4,159–5,116 | ข้ามหัวข่าวแนว "AI Predicts…" ตั้งแต่ขั้นดูรายชื่อ |
| 25 | Siam Blockchain | คริปโตไทย | ฟีด RSS | 10 | 5/5 · 2,387–7,272 | หลายข่าวแปลจาก Cointelegraph อาจซ้ำข้อ 19 (4.1ค ตัดเรื่องซ้ำอยู่แล้ว) |

## 4. วิธีสร้าง: 1 กรุ๊ปต่อ 1 เว็บ (กรุ๊ป 20–44)

ทำแบบเดียวกับกรุ๊ป 11–19 ทุกอย่าง (เทียบกับกรุ๊ป 11 · เฝ้าคู่แข่ง BBC ที่อ่านจาก ANVIL Dev 18 ธ.ค.) · ไม่แตะกรุ๊ป 10 "รวมทุกเว็บ" และกรุ๊ป 11–19

### 4.1 โครงของแต่ละกรุ๊ป (แทน NN ด้วยเลขกรุ๊ป และ <NAME> ด้วยชื่อเว็บ)

```text
NN · เฝ้าคู่แข่ง <NAME>                          (กรุ๊ปนอก · ช่องออก "NN.4 ทำใบข่าว <NAME> · ข่าว")
├─ NNก · อัปเดตรายชื่อ <NAME>
│   ├─ NN.1 ดูรายชื่อข่าว <NAME>   กล่อง Python · ไฟล์ scripts/ดูรายชื่อ <NAME>.py · ช่องออก: รายการข่าว, พักงาน
│   │                               แปะ Note "ข่าว <NAME> ที่ส่งในรายการแล้ว" แบบ code_rw (ไม่มี = งานพัง)
│   └─ NN.5 พักงาน · อัปเดตรายชื่อ <NAME>   เกต store
└─ NNข · ทำใบข่าว <NAME>
    ├─ NN.2 จองคิว · แจกข่าว <NAME>   เกต claim
    ├─ NN.3 เช็กซ้ำ · หัวข้อ <NAME>    เกต memory
    ├─ NN.4 ทำใบข่าว <NAME>          กล่อง Python · ไฟล์ scripts/ทำใบข่าว <NAME>.py · ช่องเข้า: ข่าว · ช่องออก: ข่าว, พักงาน
    └─ NN.6 พักงาน · ทำใบข่าว <NAME>   เกต store
```

**ท่อ (เหมือนกรุ๊ป 11 ทุกเส้น)**

| จาก | ไป |
|---|---|
| NN.1 · รายการข่าว | NN.2 · เข้า |
| NN.1 · พักงาน | NN.5 · เข้า |
| NN.2 · ได้คิว | NN.3 · เข้า |
| NN.2 · หมดคิว | NN.6 · เข้า |
| NN.3 · ใหม่ | NN.4 · ข่าว |
| NN.3 · ซ้ำ | NN.6 · เข้า |
| NN.4 · พักงาน | NN.6 · เข้า |
| NN.4 · ข่าว | 3.2 ติดป้ายเทรนด์ · ข่าว |
| NN.4 · ข่าว | ⊘ ไปสาย v2 (คัดข่าว) · เข้า |

**ค่าเกต (ลอกจาก 11.2 / 11.3 เปลี่ยนแค่ชื่อถัง)**

- จองคิว (claim): bucket `DEV · v2 · ข่าว <NAME> ที่จองแล้ว` · list `ข่าว` · key `url` · take 1 · within_days 30 · keep true
- เช็กซ้ำ (memory): bucket `DEV · v2 · หัวข้อข่าว <NAME>` · keys: value `หัวข้อกับวัน` แบบ exact · within_days 30 · record true · near 3
- ชื่อถังต้องขึ้นต้น `DEV · ` เพื่อไม่ให้แย่งข่าวกับโรงงานจริง (ชื่อถังเดียวกันคือความจำเดียวกันข้ามโรงงาน)

### 4.2 ชื่อกรุ๊ป กล่อง Note และถังของทั้ง 25 กรุ๊ป

| กรุ๊ป | เว็บ | กล่องดูรายชื่อ | กล่องทำใบข่าว | Note (code_rw ที่ NN.1) | ถังจองคิว (NN.2) | ถังเช็กซ้ำ (NN.3) |
|---|---|---|---|---|---|---|
| 20 | FXStreet | `20.1 ดูรายชื่อข่าว FXStreet` | `20.4 ทำใบข่าว FXStreet` | `ข่าว FXStreet ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว FXStreet ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว FXStreet` |
| 21 | investingLive | `21.1 ดูรายชื่อข่าว investingLive` | `21.4 ทำใบข่าว investingLive` | `ข่าว investingLive ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว investingLive ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว investingLive` |
| 22 | Finance Magnates | `22.1 ดูรายชื่อข่าว Finance Magnates` | `22.4 ทำใบข่าว Finance Magnates` | `ข่าว Finance Magnates ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Finance Magnates ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Finance Magnates` |
| 23 | Mining.com | `23.1 ดูรายชื่อข่าว Mining.com` | `23.4 ทำใบข่าว Mining.com` | `ข่าว Mining.com ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Mining.com ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Mining.com` |
| 24 | OilPrice.com | `24.1 ดูรายชื่อข่าว OilPrice.com` | `24.4 ทำใบข่าว OilPrice.com` | `ข่าว OilPrice.com ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว OilPrice.com ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว OilPrice.com` |
| 25 | Rigzone | `25.1 ดูรายชื่อข่าว Rigzone` | `25.4 ทำใบข่าว Rigzone` | `ข่าว Rigzone ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Rigzone ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Rigzone` |
| 26 | Gold.org | `26.1 ดูรายชื่อข่าว Gold.org` | `26.4 ทำใบข่าว Gold.org` | `ข่าว Gold.org ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Gold.org ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Gold.org` |
| 27 | Business Standard | `27.1 ดูรายชื่อข่าว Business Standard` | `27.4 ทำใบข่าว Business Standard` | `ข่าว Business Standard ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Business Standard ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Business Standard` |
| 28 | LiveMint | `28.1 ดูรายชื่อข่าว LiveMint` | `28.4 ทำใบข่าว LiveMint` | `ข่าว LiveMint ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว LiveMint ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว LiveMint` |
| 29 | Morningstar | `29.1 ดูรายชื่อข่าว Morningstar` | `29.4 ทำใบข่าว Morningstar` | `ข่าว Morningstar ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Morningstar ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Morningstar` |
| 30 | Kiplinger | `30.1 ดูรายชื่อข่าว Kiplinger` | `30.4 ทำใบข่าว Kiplinger` | `ข่าว Kiplinger ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Kiplinger ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Kiplinger` |
| 31 | The Nation TH | `31.1 ดูรายชื่อข่าว The Nation TH` | `31.4 ทำใบข่าว The Nation TH` | `ข่าว The Nation TH ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว The Nation TH ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว The Nation TH` |
| 32 | ฐานเศรษฐกิจ | `32.1 ดูรายชื่อข่าว ฐานเศรษฐกิจ` | `32.4 ทำใบข่าว ฐานเศรษฐกิจ` | `ข่าว ฐานเศรษฐกิจ ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว ฐานเศรษฐกิจ ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว ฐานเศรษฐกิจ` |
| 33 | กรุงเทพธุรกิจ | `33.1 ดูรายชื่อข่าว กรุงเทพธุรกิจ` | `33.4 ทำใบข่าว กรุงเทพธุรกิจ` | `ข่าว กรุงเทพธุรกิจ ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว กรุงเทพธุรกิจ ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว กรุงเทพธุรกิจ` |
| 34 | DW | `34.1 ดูรายชื่อข่าว DW` | `34.4 ทำใบข่าว DW` | `ข่าว DW ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว DW ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว DW` |
| 35 | Euronews | `35.1 ดูรายชื่อข่าว Euronews` | `35.4 ทำใบข่าว Euronews` | `ข่าว Euronews ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Euronews ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Euronews` |
| 36 | Fox Business | `36.1 ดูรายชื่อข่าว Fox Business` | `36.4 ทำใบข่าว Fox Business` | `ข่าว Fox Business ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Fox Business ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Fox Business` |
| 37 | Al Jazeera | `37.1 ดูรายชื่อข่าว Al Jazeera` | `37.4 ทำใบข่าว Al Jazeera` | `ข่าว Al Jazeera ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Al Jazeera ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Al Jazeera` |
| 38 | Cointelegraph | `38.1 ดูรายชื่อข่าว Cointelegraph` | `38.4 ทำใบข่าว Cointelegraph` | `ข่าว Cointelegraph ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Cointelegraph ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Cointelegraph` |
| 39 | Decrypt | `39.1 ดูรายชื่อข่าว Decrypt` | `39.4 ทำใบข่าว Decrypt` | `ข่าว Decrypt ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Decrypt ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Decrypt` |
| 40 | Bitcoin Magazine | `40.1 ดูรายชื่อข่าว Bitcoin Magazine` | `40.4 ทำใบข่าว Bitcoin Magazine` | `ข่าว Bitcoin Magazine ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Bitcoin Magazine ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Bitcoin Magazine` |
| 41 | The Block | `41.1 ดูรายชื่อข่าว The Block` | `41.4 ทำใบข่าว The Block` | `ข่าว The Block ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว The Block ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว The Block` |
| 42 | CryptoSlate | `42.1 ดูรายชื่อข่าว CryptoSlate` | `42.4 ทำใบข่าว CryptoSlate` | `ข่าว CryptoSlate ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว CryptoSlate ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว CryptoSlate` |
| 43 | CryptoNews | `43.1 ดูรายชื่อข่าว CryptoNews` | `43.4 ทำใบข่าว CryptoNews` | `ข่าว CryptoNews ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว CryptoNews ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว CryptoNews` |
| 44 | Siam Blockchain | `44.1 ดูรายชื่อข่าว Siam Blockchain` | `44.4 ทำใบข่าว Siam Blockchain` | `ข่าว Siam Blockchain ที่ส่งในรายการแล้ว` | `DEV · v2 · ข่าว Siam Blockchain ที่จองแล้ว` | `DEV · v2 · หัวข้อข่าว Siam Blockchain` |

ชื่อเว็บในตารางต้องตรงกับ `NAME` ในไฟล์ เพราะชื่อ Note ที่สคริปต์หาคือ `ข่าว <NAME> ที่ส่งในรายการแล้ว` (ถ้าไม่ตรง กล่องจะหยุดและบอกว่ายังไม่ได้แปะ Note)

### 4.3 ไฟล์ของแต่ละกล่อง

- **ใช้ได้ทันที:** Rex ประกอบไฟล์ครบทั้ง 50 ไฟล์แล้ว แยกโฟลเดอร์ตามกรุ๊ปและกล่อง ที่ `build-per-group/กรุ๊ป NN · เฝ้าคู่แข่ง <NAME>/NN.1 ดูรายชื่อข่าว <NAME>/scripts/ดูรายชื่อ <NAME>.py` และ `…/NN.4 ทำใบข่าว <NAME>/scripts/ทำใบข่าว <NAME>.py` (หัวข้อ 10) อัปโหลดไฟล์ละกล่องได้เลย
- **ถ้าจะประกอบเอง:** ใช้ `ดูรายชื่อ BBC.py` / `ทำใบข่าว BBC.py` ของกรุ๊ป 11 (ไฟล์ดูรายชื่อ sha256 `93f6a78d…` ตรงกับที่ใช้ทดสอบ)
  1. แทน `SLUG`, `NAME`, ชื่อ Note และคำนำหน้าชื่อไฟล์ที่เขียนไว้ตายตัว (`bbc-…`) ด้วยของเว็บนั้น
  2. แทนช่วง `# ---- ของเว็บนี้ ----` ด้วยค่าตั้งในหัวข้อ 6
     - ไฟล์ดูรายชื่อ: วางฟังก์ชันกลางที่เว็บนั้นใช้ (หัวข้อ 5.1) ไว้ในช่วงนี้ก่อนบรรทัด `items = …`
     - ไฟล์ทำใบข่าว: วาง `cls`, `NOISE_BASE`, `PROMO_BASE` (หัวข้อ 5.2) ไว้บนสุดของช่วงนี้
  3. ส่วนอื่นของแม่แบบไม่ต้องแก้ ได้แก่ header, เกณฑ์ MIN_LINES 3 / MIN_CHARS 400, การลงพักงาน, Note และหัวใบข่าว

### 4.4 ตรวจหลังสร้าง (เสนอ)

1. รันกล่อง NN.1 ของแต่ละกรุ๊ปครั้งเดียว ดูว่าได้รายการข่าว และ Note ถูกเขียนลิงก์ลงไป
2. ให้ NN.4 ทำใบข่าวสัก 2–3 ข่าว เปิดดูว่าไม่มีเมนู ปุ่มแชร์ หรือหัวข่าวอื่นปนในเนื้อข่าว
3. ดูเกตพักงาน NN.6: ข่าวสั้นหรือข่าวสมาชิกลงพักงานเป็นเรื่องปกติ แต่ถ้าเว็บไหนลงพักงานทุกข่าว แปลว่าหน้าเว็บเปลี่ยนแบบ ต้องแก้ ROOT ของเว็บนั้น
4. 25 กรุ๊ปใหม่เปิดเว็บพร้อมกันได้ถึง 25 เว็บต่อรอบ ถ้าเครื่อง worker หนัก ให้ต่อ Timer / กดรันทีละชุด

## 5. โค้ดกลางที่ใช้ร่วมกัน

### 5.1 ฟังก์ชันดูรายชื่อ (วางในไฟล์ `ดูรายชื่อ <NAME>.py`)

ทุกฟังก์ชันคืนค่ารูปแบบเดียวกับ `items()` ของแม่แบบ คือ `[{url, title, หมวด, day, เวลา}]` และใช้ `text()`, `when()`, `NOW` ที่แม่แบบมีอยู่แล้ว · `"ข้าม": True` = แม่แบบนับเป็น "ไม่ใช่ข่าวปกติ" แล้วไม่ใส่รายการ

```python
TITLE_SKIP = r""  # ค่าตั้งต้น: ไม่ข้ามหัวข่าวไหน (CryptoNews ตั้งค่าเอง ดูหัวข้อ 6)


def items_rss(page):
    """RSS 2.0 หรือ RDF (RSS 1.0 แบบ DW: แท็กมี namespace และเวลาอยู่ใน <dc:date>) · ไม่ใช่ฟีด = ValueError"""
    try:
        root = ET.fromstring(page.encode("utf-8"))
    except ET.ParseError as e:
        raise ValueError(f"ไม่ใช่ฟีด XML ที่อ่านได้ ({e})") from None
    local = lambda e: e.tag.rsplit("}", 1)[-1]  # noqa: E731
    out = []
    for it in (e for e in root.iter() if local(e) == "item"):
        f = {}
        for c in it:
            f.setdefault(local(c), c.text or "")  # ตัวแรกของแต่ละแท็ก: link, title, pubDate / dc:date
        link, title = f.get("link", "").strip(), text(f.get("title"))
        if not link.startswith("https://") or not title:
            continue
        d, t = when(f.get("pubDate") or f.get("date"))
        cats = [text(c.text) for c in it if local(c) in ("category", "subject") and text(c.text)]
        out.append({"url": link, "title": title, "หมวด": ", ".join(cats[:3]), "day": d, "เวลา": t,
                    "ข้าม": bool(TITLE_SKIP and re.search(TITLE_SKIP, title, re.I))})
    return out


def items_nextdata(page):
    """เว็บเครือเนชั่น (The Nation, ฐานเศรษฐกิจ, กรุงเทพธุรกิจ) ไม่มีฟีด แต่ในหน้ามี JSON __NEXT_DATA__ ที่บอกทุกข่าว
    เป็น {title, link, published_at, subCategory}"""
    hit = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    if not hit:
        raise ValueError("ไม่พบข้อมูล __NEXT_DATA__ ในหน้า หน้าเว็บอาจเปลี่ยนแบบ")
    base = re.match(r"https://[^/]+", next(iter(PAGES))).group(0)
    found, seen, out = [], set(), []

    def walk(x):
        if isinstance(x, dict):
            if isinstance(x.get("link"), str) and x.get("title") and x.get("published_at"):
                found.append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(json.loads(hit.group(1)))
    for x in found:
        url = base + x["link"] if x["link"].startswith("/") else x["link"]
        if url in seen:
            continue
        seen.add(url)
        d, t = when(x["published_at"])
        sub = x.get("subCategory") or {}
        out.append({"url": url, "title": text(x["title"]), "หมวด": (sub.get("th") if isinstance(sub, dict) else "") or "",
                    "day": d, "เวลา": t})
    return out


def items_morningstar(page):
    """ลิงก์ /news/<แหล่ง>/<YYYYMMDD…>/<slug> · วันที่อยู่ในลิงก์ ไม่มีเวลา · หัวข้อ = ข้อความลิงก์ที่ยาวที่สุดของข่าวเดียวกัน"""
    best = {}
    for h in re.finditer(r'<a\b[^>]*href="(/news/([a-z-]+)/(\d{4})(\d{2})(\d{2})[^/"]*/[^"#?]+)"[^>]*>(.*?)</a>', page, re.S):
        t = text(h.group(6))
        was = best.get(h.group(1), (None, ""))
        best[h.group(1)] = (date(*map(int, h.group(3, 4, 5))), t if len(t) > len(was[1]) else was[1])
    return [{"url": "https://www.morningstar.com" + p, "title": t, "หมวด": "", "day": d, "เวลา": ""} for p, (d, t) in best.items() if t]


def items_goldorg(page):
    """การ์ดบทความ <article class="m-blog-card"> · ลิงก์มีแค่ปีกับเดือน วันที่จึงคิดจาก "Posted N minutes/hours/days/weeks/months ago"
    (เอาหน่วยแรก เช่น "3 days 10 hours ago" = 3 วัน)"""
    out = []
    for card in re.findall(r'<article class="m-blog-card">(.*?)</article>', page, re.S):
        h = re.search(r'href="(/goldhub/gold-focus/\d{4}/\d{2}/[^"]+)"[^>]*class="m-blog-card__copy"[^>]*>\s*<h3[^>]*>(.*?)</h3>', card, re.S)
        if not h:
            continue
        ago = re.search(r"Posted\s+(\d+|an?|one)\s+(minute|hour|day|week|month)s?\b", card)
        day = None
        if ago:
            n = 1 if ago.group(1) in ("a", "an", "one") else int(ago.group(1))
            day = (NOW - (timedelta(days=30 * n) if ago.group(2) == "month" else timedelta(**{ago.group(2) + "s": n}))).date()
        out.append({"url": "https://www.gold.org" + h.group(1), "title": text(h.group(2)), "หมวด": "", "day": day, "เวลา": ""})
    return out
```

แม่แบบ import `json`, `date`, `timedelta`, `ET` ไว้แล้ว · `NOT_NEWS` ใช้ `re.search` กับลิงก์เต็ม เหมือนแม่แบบ

### 5.2 ส่วนต้นของช่วง "ของเว็บนี้" ในไฟล์ `ทำใบข่าว <NAME>.py`

```python
cls = lambda a, *names: set(names) <= set(a.get("class", "").split())  # noqa: E731  (มีทุกคำใน class ไหม)
NOISE_BASE = r"Sign up\b|Subscribe\b|Advertisement$|Copyright ©|©\s*\d{4}|Join our\b|Download the\b|Follow us\b|Read more:?$|Read also:?$|Join us\b|Top image credit:|Listen to .{0,60} on BBC Sounds|BBC InDepth is the home|Tips on stories\?|Join [\d,]+\+ readers|This story was originally featured on|Follow .{0,60} on X\b|Follow BBC\b|Get our .*newsletter"
PROMO_BASE = r"More on this topic$|Must Read$|Most Read from\b|Related:?$|Recommended reading|What to read next"
```

`NOISE_BASE` / `PROMO_BASE` คือค่า NOISE / PROMO ในไฟล์ `ทำใบข่าว BBC.py` ปัจจุบัน ซึ่งเป็นชุดที่ใช้ทดสอบ · แม่แบบเทียบ NOISE / PROMO / END ด้วย `re.match(…, re.I)` ทีละบรรทัด

## 6. ค่าตั้งรายเว็บ (ช่วง "ของเว็บนี้")

ทุกค่าด้านล่างผ่านการทดสอบด้วยสคริปต์แม่แบบจริงแล้ว (หัวข้อ 8) · ขนาดเนื้อข่าวเรียงตามข่าวล่าสุด 5 ข่าว

### 6.1 FXStreet  `slug: fxstreet`

- **ผลทดสอบ:** รายชื่อ 30 ข่าว (วันนี้/เมื่อวาน 30) · ทำใบข่าวได้ **4/5** · ขนาดเนื้อข่าว (ตัวอักษร): 2,632 · 2,434 · พัก · 4,938 · 642
- **ที่ลงพักงานตอนทดสอบ:** เปิดหน้าได้ แต่ได้เนื้อข่าวแค่ 1 บรรทัด 188 ตัวอักษร (ต้องอย่างน้อย 3 บรรทัด 400 ตัวอักษร)

ไฟล์ `ดูรายชื่อ FXStreet.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "fxstreet", "FXStreet"
PAGES = {"https://www.fxstreet.com/rss/news": "ข่าว"}
NOT_NEWS = r"/(?:videos?|webinars?|education|analysis)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว FXStreet.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "fxstreet", "FXStreet"
HOSTS = ["fxstreet.com"]
ROOT = lambda tag, a: a.get("id") == "post-content"  # noqa: E731
DROP = lambda tag, a: a.get("data-module") == "faq" or cls(a, "fxs-faq-module-content")  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Information on these pages contains forward-looking"
PROMO = PROMO_BASE
END = r"Author$"
```

### 6.2 investingLive  `slug: investinglive`

- **ผลทดสอบ:** รายชื่อ 25 ข่าว (วันนี้/เมื่อวาน 25) · ทำใบข่าวได้ **4/5** · ขนาดเนื้อข่าว (ตัวอักษร): 3,754 · 4,066 · พัก · 4,370 · 4,167
- **ที่ลงพักงานตอนทดสอบ:** เปิดหน้าได้ แต่ได้เนื้อข่าวแค่ 6 บรรทัด 351 ตัวอักษร (ต้องอย่างน้อย 3 บรรทัด 400 ตัวอักษร)

ไฟล์ `ดูรายชื่อ investingLive.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "investinglive", "investingLive"
PAGES = {"https://investinglive.com/feed/": "ข่าว"}
NOT_NEWS = r"/(?:education|directory|videos?|podcasts?)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว investingLive.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "investinglive", "investingLive"
HOSTS = ["investinglive.com"]
ROOT = lambda tag, a: a.get("data-ref") == "article-body"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"High risk warning:|Advisory warning:|Disclaimer:"
PROMO = PROMO_BASE
END = r""
```

### 6.3 Finance Magnates  `slug: financemagnates`

- **ผลทดสอบ:** รายชื่อ 13 ข่าว (วันนี้/เมื่อวาน 13) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 6,958 · 6,018 · 5,836 · 5,750 · 8,366

ไฟล์ `ดูรายชื่อ Finance Magnates.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "financemagnates", "Finance Magnates"
PAGES = {"https://www.financemagnates.com/feed/": "ข่าว"}
NOT_NEWS = r"/(?:thought-leadership|videos?|podcasts?|events?)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Finance Magnates.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "financemagnates", "Finance Magnates"
HOSTS = ["financemagnates.com"]
ROOT = lambda tag, a: tag == "article" and cls(a, "html-content__article-styles")  # noqa: E731
DROP = lambda tag, a: cls(a, "highlighted-links-inside-article")  # noqa: E731
NOISE = NOISE_BASE
PROMO = PROMO_BASE
END = r""
```

### 6.4 Mining.com  `slug: mining`

- **ผลทดสอบ:** รายชื่อ 36 ข่าว (วันนี้/เมื่อวาน 17) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,041 · 3,074 · 4,607 · 2,985 · 2,494

ไฟล์ `ดูรายชื่อ Mining.com.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "mining", "Mining.com"
PAGES = {"https://www.mining.com/feed/": "ข่าว"}
NOT_NEWS = r"/(?:videos?|podcasts?|web-stories|press-releases?)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Mining.com.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "mining", "Mining.com"
HOSTS = ["mining.com"]
ROOT = lambda tag, a: tag == "section" and cls(a, "the-content")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"\(Read more:|Read more:"
PROMO = PROMO_BASE
END = r""
```

### 6.5 OilPrice.com  `slug: oilprice`

- **ผลทดสอบ:** รายชื่อ 15 ข่าว (วันนี้/เมื่อวาน 15) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,753 · 3,813 · 7,271 · 3,954 · 4,838

ไฟล์ `ดูรายชื่อ OilPrice.com.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "oilprice", "OilPrice.com"
PAGES = {"https://oilprice.com/rss/main": "ข่าว"}
NOT_NEWS = r"/(?:videos?|podcasts?)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว OilPrice.com.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "oilprice", "OilPrice.com"
HOSTS = ["oilprice.com"]
ROOT = lambda tag, a: a.get("id") == "article-content"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE
PROMO = PROMO_BASE
END = r"More Top Reads From Oilprice|Back to homepage$|Previous Post$"
```

### 6.6 Rigzone  `slug: rigzone`

- **ผลทดสอบ:** รายชื่อ 20 ข่าว (วันนี้/เมื่อวาน 13) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 2,809 · 6,071 · 1,910 · 3,313 · 2,117

ไฟล์ `ดูรายชื่อ Rigzone.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "rigzone", "Rigzone"
PAGES = {"https://www.rigzone.com/news/rss/rigzone_latest.aspx": "ข่าว"}
NOT_NEWS = r"/(?:videos?|jobs|training)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Rigzone.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "rigzone", "Rigzone"
HOSTS = ["rigzone.com"]
ROOT = lambda tag, a: a.get("id") == "divArticleTextForDesktop"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"To contact the author, email"
PROMO = PROMO_BASE
END = r"WHAT DO YOU THINK\?"
```

### 6.7 Gold.org  `slug: goldorg`

- **ผลทดสอบ:** รายชื่อ 20 ข่าว (วันนี้/เมื่อวาน 1) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 6,487 · 6,517 · 1,318 · 672 · 1,391

ไฟล์ `ดูรายชื่อ Gold.org.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "goldorg", "Gold.org"
PAGES = {"https://www.gold.org/goldhub/gold-focus": "Gold Focus"}
NOT_NEWS = r"^$"
items = items_goldorg  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Gold.org.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "goldorg", "Gold.org"
HOSTS = ["gold.org"]
ROOT = lambda tag, a: cls(a, "wgc-text")  # noqa: E731
DROP = lambda tag, a: cls(a, "small-text") or tag == "wgc-accordion-row"  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"The LBMA Gold Price is used by"
PROMO = PROMO_BASE
END = r"©\s*\d{4} World Gold Council"
```

### 6.8 Business Standard  `slug: businessstandard`

- **ผลทดสอบ:** รายชื่อ 35 ข่าว (วันนี้/เมื่อวาน 31) · ทำใบข่าวได้ **4/5** · ขนาดเนื้อข่าว (ตัวอักษร): พัก · 1,725 · 2,288 · 2,691 · 4,726
- **ที่ลงพักงานตอนทดสอบ:** เปิดหน้าได้ แต่ได้เนื้อข่าวแค่ 1 บรรทัด 2588 ตัวอักษร (ต้องอย่างน้อย 3 บรรทัด 400 ตัวอักษร)

ไฟล์ `ดูรายชื่อ Business Standard.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "businessstandard", "Business Standard"
PAGES = {"https://www.business-standard.com/rss/markets-106.rss": "ตลาด"}
NOT_NEWS = r"/(?:content/press-releases[^/]*|video-gallery|podcast|web-stories)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Business Standard.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "businessstandard", "Business Standard"
HOSTS = ["business-standard.com"]
ROOT = lambda tag, a: a.get("id") == "parent_top_div"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Also Read$"
PROMO = PROMO_BASE
END = r"More From This Section$|Topics\s*:|First Published:"
```

### 6.9 LiveMint  `slug: livemint`

- **ผลทดสอบ:** รายชื่อ 35 ข่าว (วันนี้/เมื่อวาน 35) · ทำใบข่าวได้ **3/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,396 · 5,764 · 2,539 · พัก · พัก
- **ที่ลงพักงานตอนทดสอบ:** ข่าวสำหรับสมาชิก (หน้าข่าวบอก isAccessibleForFree = false) · คัดเนื้อข่าวเต็มไม่ได้

ไฟล์ `ดูรายชื่อ LiveMint.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "livemint", "LiveMint"
PAGES = {"https://www.livemint.com/rss/markets": "ตลาด"}
NOT_NEWS = r"/(?:videos?|photos?|podcasts?|web-stories)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว LiveMint.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "livemint", "LiveMint"
HOSTS = ["livemint.com"]
ROOT = lambda tag, a: cls(a, "storyContent")  # noqa: E731
DROP = lambda tag, a: cls(a, "alsoRead")  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Disclaimer:|Catch all the\b|Download The Mint News App|This article was generated from an automated news agency feed"
PROMO = PROMO_BASE
END = r""
```

### 6.10 Morningstar  `slug: morningstar`

- **ผลทดสอบ:** รายชื่อ 100 ข่าว (วันนี้/เมื่อวาน 100) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 6,990 · 2,051 · 3,589 · 2,051 · 6,861

ไฟล์ `ดูรายชื่อ Morningstar.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "morningstar", "Morningstar"
PAGES = {"https://www.morningstar.com/news/marketwatch": "MarketWatch", "https://www.morningstar.com/news/dow-jones": "Dow Jones"}
NOT_NEWS = r"/news/(?:pr-newswire|business-wire|globe-newswire|accesswire)/"
items = items_morningstar  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Morningstar.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "morningstar", "Morningstar"
HOSTS = ["morningstar.com"]
ROOT = lambda tag, a: cls(a, "mdc-article-body")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"This content was created by MarketWatch|-Write to\b|\(END\) Dow Jones Newswires|Copyright \(c\) \d{4} Dow Jones|\d{2}-\d{2}-\d{2} \d{4}ET$"
PROMO = PROMO_BASE
END = r""
```

### 6.11 Kiplinger  `slug: kiplinger`

- **ผลทดสอบ:** รายชื่อ 50 ข่าว (วันนี้/เมื่อวาน 13) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 2,620 · 5,200 · 7,071 · 5,309 · 5,194

ไฟล์ `ดูรายชื่อ Kiplinger.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "kiplinger", "Kiplinger"
PAGES = {"https://www.kiplinger.com/feeds.xml": "ข่าว"}
NOT_NEWS = r"/(?:videos?|podcasts?)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Kiplinger.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "kiplinger", "Kiplinger"
HOSTS = ["kiplinger.com"]
ROOT = lambda tag, a: a.get("id") == "article-body"  # noqa: E731
DROP = lambda tag, a: cls(a, "newsletter-form") or cls(a, "hawk-nest") or tag == "aside"  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Profit and prosper with the best of|Sign up for Kiplinger|(?:Facebook|X|Newsletter|Share this article|Print|Join the conversation|Email|LinkedIn|Flipboard)$|Track all markets on TradingView|Add us as a preferred source on Google"
PROMO = PROMO_BASE + r"|" + r"Related Content$"
END = r"TOPICS$"
```

### 6.12 The Nation TH  `slug: nation`

- **ผลทดสอบ:** รายชื่อ 24 ข่าว (วันนี้/เมื่อวาน 12 · ข้ามลิงก์นอก /business/ 3) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 3,224 · 3,056 · 7,644 · 8,516 · 2,615

ไฟล์ `ดูรายชื่อ The Nation TH.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "nation", "The Nation TH"
PAGES = {"https://www.nationthailand.com/business": "Business"}
NOT_NEWS = r"^https://www\.nationthailand\.com/(?!business/)"  # เก็บเฉพาะลิงก์ /business/ (หน้านี้มีข่าวหมวดอื่นปน)
items = items_nextdata  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว The Nation TH.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "nation", "The Nation TH"
HOSTS = ["nationthailand.com"]
ROOT = lambda tag, a: cls(a, "detail")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"The Nation Editorial Team$"
PROMO = PROMO_BASE
END = r"(?:• )?TAGS$"
```

### 6.13 ฐานเศรษฐกิจ  `slug: thansettakij`

- **ผลทดสอบ:** รายชื่อ 24 ข่าว (วันนี้/เมื่อวาน 10) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 3,918 · 3,821 · 3,039 · 1,825 · 1,785

ไฟล์ `ดูรายชื่อ ฐานเศรษฐกิจ.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "thansettakij", "ฐานเศรษฐกิจ"
PAGES = {"https://www.thansettakij.com/finance": "การเงิน"}
NOT_NEWS = r"^https://www\.thansettakij\.com/(?!finance/)"
items = items_nextdata  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว ฐานเศรษฐกิจ.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "thansettakij", "ฐานเศรษฐกิจ"
HOSTS = ["thansettakij.com"]
ROOT = lambda tag, a: a.get("id") == "paragraph"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"ติดตามฐานเศรษฐกิจได้ที่|อ่านข่าวที่เกี่ยวข้อง"
PROMO = PROMO_BASE
END = r"(?:• )?แท็กที่เกี่ยวข้อง$"
```

### 6.14 กรุงเทพธุรกิจ  `slug: bangkokbiznews`

- **ผลทดสอบ:** รายชื่อ 24 ข่าว (วันนี้/เมื่อวาน 21) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 3,348 · 9,279 · 4,002 · 4,640 · 2,285

ไฟล์ `ดูรายชื่อ กรุงเทพธุรกิจ.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "bangkokbiznews", "กรุงเทพธุรกิจ"
PAGES = {"https://www.bangkokbiznews.com/finance": "การเงิน"}
NOT_NEWS = r"^https://www\.bangkokbiznews\.com/(?!finance/)"
items = items_nextdata  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว กรุงเทพธุรกิจ.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "bangkokbiznews", "กรุงเทพธุรกิจ"
HOSTS = ["bangkokbiznews.com"]
ROOT = lambda tag, a: a.get("id") == "paragraph"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"อ่านข่าวที่เกี่ยวข้อง|ข่าวที่เกี่ยวข้อง"
PROMO = PROMO_BASE
END = r"(?:• )?แท็กที่เกี่ยวข้อง$"
```

### 6.15 DW  `slug: dw`

- **ผลทดสอบ:** รายชื่อ 20 ข่าว (วันนี้/เมื่อวาน 3) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 6,531 · 2,533 · 5,695 · 6,395 · 5,835

ไฟล์ `ดูรายชื่อ DW.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "dw", "DW"
PAGES = {"https://rss.dw.com/rdf/rss-en-bus": "ธุรกิจ"}
NOT_NEWS = r"/(?:video|audio|live|g)-\d+"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว DW.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "dw", "DW"
HOSTS = ["dw.com"]
ROOT = lambda tag, a: cls(a, "rich-text")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"To view this video please enable JavaScript"
PROMO = PROMO_BASE
END = r""
```

### 6.16 Euronews  `slug: euronews`

- **ผลทดสอบ:** รายชื่อ 50 ข่าว (วันนี้/เมื่อวาน 11) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 5,148 · 1,709 · 3,757 · 2,332 · 2,173

ไฟล์ `ดูรายชื่อ Euronews.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "euronews", "Euronews"
PAGES = {"https://www.euronews.com/rss?level=vertical&name=business": "ธุรกิจ"}
NOT_NEWS = r"/(?:video|live)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Euronews.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "euronews", "Euronews"
HOSTS = ["euronews.com"]
ROOT = lambda tag, a: cls(a, "c-article-content")  # noqa: E731
DROP = lambda tag, a: cls(a, "c-widget-related__list") or cls(a, "c-widget-related")  # noqa: E731
NOISE = NOISE_BASE
PROMO = PROMO_BASE
END = r""
```

### 6.17 Fox Business  `slug: foxbusiness`

- **ผลทดสอบ:** รายชื่อ 25 ข่าว (วันนี้/เมื่อวาน 1) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 2,740 · 2,840 · 4,031 · 2,679 · 2,151

ไฟล์ `ดูรายชื่อ Fox Business.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "foxbusiness", "Fox Business"
PAGES = {"https://moxie.foxbusiness.com/google-publisher/markets.xml": "ตลาด"}
NOT_NEWS = r"/(?:video|media|category)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Fox Business.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "foxbusiness", "Fox Business"
HOSTS = ["foxbusiness.com"]
ROOT = lambda tag, a: cls(a, "article-body")  # noqa: E731
DROP = lambda tag, a: cls(a, "caption") or cls(a, "info")  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"close$|video$|(?-i:[^a-z]*[A-Z]{3}[^a-z]*$)"
PROMO = PROMO_BASE
END = r""
```

### 6.18 Al Jazeera  `slug: aljazeera`

- **ผลทดสอบ:** รายชื่อ 16 ข่าว (วันนี้/เมื่อวาน 16) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,868 · 3,560 · 4,014 · 2,587 · 2,391

ไฟล์ `ดูรายชื่อ Al Jazeera.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "aljazeera", "Al Jazeera"
PAGES = {"https://www.aljazeera.com/xml/rss/all.xml": "ข่าว"}
NOT_NEWS = r"/(?:video|liveblog|podcasts?|gallery|program)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Al Jazeera.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "aljazeera", "Al Jazeera"
HOSTS = ["aljazeera.com"]
ROOT = lambda tag, a: cls(a, "wysiwyg", "wysiwyg--all-content")  # noqa: E731
DROP = lambda tag, a: tag == "section" and cls(a, "more-on")  # noqa: E731
NOISE = NOISE_BASE
PROMO = PROMO_BASE
END = r""
```

### 6.19 Cointelegraph  `slug: cointelegraph`

- **ผลทดสอบ:** รายชื่อ 29 ข่าว (วันนี้/เมื่อวาน 25) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 1,718 · 2,201 · 4,340 · 2,031 · 1,940

ไฟล์ `ดูรายชื่อ Cointelegraph.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cointelegraph", "Cointelegraph"
PAGES = {"https://cointelegraph.com/rss": "ข่าว"}
NOT_NEWS = r"/(?:magazine|videos?|podcasts?|learn|explained|press-releases|sponsored)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Cointelegraph.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cointelegraph", "Cointelegraph"
HOSTS = ["cointelegraph.com"]
ROOT = lambda tag, a: cls(a, "ct-prose")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"(?:Magazine|Related):|Cointelegraph is committed to independent"
PROMO = PROMO_BASE
END = r""
```

### 6.20 Decrypt  `slug: decrypt`

- **ผลทดสอบ:** รายชื่อ 35 ข่าว (วันนี้/เมื่อวาน 15) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,732 · 3,370 · 3,735 · 4,095 · 3,794

ไฟล์ `ดูรายชื่อ Decrypt.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "decrypt", "Decrypt"
PAGES = {"https://decrypt.co/feed": "ข่าว"}
NOT_NEWS = r"/(?:resources|videos?|learn|university|price)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Decrypt.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "decrypt", "Decrypt"
HOSTS = ["decrypt.co"]
ROOT = lambda tag, a: cls(a, "post-content")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"You can now act on the news you read|Markets via Jupiter|Add Decrypt as your preferred source|Add on Google$"
PROMO = PROMO_BASE
END = r"Disclaimer$"
```

### 6.21 Bitcoin Magazine  `slug: bitcoinmagazine`

- **ผลทดสอบ:** รายชื่อ 7 ข่าว (วันนี้/เมื่อวาน 7) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,793 · 4,733 · 4,969 · 5,142 · 5,402

ไฟล์ `ดูรายชื่อ Bitcoin Magazine.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "bitcoinmagazine", "Bitcoin Magazine"
PAGES = {"https://bitcoinmagazine.com/feed": "ข่าว"}
NOT_NEWS = r"/(?:videos?|podcasts?|sponsored|press-releases?|resources)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Bitcoin Magazine.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "bitcoinmagazine", "Bitcoin Magazine"
HOSTS = ["bitcoinmagazine.com"]
ROOT = lambda tag, a: cls(a, "tdb_single_content")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Disclosure: Nakamoto Inc"
PROMO = PROMO_BASE
END = r""
```

### 6.22 The Block  `slug: theblock`

- **ผลทดสอบ:** รายชื่อ 20 ข่าว (วันนี้/เมื่อวาน 20) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 3,307 · 1,749 · 1,203 · 2,798 · 7,963

ไฟล์ `ดูรายชื่อ The Block.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "theblock", "The Block"
PAGES = {"https://www.theblock.co/rss.xml": "ข่าว"}
NOT_NEWS = r"/(?:post|data|research|learn|sponsored)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว The Block.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "theblock", "The Block"
HOSTS = ["theblock.co"]
ROOT = lambda tag, a: a.get("id") == "articleContent"  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Disclaimer:|© \d{4} The Block"
PROMO = PROMO_BASE
END = r""
```

### 6.23 CryptoSlate  `slug: cryptoslate`

- **ผลทดสอบ:** รายชื่อ 10 ข่าว (วันนี้/เมื่อวาน 10) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,099 · 5,276 · 5,870 · 5,147 · 4,929

ไฟล์ `ดูรายชื่อ CryptoSlate.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cryptoslate", "CryptoSlate"
PAGES = {"https://cryptoslate.com/feed/": "ข่าว"}
NOT_NEWS = r"/(?:press-releases|sponsored|coins|people|companies)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว CryptoSlate.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cryptoslate", "CryptoSlate"
HOSTS = ["cryptoslate.com"]
ROOT = lambda tag, a: cls(a, "post-box__content-flow")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Mentioned in this article|Disclaimer:"
PROMO = PROMO_BASE
END = r""
```

### 6.24 CryptoNews  `slug: cryptonews`

- **ผลทดสอบ:** รายชื่อ 13 ข่าว (วันนี้/เมื่อวาน 4) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 4,307 · 4,159 · 4,578 · 4,397 · 5,116

ไฟล์ `ดูรายชื่อ CryptoNews.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cryptonews", "CryptoNews"
PAGES = {"https://cryptonews.com/news/feed/": "ข่าว"}
NOT_NEWS = r"/(?:press-releases|sponsored|price-predictions?|cryptocurrency)/"
TITLE_SKIP = r"\bAI Predicts\b|\bPredicts a Monster\b"  # หัวข่าวแบบนี้ไม่ใส่รายการ (นับเป็น "ไม่ใช่ข่าวปกติ")
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว CryptoNews.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "cryptonews", "CryptoNews"
HOSTS = ["cryptonews.com"]
ROOT = lambda tag, a: cls(a, "article-single__content")  # noqa: E731
DROP = lambda tag, a: tag == "h1" or any(c.startswith(("single-post-new__author", "share-page", "author-mini", "dslot")) for c in a.get("class", "").split())  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"Related:|Disclaimer:|Last updated:$|(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4}$"
PROMO = PROMO_BASE
END = r"Follow us on Google News"
```

### 6.25 Siam Blockchain  `slug: siamblockchain`

- **ผลทดสอบ:** รายชื่อ 10 ข่าว (วันนี้/เมื่อวาน 10) · ทำใบข่าวได้ **5/5** · ขนาดเนื้อข่าว (ตัวอักษร): 7,272 · 2,895 · 2,387 · 3,266 · 3,234

ไฟล์ `ดูรายชื่อ Siam Blockchain.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "siamblockchain", "Siam Blockchain"
PAGES = {"https://siamblockchain.com/feed/": "ข่าว"}
NOT_NEWS = r"/(?:pr|sponsored|price)/"
items = items_rss  # ฟังก์ชันกลาง หัวข้อ 5.1
```

ไฟล์ `ทำใบข่าว Siam Blockchain.py` — ช่วง "ของเว็บนี้":

```python
SLUG, NAME = "siamblockchain", "Siam Blockchain"
HOSTS = ["siamblockchain.com"]
ROOT = lambda tag, a: cls(a, "thecontent")  # noqa: E731
DROP = lambda tag, a: False  # noqa: E731
NOISE = NOISE_BASE + r"|" + r"ราคา Bitcoin \(BTC\) วันนี้|ราคา .{1,40} วันนี้ →|ภาพจาก AI$|อ่านข่าวเพิ่มเติม|ติดตามข่าวสาร"
PROMO = PROMO_BASE
END = r""
```

## 7. ความเสี่ยงและข้อควรระวัง

| # | เรื่อง | รายละเอียด | ข้อเสนอ |
|---|---|---|---|
| 1 | **Morningstar โดนตรวจบอท** | รอบแรกวันนี้เปิดได้ (100 ข่าว ใบข่าว 5/5) · รอบที่ 3 ของวันเดียวกัน หน้ารวมข่าวตอบรหัส 202 เป็นหน้าตรวจของ AWS WAF ไม่มีรายชื่อข่าว · รายงาน 27 พ.ย. ก็เจอ 202 ในรอบที่ 3 เหมือนกัน | สร้างกรุ๊ป 29 ไว้ แต่ยังไม่ต่อ Timer หรือรันไม่ถี่ · ถ้าโดน 202 สคริปต์จะได้ 0 ข่าวแล้วลงพักงานตามแม่แบบเอง ไม่ต้องหาทางเลี่ยง |
| 2 | ข่าวสมาชิก LiveMint | ข่าว Mint Premium บอก `isAccessibleForFree = false` แม่แบบลงพักงานให้เอง (2 จาก 5 ตอนทดสอบ) | ไม่ต้องทำอะไร |
| 3 | ข่าวบรรทัดเดียว | FXStreet และ investingLive ลงข่าวสั้น เช่น ค่ากลาง PBOC ทุกเช้า ซึ่งต่ำกว่าเกณฑ์ 3 บรรทัด / 400 ตัวอักษร จึงลงพักงาน | เป็นไปตามกติกาเดิม |
| 4 | Business Standard บางข่าว | เนื้อข่าวคั่นด้วย `<br>` ไม่ใช่ย่อหน้า แม่แบบจึงได้ 1 บรรทัดยาว (เช่น 2,588 ตัวอักษร) แล้วลงพักงาน | ยอมรับได้ (1 จาก 5) หรือถ้าอยากได้ข่าวพวกนี้ ต้องให้แม่แบบตัดบรรทัดที่ `<br>` เฉพาะเว็บนี้ |
| 5 | Gold.org | บทวิเคราะห์ ออกไม่กี่ชิ้นต่อสัปดาห์ (ทดสอบได้ 1 ชิ้นในวันนี้/เมื่อวาน) · มีพอดแคสต์ "Unearthed" ปน ได้เนื้อหาสั้น (672 ตัวอักษร) แต่ผ่านเกณฑ์ | ถ้าไม่อยากได้พอดแคสต์ ให้เติม `NOT_NEWS` ด้วยคำในลิงก์ของพอดแคสต์ |
| 6 | Fox Business | ฟีด markets ออกน้อย (1 ข่าวในวันนี้/เมื่อวาน) | ยังไม่ได้ทดสอบฟีดอื่นของ Fox |
| 7 | Al Jazeera ทุกหมวด | ข่าวส่วนใหญ่เป็นข่าวการเมืองและสงคราม คุณBig เลือกเอง | กล่อง 4.1 คัดต่อ |
| 8 | CryptoNews | ข้ามหัวข่าวแนว "AI Predicts…" ด้วย `TITLE_SKIP` (ข้าม 7 ข่าวตอนทดสอบ) · หน้าข่าวจริงมีหัว ผู้เขียน และปุ่มแชร์อยู่ในกล่องเดียวกับเนื้อข่าว จึงต้องใช้ DROP + END ตามหัวข้อ 6.24 | ถ้าเว็บเปลี่ยนแบบ ให้ดูส่วนนี้ก่อน |
| 9 | Siam Blockchain | หลายข่าวแปลจาก Cointelegraph | กล่อง 4.1ค ตัดเรื่องซ้ำอยู่แล้ว |
| 10 | The Nation / ฐานเศรษฐกิจ / กรุงเทพธุรกิจ | อ่านรายชื่อจาก JSON ในหน้า ถ้าเว็บเปลี่ยนโครงหน้า สคริปต์จะบอก "ไม่พบข้อมูล __NEXT_DATA__" แล้วลงพักงาน | ไม่ต้องทำอะไร |
| 11 | พารามิเตอร์ท้ายลิงก์ | ลิงก์จากฟีดของ Rigzone (`?rss=true`), DW (`?maca=…`) และ Al Jazeera (`?traffic_source=rss`) มีพารามิเตอร์ติดตามที่ `TRACKING` ของแม่แบบยังไม่ตัด · ทดสอบแล้วทำใบข่าวได้ปกติ แต่ลิงก์ในใบข่าวจะมีส่วนนี้ติดไป | ถ้าอยากให้ลิงก์สะอาด เติม `rss`, `maca`, `traffic_source` ใน `TRACKING` ของ 3 เว็บนี้ (กล่อง 6.1 ของคุณBig ตัดแบบนี้อยู่) |
| 12 | Header ของโปรแกรม | ใช้ HEADERS แบบเดียวกับแม่แบบเดิม (User-Agent ของ Chrome) และเปิดหน้าละครั้ง ไม่ลองซ้ำ · ไม่มีการกด CAPTCHA ไม่ล็อกอิน และไม่หาทางเลี่ยงระบบกันบอท | คงไว้แบบเดิม |

## 8. วิธีทดสอบและข้อจำกัด

**วิธีทดสอบ (18 ธ.ค. 2569 เครื่องเดียว IP เดียว)**

1. **คัดรอบแรก:** ทดสอบ 56 เว็บ ด้วยการเปิดฟีดหรือหน้ารวมข่าว แล้วเปิด 2 ข่าวล่าสุด เหลือ 26 เว็บ (คุณBig ตัด ABC Australia ออก เหลือ 25)
2. **ทดสอบกับแม่แบบจริง:**
   - ดึงสคริปต์แม่แบบจาก ANVIL Dev วันนี้ (ไฟล์ดูรายชื่อตรงกับกล่อง 11.1 ทุกไบต์)
   - โหลดสคริปต์ `ดูรายชื่อ BBC.py` / `ทำใบข่าว BBC.py` ตามเดิม แล้วแทนเฉพาะค่าในช่วง "ของเว็บนี้"
   - เรียก `fetch` / `items` / `clean_url` และ `read` / `body_lines` ของแม่แบบตรง ๆ (ขั้นนี้ยังไม่ได้รัน `main()`)
   - ลองเว็บละ 5 ข่าวล่าสุด แล้วเปิดดูต้นและท้ายเนื้อข่าวทุกใบ
   - แก้ค่าตั้ง 2 รอบ เพื่อตัดปุ่มแชร์ แท็ก ประวัติผู้เขียน และข้อความท้ายข่าว
   - รอบสุดท้ายผ่าน 120 จาก 125 ข่าว
3. ผลของ Morningstar มาจากรอบแรก เพราะรอบสุดท้ายโดน WAF (หัวข้อ 7 ข้อ 1)
4. **ตรวจไฟล์รายกรุ๊ปแบบครบขั้นตอน:**
   - ประกอบไฟล์ 50 ไฟล์จากโค้ดในรายงานนี้โดยตรง (หัวข้อ 5 และ 6) ลงแม่แบบของกรุ๊ป 11 แยกโฟลเดอร์ตามกรุ๊ป 20–44
   - แต่ละกรุ๊ปรัน `main()` ของจริงในโฟลเดอร์จำลองบนเครื่อง มี Note จำลอง: กล่อง NN.1 → ส่งข่าวแรกเข้า NN.4 → รัน NN.1 ซ้ำ
   - ผล 24 กรุ๊ป (ไม่ได้ลอง Morningstar): ทุกกรุ๊ปได้รายการข่าว และ Note จดลิงก์ครบ · ทำใบข่าวได้ 24/24 · รอบสองลงพักงาน "ไม่มีข่าวใหม่" ครบ 24 กรุ๊ป ตามกติกาเดิม

**ข้อจำกัด**

- ทดสอบวันเดียว เว็บเปลี่ยนแบบหรือระบบกันบอทได้ทุกเมื่อ
- ยังไม่ได้รันบน ANVIL จริง: การรันครบขั้นตอนทำในโฟลเดอร์จำลองบนเครื่อง ไม่ได้ผ่าน worker, Note จริง และเกตจองคิว/เช็กซ้ำ
- Morningstar (กรุ๊ป 29) สร้างไฟล์แล้วแต่ไม่ได้ลองแบบครบขั้นตอน เพราะเว็บเริ่มตอบเป็นหน้าตรวจบอท
- 5 ข่าวต่อเว็บอาจยังไม่เจอหน้าข่าวทุกแบบของเว็บนั้น เช่น หน้ารายงานสด หน้ารวมภาพ หรือหน้าที่มีตาราง

**ความมั่นใจ:** 85% ว่า 24 เว็บทำงานได้ตามตารางเมื่อรันบน ANVIL · 50% สำหรับ Morningstar

## 9. เว็บที่ไม่เสนอ (31 เว็บ)

| เหตุ | เว็บ |
|---|---|
| คุณBig ตัดออก | ABC Australia (ข่าวท้องถิ่นเป็นส่วนใหญ่) |
| ติดสมาชิก | Fortune, Business Insider, SCMP, Nikkei Asia, Globe and Mail, Bangkok Post |
| โดนบล็อก (403) | Forbes, Axios, France 24, Benzinga, Japan Times, BeInCrypto, Seeking Alpha, AP News, BabyPips, CME Group |
| ฟีดเก่าหรือว่าง | Moneycontrol (ฟีดค้างปี 2024), DailyFX/IG (ข่าวล่าสุดเดือน พ.ย.), ข่าวหุ้น (ฟีดว่าง), ประชาชาติธุรกิจ (ฟีดค้างที่ 14 ธ.ค.) |
| คัดเนื้อไม่ได้หรือเนื้อสั้น | Economic Times (เนื้อข่าวเป็นก้อนเดียวใน JSON-LD), CNN Business, AFR, Infoquest (ข่าวสั้น), FXEmpire, ทันหุ้น, Zacks, Financial Post, Motley Fool (หน้ารวมได้บทความเก่า) |

เว็บที่ใช้ไม่ได้ตั้งแต่รายงาน 27 พ.ย. ไม่ได้ทดสอบซ้ำ ได้แก่ Reuters, Bloomberg, MarketWatch, WSJ, Barron's, FT, The Economist, NY Times, Washington Post, TheStreet, Investopedia, Blockworks, MarketScreener, Nasdaq.com, Finviz, Forex Factory และ Trading Economics

## 10. ไฟล์ประกอบ (ในเครื่องคุณBig)

โฟลเดอร์ `Agent_rex/work/w1dev-more-web-1218/`
- `tool/sites.py`: ค่าตั้ง 25 เว็บชุดเดียวกับหัวข้อ 6
- `tool/list_items.py`: ฟังก์ชันดูรายชื่อ (หัวข้อ 5.1)
- `tool/check.py`: ตัวทดสอบที่รันค่าตั้งผ่านสคริปต์แม่แบบ
- `check3/`: ผลรอบสุดท้าย มีเนื้อข่าวที่คัดได้ทุกใบ (`<slug>-<n>.txt`) และ `check.json`
- `check1/`: ผลรอบแรก รวมผลของ Morningstar
- `pull-10.1/`, `pull-10.4/`: สำเนาสคริปต์ที่ดึงจาก ANVIL Dev 18 ธ.ค. ใช้เป็นแม่แบบ (ไฟล์ BBC ชุดเดียวกับกรุ๊ป 11)
- `RESULT.md`, `run1/`: ผลคัดรอบแรก 56 เว็บ
- **`build-per-group/`: ไฟล์พร้อมอัปโหลด 25 กรุ๊ป** แยกโฟลเดอร์ `กรุ๊ป NN · เฝ้าคู่แข่ง <NAME>/NN.1 …/scripts/` และ `NN.4 …/scripts/`
- `tool/build_groups.py`, `e2e-groups/`: ตัวประกอบไฟล์และทดสอบรายกรุ๊ป กับผลของแต่ละกรุ๊ป (รายการข่าว ใบข่าว และพักงานรอบสอง)
