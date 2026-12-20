---
name: agent-designer
description: 把一個專業領域的工作流程（例如一張「N 個技能」的流程圖、一份作業 SOP、一串階段清單）設計開發成可安裝的多技能 AI Agent 外掛，並一路做到示範案例、使用說明書（PWA）、技術報告、跨平台安裝包、設計軟體 MCP 接入、GitHub 發布與程式清查。只要使用者說「設計開發 XX Agent」「把這張流程圖做成 Agent／技能」「依附圖的 N 個技能做一個外掛」「幫我做一套 Claude／ChatGPT／Gemini 都能裝的專業助理」，或要替土木、建築、室內設計、機電、營造、估價等工程領域做 AI 助理、技能包、說明書與技術報告時，都要使用本技能，即使沒有明講「Agent」或「技能」。
---

# agent-designer 設計 Agent

把一個領域的工作流程做成可安裝、可驗證、可發布的多技能 Agent。
做法來自 interior-design-agent（室內設計 15 技能）的完整開發過程，
參考實作在 https://github.com/CSChangtw/Interior_Design_Agent 。
下文的 `<本技能>` 指本檔所在的資料夾；腳本只用 Python 標準函式庫，`check_doc.js` 另需 Node.js 與 Playwright。

整件事最重要的觀念只有三個，後面每一步都是為了守住它們：

1. **一份資料**：全案只有一個專案資料夾。每個實體只在一張表定義一次，其他表用編碼引用。圖、報告、預算都從表產生，不另存副本。這樣改一處，其他地方才能跟著算出來。
2. **算的交給程式**：數量、金額、一致性檢查用腳本算，語言模型只負責判斷與溝通。模型心算會錯，而且錯了不易察覺；腳本結果可以重現。
3. **每一步可以驗證**：每個階段有閘門，每個腳本有邊界測試，每份文件有版面檢查。交付時說得出「怎麼確認是對的」。

## 工作流程總覽

| # | 階段 | 產出 | 細節 |
|---|---|---|---|
| 1 | 需求與拆解 | `agent.json` 規格檔 | 本檔「1」 |
| 2 | 產生骨架 | 外掛資料夾 | `scripts/scaffold_agent.py` |
| 3 | 撰寫技能 | 每個 `SKILL.md` | `references/architecture.md` |
| 4 | 確定性腳本 | 計算、檢查、匯出 | `references/architecture.md`「腳本」 |
| 5 | 示範案例與全流程模擬 | `examples/` | `references/sample-and-simulation.md` |
| 6 | 使用說明書（PWA） | `docs/manual/` | `references/documents.md` |
| 7 | 技術報告 | `docs/report/` | `references/documents.md` |
| 8 | 跨平台安裝 | Claude Code、Codex、Gemini CLI、ChatGPT、Gemini Gem | `references/platforms.md` |
| 9 | 設計軟體接入（MCP） | `.mcp.json`、接入原則 | `references/mcp.md` |
| 10 | 發布 | GitHub repo、Pages、授權 | `references/release.md` |
| 11 | 清查 | 修正後的程式與文件 | `references/release.md`「清查」 |

使用者常常一次只要其中一段（例如「再寫一份技術報告」「加 ChatGPT 版」）。先判斷他要哪一段、前面的產出是否已經存在，從那裡接著做，不必從頭跑。每段做完就交付一次並簡短回報，讓使用者能及早改方向。

## 1. 需求與拆解

使用者通常給一張流程圖或一串技能名稱。先從圖中讀出，再補問缺的部分（能從圖推得的就不要問）：

- **領域與範圍**：例如「住宅室內裝修設計」。也寫下**不做的事**（技師簽證、法規審查等），之後每份文件都要標明。
- **階段**：每個階段一個技能。為每個階段寫下：中文名、英文 id、輸入、產出檔、閘門（進下一步前必須成立的條件）、上游依賴。
- **總控**：另加一個 `<prefix>-orchestrator`，管理階段順序、閘門、版本、交接；使用者只改一項時可以不經總控、直接叫對應技能。
- **資料表**：哪些實體需要一張表（空間、材料、設備、構件…），每張表的欄位、編碼前綴（如 R-、F-、L-）、由哪個階段負責。
- **引用規則**：哪張表的哪一欄必須在哪張表找得到（例：材料的 room_id 要在空間表裡），違反時屬於哪一級（阻擋／重要／建議）。
- **要算的東西**：工程量、損耗、金額、變更追加減…，這些一定寫成腳本。

把結果寫成 `agent.json`，格式照 `assets/agent.example.json`。依賴只能指向前面的階段，才不會出現循環。
用 `python3 scripts/scaffold_agent.py agent.json --validate` 檢查。

規格定下來後，用一張表跟使用者確認階段與閘門，再進下一步。這是後面所有檔案的基礎，改起來代價最小的時候就是現在。

## 2. 產生骨架

```
python3 <本技能>/scripts/scaffold_agent.py agent.json <外掛資料夾>
```

會產生：三個平台的設定檔（`.claude-plugin/`、`.codex-plugin/`、`gemini-extension.json` 與 `GEMINI.md`）、
總控與每個階段的 `SKILL.md`（固定章節、內容待填）、`shared/PROJECT_MODEL.md`、`shared/agent_spec.json`、
四支通用腳本（`init_project`、`check_project`、`mark_stale`、`common`）、網頁版打包程式 `platforms/build_packages.py`、MIT `LICENSE`、README。

骨架中所有【】都是待填處。`scripts/lint_skills.py <外掛資料夾>` 會列出還剩幾處。

## 3. 撰寫技能

每個 `SKILL.md` 的寫法見 `references/architecture.md`。要點：

- description 寫「何時使用」，包含使用者會說的話與關鍵字，寫得積極一點，技能才會在對的時候被叫用。
- 內文固定章節：輸入、流程、實務數值、產出格式、閘門、交接、不做的事。
- **實務數值**是技能的價值所在：常用尺寸、規範值、損耗率、照度、單位與計價習慣（如台灣系統櫃以「尺」計價）。寫具體數字並註明出處或「經驗值」。
- 路徑一律寫 `${CLAUDE_PLUGIN_ROOT}/scripts/...`，打包網頁版時會自動換掉。
- 改上游資料前，先用 `mark_stale.py --dry-run` 列出受影響的下游，經使用者同意才標記。

寫完執行 `lint_skills.py`，錯誤要清到 0。

## 4. 確定性腳本

通用的檢查（編碼必填、不重複、前綴、引用存在、數值大於 0、階段狀態）由 `check_project.py` 依 `agent_spec.json` 自動做。
領域專屬的規則寫進 `domain_checks()`，例如「衣櫃需要電源，但機電表沒有對應插座」。
計算類腳本（預算、工程量、變更比較）依領域另寫，規則見 `references/architecture.md`「腳本」。
只用標準函式庫，讓使用者不必安裝套件。

每支腳本都要用邊界輸入測過：檔案不存在、空檔、格式錯誤、非數字、重複編碼、版本號相同。錯誤時要印出看得懂的中文說明並以結束碼 1 離開，不能丟出一大段 traceback。

## 5. 示範案例與全流程模擬

做一個虛構但合理的示範案，所有階段都要有產出，`check_project.py` 最後是阻擋 0、重要 0。
過程中刻意安排一次「變更」（例如加寬衣櫃並加插座），展示：檢查先擋下缺漏 → 補上 → 算出追加金額。
這個案例同時是說明書附錄與技術報告驗證章的素材，所有數字都要來自實際執行結果。詳見 `references/sample-and-simulation.md`。

## 6–7. 使用說明書與技術報告

兩份文件用同一套版面，規格寫在 `references/documents.md`。使用者對版面有六項固定要求，一律照做：

1. 不同平台自適應調整版面（桌機、筆電、平板、手機）
2. 手機浮標目錄、筆桌電左側目錄
3. 以 base64 嵌入解說圖與螢幕模擬圖
4. 專業名詞寶藍色粗體、重點與注意事項橙紅色粗體、連結網址紫色、程式碼棕色
5. 去 AI 味
6. 頁首左側：「AI土建工程應用•操作手冊」（說明書）或「AI土建工程應用•技術報告」（報告）

建立骨架：

```
python3 <本技能>/scripts/new_doc.py manual docs/manual-src --title "X Agent 使用說明書" --code XA-OM-2026-01 --short "X Agent"
python3 <本技能>/scripts/new_doc.py report docs/report-src --title "X Agent 規劃設計" --code XA-TR-2026-01
```

骨架已內建版面、配色、目錄、搜尋、深色模式、放大圖；說明書另有 PWA（manifest、service worker、安裝按鈕）。
填好內文與圖片後執行各自的 `build.py`，再用 `node <本技能>/scripts/check_doc.js docs/manual/index.html` 檢查：分頁圖標與分享預覽、五種寬度不溢出、目錄形式正確、圖片都是 base64、圖表編號連續、沒有表情符號。

兩份文件的首頁要互相連結（按鈕與頁尾各一處）。每個頁面都要有分頁圖標與分享預覽（og 標籤與 1200×630 分享圖，用 `scripts/share_card.js` 產生），使用者把網址貼到 LINE、Facebook 時才會出現圖標、標題與圖片；做法見 `references/documents.md` 第 10 節。文件編號與版次是暫定的，交付時告訴使用者可以換成他們自己的編號規則。

## 8. 跨平台

同一套技能要能裝在 Claude Code、Codex、Gemini CLI，以及 ChatGPT、Gemini 網頁版。
設定檔已由骨架產生；網頁版執行 `python3 platforms/build_packages.py` 產生 `dist/`。
各平台的安裝方式、限制與實測方法見 `references/platforms.md`。能在本機實測的（Claude Code、Gemini CLI）一定要實測；不能測的（網頁版）要在回報中說明。

## 9. 設計軟體接入（MCP）

領域若有常用的繪圖或建模軟體，先查該軟體的 MCP 現況（原廠或社群、版本、授權），再決定接法。
通用原則見 `references/mcp.md`：統一模型為唯一資料來源、每種軟體都要有不靠 MCP 的交換檔、物件名稱帶編碼、預設只讀、寫入後回讀驗證、固定版本號。
沒有那套軟體可以實測時，照實告訴使用者哪些沒測、請他在自己的電腦上試哪一句。

## 10–11. 發布與清查

GitHub repo、Pages、授權、版本號、提交訊息、打包的做法與清查清單見 `references/release.md`。重點：

- repo 名稱照使用者給的大小寫，不自行改。repo 不存在時請使用者建立（空的，不加 README）。
- 每次發布前：版本號同步（三個平台設定檔、文件版次）、說明書 service worker 快取名稱加一、重建 `dist/` 與文件、跑所有檢查。
- 推上去後用瀏覽器打開線上網址確認是新版，再回報。

## 回報方式

使用者以繁體中文（台灣）溝通。每次交付：

- 先一句話講結果，再用短段落或表格說明做了什麼；用使用者的語言，不用內部代號。
- 寫明驗證方式與結果（例如「五種寬度都沒有溢出」「檢查結果阻擋 0」）。沒測到的照實說。
- 暫定的東西（編號、示範單價、虛構業主）明確標出。
- 檔案路徑與線上網址列在最後。
