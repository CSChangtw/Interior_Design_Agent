# 設計軟體接入原則（MCP 與交換檔）

本文件規定各技能如何與外部設計軟體交換資料。適用於已接入的 AutoCAD，也適用於日後接入的 SketchUp、Revit、3ds Max 等。軟體現況以 2026 年 12 月為準；版本與授權條件常變動，使用前請查原廠文件。

## 1. 臺灣室內裝修設計常用軟體與 MCP 現況

依業界常見分工整理，實際組合依公司而定。

| 軟體 | 常見用途 | MCP 現況 | 本外掛的用法 | 不靠 MCP 的交換格式 |
|---|---|---|---|---|
| AutoCAD | 平面、立面、施工圖（2D 主力） | 原廠 MCP 為技術預覽，只支援 Autodesk 自家助理；社群 AutoCAD MCP Pro 可用 | 已接入（`.mcp.json` 的 `autocad`），見 interior-drawings | DXF、DWG |
| AutoCAD LT | 同上，較便宜的 2D 版本 | 無 COM 介面，上述社群伺服器不能直接操作 | 用 DXF | DXF、DWG |
| SketchUp | 3D 建模、提案、量體 | 原廠 Trimble 連接器（Claude 專用，在雲端工作階段建模，免費存 30 個模型）；社群有桌面版伺服器 | 提案量體、視角確認（interior-visualization） | SKP、DAE、OBJ |
| 3ds Max（V-Ray、Corona） | 效果圖 | 原廠 MCP 隨 3ds Max 2027.3 推出技術預覽；另有多個社群伺服器 | 效果圖場景（interior-visualization） | FBX、OBJ |
| Enscape、D5 Render、Lumion | 即時渲染、動畫 | 未見可由外部 AI 呼叫的 MCP | 經 SketchUp／Revit 同步，或匯入模型檔 | 依建模軟體 |
| Revit | BIM（商空、較大型案、建築端協作） | 原廠 Revit Public MCP Server 技術預覽（Revit 2027.2 以上，分讀取、寫入、實驗三組工具） | 讀取建築模型、房間、門窗（interior-survey） | IFC、RVT |
| Archicad | BIM | 原廠 MCP（Archicad 30，限 Collaborate、Max 訂閱）；社群 Tapir 系列 | 同 Revit | IFC、PLN |
| Rhino | 曲面、異形木作、造型天花 | McNeel 推出 Rhino MCP Platform（Rhino 8.19 以上，資訊來自第三方整理，待原廠確認）；社群 rhinomcp | 異形木作與天花（interior-joinery） | 3DM、DXF |
| 系統櫃拆單、雲端設計平台（如酷家樂） | 系統櫃設計、拆單、報價 | 未見公開 MCP | 以 CSV／XLSX 與 joinery.csv 對應 | CSV、XLSX |
| Excel、Google 試算表 | 估價、報價單、追加減 | 各 AI 平台提供雲端硬碟或試算表連接器（依平台而定） | 匯出 BOQ（interior-cost） | CSV、XLSX |
| Photoshop | 效果圖後製、材料板 | 本文件未查證 | 不接入；只交付圖檔 | PNG、JPG、PSD |

## 2. 通用原則

### 2.1 統一模型是唯一資料來源
- 設計軟體是**輸出端**（依表格畫圖、建模）或**讀取端**（從既有圖讀出現況），不是新的資料來源。
- 在軟體裡做的修改，要回寫到統一模型才算數。回寫流程：讀出 → 列差異表（編碼、原值、新值）→ 使用者確認 → 修改 CSV 或 plan.json → 重新匯出。
- 不允許在軟體裡改尺寸而表格不變。check_project.py 通過的才是有效版本。

### 2.2 先有交換檔，再談 MCP
- 每一種軟體都要有不靠 MCP 的交付方式（表 1 最後一欄）。MCP 不通、版本不符、使用者在網頁版 AI 上時，仍能交付檔案。
- MCP 用來省下重複操作，不是唯一出路。

### 2.3 編碼貫穿所有軟體
- 圖層、群組、元件、材質、圖塊的名稱帶上統一模型的編碼，才能雙向對應與算量：

| 統一模型 | AutoCAD | SketchUp | 3ds Max | Revit／Archicad |
|---|---|---|---|---|
| R01 空間 | 文字＋A-AREA-IDEN 圖層 | 群組 `R01_玄關` | 圖層 `R01` | Room 編號 `R01` |
| J-03 櫃體 | I-CASE 圖層，圖塊 `J-03` | 元件 `J-03_衣櫃` | 物件 `J-03` | Family 參數 `IDA_Code=J-03` |
| F-FL-01 材料 | 填充圖例 `F-FL-01` | 材質 `F-FL-01` | 材質 `F-FL-01` | Material `F-FL-01` |
| L-02 燈具 | E-LITE 圖層，圖塊 `L-02` | 元件 `L-02` | 燈光 `L-02_01…` | Family 參數 `IDA_Code=L-02` |

- 讀取別人的圖時，找不到編碼的物件列為「未對應」，不自行指派。

### 2.4 單位、原點、高程一致
- 一律 mm；平面原點與 plan.json 相同；完成地坪 FL±0 為 Z=0。
- 匯入前先確認軟體的單位設定：SketchUp 樣板可能是英吋，Revit 內部單位是英尺，3ds Max 的系統單位要和顯示單位一致。單位錯誤時面積會差上百倍，匯入後先量一段已知尺寸核對。

### 2.5 讀寫分級，預設只讀
| 等級 | 內容 | 條件 |
|---|---|---|
| 讀取 | 查詢圖元、房間、面積、截圖 | 預設允許 |
| 新建 | 在新檔或副本上繪製、建模 | 確認輸出路徑後允許 |
| 修改 | 改動既有檔案 | 使用者明確同意；先備份；確認目前開啟的是哪個檔 |
- 業主或建築師提供的原始檔只讀不改。
- 寫入一次一批（例如一個圖層、一個房間），每批之後回讀確認，方便復原。

### 2.6 官方優先，固定版本
- 有原廠 MCP 時優先使用；原廠只支援自家助理或尚未開放時，才考慮社群伺服器。
- 社群伺服器接入前檢查：授權、最近維護時間、是否能執行任意腳本（AutoLISP、MaxScript、Ruby、Python）、資料是否上傳到外部。
- 設定檔固定版本號（例如 `autocad-mcp-pro==1.8.1`），升級前在測試專案上跑過再改。

### 2.7 最小權限與資料保護
- 只開需要的工具組（例如 AutoCAD 只開 `core,arch`）；能限制路徑就限制在專案資料夾。
- 能執行任意腳本的工具，每次使用前說明要執行什麼。
- 雲端連接器會把模型或檔案存到廠商雲端。業主姓名、地址、門牌等個資不寫進模型名稱與檔名；需要時先取得業主同意。

### 2.8 寫入後一定回讀驗證
- 每次寫入後回讀：圖元數、圖層、面積、截圖，與統一模型比對。差異超過容許值（面積 5%、尺寸 10 mm）要回報。
- 回報「已完成」時附上證據（回讀結果或截圖）。工具沒有回應、回傳錯誤時照實說明，不推測結果。

### 2.9 授權與成本要事先講
- 原廠 MCP 常綁定特定版本或訂閱（Revit 2027.2 以上、Archicad Collaborate／Max、SketchUp 免費存檔上限）。開始前告訴使用者需要什麼版本與費用，記錄在 `project.json.decisions`。

### 2.10 依平台選擇接入方式
| AI 平台 | 本機 MCP（軟體裝在自己電腦） | 雲端連接器 | 交換檔 |
|---|---|---|---|
| Claude Code、Codex、Gemini CLI | 可 | 依平台 | 可 |
| Claude、ChatGPT 桌面或網頁版 | 桌面版部分支援 | 可（在連接器目錄啟用） | 可 |
| Gemini Gem | 不可 | 不可 | 只能輸出 CSV 文字 |

### 2.11 圖面責任不轉移
- 由 AI 產生或修改的圖面與模型都是設計草稿。送審、施工、簽證仍由設計師與相關技師檢核負責。

## 3. 各技能會用到的軟體

| 技能 | 讀取 | 輸出 |
|---|---|---|
| interior-survey | AutoCAD（DWG）、Revit／Archicad（建築模型） | survey.md、existing.csv、plan.json 初稿 |
| interior-layout | — | plan.json（座標）；需要時交 AutoCAD 繪製 |
| interior-visualization | SketchUp、3ds Max 場景 | 效果圖提示、視角；模型依 plan.json 與各表建立 |
| interior-joinery | 系統櫃拆單平台、Rhino（異形） | joinery.csv；拆單結果回寫 |
| interior-drawings | — | AutoCAD（DXF、DWG、PDF） |
| interior-cost | — | Excel、Google 試算表（BOQ、報價） |

## 4. 接入新軟體的步驟
1. 查原廠是否有 MCP；記下版本需求、授權、是否上傳雲端。
2. 決定交換檔格式與命名對應（2.3 表）。
3. 在 `.mcp.json`（Claude Code、Codex）與 `gemini-extension.json`（Gemini CLI）加入伺服器設定，固定版本。
4. 在對應技能的 SKILL.md 寫明：何時用、讀寫等級、回讀驗證方式、失敗時改用哪種交換檔。
5. 用 `examples/sample-apartment` 實測：建立、回讀、與表格比對、故意製造一個錯誤確認會被抓到。
6. 更新說明書第 12 章的軟體表。
