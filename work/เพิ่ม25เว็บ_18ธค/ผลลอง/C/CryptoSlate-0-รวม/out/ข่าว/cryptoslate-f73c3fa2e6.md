# CryptoSlate — Ethereum’s January upgrade could leave stETH balances temporarily out of sync with staking rewards

- หัวข้อข่าว: Ethereum’s January upgrade could leave stETH balances temporarily out of sync with staking rewards
- หมวดหมู่: DeFi, Featured, Governance, Staking
- ลิงก์ต้นทาง: <https://cryptoslate.com/ethereums-january-upgrade-could-leave-steth-balances-temporarily-out-of-sync-with-staking-rewards/>
- เวลา: 2026-12-18 10:30 (เวลาไทย · เผยแพร่)
- ผู้ส่ง: CryptoSlate
- แท็ก: Aave, ETH, ethereum, Lido, optimism, stETH

## เนื้อข่าว

คัดจากหน้าข่าวตามลิงก์ต้นทางด้วยโปรแกรม ทุกย่อหน้า รายการข้อ และตาราง ตามลำดับเดิม ไม่ย่อ ไม่แปล ไม่เรียบเรียงใหม่

Ethereum’s core developers have confirmed Jan. 26, 2027, for Glamsterdam, keeping the date Lido asked them to push back.

If Lido’s contract and oracle upgrades arrive late and accounting reports stop, stETH holders could miss their usual balance updates.

The Dec. 17 decision followed the upgrade’s Hoodi testnet rehearsal two days earlier. Lido contributor Dima Gusakov had asked developers for another week on Dec. 10, proposing Feb. 2 because the staking protocol needed time for its DAO to approve and execute the changes.

Gusakov said the vote could start as early as Jan. 6 and estimated the process would take roughly 10 days. Under Lido’s voting rules, LDO holders get three days to vote and two more to object.

To pass, a proposal needs a majority of the votes cast and yes votes representing at least 5% of the total LDO supply.

Holders of stETH then get at least three days to raise objections under Lido’s Dual Governance rules. In the ordinary process, another day passes before the proposal can be executed.

If a Jan. 6 ballot went ahead and fell short of quorum, the regular Wednesday schedule would put the next chance on Jan. 13. A Jan. 20 start would leave less than a week, shorter than the ordinary voting and review process.

Related Reading

Ethereum’s Glamsterdam delay reveals a troubling pattern behind its biggest network upgrades

Glamsterdam changes how Ethereum delivers transaction data and rearranges the consensus records Lido reads. The draft LIP-43 warns that Lido’s old oracle software could pair mismatched records or fail to report, while old contract verifiers could reject proofs in the new format.

The proposal would put contract upgrades, revised oracle versions and new accounting limits to a single vote.

An accounting report normally updates how much ETH backs each Lido share, which is what changes stETH wallet balances in a rebase, typically once a day.

If reporting stops, the last accounting rate can persist while operating Ethereum validators continue to earn rewards or incur penalties. After the compatibility changes are in place, an accepted accounting report can bring the Ethereum rate up to date.

Optimism Ethereum balances and Aave collateral

Aave’s dollar valuation can change with ETH/USD while the conversion rate remains flat.

Lido’s proposal to separate its native relay from accounting reports was still in voting on December 17, 2026.

Sources and evidence

Sources

1. Lido’s deployed Optimism relay

2. Lido’s separate relay vote

3. Lido token integration guide

4. Lido’s Glamsterdam proposal

5. Aave Optimism address book

6. Verified Aave adapter on Optimism

7. Aave CAPO adapter code

8. Aave oracle documentation

Supporting facts

• Lido’s current report-triggered Optimism relay sends the Ethereum conversion rate to Lido’s Optimism TokenRateOracle. That feed supplies the rate used to calculate native Optimism stETH balances. Late delivery can delay rebases there even when Ethereum accounting has updated. [1] [2] [3]

• After a late compatibility upgrade, the first accepted post-fork AccountingOracle report can refresh the Ethereum share rate. Optimism’s native rebases require that rate to arrive and be accepted. If vote #208 is enacted, the proposed separate push takes over regular delivery and can relay a new rate once accounting produces one. [4] [3] [1] [2]

• Aave V3 on Optimism values wstETH using a CAPO adapter with separate Chainlink feeds for the wstETH/stETH ratio and ETH/USD. The ratio provider at 0xe59E…dc77 differs from Lido’s native Optimism TokenRateOracle at 0x294E…C9d0. The calculation reads the latest positive answers without an age check in the adapter itself, so ETH/USD can move the valuation while the ratio is unchanged. An updated Chainlink ratio can flow through on the next read, subject to the growth cap. [5] [6] [7] [8] [3] [1]

Method

The diagram traces Lido’s documented native relay and the two inputs in Aave’s verified deployed adapter. The split depicts independent rate delivery and reads. It does not encode timing, value or magnitude.

Scope

Lido’s proposal to separate its native relay from accounting reports was still in voting on December 17, 2026.

Infographic by CryptoSlate

Lido’s native Optimism relay sends the Ethereum conversion rate to a contract on Optimism that supplies the rate for local stETH balances. Even after an Ethereum report succeeds, the Optimism rebase needs the updated rate to arrive and be accepted.

Lido opened a separate vote on Dec. 16 to take that relay out of the Ethereum report and run the push on its own. The proposal would change how the rate travels and keep the same Ethereum rate as its source.

Aave V3 on Optimism reads a different feed for the conversion rate it uses to value wstETH collateral. Its adapter takes Chainlink’s wstETH-to-stETH rate and multiplies it by ETH/USD, with a ceiling on how quickly the conversion rate can rise.

If Lido’s Ethereum accounting stalls, the conversion input can stay at its last value until Chainlink reports a fresh rate. When Chainlink delivers a fresh conversion rate, the adapter can use it on the next read, subject to the cap.

Aave’s sequencer safeguard addresses network outages, and a delayed conversion update does not itself trigger a liquidation or pause one. Liquidation depends on the borrower’s health factor, which reflects the value of collateral and debt.
