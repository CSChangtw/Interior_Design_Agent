---
name: interior-drawings
description: 室內設計施工圖與圖集整理。當使用者要出平面圖、天花圖、立面、剖面、節點大樣、圖紙目錄或整套施工圖集時使用。從統一模型（rooms/finishes/lighting/joinery/mep 等表）產出平面、立剖、節點與圖集，確保圖與表一致。
---

# interior-drawings 圖紙：從統一模型出平面、立剖、節點和圖集

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

> 外部軟體：與設計軟體交換資料（MCP 或交換檔）時，依 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md` 的原則：統一模型為準、預設只讀、寫入後回讀驗證、物件名稱帶編碼。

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
2. **出圖方式**（依可用工具擇一，見下節）：
   - 有 AutoCAD MCP（工具清單中有 `autocad` 伺服器的 `search_tools`、`cad_batch` 等）：直接在 AutoCAD 繪製
   - 沒有 MCP：執行 `cad_export.py` 產生 DXF，交給使用者用 AutoCAD 開啟
   - 連 Python 都不能跑：產出「繪圖指示書」（每張圖要畫什麼、標什麼尺寸、引用哪些編碼）
3. **標註規範**：尺寸鏈閉合（分段和 = 總長）、標高以完成地坪 FL±0 為準、材料以編碼索引、立面註明看向、節點以索引符號互相引用。
4. **表格頁**：直接由 CSV 轉出，不手抄。

## 平面幾何與 CAD 匯出
平面圖的座標只有一個來源：`03_layout/plan.json`（牆中心線、門窗、空間外框、家具與櫃體位置、點位）。尺寸與名稱仍取自各 CSV。沒有 plan.json 時退回 interior-layout 建立，不在 CAD 裡直接畫。

先跑一次檢查與匯出：
```bash
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/check_project.py <專案>     # plan.json 也會一起檢查
python3 ${CLAUDE_PLUGIN_ROOT}/scripts/cad_export.py <專案> --sheet D-A-103 --title 平面配置圖
```
輸出到 `10_drawings/cad/`：`D-A-103.dxf`（R12，任何 CAD 都能開）、`D-A-103.svg`（預覽）、`plan_spec.json`（給 MCP 畫牆與門窗）、`overlay.json`（家具、櫃體、點位、中文標籤與圖層表）。

圖層：A-WALL 既有牆、A-WALL-NEW 新作牆、A-WALL-DEMO 拆除牆、A-DOOR、A-GLAZ、A-AREA-IDEN 空間名稱、I-CASE 櫃體、I-FURN 家具、E-LITE 燈具、E-POWR 插座開關、E-COMM 弱電、M-HVAC 空調、P-PLMB 給排水、A-ANNO-TTLB 圖名。同一份 DXF 凍結不同圖層，就是 D-A-103（家具）、D-A-106（燈具）、D-A-107（插座）等圖。

## 用 AutoCAD MCP 出圖
外掛已設定 MCP 伺服器 `autocad`（AutoCAD MCP Pro）。Windows 上有開著的 AutoCAD 時，它直接操作 AutoCAD；沒有 AutoCAD 時改用內建引擎產生 DXF。工具清單預設只列出 `search_tools`、`describe_tool`、`call_tool`、`cad_batch`、`drawing_info`、`entity_list`，其餘工具用名稱透過 `call_tool` 呼叫。**每個工具第一次使用前先 `describe_tool` 看參數**，不要憑記憶填。

**開始前**
1. `drawing_info` 確認目前連到哪個引擎、哪份圖。目前開的是業主或別人的圖時，先停下來問使用者，不要在上面畫。
2. 一律在新圖或副本上工作；業主提供的原始 DWG 只讀不改。
3. 圖面單位 mm，比例依 plan.json 的 `scale`。

**方式 A：開啟匯出的 DXF（最快）**
`drawing_open` 開 `10_drawings/cad/D-A-103.dxf` → 截圖或 `drawing_info` 確認圖元數與圖層 → 另存 DWG → 需要時出 PDF。

**方式 B：在 AutoCAD 重畫（牆角收邊、門窗表、尺寸線較完整）**
1. `drawing_new`（可用樣板 `iso_a1_arch`）。
2. `arch_plan_from_spec`，內容用 `plan_spec.json`。工具會自己量房間面積，回傳後與 rooms.csv 的 `area_m2` 比對，差超過 5% 時回報，不要改數字湊。
3. 依 `overlay.json` 的 `layers` 建圖層，再把 `entities`（polyline、circle、arc、text）分批用 `cad_batch` 畫上，每批一個圖層。文字樣式用支援中文的字型（例如 `msjh.ttc`）。
4. `arch_dimension_chains` 加外圍尺寸鏈。
5. `drawing_critique` 檢查，問題能修就修；`drawing_finalize` 之後存檔。

**方式 C：讀現況圖（交給 interior-survey）**
`drawing_open` 業主提供的 DWG/DXF 副本 → `drawing_understand` 讀出圖層、房間、面積 → 結果寫進 `02_survey/survey.md`，標明「由 CAD 讀出，待現場丈量確認」。

**畫完之後**
- 更新 `10_drawings/register.csv`：圖號、`source_codes`（圖上出現的所有編碼）、版次、狀態。
- 圖上看到與表格不一致的地方（櫃子放不下、燈具數不符），退回負責的技能修表，再重新匯出；不在 CAD 裡單獨改。
- MCP 伺服器沒有回應或工具不存在時，改用 DXF 方式並告訴使用者，不要假裝已經畫好。

## 產出
`10_drawings/register.csv`、`10_drawings/cad/`（DXF、SVG、MCP 規格檔，用 AutoCAD 時另有 DWG/PDF）或繪圖指示書、`10_drawings/notes.md`（設計總說明、圖例）。

## 交接
→ review：register 與所有 source_codes。→ delivery：最終圖紙清單。
