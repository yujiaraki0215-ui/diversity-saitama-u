"""接点抽出PoC: 試作対象15名の入力プロファイルと学内の実連携を抽出する。

入力: outputs/rdb/researchers.json（研究者総覧434名の構造化データ）
出力: pilot_inputs.json（AI推論の入力）, pilot_inputs.md（人が読む版）, pilot_real_links.csv（実連携）
"""
import json, re, csv, sys, collections
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RDB = ROOT / "rdb" / "researchers.json"

PILOT = [
    # (氏名, 試作での区分, 選定理由)
    ("渡辺 大輔", "従来:中核", "すでに関わっている人向けの文面の質を見る"),
    ("山中 冴子", "従来:中核", "同上（教育学部・特別支援）"),
    ("岡部 正義", "従来:接続", "社会層（開発・家族経済）"),
    ("小林 健一郎", "従来:接続", "自然×社会（洪水・防災）"),
    ("荒木 祐二", "従来:自然層", "本人確認用（保全生態・環境教育）"),
    ("大澤 優輔", "従来:該当外", "工学（リハビリ・介護）"),
    ("小林 貴訓", "従来:該当外", "情報（ヒューマンロボットインタラクション）"),
    ("栗木 一郎", "従来:該当外", "情報（色覚・視覚）"),
    ("大久保 潤", "従来:該当外", "情報（確率的情報処理・複雑ネットワーク）＝方法提供型"),
    ("青木 恵子", "従来:該当外", "経済（実験経済学）"),
    ("髙松 亮", "従来:該当外", "言語（言語進化・文化進化・言語変種）"),
    ("椎谷 千秋", "従来:該当外", "教育（家庭科・食文化）"),
    ("竹島 亮馬", "従来:該当外", "理学（植物の繁殖・遺伝）"),
    ("松本 泰尚", "従来:該当外", "工学（環境振動・低周波音）"),
    ("青木 勝輝", "従来:該当外", "理学（重力理論）＝無理に結びつけない確認用"),
]

def cut(s, n):
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n] + "…"

def strip_bib(p):
    """論文文字列から書誌の後半（巻号・DOI等）を落としてタイトル＋著者程度にする。"""
    p = re.split(r"(巻：|開始ページ|DOI|\d{4}年\d{2}月)", p)[0]
    return cut(p, 160)

def main():
    data = json.loads(RDB.read_text(encoding="utf-8-sig"))
    by_name = {r["name"]: r for r in data}
    missing = [n for n, *_ in PILOT if n not in by_name]
    if missing:
        raise SystemExit(f"見つからない氏名: {missing}")

    # 学内の全教員名（照合用）: 「姓 名」と「姓名」の両方
    name_keys = {}
    for r in data:
        n = r["name"]
        if "｜" in n:
            continue
        name_keys[n] = {n, n.replace(" ", "")}

    inputs, links = [], []
    for name, cls, why in PILOT:
        r = by_name[name]
        s = r["sections"]
        prof = {
            "systemId": r["systemId"],
            "name": name,
            "pilot_class": cls,
            "pilot_reason": why,
            "affiliations": r["affiliations"],
            "positions": r["positions"],
            "keywords": s.get("keywords", []),
            "fields": s.get("fields", []),
            "career": [cut(x, 90) for x in s.get("career", [])[:6]],
            "committees": [cut(x, 100) for x in s.get("committees", [])[:12]],
            "grants": [cut(x, 220) for x in s.get("grants", [])[:14]],
            "papers": [strip_bib(x) for x in s.get("papers", [])[:18]],
            "misc": [strip_bib(x) for x in s.get("misc", [])[:6]],
            "books": [cut(x, 120) for x in s.get("books", [])[:6]],
            "counts": r["counts"],
            "url": r["detailUrl"],
        }
        inputs.append(prof)

        # 実連携: 本人の科研費・論文の本文に学内の他教員名が出るか
        hits = collections.defaultdict(lambda: {"grant": 0, "paper": 0, "examples": []})
        for kind, items in (("grant", s.get("grants", [])), ("paper", s.get("papers", []) + s.get("misc", []))):
            for it in items:
                for other, keys in name_keys.items():
                    if other == name:
                        continue
                    if any(k in it for k in keys):
                        h = hits[other]
                        h[kind] += 1
                        if len(h["examples"]) < 2:
                            h["examples"].append(cut(it, 80))
        for other, h in sorted(hits.items(), key=lambda kv: -(kv[1]["grant"] + kv[1]["paper"])):
            links.append({
                "pilot": name, "colleague": other,
                "grant": h["grant"], "paper": h["paper"],
                "colleague_affiliation": by_name[other]["affiliations"][0] if other in by_name else "",
                "example": " / ".join(h["examples"]),
            })

    (HERE / "pilot_inputs.json").write_text(json.dumps(inputs, ensure_ascii=False, indent=1), encoding="utf-8")

    with open(HERE / "pilot_real_links.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(links[0].keys()) if links else ["pilot"])
        w.writeheader(); w.writerows(links)

    # 人が読む版
    md = ["# 接点抽出PoC 入力プロファイル（研究者総覧より）\n"]
    for p in inputs:
        md.append(f"## {p['name']}（{p['pilot_class']}）\n")
        md.append(f"- 所属: {' / '.join(p['affiliations'])} {' '.join(p['positions'])}")
        md.append(f"- キーワード: {' / '.join(p['keywords'])}")
        md.append(f"- 分野: {' / '.join(p['fields'])}")
        for k, lab in (("career", "経歴"), ("committees", "委員等"), ("grants", "研究課題"), ("papers", "論文"), ("misc", "MISC"), ("books", "書籍")):
            if p[k]:
                md.append(f"- {lab}:")
                md.extend(f"  - {x}" for x in p[k])
        mine = [l for l in links if l["pilot"] == p["name"]]
        if mine:
            md.append("- 学内の共同（科研費/論文で氏名一致）: " + ", ".join(f"{l['colleague']}(科{l['grant']}/論{l['paper']})" for l in mine))
        md.append("")
    (HERE / "pilot_inputs.md").write_text("\n".join(md), encoding="utf-8")
    print(f"inputs={len(inputs)} links={len(links)}")

if __name__ == "__main__":
    main()
