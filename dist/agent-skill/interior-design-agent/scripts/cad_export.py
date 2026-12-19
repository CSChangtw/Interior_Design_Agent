#!/usr/bin/env python3
"""由統一模型（plan.json + 各 CSV）產出 CAD 交換檔。只用標準函式庫。

用法: cad_export.py <專案> [--sheet D-A-103] [--paper A3]

輸出到 <專案>/10_drawings/cad/：
  plan_spec.json   給 AutoCAD MCP 的 arch_plan_from_spec（牆、門窗、空間、門窗表）
  overlay.json     給 AutoCAD MCP 逐筆繪製的家具、櫃體、點位、中文標籤（含圖層表）
  <圖號>.dxf        DXF R12，AutoCAD / LT / 其他 CAD 可直接開啟（沒有 MCP 時用這個）
  <圖號>.svg        同一份幾何的預覽圖

圖上每個物件都帶編碼；尺寸與名稱取自 CSV，不在這裡另外輸入。
"""
import argparse, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_table, load_project, num
from plan_geom import (load_plan, polygon_area, label_point, rect, wall_segments,
                       locate_on_wall, item_size, point_info, plan_errors)

# 圖層：名稱、AutoCAD 色號（ACI）、線型、說明
LAYERS = [
    ("A-WALL",      7,  "CONTINUOUS", "牆（既有）"),
    ("A-WALL-NEW",  4,  "CONTINUOUS", "牆（新作）"),
    ("A-WALL-DEMO", 8,  "DASHED",     "牆（拆除）"),
    ("A-DOOR",      3,  "CONTINUOUS", "門與開門迴轉"),
    ("A-GLAZ",      5,  "CONTINUOUS", "窗"),
    ("A-AREA-IDEN", 7,  "CONTINUOUS", "空間名稱與面積"),
    ("I-CASE",      30, "CONTINUOUS", "櫃體（joinery）"),
    ("I-FURN",      6,  "CONTINUOUS", "家具（ffe）"),
    ("E-LITE",      2,  "CONTINUOUS", "燈具（lighting）"),
    ("E-POWR",      1,  "CONTINUOUS", "插座、開關（mep 電）"),
    ("E-COMM",      140, "CONTINUOUS", "弱電（mep 弱電）"),
    ("M-HVAC",      4,  "CONTINUOUS", "空調（mep 空調）"),
    ("P-PLMB",      150, "CONTINUOUS", "給排水（mep 給排水）"),
    ("A-ANNO-TTLB", 7,  "CONTINUOUS", "圖名、圖號、註記"),
]
WALL_LAYER = {"existing": "A-WALL", "new": "A-WALL-NEW", "demolish": "A-WALL-DEMO"}
MEP_LAYER = {"電": "E-POWR", "弱電": "E-COMM", "空調": "M-HVAC", "給排水": "P-PLMB"}
SVG_COLOR = {1: "#d0021b", 2: "#b8860b", 3: "#2e7d32", 4: "#00838f", 5: "#1565c0", 6: "#8e24aa",
             7: "#222", 8: "#999", 30: "#e67e22", 140: "#00796b", 150: "#3949ab"}
PAPER = {"A4": (297, 210), "A3": (420, 297), "A2": (594, 420), "A1": (841, 594)}


# ---------- 牆的面線 ----------

def _norm(v):
    L = math.hypot(*v)
    return (v[0] / L, v[1] / L)


def _offset_line(a, b, s):
    u = _norm((b[0] - a[0], b[1] - a[1]))
    n = (-u[1], u[0])
    return (a[0] + n[0] * s, a[1] + n[1] * s), u


def _intersect(p, u, q, v, fallback):
    """兩條面線的交點；平行（相鄰線段共線）時回傳 fallback。"""
    den = u[0] * v[1] - u[1] * v[0]
    if abs(den) < 1e-9:
        return fallback
    t = ((q[0] - p[0]) * v[1] - (q[1] - p[1]) * v[0]) / den
    return (p[0] + u[0] * t, p[1] + u[1] * t)


def _on_segment(p, a, b, tol=1.0):
    """p 落在線段 a-b 內部（不含端點）。"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L2 = dx * dx + dy * dy
    if L2 < 1e-9:
        return False
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2
    if t <= 1e-6 or t >= 1 - 1e-6:
        return False
    return math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy)) <= tol


def wall_faces(wall, walls):
    """回傳每個線段的 (左面線, 右面線)，各為 (起點, 終點)。左 = 沿中心線方向的左側。"""
    pts = [tuple(p) for p in wall["axis"]]
    h = num(wall["thickness"]) / 2
    closed = bool(wall.get("closed"))
    segs = wall_segments(wall)
    n = len(segs)
    out = []
    for side in (1, -1):
        lines = [_offset_line(a, b, side * h) for a, b in segs]
        verts = []
        for i in range(n):
            p, u = lines[i]
            a, b = segs[i]
            L = math.dist(a, b)
            end = (p[0] + u[0] * L, p[1] + u[1] * L)
            # 起點
            if i > 0 or closed:
                q, v = lines[i - 1]
                s = _intersect(p, u, q, v, p)
            else:
                s = p
            # 終點
            if i < n - 1 or closed:
                q, v = lines[(i + 1) % n]
                e = _intersect(p, u, q, v, end)
            else:
                e = end
            verts.append((s, e))
        out.append(verts)
    faces = list(zip(out[0], out[1]))
    if not closed:
        # 端點若頂在別道牆中間（T 接），往回縮該牆厚度的一半
        for end in (0, 1):
            pt = pts[0] if end == 0 else pts[-1]
            for other in walls:
                if other is wall:
                    continue
                for a, b in wall_segments(other):
                    if _on_segment(pt, a, b):
                        k = 0 if end == 0 else n - 1
                        a0, b0 = segs[k]
                        u = _norm((b0[0] - a0[0], b0[1] - a0[1]))
                        d = num(other["thickness"]) / 2 * (1 if end == 0 else -1)
                        L, R = faces[k]
                        if end == 0:
                            faces[k] = (((L[0][0] + u[0] * d, L[0][1] + u[1] * d), L[1]),
                                        ((R[0][0] + u[0] * d, R[0][1] + u[1] * d), R[1]))
                        else:
                            faces[k] = ((L[0], (L[1][0] + u[0] * d, L[1][1] + u[1] * d)),
                                        (R[0], (R[1][0] + u[0] * d, R[1][1] + u[1] * d)))
    return faces


def _cut(line, a, u, gaps):
    """把面線 line 依中心線座標 t 的開口區間 gaps 切開。"""
    p, q = line
    tp = (p[0] - a[0]) * u[0] + (p[1] - a[1]) * u[1]
    tq = (q[0] - a[0]) * u[0] + (q[1] - a[1]) * u[1]
    pieces, cur = [], tp
    for g0, g1 in sorted(gaps):
        if g0 > cur:
            pieces.append((cur, min(g0, tq)))
        cur = max(cur, g1)
    if cur < tq:
        pieces.append((cur, tq))
    res = []
    for t0, t1 in pieces:
        if t1 - t0 > 0.5:
            f0, f1 = (t0 - tp) / (tq - tp), (t1 - tp) / (tq - tp)
            res.append(((p[0] + (q[0] - p[0]) * f0, p[1] + (q[1] - p[1]) * f0),
                        (p[0] + (q[0] - p[0]) * f1, p[1] + (q[1] - p[1]) * f1)))
    return res


# ---------- 組出所有圖元 ----------

class Sheet:
    def __init__(self):
        self.ents = []

    def line(self, layer, a, b):
        self.ents.append({"type": "line", "layer": layer, "points": [list(a), list(b)]})

    def poly(self, layer, pts, closed=True):
        self.ents.append({"type": "polyline", "layer": layer, "points": [list(p) for p in pts], "closed": closed})

    def circle(self, layer, c, r):
        self.ents.append({"type": "circle", "layer": layer, "center": list(c), "radius": r})

    def arc(self, layer, c, r, a0, a1):
        self.ents.append({"type": "arc", "layer": layer, "center": list(c), "radius": r, "start_deg": a0, "end_deg": a1})

    def text(self, layer, at, h, s, code=None, rotation=0.0):
        e = {"type": "text", "layer": layer, "at": list(at), "height": h, "text": s, "align": "center"}
        if rotation:
            e["rotation"] = rotation
        if code:
            e["code"] = code
        self.ents.append(e)


def build(project, plan, sheet_code, title):
    S = Sheet()
    walls = plan.get("walls", [])
    by_id = {w["id"]: w for w in walls}
    rooms = {r["code"]: r for r in read_table(project, "rooms")}

    # 開口依牆、線段分組
    gaps = {}
    for o in plan.get("openings", []):
        w = by_id.get(o["wall"])
        loc = locate_on_wall(w, num(o["offset"])) if w else None
        if loc and loc[1] + num(o["width"]) <= math.dist(loc[2], loc[3]) + 1:  # 跨轉角的開口不畫（check_project 會列出）
            gaps.setdefault((o["wall"], loc[0]), []).append((loc[1], loc[1] + num(o["width"]), o))

    for w in walls:
        layer = WALL_LAYER.get(w.get("status", "existing"), "A-WALL")
        faces = wall_faces(w, walls)
        for i, (a, b) in enumerate(wall_segments(w)):
            u = _norm((b[0] - a[0], b[1] - a[1]))
            g = gaps.get((w["id"], i), [])
            for face in faces[i]:
                for piece in _cut(face, a, u, [(g0, g1) for g0, g1, _ in g]):
                    S.line(layer, *piece)
            nrm = (-u[1], u[0])
            h = num(w["thickness"]) / 2
            for g0, g1, o in g:
                P = lambda t, s: (a[0] + u[0] * t + nrm[0] * s, a[1] + u[1] * t + nrm[1] * s)
                for t in (g0, g1):  # 開口側邊
                    S.line(layer, P(t, h), P(t, -h))
                if o["kind"] == "window":
                    S.line("A-GLAZ", P(g0, h), P(g1, h))
                    S.line("A-GLAZ", P(g0, -h), P(g1, -h))
                    S.line("A-GLAZ", P(g0, 15), P(g1, 15))
                    S.line("A-GLAZ", P(g0, -15), P(g1, -15))
                else:
                    sw = o.get("swing", "left")
                    side = 1 if sw in ("left", "in") else -1
                    if sw == "in" and polygon_area(w["axis"]) < 0:
                        side = -1
                    wd = g1 - g0
                    hinge = P(g0, side * h)
                    leaf = (hinge[0] + nrm[0] * side * wd, hinge[1] + nrm[1] * side * wd)
                    S.line("A-DOOR", hinge, leaf)
                    au = math.degrees(math.atan2(u[1], u[0]))
                    an = math.degrees(math.atan2(nrm[1] * side, nrm[0] * side))
                    cross = u[0] * nrm[1] * side - u[1] * nrm[0] * side
                    a0, a1 = (au, an) if cross > 0 else (an, au)
                    S.arc("A-DOOR", hinge, wd, a0 % 360, a1 % 360)
                if o["kind"] == "window":
                    tag_side = -1 if (w.get("closed") and polygon_area(w["axis"]) > 0) else 1
                else:
                    tag_side = side
                mid = P((g0 + g1) / 2, (h + 200) * tag_side)
                S.text("A-ANNO-TTLB", mid, 100, o["id"], code=o["id"])

    # 空間
    for r in plan.get("rooms", []):
        b = r.get("boundary")
        if not b or len(b) < 3:
            continue
        info = rooms.get(r["code"], {})
        c = r.get("label_at") or label_point(b)
        area = abs(polygon_area(b)) / 1e6
        S.text("A-AREA-IDEN", (c[0], c[1] + 120), 200, f"{r['code']} {info.get('name', '')}", code=r["code"])
        S.text("A-AREA-IDEN", (c[0], c[1] - 180), 140, f"{area:.2f} m²  CH{info.get('ceiling_h_mm', '')}")

    # 家具、櫃體
    for it in plan.get("items", []):
        info = item_size(project, it["code"])
        if not info or not (info[0] and info[1]):
            continue
        w, d, name, _, key = info
        layer = "I-CASE" if key == "joinery" else "I-FURN"
        rot = num(it.get("rotation"))
        S.poly(layer, rect(it["at"], w, d, rot))
        if key == "joinery":  # 櫃體加門片線
            r4 = rect(it["at"], w, d, rot)
            f = 0.15
            S.line(layer, [r4[0][0] + (r4[3][0] - r4[0][0]) * (1 - f), r4[0][1] + (r4[3][1] - r4[0][1]) * (1 - f)],
                   [r4[1][0] + (r4[2][0] - r4[1][0]) * (1 - f), r4[1][1] + (r4[2][1] - r4[1][1]) * (1 - f)])
        tr = rot % 180
        tr = tr - 180 if tr > 90 else tr  # 文字保持可讀方向
        S.text(layer, it["at"], 110, f"{it['code']} {name}", code=it["code"], rotation=tr)

    # 點位
    for p in plan.get("points", []):
        info = point_info(project, p["code"])
        if not info:
            continue
        key, label, _, row = info
        layer = "E-LITE" if key == "lighting" else MEP_LAYER.get(row.get("system", ""), "E-POWR")
        for k, at in enumerate(p.get("at", [])):
            if key == "lighting":
                S.circle(layer, at, 90)
                S.line(layer, (at[0] - 64, at[1] - 64), (at[0] + 64, at[1] + 64))
                S.line(layer, (at[0] - 64, at[1] + 64), (at[0] + 64, at[1] - 64))
            else:
                S.circle(layer, at, 70)
                S.poly(layer, [(at[0] - 35, at[1]), (at[0], at[1] + 35), (at[0] + 35, at[1]), (at[0], at[1] - 35)])
            if k == 0:
                S.text(layer, (at[0], at[1] + 150), 90, p["code"], code=p["code"])

    # 圖名
    xs = [q[0] for w in walls for q in w["axis"]]
    ys = [q[1] for w in walls for q in w["axis"]]
    if not xs:  # 沒有牆時以其他圖元定圖名位置
        for e in S.ents:
            for q in e.get("points", []) + [e[k] for k in ("center", "at") if k in e]:
                xs.append(q[0]); ys.append(q[1])
    if not xs:
        xs, ys = [0.0], [0.0]
    x0, x1, y0 = min(xs), max(xs), min(ys)
    S.text("A-ANNO-TTLB", ((x0 + x1) / 2, y0 - 900), 250, f"{sheet_code}  {title}  1/{plan.get('scale', 50)}")
    S.text("A-ANNO-TTLB", ((x0 + x1) / 2, y0 - 1250), 140, "由統一模型自動產生（cad_export.py）。示意，非施工圖。")
    return S


# ---------- 輸出 ----------

def _dxf_str(s):
    return "".join(c if ord(c) < 128 else f"\\U+{ord(c):04X}" for c in s)


def write_dxf(S, path):
    L = []
    g = lambda c, v: L.extend([str(c), str(v)])
    g(0, "SECTION"); g(2, "HEADER")
    g(9, "$ACADVER"); g(1, "AC1009")
    g(9, "$INSUNITS"); g(70, 4)
    g(9, "$TEXTSTYLE"); g(7, "IDA-CJK")
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "TABLES")
    g(0, "TABLE"); g(2, "LTYPE"); g(70, 2)
    g(0, "LTYPE"); g(2, "CONTINUOUS"); g(70, 0); g(3, "Solid line"); g(72, 65); g(73, 0); g(40, 0.0)
    g(0, "LTYPE"); g(2, "DASHED"); g(70, 0); g(3, "__ __ __"); g(72, 65); g(73, 2); g(40, 300.0); g(49, 200.0); g(49, -100.0)
    g(0, "ENDTAB")
    g(0, "TABLE"); g(2, "LAYER"); g(70, len(LAYERS) + 1)
    g(0, "LAYER"); g(2, "0"); g(70, 0); g(62, 7); g(6, "CONTINUOUS")
    for name, color, lt, _ in LAYERS:
        g(0, "LAYER"); g(2, name); g(70, 0); g(62, color); g(6, lt)
    g(0, "ENDTAB")
    g(0, "TABLE"); g(2, "STYLE"); g(70, 1)
    g(0, "STYLE"); g(2, "IDA-CJK"); g(70, 0); g(40, 0.0); g(41, 1.0); g(50, 0.0); g(71, 0); g(42, 2.5); g(3, "msjh.ttc"); g(4, "")
    g(0, "ENDTAB")
    g(0, "ENDSEC")
    g(0, "SECTION"); g(2, "ENTITIES")
    for e in S.ents:
        ly = e["layer"]
        if e["type"] == "line":
            (x1, y1), (x2, y2) = e["points"]
            g(0, "LINE"); g(8, ly); g(10, f"{x1:.2f}"); g(20, f"{y1:.2f}"); g(30, 0.0); g(11, f"{x2:.2f}"); g(21, f"{y2:.2f}"); g(31, 0.0)
        elif e["type"] == "polyline":
            g(0, "POLYLINE"); g(8, ly); g(66, 1); g(10, 0.0); g(20, 0.0); g(30, 0.0); g(70, 1 if e["closed"] else 0)
            for x, y in e["points"]:
                g(0, "VERTEX"); g(8, ly); g(10, f"{x:.2f}"); g(20, f"{y:.2f}"); g(30, 0.0)
            g(0, "SEQEND"); g(8, ly)
        elif e["type"] == "circle":
            x, y = e["center"]
            g(0, "CIRCLE"); g(8, ly); g(10, f"{x:.2f}"); g(20, f"{y:.2f}"); g(30, 0.0); g(40, e["radius"])
        elif e["type"] == "arc":
            x, y = e["center"]
            g(0, "ARC"); g(8, ly); g(10, f"{x:.2f}"); g(20, f"{y:.2f}"); g(30, 0.0); g(40, e["radius"])
            g(50, f"{e['start_deg']:.4f}"); g(51, f"{e['end_deg']:.4f}")
        elif e["type"] == "text":
            x, y = e["at"]
            g(0, "TEXT"); g(8, ly); g(10, f"{x:.2f}"); g(20, f"{y:.2f}"); g(30, 0.0); g(40, e["height"])
            g(1, _dxf_str(e["text"]))
            if e.get("rotation"):
                g(50, f"{e['rotation']:.4f}")
            g(7, "IDA-CJK"); g(72, 1); g(73, 2); g(11, f"{x:.2f}"); g(21, f"{y:.2f}"); g(31, 0.0)
    g(0, "ENDSEC"); g(0, "EOF")
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write("\n".join(L) + "\n")


def write_svg(S, path, color_of):
    xs, ys = [], []
    for e in S.ents:
        for p in e.get("points", []) + [e[k] for k in ("center", "at") if k in e]:
            xs.append(p[0]); ys.append(p[1])
    pad = 600
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    W, H = x1 - x0, y1 - y0
    T = lambda p: f"{p[0] - x0:.1f},{y1 - p[1]:.1f}"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
           f'font-family="Noto Sans CJK TC, Microsoft JhengHei, sans-serif">',
           f'<rect width="{W:.0f}" height="{H:.0f}" fill="#fff"/>']
    for e in S.ents:
        c = color_of(e["layer"])
        sw = 22 if e["layer"].startswith("A-WALL") else 12
        dash = ' stroke-dasharray="120 60"' if e["layer"] == "A-WALL-DEMO" else ""
        if e["type"] == "line":
            a, b = e["points"]
            out.append(f'<line x1="{a[0]-x0:.1f}" y1="{y1-a[1]:.1f}" x2="{b[0]-x0:.1f}" y2="{y1-b[1]:.1f}" stroke="{c}" stroke-width="{sw}"{dash}/>')
        elif e["type"] == "polyline":
            tag = "polygon" if e["closed"] else "polyline"
            out.append(f'<{tag} points="{" ".join(T(p) for p in e["points"])}" fill="none" stroke="{c}" stroke-width="{sw}"/>')
        elif e["type"] == "circle":
            x, y = e["center"]
            out.append(f'<circle cx="{x-x0:.1f}" cy="{y1-y:.1f}" r="{e["radius"]}" fill="none" stroke="{c}" stroke-width="{sw}"/>')
        elif e["type"] == "arc":
            x, y = e["center"]; r = e["radius"]
            a0, a1 = math.radians(e["start_deg"]), math.radians(e["end_deg"])
            p0 = (x + r * math.cos(a0), y + r * math.sin(a0)); p1 = (x + r * math.cos(a1), y + r * math.sin(a1))
            sweep = (e["end_deg"] - e["start_deg"]) % 360
            out.append(f'<path d="M{T(p0)} A{r},{r} 0 {1 if sweep > 180 else 0} 0 {T(p1)}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-dasharray="40 30"/>')
        elif e["type"] == "text":
            x, y = e["at"]; h = e["height"]
            s = e["text"].replace("&", "&amp;").replace("<", "&lt;")
            rot = f' transform="rotate({-e.get("rotation", 0):.1f} {x-x0:.1f} {y1-y:.1f})"' if e.get("rotation") else ""
            out.append(f'<text x="{x-x0:.1f}" y="{y1-y+h*0.36:.1f}" font-size="{h*1.0:.0f}" text-anchor="middle" fill="{c}"{rot}>{s}</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def arch_spec(project, plan, sheet_code, title, paper):
    """AutoCAD MCP Pro 的 arch_plan_from_spec 文件。英文標籤（工具只接受 en/tr），中文另由 overlay 補上。"""
    keep = [w for w in plan.get("walls", []) if w.get("status") != "demolish"]
    ids = {w["id"] for w in keep}
    walls = [{"id": w["id"], "axis": w["axis"], "thickness": num(w["thickness"]),
              "closed": bool(w.get("closed")), "material": w.get("material", "brick")} for w in keep]
    openings = []
    for o in plan.get("openings", []):
        if o["wall"] not in ids:
            continue
        e = {"id": o["id"], "wall": o["wall"], "kind": o["kind"], "offset": num(o["offset"]),
             "width": num(o["width"]), "tag": o["id"]}
        if o["kind"] == "window":
            e["sill"] = num(o.get("sill", 900)); e["height"] = num(o.get("height", 1200))
        openings.append(e)
    rooms = []
    for r in plan.get("rooms", []):
        if r.get("boundary"):
            rooms.append({"id": r["code"], "name": r["code"], "number": r["code"].lstrip("R"),
                          "at": [round(v) for v in (r.get("label_at") or label_point(r["boundary"]))]})
    xs = [q[0] for w in keep for q in w["axis"]]
    ys = [q[1] for w in keep for q in w["axis"]]
    sx = max(xs) + 2500
    return {
        "sheet": {"intent": f"{sheet_code} {title}", "sheet_size": paper, "scale": plan.get("scale", 50)},
        "lang": "en",
        "walls": walls,
        "openings": openings,
        "rooms": rooms,
        "schedules": [
            {"kind": "doors", "at": [sx, max(ys)]},
            {"kind": "windows", "at": [sx, max(ys) - 3200]},
            {"kind": "rooms", "at": [sx, max(ys) - 6400]},
        ],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--sheet", default="D-A-103")
    ap.add_argument("--title", default="平面配置圖")
    ap.add_argument("--paper", default="A3", choices=sorted(PAPER))
    a = ap.parse_args()

    try:
        plan = load_plan(a.project)
    except (ValueError, OSError) as e:
        sys.exit(f"plan.json 無法讀取：{e}")
    if plan is None:
        sys.exit("找不到 03_layout/plan.json：請先由 interior-layout 建立平面幾何。")
    errs = plan_errors(plan)
    if not errs and not any(w.get("status") != "demolish" for w in plan.get("walls", [])):
        errs = ["plan.json 沒有任何（非拆除的）牆"]
    if errs:
        sys.exit("plan.json 有結構錯誤，無法出圖：\n  - " + "\n  - ".join(errs)
                 + "\n請修正後再執行；check_project.py 會列出同樣的問題。")
    proj = load_project(a.project)
    out = os.path.join(a.project, "10_drawings", "cad")
    os.makedirs(out, exist_ok=True)

    S = build(a.project, plan, a.sheet, a.title)
    spec = arch_spec(a.project, plan, a.sheet, a.title, a.paper)
    mcp_layers = {"A-WALL", "A-WALL-NEW", "A-WALL-DEMO", "A-DOOR", "A-GLAZ"}  # 由 arch_plan_from_spec 畫
    overlay = {
        "project": proj.get("name", ""), "version": proj.get("version", ""), "sheet": a.sheet,
        "unit": "mm", "scale": plan.get("scale", 50),
        "layers": [{"name": n, "aci": c, "linetype": lt, "description": d} for n, c, lt, d in LAYERS],
        "entities": [e for e in S.ents if e["layer"] not in mcp_layers
                     and not (e["type"] == "text" and e.get("code", "").startswith(("D", "W")) and e["layer"] == "A-ANNO-TTLB")],
    }
    files = {
        "plan_spec.json": json.dumps(spec, ensure_ascii=False, indent=2),
        "overlay.json": json.dumps(overlay, ensure_ascii=False, indent=1),
    }
    for name, body in files.items():
        with open(os.path.join(out, name), "w", encoding="utf-8") as f:
            f.write(body)
    color = {n: SVG_COLOR.get(c, "#222") for n, c, _, _ in LAYERS}
    write_dxf(S, os.path.join(out, f"{a.sheet}.dxf"))
    write_svg(S, os.path.join(out, f"{a.sheet}.svg"), lambda l: color.get(l, "#222"))

    n = {}
    for e in S.ents:
        n[e["layer"]] = n.get(e["layer"], 0) + 1
    print(f"已輸出 {out}/")
    print(f"  {a.sheet}.dxf / .svg：{len(S.ents)} 個圖元")
    print(f"  plan_spec.json：牆 {len(spec['walls'])}、開口 {len(spec['openings'])}、空間 {len(spec['rooms'])}")
    print(f"  overlay.json：{len(overlay['entities'])} 個圖元")
    print("  圖層：" + "、".join(f"{k} {v}" for k, v in n.items()))


if __name__ == "__main__":
    main()
