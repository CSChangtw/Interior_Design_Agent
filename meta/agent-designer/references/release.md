# 發布與清查

## 1. GitHub repo

- repo 名稱照使用者給的寫法，**大小寫不可改**（例：`Interior_Design_Agent`）。
- 先查使用者是否已有這個 repo。沒有時請使用者建立（有工具可提供建立表單時用它）：提醒保持空白（不勾 README、.gitignore），否則第一次推送會衝突；要用免費版 GitHub Pages 就選 Public。
- 本機：`git init -b main`、`.gitignore`（`__pycache__/`、`*.pyc`、`.DS_Store`、`*.zip`）、提交、`git remote add origin`、`git push -u origin main`。網路錯誤時重試。
- 提交身分與訊息尾行依使用者環境的規定；提交訊息不寫模型名稱。
- 只有使用者要求時才開 Pull Request。

## 2. GitHub Pages

- 使用者在 repo 的 Settings → Pages 選分支與資料夾。發布來源可能是 `/`（root）或 `/docs`，兩種都要能用：
  - 根目錄放 `index.html` 轉址到 `docs/manual/`（`<meta http-equiv="refresh">` 加 `<link rel="canonical">` 與一個普通連結）。
  - 根目錄與 `docs/` 都放空的 `.nojekyll`，讓 GitHub 照原樣發布。
- 網址：`https://<owner 小寫>.github.io/<repo>/`。說明書 `…/docs/manual/`，報告 `…/docs/report/`。
- 每個頁面（含轉址頁）都要有分頁圖標與分享預覽標籤，見 documents.md 第 10 節；分享圖網址用 `curl -I` 確認回應 200 與 `image/png`。
- 推送後等部署完成，用瀏覽器打開線上網址確認：新內容在、圖片載入、manifest 與圖示可取得、離線重新整理仍可讀（說明書）。連不到 `*.github.io` 時，依環境文件請使用者允許該網域。

## 3. GitHub repo 的分享預覽

分享 github.com 網址時，網址前的圖標固定是 GitHub 的，無法改。可以換的是預覽大圖：用 `share_card.js --size github` 產生 1280×640 圖，存到 `.github/social-preview.png`，請使用者到 repo → Settings → General → Social preview 上傳（沒有 API，只能在網頁上做）。

## 4. 授權

- 選授權是使用者的決定。使用者沒指定時不要自行加；說明沒有授權檔時別人在法律上沒有重用的權利，請使用者選。
- 選 MIT 時：根目錄 `LICENSE`（標準條文，`Copyright (c) <年> <持有人>`）；Claude Code 與 Codex 的 plugin.json 寫 `"license": "MIT"`；網頁安裝包附 LICENSE；README 加「授權」一節；文件頁尾連到 LICENSE。
- README 與文件註明示範資料是估算值、專業簽證不在範圍內。

## 5. 每次發布的清單

1. 版本號同步：`.claude-plugin/plugin.json`、`marketplace.json`、`.codex-plugin/plugin.json`、`gemini-extension.json`。
2. 文件版次（封面、頁尾）與 README 對應段落。
3. 說明書 `sw.js` 的 `CACHE` 名稱加一。
4. `python3 platforms/build_packages.py` 重建 `dist/`。
5. `build.py` 重建兩份文件。
6. 分享預覽：轉址頁與文件的 og 標籤一致，分享圖已更新。
7. 檢查：`lint_skills.py`、`check_project.py examples/<示範案>`、`claude plugin validate`、`check_doc.js` 兩份文件。
8. 提交、推送、線上確認。
9. 打包給使用者：`git archive --format=zip HEAD` 產生完整專案 zip；說明書 PWA 另打一包（`docs/manual/` 全部檔案）。用檔案傳送工具交付。

## 6. 清查（使用者要求找 bug 時）

逐檔讀過所有程式，不只跑測試。常見問題：

| 類別 | 檢查 |
|---|---|
| 輸入 | 檔案不存在、空檔、壞 JSON、非物件、缺欄位、欄位空白、千分位、非數字 |
| 計算 | 除以零、合併重複編碼、版本號正規化、新舊版本相同、寫檔前先驗證 |
| 引用 | 多值欄位拆開比對、找不到時的等級是否合理、問題歸到存在的階段名稱 |
| 幾何 | 零長度、共線、少於 3 點、開口超出牆長、開口在拆除牆上、重複放置 |
| 輸出 | CSV BOM、主控台編碼、結束碼、錯誤訊息是中文且說得出下一步 |
| 網頁 | service worker 只快取成功的首頁、資源不以 HTML 冒充、搜尋無結果時方向鍵不出錯、手機溢出 |

每修一處都要有重現步驟與修正後結果。修完重跑示範案，確認輸出與修正前一致（除非修的就是輸出錯誤）。回報時用表格列「問題｜修正後」，並說明哪些因環境限制沒測。
