#!/usr/bin/env python3
"""一致性檢查。用法：check_project.py <專案>
問題分三級：阻擋（不可進下一階段）、重要（交付前要處理）、建議。
結束碼：有阻擋時 1，否則 0。
通用規則由 shared/agent_spec.json 的 tables、refs、positive 驅動；
領域專屬的規則寫在 domain_checks()。"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import SPEC, STAGES, TABLES, load_project, num, read_table

LEVELS = ["阻擋", "重要", "建議"]


def domain_checks(project, rows, add):
    """領域專屬檢查（例：衣櫃需要電源但沒有插座點位）。add(level, stage, msg)。"""
    pass


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    project = sys.argv[1]
    data = load_project(project)
    issues = []

    def add(level, stage, msg):
        issues.append((level, stage, msg))

    rows = {k: read_table(project, k) for k in TABLES}
    stage_of = {k: t.get("stage", "") for k, t in TABLES.items()}

    # 1. 編碼：必填、不重複、前綴
    for k, t in TABLES.items():
        seen = {}
        for i, r in enumerate(rows[k], 2):
            c = r.get("code", "")
            if "code" not in t["header"].split(","):
                break
            if not c:
                add("阻擋", stage_of[k], f"{t['path']} 第 {i} 列缺 code")
                continue
            if c in seen:
                add("重要", stage_of[k], f"{t['path']} 編碼重複：{c}（第 {seen[c]}、{i} 列）")
            seen.setdefault(c, i)
            if t.get("prefix") and not c.startswith(t["prefix"]):
                add("建議", stage_of[k], f"{t['path']} {c} 不符前綴 {t['prefix']}")

    # 2. 引用：欄位值必須存在於目標表（可用 | 分隔多值）
    for ref in SPEC.get("refs", []):
        codes = {r.get("code") for r in rows.get(ref["to"], [])}
        for r in rows.get(ref["table"], []):
            for v in filter(None, (x.strip() for x in r.get(ref["column"], "").split("|"))):
                if v not in codes:
                    add(ref.get("level", "重要"), stage_of.get(ref["table"], ""),
                        f"{TABLES[ref['table']]['path']} {r.get('code', '')} 的 {ref['column']}={v} 在 {ref['to']} 找不到")

    # 3. 數值必須大於 0
    for pos in SPEC.get("positive", []):
        for r in rows.get(pos["table"], []):
            v = num(r.get(pos["column"]))
            if v is None or v <= 0:
                add(pos.get("level", "重要"), stage_of.get(pos["table"], ""),
                    f"{TABLES[pos['table']]['path']} {r.get('code', '')} 的 {pos['column']} 應大於 0（現為「{r.get(pos['column'], '')}」）")

    # 4. 階段狀態
    st = data.get("stages", {})
    for s in STAGES:
        if st.get(s) == "stale":
            add("重要", s, f"階段 {s} 標為 stale，需重做")
    for s in SPEC["stages"]:
        if st.get(s["id"]) == "done":
            for d in s.get("deps", []):
                if st.get(d) not in ("done",):
                    add("重要", s["id"], f"{s['id']} 已完成，但上游 {d} 狀態為 {st.get(d, '未設定')}")

    domain_checks(project, rows, add)

    issues.sort(key=lambda x: (LEVELS.index(x[0]), STAGES.index(x[1]) if x[1] in STAGES else 99))
    for lv in LEVELS:
        for _, s, m in (i for i in issues if i[0] == lv):
            print(f"[{lv}] {s or '-'}　{m}")
    cnt = {lv: sum(1 for i in issues if i[0] == lv) for lv in LEVELS}
    print("結果：" + "、".join(f"{lv} {cnt[lv]}" for lv in LEVELS))
    sys.exit(1 if cnt["阻擋"] else 0)


if __name__ == "__main__":
    main()
