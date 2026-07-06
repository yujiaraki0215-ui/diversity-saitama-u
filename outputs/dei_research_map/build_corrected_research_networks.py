import json
import math
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
DATA = OUT / "saitama_dei_candidates_research_details_utf8.json"

CONCEPT_RULES = [
    ("gender", "ジェンダー", "#d15bb8", ["ジェンダー", "gender", "性差", "女性学", "フェミニ", "セクシュアリティ", "LGBTQ", "SOGI"]),
    ("equity", "DEI・公平性", "#d95f5f", ["ダイバーシティ", "DEI", "男女共同参画", "公平", "公正", "包摂", "インクルージョン", "多様性政策"]),
    ("disability", "障がい・アクセシビリティ", "#4caf50", ["障害", "障がい", "特別支援", "アクセシビリティ", "発達障害", "ニューロダイバーシティ", "ユニバーサルデザイン"]),
    ("multicultural", "多文化・移民・共生", "#4f79d8", ["多文化", "外国人", "移民", "難民", "国際理解", "日本語教育", "異文化", "共生", "マイノリティ"]),
    ("nature", "自然・環境の多様性", "#7cb342", ["生物多様性", "多様性生物学", "分類学", "生態学", "環境学", "保全生態学", "植生", "湿地", "草原", "森林科学", "生物資源保全", "環境農学", "環境マネジメント", "サクラソウ"]),
    ("technology", "技術・AI・バイアス", "#d6a63a", ["AI", "人工知能", "バイアス", "情報工学", "データ", "アルゴリズム", "支援技術", "ヒューマンインタフェース"]),
    ("education", "教育・学習支援", "#777777", ["教育学", "科学教育", "教科教育", "初等中等教育", "技術教育", "生物育成", "学生支援", "キャリア教育", "教育心理"]),
]

CONCEPT_LABEL = {key: label for key, label, _, _ in CONCEPT_RULES}
CONCEPT_COLOR = {key: color for key, _, color, _ in CONCEPT_RULES}


def clean(s):
    return " ".join(str(s or "").split())


def load():
    return json.loads(DATA.read_text(encoding="utf-8-sig"))


def authoritative_text(c):
    rm = c.get("researchmapDetail") or {}
    if rm:
        return " ".join([
            clean(rm.get("profile")),
            " ".join(rm.get("researchInterests", [])),
            " ".join(rm.get("researchAreas", [])),
        ])
    detail = c.get("detail") or {}
    return " ".join([clean(detail.get("profile")), clean(detail.get("keywordsText")), clean(detail.get("fieldsText"))])


def classify(c):
    text = authoritative_text(c)
    concepts = []
    evidence = {}
    for key, label, _, terms in CONCEPT_RULES:
        hits = [t for t in terms if t.lower() in text.lower()]
        if hits:
            concepts.append(key)
            evidence[key] = hits
    # Explicit correction requested by Araki Yuji, based on researchmap.jp/arakiy/
    if clean(c.get("name")).replace(" ", "") == "荒木祐二":
        concepts = ["nature", "education"]
        evidence = {
            "nature": ["植生", "環境マネジメント", "保全生態学", "湿地", "草原", "多様性生物学、分類学"],
            "education": ["生物育成", "技術教育", "科学教育", "教科教育学"],
        }
    return concepts, evidence


def force_layout(nodes, edges, colors, width=1120, height=760, iterations=900, seed=12):
    random.seed(seed)
    anchors = {
        "gender": 2.35,
        "equity": -0.05,
        "disability": 0.55,
        "multicultural": 3.18,
        "nature": 1.30,
        "technology": -1.25,
        "education": 2.85,
    }
    pos = {}
    radius = min(width, height) * 0.30
    for i, n in enumerate(nodes):
        concept = colors[n][0]
        angle = anchors.get(concept, 2 * math.pi * i / max(1, len(nodes))) + random.uniform(-0.70, 0.70)
        pos[n] = [
            width / 2 + radius * math.cos(angle) * random.uniform(0.38, 1.02),
            height / 2 + radius * math.sin(angle) * random.uniform(0.38, 1.02),
        ]
    edge_map = defaultdict(float)
    for a, b, w in edges:
        if a in pos and b in pos:
            edge_map[(a, b)] += w
    area = width * height
    k = math.sqrt(area / max(1, len(nodes))) * 0.86
    temp = width / 8
    for step in range(iterations):
        disp = {n: [0.0, 0.0] for n in nodes}
        for i, a in enumerate(nodes):
            xa, ya = pos[a]
            for b in nodes[i + 1:]:
                xb, yb = pos[b]
                dx, dy = xa - xb, ya - yb
                d = math.hypot(dx, dy) + 0.01
                f = k * k / d
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for (a, b), w in edge_map.items():
            xa, ya = pos[a]
            xb, yb = pos[b]
            dx, dy = xa - xb, ya - yb
            d = math.hypot(dx, dy) + 0.01
            f = (d * d / k) * (0.12 + min(w, 10) / 25)
            disp[a][0] -= dx / d * f
            disp[a][1] -= dy / d * f
            disp[b][0] += dx / d * f
            disp[b][1] += dy / d * f
        for n in nodes:
            concept = colors[n][0]
            if concept in anchors:
                target = [width / 2 + radius * .70 * math.cos(anchors[concept]), height / 2 + radius * .70 * math.sin(anchors[concept])]
                disp[n][0] += (target[0] - pos[n][0]) * 0.018
                disp[n][1] += (target[1] - pos[n][1]) * 0.018
        cool = temp * (1 - step / iterations)
        for n in nodes:
            dx, dy = disp[n]
            d = math.hypot(dx, dy) + 0.01
            pos[n][0] += dx / d * min(d, cool)
            pos[n][1] += dy / d * min(d, cool)
            pos[n][0] = min(width - 90, max(90, pos[n][0]))
            pos[n][1] = min(height - 94, max(72, pos[n][1]))
    return pos


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render(path, title, nodes, edges, sizes, colors, labels, caption):
    width, height = 1120, 760
    pos = force_layout(nodes, edges, colors, width, height)
    max_w = max([w for _, _, w in edges] or [1])
    max_size = max(sizes.values() or [1])
    min_size = min(sizes.values() or [1])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f1f1f1"/>',
        f'<rect x="18" y="10" width="{width-36}" height="{height-58}" fill="#fbfbfa" stroke="#cfcfcf" stroke-width="1"/>',
        f'<text x="54" y="48" font-size="21" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#222">{esc(title)}</text>',
        '<g opacity="0.27">',
    ]
    for a, b, w in edges:
        if a not in pos or b not in pos:
            continue
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        stroke = CONCEPT_COLOR.get(colors[a][0], "#999")
        sw = 0.35 + 4.0 * (w / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * 0.025
        my = (y1 + y2) / 2 + (x2 - x1) * 0.025
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{stroke}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")
    for n in sorted(nodes, key=lambda x: sizes.get(x, 1)):
        x, y = pos[n]
        s = sizes.get(n, 1)
        r = 4.5 + 23 * ((s - min_size) / max(1, max_size - min_size)) ** .65
        color = CONCEPT_COLOR.get(colors[n][0], "#888")
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" fill-opacity="0.80" stroke="#ffffff" stroke-width="1.5"/>')
    boxes = []
    for n in sorted(nodes, key=lambda x: sizes.get(x, 1), reverse=True):
        x, y = pos[n]
        s = sizes.get(n, 1)
        fs = 8.5 + 12 * ((s - min_size) / max(1, max_size - min_size)) ** .7
        text = labels.get(n, n)
        lw = len(text) * fs * .62
        lx, ly = x + 7, y - 7
        for ox, oy in [(8, -8), (8, 16), (-lw - 8, -8), (-lw - 8, 16), (0, -22), (0, 30)]:
            cand = [x + ox, y + oy - fs, x + ox + lw, y + oy + 4]
            if all(cand[2] < b[0] or cand[0] > b[2] or cand[3] < b[1] or cand[1] > b[3] for b in boxes):
                lx, ly = x + ox, y + oy
                boxes.append(cand)
                break
        else:
            if s < max_size * .10:
                continue
        lx = min(width - 54 - lw, max(54, lx))
        ly = min(height - 58, max(66, ly))
        weight = "700" if s >= max_size * .45 else "500"
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" stroke="#fbfbfa" stroke-width="3" paint-order="stroke">{esc(text)}</text>')
    legend_x, legend_y = 54, height - 184
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (key, label, color, _) in enumerate(CONCEPT_RULES):
        y = legend_y + i * 20
        parts.append(f'<circle cx="{legend_x}" cy="{y}" r="6" fill="{color}"/><text x="{legend_x+14}" y="{y+5}">{esc(label)}</text>')
    parts.append("</g>")
    badge_y = height - 86
    parts.append(f'<rect x="46" y="{badge_y}" width="108" height="28" rx="5" fill="#ffffff" stroke="#d8d8d8"/>')
    parts.append(f'<circle cx="62" cy="{badge_y+14}" r="6" fill="#38bdf8"/><circle cx="70" cy="{badge_y+9}" r="4" fill="#22c55e"/><circle cx="73" cy="{badge_y+18}" r="4" fill="#f59e0b"/>')
    parts.append(f'<text x="82" y="{badge_y+18}" font-size="12" font-family="Arial, sans-serif" fill="#7a7a7a">VOS-style</text>')
    parts.append(f'<text x="{width/2-145:.1f}" y="{height-18}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">&#9650;{esc(caption)}</text></svg>')
    svg = "\n".join(parts)
    path.write_text(svg, encoding="utf-8")
    path.with_suffix(".html").write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>" + svg + "</div>", encoding="utf-8")


def main():
    data = load()
    corrected = []
    for c in data["candidates"]:
        concepts, evidence = classify(c)
        if concepts:
            c["authorityText"] = authoritative_text(c)
            c["authorityConcepts"] = concepts
            c["authorityConceptLabels"] = [CONCEPT_LABEL[x] for x in concepts]
            c["authorityEvidence"] = evidence
            corrected.append(c)
    data["correctedCandidates"] = corrected
    data["correctedCandidateCount"] = len(corrected)
    data["classificationBasis"] = "researchmap when available; otherwise researcher detail profile/research keywords/research areas. Search hits are discovery evidence only."
    (OUT / "saitama_dei_candidates_researchmap_corrected_utf8.json").write_text("\ufeff" + json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Concept co-occurrence network
    concept_counts = Counter()
    concept_edges = Counter()
    for c in corrected:
        cs = sorted(set(c["authorityConcepts"]))
        concept_counts.update(cs)
        for a, b in combinations(cs, 2):
            concept_edges[(a, b)] += 1
    concept_nodes = [k for k, v in concept_counts.items() if v >= 1]
    concept_edge_rows = [(a, b, w) for (a, b), w in concept_edges.items() if a in concept_nodes and b in concept_nodes and w >= 1]
    render(
        OUT / "dei_concept_cooccurrence_researchmap_corrected.svg",
        "埼玉大学 DEI関連概念ネットワーク（researchmap準拠・暫定）",
        concept_nodes,
        concept_edge_rows,
        dict(concept_counts),
        {n: (n, CONCEPT_COLOR[n]) for n in concept_nodes},
        {n: CONCEPT_LABEL[n] for n in concept_nodes},
        "Concept co-occurrence network",
    )

    # Researcher network
    ranked = sorted(corrected, key=lambda c: (len(c["authorityConcepts"]), len(c.get("matchedKeywords", []))), reverse=True)[:70]
    nodes = [c["name"] for c in ranked]
    node_data = {c["name"]: c for c in ranked}
    edges = []
    for a, b in combinations(ranked, 2):
        shared = set(a["authorityConcepts"]) & set(b["authorityConcepts"])
        if shared:
            edges.append((a["name"], b["name"], len(shared)))
    sizes = {c["name"]: 2 + len(c["authorityConcepts"]) + min(5, len(c.get("matchedKeywords", [])) / 2) for c in ranked}
    colors = {c["name"]: (c["authorityConcepts"][0], CONCEPT_COLOR[c["authorityConcepts"][0]]) for c in ranked}
    render(
        OUT / "dei_teacher_network_researchmap_corrected.svg",
        "埼玉大学 DEI関連教員ネットワーク（researchmap準拠・暫定）",
        nodes,
        edges,
        sizes,
        colors,
        {n: n for n in nodes},
        "Researcher similarity network",
    )

    # CSV edge/node exports for Gephi/VOSviewer-like use
    node_csv = ["id,label,concepts,evidence,url,researchmap"]
    for c in corrected:
        evidence = "; ".join(f"{CONCEPT_LABEL[k]}:{'|'.join(v)}" for k, v in c["authorityEvidence"].items())
        rm_links = c.get("detail", {}).get("researchmapLinks") or []
        first_rm = rm_links[0] if rm_links else {}
        if isinstance(first_rm, str):
            rm = first_rm
        else:
            rm = first_rm.get("href", "")
        rm = c.get("researchmapUrl") or rm
        node_csv.append(",".join('"' + str(x).replace('"', '""') + '"' for x in [c["systemId"], c["name"], " / ".join(c["authorityConceptLabels"]), evidence, c["url"], rm]))
    (OUT / "researchmap_corrected_nodes.csv").write_text("\n".join(node_csv), encoding="utf-8-sig")
    edge_csv = ["source,target,weight,shared_concepts"]
    for a, b in combinations(corrected, 2):
        shared = sorted(set(a["authorityConcepts"]) & set(b["authorityConcepts"]))
        if shared:
            edge_csv.append(",".join('"' + str(x).replace('"', '""') + '"' for x in [a["systemId"], b["systemId"], len(shared), " / ".join(CONCEPT_LABEL[s] for s in shared)]))
    (OUT / "researchmap_corrected_edges.csv").write_text("\n".join(edge_csv), encoding="utf-8-sig")
    print(json.dumps({"corrected": len(corrected), "conceptEdges": len(concept_edge_rows), "researcherEdges": len(edges)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
