import csv
import importlib.util
import json
import math
import random
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
BASE_SCRIPT = OUT / "build_potential_map_v0.py"

spec = importlib.util.spec_from_file_location("potential_v0", BASE_SCRIPT)
v0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v0)

MAP_TITLE = "埼玉大学 ダイバーシティ科学 3層ネットワークマップ Ver.1"
DEFINITION = "ダイバーシティ科学とは、人・社会・自然に存在する多様性を尊重するだけでなく、それらの相互作用を通じて生じる課題を分析し、公正で持続可能な社会の実現を目指す学際的研究領域である。"

LAYERS = {
    "human": ("人の多様性", "Human Diversity", "#d84f57"),
    "social": ("社会の多様性", "Social Diversity", "#4f79d8"),
    "ecological": ("生態系・自然の多様性", "Ecological Diversity", "#70ad47"),
}

CONNECTORS = {
    "justice": ("公正・人権", "#8e63ce"),
    "inclusion": ("包摂・参加", "#d9a32f"),
    "sustainability": ("持続可能性", "#2aa876"),
    "coexistence": ("共生", "#22a6b3"),
    "resilience": ("レジリエンス", "#6c5ce7"),
    "wellbeing": ("ウェルビーイング", "#e17055"),
    "implementation": ("社会実装・地域連携", "#636e72"),
}

SECTION_WEIGHTS = v0.SECTION_WEIGHTS

LAYER_CONCEPTS = [
    ("gender", "ジェンダー", "human", ["gender", "ジェンダー", "性差", "女性", "feminism", "フェミニ"]),
    ("sexuality", "セクシュアリティ", "human", ["sexuality", "lgbt", "lgbtq", "性的マイノリティ", "セクシュアリティ"]),
    ("disability", "障害・アクセシビリティ", "human", ["disability", "disabilities", "障害", "障がい", "発達障害", "特別支援", "accessibility", "アクセシビリティ", "ユニバーサルデザイン", "バリアフリー"]),
    ("age_family", "年齢・家族・ライフコース", "human", ["age", "aging", "elderly", "年齢", "高齢", "老年", "家族", "ライフコース", "子育て"]),
    ("culture_language", "文化・言語・国籍", "human", ["culture", "cultural", "language", "nationality", "multicultural", "intercultural", "文化", "多文化", "異文化", "言語", "日本語教育", "国籍", "外国人", "移民", "外国ルーツ", "宗教"]),
    ("socioeconomic", "社会経済状況", "human", ["poverty", "inequality", "socioeconomic", "貧困", "格差", "階層", "不平等", "経済的"]),

    ("region_community", "地域・コミュニティ", "social", ["region", "regional", "community", "local", "地域", "コミュニティ", "地域社会", "まちづくり"]),
    ("school_education", "学校・教育", "social", ["school", "education", "learning", "curriculum", "pedagogy", "学校", "学校教育", "教育", "学習", "授業", "カリキュラム"]),
    ("organization_work", "組織・働き方", "social", ["organization", "organisational", "work", "labor", "labour", "career", "employment", "組織", "働き方", "労働", "雇用", "キャリア", "就労"]),
    ("institution_policy", "制度・政策・ガバナンス", "social", ["institution", "policy", "governance", "law", "制度", "政策", "ガバナンス", "行政", "法"]),
    ("social_inclusion", "包摂・公正", "social", ["inclusion", "inclusive", "equity", "justice", "fairness", "包摂", "インクルージョン", "公正", "公平", "参加", "社会参加"]),

    ("biodiversity", "生物多様性", "ecological", ["biodiversity", "biological diversity", "species diversity", "生物多様性", "多様性生物学", "ネイチャーポジティブ", "nature positive"]),
    ("ecosystem", "生態系", "ecological", ["ecology", "ecosystem", "ecological", "生態", "生態系", "植生", "保全生態学", "保全", "絶滅危惧"]),
    ("environment_climate", "環境・気候変動", "ecological", ["environment", "environmental", "climate", "環境", "環境マネジメント", "環境管理", "気候", "気候変動"]),
    ("disaster_resilience", "防災・レジリエンス", "ecological", ["disaster", "resilience", "resilient", "防災", "災害", "レジリエンス", "復興"]),
    ("circular_society", "サステナビリティ・循環型社会", "ecological", ["sustainability", "sustainable", "sdgs", "circular", "recycling", "持続可能", "サステナ", "循環型", "循環", "リサイクル"]),
]

CONNECTOR_CONCEPTS = [
    ("human_rights", "人権", "justice", ["human rights", "rights", "人権", "権利"]),
    ("justice_equity", "公正", "justice", ["justice", "equity", "fairness", "公正", "公平", "平等"]),
    ("inclusion_participation", "包摂", "inclusion", ["inclusion", "inclusive", "participation", "agency", "包摂", "インクルージョン", "参加", "社会参加", "エージェンシー"]),
    ("access_care", "アクセシビリティ・ケア", "inclusion", ["accessibility", "accessible", "care", "アクセシビリティ", "ケア", "支援", "相談"]),
    ("sustainability", "持続可能性", "sustainability", ["sustainability", "sustainable", "sdgs", "持続可能", "サステナ"]),
    ("coexistence", "共生", "coexistence", ["coexistence", "symbiosis", "共生", "共存", "共創"]),
    ("resilience", "レジリエンス", "resilience", ["resilience", "resilient", "レジリエンス", "防災", "災害", "復興"]),
    ("wellbeing", "ウェルビーイング", "wellbeing", ["well-being", "wellbeing", "well being", "quality of life", "qol", "ウェルビーイング", "幸福", "健康", "福祉"]),
    ("implementation", "社会実装", "implementation", ["implementation", "social implementation", "社会実装", "実装", "実践研究", "アクションリサーチ"]),
    ("regional_collaboration", "地域連携", "implementation", ["regional collaboration", "community collaboration", "collaboration", "地域連携", "協働", "市民", "地域"]),
]


def clean(s):
    return " ".join(str(s or "").split())


def norm(s):
    return clean(s).lower()


def count_hits(text, terms):
    t = norm(text)
    hits = []
    for term in terms:
        q = term.lower()
        if re.search(r"[a-z]", q):
            if re.search(r"(?<![a-z])" + re.escape(q) + r"(?![a-z])", t):
                hits.append(term)
        elif q in t:
            hits.append(term)
    return hits


def evidence_sections(f):
    return v0.evidence_sections(f)


def score_items(f, item_defs):
    sections = evidence_sections(f)
    scores = defaultdict(float)
    evidence = defaultdict(list)
    for item_id, label, group, terms in item_defs:
        for section, text in sections.items():
            hits = count_hits(text, terms)
            if hits:
                weight = SECTION_WEIGHTS[section]
                scores[item_id] += weight * len(set(hits))
                for h in hits:
                    ev = f"{section}:{h}"
                    if ev not in evidence[item_id]:
                        evidence[item_id].append(ev)
    return scores, evidence


def classify_faculty():
    data = v0.load()
    rows = []
    layer_meta = {item_id: (label, layer) for item_id, label, layer, _ in LAYER_CONCEPTS}
    connector_meta = {item_id: (label, connector) for item_id, label, connector, _ in CONNECTOR_CONCEPTS}
    for f in data["faculty"]:
        layer_scores_raw, layer_evidence = score_items(f, LAYER_CONCEPTS)
        connector_scores_raw, connector_evidence = score_items(f, CONNECTOR_CONCEPTS)

        layer_scores = defaultdict(float)
        for cid, score in layer_scores_raw.items():
            layer_scores[layer_meta[cid][1]] += score
        connector_scores = defaultdict(float)
        for cid, score in connector_scores_raw.items():
            connector_scores[connector_meta[cid][1]] += score

        diversity_score = sum(layer_scores.values())
        connector_score = sum(connector_scores.values())
        layer_count = sum(1 for v in layer_scores.values() if v >= 3)
        connector_count = sum(1 for v in connector_scores.values() if v >= 2.5)
        total = diversity_score + connector_score * 1.15 + layer_count * 4 + connector_count * 2.5
        primary_layer = max(layer_scores.items(), key=lambda x: x[1])[0] if layer_scores else ""
        primary_connector = max(connector_scores.items(), key=lambda x: x[1])[0] if connector_scores else ""

        if total < 9 or diversity_score < 3:
            continue

        rows.append({
            **f,
            "layer_scores": dict(layer_scores),
            "connector_scores": dict(connector_scores),
            "layer_concept_scores": dict(layer_scores_raw),
            "connector_concept_scores": dict(connector_scores_raw),
            "layer_evidence": dict(layer_evidence),
            "connector_evidence": dict(connector_evidence),
            "diversity_score": round(diversity_score, 2),
            "connector_score": round(connector_score, 2),
            "total_score": round(total, 2),
            "layer_count": layer_count,
            "connector_count": connector_count,
            "primary_layer": primary_layer,
            "primary_connector": primary_connector,
            "org_group": v0.org_group(f.get("affiliationPosition", "")),
        })
    rows.sort(key=lambda r: r["total_score"], reverse=True)
    return data, rows


def relation_weight(a, b):
    shared_layers = set(k for k, v in a["layer_scores"].items() if v >= 2.5) & set(k for k, v in b["layer_scores"].items() if v >= 2.5)
    shared_connectors = set(k for k, v in a["connector_scores"].items() if v >= 2.5) & set(k for k, v in b["connector_scores"].items() if v >= 2.5)
    if not shared_layers and not shared_connectors:
        return 0, [], []
    w = 0.0
    for layer in shared_layers:
        w += min(a["layer_scores"][layer], b["layer_scores"][layer]) * 0.85
    for connector in shared_connectors:
        w += min(a["connector_scores"][connector], b["connector_scores"][connector]) * 1.35
    if shared_layers and shared_connectors:
        w *= 1.18
    return round(w, 2), sorted(shared_layers), sorted(shared_connectors)


def select_for_map(rows):
    buckets = {"human": [], "social": [], "ecological": []}
    multi = []
    for r in rows:
        if r["layer_count"] >= 2 and r["connector_count"] >= 1:
            multi.append(r)
        if r["primary_layer"] in buckets:
            buckets[r["primary_layer"]].append(r)
    selected = []
    selected_ids = set()
    for r in multi[:38]:
        selected.append(r)
        selected_ids.add(r["systemId"])
    for layer in ("human", "social", "ecological"):
        for r in buckets[layer]:
            if len([x for x in selected if x["primary_layer"] == layer]) >= 36:
                break
            if r["systemId"] not in selected_ids:
                selected.append(r)
                selected_ids.add(r["systemId"])
    selected = sorted(selected, key=lambda r: r["total_score"], reverse=True)[:130]
    selected_ids = {r["systemId"] for r in selected}
    edges = []
    for a, b in combinations(selected, 2):
        w, layers, connectors = relation_weight(a, b)
        if w >= 4.5:
            edges.append({
                "source": a["systemId"],
                "target": b["systemId"],
                "source_name": a["name"],
                "target_name": b["name"],
                "weight": w,
                "shared_layers": " / ".join(LAYERS[x][0] for x in layers),
                "shared_connectors": " / ".join(CONNECTORS[x][0] for x in connectors),
            })
    edges.sort(key=lambda e: e["weight"], reverse=True)
    return selected, edges[:560]


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(rows)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def compute_positions(rows, edges, width=1500, height=980):
    random.seed(91)
    center = (width / 2, height / 2 + 20)
    anchors = {
        "human": (center[0] - 330, center[1] - 210),
        "social": (center[0] + 345, center[1] - 145),
        "ecological": (center[0] - 15, center[1] + 315),
    }
    connector_anchor = {
        "justice": (center[0] - 35, center[1] - 80),
        "inclusion": (center[0] - 130, center[1] - 25),
        "sustainability": (center[0] + 85, center[1] + 92),
        "coexistence": (center[0] + 35, center[1] + 5),
        "resilience": (center[0] + 135, center[1] + 10),
        "wellbeing": (center[0] - 80, center[1] + 80),
        "implementation": (center[0] + 5, center[1] + 145),
    }
    by_layer = defaultdict(list)
    for r in rows:
        by_layer[r["primary_layer"]].append(r)
    pos = {}
    for layer, items in by_layer.items():
        items.sort(key=lambda r: r["total_score"], reverse=True)
        ax, ay = anchors.get(layer, center)
        for i, r in enumerate(items):
            angle = 2 * math.pi * i / max(1, len(items)) + random.uniform(-0.12, 0.12)
            radius = 65 + 175 * (i / max(1, len(items) - 1)) ** 0.65 + random.uniform(-10, 12)
            pos[r["systemId"]] = [ax + radius * math.cos(angle), ay + radius * math.sin(angle)]
    row_by_id = {r["systemId"]: r for r in rows}
    edge_map = [(e["source"], e["target"], e["weight"]) for e in edges]
    ids = [r["systemId"] for r in rows]
    for step in range(230):
        disp = {sid: [0.0, 0.0] for sid in ids}
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                d = math.hypot(dx, dy) + 0.01
                f = 1450 / (d * d)
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for a, b, w in edge_map[:420]:
            dx = pos[a][0] - pos[b][0]
            dy = pos[a][1] - pos[b][1]
            d = math.hypot(dx, dy) + 0.01
            f = min(w, 34) * 0.055
            disp[a][0] -= dx / d * f
            disp[a][1] -= dy / d * f
            disp[b][0] += dx / d * f
            disp[b][1] += dy / d * f
        for sid in ids:
            r = row_by_id[sid]
            tx, ty = anchors.get(r["primary_layer"], center)
            disp[sid][0] += (tx - pos[sid][0]) * 0.012
            disp[sid][1] += (ty - pos[sid][1]) * 0.012
            if r["primary_connector"]:
                cx, cy = connector_anchor[r["primary_connector"]]
                disp[sid][0] += (cx - pos[sid][0]) * 0.004
                disp[sid][1] += (cy - pos[sid][1]) * 0.004
        temp = 3.2 * (1 - step / 230)
        for sid, (dx, dy) in disp.items():
            d = math.hypot(dx, dy) + 0.01
            pos[sid][0] += dx / d * min(d, temp)
            pos[sid][1] += dy / d * min(d, temp)
            pos[sid][0] = min(width - 108, max(108, pos[sid][0]))
            pos[sid][1] = min(height - 96, max(118, pos[sid][1]))
    return pos, anchors, connector_anchor


def render_svg(path, rows, edges):
    width, height = 1500, 980
    pos, anchors, connector_anchor = compute_positions(rows, edges, width, height)
    row_by_id = {r["systemId"]: r for r in rows}
    max_w = max([e["weight"] for e in edges] or [1])
    max_s = max([r["total_score"] for r in rows] or [1])
    min_s = min([r["total_score"] for r in rows] or [0])
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f4f4f2"/>',
        f'<rect x="18" y="14" width="{width-36}" height="{height-64}" fill="#fffefa" stroke="#d4d4d0"/>',
        '<defs><filter id="soft"><feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-opacity="0.18"/></filter></defs>',
        f'<text x="52" y="54" font-size="25" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#20242c">{esc(MAP_TITLE)}</text>',
        f'<text x="52" y="80" font-size="12" font-family="Arial, Meiryo, sans-serif" fill="#60646f">{esc(DEFINITION)}</text>',
    ]
    for layer, (jp, en, color) in LAYERS.items():
        ax, ay = anchors[layer]
        parts.append(f'<circle cx="{ax:.1f}" cy="{ay:.1f}" r="230" fill="{color}" fill-opacity="0.045" stroke="{color}" stroke-opacity="0.24" stroke-width="2"/>')
        label_y = max(128, ay - 250)
        parts.append(f'<text x="{ax:.1f}" y="{label_y:.1f}" text-anchor="middle" font-size="19" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="{color}">{esc(jp)}</text>')
        parts.append(f'<text x="{ax:.1f}" y="{label_y+22:.1f}" text-anchor="middle" font-size="11" font-family="Arial, sans-serif" fill="{color}">{esc(en)}</text>')
    parts.append('<g opacity="0.18">')
    for e in edges[:460]:
        a, b = e["source"], e["target"]
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        color = LAYERS[row_by_id[a]["primary_layer"]][2]
        sw = 0.3 + 4.2 * (e["weight"] / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * 0.018
        my = (y1 + y2) / 2 + (x2 - x1) * 0.018
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")
    for key, (label, color) in CONNECTORS.items():
        x, y = connector_anchor[key]
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="24" fill="{color}" fill-opacity="0.84" stroke="#ffffff" stroke-width="2" filter="url(#soft)"/>')
        parts.append(f'<text x="{x:.1f}" y="{y+40:.1f}" text-anchor="middle" font-size="12" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="{color}" stroke="#fffefa" stroke-width="3" paint-order="stroke">{esc(label)}</text>')
    for r in sorted(rows, key=lambda x: x["total_score"]):
        x, y = pos[r["systemId"]]
        scale = ((r["total_score"] - min_s) / max(1, max_s - min_s)) ** 0.62
        radius = 5.4 + 19 * scale
        fill = LAYERS[r["primary_layer"]][2]
        stroke = CONNECTORS.get(r["primary_connector"], ("", "#ffffff"))[1]
        sw = 2.8 if r["primary_connector"] else 1.4
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{fill}" fill-opacity="0.84" stroke="{stroke}" stroke-width="{sw:.1f}"/>')
    boxes = []
    for r in sorted(rows, key=lambda x: x["total_score"], reverse=True):
        x, y = pos[r["systemId"]]
        fs = 7.2 + 7.8 * ((r["total_score"] - min_s) / max(1, max_s - min_s)) ** 0.66
        if r["total_score"] < 45 and len(boxes) > 70:
            continue
        if r["total_score"] < 30 and len(boxes) > 58:
            continue
        label = r["name"]
        lw = len(label) * fs * 0.62
        lx, ly = x + 8, y - 8
        for ox, oy in [(8, -8), (8, 17), (-lw - 8, -8), (-lw - 8, 17), (0, -26), (0, 32)]:
            cand = [x + ox, y + oy - fs, x + ox + lw, y + oy + 5]
            if all(cand[2] < b[0] or cand[0] > b[2] or cand[3] < b[1] or cand[1] > b[3] for b in boxes):
                lx, ly = x + ox, y + oy
                boxes.append(cand)
                break
        lx = min(width - 58 - lw, max(48, lx))
        ly = min(height - 66, max(96, ly))
        weight = "700" if r["total_score"] >= 54 else "500"
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" stroke="#fffefa" stroke-width="3" paint-order="stroke">{esc(label)}</text>')
    lx, ly = 54, height - 178
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (layer, (jp, _, color)) in enumerate(LAYERS.items()):
        y = ly + i * 23
        parts.append(f'<circle cx="{lx}" cy="{y}" r="7" fill="{color}"/><text x="{lx+17}" y="{y+5}">{esc(jp)}</text>')
    parts.append(f'<text x="{lx}" y="{ly+84}" font-size="12" fill="#666">外枠色＝主な接続概念</text>')
    for i, (key, (label, color)) in enumerate(CONNECTORS.items()):
        x = lx + (i % 4) * 118
        y = ly + 106 + (i // 4) * 20
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/><text x="{x+12}" y="{y+4}" font-size="11">{esc(label)}</text>')
    parts.append("</g>")
    parts.append(f'<text x="{width/2-292:.1f}" y="{height-20}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">▲Human / Social / Ecological Diversity connected by Coexistence, Justice, and Sustainability</text>')
    parts.append("</svg>")
    svg = "\n".join(parts)
    path.write_text(svg, encoding="utf-8")
    path.with_suffix(".html").write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>" + svg + "</div>", encoding="utf-8")


def save_outputs(data, rows, selected, edges):
    layer_concept_labels = {cid: label for cid, label, _, _ in LAYER_CONCEPTS}
    connector_labels = {cid: label for cid, label, _, _ in CONNECTOR_CONCEPTS}
    faculty_rows = [["systemId", "name", "affiliation", "org_group", "primary_layer", "primary_connector", "diversity_score", "connector_score", "total_score", "layer_scores", "connector_scores", "layer_concepts", "connector_concepts", "url"]]
    for r in selected:
        layer_scores = " / ".join(f"{LAYERS[k][0]}:{v:.1f}" for k, v in sorted(r["layer_scores"].items(), key=lambda x: x[1], reverse=True))
        connector_scores = " / ".join(f"{CONNECTORS[k][0]}:{v:.1f}" for k, v in sorted(r["connector_scores"].items(), key=lambda x: x[1], reverse=True))
        layer_concepts = " / ".join(f"{layer_concept_labels[k]}:{v:.1f}" for k, v in sorted(r["layer_concept_scores"].items(), key=lambda x: x[1], reverse=True))
        connector_concepts = " / ".join(f"{connector_labels[k]}:{v:.1f}" for k, v in sorted(r["connector_concept_scores"].items(), key=lambda x: x[1], reverse=True))
        faculty_rows.append([r["systemId"], r["name"], r["affiliationPosition"], r["org_group"], LAYERS[r["primary_layer"]][0], CONNECTORS.get(r["primary_connector"], ("",))[0], r["diversity_score"], r["connector_score"], r["total_score"], layer_scores, connector_scores, layer_concepts, connector_concepts, r["url"]])
    write_csv(OUT / "three_layer_diversity_v1_faculty.csv", faculty_rows)
    edge_rows = [["source", "target", "source_name", "target_name", "weight", "shared_layers", "shared_connectors"]]
    for e in edges:
        edge_rows.append([e["source"], e["target"], e["source_name"], e["target_name"], e["weight"], e["shared_layers"], e["shared_connectors"]])
    write_csv(OUT / "three_layer_diversity_v1_edges.csv", edge_rows)
    concept_rows = [["concept_id", "label", "type", "group", "synonyms"]]
    for cid, label, layer, terms in LAYER_CONCEPTS:
        concept_rows.append([cid, label, "diversity_layer", LAYERS[layer][0], " / ".join(terms)])
    for cid, label, connector, terms in CONNECTOR_CONCEPTS:
        concept_rows.append([cid, label, "connector", CONNECTORS[connector][0], " / ".join(terms)])
    write_csv(OUT / "three_layer_diversity_v1_dictionary.csv", concept_rows)
    layer_counts = defaultdict(int)
    connector_counts = defaultdict(int)
    for r in selected:
        layer_counts[LAYERS[r["primary_layer"]][0]] += 1
        if r["primary_connector"]:
            connector_counts[CONNECTORS[r["primary_connector"]][0]] += 1
    summary = {
        "definition": DEFINITION,
        "source": data["source"],
        "collectedAt": data["collectedAt"],
        "allFacultyRetrieved": data["total"],
        "candidateFaculty": len(rows),
        "mappedFaculty": len(selected),
        "edges": len(edges),
        "layerCounts": dict(layer_counts),
        "connectorCounts": dict(connector_counts),
        "method": "Three-layer diversity science map. Faculty are scored by Human Diversity, Social Diversity, and Ecological Diversity concepts, then evaluated by bridging concepts including justice/human rights, inclusion, sustainability, coexistence, resilience, well-being, social implementation, and regional collaboration.",
    }
    (OUT / "three_layer_diversity_v1_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    render_svg(OUT / "three_layer_diversity_v1_network.svg", selected, edges)
    save_xlsx(summary)
    return summary


def save_xlsx(summary):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["item", "value"])
    for k, v in summary.items():
        ws.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v])
    for name, csv_name in [
        ("Faculty", "three_layer_diversity_v1_faculty.csv"),
        ("Edges", "three_layer_diversity_v1_edges.csv"),
        ("Dictionary", "three_layer_diversity_v1_dictionary.csv"),
    ]:
        sheet = wb.create_sheet(name)
        with (OUT / csv_name).open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.reader(f):
                sheet.append(row)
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
                width = max(width, min(64, len(value) + 2))
                cell.border = Border(bottom=thin)
                cell.alignment = Alignment(vertical="top")
            sheet.column_dimensions[letter].width = width
    wb.save(OUT / "saitama_three_layer_diversity_map_v1.xlsx")


def main():
    data, rows = classify_faculty()
    selected, edges = select_for_map(rows)
    summary = save_outputs(data, rows, selected, edges)
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
