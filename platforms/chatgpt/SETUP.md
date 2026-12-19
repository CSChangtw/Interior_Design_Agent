# ChatGPT 安裝說明

ChatGPT 有兩種用法，擇一即可。

## A. 技能（Skills）
適用於已開放「技能」功能的方案。

1. 下載 `dist/agent-skill/interior-design-agent.zip`。
2. ChatGPT → 設定 → 技能（Skills）→ 上傳或新增技能，選擇這個 zip。
3. 在對話中描述需求即可，例如「我要裝修 28 坪兩房，從需求開始規劃」。

技能包內含 15 段規則（`references/`）與 4 支腳本（`scripts/`），ChatGPT 會在需要時讀取。

## B. 自訂 GPT
適用於可建立 GPT 的方案。

1. ChatGPT → 探索 GPT → 建立 → 設定（Configure）。
2. **名稱**：室內設計 Agent；**說明**：住宅室內設計 15 段工作流程，含預算與一致性檢查。
3. **指示**：貼上 `instructions.md` 的全部內容。
4. **對話開場**：貼上 `conversation-starters.md` 中的四行。
5. **知識**：上傳 `knowledge/` 內全部 9 個檔案：
   - `interior-skills-handbook.md`（15 段完整規則）
   - `PROJECT_MODEL.md`（資料結構、編碼、依賴表）
   - `common.py`、`plan_geom.py`、`init_project.py`、`cost_calc.py`、`check_project.py`、`cad_export.py`
   - `sample-apartment.zip`（示範專案）
6. **功能**：勾選「程式碼解譯器與資料分析（Code Interpreter）」；網頁搜尋、圖像生成可依需要勾選。
7. **圖示**：上傳 `docs/manual/icon-512.png`。
8. 儲存，選擇分享範圍（僅自己／知道連結者／GPT 商店）。

## AutoCAD
ChatGPT 不能連到你電腦上的 AutoCAD。GPT 會用 `cad_export.py` 產生 DXF 給你下載，在 AutoCAD 開啟後另存 DWG 即可。要讓 AI 直接操作 AutoCAD，請改用 Claude Code、Codex 或 Gemini CLI（見說明書第 12 章）。

## 專案資料怎麼保存
ChatGPT 的對話檔案不會永久保存。每完成一個段落，GPT 會把專案資料夾壓成 zip 給你下載；下次在新對話上傳這個 zip，就能接續作業。
