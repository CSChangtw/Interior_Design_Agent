---
name: interior-drawings
description: 室內設計施工圖與圖集整理。當使用者要出平面圖、天花圖、立面、剖面、節點大樣、圖紙目錄或整套施工圖集時使用。從統一模型（rooms/finishes/lighting/joinery/mep 等表）產出平面、立剖、節點與圖集，確保圖與表一致。
---

# interior-drawings 圖紙：從統一模型出平面、立剖、節點和圖集

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 原則
圖紙**不是新的資料來源**。所有標註取自統一模型的編碼；圖上出現表中沒有的東西 = 錯誤。發現資料缺漏時退回對應技能補，不在圖上自行補。

## 標準圖集（依專案規模刪減）
| 編號 | 圖名 | 資料來源 |
|---|---|---|
| D-G-001 | 封面、圖紙目錄、圖例、設計說明 | project.json / register |
| D-A-101 | 原始平面圖 | survey |
| D-A-102 | 拆除/新建牆平面圖 | survey + layout |
| D-A-103 | 平面配置圖（家具） | layout + ffe |
| D-A-104 | 地坪鋪面圖 | finishes |
| D-A-105 | 天花板圖（含高度） | finishes + lighting + mep |
| D-A-106 | 燈具迴路圖 | lighting |
| D-A-107 | 插座/開關/弱電點位圖 | mep |
| D-A-108 | 給排水/空調點位圖 | mep |
| D-A-2xx | 各空間立面圖 | finishes + joinery |
| D-A-3xx | 剖面圖 | 全部 |
| D-A-4xx | 櫃體圖（立面/內部/剖面） | joinery |
| D-A-5xx | 節點大樣（收口、踢腳、門檻、燈槽、檢修口） | finishes + joinery + lighting |
| D-S-001 | 材料表 / 燈具表 / 櫃體表 / 軟裝表 | 各 CSV |

## 流程
1. 依專案建立 `10_drawings/register.csv`：`code,title,scale,source_codes,version,status,notes`（`source_codes` 以 `|` 分隔，列出本圖引用的編碼）。
2. **出圖方式**（依可用工具擇一）：
   - 有 CAD/BIM：輸出圖層與標註規範、批次匯出清單
   - 無 CAD：以 SVG（`<code>.svg`，1 單位 = 1 mm）繪製示意圖，或產出供繪圖員使用的「繪圖指示書」（每張圖要畫什麼、標什麼尺寸、引用哪些編碼）
3. **標註規範**：尺寸鏈閉合（分段和 = 總長）、標高以完成地坪 FL±0 為準、材料以編碼索引、立面註明看向、節點以索引符號互相引用。
4. **表格頁**：直接由 CSV 轉出，不手抄。

## 產出
`10_drawings/register.csv`、圖檔或繪圖指示書、`10_drawings/notes.md`（設計總說明、圖例）。

## 交接
→ review：register 與所有 source_codes。→ delivery：最終圖紙清單。
