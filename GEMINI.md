# 室內設計 Agent（Gemini CLI 擴充套件）

本擴充套件提供 15 個室內設計技能（`skills/interior-*`），依作業階段分工。

## 路徑對應
技能內文中的 `${CLAUDE_PLUGIN_ROOT}` 指**本擴充套件的根目錄**（通常是 `~/.gemini/extensions/interior-design-agent/`），也就是各 `SKILL.md` 所在資料夾往上兩層。執行腳本時請把它換成實際路徑，例如：

```
python3 ~/.gemini/extensions/interior-design-agent/scripts/check_project.py ./我的專案
```

## 使用原則
- 完整專案從 `interior-orchestrator` 開始；只改單一項目（例如一個衣櫃）時直接啟用對應技能。
- 所有技能共用同一個專案資料夾，規則見 `shared/PROJECT_MODEL.md`。
- 預算與一致性檢查一律執行 `scripts/` 內的 Python 腳本，不要心算。
- 快捷指令：`/idesign:start`、`/idesign:status`、`/idesign:check`、`/idesign:cost`。
