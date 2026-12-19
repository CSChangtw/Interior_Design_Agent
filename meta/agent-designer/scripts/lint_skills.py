#!/usr/bin/env python3
"""檢查外掛中每個 SKILL.md 是否完整。用法：lint_skills.py <外掛根目錄>

錯誤（結束碼 1）：
  frontmatter 缺 name/description、name 與資料夾不同、description 超過 1024 字
  階段技能缺必要章節（輸入、流程、產出、交接；可用同義標題）
  引用了不存在的 ${CLAUDE_PLUGIN_ROOT}/scripts 或 shared 檔案
  內文有表情符號
提醒：沒有閘門章節、還有【待填】、description 太短（少於 40 字，不易被叫用）、技能檔超過 500 行
"""
import os, re, sys

# 必要章節：名稱 → 可接受的標題開頭
REQUIRED = {"輸入": ("輸入", "前置", "先讀", "獨立調用"), "流程": ("流程", "步驟", "第一步"),
            "產出": ("產出", "輸出"), "交接": ("交接",)}
GATE = ("閘門", "完成條件")
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2705\u2714\u274C\u2728\u2B50\u26A0\u26A1\u2753\u2757]")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = sys.argv[1]
    sk = os.path.join(root, "skills")
    if not os.path.isdir(sk):
        sys.exit(f"找不到 {sk}")
    errs, warns, n = [], [], 0
    for d in sorted(os.listdir(sk)):
        f = os.path.join(sk, d, "SKILL.md")
        if not os.path.isfile(f):
            continue
        n += 1
        s = open(f, encoding="utf-8").read()
        m = re.match(r"---\n(.*?)\n---\n", s, re.S)
        if not m:
            errs.append(f"{d}：缺 frontmatter")
            continue
        name = re.search(r"^name:\s*(.+)$", m.group(1), re.M)
        desc = re.search(r"^description:\s*(.+)$", m.group(1), re.M)
        if not name or name.group(1).strip() != d:
            errs.append(f"{d}：frontmatter name 應為 {d}")
        if not desc:
            errs.append(f"{d}：缺 description")
        else:
            L = len(desc.group(1).strip())
            if L > 1024:
                errs.append(f"{d}：description {L} 字，超過 1024")
            elif L < 40:
                warns.append(f"{d}：description 只有 {L} 字，請寫清楚何時使用")
        body = s[m.end():]
        if not d.endswith("-orchestrator"):
            heads = re.findall(r"^##\s+(\S+)", body, re.M)
            for r, alts in REQUIRED.items():
                if not any(h.startswith(alts) for h in heads):
                    errs.append(f"{d}：缺「## {r}」章節")
            if not any(h.startswith(GATE) for h in heads):
                warns.append(f"{d}：沒有「## 閘門」章節（若閘門只寫在總控也可以）")
        for ref in set(re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/((?:scripts|shared)/[\w./-]+)", body)):
            if not os.path.exists(os.path.join(root, ref)):
                errs.append(f"{d}：引用的 {ref} 不存在")
        if EMOJI.search(body):
            errs.append(f"{d}：內文有表情符號")
        todo = re.findall(r"【[^】]*】", s)
        if todo:
            warns.append(f"{d}：還有 {len(todo)} 處【待填】")
        lines = s.count("\n")
        if lines > 500:
            warns.append(f"{d}：{lines} 行，超過 500 行，考慮把細節移到 references/")
    for w in warns:
        print("提醒　" + w)
    for e in errs:
        print("錯誤　" + e)
    print(f"檢查 {n} 個技能：錯誤 {len(errs)}、提醒 {len(warns)}")
    sys.exit(1 if errs or not n else 0)


if __name__ == "__main__":
    main()
