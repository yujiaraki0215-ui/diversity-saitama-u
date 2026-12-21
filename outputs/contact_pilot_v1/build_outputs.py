"""接点抽出PoC: 推論結果（contact_points.json）を検証・集計し、WG向けの成果物を作る。

入力: issues.json, contact_points.json, pilot_inputs.json, pilot_real_links.csv, ../rdb/researchers.json
出力: pilot_contact_points.csv, pilot_pairs.csv, pilot_graph.json, pilot_review.xlsx, pilot_report.md
実行: uv run --no-project --python 3.12 --with openpyxl python -I build_outputs.py
"""
import csv, itertools, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
RDB = HERE.parent / "rdb" / "researchers.json"

CONF_W = {"高": 3, "中": 2, "低": 1}
# 対象者として広すぎ、これだけの一致では引き合わせの理由にならないもの
GENERIC_WHO = {"地域住民"}


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def norm(s):
    return re.sub(r"\s+", "", s or "")


def dept_group(affs):
    s = " ".join(affs)
    for key, g in (("ダイバーシティ推進", "DEIセンター"), ("教育学部", "教育学部"), ("人文社会", "人文社会"),
                   ("経済学部", "人文社会"), ("教養学部", "人文社会"), ("理学部", "理学部"), ("工学部", "工学部")):
        if key in s:
            return g
    return "その他"


def unit_of(affs):
    """分野の単位（部門・講座・研究領域）。引き合わせは異なる単位どうしに限る。"""
    return re.sub(r"(学校教育教員養成課程|養護教諭養成課程)\s*", "", affs[0]).strip()


def record_text(r):
    s = r["sections"]
    parts = []
    for k in ("keywords", "fields", "career", "committees", "grants", "papers", "misc", "books"):
        parts.extend(s.get(k, []))
    return norm(" ".join(parts))


def letter(p, issues):
    """本人照会文（本文の下書き）。冒頭の挨拶と趣旨説明はWGが書く。"""
    if not p["contacts"]:
        return ("（研究にもとづく個別の照会は行わず、全教員共通の「ネットワーク登録のご案内」を送る）")
    lines = [f"{p['name']} 先生", "",
             "研究者総覧に公開されている先生のご研究を拝見し、ダイバーシティ社会の課題との接点として、次のように考えました。", ""]
    for c in p["contacts"]:
        lines.append(f"■ {issues[c['issue']]['label']}")
        lines.append(c["explanation"])
        lines.append("")
    lines.append(p["ask"])
    lines.append("")
    lines.append("内容に誤りや違和感がございましたら、ご遠慮なくご指摘ください。掲載の可否も先生にお決めいただけます。")
    return "\n".join(lines)


def main():
    meta = load("issues.json")
    issues = {i["id"]: i for i in meta["issues"]}
    layers = meta["layers"]
    cp = load("contact_points.json")["researchers"]
    inputs = {p["name"]: p for p in load("pilot_inputs.json")}
    rdb = {r["name"]: r for r in json.loads(RDB.read_text(encoding="utf-8-sig"))}

    real = set()
    colleagues = defaultdict(set)  # 試作対象ごとの学内の共同研究者
    real_rows = list(csv.DictReader(open(HERE / "pilot_real_links.csv", encoding="utf-8-sig")))
    for row in real_rows:
        real.add(frozenset((row["pilot"], row["colleague"])))
        colleagues[row["pilot"]].add(row["colleague"])

    # ---- 1. 根拠の機械検証 -------------------------------------------------
    errors, n_ev = [], 0
    for p in cp:
        if p["name"] not in inputs:
            errors.append(f"{p['name']}: 試作対象に存在しない")
            continue
        txt = record_text(rdb[p["name"]])
        for c in p["contacts"]:
            for iid in [c["issue"], *c.get("also", [])]:
                if iid not in issues:
                    errors.append(f"{p['name']}: 未定義の課題ID {iid}")
            for ev in c["evidence"]:
                n_ev += 1
                if norm(ev) not in txt:
                    errors.append(f"{p['name']} / {c['issue']}: 根拠が総覧に見つからない「{ev}」")
    print(f"根拠の検証: {n_ev}件中 不一致 {len([e for e in errors if '根拠' in e])}件")
    for e in errors:
        print("  ✗", e)
    if errors:
        raise SystemExit("検証エラーのため中断")

    # ---- 2. 平坦化 ----------------------------------------------------------
    people = []
    flat = []
    for p in cp:
        inp = inputs[p["name"]]
        grp = dept_group(inp["affiliations"])
        people.append({"name": p["name"], "group": grp, "unit": unit_of(inp["affiliations"]),
                       "pilot_class": inp["pilot_class"],
                       "affiliation": inp["affiliations"][0], "summary": p["summary"],
                       "n_contacts": len(p["contacts"]), "url": inp["url"]})
        for c in p["contacts"]:
            flat.append({
                "氏名": p["name"], "部局": grp, "従来区分": inp["pilot_class"],
                "課題ID": c["issue"], "層": layers[issues[c["issue"]]["layer"]]["label"],
                "課題": issues[c["issue"]]["label"],
                "副次課題": " / ".join(issues[i]["label"] for i in c.get("also", [])),
                "種類": c["type"], "確度": c["confidence"],
                "切り口": c["angle"], "対象者": " / ".join(c.get("who", [])),
                "接続概念": " / ".join(c["connectors"]),
                "根拠": " ｜ ".join(c["evidence"]), "説明文": c["explanation"],
            })
    with open(HERE / "pilot_contact_points.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(flat[0].keys()))
        w.writeheader(); w.writerows(flat)

    # ---- 3. 引き合わせ候補 ----------------------------------------------------
    # 条件: 同じ課題（主課題）に、異なる分野単位（部門・講座・研究領域）から取り組み、
    #       対象者が重なる（どちらかが「方法」で対象者なしの場合は可）。審議会どうし（実践×実践）は除く。
    by_person = {p["name"]: p for p in cp}
    grp_of = {p["name"]: p["group"] for p in people}
    unit_of_p = {p["name"]: p["unit"] for p in people}
    pairs = []
    for a, b in itertools.combinations([p["name"] for p in cp], 2):
        if unit_of_p[a] == unit_of_p[b]:
            continue
        ca = {c["issue"]: c for c in by_person[a]["contacts"]}
        cb = {c["issue"]: c for c in by_person[b]["contacts"]}
        matched = []
        for i in sorted(set(ca) & set(cb)):
            x, y = ca[i], cb[i]
            if x["type"] == "実践" and y["type"] == "実践":
                continue
            wx, wy = set(x.get("who", [])), set(y.get("who", []))
            common = (wx & wy) - GENERIC_WHO
            if wx and wy and not common:
                continue
            matched.append((i, x, y, common))
        if not matched:
            continue
        score = sum(CONF_W[x["confidence"]] * CONF_W[y["confidence"]]
                    + (1 if x["type"] != y["type"] else 0) + (1 if common else 0)
                    for i, x, y, common in matched)
        reason = "／".join(
            f"{issues[i]['label']}" + (f"〔{'・'.join(sorted(common))}〕" if common else "")
            + f"：{a}（{x['angle']}）× {b}（{y['angle']}）" for i, x, y, common in matched)
        via = sorted(colleagues[a] & colleagues[b])
        pairs.append({
            "A": a, "A部局": grp_of[a], "B": b, "B部局": grp_of[b],
            "共通課題": " / ".join(issues[i]["label"] for i, *_ in matched),
            "スコア": score,
            "状態": "既に共同あり" if frozenset((a, b)) in real else "未連携（引き合わせ候補）",
            "紹介役の候補": "、".join(via),
            "組み合わせの理由": reason,
        })
    pairs.sort(key=lambda x: (-x["スコア"], x["A"]))
    with open(HERE / "pilot_pairs.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(pairs[0].keys()))
        w.writeheader(); w.writerows(pairs)

    # ---- 4. 可視化用グラフデータ --------------------------------------------
    links_pilot = [
        {"a": r["pilot"], "b": r["colleague"], "grant": int(r["grant"]), "paper": int(r["paper"]),
         "both_pilot": r["colleague"] in by_person}
        for r in real_rows]
    graph = {
        "layers": layers, "issues": meta["issues"], "people": people,
        "contacts": [{"name": p["name"], **c} for p in cp for c in p["contacts"]],
        "wg_note": {p["name"]: p["wg_note"] for p in cp},
        "ask": {p["name"]: p["ask"] for p in cp},
        "real_links": links_pilot,
        "pairs": pairs,
    }
    (HERE / "pilot_graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- 5. 集計 ------------------------------------------------------------
    cls_stats = defaultdict(lambda: {"n": 0, "with_hi": 0, "with_any": 0, "none": 0})
    for p in cp:
        cls = inputs[p["name"]]["pilot_class"]
        s = cls_stats[cls]
        s["n"] += 1
        confs = {c["confidence"] for c in p["contacts"]}
        if "高" in confs:
            s["with_hi"] += 1
        if p["contacts"]:
            s["with_any"] += 1
        else:
            s["none"] += 1
    issue_cnt = Counter(c["issue"] for p in cp for c in p["contacts"])
    layer_people = defaultdict(set)
    for p in cp:
        for c in p["contacts"]:
            layer_people[issues[c["issue"]]["layer"]].add(p["name"])
    def layers_of(p):  # 主課題＋副次課題がまたぐ層（人・社会・自然）
        return {issues[i]["layer"] for c in p["contacts"] for i in [c["issue"], *c.get("also", [])]} & set("HSE")
    multi_layer = [p["name"] for p in cp if len(layers_of(p)) >= 3]
    type_cnt = Counter(c["type"] for p in cp for c in p["contacts"])
    conf_cnt = Counter(c["confidence"] for p in cp for c in p["contacts"])

    # ---- 6. Excel（WGレビュー用） -------------------------------------------
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="1F2937")
    head_font = Font(color="FFFFFF", bold=True)
    wrap = Alignment(wrap_text=True, vertical="top")

    def sheet(ws, headers, rows, widths):
        ws.append(headers)
        for c in ws[1]:
            c.fill, c.font, c.alignment = head_fill, head_font, Alignment(vertical="center", wrap_text=True)
        for r in rows:
            ws.append(r)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = wrap
        for i, wdt in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(1, i).column_letter].width = wdt
        ws.freeze_panes = "A2"

    ws = wb.active
    ws.title = "説明文レビュー"
    sheet(ws, ["氏名", "部局", "従来区分", "課題", "種類", "確度", "切り口", "対象者", "根拠（総覧の記載）",
               "説明文（本人向け）", "判定", "コメント"],
          [[r["氏名"], r["部局"], r["従来区分"], r["課題"], r["種類"], r["確度"], r["切り口"], r["対象者"], r["根拠"],
            r["説明文"], "", ""] for r in flat],
          [12, 10, 11, 22, 7, 6, 18, 14, 40, 60, 10, 30])
    dv = DataValidation(type="list", formula1='"妥当,要修正,不適"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"K2:K{len(flat) + 1}")

    ws2 = wb.create_sheet("本人照会文（案）")
    sheet(ws2, ["氏名", "部局", "照会文（本文の下書き）", "WGメモ（本人には送らない）", "判定", "コメント"],
          [[p["name"], grp_of[p["name"]], letter(p, issues), p["wg_note"], "", ""] for p in cp],
          [12, 10, 80, 40, 10, 30])
    dv2 = DataValidation(type="list", formula1='"このまま送れる,修正すれば送れる,送れない"', allow_blank=True)
    ws2.add_data_validation(dv2)
    dv2.add(f"E2:E{len(cp) + 1}")

    ws3 = wb.create_sheet("引き合わせ候補")
    sheet(ws3, list(pairs[0].keys()), [list(p.values()) for p in pairs], [12, 10, 12, 10, 30, 7, 18, 80])

    ws4 = wb.create_sheet("社会課題")
    sheet(ws4, ["ID", "層", "課題", "接点の数（15名中）"],
          [[i["id"], layers[i["layer"]]["label"], i["label"], issue_cnt.get(i["id"], 0)] for i in meta["issues"]],
          [6, 22, 50, 14])

    ws5 = wb.create_sheet("学内の実連携")
    sheet(ws5, ["試作対象", "学内の共同相手", "相手の所属", "科研費", "論文", "例"],
          [[r["pilot"], r["colleague"], r["colleague_affiliation"], int(r["grant"]), int(r["paper"]), r["example"]]
           for r in real_rows],
          [12, 12, 30, 7, 7, 70])
    wb.save(HERE / "pilot_review.xlsx")

    # ---- 7. 報告書（Markdown） ----------------------------------------------
    md = []
    md.append("# 専門性×社会課題の接点抽出 試作報告（15名）\n")
    md.append("作成: 2026-12-21 ／ データ: 埼玉大学研究者総覧（2026-07-03 取得）\n")
    md.append("## 1. 何を試したか\n")
    md.append("問いを「ダイバーシティ研究をしているのは誰か」から「**一人ひとりの専門性は、ダイバーシティ社会のどの課題にどう貢献しうるか**」に変え、15名についてAIで接点を抽出した。")
    md.append("各接点には、総覧の記載をそのまま引いた根拠と、本人に送る前提の説明文を付けた。根拠はすべて総覧の原文と機械照合済み"
              f"（{n_ev}件、不一致0件）。\n")
    md.append("## 2. 結果の要点\n")
    md.append("| 従来のマップでの区分 | 人数 | 接点あり | うち確度「高」の接点あり |")
    md.append("|---|---|---|---|")
    for cls in ("従来:中核", "従来:接続", "従来:自然層", "従来:該当外"):
        s = cls_stats[cls]
        md.append(f"| {cls.replace('従来:', '')} | {s['n']} | {s['with_any']} | {s['with_hi']} |")
    md.append("")
    md.append(f"- 接点の総数: {sum(type_cnt.values())}件（直接 {type_cnt['直接']}・応用 {type_cnt['応用']}・方法 {type_cnt['方法']}・実践 {type_cnt['実践']}）。"
              f"確度は 高 {conf_cnt['高']}・中 {conf_cnt['中']}・低 {conf_cnt['低']}。")
    md.append(f"- 人・社会・自然の3層すべてに接点がある先生: {'、'.join(multi_layer) if multi_layer else 'なし'}")
    md.append("- 接点が見いだせなかった先生: " + "、".join(p["name"] for p in cp if not p["contacts"]) + "（無理に結びつけていない）")
    md.append("")
    md.append("## 3. 引き合わせ候補（同じ課題・同じ対象者に、違う分野から取り組む組み合わせ）\n")
    md.append("条件: 同じ課題に、異なる分野単位（部門・講座・研究領域）から取り組み、対象者が重なること。"
              "審議会どうし、「地域住民」だけの一致は除外。〔 〕内は共通の対象者。\n")
    md.append("| 組み合わせ | 状態 | 紹介役の候補 | 理由 |")
    md.append("|---|---|---|---|")
    for p in pairs:
        md.append(f"| {p['A']}（{p['A部局']}）× {p['B']}（{p['B部局']}） | {p['状態']} | {p['紹介役の候補']} | {p['組み合わせの理由']} |")
    md.append("")
    md.append("## 4. 一人ずつの結果（本人照会文の下書き）\n")
    for p in cp:
        inp = inputs[p["name"]]
        md.append(f"### {p['name']}（{grp_of[p['name']]}・{inp['pilot_class'].replace('従来:', '従来')}）\n")
        md.append(f"{p['summary']}\n")
        if p["contacts"]:
            md.append("| 課題 | 種類 | 確度 | 根拠 |")
            md.append("|---|---|---|---|")
            for c in p["contacts"]:
                md.append(f"| {issues[c['issue']]['label']} | {c['type']} | {c['confidence']} | {' ／ '.join(c['evidence'])} |")
            md.append("")
            md.append("<details><summary>照会文の下書き</summary>\n")
            md.append(letter(p, issues))
            md.append("\n</details>\n")
        mine = [r for r in real_rows if r["pilot"] == p["name"]]
        if mine:
            md.append("学内の実際の共同（科研費・論文）: " + "、".join(f"{r['colleague']}" for r in mine) + "\n")
        md.append(f"> WGメモ: {p['wg_note']}\n")
    (HERE / "pilot_report.md").write_text("\n".join(md), encoding="utf-8")

    print(f"人数={len(cp)} 接点={len(flat)} 引き合わせ候補={len(pairs)}（未連携 {sum(1 for p in pairs if p['状態'].startswith('未連携'))}）")
    for cls, s in cls_stats.items():
        print(f"  {cls}: {dict(s)}")
    print("  3層すべてに接点:", multi_layer)
    print("  課題ごとの接点数:", dict(sorted(issue_cnt.items())))


if __name__ == "__main__":
    main()
