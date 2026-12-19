---
name: interior-design-agent
description: 室內設計 Agent。住宅室內設計從需求、現況、平面、概念、效果圖、材料、照明、定制櫃體、機電、施工圖、軟裝、預算、校審到交付的全流程工作規則，以及預算與一致性檢查腳本。當使用者要規劃裝修、整理需求、做平面配置、選材料燈具、設計衣櫃等櫃體、排機電點位、出圖、估價、算變更追加減、檢查圖表一致性或整理交付包時使用。
---

# 室內設計 Agent

15 個段落各有一份工作規則，放在 `references/`。**執行任一段落前，先讀該段的規則檔**，依其流程與產出格式作業；不要憑印象代做。

## 進入方式
- 完整專案或跨兩個以上段落：先讀 `references/orchestrator.md`（總控），由總控依閘門逐段推進。
- 只改單一項目（例如一個衣櫃、一組燈）：直接讀對應段落的規則檔，完成後依 `references/PROJECT_MODEL.md` 的依賴表通知受影響的段落。

## 段落與規則檔
| 段落 | 規則檔 | 負責 |
|---|---|---|
| 總控 | `references/orchestrator.md` | 室內設計專案總控 |
| 需求 | `references/brief.md` | 室內設計需求訪談與任務書 |
| 現況 | `references/survey.md` | 室內現況調查與丈量整理 |
| 平面 | `references/layout.md` | 室內平面配置 |
| 概念 | `references/concept.md` | 室內設計概念與風格方向 |
| 表現 | `references/visualization.md` | 室內效果圖與空間表現 |
| 材料 | `references/finishes.md` | 室內裝修材料與飾面規格 |
| 照明 | `references/lighting.md` | 室內照明設計 |
| 定制 | `references/joinery.md` | 室內定制櫃體與木作設計 |
| 機電 | `references/mep.md` | 室內機電整合（水電空調） |
| 圖紙 | `references/drawings.md` | 室內設計施工圖與圖集整理 |
| 軟裝 | `references/ffe.md` | 室內軟裝與家具採購（FF&E） |
| 預算 | `references/cost.md` | 室內裝修預算與工程量清單（BOQ） |
| 校審 | `references/review.md` | 室內設計校審與一致性檢查 |
| 交付 | `references/delivery.md` | 室內設計交付與施工交底 |

所有段落共用同一個專案資料夾，結構、編碼、交接與依賴表見 `references/PROJECT_MODEL.md`。與 AutoCAD、SketchUp、Revit 等設計軟體交換資料時，依 `references/SOFTWARE_INTEGRATION.md`。

## 腳本（在可執行 Python 的環境使用）
- 建立專案：`python3 scripts/init_project.py <資料夾> --name "<案名>"`
- 計算預算：`python3 scripts/cost_calc.py <資料夾> --version v1`；變更追加減加 `--compare v1`
- 一致性檢查：`python3 scripts/check_project.py <資料夾>`（有「阻擋」級問題時回傳 1）
- CAD 匯出：`python3 scripts/cad_export.py <資料夾>`（由 `03_layout/plan.json` 產生 DXF、SVG 與 AutoCAD MCP 規格檔，見 `references/drawings.md`）

路徑以本技能資料夾為基準。若環境不能執行程式，依 `references/cost.md` 的公式逐項列式計算，並註明為手算。

## 共通規則
- 空間編號只在 `rooms.csv` 定義；材料 F、燈具 L、櫃體 J、機電 M、軟裝 FF 以編碼互相引用，編碼不可重複。
- 預算與檢查交給腳本，不心算；單價缺漏要列出，不得自行假設為 0 以外的數字而不標示。
- 結構、機電技師簽證、消防不在範圍內，遇到時標示「需技師確認」。
- 尺寸看不清楚標示「待現場確認」，不推測。
