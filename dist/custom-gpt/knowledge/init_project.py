#!/usr/bin/env python3
"""建立室內設計專案資料夾骨架。用法: init_project.py <資料夾> --name 案名 [--client 業主] [--address 地址]"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import STAGES, TABLES, save_project

DIRS = ["01_brief", "02_survey/photos", "03_layout/options", "04_concept",
        "05_visualization/renders", "06_finishes", "07_lighting", "08_joinery", "09_mep",
        "10_drawings", "11_ffe", "12_cost", "13_review", "14_delivery"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name", required=True)
    ap.add_argument("--client", default="")
    ap.add_argument("--address", default="")
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.folder, "project.json")):
        sys.exit(f"已存在專案：{a.folder}/project.json（不覆蓋）")
    for d in DIRS:
        os.makedirs(os.path.join(a.folder, d), exist_ok=True)
    for rel, header in TABLES.values():
        p = os.path.join(a.folder, rel)
        if not os.path.exists(p):
            with open(p, "w", encoding="utf-8-sig") as f:  # 含 BOM：Excel 開啟中文不亂碼
                f.write(header + "\n")
    save_project(a.folder, {
        "name": a.name, "client": a.client, "address": a.address,
        "version": "v1", "stage": "brief",
        "stages": {s: "todo" for s in STAGES},
        "decisions": [], "changes": [], "handoffs": [],
    })
    print(f"已建立專案：{a.folder}")


if __name__ == "__main__":
    main()
