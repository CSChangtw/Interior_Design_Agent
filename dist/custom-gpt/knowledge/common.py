"""Shared helpers for interior-design-agent scripts (stdlib only)."""
import csv, json, os, sys

# Windows 繁中主控台（cp950）印不出 ² 等字元時以 ? 代替，不讓腳本中斷
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

STAGES = ["brief", "survey", "layout", "concept", "visualization", "finishes",
          "lighting", "joinery", "mep", "drawings", "ffe", "cost", "review", "delivery"]

TABLES = {
    "rooms":     ("03_layout/rooms.csv",        "code,name,area_m2,ceiling_h_mm,beam_min_h_mm,zone,notes"),
    "existing":  ("02_survey/existing.csv",     "code,room_id,element,location,size_mm,status,reason,photo"),
    "palette":   ("04_concept/palette.csv",     "code,role,name,hex,ratio,material_hint,price_band"),
    "finishes":  ("06_finishes/finishes.csv",   "code,room_id,surface,material,spec,size_mm,finish,color,area_m2,loss_rate,install,notes"),
    "lighting":  ("07_lighting/lighting.csv",   "code,room_id,type,model,qty,watt,lumen,cct_k,cri,beam_deg,ip,cutout_mm,circuit,dimmable,scenes,notes"),
    "joinery":   ("08_joinery/joinery.csv",     "code,room_id,item,w_mm,d_mm,h_mm,carcass,door,hardware,power,lighting,access_panel,unit,qty,notes"),
    "mep":       ("09_mep/mep_points.csv",      "code,room_id,system,item,location,height_mm,circuit,load_w,linked_code,notes"),
    "register":  ("10_drawings/register.csv",   "code,title,scale,source_codes,version,status,notes"),
    "ffe":       ("11_ffe/ffe.csv",             "code,room_id,category,item,w_mm,d_mm,h_mm,material,color,supplier,lead_days,qty,unit_price,status,alt,notes"),
    "prices":    ("12_cost/unit_prices.csv",    "code,item,unit,unit_price,labor_included,source,date"),
    "samples":   ("14_delivery/samples.csv",    "code,item,supplier,sent_date,status,approved_by,approved_date,notes"),
    "changes":   ("14_delivery/changes.csv",    "id,date,requested_by,item,codes,from,to,cost_delta,days_delta,status,approved_by"),
}


def path(project, key):
    return os.path.join(project, TABLES[key][0])


def read_table(project, key):
    p = path(project, key)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(f) if any((v or "").strip() for v in r.values())]


def num(v, default=0.0):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return default


def load_project(project):
    p = os.path.join(project, "project.json")
    if not os.path.isfile(p):
        raise SystemExit(f"{project} 不是專案資料夾（找不到 project.json）。請先執行 init_project.py。")
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except ValueError as e:
        raise SystemExit(f"project.json 格式錯誤：{e}")


def save_project(project, data):
    with open(os.path.join(project, "project.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
