Matrix :
`Ethereum Pectra กับเกณฑ์ยอด stake และการถอน × ผู้ถือ ETH ที่รัน validator บน Ethereum mainnet เอง`

ที่มาของคู่ :

- แนวข่าวเทคโนโลยีคริปโตและเงื่อนไขการใช้เครือข่าย · Ethereum mainnet ทั้งชั้น execution และ consensus · สินทรัพย์ ETH
- คำถามข่าว หลัง Pectra ผู้รัน validator เองยังต้องมี ETH อย่างน้อยเท่าใด แต่ละ withdrawal credential เปลี่ยนสิทธิเริ่มถอนอย่างไร และการใช้ช่องทางใหม่มีต้นทุนใด?
- ข่าวตั้งต้น 7 พ.ค. 2025 เวลา 06:06 EDT (10:06 UTC) รายงานการเปิดใช้ Pectra ที่ epoch 364032 [The Block](https://www.theblock.co/news/ecosystems/2025-05-07-ethereum-pectra-upgrade-353407)
- ขอบเขตการเทียบ เงื่อนไขก่อนและ ณ การเปิดใช้ Pectra บน mainnet และบล็อก execution ที่ติดกับจุดเปิดใช้ด้านละหนึ่งบล็อก

เช็กลิสต์ข้อมูล :

สถานะ ✅ ยืนยันแล้วตามขอบเขตที่ระบุ · ⚠ ยืนยันได้บางส่วน · ❌ ยังขาด

- ✅ `ขั้นต่ำ` ฝั่ง X — ประกาศและหมายเลขสเปก วันเวลาเปิดใช้ UTC สถานะเปิดใช้จริง เครือข่าย epoch, slot และ block · [X1 ประกาศและบันทึก Ethereum](#x1)
- ✅ `ขั้นต่ำ` ฝั่ง Y — เงินขั้นต่ำเริ่ม validator นิยาม effective balance เพดานเดิม–ใหม่ตาม credential และเงื่อนไขเลือกใช้ · [Y1 EIP-7251 และ Staking Launchpad](#y1)
- ✅ `ขั้นต่ำ` ฝั่ง Y — ผู้มีสิทธิเริ่ม exit และขอถอนบางส่วน กลไกคิว ค่าขอถอนตามโปรโตคอลและ gas ตลอดจนข้อยกเว้นของการจ่ายแบบอัตโนมัติ · [Y2 EIP-7002 และ Staking Launchpad](#y2)
- ✅ `เสริม` ฝั่ง X — บันทึก execution block ก่อน จุดเปิดใช้ และหลังเปิดใช้ตาม RPC ของ mainnet · [X2 ข้อมูลบล็อก](#x2)
- ⚠ `เสริม` ฝั่ง Y — ยืนยันได้บางส่วนจากค่าคำขอและ gas จริงของธุรกรรมหนึ่งรายการในวันเปิดใช้ ยืนยันการส่งถึง consensus ได้ ส่วนตัวตนผู้รัน validator เองและเวลารับเงินถอนยังขาด · [Y3 ธุรกรรมและใบเสร็จบนเชน](#y3)
- ❌ `เสริม` ฝั่ง Y — รายได้ staking ก่อน–หลังของผู้รันเองที่ปรับด้วยยอด stake และช่วงเวลาเดียวกัน · [ช่องว่างหลักฐาน](#gaps)

ข้อมูลดิบ :

<a id="x1"></a>
### X1 · Ethereum Foundation และ Ethereum.org — กำหนดและบันทึกการเปิดใช้

- **Pectra Mainnet Announcement** เผยแพร่ 23 เม.ย. 2025 หัวข้อ Pectra Activation ระบุให้ mainnet เปิดใช้เมื่อขึ้น epoch **364032** วันที่ **7 พ.ค. 2025 เวลา 10:05:11 UTC** หรือ **17:05:11 เวลาไทย (UTC+7)** ผู้ดูแลโหนดต้องอัปเดตทั้ง execution และ consensus client ให้รองรับ fork ก่อนจุดดังกล่าว ตามหัวข้อ Client Releases และ FAQ [ประกาศ Ethereum Foundation](https://blog.ethereum.org/en/2025/04/23/pectra-mainnet)
- **EIP-7600**, Hardfork Meta – Pectra, ผู้จัดทำ Tim Beiko สถานะ Final เริ่มร่าง 18 ม.ค. 2024 หัวข้อ Activation ระบุ timestamp **1746612311** วินาที Unix สำหรับ mainnet ตรงกับเวลาข้างต้น ส่วน Included EIPs ระบุ 7002 และ 7251 รวมอยู่ใน Pectra [EIP-7600](https://eips.ethereum.org/EIPS/eip-7600)
- **Timeline of all Ethereum forks** หัวข้อ Prague–Electra ยืนยันการเปิดใช้จริงที่ epoch **364032**, slot **11,649,024** และ execution block **22,431,084** ที่ 10:05:11 UTC ส่วน roadmap บันทึกว่าเปิดใช้ได้สำเร็จบน mainnet หน้าเว็บทั้งสองเป็นเอกสารโครงการ ตรวจ 24 พ.ย. 2026 ไม่มีเวลาเผยแพร่ของระเบียน fork ในหน้า [Ethereum.org Fork Timeline](https://ethereum.org/ethereum-forks/) · [Ethereum.org Pectra](https://ethereum.org/roadmap/pectra/)
- ประกาศและเอกสารชุดนี้บอกกำหนดและจุดเปิดใช้ของเครือข่าย ไม่ได้บอกจำนวนหรือผลที่เกิดกับผู้รัน validator เองรายใด

<a id="x2"></a>
### X2 · Ethereum mainnet — Execution block ตรงช่วงเปิดใช้

ข้อมูลจากเครือข่าย Ethereum mainnet อ่านผ่าน PublicNode วันที่ 24 พ.ย. 2026 ด้วย `eth_getBlockByNumber` พารามิเตอร์เลขบล็อกฐาน 16 และ `false` สำหรับรายการ transaction hashes เวลาเป็นเวลาที่บันทึกในฟิลด์ `timestamp` ของบล็อกและแปลงจาก Unix เป็น UTC จำนวนธุรกรรมนับจากความยาวอาร์เรย์ `transactions` แสดงครบ 3 บล็อกติดกันตามขอบเขตที่เลือก [PublicNode Ethereum RPC](https://ethereum.publicnode.com/) · [ข้อกำหนด EIP-7685](https://eips.ethereum.org/EIPS/eip-7685)

| Block (decimal) | เวลา UTC 7 พ.ค. 2025 | ธุรกรรม (รายการ) | `requestsHash` ในผล RPC |
|---|---|---:|---|
| 22,431,083 | 10:04:59 | 139 | ไม่มีฟิลด์ |
| 22,431,084 | 10:05:11 | 95 | `0xe3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| 22,431,085 | 10:05:23 | 82 | `0xe3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |

- Block hashes ตามลำดับคือ `0x28fb2c1d988435955e569451c6ad772f7fb5e61cddd7463c7b60e933ed5ff237`, `0x50c8cab760b2948349c590461b166773c45d8f4858cccf5a43025ab2960152e8` และ `0x86d78358a7f63f7840f29cb5f886d1c3fe2ae6c1ca1c7b0fb41e467788426673`
- `requestsHash` เริ่มปรากฏที่บล็อกเปิดใช้ตาม EIP-7685 และมีค่า SHA-256 ของข้อมูลว่างในสองบล็อกที่แสดง ฟิลด์นี้เกี่ยวกับชุด execution-layer requests ที่ส่งให้ consensus layer จำนวนธุรกรรมรวมในตารางครอบคลุมธุรกรรมทุกชนิดและใช้แทนจำนวนคำขอถอนหรือจำนวนผู้ใช้ไม่ได้ [EIP-7685 · Block header และ Empty requests](https://eips.ethereum.org/EIPS/eip-7685)

<a id="y1"></a>
### Y1 · Ethereum EIP-7251 และ Staking Launchpad — ยอดขั้นต่ำและยอดที่นับจริง

**EIP-7251, Increase the MAX_EFFECTIVE_BALANCE**, Ethereum Improvement Proposals · ผู้เสนอ Michael Neuder และคณะ · สถานะ Final · เริ่มร่าง 28 มิ.ย. 2023 · หัวข้อ Constants, Consensus layer และ Rationale · มีผลบน mainnet ตาม X1 ส่วน Launchpad หัวข้อ Validator FAQs และ Top up a validator ตรวจ 24 พ.ย. 2026 [EIP-7251](https://eips.ethereum.org/EIPS/eip-7251) · [Validator FAQs](https://launchpad.ethereum.org/en/faq) · [Top up a validator](https://launchpad.ethereum.org/en/top-up)

- `Effective balance` คือยอด ETH ที่โปรโตคอลนำไปคิดน้ำหนัก รางวัล และบทลงโทษ อิงยอดจริงของ validator ผ่านเกณฑ์การอัปเดตเป็นหน่วย ETH เต็ม และมีเพดานตาม credential ดังตาราง
- `MIN_ACTIVATION_BALANCE` ยังอยู่ที่ **32 ETH ต่อ validator** สำหรับเริ่มทำหน้าที่ รวมทั้งกรณี Type 2 การใช้ยอดขั้นต่ำและการรอคิวเปิดใช้อยู่ภายใต้กติกาของชั้น consensus
- Pectra เพิ่ม credential แบบ compounding `0x02` และเพดาน **2,048 ETH** ต่อ validator โดยเลือกใช้ได้ ผู้ใช้ Type 1 สามารถเปลี่ยนเป็น Type 2 การมี ETH สูงกว่า 32 ในบัญชี Type 1 อย่างเดียวยังใช้เพดานเดิม
- EIP-7251 เพิ่มทางเลือกรวมยอดของหลาย validator ผ่านโปรโตคอลตามเงื่อนไขการเข้าคิว และปรับการจำกัดอัตราการออกตามน้ำหนักยอด stake กลไกนี้เกี่ยวกับการจัดการจำนวน validator และยอด stake ต่อราย ส่วนผลตอบแทนจริงต้องดูผลปฏิบัติงานของ validator ด้วย

| Withdrawal credential | เพดานก่อนเปิดใช้ (ETH/validator) | เพดาน ณ เปิดใช้ (ETH/validator) |
|---|---:|---:|
| Type 0 / BLS `0x00` | 32 | 32 |
| Type 1 / execution address `0x01` | 32 | 32 |
| Type 2 / compounding `0x02` | ยังไม่มีประเภทนี้ | 2,048 |

ส่วนต่างเพดาน Type 2 เทียบ Type 1 ณ เปิดใช้เท่ากับ **2,016 ETH ต่อ validator** หรือ **64 เท่า** ของเพดานเดิม `ค่าจริง · คำนวณเอง` ตัวเลขนี้วัดเพดานยอดที่นับน้ำหนัก ส่วนอัตราผลตอบแทนต่อ ETH อยู่นอกนิยามของตัวเลขดังกล่าว [EIP-7251 · Constants](https://eips.ethereum.org/EIPS/eip-7251#constants)

<a id="y2"></a>
### Y2 · Ethereum EIP-7002 และ Staking Launchpad — ผู้มีสิทธิถอน คิว และต้นทุน

**EIP-7002, Execution layer triggerable withdrawals**, Ethereum Improvement Proposals · ผู้เสนอ Danny Ryan และคณะ · สถานะ Final · เริ่มร่าง 9 พ.ค. 2023 · หัวข้อ Configuration, Withdrawal Request Contract, Consensus layer และ Rationale เปิดใช้บน mainnet ตาม X1 · คู่มือ Launchpad ตรวจ 24 พ.ย. 2026 [EIP-7002](https://eips.ethereum.org/EIPS/eip-7002) · [Staking Launchpad · Withdrawals](https://launchpad.ethereum.org/en/withdrawals)

- ก่อน Pectra การเริ่ม voluntary exit ใช้ validator signing key หลัง Pectra ผู้ควบคุม execution withdrawal address ที่ตรงกับ credential สามารถเริ่ม exit ผ่าน execution layer ได้ด้วย ช่องทางผ่าน validator signing key ยังมีอยู่ตามคู่มือ
- **Type 0** ต้องลงทะเบียน execution withdrawal address ก่อนจึงรับเงินถอนออกได้ คู่มือระบุการเปลี่ยนเป็น Type 1 ผ่าน BLS-to-execution change และ withdrawal address ที่ลงทะเบียนแล้วเปลี่ยนไม่ได้ ผู้รับค่าธรรมเนียมการเสนอ block เป็นการตั้งค่าอีกส่วน
- **Type 1** ส่วนเกิน **32 ETH** ถูกส่งเข้ากลไกจ่ายอัตโนมัติไปยัง withdrawal address การถอนเต็มต้องเริ่ม exit และรอให้เข้าเงื่อนไขจ่าย
- **Type 2** ยอดสามารถทบต้นได้ถึง **2,048 ETH** ส่วนเกินเหนือเพดานเข้าสู่การจ่ายอัตโนมัติ ผู้ควบคุม withdrawal address ขอถอนบางส่วนจากยอดเหนือ **32 ETH** ผ่าน execution layer ได้โดย validator ยังทำหน้าที่ ขึ้นกับการตรวจสิทธิและคิวที่ชั้น consensus
- **ค่าธรรมเนียมการส่งคำขอผ่าน execution layer** มีค่า gas ของธุรกรรมและค่าขอถอนของสัญญาที่ปรับตามจำนวนคำขอ ตัวแปรขั้นต่ำ `MIN_WITHDRAWAL_REQUEST_FEE` เท่ากับ **1 wei** (10⁻¹⁸ ETH) โปรโตคอลตั้งเป้า **2 คำขอต่อ block** และนำคำขอออกจากคิวลง block ได้สูงสุด **16 คำขอต่อ block** ตัวเลข 1 wei เป็นขั้นต่ำของค่าคำขอ ส่วนยอดรวมขึ้นกับ gas และคิว ณ เวลานั้น
- การโอนถอนอัตโนมัติจาก consensus ไปยัง execution address เป็นการจ่ายตามรอบของโปรโตคอล ผู้รับจึงไม่ต้องจ่าย gas เพื่อรับการจ่ายรอบนั้น หากเลือกส่งคำขอเองผ่าน execution layer ต้นทุนอยู่ที่ขั้นส่งคำขอและยังต้องรอการประมวลผล [ส่วน Rate limiting และ Fee update rule](https://eips.ethereum.org/EIPS/eip-7002#rate-limiting-using-a-fee) · [Staking Launchpad · Mechanics of withdrawals](https://launchpad.ethereum.org/en/withdrawals)
- EIP-7002 และคู่มือ Launchpad บอกกติกาของโปรโตคอล ไม่ได้บอกต้นทุนหรือระยะรอคิวที่ผู้รัน validator รายใดเจอจริง

<a id="y3"></a>
### Y3 · Ethereum mainnet — ค่าคำขอออกที่เกิดขึ้นจริงในวันเปิดใช้

ตัวอย่างหนึ่งรายการใน block **22,431,159** วันที่ **7 พ.ค. 2025 เวลา 10:21:11 UTC** (17:21:11 เวลาไทย), consensus slot **11,649,104** · อ่านจากเครือข่ายผ่าน PublicNode วันที่ 24 พ.ย. 2026 · ฝั่ง execution ใช้ `eth_getBlockByNumber` และ `eth_getTransactionReceipt` ตาม hash ด้านล่าง · ฝั่ง consensus ใช้ `GET /eth/v2/beacon/blocks/11649104` · รายการนี้แสดงต้นทุนของคำขอหนึ่งครั้ง [PublicNode Ethereum RPC](https://ethereum.publicnode.com/) · [Beacon block JSON](https://ethereum-beacon-api.publicnode.com/eth/v2/beacon/blocks/11649104) · [Electra สเปก Consensus](https://ethereum.github.io/consensus-specs/specs/electra/beacon-chain/#process_withdrawal_request)

- Transaction hash `0xa707ac031e630af02f430a813281480da8dbb7a4735d8c3edd7ff0346371e1bd` ส่งจาก `0x0f4e76669fe1edb20380df975f1f6f1a36f95d06` ไป Withdrawal Request Contract `0x00000961Ef480Eb55e80D19ad83579A64c007002` · ผล execution receipt `status = 1`
- ฟิลด์ `value` เท่ากับ **1 wei** · ใบเสร็จ `gasUsed = 135745` หน่วย gas และ `effectiveGasPrice = 28921383749` wei/gas
- **คำนวณจากใบเสร็จ** ค่า gas = 135,745 × 28,921,383,749 = **3,925,933,237,008,005 wei** ต้นทุนรวมของการส่งครั้งนี้ = gas + 1 wei = **3,925,933,237,008,006 wei** หรือ **0.003925933237008006 ETH** ใช้ 10¹⁸ wei ต่อ ETH `ค่าจริง · คำนวณเอง`
- ใน beacon block ฟิลด์ `execution_requests.withdrawals` มีคำขอ 1 รายการซึ่ง `source_address` ตรงกับผู้ส่ง และ `validator_pubkey` ตรงกับ 48 ไบต์แรกของ input คือ `0x901bb45707558e5e96859818a6e8eb3a67116ff2d56f2a46dd4e6f335e237b49481c4c5761d678f2638bdc26123cea29` ค่า `amount` เป็น **0 Gwei** ตรงกับ `FULL_EXIT_REQUEST_AMOUNT` ใน Electra ซึ่งเป็นสัญญาณขอออกเต็ม มูลค่า ETH ที่จ่ายคืนและเวลาที่จ่ายต้องตรวจจากสถานะ validator และบันทึกถอนต่อ

<a id="gaps"></a>
### ช่องว่างหลักฐาน

- Beaconcha.in หน้า epoch 364032 ตอบ 403 ในการตรวจครั้งนี้ ใช้ Ethereum.org และข้อมูลบล็อก mainnet ผ่าน PublicNode ยืนยันจุดเปิดใช้ได้ แถวบล็อกเก็บฟิลด์ที่ระบุข้างต้นโดยไม่มีใบเสร็จธุรกรรมถอนของ validator ตัวอย่าง
- ข้อมูล Y3 ยืนยันผู้ส่งระดับที่อยู่และ validator public key ของคำขอ การขอประวัติ validator ณ slot เดียวกันผ่าน Beacon REST API ได้ 403 จึงยังยืนยันเวลา exit และเวลารับเงินถอนจริงจากรายการนี้ไม่ได้ ยังไม่ทราบว่าผู้ส่งหรือผู้ควบคุม validator เป็นผู้รันเองหรือใช้ผู้ให้บริการ และยังขาดข้อมูลราย validator เพื่อเทียบผลตอบแทนก่อนและหลัง

**สิ่งที่ยังหาไม่ได้:**
- ตัวตนของผู้ส่งคำขอใน Y3 ว่าเป็นผู้รัน validator เองหรือผู้ให้บริการ และเวลา exit กับเวลารับเงินถอนจริง · ขอประวัติ validator ณ slot เดียวกันผ่าน Beacon REST API แล้ว · ได้ 403 ยืนยันได้เพียงที่อยู่ผู้ส่งและ validator public key ของคำขอ
- รายได้ staking ก่อน–หลัง Pectra ของผู้รันเองที่ปรับด้วยยอด stake และช่วงเวลาเดียวกัน · ตรวจข้อมูลบล็อก (X2) และธุรกรรม (Y3) แล้ว · ยังขาดข้อมูลราย validator สำหรับเทียบผลตอบแทนก่อนและหลัง
