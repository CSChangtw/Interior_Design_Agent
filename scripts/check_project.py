#!/usr/bin/env python3
"""統一模型一致性檢查。用法: check_project.py <專案>   回傳碼: 0=無阻擋, 1=有阻擋"""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import STAGES, read_table, load_project, num
from plan_geom import check_plan

issues = []


def add(level, area, msg):
    issues.append((level, area, msg))


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    p = sys.argv[1]
    if not os.path.isfile(os.path.join(p, "project.json")):
        sys.exit(f"{p} 不是專案資料夾（找不到 project.json）。請先執行 init_project.py。")
    proj = load_project(p)
    T = {k: read_table(p, k) for k in ["rooms", "finishes", "lighting", "joinery", "mep", "register", "ffe", "prices"]}

    # 1 編碼唯一
    all_codes = {}
    for key, rows in T.items():
        if key == "prices":
            continue
        for r in rows:
            c = r.get("code", "")
            if not c:
                add("阻擋", key, "有列缺少 code")
            elif c in all_codes:
                add("阻擋", key, f"編碼重複：{c}（亦見於 {all_codes[c]}）")
            else:
                all_codes[c] = key

    # 2 room_id 存在
    rooms = {r["code"]: r for r in T["rooms"]}
    if not rooms:
        add("阻擋", "rooms", "rooms.csv 為空：layout 尚未建立空間主檔")
    for key in ["finishes", "lighting", "joinery", "mep", "ffe"]:
        for r in T[key]:
            if r.get("room_id") and r["room_id"] not in rooms:
                add("阻擋", key, f"{r['code']} 引用不存在的空間 {r['room_id']}")

    # 3 每空間地/牆/頂/踢腳 + 照明
    if T["finishes"]:
        for rid, room in rooms.items():
            surf = {r.get("surface", "") for r in T["finishes"] if r.get("room_id") == rid}
            lack = [s for s in ["floor", "wall", "ceiling", "skirting"] if s not in surf]
            if lack:
                add("重要", "finishes", f"{rid} {room.get('name','')} 缺：{', '.join(lack)}")

    for r in T["finishes"]:  # 不論是否掛在空間下，每列都要有數量
        if r.get("code") and num(r.get("area_m2")) <= 0:
            add("阻擋", "finishes", f"{r['code']} 數量(area_m2)為 0，無法計價")
    if T["lighting"]:
        lit = {r.get("room_id") for r in T["lighting"]}
        for rid in rooms:
            if rid not in lit:
                add("重要", "lighting", f"{rid} {rooms[rid].get('name','')} 沒有任何燈具")
        for r in T["lighting"]:
            if not r.get("circuit"):
                add("重要", "lighting", f"{r['code']} 未指定迴路")

    # 4 帶電櫃體/燈具迴路 → 機電點位
    linked = set()
    for r in T["mep"]:
        linked |= {x.strip() for x in r.get("linked_code", "").split("|") if x.strip()}
    circuits_in_mep = {c.strip() for r in T["mep"] for c in r.get("circuit", "").split("|") if c.strip()}
    for r in T["joinery"]:
        if r.get("power", "").upper() == "Y" and r["code"] not in linked:
            add("阻擋", "mep", f"{r['code']} {r.get('item','')} 需要電源，但機電點位未連結")
        if r.get("access_panel", "").upper() == "Y" and "檢修" not in r.get("notes", "") + r.get("hardware", ""):
            add("建議", "joinery", f"{r['code']} 有檢修口，建議在 notes 註明尺寸與位置")
    if T["mep"]:
        lit_circuits = {c.strip() for r in T["lighting"] for c in r.get("circuit", "").split("|") if c.strip()}
        for c in sorted(lit_circuits - circuits_in_mep):
            add("重要", "mep", f"照明迴路 {c} 在機電點位表中沒有對應開關/迴路")
    for r in T["mep"]:
        for x in r.get("linked_code", "").split("|"):
            if x.strip() and x.strip() not in all_codes:
                add("阻擋", "mep", f"{r['code']} linked_code 指向不存在的 {x.strip()}")

    # 5 天花高度 vs 櫃體高度
    for r in T["joinery"]:
        room = rooms.get(r.get("room_id"))
        if room and num(room.get("ceiling_h_mm")) and num(r.get("h_mm")) > num(room["ceiling_h_mm"]):
            add("阻擋", "joinery", f"{r['code']} 高 {r['h_mm']} 超過 {room['code']} 天花高 {room['ceiling_h_mm']}")

    # 6 圖紙引用
    for r in T["register"]:
        for x in r.get("source_codes", "").split("|"):
            if x.strip() and x.strip() not in all_codes and x.strip() not in rooms:
                add("阻擋", "drawings", f"{r['code']} 引用不存在的編碼 {x.strip()}")

    # 7 BOQ 涵蓋
    priced = set()
    for r in T["prices"]:
        if r.get("code") in priced:
            add("重要", "cost", f"unit_prices.csv 編碼重複：{r['code']}（只會採用最後一列）")
        priced.add(r.get("code"))
    mep_sys = {c[4:] for c in priced if c.startswith("MEP-")}
    for key in ["finishes", "lighting", "joinery", "mep", "ffe"]:
        for r in T[key]:
            c = r["code"]
            if not c or c in priced or (key == "ffe" and r.get("unit_price")) or (key == "mep" and r.get("system") in mep_sys):
                continue
            add("重要", "cost", f"{c} 沒有單價，BOQ 會漏列")
    boqs = sorted(glob.glob(os.path.join(p, "12_cost", "boq_*.csv")))
    if T["prices"] and not boqs:
        add("建議", "cost", "尚未產生 BOQ，請執行 cost_calc.py")

    # 8 平面幾何（有 03_layout/plan.json 才檢查）
    check_plan(p, add)

    # 9 階段
    st = proj.get("stages", {})
    for s in STAGES:
        if st.get(s) == "stale":
            add("重要", "orchestrator", f"階段 {s} 為 stale，需依上游變更重做")
    open_changes = [c for c in proj.get("changes", []) if c.get("status") == "open"]
    if open_changes:
        add("建議", "orchestrator", f"{len(open_changes)} 筆變更尚未關閉")

    # 報告
    order = {"阻擋": 0, "重要": 1, "建議": 2}
    issues.sort(key=lambda x: order[x[0]])
    n = {k: sum(1 for i in issues if i[0] == k) for k in order}
    print(f"# 一致性檢查：{proj.get('name','')} {proj.get('version','')}")
    print(f"阻擋 {n['阻擋']} / 重要 {n['重要']} / 建議 {n['建議']}\n")
    print("| 等級 | 負責技能 | 問題 |\n|---|---|---|")
    for lvl, area, msg in issues:
        print(f"| {lvl} | interior-{ {'rooms': 'layout', 'plan': 'layout', 'register': 'drawings', 'prices': 'cost'}.get(area, area) } | {msg} |")
    if not issues:
        print("| — | — | 未發現問題 |")
    sys.exit(1 if n["阻擋"] else 0)


if __name__ == "__main__":
    main()
