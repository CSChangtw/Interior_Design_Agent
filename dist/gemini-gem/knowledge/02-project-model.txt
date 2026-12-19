# 統一專案模型（Single Source of Truth）

所有技能讀寫**同一個專案資料夾**。任何技能都不得自創平行資料；需要的資料不存在時，向使用者索取或回報上游技能。

## 資料夾結構

```
<專案>/
├── project.json                 # 總控檔：階段、版本、空間清單、決策、變更、交接
├── 01_brief/brief.md            # 任務書
├── 02_survey/survey.md          # 現況說明
│   ├── existing.csv             # 保留/拆除構件
│   └── photos/
├── 03_layout/layout.md          # 平面方案與取捨紀錄
├── 03_layout/plan.json          # 平面幾何（牆、門窗、空間外框、家具與點位座標，mm）
│   └── rooms.csv                # ★ 空間主檔（room_id 唯一來源）
├── 04_concept/concept.md
│   └── palette.csv              # 色彩/材料方向
├── 05_visualization/prompts.md  # 表現：只依已定幾何/材料/家具
│   └── renders/
├── 06_finishes/finishes.csv     # 牆地頂材料表
├── 07_lighting/lighting.csv     # 燈具表（含迴路與情境）
├── 08_joinery/joinery.csv       # 定制櫃體/木作表
├── 09_mep/mep_points.csv        # 機電點位
├── 10_drawings/register.csv     # 圖紙目錄
├── 10_drawings/cad/             # cad_export.py 輸出：DXF、SVG、AutoCAD MCP 規格檔
├── 11_ffe/ffe.csv               # 家具軟裝表
├── 12_cost/unit_prices.csv      # 單價庫
│   └── boq_vX.csv               # 工程量清單（由 scripts/cost_calc.py 產生）
├── 13_review/review_vX.md
└── 14_delivery/
    ├── transmittal_vX.md        # 交付/交底紀錄
    ├── samples.csv              # 送樣紀錄
    └── changes.csv              # 變更紀錄
```

## 編碼規則（所有表共用）

| 前綴 | 意義 | 例 |
|---|---|---|
| `R`  | 空間 room_id | R01 客廳 |
| `F`  | 飾面材料 finishes | F-FL-01（地）F-WL-01（牆）F-CL-01（頂）F-SK-01（踢腳） |
| `L`  | 燈具 lighting | L-01 |
| `J`  | 定制/木作 joinery | J-01 |
| `M`  | 機電點位 mep | M-E-01（電）M-P-01（給排水）M-H-01（空調/新風） |
| `FF` | 家具軟裝 ffe | FF-01 |
| `D`  | 圖紙 drawings | D-A-101 |

- 單位：長度 mm、面積 m²（報告可另附「坪」= m² × 0.3025）、金額新台幣 TWD。
- 每張 CSV 第一欄為 `code`，**唯一不可重複**；凡涉及空間者必有 `room_id` 欄並須存在於 `rooms.csv`。

## project.json

```json
{
  "name": "", "client": "", "address": "",
  "version": "v1", "stage": "brief",
  "stages": {"brief":"todo","survey":"todo", "...": "todo"},
  "decisions": [{"date":"","stage":"","decision":"","reason":"","by":""}],
  "changes":   [{"id":"CR-01","date":"","item":"","from":"","to":"","cost_delta":0,"status":"open"}],
  "handoffs":  [{"from":"","to":"","date":"","note":""}]
}
```

階段狀態：`todo` → `doing` → `done`（被下游變更推翻時改為 `stale`）。

## 交接協定（每個技能結束時必做）

1. 將產出寫入自己的資料夾。
2. 在 `project.json.handoffs` 追加一筆：`from`、`to`、`note`（下游須知、未決問題）。
3. 更新 `stages.<自己>` 為 `done`；若修改了上游已 `done` 的資料，將受影響的下游階段標 `stale`（依下方依賴表）。

## 依賴表（上游改了，下游要重做）

| 修改 | 受影響 |
|---|---|
| brief | 全部 |
| survey | layout, mep, cost |
| layout / rooms.csv / plan.json | concept, visualization, finishes, lighting, joinery, mep, drawings, ffe, cost |
| concept | visualization, finishes, lighting, ffe |
| finishes | visualization, drawings, cost |
| lighting | mep, drawings, cost |
| joinery | mep, drawings, cost |
| mep | drawings, cost |
| ffe | visualization, drawings, cost |
| drawings / cost | review |
| review | delivery |
