---
name: interior-delivery
description: 室內設計交付與施工交底。當使用者要整理交付包、發圖、施工交底、送樣確認、變更單、交付紀錄或完工點交時使用。產出圖紙清單、交底、送樣、變更與交付紀錄。
---

# interior-delivery 交付：圖紙清單、交底、送樣、變更與交付紀錄

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 前置
`13_review/review_vX.md` 無未關閉的「阻擋」級問題；否則停止並回報 orchestrator。

## 流程
1. **發圖清單 `transmittal_vX.md`**：版本、日期、收件方（業主/工班/廠商）、圖紙清單（取自 register：編號、圖名、版次）、附表（材料/燈具/櫃體/軟裝/BOQ）、本版變更摘要。
2. **施工交底 `handover_vX.md`**：依工序（保護→拆除→水電→泥作/防水→木作→油漆→系統櫃→燈具→清潔→軟裝）列：
   - 本工序要看的圖與編碼
   - 關鍵尺寸與控制點（完成地坪標高、天花高度、櫃體頂天預留、插座高度）
   - 易錯點與驗收標準（防水試水 48 小時、磁磚空鼓、油漆批土、櫃體水平垂直）
   - 前後工序交接條件
3. **送樣 `samples.csv`**：`code,item,supplier,sent_date,status,approved_by,approved_date,notes`；狀態 `待送/已送/核可/退回`。材料、色號、五金、燈具色溫需實體或照片核可後才下訂。
4. **變更 `changes.csv`**：`id,date,requested_by,item,codes,from,to,cost_delta,days_delta,status,approved_by`；與 `project.json.changes` 同步，費用由 interior-cost 計算。
5. **交付紀錄**：每次發出/點交在 `project.json.handoffs` 追加一筆；完工點交附缺失清單（code、位置、問題、負責、期限）。
6. **打包**（可選）：將交付檔案整理為 `14_delivery/vX/` 或壓縮檔。

## 交接
→ orchestrator：設 `stages.delivery=done`，若為正式版則升版並鎖定。
