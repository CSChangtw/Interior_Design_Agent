"""平面幾何（03_layout/plan.json）的讀取、計算與檢核。只用標準函式庫。

plan.json 是統一模型的幾何層：只記「位置」，不記屬性。
名稱、尺寸、材料等一律取自各 CSV 的編碼，這裡只放座標。
"""
import json, math, os

from common import read_table, num

PLAN = "03_layout/plan.json"


def load_plan(project):
    p = os.path.join(project, PLAN)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


# ---------- 幾何 ----------

def polygon_area(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return a / 2.0


def centroid(pts):
    a = polygon_area(pts)
    if abs(a) < 1e-9:
        return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]
    cx = cy = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        f = x1 * y2 - x2 * y1
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    return [cx / (6 * a), cy / (6 * a)]


def label_point(pts):
    """L 形等凹多邊形的形心可能落在房外；落在外面時改取最大內部水平帶的中點。"""
    c = centroid(pts)
    if point_in_polygon(c, pts):
        return c
    ys = sorted({p[1] for p in pts})
    best = None
    for y0, y1 in zip(ys, ys[1:]):
        y = (y0 + y1) / 2
        xs = []
        for i in range(len(pts)):
            (x1, ya), (x2, yb) = pts[i], pts[(i + 1) % len(pts)]
            if (ya > y) != (yb > y):
                xs.append(x1 + (y - ya) * (x2 - x1) / (yb - ya))
        xs.sort()
        for a, b in zip(xs[::2], xs[1::2]):
            score = (b - a) * (y1 - y0)
            if best is None or score > best[0]:
                best = (score, [(a + b) / 2, y])
    return best[1] if best else c


def point_in_polygon(p, pts, tol=1.0):
    x, y = p
    # 在邊上視為在內
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        if L2:
            t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / L2))
            if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) <= tol:
                return True
    inside = False
    for i in range(len(pts)):
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % len(pts)]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def rect(at, w, d, rotation=0.0):
    """中心 at、寬 w（沿 rotation 方向）、深 d 的矩形四角，逆時針。"""
    cx, cy = at
    r = math.radians(rotation)
    ux, uy = math.cos(r), math.sin(r)
    vx, vy = -uy, ux
    out = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        out.append([cx + sx * w / 2 * ux + sy * d / 2 * vx, cy + sx * w / 2 * uy + sy * d / 2 * vy])
    return out


def wall_segments(wall):
    pts = wall["axis"]
    segs = list(zip(pts, pts[1:]))
    if wall.get("closed"):
        segs.append((pts[-1], pts[0]))
    return segs


def wall_length(wall):
    return sum(math.dist(a, b) for a, b in wall_segments(wall))


def locate_on_wall(wall, offset):
    """沿牆中心線距起點 offset 處：回傳 (線段序號, 線段內距離, 起點, 終點)。"""
    acc = 0.0
    for i, (a, b) in enumerate(wall_segments(wall)):
        L = math.dist(a, b)
        if offset < acc + L - 1e-6:
            return i, offset - acc, a, b
        acc += L
    return None


# ---------- 讀取與檢核 ----------

def _pt(v):
    return isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)


def plan_errors(plan):
    """結構錯誤（缺欄位、座標格式錯、零長度線段、編號重複）。有這些錯誤時無法正確出圖。"""
    err = []
    if not isinstance(plan, dict):
        return ["plan.json 最外層必須是物件 {…}"]
    walls, seen = {}, set()
    for i, w in enumerate(plan.get("walls", [])):
        wid = w.get("id")
        name = f"牆 {wid or '#' + str(i + 1)}"
        if not wid:
            err.append(f"{name} 缺少 id")
        elif wid in seen:
            err.append(f"牆 id {wid} 重複")
        seen.add(wid)
        axis = w.get("axis") or []
        if len(axis) < 2 or not all(_pt(p) for p in axis):
            err.append(f"{name} 缺少中心線，或座標不是 [x, y]")
            continue
        if num(w.get("thickness")) <= 0:
            err.append(f"{name} 缺少厚度")
            continue
        if any(math.dist(a, b) < 1 for a, b in wall_segments(w)):
            err.append(f"{name} 有重複的相鄰頂點（零長度線段）")
            continue
        if w.get("closed") and len(axis) < 3:
            err.append(f"{name} 設為封閉但頂點少於 3 個")
            continue
        walls[wid] = w
    seen = set()
    for i, o in enumerate(plan.get("openings", [])):
        oid = o.get("id")
        name = f"開口 {oid or '#' + str(i + 1)}"
        if not oid:
            err.append(f"{name} 缺少 id")
        elif oid in seen:
            err.append(f"開口 id {oid} 重複")
        seen.add(oid)
        if o.get("kind") not in ("door", "window"):
            err.append(f"{name} 的 kind 須為 door 或 window")
        if o.get("wall") not in walls:
            err.append(f"{name} 所在牆 {o.get('wall')} 不存在或有誤")
        if "offset" not in o or num(o.get("offset"), -1) < 0 or num(o.get("width")) <= 0:
            err.append(f"{name} 缺少 offset 或 width（須為正數）")
    for i, r in enumerate(plan.get("rooms", [])):
        b = r.get("boundary")
        if not r.get("code"):
            err.append(f"空間 #{i + 1} 缺少 code")
        if b is not None and not all(_pt(p) for p in b):
            err.append(f"空間 {r.get('code')} 的 boundary 座標不是 [x, y]")
        if r.get("label_at") is not None and not _pt(r["label_at"]):
            err.append(f"空間 {r.get('code')} 的 label_at 不是 [x, y]")
    for i, it in enumerate(plan.get("items", [])):
        if not it.get("code"):
            err.append(f"物件 #{i + 1} 缺少 code")
        if not _pt(it.get("at")):
            err.append(f"物件 {it.get('code')} 的 at 不是 [x, y]")
    for i, p in enumerate(plan.get("points", [])):
        if not p.get("code"):
            err.append(f"點位 #{i + 1} 缺少 code")
        at = p.get("at")
        if not isinstance(at, list) or not at or not all(_pt(q) for q in at):
            err.append(f"點位 {p.get('code')} 的 at 須為 [[x, y], …]")
    return err


def item_size(project, code):
    """回傳 (w, d, 名稱, room_id, 類別)；找不到為 None。"""
    for key in ("joinery", "ffe"):
        for r in read_table(project, key):
            if r["code"] == code:
                return num(r.get("w_mm")), num(r.get("d_mm")), r.get("item", ""), r.get("room_id", ""), key
    return None


def point_info(project, code):
    for key in ("mep", "lighting"):
        for r in read_table(project, key):
            if r["code"] == code:
                label = r.get("item") or r.get("type", "")
                return key, label, r.get("room_id", ""), r
    return None


def check_plan(project, add):
    """把 plan.json 的問題丟給 add(level, area, msg)。沒有 plan.json 時回傳 False。"""
    try:
        plan = load_plan(project)
    except (ValueError, OSError) as e:
        add("阻擋", "plan", f"plan.json 無法讀取：{e}")
        return True
    if plan is None:
        return False

    errs = plan_errors(plan)
    for e in errs:
        add("阻擋", "plan", e)
    if errs:  # 結構有誤時不做後續幾何核對，避免連鎖誤報
        return True

    rooms = {r["code"]: r for r in read_table(project, "rooms")}
    walls = {w["id"]: w for w in plan.get("walls", [])}
    if not any(w.get("status") != "demolish" for w in walls.values()):
        add("重要", "plan", "plan.json 尚未畫任何牆（拆除牆除外），cad_export.py 無法出圖")

    for o in plan.get("openings", []):
        w = walls[o["wall"]]
        loc = locate_on_wall(w, num(o["offset"]))
        if loc is None:
            add("重要", "plan", f"開口 {o['id']} 的 offset {num(o['offset']):.0f} 超過牆 {w['id']} 全長 {wall_length(w):.0f}")
        elif loc[1] + num(o["width"]) > math.dist(loc[2], loc[3]) + 1:
            add("重要", "plan", f"開口 {o['id']} 超出牆 {w['id']} 的單一線段（不可跨轉角）")
        elif w.get("status") == "demolish":
            add("重要", "plan", f"開口 {o['id']} 位於拆除牆 {w['id']} 上")

    placed_rooms = {}
    for r in plan.get("rooms", []):
        c = r.get("code")
        if c not in rooms:
            add("阻擋", "plan", f"plan.json 的空間 {c} 不在 rooms.csv")
            continue
        b = r.get("boundary") or []
        if len(b) < 3:
            add("重要", "plan", f"{c} 沒有 boundary，無法核對面積")
            continue
        placed_rooms[c] = b
        area = abs(polygon_area(b)) / 1e6
        want = num(rooms[c].get("area_m2"))
        if want and abs(area - want) / want > 0.05:
            add("重要", "plan", f"{c} {rooms[c].get('name','')} 圖面淨面積 {area:.2f} m²，rooms.csv 為 {want} m²（差 {abs(area-want)/want:.0%}）")
    for c, r in rooms.items():
        if c not in placed_rooms:
            add("重要", "plan", f"{c} {r.get('name','')} 在 plan.json 沒有位置")

    placed_items = set()
    for it in plan.get("items", []):
        c = it.get("code")
        if c in placed_items:
            add("重要", "plan", f"物件 {c} 在 plan.json 出現兩次")
            continue
        info = item_size(project, c)
        if not info:
            add("阻擋", "plan", f"plan.json 的物件 {c} 不在 joinery.csv / ffe.csv")
            continue
        placed_items.add(c)
        w, d, name, rid, _ = info
        if not (w and d):
            add("重要", "plan", f"{c} {name} 缺 w_mm 或 d_mm，圖上無法畫出")
            continue
        b = placed_rooms.get(rid)
        if b and not all(point_in_polygon(p, b, tol=5) for p in rect(it["at"], w, d, num(it.get("rotation")))):
            add("重要", "plan", f"{c} {name}（{w:.0f}×{d:.0f}）超出所屬空間 {rid} 的範圍")
    for r in read_table(project, "joinery"):
        if r["code"] not in placed_items:
            add("建議", "plan", f"櫃體 {r['code']} {r.get('item','')} 尚未在 plan.json 定位")
    for r in read_table(project, "ffe"):
        if r.get("category") == "家具" and r["code"] not in placed_items:
            add("建議", "plan", f"家具 {r['code']} {r.get('item','')} 尚未在 plan.json 定位")

    placed_pts = {}
    for p in plan.get("points", []):
        c = p.get("code")
        if not point_info(project, c):
            add("阻擋", "plan", f"plan.json 的點位 {c} 不在 mep_points.csv / lighting.csv")
            continue
        placed_pts[c] = placed_pts.get(c, 0) + len(p["at"])
    for r in read_table(project, "lighting"):
        if "帶" in r.get("type", ""):
            continue
        n = placed_pts.get(r["code"], 0)
        q = int(num(r.get("qty")))
        if n and q and n != q:
            add("重要", "plan", f"燈具 {r['code']} 數量 {q}，圖上放了 {n} 個")
        elif not n:
            add("建議", "plan", f"燈具 {r['code']} 尚未在 plan.json 定位")
    for r in read_table(project, "mep"):
        if r["code"] not in placed_pts:
            add("建議", "plan", f"機電點位 {r['code']} {r.get('item','')} 尚未在 plan.json 定位")
    return True
