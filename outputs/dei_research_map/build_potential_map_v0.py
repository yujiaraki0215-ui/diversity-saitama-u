import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
DATA = OUT / "saitama_all_faculty_details_utf8.json"

AXES = {
    "human_social": ("人間・社会の多様性", "#d95f5f"),
    "nature_environment": ("自然・環境の多様性", "#7cb342"),
    "learning": ("学びの多様性", "#4f79d8"),
    "technology_inclusion": ("技術と包摂", "#d6a63a"),
    "policy_economy": ("制度・政策・経済", "#8e63ce"),
    "cocreation": ("共創・実装", "#4caf50"),
}

CONCEPTS = [
    ("diversity", "多様性", "human_social", ["diversity", "diverse", "多様性", "ダイバーシティ"]),
    ("dei", "DEI・公平性", "human_social", ["dei", "equity", "公平", "公正", "男女共同参画"]),
    ("inclusion", "包摂", "human_social", ["inclusion", "inclusive", "包摂", "インクルージョン"]),
    ("gender", "ジェンダー・性差", "human_social", ["gender", "sex difference", "sex differences", "ジェンダー", "性差", "女性", "feminism", "フェミニ"]),
    ("sexuality", "セクシュアリティ", "human_social", ["sexuality", "sexual minorities", "lgbt", "lgbtq", "セクシュアリティ", "性的マイノリティ"]),
    ("disability", "障がい", "human_social", ["disability", "disabilities", "障害", "障がい", "発達障害", "特別支援"]),
    ("accessibility", "アクセシビリティ", "technology_inclusion", ["accessibility", "accessible", "アクセシビリティ", "ユニバーサルデザイン", "universal design", "barrier-free", "バリアフリー"]),
    ("multicultural", "多文化・異文化", "human_social", ["multicultural", "intercultural", "cross-cultural", "多文化", "異文化", "国際理解"]),
    ("migration", "移民・外国ルーツ", "human_social", ["migrant", "migration", "immigrant", "foreign resident", "外国人", "移民", "外国ルーツ", "難民"]),
    ("minority", "マイノリティ", "human_social", ["minority", "minorities", "マイノリティ", "少数者"]),
    ("inequality", "格差・貧困", "policy_economy", ["inequality", "poverty", "格差", "貧困", "階層", "不平等"]),
    ("labor_career", "労働・キャリア", "policy_economy", ["labor", "labour", "career", "employment", "労働", "雇用", "キャリア", "就労"]),
    ("welfare_health", "福祉・健康", "human_social", ["welfare", "health", "care", "福祉", "健康", "医療", "ケア", "保健"]),
    ("human_rights_law", "人権・法制度", "policy_economy", ["human rights", "rights", "law", "人権", "権利", "法", "制度"]),

    ("biodiversity", "生物多様性", "nature_environment", ["biodiversity", "biological diversity", "species diversity", "生物多様性", "多様性生物学"]),
    ("conservation_ecology", "保全生態学", "nature_environment", ["conservation ecology", "conservation", "保全生態学", "保全", "絶滅危惧", "red data"]),
    ("ecology", "生態・生態系", "nature_environment", ["ecology", "ecosystem", "ecological", "生態", "生態系", "植生", "vegetation"]),
    ("forest_wetland_grassland", "森林・湿地・草原", "nature_environment", ["forest", "forestry", "wetland", "grassland", "森林", "湿地", "草原", "人工林"]),
    ("environment_management", "環境マネジメント", "nature_environment", ["environmental management", "environment management", "環境マネジメント", "環境管理", "環境農学", "環境動態"]),
    ("climate_sustainability", "気候・持続可能性", "nature_environment", ["climate", "sustainability", "sustainable", "sdgs", "気候", "持続可能", "サステナ", "環境政策"]),
    ("geodiversity_disaster", "ジオ・防災", "nature_environment", ["geodiversity", "ジオダイバーシティ", "地形", "地質", "防災", "災害"]),
    ("urban_region", "都市・地域環境", "cocreation", ["urban", "regional", "地域", "都市", "まちづくり", "地域環境"]),

    ("inclusive_education", "インクルーシブ教育", "learning", ["inclusive education", "インクルーシブ教育", "特別支援教育", "学習支援", "学生支援"]),
    ("science_technology_education", "科学・技術教育", "learning", ["science education", "technology education", "技術教育", "科学教育", "理科教育", "生物育成", "教科教育"]),
    ("curriculum_pedagogy", "カリキュラム・教育方法", "learning", ["curriculum", "pedagogy", "teaching", "learning", "カリキュラム", "授業", "教育方法", "学習"]),
    ("language_education", "言語・日本語教育", "learning", ["language education", "japanese language education", "日本語教育", "言語教育", "英語教育"]),
    ("student_support", "学生支援", "learning", ["student support", "学生支援", "相談", "ピアサポート", "キャリアセンター"]),

    ("ai_bias_data", "AI・データ・バイアス", "technology_inclusion", ["artificial intelligence", "ai", "machine learning", "data science", "bias", "バイアス", "人工知能", "機械学習", "データサイエンス"]),
    ("human_interface", "人間中心設計・HCI", "technology_inclusion", ["human interface", "human-computer", "hci", "ヒューマンインタフェース", "ユーザインタフェース", "人間中心"]),
    ("assistive_robotics", "支援技術・ロボティクス", "technology_inclusion", ["assistive technology", "robot", "robotics", "支援技術", "ロボット", "ロボティクス"]),
    ("information_access", "情報アクセス", "technology_inclusion", ["information access", "information accessibility", "情報アクセス", "情報保障", "情報工学"]),

    ("policy_governance", "政策・ガバナンス", "policy_economy", ["policy", "governance", "public policy", "政策", "ガバナンス", "行政"]),
    ("economy_finance", "経済・金融", "policy_economy", ["economy", "economic", "finance", "financial", "経済", "金融", "ファイナンス"]),
    ("evaluation_institution", "評価・制度設計", "policy_economy", ["evaluation", "assessment", "institution", "評価", "制度設計", "制度"]),

    ("community_collaboration", "地域連携・共創", "cocreation", ["community", "collaboration", "co-creation", "co creation", "共創", "地域連携", "協働", "市民"]),
    ("fieldwork_action", "フィールドワーク・実践", "cocreation", ["fieldwork", "action research", "フィールドワーク", "実践研究", "アクションリサーチ"]),
    ("school_society", "学校・社会接続", "cocreation", ["school", "society", "学校", "社会", "地域社会", "学校教育"]),
]

CONCEPT_LABEL = {key: label for key, label, _, _ in CONCEPTS}
CONCEPT_AXIS = {key: axis for key, _, axis, _ in CONCEPTS}
CONCEPT_PATTERNS = {key: terms for key, _, _, terms in CONCEPTS}

SECTION_WEIGHTS = {
    "keywordsText": 4.0,
    "fieldsText": 3.0,
    "profile": 3.0,
    "projectsText": 2.5,
    "papersText": 1.8,
    "miscText": 1.2,
    "booksText": 1.2,
    "titleish": 1.0,
    "preview": 0.6,
}


def clean(s):
    return " ".join(str(s or "").split())


def norm(s):
    return clean(s).lower()


def load():
    return json.loads(DATA.read_text(encoding="utf-8-sig"))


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
    d = f.get("detail") or {}
    return {
        "keywordsText": d.get("keywordsText", ""),
        "fieldsText": d.get("fieldsText", ""),
        "profile": d.get("profile", ""),
        "projectsText": d.get("projectsText", ""),
        "papersText": d.get("papersText", ""),
        "miscText": d.get("miscText", ""),
        "booksText": d.get("booksText", ""),
        "titleish": " ".join(d.get("titleish", [])),
        "preview": f.get("preview", ""),
    }


def score_faculty(f):
    sections = evidence_sections(f)
    scores = defaultdict(float)
    evidence = defaultdict(list)
    for concept, terms in CONCEPT_PATTERNS.items():
        for section, text in sections.items():
            hits = count_hits(text, terms)
            if hits:
                weight = SECTION_WEIGHTS[section]
                scores[concept] += weight * len(set(hits))
                for h in hits:
                    ev = f"{section}:{h}"
                    if ev not in evidence[concept]:
                        evidence[concept].append(ev)
    axes = defaultdict(float)
    for concept, score in scores.items():
        axes[CONCEPT_AXIS[concept]] += score
    return dict(scores), dict(axes), dict(evidence)


def org_group(text):
    if "ダイバーシティ推進センター" in text:
        return "ダイバーシティ推進センター"
    if any(x in text for x in ["人文社会科学研究科", "教養学部", "経済学部"]):
        return "人文社会・経済"
    if any(x in text for x in ["教育学部", "教育学研究科"]):
        return "教育"
    if any(x in text for x in ["理工学研究科", "工学部", "理学部"]):
        return "理工"
    if "教育機構" in text:
        return "教育機構・支援"
    return "その他"


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)


def force_layout(nodes, edges, node_axis, width=1120, height=760, iterations=850, seed=23):
    random.seed(seed)
    anchor = {
        "human_social": 2.7,
        "nature_environment": 0.65,
        "learning": 3.55,
        "technology_inclusion": -0.95,
        "policy_economy": -0.10,
        "cocreation": 1.45,
    }
    pos = {}
    radius = min(width, height) * 0.29
    for i, n in enumerate(nodes):
        angle = anchor.get(node_axis.get(n), 2 * math.pi * i / max(1, len(nodes))) + random.uniform(-0.72, 0.72)
        pos[n] = [
            width / 2 + radius * math.cos(angle) * random.uniform(0.38, 1.05),
            height / 2 + radius * math.sin(angle) * random.uniform(0.38, 1.05),
        ]
    edge_map = defaultdict(float)
    for a, b, w, _ in edges:
        if a in pos and b in pos:
            edge_map[(a, b)] += w
    area = width * height
    k = math.sqrt(area / max(1, len(nodes))) * 0.85
    temp = width / 8
    for step in range(iterations):
        disp = {n: [0.0, 0.0] for n in nodes}
        for i, a in enumerate(nodes):
            xa, ya = pos[a]
            for b in nodes[i + 1:]:
                xb, yb = pos[b]
                dx, dy = xa - xb, ya - yb
                d = math.hypot(dx, dy) + .01
                f = k * k / d
                disp[a][0] += dx / d * f
                disp[a][1] += dy / d * f
                disp[b][0] -= dx / d * f
                disp[b][1] -= dy / d * f
        for (a, b), w in edge_map.items():
            xa, ya = pos[a]
            xb, yb = pos[b]
            dx, dy = xa - xb, ya - yb
            d = math.hypot(dx, dy) + .01
            f = (d * d / k) * (0.10 + min(w, 16) / 38)
            disp[a][0] -= dx / d * f
            disp[a][1] -= dy / d * f
            disp[b][0] += dx / d * f
            disp[b][1] += dy / d * f
        for n in nodes:
            ax = node_axis.get(n)
            if ax in anchor:
                target = [width / 2 + radius * .72 * math.cos(anchor[ax]), height / 2 + radius * .72 * math.sin(anchor[ax])]
                disp[n][0] += (target[0] - pos[n][0]) * .016
                disp[n][1] += (target[1] - pos[n][1]) * .016
        cool = temp * (1 - step / iterations)
        for n in nodes:
            dx, dy = disp[n]
            d = math.hypot(dx, dy) + .01
            pos[n][0] += dx / d * min(d, cool)
            pos[n][1] += dy / d * min(d, cool)
            pos[n][0] = min(width - 90, max(90, pos[n][0]))
            pos[n][1] = min(height - 94, max(72, pos[n][1]))
    return pos


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def render_network(path, title, node_rows, edge_rows, caption, max_nodes=120):
    width, height = 1120, 760
    chosen = sorted(node_rows, key=lambda r: r["potential_score"], reverse=True)[:max_nodes]
    ids = [r["systemId"] for r in chosen]
    idset = set(ids)
    name = {r["systemId"]: r["name"] for r in chosen}
    size = {r["systemId"]: r["potential_score"] for r in chosen}
    node_axis = {r["systemId"]: r["primary_axis"] for r in chosen}
    edges = [(e["source"], e["target"], e["weight"], e["shared_concepts"]) for e in edge_rows if e["source"] in idset and e["target"] in idset and e["weight"] >= 2.5]
    # limit very dense graph but keep strongest edges
    edges = sorted(edges, key=lambda x: x[2], reverse=True)[:700]
    pos = force_layout(ids, edges, node_axis)
    max_w = max([e[2] for e in edges] or [1])
    max_s = max(size.values() or [1])
    min_s = min(size.values() or [1])

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f1f1f1"/>',
        f'<rect x="18" y="10" width="{width-36}" height="{height-58}" fill="#fbfbfa" stroke="#cfcfcf" stroke-width="1"/>',
        f'<text x="54" y="48" font-size="21" font-family="Arial, Meiryo, sans-serif" font-weight="700" fill="#222">{esc(title)}</text>',
        '<g opacity="0.24">',
    ]
    for a, b, w, _ in edges:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        color = AXES[node_axis.get(a, "human_social")][1]
        sw = .35 + 4.0 * (w / max_w)
        mx = (x1 + x2) / 2 + (y1 - y2) * .025
        my = (y1 + y2) / 2 + (x2 - x1) * .025
        parts.append(f'<path d="M{x1:.1f},{y1:.1f} Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{sw:.2f}"/>')
    parts.append("</g>")
    for n in sorted(ids, key=lambda x: size[x]):
        x, y = pos[n]
        s = size[n]
        r = 4.2 + 22 * ((s - min_s) / max(1, max_s - min_s)) ** .65
        color = AXES[node_axis.get(n, "human_social")][1]
        parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{color}" fill-opacity="0.80" stroke="#ffffff" stroke-width="1.5"/>')
    boxes = []
    for n in sorted(ids, key=lambda x: size[x], reverse=True):
        x, y = pos[n]
        s = size[n]
        fs = 8 + 11 * ((s - min_s) / max(1, max_s - min_s)) ** .7
        label = name[n]
        lw = len(label) * fs * .62
        if s < max_s * .12 and len(boxes) > 55:
            continue
        lx, ly = x + 7, y - 7
        for ox, oy in [(8, -8), (8, 16), (-lw - 8, -8), (-lw - 8, 16), (0, -22), (0, 30)]:
            cand = [x + ox, y + oy - fs, x + ox + lw, y + oy + 4]
            if all(cand[2] < b[0] or cand[0] > b[2] or cand[3] < b[1] or cand[1] > b[3] for b in boxes):
                lx, ly = x + ox, y + oy
                boxes.append(cand)
                break
        lx = min(width - 54 - lw, max(54, lx))
        ly = min(height - 58, max(66, ly))
        weight = "700" if s >= max_s * .42 else "500"
        parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" font-size="{fs:.1f}" font-family="Arial, Meiryo, sans-serif" font-weight="{weight}" fill="#222" stroke="#fbfbfa" stroke-width="3" paint-order="stroke">{esc(label)}</text>')

    legend_x, legend_y = 54, height - 172
    parts.append('<g font-family="Arial, Meiryo, sans-serif" font-size="14" fill="#333">')
    for i, (axis, (label, color)) in enumerate(AXES.items()):
        y = legend_y + i * 21
        parts.append(f'<circle cx="{legend_x}" cy="{y}" r="6" fill="{color}"/><text x="{legend_x+14}" y="{y+5}">{esc(label)}</text>')
    parts.append("</g>")
    badge_y = height - 86
    parts.append(f'<rect x="46" y="{badge_y}" width="130" height="28" rx="5" fill="#ffffff" stroke="#d8d8d8"/>')
    parts.append(f'<circle cx="62" cy="{badge_y+14}" r="6" fill="#38bdf8"/><circle cx="70" cy="{badge_y+9}" r="4" fill="#22c55e"/><circle cx="73" cy="{badge_y+18}" r="4" fill="#f59e0b"/>')
    parts.append(f'<text x="82" y="{badge_y+18}" font-size="12" font-family="Arial, sans-serif" fill="#7a7a7a">VOS-style Ver.0</text>')
    parts.append(f'<text x="{width/2-160:.1f}" y="{height-18}" font-size="14" font-family="Arial, Meiryo, sans-serif" fill="#111">&#9650;{esc(caption)}</text></svg>')
    svg = "\n".join(parts)
    path.write_text(svg, encoding="utf-8")
    path.with_suffix(".html").write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;background:#eee;display:flex;justify-content:center;padding:18px}.frame{background:white;border:1px solid #ccc;box-shadow:0 1px 4px #9994}</style><div class='frame'>" + svg + "</div>", encoding="utf-8")


def main():
    data = load()
    faculty_rows = []
    for f in data["faculty"]:
        concept_scores, axis_scores, evidence = score_faculty(f)
        total = sum(concept_scores.values())
        primary_axis = max(axis_scores.items(), key=lambda x: x[1])[0] if axis_scores else ""
        faculty_rows.append({
            **f,
            "concept_scores": concept_scores,
            "axis_scores": axis_scores,
            "concept_evidence": evidence,
            "potential_score": round(total, 2),
            "primary_axis": primary_axis,
            "primary_axis_label": AXES[primary_axis][0] if primary_axis else "",
            "org_group": org_group(f.get("affiliationPosition", "")),
        })

    potential = [r for r in faculty_rows if r["potential_score"] >= 3.0]
    potential_sorted = sorted(potential, key=lambda r: r["potential_score"], reverse=True)

    edge_rows = []
    for a, b in combinations(potential_sorted, 2):
        shared = sorted(set(a["concept_scores"]) & set(b["concept_scores"]))
        if not shared:
            continue
        weight = sum(min(a["concept_scores"][c], b["concept_scores"][c]) for c in shared)
        if weight >= 2.5:
            edge_rows.append({
                "source": a["systemId"],
                "target": b["systemId"],
                "source_name": a["name"],
                "target_name": b["name"],
                "weight": round(weight, 2),
                "shared_concepts": " / ".join(CONCEPT_LABEL[c] for c in shared),
            })
    edge_rows.sort(key=lambda e: e["weight"], reverse=True)

    rows = [["systemId", "name", "affiliation", "org_group", "potential_score", "primary_axis", "axis_scores", "concepts", "evidence", "url"]]
    for r in potential_sorted:
        concepts = " / ".join(f"{CONCEPT_LABEL[c]}:{r['concept_scores'][c]:.1f}" for c in sorted(r["concept_scores"], key=lambda c: r["concept_scores"][c], reverse=True))
        evidence = " ; ".join(f"{CONCEPT_LABEL[c]}={','.join(v[:8])}" for c, v in r["concept_evidence"].items())
        axis_scores = " / ".join(f"{AXES[a][0]}:{s:.1f}" for a, s in sorted(r["axis_scores"].items(), key=lambda x: x[1], reverse=True))
        rows.append([r["systemId"], r["name"], r["affiliationPosition"], r["org_group"], r["potential_score"], r["primary_axis_label"], axis_scores, concepts, evidence, r["url"]])
    write_csv(OUT / "potential_map_v0_faculty_concepts.csv", rows)

    edge_csv = [["source", "target", "source_name", "target_name", "weight", "shared_concepts"]]
    for e in edge_rows:
        edge_csv.append([e["source"], e["target"], e["source_name"], e["target_name"], e["weight"], e["shared_concepts"]])
    write_csv(OUT / "potential_map_v0_edges.csv", edge_csv)

    concept_dict = [["concept_id", "concept_label", "axis", "axis_label", "synonyms"]]
    for cid, label, axis, terms in CONCEPTS:
        concept_dict.append([cid, label, axis, AXES[axis][0], " / ".join(terms)])
    write_csv(OUT / "potential_map_v0_concept_dictionary.csv", concept_dict)

    summary = {
        "source": data["source"],
        "collectedAt": data["collectedAt"],
        "allFaculty": data["total"],
        "detailedFaculty": data.get("detailedCount"),
        "potentialFacultyThreshold": 3.0,
        "potentialFaculty": len(potential_sorted),
        "edges": len(edge_rows),
        "axes": {k: v[0] for k, v in AXES.items()},
        "method": "All faculty N=434. Concepts extracted from profile, research keywords, research areas, papers, MISC, books, and project titles. Japanese/English variants are normalized by concept dictionary. Search-hit candidates are not used as the mother population.",
    }
    (OUT / "potential_map_v0_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    render_network(
        OUT / "potential_map_v0_overall_network.svg",
        "埼玉大学 ダイバーシティ科学ポテンシャルマップ Ver.0",
        potential_sorted,
        edge_rows,
        "Potential network based on broad DEI connection concepts",
        max_nodes=120,
    )

    for axis, (label, _) in AXES.items():
        subset = [r for r in potential_sorted if r["primary_axis"] == axis or r["axis_scores"].get(axis, 0) >= 3.0]
        ids = set(r["systemId"] for r in subset)
        subedges = [e for e in edge_rows if e["source"] in ids and e["target"] in ids]
        if len(subset) >= 3:
            render_network(
                OUT / f"potential_map_v0_{axis}.svg",
                f"埼玉大学 {label} サブマップ Ver.0",
                subset,
                subedges,
                f"{label} subnetwork",
                max_nodes=90,
            )

    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
