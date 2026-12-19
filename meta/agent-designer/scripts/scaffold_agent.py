#!/usr/bin/env python3
"""依 agent 規格檔產生可安裝的多技能外掛骨架。

用法：
  python3 scaffold_agent.py <agent.json> <輸出資料夾> [--force]
  python3 scaffold_agent.py <agent.json> --validate      只檢查規格

規格格式見 assets/agent.example.json。產出：
  .claude-plugin/plugin.json、marketplace.json   Claude Code
  .codex-plugin/plugin.json                       Codex
  gemini-extension.json、GEMINI.md               Gemini CLI
  skills/<prefix>-orchestrator/SKILL.md 與每個階段的 SKILL.md（固定章節，內容待填）
  shared/agent_spec.json、shared/PROJECT_MODEL.md
  scripts/common.py、init_project.py、check_project.py、mark_stale.py
  platforms/build_packages.py                     ChatGPT／Gemini 網頁版安裝包
  LICENSE（MIT）、README.md、.gitignore
只用標準函式庫。
"""
import json, os, re, shutil, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "..", "assets", "plugin")


def validate(spec):
    errs = []
    for k in ("name", "title", "prefix", "stages"):
        if not spec.get(k):
            errs.append(f"缺少 {k}")
    if errs:
        return errs
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", spec["name"]):
        errs.append("name 只能用小寫英數與連字號，例如 interior-design-agent")
    if not re.fullmatch(r"[a-z0-9]+", spec["prefix"]):
        errs.append("prefix 只能用小寫英數，例如 interior")
    ids = [s.get("id", "") for s in spec["stages"]]
    for i, s in enumerate(spec["stages"]):
        sid = s.get("id", "")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", sid):
            errs.append(f"第 {i + 1} 個階段 id「{sid}」格式不對")
        if sid == "orchestrator":
            errs.append("階段 id 不可叫 orchestrator（總控會自動產生）")
        for k in ("label", "gate"):
            if not s.get(k):
                errs.append(f"階段 {sid} 缺少 {k}")
        for d in s.get("deps", []):
            if d not in ids:
                errs.append(f"階段 {sid} 依賴不存在的階段 {d}")
            elif ids.index(d) >= i:
                errs.append(f"階段 {sid} 依賴 {d}，但 {d} 排在它後面（依賴必須指向前面的階段，才不會形成循環）")
    dup = {x for x in ids if ids.count(x) > 1}
    if dup:
        errs.append("階段 id 重複：" + "、".join(sorted(dup)))
    tables = spec.get("tables", {})
    paths = [t.get("path") for t in tables.values()]
    for k, t in tables.items():
        if not t.get("path") or not t.get("header"):
            errs.append(f"資料表 {k} 缺 path 或 header")
        if t.get("stage") and t["stage"] not in ids:
            errs.append(f"資料表 {k} 的 stage「{t['stage']}」不存在")
    if len(set(paths)) != len(paths):
        errs.append("兩個資料表用了同一個 path")
    for r in spec.get("refs", []) + spec.get("positive", []):
        if r.get("table") not in tables:
            errs.append(f"規則引用不存在的資料表 {r.get('table')}")
            continue
        if r.get("column") not in tables[r["table"]].get("header", "").split(","):
            errs.append(f"規則欄位 {r['table']}.{r.get('column')} 不在表頭")
        if "to" in r and r["to"] not in tables:
            errs.append(f"引用目標資料表 {r['to']} 不存在")
        if r.get("level", "重要") not in ("阻擋", "重要", "建議"):
            errs.append(f"規則等級 {r.get('level')} 應為 阻擋／重要／建議")
    return errs


def w(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def jw(path, obj):
    w(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


PATH_NOTE = ("> 路徑：`${CLAUDE_PLUGIN_ROOT}` 指外掛根目錄，即本檔所在資料夾往上兩層"
             "（`skills/<技能>/SKILL.md` → 根目錄）。Claude Code 會自動代入；其他平台請換成實際路徑。")


def stage_skill(spec, s, nxt):
    p = spec["prefix"]
    outs = "\n".join(f"- `{o}`" for o in s.get("outputs", [])) or "- 【產出檔】"
    ins = "、".join(f"`{i}`" for i in s.get("inputs", [])) or "【上游檔案】"
    handoff = "、".join(f"{p}-{n}" for n in nxt) or f"{p}-orchestrator"
    return f"""---
name: {p}-{s['id']}
description: {spec['domain'] if spec.get('domain') else spec['title']}的「{s['label']}」階段。當使用者要{s.get('triggers', '【觸發情境】')}時使用。【補上產出物與會用到的關鍵字，讓技能在對的時候被叫用】
---

# {p}-{s['id']} {s['label']}

{PATH_NOTE}

## 輸入
{ins}。缺少時先說缺什麼、向使用者要，不自行假設。

## 流程
1. 【步驟：讀哪些表、問使用者什麼、依什麼規範或經驗值決定】
2. 【需要數字的地方寫明公式或交給腳本，不在對話裡心算】
3. 【完成後執行 `python3 ${{CLAUDE_PLUGIN_ROOT}}/scripts/check_project.py <專案>`】

## 實務數值
【這一段的常用尺寸、規範值、損耗率或經驗法則，附出處或註明「經驗值」】

## 產出格式
{outs}

【每個檔的欄位或章節範例；表格寫表頭與一列範例】

## 閘門
{s['gate']}

## 交接
完成後把 `project.json.stages.{s['id']}` 設為 `done`，在 `handoffs` 記一筆（from、to、檔案、待辦），交給：{handoff}。
修改本階段已完成的資料時，先執行 `python3 ${{CLAUDE_PLUGIN_ROOT}}/scripts/mark_stale.py <專案> {s['id']} --dry-run`，把受影響的下游告訴使用者，經同意再正式標記。

## 不做的事
- 不改其他階段的資料表；需要時交接給該技能。
- 【本領域的專業簽證、法規審查等界線】
"""


def orchestrator(spec):
    p = spec["prefix"]
    rows = "\n".join(
        f"| {i + 1} | {s['label']} | {p}-{s['id']} | {', '.join(s.get('deps', [])) or '—'} | {s['gate']} |"
        for i, s in enumerate(spec["stages"]))
    n = len(spec["stages"])
    return f"""---
name: {p}-orchestrator
description: {spec['title']}總控。當使用者要從頭做一個案子、接手或延續某案、問現在做到哪、改了某處要更新哪些，或需求跨兩個以上階段時使用。負責階段順序、閘門、版本與交接，並調度其他 {n} 個 {p}-* 技能。只改單一項目時不必經過總控，直接用對應技能。
---

# {p}-orchestrator 總控

{PATH_NOTE}

## 先讀
`${{CLAUDE_PLUGIN_ROOT}}/shared/PROJECT_MODEL.md`：資料夾、資料表、編碼、交接與依賴。

## 啟動
1. 找專案資料夾（含 `project.json`）。沒有就執行：
   `python3 ${{CLAUDE_PLUGIN_ROOT}}/scripts/init_project.py <資料夾> --name "<案名>"`
2. 讀 `project.json`，用一張表報告：各階段狀態、目前版本、未關閉的變更、最後一筆交接。

## 階段與閘門

| # | 階段 | 技能 | 上游 | 閘門（進下一步前必須成立） |
|---|---|---|---|---|
{rows}

## 調度規則
- 一次只推進一個閘門；閘門未過時，說明缺什麼並詢問使用者，不硬往下做。
- 執行某階段時載入該技能，依其指示做，不在總控裡代做細節。
- 使用者要改某處時：執行 `mark_stale.py <專案> <階段> --dry-run` 列出受影響階段，經同意後正式標記，再依序重跑。
- 隨時可跑 `check_project.py <專案>` 看一致性；有「阻擋」就不進下一階段。

## 版本
版本號存在 `project.json.version`（v1、v2…）。使用者確認方案、送審前、交付前、交付後的任何變更都升版；舊版產出另存不覆蓋，並在 `decisions` 記升版原因。

## 每次回合結束
輸出進度看板：階段｜狀態｜下一步｜待使用者決定的事項。
"""


def project_model(spec):
    p = spec["prefix"]
    stages = "\n".join(f"- `{s.get('dir', s['id'])}/`：{s['label']}（{p}-{s['id']}）" for s in spec["stages"])
    tables = "\n".join(
        f"| `{t['path']}` | {k} | {t.get('prefix', '—')} | `{t['header']}` |" for k, t in spec.get("tables", {}).items())
    refs = "\n".join(f"- `{r['table']}.{r['column']}` → `{r['to']}.code`（{r.get('level', '重要')}）"
                     for r in spec.get("refs", [])) or "- 【尚未定義】"
    deps = "\n".join(f"- {s['id']} ← {', '.join(s.get('deps', [])) or '—'}" for s in spec["stages"])
    return f"""# 統一專案模型

全案只有一份資料。每個實體只在一張表定義一次，其他表以 `code` 引用，不複製內容。
圖面、報告、預算都由這些表產生；表格與產出不一致時，以表格為準。

## 資料夾
- `project.json`：名稱、版本、各階段狀態（todo／doing／done／stale）、decisions、changes、handoffs
{stages}

## 資料表

| 路徑 | 鍵 | 編碼前綴 | 表頭 |
|---|---|---|---|
{tables}

CSV 一律 UTF-8 含 BOM（Excel 直接開不亂碼）。多值欄位用 `|` 分隔。

## 引用規則（check_project.py 會檢查）
{refs}

## 依賴（mark_stale.py 依此找下游）
{deps}

## 交接紀錄
`handoffs` 每筆：`{{"date","from","to","files","todo"}}`。
## 變更紀錄
`changes` 每筆：`{{"id","date","item","codes","from","to","cost_delta","status"}}`。
"""


MIT = """MIT License

Copyright (c) {year} {holder}

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit(__doc__)
    try:
        with open(args[0], encoding="utf-8-sig") as f:
            spec = json.load(f)
    except (OSError, ValueError) as e:
        sys.exit(f"讀不到規格檔：{e}")
    errs = validate(spec)
    if errs:
        sys.exit("規格有誤：\n" + "\n".join("- " + e for e in errs))
    if "--validate" in sys.argv:
        print(f"規格正確：{len(spec['stages'])} 個階段、{len(spec.get('tables', {}))} 張資料表")
        return
    if len(args) < 2:
        sys.exit("請指定輸出資料夾")
    out = args[1]
    if os.path.exists(os.path.join(out, "skills")) and "--force" not in sys.argv:
        sys.exit(f"{out}/skills 已存在；確定要覆蓋骨架請加 --force（已填內容的 SKILL.md 會被蓋掉）")

    name, p = spec["name"], spec["prefix"]
    owner, repo = spec.get("owner", "【owner】"), spec.get("repo", "【repo】")
    ver = spec.get("version", "0.1.0")
    repo_url = f"https://github.com/{owner}/{repo}"
    site = f"https://{owner.lower()}.github.io/{repo}/"
    desc = spec.get("description", spec["title"])
    author = {"name": owner, "url": f"https://github.com/{owner}"}

    jw(os.path.join(out, ".claude-plugin", "plugin.json"), {
        "name": name, "version": ver, "description": desc, "author": author,
        "license": "MIT", "repository": repo_url, "homepage": site})
    jw(os.path.join(out, ".claude-plugin", "marketplace.json"), {
        "name": f"{owner.lower()}-agents", "description": f"{owner} 的 AI Agent 外掛", "owner": author,
        "plugins": [{"name": name, "source": "./", "description": desc, "version": ver}]})
    jw(os.path.join(out, ".codex-plugin", "plugin.json"), {
        "name": name, "version": ver, "description": desc, "author": author,
        "homepage": site, "repository": repo_url, "license": "MIT", "skills": "./skills/",
        "interface": {"displayName": spec["title"], "shortDescription": desc[:60],
                      "developerName": owner, "category": "Productivity",
                      "capabilities": ["Read", "Write"], "websiteURL": site}})
    jw(os.path.join(out, "gemini-extension.json"), {
        "name": name, "version": ver, "description": desc, "contextFileName": "GEMINI.md"})
    skills_list = "\n".join(f"- `{p}-{s['id']}`：{s['label']}" for s in spec["stages"])
    w(os.path.join(out, "GEMINI.md"), f"""# {spec['title']}

技能在 `skills/` 下，每個資料夾一個 `SKILL.md`。完整案子從 `{p}-orchestrator` 開始；只改一項時直接用對應技能。
技能檔中的 `${{CLAUDE_PLUGIN_ROOT}}` 代表本擴充的根目錄（`${{extensionPath}}`）。

{skills_list}
""")

    stages = spec["stages"]
    w(os.path.join(out, "skills", f"{p}-orchestrator", "SKILL.md"), orchestrator(spec))
    for s in stages:
        nxt = [t["id"] for t in stages if s["id"] in t.get("deps", [])]
        w(os.path.join(out, "skills", f"{p}-{s['id']}", "SKILL.md"), stage_skill(spec, s, nxt))

    jw(os.path.join(out, "shared", "agent_spec.json"), spec)
    w(os.path.join(out, "shared", "PROJECT_MODEL.md"), project_model(spec))
    for f in ("common.py", "init_project.py", "check_project.py", "mark_stale.py"):
        os.makedirs(os.path.join(out, "scripts"), exist_ok=True)
        shutil.copy(os.path.join(TPL, "scripts", f), os.path.join(out, "scripts", f))
    os.makedirs(os.path.join(out, "platforms"), exist_ok=True)
    shutil.copy(os.path.join(TPL, "platforms", "build_packages.py"), os.path.join(out, "platforms", "build_packages.py"))

    w(os.path.join(out, "LICENSE"), MIT.format(year=datetime.date.today().year, holder=owner))
    w(os.path.join(out, ".gitignore"), "__pycache__/\n*.pyc\n.DS_Store\n*.zip\n")
    if not os.path.exists(os.path.join(out, "README.md")):
        w(os.path.join(out, "README.md"), f"""# {spec['title']}

{desc}

## 技能
- `{p}-orchestrator`：總控
{skills_list}

## 安裝
- Claude Code：`claude --plugin-dir ./{name}`，或 `/plugin marketplace add {owner}/{repo}` 後 `/plugin install {name}`
- Gemini CLI：`gemini extensions install {repo_url}`
- Codex：見 `.codex-plugin/plugin.json`

## 授權
MIT
""")
    n = len(stages) + 1
    print(f"已產生 {out}：{n} 個技能、{len(spec.get('tables', {}))} 張資料表、4 支腳本、三個平台的設定檔與網頁版打包程式")
    print("下一步：逐一填寫 skills/*/SKILL.md 中的【】，並在 scripts/check_project.py 的 domain_checks() 加領域檢查")


if __name__ == "__main__":
    main()
