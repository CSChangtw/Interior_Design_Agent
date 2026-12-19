---
name: interior-layout
description: 室內平面配置。當使用者要做平面配置、隔間調整、家具擺位、收納規劃、動線檢討、比較兩三個平面方案時使用。產出分區、家具、收納、動線，並記錄方案取捨；建立全案唯一的空間主檔 rooms.csv。
---

# interior-layout 平面：分區、家具、收納、動線，記錄取捨

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

## 輸入
`01_brief/brief.md`、`02_survey/survey.md`、`existing.csv`。

## 流程
1. **分區**：公/私、乾/濕、動/靜。先畫泡泡關係（文字描述即可），再落到平面。
2. **至少 2 個方案**（除非使用者限定）：每案說明改動範圍、優點、代價（費用級距、拆除量、採光影響）。
3. **家具定位**：以實際尺寸放置主要家具。常用淨距檢核：
   - 主走道 ≥ 900；次走道 ≥ 750；床側 ≥ 600；床尾 ≥ 700
   - 餐桌椅背後 ≥ 750（需通行 ≥ 900）
   - 廚房工作通道：一字型前方 ≥ 900、雙排/L/U 兩檯面間 1000–1200
   - 沙發至電視約為螢幕對角線 1.5–2.5 倍
   - 衣櫃前 ≥ 900（拉門可 ≥ 700）；開門扇迴轉不可撞家具
4. **收納**：對照 brief 的收納量化，列每處收納的位置與容量（吊掛 m、層板 m、鞋數），合計須 ≥ 需求。
5. **動線**：描述入口→玄關→廚房（採買）、臥室→衛浴（夜間）、洗→曬→收→摺 三條關鍵動線，指出交叉或繞行。
6. **取捨紀錄**：每個放棄的選項寫入 `project.json.decisions`（決策、理由、日期）。

## 產出
- `03_layout/layout.md`：方案比較表、選定方案說明、家具清單（暫定尺寸）、收納計算、動線檢討、平面示意（可用 ASCII/SVG/Mermaid，或描述給繪圖工具）。
- `03_layout/rooms.csv`（★唯一空間主檔，其他技能只能引用）：
  `code,name,area_m2,ceiling_h_mm,beam_min_h_mm,zone,notes`
- `03_layout/plan.json`（平面幾何，單位 mm；圖紙、CAD 匯出、家具是否放得下都靠它）：
  - `walls`：`id`、`axis`（中心線座標）、`thickness`、`closed`（外牆圈）、`material`、`status`（existing/new/demolish）
  - `openings`：`id`、`wall`、`kind`（door/window）、`offset`（沿牆中心線從起點量到開口近端）、`width`、門的 `swing`（left/right/in）、窗的 `sill`、`height`
  - `rooms`：`code`（rooms.csv 的編碼）、`boundary`（室內淨尺寸外框）、可選 `label_at`
  - `items`：`code`（J-/FF- 編碼）、`at`（中心點）、`rotation`；尺寸自動取 joinery.csv、ffe.csv
  - `points`：`code`（M-/L- 編碼）、`at`（座標陣列，燈具每顆一點）
  完成後執行 `check_project.py`：面積差超過 5%、家具超出房間、燈具數與表格不符都會列出。
- `03_layout/options/`：未選方案保留。

## 交接
→ concept：各空間的角色與氛圍需求。
→ joinery：需定制的收納位置與粗尺寸。
→ mep：濕區位置、家電位置（冰箱、洗烘、電器櫃）。
修改已 done 的 rooms.csv 時，依依賴表將下游標 `stale`。
