# 室內設計 Agent（interior-design-agent）

一個 Claude Code 外掛，包含 **15 個技能，每個技能管一段**。
**完整專案從總控（orchestrator）進入；只改一個衣櫃，也可以直接調用對應技能。**

## 架構

```
                         ┌──────────────────────────┐
     使用者 ───────────► │  interior-orchestrator   │  階段 / 版本 / 閘門 / 交接 / 依賴失效
                         └────────────┬─────────────┘
                                      │ 調度
  ┌──────────┬──────────┬─────────────┼──────────┬──────────────┐
  ▼          ▼          ▼             ▼          ▼              ▼
brief ─► survey ─► layout ─► concept ─► visualization（可選）
                        │          ├─► finishes ─┐
                        │          ├─► lighting ─┼─► mep ─► drawings ─┐
                        │          ├─► joinery ──┘                    ├─► cost ─► review ─► delivery
                        │          └─► ffe ───────────────────────────┘
                        ▼
              ┌───────────────────────────────────────────────┐
              │  統一專案模型（project.json + 各階段 CSV）    │  ← 每個技能只讀寫這份資料
              └───────────────────────────────────────────────┘
```

## 15 個技能

| # | 技能 | 負責內容 | 主要產出 |
|---|---|---|---|
| 1 | interior-orchestrator | 總控：組織階段、版本、輸入和交接 | project.json、進度看板 |
| 2 | interior-brief | 需求：使用需求、功能優先級、預算範圍、任務書 | brief.md |
| 3 | interior-survey | 現況：原始圖紙、測量、照片、保留構件 | survey.md、existing.csv |
| 4 | interior-layout | 平面：分區、家具、收納、動線，記錄取捨 | layout.md、**rooms.csv** |
| 5 | interior-concept | 概念：空間概念、色彩和材料方向 | concept.md、palette.csv |
| 6 | interior-visualization | 表現：按已定的幾何、材料、家具做空間表現 | prompts.md、renders/ |
| 7 | interior-finishes | 材料：牆地頂材料、鋪裝、踢腳、交接收口 | finishes.csv |
| 8 | interior-lighting | 照明：燈位、燈具、控制分組、活動場景 | lighting.csv |
| 9 | interior-joinery | 定制：櫃體、木作、五金、電源與檢修 | joinery.csv |
| 10 | interior-mep | 機電：空調、新風、給排水、電氣與安裝空間 | mep_points.csv |
| 11 | interior-drawings | 圖紙：從統一模型出平面、立剖、節點和圖集 | register.csv、圖檔 |
| 12 | interior-ffe | 軟裝：家具、燈飾、窗簾、地毯、飾品規格與採購 | ffe.csv |
| 13 | interior-cost | 預算：工程量、損耗、金額與變更費用 | boq_vX.csv、cost_vX.md |
| 14 | interior-review | 校審：核對空間、圖紙、清單、預算 | review_vX.md |
| 15 | interior-delivery | 交付：圖紙清單、交底、送樣、變更與交付紀錄 | transmittal、handover、samples、changes |

## 三個關鍵設計

1. **單一資料來源**：`rooms.csv` 是唯一的空間主檔；材料、燈具、櫃體、機電、軟裝都用編碼（F/L/J/M/FF）互相引用。圖紙、效果圖、預算都只能從這些表產生，不能自己創造新資料。
2. **交接與依賴失效**：每個技能完成時都會寫一筆交接紀錄；改動上游資料時，依依賴表把受影響的下游標成 `stale`（詳見 `shared/PROJECT_MODEL.md`）。
3. **用腳本做確定性的工作**：算錢與對表由程式處理，不讓模型心算。
   - `scripts/init_project.py`：建立專案骨架
   - `scripts/cost_calc.py`：計算 BOQ（含損耗、管理費、稅、預備金），並用 `--compare` 算出變更的追加減
   - `scripts/check_project.py`：一致性檢查（編碼唯一、room_id 存在、地牆頂與踢腳是否齊全、需要電的櫃體有沒有對應機電點位、櫃高是否超過天花、圖紙引用的編碼是否存在、BOQ 是否涵蓋所有項目）

## 安裝（Claude、ChatGPT、Gemini）

技能內容只在 `skills/` 維護一份，各平台的安裝包由 `platforms/build_packages.py` 產生到 `dist/`。

| 平台 | 安裝方式 | 說明 |
|---|---|---|
| **Claude Code** | `/plugin marketplace add CSChangtw/Interior_Design_Agent`<br>`/plugin install interior-design-agent@cschangtw-aec` | 15 個技能＋腳本 |
| **Codex**（OpenAI） | `codex plugin marketplace add CSChangtw/Interior_Design_Agent`<br>`codex plugin add interior-design-agent@cschangtw-aec` | 15 個技能＋腳本＋AutoCAD MCP |
| **Gemini CLI** | `gemini extensions install https://github.com/CSChangtw/Interior_Design_Agent` | 15 個技能＋腳本＋快捷指令 `/idesign:*`＋AutoCAD MCP |
| **ChatGPT 技能** | 上傳 `dist/agent-skill/interior-design-agent.zip` | 單一技能包，含 15 段規則與腳本 |
| **ChatGPT 自訂 GPT** | 依 `dist/custom-gpt/SETUP.md` 建立 | 指示＋9 個知識檔，用 Code Interpreter 執行腳本 |
| **Gemini Gem** | 依 `dist/gemini-gem/SETUP.md` 建立 | 指示＋4 個知識檔 |
| **Claude.ai 技能** | 上傳 `dist/agent-skill/interior-design-agent.zip` | 同 ChatGPT 技能包 |

本機開發也可以直接載入：`claude --plugin-dir ./interior-design-agent`。

修改 `skills/` 後重新產生安裝包：
```bash
python3 platforms/build_packages.py
```

## AutoCAD 連接（MCP）

圖紙技能可以把平面配置直接畫進 AutoCAD，使用社群開發的 [AutoCAD MCP Pro](https://github.com/U-C4N/Autocad-MCP)（MIT 授權，固定 1.8.1 版）。Claude Code、Codex、Gemini CLI 版已內含設定（`.mcp.json`、`gemini-extension.json`），伺服器名稱 `autocad`。

- 需要 [uv](https://docs.astral.sh/uv/)。Windows 上開著 AutoCAD（完整版）時直接操作 AutoCAD；沒有 AutoCAD 時改產生 DXF。AutoCAD LT 沒有 COM 介面，請用 DXF。
- 平面座標的來源是 `03_layout/plan.json`（牆、門窗、空間外框、家具與點位，單位 mm），名稱與尺寸仍取自各 CSV。
- 不用 MCP 也能出圖：

```bash
python3 scripts/cad_export.py examples/sample-apartment
# → 10_drawings/cad/D-A-103.dxf、.svg、plan_spec.json、overlay.json
```

- 匯出的是示意圖，不是施工圖；只在新圖或副本上工作，業主原始 DWG 只讀不改。
- 不想啟用時，在 Claude Code 的 `/mcp` 停用 `autocad`。
- SketchUp、Revit、Archicad、3ds Max、Rhino 等軟體的 MCP 現況與接入原則（統一模型為準、先有交換檔、編碼貫穿、預設只讀、寫入後回讀驗證等）整理在 `shared/SOFTWARE_INTEGRATION.md`，技能接觸外部軟體前會先讀它。

詳見說明書第 12 章；接入其他設計軟體的原則見 `shared/SOFTWARE_INTEGRATION.md`。

## 使用範例

- 「我要裝修一間 28 坪的兩房，幫我從頭規劃」→ 總控：依序 brief → survey → …
- 「主臥衣櫃加寬到 3 米，裡面要充電插座」→ 直接用 interior-joinery，接著由 mep 補點位、cost 算追加減
- 「送審前幫我檢查一次」→ interior-review
- 「把平面配置畫到 AutoCAD」→ interior-drawings：檢查 plan.json → 匯出 → 經 MCP 在 AutoCAD 繪製

## 示範專案 `examples/sample-apartment`

已實際跑過「只改一個衣櫃」的情境：
1. J-03 衣櫃 2400→3000，加充電插座 → `check_project.py` 回報 阻擋「J-03 需要電源，但機電點位未連結」
2. 補上 M-E-07 點位 → 檢查通過
3. `cost_calc.py --version v2 --compare v1` → 衣櫃 +16,000、插座 +1,800，直接工程差額 **+17,800**

> 機電部分屬於室內設計層級的整合與點位規劃，不等同技師簽證設計。單價為示範用的估算值。

## 技術報告

《室內設計 Agent 規劃設計》（IDA-TR-2026-01）說明需求、設計原則、系統架構、資料模型、計算與檢核、CAD 接入、跨平台部署與驗證結果。

線上版：<https://cschangtw.github.io/Interior_Design_Agent/docs/report/>（單一 HTML 檔，圖片以 base64 內嵌，可直接開啟或列印）

原始檔在 `docs/report-src/`：`template.html`（內文）、`figs.html`（圖的原稿）、`img/`。修改後執行 `python3 docs/report-src/build.py`，輸出 `docs/report/index.html`。

## 使用說明書（PWA）

`docs/manual/` 是一份可以安裝、離線也能閱讀的說明書。用任何靜態伺服器開啟即可：
```bash
cd docs/manual && python3 -m http.server 8080   # 瀏覽器開 http://localhost:8080
```
線上版：<https://cschangtw.github.io/Interior_Design_Agent/>（GitHub Pages，`main` 分支；發布來源選 `/`（root）或 `/docs` 都會自動轉到說明書）。部署後可從瀏覽器「安裝 App」。（直接雙擊開啟 index.html 可以閱讀，但沒有離線與安裝功能。）

### 修改說明書
原始檔在 `docs/manual-src/`：`template.html`（內文）、`img/`（圖片）、`mockups.html`（終端機畫面與流程圖的原稿）。修改後執行：
```bash
python3 docs/manual-src/build.py   # 圖片以 base64 內嵌，輸出 docs/manual/index.html
```
發布新版時，請把 `docs/manual/sw.js` 裡的快取名稱（ida-manual-v12）加一號。

## 設計 Agent 的技能 `meta/agent-designer`

本專案的開發流程整理成一個可重複使用的技能：給它一個領域的工作流程（例如一張「N 個技能」的流程圖），就能依同樣做法產出可安裝的多技能 Agent。

- 流程：需求拆解 → 規格檔 `agent.json` → 產生外掛骨架 → 撰寫技能 → 腳本 → 示範案例與全流程模擬 → 使用說明書（PWA）→ 技術報告 → 跨平台安裝包 → MCP 接入 → GitHub 發布 → 清查。
- 工具：`scaffold_agent.py`（由規格產生外掛骨架，含三個平台設定檔、總控與各階段技能、通用檢查腳本）、`lint_skills.py`（檢查技能檔）、`new_doc.py`（說明書與報告骨架，六項版面要求已內建）、`check_doc.js`（五種螢幕寬度的版面與體例檢查）。
- 安裝：把 `meta/agent-designer` 複製到 `~/.claude/skills/`，或上傳 `agent-designer.skill`。
- 本資料夾不在 `skills/` 下，安裝室內設計 Agent 時不會一起載入。

## 授權

本專案以 [MIT 授權](LICENSE) 釋出。示範專案的單價為估算值，機電內容不能取代技師簽證設計，詳見說明書第 11 章。
