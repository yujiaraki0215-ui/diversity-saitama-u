from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


OUT_DIR = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
FINAL = OUT_DIR / "saitama_dei_potential_map_v0.pptx"

TITLE = "埼玉大学 ダイバーシティ科学ポテンシャルマップ Ver.0"
FONT = "Yu Gothic"


def add_title(slide, text, size=30):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(0.32), Inches(12.35), Inches(0.55))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = RGBColor(31, 41, 55)
    return box


def add_footer(slide, text="Source: 埼玉大学研究者総覧 / researchmap同期情報を含む研究者詳細, collected 2026-07-03"):
    box = slide.shapes.add_textbox(Inches(0.5), Inches(7.05), Inches(12.25), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(8)
    p.font.color.rgb = RGBColor(107, 114, 128)


def add_bullets(slide, bullets, left=0.8, top=1.45, width=11.7, height=4.8, size=19):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.clear()
    for i, text in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = text
        p.level = 0
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.color.rgb = RGBColor(55, 65, 81)
        p.space_after = Pt(8)


def add_image_slide(prs, title, image_name, caption):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, title, 28)
    img = OUT_DIR / image_name
    slide.shapes.add_picture(str(img), Inches(2.68), Inches(1.08), height=Inches(5.25))
    cap = slide.shapes.add_textbox(Inches(0.6), Inches(6.48), Inches(12.0), Inches(0.35))
    p = cap.text_frame.paragraphs[0]
    p.text = caption
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.color.rgb = RGBColor(75, 85, 99)
    p.alignment = PP_ALIGN.CENTER
    add_footer(slide)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, TITLE, 32)
    add_bullets(
        slide,
        [
            "目的：既存のDEI研究者だけでなく、各専門領域からダイバーシティ科学に貢献しうる教員ネットワークを可視化する。",
            "母集団：埼玉大学研究者総覧で確認できた全教員434名。",
            "扱うDEI：ジェンダー、包摂、公平性、障がい、多文化、教育、技術、制度、生物多様性・環境多様性まで広義に設定。",
        ],
        top=1.6,
        size=18,
    )
    add_footer(slide)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "方法は、キーワード検索から研究内容ベースへ広げた", 28)
    add_bullets(
        slide,
        [
            "プロフィール、研究キーワード、研究分野、論文・MISC・書籍・プロジェクト題名を概念辞書で集約した。",
            "日本語・英語表記、近い語を同一概念として扱い、6つの軸に整理した。",
            "荒木祐二は中心ノードではなく、他教員と同じ条件で扱った。",
            "Ver.0は発見用の地図であり、WGで語彙・閾値・誤分類を点検して育てる前提の資料である。",
        ],
        top=1.45,
        size=18,
    )
    add_footer(slide)

    add_image_slide(
        prs,
        "全体図は、自然・環境、学び、制度・政策が強く交差する",
        "potential_map_v0_overall_network.png",
        "全教員434名の詳細情報から、広義DEIとの接続可能性が高い364名を抽出。",
    )

    slides = [
        ("人間・社会の多様性", "potential_map_v0_human_social.png"),
        ("自然・環境の多様性", "potential_map_v0_nature_environment.png"),
        ("学びの多様性", "potential_map_v0_learning.png"),
        ("技術と包摂", "potential_map_v0_technology_inclusion.png"),
        ("制度・政策・経済", "potential_map_v0_policy_economy.png"),
        ("共創・実装", "potential_map_v0_cocreation.png"),
    ]
    for label, image in slides:
        add_image_slide(
            prs,
            f"{label}のサブマップ",
            image,
            "軸ごとに見ることで、全体図では埋もれる接続候補を確認しやすくした。",
        )

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "次は、WGで『使える地図』に調整する", 28)
    add_bullets(
        slide,
        [
            "概念辞書：日本語・英語・専門語の統合ルールを点検する。",
            "閾値：広く拾う版と、シンポジウム候補に絞る版を分ける。",
            "候補者確認：掲載・声かけの前に、本人確認用リストを作る。",
            "企画化：生物多様性、学びの多様性、技術と包摂など、文理融合テーマ別の小さなランチMTへ接続する。",
        ],
        top=1.35,
        size=18,
    )
    add_footer(slide)

    prs.save(FINAL)
    print(FINAL)


if __name__ == "__main__":
    main()
