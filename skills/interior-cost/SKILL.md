---
name: interior-cost
description: 室內裝修預算與工程量清單（BOQ）。當使用者要估價、算預算、工程量、材料損耗、比價、或計算變更追加減費用時使用。產出工程量、損耗、金額與變更費用。
---

# interior-cost 預算：工程量、損耗、金額與變更費用

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

> 外部軟體：與設計軟體交換資料（MCP 或交換檔）時，依 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md` 的原則：統一模型為準、預設只讀、寫入後回讀驗證、物件名稱帶編碼。

## 輸入
`finishes.csv`、`lighting.csv`、`joinery.csv`、`mep_points.csv`、`ffe.csv`、`12_cost/unit_prices.csv`、brief 預算範圍。

## 單價庫 `12_cost/unit_prices.csv`
```
code,item,unit,unit_price,labor_included,source,date
F-FL-01,超耐磨木地板含工,m2,2800,Y,廠商報價,2026-12
L-01,崁燈含安裝,盞,1200,Y,參考,2026-12
```
- `code` 對應各表的編碼；另可放工項（`W-xx`）如 保護工程、拆除、清運、泥作、油漆、清潔，以 `式` 或 `m2` 計。
- 無報價時以市場行情估並 `source=估算`，報告須標示估算比例。

## 計算（用腳本，不手算）
```
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cost_calc.py <專案> --version v1
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cost_calc.py <專案> --version v2 --compare v1   # 變更追加減
```
腳本規則：
- finishes：數量 = area_m2 × (1 + loss_rate)
- lighting / ffe：數量 = qty
- joinery：數量 = qty（單位依 unit 欄）
- mep：每點 1 個，單價以 `code` 或 `system` 對應（如 `MEP-電`）
- 另加 unit_prices 中以 `W-` 開頭的工項；再加管理費與稅、預備金（參數可調）

## 流程
1. 確認單價庫涵蓋所有編碼（腳本會列出缺漏）。
2. 執行計算，產出 `boq_vX.csv` 與 `cost_vX.md`（分類小計、總計、與 brief 預算比較、估算比例）。
3. **超預算時**：給 3 個降本方案，每案列 節省金額 / 影響（品質、維護、工期）/ 涉及編碼；不得自行刪項。
4. **變更**：每筆變更寫入 `project.json.changes`（id、項目、原→新、cost_delta、status），並同步 `14_delivery/changes.csv`。

## 交接
→ review：BOQ 與預算差異。→ orchestrator：若超預算需客戶決策。
