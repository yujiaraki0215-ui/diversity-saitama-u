import csv
import itertools
import math
import random
import re
from collections import defaultdict
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
FACULTY_CSV = OUT / "dei_centered_v1_faculty_layers.csv"
DICT_CSV = OUT / "potential_map_v0_concept_dictionary.csv"

AXIS_COLOR = {
    "人間・社会の多様性": "#d84f57",
    "学びの多様性": "#4f79d8",
    "技術と包摂": "#d9a32f",
    "制度・政策・経済": "#8e63ce",
    "自然・環境の多様性": "#70ad47",
    "共創・実装": "#2aa876",
}

LAYER_FACTOR = {
    "DEI中心研究": 1.35,
    "接続領域": 1.0,
    "周辺ポテンシャル": 0.78,
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def read_rows(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_concepts(text):
    out = {}
    for part in (text or "").split(" / "):
        if ":" not in part:
            continue
        label, value = part.rsplit(":", 1)
        try:
            out[label] = float(value)
        except ValueError:
            continue
    return out


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def load_axis_lookup():
    lookup = {}
    for row in read_rows(DICT_CSV):
        lookup[row["concept_label"]] = row["axis_label"]
    return lookup


def build_network():
    axis_lookup = load_axis_lookup()
    faculty = read_rows(FACULTY_CSV)

    nodes = {}
    edge_weight = defaultdict(float)
    edge_faculty = defaultdict(set)

    for row in faculty:
        layer = row["layer"]
        factor = LAYER_FACTOR.get(layer, 1.0)
        concepts = parse_concepts(row["concepts"])
        concepts = {k: v for k, v in concepts.items() if v >= 1.0}
        for label, score in concepts.items():
            n = nodes.setdefault(label, {
                "label": label,
                "axis": axis_lookup.get(label, "その他"),
                "faculty_count": 0,
                "core_faculty_count": 0,
                "weighted_score": 0.0,
                "faculty_examples": [],
            })
            n["faculty_count"] += 1
            n["weighted_score"] += score * factor
            if layer == "DEI中心研究":
                n["core_faculty_count"] += 1
            if len(n["faculty_examples"]) < 8:
                n["faculty_examples"].append(row["name"])
        for a, b in itertools.combinations(sorted(concepts), 2):
            w = math.sqrt(concepts[a] * concepts[b]) * factor
            edge_weight[(a, b)] += w
            edge_faculty[(a, b)].add(row["name"])

    visible = {
        label for label, n in nodes.items()
        if n["faculty_count"] >= 3 or n["core_faculty_count"] >= 2 or n["weighted_score"] >= 12
    }
    edges = []
    for (a, b), weight in edge_weight.items():
        if a not in visible or b not in visible:
            continue
        if weight < 5.5 and len(edge_faculty[(a, b)]) < 3:
            continue
        edges.append({
            "source": a,
            "target": b,
            "weight": round(weight, 2),
            "faculty_count": len(edge_faculty[(a, b)]),
            "faculty_examples": " / ".join(sorted(edge_faculty[(a, b)])[:10]),
        })
    edges.sort(key=lambda e: e["weight"], reverse=True)
    return {k: v for k, v in nodes.items() if k in visible}, edges[:240]


def layout(nodes, edges, width=1400, height=900):
    random.seed(74)
    labels = list(nodes)
    axis_angle = {
        "人間・社会の多様性": -2.55,
        "学びの多様性": -1.25,
        "技術と包摂": -0.25,
        "制度・政策・経済": 0.78,
        "自然・環境の多様性": 2.05,
        "共創・実装": 2.85,
        "その他": 0.0,
    }
    center = (width / 2, height / 2 + 20)
    pos = {}
    by_axis = defaultdict(list)
    for label in labels:
        by_axis[nodes[label]["axis"]].append(label)
    for axis, items in by_axis.items():
        items.sort(key=lambda x: nodes[x]["weighted_score"], reverse=True)
        base = axis_angle.get(axis, 0.0)
        span = 0.92
        radius = 250 if axis in ("人間・社会の多様性", "制度・政策・経済", "学びの多様性") else 318
        for i, label in enumerate(items):
            offset = 0 if len(items) == 1 else (i / (len(items) - 1) - 0.5) * span
            angle = base + offset + random.uniform(-0.04, 0.04)
            rr = radius + random.uniform(-22, 22)
            pos[label] = [center[0] + rr * math.cos(angle), center[1] + rr * math.sin(angle)]

    edge_map = [(e["source"], e["target"], e["weight"]) for e in edges]
    for step in range(260):
        disp = {label: [0.0, 0.0] for label in labels}
        for i, a in enumerate(labels):
            for b in labels[i + 1:]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                d = math.hypot(dx, dy) + 0.01
                f = 2300 / (d * d)
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for a, b, w in edge_map[:180]:
            dx = pos[a][0] - pos[b][0]
            dy = pos[a][1] - pos[b][1]
            d = math.hypot(dx, dy) + 0.01
            f = min(w, 34) * 0.055
            disp[a][0] -= dx / d * f
            disp[a][1] -= dy / d * f
            disp[b][0] += dx / d * f
            disp[b][1] += dy / d * f
        for label in labels:
            axis = nodes[label]["axis"]
            base = axis_angle.get(axis, 0.0)
            target_r = 270 if axis in ("人間・社会の多様性", "制度・政策・経済", "学びの多様性") else 330
            target = [center[0] + target_r * math.cos(base), center[1] + target_r * math.sin(base)]
            disp[label][0] += (target[0] - pos[label][0]) * 0.012
            disp[label][1] += (target[1] - pos[label][1]) * 0.012
        temp = 4.0 * (1 - step / 260)
        for label, (dx, dy) in disp.items():
            d = math.hypot(dx, dy) + 0.01
            pos[label][0] += dx / d * min(d, temp)
            pos[label][1] += dy / d * min(d, temp)
            pos[label][0] = min(width - 120, max(120, pos[label][0]))
            pos[label][1] = min(height - 96, max(110, pos[label][1]))
    return pos


def render_svg(nodes, edges):
    width, height = 1400, 900
    pos = layout(nodes, edges, width, height)
    max_w = max([e["weight"] for e in edges] or [1])
    max_score = max([n["weighted_score"] for n in nodes.values()] or [1])
    min_score = min([n["weighted_score"] for n in nodes.values()] or [0])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f4f4f2"/>',
        f'<rect x="18" y="14" width="{width-36}" height="{height-64}" fill="#fffefa" stroke="#d4d4d0"/>',
        '<text x="52" y="55" font-size="25" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#20242c">埼玉大学 ダイバーシティ科学 共通キーワード共起マップ Ver.1</text>',
        '<text x="52" y="82" font-size="13" font-family="Arial, Meiryo, sans-serif" fill="#60646f">研究者間ネットワークの根拠になった共通概念を可視化。ノード＝概念、線＝同じ教員群の中で一緒に現れた強さ。</text>',
        '<g opacity="0.25">',
    ]
    for e in edges:
        a, b = e["source"], e["target"]
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        color = AXIS_COLOR.get(nodes[a]["axis"], "#999999")
        sw = 0.35 + 5.2 * (e["weight"] / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * 0.018
        my = (y1 + y2) / 2 + (x2 - x1) * 0.018
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")

    for label in sorted(nodes, key=lambda x: nodes[x]["weighted_score"]):
        n = nodes[label]
        x, y = pos[label]
        s = n["weighted_score"]
        scale = ((s - min_score) / max(1, max_score - min_score)) ** 0.62
        r = 8 + 31 * scale
        color = AXIS_COLOR.get(n["axis"], "#999999")
        core_ring = 2.0 + min(5, n["core_faculty_count"] * 0.35)
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" fill-opacity="0.80" stroke="#ffffff" stroke-width="{core_ring:.1f}"/>')

    boxes = []
    for label in sorted(nodes, key=lambda x: nodes[x]["weighted_score"], reverse=True):
        n = nodes[label]
        x, y = pos[label]
        s = n["weighted_score"]
        fs = 10 + 14 * ((s - min_score) / max(1, max_score - min_score)) ** 0.66
        lw = len(label) * fs * 0.62
        lx, ly = x + 10, y - 10
        for ox, oy in [(10, -10), (10, 19), (-lw - 10, -10), (-lw - 10, 19), (0, -30), (0, 36)]:
            cand = [x + ox, y + oy - fs, x + ox + lw, y + oy + 5]
            if all(cand[2] < b[0] or cand[0] > b[2] or cand[3] < b[1] or cand[1] > b[3] for b in boxes):
                lx, ly = x + ox, y + oy
                boxes.append(cand)
                break
        lx = min(width - 56 - lw, max(48, lx))
        ly = min(height - 66, max(96, ly))
        weight = "700" if n["faculty_count"] >= 12 or n["core_faculty_count"] >= 4 else "500"
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" stroke="#fffefa" stroke-width="3" paint-order="stroke">{esc(label)}</text>')

    lx, ly = 54, height - 192
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (axis, color) in enumerate(AXIS_COLOR.items()):
        y = ly + i * 22
        parts.append(f'<circle cx="{lx}" cy="{y}" r="7" fill="{color}"/><text x="{lx+17}" y="{y+5}">{esc(axis)}</text>')
    parts.append(f'<text x="{lx}" y="{ly+148}" font-size="12" fill="#666">円の大きさ＝出現強度、白枠＝DEI中心研究での出現</text>')
    parts.append("</g>")

    parts.append(f'<text x="{width/2-230:.1f}" y="{height-20}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">▲Common keyword / concept co-occurrence map behind the faculty network</text>')
    parts.append("</svg>")
    svg = "\n".join(parts)
    (OUT / "dei_centered_v1_common_keyword_map.svg").write_text(svg, encoding="utf-8")
    (OUT / "dei_centered_v1_common_keyword_map.html").write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>" + svg + "</div>", encoding="utf-8")


def build_xlsx(nodes, edges):
    wb = Workbook()
    ws = wb.active
    ws.title = "KeywordNodes"
    ws.append(["keyword", "axis", "faculty_count", "core_faculty_count", "weighted_score", "faculty_examples"])
    for label, n in sorted(nodes.items(), key=lambda x: x[1]["weighted_score"], reverse=True):
        ws.append([label, n["axis"], n["faculty_count"], n["core_faculty_count"], round(n["weighted_score"], 2), " / ".join(n["faculty_examples"])])
    edge_ws = wb.create_sheet("KeywordEdges")
    edge_ws.append(["source", "target", "weight", "faculty_count", "faculty_examples"])
    for e in edges:
        edge_ws.append([e["source"], e["target"], e["weight"], e["faculty_count"], e["faculty_examples"]])

    for sheet in wb.worksheets:
        sheet.sheet_view.showGridLines = False
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="374151")
            cell.font = Font(bold=True, color="FFFFFF")
            cell.border = Border(bottom=Side(style="medium", color="111827"))
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        thin = Side(style="thin", color="D1D5DB")
        for col in range(1, sheet.max_column + 1):
            letter = get_column_letter(col)
            width = 10
            for cell in sheet[letter][: min(sheet.max_row, 200)]:
                value = "" if cell.value is None else str(cell.value)
                width = max(width, min(60, len(value) + 2))
                cell.border = Border(bottom=thin)
                cell.alignment = Alignment(vertical="top")
            sheet.column_dimensions[letter].width = width
    wb.save(OUT / "saitama_dei_common_keyword_map_v1.xlsx")


def main():
    nodes, edges = build_network()
    node_rows = [["keyword", "axis", "faculty_count", "core_faculty_count", "weighted_score", "faculty_examples"]]
    for label, n in sorted(nodes.items(), key=lambda x: x[1]["weighted_score"], reverse=True):
        node_rows.append([label, n["axis"], n["faculty_count"], n["core_faculty_count"], round(n["weighted_score"], 2), " / ".join(n["faculty_examples"])])
    write_csv(OUT / "dei_centered_v1_common_keyword_nodes.csv", node_rows)
    edge_rows = [["source", "target", "weight", "faculty_count", "faculty_examples"]]
    for e in edges:
        edge_rows.append([e["source"], e["target"], e["weight"], e["faculty_count"], e["faculty_examples"]])
    write_csv(OUT / "dei_centered_v1_common_keyword_edges.csv", edge_rows)
    render_svg(nodes, edges)
    build_xlsx(nodes, edges)
    print({"nodes": len(nodes), "edges": len(edges)})


if __name__ == "__main__":
    main()
