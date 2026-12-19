# Gemini 安裝說明

Gemini 有兩種用法，擇一即可。

## A. Gemini CLI 擴充套件（終端機）
功能最完整：15 個技能、5 個快捷指令、Python 腳本與 AutoCAD MCP 都能直接使用。

```bash
gemini extensions install https://github.com/CSChangtw/Interior_Design_Agent
```

安裝後重新啟動 Gemini CLI，用 `/skills list` 確認 15 個 interior-* 技能。快捷指令：

| 指令 | 用途 |
|---|---|
| `/idesign:start <案件描述>` | 開新案 |
| `/idesign:status` | 顯示進度看板 |
| `/idesign:check` | 一致性檢查與校審 |
| `/idesign:cost v2 --compare v1` | 預算或變更追加減 |
| `/idesign:cad` | 匯出 DXF，有 AutoCAD 時直接繪製 |

更新：`gemini extensions update interior-design-agent`

擴充套件內含 AutoCAD MCP 伺服器設定，需要先安裝 [uv](https://docs.astral.sh/uv/)。用 `/mcp` 可看到 `autocad`。Windows 上開著 AutoCAD 時它會直接操作 AutoCAD，否則只產生 DXF。

## B. Gemini 網頁版或 App：建立 Gem
1. 開啟 Gemini → Gem 管理員 → 新增 Gem。
2. **名稱**：室內設計 Agent。
3. **指示**：貼上 `instructions.md` 的全部內容。
4. **知識**：上傳 `knowledge/` 內 4 個檔案：
   - `01-interior-skills-handbook.txt`（15 段完整規則）
   - `02-project-model.txt`（資料結構、編碼、依賴表）
   - `03-scripts.txt`（預算與檢查的程式邏輯）
   - `04-sample-project.txt`（示範專案）
5. 儲存後即可在 Gem 清單中使用；也可以分享給同事。

Gem 不能連 AutoCAD，也不能產生 DXF；需要 CAD 圖檔時改用 Gemini CLI 或 ChatGPT。

Gem 不會保存專案檔案。每完成一個段落，Gem 會輸出更新後的 CSV，請存到 Google 試算表或本機；下次貼回或上傳即可接續。
