import csv
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

OUT = Path("D:/Rep/ダイバーシティ推進/outputs/dei_research_map")
XLSX = OUT / "saitama_dei_centered_network_v1.xlsx"
PPTX = OUT / "saitama_dei_centered_network_v1.pptx"
FONT = "Yu Gothic"


def read_csv(name):
    with (OUT / name).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def style_sheet(ws):
    ws.sheet_view.showGridLines = False
    fill = PatternFill("solid", fgColor="374151")
    font = Font(bold=True, color="FFFFFF")
    thin = Side(style="thin", color="D1D5DB")
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
        cell.border = Border(bottom=Side(style="medium", color="111827"))
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for col in range(1, ws.max_column + 1):
        letter = get_column_letter(col)
        width = 10
        for cell in ws[letter][: min(ws.max_row, 200)]:
            value = "" if cell.value is None else str(cell.value)
            width = max(width, min(58, len(value) + 2))
            cell.border = Border(bottom=thin)
        ws.column_dimensions[letter].width = width


def build_xlsx():
    summary = json.loads((OUT / "dei_centered_v1_summary.json").read_text(encoding="utf-8"))
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:F1")
    ws["A1"] = "埼玉大学 ダイバーシティ科学・DEI中心ネットワーク Ver.1"
    ws["A1"].fill = PatternFill("solid", fgColor="1F2937")
    ws["A1"].font = Font(bold=True, color="FFFFFF", size=16)
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 28
    rows = [
        ("母集団", f"{summary['allFaculty']}名"),
        ("詳細取得", f"{summary['detailedFaculty']}名"),
        ("表示対象", f"{summary['selectedFaculty']}名"),
        ("教員間エッジ", summary["edges"]),
        ("層別人数", " / ".join(f"{k}:{v}" for k, v in summary["layerCounts"].items())),
        ("方法", summary["method"]),
        ("参照元", summary["source"]),
    ]
    for i, (k, v) in enumerate(rows, start=3):
        ws.cell(i, 1, k)
        ws.cell(i, 2, v)
        ws.cell(i, 1).fill = PatternFill("solid", fgColor="E5E7EB")
        ws.cell(i, 1).font = Font(bold=True)
        ws.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 18
    ws.column_dimensions["B"].width = 110

    for sheet_name, csv_name in [
        ("FacultyLayers", "dei_centered_v1_faculty_layers.csv"),
        ("CandidateShortlist", "dei_centered_v1_wg_candidate_shortlist.csv"),
        ("Edges", "dei_centered_v1_edges.csv"),
    ]:
        sheet = wb.create_sheet(sheet_name)
        for row in read_csv(csv_name):
            sheet.append(row)
        style_sheet(sheet)
    wb.save(XLSX)


def title(slide, text, size=31):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.55))
    p = box.text_frame.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(size)
    p.font.bold = True
    p.font.color.rgb = RGBColor(31, 41, 55)


def bullets(slide, items, top=1.45, size=18):
    box = slide.shapes.add_textbox(Inches(0.78), Inches(top), Inches(11.8), Inches(4.8))
    tf = box.text_frame
    tf.clear()
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.font.name = FONT
        p.font.size = Pt(size)
        p.font.color.rgb = RGBColor(55, 65, 81)
        p.space_after = Pt(8)


def footer(slide):
    box = slide.shapes.add_textbox(Inches(0.55), Inches(7.05), Inches(12.0), Inches(0.25))
    p = box.text_frame.paragraphs[0]
    p.text = "Source: 埼玉大学研究者総覧 / researchmap同期情報を含む研究者詳細, collected 2026-07-03"
    p.font.name = FONT
    p.font.size = Pt(8)
    p.font.color.rgb = RGBColor(107, 114, 128)


def build_pptx():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title(slide, "DEIを中心に置き、周辺の接続可能性を見る", 30)
    bullets(slide, [
        "Ver.0は広義の多様性を広く拾う地図だった。",
        "Ver.1では、DEI・公平性・包摂・ジェンダー・障がい・多文化・マイノリティ等を中心層に置いた。",
        "教育、制度、技術、地域、自然・環境の多様性は、中心との距離として読む。",
    ])
    footer(slide)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title(slide, "埼玉大学 ダイバーシティ科学・DEI中心ネットワーク Ver.1", 27)
    slide.shapes.add_picture(str(OUT / "dei_centered_v1_network.png"), Inches(2.85), Inches(1.02), height=Inches(5.25))
    cap = slide.shapes.add_textbox(Inches(0.7), Inches(6.48), Inches(12.0), Inches(0.3))
    p = cap.text_frame.paragraphs[0]
    p.text = "中心＝DEI中心研究、青＝接続領域、緑＝周辺ポテンシャル。外枠色は主な接続テーマ。"
    p.font.name = FONT
    p.font.size = Pt(13)
    p.font.color.rgb = RGBColor(75, 85, 99)
    p.alignment = PP_ALIGN.CENTER
    footer(slide)

    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title(slide, "次の確認作業", 30)
    bullets(slide, [
        "中心層：本当にDEI研究として説明できるかを本人確認する。",
        "接続領域：シンポジウムやランチMTの候補テーマに分ける。",
        "周辺ポテンシャル：生物多様性・技術教育・環境などを、DEI中心課題へどう接続するかを検討する。",
    ])
    footer(slide)
    prs.save(PPTX)


if __name__ == "__main__":
    build_xlsx()
    build_pptx()
    print(XLSX)
    print(PPTX)
