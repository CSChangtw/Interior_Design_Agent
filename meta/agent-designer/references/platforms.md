# 跨平台安裝

技能只在 `skills/` 維護一份。各平台的設定檔與安裝包都由它產生；改技能後重跑 `platforms/build_packages.py`。
平台功能變動快：動手前先查官方文件（Claude Code plugins、openai/codex 與 openai/plugins、google-gemini/gemini-cli 的 docs、OpenAI 與 Google 說明中心），以查到的為準，並在回報附上來源。

## 1. 對照

| 平台 | 檔案 | 安裝 | 能跑腳本 | 能接 MCP |
|---|---|---|---|---|
| Claude Code | `.claude-plugin/plugin.json`、`marketplace.json`、`.mcp.json` | `/plugin marketplace add <owner>/<repo>` → `/plugin install <name>@<marketplace>`；開發時 `claude --plugin-dir <資料夾>` | 是 | 是 |
| Codex | `.codex-plugin/plugin.json`（`skills`、`mcpServers` 指向 `./.mcp.json`、`interface` 顯示資訊） | `codex plugin marketplace add <owner>/<repo>` → `codex plugin add <name>@<marketplace>` | 是 | 是 |
| Gemini CLI | `gemini-extension.json`（`contextFileName`、`mcpServers`）、`GEMINI.md`、`skills/`、`commands/*.toml` | `gemini extensions install https://github.com/<owner>/<repo>` | 是 | 是 |
| ChatGPT 技能、Claude.ai 技能 | `dist/agent-skill/<name>.zip`（單一 SKILL.md＋references＋scripts） | 設定 → 技能 → 上傳 zip | 視方案（程式執行環境） | 否 |
| ChatGPT 自訂 GPT | `dist/custom-gpt/`：instructions.md（上限 8000 字元）、對話開場、knowledge/（檔案數有上限，先查） | 建立 GPT → 貼指示、上傳知識檔、開啟程式碼解譯器 | 程式碼解譯器 | 否 |
| Gemini Gem | `dist/gemini-gem/`：instructions.md、knowledge/（檔案數少，合併成幾個 .txt） | Gemini → Gem 管理員 → 新增 → 貼指示、上傳知識檔 | 否（逐項列式手算） | 否 |

## 2. 各平台要注意的

- **路徑**：技能內寫 `${CLAUDE_PLUGIN_ROOT}/scripts/...`。Claude Code 會代入；Gemini CLI 在 `GEMINI.md` 說明等同 `${extensionPath}`；網頁包由 `build_packages.py` 換成 `scripts/`、`/mnt/data/` 等。
- **快捷指令**（Gemini CLI）：`commands/<命名空間>/<名稱>.toml`，`prompt` 欄寫要叫用哪個技能，例如 `/xa:start`、`/xa:check`。
- **網頁版沒有本機檔案**：指示中要求每完成一段就把專案資料夾壓成 zip 給使用者下載，下次上傳接續。
- **不能執行程式的平台**：指示中要求依腳本公式逐項列式手算，並標明「手算，正式報價前請在可執行腳本的環境重算」。
- **自訂 GPT 指示超過 8000 字元**：把細節移到知識檔，指示只留進入方式與共通規則。
- **SETUP.md**：每個網頁平台一份，一步一步寫（名稱、說明、指示、開場、知識檔清單、要勾的功能、圖示、分享範圍），並說明該平台不能做的事（例如不能直接操作 AutoCAD，改給 DXF）。
- **授權**：每個安裝包都附 LICENSE。

## 3. 實測

| 平台 | 方法 |
|---|---|
| Claude Code | `claude plugin validate <外掛資料夾>`；`claude --plugin-dir` 載入後確認技能清單 |
| Gemini CLI | `gemini extensions install <GitHub 網址>` 實際安裝；`gemini extensions list` 看技能與指令 |
| 單一技能包 | 解壓到暫存資料夾，在裡面執行 `scripts/init_project.py` 與 `check_project.py` |
| Codex、網頁版 | 無法在這裡實測時照實說，請使用者試一句指定的話並回報 |

`claude plugin validate` 的「缺圖示」提醒：要上架時放 512–2048 px 的方形 PNG 到 `.claude-plugin/icon.png`。
