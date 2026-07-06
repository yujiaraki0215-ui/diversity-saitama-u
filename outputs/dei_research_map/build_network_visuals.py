import json
import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
DATA = OUT / "saitama_dei_candidates_utf8.json"

THEMES = [
    ("DEI foundation", "#d95f5f", ["\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3", "\u7537\u5973\u5171\u540c\u53c2\u753b", "\u516c\u6b63", "\u516c\u5e73"]),
    ("Gender / sexuality", "#d15bb8", ["\u30b8\u30a7\u30f3\u30c0\u30fc", "\u6027\u5dee", "\u5973\u6027", "LGBTQ", "\u30bb\u30af\u30b7\u30e5\u30a2\u30ea\u30c6\u30a3"]),
    ("Disability / accessibility", "#4caf50", ["\u969c\u5bb3", "\u969c\u304c\u3044", "\u30a2\u30af\u30bb\u30b7\u30d3\u30ea\u30c6\u30a3", "\u767a\u9054\u969c\u5bb3", "\u30cb\u30e5\u30fc\u30ed\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3", "\u30e6\u30cb\u30d0\u30fc\u30b5\u30eb\u30c7\u30b6\u30a4\u30f3"]),
    ("Multicultural / coexistence", "#4f79d8", ["\u591a\u6587\u5316", "\u5916\u56fd\u4eba", "\u5916\u56fd\u30eb\u30fc\u30c4", "\u30de\u30a4\u30ce\u30ea\u30c6\u30a3", "\u5171\u751f"]),
    ("Nature / environment", "#7cb342", ["\u751f\u7269\u591a\u69d8\u6027", "\u30b8\u30aa\u30c0\u30a4\u30d0\u30fc\u30b7\u30c6\u30a3"]),
    ("Technology / bias", "#d6a63a", ["AI \u30d0\u30a4\u30a2\u30b9", "\u30d0\u30a4\u30a2\u30b9", "\u5305\u6442", "\u30a4\u30f3\u30af\u30eb\u30fc\u30b8\u30e7\u30f3", "\u683c\u5dee"]),
]


def read_data():
    text = DATA.read_text(encoding="utf-8-sig")
    return json.loads(text)


def theme_for_keyword(keyword):
    for name, color, keys in THEMES:
        if keyword in keys:
            return name, color
    return "Other", "#888888"


def theme_for_candidate(candidate):
    counts = Counter()
    for kw in candidate.get("matchedKeywords", []):
        theme, _ = theme_for_keyword(kw)
        counts[theme] += 1
    if counts:
        theme = counts.most_common(1)[0][0]
    else:
        theme = "Other"
    color = next((c for n, c, _ in THEMES if n == theme), "#888888")
    return theme, color


def force_layout(nodes, edges, width=1100, height=720, iterations=850, seed=8, colors=None):
    random.seed(seed)
    n = len(nodes)
    pos = {}
    radius = min(width, height) * 0.30
    palette_angles = {
        "#d95f5f": -0.35,
        "#d15bb8": 2.35,
        "#4caf50": 0.55,
        "#4f79d8": 3.20,
        "#7cb342": 1.10,
        "#d6a63a": -1.35,
        "#888888": 2.90,
    }
    for i, node in enumerate(nodes):
        if colors and colors.get(node) in palette_angles:
            angle = palette_angles[colors[node]] + random.uniform(-0.65, 0.65)
        else:
            angle = 2 * math.pi * i / max(1, n)
        jitter = random.uniform(-0.08, 0.08)
        pos[node] = [
            width / 2 + radius * math.cos(angle + jitter) * random.uniform(0.35, 1.05),
            height / 2 + radius * math.sin(angle + jitter) * random.uniform(0.35, 1.05),
        ]

    edge_map = defaultdict(float)
    for a, b, w in edges:
        if a in pos and b in pos:
            edge_map[(a, b)] += w

    area = width * height
    k = math.sqrt(area / max(1, n)) * 0.82
    temp = width / 8

    for step in range(iterations):
        disp = {node: [0.0, 0.0] for node in nodes}

        for i, v in enumerate(nodes):
            xv, yv = pos[v]
            for u in nodes[i + 1 :]:
                xu, yu = pos[u]
                dx = xv - xu
                dy = yv - yu
                dist = math.hypot(dx, dy) + 0.01
                force = (k * k) / dist
                fx = dx / dist * force
                fy = dy / dist * force
                disp[v][0] += fx
                disp[v][1] += fy
                disp[u][0] -= fx
                disp[u][1] -= fy

        for (a, b), w in edge_map.items():
            xa, ya = pos[a]
            xb, yb = pos[b]
            dx = xa - xb
            dy = ya - yb
            dist = math.hypot(dx, dy) + 0.01
            force = (dist * dist / k) * (0.11 + min(w, 12) / 26)
            fx = dx / dist * force
            fy = dy / dist * force
            disp[a][0] -= fx
            disp[a][1] -= fy
            disp[b][0] += fx
            disp[b][1] += fy

        if colors:
            for node in nodes:
                color = colors.get(node)
                if color not in palette_angles:
                    continue
                angle = palette_angles[color]
                target = [width / 2 + radius * 0.72 * math.cos(angle), height / 2 + radius * 0.72 * math.sin(angle)]
                disp[node][0] += (target[0] - pos[node][0]) * 0.020
                disp[node][1] += (target[1] - pos[node][1]) * 0.020

        cooling = temp * (1 - step / iterations)
        for node in nodes:
            dx, dy = disp[node]
            length = math.hypot(dx, dy) + 0.01
            move = min(length, cooling)
            pos[node][0] += dx / length * move
            pos[node][1] += dy / length * move
            pos[node][0] = min(width - 86, max(86, pos[node][0]))
            pos[node][1] = min(height - 90, max(72, pos[node][1]))

    return pos


def svg_escape(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_svg(path, title, nodes, edges, sizes, colors, labels=None, width=1120, height=760, caption="Keyword co-occurrence network"):
    labels = labels or {n: n for n in nodes}
    pos = force_layout(nodes, edges, width=width, height=height, colors=colors)
    max_w = max([w for _, _, w in edges] or [1])
    max_size = max(sizes.values() or [1])
    min_size = min(sizes.values() or [1])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f1f1f1"/>',
        '<rect x="18" y="10" width="' + str(width - 36) + '" height="' + str(height - 58) + '" fill="#fbfbfa" stroke="#cfcfcf" stroke-width="1"/>',
        f'<text x="54" y="48" font-size="21" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#222">{svg_escape(title)}</text>',
        '<g opacity="0.27">',
    ]
    for a, b, w in edges:
        if a not in pos or b not in pos:
            continue
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        stroke = colors.get(a, "#999")
        sw = 0.35 + 4.0 * (w / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * 0.025
        my = (y1 + y2) / 2 + (x2 - x1) * 0.025
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{stroke}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")

    for node in sorted(nodes, key=lambda n: sizes.get(n, 1)):
        x, y = pos[node]
        s = sizes.get(node, 1)
        r = 4.5 + 23 * ((s - min_size) / max(1, max_size - min_size)) ** 0.65
        color = colors.get(node, "#888")
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" fill-opacity="0.80" stroke="#ffffff" stroke-width="1.5"/>')

    label_boxes = []
    for node in sorted(nodes, key=lambda n: sizes.get(n, 1), reverse=True):
        x, y = pos[node]
        s = sizes.get(node, 1)
        fs = 8.5 + 12 * ((s - min_size) / max(1, max_size - min_size)) ** 0.7
        weight = "700" if s >= max_size * 0.45 else "500"
        text = svg_escape(labels.get(node, node))
        label_width = len(labels.get(node, node)) * fs * 0.62
        offsets = [(8, -8), (8, 16), (-label_width - 8, -8), (-label_width - 8, 16), (0, -22), (0, 30)]
        lx, ly = x + 7, y - 7
        for ox, oy in offsets:
            candidate = [x + ox, y + oy - fs, x + ox + label_width, y + oy + 4]
            if all(candidate[2] < b[0] or candidate[0] > b[2] or candidate[3] < b[1] or candidate[1] > b[3] for b in label_boxes):
                lx, ly = x + ox, y + oy
                label_boxes.append(candidate)
                break
        else:
            if s < max_size * 0.10:
                continue
            label_boxes.append([lx, ly - fs, lx + label_width, ly + 4])
        lx = min(width - 54 - label_width, max(54, lx))
        ly = min(height - 58, max(66, ly))
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" '
            f'font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" '
            f'stroke="#fbfbfa" stroke-width="3" paint-order="stroke">{text}</text>'
        )

    legend_x = 54
    legend_y = height - 184
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (name, color, _) in enumerate(THEMES):
        y = legend_y + i * 22
        parts.append(f'<circle cx="{legend_x}" cy="{y}" r="6" fill="{color}"/>')
        parts.append(f'<text x="{legend_x + 14}" y="{y + 5}">{svg_escape(name)}</text>')
    parts.append("</g>")

    badge_y = height - 86
    parts.append(f'<rect x="46" y="{badge_y}" width="96" height="28" rx="5" fill="#ffffff" stroke="#d8d8d8"/>')
    parts.append(f'<circle cx="62" cy="{badge_y + 14}" r="6" fill="#38bdf8"/>')
    parts.append(f'<circle cx="70" cy="{badge_y + 9}" r="4" fill="#22c55e"/>')
    parts.append(f'<circle cx="73" cy="{badge_y + 18}" r="4" fill="#f59e0b"/>')
    parts.append(f'<text x="82" y="{badge_y + 18}" font-size="12" font-family="Arial, sans-serif" fill="#7a7a7a">VOS-style</text>')
    parts.append(f'<text x="{width / 2 - 145:.1f}" y="{height - 18}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">&#9650;{svg_escape(caption)}</text>')
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")

    html = path.with_suffix(".html")
    html.write_text(
        "<!doctype html><meta charset='utf-8'><title>"
        + svg_escape(title)
        + "</title><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>"
        + "\n".join(parts)
        + "</div>",
        encoding="utf-8",
    )


def keyword_network(data):
    counts = Counter()
    pair_counts = Counter()
    for c in data["candidates"]:
        kws = sorted(set(c.get("matchedKeywords", [])))
        counts.update(kws)
        for a, b in combinations(kws, 2):
            pair_counts[(a, b)] += 1
    nodes = [k for k, v in counts.items() if v >= 2]
    node_set = set(nodes)
    edges = [(a, b, w) for (a, b), w in pair_counts.items() if a in node_set and b in node_set and w >= 2]
    colors = {n: theme_for_keyword(n)[1] for n in nodes}
    render_svg(
        OUT / "dei_keyword_cooccurrence_network.svg",
        "\u57fc\u7389\u5927\u5b66 DEI\u95a2\u9023\u30ad\u30fc\u30ef\u30fc\u30c9\u5171\u8d77\u30cd\u30c3\u30c8\u30ef\u30fc\u30af",
        nodes,
        edges,
        dict(counts),
        colors,
        caption="Keyword co-occurrence network",
    )


def teacher_network(data):
    candidates = data["candidates"][:60]
    nodes = [c["name"] for c in candidates]
    by_name = {c["name"]: c for c in candidates}
    edges = []
    for a, b in combinations(candidates, 2):
        shared = set(a.get("matchedKeywords", [])) & set(b.get("matchedKeywords", []))
        if len(shared) >= 2:
            edges.append((a["name"], b["name"], len(shared)))
    sizes = {c["name"]: len(c.get("matchedKeywords", [])) for c in candidates}
    colors = {c["name"]: theme_for_candidate(c)[1] for c in candidates}
    labels = {n: n for n in nodes}
    render_svg(
        OUT / "dei_teacher_similarity_network.svg",
        "\u57fc\u7389\u5927\u5b66 DEI\u95a2\u9023\u6559\u54e1\u30cd\u30c3\u30c8\u30ef\u30fc\u30af\uff08\u5171\u6709\u30ad\u30fc\u30ef\u30fc\u30c9\u30d9\u30fc\u30b9\uff09",
        nodes,
        edges,
        sizes,
        colors,
        labels,
        caption="Researcher similarity network",
    )


def main():
    data = read_data()
    keyword_network(data)
    teacher_network(data)
    print("created")


if __name__ == "__main__":
    main()
