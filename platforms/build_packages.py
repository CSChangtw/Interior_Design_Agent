#!/usr/bin/env python3
"""由 skills/ 產生各平台安裝包，輸出到 dist/。

  dist/agent-skill/interior-design-agent.zip  單一技能包（ChatGPT「技能」、Claude.ai 等支援 Agent Skills 的平台）
  dist/custom-gpt/                            ChatGPT 自訂 GPT：指示、對話開場、知識檔
  dist/gemini-gem/                            Gemini Gem：指示、知識檔

技能內容只在 skills/ 維護；修改後重新執行本腳本即可。
"""
import io, os, re, shutil, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
HERE = os.path.dirname(os.path.abspath(__file__))

ORDER = ["orchestrator", "brief", "survey", "layout", "concept", "visualization", "finishes",
         "lighting", "joinery", "mep", "drawings", "ffe", "cost", "review", "delivery"]
ZH = dict(orchestrator="總控", brief="需求", survey="現況", layout="平面", concept="概念",
          visualization="表現", finishes="材料", lighting="照明", joinery="定制", mep="機電",
          drawings="圖紙", ffe="軟裝", cost="預算", review="校審", delivery="交付")
SCRIPTS = ["common.py", "plan_geom.py", "init_project.py", "cost_calc.py", "check_project.py", "cad_export.py"]
PATH_NOTE = re.compile(r"\n> 路徑：`\$\{CLAUDE_PLUGIN_ROOT\}`[^\n]*\n")


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)


def skill(k):
    """回傳 (description, body)；body 已去除 frontmatter 與路徑註記。"""
    s = read(os.path.join(ROOT, "skills", f"interior-{k}", "SKILL.md"))
    m = re.match(r"---\n(.*?)\n---\n", s, re.S)
    desc = re.search(r"^description:\s*(.+)$", m.group(1), re.M).group(1).strip()
    body = PATH_NOTE.sub("\n", s[m.end():]).strip() + "\n"
    return desc, body


def localize(body, scripts_prefix, model_path, sw_path=None):
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/scripts/", scripts_prefix)
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/shared/PROJECT_MODEL.md", model_path)
    body = body.replace("${CLAUDE_PLUGIN_ROOT}/shared/SOFTWARE_INTEGRATION.md",
                        sw_path or f"{model_path} 末尾的「設計軟體接入原則」")
    return body


def model_with_integration():
    """網頁版知識檔數量有限：把軟體接入原則附在資料模型之後。"""
    return (read(os.path.join(ROOT, "shared", "PROJECT_MODEL.md")).rstrip() + "\n\n---\n\n"
            + read(os.path.join(ROOT, "shared", "SOFTWARE_INTEGRATION.md")))


def handbook(scripts_prefix, model_path, title):
    parts = [f"# {title}\n",
             "本手冊收錄室內設計 Agent 的 15 個技能。每節是一個技能的完整工作規則：何時使用、輸入、流程、產出格式、交接對象。\n",
             "## 目錄\n"]
    for i, k in enumerate(ORDER):
        parts.append(f"{i:02d}. interior-{k}（{ZH[k]}）")
    parts.append("")
    for i, k in enumerate(ORDER):
        desc, body = skill(k)
        body = localize(body, scripts_prefix, model_path)
        body = re.sub(r"^# ", "## ", body, count=1)
        body = re.sub(r"^## (?!\d)", "### ", body, flags=re.M)
        body = re.sub(r"^### (interior-)", r"## \1", body, count=1, flags=re.M)
        parts.append(f"\n---\n\n<!-- 技能 {i:02d} -->\n{body}\n**何時使用：**{desc}\n")
    return "\n".join(parts)


# ---------- 1. 單一技能包（Agent Skills 標準） ----------
def build_agent_skill():
    out = os.path.join(DIST, "agent-skill")
    shutil.rmtree(out, ignore_errors=True)
    rows = []
    for k in ORDER:
        desc, _ = skill(k)
        first = desc.split("。")[0]
        rows.append(f"| {ZH[k]} | `references/{k}.md` | {first} |")
    skill_md = f"""---
name: interior-design-agent
description: 室內設計 Agent。住宅室內設計從需求、現況、平面、概念、效果圖、材料、照明、定制櫃體、機電、施工圖、軟裝、預算、校審到交付的全流程工作規則，以及預算與一致性檢查腳本。當使用者要規劃裝修、整理需求、做平面配置、選材料燈具、設計衣櫃等櫃體、排機電點位、出圖、估價、算變更追加減、檢查圖表一致性或整理交付包時使用。
---

# 室內設計 Agent

15 個段落各有一份工作規則，放在 `references/`。**執行任一段落前，先讀該段的規則檔**，依其流程與產出格式作業；不要憑印象代做。

## 進入方式
- 完整專案或跨兩個以上段落：先讀 `references/orchestrator.md`（總控），由總控依閘門逐段推進。
- 只改單一項目（例如一個衣櫃、一組燈）：直接讀對應段落的規則檔，完成後依 `references/PROJECT_MODEL.md` 的依賴表通知受影響的段落。

## 段落與規則檔
| 段落 | 規則檔 | 負責 |
|---|---|---|
{chr(10).join(rows)}

所有段落共用同一個專案資料夾，結構、編碼、交接與依賴表見 `references/PROJECT_MODEL.md`。與 AutoCAD、SketchUp、Revit 等設計軟體交換資料時，依 `references/SOFTWARE_INTEGRATION.md`。

## 腳本（在可執行 Python 的環境使用）
- 建立專案：`python3 scripts/init_project.py <資料夾> --name "<案名>"`
- 計算預算：`python3 scripts/cost_calc.py <資料夾> --version v1`；變更追加減加 `--compare v1`
- 一致性檢查：`python3 scripts/check_project.py <資料夾>`（有「阻擋」級問題時回傳 1）
- CAD 匯出：`python3 scripts/cad_export.py <資料夾>`（由 `03_layout/plan.json` 產生 DXF、SVG 與 AutoCAD MCP 規格檔，見 `references/drawings.md`）

路徑以本技能資料夾為基準。若環境不能執行程式，依 `references/cost.md` 的公式逐項列式計算，並註明為手算。

## 共通規則
- 空間編號只在 `rooms.csv` 定義；材料 F、燈具 L、櫃體 J、機電 M、軟裝 FF 以編碼互相引用，編碼不可重複。
- 預算與檢查交給腳本，不心算；單價缺漏要列出，不得自行假設為 0 以外的數字而不標示。
- 結構、機電技師簽證、消防不在範圍內，遇到時標示「需技師確認」。
- 尺寸看不清楚標示「待現場確認」，不推測。
"""
    files = {"SKILL.md": skill_md,
             "references/PROJECT_MODEL.md": read(os.path.join(ROOT, "shared", "PROJECT_MODEL.md")),
             "references/SOFTWARE_INTEGRATION.md": read(os.path.join(ROOT, "shared", "SOFTWARE_INTEGRATION.md"))}
    for k in ORDER:
        desc, body = skill(k)
        files[f"references/{k}.md"] = f"> 何時使用：{desc}\n\n" + localize(body, "scripts/", "references/PROJECT_MODEL.md", "references/SOFTWARE_INTEGRATION.md")
    for s in SCRIPTS:
        files[f"scripts/{s}"] = read(os.path.join(ROOT, "scripts", s))
    files["LICENSE"] = read(os.path.join(ROOT, "LICENSE"))
    folder = os.path.join(out, "interior-design-agent")
    for rel, txt in files.items():
        write(os.path.join(folder, rel), txt)
    zpath = os.path.join(out, "interior-design-agent.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in sorted(files):
            z.write(os.path.join(folder, rel), f"interior-design-agent/{rel}")
    return zpath


def sample_zip(dst):
    src = os.path.join(ROOT, "examples", "sample-apartment")
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, fs in os.walk(src):
            for f in sorted(fs):
                p = os.path.join(base, f)
                z.write(p, os.path.join("sample-apartment", os.path.relpath(p, src)))


def sample_text():
    src = os.path.join(ROOT, "examples", "sample-apartment")
    out = ["# 示範專案：信義區 28 坪兩房（虛擬案例）\n",
           "以下為示範專案資料夾內每個檔案的完整內容，可作為格式範本。\n"]
    for base, _, fs in sorted(os.walk(src)):
        for f in sorted(fs):
            p = os.path.join(base, f)
            rel = os.path.relpath(p, src)
            lang = "json" if f.endswith(".json") else ("csv" if f.endswith(".csv") else "")
            out.append(f"\n## {rel}\n\n```{lang}\n{read(p).rstrip()}\n```\n")
    return "\n".join(out)


# ---------- 2. ChatGPT 自訂 GPT ----------
def build_custom_gpt():
    out = os.path.join(DIST, "custom-gpt")
    shutil.rmtree(out, ignore_errors=True)
    kn = os.path.join(out, "knowledge")
    write(os.path.join(kn, "interior-skills-handbook.md"),
          handbook("/mnt/data/", "PROJECT_MODEL.md", "室內設計 Agent 技能手冊（ChatGPT 版）"))
    write(os.path.join(kn, "PROJECT_MODEL.md"), model_with_integration())
    for s in SCRIPTS:
        shutil.copy(os.path.join(ROOT, "scripts", s), os.path.join(kn, s))
    sample_zip(os.path.join(kn, "sample-apartment.zip"))
    for f in ("instructions.md", "conversation-starters.md", "SETUP.md"):
        shutil.copy(os.path.join(HERE, "chatgpt", f), os.path.join(out, f))
    return out


# ---------- 3. Gemini Gem ----------
def build_gem():
    out = os.path.join(DIST, "gemini-gem")
    shutil.rmtree(out, ignore_errors=True)
    kn = os.path.join(out, "knowledge")
    write(os.path.join(kn, "01-interior-skills-handbook.txt"),
          handbook("scripts/", "02-project-model.txt", "室內設計 Agent 技能手冊（Gemini 版）"))
    write(os.path.join(kn, "02-project-model.txt"), model_with_integration())
    scripts = ["# 室內設計 Agent 腳本原始碼\n\n可執行 Python 時，將下列檔案存成同一資料夾中的同名檔案後執行；不能執行時，依程式邏輯逐項列式計算。\n"]
    for s in SCRIPTS:
        scripts.append(f"\n\n######## 檔案：scripts/{s} ########\n\n" + read(os.path.join(ROOT, "scripts", s)))
    write(os.path.join(kn, "03-scripts.txt"), "".join(scripts))
    write(os.path.join(kn, "04-sample-project.txt"), sample_text())
    for f in ("instructions.md", "SETUP.md"):
        shutil.copy(os.path.join(HERE, "gemini", f), os.path.join(out, f))
    return out


if __name__ == "__main__":
    for name, fn in (("單一技能包", build_agent_skill), ("自訂 GPT", build_custom_gpt), ("Gemini Gem", build_gem)):
        p = fn()
        print(f"{name}: {os.path.relpath(p, ROOT)}")
    for d in ("custom-gpt", "gemini-gem"):
        n = len(read(os.path.join(DIST, d, "instructions.md")))
        print(f"{d}/instructions.md：{n} 字元")
