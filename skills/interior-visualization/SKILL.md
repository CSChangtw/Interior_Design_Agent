---
name: interior-visualization
description: 室內效果圖與空間表現。當使用者要效果圖、3D 渲染、AI 生圖提示詞、視角規劃、或「讓我看看這個空間長怎樣」時使用。只能按已確定的幾何、材料、家具做表現，不可自行發明設計。
---

# interior-visualization 表現：按確定的幾何、材料、家具做空間表現

> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。

> 外部軟體：與設計軟體交換資料（MCP 或交換檔）時，依 `${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md` 的原則：統一模型為準、預設只讀、寫入後回讀驗證、物件名稱帶編碼。

## 鐵律
表現是**呈現決定**，不是**做決定**。圖中每個元素都必須能追溯到編碼（room_id / F / L / J / FF）。缺資料時**不得腦補**，應列出缺漏並退回對應技能，或在說明中明確標示「暫定」。

## 輸入
`rooms.csv`、`layout.md`、`concept.md`、`palette.csv`、`finishes.csv`、`lighting.csv`、`joinery.csv`、`ffe.csv`（有幾份用幾份）。

## 流程
1. **視角規劃**：每空間 1–2 個視角：站位、朝向、鏡頭（建議 24–28mm 等效）、視高 1500–1600mm、要呈現的重點。
2. **場景清單（Scene Spec）**：逐項列出畫面中的元素與其編碼、尺寸、材質、顏色 HEX、燈光情境（取自 lighting 的 scene）。
3. **生成提示詞**：依工具撰寫（中英雙語），結構：空間類型 → 視角 → 幾何與比例 → 材料（逐項）→ 家具（逐項）→ 光線（時段、色溫、情境）→ 風格 → 負面提示（不得出現的元素，如未設計的吊燈、錯誤窗數）。
4. **若有生圖/建模工具**：依提示詞產圖存 `renders/`，檔名 `<room_id>_<view>_vX.png`。
5. **一致性自檢**：窗/門數量與位置、梁位、天花高度、材料、燈具類型是否與資料一致；不一致即標記。

## 產出
- `05_visualization/prompts.md`：視角表 + 每視角 Scene Spec + 提示詞 + 自檢結果。
- `05_visualization/renders/`

## 交接
→ 使用者確認的視覺回饋若牽涉設計改動，交回 orchestrator 走變更（不在表現階段直接改設計）。
