---
name: interior-orchestrator
description: 室內設計專案總控。當使用者要「從頭做一個室內設計案」「接手/延續某個案子」「現在做到哪」「改了某處要更新哪些」或需求涵蓋兩個以上階段時使用。負責組織階段、版本、輸入與交接，並調度其他 14 個 interior-* 技能。只改單一項目（如一個衣櫃）時不必經過總控，直接用對應技能。
---

# interior-orchestrator 總控：組織階段、版本、輸入和交接

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 先讀
- `${CLAUDE_PLUGIN_ROOT}/shared/PROJECT_MODEL.md`（資料結構、編碼、交接協定、依賴表）
- `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md`（與 AutoCAD、SketchUp、Revit 等設計軟體交換資料的原則）

## 啟動
1. 找專案資料夾（含 `project.json`）。沒有就執行：
   `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/init_project.py <資料夾> --name "<案名>"`
2. 讀 `project.json`，用一張表向使用者報告：各階段狀態、目前版本、未關閉的變更、最後一筆交接。

## 標準工作流

```
brief ─► survey ─► layout ─► concept ─┬─► visualization（可選，確認方向用）
                                      ├─► finishes ─┐
                                      ├─► lighting ─┼─► mep ─► drawings ─┐
                                      ├─► joinery ──┘                     ├─► cost ─► review ─► delivery
                                      └─► ffe ────────────────────────────┘
```

| # | 階段 | 技能 | 閘門（進下一步前必須成立） |
|---|---|---|---|
| 1 | 需求 | interior-brief | 任務書經使用者確認；預算範圍、必要空間已定 |
| 2 | 現況 | interior-survey | 有可用尺寸（原始圖或丈量）；保留構件清單 |
| 3 | 平面 | interior-layout | `rooms.csv` 完成；方案取捨已記錄並選定 |
| 4 | 概念 | interior-concept | 色彩/材料方向確認 |
| 5 | 表現 | interior-visualization | （可選）只能依已定案資料出圖 |
| 6 | 材料 | interior-finishes | 每個空間的地/牆/頂/踢腳皆有編碼 |
| 7 | 照明 | interior-lighting | 每空間至少一迴路；情境已定 |
| 8 | 定制 | interior-joinery | 每件櫃體尺寸、五金、電源、檢修已定 |
| 9 | 機電 | interior-mep | 燈具/櫃體所需點位全部對應 |
| 10 | 圖紙 | interior-drawings | 圖紙目錄完整，編碼與表一致 |
| 11 | 軟裝 | interior-ffe | 家具尺寸與平面一致 |
| 12 | 預算 | interior-cost | BOQ 涵蓋所有編碼；總價落在預算範圍或已說明 |
| 13 | 校審 | interior-review | 無「阻擋」級問題 |
| 14 | 交付 | interior-delivery | 圖紙清單、交底、送樣、變更紀錄齊全 |

6–9 與 11 可平行進行；9 必須在 7、8 之後收斂。

## 調度規則
- 一次只推進一個「閘門」；閘門未過時，說明缺什麼並詢問使用者，不要硬往下做。
- 執行某階段時，**載入該技能**並依其指示做，不在總控裡代做細節。
- 使用者要求「改 X」時：查依賴表 → 列出受影響階段 → 經同意後將其標為 `stale` 並依序重跑。
- 隨時可跑 `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>` 看一致性。

## 版本
- 版本號存在 `project.json.version`（v1, v2…）。以下事件升版：客戶確認平面、送審前、交付前、任何已交付後的變更。
- 升版時：`boq_vX.csv`、`review_vX.md`、`transmittal_vX.md` 以新版號另存，舊版保留不覆蓋；在 `decisions` 記一筆升版原因。

## 每次回合結束
輸出「進度看板」：階段 | 狀態 | 下一步 | 待使用者決定的事項。
