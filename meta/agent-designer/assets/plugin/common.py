"""各技能共用的資料存取（只用標準函式庫）。階段、資料表、引用規則都定義在 shared/agent_spec.json。"""
import csv, json, os, sys

for _s in (sys.stdout, sys.stderr):  # Windows 繁中主控台印不出的字元以 ? 代替，不中斷
    try:
        _s.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_spec():
    p = os.path.join(ROOT, "shared", "agent_spec.json")
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except FileNotFoundError:
        raise SystemExit(f"找不到 {p}")
    except ValueError as e:
        raise SystemExit(f"agent_spec.json 格式錯誤：{e}")


SPEC = load_spec()
STAGES = [s["id"] for s in SPEC["stages"]]
TABLES = SPEC.get("tables", {})


def table_path(project, key):
    return os.path.join(project, TABLES[key]["path"])


def read_table(project, key):
    """讀 CSV；不存在回傳 []。去掉欄位前後空白、略過整列空白。"""
    p = table_path(project, key)
    if not os.path.exists(p):
        return []
    with open(p, newline="", encoding="utf-8-sig") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items() if k}
                for r in csv.DictReader(f) if any((v or "").strip() for v in r.values() if isinstance(v, str))]


def write_csv(path, header, rows):
    """寫 CSV（含 BOM，Excel 開啟中文不亂碼）。"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=header, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def num(v, default=None):
    """'1,200' → 1200.0；空白或非數字回傳 default。"""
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
            data = json.load(f)
    except ValueError as e:
        raise SystemExit(f"project.json 格式錯誤：{e}")
    if not isinstance(data, dict):
        raise SystemExit("project.json 內容應為物件")
    return data


def save_project(project, data):
    with open(os.path.join(project, "project.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def downstream(stage):
    """回傳依賴 stage 的所有下游階段（遞移、依流程順序）。"""
    deps = {s["id"]: set(s.get("deps", [])) for s in SPEC["stages"]}
    out, todo = set(), [stage]
    while todo:
        cur = todo.pop()
        for sid, ds in deps.items():
            if cur in ds and sid not in out:
                out.add(sid)
                todo.append(sid)
    return [s for s in STAGES if s in out]
