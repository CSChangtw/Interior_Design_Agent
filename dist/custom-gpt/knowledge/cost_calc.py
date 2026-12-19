#!/usr/bin/env python3
"""由統一模型計算工程量清單（BOQ）與變更費用。
用法: cost_calc.py <專案> --version v2 [--compare v1] [--mgmt 0.05] [--tax 0.05] [--contingency 0.08]
"""
import argparse, csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_table, num, load_project

CATS = [("finishes", "材料"), ("lighting", "照明"), ("joinery", "定制"), ("mep", "機電"), ("ffe", "軟裝")]


def build(project):
    prices = {r["code"]: r for r in read_table(project, "prices")}
    rows, missing = [], []
    for key, cat in CATS:
        for r in read_table(project, key):
            code = r["code"]
            if key == "finishes":
                base = num(r.get("area_m2"))
                loss = num(r.get("loss_rate"))
                qty = round(base * (1 + loss), 2)
                desc = f'{r.get("material","")} {r.get("spec","")}'.strip()
            elif key == "mep":
                base, loss, qty = 1, 0, 1
                desc = f'{r.get("system","")} {r.get("item","")}'.strip()
            else:
                base = num(r.get("qty"), 1)
                loss, qty = 0, base
                desc = r.get("item") or r.get("type") or ""
            price_row = prices.get(code) or (prices.get("MEP-" + r.get("system", "")) if key == "mep" else None)
            if price_row:
                unit, up = price_row.get("unit", ""), num(price_row.get("unit_price"))
                src = price_row.get("source", "")
            elif key == "ffe" and r.get("unit_price"):
                unit, up, src = "件", num(r["unit_price"]), "軟裝表"
            else:
                unit, up, src = r.get("unit", ""), 0.0, "缺單價"
                missing.append(code)
            rows.append({"category": cat, "code": code, "room_id": r.get("room_id", ""),
                         "description": desc, "unit": unit, "base_qty": base, "loss_rate": loss,
                         "qty": qty, "unit_price": up, "amount": round(qty * up), "source": src})
    for code, p in prices.items():
        if code.startswith("W-"):
            q = num(p.get("qty", 1), 1)
            rows.append({"category": "工項", "code": code, "room_id": "", "description": p.get("item", ""),
                         "unit": p.get("unit", "式"), "base_qty": q, "loss_rate": 0, "qty": q,
                         "unit_price": num(p.get("unit_price")), "amount": round(q * num(p.get("unit_price"))),
                         "source": p.get("source", "")})
    return rows, missing


def norm_ver(v):
    """「2」與「v2」視為同一版本，檔名一律用 v2。"""
    v = str(v).strip()
    return "v" + v if v.isdigit() else v


def by_code(rows):
    """同一編碼出現多列時（例如同一燈具分在兩個空間）合併金額，避免比較時被覆蓋。"""
    out = {}
    for r in rows:
        c = r.get("code") or ""
        if not c or c.startswith("="):
            continue
        if c in out:
            out[c] = dict(out[c], amount=num(out[c].get("amount")) + num(r.get("amount")))
        else:
            out[c] = dict(r)
    return out


def boq_path(project, version):
    return os.path.join(project, "12_cost", f"boq_{version}.csv")


def read_boq(project, version):
    with open(boq_path(project, version), newline="", encoding="utf-8-sig") as f:
        return by_code(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--version")
    ap.add_argument("--compare")
    ap.add_argument("--mgmt", type=float, default=0.05, help="管理費率")
    ap.add_argument("--tax", type=float, default=0.05, help="營業稅率")
    ap.add_argument("--contingency", type=float, default=0.08, help="預備金率")
    a = ap.parse_args()
    ver = norm_ver(a.version or load_project(a.project).get("version", "v1"))
    old = None
    if a.compare:  # 先讀舊版，再寫新版：避免同名時比到剛覆蓋的檔，或找不到舊版卻已覆寫新版
        cmp_ver = norm_ver(a.compare)
        if cmp_ver == ver:
            sys.exit(f"--compare 與 --version 同為 {ver}：請指定另一個版本。")
        if not os.path.exists(boq_path(a.project, cmp_ver)):
            sys.exit(f"找不到比較版本：{boq_path(a.project, cmp_ver)}")
        old = read_boq(a.project, cmp_ver)
    rows, missing = build(a.project)

    subtotal = sum(r["amount"] for r in rows)
    mgmt = round(subtotal * a.mgmt)
    tax = round((subtotal + mgmt) * a.tax)
    cont = round(subtotal * a.contingency)
    total = subtotal + mgmt + tax + cont

    out = boq_path(a.project, ver)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fields = list(rows[0].keys()) if rows else ["category", "code", "amount"]
    with open(out, "w", newline="", encoding="utf-8-sig") as f:  # 含 BOM：Excel 直接開啟不會亂碼
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
        for label, val in [("=小計", subtotal), ("=管理費", mgmt), ("=營業稅", tax), ("=預備金", cont), ("=總計", total)]:
            w.writerow({"code": label, "amount": val})

    by_cat = {}
    for r in rows:
        by_cat[r["category"]] = by_cat.get(r["category"], 0) + r["amount"]
    est = sum(r["amount"] for r in rows if r["source"].startswith(("估算", "參考")))
    lines = [f"# 預算 {ver}", "", "| 分類 | 金額 (TWD) | 佔比 |", "|---|---:|---:|"]
    for c, v in by_cat.items():
        lines.append(f"| {c} | {v:,.0f} | {v / subtotal * 100 if subtotal else 0:.1f}% |")
    lines += [f"| **小計** | **{subtotal:,.0f}** | |", f"| 管理費 {a.mgmt:.0%} | {mgmt:,.0f} | |",
              f"| 營業稅 {a.tax:.0%} | {tax:,.0f} | |", f"| 預備金 {a.contingency:.0%} | {cont:,.0f} | |",
              f"| **總計** | **{total:,.0f}** | |", "",
              f"估算/參考單價佔小計：{est / subtotal * 100 if subtotal else 0:.1f}%"]
    if missing:
        lines += ["", f"注意：下列編碼缺單價，未計入金額：{', '.join(dict.fromkeys(missing))}"]

    if old is not None:
        new = by_code(rows)
        lines += ["", f"## 變更追加減 {cmp_ver} → {ver}", "", "| 編碼 | 項目 | 原金額 | 新金額 | 差額 |", "|---|---|---:|---:|---:|"]
        delta_sum = 0
        for code in sorted(set(old) | set(new)):
            o = num(old.get(code, {}).get("amount"))
            n = num(new.get(code, {}).get("amount"))
            if round(o) != round(n):
                d = n - o
                delta_sum += d
                desc = (new.get(code) or old.get(code)).get("description", "")
                lines.append(f"| {code} | {desc} | {o:,.0f} | {n:,.0f} | {d:+,.0f} |")
        lines.append(f"| | **直接工程差額** | | | **{delta_sum:+,.0f}** |")
    md = os.path.join(a.project, "12_cost", f"cost_{ver}.md")
    with open(md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\n已輸出：{out}\n已輸出：{md}")


if __name__ == "__main__":
    main()
