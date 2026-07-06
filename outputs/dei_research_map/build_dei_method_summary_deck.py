from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt


OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
FINAL = OUT / "saitama_dei_research_map_method_summary.pptx"
FONT = "Yu Gothic"


def add_title(slide, text, size=34):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.55))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = RGBColor(31, 41, 55)
    return box


def add_subtitle(slide, text, top=0.96):
    box = slide.shapes.add_textbox(Inches(0.58), Inches(top), Inches(12.1), Inches(0.35))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(14)
    p.font.color.rgb = RGBColor(100, 116, 139)
    return box


def add_bullets(slide, items, left=0.78, top=1.55, width=11.9, height=4.9, size=20, gap=8):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.color.rgb = RGBColor(55, 65, 81)
        p.space_after = Pt(gap)
    return box


def add_footer(slide):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.0), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = "Source: 埼玉大学研究者総覧 / researchmap同期情報を含む研究者詳細, collected 2026-07-03"
    p.font.name = FONT
    p.font.size = Pt(8)
    p.font.color.rgb = RGBColor(107, 114, 128)


def add_band(slide, y, text, color):
    shape = slide.shapes.add_shape(1, Inches(0.58), Inches(y), Inches(12.15), Inches(0.58))
    shape.fill.solid()
    shape.fill.fore_color.rgb = RGBColor(*color)
    shape.line.color.rgb = RGBColor(*color)
    p = shape.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.bold = True
    p.font.size = Pt(18)
    p.font.color.rgb = RGBColor(255, 255, 255)
    p.alignment = PP_ALIGN.CENTER
    return shape


def add_two_columns(slide, left_title, left_items, right_title, right_items):
    add_band(slide, 1.35, left_title, (216, 79, 87))
    slide.shapes[-1].left = Inches(0.72)
    slide.shapes[-1].width = Inches(5.7)
    add_band(slide, 1.35, right_title, (79, 121, 216))
    slide.shapes[-1].left = Inches(6.92)
    slide.shapes[-1].width = Inches(5.7)
    add_bullets(slide, left_items, left=0.78, top=2.18, width=5.55, height=4.5, size=16, gap=5)
    add_bullets(slide, right_items, left=6.98, top=2.18, width=5.55, height=4.5, size=16, gap=5)


def add_image_slide(prs, title, image_name, caption, title_size=30):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, title, title_size)
    img = OUT / image_name
    slide.shapes.add_picture(str(img), Inches(2.28), Inches(1.02), height=Inches(5.45))
    cap = slide.shapes.add_textbox(Inches(0.7), Inches(6.62), Inches(12.0), Inches(0.28))
    p = cap.text_frame.paragraphs[0]
    p.text = caption
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.color.rgb = RGBColor(75, 85, 99)
    p.alignment = PP_ALIGN.CENTER
    add_footer(slide)
    return slide


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "埼玉大学ダイバーシティ科学研究マップ", 36)
    add_subtitle(slide, "作成プロンプト・検索方法・マップの読み方・活用方法の整理")
    add_bullets(slide, [
        "目的は、すでにDEIを研究している教員だけでなく、各専門領域からダイバーシティ科学に貢献しうる教員ネットワークを見える化すること。",
        "DEIは狭義の男女共同参画に限定せず、公平性・包摂・障がい・多文化・学び・技術・生物多様性などを含めて広義に扱った。",
        "最終版では、DEIに直接関わる研究を中心に置き、接続領域と周辺ポテンシャルを段階的に配置した。",
    ], top=1.55, size=20)
    add_footer(slide)

    # 2
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "主なプロンプトは、広く拾う地図からDEI中心の地図へ進んだ", 28)
    add_bullets(slide, [
        "学内でダイバーシティ科学に関連する研究者を抽出し、教員間の関係性をマッピングしたい。",
        "WGメンバーだけでなく、埼玉大学全体の教員間ネットワークとして構築したい。",
        "研究者情報やresearchmapを参照し、キーワードだけでなく論文・科研費・研究タイトルも使いたい。",
        "日本語と英語を共通化し、荒木祐二を中心にせず、全教員を同じ条件で扱いたい。",
        "最終的には、DEI中心のダイバーシティ科学を土台に、わずかなつながりや接続可能性を可視化したい。",
    ], top=1.38, size=18, gap=7)
    add_footer(slide)

    # 3
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "検索対象は、埼玉大学全体の研究者情報を母集団にした", 29)
    add_two_columns(
        slide,
        "対象",
        [
            "埼玉大学教員全体を対象にする方針。",
            "ご指定では454名想定。",
            "2026年7月3日に研究者総覧から取得できた公開データは434名。",
            "研究者マップでは取得できた434名を母集団として処理。",
        ],
        "参照サイト",
        [
            "埼玉大学研究者総覧の全件検索ページ。",
            "各教員の研究者総覧詳細ページ。",
            "researchmap同期情報を含む研究者詳細。",
            "researchmapリンクが確認できる教員は個別確認の対象にできる。",
        ],
    )
    add_footer(slide)

    # 4
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "検索は表層キーワードだけでなく、研究内容の深い情報まで使った", 28)
    add_bullets(slide, [
        "取得した情報: プロフィール、研究キーワード、研究分野、論文、MISC、書籍、科研費・研究プロジェクト、研究タイトル相当のリンクテキスト。",
        "重みづけ: 研究キーワード4.0、研究分野・プロフィール3.0、プロジェクト2.5、論文1.8、MISC・書籍1.2、タイトル相当1.0、一覧プレビュー0.6。",
        "この重みづけにより、単に単語が一度出た研究者より、研究テーマとして継続的に出る研究者が強く反映される。",
        "日本語・英語・表記ゆれは概念辞書で統合した。",
    ], top=1.38, size=18, gap=7)
    add_footer(slide)

    # 5
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "共通キーワードは、正規化した概念として抽出した", 30)
    add_bullets(slide, [
        "例: gender、sex difference、ジェンダー、性差、女性を「ジェンダー・性差」に統合。",
        "例: inclusion、inclusive、包摂、インクルージョンを「包摂」に統合。",
        "例: biodiversity、biological diversity、生物多様性、多様性生物学を「生物多様性」に統合。",
        "概念は6軸に整理した: 人間・社会、学び、技術と包摂、制度・政策・経済、自然・環境、共創・実装。",
    ], top=1.45, size=18, gap=8)
    add_footer(slide)

    # 6
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "マップは二段階で作成した", 31)
    add_bullets(slide, [
        "Ver.0: 広義の多様性を広く拾い、大学全体のポテンシャルを見る地図。",
        "Ver.1: DEIに直接関わる研究を中心に置き、接続領域と周辺ポテンシャルを外側に配置する地図。",
        "最終的な研究者間ネットワークでは、DEI中心研究28名、接続領域54名、周辺ポテンシャル44名を表示した。",
        "線は、教員どうしが共有する概念の強さで描いた。",
    ], top=1.45, size=19, gap=8)
    add_footer(slide)

    # 7 network
    add_image_slide(
        prs,
        "研究者間ネットワークは、DEI中心から接続可能性を読む",
        "dei_centered_v1_network.png",
        "赤＝DEI中心研究、青＝接続領域、緑＝周辺ポテンシャル。外枠色は主な接続テーマ。",
        title_size=27,
    )

    # 8 keyword
    add_image_slide(
        prs,
        "共通キーワード共起マップは、研究者間ネットワークの根拠を示す",
        "dei_centered_v1_common_keyword_map.png",
        "ノード＝共通概念、線＝同じ教員群の中で一緒に現れた強さ。円の大きさは出現強度。",
        title_size=26,
    )

    # 9
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "2つのマップは役割が違う", 31)
    add_two_columns(
        slide,
        "研究者間ネットワーク",
        [
            "誰と誰が近いかを見る。",
            "シンポジウムやランチMTの候補者を探す。",
            "DEI中心研究、接続領域、周辺ポテンシャルを分けて読む。",
            "本人確認前の探索用リストとして使う。",
        ],
        "共通キーワード共起マップ",
        [
            "なぜ研究者同士が近いかを見る。",
            "研究会テーマやセッション構成を考える。",
            "概念辞書の妥当性を点検する。",
            "DEI中心に近い語と周辺語の関係を見る。",
        ],
    )
    add_footer(slide)

    # 10
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "作成した成果物は、WGで育てる基礎資料として使える", 29)
    add_bullets(slide, [
        "PPT: 会議・推進会議・シンポジウム構想の説明用。",
        "Excel: 教員リスト、層分類、共通キーワード、エッジの点検用。",
        "PNG/SVG/HTML: 図の貼り込み、拡大確認、修正前後の比較用。",
        "CSV: 概念辞書や閾値を変更し、再分析するための作業用データ。",
    ], top=1.48, size=19, gap=8)
    add_footer(slide)

    # 11
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "活用方法は、候補者探しよりも対話の設計にある", 29)
    add_bullets(slide, [
        "まずDEI中心研究の28名について、分類の妥当性をWGで確認する。",
        "次に接続領域54名を、教育・制度・技術・地域・共創などの小テーマに分ける。",
        "周辺ポテンシャル44名は、生物多様性や環境、理工系教育をDEI中心課題へどう接続できるかを検討する。",
        "最初の企画候補として、生物多様性とダイバーシティ科学、学びの多様性、技術・AI・アクセシビリティ、多文化・地域・共創などが考えられる。",
    ], top=1.37, size=18, gap=7)
    add_footer(slide)

    # 12
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_title(slide, "このマップは確定名簿ではなく、次の確認に進むための仮説である", 27)
    add_bullets(slide, [
        "研究者本人による確認・了承を経たリストではない。",
        "「女性」「法」「社会」「多様性」など、文脈によって意味が変わる語は誤分類の可能性がある。",
        "公開情報に出ていない研究・教育実践は反映されていない。",
        "次の作業は、WGで概念辞書、閾値、掲載候補者、声かけ候補者を確認すること。",
    ], top=1.45, size=19, gap=8)
    add_footer(slide)

    prs.save(FINAL)
    return FINAL


if __name__ == "__main__":
    print(build())
