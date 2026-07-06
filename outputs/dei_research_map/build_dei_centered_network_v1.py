import csv
import importlib.util
import json
import math
import random
from itertools import combinations
from pathlib import Path

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
BASE_SCRIPT = OUT / "build_potential_map_v0.py"

spec = importlib.util.spec_from_file_location("potential_v0", BASE_SCRIPT)
v0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v0)

LAYER_STYLE = {
    "core": ("DEI中心研究", "#d84f57", 145),
    "adjacent": ("接続領域", "#4f79d8", 292),
    "potential": ("周辺ポテンシャル", "#70ad47", 428),
}

THEME_COLOR = {
    "human_social": "#d84f57",
    "learning": "#4f79d8",
    "technology_inclusion": "#d9a32f",
    "policy_economy": "#8e63ce",
    "nature_environment": "#70ad47",
    "cocreation": "#2aa876",
}

CORE_CONCEPTS = {
    "dei",
    "inclusion",
    "gender",
    "sexuality",
    "disability",
    "accessibility",
    "multicultural",
    "migration",
    "minority",
    "inequality",
    "inclusive_education",
    "student_support",
    "ai_bias_data",
}

BRIDGE_CONCEPTS = {
    "diversity",
    "welfare_health",
    "human_rights_law",
    "labor_career",
    "policy_governance",
    "evaluation_institution",
    "economy_finance",
    "curriculum_pedagogy",
    "language_education",
    "science_technology_education",
    "human_interface",
    "assistive_robotics",
    "information_access",
    "community_collaboration",
    "fieldwork_action",
    "school_society",
    "urban_region",
    "climate_sustainability",
}

EXPANDED_CONCEPTS = {
    "biodiversity",
    "conservation_ecology",
    "ecology",
    "forest_wetland_grassland",
    "environment_management",
    "geodiversity_disaster",
}

THEME_ANGLE = {
    "human_social": -2.45,
    "learning": -1.35,
    "technology_inclusion": -0.30,
    "policy_economy": 0.82,
    "nature_environment": 2.12,
    "cocreation": 2.90,
}


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def layer_for(row):
    core = row["dei_core_score"]
    bridge = row["bridge_score"]
    expanded = row["expanded_score"]
    core_hits = row["core_concept_count"]
    org = row["org_group"]

    if core >= 10 or (core_hits >= 3 and core >= 6) or (org == "ダイバーシティ推進センター" and core >= 4):
        return "core"
    if core >= 3.5 or (core_hits >= 1 and bridge + expanded >= 8):
        return "adjacent"
    if expanded >= 12 or bridge + expanded >= 18:
        return "potential"
    return "outside"


def classify_faculty():
    data = v0.load()
    rows = []
    for f in data["faculty"]:
        concept_scores, axis_scores, evidence = v0.score_faculty(f)
        core = sum(concept_scores.get(c, 0) for c in CORE_CONCEPTS)
        bridge = sum(concept_scores.get(c, 0) for c in BRIDGE_CONCEPTS)
        expanded = sum(concept_scores.get(c, 0) for c in EXPANDED_CONCEPTS)
        total = sum(concept_scores.values())
        primary_axis = max(axis_scores.items(), key=lambda x: x[1])[0] if axis_scores else ""
        row = {
            **f,
            "concept_scores": concept_scores,
            "axis_scores": axis_scores,
            "concept_evidence": evidence,
            "dei_core_score": round(core, 2),
            "bridge_score": round(bridge, 2),
            "expanded_score": round(expanded, 2),
            "total_score": round(total, 2),
            "core_concept_count": len(set(concept_scores) & CORE_CONCEPTS),
            "primary_axis": primary_axis,
            "primary_axis_label": v0.AXES[primary_axis][0] if primary_axis else "",
            "org_group": v0.org_group(f.get("affiliationPosition", "")),
        }
        row["layer"] = layer_for(row)
        row["centered_score"] = round(core * 2.3 + bridge * 0.72 + expanded * 0.42 + row["core_concept_count"] * 2.0, 2)
        rows.append(row)
    return data, rows


def edge_weight(a, b):
    shared = sorted(set(a["concept_scores"]) & set(b["concept_scores"]))
    if not shared:
        return 0, []
    weight = 0.0
    for c in shared:
        base = min(a["concept_scores"][c], b["concept_scores"][c])
        if c in CORE_CONCEPTS:
            weight += base * 2.4
        elif c in BRIDGE_CONCEPTS:
            weight += base * 1.15
        elif c in EXPANDED_CONCEPTS:
            weight += base * 0.75
        else:
            weight += base * 0.4
    if a["layer"] == "core" or b["layer"] == "core":
        weight *= 1.18
    return round(weight, 2), shared


def select_nodes(rows):
    core = [r for r in rows if r["layer"] == "core"]
    adjacent = [r for r in rows if r["layer"] == "adjacent"]
    potential = [r for r in rows if r["layer"] == "potential"]

    core = sorted(core, key=lambda r: r["centered_score"], reverse=True)[:56]
    adjacent = sorted(adjacent, key=lambda r: r["centered_score"], reverse=True)[:54]
    potential = sorted(potential, key=lambda r: r["centered_score"], reverse=True)[:44]

    selected = core + adjacent + potential
    selected_ids = {r["systemId"] for r in selected}

    raw_edges = []
    for a, b in combinations(selected, 2):
        w, shared = edge_weight(a, b)
        if w >= 3.0:
            raw_edges.append({
                "source": a["systemId"],
                "target": b["systemId"],
                "source_name": a["name"],
                "target_name": b["name"],
                "weight": w,
                "shared_concepts": " / ".join(v0.CONCEPT_LABEL[c] for c in shared),
            })

    connected_to_center = set(r["systemId"] for r in selected if r["layer"] == "core")
    for e in raw_edges:
        if e["source"] in connected_to_center or e["target"] in connected_to_center:
            connected_to_center.add(e["source"])
            connected_to_center.add(e["target"])

    final = [r for r in selected if r["layer"] != "potential" or r["systemId"] in connected_to_center or r["expanded_score"] >= 18 or r["centered_score"] >= 15]
    final_ids = {r["systemId"] for r in final}
    edges = [e for e in raw_edges if e["source"] in final_ids and e["target"] in final_ids]
    edges.sort(key=lambda e: e["weight"], reverse=True)
    return final, edges[:520]


def compute_positions(rows, edges, width=1500, height=980):
    random.seed(45)
    center = (width / 2, height / 2 + 24)
    grouped = {k: [] for k in LAYER_STYLE}
    for r in sorted(rows, key=lambda x: x["centered_score"], reverse=True):
        grouped[r["layer"]].append(r)

    pos = {}
    for layer, items in grouped.items():
        radius = LAYER_STYLE[layer][2]
        by_theme = {}
        for r in items:
            by_theme.setdefault(r["primary_axis"], []).append(r)
        for theme, theme_items in by_theme.items():
            theme_items = sorted(theme_items, key=lambda x: x["centered_score"], reverse=True)
            base = THEME_ANGLE.get(r["primary_axis"], random.random() * math.tau)
            span = 0.82 if layer != "core" else 0.62
            n = len(theme_items)
            for idx, r in enumerate(theme_items):
                offset = 0 if n == 1 else (idx / (n - 1) - 0.5) * span
                angle = base + offset + random.uniform(-0.045, 0.045)
                rr = radius + random.uniform(-10, 10)
                pos[r["systemId"]] = [center[0] + rr * math.cos(angle), center[1] + rr * math.sin(angle)]

    idset = {r["systemId"] for r in rows}
    edge_map = [(e["source"], e["target"], e["weight"]) for e in edges if e["source"] in idset and e["target"] in idset]
    layer_radius = {k: v[2] for k, v in LAYER_STYLE.items()}
    layer_lookup = {r["systemId"]: r["layer"] for r in rows}
    theme_lookup = {r["systemId"]: r["primary_axis"] for r in rows}

    for step in range(90):
        disp = {r["systemId"]: [0.0, 0.0] for r in rows}
        ids = list(disp)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                d = math.hypot(dx, dy) + 0.01
                f = 85 / d
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for a, b, w in edge_map[:320]:
            dx = pos[a][0] - pos[b][0]
            dy = pos[a][1] - pos[b][1]
            d = math.hypot(dx, dy) + 0.01
            f = min(w, 26) * 0.035
            disp[a][0] -= dx / d * f
            disp[a][1] -= dy / d * f
            disp[b][0] += dx / d * f
            disp[b][1] += dy / d * f
        for r in rows:
            sid = r["systemId"]
            layer = layer_lookup[sid]
            angle = math.atan2(pos[sid][1] - center[1], pos[sid][0] - center[0])
            target_r = layer_radius[layer]
            current_r = math.hypot(pos[sid][0] - center[0], pos[sid][1] - center[1]) + 0.01
            radial = (target_r - current_r) * 0.09
            disp[sid][0] += math.cos(angle) * radial
            disp[sid][1] += math.sin(angle) * radial
            theme_angle = THEME_ANGLE.get(theme_lookup[sid], angle)
            target = [center[0] + target_r * math.cos(theme_angle), center[1] + target_r * math.sin(theme_angle)]
            disp[sid][0] += (target[0] - pos[sid][0]) * 0.018
            disp[sid][1] += (target[1] - pos[sid][1]) * 0.018
        temp = 2.2 * (1 - step / 90)
        for sid, (dx, dy) in disp.items():
            d = math.hypot(dx, dy) + 0.01
            pos[sid][0] += dx / d * min(d, temp)
            pos[sid][1] += dy / d * min(d, temp)
            pos[sid][0] = min(width - 120, max(120, pos[sid][0]))
            pos[sid][1] = min(height - 92, max(110, pos[sid][1]))
    return pos


def render_svg(path, rows, edges):
    width, height = 1500, 980
    center = (width / 2, height / 2 + 24)
    pos = compute_positions(rows, edges, width, height)
    row_by_id = {r["systemId"]: r for r in rows}
    max_w = max([e["weight"] for e in edges] or [1])
    max_score = max([r["centered_score"] for r in rows] or [1])
    min_score = min([r["centered_score"] for r in rows] or [0])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f4f4f2"/>',
        f'<rect x="18" y="14" width="{width-36}" height="{height-64}" fill="#fffefa" stroke="#d4d4d0"/>',
        '<defs><filter id="soft"><feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-opacity="0.18"/></filter></defs>',
        '<text x="52" y="54" font-size="25" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#20242c">埼玉大学 ダイバーシティ科学・DEI中心ネットワーク Ver.1</text>',
        '<text x="52" y="80" font-size="13" font-family="Arial, Meiryo, sans-serif" fill="#60646f">中心＝DEIに直接関わる研究。外側＝接続領域・周辺ポテンシャル。自然・社会・学びは、中心との距離として読む。</text>',
    ]

    for layer, (label, color, radius) in LAYER_STYLE.items():
        parts.append(f'<circle cx="{center[0]}" cy="{center[1]}" r="{radius}" fill="none" stroke="{color}" stroke-opacity="0.18" stroke-width="2"/>')
        parts.append(f'<text x="{center[0]+radius+10:.1f}" y="{center[1]-6:.1f}" font-size="12" font-family="Arial, Meiryo, sans-serif" fill="{color}" opacity="0.9">{esc(label)}</text>')

    parts.append('<g opacity="0.22">')
    for e in edges[:430]:
        a, b = e["source"], e["target"]
        if a not in pos or b not in pos:
            continue
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        source = row_by_id[a]
        target = row_by_id[b]
        color = "#d84f57" if source["layer"] == "core" or target["layer"] == "core" else THEME_COLOR.get(source["primary_axis"], "#999999")
        sw = 0.35 + 3.6 * (e["weight"] / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * 0.018
        my = (y1 + y2) / 2 + (x2 - x1) * 0.018
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")

    for r in sorted(rows, key=lambda x: x["centered_score"]):
        x, y = pos[r["systemId"]]
        score = r["centered_score"]
        scale = ((score - min_score) / max(1, max_score - min_score)) ** 0.62
        radius = 5.8 + 18 * scale
        fill = LAYER_STYLE[r["layer"]][1]
        stroke = THEME_COLOR.get(r["primary_axis"], "#777")
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{fill}" fill-opacity="0.86" stroke="{stroke}" stroke-width="2"/>')
        if r["layer"] == "core":
            parts.append(f'<line x1="{center[0]:.1f}" y1="{center[1]:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="#d84f57" stroke-opacity="0.10" stroke-width="1.5"/>')

    boxes = []
    for r in sorted(rows, key=lambda x: (x["layer"] != "core", -x["centered_score"])):
        x, y = pos[r["systemId"]]
        score = r["centered_score"]
        fs = 8.0 + 9.2 * ((score - min_score) / max(1, max_score - min_score)) ** 0.65
        if r["layer"] == "potential" and score < 28 and len(boxes) > 72:
            continue
        if r["layer"] == "adjacent" and score < 24 and len(boxes) > 84:
            continue
        label = r["name"]
        lw = len(label) * fs * 0.62
        candidates = [(8, -8), (8, 16), (-lw - 8, -8), (-lw - 8, 16), (0, -24), (0, 31)]
        lx, ly = x + 8, y - 8
        for ox, oy in candidates:
            cand = [x + ox, y + oy - fs, x + ox + lw, y + oy + 4]
            if all(cand[2] < b[0] or cand[0] > b[2] or cand[3] < b[1] or cand[1] > b[3] for b in boxes):
                lx, ly = x + ox, y + oy
                boxes.append(cand)
                break
        lx = min(width - 52 - lw, max(44, lx))
        ly = min(height - 64, max(94, ly))
        weight = "700" if r["layer"] == "core" or score > 40 else "500"
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" stroke="#fffefa" stroke-width="3" paint-order="stroke">{esc(label)}</text>')

    lx, ly = 48, height - 190
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (layer, (label, color, _)) in enumerate(LAYER_STYLE.items()):
        y = ly + i * 24
        parts.append(f'<circle cx="{lx}" cy="{y}" r="7" fill="{color}"/><text x="{lx+16}" y="{y+5}">{esc(label)}</text>')
    theme_y = ly + 86
    parts.append(f'<text x="{lx}" y="{theme_y}" font-size="12" fill="#666">外枠色＝主な接続テーマ</text>')
    for i, (axis, color) in enumerate(THEME_COLOR.items()):
        y = theme_y + 18 + i * 16
        parts.append(f'<rect x="{lx}" y="{y-8}" width="12" height="12" fill="{color}"/><text x="{lx+18}" y="{y+3}" font-size="11">{esc(v0.AXES[axis][0])}</text>')
    parts.append("</g>")

    parts.append(f'<text x="{width/2-252:.1f}" y="{height-20}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">▲DEI中心から、接続領域、周辺ポテンシャルへ広がる研究者ネットワーク</text>')
    parts.append("</svg>")
    svg = "\n".join(parts)
    path.write_text(svg, encoding="utf-8")
    path.with_suffix(".html").write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>" + svg + "</div>", encoding="utf-8")


def main():
    data, all_rows = classify_faculty()
    selected, edges = select_nodes(all_rows)

    rows_csv = [["systemId", "name", "affiliation", "org_group", "layer", "dei_core_score", "bridge_score", "expanded_score", "centered_score", "primary_axis", "concepts", "evidence", "url"]]
    for r in sorted(selected, key=lambda x: ({"core": 0, "adjacent": 1, "potential": 2}[x["layer"]], -x["centered_score"])):
        concepts = " / ".join(
            f"{v0.CONCEPT_LABEL[c]}:{r['concept_scores'][c]:.1f}"
            for c in sorted(r["concept_scores"], key=lambda c: r["concept_scores"][c], reverse=True)
        )
        evidence = " ; ".join(f"{v0.CONCEPT_LABEL[c]}={','.join(v[:6])}" for c, v in r["concept_evidence"].items())
        rows_csv.append([
            r["systemId"], r["name"], r["affiliationPosition"], r["org_group"], LAYER_STYLE[r["layer"]][0],
            r["dei_core_score"], r["bridge_score"], r["expanded_score"], r["centered_score"],
            r["primary_axis_label"], concepts, evidence, r["url"],
        ])
    write_csv(OUT / "dei_centered_v1_faculty_layers.csv", rows_csv)

    edge_csv = [["source", "target", "source_name", "target_name", "weight", "shared_concepts"]]
    for e in edges:
        edge_csv.append([e["source"], e["target"], e["source_name"], e["target_name"], e["weight"], e["shared_concepts"]])
    write_csv(OUT / "dei_centered_v1_edges.csv", edge_csv)

    layer_counts = {}
    for r in selected:
        layer_counts[LAYER_STYLE[r["layer"]][0]] = layer_counts.get(LAYER_STYLE[r["layer"]][0], 0) + 1
    summary = {
        "source": data["source"],
        "collectedAt": data["collectedAt"],
        "allFaculty": data["total"],
        "detailedFaculty": data.get("detailedCount"),
        "selectedFaculty": len(selected),
        "edges": len(edges),
        "layerCounts": layer_counts,
        "method": "DEI-centered Ver.1. Direct DEI concepts define the core layer; education, policy, technology, welfare and community concepts define adjacent connections; biodiversity, ecology and environmental diversity concepts are retained as outer potential when they connect to the DEI-centered network. Japanese/English variants are normalized by the concept dictionary from Ver.0.",
    }
    (OUT / "dei_centered_v1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    render_svg(OUT / "dei_centered_v1_network.svg", selected, edges)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
